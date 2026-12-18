"""Console logging for the backend (ADR 17).

Five levels: ERROR, WARNING, INFO, DEBUG and TRACE. ``ACE_LOG_LEVEL`` chooses
the lowest one shown; INFO is the default. TRACE is this module's own level,
below DEBUG, for whole inputs and outputs: prompts, replies, policy input and
results, and request bodies.

Importing this module changes how every log record is made: a record whose
text holds an API key has the key replaced, whichever handler prints it. Keys
are named with ``hide``.

The same lines can be read as a stream, for the page to print in the browser's
console (ADR 18): see ``Stream``.
"""

import asyncio
import contextvars
import json
import logging
import os
import sys
import threading
import time
import uuid
from collections import deque
from collections.abc import AsyncIterator, Iterator
from contextlib import contextmanager
from typing import Any

TRACE = 5
DEFAULT_LEVEL = "INFO"
LEVELS = {
    "ERROR": logging.ERROR,
    "WARNING": logging.WARNING,
    "INFO": logging.INFO,
    "DEBUG": logging.DEBUG,
    "TRACE": TRACE,
}
FORMAT = "%(asctime)s %(levelname)-7s %(request)s %(name)s: %(message)s"
TIME_FORMAT = "%H:%M:%S"
# The most of one value that a TRACE line shows.
MAX_SHOWN = 20_000
HIDDEN = "[key hidden]"
NO_REQUEST = "-"
# The stream of ADR 18: lines kept for a reader that joins later, lines one reader
# may fall behind by, readers at once, and seconds between signs of life.
KEPT_LINES = 200
READER_LINES = 1000
MAX_READERS = 4
HEARTBEAT_SECONDS = 15

logging.addLevelName(TRACE, "TRACE")

_request: contextvars.ContextVar[str] = contextvars.ContextVar("ace_request", default=NO_REQUEST)
# On a hosted copy, a short hash of the signed-in user (ADR 21). Never an email address.
_user: contextvars.ContextVar[str] = contextvars.ContextVar("ace_user", default="")
_secrets: set[str] = set()


def hide(secret: str) -> None:
    """Never let this text reach a log line."""
    if secret:
        _secrets.add(secret)


def clean(text: str) -> str:
    for secret in _secrets:
        if secret in text:
            text = text.replace(secret, HIDDEN)
    return text


def tracing(log: logging.Logger) -> bool:
    return log.isEnabledFor(TRACE)


def trace(log: logging.Logger, message: str, *values: Any) -> None:
    """Log whole values at TRACE. They are shortened to ``MAX_SHOWN`` characters."""
    if log.isEnabledFor(TRACE):
        log.log(TRACE, message, *(shown(value) for value in values))


def shown(value: Any) -> str:
    """A value as one line of text, cut off if it is very long."""
    if not isinstance(value, str):
        try:
            value = json.dumps(value, ensure_ascii=False, default=str)
        except (TypeError, ValueError):
            value = repr(value)
    value = value.replace("\n", "\\n")
    if len(value) > MAX_SHOWN:
        value = f"{value[:MAX_SHOWN]}… ({len(value) - MAX_SHOWN} more characters)"
    return value


def outline(value: Any) -> str:
    """The shape of a value without its content: its keys, and how long each part is."""
    if isinstance(value, dict):
        return "{" + ", ".join(f"{key}: {outline(part)}" for key, part in value.items()) + "}"
    if isinstance(value, list):
        return f"{len(value)} items"
    if isinstance(value, str):
        return f"{len(value)} characters"
    return str(value)


def milliseconds(start: float) -> int:
    """Whole milliseconds since ``start``, a reading of ``time.perf_counter``."""
    return round((time.perf_counter() - start) * 1000)


@contextmanager
def request_id() -> Iterator[str]:
    """Give the lines logged while handling one request the same short ID."""
    identifier = uuid.uuid4().hex[:6]
    token = _request.set(identifier)
    nobody = _user.set("")
    try:
        yield identifier
    finally:
        _request.reset(token)
        _user.reset(nobody)


def user(tag: str) -> None:
    """Name the signed-in user on the rest of this request's lines, by a short hash."""
    _user.set(tag)


def level_from(name: str | None) -> tuple[int, str | None]:
    """The level a setting names, and a complaint if it names none."""
    if not name:
        return LEVELS[DEFAULT_LEVEL], None
    chosen = LEVELS.get(name.strip().upper())
    if chosen is None:
        options = ", ".join(LEVELS)
        return LEVELS[DEFAULT_LEVEL], (
            f"ACE_LOG_LEVEL was ignored: it is not one of {options}. Using {DEFAULT_LEVEL}."
        )
    return chosen, None


class _Formatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        # A traceback is added here, after the record was made, so clean again.
        return clean(super().format(record))


def setup(name: str | None = None) -> int:
    """Send the backend's log to the console. Returns the level chosen.

    Other libraries keep to warnings and errors: their own debug output is not
    checked for keys. Uvicorn's start and stop messages are shown.
    """
    level, complaint = level_from(name if name is not None else os.environ.get("ACE_LOG_LEVEL"))
    hosted = os.environ.get("ACE_MODE", "").strip().lower() == "hosted"
    if hosted and level == TRACE:
        # TRACE prints whole prompts, questions and games, which on a hosted copy are other
        # people's (ADR 21).
        level = logging.DEBUG
        complaint = "ACE_LOG_LEVEL=TRACE is refused on a hosted copy. Using DEBUG."
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(_Formatter(FORMAT, TIME_FORMAT))
    root = logging.getLogger()
    root.handlers[:] = [handler, *(h for h in root.handlers if isinstance(h, Stream))]
    root.setLevel(logging.WARNING)
    logging.getLogger("ace").setLevel(level)
    logging.getLogger("uvicorn").setLevel(logging.INFO)
    log = logging.getLogger(__name__)
    if complaint:
        log.warning(complaint)
    log.info("Logging at %s", logging.getLevelName(level))
    if level == TRACE:
        log.warning(
            "TRACE shows whole prompts, replies, questions and loaded games on this console."
        )
    return level


_make_record = logging.getLogRecordFactory()


def _record(*args: Any, **kwargs: Any) -> logging.LogRecord:
    record = _make_record(*args, **kwargs)
    who = _user.get()
    record.request = f"{_request.get()} u:{who}" if who else _request.get()
    if _secrets:
        try:
            text = record.getMessage()
        except (TypeError, ValueError):
            return record
        cleaned = clean(text)
        if cleaned != text:
            record.msg, record.args = cleaned, None
    return record


logging.setLogRecordFactory(_record)


class TooManyReaders(Exception):
    """Every place on the log stream is taken."""


class Reader:
    """One reader of the log stream. It may fall behind; it never holds the log up."""

    def __init__(self, loop: asyncio.AbstractEventLoop, lock: threading.Lock) -> None:
        self._loop = loop
        self._lock = lock
        self._lines: deque[dict[str, Any]] = deque()
        self._dropped = 0
        self._wake = asyncio.Event()

    def put(self, line: dict[str, Any]) -> None:
        """Called with the stream's lock held, from whichever thread logged."""
        if len(self._lines) >= READER_LINES:
            self._lines.popleft()
            self._dropped += 1
        self._lines.append(line)
        self.wake()

    def wake(self) -> None:
        try:
            self._loop.call_soon_threadsafe(self._wake.set)
        except RuntimeError:
            pass  # The reader's loop has closed. It leaves when its request ends.

    async def take(self, wait: float) -> tuple[list[dict[str, Any]], int]:
        """The lines since the last call and how many were lost, after at most ``wait`` s."""
        if not self._lines:
            try:
                async with asyncio.timeout(wait):
                    await self._wake.wait()
            except TimeoutError:
                pass
        with self._lock:
            self._wake.clear()
            lines, dropped = list(self._lines), self._dropped
            self._lines.clear()
            self._dropped = 0
        return lines, dropped


class Stream(logging.Handler):
    """Keeps the latest log lines and passes each new one to the readers (ADR 18).

    It carries what the console shows: the same records, after keys are replaced.
    """

    def __init__(self) -> None:
        super().__init__()
        self._guard = threading.Lock()
        self._kept: deque[dict[str, Any]] = deque(maxlen=KEPT_LINES)
        self._readers: set[Reader] = set()
        self._count = 0
        self._formatter = _Formatter(FORMAT, TIME_FORMAT)
        self.ended = False

    def emit(self, record: logging.LogRecord) -> None:
        try:
            message = record.getMessage()
            if record.exc_info:
                message += "\n" + self._formatter.formatException(record.exc_info)
            with self._guard:
                self._count += 1
                line = {
                    "id": self._count,
                    "time": self._formatter.formatTime(record, TIME_FORMAT),
                    "level": record.levelname,
                    "request": getattr(record, "request", NO_REQUEST),
                    "logger": record.name,
                    "message": clean(message),
                }
                self._kept.append(line)
                for reader in self._readers:
                    reader.put(line)
        except Exception:
            self.handleError(record)

    def join(self, after: int = 0) -> tuple[Reader, list[dict[str, Any]]]:
        """A new reader, and the kept lines it has not seen: those numbered above ``after``."""
        with self._guard:
            if self.ended or len(self._readers) >= MAX_READERS:
                raise TooManyReaders
            reader = Reader(asyncio.get_running_loop(), self._guard)
            self._readers.add(reader)
            return reader, [line for line in self._kept if line["id"] > after]

    def leave(self, reader: Reader) -> None:
        with self._guard:
            self._readers.discard(reader)

    def end(self) -> None:
        """Let every reader go, so that their open requests do not keep the backend running."""
        with self._guard:
            self.ended = True
            for reader in self._readers:
                reader.wake()

    @property
    def readers(self) -> int:
        return len(self._readers)


_stream: Stream | None = None


def stream() -> Stream:
    """The one log stream, attached to the root logger so it sees what the console shows."""
    global _stream
    if _stream is None:
        _stream = Stream()
    root = logging.getLogger()
    if _stream not in root.handlers:
        root.addHandler(_stream)
    return _stream


def _event(line: dict[str, Any], earlier: bool = False) -> str:
    data = json.dumps({**line, "earlier": True} if earlier else line, ensure_ascii=False)
    return f"id: {line['id']}\ndata: {data}\n\n"


async def follow(
    source: Stream, after: int = 0, heartbeat: float = HEARTBEAT_SECONDS
) -> AsyncIterator[str]:
    """The log as server-sent events: the kept lines first, then each new one.

    Raises ``TooManyReaders`` before the first event if there is no place.
    """
    reader, kept = source.join(after)
    try:
        # Sent at once, so the reader knows it has a place before any line is logged.
        yield ": connected\n\n"
        for line in kept:
            yield _event(line, earlier=True)
        while not source.ended:
            lines, dropped = await reader.take(heartbeat)
            if dropped:
                yield f"event: dropped\ndata: {dropped}\n\n"
            for line in lines:
                yield _event(line)
            if not lines:
                yield ": still here\n\n"
    finally:
        source.leave(reader)

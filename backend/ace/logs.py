"""Console logging for the backend (ADR 17).

Five levels: ERROR, WARNING, INFO, DEBUG and TRACE. ``ACE_LOG_LEVEL`` chooses
the lowest one shown; INFO is the default. TRACE is this module's own level,
below DEBUG, for whole inputs and outputs: prompts, replies, policy input and
results, and request bodies.

Importing this module changes how every log record is made: a record whose
text holds an API key has the key replaced, whichever handler prints it. Keys
are named with ``hide``.
"""

import contextvars
import json
import logging
import os
import sys
import time
import uuid
from collections.abc import Iterator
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

logging.addLevelName(TRACE, "TRACE")

_request: contextvars.ContextVar[str] = contextvars.ContextVar("ace_request", default=NO_REQUEST)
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
    try:
        yield identifier
    finally:
        _request.reset(token)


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
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(_Formatter(FORMAT, TIME_FORMAT))
    root = logging.getLogger()
    root.handlers[:] = [handler]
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
    record.request = _request.get()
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

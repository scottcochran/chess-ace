"""What one user may ask of a hosted copy at once, and in a minute (ADR 21).

Stockfish and the model calls are the server's cost, and everyone shares them.
Each user gets one analysis, one chat question and one bot move at a time, and
a ceiling on requests a minute. The local app has no limits.
"""

import math
import time
from collections import deque
from collections.abc import Iterator
from contextlib import contextmanager

from ace.errors import AceError

WINDOW_SECONDS = 60
STALE_SECONDS = 300
BUSY = {
    "analysis": "One analysis at a time. Wait for the one that is running.",
    "chat": "One question at a time. Wait for the reply to the last one.",
    "bot": "The bot is already thinking about a move.",
}


class TooMany(AceError):
    """Over a limit. ``wait`` is the seconds until asking again can work."""

    def __init__(self, message: str, wait: int) -> None:
        super().__init__(message, 429)
        self.wait = wait


class Limits:
    def __init__(self, requests_a_minute: int) -> None:
        self.ceiling = requests_a_minute
        self._asked: dict[str, deque[float]] = {}
        # Who is doing what, with the token of the request doing it and when it started.
        self._busy: dict[tuple[str, str], tuple[object, float]] = {}

    def count(self, user: str, now: float | None = None) -> None:
        """Count one request. Raises when the user has reached the minute's ceiling."""
        now = time.monotonic() if now is None else now
        asked = self._asked.setdefault(user, deque())
        while asked and asked[0] <= now - WINDOW_SECONDS:
            asked.popleft()
        if len(asked) >= self.ceiling:
            wait = max(1, math.ceil(asked[0] + WINDOW_SECONDS - now))
            raise TooMany(f"Too many requests. Try again in {wait} seconds.", wait)
        asked.append(now)

    def take(self, user: str, kind: str, now: float | None = None) -> object:
        """Start the user's one piece of work of this kind. Returns what gives it back."""
        now = time.monotonic() if now is None else now
        held = self._busy.get((user, kind))
        # A place that was never given back, because its request was dropped before it began,
        # frees itself: nothing the backend does takes this long.
        if held and now - held[1] < STALE_SECONDS:
            raise TooMany(BUSY[kind], 2)
        token = object()
        self._busy[(user, kind)] = (token, now)
        return token

    def give_back(self, user: str, kind: str, token: object) -> None:
        """End the work. Doing so twice, or after another request took the place, does nothing."""
        held = self._busy.get((user, kind))
        if held and held[0] is token:
            del self._busy[(user, kind)]

    @contextmanager
    def one(self, user: str, kind: str) -> Iterator[None]:
        token = self.take(user, kind)
        try:
            yield
        finally:
            self.give_back(user, kind, token)

    def forget(self, user: str) -> None:
        """Drop what is kept about someone who has signed out."""
        self._asked.pop(user, None)

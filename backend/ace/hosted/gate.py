"""Lets only signed-in users reach the API of a hosted copy (ADR 21)."""

import logging
import time
from collections.abc import Callable

from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

from ace import logs
from ace.hosted.limits import Limits, TooMany
from ace.hosted.signin import SESSION_COOKIE, Sessions, read_cookie

log = logging.getLogger(__name__)

API = "/api/"
# Health is for the server's own check. The session address is how the page learns that
# nobody is signed in.
OPEN = frozenset({"/api/v1/health", "/api/v1/session"})
SIGN_IN = "Sign in to use ACE."
SWEEP_SECONDS = 60


class SignedIn:
    """Refuses a request to the API that carries no live session, and counts the ones that do.

    The page's own files are served to anyone, so that the page can offer the
    sign-in. The user is put where the routes can read it, ``request.state.user``.
    """

    def __init__(
        self,
        app: ASGIApp,
        sessions: Sessions,
        limits: Limits,
        forget: Callable[[str], None] = lambda user: None,
    ) -> None:
        self.app = app
        self.sessions = sessions
        self.limits = limits
        self.forget = forget
        self._swept = 0.0

    def sweep(self, now: float | None = None) -> None:
        """Drop what is kept for users whose last session ran out. At most once a minute.

        A key must not outlive the session it was typed in (ADR 21). Any request does
        this, and the server's own health check arrives every few seconds.
        """
        now = time.monotonic() if now is None else now
        if now - self._swept < SWEEP_SECONDS and self._swept:
            return
        self._swept = now
        for user in self.sessions.ended():
            self.forget(user)
            log.info("A session ran out; what was kept for its user was forgotten")

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        self.sweep()
        path = scope["path"]
        headers = {name: value for name, value in scope["headers"]}
        cookies = headers.get(b"cookie", b"").decode("latin-1")
        user = self.sessions.user(read_cookie(cookies, SESSION_COOKIE))
        if user:
            logs.user(user.tag)
            scope.setdefault("state", {})["user"] = user
        if path.startswith(API) and path not in OPEN:
            if user is None:
                response = JSONResponse({"detail": SIGN_IN}, 401, {"Cache-Control": "no-store"})
                await response(scope, receive, send)
                return
            try:
                self.limits.count(user.id)
            except TooMany as over:
                log.warning("Over the limit: %d requests a minute reached", self.limits.ceiling)
                wait = {"Retry-After": str(over.wait)}
                response = JSONResponse({"detail": over.message}, 429, wait)
                await response(scope, receive, send)
                return
        await self.app(scope, receive, send)

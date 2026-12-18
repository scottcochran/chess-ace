import logging
import time

from starlette.types import ASGIApp, Message, Receive, Scope, Send

from ace import logs

log = logging.getLogger(__name__)

API = "/api/"
# A request to change the settings can hold an API key, so its body is never shown.
PRIVATE = "/api/v1/settings"
# The log stream is one long request. Its own line is not worth a reader's attention (ADR 18).
LOG_STREAM = "/api/v1/logs"
# On a hosted copy the alarm's checkers ask the health address many times a minute (ADR 21). Its
# lines would bury the others, so there it is logged at DEBUG too.
HEALTH = "/api/v1/health"


class Logged:
    """Logs each request to the backend: what was asked, the status, and how long it took.

    Every line logged while the request is handled carries the same short ID.
    Requests for the page's own files are logged at DEBUG.
    """

    def __init__(self, app: ASGIApp, quiet: tuple[str, ...] = ()) -> None:
        self.app = app
        self.quiet = (LOG_STREAM, *quiet)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        method, path = scope["method"], scope["path"]
        level = logging.INFO if path.startswith(API) and path not in self.quiet else logging.DEBUG
        status = 0
        body = bytearray()
        show_body = logs.tracing(log) and path.startswith(API) and not path.startswith(PRIVATE)

        async def receiving() -> Message:
            message = await receive()
            if show_body and message["type"] == "http.request":
                if len(body) <= logs.MAX_SHOWN:
                    body.extend(message.get("body", b""))
                if not message.get("more_body") and body:
                    logs.trace(log, "%s %s body: %s", method, path, body.decode("utf-8", "replace"))
            return message

        async def sending(message: Message) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
            await send(message)

        start = time.perf_counter()
        with logs.request_id():
            try:
                await self.app(scope, receiving, sending)
            except Exception:
                log.exception("%s %s failed after %d ms", method, path, logs.milliseconds(start))
                raise
            if status >= 500:
                level = logging.ERROR
            elif status in (403, 411, 413):
                level = logging.WARNING
            log.log(level, "%s %s %d in %d ms", method, path, status, logs.milliseconds(start))

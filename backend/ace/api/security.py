import os

from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

DEFAULT_HOSTS = "127.0.0.1:8000,localhost:8000"
DEFAULT_ORIGINS = (
    "http://127.0.0.1:8000,http://localhost:8000,http://127.0.0.1:5173,http://localhost:5173"
)
MAX_BODY_BYTES = 12_000_000


def _setting(name: str, default: str) -> set[str]:
    return {item.strip() for item in os.environ.get(name, default).split(",") if item.strip()}


class LocalOnly:
    """Refuses other websites and DNS-rebinding attempts, and oversized requests."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app
        self.hosts = _setting("ACE_ALLOWED_HOSTS", DEFAULT_HOSTS)
        self.origins = _setting("ACE_ALLOWED_ORIGINS", DEFAULT_ORIGINS)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        headers = {
            name.decode("latin-1"): value.decode("latin-1") for name, value in scope["headers"]
        }
        origin = headers.get("origin")
        if headers.get("host") not in self.hosts or (origin and origin not in self.origins):
            response = JSONResponse({"detail": "This caller is not allowed."}, 403)
        elif scope["method"] == "POST" and not headers.get("content-length", "").isdigit():
            response = JSONResponse({"detail": "The request needs a length."}, 411)
        elif int(headers.get("content-length", "0")) > MAX_BODY_BYTES:
            response = JSONResponse({"detail": "The request is too large."}, 413)
        else:
            await self.app(scope, receive, send)
            return
        await response(scope, receive, send)

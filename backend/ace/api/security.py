import os

from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

DEV_ORIGINS = "http://127.0.0.1:5173,http://localhost:5173"
MAX_BODY_BYTES = 12_000_000


def default_hosts(port: str) -> str:
    """This computer, at the port the backend listens on (ACE_PORT, ADR 20)."""
    return f"127.0.0.1:{port},localhost:{port}"


def default_origins(port: str) -> str:
    return f"http://127.0.0.1:{port},http://localhost:{port},{DEV_ORIGINS}"


def _setting(name: str, default: str) -> set[str]:
    return {item.strip() for item in os.environ.get(name, default).split(",") if item.strip()}


class LocalOnly:
    """Refuses other websites and DNS-rebinding attempts, and oversized requests."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app
        port = os.environ.get("ACE_PORT", "").strip() or "8000"
        self.hosts = _setting("ACE_ALLOWED_HOSTS", default_hosts(port))
        self.origins = _setting("ACE_ALLOWED_ORIGINS", default_origins(port))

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

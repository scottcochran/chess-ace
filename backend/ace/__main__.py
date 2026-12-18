import ipaddress
import logging
import os

import uvicorn

from ace import logs

log = logging.getLogger(__name__)

HOST, PORT = "127.0.0.1", 8000
EXPOSED = (
    "ACE_HOST is %s, so the backend can be reached from other computers. "
    "Only the check of the Host and Origin headers stands in front of it."
)


class Server(uvicorn.Server):
    def handle_exit(self, sig: int, frame: object) -> None:
        # A page that shows the log holds a request open, which would keep the backend
        # from stopping (ADR 18). So the readers are let go first.
        logs.stream().end()
        super().handle_exit(sig, frame)  # type: ignore[arg-type]


def port(env: dict[str, str]) -> int:
    """The port to listen on: ACE_PORT, or 8000."""
    text = env.get("ACE_PORT", "").strip()
    if not text:
        return PORT
    if not text.isdigit() or not 0 < int(text) < 65536:
        raise SystemExit(f"ACE_PORT must be a port number from 1 to 65535, not {text!r}.")
    return int(text)


def host(env: dict[str, str]) -> str:
    """The address to listen on: ACE_HOST, or this computer alone (ADR 20)."""
    return env.get("ACE_HOST", "").strip() or HOST


def is_loopback(address: str) -> bool:
    if address == "localhost":
        return True
    try:
        return ipaddress.ip_address(address).is_loopback
    except ValueError:
        return False


def main() -> None:
    logs.setup()
    listen = host(dict(os.environ))
    # A container is its own network: its published port decides who can reach it.
    if not is_loopback(listen) and not os.environ.get("ACE_IN_CONTAINER"):
        log.warning(EXPOSED, listen)
    config = uvicorn.Config(
        "ace.api.app:create_app",
        factory=True,
        host=listen,
        port=port(dict(os.environ)),
        # The backend logs its own requests (ace.api.logged), in the format of its other lines.
        log_config=None,
        access_log=False,
        # In case a reader does not let go.
        timeout_graceful_shutdown=2,
    )
    Server(config).run()


if __name__ == "__main__":
    main()

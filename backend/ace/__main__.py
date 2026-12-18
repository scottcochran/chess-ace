import uvicorn

from ace import logs


class Server(uvicorn.Server):
    def handle_exit(self, sig: int, frame: object) -> None:
        # A page that shows the log holds a request open, which would keep the backend
        # from stopping (ADR 18). So the readers are let go first.
        logs.stream().end()
        super().handle_exit(sig, frame)  # type: ignore[arg-type]


def main() -> None:
    logs.setup()
    config = uvicorn.Config(
        "ace.api.app:create_app",
        factory=True,
        host="127.0.0.1",
        port=8000,
        # The backend logs its own requests (ace.api.logged), in the format of its other lines.
        log_config=None,
        access_log=False,
        # In case a reader does not let go.
        timeout_graceful_shutdown=2,
    )
    Server(config).run()


if __name__ == "__main__":
    main()

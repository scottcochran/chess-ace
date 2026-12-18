import uvicorn

from ace import logs


def main() -> None:
    logs.setup()
    # The backend logs its own requests (ace.api.logged), in the format of its other lines.
    uvicorn.run(
        "ace.api.app:create_app",
        factory=True,
        host="127.0.0.1",
        port=8000,
        log_config=None,
        access_log=False,
    )


if __name__ == "__main__":
    main()

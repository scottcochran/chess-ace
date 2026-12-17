import logging

import uvicorn


def main() -> None:
    logging.basicConfig(format="%(levelname)s:     %(message)s")
    logging.getLogger("ace").setLevel(logging.INFO)
    uvicorn.run("ace.api.app:create_app", factory=True, host="127.0.0.1", port=8000)


if __name__ == "__main__":
    main()

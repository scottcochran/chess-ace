import asyncio
import logging
import re
import time
from urllib.parse import urlsplit

import httpx

from ace import logs
from ace.errors import AceError
from ace.games.models import MAX_TEXT_CHARS, LoadedGames
from ace.games.pgn import load_pgn

log = logging.getLogger(__name__)

EXPORT_URL = "https://lichess.org/game/export/{}"
HOSTS = {"lichess.org", "www.lichess.org"}
# A game ID has 8 characters. Links copied by a player add 4 more.
GAME_PATH = re.compile(r"/([A-Za-z0-9]{8})(?:[A-Za-z0-9]{4})?(?:/(?:white|black))?/?")
# Lichess pages whose names look like a game ID.
NOT_GAMES = {"analysis", "training", "practice", "streamer"}
UNFINISHED = {"created", "started"}
COOLDOWN_SECONDS = 60


def game_id(url: str) -> str:
    text = url.strip()
    try:
        parts = urlsplit(text if "://" in text else f"https://{text}")
        host = parts.hostname
    except ValueError:
        host = None
    if host not in HOSTS or parts.scheme not in ("http", "https"):
        raise AceError("Enter a link to a game on lichess.org.")
    match = GAME_PATH.fullmatch(parts.path)
    if not match or match.group(1) in NOT_GAMES:
        raise AceError(
            "That link is not a Lichess game. For a study, export its PGN and load the file."
        )
    return match.group(1)


class LichessClient:
    """Fetches finished games, one request at a time as Lichess asks."""

    def __init__(self, transport: httpx.AsyncBaseTransport | None = None) -> None:
        self._transport = transport
        self._lock = asyncio.Lock()
        self._blocked_until = 0.0

    async def load(self, url: str) -> LoadedGames:
        identifier = game_id(url)
        async with self._lock:
            data = await self._fetch(identifier)
        status = data.get("status")
        if status in UNFINISHED:
            raise AceError("This game is still being played. Load it once it has finished.")
        pgn = data.get("pgn")
        if not isinstance(status, str) or not isinstance(pgn, str):
            raise AceError("Lichess sent a reply that could not be read.", 502)
        return load_pgn(pgn, 0)

    async def _fetch(self, identifier: str) -> dict:
        wait = self._blocked_until - time.monotonic()
        if wait > 0:
            log.info("Lichess was not asked: it limited requests, %d s left to wait", int(wait) + 1)
            raise AceError(f"Lichess is limiting requests. Try again in {int(wait) + 1} s.", 429)
        address = EXPORT_URL.format(identifier)
        start = time.perf_counter()
        try:
            async with httpx.AsyncClient(transport=self._transport, timeout=15) as client:
                response = await client.get(
                    address,
                    params={"pgnInJson": "true", "division": "false"},
                    headers={"Accept": "application/json", "User-Agent": "ace-chess-tutor"},
                )
        except httpx.HTTPError as error:
            log.warning(
                "GET %s failed after %d ms: %s",
                address,
                logs.milliseconds(start),
                type(error).__name__,
            )
            raise AceError("Lichess could not be reached. Check your connection.", 502) from error
        log.log(
            logging.INFO if response.status_code == 200 else logging.WARNING,
            "GET %s %d in %d ms, %d bytes",
            address,
            response.status_code,
            logs.milliseconds(start),
            len(response.content),
        )
        logs.trace(log, "GET %s reply: %s", address, response.text)
        if response.status_code == 404:
            raise AceError("Lichess has no game with that link.", 404)
        if response.status_code == 429:
            self._blocked_until = time.monotonic() + COOLDOWN_SECONDS
            raise AceError(f"Lichess is limiting requests. Try again in {COOLDOWN_SECONDS} s.", 429)
        if response.status_code != 200 or len(response.content) > MAX_TEXT_CHARS:
            raise AceError("Lichess could not provide this game.", 502)
        try:
            data = response.json()
        except ValueError:
            data = None
        if not isinstance(data, dict):
            raise AceError("Lichess sent a reply that could not be read.", 502)
        return data

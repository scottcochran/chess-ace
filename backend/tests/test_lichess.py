import asyncio

import httpx
import pytest

from ace.errors import AceError
from ace.games.lichess import LichessClient, game_id

PGN = '[Event "Casual"]\n[White "a"]\n[Black "b"]\n[Result "0-1"]\n\n1. f3 e5 2. g4 Qh4# 0-1\n'


def client(*responses: httpx.Response):
    requests: list[httpx.Request] = []
    queue = list(responses)

    def handle(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return queue.pop(0)

    return LichessClient(httpx.MockTransport(handle)), requests


@pytest.mark.parametrize(
    "url",
    [
        "https://lichess.org/q7ZvsdUF",
        "lichess.org/q7ZvsdUF/black",
        "https://lichess.org/q7ZvsdUFabcd",
        " https://www.lichess.org/q7ZvsdUF#32 ",
    ],
)
def test_game_links(url):
    assert game_id(url) == "q7ZvsdUF"


@pytest.mark.parametrize(
    "url",
    [
        "",
        "q7ZvsdUF",
        "https://example.com/q7ZvsdUF",
        "https://lichess.org.example.com/q7ZvsdUF",
        "https://lichess.org@example.com/q7ZvsdUF",
        "file://lichess.org/q7ZvsdUF",
        "https://lichess.org/analysis",
        "https://lichess.org/study/q7ZvsdUF",
        "https://lichess.org/../q7ZvsdUF",
        "http://[bad",
    ],
)
def test_other_links_are_refused(url):
    with pytest.raises(AceError):
        game_id(url)


def test_finished_game_loads():
    lichess, requests = client(httpx.Response(200, json={"status": "mate", "pgn": PGN}))
    loaded = asyncio.run(lichess.load("https://lichess.org/q7ZvsdUF"))
    assert loaded.game and loaded.game.nodes[-1].san == "Qh4#"
    assert requests[0].url.host == "lichess.org"
    assert requests[0].url.path == "/game/export/q7ZvsdUF"


@pytest.mark.parametrize("status", ["created", "started"])
def test_unfinished_game_is_refused(status):
    lichess, _ = client(httpx.Response(200, json={"status": status, "pgn": PGN}))
    with pytest.raises(AceError, match="still being played"):
        asyncio.run(lichess.load("https://lichess.org/q7ZvsdUF"))


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(404),
        httpx.Response(302, headers={"Location": "https://example.com"}),
        httpx.Response(200, text="not json"),
        httpx.Response(200, json={"pgn": PGN}),
    ],
)
def test_unusable_replies(response):
    lichess, _ = client(response)
    with pytest.raises(AceError):
        asyncio.run(lichess.load("https://lichess.org/q7ZvsdUF"))


def test_rate_limit_stops_further_requests():
    lichess, requests = client(httpx.Response(429))

    async def twice():
        for _ in range(2):
            with pytest.raises(AceError, match="limiting requests"):
                await lichess.load("https://lichess.org/q7ZvsdUF")

    asyncio.run(twice())
    assert len(requests) == 1

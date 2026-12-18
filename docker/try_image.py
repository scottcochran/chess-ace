"""Try a running ACE container: does the image hold everything the app needs? (ADR 20)

    python -I docker/try_image.py http://127.0.0.1:8000

Asks the container what a person's first minute asks of it: the page, the facts
for the starting position with Stockfish's lines, a policy that allows and one
that denies, a move from the rules bot, the search bot and Stockfish at its
weakest and strongest. It needs no key and makes no model call.

Standard library only, so it runs wherever Python does. It exits with 1 and
says what was wrong at the first thing that is.
"""

from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.request

START = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
# White to move mates with Qxf7. Each bot that looks for mate must find it.
MATE_IN_ONE = "r1bqkb1r/pppp1ppp/2n2n2/4p2Q/2B1P3/8/PPPP1PPP/RNB1K1NR w KQkq - 4 4"
PANELS = [
    "material",
    "position",
    "time",
    "checks",
    "captures",
    "attacks",
    "tactics",
    "plans",
    "strategies",
]
WAIT_SECONDS = 90


class Wrong(Exception):
    pass


def ask(base: str, path: str, body: dict | None = None, headers: dict | None = None):
    """The status and the answer, as JSON where it is JSON."""
    data = None if body is None else json.dumps(body).encode()
    sent = {"Content-Type": "application/json"} if body is not None else {}
    request = urllib.request.Request(base + path, data=data, headers=sent | (headers or {}))
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            status, text = response.status, response.read().decode()
    except urllib.error.HTTPError as error:
        status, text = error.code, error.read().decode()
    try:
        return status, json.loads(text)
    except ValueError:
        return status, text


def expect(what: str, ok: bool, found: object) -> None:
    if not ok:
        raise Wrong(f"{what}: found {found!r}")
    print(f"  ok  {what}")


def wait(base: str) -> dict:
    end = time.monotonic() + WAIT_SECONDS
    while True:
        try:
            status, health = ask(base, "/api/v1/health")
            if status == 200:
                return health
            last = f"status {status}: {health}"
        except OSError as error:
            last = str(error)
        if time.monotonic() > end:
            raise Wrong(f"the backend did not answer in {WAIT_SECONDS} seconds: {last}")
        time.sleep(1)


def bot(base: str, fen: str, opponent: str, level: int) -> dict:
    body = {"fen": fen, "history": [], "opponent": opponent, "level": level}
    status, answer = ask(base, "/api/v1/bot/move", body)
    if status != 200:
        raise Wrong(f"{opponent} level {level}: status {status}: {answer}")
    return answer


def trial(base: str) -> None:
    health = wait(base)
    expect("health answers", health.get("status") == "ok", health)
    expect("Stockfish is in the image, for analysis", health.get("stockfish") is True, health)
    expect("Stockfish is in the image, for the bot", health.get("bot_stockfish") is True, health)
    expect("the policy bundle is in the image", bool(health.get("policies")), health)

    status, page = ask(base, "/")
    expect("the page is served", status == 200 and '<div id="root">' in str(page), status)

    status, refused = ask(base, "/api/v1/health", headers={"Origin": "https://evil.example"})
    expect("another website is refused", status == 403, (status, refused))

    status, facts = ask(base, "/api/v1/facts", {"fen": START, "history": []})
    expect("the facts arrive", status == 200 and list(facts.get("panels", {})) == PANELS, facts)
    expect("the facts hold Stockfish's lines", facts.get("engine") == "ready", facts.get("engine"))

    rules = bot(base, START, "rules", 0)
    expect("a policy allows: the rules bot moves", bool(rules.get("move")), rules)
    expect("the rules bot says why", bool(rules.get("why")), rules)
    denied = bot(base, START, "rules", 3)
    expect("a policy denies: no such level", not denied.get("move") and denied.get("denied"), denied)

    for opponent, level in (("rules", 0), ("search", 2), ("stockfish", 1), ("stockfish", 8)):
        answer = bot(base, START, opponent, level)
        played = (answer.get("move") or {}).get("san")
        expect(f"{opponent} level {level} moves ({played})", bool(played), answer)
        expect(f"{opponent} level {level} is itself", not answer.get("stand_in"), answer)
    for opponent, level in (("rules", 0), ("search", 1), ("stockfish", 8)):
        answer = bot(base, MATE_IN_ONE, opponent, level)
        played = (answer.get("move") or {}).get("san")
        expect(f"{opponent} level {level} mates in one", played == "Qxf7#", answer)


def main(arguments: list[str]) -> int:
    if len(arguments) != 1:
        print(__doc__)
        return 2
    try:
        trial(arguments[0].rstrip("/"))
    except Wrong as wrong:
        print(f"FAILED  {wrong}")
        return 1
    print("The image holds what the app needs.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

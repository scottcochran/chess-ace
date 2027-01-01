"""The evaluation bars (ADR 26): what the page is given for a position."""

import asyncio

import chess
import pytest
from fastapi.testclient import TestClient

from ace.api.app import create_app
from ace.cache import Cache
from ace.engine import MISSING, Engine, EngineUnavailable, Line, Score, find_stockfish
from ace.facts import service
from ace.facts.evaluation import BARS, evaluation, result_of
from ace.providers.settings import Settings

START = chess.STARTING_FEN
needs_stockfish = pytest.mark.skipif(not find_stockfish(), reason="Stockfish is not installed")


class Made:
    """An engine that answers with lines written for the test."""

    def __init__(self, lines=(), available=True, broken=False):
        self._lines, self.available, self._broken = list(lines), available, broken
        self.asked: list[int] = []

    async def lines(self, board, count, moves=None):
        self.asked.append(count)
        if self._broken:
            raise EngineUnavailable("Stockfish stopped. It restarts with the next move.")
        return self._lines


def ask(fen, engine):
    return asyncio.run(evaluation(chess.Board(fen), engine))


def test_three_lines_are_asked_for_as_the_facts_ask():
    assert BARS == service.LINES == 3


def test_each_line_has_its_first_move_and_its_score_from_whites_side():
    engine = Made(
        [
            Line(moves=["d2d4"], score=Score(mate=3)),
            Line(moves=["e2e4", "e7e5"], score=Score(cp=31)),
            Line(moves=["g1f3"], score=Score(cp=-4)),
        ]
    )
    found = ask(START, engine)
    assert engine.asked == [3]
    assert found.engine == "ready" and found.result is None
    assert [(line.uci, line.san, line.text) for line in found.lines] == [
        ("d2d4", "d4", "mate in 3 for White"),
        ("e2e4", "e4", "+0.3"),
        ("g1f3", "Nf3", "0.0"),
    ]
    assert found.lines[1].score == Score(cp=31)


def test_the_lines_are_best_first_for_the_side_to_move():
    made = [
        Line(moves=["g1f3"], score=Score(cp=-930)),
        Line(moves=["d2d4"], score=Score(cp=-960)),
        Line(moves=["c2c3"], score=Score(cp=-930)),
    ]
    white = "r1bqk2r/pppp1ppp/2n2n2/2b1p3/2B1P3/8/PPPP1PPP/RNB1K1NR w KQkq - 0 5"
    assert [line.san for line in ask(white, Made(made)).lines] == ["Nf3", "c3", "d4"]
    replies = [
        Line(moves=["g8f6"], score=Score(cp=20)),
        Line(moves=["e7e5"], score=Score(cp=-10)),
        Line(moves=["a7a5"], score=Score(mate=4)),
    ]
    black = "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq - 0 1"
    assert [line.san for line in ask(black, Made(replies)).lines] == ["e5", "Nf6", "a5"]


def test_fewer_moves_give_fewer_lines():
    found = ask("7k/8/8/8/8/8/8/K6R b - - 0 1", Made([Line(moves=["h8g7"], score=Score(cp=500))]))
    assert [line.san for line in found.lines] == ["Kg7"]


@pytest.mark.parametrize(
    ("fen", "result"),
    [
        ("rnb1kbnr/pppp1ppp/8/4p3/6Pq/5P2/PPPPP2P/RNBQKBNR w KQkq - 1 3", "black"),
        ("R5k1/5ppp/8/8/8/8/8/K7 b - - 0 1", "white"),
        ("7k/5Q2/6K1/8/8/8/8/8 b - - 0 1", "draw"),
        ("8/8/8/4k3/8/8/8/4K3 w - - 0 1", "draw"),
        (START, None),
    ],
)
def test_a_finished_game_has_a_result_and_no_search(fen, result):
    engine = Made([Line(moves=["e2e4"], score=Score(cp=0))])
    assert result_of(chess.Board(fen)) == result
    found = ask(fen, engine)
    assert found.result == result
    if result:
        assert found.engine == "ready" and not found.lines and not engine.asked


def test_a_missing_engine_says_how_to_install_it():
    found = ask(START, Made(available=False))
    assert (found.engine, found.message, found.lines) == ("unavailable", MISSING, [])


def test_an_engine_that_stops_is_reported_and_not_raised():
    found = ask(START, Made(broken=True))
    assert found.engine == "unavailable" and found.message.startswith("Stockfish stopped")


@needs_stockfish
def test_the_route_gives_three_lines_best_first_and_a_bad_position_is_refused():
    app = create_app(engine=Engine(Cache(None)), settings=Settings({}), cache=Cache(None))
    with TestClient(app, base_url="http://127.0.0.1:8000") as api:
        found = api.post("/api/v1/positions/evaluation", json={"fen": START}).json()
        assert found["engine"] == "ready" and len(found["lines"]) == 3
        values = [Score(**line["score"]).value for line in found["lines"]]
        assert values == sorted(values, reverse=True)
        assert api.post("/api/v1/positions/evaluation", json={"fen": "abc"}).status_code == 422

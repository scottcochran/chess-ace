import asyncio
import sqlite3

import chess
import pytest

from ace.cache import Cache
from ace.engine import Engine, EngineUnavailable, Score, find_stockfish
from ace.facts.service import fact_sheet

needs_stockfish = pytest.mark.skipif(not find_stockfish(), reason="Stockfish is not installed")


async def stayed() -> bool:
    return False


def run(work, cache: Cache | None = None, path: str | None = None):
    async def inner():
        engine = Engine(cache or Cache(None), path)
        try:
            return await work(engine)
        finally:
            await engine.close()

    return asyncio.run(inner())


def test_scores():
    assert str(Score(cp=-125)) == "-1.2"
    assert str(Score(cp=-3)) == str(Score(cp=0)) == "0.0"
    assert str(Score(mate=-2)) == "mate in 2 for Black"
    ordered = [Score(mate=-1), Score(mate=-4), Score(cp=-900), Score(cp=900), Score(mate=4)]
    ordered.append(Score(mate=1))
    assert ordered == sorted(ordered, key=lambda score: score.value)


@needs_stockfish
def test_finds_mate_and_repeats_itself():
    board = chess.Board("r1bqkbnr/pppp1ppp/2n5/4p2Q/2B1P3/8/PPPP1PPP/RNB1K1NR w KQkq - 0 4")

    async def work(engine):
        return await engine.lines(board, 3)

    first = run(work)
    assert first[0].moves == ["h5f7"] and first[0].score.mate == 1
    assert run(work) == first


@needs_stockfish
def test_results_are_cached(tmp_path):
    path = tmp_path / "cache.sqlite"

    async def work(engine):
        lines = await engine.lines(chess.Board(), 1)
        engine._search = None  # A second search would now fail.
        assert await engine.lines(chess.Board(), 1) == lines

    run(work, Cache(path))
    assert sqlite3.connect(path).execute("SELECT count(*) FROM cache").fetchone() == (1,)


@needs_stockfish
def test_restarts_after_a_crash():
    async def work(engine):
        await engine.lines(chess.Board(), 1)
        engine._transport.kill()
        await asyncio.sleep(0.2)
        board = chess.Board()
        board.push_san("e4")
        return await engine.lines(board, 1)

    assert run(work)


@needs_stockfish
def test_full_sheet_with_history():
    board = chess.Board()
    history = []
    for san in ("e4", "e5", "Qh5", "Nf6"):
        history.append(board.copy())
        board.push_san(san)
    sheet = run(lambda engine: fact_sheet(board, history, engine, stayed))
    assert sheet.engine == "ready"
    texts = [f.text for f in sheet.panels["strategies"]]
    assert any(t.startswith("Over the last 4 half-moves") for t in texts)


def test_broken_engine_still_gives_facts(tmp_path):
    broken = tmp_path / "stockfish"
    broken.write_text("#!/bin/sh\nexit 1\n")
    broken.chmod(0o755)
    board = chess.Board()

    async def ask(engine):
        with pytest.raises(EngineUnavailable):
            await engine.lines(board, 1)
        return await fact_sheet(board, [], engine, stayed)

    sheet = run(ask, path=str(broken))
    assert sheet.engine == "unavailable" and sheet.engine_message
    assert sheet.panels["material"]


def test_missing_engine_says_how_to_install(monkeypatch):
    monkeypatch.setattr("ace.engine.find_stockfish", lambda: None)
    sheet = run(lambda engine: fact_sheet(chess.Board(), [], engine, stayed))
    assert sheet.engine == "unavailable"
    assert sheet.engine_message.startswith("Stockfish was not found. ")
    assert "ACE_STOCKFISH" in sheet.engine_message


@needs_stockfish
def test_stops_searching_when_the_user_moves_on():
    async def left() -> bool:
        return True

    board = chess.Board("r1bqkbnr/pppp1ppp/2n5/4p2Q/2B1P3/8/PPPP1PPP/RNB1K1NR w KQkq - 0 4")
    cache = Cache(None)
    run(lambda engine: fact_sheet(board, [], engine, left), cache)
    cache = Cache(None)
    searches = []

    async def work(engine):
        original = engine._search

        async def counted(*args):
            searches.append(args)
            return await original(*args)

        engine._search = counted
        await fact_sheet(board, [], engine, left)

    run(work, cache)
    assert len(searches) == 1

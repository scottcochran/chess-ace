import asyncio
import logging
import os
import shutil
import time
from pathlib import Path

import chess
import chess.engine
from pydantic import BaseModel, TypeAdapter

from ace import logs
from ace.cache import Cache

log = logging.getLogger(__name__)

NODES = 200_000
TIMEOUT_SECONDS = 20
MISSING = "Stockfish was not found. Install it with: brew install stockfish"
MATE_VALUE = 100_000


class Score(BaseModel):
    """An engine score from White's side, in pawns or moves to mate."""

    cp: int | None = None
    mate: int | None = None

    @property
    def value(self) -> int:
        """Centipawns for comparing scores, with mates beyond any other score."""
        if self.mate is None:
            return self.cp or 0
        return MATE_VALUE - self.mate if self.mate > 0 else -MATE_VALUE - self.mate

    def __str__(self) -> str:
        if self.mate is not None:
            return f"mate in {abs(self.mate)} for {'White' if self.mate > 0 else 'Black'}"
        text = f"{(self.cp or 0) / 100:+.1f}"
        return "0.0" if text in ("+0.0", "-0.0") else text


class Line(BaseModel):
    moves: list[str]
    score: Score


LINES = TypeAdapter(list[Line])


class EngineUnavailable(Exception):
    pass


def find_stockfish() -> str | None:
    chosen = os.environ.get("ACE_STOCKFISH")
    if chosen:
        return shutil.which(chosen)
    homebrew = Path("/opt/homebrew/bin/stockfish")
    return shutil.which("stockfish") or (str(homebrew) if homebrew.exists() else None)


class Engine:
    """Runs one Stockfish search at a time and remembers the results.

    One thread, a fixed node count and a fresh game for each search make
    results repeatable.
    """

    def __init__(self, cache: Cache, path: str | None = None) -> None:
        self._cache = cache
        self._path = path or find_stockfish()
        if self._path is None:
            log.warning(MISSING)
        self._lock = asyncio.Lock()
        self._protocol: chess.engine.Protocol | None = None
        self._transport: asyncio.SubprocessTransport | None = None
        self._name = ""

    @property
    def available(self) -> bool:
        return self._path is not None

    async def lines(
        self, board: chess.Board, count: int, moves: list[chess.Move] | None = None
    ) -> list[Line]:
        """The best lines, best first. ``moves`` limits the first move."""
        if moves == [] or not any(board.legal_moves):
            return []
        async with self._lock:
            protocol = await self._start()
            wanted = ",".join(sorted(move.uci() for move in moves)) if moves else ""
            key = f"lines|{self._name}|{NODES}|{count}|{wanted}|{board.fen()}"
            cached = self._cache.get(key)
            if cached:
                log.debug("engine: %d lines for %s came from the cache", count, board.fen())
                return LINES.validate_json(cached)
            start = time.perf_counter()
            lines = await self._search(protocol, board, count, moves)
            log.debug(
                "engine: %d lines for %s in %d ms%s",
                count,
                board.fen(),
                logs.milliseconds(start),
                f", first moves limited to {wanted}" if wanted else "",
            )
            logs.trace(log, "engine: lines %s", [line.model_dump() for line in lines])
            self._cache.put(key, LINES.dump_json(lines).decode())
            return lines

    async def _start(self) -> chess.engine.Protocol:
        if self._protocol and self._protocol.returncode.done():
            self._protocol = None
        if self._protocol is None:
            if self._path is None:
                raise EngineUnavailable(MISSING)
            try:
                async with asyncio.timeout(TIMEOUT_SECONDS):
                    self._transport, protocol = await chess.engine.popen_uci(self._path)
                    await protocol.configure({"Threads": 1, "Hash": 32})
            except (OSError, TimeoutError, chess.engine.EngineError) as error:
                self._stop()
                log.warning("Stockfish could not be started: %s", type(error).__name__)
                raise EngineUnavailable("Stockfish could not be started.") from error
            self._protocol = protocol
            self._name = protocol.id.get("name", "unknown")
            log.info("Stockfish started: %s, from %s", self._name, self._path)
        return self._protocol

    async def _search(
        self,
        protocol: chess.engine.Protocol,
        board: chess.Board,
        count: int,
        moves: list[chess.Move] | None,
    ) -> list[Line]:
        try:
            async with asyncio.timeout(TIMEOUT_SECONDS):
                infos = await protocol.analyse(
                    board.copy(stack=False),
                    chess.engine.Limit(nodes=NODES),
                    multipv=count,
                    root_moves=moves,
                    game=object(),
                )
        except (TimeoutError, chess.engine.EngineError) as error:
            self._stop()
            log.warning("Stockfish stopped during a search: %s", type(error).__name__)
            raise EngineUnavailable("Stockfish stopped. It restarts with the next move.") from error
        assert isinstance(infos, list)
        lines = []
        for info in infos:
            score = info.get("score")
            if score is None or not info.get("pv"):
                continue
            white = score.white()
            lines.append(
                Line(
                    moves=[move.uci() for move in info["pv"]],
                    score=Score(cp=white.score(), mate=white.mate()),
                )
            )
        return lines

    def _stop(self) -> None:
        if self._transport:
            self._transport.close()
        self._transport = None
        self._protocol = None

    async def close(self) -> None:
        async with self._lock:
            if self._protocol:
                try:
                    async with asyncio.timeout(2):
                        await self._protocol.quit()
                except (TimeoutError, chess.engine.EngineError):
                    pass
            self._stop()

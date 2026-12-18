import asyncio
import logging
import os
import shutil
import sys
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


def how_to_install(platform: str = sys.platform) -> str:
    """What to tell someone whose computer has no Stockfish (ADR 20)."""
    if platform == "darwin":
        return "Install it with: brew install stockfish"
    if platform.startswith("linux"):
        return "Install it with your package manager, such as: sudo apt install stockfish"
    return "Download it from https://stockfishchess.org/download/"


MISSING = f"Stockfish was not found. {how_to_install()}. Or name the program with ACE_STOCKFISH."
MATE_VALUE = 100_000
USUAL_PLACES = ("/opt/homebrew/bin/stockfish", "/usr/games/stockfish")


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
    found = shutil.which("stockfish")
    if found:
        return found
    # Homebrew's folder, and Debian's and Ubuntu's, which is not always on the PATH.
    for usual in USUAL_PLACES:
        if Path(usual).exists():
            return usual
    return None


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


BOT_SECONDS = 0.5
# Stockfish's own strength setting for each level. None is full strength (ADR 19).
ELO: dict[int, int | None] = {
    1: 1320,
    2: 1500,
    3: 1700,
    4: 1900,
    5: 2100,
    6: 2300,
    7: 2600,
    8: None,
}


class BotEngine:
    """A second Stockfish process, for the bot opponent.

    Its strength is limited to a level. That is a setting of the process, so
    the engine that works out the facts is left alone. Nothing found here is
    saved: a weakened Stockfish plays differently each time, on purpose.
    """

    def __init__(self, path: str | None = None) -> None:
        self._path = path or find_stockfish()
        self._lock = asyncio.Lock()
        self._protocol: chess.engine.Protocol | None = None
        self._transport: asyncio.SubprocessTransport | None = None

    @property
    def available(self) -> bool:
        return self._path is not None

    async def move(self, board: chess.Board, level: int) -> chess.Move:
        """The move Stockfish plays at this level."""
        async with self._lock:
            protocol = await self._start()
            start = time.perf_counter()
            try:
                async with asyncio.timeout(TIMEOUT_SECONDS):
                    await protocol.configure(self._strength(protocol, level))
                    result = await protocol.play(
                        board.copy(stack=False), chess.engine.Limit(time=BOT_SECONDS), game=object()
                    )
            except (TimeoutError, chess.engine.EngineError) as error:
                self._stop()
                log.warning("The bot's Stockfish stopped: %s", type(error).__name__)
                raise EngineUnavailable("Stockfish stopped. Try the move again.") from error
            if result.move is None:
                raise EngineUnavailable("Stockfish gave no move.")
            log.debug(
                "bot engine: level %d played %s in %d ms",
                level,
                result.move.uci(),
                logs.milliseconds(start),
            )
            return result.move

    def _strength(self, protocol: chess.engine.Protocol, level: int) -> dict[str, bool | int]:
        elo = ELO[level]
        if elo is None:
            return {"UCI_LimitStrength": False}
        option = protocol.options.get("UCI_Elo")
        if option and option.min is not None and option.max is not None:
            # An older Stockfish has a narrower range than the levels were written for.
            elo = min(max(elo, option.min), option.max)
        return {"UCI_LimitStrength": True, "UCI_Elo": elo}

    async def _start(self) -> chess.engine.Protocol:
        if self._protocol and self._protocol.returncode.done():
            self._protocol = None
        if self._protocol is None:
            if self._path is None:
                raise EngineUnavailable(MISSING)
            try:
                async with asyncio.timeout(TIMEOUT_SECONDS):
                    self._transport, protocol = await chess.engine.popen_uci(self._path)
                    await protocol.configure({"Threads": 1, "Hash": 16})
            except (OSError, TimeoutError, chess.engine.EngineError) as error:
                self._stop()
                log.warning("The bot's Stockfish could not be started: %s", type(error).__name__)
                raise EngineUnavailable("Stockfish could not be started.") from error
            self._protocol = protocol
            log.info("Stockfish started for the bot opponent, from %s", self._path)
        return self._protocol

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


def pool_size(setting: str, default: int, env: dict[str, str] | None = None) -> int:
    """How many Stockfish processes a pool holds: the setting, or the default. At least one."""
    text = (os.environ if env is None else env).get(setting, "").strip()
    if text.isdigit() and int(text) >= 1:
        return min(int(text), 64)
    if text:
        log.warning("%s was ignored: it is not a whole number above zero", setting)
    return max(1, default)


def spare_processors() -> int:
    """The processors left for analysis once one is kept for the backend and the bot."""
    return max(1, (os.cpu_count() or 2) - 1)


class _Pool[E: (Engine, BotEngine)]:
    """Several Stockfish processes, lent out one request at a time (ADR 21).

    One process serves one search, so one user's long search holds up only the
    users waiting for that process. A request waits for a free one, and gives
    it back however it ends.
    """

    def __init__(self, engines: list[E]) -> None:
        if not engines:
            raise ValueError("A pool needs at least one engine.")
        self._engines = engines
        self._free: asyncio.Queue[E] = asyncio.Queue()
        for engine in engines:
            self._free.put_nowait(engine)

    @property
    def size(self) -> int:
        return len(self._engines)

    @property
    def free(self) -> int:
        return self._free.qsize()

    @property
    def available(self) -> bool:
        return self._engines[0].available

    async def _borrow(self) -> E:
        return await self._free.get()

    def _give_back(self, engine: E) -> None:
        self._free.put_nowait(engine)

    async def close(self) -> None:
        for engine in self._engines:
            await engine.close()


class EnginePool(_Pool[Engine]):
    """The analysis engines. They share the cache, so a result found by one serves all."""

    @classmethod
    def of(cls, cache: Cache, size: int) -> "EnginePool":
        return cls([Engine(cache) for _ in range(size)])

    async def lines(
        self, board: chess.Board, count: int, moves: list[chess.Move] | None = None
    ) -> list[Line]:
        engine = await self._borrow()
        try:
            return await engine.lines(board, count, moves)
        finally:
            self._give_back(engine)


class BotPool(_Pool[BotEngine]):
    """The bot's engines. A level is set for each move, so any of them can play any level."""

    @classmethod
    def of(cls, size: int) -> "BotPool":
        return cls([BotEngine() for _ in range(size)])

    async def move(self, board: chess.Board, level: int) -> chess.Move:
        engine = await self._borrow()
        try:
            return await engine.move(board, level)
        finally:
            self._give_back(engine)

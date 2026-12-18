"""Exact results of endgames with few pieces, from files on disk or from Lichess."""

import asyncio
import logging
import os
import time
from pathlib import Path
from typing import Literal

import chess
import chess.syzygy
import httpx
from pydantic import BaseModel, Field

from ace import logs
from ace.cache import Cache

log = logging.getLogger(__name__)

URL = "https://tablebase.lichess.ovh/standard"
ONLINE_PIECES = 7
COOLDOWN_SECONDS = 60

Outcome = Literal["win", "draw", "loss"]
# What Lichess calls a result, and what it means in a game with the 50-move rule.
CATEGORIES: dict[str, tuple[Outcome, str]] = {
    "win": ("win", ""),
    "syzygy-win": ("win", ""),
    "maybe-win": ("win", "unsure"),
    "cursed-win": ("draw", "slow win"),
    "draw": ("draw", ""),
    "blessed-loss": ("draw", "slow loss"),
    "maybe-loss": ("loss", "unsure"),
    "syzygy-loss": ("loss", ""),
    "loss": ("loss", ""),
}
WDL = {2: "win", 1: "cursed-win", 0: "draw", -1: "blessed-loss", -2: "loss"}
OTHER_SIDE = {
    "win": "loss",
    "syzygy-win": "syzygy-loss",
    "maybe-win": "maybe-loss",
    "cursed-win": "blessed-loss",
    "draw": "draw",
    "blessed-loss": "cursed-win",
    "maybe-loss": "maybe-win",
    "syzygy-loss": "syzygy-win",
    "loss": "win",
}


class TableMove(BaseModel):
    san: str
    uci: str
    outcome: Outcome
    """For the side that plays the move."""
    mate: int | None = None
    """Half-moves to mate after this move, if known."""


class TableResult(BaseModel):
    """What is known for certain about a position, for the side to move."""

    outcome: Outcome
    note: Literal["", "unsure", "slow win", "slow loss"] = ""
    """The 50-move rule: it may matter, or it turns a win or loss into a draw."""
    mate: int | None = None
    """Half-moves to mate with best play, if known."""
    moves: list[TableMove] = Field(default_factory=list)


class TableView(BaseModel):
    """The result, or why there is none."""

    result: TableResult | None = None
    problem: str | None = None
    ask: bool = False
    """Only Lichess knows, and the user has not allowed asking it."""


def pieces(board: chess.Board) -> int:
    return chess.popcount(board.occupied)


class Tablebase:
    """Looks positions up, one request at a time as Lichess asks."""

    def __init__(
        self,
        cache: Cache,
        folder: str | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._cache = cache
        self._transport = transport
        self._lock = asyncio.Lock()
        self._blocked_until = 0.0
        self._local: chess.syzygy.Tablebase | None = None
        self.local_pieces = 0
        folder = folder if folder is not None else os.environ.get("ACE_SYZYGY", "")
        if folder:
            self._open(Path(folder).expanduser())

    def _open(self, folder: Path) -> None:
        if not folder.is_dir():
            log.warning("The tablebase folder %s was not found.", folder)
            return
        tables = chess.syzygy.open_tablebase(str(folder))
        sizes = [len(path.stem.replace("v", "")) for path in folder.glob("*.rtbw")]
        if not sizes:
            log.warning("The tablebase folder %s holds no .rtbw files.", folder)
            tables.close()
            return
        self._local, self.local_pieces = tables, max(sizes)

    def covers(self, board: chess.Board) -> bool:
        """Whether a position can be in a tablebase at all."""
        return (
            pieces(board) <= max(ONLINE_PIECES, self.local_pieces)
            and not board.castling_rights
            and not board.is_game_over()
        )

    def needs_permission(self, board: chess.Board, online: bool) -> bool:
        """Whether only Lichess could answer, and it may not be asked."""
        on_disk = self._local is not None and pieces(board) <= self.local_pieces
        return self.covers(board) and not online and not on_disk

    async def look_up(self, board: chess.Board, online: bool) -> TableView:
        if self._local and pieces(board) <= self.local_pieces:
            try:
                return TableView(result=self._probe(board))
            except KeyError:
                log.info("No local table for %s", board.board_fen())
        if not online:
            return TableView(ask=True)
        key = "tablebase|" + board.fen()
        saved = self._cache.get(key)
        if saved:
            log.debug("Tablebase result for %s came from the cache", board.fen())
            return TableView(result=TableResult.model_validate_json(saved))
        async with self._lock:
            view = await self._fetch(board)
        if view.result:
            self._cache.put(key, view.result.model_dump_json())
        return view

    def _probe(self, board: chess.Board) -> TableResult:
        assert self._local is not None
        outcome, note = CATEGORIES[WDL[self._local.probe_wdl(board)]]
        moves = []
        for move in board.legal_moves:
            san = board.san(move)
            board.push(move)
            try:
                if board.is_checkmate():
                    after = "loss"
                elif board.is_stalemate() or board.is_insufficient_material():
                    after = "draw"
                else:
                    after = WDL[self._local.probe_wdl(board)]
            finally:
                board.pop()
            ours = CATEGORIES[OTHER_SIDE[after]][0]
            moves.append(TableMove(san=san, uci=move.uci(), outcome=ours))
        return TableResult(outcome=outcome, note=note, moves=moves)  # type: ignore[arg-type]

    async def _fetch(self, board: chess.Board) -> TableView:
        wait = self._blocked_until - time.monotonic()
        if wait > 0:
            log.info(
                "The Lichess tablebase was not asked: it limited lookups, %d s left to wait",
                int(wait) + 1,
            )
            return TableView(
                problem=f"Lichess is limiting lookups. Try again in {int(wait) + 1} s."
            )
        log.debug("Tablebase lookup of %s", board.fen())
        start = time.perf_counter()
        try:
            async with httpx.AsyncClient(transport=self._transport, timeout=10) as client:
                response = await client.get(
                    URL,
                    params={"fen": board.fen()},
                    headers={"Accept": "application/json", "User-Agent": "ace-chess-tutor"},
                )
        except httpx.HTTPError as error:
            log.warning(
                "GET %s failed after %d ms: %s", URL, logs.milliseconds(start), type(error).__name__
            )
            return TableView(problem="The Lichess tablebase could not be reached.")
        log.log(
            logging.INFO if response.status_code == 200 else logging.WARNING,
            "GET %s %d in %d ms, %d bytes",
            URL,
            response.status_code,
            logs.milliseconds(start),
            len(response.content),
        )
        logs.trace(log, "GET %s reply: %s", URL, response.text)
        if response.status_code == 429:
            self._blocked_until = time.monotonic() + COOLDOWN_SECONDS
            return TableView(
                problem=f"Lichess is limiting lookups. Try again in {COOLDOWN_SECONDS} s."
            )
        if response.status_code != 200:
            return TableView(problem="The Lichess tablebase has no result for this position.")
        try:
            result = _read(response.json())
        except (ValueError, KeyError, TypeError):
            result = None
        if result is None:
            log.warning("The Lichess tablebase's reply could not be read")
            return TableView(problem="The Lichess tablebase has no result for this position.")
        return TableView(result=result)

    def close(self) -> None:
        if self._local:
            self._local.close()


def _read(data: dict) -> TableResult | None:
    """Lichess gives each move's result for the side that answers it."""
    if data["category"] not in CATEGORIES:
        return None
    outcome, note = CATEGORIES[data["category"]]
    moves = []
    for move in data["moves"]:
        ours = OTHER_SIDE.get(move["category"])
        if ours is None:
            return None
        mate = move.get("dtm")
        moves.append(
            TableMove(
                san=str(move["san"]),
                uci=str(move["uci"]),
                outcome=CATEGORIES[ours][0],
                mate=abs(mate) if isinstance(mate, int) and not move.get("checkmate") else None,
            )
        )
    mate = data.get("dtm")
    return TableResult(
        outcome=outcome,
        note=note,  # type: ignore[arg-type]
        mate=abs(mate) if isinstance(mate, int) and outcome != "draw" else None,
        moves=moves,
    )

"""The evaluation bars (ADR 26): Stockfish's three best lines for a position, and each one's score.

The search is the one the facts use: full strength, the same node count, three lines. So a
position whose facts were worked out costs nothing more. The page only draws what is found here.
"""

from typing import Literal

import chess
from pydantic import BaseModel

from ace.engine import MISSING, Engine, EngineUnavailable, Score

BARS = 3
"""How many lines are asked for. The facts ask for as many, so the two share one search."""


class EvaluatedLine(BaseModel):
    """One of the best lines: its first move and its score from White's side."""

    uci: str
    san: str
    score: Score
    text: str
    """The score in words, such as ``+0.8`` or ``mate in 3 for White``."""


class Evaluation(BaseModel):
    engine: Literal["ready", "unavailable"]
    message: str | None = None
    """Why there are no lines, when Stockfish is unavailable."""
    lines: list[EvaluatedLine] = []
    """Best first for the side to move. Fewer than three when it has fewer than three moves."""
    result: Literal["white", "black", "draw"] | None = None
    """Who won, when it is checkmate, stalemate or a dead draw. Then there are no lines."""


def result_of(board: chess.Board) -> Literal["white", "black", "draw"] | None:
    """How the game ended in this position, by the board alone."""
    if board.is_checkmate():
        return "black" if board.turn == chess.WHITE else "white"
    if board.is_stalemate() or board.is_insufficient_material():
        return "draw"
    return None


async def evaluation(board: chess.Board, engine: Engine) -> Evaluation:
    result = result_of(board)
    if result or not any(board.legal_moves):
        return Evaluation(engine="ready", result=result)
    if not engine.available:
        return Evaluation(engine="unavailable", message=MISSING)
    try:
        found = await engine.lines(board, BARS)
    except EngineUnavailable as error:
        return Evaluation(engine="unavailable", message=str(error))
    # Stockfish's lines can end a search a little out of order. The bars are best first.
    found = sorted(found, key=lambda line: line.score.value, reverse=board.turn == chess.WHITE)
    lines = []
    for line in found[:BARS]:
        move = chess.Move.from_uci(line.moves[0])
        lines.append(
            EvaluatedLine(
                uci=move.uci(), san=board.san(move), score=line.score, text=str(line.score)
            )
        )
    return Evaluation(engine="ready", lines=lines)

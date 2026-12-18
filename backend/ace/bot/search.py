"""The search bot's look ahead: a small minimax over material (ADR 19).

It finds, for each legal move, the material won or lost after both sides play
their best for a few half-moves, or that mate is forced. It does not choose
the move: the bot's policy does, with these results as one more thing a move
does.
"""

from dataclasses import dataclass
from typing import Literal

import chess

DEPTHS = (1, 2, 3)
VALUES = {chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3, chess.ROOK: 5, chess.QUEEN: 9}
MATE = 10_000
# How many captures in a row are followed past the depth.
CAPTURES = 6


@dataclass(frozen=True)
class Found:
    """What the search found for one move."""

    material: int
    """Points won, or lost if negative, compared with now."""
    mate: Literal["", "wins", "loses"] = ""


class Search:
    def __init__(self, board: chess.Board, depth: int) -> None:
        if depth not in DEPTHS:
            raise ValueError(f"The search has no depth {depth}.")
        self._board = board.copy(stack=False)
        self._depth = depth
        self.positions = 0

    def run(self) -> dict[str, Found]:
        """Each legal move's result, by the move in UCI form."""
        board = self._board
        now = _balance(board)
        found = {}
        for move in list(board.legal_moves):
            board.push(move)
            score = -self._best(self._depth - 1, -MATE, MATE, 1)
            board.pop()
            if score > MATE // 2:
                found[move.uci()] = Found(0, "wins")
            elif score < -MATE // 2:
                found[move.uci()] = Found(0, "loses")
            else:
                found[move.uci()] = Found(score - now)
        return found

    def _best(self, depth: int, low: int, high: int, ply: int) -> int:
        """The side to move's best score, between ``low`` and ``high``."""
        board = self._board
        if depth == 0:
            if board.is_checkmate():
                return ply - MATE
            return self._captures(low, high, CAPTURES)
        self.positions += 1
        moves = sorted(board.legal_moves, key=self._taken, reverse=True)
        if not moves:
            return ply - MATE if board.is_check() else 0
        for move in moves:
            board.push(move)
            score = -self._best(depth - 1, -high, -low, ply + 1)
            board.pop()
            low = max(low, score)
            if low >= high:
                break
        return low

    def _captures(self, low: int, high: int, left: int) -> int:
        """Past the depth, only captures are followed, and a side may decline them."""
        board = self._board
        self.positions += 1
        low = max(low, _balance(board))
        if low >= high or left == 0:
            return low
        for move in sorted(board.generate_legal_captures(), key=self._taken, reverse=True):
            board.push(move)
            score = -self._captures(-high, -low, left - 1)
            board.pop()
            low = max(low, score)
            if low >= high:
                break
        return low

    def _taken(self, move: chess.Move) -> int:
        """What a move captures, so that the biggest captures are tried first."""
        kind = self._board.piece_type_at(move.to_square)
        if kind is None:
            return 1 if self._board.is_en_passant(move) else 0
        return VALUES.get(kind, 0)


def _balance(board: chess.Board) -> int:
    """Material in points, from the side to move's view."""
    total = 0
    for kind, value in VALUES.items():
        mine = len(board.pieces(kind, board.turn))
        theirs = len(board.pieces(kind, not board.turn))
        total += value * (mine - theirs)
    return total

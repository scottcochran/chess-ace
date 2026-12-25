"""The board's visual aids (ADR 25): the enemy pieces each piece attacks, and who attacks a square.

Found by rule, with no engine and no model. The page only draws what is found here.
"""

from typing import Literal

import chess
from pydantic import BaseModel

from ace.facts.tools import SLIDERS

Side = Literal["white", "black"]


class AidArrow(BaseModel):
    """One piece attacks a piece of the other side, or would if the one piece between were gone."""

    orig: str
    dest: str
    side: Side
    """Whose piece the arrow starts from."""
    dashed: bool
    """An x-ray or a pin: exactly one piece stands in between."""


class SquareControl(BaseModel):
    """How many pieces of each side attack a square. Only squares that are attacked are listed."""

    square: str
    white: int
    black: int
    by: list[str]
    """The squares of the pieces that attack it, of both sides, in the board's order."""


class Aids(BaseModel):
    arrows: list[AidArrow]
    control: list[SquareControl]


def aids(board: chess.Board) -> Aids:
    """Both aids for a position, whoever is to move. A pinned piece's attacks count.

    An arrow ends on a piece of the other side only: what a piece defends is not drawn.
    """
    arrows = []
    for square, piece in sorted(board.piece_map().items()):
        side: Side = "white" if piece.color else "black"
        enemy = board.occupied_co[not piece.color]
        direct = list(board.attacks(square) & enemy)
        behind = [
            target
            for target in (_behind(board, square) if piece.piece_type in SLIDERS else [])
            if enemy & chess.BB_SQUARES[target]
        ]
        for targets, dashed in ((direct, False), (behind, True)):
            arrows += [
                AidArrow(
                    orig=chess.square_name(square),
                    dest=chess.square_name(target),
                    side=side,
                    dashed=dashed,
                )
                for target in targets
            ]
    control = []
    for square in chess.SQUARES:
        white = board.attackers(chess.WHITE, square)
        black = board.attackers(chess.BLACK, square)
        if white or black:
            control.append(
                SquareControl(
                    square=chess.square_name(square),
                    white=len(white),
                    black=len(black),
                    by=[chess.square_name(attacker) for attacker in white | black],
                )
            )
    return Aids(arrows=arrows, control=control)


def _behind(board: chess.Board, square: chess.Square) -> list[chess.Square]:
    """The pieces a bishop, rook or queen would reach if the one piece in its way were gone."""
    alone = chess.Board(None)
    alone.set_piece_at(square, board.piece_at(square))
    found = []
    for target in alone.attacks(square):
        if board.piece_at(target) is None:
            continue
        between = chess.SquareSet.between(square, target) & board.occupied
        if len(between) == 1:
            found.append(target)
    return found

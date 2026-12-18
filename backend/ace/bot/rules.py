"""What the bot's policy is told about a position, and how its answer is worded."""

from typing import Any

import chess

from ace.bot.search import Found

PIECES = {"p": "pawn", "n": "knight", "b": "bishop", "r": "rook", "q": "queen", "k": "king"}


def position(board: chess.Board) -> dict[str, Any]:
    """The position as the policy reads it: 64 squares from a1 to h8, and whose move it is.

    The legal moves are not part of it. The policy finds them itself (ADR 19).
    """
    rights = board.castling_xfen()
    pieces = (board.piece_at(square) for square in chess.SQUARES)
    return {
        "board": [piece.symbol() if piece else "" for piece in pieces],
        "turn": "w" if board.turn else "b",
        "castling": [] if rights == "-" else list(rights),
        "ep": -1 if board.ep_square is None else board.ep_square,
    }


def explain(
    board: chess.Board, move: chess.Move, name: str, points: int, found: Found | None
) -> str:
    """One thing a move does, in words. ``name`` is the policy's name for it."""
    if name == "mate":
        if points < 0:
            return "The search found that it is mated by force."
        after = board.copy(stack=False)
        after.push(move)
        return "It is checkmate." if after.is_checkmate() else "The search found a forced mate."
    if name == "material" and found:
        won = found.material
        if won > 0:
            return f"The search found that it wins {_points(won)} with best play."
        return f"The search found that it loses {_points(-won)} with best play."
    if name == "capture":
        taken = board.piece_at(move.to_square)
        kind = taken.symbol().lower() if taken else "p"
        return f"It captures a {PIECES[kind]}."
    return {
        "hang": "The piece can be taken where it lands.",
        "save": "It moves an attacked piece to safety.",
        "promote": "It promotes a pawn.",
        "check": "It gives check.",
        "castle": "It castles.",
        "develop": "It develops a piece.",
        "centre": "It takes a centre square.",
    }.get(name, name)


def _points(count: int) -> str:
    return "1 point" if count == 1 else f"{count} points"

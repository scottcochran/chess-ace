"""Shared chess logic and wording for the facts builders."""

import re
from collections.abc import Iterable, Iterator

import chess

VALUES = {
    chess.PAWN: 1,
    chess.KNIGHT: 3,
    chess.BISHOP: 3,
    chess.ROOK: 5,
    chess.QUEEN: 9,
    chess.KING: 0,
}
SLIDERS = (chess.BISHOP, chess.ROOK, chess.QUEEN)
# Moves that cannot be mistaken for squares: "Nf3", "exd5", "e8=Q", "O-O".
# A bare "e4" could be either, so it is left out.
MOVE = re.compile(
    r"(?<![\w-])(O-O-O|O-O|[KQRBN][a-h]?[1-8]?x?[a-h][1-8]|[a-h]x[a-h][1-8](?:=[QRBN])?|"
    r"[a-h][18]=[QRBN])(?![\w-])"
)
CENTRE = chess.SquareSet([chess.D4, chess.E4, chess.D5, chess.E5])


def side(color: chess.Color) -> str:
    return "White" if color else "Black"


def join(items: Iterable[str]) -> str:
    words = list(items)
    if len(words) < 2:
        return "".join(words)
    return f"{', '.join(words[:-1])} and {words[-1]}"


def count(number: int, noun: str) -> str:
    return f"{number} {noun}{'' if number == 1 else 's'}"


def names(squares: Iterable[chess.Square]) -> str:
    return join(chess.square_name(square) for square in squares)


def value(board: chess.Board, square: chess.Square) -> int:
    return VALUES[board.piece_type_at(square) or chess.KING]


def piece(board: chess.Board, square: chess.Square) -> str:
    """Such as "knight on f3"."""
    kind = board.piece_type_at(square)
    assert kind
    return f"{chess.piece_name(kind)} on {chess.square_name(square)}"


def relative_rank(color: chess.Color, square: chess.Square) -> int:
    """The rank from 0, counted from the side's own back rank."""
    rank = chess.square_rank(square)
    return rank if color else 7 - rank


def adjacent_files(square: chess.Square) -> list[int]:
    file = chess.square_file(square)
    return [f for f in (file - 1, file + 1) if 0 <= f <= 7]


def attackers(board: chess.Board, color: chess.Color, square: chess.Square) -> list[chess.Square]:
    """Pieces of a side that could really capture on, or defend, a square.

    Leaves out pinned pieces that cannot go there, and a king that would be
    stepping into check.
    """
    found = [a for a in board.attackers(color, square) if square in board.pin(color, a)]
    king = board.king(color)
    if king in found:
        target = board.color_at(square)
        others = [a for a in board.attackers(not color, square)]
        # A defending king recaptures after one attacker has already taken.
        allowed = 1 if target == color else 0
        if len(others) > allowed:
            found.remove(king)
    return found


def exchange(board: chess.Board, move: chess.Move) -> int:
    """Points the mover gains if all sensible captures on that square follow."""
    if board.is_en_passant(move):
        gain = VALUES[chess.PAWN]
    else:
        gain = value(board, move.to_square)
    if move.promotion:
        gain += VALUES[move.promotion] - VALUES[chess.PAWN]
    board.push(move)
    try:
        reply = _cheapest_capture(board, move.to_square)
        return gain - (max(0, exchange(board, reply)) if reply else 0)
    finally:
        board.pop()


def _cheapest_capture(board: chess.Board, square: chess.Square) -> chess.Move | None:
    def cost(move: chess.Move) -> tuple[int, int]:
        king = board.piece_type_at(move.from_square) == chess.KING
        return (100 if king else value(board, move.from_square), -(move.promotion or 0))

    captures = board.generate_legal_captures(to_mask=chess.BB_SQUARES[square])
    return min((m for m in captures if m.to_square == square), key=cost, default=None)


def if_passed(board: chess.Board) -> chess.Board | None:
    """The position with the other side to move, or None if that is impossible."""
    if board.is_check():
        return None
    passed = board.copy(stack=False)
    passed.push(chess.Move.null())
    return passed


def first_two(
    board: chess.Board, slider: chess.Square
) -> Iterator[tuple[chess.Square, chess.Square]]:
    """Each pair of pieces standing one behind the other on a slider's lines."""
    reach = board.attacks(slider)
    for front in reach & board.occupied:
        ray = chess.SquareSet.ray(slider, front)
        beyond = [s for s in ray if front in chess.SquareSet.between(slider, s)]
        beyond.sort(key=lambda s: chess.square_distance(front, s))
        behind = next((s for s in beyond if board.piece_at(s)), None)
        if behind is not None:
            yield front, behind


def is_target(
    board: chess.Board,
    attacker_value: int,
    square: chess.Square,
    front: chess.Square | None = None,
) -> bool:
    """Whether attacking this piece matters: a king, a bigger piece or a loose one.

    ``front`` is a piece in the way. It does not count as a defender, because
    the attack only arrives once it has moved.
    """
    kind = board.piece_type_at(square)
    if kind == chess.KING:
        return True
    if kind is None or kind == chess.PAWN:
        return False
    color = board.color_at(square)
    assert color is not None
    defenders = [d for d in attackers(board, color, square) if d != front]
    return VALUES[kind] > attacker_value or not defenders


def weak_squares(board: chess.Board, color: chess.Color) -> list[chess.Square]:
    """Squares in a side's camp its pawns can never guard and the enemy attacks."""
    found = []
    pawns = board.pieces(chess.PAWN, color)
    for square in chess.SQUARES:
        rank = relative_rank(color, square)
        if rank not in (2, 3) or not 2 <= chess.square_file(square) <= 5 or square in pawns:
            continue
        guards = [
            p
            for p in pawns
            if chess.square_file(p) in adjacent_files(square) and relative_rank(color, p) < rank
        ]
        used = board.color_at(square) == (not color) or board.is_attacked_by(not color, square)
        if not guards and used:
            found.append(square)
    return found


def moves_in(text: str) -> list[str]:
    """Each move a text names, once. Some models write "O-O" with special dashes."""
    return list(dict.fromkeys(MOVE.findall(re.sub("[\u2010-\u2015\u2212]", "-", text))))


def split_moves(line: list[str]) -> list[str]:
    """Split "1. e4 e5" or "... e5" into moves, however the model grouped them."""
    return re.sub(r"(\b\d+\s*)?(\.+|…)", " ", " ".join(line)).split()


def san_line(board: chess.Board, moves: list[str], limit: int = 8) -> str:
    return board.variation_san([chess.Move.from_uci(move) for move in moves[:limit]])

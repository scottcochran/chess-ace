"""Assess: Material, Position, Time."""

import chess

from ace.facts.models import Context, Fact, fact
from ace.facts.tools import (
    CENTRE,
    VALUES,
    adjacent_files,
    count,
    if_passed,
    join,
    names,
    relative_rank,
    side,
)

PIECES = (chess.QUEEN, chess.ROOK, chess.BISHOP, chess.KNIGHT, chess.PAWN)
HOME_MINORS = {
    chess.WHITE: {chess.KNIGHT: (chess.B1, chess.G1), chess.BISHOP: (chess.C1, chess.F1)},
    chess.BLACK: {chess.KNIGHT: (chess.B8, chess.G8), chess.BISHOP: (chess.C8, chess.F8)},
}


def material(context: Context) -> list[Fact]:
    board = context.board
    counts = {c: {p: len(board.pieces(p, c)) for p in PIECES} for c in chess.COLORS}
    points = {c: sum(VALUES[p] * n for p, n in counts[c].items()) for c in chess.COLORS}
    facts = []

    lead = points[chess.WHITE] - points[chess.BLACK]
    if lead:
        facts.append(fact(f"{side(lead > 0)} is ahead by {count(abs(lead), 'point')}."))
    else:
        facts.append(fact("Material is level."))
    for color in chess.COLORS:
        held = [count(n, chess.piece_name(p)) for p, n in counts[color].items() if n]
        facts.append(
            fact(f"{side(color)} has {join(held) or 'only a king'} ({points[color]} points).")
        )

    extra = {
        color: [
            count(n - counts[not color][p], chess.piece_name(p))
            for p, n in counts[color].items()
            if n > counts[not color][p]
        ]
        for color in chess.COLORS
    }
    if extra[chess.WHITE] and extra[chess.BLACK]:
        white, black = join(extra[chess.WHITE]), join(extra[chess.BLACK])
        facts.append(fact(f"Imbalance: White's extra {white} against Black's extra {black}."))

    bishops = {c: board.pieces(chess.BISHOP, c) for c in chess.COLORS}
    for color in chess.COLORS:
        if _both_colours(bishops[color]) and not _both_colours(bishops[not color]):
            facts.append(fact(f"Only {side(color)} has the bishop pair.", bishops[color]))
    if all(len(b) == 1 for b in bishops.values()):
        both = bishops[chess.WHITE] | bishops[chess.BLACK]
        if _both_colours(both):
            facts.append(fact("The bishops are on opposite colours.", both))
    return facts


def _both_colours(squares: chess.SquareSet) -> bool:
    light = chess.SquareSet(chess.BB_LIGHT_SQUARES)
    return bool(squares & light) and bool(squares - light)


def position(context: Context) -> list[Fact]:
    board = context.board
    pawns = {c: board.pieces(chess.PAWN, c) for c in chess.COLORS}
    facts = []

    reach = {}
    for color in chess.COLORS:
        attacked = chess.SquareSet()
        for square in chess.SquareSet(board.occupied_co[color]):
            attacked |= board.attacks(square)
        reach[color] = sum(relative_rank(color, s) >= 4 for s in attacked)
    facts.append(
        fact(
            f"Space: White controls {count(reach[chess.WHITE], 'square')} in Black's half; "
            f"Black controls {reach[chess.BLACK]} in White's half."
        )
    )
    for color in chess.COLORS:
        centre = pawns[color] & CENTRE
        if centre:
            facts.append(
                fact(
                    f"{side(color)} has {count(len(centre), 'pawn')} in the centre: "
                    f"{names(centre)}.",
                    centre,
                )
            )

    files = {c: {chess.square_file(p) for p in pawns[c]} for c in chess.COLORS}
    if pawns[chess.WHITE] or pawns[chess.BLACK]:
        is_open = [f for f in range(8) if f not in files[True] and f not in files[False]]
        if is_open:
            facts.append(fact(f"Open {_files(is_open)}."))
        for color in chess.COLORS:
            half = [f for f in range(8) if f not in files[color] and f in files[not color]]
            if half:
                facts.append(fact(f"{side(color)}'s half-open {_files(half)}."))

    for color in chess.COLORS:
        for label, squares in pawn_weaknesses(board, color).items():
            if squares:
                text = f"{side(color)} has {_some(label, len(squares))}: {names(squares)}."
                facts.append(fact(text, squares))

    for color in chess.COLORS:
        facts.append(_king_safety(board, color))
    return facts


def _some(label: str, number: int) -> str:
    if number > 1:
        return f"{label} pawns"
    return f"{'an' if label[0] in 'aeiou' else 'a'} {label} pawn"


def _files(files: list[int]) -> str:
    listed = join(chess.FILE_NAMES[f] for f in files)
    return f"{'file' if len(files) == 1 else 'files'}: {listed}"


def pawn_weaknesses(board: chess.Board, color: chess.Color) -> dict[str, list[chess.Square]]:
    """Passed, isolated, doubled and backward pawns. A pawn can be in several groups."""
    own = board.pieces(chess.PAWN, color)
    enemy = board.pieces(chess.PAWN, not color)
    groups: dict[str, list[chess.Square]] = {
        "passed": [],
        "isolated": [],
        "doubled": [],
        "backward": [],
    }
    for pawn in own:
        file, rank = chess.square_file(pawn), relative_rank(color, pawn)
        sides = adjacent_files(pawn)
        neighbours = [p for p in own if chess.square_file(p) in sides]
        same_file = [p for p in own if chess.square_file(p) == file and p != pawn]
        blockers = [
            p
            for p in enemy
            if chess.square_file(p) in (file, *sides) and relative_rank(color, p) > rank
        ]
        if not blockers and not any(relative_rank(color, p) > rank for p in same_file):
            groups["passed"].append(pawn)
        if same_file:
            groups["doubled"].append(pawn)
        if not neighbours:
            groups["isolated"].append(pawn)
        elif all(relative_rank(color, p) > rank for p in neighbours):
            stop = pawn + (8 if color else -8)
            if any(stop in board.attacks(p) for p in enemy):
                groups["backward"].append(pawn)
    return groups


def _king_safety(board: chess.Board, color: chess.Color) -> Fact:
    king = board.king(color)
    assert king is not None
    around = board.attacks(king)
    attacked = [s for s in around if board.is_attacked_by(not color, s)]
    text = f"{side(color)}'s king on {chess.square_name(king)}: "
    if relative_rank(color, king) <= 1:
        files = (chess.square_file(king), *adjacent_files(king))
        shield = [
            p
            for p in board.pieces(chess.PAWN, color)
            if chess.square_file(p) in files
            and 1 <= relative_rank(color, p) - relative_rank(color, king) <= 2
        ]
        text += f"{count(len(shield), 'pawn')} shielding it, and "
    text += f"{side(not color)} attacks {len(attacked)} of the {len(around)} squares around it."
    return fact(text, [king, *attacked])


def time(context: Context) -> list[Fact]:
    board = context.board
    mover = board.turn
    moves = board.legal_moves.count()
    if moves:
        facts = [fact(f"{side(mover)} is to move.")]
    else:
        facts = [fact(f"The game is over. {side(mover)} has no legal moves.")]

    for color in chess.COLORS:
        waiting = sorted(
            square
            for kind, homes in HOME_MINORS[color].items()
            for square in homes
            if board.piece_at(square) == chess.Piece(kind, color)
        )
        if waiting:
            place = "its starting square" if len(waiting) == 1 else "their starting squares"
            text = f"{side(color)} has {count(len(waiting), 'minor piece')} on {place}"
            text += f": {names(waiting)}."
            facts.append(fact(text, waiting))

    for color in chess.COLORS:
        wings = [
            wing
            for wing, has in (
                ("kingside", board.has_kingside_castling_rights(color)),
                ("queenside", board.has_queenside_castling_rights(color)),
            )
            if has
        ]
        if wings:
            facts.append(fact(f"{side(color)} may still castle {join(wings)}."))
    now = [board.san(m) for m in board.legal_moves if board.is_castling(m)]
    if now:
        facts.append(fact(f"{side(mover)} can castle now: {join(now)}."))

    text = f"Mobility: {side(mover)} has {count(moves, 'legal move')}"
    passed = if_passed(board)
    if passed:
        text += f"; {side(not mover)} would have {passed.legal_moves.count()} if it could move"
    facts.append(fact(f"{text}."))
    return facts

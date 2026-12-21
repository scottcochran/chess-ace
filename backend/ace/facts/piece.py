"""The selected piece: what it is doing in this position (ADR 22).

Every fact is found by rule or read from Stockfish's lines, as for the nine
panels. Each has a kind: material, tactical, positional or engine.
"""

import chess

from ace.facts.assess import HOME_MINORS, _king_safety, pawn_weaknesses
from ace.facts.calculate import _overloaded, _result, _threats
from ace.facts.evaluate import (
    _available_forks,
    _discoveries,
    _forks_on_board,
    _pins_and_skewers,
    is_endgame,
)
from ace.facts.models import Context, Fact, Kind, fact
from ace.facts.tools import (
    adjacent_files,
    attackers,
    count,
    exchange,
    if_passed,
    join,
    names,
    piece,
    relative_rank,
    san_line,
    side,
    value,
    weak_squares,
)

OUTPOST_RANKS = (3, 4, 5)
"""The fourth to sixth ranks, counted from the side's own back rank."""
# A bishop with this many of its own pawns on its colour, and more than half of them, is blocked.
BLOCKING_PAWNS = 3


def piece_facts(context: Context, square: chess.Square) -> list[Fact]:
    """What the piece on ``square`` is doing. Empty if no piece stands there."""
    board = context.board
    if board.piece_at(square) is None:
        return []
    groups: list[tuple[Kind, list[Fact]]] = [
        ("material", _material(board, square)),
        ("tactical", _tactical(board, square)),
        ("positional", _positional(board, square)),
        ("engine", _engine(context, square)),
    ]
    return [
        item.model_copy(update={"kind": kind}) for kind, items in groups for item in _once(items)
    ]


def _once(facts: list[Fact]) -> list[Fact]:
    return list({item.text: item for item in facts}.values())


def _own(board: chess.Board, square: chess.Square) -> str:
    """Such as "White's knight on f3"."""
    return f"{side(bool(board.color_at(square)))}'s {piece(board, square)}"


def _to_move(board: chess.Board, color: chess.Color) -> chess.Board | None:
    """The position with ``color`` to move, or None if that cannot be."""
    return board if board.turn == color else if_passed(board)


def _involving(facts: list[Fact], square: chess.Square) -> list[Fact]:
    """The facts whose squares or arrows touch a square."""
    name = chess.square_name(square)
    return [
        item
        for item in facts
        if name in item.squares or any(name in arrow for arrow in item.arrows)
    ]


def _material(board: chess.Board, square: chess.Square) -> list[Fact]:
    color = bool(board.color_at(square))
    own = _own(board, square)
    if board.piece_type_at(square) == chess.KING:
        facts = [fact(f"{own} cannot be traded: the game is lost if it is mated.", [square])]
    else:
        points = count(value(board, square), "point")
        facts = [fact(f"{own} is worth {points} by the usual count.", [square])]
    now = _to_move(board, color)
    if now is None:
        return facts
    moves = list(now.generate_legal_moves(from_mask=chess.BB_SQUARES[square]))
    reach = sorted({move.to_square for move in moves})
    when = "now" if board.turn == color else f"if {side(color)} were to move"
    if reach:
        facts.append(fact(f"It could go to {count(len(reach), 'square')} {when}.", reach))
    else:
        facts.append(fact(f"It has no legal move {when}.", [square]))
    return facts


def _tactical(board: chess.Board, square: chess.Square) -> list[Fact]:
    color = bool(board.color_at(square))
    king = board.piece_type_at(square) == chess.KING
    facts = []

    reach = board.attacks(square)
    targets = [
        s
        for s in reach & board.occupied_co[not color]
        if square in attackers(board, color, s) and board.piece_type_at(s) != chess.KING
    ]
    if targets:
        listed = join(piece(board, s) for s in targets)
        facts.append(
            fact(
                f"It attacks {side(not color)}'s {listed}.", targets, [(square, s) for s in targets]
            )
        )
    enemy_king = board.king(not color)
    if enemy_king is not None and enemy_king in reach:
        facts.append(fact(f"It gives check to {side(not color)}'s king.", [enemy_king]))

    guarded = [
        s
        for s in reach & board.occupied_co[color] & ~board.kings
        if square in attackers(board, color, s)
    ]
    if guarded:
        alone = [s for s in guarded if attackers(board, color, s) == [square]]
        shared = [s for s in guarded if s not in alone]
        if shared:
            listed = join(piece(board, s) for s in shared)
            facts.append(fact(f"It defends the {listed}, with other pieces.", shared))
        for s in alone:
            pressed = ", which is under attack" if attackers(board, not color, s) else ""
            facts.append(fact(f"It is the only defender of the {piece(board, s)}{pressed}.", [s]))

    by = attackers(board, not color, square)
    guards = attackers(board, color, square)
    if king:
        if by:
            facts.append(fact(f"It is in check from {names(by)}.", by, [(a, square) for a in by]))
    elif by:
        guard = f"defended {len(guards)}×" if guards else "undefended"
        facts.append(
            fact(
                f"It is attacked {len(by)}× (from {names(by)}) and {guard}.",
                [square],
                [(a, square) for a in by],
            )
        )
        facts.extend(_if_taken(board, square))
    elif guards:
        facts.append(fact(f"Nothing attacks it, and it is defended {len(guards)}×.", guards))
    else:
        facts.append(fact("Nothing attacks it, and nothing defends it.", [square]))

    whole_board = [
        *_pins_and_skewers(board, chess.WHITE),
        *_pins_and_skewers(board, chess.BLACK),
        *_forks_on_board(board, color),
        *_overloaded(board, color),
        *_discoveries(board),
        *_threats(board),
    ]
    facts.extend(_involving(whole_board, square))
    name = chess.square_name(square)
    facts.extend(f for f in _available_forks(board) if f.arrows and f.arrows[0][0] == name)

    if board.turn == color:
        facts.extend(_its_captures_and_checks(board, square))
    return facts


def _if_taken(board: chess.Board, square: chess.Square) -> list[Fact]:
    """What the other side gains by capturing the piece, if it could move now."""
    color = bool(board.color_at(square))
    now = _to_move(board, not color)
    if now is None:
        return []
    captures = [m for m in now.generate_legal_captures() if m.to_square == square]
    if not captures:
        return []
    best = max(captures, key=lambda move: exchange(now, move))
    points = exchange(now, best)
    san = now.san(best)
    when = "" if board.turn != color else f" if {side(not color)} could move now"
    if points > 0:
        text = f"Taking it with {san} {_result(points)} for {side(not color)}{when}."
    else:
        text = f"Taking it wins nothing: {san} {_result(points)}{when}."
    return [fact(text, [square], [(best.from_square, square)])]


def _its_captures_and_checks(board: chess.Board, square: chess.Square) -> list[Fact]:
    facts = []
    moves = list(board.generate_legal_moves(from_mask=chess.BB_SQUARES[square]))
    captures = [move for move in moves if board.is_capture(move)]
    if captures:
        listed = join(f"{board.san(m)} ({_result(exchange(board, m))})" for m in captures)
        facts.append(
            fact(f"It can capture: {listed}.", arrows=[(square, m.to_square) for m in captures])
        )
    checks = [move for move in moves if board.gives_check(move)]
    if checks:
        listed = join(board.san(move) for move in checks)
        facts.append(
            fact(f"It can give check: {listed}.", arrows=[(square, m.to_square) for m in checks])
        )
    return facts


def _positional(board: chess.Board, square: chess.Square) -> list[Fact]:
    color = bool(board.color_at(square))
    kind = board.piece_type_at(square)
    facts = []
    if kind == chess.PAWN:
        facts.extend(_pawn(board, square))
    if kind in (chess.KNIGHT, chess.BISHOP):
        facts.extend(_minor(board, square))
    if kind in (chess.ROOK, chess.QUEEN):
        facts.extend(_on_file(board, square))
    if kind == chess.KING:
        facts.append(_king_safety(board, color))
        rights = [
            wing
            for wing, has in (
                ("kingside", board.has_kingside_castling_rights(color)),
                ("queenside", board.has_queenside_castling_rights(color)),
            )
            if has
        ]
        if rights:
            facts.append(fact(f"It may still castle {join(rights)}.", [square]))

    ahead = square + (8 if color else -8)
    if (
        kind != chess.PAWN
        and 0 <= ahead < 64
        and ahead in pawn_weaknesses(board, not color)["passed"]
    ):
        facts.append(
            fact(
                f"It blocks {side(not color)}'s passed pawn on {chess.square_name(ahead)}.",
                [ahead],
            )
        )
    guarded = [s for s in weak_squares(board, color) if s in board.attacks(square)]
    if guarded:
        noun = "square" if len(guarded) == 1 else "squares"
        facts.append(
            fact(f"It guards the weak {noun} {names(guarded)} in {side(color)}'s camp.", guarded)
        )
    if kind != chess.PAWN and square in weak_squares(board, not color):
        facts.append(fact(f"It stands on a weak square in {side(not color)}'s camp.", [square]))
    return facts


def _pawn(board: chess.Board, square: chess.Square) -> list[Fact]:
    color = bool(board.color_at(square))
    facts = []
    groups = pawn_weaknesses(board, color)
    if square in groups["passed"]:
        left = 7 - relative_rank(color, square)
        facts.append(
            fact(f"It is a passed pawn, {count(left, 'square')} from promotion.", [square])
        )
    labels = [label for label in ("isolated", "doubled", "backward") if square in groups[label]]
    if labels:
        facts.append(fact(f"It is {join(labels)}.", [square]))
    king = board.king(color)
    if king is not None and relative_rank(color, king) <= 1:
        files = (chess.square_file(king), *adjacent_files(king))
        gap = relative_rank(color, square) - relative_rank(color, king)
        if chess.square_file(square) in files and 1 <= gap <= 2:
            facts.append(
                fact(f"It shields {side(color)}'s king on {chess.square_name(king)}.", [king])
            )
    return facts


def _minor(board: chess.Board, square: chess.Square) -> list[Fact]:
    color = bool(board.color_at(square))
    kind = board.piece_type_at(square)
    assert kind
    facts = []
    rank = relative_rank(color, square)
    sides = adjacent_files(square)
    own_pawns = board.pieces(chess.PAWN, color)
    held = [p for p in own_pawns if square in board.attacks(p)]
    chasers = [
        p
        for p in board.pieces(chess.PAWN, not color)
        if chess.square_file(p) in sides and relative_rank(color, p) > rank
    ]
    if rank in OUTPOST_RANKS and held and not chasers:
        facts.append(
            fact(
                f"It stands on an outpost: a pawn defends it (from {names(held)}), "
                f"and no {side(not color)} pawn can ever attack it.",
                [square, *held],
            )
        )
    if kind == chess.BISHOP:
        light = bool(chess.BB_LIGHT_SQUARES & chess.BB_SQUARES[square])
        same = [p for p in own_pawns if bool(chess.BB_LIGHT_SQUARES & chess.BB_SQUARES[p]) == light]
        colour = "light" if light else "dark"
        if len(same) >= BLOCKING_PAWNS and 2 * len(same) > len(own_pawns):
            facts.append(
                fact(
                    f"It moves on {colour} squares, and {len(same)} of {side(color)}'s "
                    f"{count(len(own_pawns), 'pawn')} stand on {colour} squares, in its way.",
                    same,
                )
            )
        else:
            facts.append(fact(f"It moves on {colour} squares.", [square]))
    if square in HOME_MINORS[color][kind] and not is_endgame(board):
        facts.append(fact("It stands on its starting square.", [square]))
    return facts


def _on_file(board: chess.Board, square: chess.Square) -> list[Fact]:
    color = bool(board.color_at(square))
    facts = []
    file = chess.square_file(square)
    on_file = chess.BB_FILES[file]
    name = chess.FILE_NAMES[file]
    if not board.pawns & on_file:
        facts.append(fact(f"It stands on the open {name}-file.", [square]))
    elif not board.pieces_mask(chess.PAWN, color) & on_file:
        facts.append(
            fact(f"It stands on the {name}-file, which is half-open for {side(color)}.", [square])
        )
    if board.piece_type_at(square) == chess.ROOK and relative_rank(color, square) == 6:
        facts.append(fact("It stands on the seventh rank.", [square]))
    return facts


def _engine(context: Context, square: chess.Square) -> list[Fact]:
    """Where Stockfish's own lines move the piece or take it."""
    board, view = context.board, context.engine
    if view is None:
        return []
    facts = []
    if view.lines:
        line = view.lines[0]
        move = chess.Move.from_uci(line.moves[0])
        shown = f"{san_line(board, line.moves, 3)} ({line.score})"
        arrow = [(move.from_square, move.to_square)]
        if move.from_square == square:
            facts.append(fact(f"Stockfish's first choice moves it: {shown}.", arrows=arrow))
        elif move.to_square == square:
            facts.append(fact(f"Stockfish's first choice takes it: {shown}.", arrows=arrow))
    passed = if_passed(board)
    if view.threat and passed:
        move = chess.Move.from_uci(view.threat.moves[0])
        shown = f"{san_line(passed, view.threat.moves, 3)} ({view.threat.score})"
        start = f"If {side(passed.turn)} could move now, Stockfish would"
        arrow = [(move.from_square, move.to_square)]
        if move.from_square == square:
            facts.append(fact(f"{start} move it: {shown}.", arrows=arrow))
        elif move.to_square == square:
            facts.append(fact(f"{start} take it: {shown}.", arrows=arrow))
    return facts

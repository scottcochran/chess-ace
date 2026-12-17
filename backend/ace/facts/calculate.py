"""Calculate: Checks, Captures, Attacks."""

import chess

from ace.facts.models import Context, Fact, fact
from ace.facts.tools import (
    attackers,
    count,
    exchange,
    if_passed,
    join,
    names,
    piece,
    san_line,
    side,
    value,
)


def _arrow(move: chess.Move) -> list[tuple[chess.Square, chess.Square]]:
    return [(move.from_square, move.to_square)]


def _result(points: int) -> str:
    if points > 0:
        return f"wins {count(points, 'point')}"
    if points < 0:
        return f"loses {count(-points, 'point')}"
    return "is an even trade"


def checking_moves(board: chess.Board) -> list[chess.Move]:
    return [move for move in board.legal_moves if board.gives_check(move)]


def checks(context: Context) -> list[Fact]:
    board = context.board
    facts = []
    if board.is_check():
        checkers = board.checkers()
        king = board.king(board.turn)
        assert king is not None
        facts.append(
            fact(
                f"{side(board.turn)} is in check from the "
                f"{join(piece(board, s) for s in checkers)}.",
                [king],
                [(s, king) for s in checkers],
            )
        )

    lines = context.engine.checks if context.engine else []
    scores = {line.moves[0]: line.score for line in lines}
    moves = checking_moves(board)
    if scores:
        best = 1 if board.turn else -1
        moves.sort(
            key=lambda m: -best * scores[m.uci()].value if m.uci() in scores else float("inf")
        )
    for move in moves:
        san = board.san(move)
        if san.endswith("#"):
            text = f"{san} is checkmate."
        elif move.uci() in scores:
            text = f"{san} gives check ({scores[move.uci()]})."
        else:
            text = f"{san} gives check."
        facts.append(fact(text, arrows=_arrow(move)))
    if not moves:
        facts.append(fact(f"{side(board.turn)} has no checks."))

    passed = if_passed(board)
    if passed:
        replies = checking_moves(passed)
        if replies:
            listed = join(passed.san(m) for m in replies)
            facts.append(
                fact(
                    f"If {side(passed.turn)} could move now, its checks would be {listed}.",
                    arrows=[(m.from_square, m.to_square) for m in replies],
                )
            )
    return facts


def captures(context: Context) -> list[Fact]:
    board = context.board
    found = [(exchange(board, move), move) for move in board.generate_legal_captures()]
    found.sort(key=lambda item: -item[0])
    if not found:
        return [fact(f"{side(board.turn)} has no captures.")]
    facts = []
    for points, move in found:
        san = board.san(move)
        where = chess.square_name(move.to_square)
        if san.endswith("#"):
            text = f"{san} is checkmate."
        else:
            text = f"{san} {_result(points)} if the captures on {where} are played out."
        facts.append(fact(text, arrows=_arrow(move)))
    return facts


def attacks(context: Context) -> list[Fact]:
    board = context.board
    facts = _threats(board)

    if context.engine and context.engine.threat:
        passed = if_passed(board)
        if passed:
            line = context.engine.threat
            move = chess.Move.from_uci(line.moves[0])
            facts.append(
                fact(
                    f"If {side(passed.turn)} could move now, Stockfish would play "
                    f"{san_line(passed, line.moves, 3)} ({line.score}).",
                    arrows=_arrow(move),
                )
            )

    attacked = []
    for square in chess.SquareSet(board.occupied & ~board.kings):
        color = board.color_at(square)
        assert color is not None
        by = attackers(board, not color, square)
        if by:
            attacked.append(
                (len(attackers(board, color, square)), -value(board, square), square, by)
            )
    for defenders, _, square, by in sorted(attacked):
        color = board.color_at(square)
        assert color is not None
        guard = f"defended {defenders}×" if defenders else "undefended"
        facts.append(
            fact(
                f"{side(color)}'s {piece(board, square)} is attacked {len(by)}× "
                f"(from {names(by)}) and {guard}.",
                [square],
                [(a, square) for a in by],
            )
        )

    quiet = {square for _, _, square, _ in attacked}
    for color in chess.COLORS:
        loose = [
            s
            for s in chess.SquareSet(board.occupied_co[color] & ~board.kings & ~board.pawns)
            if s not in quiet and not attackers(board, color, s)
        ]
        if loose:
            listed = join(piece(board, s) for s in loose)
            facts.append(fact(f"Undefended but not attacked: {side(color)}'s {listed}.", loose))
        facts.extend(_overloaded(board, color))
    return facts or [fact("No piece is attacked or undefended.")]


def _threats(board: chess.Board) -> list[Fact]:
    """Captures that would win material if the other side could move now."""
    passed = if_passed(board)
    if not passed:
        return []
    facts = []
    for move in passed.generate_legal_captures():
        points = exchange(passed, move)
        if points > 0:
            san = passed.san(move)
            result = "is checkmate" if san.endswith("#") else _result(points)
            text = f"{side(passed.turn)} threatens {san}, which {result}."
            facts.append(fact(text, arrows=_arrow(move)))
    return facts


def _overloaded(board: chess.Board, color: chess.Color) -> list[Fact]:
    duties: dict[chess.Square, list[chess.Square]] = {}
    for square in chess.SquareSet(board.occupied_co[color] & ~board.kings):
        guards = attackers(board, color, square)
        if len(guards) == 1 and attackers(board, not color, square):
            duties.setdefault(guards[0], []).append(square)
    return [
        fact(
            f"{side(color)}'s {piece(board, guard)} is the only defender of the "
            f"{join(piece(board, s) for s in guarded)}, all under attack.",
            [guard, *guarded],
        )
        for guard, guarded in duties.items()
        if len(guarded) > 1
    ]

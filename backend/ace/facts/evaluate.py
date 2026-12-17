"""Evaluate: Tactics, Plans, Strategies."""

import chess

from ace.engine import Score
from ace.facts.assess import HOME_MINORS
from ace.facts.models import Context, Fact, fact
from ace.facts.tools import (
    SLIDERS,
    VALUES,
    attackers,
    count,
    exchange,
    first_two,
    is_target,
    join,
    names,
    piece,
    relative_rank,
    san_line,
    side,
    value,
    weak_squares,
)

MAX_FORKS = 6
# A best move this far ahead of the next, in centipawns, stands out.
CLEAR_GAP = 150
# A piece reaching this few squares is worth pointing out.
MOSTLY_IDLE = 4

# Knights, bishops, rooks and queens of both sides, in pawns.
ENDGAME_POINTS = 26


def tactics(context: Context) -> list[Fact]:
    board = context.board
    facts = []
    for color in chess.COLORS:
        facts.extend(_pins_and_skewers(board, color))
    for color in chess.COLORS:
        facts.extend(_forks_on_board(board, color))
    facts.extend(_available_forks(board))
    facts.extend(_discoveries(board))

    if context.engine and context.engine.lines:
        best, *others = context.engine.lines
        move = chess.Move.from_uci(best.moves[0])
        arrow = [(move.from_square, move.to_square)]
        if best.score.mate is not None:
            text = f"Stockfish sees {best.score}: {san_line(board, best.moves, 10)}"
            facts.append(fact(text, arrows=arrow))
        elif others:
            sign = 1 if board.turn else -1
            gap = sign * (best.score.value - others[0].score.value)
            if gap >= CLEAR_GAP:
                text = (
                    f"One move stands out: {board.san(move)} ({best.score}). "
                    f"The next best scores {others[0].score}."
                )
                facts.append(fact(text, arrows=arrow))
    return facts or [fact("No pins, forks, skewers or discovered attacks were found.")]


def _pins_and_skewers(board: chess.Board, color: chess.Color) -> list[Fact]:
    """Lines where a side's slider attacks one piece with another behind it."""
    facts = []
    for slider in chess.SquareSet(board.occupied_co[color]):
        if board.piece_type_at(slider) not in SLIDERS:
            continue
        for front, behind in first_two(board, slider):
            if board.color_at(front) == color or board.color_at(behind) == color:
                continue
            own = f"{side(color)}'s {piece(board, slider)}"
            enemy = side(not color)
            front_king = board.piece_type_at(front) == chess.KING
            behind_matters = is_target(board, value(board, slider), behind, front)
            if board.piece_type_at(behind) == chess.KING:
                text = f"{own} pins the {piece(board, front)} to {enemy}'s king."
            elif not behind_matters:
                continue
            elif front_king or value(board, front) >= value(board, behind):
                if not front_king and not is_target(board, value(board, slider), front):
                    continue
                text = f"{own} skewers the {piece(board, front)} and the {piece(board, behind)}."
            else:
                text = f"{own} pins the {piece(board, front)} against the {piece(board, behind)}."
            facts.append(fact(text, [front, behind], [(slider, behind)]))
    return facts


def _targets(board: chess.Board, square: chess.Square) -> list[chess.Square]:
    color = board.color_at(square)
    assert color is not None
    worth = value(board, square)
    if board.piece_type_at(square) == chess.KING:
        worth = VALUES[chess.QUEEN]
    return [
        s
        for s in board.attacks(square) & board.occupied_co[not color]
        if is_target(board, worth, s)
    ]


def _forks_on_board(board: chess.Board, color: chess.Color) -> list[Fact]:
    facts = []
    for square in chess.SquareSet(board.occupied_co[color]):
        targets = _targets(board, square)
        if len(targets) < 2:
            continue
        by = attackers(board, not color, square)
        guarded = attackers(board, color, square)
        if by and (not guarded or min(value(board, a) for a in by) < value(board, square)):
            continue
        listed = join(piece(board, s) for s in targets)
        text = f"{side(color)}'s {piece(board, square)} attacks the {listed} at once."
        facts.append(fact(text, [square, *targets], [(square, s) for s in targets]))
    return facts


def _available_forks(board: chess.Board) -> list[Fact]:
    found = []
    for move in board.legal_moves:
        if exchange(board, move) < 0:
            continue
        san = board.san(move)
        already = len(_targets(board, move.from_square))
        board.push(move)
        targets = _targets(board, move.to_square)
        if len(targets) > max(1, already):
            worth = sum(value(board, s) or 10 for s in targets)
            listed = join(piece(board, s) for s in targets)
            arrows = [(move.from_square, move.to_square)]
            arrows += [(move.to_square, s) for s in targets]
            text = f"{san} would fork the {listed}."
            found.append((worth, fact(text, targets, arrows)))
        board.pop()
    found.sort(key=lambda item: -item[0])
    return [item for _, item in found[:MAX_FORKS]]


def _discoveries(board: chess.Board) -> list[Fact]:
    facts = []
    color = board.turn
    for slider in chess.SquareSet(board.occupied_co[color]):
        if board.piece_type_at(slider) not in SLIDERS:
            continue
        for front, behind in first_two(board, slider):
            if board.color_at(front) != color or board.color_at(behind) == color:
                continue
            if not is_target(board, value(board, slider), behind):
                continue
            line = chess.SquareSet.ray(slider, behind)
            moves = board.generate_legal_moves(from_mask=chess.BB_SQUARES[front])
            if not any(move.to_square not in line for move in moves):
                continue
            what = "check" if board.piece_type_at(behind) == chess.KING else "attack"
            text = (
                f"Moving {side(color)}'s {piece(board, front)} uncovers "
                f"{'a check' if what == 'check' else 'an attack'} from the "
                f"{piece(board, slider)} on the {piece(board, behind)}."
            )
            facts.append(fact(text, [front, behind], [(slider, behind)]))
    return facts


def plans(context: Context) -> list[Fact]:
    board = context.board
    facts = []
    if context.engine:
        for index, line in enumerate(context.engine.lines):
            move = chess.Move.from_uci(line.moves[0])
            facts.append(
                fact(
                    f"Stockfish line {index + 1} ({line.score}), moving the "
                    f"{piece(board, move.from_square)}: {san_line(board, line.moves)}",
                    arrows=[(move.from_square, move.to_square)],
                )
            )
    for color in chess.COLORS:
        weak = weak_squares(board, not color)
        if weak:
            text = (
                f"{side(color)} can aim for weak squares that {side(not color)}'s pawns "
                f"can no longer guard: {names(weak)}."
            )
            facts.append(fact(text, weak))
        for square in weak:
            if board.piece_at(square) in (
                chess.Piece(chess.KNIGHT, color),
                chess.Piece(chess.BISHOP, color),
            ):
                facts.append(
                    fact(f"{side(color)}'s {piece(board, square)} holds an outpost.", [square])
                )
    for color in chess.COLORS:
        own = board.occupied_co[color]
        pieces = chess.SquareSet(own & ~board.pawns & ~board.kings)
        if len(pieces) < 2:
            continue
        reach = {s: len(board.attacks(s) - chess.SquareSet(own)) for s in pieces}
        least = min(reach.values())
        idle = [s for s in pieces if reach[s] == least]
        if least <= MOSTLY_IDLE and len(idle) <= 3:
            verb = "is" if len(idle) == 1 else "are"
            listed = join(piece(board, s) for s in idle)
            text = (
                f"{side(color)}'s {listed} {verb} least active, reaching {count(least, 'square')}"
            )
            facts.append(fact(f"{text}{'' if len(idle) == 1 else ' each'}.", idle))
    return facts or [fact("Nothing stands out by rule. See the engine lines.")]


def strategies(context: Context) -> list[Fact]:
    board = context.board
    facts = [fact(f"This is {_phase(board)}.")]
    if context.table and context.table.result:
        # Imported here, because that module also needs this one.
        from ace.facts.reference import verdict as exact

        known = exact(board, context.table.result)
        facts.append(fact(f"{known.text} This is certain, and outranks Stockfish's score."))
    if context.engine and context.engine.lines:
        score = context.engine.lines[0].score
        if score.mate is not None:
            facts.append(fact(f"Stockfish sees a forced {score}."))
        else:
            facts.append(fact(f"Stockfish's score is {score}: {verdict(score)}."))
        if context.engine.earlier:
            plies, before = context.engine.earlier
            facts.append(fact(_trend(plies, before, score)))

    pawns = {c: board.pieces(chess.PAWN, c) for c in chess.COLORS}
    for wing, files in (("queenside", range(0, 3)), ("kingside", range(5, 8))):
        on_wing = {c: [p for p in pawns[c] if chess.square_file(p) in files] for c in chess.COLORS}
        white, black = len(on_wing[True]), len(on_wing[False])
        if white != black:
            color = white > black
            text = (
                f"{side(color)} has a {wing} pawn majority, "
                f"{max(white, black)} against {min(white, black)}."
            )
            facts.append(fact(text, on_wing[color]))
    islands = {c: _islands(pawns[c]) for c in chess.COLORS}
    if islands[True] != islands[False]:
        facts.append(
            fact(f"Pawn islands: White has {islands[True]} and Black has {islands[False]}.")
        )
    blocked = [p for p in pawns[chess.WHITE] if p + 8 in pawns[chess.BLACK]]
    if blocked:
        squares = [s for p in blocked for s in (p, p + 8)]
        verb = "pair of pawns is" if len(blocked) == 1 else "pairs of pawns are"
        facts.append(fact(f"{len(blocked)} {verb} blocked head to head.", squares))

    kings = {c: board.king(c) for c in chess.COLORS}
    files = {c: chess.square_file(k) for c, k in kings.items() if k is not None}
    at_home = all(k is not None and relative_rank(c, k) == 0 for c, k in kings.items())
    if at_home and board.queens and {files[True] <= 2, files[False] <= 2} == {True, False}:
        if max(files.values()) >= 6:
            facts.append(fact("The kings are on opposite wings.", [k for k in kings.values() if k]))
    return facts


def _piece_points(board: chess.Board) -> int:
    return sum(
        VALUES[kind] * len(board.pieces(kind, color))
        for kind in (chess.KNIGHT, chess.BISHOP, chess.ROOK, chess.QUEEN)
        for color in chess.COLORS
    )


def is_endgame(board: chess.Board) -> bool:
    return _piece_points(board) <= ENDGAME_POINTS


def _phase(board: chess.Board) -> str:
    pieces = _piece_points(board)
    at_home = sum(
        board.piece_at(square) == chess.Piece(kind, color)
        for color, kinds in HOME_MINORS.items()
        for kind, homes in kinds.items()
        for square in homes
    )
    if pieces <= ENDGAME_POINTS:
        return "an endgame"
    move = board.fullmove_number
    if (move <= 10 and at_home) or (move <= 15 and at_home >= 3):
        return "the opening"
    return "a middlegame"


def verdict(score: Score) -> str:
    size = abs(score.value)
    if size < 30:
        return "about equal"
    leader = side(score.value > 0)
    if size < 100:
        return f"{leader} is slightly better"
    if size < 250:
        return f"{leader} is clearly better"
    return f"{leader} is winning"


def _trend(plies: int, before: Score, now: Score) -> str:
    change = now.value - before.value
    span = f"Over the last {count(plies, 'half-move')} the score went from {before} to {now}"
    if abs(change) < 30:
        return f"{span}, so little has changed."
    return f"{span}, in {side(change > 0)}'s favour."


def _islands(pawns: chess.SquareSet) -> int:
    files = {chess.square_file(p) for p in pawns}
    return sum(f - 1 not in files for f in files)

"""Facts for the optional reference panels: what is already known about a position."""

import chess

from ace.facts.assess import pawn_weaknesses
from ace.facts.evaluate import is_endgame
from ace.facts.models import Context, Fact, fact
from ace.facts.tools import count, join, side
from ace.reference import openings, structures
from ace.reference.tablebase import ONLINE_PIECES, TableMove, TableResult, pieces

SHOWN_MOVES = 6
# Past this many half-moves, the opening's name is history and not worth a comment.
STILL_RECENT = 20
# A tabiya: a known position that many named lines branch from, in several directions.
TABIYA_LINES = 10
TABIYA_MOVES = 3
TABIYA_PLY = 6
NO_NAME = "This position has no name of its own, but named lines pass through it."
PIECE_WORDS = {
    chess.QUEEN: "queen",
    chess.ROOK: "rook",
    chess.BISHOP: "bishop",
    chess.KNIGHT: "knight",
    chess.PAWN: "pawn",
}


def opening(context: Context) -> list[Fact]:
    board = context.board
    here = openings.find(board)
    trail = [*context.history, board]
    # Newest first: how long ago each earlier position was, and what is known about it.
    earlier = [
        (ago, past, known)
        for ago, past in enumerate(reversed(context.history), start=1)
        if (known := openings.find(past))
    ]
    named = next(((ago, past, known) for ago, past, known in earlier if known.name), None)
    facts = []
    if here and here.name:
        facts.append(fact(f"This is the {here.title}."))
    elif named:
        ago, past, known = named
        left = "" if here else f" The game left the named lines {_ago(earlier[0][0])}."
        recent = here is not None or ago <= STILL_RECENT
        facts.append(
            fact(
                f"The last named position was the {known.title}, {_when(past)}.{left}",
                aside=not recent,
            )
        )
    elif here:
        start = "This is the starting position." if here.ply == 0 else NO_NAME
        facts.append(fact(start))
    elif len(trail) == 1:
        text = (
            "This position is not in the list of named openings. "
            "Load the whole game to see which opening it came from."
        )
        return [fact(text, aside=True)]
    else:
        return [fact("No named opening was found in this game.", aside=True)]
    if here:
        facts += _continuations(board, here)
    return facts


def _ago(plies: int) -> str:
    return "with the last move" if plies == 1 else f"{plies} half-moves ago"


def _when(board: chess.Board) -> str:
    """Such as "after Black's move 5", for the position that move led to."""
    if board.turn == chess.WHITE:
        return f"after Black's move {board.fullmove_number - 1}"
    return f"after White's move {board.fullmove_number}"


def _continuations(board: chess.Board, here: openings.Known) -> list[Fact]:
    if not here.lines:
        return [fact("No named line goes further than this position.")]
    found = []
    for move in board.legal_moves:
        san = board.san(move)
        board.push(move)
        known = openings.find(board)
        board.pop()
        if known:
            found.append((known, san, move))
    found.sort(key=lambda item: (-item[0].lines, item[1]))
    verb = "continues" if here.lines == 1 else "continue"
    facts = [fact(f"{count(here.lines, 'named line')} {verb} from here.")]
    for known, san, move in found[:SHOWN_MOVES]:
        if known.name:
            further = f", with {count(known.lines, 'named line')} beyond it" if known.lines else ""
            text = f"{san} is the {known.title}{further}."
        else:
            text = f"{san} has no name of its own, but leads to {count(known.lines, 'named line')}."
        facts.append(fact(text, arrows=[(move.from_square, move.to_square)]))
    if len(found) > SHOWN_MOVES:
        more = len(found) - SHOWN_MOVES
        verb = "stays" if more == 1 else "stay"
        facts.append(fact(f"{count(more, 'more move')} {verb} in the named lines."))
    return facts


def tabiya(context: Context) -> list[Fact]:
    board = context.board
    facts = []
    here = openings.find(board)
    branches = _branches(board, here)
    if here and branches:
        name = f"the {here.title}" if here.name else "a known position"
        text = (
            f"This is a tabiya, {name}: {count(here.lines, 'named line')} continue from here, "
            f"by {branches} different moves."
        )
        facts.append(fact(text))
    else:
        for ago, past in enumerate(reversed(context.history[-STILL_RECENT:]), start=1):
            known = openings.find(past)
            if known and _branches(past, known):
                name = f"the {known.title}" if known.name else "a known position"
                facts.append(fact(f"The game passed a tabiya, {name}, {_ago(ago)}."))
                break
    for found in structures.find(board):
        structure = found.structure
        holder, other = side(found.holder), side(not found.holder)
        facts.append(fact(found.words(structure.headline), list(found.squares)))
        facts.append(fact(f"{holder}'s usual plans: {found.words(structure.holder)}"))
        facts.append(fact(f"{other}'s usual plans: {found.words(structure.other)}"))
        for change in structure.changes:
            move = found.possible(board, change)
            if move:
                arrow = [(move.from_square, move.to_square)]
                text = found.words(change.text)
                if board.piece_at(move.from_square).color != board.turn:  # type: ignore[union-attr]
                    text = text.replace(" is possible now.", " could follow.")
                facts.append(fact(text, arrows=arrow))
    if not facts:
        return [fact("No tabiya or well-known pawn structure was recognised here.", aside=True)]
    return facts


def _branches(board: chess.Board, known: openings.Known | None) -> int:
    """How many moves stay in the named lines, or 0 if this is no tabiya."""
    if known is None or known.ply < TABIYA_PLY or known.lines < TABIYA_LINES:
        return 0
    moves = 0
    for move in board.legal_moves:
        board.push(move)
        moves += openings.find(board) is not None
        board.pop()
    return moves if moves >= TABIYA_MOVES else 0


def endgame(context: Context) -> list[Fact]:
    board = context.board
    total = pieces(board)
    if board.is_game_over():
        return [fact("The game is over.", aside=True)]
    if total > ONLINE_PIECES and not is_endgame(board):
        return [fact("This is not an endgame yet.", aside=True)]
    facts = [fact(f"This is {_kind(board)}: {_material(board)}.")]
    bishops = {color: list(board.pieces(chess.BISHOP, color)) for color in chess.COLORS}
    if all(len(found) == 1 for found in bishops.values()):
        pair = [bishops[chess.WHITE][0], bishops[chess.BLACK][0]]
        if len({(chess.square_file(b) + chess.square_rank(b)) % 2 for b in pair}) == 2:
            facts.append(fact("The bishops are on opposite colours.", pair))
    for color in (chess.WHITE, chess.BLACK):
        passed = pawn_weaknesses(board, color)["passed"]
        if passed:
            noun = "a passed pawn" if len(passed) == 1 else f"{len(passed)} passed pawns"
            facts.append(fact(f"{side(color)} has {noun}.", passed))
    return facts + _exact(context, total)


def _kind(board: chess.Board) -> str:
    kinds = {
        kind
        for kind in (chess.QUEEN, chess.ROOK, chess.BISHOP, chess.KNIGHT)
        if board.pieces(kind, chess.WHITE) or board.pieces(kind, chess.BLACK)
    }
    if not kinds:
        return "a pawn endgame"
    if kinds == {chess.ROOK}:
        return "a rook endgame"
    if kinds == {chess.QUEEN}:
        return "a queen endgame"
    if kinds <= {chess.BISHOP, chess.KNIGHT}:
        return "a minor-piece endgame"
    return "an endgame with mixed pieces"


def _material(board: chess.Board) -> str:
    def army(color: chess.Color) -> str:
        parts = ["king"]
        for kind, word in PIECE_WORDS.items():
            number = len(board.pieces(kind, color))
            if number:
                parts.append(word if number == 1 else f"{number} {word}s")
        return join(parts)

    return f"{army(chess.WHITE)} against {army(chess.BLACK)}"


def _exact(context: Context, total: int) -> list[Fact]:
    board, view = context.board, context.table
    if total > ONLINE_PIECES:
        text = (
            f"With {total} pieces on the board the exact result is not known. "
            f"Tablebases cover {ONLINE_PIECES} or fewer, kings included."
        )
        return [fact(text)]
    if board.castling_rights:
        return [fact("The exact result is not available while castling is still possible.")]
    if view is None:
        return [fact("The exact result is being looked up.")]
    if view.ask:
        text = (
            f"The exact result of positions with {ONLINE_PIECES} or fewer pieces is known. "
            "Allow lookups on Lichess, under Settings, to see it."
        )
        return [fact(text)]
    if view.result is None:
        return [fact(view.problem or "The exact result could not be looked up.")]
    return [verdict(board, view.result), *_moves(board, view.result)]


def verdict(board: chess.Board, result: TableResult) -> Fact:
    """The exact result in words."""
    mover, other = side(board.turn), side(not board.turn)
    winner = {"win": mover, "loss": other}.get(result.outcome)
    start = "The tablebase gives the exact result with best play:"
    if winner:
        text = f"{start} {winner} wins."
        if result.mate is not None:
            text += f" Mate comes in {count((result.mate + 1) // 2, 'move')}."
        if result.note == "unsure":
            loser = other if winner == mover else mover
            text += f" The win is slow, so the 50-move rule may save {loser}."
    elif result.note:
        slow = mover if result.note == "slow win" else other
        text = (
            f"{start} a draw. {slow} could force mate, "
            "but not before the 50-move rule ends the game."
        )
    else:
        text = f"{start} a draw."
    return fact(text)


def _moves(board: chess.Board, result: TableResult) -> list[Fact]:
    """Which moves keep the result, and which give something away."""
    keep = [move for move in result.moves if move.outcome == result.outcome]
    slips = [move for move in result.moves if move.outcome != result.outcome]
    if not result.moves:
        return []
    if result.outcome == "loss":
        facts = [fact("Every move loses.")]
        timed = [move for move in keep if move.mate is not None]
        if len(timed) > 1 and len({move.mate for move in timed}) > 1:
            best = max(timed, key=lambda move: move.mate or 0)
            facts.append(fact(f"{best.san} holds out longest.", arrows=[_arrow(best)]))
        return facts
    verb = "wins" if result.outcome == "win" else "holds the draw"
    plural = "win" if result.outcome == "win" else "hold the draw"
    arrows = [_arrow(move) for move in keep[:SHOWN_MOVES]]
    if not slips:
        return [fact(f"Every move {verb}.")]
    if len(keep) == 1:
        facts = [fact(f"Only {keep[0].san} {verb}.", arrows=arrows)]
    else:
        listed = _listed(keep)
        text = f"{len(keep)} of {count(len(result.moves), 'move')} {plural}: {listed}."
        facts = [fact(text, arrows=arrows)]
    draws = [move for move in slips if move.outcome == "draw"]
    losses = [move for move in slips if move.outcome == "loss"]
    if draws:
        facts.append(fact(f"These only draw: {_listed(draws)}."))
    if losses:
        facts.append(fact(f"These lose: {_listed(losses)}."))
    return facts


def _listed(moves: list[TableMove]) -> str:
    shown = [move.san for move in moves[:SHOWN_MOVES]]
    more = len(moves) - len(shown)
    return join(shown) + (f" and {more} more" if more else "")


def _arrow(move: TableMove) -> tuple[chess.Square, chess.Square]:
    parsed = chess.Move.from_uci(move.uci)
    return parsed.from_square, parsed.to_square

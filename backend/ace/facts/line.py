"""Facts about a question: the moves it names, and a line played out."""

from dataclasses import dataclass

import chess

from ace.engine import Engine, EngineUnavailable
from ace.facts.evaluate import verdict
from ace.facts.models import Fact, fact
from ace.facts.tools import MOVE, if_passed, piece, san_line, side, split_moves
from ace.games.position import outcome

MAX_MOVES = 12
# Scores this close, in centipawns, say nothing about which move is better.
SMALL_GAP = 20


@dataclass
class Lookup:
    facts: list[Fact]
    boards: list[chess.Board]
    """Each position the line went through, after the current one."""


def question_facts(board: chess.Board, question: str) -> list[Fact]:
    """Whether the moves a question names can be played now."""
    facts = [_playable(board, move) for move in dict.fromkeys(MOVE.findall(question))]
    return _numbered("question", facts)


def _playable(board: chess.Board, text: str) -> Fact:
    mover, other = side(board.turn), side(not board.turn)
    if _parse(board, text):
        return fact(f"{text} is a legal move for {mover} now.")
    if text[0] in "KQRBN" and len(text) == 3:
        square = chess.parse_square(text[1:])
        found = board.piece_at(square)
        if found and found.symbol().upper() == text[0]:
            name = chess.piece_name(found.piece_type)
            return fact(f"{side(found.color)} already has a {name} on {text[1:]}.", [square])
    passed = if_passed(board)
    if passed and _parse(passed, text):
        return fact(
            f"{text} is not a move for {mover}, who is to move. "
            f"{other} could play it if it were {other}'s turn."
        )
    why = _why_not(board, text)
    return fact(f"Neither side can play {text} in the current position.{why}")


def _why_not(board: chess.Board, text: str) -> str:
    """The reason a piece move is impossible, where there is one clear reason."""
    if not MOVE.fullmatch(text) or text[0] not in "KQRBN":
        return ""
    color, target = board.turn, chess.parse_square(text[-2:])
    kind = chess.PIECE_SYMBOLS.index(text[0].lower())
    pieces = board.pieces(kind, color)
    if len(pieces) != 1:
        return "" if pieces else f" {side(color)} has no {chess.piece_name(kind)}."
    [origin] = pieces
    mine = f"{side(color)}'s {piece(board, origin)}"
    if board.color_at(target) == color:
        return f" {side(color)}'s own {piece(board, target)} is there."
    if board.is_pseudo_legal(chess.Move(origin, target)):
        return f" It would leave {side(color)}'s king in check."
    empty = chess.Board(None)
    empty.set_piece_at(origin, chess.Piece(kind, color))
    if target not in empty.attacks(origin):
        return f" {mine} does not move that way."
    blockers = [s for s in chess.SquareSet.between(origin, target) if board.piece_at(s)]
    if not blockers:
        return ""
    nearest = min(blockers, key=lambda s: chess.square_distance(origin, s))
    owner = side(bool(board.color_at(nearest)))
    return f" {mine} is blocked by {owner}'s {piece(board, nearest)}."


async def look_up(board: chess.Board, moves: list[str], engine: Engine) -> Lookup:
    """Play a line from the current position and ask Stockfish about the result."""
    sans = split_moves(moves)[:MAX_MOVES]
    after, played, boards = board.copy(stack=False), [], []
    for san in sans:
        move = _parse(after, san)
        if move is None:
            where = f"After {board.variation_san(played)}," if played else "In this position,"
            # Cut short, because the text comes from the model.
            problem = f"{where} {side(after.turn)} cannot play {san[:10]}."
            problem += f"{_why_not(after, san.rstrip('+#'))} Nothing was analyzed."
            return Lookup(_numbered("line", [fact(problem)]), boards)
        after.push(move)
        played.append(move)
        boards.append(after.copy(stack=False))
    if not played:
        return Lookup(_numbered("line", [fact("No moves were given to look up.")]), [])

    line = board.variation_san(played)
    arrows = [(played[0].from_square, played[0].to_square)]
    ended = outcome(after)
    if ended:
        return Lookup(_numbered("line", [fact(f"After {line}: {ended}", arrows=arrows)]), boards)
    try:
        facts = await _scored(board, after, line, played, engine)
    except EngineUnavailable as error:
        facts = [fact(f"{line} can be played, but it has no score. {error}", arrows=arrows)]
    return Lookup(_numbered("line", facts), boards)


async def _scored(
    board: chess.Board, after: chess.Board, line: str, played: list[chess.Move], engine: Engine
) -> list[Fact]:
    first = played[0]
    best = (await engine.lines(after, 1))[0]
    facts = [
        fact(
            f"After {line}, Stockfish's score is {best.score}: {verdict(best.score)}.",
            arrows=[(first.from_square, first.to_square)],
        ),
        fact(f"Best play then continues {san_line(after, best.moves)}."),
    ]
    choice = (await engine.lines(board, 3))[0]
    move = chess.Move.from_uci(choice.moves[0])
    if move == first:
        facts.append(fact(f"{board.san(move)} is Stockfish's first choice in this position."))
    else:
        text = f"Stockfish's first choice in this position is {board.san(move)} ({choice.score})."
        if len(played) == 1 and abs(choice.score.value - best.score.value) < SMALL_GAP:
            text += " The difference between the two moves is too small to matter."
        facts.append(fact(text))
    return facts


def _parse(board: chess.Board, san: str) -> chess.Move | None:
    try:
        return board.parse_san(san) or None
    except ValueError:
        return None


def _numbered(topic: str, facts: list[Fact]) -> list[Fact]:
    return [f.model_copy(update={"id": f"{topic}.{n}"}) for n, f in enumerate(facts, start=1)]

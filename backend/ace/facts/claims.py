"""What a chat reply claims about the position, and whether it is so (ADR 24).

Two things are read. ``claims_in`` finds a few shapes of claim in the reply's
prose: a piece on a square, a move called possible or impossible, check and
mate, who is ahead in material, who stands better. ``read_working`` reads the
hidden line the model ends its reply with, such as
``[%ace attacks g5f7, pinned f6, illegal Qxf7]``, and ``unbacked`` finds the
sentences that speak of an attack, a defence or a pin with nothing to back them.

Nothing here decides. Each claim and mark is given as true or not to the chat
agent's policy, which allows the reply or does not.

Only English is read, and only what these patterns find. A sentence that
supposes ("after Nf3", "if the knight were") or denies is left unread.
"""

import re
from dataclasses import dataclass

import chess

from ace.facts.models import Fact
from ace.facts.tools import VALUES, if_passed, side

MAX_SHOWN = 80
"""The most characters of a sentence that go into a reason."""

SAN = (
    r"(O-O-O|O-O|[KQRBN][a-h]?[1-8]?x?[a-h][1-8]|[a-h]x[a-h][1-8](?:=[QRBN])?|"
    r"[a-h][18]=[QRBN])[+#]?"
)
SQUARE = re.compile(r"(?<![\w-])[a-h][1-8](?![\w-])|(?<=[KQRBNx])[a-h][1-8](?![\w-])")
KINDS = {
    "king": chess.KING,
    "queen": chess.QUEEN,
    "rook": chess.ROOK,
    "bishop": chess.BISHOP,
    "knight": chess.KNIGHT,
    "pawn": chess.PAWN,
}
KIND = "|".join(KINDS)
SIDE = r"(white|black)"
# Before a claim in its sentence, these make it a supposition, and this a denial.
SUPPOSES = re.compile(
    r"\b(?:if|after|once|would|could|should|unless|suppose|imagine|might|then|when|later|will)\b",
    re.IGNORECASE,
)
DENIES = re.compile(
    r"\b(?:no|not|nothing|never|none|neither|nor|without|cannot)\b|n['’]t\b", re.IGNORECASE
)

PIECE_ON = re.compile(
    rf"\b(?:(?:the\s+)?{SIDE}(?:['’]s)?|the|your|my|their|its|that|this)\s+"
    rf"({KIND})\s+(?:(?:is|sits|stands|sitting|standing)\s+)?on\s+([a-h][1-8])\b",
    re.IGNORECASE,
)
CANNOT = re.compile(
    r"\b(?:cannot|can['’]t|can\s+not|could\s+not|couldn['’]t|unable\s+to|not\s+able\s+to|"
    r"not\s+allowed\s+to)\s+(?:legally\s+)?(?:play|move|castle|capture|take|recapture|go)\s+"
    rf"(?:with\s+)?{SAN}",
    re.IGNORECASE,
)
IS_ILLEGAL = re.compile(
    rf"{SAN}\s+(?:is|would\s+be)\s+(?:an?\s+)?(?:illegal|impossible|unavailable|"
    r"not\s+(?:a\s+)?(?:legal|possible|allowed|playable))\b|"
    rf"{SAN}\s+isn['’]t\s+(?:a\s+)?(?:legal|possible|allowed|playable)\b",
)
IS_LEGAL = re.compile(
    rf"{SAN}\s+is\s+(?:(?:a|perfectly|fully|completely|indeed|still)\s+)*"
    r"(?:legal|possible|playable|allowed|available)\b"
)
MOVE_CHECKS = re.compile(
    rf"{SAN}\s+(?:(?:is|delivers|gives)\s+(?:a\s+)?(checkmate|mate|check)\b(?!\s+in\b)|"
    r"(checkmates|mates)\b)"
)
IN_CHECK = re.compile(rf"\b{SIDE}(?:['’]s\s+king)?\s+is\s+(not\s+)?in\s+check\b", re.IGNORECASE)
IS_OVER = re.compile(r"\b(?:this|it|the\s+position)\s+is\s+(checkmate|stalemate)\b", re.IGNORECASE)
AMOUNT = r"(?:(?:an?|one|two|three|four|five|\d+)\s+)?"
THING = r"(pawn|knight|bishop|rook|queen|piece|point)s?"
MATERIAL = (
    re.compile(
        rf"\b{SIDE}\s+is\s+(?:now\s+|currently\s+|already\s+|still\s+)?(up|ahead|down|behind)\s+"
        rf"(?:by\s+)?{AMOUNT}{THING}\b",
        re.IGNORECASE,
    ),
    re.compile(
        rf"\b{SIDE}\s+is\s+(?:now\s+|currently\s+|already\s+|still\s+)?{AMOUNT}{THING}\s+"
        r"(up|ahead|down|behind)\b",
        re.IGNORECASE,
    ),
    re.compile(
        rf"\b{SIDE}\s+is\s+(?:now\s+|currently\s+|already\s+|still\s+)?(up|ahead|down|behind)\s+"
        r"(?:in\s+|on\s+)?(material)\b",
        re.IGNORECASE,
    ),
    re.compile(rf"\b{SIDE}\s+has\s+(an?\s+extra)\s+{THING}\b", re.IGNORECASE),
)
MATERIAL_EVEN = re.compile(
    r"\bmaterial\s+is\s+(?:still\s+|now\s+)?(?:equal|even|level|balanced)\b", re.IGNORECASE
)
DEGREE = (
    r"(?:(?:clearly|much|slightly|a\s+little|a\s+bit|somewhat|far|significantly|completely|"
    r"totally|already|now|still)\s+)*"
)
BETTER = re.compile(rf"\b{SIDE}\s+is\s+{DEGREE}(better|winning|worse|losing|lost)\b", re.IGNORECASE)
ADVANTAGE = re.compile(
    rf"\b{SIDE}\s+has\s+(?:a|an|the)\s+(?:(?:clear|slight|small|big|large|decisive|winning)\s+)*"
    r"(?:advantage|edge|upper\s+hand)\b",
    re.IGNORECASE,
)
EQUAL = re.compile(
    r"\b(?:the\s+)?(?:position|game)\s+is\s+(?:(?:about|roughly|approximately|nearly|still)\s+)*"
    r"(?:equal|level|balanced|even)\b",
    re.IGNORECASE,
)
# How the facts word Stockfish's view (ace.facts.evaluate.verdict).
FACT_LEADER = re.compile(r"\b(White|Black) is (?:slightly better|clearly better|winning)\b")
FACT_EQUAL = "about equal"

RELATIONS = {
    "attacks": re.compile(
        r"\battack(?:s|ed)\b|\battacking\b(?!\s+(?:chances?|play|position|prospects|ideas?|"
        r"potential|game|moves?|plans?|setup|style))",
        re.IGNORECASE,
    ),
    "defends": re.compile(r"\b(?:defend|protect|guard)(?:s|ed|ing)\b", re.IGNORECASE),
    "pinned": re.compile(r"\bpin(?:s|ned|ning)?\b", re.IGNORECASE),
    "hangs": re.compile(r"\bhang(?:s|ing)\b|\bundefended\b|\bunprotected\b|\ben\s+prise\b", re.I),
}
WORKING = re.compile(r"\[%ace\s+([^\]]*)")
ARROW = re.compile(r"(attacks|defends)\s+([a-h][1-8])-?([a-h][1-8])")
ONE = re.compile(r"(pinned|hangs)\s+([a-h][1-8])")
PLAYED = re.compile(rf"(legal|illegal)\s+({SAN}|[a-h][1-8](?:=[QRBN])?[+#]?)")


@dataclass(frozen=True)
class Claim:
    """Something the prose says, in a few words, and whether it is so."""

    text: str
    holds: bool


@dataclass(frozen=True)
class Worked:
    """One mark of the model's working, which may not be a real one."""

    text: str
    kind: str = ""
    squares: tuple[str, ...] = ()
    move: str = ""

    @property
    def valid(self) -> bool:
        return self.kind != ""


def sentences(text: str) -> list[str]:
    """The text's sentences. "1. e4" does not end one."""
    parts = re.split(r"(?<!\d\.)(?<=[.!?])\s+|\n+", text)
    return [part.strip() for part in parts if part.strip()]


def read_working(reply: str) -> list[Worked]:
    """The marks of ``[%ace ...]``, each once, in the order written."""
    marks: dict[str, Worked] = {}
    for items in WORKING.findall(reply):
        for item in re.split(r"\s*[,;]\s*", items.strip()):
            if not item:
                continue
            if found := ARROW.fullmatch(item):
                kind, a, b = found.groups()
                mark = Worked(f"{kind} {a}{b}", kind, (a, b))
            elif found := ONE.fullmatch(item):
                mark = Worked(item, found.group(1), (found.group(2),))
            elif found := PLAYED.fullmatch(item):
                mark = Worked(item, found.group(1), move=found.group(2).rstrip("+#"))
            else:
                # Cut short, because it goes into a message for the user.
                mark = Worked(item[:20])
            marks.setdefault(mark.text, mark)
    return list(marks.values())


def is_legal(board: chess.Board, san: str) -> bool:
    try:
        board.parse_san(san.rstrip("+#"))
    except ValueError:
        return False
    return True


def working_holds(mark: Worked, boards: list[chess.Board], facts: list[Fact]) -> bool:
    """Whether a mark is so, on the board or in a position that was looked up.

    A move called illegal is judged on the board alone: ``boards[0]``.
    """
    if mark.kind == "illegal":
        return not is_legal(boards[0], mark.move)
    if mark.kind == "legal":
        return any(is_legal(board, mark.move) for board in _either_to_move(boards))
    squares = [chess.parse_square(name) for name in mark.squares]
    if mark.kind == "attacks" and mark.squares in {tuple(a) for f in facts for a in f.arrows}:
        return True
    if mark.kind in RELATIONS and _fact_says(mark.kind, set(mark.squares), facts):
        return True
    return any(_related(board, mark.kind, squares) for board in boards)


def _related(board: chess.Board, kind: str, squares: list[chess.Square]) -> bool:
    first = squares[0]
    color = board.color_at(first)
    if color is None:
        return False
    if kind == "pinned":
        return board.is_pinned(color, first)
    if kind == "hangs":
        return (
            board.piece_type_at(first) != chess.KING
            and board.is_attacked_by(not color, first)
            and not board.is_attacked_by(color, first)
        )
    second = squares[1]
    if second not in board.attacks(first):
        return False
    if kind == "defends":
        return board.color_at(second) == color
    return board.color_at(second) != color


def _fact_says(kind: str, squares: set[str], facts: list[Fact]) -> bool:
    """Whether a fact speaks of this relation and marks every one of these squares."""
    return any(
        RELATIONS[kind].search(fact.text)
        and squares <= set(fact.squares) | {s for arrow in fact.arrows for s in arrow}
        for fact in facts
    )


def _either_to_move(boards: list[chess.Board]) -> list[chess.Board]:
    passed = if_passed(boards[0])
    return boards + ([passed] if passed else [])


def claims_in(text: str, boards: list[chess.Board], facts: list[Fact]) -> list[Claim]:
    """Each claim the prose makes that these patterns read, once, with whether it is so."""
    found: dict[str, bool] = {}
    for sentence in sentences(text):
        for said, holds in _claims(sentence, boards, facts):
            found[said] = found.get(said, True) and holds
    return [Claim(said, holds) for said, holds in found.items()]


def _claims(sentence: str, boards: list[chess.Board], facts: list[Fact]):  # noqa: C901
    now, anywhere = boards[0], _either_to_move(boards)
    supposed = _before(SUPPOSES, sentence)

    for match in PIECE_ON.finditer(sentence):
        if supposed(match) or _before(DENIES, sentence)(match):
            continue
        whose, kind, square = (group and group.lower() for group in match.groups())
        owner = f"{whose.capitalize()}'s" if whose else "the"
        yield f"{owner} {kind} on {square}", any(_stands(b, whose, kind, square) for b in boards)

    for pattern, possible in ((CANNOT, False), (IS_ILLEGAL, False), (IS_LEGAL, True)):
        for match in pattern.finditer(sentence):
            if supposed(match):
                continue
            move = next(group for group in match.groups() if group)
            word = "possible" if possible else "not possible"
            yield f"{move} is {word}", is_legal(now, move) == possible

    for match in MOVE_CHECKS.finditer(sentence):
        move, what = match.group(1), (match.group(2) or match.group(3)).lower()
        mate = "mate" in what
        said = f"{move} is {'checkmate' if mate else 'check'}"
        yield said, any(_gives(board, move, mate) for board in anywhere)

    for match in IN_CHECK.finditer(sentence):
        if supposed(match):
            continue
        whose, denied = match.group(1).capitalize(), bool(match.group(2))
        color = whose == "White"
        if denied:
            yield f"{whose} is not in check", not (now.turn == color and now.is_check())
        else:
            yield f"{whose} is in check", any(b.turn == color and b.is_check() for b in boards)

    for match in IS_OVER.finditer(sentence):
        if supposed(match):
            continue
        what = match.group(1).lower()
        ended = chess.Board.is_checkmate if what == "checkmate" else chess.Board.is_stalemate
        yield f"the position is {what}", any(ended(board) for board in boards)

    for pattern in MATERIAL:
        for match in pattern.finditer(sentence):
            if supposed(match):
                continue
            whose, first, second = match.groups()
            words = {first.lower(), second.lower()}
            thing = next(w for w in words if w in {*KINDS, "piece", "point", "material"})
            ahead = not words & {"down", "behind"}
            color = whose.lower() == "white"
            said = f"{side(color)} is {'ahead' if ahead else 'behind'} in {_plural(thing)}"
            yield (
                said,
                any(_lead(board, color, thing) * (1 if ahead else -1) > 0 for board in boards),
            )
    if (match := MATERIAL_EVEN.search(sentence)) and not supposed(match):
        yield "material is equal", any(_lead(board, True, "material") == 0 for board in boards)

    stated = {name for fact in facts for name in FACT_LEADER.findall(fact.text)}
    for match in BETTER.finditer(sentence):
        if supposed(match):
            continue
        whose, word = match.group(1).capitalize(), match.group(2).lower()
        leads = word in {"better", "winning"}
        leader = whose if leads else side(whose != "White")
        yield f"{whose} is {word}", leader in stated
    for match in ADVANTAGE.finditer(sentence):
        if not supposed(match):
            whose = match.group(1).capitalize()
            yield f"{whose} has the advantage", whose in stated
    if (match := EQUAL.search(sentence)) and not supposed(match):
        yield "the position is equal", any(FACT_EQUAL in fact.text for fact in facts)


def _before(pattern: re.Pattern[str], sentence: str):
    """Whether the pattern is found in the sentence before a match starts."""
    return lambda match: pattern.search(sentence, 0, match.start()) is not None


def _stands(board: chess.Board, whose: str | None, kind: str, square: str) -> bool:
    piece = board.piece_at(chess.parse_square(square))
    if piece is None or piece.piece_type != KINDS[kind]:
        return False
    return whose is None or piece.color == (whose == "white")


def _gives(board: chess.Board, san: str, mate: bool) -> bool:
    try:
        move = board.parse_san(san.rstrip("+#"))
    except ValueError:
        return False
    after = board.copy(stack=False)
    after.push(move)
    return after.is_checkmate() if mate else after.is_check()


def _lead(board: chess.Board, color: chess.Color, thing: str) -> int:
    """How far a side is ahead in a kind of piece, in pieces, or in points."""

    def have(who: chess.Color) -> int:
        if thing in KINDS:
            return len(board.pieces(KINDS[thing], who))
        if thing == "piece":
            return len(chess.SquareSet(board.occupied_co[who] & ~board.pawns & ~board.kings))
        return sum(VALUES[p.piece_type] for p in board.piece_map().values() if p.color == who)

    return have(color) - have(not color)


def _plural(thing: str) -> str:
    return thing if thing == "material" else f"{thing}s"


def unbacked(
    text: str, working: list[Worked], boards: list[chess.Board], facts: list[Fact]
) -> list[str]:
    """Sentences that speak of an attack, a defence, a pin or a piece left hanging, backed by
    no true mark of that kind about a piece they name, and by no fact that says the same."""
    found = []
    for sentence in sentences(text):
        squares = set(SQUARE.findall(sentence))
        kinds = {kind for kind in KINDS if re.search(rf"\b{kind}s?\b", sentence, re.IGNORECASE)}
        if not squares and not kinds:
            continue
        for relation, pattern in RELATIONS.items():
            match = pattern.search(sentence)
            if not match or _before(SUPPOSES, sentence)(match) or DENIES.search(sentence):
                continue
            marks = [m for m in working if m.kind == relation and working_holds(m, boards, facts)]
            if any(_names(sentence, squares, kinds, mark, boards) for mark in marks):
                continue
            if any(_same(pattern, squares, kinds, fact) for fact in facts):
                continue
            cut = sentence if len(sentence) <= MAX_SHOWN else sentence[: MAX_SHOWN - 1] + "…"
            found.append(cut)
            break
    return found


def _names(
    sentence: str, squares: set[str], kinds: set[str], mark: Worked, boards: list[chess.Board]
) -> bool:
    """Whether a sentence names a piece of this mark, by its square or by its kind."""
    if squares & set(mark.squares):
        return True
    for board in boards:
        for name in mark.squares:
            kind = board.piece_type_at(chess.parse_square(name))
            if kind and chess.piece_name(kind) in kinds:
                return True
    return False


def _same(pattern: re.Pattern[str], squares: set[str], kinds: set[str], fact: Fact) -> bool:
    """Whether a fact speaks of the same relation about a square or a kind of piece named."""
    if not pattern.search(fact.text):
        return False
    marked = set(fact.squares) | {s for arrow in fact.arrows for s in arrow}
    marked |= set(SQUARE.findall(fact.text))
    if squares:
        return bool(squares & marked)
    return any(re.search(rf"\b{kind}s?\b", fact.text, re.IGNORECASE) for kind in kinds)

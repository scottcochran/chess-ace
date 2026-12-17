"""Squares and arrows on the board: what they show, and those a reply draws."""

import re
from typing import Literal

import chess
from pydantic import BaseModel, Field

from ace.facts.models import Fact, fact
from ace.facts.tools import if_passed, piece, side

MAX_SHOWN = 20
"""The most marks a question can bring along."""

WHO = {
    "player": ("The player marked", "The player drew"),
    "facts": ("The app's facts mark", "The app's facts show"),
    "tutor": ("You marked", "You drew"),
}
NOTATION = re.compile(r"\[%[^\]]*(?:\]|$)")
DRAWING = re.compile(r"\[%(?:csl|cal)\s+([^\]]*)")


class Mark(BaseModel):
    """A square, or an arrow if it has a ``dest``."""

    orig: str = Field(pattern=r"^[a-h][1-8]$")
    dest: str | None = Field(default=None, pattern=r"^[a-h][1-8]$")
    source: Literal["player", "facts", "tutor"]


class Drawn(BaseModel):
    """A mark as a model wrote it, which may not be a real one."""

    text: str
    orig: str = ""
    dest: str | None = None

    @property
    def valid(self) -> bool:
        return self.orig != ""


def board_facts(board: chess.Board, marks: list[Mark]) -> list[Fact]:
    """Put each mark into words, so that the model never has to read the board."""
    facts = []
    for mark in marks:
        square, arrow = WHO[mark.source]
        orig = chess.parse_square(mark.orig)
        if mark.dest is None:
            what = f"{_owner(board, orig)} is there." if board.piece_at(orig) else "It is empty."
            facts.append(fact(f"{square} the square {mark.orig}. {what}", [orig]))
            continue
        dest = chess.parse_square(mark.dest)
        meaning = _meaning(board, orig, dest)
        text = f"{arrow} an arrow from {mark.orig} to {mark.dest}. {meaning}"
        facts.append(fact(text, arrows=[(orig, dest)]))
    return [item.model_copy(update={"id": f"board.{n}"}) for n, item in enumerate(facts, start=1)]


def _owner(board: chess.Board, square: chess.Square) -> str:
    return f"{side(bool(board.color_at(square)))}'s {piece(board, square)}"


def _meaning(board: chess.Board, orig: chess.Square, dest: chess.Square) -> str:
    if not board.piece_at(orig):
        return f"There is no piece on {chess.square_name(orig)}."
    color = bool(board.color_at(orig))
    mover = _owner(board, orig)
    parts = []
    if dest in board.attacks(orig) and board.piece_at(dest):
        verb = "defends" if board.color_at(dest) == color else "attacks"
        parts.append(f"{mover} {verb} {_owner(board, dest)}.")
    now = _move(board, orig, dest)
    if now:
        parts.append(f"{side(color)} can play {board.san(now)} now.")
    elif (
        color != board.turn
        and (passed := if_passed(board))
        and (later := _move(passed, orig, dest))
    ):
        parts.append(f"{side(color)} could play {passed.san(later)} if it were to move.")
    elif dest not in board.pin(color, orig):
        parts.append("It is pinned to its king, so it cannot go there.")
    return " ".join(parts) or f"{mover} cannot go to {chess.square_name(dest)}."


def _move(board: chess.Board, orig: chess.Square, dest: chess.Square) -> chess.Move | None:
    found = [m for m in board.legal_moves if (m.from_square, m.to_square) == (orig, dest)]
    return found[0] if found else None


def is_possible(board: chess.Board, orig: str, dest: str) -> bool:
    """Whether an arrow is a move either side could make, or an attack or defence."""
    start, end = chess.parse_square(orig), chess.parse_square(dest)
    if not board.piece_at(start):
        return False
    if end in board.attacks(start) or _move(board, start, end):
        return True
    passed = if_passed(board)
    return passed is not None and _move(passed, start, end) is not None


def read_drawing(reply: str) -> tuple[str, list[Drawn]]:
    """Split a reply into its text and the marks written in PGN's notation.

    ``[%csl Ge5][%cal Gf3e5]`` marks e5 and draws an arrow. The colour letter
    is accepted but not used, because the app colours marks by who drew them.
    """
    marks: dict[str, Drawn] = {}
    for items in DRAWING.findall(reply):
        for item in re.split(r"[\s,;]+", items.strip()):
            found = re.fullmatch(r"[A-Z]?([a-h][1-8])(?:-?([a-h][1-8]))?", item)
            if not item:
                continue
            if not found or found.group(1) == found.group(2):
                # Cut short, because it goes into a message for the user.
                marks[item] = Drawn(text=item[:10])
                continue
            orig, dest = found.groups()
            name = f"{orig}-{dest}" if dest else orig
            marks[name] = Drawn(text=name, orig=orig, dest=dest)
    text = NOTATION.sub("", reply)
    return re.sub(r"[ \t]+(?=\n|$)", "", text).strip(), list(marks.values())

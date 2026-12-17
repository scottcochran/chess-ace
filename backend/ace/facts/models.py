from dataclasses import dataclass, field
from typing import Literal

import chess
from pydantic import BaseModel, Field

from ace.engine import Line, Score


class Fact(BaseModel):
    """One checked statement. Highlights are plain squares and arrows."""

    id: str = ""
    text: str
    squares: list[str] = Field(default_factory=list)
    arrows: list[tuple[str, str]] = Field(default_factory=list)


class FactSheet(BaseModel):
    panels: dict[str, list[Fact]]
    engine: Literal["ready", "pending", "unavailable"]
    engine_message: str | None = None


@dataclass
class EngineView:
    """What Stockfish says about a position."""

    lines: list[Line] = field(default_factory=list)
    checks: list[Line] = field(default_factory=list)
    threat: Line | None = None
    """The other side's best line if it could move now."""
    earlier: tuple[int, Score] | None = None
    """How many plies ago, and the score then."""


@dataclass
class Context:
    board: chess.Board
    engine: EngineView | None = None


def fact(
    text: str,
    squares: list[chess.Square] | chess.SquareSet | None = None,
    arrows: list[tuple[chess.Square, chess.Square]] | None = None,
) -> Fact:
    return Fact(
        text=text,
        squares=[chess.square_name(square) for square in squares or []],
        arrows=[(chess.square_name(a), chess.square_name(b)) for a, b in arrows or []],
    )

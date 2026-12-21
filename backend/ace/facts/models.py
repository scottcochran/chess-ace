from dataclasses import dataclass, field
from typing import Any, Literal

import chess
from pydantic import BaseModel, Field, SerializerFunctionWrapHandler, model_serializer

from ace.engine import Line, Score
from ace.reference.tablebase import TableView

Kind = Literal["material", "tactical", "positional", "engine"]


class Fact(BaseModel):
    """One checked statement. Highlights are plain squares and arrows."""

    id: str = ""
    text: str
    squares: list[str] = Field(default_factory=list)
    arrows: list[tuple[str, str]] = Field(default_factory=list)
    kind: Kind | None = None
    """For a selected piece's facts: what sort of role this is (ADR 22)."""
    aside: bool = Field(default=False, exclude=True)
    """Says why a panel has nothing to explain here. Not worth a model's comment."""

    @model_serializer(mode="wrap")
    def _without_an_unset_kind(self, handler: SerializerFunctionWrapHandler) -> dict[str, Any]:
        data: dict[str, Any] = handler(self)
        if data.get("kind") is None:
            data.pop("kind", None)
        return data


class FactSheet(BaseModel):
    panels: dict[str, list[Fact]]
    """The nine ACE panels, and any reference panels that were asked for."""
    ask_tablebase: bool = False
    """An exact result exists, but only Lichess has it and it may not be asked yet."""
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


@dataclass(frozen=True)
class Wanted:
    """The optional parts of a fact sheet."""

    cards: tuple[str, ...] = ()
    """Reference panels on show."""
    online: bool = False
    """Whether positions may be sent to Lichess's tablebase."""
    piece: str | None = None
    """The square of the selected piece, such as "f3" (ADR 22)."""


NO_EXTRAS = Wanted()


@dataclass
class Context:
    board: chess.Board
    engine: EngineView | None = None
    history: list[chess.Board] = field(default_factory=list)
    """Earlier positions of the game, oldest first."""
    table: TableView | None = None
    """The tablebase's answer. None if it was not asked."""


def idle(facts: list[Fact]) -> bool:
    """Whether a panel has nothing for a model to explain."""
    return all(item.aside for item in facts)


def fact(
    text: str,
    squares: list[chess.Square] | chess.SquareSet | None = None,
    arrows: list[tuple[chess.Square, chess.Square]] | None = None,
    aside: bool = False,
) -> Fact:
    return Fact(
        text=text,
        aside=aside,
        squares=[chess.square_name(square) for square in squares or []],
        arrows=[(chess.square_name(a), chess.square_name(b)) for a, b in arrows or []],
    )

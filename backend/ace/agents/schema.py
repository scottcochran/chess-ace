import json
import re
from typing import Any

import chess
from pydantic import BaseModel, ConfigDict, Field, ValidationError, create_model, field_validator

GROUPS: dict[str, tuple[str, ...]] = {
    "mpt": ("material", "position", "time"),
    "cca": ("checks", "captures", "attacks"),
    "tps": ("tactics", "plans", "strategies"),
}


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Point(_Strict):
    text: str = Field(min_length=1)
    facts: list[str]
    """IDs of the facts this point relies on."""


class Section(_Strict):
    """One agent's commentary."""

    summary: str = Field(min_length=1)
    points: list[Point]
    lines: list[list[str]]
    """Moves in SAN, each line starting from the current position."""
    squares: list[str]

    @field_validator("lines")
    @classmethod
    def _without_numbers(cls, lines: list[list[str]]) -> list[list[str]]:
        """Split "1. e4 e5" into moves, whichever way the model grouped them."""
        cleaned = [re.sub(r"\d+\s*\.+", " ", " ".join(line)).split() for line in lines]
        return [line for line in cleaned if line]

    @field_validator("squares")
    @classmethod
    def _real_squares(cls, squares: list[str]) -> list[str]:
        return list(dict.fromkeys(s for s in squares if s in chess.SQUARE_NAMES))


def reply_schema(agents: list[str]) -> dict[str, Any]:
    """A JSON schema for one section per agent, in the strict form providers accept."""

    class Wire(_Strict):
        summary: str
        points: list["WirePoint"]
        lines: list[list[str]]
        squares: list[str]

    class WirePoint(_Strict):
        text: str
        facts: list[str]

    Wire.model_rebuild(_types_namespace={"WirePoint": WirePoint})
    fields: dict[str, Any] = {name: (Wire, ...) for name in agents}
    return create_model("Reply", __base__=_Strict, **fields).model_json_schema()


def read_sections(reply: str, agents: list[str]) -> dict[str, Section | None]:
    """Check each agent's section by itself. None marks one that is unusable."""
    fenced = re.fullmatch(r"\s*```(?:json)?\s*(.*?)\s*```\s*", reply, re.S)
    try:
        data = json.loads(fenced.group(1) if fenced else reply)
    except ValueError:
        data = None
    sections: dict[str, Section | None] = {}
    for name in agents:
        try:
            sections[name] = Section.model_validate(data[name] if isinstance(data, dict) else None)
        except (KeyError, ValidationError):
            sections[name] = None
    return sections

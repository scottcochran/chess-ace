import json
import re
from typing import Any

import chess
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from ace.facts.tools import split_moves

GROUPS: dict[str, tuple[str, ...]] = {
    "mpt": ("material", "position", "time"),
    "cca": ("checks", "captures", "attacks"),
    "tps": ("tactics", "plans", "strategies"),
    "ref": ("opening", "tabiya", "endgame"),
    "pce": ("piece",),
}
# The ACE checklist. The rest are optional and run only for the panels on show.
CORE = ("mpt", "cca", "tps")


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
        return [moves for line in lines if (moves := split_moves(line))]

    @field_validator("squares")
    @classmethod
    def _real_squares(cls, squares: list[str]) -> list[str]:
        return list(dict.fromkeys(s for s in squares if s in chess.SQUARE_NAMES))


def reply_schema(fact_ids: dict[str, list[str]]) -> dict[str, Any]:
    """A JSON schema with one section per agent, in the strict form providers accept.

    Each section may cite only its own agent's fact IDs.
    """

    def strict(**properties: Any) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": properties,
            "required": list(properties),
            "additionalProperties": False,
        }

    def listed(items: dict[str, Any]) -> dict[str, Any]:
        return {"type": "array", "items": items}

    text = {"type": "string"}
    return strict(
        **{
            agent: strict(
                summary=text,
                points=listed(strict(text=text, facts=listed({"type": "string", "enum": ids}))),
                lines=listed(listed(text)),
                squares=listed(text),
            )
            for agent, ids in fact_ids.items()
        }
    )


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

import hashlib
from functools import cache
from pathlib import Path

import chess

from ace.facts.models import Fact

FOLDER = Path(__file__).parent / "prompts"


@cache
def _read(name: str) -> str:
    return (FOLDER / f"{name}.md").read_text(encoding="utf-8").strip()


@cache
def version() -> str:
    """Changes whenever any prompt does, so old commentary is not reused."""
    digest = hashlib.sha256()
    for path in sorted(FOLDER.glob("*.md")):
        digest.update(path.name.encode() + b"\0" + path.read_bytes() + b"\0")
    return digest.hexdigest()[:16]


def system_prompt(agents: list[str]) -> str:
    topics = "\n\n".join(f'Topic "{name}":\n{_read(name)}' for name in agents)
    return f"{_read('common')}\n\n{topics}"


def user_prompt(board: chess.Board, facts: dict[str, list[Fact]], agents: list[str]) -> str:
    parts = [f"FEN: {board.fen()}", f"{'White' if board.turn else 'Black'} is to move."]
    for name in agents:
        listed = "\n".join(f"{fact.id}: {fact.text}" for fact in facts[name])
        parts.append(f'Facts for "{name}":\n{listed}')
    return "\n\n".join(parts)

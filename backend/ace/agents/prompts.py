import hashlib
from functools import cache
from pathlib import Path

import chess

from ace.agents.schema import Section
from ace.facts.models import Fact

FOLDER = Path(__file__).parent / "prompts"
CHAT = "chat"


@cache
def _read(name: str) -> str:
    return (FOLDER / f"{name}.md").read_text(encoding="utf-8").strip()


@cache
def version() -> str:
    """Changes whenever a panel's prompt does, so old commentary is not reused."""
    digest = hashlib.sha256()
    for path in sorted(FOLDER.glob("*.md")):
        if path.stem == CHAT:
            continue  # Chat replies are not saved.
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


def chat_prompt(
    board: chess.Board,
    facts: dict[str, list[Fact]],
    about_question: list[Fact],
    about_marks: list[Fact],
    commentary: dict[str, Section],
) -> str:
    """Everything the chat agent knows about the position on the board."""
    parts = [_read(CHAT), user_prompt(board, facts, list(facts))]
    if commentary:
        listed = "\n".join(
            f"{name}: {' '.join([section.summary, *(point.text for point in section.points)])}"
            for name, section in commentary.items()
        )
        parts.append(f"Commentary the player has seen. It may be wrong; facts win:\n{listed}")
    for heading, facts_about in (
        ("Facts about the moves named in the question", about_question),
        ("Marks on the board now", about_marks),
    ):
        if facts_about:
            listed = "\n".join(f"{fact.id}: {fact.text}" for fact in facts_about)
            parts.append(f"{heading}:\n{listed}")
    return "\n\n".join(parts)

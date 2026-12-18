import logging
import time
from pathlib import Path
from typing import Any

import chess
from pydantic import BaseModel, ValidationError

from ace import logs
from ace.agents.schema import GROUPS, Section
from ace.facts.marks import Drawn
from ace.facts.models import Fact
from ace.facts.tools import moves_in
from ace.policy import bundle
from ace.policy.wasm import PolicyBundle, PolicyError
from ace.providers.settings import Connection
from ace.reference import openings

log = logging.getLogger(__name__)

NO_BUNDLE = "AI text is blocked because the policies are not built. Run: uv run ace-policies"
NO_DECISION = "The policy could not reach a decision."
CHAT = "chat"


class Decision(BaseModel):
    allow: bool
    reasons: list[str] = []


class Guard:
    """Asks an agent's policy before and after its model call.

    Only an explicit yes allows anything. A missing bundle, an error or an
    odd answer all count as a no.
    """

    def __init__(self, path: Path = bundle.BUNDLE) -> None:
        self._policies: PolicyBundle | None = None
        agents = [agent for group in GROUPS.values() for agent in group] + [CHAT]
        required = [f"ace/agents/{a}/{c}" for a in agents for c in bundle.checks(a)]
        if not path.exists():
            log.warning(NO_BUNDLE)
            return
        try:
            self._policies = PolicyBundle(path, required)
        except PolicyError as error:
            log.warning("%s Run: uv run ace-policies", error)
            return
        if bundle.SOURCES.is_dir() and self._policies.revision != bundle.revision():
            log.warning("The policy bundle is out of date. Run: uv run ace-policies")
        log.debug(
            "Policy bundle %s loaded, revision %s, %d entrypoints",
            path,
            self._policies.revision,
            len(required),
        )

    @property
    def revision(self) -> str | None:
        return self._policies.revision if self._policies else None

    def before(
        self,
        agent: str,
        connection: Connection,
        facts: list[Fact],
        tools: list[str] | None = None,
    ) -> Decision:
        return self._ask(
            agent,
            "pre",
            {
                "provider": connection.preset.id,
                "model": connection.model,
                "fact_ids": [fact.id for fact in facts],
                "tools": tools or [],
            },
        )

    def after(
        self,
        agent: str,
        board: chess.Board,
        facts: dict[str, list[Fact]],
        section: Section,
    ) -> Decision:
        return self._ask(
            agent,
            "post",
            {
                "fact_ids": [fact.id for fact in facts[agent]],
                "section": describe(board, facts, section),
            },
        )

    def after_chat(
        self, text: str, facts: list[Fact], boards: list[chess.Board], said: str, lookups: int
    ) -> Decision:
        """Judge a chat reply.

        ``boards`` are the positions whose legal moves it may name: the current
        one and any the engine looked up. ``said`` is what the tutor has already
        told the user about this position, after its own checks.
        """
        stated = set(moves_in(said)).union(*(moves_in(fact.text) for fact in facts))
        moves = [
            {"text": m, "known": m in stated or any(_is_possible(board, m) for board in boards)}
            for m in moves_in(text)
        ]
        return self._ask(
            CHAT, "post", {"reply": {"text": text, "moves": moves, "lookups": lookups}}
        )

    def drawing(self, marks: list[Drawn], known: list[bool]) -> Decision:
        """Judge what a chat reply draws. ``known`` says which marks are possible here."""
        listed = [
            {"text": mark.text, "valid": mark.valid, "known": ok}
            for mark, ok in zip(marks, known, strict=True)
        ]
        return self._ask(CHAT, "marks", {"marks": listed})

    def _ask(self, agent: str, check: str, request: dict[str, Any]) -> Decision:
        """One policy invocation. Every one is logged, with its result (ADR 17)."""
        name = f"{agent}/{check}"
        log.debug("policy %s asked: %s", name, logs.outline(request))
        logs.trace(log, "policy %s input: %s", name, request)
        if self._policies is None:
            log.info("policy %s: deny, not asked: the bundle is not built", name)
            return Decision(allow=False, reasons=[NO_BUNDLE])
        start = time.perf_counter()
        try:
            answer = self._policies.decide(f"ace/agents/{agent}/{check}", request)
            logs.trace(log, "policy %s output: %s", name, answer)
            decision = Decision.model_validate(answer, strict=True)
        except (PolicyError, ValidationError):
            log.exception("policy %s: deny, no decision", name)
            return Decision(allow=False, reasons=[NO_DECISION])
        if not decision.allow and not decision.reasons:
            decision.reasons = [NO_DECISION]
        took = (time.perf_counter() - start) * 1000
        if decision.allow:
            log.info("policy %s: allow (%.1f ms)", name, took)
        else:
            log.info("policy %s: deny (%.1f ms): %s", name, took, " ".join(decision.reasons))
        return decision


def describe(board: chess.Board, facts: dict[str, list[Fact]], section: Section) -> dict[str, Any]:
    """Commentary with what the rules of chess say about it, for a policy to judge."""
    prose = " ".join([section.summary, *(point.text for point in section.points)])
    stated = {m for items in facts.values() for fact in items for m in moves_in(fact.text)}
    return {
        "summary": section.summary,
        "points": [point.model_dump() for point in section.points],
        "lines": [_describe_line(board, line) for line in section.lines],
        "moves": [
            {"text": move, "known": move in stated or _is_possible(board, move)}
            for move in moves_in(prose)
        ],
        "squares": section.squares,
        "openings": _describe_openings(prose, facts),
    }


def _describe_openings(prose: str, facts: dict[str, list[Fact]]) -> list[dict[str, Any]]:
    """The openings a text names, and whether the facts name them too."""
    told = " ".join(fact.text for items in facts.values() for fact in items).lower()
    return [{"text": name, "known": name.lower() in told} for name in openings.named_in(prose)]


def _describe_line(board: chess.Board, line: list[str]) -> dict[str, Any]:
    replay = board.copy(stack=False)
    legal, check, capture = True, False, False
    for number, san in enumerate(line):
        try:
            move = replay.parse_san(san)
        except ValueError:
            legal = False
            break
        if not move:
            legal = False
            break
        if number == 0:
            check, capture = replay.gives_check(move), replay.is_capture(move)
        replay.push(move)
    return {
        "text": " ".join(line),
        "length": len(line),
        "legal": legal,
        "starts_with_check": check,
        "starts_with_capture": capture,
    }


def _is_possible(board: chess.Board, text: str) -> bool:
    """Whether this is a legal move now, or names a piece where it stands ("Nf6")."""
    try:
        board.parse_san(text)
        return True
    except ValueError:
        pass
    if text[0] in "KQRBN" and len(text) == 3:
        piece = board.piece_at(chess.parse_square(text[1:]))
        return piece is not None and piece.symbol().upper() == text[0]
    return False

import logging
import time
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import chess
from pydantic import BaseModel, ValidationError

from ace import logs
from ace.agents.schema import GROUPS, Section
from ace.bot import rules
from ace.bot.search import Found
from ace.facts.claims import Worked, claims_in, unbacked, working_holds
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
BOT = "bot"
# Instructions allowed for bot/choose. It finds every legal move and looks one
# reply ahead for mate, which is far more work than a check (ADR 19). A busy
# middlegame uses about 300 million; the most moves a position can have, under 1,000.
CHOOSE_FUEL = 3_000_000_000


class Decision(BaseModel):
    allow: bool
    reasons: list[str] = []


class Scored(BaseModel):
    """One legal move, as the bot's policy found and ranked it."""

    uci: str
    total: int
    why: dict[str, int] = {}
    """What the move does, with the points for each."""


class Choice(BaseModel):
    moves: list[Scored]
    best: list[str]
    """The moves with the highest total."""


class Guard:
    """Asks an agent's policy before and after its model call.

    Only an explicit yes allows anything. A missing bundle, an error or an
    odd answer all count as a no.
    """

    def __init__(self, path: Path = bundle.BUNDLE, mode: str = "local") -> None:
        # Told to every check made before a model call: the mode decides which providers
        # are offered (ADR 21).
        self.mode = mode
        self._policies: PolicyBundle | None = None
        agents = [agent for group in GROUPS.values() for agent in group] + [CHAT, BOT]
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
                "mode": self.mode,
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
        self,
        text: str,
        facts: list[Fact],
        boards: list[chess.Board],
        said: str,
        lookups: int,
        working: list[Worked] | None = None,
    ) -> Decision:
        """Judge a chat reply.

        ``boards`` are the positions it may speak of: the current one, first,
        and any the engine looked up. ``said`` is what the tutor has already
        told the user about this position, after its own checks. ``working``
        is the hidden line the model ended its reply with (ADR 24).
        """
        stated = set(moves_in(said)).union(*(moves_in(fact.text) for fact in facts))
        moves = [
            {"text": m, "known": m in stated or any(_is_possible(board, m) for board in boards)}
            for m in moves_in(text)
        ]
        worked = working or []
        reply = {
            "text": text,
            "moves": moves,
            "lookups": lookups,
            "claims": [
                {"text": claim.text, "holds": claim.holds}
                for claim in claims_in(text, boards, facts)
            ],
            "working": [
                {
                    "text": mark.text,
                    "valid": mark.valid,
                    "holds": mark.valid and working_holds(mark, boards, facts),
                }
                for mark in worked
            ],
            "unbacked": unbacked(text, worked, boards, facts),
        }
        return self._ask(CHAT, "post", {"reply": reply})

    def drawing(self, marks: list[Drawn], known: list[bool]) -> Decision:
        """Judge what a chat reply draws. ``known`` says which marks are possible here."""
        listed = [
            {"text": mark.text, "valid": mark.valid, "known": ok}
            for mark, ok in zip(marks, known, strict=True)
        ]
        return self._ask(CHAT, "marks", {"marks": listed})

    def before_bot(
        self, opponent: str, level: int, connection: Connection | None, facts: list[Fact]
    ) -> Decision:
        """May this opponent play? Only the model has a connection and facts."""
        return self._ask(
            BOT,
            "pre",
            {
                "opponent": opponent,
                "level": level,
                "provider": connection.preset.id if connection else "",
                "model": connection.model if connection else "",
                "mode": self.mode,
                "fact_ids": [fact.id for fact in facts],
                "tools": [],
            },
        )

    def choose(
        self, board: chess.Board, search: Mapping[str, Found] | None = None
    ) -> Choice | None:
        """Ask the bot's policy for the best moves. None if it reached no answer.

        The policy is given the position and what a search found, if there was
        one. It is not given the legal moves: it works them out (ADR 19).
        """
        request: dict[str, Any] = {"position": rules.position(board)}
        if search is not None:
            request["search"] = {
                uci: {"material": found.material, "mate": found.mate}
                for uci, found in search.items()
            }
        log.debug("policy bot/choose asked: %s", logs.outline(request))
        logs.trace(log, "policy bot/choose input: %s", request)
        if self._policies is None:
            log.info("policy bot/choose: no answer, not asked: the bundle is not built")
            return None
        start = time.perf_counter()
        try:
            answer = self._policies.decide("ace/agents/bot/choose", request, CHOOSE_FUEL)
            logs.trace(log, "policy bot/choose output: %s", answer)
            choice = Choice.model_validate(answer, strict=True)
        except (PolicyError, ValidationError):
            log.exception("policy bot/choose: no answer")
            return None
        log.info(
            "policy bot/choose: %d legal moves, best %s (%.1f ms)",
            len(choice.moves),
            " ".join(choice.best),
            (time.perf_counter() - start) * 1000,
        )
        return choice

    def after_bot(
        self,
        opponent: str,
        move: str,
        board: chess.Board,
        named: list[str] | None = None,
        reason: str = "",
        cited: list[str] | None = None,
        given: list[Fact] | None = None,
    ) -> Decision:
        """Judge a bot's move. The legal moves here are python-chess's, never the policy's."""
        return self._ask(
            BOT,
            "post",
            {
                "opponent": opponent,
                "move": move,
                "legal": [legal.uci() for legal in board.legal_moves],
                "named": named or [],
                "reason": reason,
                "facts": cited or [],
                "fact_ids": [fact.id for fact in given or []],
            },
        )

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

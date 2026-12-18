import asyncio
import json
import logging
import random
import time
from collections.abc import Callable
from typing import Any, Literal, TypedDict

import chess
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field, ValidationError

from ace import logs
from ace.agents import prompts
from ace.bot import rules
from ace.bot.search import DEPTHS, Found, Search
from ace.engine import BotEngine, EngineUnavailable
from ace.errors import AceError
from ace.facts.models import Fact
from ace.facts.service import build
from ace.games.models import PlayedMove
from ace.games.position import play
from ace.policy.guard import NO_DECISION, Choice, Decision, Guard
from ace.providers.client import Model, ModelError
from ace.providers.settings import Connection

log = logging.getLogger(__name__)

Kind = Literal["rules", "search", "stockfish", "model"]
# The facts the model opponent is given. All are found by rule, with no engine.
TOPICS = ("material", "checks", "captures", "attacks", "tactics")
# Who picks the move when the model fails twice.
STAND_IN_DEPTH = 2
OVER = "The game is over, so there is no move to play."
NO_MODEL = "AI analysis is not ready, so the model cannot play. See Settings."
SHOWN_REASONS = 3
AT_RANDOM = "A legal move at random"
NOT_PLAYABLE = "{} chose {}, which the bot's policy did not allow."
NOT_ALLOWED = "The bot's policy did not allow the move."


class Why(BaseModel):
    """One thing a move does, as the bot's policy counted it."""

    name: str
    points: int
    text: str


class BotMove(BaseModel):
    """A bot's move after its checks, or why there is none."""

    move: PlayedMove | None = None
    by: str = ""
    """Who chose it, as the PGN names them."""
    why: list[Why] = []
    """For the rules and search bots: what counted most, most first."""
    reason: str | None = None
    """The model's sentence."""
    facts: list[Fact] = []
    """The facts the model's sentence relies on."""
    stand_in: bool = False
    """Another chooser picked the move, because the opponent's own choice failed."""
    denied: list[str] | None = None
    """Reasons a policy gave. With a move, they are about a choice that was replaced."""
    error: str | None = None


class ModelMove(BaseModel):
    move: str
    reason: str = ""
    facts: list[str] = Field(default_factory=list)


class State(TypedDict, total=False):
    board: chess.Board
    history: list[chess.Board]
    kind: Kind
    level: int
    connection: Connection | None
    facts: list[Fact]
    picked: "Picked"
    result: BotMove


class Picked(BaseModel):
    """A choice that bot/post has not judged yet."""

    uci: str
    by: str
    judged_as: str
    named: list[str] = []
    why: list[Why] = []
    reason: str = ""
    cited: list[str] = []
    stand_in: bool = False
    denied: list[str] = []
    allowed: bool = False
    """bot/post has already said yes to exactly this."""


def name_of(kind: str, level: int, connection: Connection | None = None) -> str:
    if kind == "rules":
        return "ACE rules bot"
    if kind == "search":
        return f"ACE search bot, depth {level}"
    if kind == "stockfish":
        return f"Stockfish level {level}"
    return connection.model if connection else "AI model"


class Bot:
    """The graph that plays one move for a bot opponent (ADR 19).

    facts -> before -> choose -> after

    ``choose`` is the policy for the rules and search bots, Stockfish, or the
    model. Whoever chooses, ``after`` asks bot/post, and only a move it allows
    is returned. The backend holds no game: each call stands alone.
    """

    def __init__(
        self,
        engine: BotEngine,
        guard: Guard,
        model_for: Callable[[Connection], Model],
        chance: random.Random | None = None,
    ) -> None:
        self._engine = engine
        self._guard = guard
        self._model_for = model_for
        self._chance = chance or random.Random()
        graph = StateGraph(State)
        for name in ("facts", "before", "choose", "after"):
            graph.add_node(name, getattr(self, f"_{name}"))
        graph.add_edge(START, "facts")
        graph.add_edge("facts", "before")
        graph.add_conditional_edges("before", _unless_over("choose"), ["choose", END])
        graph.add_conditional_edges("choose", _unless_over("after"), ["after", END])
        graph.add_edge("after", END)
        self._graph = graph.compile()

    @property
    def stockfish(self) -> bool:
        return self._engine.available

    async def move(
        self,
        board: chess.Board,
        history: list[chess.Board],
        kind: Kind,
        level: int,
        connection: Connection | None,
    ) -> BotMove:
        if not any(board.legal_moves):
            raise AceError(OVER)
        start = time.perf_counter()
        state = await self._graph.ainvoke(
            {
                "board": board,
                "history": history,
                "kind": kind,
                "level": level,
                "connection": connection if kind == "model" else None,
            }
        )
        result: BotMove = state["result"]
        asked = name_of(kind, level, connection)
        if result.move:
            log.info(
                "bot: %s played %s in %d ms%s",
                result.by,
                result.move.san,
                logs.milliseconds(start),
                f", standing in for {asked}" if result.stand_in else "",
            )
        else:
            log.info(
                "bot: %s played no move: %s",
                asked,
                result.error or " ".join(result.denied or []) or "no reason given",
            )
        return result

    async def _facts(self, state: State) -> State:
        if state["kind"] != "model":
            return {"facts": []}
        board = state["board"]
        legal = ", ".join(board.san(move) for move in board.legal_moves)
        facts = [Fact(id="bot.1", text=f"The legal moves are: {legal}.")]
        panels = build(board, None, (), state["history"])
        for topic in TOPICS:
            facts += [fact for fact in panels[topic] if not fact.aside]
        return {"facts": facts}

    async def _before(self, state: State) -> State:
        decision = self._guard.before_bot(
            state["kind"], state["level"], state["connection"], state["facts"]
        )
        if not decision.allow:
            return {"result": BotMove(denied=decision.reasons)}
        return {}

    async def _choose(self, state: State) -> State:
        kind, board, level = state["kind"], state["board"], state["level"]
        if kind == "rules":
            return {"picked": self._by_policy(board, 0, None)}
        if kind == "search":
            return {"picked": self._by_policy(board, level, await self._search(board, level))}
        if kind == "stockfish":
            try:
                move = await self._engine.move(board, level)
            except EngineUnavailable as error:
                return {"result": BotMove(error=str(error))}
            return {"picked": Picked(uci=move.uci(), by=name_of(kind, level), judged_as=kind)}
        return await self._by_model(state)

    async def _after(self, state: State) -> State:
        board, picked = state["board"], state["picked"]
        allowed = picked.allowed or self._judge(board, picked, state["facts"]).allow
        if not allowed and not picked.stand_in and picked.judged_as != "stockfish":
            # The policy's own chess, or the model, named a move that may not be
            # played. python-chess's list is the judge, so a move comes from it.
            log.warning(
                "bot: %s chose %s, which bot/post denied; python-chess allows %s",
                picked.by,
                picked.uci,
                " ".join(move.uci() for move in board.legal_moves),
            )
            picked = self._from_the_list(board, [NOT_PLAYABLE.format(picked.by, picked.uci)])
            allowed = self._judge(board, picked, state["facts"]).allow
        if not allowed:
            return {"result": BotMove(denied=[NOT_ALLOWED])}
        cited = [fact for fact in state["facts"] if fact.id in picked.cited]
        return {
            "result": BotMove(
                move=play(board.copy(stack=False), picked.uci),
                by=picked.by,
                why=picked.why[:SHOWN_REASONS],
                reason=picked.reason or None,
                facts=cited,
                stand_in=picked.stand_in,
                denied=picked.denied or None,
            )
        }

    def _judge(self, board: chess.Board, picked: Picked, facts: list[Fact]) -> Decision:
        return self._guard.after_bot(
            picked.judged_as, picked.uci, board, picked.named, picked.reason, picked.cited, facts
        )

    def _from_the_list(self, board: chess.Board, denied: list[str]) -> Picked:
        move = self._chance.choice(sorted(move.uci() for move in board.legal_moves))
        return Picked(
            uci=move,
            by=AT_RANDOM,
            judged_as="stand-in",
            stand_in=True,
            denied=denied,
        )

    async def _search(self, board: chess.Board, depth: int) -> dict[str, Found] | None:
        if depth not in DEPTHS:
            return None
        search = Search(board, depth)
        start = time.perf_counter()
        found = await asyncio.to_thread(search.run)
        log.debug(
            "bot search: depth %d, %d positions in %d ms",
            depth,
            search.positions,
            logs.milliseconds(start),
        )
        return found

    def _by_policy(self, board: chess.Board, depth: int, found: dict[str, Found] | None) -> Picked:
        """Ask bot/choose, and pick at random among the moves it calls best."""
        kind = "search" if depth else "rules"
        by = name_of(kind, depth)
        choice: Choice | None = self._guard.choose(board, found)
        if choice is None or not choice.best:
            return self._from_the_list(board, [NO_DECISION])
        uci = self._chance.choice(sorted(choice.best))
        scored = next(move for move in choice.moves if move.uci == uci)
        try:
            move = chess.Move.from_uci(uci)
            why = [
                Why(
                    name=name,
                    points=points,
                    text=rules.explain(board, move, name, points, (found or {}).get(uci)),
                )
                for name, points in sorted(scored.why.items(), key=lambda item: -abs(item[1]))
            ]
        except ValueError:
            why = []
        return Picked(uci=uci, by=by, judged_as=kind, named=choice.best, why=why)

    async def _by_model(self, state: State) -> State:
        """One request, or two if the first reply cannot be used. Then the search bot."""
        board, facts, connection = state["board"], state["facts"], state["connection"]
        if connection is None:
            return {"result": BotMove(error=NO_MODEL)}
        by = name_of("model", 0, connection)
        model = self._model_for(connection)
        legal = [board.san(move) for move in board.legal_moves]
        problems: list[str] = []
        for _ in range(2):
            problem = problems[-1] if problems else None
            try:
                text = await model.reply(
                    prompts.bot_system_prompt(),
                    prompts.bot_user_prompt(board, facts, problem),
                    "bot_move",
                    _schema(legal),
                )
            except ModelError as error:
                # Asking again would fail the same way, and cost the same.
                problems.append(str(error))
                break
            picked, problem = self._read(board, text, by)
            if picked:
                logs.trace(log, "bot: %s gave the reason: %s", by, picked.reason)
                decision = self._judge(board, picked, facts)
                if decision.allow:
                    picked.denied, picked.allowed = problems, True
                    return {"picked": picked}
                problem = " ".join(decision.reasons)
            problems.append(problem or "It could not be read.")
            log.info("bot: %s's reply could not be used: %s", by, problems[-1])
        found = await self._search(board, STAND_IN_DEPTH)
        picked = self._by_policy(board, STAND_IN_DEPTH, found)
        picked.stand_in = True
        picked.denied = problems
        return {"picked": picked}

    def _read(self, board: chess.Board, text: str, by: str) -> tuple[Picked | None, str | None]:
        try:
            reply = ModelMove.model_validate(json.loads(text), strict=True)
            move = board.parse_san(reply.move)
        except (ValueError, ValidationError):
            # parse_san's errors are ValueErrors, and so is unreadable JSON.
            return None, "It was not in the form asked for, or its move is not legal here."
        return (
            Picked(
                uci=move.uci(), by=by, judged_as="model", reason=reply.reason, cited=reply.facts
            ),
            None,
        )


def _schema(legal: list[str]) -> dict[str, Any]:
    """The reply's form. It lists the legal moves, so a model held to it can name no other."""
    return {
        "type": "object",
        "properties": {
            "move": {"type": "string", "enum": legal},
            "reason": {"type": "string"},
            "facts": {"type": "array", "items": {"type": "string"}},
        },
        "required": ["move", "reason", "facts"],
        "additionalProperties": False,
    }


def _unless_over(then: str) -> Callable[[State], str]:
    return lambda state: END if "result" in state else then

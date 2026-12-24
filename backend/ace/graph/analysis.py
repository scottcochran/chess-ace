import hashlib
import json
import logging
from collections.abc import AsyncIterator, Callable
from functools import partial
from operator import or_
from typing import Annotated, Any, TypedDict

import chess
from langchain_core.runnables import RunnableConfig
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, TypeAdapter

from ace.agents import prompts
from ace.agents.schema import CORE, GROUPS, Section, read_sections, reply_schema
from ace.cache import Cache
from ace.engine import Engine
from ace.facts.models import NO_EXTRAS, FactSheet, Wanted, idle
from ace.facts.service import fact_sheet
from ace.policy.guard import Guard
from ace.providers.client import Model, ModelError
from ace.providers.settings import Connection, is_local
from ace.reference.tablebase import Tablebase

log = logging.getLogger(__name__)

UNUSABLE = "The model's reply for this panel could not be used. Try refreshing."


class PanelResult(BaseModel):
    """An agent's commentary, or why there is none."""

    section: Section | None = None
    error: str | None = None
    """The model call failed. Asking again may help."""
    denied: list[str] | None = None
    """The policy's reasons for blocking this agent or its commentary."""
    idle: bool = False
    """The panel has nothing to explain in this position, so no model was asked."""


RESULTS = TypeAdapter(dict[str, PanelResult])


class Output(TypedDict):
    results: Annotated[dict[str, PanelResult], or_]


class State(Output):
    board: chess.Board
    history: list[chess.Board]
    groups: list[str]
    wanted: Wanted
    refresh: bool
    connection: Connection
    sheet: FactSheet
    allowed: list[str]
    """Agents whose policy lets them run."""


class GroupState(State):
    key: str
    sections: dict[str, Section | None]


class Analysis:
    """The graph that writes commentary.

    facts -> before -> one subgraph per group, in parallel -> results

    Each group's subgraph asks the model and then the policies, so a fast
    group is checked and shown without waiting for a slow one. Unchecked
    commentary never leaves the subgraph.
    """

    def __init__(
        self,
        engine: Engine,
        cache: Cache,
        guard: Guard,
        model_for: Callable[[Connection], Model],
        tablebase: Tablebase | None = None,
    ) -> None:
        self._engine = engine
        self._tablebase = tablebase
        self._cache = cache
        self._guard = guard
        self._model_for = model_for
        graph = StateGraph(State)
        graph.add_node("facts", self._facts)
        graph.add_node("before", self._before)
        graph.add_edge(START, "facts")
        graph.add_edge("facts", "before")
        for group in GROUPS:
            graph.add_node(group, self._group_graph(group))
            graph.add_edge(group, END)
        graph.add_conditional_edges("before", _groups_to_run, [*GROUPS, END])
        self._graph = graph.compile()

    def _group_graph(self, group: str) -> Any:
        graph = StateGraph(GroupState, input_schema=State, output_schema=Output)
        graph.add_node("ask", partial(self._ask, group))
        graph.add_node("after", partial(self._after, group))
        graph.add_edge(START, "ask")
        graph.add_conditional_edges(
            "ask", lambda state: "after" if state.get("sections") else END, ["after", END]
        )
        graph.add_edge("after", END)
        return graph.compile()

    async def run(
        self,
        board: chess.Board,
        history: list[chess.Board],
        connection: Connection,
        groups: list[str] | None = None,
        refresh: bool = False,
        wanted: Wanted = NO_EXTRAS,
    ) -> AsyncIterator[dict[str, PanelResult]]:
        """Yields results as soon as they are ready and checked."""
        start = {
            "board": board,
            "history": history,
            "groups": groups or list(CORE),
            "wanted": wanted,
            "refresh": refresh,
            "connection": connection,
            "results": {},
        }
        # Several calls at once can use up the memory of the user's own computer.
        local = is_local(connection.preset.base_url)
        config: RunnableConfig = {"max_concurrency": 1} if local else {}
        log.debug(
            "analysis of %s: groups %s, refresh %s, %s",
            board.fen(),
            ", ".join(start["groups"]),
            refresh,
            "one call at a time" if local else "calls in parallel",
        )
        async for update in self._graph.astream(start, config, stream_mode="updates"):
            for change in update.values():
                if change and change.get("results"):
                    yield change["results"]

    def finished(
        self, board: chess.Board, sheet: FactSheet, connection: Connection
    ) -> dict[str, Section]:
        """The commentary the panels show for this position: written and allowed. Asks no model."""
        found = {}
        for names in GROUPS.values():
            panels = sheet.panels
            agents = [
                a
                for a in names
                if a in panels
                and not idle(panels[a])
                and self._guard.before(a, connection, panels[a]).allow
            ]
            if not agents:
                continue
            user = prompts.user_prompt(board, panels, agents)
            key = _cache_key(connection, self._guard.revision, user)
            # What was last shown, or a result saved before that was kept apart.
            cached = self._cache.get(_shown_key(key)) or self._cache.get(key)
            for name, result in RESULTS.validate_json(cached or "{}").items():
                if result.section:
                    found[name] = result.section
        return found

    async def _facts(self, state: State) -> dict[str, Any]:
        async def stay() -> bool:
            return False

        sheet = await fact_sheet(
            state["board"], state["history"], self._engine, stay, state["wanted"], self._tablebase
        )
        return {"sheet": sheet}

    async def _before(self, state: State) -> dict[str, Any]:
        allowed, results = [], {}
        for group in state["groups"]:
            for agent in GROUPS[group]:
                facts = state["sheet"].panels.get(agent)
                if facts is None:
                    continue  # An optional panel that is not on show.
                if idle(facts):
                    results[agent] = PanelResult(idle=True)
                    continue
                decision = self._guard.before(agent, state["connection"], facts)
                if decision.allow:
                    allowed.append(agent)
                else:
                    results[agent] = PanelResult(denied=decision.reasons)
        log.debug(
            "analysis: asking for %s; nothing to explain for %s; denied %s",
            ", ".join(allowed) or "none",
            ", ".join(a for a, r in results.items() if r.idle) or "none",
            ", ".join(a for a, r in results.items() if r.denied) or "none",
        )
        return {"allowed": allowed, "results": results}

    async def _ask(self, group: str, state: State) -> dict[str, Any]:
        agents = [agent for agent in GROUPS[group] if agent in state["allowed"]]
        connection = state["connection"]
        panels = state["sheet"].panels
        user = prompts.user_prompt(state["board"], panels, agents)
        key = _cache_key(connection, self._guard.revision, user)
        cached = None if state["refresh"] else self._cache.get(key)
        if cached:
            log.info("analysis %s: saved result used, no model call", group)
            log.debug("analysis %s: cache key %s", group, key)
            return {"results": RESULTS.validate_json(cached)}
        log.debug(
            "analysis %s: asking for %s, cache key %s%s",
            group,
            ", ".join(agents),
            key,
            " (refresh)" if state["refresh"] else "",
        )
        schema = reply_schema({agent: [fact.id for fact in panels[agent]] for agent in agents})
        try:
            model = self._model_for(connection)
            reply = await model.reply(prompts.system_prompt(agents), user, group, schema)
        except ModelError as error:
            # The panels now show the error, so chat is given nothing for them.
            self._cache.put(_shown_key(key), "{}")
            return {"results": {agent: PanelResult(error=str(error)) for agent in agents}}
        return {"key": key, "sections": read_sections(reply, agents)}

    async def _after(self, group: str, state: GroupState) -> dict[str, Any]:
        results = {}
        for agent, section in state["sections"].items():
            if section is None:
                log.warning("analysis %s: the reply had no usable section for %s", group, agent)
                results[agent] = PanelResult(error=UNUSABLE)
                continue
            decision = self._guard.after(agent, state["board"], state["sheet"].panels, section)
            if decision.allow:
                results[agent] = PanelResult(section=section)
            else:
                results[agent] = PanelResult(denied=decision.reasons)
        # A denial is kept too: the same reply would only be denied again.
        if not any(result.error for result in results.values()):
            self._cache.put(state["key"], RESULTS.dump_json(results).decode())
            log.debug("analysis %s: result saved", group)
        else:
            log.debug("analysis %s: result not saved, because a section was unusable", group)
        # What the panels now show, for chat. Kept whether or not the result is saved to be
        # used again, so that chat sees a panel that is shown beside one that failed.
        shown = {agent: result for agent, result in results.items() if result.section}
        self._cache.put(_shown_key(state["key"]), RESULTS.dump_json(shown).decode())
        return {"results": results}


def _groups_to_run(state: State) -> list[str]:
    groups = [g for g in state["groups"] if any(a in state["allowed"] for a in GROUPS[g])]
    return groups or [END]


def _shown_key(key: str) -> str:
    """Where the sections last shown for a saved result's key are kept, for chat."""
    return "shown|" + key


def _cache_key(connection: Connection, policies: str | None, user: str) -> str:
    """Covers everything that shapes the result. Never holds the API key."""
    preset = connection.preset
    parts = [preset.id, preset.base_url, connection.model, prompts.version(), policies, user]
    return "text|" + hashlib.sha256(json.dumps(parts).encode()).hexdigest()

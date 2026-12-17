import hashlib
import json
from collections.abc import AsyncIterator, Callable
from functools import partial
from operator import or_
from typing import Annotated, Any, TypedDict

import chess
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, TypeAdapter

from ace.agents import prompts
from ace.agents.schema import GROUPS, Section, read_sections, reply_schema
from ace.cache import Cache
from ace.engine import Engine
from ace.facts.models import FactSheet
from ace.facts.service import fact_sheet
from ace.providers.client import Model, ModelError
from ace.providers.settings import Connection

UNUSABLE = "The model's reply for this panel could not be used. Try refreshing."
SECTIONS = TypeAdapter(dict[str, Section])


class PanelResult(BaseModel):
    """An agent's commentary, or why there is none."""

    section: Section | None = None
    error: str | None = None


class State(TypedDict):
    board: chess.Board
    history: list[chess.Board]
    groups: list[str]
    refresh: bool
    connection: Connection
    sheet: FactSheet
    results: Annotated[dict[str, PanelResult], or_]


class Analysis:
    """The graph: compute the facts, then ask the model once per group, in parallel."""

    def __init__(
        self, engine: Engine, cache: Cache, model_for: Callable[[Connection], Model]
    ) -> None:
        self._engine = engine
        self._cache = cache
        self._model_for = model_for
        graph = StateGraph(State)
        graph.add_node("facts", self._facts)
        graph.add_edge(START, "facts")
        for group in GROUPS:
            graph.add_node(group, partial(self._comment, group))
            graph.add_edge(group, END)
        graph.add_conditional_edges("facts", lambda state: state["groups"], list(GROUPS))
        self._graph = graph.compile()

    async def run(
        self,
        board: chess.Board,
        history: list[chess.Board],
        connection: Connection,
        groups: list[str] | None = None,
        refresh: bool = False,
    ) -> AsyncIterator[dict[str, PanelResult]]:
        """Yields each group's results as soon as that group finishes."""
        start = {
            "board": board,
            "history": history,
            "groups": groups or list(GROUPS),
            "refresh": refresh,
            "connection": connection,
            "results": {},
        }
        async for update in self._graph.astream(start, stream_mode="updates"):
            for change in update.values():
                if "results" in change:
                    yield change["results"]

    async def _facts(self, state: State) -> dict[str, Any]:
        async def stay() -> bool:
            return False

        return {"sheet": await fact_sheet(state["board"], state["history"], self._engine, stay)}

    async def _comment(self, group: str, state: State) -> dict[str, Any]:
        agents = list(GROUPS[group])
        connection = state["connection"]
        system = prompts.system_prompt(agents)
        user = prompts.user_prompt(state["board"], state["sheet"].panels, agents)
        key = _cache_key(connection, user)
        cached = None if state["refresh"] else self._cache.get(key)
        if cached:
            found = SECTIONS.validate_json(cached)
            return {"results": {name: PanelResult(section=found[name]) for name in agents}}
        try:
            model = self._model_for(connection)
            reply = await model.reply(system, user, group, reply_schema(agents))
        except ModelError as error:
            return {"results": {name: PanelResult(error=str(error)) for name in agents}}
        sections = read_sections(reply, agents)
        complete = {name: section for name, section in sections.items() if section}
        if len(complete) == len(agents):
            self._cache.put(key, SECTIONS.dump_json(complete).decode())
        return {
            "results": {
                name: PanelResult(section=section, error=None if section else UNUSABLE)
                for name, section in sections.items()
            }
        }


def _cache_key(connection: Connection, user: str) -> str:
    """Holds the facts, provider, model and prompt version. Never the API key."""
    parts = [connection.preset.id, connection.model, prompts.version(), user]
    return "text|" + hashlib.sha256(json.dumps(parts).encode()).hexdigest()

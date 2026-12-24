import logging
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, TypedDict

import chess
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage, ToolMessage
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel

from ace.agents import prompts
from ace.engine import Engine
from ace.facts.claims import read_working
from ace.facts.line import MAX_MOVES, Lookup, look_up, question_facts
from ace.facts.marks import Mark, board_facts, is_possible, read_drawing
from ace.facts.models import NO_EXTRAS, Fact, FactSheet, Wanted
from ace.facts.service import fact_sheet
from ace.graph.analysis import Analysis
from ace.policy.guard import CHAT, Guard
from ace.providers.client import Model, ModelError
from ace.providers.settings import Connection
from ace.reference.tablebase import Tablebase

log = logging.getLogger(__name__)

NO_ANSWER = "The model gave no answer. Try asking again."
ONLY_ONE = "Only one line can be looked up for each question. Answer with what you have."
UNREADABLE = "The moves could not be read. Answer with what you have."
TRIES = 2
"""A reply that fails its checks is asked for once more (ADR 24)."""
AGAIN = (
    "That reply was not shown to the player, because it failed these checks:\n{reasons}\n"
    "Write the whole reply again and put right what failed. Say only what the facts and "
    "the lookup settle. You cannot look up another line."
)
ANALYZE_LINE = {
    "type": "function",
    "function": {
        "name": "analyze_line",
        "description": "Play moves from the position on the board and get Stockfish's view.",
        "parameters": {
            "type": "object",
            "properties": {
                "moves": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": f'Up to {MAX_MOVES} moves, such as ["Nf3", "Nc6"], '
                    "starting with the side to move",
                }
            },
            "required": ["moves"],
            "additionalProperties": False,
        },
    },
}


class ChatReply(BaseModel):
    """A checked reply, or why there is none."""

    reply: str | None = None
    error: str | None = None
    """The model call failed. Asking again may help."""
    denied: list[str] | None = None
    """The policy's reasons for blocking the question or the reply."""
    looked_up: list[Fact] = []
    """What Stockfish said, shown even if there is no reply."""
    marks: list[Mark] = []
    """What the tutor draws on the board."""
    marks_denied: list[str] | None = None
    """The policy's reasons for leaving out the drawing. The reply still shows."""


@dataclass(frozen=True)
class Turn:
    fen: str
    question: str
    reply: str


class State(TypedDict, total=False):
    board: chess.Board
    history: list[chess.Board]
    question: str
    turns: list[Turn]
    marks: list[Mark]
    wanted: Wanted
    connection: Connection
    sheet: FactSheet
    about_question: list[Fact]
    about_marks: list[Fact]
    messages: list[BaseMessage]
    lookup: Lookup | None
    lookups: int
    tries: int
    result: ChatReply


class Chat:
    """The graph that answers a question.

    facts -> before -> ask -> (look_up -> answer) -> after -> (again -> after)

    There is no way back from ``answer``, so a question can use the tool once
    at most. Both ends are checked by the chat agent's policy. A reply that
    fails its checks is asked for once more, with the reasons and without the
    tool; if that fails too, the question is blocked.
    """

    def __init__(
        self,
        engine: Engine,
        guard: Guard,
        analysis: Analysis,
        model_for: Callable[[Connection], Model],
        tablebase: Tablebase | None = None,
    ) -> None:
        self._engine = engine
        self._tablebase = tablebase
        self._guard = guard
        self._analysis = analysis
        self._model_for = model_for
        graph = StateGraph(State)
        for name in ("facts", "before", "ask", "look_up", "answer", "after", "again"):
            graph.add_node(name, getattr(self, f"_{name}"))
        graph.add_edge(START, "facts")
        graph.add_edge("facts", "before")
        graph.add_conditional_edges("before", _unless_over("ask"), ["ask", END])
        graph.add_conditional_edges("ask", _after_asking, ["look_up", "after", END])
        graph.add_edge("look_up", "answer")
        graph.add_conditional_edges("answer", _unless_over("after"), ["after", END])
        graph.add_conditional_edges("after", _unless_over("again"), ["again", END])
        graph.add_conditional_edges("again", _unless_over("after"), ["after", END])
        self._graph = graph.compile()

    async def ask(
        self,
        board: chess.Board,
        history: list[chess.Board],
        question: str,
        turns: list[Turn],
        connection: Connection,
        marks: list[Mark] | None = None,
        wanted: Wanted = NO_EXTRAS,
    ) -> ChatReply:
        """``marks`` are the squares and arrows on the board now."""
        state = await self._graph.ainvoke(
            {
                "board": board,
                "history": history,
                "question": question,
                "turns": turns,
                "marks": marks or [],
                "wanted": wanted,
                "connection": connection,
                "lookup": None,
                "lookups": 0,
                "tries": 1,
            }
        )
        result: ChatReply = state["result"]
        if state["lookup"]:
            result.looked_up = state["lookup"].facts
        if result.error:
            outcome = "no answer"
        elif result.denied:
            outcome = "blocked by policy"
        elif result.marks_denied:
            outcome = "answered, drawing left out by policy"
        else:
            outcome = "answered"
        log.info(
            "chat: %s, %d engine lookups, %d replies", outcome, state["lookups"], state["tries"]
        )
        return result

    async def _facts(self, state: State) -> State:
        async def stay() -> bool:
            return False

        board = state["board"]
        return {
            "sheet": await fact_sheet(
                board, state["history"], self._engine, stay, state["wanted"], self._tablebase
            ),
            "about_question": question_facts(board, state["question"]),
            "about_marks": board_facts(board, state["marks"]),
        }

    async def _before(self, state: State) -> State:
        tools = [ANALYZE_LINE["function"]["name"]]
        decision = self._guard.before(CHAT, state["connection"], _given(state), tools)
        if not decision.allow:
            return {"result": ChatReply(denied=decision.reasons)}
        return {}

    async def _ask(self, state: State) -> State:
        board, sheet = state["board"], state["sheet"]
        commentary = self._analysis.finished(board, sheet, state["connection"])
        log.info("chat: given the saved analysis of %d panels for this position", len(commentary))
        system = prompts.chat_prompt(
            board, sheet.panels, state["about_question"], state["about_marks"], commentary
        )
        messages: list[BaseMessage] = [SystemMessage(system)]
        for turn in state["turns"]:
            elsewhere = turn.fen != board.fen()
            note = f"(About another position, {turn.fen}) " if elsewhere else ""
            messages += [HumanMessage(note + turn.question), AIMessage(turn.reply)]
        messages.append(HumanMessage(state["question"]))
        return await self._converse(state, messages, may_call=True)

    async def _look_up(self, state: State) -> State:
        message = state["messages"][-1]
        assert isinstance(message, AIMessage)
        lookup: Lookup | None = None
        answers = []
        for number, call in enumerate(message.tool_calls):
            moves = call["args"].get("moves")
            if number:
                log.info("chat: a second tool call was refused; one is allowed per question")
                text = ONLY_ONE
            elif call["name"] != ANALYZE_LINE["function"]["name"] or not _is_line(moves):
                log.warning("chat: the model's tool call could not be read")
                text = UNREADABLE
            else:
                log.info("chat: tool %s, %d moves", call["name"], len(moves))
                log.debug("chat: looking up %s", " ".join(moves))
                lookup = await look_up(state["board"], moves, self._engine)
                text = "\n".join(fact.text for fact in lookup.facts)
            answers.append(ToolMessage(text, tool_call_id=call["id"] or ""))
        answers += [
            ToolMessage(UNREADABLE, tool_call_id=call["id"] or "")
            for call in message.invalid_tool_calls
        ]
        return {
            "messages": [*state["messages"], *answers],
            "lookup": lookup,
            "lookups": 1 if lookup else 0,
        }

    async def _answer(self, state: State) -> State:
        return await self._converse(state, state["messages"], may_call=False)

    async def _converse(self, state: State, messages: list[BaseMessage], may_call: bool) -> State:
        try:
            model = self._model_for(state["connection"])
            message = await model.converse(messages, [ANALYZE_LINE], may_call)
        except ModelError as error:
            return {"result": ChatReply(error=str(error))}
        return {"messages": [*messages, message]}

    async def _again(self, state: State) -> State:
        return await self._converse(state, state["messages"], may_call=False)

    async def _after(self, state: State) -> State:
        raw = state["messages"][-1].text
        text, drawn = read_drawing(raw)
        if not text:
            log.warning("chat: the model's reply was empty")
            return {"result": ChatReply(error=NO_ANSWER)}
        log.debug("chat: reply of %d characters with %d marks", len(text), len(drawn))
        facts, boards = _given(state), [state["board"]]
        if state["lookup"]:
            facts = facts + state["lookup"].facts
            boards += state["lookup"].boards
        here = state["board"].fen()
        said = "\n".join(turn.reply for turn in state["turns"] if turn.fen == here)
        decision = self._guard.after_chat(
            text, facts, boards, said, state["lookups"], read_working(raw)
        )
        if not decision.allow and state["tries"] < TRIES:
            log.info("chat: the reply failed %d checks; asking once more", len(decision.reasons))
            reasons = "\n".join(f"- {reason}" for reason in decision.reasons)
            again = HumanMessage(AGAIN.format(reasons=reasons))
            return {"messages": [*state["messages"], again], "tries": state["tries"] + 1}
        if not decision.allow:
            return {"result": ChatReply(denied=decision.reasons)}
        if not drawn:
            return {"result": ChatReply(reply=text)}

        shown = {arrow for fact in facts for arrow in fact.arrows}
        known = [
            not mark.dest
            or (mark.orig, mark.dest) in shown
            or any(is_possible(board, mark.orig, mark.dest) for board in boards)
            for mark in drawn
        ]
        drawing = self._guard.drawing(drawn, known)
        if not drawing.allow:
            return {"result": ChatReply(reply=text, marks_denied=drawing.reasons)}
        marks = [Mark(orig=mark.orig, dest=mark.dest, source="tutor") for mark in drawn]
        return {"result": ChatReply(reply=text, marks=marks)}


def _given(state: State) -> list[Fact]:
    """Every fact the agent is given before it looks anything up."""
    panels = state["sheet"].panels.values()
    return (
        [fact for facts in panels for fact in facts]
        + state["about_question"]
        + state["about_marks"]
    )


def _is_line(moves: Any) -> bool:
    return isinstance(moves, list) and moves != [] and all(isinstance(move, str) for move in moves)


def _unless_over(following: str) -> Callable[[State], str]:
    return lambda state: END if "result" in state else following


def _after_asking(state: State) -> str:
    if "result" in state:
        return END
    message = state["messages"][-1]
    assert isinstance(message, AIMessage)
    return "look_up" if message.tool_calls or message.invalid_tool_calls else "after"

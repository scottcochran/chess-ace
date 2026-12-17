import asyncio
import json
from pathlib import Path

import chess
import httpx
import pytest
from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from test_analysis import KEY, FakeModel, completion, settings

from ace.agents import prompts
from ace.agents.schema import CORE, GROUPS
from ace.api.app import create_app
from ace.cache import Cache
from ace.engine import Engine, Line, Score
from ace.facts.line import look_up, question_facts
from ace.graph.analysis import Analysis
from ace.graph.chat import ANALYZE_LINE, NO_ANSWER, ONLY_ONE, Chat, Turn
from ace.policy.guard import NO_BUNDLE, Guard
from ace.providers.client import ChatModel, ModelError

START = chess.Board()
MATE_NEXT = chess.Board("r1bqkbnr/pppp1ppp/2n5/4p2Q/2B1P3/8/PPPP1PPP/RNB1K1NR w KQkq - 0 4")


class FakeEngine:
    """Plays the first legal move, or a chosen best move, and scores it +0.2."""

    available = True

    def __init__(self, best: str = "e2e4") -> None:
        self.best = best
        self.asked: list[str] = []

    async def lines(self, board, count, moves=None):
        self.asked.append(board.fen())
        legal = [move.uci() for move in moves or board.legal_moves]
        first = self.best if self.best in legal else legal[0]
        return [Line(moves=[first], score=Score(cp=20))]

    async def close(self):
        pass


class Talker(FakeModel):
    """Gives its replies in turn, keeping the messages it was sent."""

    def __init__(self, *replies: AIMessage | str | Exception) -> None:
        super().__init__()
        self.lines = list(replies)
        self.heard: list[tuple[list, bool]] = []

    async def converse(self, messages, tools, may_call):
        assert tools == [ANALYZE_LINE]
        self.heard.append((list(messages), may_call))
        reply = self.lines.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return AIMessage(reply) if isinstance(reply, str) else reply


def call(*lines: list[str], name: str = "analyze_line") -> AIMessage:
    calls = [{"name": name, "args": {"moves": m}, "id": f"c{n}"} for n, m in enumerate(lines)]
    return AIMessage("", tool_calls=calls)


def chat(model, guard, question="What should I do?", board=START, turns=(), engine=None, marks=()):
    async def work():
        cache, chosen = Cache(None), engine or FakeEngine()
        analysis = Analysis(chosen, cache, guard, lambda _: model)
        talk = Chat(chosen, guard, analysis, lambda _: model)
        return await talk.ask(
            board, [], question, list(turns), settings().connection(), list(marks)
        )

    return asyncio.run(work())


# Facts about a question


@pytest.mark.parametrize(
    ("board", "question", "expected"),
    [
        (START, "What if I play Nf3?", ["Nf3 is a legal move for White now."]),
        (
            START,
            "Can I play Qh5",
            [
                "Neither side can play Qh5 in the current position. "
                "White's queen on d1 is blocked by White's pawn on e2."
            ],
        ),
        (START, "And Nf6?", ["Nf6 is not a move for White, who is to move."]),
        (MATE_NEXT, "Why is the Qh5 strong?", ["White already has a queen on h5."]),
        (START, "Is e4 good? What about the centre?", []),
        (START, "Nf3 or Nf3 or Nc3?", ["Nf3 is a legal", "Nc3 is a legal"]),
    ],
)
def test_moves_in_a_question_are_checked(board, question, expected):
    found = question_facts(board, question)
    assert len(found) == len(expected)
    assert all(fact.text.startswith(text) for fact, text in zip(found, expected, strict=True))
    assert [fact.id for fact in found] == [f"question.{n + 1}" for n in range(len(found))]


@pytest.mark.parametrize(
    ("fen", "move", "reason"),
    [
        (START.fen(), "Qd2", "White's own pawn on d2 is there."),
        (START.fen(), "Qe4", "White's queen on d1 does not move that way."),
        (START.fen(), "Rh5", ""),
        ("4k3/8/8/8/8/8/8/4K3 w - - 0 1", "Qe4", "White has no queen."),
        ("4r1k1/8/8/8/8/8/4Q3/4K3 w - - 0 1", "Qd3", "It would leave White's king in check."),
        ("4k3/8/8/8/8/8/8/r3K2R b - - 0 1", "Rb3", "Black's rook on a1 does not move that way."),
        ("6k1/8/8/3p4/8/1p6/8/Q3K3 w - - 0 1", "Kg1", "White's king on e1 does not move that way."),
        ("6k1/8/5p2/8/3p4/8/8/B3K3 w - - 0 1", "Bg7", "is blocked by Black's pawn on d4."),
    ],
)
def test_an_impossible_move_gets_a_reason_only_when_it_is_clear(fen, move, reason):
    text = lookup(chess.Board(fen), [move]).facts[0].text
    assert f"cannot play {move}." in text
    assert text.endswith(
        f"{reason} Nothing was analyzed." if reason else f"{move}. Nothing was analyzed."
    )


# Looking up a line


def lookup(board, moves, engine=None):
    return asyncio.run(look_up(board, moves, engine or FakeEngine()))


def test_a_line_is_scored_and_compared():
    found = lookup(START, ["1. Nf3 d5"])
    texts = [fact.text for fact in found.facts]
    assert texts[0] == "After 1. Nf3 d5, Stockfish's score is +0.2: about equal."
    assert texts[1].startswith("Best play then continues 2. ")
    assert texts[2] == "Stockfish's first choice in this position is e4 (+0.2)."
    single = lookup(START, ["Nf3"]).facts[2].text
    assert single.endswith("The difference between the two moves is too small to matter.")
    assert [fact.id for fact in found.facts] == ["line.1", "line.2", "line.3"]
    assert len(found.boards) == 2
    assert "e4 is Stockfish's first choice" in lookup(START, ["e4"]).facts[2].text


@pytest.mark.parametrize(
    ("board", "moves", "text"),
    [
        (START, ["Qh5"], "In this position, White cannot play Qh5."),
        (START, ["e4", "e5", "Ke3"], "After 1. e4 e5, White cannot play Ke3."),
        (START, ["e4", "--"], "After 1. e4, Black cannot play --."),
        (START, ["x" * 500], "White cannot play xxxxxxxxxx."),
        (START, [], "No moves were given"),
        (MATE_NEXT, ["Qxf7#"], "After 4. Qxf7#: Checkmate. White wins."),
    ],
)
def test_lines_that_need_no_engine(board, moves, text):
    engine = FakeEngine()
    found = lookup(board, moves, engine)
    assert len(found.facts) == 1 and text in found.facts[0].text
    assert engine.asked == []


def test_a_long_line_is_cut():
    moves = ["Nf3", "Nf6", "Ng1", "Ng8"] * 5
    assert len(lookup(START, moves).boards) == 12


def test_a_line_without_stockfish_has_no_score(monkeypatch):
    monkeypatch.setattr("ace.engine.find_stockfish", lambda: None)
    found = lookup(START, ["e4"], Engine(Cache(None)))
    assert "has no score. Stockfish was not found." in found.facts[0].text


# The conversation


def test_what_if_is_answered_with_an_engine_line(guard):
    model = Talker(call(["Nf3"]), "Nf3 is fine, and the game stays level.")
    result = chat(model, guard, "What if I play Nf3?")
    assert result.reply == "Nf3 is fine, and the game stays level."
    assert result.looked_up[0].text.startswith("After 1. Nf3, Stockfish's score is +0.2")
    (first, may_call), (second, may_call_again) = model.heard
    assert (may_call, may_call_again) == (True, False)
    assert "question.1: Nf3 is a legal move" in first[0].text
    assert isinstance(second[-1], ToolMessage) and "+0.2" in second[-1].text


def test_a_plain_question_makes_one_call(guard):
    model = Talker("Start with the centre.")
    result = chat(model, guard)
    assert (result.reply, result.looked_up, len(model.heard)) == ("Start with the centre.", [], 1)
    system = model.heard[0][0][0].text
    assert all(f"{agent}.1:" in system for group in CORE for agent in GROUPS[group])


def test_only_one_line_is_looked_up(guard):
    model = Talker(call(["Nf3"], ["Nc3"]), "Nf3 is fine.")
    result = chat(model, guard)
    assert "Nf3" in result.looked_up[0].text
    answers = [m.text for m in model.heard[1][0] if isinstance(m, ToolMessage)]
    assert len(answers) == 2 and answers[1] == ONLY_ONE


def test_asking_for_the_tool_again_gets_no_second_lookup(guard):
    model = Talker(call(["Nf3"]), call(["Nc3"]))
    result = chat(model, guard)
    assert result.error == NO_ANSWER and result.reply is None
    assert len(model.heard) == 2 and "Nf3" in result.looked_up[0].text


@pytest.mark.parametrize(
    "odd",
    [
        call("Nf3"),  # A string in place of a list
        call([3]),
        call([]),
        call(["Nf3"], name="delete_files"),
        AIMessage(
            "",
            invalid_tool_calls=[
                {"name": "analyze_line", "args": "{", "id": "c0", "error": "", "type": "x"}
            ],
        ),
    ],
)
def test_unreadable_tool_calls_are_not_run(guard, odd):
    model = Talker(odd, "I cannot tell.")
    result = chat(model, guard)
    assert (result.reply, result.looked_up) == ("I cannot tell.", [])
    assert "could not be read" in model.heard[1][0][-1].text


def test_impossible_move_is_blocked_but_the_lookup_is_shown(guard):
    result = chat(Talker(call(["Nf3"]), "After that, Qxf7 wins."), guard)
    assert result.reply is None
    assert result.denied == ["It mentions a move that is not possible here: Qxf7."]
    assert result.looked_up


@pytest.mark.parametrize(
    ("replies", "allowed"),
    [
        (["Nc6 develops a piece."], False),
        ([call(["Nf3"]), "Then Nc6 develops a piece."], True),
    ],
)
def test_moves_after_the_line_are_known_only_once_looked_up(guard, replies, allowed):
    assert (chat(Talker(*replies), guard).reply is not None) == allowed


def test_the_tutor_may_say_a_move_is_impossible(guard):
    assert chat(Talker("Qh5 is blocked by your pawn."), guard, "Can I play Qh5?").reply


def test_too_long_and_empty_replies(guard):
    assert chat(Talker("x" * 1501), guard).denied == ["It is empty or longer than allowed."]
    assert chat(Talker("  "), guard).error == NO_ANSWER


def test_failures_are_explained(guard):
    assert chat(Talker(ModelError("Limit reached.")), guard).error == "Limit reached."
    late = chat(Talker(call(["Nf3"]), ModelError("Limit reached.")), guard)
    assert late.error == "Limit reached." and late.looked_up


def test_no_bundle_means_no_call(tmp_path):
    model = Talker()
    assert chat(model, Guard(tmp_path / "none.tar.gz")).denied == [NO_BUNDLE]
    assert model.heard == []


def test_earlier_turns_are_sent_and_marked_when_about_another_position(guard):
    after = chess.Board()
    after.push_san("e4")
    turns = [Turn(after.fen(), "Why Nc6?", "Nc6 is natural."), Turn(START.fen(), "Hi", "Hello.")]
    model = Talker("Nc6 again.")
    result = chat(model, guard, turns=turns)
    assert result.denied, "a move from another position is not known here"
    messages = model.heard[0][0]
    assert [type(m) for m in messages] == [SystemMessage] + [HumanMessage, AIMessage] * 2 + [
        HumanMessage
    ]
    assert "another position" in messages[1].text and "another position" not in messages[3].text
    assert chat(Talker("Nc6 again."), guard, turns=[Turn(START.fen(), "?", "Nc6.")]).reply


def test_finished_panels_are_included_without_another_call(guard):
    async def work():
        cache, engine = Cache(None), FakeEngine()
        section = {"summary": "Centre first.", "points": [], "lines": [], "squares": []}
        model = Talker("Yes.", "Yes.")
        model.replies = {"mpt": json.dumps({a: section for a in GROUPS["mpt"]})}
        analysis = Analysis(engine, cache, guard, lambda _: model)
        talk = Chat(engine, guard, analysis, lambda _: model)
        connection = settings().connection()
        await talk.ask(START, [], "Well?", [], connection)
        async for _ in analysis.run(START, [], connection, ["mpt"]):
            pass
        await talk.ask(START, [], "Well?", [], connection)
        return model

    model = asyncio.run(work())
    before, after = (messages[0].text for messages, _ in model.heard)
    assert "Centre first." not in before and "time: Centre first." in after
    assert len(model.asked) == 1


def test_chat_prompt_does_not_expire_saved_commentary(monkeypatch, tmp_path: Path):
    for path in prompts.FOLDER.glob("*.md"):
        (tmp_path / path.name).write_bytes(path.read_bytes())
    monkeypatch.setattr(prompts, "FOLDER", tmp_path)
    version = prompts.version.__wrapped__
    before = version()
    (tmp_path / "chat.md").write_text("Different.")
    assert version() == before
    (tmp_path / "time.md").write_text("Different.")
    assert version() != before


# The API


def test_chat_over_http(guard):
    model = Talker("Develop your pieces.")
    cache = Cache(None)
    app = create_app(
        engine=FakeEngine(),
        settings=settings(),
        cache=cache,
        guard=guard,
        model_for=lambda _: model,
    )
    body = {"fen": START.fen(), "question": "What now?"}
    with TestClient(app, base_url="http://127.0.0.1:8000") as api:
        response = api.post("/api/v1/chat", json=body)
        assert response.json() == {
            "reply": "Develop your pieces.",
            "error": None,
            "denied": None,
            "looked_up": [],
            "marks": [],
            "marks_denied": None,
        }
        turn = {"fen": START.fen(), "question": "?", "reply": "!"}
        for bad in ({"question": ""}, {"question": "x" * 1001}, {"turns": [turn] * 7}):
            assert api.post("/api/v1/chat", json=body | bad).status_code == 422
        wrong = {"turns": [turn | {"fen": "nonsense"}]}
        assert "Invalid FEN" in api.post("/api/v1/chat", json=body | wrong).json()["detail"]
    assert all(KEY not in message.text for messages, _ in model.heard for message in messages)


# The client, against a pretend provider


def converse(handler, may_call=True) -> AIMessage:
    http = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    model = ChatModel(settings().connection(), http)
    return asyncio.run(model.converse([HumanMessage("Hi")], [ANALYZE_LINE], may_call))


@pytest.mark.parametrize(("may_call", "choice"), [(True, "auto"), (False, "none")])
def test_client_sends_the_tool(may_call, choice):
    bodies = []

    def handler(request):
        assert request.url.path == "/v1/chat/completions"
        bodies.append(json.loads(request.content))
        return completion("Hello.")

    assert converse(handler, may_call).text == "Hello."
    assert bodies[0]["tool_choice"] == choice
    assert bodies[0]["tools"][0]["function"]["name"] == "analyze_line"


def test_client_asks_without_tools_when_they_are_refused():
    bodies = []

    def handler(request):
        bodies.append(json.loads(request.content))
        return httpx.Response(400, json={}) if len(bodies) == 1 else completion("Hello.")

    assert converse(handler).text == "Hello."
    assert len(bodies) == 2 and "tools" not in bodies[1]


def test_client_gives_up_after_the_second_refusal():
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(400, json={})

    with pytest.raises(ModelError, match="error 400"):
        converse(handler)
    assert len(calls) == 2

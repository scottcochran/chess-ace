"""Console logging (ADR 17): the levels, what each event logs, and that no key reaches a line."""

import asyncio
import json
import logging

import chess
import httpx
import openai
import pytest
from fastapi.testclient import TestClient
from langchain_core.messages import HumanMessage
from pydantic import SecretStr

from ace import logs
from ace.agents.schema import GROUPS
from ace.api.app import create_app
from ace.cache import Cache
from ace.engine import Engine
from ace.policy.guard import Guard
from ace.providers.client import ChatModel, ModelError
from ace.providers.settings import Settings

KEY = "sk-test-log-key-0987654321"
SECTION = {"summary": "Fine.", "points": [], "lines": [], "squares": []}
BASE = "http://127.0.0.1:8000"


class FakeModel:
    async def reply(self, system, user, name, schema):
        return json.dumps({agent: SECTION for agent in GROUPS[name]})


@pytest.fixture
def no_engine(monkeypatch):
    monkeypatch.setattr("ace.engine.find_stockfish", lambda: None)


@pytest.fixture
def app(no_engine, guard):
    cache = Cache(None)
    return create_app(
        engine=Engine(cache),
        settings=Settings({"MAMMOUTH_API_KEY": KEY}),
        cache=cache,
        guard=guard,
        model_for=lambda _: FakeModel(),
    )


@pytest.fixture
def restore_logging():
    root, ace = logging.getLogger(), logging.getLogger("ace")
    uvicorn = logging.getLogger("uvicorn")
    before = (root.handlers[:], root.level, ace.level, uvicorn.level)
    yield
    root.handlers[:] = before[0]
    root.setLevel(before[1])
    ace.setLevel(before[2])
    uvicorn.setLevel(before[3])


def lines(caplog, level: int, logger: str = "ace") -> list[str]:
    return [
        record.getMessage()
        for record in caplog.records
        if record.levelno == level and record.name.startswith(logger)
    ]


def test_trace_is_a_level_below_debug():
    assert logs.TRACE < logging.DEBUG
    assert logging.getLevelName(logs.TRACE) == "TRACE"


@pytest.mark.parametrize(
    ("name", "level"),
    [
        (None, logging.INFO),
        ("", logging.INFO),
        ("error", logging.ERROR),
        ("WARNING", logging.WARNING),
        ("Info", logging.INFO),
        (" debug ", logging.DEBUG),
        ("TRACE", logs.TRACE),
    ],
)
def test_level_names_are_read(name, level):
    assert logs.level_from(name) == (level, None)


def test_unknown_level_falls_back_to_info_and_says_so():
    level, complaint = logs.level_from("verbose")
    assert level == logging.INFO
    assert complaint and "verbose" not in complaint and "TRACE" in complaint


def test_setup_formats_lines_and_keeps_other_libraries_quiet(restore_logging, capsys):
    assert logs.setup("debug") == logging.DEBUG
    logging.getLogger("ace.example").debug("a line")
    logging.getLogger("httpx").info("a library's line")
    shown = capsys.readouterr().err
    assert " DEBUG   - ace.example: a line" in shown
    assert "a library's line" not in shown
    assert "Logging at DEBUG" in shown


def test_trace_warns_that_it_shows_private_text(restore_logging, capsys):
    logs.setup("trace")
    assert "TRACE shows whole prompts" in capsys.readouterr().err


def test_long_values_are_cut_off():
    text = logs.shown("x" * (logs.MAX_SHOWN + 50))
    assert text.endswith("(50 more characters)")
    assert logs.shown({"a": "line\nbreak"}) == '{"a": "line\\nbreak"}'


def test_outline_gives_shape_without_content():
    assert logs.outline({"model": "m", "fact_ids": ["a", "b"], "n": 2}) == (
        "{model: 1 characters, fact_ids: 2 items, n: 2}"
    )


def test_a_hidden_key_is_replaced_in_any_record(caplog):
    caplog.set_level(logs.TRACE)
    logs.hide("secret-value-123456")
    log = logging.getLogger("ace.example")
    log.info("sent %s to the model", "secret-value-123456")
    try:
        raise RuntimeError("secret-value-123456")
    except RuntimeError:
        log.exception("failed")
    assert "secret-value-123456" not in caplog.records[0].getMessage()
    assert logs.HIDDEN in caplog.records[0].getMessage()
    formatted = logs._Formatter(logs.FORMAT).format(caplog.records[1])
    assert "secret-value-123456" not in formatted and logs.HIDDEN in formatted


def test_every_policy_invocation_is_logged_with_its_result(app, caplog):
    caplog.set_level(logging.INFO)
    with TestClient(app, base_url=BASE) as api:
        api.post("/api/v1/analysis", json={"fen": chess.STARTING_FEN})
    decisions = [line for line in lines(caplog, logging.INFO, "ace.policy") if "policy " in line]
    agents = [agent for group in ("mpt", "cca", "tps") for agent in GROUPS[group]]
    for agent in agents:
        assert any(line.startswith(f"policy {agent}/pre: ") for line in decisions), agent
    asked = [line for line in decisions if "/post: " in line]
    assert asked and all(": allow (" in line or ": deny (" in line for line in decisions)


def test_a_denial_is_logged_with_its_reasons(guard, caplog):
    caplog.set_level(logging.INFO)
    decision = guard.after_chat("x" * 5000, [], [chess.Board()], "", 0)
    assert not decision.allow
    (line,) = lines(caplog, logging.INFO, "ace.policy")
    assert line.startswith("policy chat/post: deny (")
    assert "It is empty or longer than allowed." in line


def test_no_bundle_is_logged_as_a_denial(tmp_path, caplog):
    caplog.set_level(logging.INFO)
    guard = Guard(tmp_path / "missing.tar.gz")
    guard.drawing([], [])
    assert "policy chat/marks: deny, not asked: the bundle is not built" in lines(
        caplog, logging.INFO, "ace.policy"
    )


def test_policy_input_and_output_are_shown_at_trace_only(guard, caplog):
    caplog.set_level(logs.TRACE)
    guard.after_chat("Play Nf3 now.", [], [chess.Board()], "", 0)
    debug = lines(caplog, logging.DEBUG, "ace.policy")
    traced = lines(caplog, logs.TRACE, "ace.policy")
    assert debug == [
        "policy chat/post asked: {reply: {text: 13 characters, moves: 1 items, lookups: 0, "
        "claims: 0 items, working: 0 items, unbacked: 0 items}}"
    ]
    assert any(
        line.startswith("policy chat/post input: ") and "Play Nf3 now." in line for line in traced
    )
    assert any(line.startswith('policy chat/post output: {"allow": true') for line in traced)
    assert "Play Nf3 now." not in " ".join(debug + lines(caplog, logging.INFO, "ace.policy"))


def test_each_api_request_is_logged_with_one_id(app, caplog):
    caplog.set_level(logging.INFO)
    with TestClient(app, base_url=BASE) as api:
        api.post("/api/v1/analysis", json={"fen": chess.STARTING_FEN})
        api.get("/api/v1/health")
    requests = [r for r in caplog.records if r.name == "ace.api.logged"]
    assert [r.getMessage().rsplit(" in ", 1)[0] for r in requests] == [
        "POST /api/v1/analysis 200",
        "GET /api/v1/health 200",
    ]
    first, second = requests[0].request, requests[1].request
    assert first != second and logs.NO_REQUEST not in (first, second)
    policy = [r.request for r in caplog.records if r.name == "ace.policy.guard"]
    assert policy and set(policy) == {first}


def test_a_refused_caller_is_a_warning(app, caplog):
    caplog.set_level(logging.INFO)
    with TestClient(app, base_url="http://evil.example") as api:
        assert api.get("/api/v1/health").status_code == 403
    (line,) = lines(caplog, logging.WARNING, "ace.api.logged")
    assert line.startswith("GET /api/v1/health 403 in ")


def test_request_bodies_are_shown_at_trace_except_settings(app, caplog):
    caplog.set_level(logs.TRACE)
    with TestClient(app, base_url=BASE) as api:
        api.post("/api/v1/positions", json={"fen": chess.STARTING_FEN})
        api.post("/api/v1/settings", json={"provider": "groq", "key": "typed-key-13579"})
        api.post("/api/v1/settings", json={"provider": "typed-key-24680", "key": 7})
    traced = lines(caplog, logs.TRACE, "ace.api.logged")
    assert len(traced) == 1 and chess.STARTING_FEN in traced[0]
    assert "typed-key" not in caplog.text
    assert "Settings: provider groq, model" in caplog.text
    assert "a key was entered" in caplog.text


def test_bodies_are_not_shown_at_debug(app, caplog):
    caplog.set_level(logging.DEBUG)
    with TestClient(app, base_url=BASE) as api:
        api.post("/api/v1/games/pgn", json={"pgn": "1. e4 e5 2. Nf3 *"})
    assert "Nf3" not in caplog.text


def model(handler) -> ChatModel:
    settings = Settings({"MAMMOUTH_API_KEY": KEY})
    http = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    return ChatModel(settings.connection(), http)


def test_a_model_call_logs_tokens_and_time_and_text_only_at_trace(caplog):
    caplog.set_level(logs.TRACE)

    def answer(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "id": "1",
                "object": "chat.completion",
                "created": 0,
                "model": "m",
                "choices": [
                    {
                        "index": 0,
                        "finish_reason": "stop",
                        "message": {"role": "assistant", "content": "Knights before bishops."},
                    }
                ],
                "usage": {"prompt_tokens": 11, "completion_tokens": 5, "total_tokens": 16},
            },
        )

    asyncio.run(model(answer).converse([HumanMessage("Which piece first?")], [], may_call=False))
    (info,) = lines(caplog, logging.INFO, "ace.providers.client")
    assert "chat: 11 tokens in, 5 out, " in info and info.endswith(" ms")
    lower = " ".join(lines(caplog, logging.DEBUG) + lines(caplog, logging.INFO))
    assert "Which piece first?" not in lower and "Knights before bishops." not in lower
    traced = " ".join(lines(caplog, logs.TRACE, "ace.providers.client"))
    assert "Which piece first?" in traced and "Knights before bishops." in traced
    assert KEY not in caplog.text


def test_a_failed_model_call_is_a_warning_without_the_providers_text(caplog):
    caplog.set_level(logs.TRACE)

    def refuse(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            401, json={"error": {"message": f"Bad key {KEY[:12]}… provider text"}}
        )

    with pytest.raises(ModelError):
        asyncio.run(model(refuse).converse([HumanMessage("Hello")], [], may_call=False))
    (warning,) = lines(caplog, logging.WARNING, "ace.providers.client")
    assert "failed after" in warning and "AuthenticationError (status 401)" in warning
    assert "provider text" not in caplog.text
    assert openai.AuthenticationError.__name__ in warning


def test_startup_says_what_is_ready(app, caplog, no_engine, guard):
    caplog.set_level(logging.INFO)
    create_app(
        engine=Engine(Cache(None)),
        settings=Settings({}),
        cache=Cache(None),
        guard=guard,
        model_for=lambda _: FakeModel(),
    )
    ready = [line for line in lines(caplog, logging.INFO, "ace.api.app") if "Backend ready" in line]
    assert len(ready) == 1
    assert "provider mammouth" in ready[0] and "not ready for AI analysis" in ready[0]
    assert "Stockfish not found" in ready[0] and "policies revision " in ready[0]


def test_settings_changes_never_log_a_refused_value(caplog):
    caplog.set_level(logs.TRACE)
    settings = Settings({})
    with pytest.raises(Exception, match="not available"):
        settings.choose("misplaced-key-112233", "", key=SecretStr("k"))
    assert "misplaced-key-112233" not in caplog.text


# The log as a stream, for the browser's console (ADR 18).


async def read(events, count: int) -> list[str]:
    return [await anext(events) for _ in range(count)]


def data(event: str) -> dict:
    return json.loads(event.split("data: ", 1)[1])


def test_stream_sends_kept_lines_first_then_new_ones(caplog):
    caplog.set_level(logging.INFO)
    source = logs.Stream()
    log = logging.getLogger("ace.example.stream")
    log.addHandler(source)

    async def run() -> list[str]:
        log.info("before the reader joined")
        events = logs.follow(source)
        seen = await read(events, 2)
        log.warning("after the reader joined")
        seen += await read(events, 1)
        assert source.readers == 1
        await events.aclose()
        return seen

    try:
        connected, earlier, new = asyncio.run(run())
    finally:
        log.removeHandler(source)
    assert connected == ": connected\n\n"
    assert earlier.startswith("id: 1\ndata: ")
    assert data(earlier) == {
        "id": 1,
        "time": data(earlier)["time"],
        "level": "INFO",
        "request": logs.NO_REQUEST,
        "logger": "ace.example.stream",
        "message": "before the reader joined",
        "earlier": True,
    }
    assert data(new)["level"] == "WARNING" and "earlier" not in data(new)
    assert source.readers == 0


def test_stream_keeps_only_the_latest_lines_and_resumes_after_an_id():
    source = logs.Stream()
    log = logging.getLogger("ace.example.kept")
    log.setLevel(logging.INFO)
    log.addHandler(source)
    try:
        for number in range(logs.KEPT_LINES + 5):
            log.info("line %d", number)

        async def run(after: int) -> list[dict]:
            _, kept = source.join(after)
            return kept

        kept = asyncio.run(run(0))
        resumed = asyncio.run(run(logs.KEPT_LINES + 3))
    finally:
        log.removeHandler(source)
    assert len(kept) == logs.KEPT_LINES and kept[0]["message"] == "line 5"
    assert [line["message"] for line in resumed] == [
        f"line {logs.KEPT_LINES + 3}",
        f"line {logs.KEPT_LINES + 4}",
    ]


def test_a_slow_reader_loses_the_oldest_lines_and_is_told_how_many():
    source = logs.Stream()
    log = logging.getLogger("ace.example.slow")
    log.setLevel(logging.INFO)
    log.addHandler(source)

    async def run() -> list[str]:
        events = logs.follow(source)
        await read(events, 1)
        for number in range(logs.READER_LINES + 7):
            log.info("line %d", number)
        seen = await read(events, 2)
        await events.aclose()
        return seen

    try:
        dropped, first = asyncio.run(run())
    finally:
        log.removeHandler(source)
    assert dropped == "event: dropped\ndata: 7\n\n"
    assert data(first)["message"] == "line 7"


def test_a_quiet_stream_shows_it_is_still_there():
    async def run() -> list[str]:
        events = logs.follow(logs.Stream(), heartbeat=0.01)
        seen = await read(events, 2)
        await events.aclose()
        return seen

    assert asyncio.run(run()) == [": connected\n\n", ": still here\n\n"]


def test_a_fifth_reader_is_refused(app, caplog):
    caplog.set_level(logging.DEBUG)
    source = logs.stream()

    async def fill() -> None:
        for _ in range(logs.MAX_READERS):
            source.join()

    asyncio.run(fill())
    try:
        with TestClient(app, base_url=BASE) as api:
            refused = api.get("/api/v1/logs")
    finally:
        source._readers.clear()
    assert refused.status_code == 429
    assert "Too many pages are reading the log" in refused.json()["detail"]
    assert any("A log reader was refused" in line for line in lines(caplog, logging.WARNING))
    # The stream's own request is not worth an INFO line.
    assert not any("/api/v1/logs" in line for line in lines(caplog, logging.INFO))
    assert any("GET /api/v1/logs 429" in line for line in lines(caplog, logging.DEBUG))


def test_the_stream_never_carries_a_key(app, caplog):
    caplog.set_level(logs.TRACE)
    source = logs.stream()

    async def kept() -> list[dict]:
        reader, earlier = source.join()
        source.leave(reader)
        return earlier

    start = asyncio.run(kept())[-1]["id"] if asyncio.run(kept()) else 0
    with TestClient(app, base_url=BASE) as api:
        api.post("/api/v1/settings", json={"provider": "groq", "key": "stream-key-97531"})
        api.post("/api/v1/settings", json={"provider": "stream-key-86420", "key": 3})
        api.post("/api/v1/analysis", json={"fen": chess.STARTING_FEN})
    logging.getLogger("ace.example").error("sent %s and %s", KEY, "stream-key-97531")
    carried = [line for line in asyncio.run(kept()) if line["id"] > start]
    text = json.dumps(carried)
    assert any(line["message"].startswith("policy material/pre input: ") for line in carried)
    assert logs.HIDDEN in text
    assert KEY not in text and "stream-key" not in text


def test_ending_the_stream_lets_every_reader_go():
    source = logs.Stream()

    async def run() -> list[str]:
        events = logs.follow(source, heartbeat=30)
        seen = await read(events, 1)
        source.end()
        seen += [event async for event in events]
        return seen

    assert asyncio.run(run()) == [": connected\n\n"]
    assert source.readers == 0
    with pytest.raises(logs.TooManyReaders):
        asyncio.run(run())

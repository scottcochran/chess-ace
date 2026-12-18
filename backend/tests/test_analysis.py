import asyncio
import json

import chess
import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from ace import logs
from ace.agents import prompts
from ace.agents.schema import GROUPS, read_sections, reply_schema
from ace.api.app import create_app
from ace.cache import Cache
from ace.engine import Engine
from ace.errors import AceError
from ace.facts.service import BUILDERS, build
from ace.graph.analysis import Analysis
from ace.policy.guard import Guard
from ace.providers.client import ChatModel, ModelError
from ace.providers.settings import Settings

KEY = "sk-test-do-not-leak-1234567890"
SECTION = {"summary": "Fine.", "points": [], "lines": [], "squares": []}


class FakeModel:
    """Answers like a model, recording what it was asked."""

    def __init__(self, replies: dict[str, object] | None = None) -> None:
        self.asked: list[tuple[str, str, str]] = []
        self.replies = replies or {}

    async def reply(self, system, user, name, schema):
        self.asked.append((name, system, user))
        answer = self.replies.get(name)
        if isinstance(answer, Exception):
            raise answer
        if isinstance(answer, str):
            return answer
        return json.dumps({agent: SECTION for agent in GROUPS[name]})


@pytest.fixture
def no_engine(monkeypatch):
    monkeypatch.setattr("ace.engine.find_stockfish", lambda: None)


def settings(**env: str) -> Settings:
    return Settings({"MAMMOUTH_API_KEY": KEY, **env})


def analyze(
    model: FakeModel, cache: Cache, guard: Guard, chosen: Settings | None = None, **options
) -> dict:
    async def work():
        analysis = Analysis(Engine(cache), cache, guard, lambda _: model)
        connection = (chosen or settings()).connection()
        found = {}
        async for results in analysis.run(chess.Board(), [], connection, **options):
            found |= results
        return found

    return asyncio.run(work())


def test_three_calls_fill_nine_panels(no_engine, guard):
    model = FakeModel()
    results = analyze(model, Cache(None), guard)
    assert sorted(name for name, _, _ in model.asked) == ["cca", "mpt", "tps"]
    assert set(results) == set(BUILDERS)
    assert all(r.section and not r.error for r in results.values())


def test_each_call_holds_only_its_own_facts(no_engine, guard):
    model = FakeModel()
    analyze(model, Cache(None), guard)
    for group, _, user in model.asked:
        for agent in BUILDERS:
            assert (f"{agent}.1:" in user) == (agent in GROUPS[group])


def test_saved_commentary_is_reused_until_refreshed(no_engine, guard):
    cache, model = Cache(None), FakeModel()
    analyze(model, cache, guard)
    analyze(model, cache, guard)
    assert len(model.asked) == 3
    analyze(model, cache, guard, groups=["cca"], refresh=True)
    assert [name for name, _, _ in model.asked[3:]] == ["cca"]


def test_another_model_does_not_reuse_commentary(no_engine, guard):
    cache, model = Cache(None), FakeModel()
    analyze(model, cache, guard)
    analyze(model, cache, guard, settings(ACE_MODEL="other"))
    assert len(model.asked) == 6


def test_one_failed_group_leaves_the_others(no_engine, guard):
    cache = Cache(None)
    results = analyze(FakeModel({"mpt": ModelError("Limit reached.")}), cache, guard)
    assert results["time"].error == "Limit reached."
    assert results["checks"].section
    again = FakeModel()
    analyze(again, cache, guard)
    assert [name for name, _, _ in again.asked] == ["mpt"]


def test_one_bad_section_leaves_the_others_and_is_not_saved(no_engine, guard):
    cache = Cache(None)
    bad = json.dumps({"checks": SECTION, "captures": {"summary": 3}, "attacks": SECTION})
    results = analyze(FakeModel({"cca": bad}), cache, guard)
    assert results["checks"].section and results["attacks"].section
    assert results["captures"].section is None and results["captures"].error
    again = FakeModel()
    analyze(again, cache, guard)
    assert [name for name, _, _ in again.asked] == ["cca"]


@pytest.mark.parametrize("reply", ["", "Sorry, no.", "[]", "null", '{"checks": null}', "{"])
def test_unusable_replies(reply):
    assert read_sections(reply, ["checks"]) == {"checks": None}


def test_reply_is_tidied():
    section = SECTION | {
        "lines": [["1. e4 e5"], ["1...", "c5", "2.Nf3"], ["... Nge7", "…O-O"], []],
        "squares": ["e4", "e4", "z9"],
    }
    reply = f"```json\n{json.dumps({'checks': section})}\n```"
    found = read_sections(reply, ["checks"])["checks"]
    assert found and found.lines == [["e4", "e5"], ["c5", "Nf3"], ["Nge7", "O-O"]]
    assert found.squares == ["e4"]


def test_schema_is_strict():
    def objects(node):
        if isinstance(node, dict):
            if node.get("type") == "object":
                yield node
            for child in node.values():
                yield from objects(child)

    found = list(objects(reply_schema({"checks": ["checks.1"], "captures": ["captures.1"]})))
    assert len(found) == 5
    for item in found:
        assert item["additionalProperties"] is False
        assert set(item["required"]) == set(item["properties"])


def test_a_section_can_cite_only_its_own_facts():
    schema = reply_schema({"checks": ["checks.1"], "captures": ["captures.1"]})
    point = schema["properties"]["checks"]["properties"]["points"]["items"]
    assert point["properties"]["facts"]["items"]["enum"] == ["checks.1"]


def test_every_agent_has_a_prompt():
    for agents in GROUPS.values():
        text = prompts.system_prompt(list(agents))
        assert all(f'Topic "{name}":' in text for name in agents)
    facts = build(chess.Board())
    assert "White is to move." in prompts.user_prompt(chess.Board(), facts, ["time"])


# Keys


def test_key_from_screen_wins_and_can_be_removed():
    chosen = settings()
    chosen.choose("mammouth", "", key=SecretStr(" typed-key-123 "))
    assert chosen.connection().key.get_secret_value() == "typed-key-123"
    chosen.choose("mammouth", "", key=SecretStr(""))
    assert chosen.connection().key.get_secret_value() == "typed-key-123"
    chosen.remove_key("mammouth")
    assert chosen.connection().key.get_secret_value() == KEY


def test_each_provider_gets_only_its_own_key():
    chosen = settings()
    chosen.choose("groq", "")
    assert chosen.view().model == "openai/gpt-oss-120b"
    with pytest.raises(AceError, match="Add a Groq API key"):
        chosen.connection()


@pytest.mark.parametrize("bad", ["two words", "line\nbreak", "ключ", "x" * 501])
def test_odd_keys_are_refused_without_repeating_them(bad):
    with pytest.raises(AceError) as caught:
        settings().choose("groq", "", key=SecretStr(bad))
    assert bad not in str(caught.value)


def test_key_never_leaks(no_engine, guard, tmp_path, caplog):
    caplog.set_level(logs.TRACE)
    path = tmp_path / "cache.sqlite"
    cache = Cache(path)
    model = FakeModel({"tps": RuntimeError("unexpected")})
    app = create_app(
        engine=Engine(cache),
        settings=settings(),
        cache=cache,
        guard=guard,
        model_for=lambda _: model,
    )
    seen = []
    with TestClient(app, base_url="http://127.0.0.1:8000") as api:
        body = {"provider": "groq", "key": KEY + "-typed"}
        seen.append(api.post("/api/v1/settings", json=body))
        seen.append(api.post("/api/v1/settings", json={"provider": "groq", "key": [KEY]}))
        seen.append(api.post("/api/v1/settings", json={"provider": KEY, "key": KEY}))
        seen.append(api.post("/api/v1/settings", json={"provider": "custom", "url": KEY}))
        seen.append(api.post("/api/v1/settings", json={"provider": "mammouth"}))
        seen.append(api.get("/api/v1/settings"))
        seen.append(api.post("/api/v1/analysis", json={"fen": chess.STARTING_FEN}))
    assert "event: failed" in seen[-1].text
    assert all(KEY not in response.text for response in seen)
    assert KEY not in caplog.text
    assert KEY.encode() not in path.read_bytes()
    assert all(KEY not in system + user for _, system, user in model.asked)
    assert KEY not in repr(settings().connection())


# The API


def test_analysis_streams_groups(no_engine, guard):
    app = create_app(
        engine=Engine(Cache(None)),
        settings=settings(),
        cache=Cache(None),
        guard=guard,
        model_for=lambda _: FakeModel(),
    )
    with TestClient(app, base_url="http://127.0.0.1:8000") as api:
        body = {"fen": chess.STARTING_FEN, "groups": ["mpt", "tps"]}
        text = api.post("/api/v1/analysis", json=body).text
    events = text.strip().split("\n\n")
    assert len(events) == 3 and events[-1].startswith("event: done")
    found = {name for event in events[:2] for name in json.loads(event.removeprefix("data: "))}
    assert found == {*GROUPS["mpt"], *GROUPS["tps"]}


def test_analysis_without_a_key_says_what_to_do():
    app = create_app(engine=Engine(Cache(None)), settings=Settings({}), cache=Cache(None))
    with TestClient(app, base_url="http://127.0.0.1:8000") as api:
        response = api.post("/api/v1/analysis", json={"fen": chess.STARTING_FEN})
    assert response.status_code == 409
    assert "Add a Mammouth API key" in response.json()["detail"]


# The client, against a pretend provider


def ask(handler) -> str:
    http = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    model = ChatModel(settings().connection(), http)
    return asyncio.run(model.reply("system", "user", "mpt", reply_schema({"time": ["time.1"]})))


def completion(text: str, finish: str = "stop") -> httpx.Response:
    message = {"role": "assistant", "content": text}
    choice = {"index": 0, "message": message, "finish_reason": finish}
    body = {"id": "1", "object": "chat.completion", "created": 1, "model": "m"}
    return httpx.Response(200, json=body | {"choices": [choice]})


def test_client_falls_back_when_schemas_are_refused():
    bodies = []

    def handler(request):
        bodies.append(json.loads(request.content))
        return httpx.Response(400, json={}) if len(bodies) == 1 else completion("{}")

    assert ask(handler) == "{}"
    assert "response_format" in bodies[0] and "response_format" not in bodies[1]


@pytest.mark.parametrize(
    ("response", "message"),
    [
        (httpx.Response(401, json={"error": KEY}), "did not accept the API key"),
        (httpx.Response(429, headers={"retry-after": "42"}, json={}), "Try again in 42 s."),
        (httpx.Response(429, json={}), "Try later."),
        (httpx.Response(402, json={}), "Check your credit"),
        (httpx.Response(404, json={}), "no model called gpt-6-luna"),
        (httpx.Response(500, json={}), "error 500"),
        (completion("{", "length"), "cut off"),
    ],
)
def test_client_explains_failures_after_one_call(response, message):
    calls = []

    def handler(request):
        calls.append(request)
        return response

    with pytest.raises(ModelError, match=message) as caught:
        ask(handler)
    assert len(calls) == 1
    assert KEY not in str(caught.value)

import asyncio
import json

import httpx
import pytest
from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from pydantic import SecretStr
from test_analysis import FakeModel, analyze, completion, settings

from ace.agents.schema import reply_schema
from ace.api.app import create_app
from ace.cache import Cache
from ace.engine import Engine
from ace.errors import AceError
from ace.graph.analysis import _cache_key
from ace.graph.chat import ANALYZE_LINE
from ace.policy import bundle
from ace.providers.client import CUT_OFF, ChatModel, ModelError
from ace.providers.settings import PRESETS, Settings, clean_url

HERE, THERE = "https://here.example/v1", "https://there.example/v1"


def key(text: str) -> SecretStr:
    return SecretStr(text)


def test_every_provider_is_allowed_by_the_policies():
    config = json.loads((bundle.SOURCES / "config" / "data.json").read_text())
    assert set(config["providers"]) == set(PRESETS)


def test_presets_are_complete():
    for preset in PRESETS.values():
        assert preset.id == "custom" or clean_url(preset.base_url) == preset.base_url
        assert not preset.key_needed or (preset.key_name and preset.key_url)


def test_switching_to_ollama_needs_no_key():
    chosen = Settings({"OPENAI_API_KEY": "sk-openai"})
    assert not chosen.view().ready
    chosen.choose("ollama", "")
    assert chosen.view().ready
    connection = chosen.connection()
    assert (connection.model, connection.key.get_secret_value()) == ("gpt-oss:20b", "none")


def test_a_model_is_asked_for_when_there_is_no_usual_one():
    chosen = Settings({})
    with pytest.raises(AceError, match="name of a model"):
        chosen.choose("gemini", " ", key=key("abc"))
    assert chosen.view().provider == "mammouth"
    assert all(p.key_from is None for p in chosen.view().providers), "nothing should be kept"
    started = Settings({"ACE_PROVIDER": "gemini", "GEMINI_API_KEY": "abc"})
    with pytest.raises(AceError, match="Choose a Gemini model"):
        started.connection()


@pytest.mark.parametrize(
    ("typed", "kept"),
    [
        (" https://x.example/v1/ ", "https://x.example/v1"),
        ("https://x.example/v1/chat/completions", "https://x.example/v1"),
        ("http://localhost:1234/v1", "http://localhost:1234/v1"),
        ("http://[::1]:1234/v1", "http://[::1]:1234/v1"),
    ],
)
def test_addresses_are_tidied(typed, kept):
    assert clean_url(typed) == kept


@pytest.mark.parametrize(
    "bad",
    [
        "",
        "x.example/v1",
        "http://x.example/v1",
        "http://localhost.evil.example/v1",
        "http://127.0.0.1@evil.example/v1",
        "https://user:pass@x.example/v1",
        "https://x.example/v1?key=abc",
        "https://x.example/v1#a",
        "https://x.example:port/v1",
        "https://x.example/a b",
        "ftp://localhost/v1",
        "file:///etc/passwd",
        "https://" + "x" * 500,
    ],
)
def test_unsafe_addresses_are_refused(bad):
    with pytest.raises(AceError):
        Settings({}).choose("custom", "m", bad)


def test_a_typed_key_is_never_sent_to_another_address():
    chosen = Settings({})
    chosen.choose("custom", "m", HERE, key("secret-a"))
    chosen.choose("custom", "n", HERE)
    assert chosen.connection().key.get_secret_value() == "secret-a"
    with pytest.raises(AceError):
        chosen.choose("custom", "m", THERE, key("two words"))
    assert chosen.connection().preset.base_url == HERE
    chosen.choose("custom", "m", THERE)
    assert chosen.connection().key.get_secret_value() == "none"
    chosen.choose("custom", "m", HERE)
    assert chosen.connection().key.get_secret_value() == "none"


def test_a_key_from_the_environment_stays_with_its_address():
    chosen = Settings({"ACE_CUSTOM_URL": HERE, "ACE_CUSTOM_KEY": "secret-a"})
    chosen.choose("custom", "m")
    assert chosen.connection().key.get_secret_value() == "secret-a"
    chosen.choose("custom", "m", THERE)
    assert chosen.connection().key.get_secret_value() == "none"
    alone = Settings({"ACE_CUSTOM_KEY": "secret-a"})
    alone.choose("custom", "m", THERE)
    assert alone.connection().key.get_secret_value() == "none"


def test_bad_address_in_the_environment_is_ignored():
    chosen = Settings({"ACE_CUSTOM_URL": "http://x.example", "ACE_PROVIDER": "custom"})
    with pytest.raises(AceError, match="Add the address"):
        chosen.connection()


def test_each_address_has_its_own_saved_commentary():
    chosen = Settings({})
    chosen.choose("custom", "m", HERE)
    here = _cache_key(chosen.connection(), "1", "facts")
    chosen.choose("custom", "m", THERE)
    assert _cache_key(chosen.connection(), "1", "facts") != here


def test_saved_results_can_be_cleared():
    cache = Cache(None)
    cache.put("a", "b")
    app = create_app(engine=Engine(cache), settings=Settings({}), cache=cache)
    with TestClient(app, base_url="http://127.0.0.1:8000") as api:
        assert api.post("/api/v1/settings/clear-saved").status_code == 204
    assert cache.get("a") is None


# What each provider is sent


def client(provider: str, handler) -> ChatModel:
    chosen = Settings({})
    chosen.choose(provider, "m", HERE if provider == "custom" else "", key("the-key"))
    http = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    return ChatModel(chosen.connection(), http)


@pytest.mark.parametrize("provider", [p for p in PRESETS if p != "openai"])
def test_requests_go_to_the_chosen_provider_only(monkeypatch, provider):
    for name in ("OPENAI_API_KEY", "OPENAI_ORG_ID", "OPENAI_PROJECT_ID"):
        monkeypatch.setenv(name, "from-the-shell")
    monkeypatch.setenv("OPENAI_BASE_URL", "https://elsewhere.example/v1")
    seen = []

    def handler(request):
        seen.append(request)
        return completion("{}")

    asyncio.run(client(provider, handler).reply("s", "u", "mpt", reply_schema({"time": ["t.1"]})))
    [request] = seen
    base = PRESETS[provider].base_url or HERE
    assert str(request.url) == f"{base}/chat/completions"
    assert request.headers["authorization"] == "Bearer the-key"
    assert "from-the-shell" not in str(request.headers)


def test_ollama_is_not_given_a_tool_it_may_not_use():
    bodies = []

    def handler(request):
        bodies.append(json.loads(request.content))
        return completion("Hi.")

    model = client("ollama", handler)
    for may_call in (True, False):
        asyncio.run(model.converse([HumanMessage("Hi")], [ANALYZE_LINE], may_call))
    assert "tools" in bodies[0] and "tools" not in bodies[1]


def test_a_stopped_ollama_is_explained():
    def handler(request):
        raise httpx.ConnectError("refused")

    with pytest.raises(ModelError, match="Ollama could not be reached. Is it running?"):
        asyncio.run(client("ollama", handler).converse([HumanMessage("Hi")], [], True))


def response(*output, status="completed") -> httpx.Response:
    body = {"id": "resp_1", "object": "response", "created_at": 1, "model": "m", "status": status}
    if status == "incomplete":
        body["incomplete_details"] = {"reason": "max_output_tokens"}
    rest = {"parallel_tool_calls": True, "tool_choice": "auto", "tools": []}
    return httpx.Response(200, json=body | rest | {"output": list(output)})


def said(text: str) -> dict:
    content = [{"type": "output_text", "text": text, "annotations": []}]
    return {
        "type": "message",
        "id": "msg_1",
        "role": "assistant",
        "status": "completed",
        "content": content,
    }


def test_openai_uses_the_responses_api():
    bodies = []
    call = {
        "type": "function_call",
        "id": "fc_1",
        "call_id": "c1",
        "name": "analyze_line",
        "arguments": '{"moves": ["Nf3"]}',
        "status": "completed",
    }
    answers = [response(said("{}")), response(call), response(said("Fine."))]

    def handler(request):
        assert str(request.url) == "https://api.openai.com/v1/responses"
        bodies.append(json.loads(request.content))
        return answers[len(bodies) - 1]

    model = client("openai", handler)

    async def work():
        schema = reply_schema({"time": ["time.1"]})
        assert await model.reply("s", "u", "mpt", schema) == "{}"
        asked = [HumanMessage("Nf3?")]
        first = await model.converse(asked, [ANALYZE_LINE], True)
        assert isinstance(first, AIMessage) and first.tool_calls[0]["args"] == {"moves": ["Nf3"]}
        answer = ToolMessage("Level.", tool_call_id="c1")
        return await model.converse([*asked, first, answer], [ANALYZE_LINE], False)

    assert asyncio.run(work()).text == "Fine."
    assert bodies[0]["text"]["format"]["type"] == "json_schema"
    assert bodies[1]["tools"][0]["name"] == "analyze_line"
    assert bodies[2]["tool_choice"] == "none"
    assert bodies[2]["input"][-1]["type"] == "function_call_output"


def test_openai_replies_that_are_cut_off():
    with pytest.raises(ModelError, match=CUT_OFF):
        model = client("openai", lambda _: response(said("{"), status="incomplete"))
        asyncio.run(model.converse([HumanMessage("Hi")], [], True))


@pytest.mark.parametrize(("provider", "most"), [("ollama", 1), ("mammouth", 3)])
def test_a_model_on_this_computer_gets_one_call_at_a_time(guard, monkeypatch, provider, most):
    monkeypatch.setattr("ace.engine.find_stockfish", lambda: None)
    running, peak = 0, 0

    class Counting(FakeModel):
        async def reply(self, system, user, name, schema):
            nonlocal running, peak
            running += 1
            peak = max(peak, running)
            await asyncio.sleep(0.01)
            running -= 1
            return await super().reply(system, user, name, schema)

    chosen = settings()
    chosen.choose(provider, "")
    assert len(analyze(Counting(), Cache(None), guard, chosen)) == 9
    assert peak == most


def test_a_local_model_that_fails_gets_a_hint():
    with pytest.raises(ModelError, match="Try a smaller model"):
        model = client("ollama", lambda _: httpx.Response(500, json={}))
        asyncio.run(model.converse([HumanMessage("Hi")], [], True))

"""Where the backend listens, and what it needs from the computer it is on (ADR 20)."""

import asyncio
import logging

import httpx
import pytest
from fastapi.testclient import TestClient
from langchain_core.messages import HumanMessage

from ace import __main__ as start
from ace import engine
from ace.api.app import create_app
from ace.cache import Cache
from ace.providers.client import ChatModel
from ace.providers.settings import PRESETS, Settings

DOCKER = "http://host.docker.internal:11434/v1"


def test_the_backend_listens_on_this_computer_alone_unless_told():
    assert (start.host({}), start.port({})) == ("127.0.0.1", 8000)
    assert (start.host({"ACE_HOST": " "}), start.port({"ACE_PORT": " "})) == ("127.0.0.1", 8000)


def test_the_address_and_port_can_be_set():
    env = {"ACE_HOST": "0.0.0.0", "ACE_PORT": "9000"}
    assert (start.host(env), start.port(env)) == ("0.0.0.0", 9000)


@pytest.mark.parametrize("text", ["http", "0", "65536", "-1", "80 80", "8000.5"])
def test_a_port_that_is_not_one_stops_the_start(text):
    with pytest.raises(SystemExit, match="ACE_PORT must be a port number"):
        start.port({"ACE_PORT": text})


@pytest.mark.parametrize(
    ("address", "loopback"),
    [
        ("127.0.0.1", True),
        ("127.8.9.1", True),
        ("::1", True),
        ("localhost", True),
        ("0.0.0.0", False),
        ("::", False),
        ("192.168.1.20", False),
        ("ace.example", False),
    ],
)
def test_only_a_loopback_address_is_private(address, loopback):
    assert start.is_loopback(address) is loopback


class Ran(Exception):
    pass


def started(monkeypatch, caplog, **env: str) -> tuple[object, list[str]]:
    """Start the backend up to the point where it would listen."""
    seen = []

    class Server:
        def __init__(self, config):
            seen.append(config)

        def run(self):
            raise Ran

    for name in ("ACE_HOST", "ACE_PORT", "ACE_IN_CONTAINER"):
        monkeypatch.delenv(name, raising=False)
    for name, value in env.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setattr(start, "Server", Server)
    monkeypatch.setattr(start.logs, "setup", lambda: None)
    with caplog.at_level(logging.WARNING, logger="ace.__main__"), pytest.raises(Ran):
        start.main()
    return seen[0], [record.getMessage() for record in caplog.records]


def test_a_plain_start_listens_locally_and_warns_of_nothing(monkeypatch, caplog):
    config, warnings = started(monkeypatch, caplog)
    assert (config.host, config.port) == ("127.0.0.1", 8000)
    assert warnings == []


def test_listening_to_every_address_is_warned_of(monkeypatch, caplog):
    config, warnings = started(monkeypatch, caplog, ACE_HOST="0.0.0.0", ACE_PORT="9000")
    assert (config.host, config.port) == ("0.0.0.0", 9000)
    assert len(warnings) == 1 and "can be reached from other computers" in warnings[0]


def test_a_container_is_not_warned_about_its_own_network(monkeypatch, caplog):
    config, warnings = started(monkeypatch, caplog, ACE_HOST="0.0.0.0", ACE_IN_CONTAINER="1")
    assert config.host == "0.0.0.0"
    assert warnings == []


def api(monkeypatch, **env: str) -> TestClient:
    for name in ("ACE_PORT", "ACE_ALLOWED_HOSTS", "ACE_ALLOWED_ORIGINS"):
        monkeypatch.delenv(name, raising=False)
    for name, value in env.items():
        monkeypatch.setenv(name, value)
    return TestClient(create_app(settings=Settings({}), cache=Cache(None)))


def asked(client: TestClient, host: str, origin: str | None = None) -> int:
    headers = {"Host": host} | ({"Origin": origin} if origin else {})
    return client.get("/api/v1/health", headers=headers).status_code


def test_the_allowed_callers_follow_the_port(monkeypatch):
    client = api(monkeypatch, ACE_PORT="9000")
    assert asked(client, "127.0.0.1:9000") == 200
    assert asked(client, "localhost:9000", "http://localhost:9000") == 200
    assert asked(client, "127.0.0.1:8000") == 403
    assert asked(client, "127.0.0.1:9000", "http://127.0.0.1:8000") == 403
    # The page served by Vite while it is being worked on.
    assert asked(client, "127.0.0.1:9000", "http://localhost:5173") == 200


def test_without_a_port_setting_the_callers_are_as_before(monkeypatch):
    client = api(monkeypatch)
    assert asked(client, "127.0.0.1:8000", "http://127.0.0.1:8000") == 200
    assert asked(client, "127.0.0.1:9000") == 403


def test_a_stated_list_of_hosts_is_used_as_it_is(monkeypatch):
    client = api(monkeypatch, ACE_PORT="9000", ACE_ALLOWED_HOSTS="ace.example")
    assert asked(client, "ace.example") == 200
    assert asked(client, "127.0.0.1:9000") == 403


def test_listening_to_every_address_does_not_let_other_hosts_in(monkeypatch):
    monkeypatch.setenv("ACE_HOST", "0.0.0.0")
    client = api(monkeypatch)
    assert asked(client, "192.168.1.20:8000") == 403
    assert asked(client, "evil.example") == 403


def ollama(**env: str) -> Settings:
    chosen = Settings(env)
    chosen.choose("ollama", "m")
    return chosen


def test_ollama_is_on_this_computer_unless_told():
    assert ollama().connection().preset.base_url == "http://127.0.0.1:11434/v1"


def test_ollama_can_be_reached_from_a_container():
    assert ollama(ACE_OLLAMA_URL=DOCKER + "/").connection().preset.base_url == DOCKER


def test_the_ollama_address_changes_no_other_provider():
    chosen = Settings({"ACE_OLLAMA_URL": DOCKER, "MAMMOUTH_API_KEY": "the-key"})
    chosen.choose("mammouth", "m")
    assert chosen.connection().preset.base_url == PRESETS["mammouth"].base_url
    assert PRESETS["ollama"].base_url == "http://127.0.0.1:11434/v1"


@pytest.mark.parametrize(
    "text",
    [
        "host.docker.internal:11434",
        "ftp://host/v1",
        "http://u:p@host/v1",
        "http://host/v1?a=b",
        "x",
    ],
)
def test_a_bad_ollama_address_is_ignored_with_a_warning(caplog, text):
    with caplog.at_level(logging.WARNING, logger="ace.providers.settings"):
        chosen = ollama(ACE_OLLAMA_URL=text)
    assert chosen.connection().preset.base_url == "http://127.0.0.1:11434/v1"
    assert any("ACE_OLLAMA_URL was ignored" in r.getMessage() for r in caplog.records)


def test_the_page_still_cannot_send_a_key_over_http_to_another_machine():
    chosen = Settings({"ACE_OLLAMA_URL": DOCKER})
    with pytest.raises(Exception, match="must start with https://"):
        chosen.choose("custom", "m", DOCKER)


def test_ollama_from_a_container_is_still_treated_as_this_computers_model():
    """One call at a time and a longer wait, as ADR 4 gives a model on this computer."""
    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(str(request.url))
        return httpx.Response(500, json={})

    http = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    model = ChatModel(ollama(ACE_OLLAMA_URL=DOCKER).connection(), http)
    with pytest.raises(Exception, match="Is it running?|memory"):
        asyncio.run(model.converse([HumanMessage("Hi")], [], True))
    assert seen == [DOCKER + "/chat/completions"]


@pytest.mark.parametrize(
    ("platform", "said"),
    [
        ("darwin", "brew install stockfish"),
        ("linux", "sudo apt install stockfish"),
        ("win32", "https://stockfishchess.org/download/"),
    ],
)
def test_the_install_advice_fits_the_system(platform, said):
    assert said in engine.how_to_install(platform)


def test_the_missing_message_names_the_setting():
    assert engine.MISSING.startswith("Stockfish was not found. ")
    assert engine.MISSING.endswith("Or name the program with ACE_STOCKFISH.")
    assert ".." not in engine.MISSING


def test_stockfish_is_found_where_debian_puts_it(monkeypatch, tmp_path):
    program = tmp_path / "stockfish"
    program.write_text("")
    monkeypatch.delenv("ACE_STOCKFISH", raising=False)
    monkeypatch.setattr(engine.shutil, "which", lambda name: None)
    monkeypatch.setattr(engine, "USUAL_PLACES", ("/nowhere/stockfish", str(program)))
    assert engine.find_stockfish() == str(program)
    monkeypatch.setattr(engine, "USUAL_PLACES", ("/nowhere/stockfish",))
    assert engine.find_stockfish() is None

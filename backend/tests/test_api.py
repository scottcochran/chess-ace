import pytest
from fastapi.testclient import TestClient

from ace.api.app import create_app
from ace.cache import Cache
from ace.engine import Engine
from ace.providers.settings import Settings


@pytest.fixture
def api():
    app = create_app(engine=Engine(Cache(None)), settings=Settings({}), cache=Cache(None))
    with TestClient(app, base_url="http://127.0.0.1:8000") as client:
        yield client


def test_load_and_export(api):
    loaded = api.post("/api/v1/games/pgn", json={"pgn": "1. e4 (1. d4) e5 *"}).json()
    exported = api.post("/api/v1/games/export", json=loaded["game"])
    assert "1. e4 ( 1. d4 ) 1... e5 *" in exported.json()["pgn"]


def test_play_and_position(api):
    start = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
    played = api.post("/api/v1/positions/play", json={"fen": start, "uci": "e2e4"}).json()
    position = api.post("/api/v1/positions", json={"fen": played["fen"]}).json()
    assert position["turn"] == "black"


def test_problems_are_explained(api):
    response = api.post("/api/v1/games/fen", json={"fen": "abc"})
    assert response.status_code == 422
    assert response.json()["detail"].startswith("Invalid FEN")


@pytest.mark.parametrize(
    "headers",
    [{"Host": "evil.example"}, {"Origin": "https://evil.example"}, {"Origin": "null"}],
)
def test_other_callers_are_refused(api, headers):
    assert api.get("/api/v1/health", headers=headers).status_code == 403


def test_page_origin_is_allowed(api):
    headers = {"Origin": "http://localhost:5173"}
    assert api.get("/api/v1/health", headers=headers).status_code == 200


def test_oversized_requests_are_refused(api):
    headers = {"Content-Length": "99999999"}
    assert api.post("/api/v1/games/fen", content=b"{}", headers=headers).status_code == 413


def test_facts_by_rule_come_without_the_engine(api):
    start = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
    sheet = api.post("/api/v1/facts", json={"fen": start, "engine": False}).json()
    assert sheet["engine"] == "pending"
    assert len(sheet["panels"]) == 9
    assert sheet["panels"]["material"][0] == {
        "id": "material.1",
        "text": "Material is level.",
        "squares": [],
        "arrows": [],
    }


def test_facts_refuse_bad_history(api):
    start = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
    assert api.post("/api/v1/facts", json={"fen": start, "history": ["x"]}).status_code == 422
    long = {"fen": start, "history": [start] * 401}
    assert api.post("/api/v1/facts", json=long).status_code == 422


def test_a_selected_piece_gets_a_panel_of_its_own(api):
    start = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
    body = {"fen": start, "engine": False}
    sheet = api.post("/api/v1/facts", json=body | {"piece": "g1"}).json()
    assert len(sheet["panels"]) == 10
    assert sheet["panels"]["piece"][0] == {
        "id": "piece.1",
        "text": "White's knight on g1 is worth 3 points by the usual count.",
        "squares": ["g1"],
        "arrows": [],
        "kind": "material",
    }
    assert "piece" not in api.post("/api/v1/facts", json=body | {"piece": "e4"}).json()["panels"]
    for bad in ("i9", "g", "g1 ", "Ng1"):
        assert api.post("/api/v1/facts", json=body | {"piece": bad}).status_code == 422

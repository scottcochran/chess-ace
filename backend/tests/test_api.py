import pytest
from fastapi.testclient import TestClient

from ace.api.app import create_app


@pytest.fixture
def api():
    return TestClient(create_app(), base_url="http://127.0.0.1:8000")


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

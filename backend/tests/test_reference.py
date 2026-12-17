import asyncio
import json
from pathlib import Path

import chess
import httpx
import pytest
from fastapi.testclient import TestClient

from ace.api.app import create_app
from ace.cache import Cache
from ace.engine import Engine
from ace.facts.models import Wanted, idle
from ace.facts.service import BUILDERS, build, fact_sheet
from ace.graph.analysis import Analysis
from ace.policy.guard import describe
from ace.providers.settings import Settings
from ace.reference import openings
from ace.reference.tablebase import Tablebase, TableMove, TableResult, TableView
from tests.test_analysis import SECTION, FakeModel, settings
from tests.test_policy import section

TABLES = str(Path(__file__).parent / "data")
NAJDORF = "e4 c5 Nf3 d6 d4 cxd4 Nxd4 Nf6 Nc3 a6"
KRK = "8/8/8/8/5k2/8/5K2/4R3 b - - 0 1"
KPK = "8/8/8/3k4/8/3K4/3P4/8 w - - 0 1"
ROOKS = "8/5pk1/6p1/7p/R6P/6P1/r4PK1/8 w - - 0 40"
# As Lichess answers: each move's result is given for the side that replies to it.
LICHESS_KRK = {
    "category": "loss",
    "dtm": -22,
    "moves": [
        {"uci": "f4g4", "san": "Kg4", "category": "win", "dtm": 21},
        {"uci": "f4g5", "san": "Kg5", "category": "win", "dtm": 19},
        {"uci": "f4f5", "san": "Kf5", "category": "win", "dtm": 17},
    ],
}


@pytest.fixture
def no_engine(monkeypatch):
    monkeypatch.setattr("ace.engine.find_stockfish", lambda: None)


def played(moves: str) -> tuple[chess.Board, list[chess.Board]]:
    board, history = chess.Board(), []
    for san in moves.split():
        history.append(board.copy())
        board.push_san(san)
    return board, history


def texts(panel: str, board: chess.Board, history=(), table=None) -> list[str]:
    return [item.text for item in build(board, None, [panel], history, table)[panel]]


def online(reply, cache: Cache | None = None) -> tuple[Tablebase, list[httpx.Request]]:
    seen: list[httpx.Request] = []

    def answer(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return reply if isinstance(reply, httpx.Response) else httpx.Response(200, json=reply)

    return Tablebase(cache or Cache(None), "", httpx.MockTransport(answer)), seen


# Openings


def test_openings_are_found_by_position_not_move_order():
    usual, _ = played("d4 d5 c4 e6 Nc3 Nf6")
    other, _ = played("c4 e6 Nc3 d5 d4 Nf6")
    assert openings.find(usual) == openings.find(other)
    assert openings.find(usual).title == "Queen's Gambit Declined: Normal Defense (D35)"
    assert openings.find(chess.Board(KPK)) is None


def test_opening_facts_follow_the_game():
    board, history = played(NAJDORF)
    found = texts("opening", board, history)
    assert found[0] == "This is the Sicilian Defense: Najdorf Variation (B90)."
    assert found[1] == "31 named lines continue from here."
    assert "Be3 is the Sicilian Defense: Najdorf Variation, English Attack (B90)" in found[3]
    assert found[-1] == "4 more moves stay in the named lines."

    board, history = played(f"{NAJDORF} Be3 e5 Nb3 Be6 f3 h5")
    assert texts("opening", board, history) == [
        "The last named position was the Sicilian Defense: Najdorf Variation, English Attack "
        "(B90), after White's move 8. The game left the named lines with the last move."
    ]
    board, history = played(f"{NAJDORF} Be3 e5 Nb3 Be6 f3 h5 Qd2 Nbd7")
    assert texts("opening", board, history)[0].endswith("left the named lines 3 half-moves ago.")


def test_opening_arrows_show_the_named_moves():
    facts = build(chess.Board(), None, ["opening"])["opening"]
    assert facts[0].text == "This is the starting position."
    assert facts[2].text.startswith("e4 is the King's Pawn Game (B00)")
    assert facts[2].arrows == [("e2", "e4")]


@pytest.mark.parametrize(
    ("moves", "text"),
    [
        ("", "not in the list of named openings. Load the whole game"),
        ("a4 h5 Ra3 Rh6 Rb3", "No named opening was found"),
    ],
)
def test_an_unknown_opening_is_nothing_to_explain(moves, text):
    board, history = played(moves) if moves else (chess.Board(KPK), [])
    if moves:
        history = history[3:]
    facts = build(board, None, ["opening"], history)["opening"]
    assert text in facts[0].text and idle(facts)


def test_an_old_opening_name_is_shown_but_not_explained():
    board, history = played(f"{NAJDORF} Be3 e5 Nb3 Be6 f3 h5")
    for _ in range(6):
        for san in ("Rg1", "Rg8", "Rh1", "Rh8"):
            history.append(board.copy())
            board.push_san(san)
    facts = build(board, None, ["opening"], history)["opening"]
    assert "English Attack" in facts[0].text and idle(facts)


@pytest.mark.parametrize(
    ("text", "names"),
    [
        (
            "A Sicilian Defense with the najdorf variation.",
            ["Sicilian Defense", "najdorf variation"],
        ),
        ("Typical of the Sicilian and the King's Indian.", ["Sicilian", "King's Indian"]),
        (
            "Queen's Gambit Declined, not the Queen's Gambit.",
            ["Queen's Gambit Declined", "Queen's Gambit"],
        ),
        ("Control the center with the king's pawn; a modern, closed position.", []),
        ("The bishop's diagonal, the queen's pawn and an exchange on d5.", []),
    ],
)
def test_opening_names_are_found_in_prose(text, names):
    assert openings.named_in(text) == names


def test_policy_input_says_which_openings_the_facts_name():
    board, history = played(NAJDORF)
    facts = build(board, None, ["opening"], history)
    told = describe(board, facts, section(summary="A Najdorf Variation, not a Dragon Variation."))
    assert told["openings"] == [
        {"text": "Najdorf Variation", "known": True},
        {"text": "Dragon Variation", "known": False},
    ]


# Endgames


def test_endgame_card_waits_for_the_endgame():
    facts = build(chess.Board(), None, ["endgame"])["endgame"]
    assert [item.text for item in facts] == ["This is not an endgame yet."] and idle(facts)


def test_endgame_type_and_features():
    found = texts("endgame", chess.Board(ROOKS))
    assert found[0] == (
        "This is a rook endgame: king, rook and 3 pawns against king, rook and 3 pawns."
    )
    assert found[-1].startswith("With 10 pieces on the board the exact result is not known.")
    bishops = texts("endgame", chess.Board("8/5k2/4b3/2B5/8/3K1P2/8/8 w - - 0 1"))
    assert "The bishops are on opposite colours." in bishops
    assert "White has a passed pawn." in bishops


def table(outcome, note="", mate=None, **moves) -> TableView:
    listed = [TableMove(san=san, uci="e1e2", outcome=result) for san, result in moves.items()]
    return TableView(result=TableResult(outcome=outcome, note=note, mate=mate, moves=listed))


@pytest.mark.parametrize(
    ("view", "expected"),
    [
        (
            table("win", mate=23, Kd6="win", Kd4="draw", Ke4="draw", d3="loss"),
            [
                "White wins. Mate comes in 12 moves.",
                "Only Kd6 wins.",
                "These only draw: Kd4 and Ke4.",
                "These lose: d3.",
            ],
        ),
        (
            table("draw", Kc3="draw", Kc2="loss"),
            ["a draw.", "Only Kc3 holds the draw.", "These lose: Kc2."],
        ),
        (
            table("win", Kc3="win", Kc2="win", Kd4="draw"),
            ["White wins.", "2 of 3 moves win: Kc3 and Kc2.", "These only draw: Kd4."],
        ),
        (table("draw", Kc3="draw", Kc2="draw"), ["a draw.", "Every move holds the draw."]),
        (table("loss", Kc3="loss"), ["Black wins.", "Every move loses."]),
        (
            table("draw", note="slow win", Kc3="draw"),
            [
                "a draw. White could force mate, but not before the 50-move rule ends the game.",
                "Every move holds the draw.",
            ],
        ),
        (
            table("win", note="unsure", Kc3="win"),
            [
                "White wins. The win is slow, so the 50-move rule may save Black.",
                "Every move wins.",
            ],
        ),
        (TableView(ask=True), ["Allow lookups on Lichess, under Settings, to see it."]),
        (TableView(problem="Lichess is limiting lookups."), ["Lichess is limiting lookups."]),
        (None, ["The exact result is being looked up."]),
    ],
)
def test_exact_results_in_words(view, expected):
    found = texts("endgame", chess.Board(KPK), table=view)[2:]
    assert len(found) == len(expected)
    assert all(text.endswith(end) for text, end in zip(found, expected, strict=True)), found


def test_castling_rights_rule_out_the_tablebase():
    board = chess.Board("4k3/8/8/8/8/8/8/R3K3 w Q - 0 1")
    assert texts("endgame", board)[-1].startswith("The exact result is not available while")
    assert not Tablebase(Cache(None), "").covers(board)


def test_strategies_put_an_exact_result_first():
    found = texts("strategies", chess.Board(KPK), table=table("draw", Kc3="draw"))
    assert found[1].endswith("a draw. This is certain, and outranks Stockfish's score.")


def test_lichess_results_are_read_from_the_movers_side():
    tables, seen = online(LICHESS_KRK)
    view = asyncio.run(tables.look_up(chess.Board(KRK), True))
    assert seen[0].url.params["fen"] == KRK and "ace-chess-tutor" in seen[0].headers["user-agent"]
    assert (view.result.outcome, view.result.mate) == ("loss", 22)
    assert {move.outcome for move in view.result.moves} == {"loss"}
    assert texts("endgame", chess.Board(KRK), table=view)[1:] == [
        "The tablebase gives the exact result with best play: White wins. Mate comes in 11 moves.",
        "Every move loses.",
        "Kg4 holds out longest.",
    ]


def test_lichess_is_asked_only_with_permission_and_only_once():
    cache = Cache(None)
    tables, seen = online(LICHESS_KRK, cache)
    assert asyncio.run(tables.look_up(chess.Board(KRK), False)).ask
    assert seen == []
    first = asyncio.run(tables.look_up(chess.Board(KRK), True))
    again = asyncio.run(online(httpx.Response(500), cache)[0].look_up(chess.Board(KRK), True))
    assert len(seen) == 1 and again == first


@pytest.mark.parametrize(
    ("reply", "problem"),
    [
        (httpx.Response(404), "has no result"),
        (httpx.Response(200, text="<html>"), "has no result"),
        ({"category": "unknown", "moves": []}, "has no result"),
        ({"category": "win", "moves": [{"san": "Kd6"}]}, "has no result"),
    ],
)
def test_lichess_problems_are_explained_and_not_saved(reply, problem):
    cache = Cache(None)
    tables, _ = online(reply, cache)
    view = asyncio.run(tables.look_up(chess.Board(KRK), True))
    assert view.result is None and problem in view.problem
    assert cache.get("tablebase|" + KRK) is None


def test_lichess_limit_is_respected_for_a_minute():
    tables, seen = online(httpx.Response(429))
    first = asyncio.run(tables.look_up(chess.Board(KRK), True))
    again = asyncio.run(tables.look_up(chess.Board(KPK), True))
    assert "Try again in 60 s" in first.problem and "limiting lookups" in again.problem
    assert len(seen) == 1


def test_unreachable_lichess_is_explained():
    def fail(request):
        raise httpx.ConnectError("no network")

    tables = Tablebase(Cache(None), "", httpx.MockTransport(fail))
    view = asyncio.run(tables.look_up(chess.Board(KRK), True))
    assert view.problem == "The Lichess tablebase could not be reached."


def test_files_on_disk_answer_without_lichess():
    tables, seen = online(httpx.Response(500))
    local = Tablebase(Cache(None), TABLES, tables._transport)
    assert local.local_pieces == 3
    lost = asyncio.run(local.look_up(chess.Board(KRK), False))
    assert lost.result.outcome == "loss" and len(lost.result.moves) == 3
    won = asyncio.run(local.look_up(chess.Board("8/8/4k3/8/4K3/4P3/8/8 b - - 0 1"), False))
    assert won.result.outcome == "loss"
    held = asyncio.run(local.look_up(chess.Board("8/8/4k3/8/4K3/4P3/8/8 w - - 0 1"), False))
    assert held.result.outcome == "draw"
    assert {m.san: m.outcome for m in held.result.moves}["Kd4"] == "draw"
    # A table that is not on disk is left to Lichess, which needs permission.
    assert asyncio.run(local.look_up(chess.Board("8/8/4k3/8/4K3/4N3/4B3/8 w - - 0 1"), False)).ask
    assert seen == []
    local.close()


def test_a_missing_folder_is_not_fatal(tmp_path):
    assert Tablebase(Cache(None), str(tmp_path / "none")).local_pieces == 0
    assert Tablebase(Cache(None), str(tmp_path)).local_pieces == 0


# The whole path


async def stayed() -> bool:
    return False


def sheet_for(fen: str, wanted: Wanted, tables: Tablebase, engine: bool = True):
    async def work():
        searcher = Engine(Cache(None)) if engine else None
        return await fact_sheet(chess.Board(fen), [], searcher, stayed, wanted, tables)

    return asyncio.run(work())


def test_cards_that_are_off_cost_nothing(no_engine):
    tables, seen = online(LICHESS_KRK)
    sheet = sheet_for(KRK, Wanted(), tables)
    assert set(sheet.panels) == set(BUILDERS) and seen == []
    assert "tablebase" not in " ".join(f.text for f in sheet.panels["strategies"])
    sheet = sheet_for(KRK, Wanted(("opening",), online=True), tables)
    assert "opening" in sheet.panels and seen == []


def test_endgame_card_asks_first_then_looks_up(no_engine):
    tables, seen = online(LICHESS_KRK)
    asking = sheet_for(KRK, Wanted(("endgame",)), tables)
    assert asking.ask_tablebase and seen == []
    assert sheet_for(KRK, Wanted(("endgame",)), tables, engine=False).ask_tablebase
    quick = sheet_for(KRK, Wanted(("endgame",), online=True), tables, engine=False)
    assert quick.panels["endgame"][-1].text == "The exact result is being looked up."
    assert seen == []
    full = sheet_for(KRK, Wanted(("endgame",), online=True), tables)
    assert not full.ask_tablebase and len(seen) == 1
    assert "White wins" in full.panels["endgame"][1].text
    assert "outranks Stockfish" in full.panels["strategies"][1].text
    assert sheet_for(ROOKS, Wanted(("endgame",), online=True), tables) and len(seen) == 1


def analyze(model, guard, fen, history=(), tables=None, **options) -> dict:
    async def work():
        cache = Cache(None)
        analysis = Analysis(Engine(cache), cache, guard, lambda _: model, tables)
        found = {}
        run = analysis.run(chess.Board(fen), list(history), settings().connection(), **options)
        async for results in run:
            found |= results
        return found

    return asyncio.run(work())


def test_reference_cards_share_a_fourth_request(no_engine, guard):
    board, history = played(NAJDORF)
    model = FakeModel({"ref": json.dumps({"opening": SECTION})})
    wanted = Wanted(("opening", "endgame"))
    results = analyze(model, guard, board.fen(), history, groups=["mpt", "ref"], wanted=wanted)
    assert sorted(name for name, _, _ in model.asked) == ["mpt", "ref"]
    user = next(user for name, _, user in model.asked if name == "ref")
    assert 'Facts for "opening"' in user and "endgame" not in user
    assert results["opening"].section and results["endgame"].idle


def test_no_request_when_no_reference_card_applies(no_engine, guard):
    model = FakeModel()
    wanted = Wanted(("opening", "endgame"))
    results = analyze(
        model, guard, ROOKS.replace("8/5pk1", "8/5pk1"), groups=["ref"], wanted=wanted
    )
    assert [name for name, _, _ in model.asked] == ["ref"]
    assert results["opening"].idle and results["endgame"].section

    model = FakeModel()
    middle = "r1bq1rk1/pp2ppbp/2np1np1/8/2PNP3/2N1B3/PP2BPPP/R2Q1RK1 b - - 4 9"
    results = analyze(model, guard, middle, groups=["ref"], wanted=Wanted(("endgame",)))
    assert model.asked == [] and results == {"endgame": results["endgame"]}
    assert results["endgame"].idle


def test_a_hidden_card_is_not_analyzed_and_default_groups_stay_three(no_engine, guard):
    model = FakeModel()
    results = analyze(model, guard, chess.STARTING_FEN, groups=["ref"])
    assert model.asked == [] and results == {}
    model = FakeModel()
    analyze(model, guard, chess.STARTING_FEN, wanted=Wanted(("opening",)))
    assert sorted(name for name, _, _ in model.asked) == ["cca", "mpt", "tps"]


def test_an_opening_the_facts_do_not_name_is_blocked(no_engine, guard):
    board, history = played(NAJDORF)
    wrong = SECTION | {"summary": "This is really a Dragon Variation."}
    model = FakeModel({"ref": json.dumps({"opening": wrong})})
    results = analyze(
        model, guard, board.fen(), history, groups=["ref"], wanted=Wanted(("opening",))
    )
    assert results["opening"].denied == [
        "It names an opening that the facts do not: Dragon Variation."
    ]


def test_api_takes_cards_and_long_games(no_engine):
    tables, seen = online(LICHESS_KRK)
    app = create_app(
        engine=Engine(Cache(None)), settings=Settings({}), cache=Cache(None), tablebase=tables
    )
    board, history = played(NAJDORF)
    with TestClient(app, base_url="http://127.0.0.1:8000") as api:
        body = {"fen": board.fen(), "history": [past.fen() for past in history]}
        plain = api.post("/api/v1/facts", json=body).json()
        assert "opening" not in plain["panels"] and plain["ask_tablebase"] is False
        with_card = api.post("/api/v1/facts", json=body | {"cards": ["opening"]}).json()
        assert "Najdorf" in with_card["panels"]["opening"][0]["text"]
        assert "aside" not in with_card["panels"]["opening"][0]
        asked = api.post("/api/v1/facts", json={"fen": KRK, "cards": ["endgame"]}).json()
        assert asked["ask_tablebase"] is True and seen == []
        allowed = {"fen": KRK, "cards": ["endgame"], "online": True}
        assert (
            "White wins"
            in api.post("/api/v1/facts", json=allowed).json()["panels"]["endgame"][1]["text"]
        )
        assert api.post("/api/v1/facts", json={"fen": KRK, "cards": ["x"]}).status_code == 422

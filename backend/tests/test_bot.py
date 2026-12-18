"""The bot opponent (ADR 19): the policy's chess, the search, and each opponent's path."""

import asyncio
import json
import logging
import random
import shutil

import chess
import pytest
from fastapi.testclient import TestClient
from test_analysis import KEY, FakeModel, settings

from ace import logs
from ace.api.app import create_app
from ace.bot import rules
from ace.bot.search import Found, Search
from ace.cache import Cache
from ace.engine import ELO, BotEngine, Engine, EngineUnavailable
from ace.graph.bot import AT_RANDOM, NO_MODEL, STAND_IN_DEPTH, TOPICS, Bot, name_of
from ace.policy import bundle
from ace.policy.guard import CHOOSE_FUEL, Choice, Guard, Scored
from ace.policy.wasm import PolicyBundle
from ace.providers.client import ModelError
from ace.providers.settings import Settings

CHOOSE = "ace/agents/bot/choose"
CASES = json.loads((bundle.SOURCES / "cases" / "bot.json").read_text())["bot"]
CHOICES = [case for case in CASES if case["check"] == "choose"]

# The positions ../chess ADR-0024 names, with the number of legal moves in each.
START = chess.STARTING_FEN
KIWIPETE = "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1"
POSITION_3 = "8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1"
EN_PASSANT_PINNED = "8/8/8/8/k2Pp2Q/8/8/3K4 b - d3 0 1"
REFERENCE = {START: 20, KIWIPETE: 48, POSITION_3: 14, EN_PASSANT_PINNED: 6}
# Positions that each test one rule.
SPECIAL = [
    "r3k2r/8/8/8/8/5r2/8/R3K2R w KQkq - 0 1",  # castling through an attacked square
    "r3k2r/8/8/8/8/8/8/R3K1R1 b kq - 0 1",  # ... and for Black
    "4k3/8/8/8/8/4n3/4P3/4K3 w - - 0 1",  # a double step that is blocked
    "R6k/8/8/8/8/8/8/K7 w - - 0 1",  # a rook's full range
    "4k3/P7/8/8/8/8/7p/4K1N1 b - - 0 1",  # promotion, by a move and by a capture
    "rnbqkbnr/ppp1pppp/8/8/3pP3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 3",  # en passant
    "4k3/8/8/8/8/8/8/4K2R w K - 0 1",  # castling with one right
    "4k3/8/8/8/8/8/5q2/4K3 w - - 0 1",  # in check, with few ways out
    "k7/8/8/8/8/8/8/R3K2R w - - 0 1",  # no castling rights
]
OPERA = (
    "e4 e5 Nf3 d6 d4 Bg4 dxe5 Bxf3 Qxf3 dxe5 Bc4 Nf6 Qb3 Qe7 Nc3 c6 Bg5 b5 Nxb5 cxb5 "
    "Bxb5+ Nbd7 O-O-O Rd8 Rxd7 Rxd7 Rd1 Qe6 Bxd7+ Nxd7 Qb8+ Nxb8 Rd8#"
)


def played() -> list[str]:
    """Every position of a recorded game, and of four games of random moves."""
    board = chess.Board()
    found = [board.fen()]
    for san in OPERA.split():
        board.push_san(san)
        found.append(board.fen())
    for seed in range(4):
        chance, board = random.Random(seed), chess.Board()
        while not board.is_game_over() and board.ply() < 70:
            board.push(chance.choice(sorted(board.legal_moves, key=chess.Move.uci)))
            found.append(board.fen())
    return [fen for fen in dict.fromkeys(found) if any(chess.Board(fen).legal_moves)]


@pytest.fixture(scope="module")
def policies(bundle_path) -> PolicyBundle:
    return PolicyBundle(bundle_path, bundle.entrypoints())


def found_by(policies: PolicyBundle, fen: str, search=None) -> dict:
    request = {"position": rules.position(chess.Board(fen))}
    if search is not None:
        request["search"] = search
    return policies.decide(CHOOSE, request, CHOOSE_FUEL)


def differs(policies: PolicyBundle, fen: str) -> bool:
    """Whether the policy and python-chess disagree about the legal moves."""
    try:
        mine = sorted(move["uci"] for move in found_by(policies, fen)["moves"])
    except Exception:
        return True
    return mine != sorted(move.uci() for move in chess.Board(fen).legal_moves)


# The policy's legal moves, counted against python-chess


@pytest.mark.parametrize(("fen", "count"), REFERENCE.items(), ids=["start", "kiwipete", "3", "ep"])
def test_reference_positions_have_the_known_number_of_moves(policies, fen, count):
    moves = found_by(policies, fen)["moves"]
    assert len(moves) == count == chess.Board(fen).legal_moves.count()
    assert not differs(policies, fen)


def test_en_passant_that_exposes_the_king_is_refused(policies):
    assert "e4d3" not in [move["uci"] for move in found_by(policies, EN_PASSANT_PINNED)["moves"]]


@pytest.mark.parametrize("fen", SPECIAL)
def test_special_moves_agree_with_python_chess(policies, fen):
    assert not differs(policies, fen)


def test_every_position_of_played_games_agrees_with_python_chess(policies):
    positions = played()
    assert len(positions) > 200
    assert [fen for fen in positions if differs(policies, fen)] == []


def test_the_policy_is_not_told_the_legal_moves():
    request = rules.position(chess.Board())
    assert sorted(request) == ["board", "castling", "ep", "turn"]
    assert len(request["board"]) == 64 and request["board"][4] == "K" and request["ep"] == -1


# A check counts only when it has been seen to fail: each rule, broken on purpose


def _pieces(data: dict) -> dict:
    return data["bot"]["pieces"]


def _short_rook(data: dict) -> None:
    for ray in _pieces(data)["r"]["rays"]:
        ray["range"] = 6


def _castle_through_check(data: dict) -> None:
    for right in data["bot"]["castling"].values():
        right["safe"] = [right["king"], right["king_to"]]


def _long_knight(data: dict) -> None:
    _pieces(data)["n"]["rays"][0]["dir"] = [1, 3]


def _pawn_moves_as_it_captures(data: dict) -> None:
    for ray in _pieces(data)["p"]["rays"]:
        ray["mode"] = "both"


def _no_promotion(data: dict) -> None:
    del _pieces(data)["p"]["promotes"]


def _king_two_steps(data: dict) -> None:
    for ray in _pieces(data)["k"]["rays"]:
        ray["range"] = 2


# Each is a change to the policies' data, or to one line of the rules.
MUTANTS = {
    "a rook that reaches only six squares": _short_rook,
    "a king that castles through check": _castle_through_check,
    "a knight that jumps too far": _long_knight,
    "a pawn that moves as it captures": _pawn_moves_as_it_captures,
    "a pawn that does not promote": _no_promotion,
    "a king that takes two steps": _king_two_steps,
    "a move that leaves the king in check": (
        "\tnot attacked(next.board, king_square(next.board, pos.turn), next.turn)\n",
        "",
    ),
    "en passant that leaves the captured pawn": (', taken: ""}', "}"),
    "a double step over a piece": ('\tpos.board[over] == ""\n', ""),
    "castling without the right": (
        "\tsome right in pos.castling\n",
        "\tsome right, _ in castling\n",
    ),
    "a capture of one's own piece": (
        "\towner[pos.board[to]] == other[pos.turn]\n",
        '\tpos.board[to] != ""\n',
    ),
    "a piece that jumps over others": (
        "array.slice(path, 0, stop(board, path) + 1)",
        "path",
    ),
}


@pytest.mark.parametrize("name", MUTANTS)
def test_a_broken_rule_is_caught(name, tmp_path):
    if not shutil.which("opa"):
        pytest.skip("OPA is not installed")
    shutil.copytree(bundle.SOURCES, tmp_path / "policies")
    change = MUTANTS[name]
    if callable(change):
        path = tmp_path / "policies" / "config" / "data.json"
        data = json.loads(path.read_text())
        change(data)
        path.write_text(json.dumps(data))
    else:
        old, new = change
        path = tmp_path / "policies" / "lib" / "chess.rego"
        text = path.read_text()
        assert text.count(old) == 1, "the rule to break was not found"
        path.write_text(text.replace(old, new))
    target = tmp_path / "bundle.tar.gz"
    bundle.build(tmp_path / "policies", target, tested=False)
    broken = PolicyBundle(target, [CHOOSE])
    assert any(differs(broken, fen) for fen in [*REFERENCE, *SPECIAL])


# What the policy chooses


@pytest.mark.parametrize("case", CHOICES, ids=[case["name"] for case in CHOICES])
def test_choices_in_wasm(policies, case):
    found = policies.decide(CHOOSE, case["input"], CHOOSE_FUEL)
    if case["best"] is not None:
        assert sorted(found["best"]) == sorted(case["best"])


def why(policies, fen, uci, search=None) -> dict:
    moves = found_by(policies, fen, search)["moves"]
    return next(move["why"] for move in moves if move["uci"] == uci)


def test_what_a_move_does_is_counted(policies):
    weights = json.loads((bundle.SOURCES / "config" / "data.json").read_text())["bot"]["weights"]
    mate = "6k1/5ppp/8/8/8/8/5PPP/R5K1 w - - 0 1"
    assert why(policies, mate, "a1a8") == {"mate": weights["mate"]}
    queen = "4k3/8/8/3q4/8/8/8/3RK3 w - - 0 1"
    assert why(policies, queen, "d1d5") == {
        "capture": 9 * weights["capture"],
        "centre": weights["centre"],
    }
    # The rook steps to where the queen takes it for nothing.
    assert why(policies, queen, "d1d3") == {"hang": 5 * weights["hang"]}
    # A queen takes a defended pawn, and stands to be lost for it.
    defended = "4k3/4p3/3p4/8/8/8/8/3QK3 w - - 0 1"
    assert why(policies, defended, "d1d6") == {
        "capture": weights["capture"],
        "hang": 9 * weights["hang"],
    }
    # With a rook behind it, the queen stands to lose only the difference.
    backed = "4k3/4p3/3p4/8/8/8/3R4/3QK3 w - - 0 1"
    assert why(policies, backed, "d2d6")["hang"] == 4 * weights["hang"]
    knight = "4k3/8/8/4p3/3N4/8/8/4K3 w - - 0 1"
    assert why(policies, knight, "d4f3") == {"save": 3 * weights["save"]}
    assert why(policies, START, "g1f3") == {"develop": weights["develop"]}
    assert why(policies, START, "e2e4") == {"centre": weights["centre"]}
    assert why(policies, START, "a2a3") == {}
    assert why(policies, "4k3/8/8/8/8/8/8/4K2R w K - 0 1", "e1g1")["castle"] == weights["castle"]
    promote = why(policies, "8/P6k/8/8/8/8/8/K7 w - - 0 1", "a7a8q")
    assert promote["promote"] == 8 * weights["promote"]
    check = "4k3/8/8/8/8/8/8/R3K3 w - - 0 1"
    assert why(policies, check, "a1a8")["check"] == weights["check"]
    found = {"e2e4": {"material": -2, "mate": ""}, "d2d4": {"material": 0, "mate": "loses"}}
    assert why(policies, START, "e2e4", found)["material"] == -2 * weights["material"]
    assert why(policies, START, "d2d4", found)["mate"] == -weights["mate"]


def test_a_decision_fits_its_limit_even_with_the_most_moves(policies):
    most = "R6R/3Q4/1Q4Q1/4Q3/2Q4Q/Q4Q2/pp1Q4/kBNN1KB1 w - - 0 1"
    assert len(found_by(policies, most)["moves"]) == 218


# The search


def search(fen: str, depth: int) -> dict[str, Found]:
    return Search(chess.Board(fen), depth).run()


def test_search_sees_its_own_move_then_the_reply():
    # The queen can take a pawn that a pawn defends.
    fen = "4k3/4p3/3p4/8/8/8/8/3QK3 w - - 0 1"
    assert search(fen, 1)["d1d6"] == Found(-8)
    assert search(fen, 1)["d1d2"] == Found(0)
    free = "4k3/8/8/3q4/8/8/8/3RK3 w - - 0 1"
    assert search(free, 1)["d1d5"] == Found(9)
    # At depth 2 a quiet move keeps the threat, and the queen steps away.
    assert search(free, 2)["e1e2"] == Found(0) and search(free, 2)["d1d5"] == Found(9)


def test_search_finds_forced_mates():
    back_rank = "6k1/5ppp/8/8/8/8/5PPP/R5K1 w - - 0 1"
    assert search(back_rank, 1)["a1a8"] == Found(0, "wins")
    # Any move but one lets Black mate on the back rank.
    defend = "6k1/5ppp/8/8/8/8/r4PPP/6K1 w - - 0 1"
    found = search(defend, 2)
    assert found["h2h3"].mate == "" and found["g1h1"].mate == "loses"
    two = "7k/8/5K2/6Q1/8/8/8/8 w - - 0 1"
    assert any(move.mate == "wins" for move in search(two, 3).values())


def test_search_follows_captures_past_its_depth():
    # Rook takes rook, and the recapture is one move past depth 1.
    fen = "3r2k1/3r4/8/8/8/8/3R4/6K1 w - - 0 1"
    assert search(fen, 1)["d2d7"] == Found(0)


def test_search_counts_and_refuses_other_depths():
    looked = Search(chess.Board(), 2)
    assert len(looked.run()) == 20 and looked.positions > 400
    with pytest.raises(ValueError):
        Search(chess.Board(), 4)


# Each opponent's path


class FakeBotEngine:
    available = True

    def __init__(self, move: str | Exception = "e2e4") -> None:
        self.move_ = move
        self.levels: list[int] = []

    async def move(self, board, level):
        self.levels.append(level)
        if isinstance(self.move_, Exception):
            raise self.move_
        return chess.Move.from_uci(self.move_)

    async def close(self):
        pass


def reply(move="e4", reason="It takes the centre.", facts=("bot.1",)) -> str:
    return json.dumps({"move": move, "reason": reason, "facts": list(facts)})


class Player(FakeModel):
    """A model that gives each reply in turn."""

    def __init__(self, *replies: str | Exception) -> None:
        super().__init__()
        self.left = list(replies)
        self.schemas: list[dict] = []

    async def reply(self, system, user, name, schema):
        self.asked.append((name, system, user))
        self.schemas.append(schema)
        answer = self.left.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer


def play(guard, kind, level=0, fen=START, model=None, engine=None, connected=True):
    bot = Bot(engine or FakeBotEngine(), guard, lambda _: model, random.Random(1))
    connection = settings().connection() if connected and kind == "model" else None
    return asyncio.run(bot.move(chess.Board(fen), [], kind, level, connection))


def decisions(caplog) -> list[str]:
    return [
        record.getMessage().split(":")[0].removeprefix("policy ")
        for record in caplog.records
        if record.name == "ace.policy.guard" and record.levelno == logging.INFO
    ]


MATE_IN_ONE = "r1bqkbnr/pppp1ppp/2n5/4p2Q/2B1P3/8/PPPP1PPP/RNB1K1NR w KQkq - 4 4"


def test_rules_bot_mates_and_says_why(guard, caplog):
    caplog.set_level(logging.INFO, "ace")
    result = play(guard, "rules", fen=MATE_IN_ONE)
    assert (result.move.san, result.by, result.stand_in) == ("Qxf7#", "ACE rules bot", False)
    assert [item.text for item in result.why] == ["It is checkmate.", "It captures a pawn."]
    assert result.denied is None and result.error is None
    assert decisions(caplog) == ["bot/pre", "bot/choose", "bot/post"]
    assert any("ACE rules bot played Qxf7#" in record.getMessage() for record in caplog.records)


def test_rules_bot_picks_among_equals_at_random(guard):
    bots = [Bot(FakeBotEngine(), guard, lambda _: None, random.Random(seed)) for seed in range(8)]
    moves = {asyncio.run(bot.move(chess.Board(), [], "rules", 0, None)).move.uci for bot in bots}
    assert len(moves) > 1 and moves <= {"b1c3", "b1a3", "g1h3", "g1f3"}


@pytest.mark.parametrize("depth", [1, 2, 3])
def test_search_bot_uses_what_the_search_found(guard, depth, caplog):
    caplog.set_level(logging.DEBUG, "ace")
    # The rules alone would take the pawn with the queen and lose it.
    result = play(guard, "search", depth, "4k3/4p3/3p4/8/8/8/8/3QK3 w - - 0 1")
    assert result.by == f"ACE search bot, depth {depth}" and result.move.uci != "d1d6"
    assert decisions(caplog) == ["bot/pre", "bot/choose", "bot/post"]
    assert any(f"bot search: depth {depth}" in record.getMessage() for record in caplog.records)


def test_search_result_is_worded(guard):
    result = play(guard, "search", 1, "4k3/8/8/3q4/8/8/8/3RK3 w - - 0 1")
    assert result.move.uci == "d1d5"
    assert result.why[0].text == "The search found that it wins 9 points with best play."


def test_stockfish_plays_at_the_level_asked(guard, caplog):
    caplog.set_level(logging.INFO, "ace")
    engine = FakeBotEngine("g1f3")
    result = play(guard, "stockfish", 4, engine=engine)
    assert (result.move.san, result.by, result.why, result.reason) == (
        "Nf3",
        "Stockfish level 4",
        [],
        None,
    )
    assert engine.levels == [4]
    assert decisions(caplog) == ["bot/pre", "bot/post"]


def test_stockfish_failures_are_explained(guard):
    result = play(guard, "stockfish", 1, engine=FakeBotEngine(EngineUnavailable("It stopped.")))
    assert (result.move, result.error) == (None, "It stopped.")


def test_an_illegal_move_from_stockfish_is_not_played(guard):
    result = play(guard, "stockfish", 1, engine=FakeBotEngine("e2e5"))
    assert result.move is None and result.denied


@pytest.mark.parametrize(
    ("kind", "level"), [("search", 0), ("search", 4), ("stockfish", 0), ("stockfish", 9)]
)
def test_levels_the_policy_does_not_list_are_refused(guard, kind, level):
    engine = FakeBotEngine()
    result = play(guard, kind, level, engine=engine)
    assert result.move is None and result.denied == ["This opponent or level is not allowed."]
    assert engine.levels == []


def test_model_plays_with_rule_found_facts_only(guard, caplog):
    caplog.set_level(logging.INFO, "ace")
    model = Player(reply())
    result = play(guard, "model", model=model)
    assert (result.move.san, result.by, result.stand_in) == ("e4", "gpt-6-luna", False)
    assert result.reason == "It takes the centre."
    assert [fact.id for fact in result.facts] == ["bot.1"]
    assert decisions(caplog) == ["bot/pre", "bot/post"]
    (name, system, user), schema = model.asked[0], model.schemas[0]
    assert name == "bot_move" and "No engine has looked" in system
    assert "bot.1: The legal moves are: " in user and "You play White" in user
    assert sorted(schema["properties"]["move"]["enum"]) == sorted(
        chess.Board().san(move) for move in chess.Board().legal_moves
    )
    # Nothing an engine or the search found is among the facts.
    topics = {line.split(".")[0] for line in user.split("Facts:\n")[1].splitlines()}
    assert topics <= {"bot", *TOPICS} and "Stockfish" not in user and KEY not in user


@pytest.mark.parametrize(
    ("first", "problem"),
    [
        (reply("e5"), "not in the form asked for"),
        ("I would play e4.", "not in the form asked for"),
        (reply(reason="x" * 201), "longer than allowed"),
        (reply(facts=["plans.1"]), "was not given"),
    ],
)
def test_model_is_asked_once_more_and_told_why(guard, first, problem):
    model = Player(first, reply("d4"))
    result = play(guard, "model", model=model)
    assert (result.move.san, result.stand_in) == ("d4", False)
    assert len(model.asked) == 2 and problem in model.asked[1][2]
    assert "could not be used" not in model.asked[0][2]
    assert len(result.denied) == 1 and problem in result.denied[0]


def test_search_bot_stands_in_after_two_failures(guard):
    model = Player(reply("e5"), reply("Ke3"))
    result = play(guard, "model", model=model, fen=MATE_IN_ONE)
    assert len(model.asked) == 2
    assert (result.move.san, result.stand_in) == ("Qxf7#", True)
    assert result.by == f"ACE search bot, depth {STAND_IN_DEPTH}" and len(result.denied) == 2
    assert result.reason is None and result.why


def test_a_failed_model_call_is_not_repeated(guard):
    model = Player(ModelError("Mammouth took too long to reply."))
    result = play(guard, "model", model=model)
    assert len(model.asked) == 1 and result.stand_in and result.move
    assert result.denied == ["Mammouth took too long to reply."]


def test_model_without_a_connection_says_what_to_do(guard):
    result = play(guard, "model", model=Player(), connected=False)
    assert result.move is None and result.denied  # No provider, so bot/pre says no.
    assert NO_MODEL.startswith("AI analysis is not ready")


def test_a_wrong_choice_by_the_policy_never_reaches_the_board(guard, monkeypatch, caplog):
    caplog.set_level(logging.INFO, "ace")
    wrong = Choice(moves=[Scored(uci="e2e5", total=1)], best=["e2e5"])
    monkeypatch.setattr(guard, "choose", lambda board, search=None: wrong)
    result = play(guard, "rules")
    assert result.stand_in and result.by == AT_RANDOM
    assert chess.Move.from_uci(result.move.uci) in chess.Board().legal_moves
    assert "ACE rules bot chose e2e5" in result.denied[0]
    assert decisions(caplog) == ["bot/pre", "bot/post", "bot/post"]
    warning = next(r.getMessage() for r in caplog.records if r.levelno == logging.WARNING)
    assert "e2e5" in warning and "g1f3" in warning


def test_no_answer_from_the_policy_gets_a_stand_in(guard, monkeypatch):
    monkeypatch.setattr(guard, "choose", lambda board, search=None: None)
    result = play(guard, "search", 2)
    assert result.stand_in and result.move and result.by == AT_RANDOM


def test_no_bundle_means_no_move(tmp_path):
    model = Player()
    for kind in ("rules", "stockfish", "model"):
        result = play(Guard(tmp_path / "none.tar.gz"), kind, model=model)
        assert result.move is None and "policies are not built" in result.denied[0]
    assert model.asked == []


def test_names_for_the_pgn():
    assert name_of("rules", 0) == "ACE rules bot"
    assert name_of("search", 2) == "ACE search bot, depth 2"
    assert name_of("stockfish", 4) == "Stockfish level 4"
    assert name_of("model", 0, settings().connection()) == "gpt-6-luna"


def test_trace_shows_what_the_policy_was_given_and_answered(guard, caplog):
    caplog.set_level(logs.TRACE, "ace")
    play(guard, "rules", fen=MATE_IN_ONE)
    text = "\n".join(record.getMessage() for record in caplog.records)
    assert "policy bot/choose input: " in text and "policy bot/choose output: " in text
    assert "'legal'" not in text.split("policy bot/choose input: ")[1].split("\n")[0]


# Over HTTP


def app_with(guard, model=None, engine=None, chosen=None):
    cache = Cache(None)
    return create_app(
        engine=Engine(cache),
        settings=chosen or settings(),
        cache=cache,
        guard=guard,
        model_for=lambda _: model,
        bot_engine=engine or FakeBotEngine(),
    )


def test_bot_move_over_http(guard):
    model = Player(reply())
    with TestClient(app_with(guard, model), base_url="http://127.0.0.1:8000") as api:
        body = {"fen": MATE_IN_ONE, "opponent": "rules"}
        found = api.post("/api/v1/bot/move", json=body).json()
        assert found["move"]["san"] == "Qxf7#" and found["by"] == "ACE rules bot"
        assert found["move"]["fen"].startswith("r1bqkbnr/pppp1Qpp")
        assert found["why"][0] == {
            "name": "mate",
            "points": 1000000,
            "text": "It is checkmate.",
        }
        found = api.post("/api/v1/bot/move", json={"fen": START, "opponent": "model"}).json()
        assert (found["move"]["san"], found["reason"]) == ("e4", "It takes the centre.")
        assert found["facts"][0]["id"] == "bot.1"
        over = api.post("/api/v1/bot/move", json=body | {"fen": found_mate()})
        assert over.status_code == 422 and "game is over" in over.json()["detail"]
        for bad in ({"opponent": "oracle"}, {"level": -1}, {"level": 21}, {"fen": "nonsense"}):
            assert api.post("/api/v1/bot/move", json=body | bad).status_code == 422
        assert api.get("/api/v1/health").json()["bot_stockfish"] is True


def found_mate() -> str:
    board = chess.Board(MATE_IN_ONE)
    board.push_san("Qxf7#")
    return board.fen()


def test_model_opponent_without_a_key_is_refused_by_the_policy(guard):
    model = Player()
    app = app_with(guard, model, chosen=Settings({}))
    with TestClient(app, base_url="http://127.0.0.1:8000") as api:
        found = api.post("/api/v1/bot/move", json={"fen": START, "opponent": "model"}).json()
    assert found["move"] is None and found["denied"] and model.asked == []


# The bot's own Stockfish


def test_levels_run_from_stockfishs_floor_to_full_strength():
    assert list(ELO) == [1, 2, 3, 4, 5, 6, 7, 8]
    assert ELO[1] == 1320 and ELO[8] is None
    limited = [elo for elo in ELO.values() if elo]
    assert limited == sorted(limited)


def test_real_stockfish_plays_legal_moves_at_each_end():
    engine = BotEngine()
    if not engine.available:
        pytest.skip("Stockfish is not installed")

    async def work():
        try:
            board = chess.Board()
            return [await engine.move(board, level) for level in (1, 8)], board
        finally:
            await engine.close()

    moves, board = asyncio.run(work())
    assert all(move in board.legal_moves for move in moves)


def test_no_stockfish_is_said_plainly(monkeypatch):
    monkeypatch.setattr("ace.engine.find_stockfish", lambda: None)
    engine = BotEngine()
    assert not engine.available
    with pytest.raises(EngineUnavailable, match="Stockfish was not found"):
        asyncio.run(engine.move(chess.Board(), 1))

import random

import chess
import pytest

from ace.engine import Line, Score
from ace.facts.assess import pawn_weaknesses
from ace.facts.models import EngineView
from ace.facts.service import BUILDERS, build
from ace.facts.tools import exchange, weak_squares


def facts(fen: str, panel: str, engine: EngineView | None = None) -> str:
    board = chess.Board(fen)
    assert board.is_valid(), "the test position is not legal"
    return "\n".join(item.text for item in build(board, engine)[panel])


def squares(text: str) -> set[int]:
    return {chess.parse_square(name) for name in text.split()}


SCHOLAR = "r1bqkbnr/pppp1ppp/2n5/4p2Q/2B1P3/8/PPPP1PPP/RNB1K1NR w KQkq - 0 4"
BACK_RANK = "6k1/5ppp/8/1N6/8/8/5PPP/r3R1K1 w - - 0 30"


@pytest.mark.parametrize(
    ("fen", "panel", "expected"),
    [
        (chess.STARTING_FEN, "material", "Material is level."),
        (BACK_RANK, "material", "White is ahead by 3 points."),
        ("4k3/8/8/8/8/8/8/2B1KB1n w - - 0 1", "material", "Only White has the bishop pair."),
        ("2b1k3/8/8/8/8/8/8/2B1K3 w - - 0 1", "material", "on opposite colours"),
        (
            "4k3/pp6/8/8/8/8/8/4KN2 w - - 0 1",
            "material",
            "White's extra 1 knight against Black's extra 2 pawns",
        ),
        ("4k3/8/8/3pP3/8/8/8/4K3 w - - 0 1", "position", "White has a passed pawn: e5."),
        ("4k3/p7/8/8/8/8/P6P/4K3 w - - 0 1", "position", "Black's half-open file: h."),
        ("4k3/p7/8/8/8/8/P6P/4K3 w - - 0 1", "position", "Open files: b, c, d, e, f and g."),
        ("6k1/5ppp/8/8/8/8/5PPP/6K1 w - - 0 1", "position", "g1: 3 pawns shielding it"),
        (SCHOLAR, "time", "White has 3 minor pieces on their starting squares: b1, c1 and g1."),
        (SCHOLAR, "time", "White has 43 legal moves"),
        ("4k3/8/8/8/8/8/8/4K2R w K - 0 1", "time", "White can castle now: O-O."),
        ("4k3/8/8/8/8/8/8/4K2R w K - 0 1", "time", "White may still castle kingside."),
        (SCHOLAR, "checks", "Qxf7# is checkmate."),
        (SCHOLAR, "checks", "Bxf7+ gives check."),
        (chess.STARTING_FEN, "checks", "White has no checks."),
        ("4k3/8/8/8/8/8/4r3/4K3 w - - 0 1", "checks", "in check from the rook on e2"),
        (BACK_RANK, "checks", "If Black could move now, its checks would be Rxe1#."),
        (SCHOLAR, "captures", "Qxh7 loses 8 points"),
        (BACK_RANK, "captures", "Rxa1 wins 5 points"),
        (chess.STARTING_FEN, "captures", "White has no captures."),
        ("4k3/8/8/3pP3/8/8/8/4K3 w - d6 0 2", "captures", "exd6 wins 1 point"),
        (BACK_RANK, "attacks", "Black threatens Rxe1#, which is checkmate."),
        (BACK_RANK, "attacks", "Undefended but not attacked: White's knight on b5."),
        (
            "3qk3/8/8/3n3b/8/8/8/3RK2R w K - 0 1",
            "attacks",
            "rook on d1 is attacked 1× (from h5) and defended 1×",
        ),
        (
            "4k3/8/4p3/3n1b2/8/8/8/3R1RK1 w - - 0 1",
            "attacks",
            "pawn on e6 is the only defender of the knight on d5 and bishop on f5",
        ),
        (
            "r1bqkbnr/ppp2ppp/2np4/1B2p3/4P3/5N2/PPPP1PPP/RNBQK2R w KQkq - 0 4",
            "tactics",
            "White's bishop on b5 pins the knight on c6 to Black's king.",
        ),
        (
            "rnbqkb1r/ppp1pppp/5n2/3p2B1/3P4/8/PPP1PPPP/RN1QKBNR b KQkq - 0 3",
            "tactics",
            "No pins",
        ),
        (
            "4k3/4q3/5n2/6B1/8/8/8/5K2 b - - 0 1",
            "tactics",
            "White's bishop on g5 pins the knight on f6 against the queen on e7.",
        ),
        (
            "4r1k1/8/8/4q3/8/8/8/4R1K1 b - - 0 1",
            "tactics",
            "White's rook on e1 skewers the queen on e5 and the rook on e8.",
        ),
        (
            "r3k3/8/8/1N6/8/8/8/4K3 w - - 0 1",
            "tactics",
            "Nc7+ would fork the rook on a8 and king on e8.",
        ),
        (
            "r3k3/2N5/8/8/8/8/8/4K3 b - - 0 1",
            "tactics",
            "White's knight on c7 attacks the rook on a8 and king on e8 at once.",
        ),
        (
            "4k3/8/8/8/4N3/8/8/4RK2 w - - 0 1",
            "tactics",
            "uncovers a check from the rook on e1 on the king on e8",
        ),
        (
            "4k3/pp3ppp/8/3N4/8/4P3/PP3PPP/4K3 w - - 0 1",
            "plans",
            "White's knight on d5 holds an outpost.",
        ),
        ("6k1/5ppp/8/8/8/8/PPP2PPP/6K1 w - - 0 1", "strategies", "queenside pawn majority, 3"),
        (chess.STARTING_FEN, "strategies", "This is the opening."),
        (
            "r2qkb1r/ppp2ppp/2np1n2/4p1B1/2B1P1b1/2NP1N2/PPP2PPP/R2QK2R b KQkq - 0 6",
            "strategies",
            "This is the opening.",
        ),
        (BACK_RANK, "strategies", "This is an endgame."),
        ("4k3/8/8/3p4/3P4/8/8/4K3 w - - 0 1", "strategies", "1 pair of pawns is blocked"),
        (
            "2kr3r/ppp2ppp/8/8/8/8/PPP2PPP/R2Q1RK1 w - - 0 1",
            "strategies",
            "The kings are on opposite wings.",
        ),
    ],
)
def test_known_positions(fen, panel, expected):
    assert expected in facts(fen, panel)


def test_fork_is_not_suggested_when_the_piece_would_be_lost():
    assert "fork" not in facts("r3k3/3q4/8/1N6/8/8/8/4K3 w - - 0 1", "tactics").replace(
        "No pins, forks", ""
    )


def test_pinned_piece_does_not_defend():
    # The knight on e7 is pinned to its king, so d5 is undefended.
    text = facts("4k3/4n3/8/3p4/8/1B6/8/4RK2 w - - 0 1", "attacks")
    assert "pawn on d5 is attacked 1× (from b3) and undefended" in text


@pytest.mark.parametrize(
    ("fen", "move", "points"),
    [
        ("4k3/8/2p5/3p4/8/8/8/3RK3 w - - 0 1", "d1d5", -4),
        ("4k3/8/2p5/3p4/4P3/8/8/3RK3 w - - 0 1", "e4d5", 1),
        ("4k3/8/8/3r4/4P3/8/8/4K3 w - - 0 1", "e4d5", 5),
        ("3rk3/8/8/3r4/8/8/3R4/3RK3 w - - 0 1", "d2d5", 5),
        ("1r2k3/P7/8/8/8/8/8/4K3 w - - 0 1", "a7b8q", 13),
    ],
)
def test_exchange(fen, move, points):
    assert exchange(chess.Board(fen), chess.Move.from_uci(move)) == points


def test_pawn_weaknesses():
    board = chess.Board("4k3/8/8/2p5/4P1P1/3P4/3P4/4K3 w - - 0 1")
    white = pawn_weaknesses(board, chess.WHITE)
    assert set(white["doubled"]) == squares("d2 d3")
    assert set(white["isolated"]) == squares("g4")
    assert set(white["passed"]) == squares("e4 g4")
    # d4 is covered by the c5 pawn, and no pawn can support d3's advance.
    board = chess.Board("4k3/8/8/2p5/4P3/3P4/8/4K3 w - - 0 1")
    assert pawn_weaknesses(board, chess.WHITE)["backward"] == [chess.D3]


def test_no_weak_squares_at_the_start():
    assert weak_squares(chess.Board(), chess.WHITE) == []


def test_engine_facts():
    board = chess.Board()
    view = EngineView(
        lines=[
            Line(moves=["e2e4", "e7e5"], score=Score(cp=250)),
            Line(moves=["d2d4"], score=Score(cp=20)),
        ],
        threat=Line(moves=["e7e5"], score=Score(cp=-10)),
        earlier=(6, Score(cp=20)),
    )
    panels = build(board, view)
    text = {name: "\n".join(item.text for item in items) for name, items in panels.items()}
    assert "Stockfish line 1 (+2.5), moving the pawn on e2: 1. e4 e5" in text["plans"]
    assert "One move stands out: e4 (+2.5). The next best scores +0.2." in text["tactics"]
    assert "Stockfish would play 1... e5 (-0.1)" in text["attacks"]
    assert "White is winning" in text["strategies"]
    assert "from +0.2 to +2.5, in White's favour" in text["strategies"]


def test_checks_are_ordered_for_the_side_to_move():
    board = chess.Board("4k3/8/8/8/8/8/8/Q3K2R b - - 0 1")
    board.turn = chess.WHITE
    moves = [m for m in board.legal_moves if board.gives_check(m)]
    checks = [Line(moves=[m.uci()], score=Score(cp=i * 10)) for i, m in enumerate(moves)]
    first = build(board, EngineView(checks=checks))["checks"][0].text
    assert first.startswith(board.san(moves[-1]))


def test_finished_games():
    mated = "rnb1kbnr/pppp1ppp/8/4p3/6Pq/5P2/PPPPP2P/RNBQKBNR w KQkq - 1 3"
    assert "The game is over." in facts(mated, "time")
    assert "in check from the queen on h4" in facts(mated, "checks")
    assert "The game is over." in facts("7k/5Q2/6K1/8/8/8/8/8 b - - 0 1", "time")


def test_random_games_never_break_the_builders():
    """Every panel has facts, with ordered IDs, and nothing changes the board."""
    rng = random.Random(7)
    for _ in range(10):
        board = chess.Board()
        while not board.is_game_over() and board.ply() < 160:
            board.push(rng.choice(list(board.legal_moves)))
            if board.ply() % 3:
                continue
            before = board.fen()
            panels = build(board)
            assert board.fen() == before
            assert list(panels) == list(BUILDERS)
            for name, items in panels.items():
                assert [f.id for f in items] == [f"{name}.{i + 1}" for i in range(len(items))]
                assert items
            legal_checks = {board.san(m) for m in board.legal_moves if board.gives_check(m)}
            listed = {f.text.split()[0] for f in panels["checks"] if f.arrows}
            assert legal_checks <= listed

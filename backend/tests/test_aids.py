"""The board's visual aids (ADR 25): positions written for the purpose."""

import chess
import pytest
from fastapi.testclient import TestClient
from test_analysis import settings
from test_chat import FakeEngine

from ace.api.app import create_app
from ace.cache import Cache
from ace.facts.aids import aids

START = chess.Board()


def arrows(fen: str, dashed: bool = False) -> set[tuple[str, str, str]]:
    found = aids(chess.Board(fen)).arrows
    return {(a.orig, a.dest, a.side) for a in found if a.dashed == dashed}


def control(fen: str) -> dict[str, tuple[int, int]]:
    return {c.square: (c.white, c.black) for c in aids(chess.Board(fen)).control}


def attackers(fen: str) -> dict[str, set[str]]:
    return {c.square: set(c.by) for c in aids(chess.Board(fen)).control}


# Attacks


def test_at_the_start_no_piece_attacks_another():
    assert not arrows(chess.STARTING_FEN), "what a piece defends is not drawn"
    # The rooks and queens look through their own pawn at the pawn across the board.
    looking = arrows(chess.STARTING_FEN, dashed=True)
    assert looking == {(f"{file}1", f"{file}7", "white") for file in "adh"} | {
        (f"{file}8", f"{file}2", "black") for file in "adh"
    }


def test_an_arrow_ends_on_a_piece_of_the_other_side_only():
    # White's knight attacks the pawn on d5 and defends the pawn on e2.
    found = arrows("4k3/8/8/3p4/8/2N5/4P3/4K3 w - - 0 1")
    assert found == {("c3", "d5", "white")}
    board = chess.Board("r1bq1rk1/pp2bppp/2n1pn2/2pp4/3P1B2/2PBPN2/PP1N1PPP/R2QK2R w KQ - 4 8")
    for arrow in aids(board).arrows:
        orig, dest = chess.parse_square(arrow.orig), chess.parse_square(arrow.dest)
        assert board.color_at(orig) == (arrow.side == "white")
        assert board.color_at(dest) == (arrow.side == "black"), "plain or dashed"


def test_empty_squares_and_a_side_s_own_pieces_get_no_arrow():
    assert not aids(chess.Board("4k3/8/8/8/8/8/3P4/R3K3 w - - 0 1")).arrows
    # A check is an arrow: it ends on the other side's king.
    assert ("e1", "e8", "white") in arrows("4k3/8/8/8/8/8/8/4R1K1 b - - 0 1")
    # No dashed arrow through a piece to the side's own piece: a battery is drawn by its aim.
    assert not arrows("6k1/8/8/8/8/8/8/R2NK3 w - - 0 1", dashed=True)
    assert not arrows("6k1/8/8/8/8/3R4/8/3R2K1 w - - 0 1", dashed=True)


def test_a_pawn_has_arrows_for_its_captures_and_never_its_push():
    found = arrows("4k3/8/8/3p4/2P1P3/8/8/4K3 w - - 0 1")
    assert {("c4", "d5", "white"), ("e4", "d5", "white")} <= found
    assert {("d5", "c4", "black"), ("d5", "e4", "black")} <= found
    assert not {
        arrow for arrow in arrows("4k3/8/8/4p3/4P3/8/8/4K3 w - - 0 1") if arrow[0] in ("e4", "e5")
    }


def test_a_pinned_piece_still_has_its_arrows():
    # The knight on e2 is pinned to its king by the rook on e8, and still attacks the pawn on d4.
    assert ("e2", "d4", "white") in arrows("4r1k1/8/8/8/3p4/8/4N3/4K3 w - - 0 1")


def test_it_does_not_matter_who_is_to_move():
    white = "r1bqkbnr/pppp1ppp/2n5/1B2p3/4P3/5N2/PPPP1PPP/RNBQK2R w KQkq - 3 3"
    assert aids(chess.Board(white)) == aids(chess.Board(white.replace(" w ", " b ")))


# X-rays and pins: one piece in between


@pytest.mark.parametrize(
    ("fen", "arrow", "what"),
    [
        ("4k3/8/8/8/8/4n3/8/4R1K1 w - - 0 1", ("e1", "e8", "white"), "a pin to the king"),
        (
            "3qk3/8/8/8/8/3n4/8/3R2K1 w - - 0 1",
            ("d1", "d8", "white"),
            "a pin to a piece worth more",
        ),
        ("4k3/8/8/8/8/3q4/3n4/3R2K1 w - - 0 1", ("d1", "d3", "white"), "a skewer"),
        ("6k1/8/8/3p4/8/3R4/8/3R2K1 w - - 0 1", ("d1", "d5", "white"), "a battery"),
        ("6k1/5b2/8/3P4/8/1B6/8/6K1 w - - 0 1", ("b3", "f7", "white"), "an attack that opens"),
        (
            "6k1/5b2/8/3P4/8/1B6/8/6K1 w - - 0 1",
            ("f7", "b3", "black"),
            "the same, from the other side",
        ),
    ],
)
def test_each_row_of_the_table_is_a_dashed_arrow(fen, arrow, what):
    assert arrow in arrows(fen, dashed=True), what
    assert arrow not in arrows(fen), "it is not drawn as an attack too"


def test_two_pieces_in_between_are_not_drawn():
    found = arrows("4k3/8/4p3/8/8/4n3/8/4R1K1 w - - 0 1", dashed=True)
    assert ("e1", "e6", "white") in found, "one piece in between"
    assert ("e1", "e8", "white") not in found, "two"


def test_only_bishops_rooks_and_queens_have_dashed_arrows():
    # A knight, a king and a pawn never look through a piece.
    assert not arrows("4k3/8/8/3p4/2P5/1N6/8/4K3 w - - 0 1", dashed=True)
    board = chess.Board("r1bqkb1r/pppp1ppp/2n2n2/1B2p3/4P3/5N2/PPPP1PPP/RNBQ1RK1 b kq - 5 4")
    for arrow in aids(board).arrows:
        if arrow.dashed:
            kind = board.piece_type_at(chess.parse_square(arrow.orig))
            assert kind in (chess.BISHOP, chess.ROOK, chess.QUEEN)


def test_a_rook_looks_along_lines_and_a_bishop_along_diagonals():
    # The rook on a1 has a piece behind the pawn on a4, but nothing along the diagonal to h8.
    found = arrows("r6k/8/8/8/P7/8/8/R5K1 w - - 0 1", dashed=True)
    assert found == {("a1", "a8", "white"), ("a8", "a1", "black")}


# Control


def test_control_counts_the_attackers_of_each_side():
    found = control("4k3/8/8/3p4/8/2N5/4P3/4K3 w - - 0 1")
    assert found["d5"] == (1, 0), "the knight"
    assert found["e4"] == (1, 1), "the knight, and Black's pawn"
    assert found["d3"] == (1, 0), "the pawn on e2"
    assert found["d2"] == (1, 0) and found["d7"] == (0, 1), "each king"
    assert "a8" not in found and "h4" not in found, "a square that nothing attacks is left out"


def test_a_defended_piece_has_its_defenders():
    assert control(chess.STARTING_FEN)["d2"] == (4, 0), (
        "the queen, the king, the bishop and the knight"
    )
    assert control(chess.STARTING_FEN)["f3"] == (3, 0)


def test_a_pinned_piece_and_a_king_count():
    found = control("4r1k1/8/8/8/3p4/8/4N3/4K3 w - - 0 1")
    assert found["d4"] == (1, 0), "the pinned knight"
    assert found["e2"] == (1, 1), "the king, and the rook"


def test_a_piece_behind_another_does_not_count():
    # Two rooks on the d file: only the front one attacks d5.
    assert control("6k1/8/8/3p4/8/3R4/8/3R2K1 w - - 0 1")["d5"] == (1, 0)


def test_every_count_agrees_with_python_chess():
    board = chess.Board("r1bq1rk1/pp2bppp/2n1pn2/2pp4/3P1B2/2PBPN2/PP1N1PPP/R2QK2R w KQ - 4 8")
    found = control(board.fen())
    for square in chess.SQUARES:
        counts = (
            len(board.attackers(chess.WHITE, square)),
            len(board.attackers(chess.BLACK, square)),
        )
        assert found.get(chess.square_name(square), (0, 0)) == counts


def test_each_square_names_the_pieces_that_attack_it():
    found = attackers("4k3/8/8/3p4/8/2N5/4P3/4K3 w - - 0 1")
    assert found["e4"] == {"c3", "d5"}, "the knight, and Black's pawn"
    assert found["d3"] == {"e2"} and found["d2"] == {"e1"}
    # So the squares one piece controls can be picked out: the knight's eight, empty or not.
    assert {square for square, by in found.items() if "c3" in by} == {
        "a2", "a4", "b1", "b5", "d1", "d5", "e2", "e4",
    }  # fmt: skip
    for square in aids(START).control:
        assert len(square.by) == square.white + square.black


# Over HTTP


def test_aids_over_http(guard):
    app = create_app(engine=FakeEngine(), settings=settings(), cache=Cache(None), guard=guard)
    with TestClient(app, base_url="http://127.0.0.1:8000") as api:
        found = api.post("/api/v1/positions/aids", json={"fen": chess.STARTING_FEN})
        assert found.status_code == 200
        body = found.json()
        assert {"orig": "d1", "dest": "d7", "side": "white", "dashed": True} in body["arrows"]
        assert {
            "square": "d2",
            "white": 4,
            "black": 0,
            "by": ["b1", "c1", "d1", "e1"],
        } in body["control"]
        assert api.post("/api/v1/positions/aids", json={"fen": "nonsense"}).status_code == 422

import io

import chess
import chess.pgn
import pytest

from ace.errors import AceError
from ace.games.models import Game
from ace.games.pgn import dump_pgn, load_pgn, new_game
from ace.games.position import describe, parse_fen, play

ANNOTATED = """[Event "Round \\"trip\\""]
[Site "Here"]
[Date "2026.12.17"]
[Round "1"]
[White "Ann"]
[Black "Bo"]
[Result "1-0"]
[WhiteElo "1500"]

{ Before the game } 1. e4 $1 { Best [%clk 0:10:00] } { by test }
( { Or } 1. d4 d5 ( 1... Nf6 2. c4 )
2. c4 { Queen's Gambit } ) 1... e5 ( 1... c5 $6 ) 2. Nf3 Nc6 3. Bb5 a6 1-0
"""


def opened(text: str) -> Game:
    game = load_pgn(text).game
    assert game is not None
    return game


def test_pgn_round_trip_keeps_everything():
    first = opened(ANNOTATED)
    text = dump_pgn(first)
    assert opened(text) == first
    assert " ".join(text.split()) == " ".join(ANNOTATED.split())


def test_main_line_is_first_child():
    game = opened(ANNOTATED)
    root = game.nodes[0]
    assert [game.nodes[i].san for i in root.children] == ["e4", "d4"]
    assert game.nodes[root.children[1]].starting_comments == ["Or"]


def test_custom_start_exports_setup_tags():
    fen = "4k3/8/8/8/8/8/4P3/4K3 b - - 0 12"
    text = dump_pgn(new_game(fen))
    assert '[SetUp "1"]' in text and f'[FEN "{fen}"]' in text
    assert opened(text).nodes[0].fen == fen


def test_standard_start_has_no_setup_tags():
    text = dump_pgn(new_game(chess.STARTING_FEN))
    assert "SetUp" not in text and "FEN" not in text


def test_null_move_survives():
    text = dump_pgn(opened("1. e4 -- 2. d4 *"))
    assert "1. e4 -- 2. d4" in text


def test_closing_brace_in_comment_cannot_corrupt_the_file():
    game = opened("1. e4 e5 *")
    game.nodes[1].comments = ["odd } comment"]
    assert [n.san for n in opened(dump_pgn(game)).nodes] == [None, "e4", "e5"]


def test_several_games_are_listed_then_opened():
    other = ANNOTATED.replace("Ann", "Cy")
    listed = load_pgn(ANNOTATED + "\n" + other)
    assert [g.white for g in listed.games] == ["Ann", "Cy"]
    assert listed.game is None
    second = load_pgn(ANNOTATED + "\n" + other, 1)
    assert second.selected == 1
    assert second.game and ("White", "Cy") in second.game.headers
    with pytest.raises(AceError, match="not in this PGN"):
        load_pgn(ANNOTATED, 4)


def test_illegal_move_is_skipped_with_a_warning():
    loaded = load_pgn("1. e4 e5 2. Ke3 Nc6 *")
    assert loaded.game and [n.san for n in loaded.game.nodes[1:]] == ["e4", "e5"]
    assert loaded.warnings == ["Skipped the line from 'Ke3', which is not a legal move there."]


@pytest.mark.parametrize("text", ["", "   \n", "hello world"])
def test_text_without_a_game(text):
    with pytest.raises(AceError, match="No games"):
        load_pgn(text)


@pytest.mark.parametrize("variant", ["Atomic", "Chess960", "Nonsense"])
def test_variants_are_refused(variant):
    with pytest.raises(AceError, match="Only standard chess"):
        load_pgn(f'[Variant "{variant}"]\n\n1. e4 *')


def test_long_game_does_not_hit_recursion_limits():
    moves = ["g1f3", "g8f6", "f3g1", "f6g8"] * 400
    source = chess.pgn.Game()
    source.add_line([chess.Move.from_uci(m) for m in moves])
    game = opened(str(source))
    assert len(game.nodes) == 1601
    assert chess.pgn.read_game(io.StringIO(dump_pgn(game))).end().ply() == 1600


def test_export_refuses_illegal_moves_and_broken_trees():
    game = opened("1. e4 e5 *")
    game.nodes[1].uci = "e2e5"
    with pytest.raises(AceError, match="not legal"):
        dump_pgn(game)
    cyclic = opened("1. e4 e5 *")
    cyclic.nodes[2].children = [1]
    with pytest.raises(AceError, match="valid tree"):
        dump_pgn(cyclic)


@pytest.mark.parametrize(
    ("fen", "message"),
    [
        ("abc", "expected 8 rows"),
        ("8/8/8/8/8/8/8/8 w - - 0 1", "needs a king"),
        ("4k3/8/8/8/8/8/8/4K2R w Q - 0 1", "castling rights"),
        ("4k3/8/8/8/8/8/8/4RK2 w - - 0 1", "just moved is in check"),
    ],
)
def test_invalid_fen_says_why(fen, message):
    with pytest.raises(AceError, match=message):
        parse_fen(fen)


def test_position_lists_moves_and_promotions():
    start = describe(chess.Board())
    assert start.dests["e2"] == ["e3", "e4"] or set(start.dests["e2"]) == {"e3", "e4"}
    promoting = describe(parse_fen("7k/4P3/8/8/8/8/8/4K3 w - - 0 1"))
    assert promoting.promotions == ["e7e8"]


def test_play():
    played = play(chess.Board(), "e2e4")
    assert (played.san, played.ply) == ("e4", 1)
    for bad in ("e2e5", "zz", "0000"):
        with pytest.raises(AceError):
            play(chess.Board(), bad)


def test_checkmate_is_reported():
    board = chess.Board()
    for san in ("f3", "e5", "g4", "Qh4#"):
        board.push_san(san)
    assert describe(board).outcome == "Checkmate. Black wins."

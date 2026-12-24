"""What a chat reply claims, read and judged (ADR 24). No model and no policy."""

import chess
import pytest

from ace.facts.claims import Worked, claims_in, read_working, sentences, unbacked, working_holds
from ace.facts.models import fact

START = chess.Board()
# After 1. e4 e5 2. Qh5 Nc6 3. Bc4: White to move mates with Qxf7.
MATE_NEXT = chess.Board("r1bqkbnr/pppp1ppp/2n5/4p2Q/2B1P3/8/PPPP1PPP/RNB1K1NR w KQkq - 0 4")
# White's knight on e2 is pinned to its king by the rook on e8.
PINNED = chess.Board("4r1k1/8/8/8/8/8/4N3/4K3 w - - 0 1")
# White is a knight up, and Black's pawn on d5 is attacked by the knight and not defended.
KNIGHT_UP = chess.Board("4k3/8/8/3p4/8/2N5/8/4K3 w - - 0 1")
IN_CHECK = chess.Board("4k3/8/8/8/8/8/4r3/4K3 w - - 0 1")
STALEMATE = chess.Board("7k/5Q2/6K1/8/8/8/8/8 b - - 0 1")


def said(text, board=START, facts=(), more=()):
    return {c.text: c.holds for c in claims_in(text, [board, *more], list(facts))}


# ---- sentences


def test_a_move_number_does_not_end_a_sentence():
    assert sentences("Play 1. e4 e5 2. Nf3 now. Then castle!\nGood luck") == [
        "Play 1. e4 e5 2. Nf3 now.",
        "Then castle!",
        "Good luck",
    ]


# ---- a piece on a square


@pytest.mark.parametrize(
    ("text", "claim", "holds"),
    [
        ("The knight on g1 can come out.", "the knight on g1", True),
        ("The knight on f3 is strong.", "the knight on f3", False),
        ("White's bishop on c1 is at home.", "White's bishop on c1", True),
        ("Black's bishop on c1 is at home.", "Black's bishop on c1", False),
        ("The black queen on d8 has not moved.", "Black's queen on d8", True),
        ("Your rook is on a1.", "the rook on a1", True),
        ("Your rook stands on a2.", "the rook on a2", False),
    ],
)
def test_a_piece_on_a_square_is_checked(text, claim, holds):
    assert said(text) == {claim: holds}


def test_a_piece_may_stand_there_in_a_position_that_was_looked_up():
    after = START.copy()
    after.push_san("Nf3")
    assert said("The knight on f3 is strong.", more=[after]) == {"the knight on f3": True}


@pytest.mark.parametrize(
    "text",
    [
        "A knight on e5 would be strong.",
        "If you get there, the knight on e5 is strong.",
        "After Nf3 the knight on f3 is strong.",
        "There is no longer the knight on f3 to worry about.",
        "Put a knight on e5.",
    ],
)
def test_a_supposition_or_a_denial_is_not_read(text):
    assert said(text) == {}


# ---- a move called possible or not


@pytest.mark.parametrize(
    ("text", "claim", "holds"),
    [
        ("Nf3 is legal.", "Nf3 is possible", True),
        ("Nf3 is a perfectly legal move.", "Nf3 is possible", True),
        ("Qxf7 is possible.", "Qxf7 is possible", False),
        ("Qxf7 is illegal here.", "Qxf7 is not possible", True),
        ("Qxf7 is not a legal move.", "Qxf7 is not possible", True),
        ("Qxf7 isn't possible.", "Qxf7 is not possible", True),
        ("Nf3 is impossible.", "Nf3 is not possible", False),
        ("You cannot play Qxf7 yet.", "Qxf7 is not possible", True),
        ("You can't castle with O-O.", "O-O is not possible", True),
        ("You cannot play Nf3.", "Nf3 is not possible", False),
        ("White is not able to capture Bxf7 now.", "Bxf7 is not possible", True),
    ],
)
def test_a_move_called_possible_or_not_is_checked_on_the_board(text, claim, holds):
    assert said(text) == {claim: holds}


def test_a_fact_that_names_the_move_does_not_settle_it():
    """The gap ADR 24 closes: the question's fact names the move, and the reply calls it fine."""
    asked = fact("Qxf7 is not a move for White, who is to move.")
    assert said("Qxf7 is legal and strong.", facts=[asked]) == {"Qxf7 is possible": False}


def test_a_move_after_another_is_not_read():
    assert said("After Nf3, Qxf7 is illegal.") == {}


# ---- check, checkmate, stalemate


@pytest.mark.parametrize(
    ("text", "board", "claim", "holds"),
    [
        ("Qxf7 is checkmate.", MATE_NEXT, "Qxf7 is checkmate", True),
        ("Qxf7# is mate.", MATE_NEXT, "Qxf7 is checkmate", True),
        ("Qxf7 mates.", MATE_NEXT, "Qxf7 is checkmate", True),
        ("Bxf7 is checkmate.", MATE_NEXT, "Bxf7 is checkmate", False),
        ("Bxf7 gives check.", MATE_NEXT, "Bxf7 is check", True),
        ("Qxf7 is check.", MATE_NEXT, "Qxf7 is check", True),
        ("Nf3 is check.", MATE_NEXT, "Nf3 is check", False),
        ("White is in check.", IN_CHECK, "White is in check", True),
        ("Black is in check.", IN_CHECK, "Black is in check", False),
        ("White is not in check.", IN_CHECK, "White is not in check", False),
        ("White is not in check.", START, "White is not in check", True),
        ("The position is stalemate.", STALEMATE, "the position is stalemate", True),
        ("It is checkmate.", STALEMATE, "the position is checkmate", False),
    ],
)
def test_check_and_mate_are_checked(text, board, claim, holds):
    assert said(text, board) == {claim: holds}


def test_a_mate_the_other_side_threatens_is_read_as_if_it_could_move():
    black_to_move = MATE_NEXT.copy()
    black_to_move.turn = chess.BLACK
    assert said("Qxf7 is mate.", black_to_move) == {"Qxf7 is checkmate": True}


def test_mate_in_a_number_of_moves_is_not_read():
    assert said("Qh5 is mate in two.", START) == {}


# ---- who is ahead in material


@pytest.mark.parametrize(
    ("text", "claim", "holds"),
    [
        ("White is up a knight.", "White is ahead in knights", True),
        ("White is a knight up.", "White is ahead in knights", True),
        ("Black is a knight up.", "Black is ahead in knights", False),
        ("Black is up a pawn.", "Black is ahead in pawns", True),
        ("White is a pawn down.", "White is behind in pawns", True),
        ("White is ahead by two points.", "White is ahead in points", True),
        ("Black is ahead in material.", "Black is ahead in material", False),
        ("Black is down material.", "Black is behind in material", True),
        ("White has an extra piece.", "White is ahead in pieces", True),
        ("Material is equal.", "material is equal", False),
    ],
)
def test_who_is_ahead_in_material_is_checked(text, claim, holds):
    assert said(text, KNIGHT_UP) == {claim: holds}


def test_equal_material_holds_at_the_start():
    assert said("Material is still even.") == {"material is equal": True}


# ---- who stands better


WHITE_BETTER = fact("Stockfish: White is slightly better, at +0.6.")
LEVEL = fact("Stockfish: about equal, at +0.1.")


@pytest.mark.parametrize(
    ("text", "facts", "claim", "holds"),
    [
        ("White is better.", [WHITE_BETTER], "White is better", True),
        ("White is clearly winning.", [WHITE_BETTER], "White is winning", True),
        ("Black is worse.", [WHITE_BETTER], "Black is worse", True),
        ("Black is better.", [WHITE_BETTER], "Black is better", False),
        ("White is losing.", [WHITE_BETTER], "White is losing", False),
        ("White has a clear advantage.", [WHITE_BETTER], "White has the advantage", True),
        ("Black has the upper hand.", [WHITE_BETTER], "Black has the advantage", False),
        ("The position is roughly equal.", [LEVEL], "the position is equal", True),
        ("The game is level.", [WHITE_BETTER], "the position is equal", False),
        ("White is better.", [], "White is better", False),
    ],
)
def test_who_stands_better_needs_stockfishs_view(text, facts, claim, holds):
    assert said(text, facts=facts) == {claim: holds}


def test_an_advantage_of_another_kind_is_not_read():
    assert said("White has a space advantage.", facts=[WHITE_BETTER]) == {}


def test_a_claim_made_twice_is_given_once_and_fails_if_either_does():
    assert said("Nf3 is legal. Nf3 is legal.") == {"Nf3 is possible": True}


def test_plain_advice_makes_no_claim():
    assert said("Develop your knights and castle early. Nf3 is a good start.") == {}


# ---- the working


def test_the_working_is_read_in_order_and_once():
    reply = "Fine.\n[%csl Ge5]\n[%ace attacks g5f7, defends d1-d4; pinned f6, hangs c6, legal Nf3]"
    reply += "[%ace illegal Qxf7#, attacks g5f7, legal e4]"
    assert [(m.text, m.kind, m.squares, m.move) for m in read_working(reply)] == [
        ("attacks g5f7", "attacks", ("g5", "f7"), ""),
        ("defends d1d4", "defends", ("d1", "d4"), ""),
        ("pinned f6", "pinned", ("f6",), ""),
        ("hangs c6", "hangs", ("c6",), ""),
        ("legal Nf3", "legal", (), "Nf3"),
        ("illegal Qxf7#", "illegal", (), "Qxf7"),
        ("legal e4", "legal", (), "e4"),
    ]


@pytest.mark.parametrize("item", ["attacks Ng5 f7", "pins f6", "legal knight f3", "forks c7"])
def test_a_mark_that_cannot_be_read_is_not_valid(item):
    (mark,) = read_working(f"[%ace {item}]")
    assert not mark.valid
    assert mark.text == item[:20]


def test_a_reply_with_no_working_has_none():
    assert read_working("Play Nf3. [%csl Gf3]") == []


@pytest.mark.parametrize(
    ("item", "board", "holds"),
    [
        ("attacks c3d5", KNIGHT_UP, True),
        ("attacks c3e4", KNIGHT_UP, True),  # an empty square it covers
        ("attacks c3c5", KNIGHT_UP, False),
        ("attacks d5c3", KNIGHT_UP, False),  # a pawn does not attack backwards
        ("attacks b1d2", START, False),  # its own pawn stands there: that is a defence
        ("defends b1d2", START, True),
        ("defends b1c3", START, False),  # nothing stands there
        ("defends c3d5", KNIGHT_UP, False),  # that is an attack
        ("pinned e2", PINNED, True),
        ("pinned e1", PINNED, False),
        ("pinned d4", PINNED, False),  # an empty square
        ("hangs d5", KNIGHT_UP, True),
        ("hangs c3", KNIGHT_UP, False),
        ("hangs e2", PINNED, False),  # the king defends it
        ("legal Nf3", START, True),
        ("legal e4", START, True),
        ("legal Qxf7", START, False),
        ("legal e5", START, True),  # the other side could, if it were to move
        ("illegal Qxf7", START, True),
        ("illegal Nf3", START, False),
    ],
)
def test_each_mark_is_judged_on_the_board(item, board, holds):
    (mark,) = read_working(f"[%ace {item}]")
    assert working_holds(mark, [board], []) is holds


def test_a_mark_may_hold_in_a_position_that_was_looked_up_but_illegal_is_for_the_board():
    after = START.copy()
    after.push_san("Nf3")
    after.push_san("d5")
    assert working_holds(Worked("legal Ne5", "legal", move="Ne5"), [START, after], [])
    assert working_holds(Worked("illegal Ne5", "illegal", move="Ne5"), [START, after], [])
    assert working_holds(Worked("attacks f3e5", "attacks", ("f3", "e5")), [START, after], [])


def test_a_fact_can_back_a_mark():
    drawn = fact("The bishop bears on f7.", arrows=[(chess.C4, chess.F7)])
    pin = fact("The knight is pinned to the queen.", [chess.F6])
    assert working_holds(Worked("attacks c4f7", "attacks", ("c4", "f7")), [START], [drawn])
    assert working_holds(Worked("pinned f6", "pinned", ("f6",)), [START], [pin])
    assert not working_holds(Worked("pinned f6", "pinned", ("f6",)), [START], [drawn])


# ---- sentences that need backing


def lacking(text, working="", board=KNIGHT_UP, facts=()):
    return unbacked(text, read_working(working), [board], list(facts))


def test_a_sentence_about_an_attack_needs_a_mark_about_a_piece_it_names():
    text = "Your knight attacks the pawn on d5."
    assert lacking(text) == [text]
    assert lacking(text, "[%ace attacks c3d5]") == []
    assert lacking(text, "[%ace hangs d5]") == [text]
    assert lacking(text, "[%ace attacks c3c5]") == [text]  # the mark is not true


def test_a_piece_can_be_named_by_its_kind_alone():
    assert lacking("The knight attacks a pawn.", "[%ace attacks c3d5]") == []
    assert lacking("The rook attacks it.", "[%ace attacks c3d5]") == ["The rook attacks it."]


@pytest.mark.parametrize(
    ("text", "working"),
    [
        ("The pawn on d5 is hanging.", "[%ace hangs d5]"),
        ("The pawn on d5 is undefended.", "[%ace hangs d5]"),
        ("The king defends the knight on e2.", "[%ace defends e1e2]"),
        ("The knight on e2 is pinned.", "[%ace pinned e2]"),
        ("There is a pin on the knight.", "[%ace pinned e2]"),
    ],
)
def test_each_kind_of_sentence_is_backed_by_its_kind_of_mark(text, working):
    board = PINNED if "e2" in working else KNIGHT_UP
    assert lacking(text, board=board) == [text]
    assert lacking(text, working, board=board) == []


def test_a_fact_that_says_the_same_backs_a_sentence():
    told = fact("White's knight on c3 attacks Black's pawn on d5.", arrows=[(chess.C3, chess.D5)])
    assert lacking("The knight on c3 attacks d5.", facts=[told]) == []
    assert lacking("The knight attacks a pawn.", facts=[told]) == []
    assert lacking("The knight on c3 is pinned.", facts=[told]) == ["The knight on c3 is pinned."]


@pytest.mark.parametrize(
    "text",
    [
        "White has a strong attack on the kingside.",
        "Look for attacking chances with your knight.",
        "Nothing is hanging, and the knight is not attacked.",
        "If the knight moves, it attacks the pawn.",
        "After Nb5 the knight attacks c7.",
        "Always defend before you attack.",
        "Keep your pieces protected.",
    ],
)
def test_talk_that_is_general_supposed_or_denied_needs_no_backing(text):
    assert lacking(text) == []


def test_a_long_sentence_is_cut_short_in_its_reason():
    text = "The knight on c3 attacks the pawn on d5 " + "and more " * 12 + "besides."
    (shown,) = lacking(text)
    assert len(shown) == 80
    assert shown.endswith("…")

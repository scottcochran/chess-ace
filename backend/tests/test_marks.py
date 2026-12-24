import chess
import pytest
from fastapi.testclient import TestClient
from test_analysis import settings
from test_chat import START, FakeEngine, Talker, call, chat

from ace.api.app import create_app
from ace.cache import Cache
from ace.facts.marks import Mark, board_facts, is_possible, read_drawing

RUY = chess.Board("r1bqkbnr/pppp1ppp/2n5/1B2p3/4P3/5N2/PPPP1PPP/RNBQK2R b KQkq - 3 3")
PINNED = chess.Board("4r1k1/8/8/8/8/8/4N3/4K3 w - - 0 1")
PROMOTES = chess.Board("6k1/P7/8/8/8/8/8/K7 w - - 0 1")


def mark(text: str, source: str = "player") -> Mark:
    return Mark(orig=text[:2], dest=text[2:] or None, source=source)


@pytest.mark.parametrize(
    ("board", "drawn", "meaning"),
    [
        (RUY, "e5", "marked the square e5. Black's pawn on e5 is there."),
        (RUY, "d4", "marked the square d4. It is empty."),
        (
            RUY,
            "b5c6",
            "White's bishop on b5 attacks Black's knight on c6. "
            "White could play Bxc6 if it were to move.",
        ),
        (RUY, "c6e5", "Black's knight on c6 defends Black's pawn on e5."),
        (RUY, "g8f6", "Black can play Nf6 now."),
        (RUY, "e1g1", "White could play O-O if it were to move."),
        (RUY, "f5f7", "There is no piece on f5."),
        (RUY, "d8d2", "Black's queen on d8 cannot go to d2."),
        (PINNED, "e2c3", "It is pinned to its king, so it cannot go there."),
        (PROMOTES, "a7a8", "White can play a8=Q+ now."),
    ],
)
def test_marks_are_put_into_words(board, drawn, meaning):
    [found] = board_facts(board, [mark(drawn)])
    assert found.id == "board.1" and found.text.startswith("The player ")
    assert found.text.endswith(meaning)


def test_marks_name_who_made_them():
    found = board_facts(RUY, [mark("e5", "facts"), mark("b5c6", "tutor")])
    assert found[0].text.startswith("The app's facts mark the square e5.")
    assert found[1].text.startswith("You drew an arrow from b5 to c6.")


@pytest.mark.parametrize(
    ("arrow", "possible"),
    [
        ("b5c6", True),
        ("c6e5", True),
        ("e1g1", True),
        ("g8f6", True),
        ("f5f7", False),
        ("a1a8", False),
    ],
)
def test_possible_arrows(arrow, possible):
    assert is_possible(RUY, arrow[:2], arrow[2:]) == possible


@pytest.mark.parametrize(
    ("reply", "text", "marks"),
    [
        ("Look. [%csl Gf7][%cal Gh5f7,Gc4f7]", "Look.", ["f7", "h5-f7", "c4-f7"]),
        ("Look.\n\n[%csl e5][%cal Gf3e5][%cal Gf3e5]", "Look.", ["e5", "f3-e5"]),
        ("Look. [%cal Gf3e5, Rh5-f7]", "Look.", ["f3-e5", "h5-f7"]),
        ("First. [%csl Ge5]\nSecond.", "First.\nSecond.", ["e5"]),
        ("Look. [%cal Gf3e5", "Look.", ["f3-e5"]),
        ("Look. [%eval 0.3]", "Look.", []),
        ("Look. [%csl ]", "Look.", []),
        ("No marks, not even [e5].", "No marks, not even [e5].", []),
    ],
)
def test_drawing_is_taken_out_of_the_text(reply, text, marks):
    found, drawn = read_drawing(reply)
    assert (found, [m.text for m in drawn]) == (text, marks)
    assert all(m.valid for m in drawn)


@pytest.mark.parametrize("bad", ["Gz9", "Gf3e9", "<script>alert(1)", "Ge5e5"])
def test_odd_marks_are_not_valid(bad):
    _, [found] = read_drawing(f"Look. [%cal {bad}]")
    assert not found.valid and len(found.text) <= 10


def test_the_tutor_is_told_what_is_marked(guard):
    model = Talker("Your bishop attacks the knight.")
    marks = [mark("b5c6"), mark("e5", "facts")]
    assert chat(model, guard, "What does my arrow show?", RUY, marks=marks).reply
    system = model.heard[0][0][0].text
    assert "board.1: The player drew an arrow from b5 to c6." in system
    assert "board.2: The app's facts mark the square e5." in system


def test_the_tutor_draws(guard):
    result = chat(Talker("The knight attacks e5. [%csl Ge5][%cal Gf3e5]"), guard, board=RUY)
    assert result.reply == "The knight attacks e5."
    assert result.marks == [mark("e5", "tutor"), mark("f3e5", "tutor")]
    assert result.marks_denied is None


def test_an_impossible_drawing_is_left_out_but_the_text_shows(guard):
    result = chat(Talker("Look at f7. [%cal Gf5f7,Gf3e5]"), guard, board=RUY)
    assert (result.reply, result.marks) == ("Look at f7.", [])
    assert result.marks_denied == ["It draws an arrow that is not possible here: f5-f7."]


def test_the_tutor_may_repeat_an_arrow_that_is_on_the_board(guard):
    reply = "That arrow starts on an empty square. [%cal Gf5f7]"
    assert chat(Talker(reply), guard, board=RUY, marks=[mark("f5f7")]).marks


def test_arrows_after_a_line_need_the_lookup(guard):
    reply = "The bishop can come out. [%cal Gf1c4]"
    assert chat(Talker(reply), guard).marks_denied
    assert chat(Talker(call(["e4"]), reply), guard).marks


def test_a_blocked_reply_draws_nothing(guard):
    result = chat(Talker("Play Qh8. [%csl Ge5]", "Play Qh8."), guard, board=START)
    assert result.denied and result.marks == [] and result.reply is None


def test_marks_over_http(guard):
    model = Talker("Yes. [%csl Ge5]")
    app = create_app(
        engine=FakeEngine(),
        settings=settings(),
        cache=Cache(None),
        guard=guard,
        model_for=lambda _: model,
    )
    good = {"orig": "b5", "dest": "c6", "source": "player"}
    body = {"fen": RUY.fen(), "question": "This?"}
    with TestClient(app, base_url="http://127.0.0.1:8000") as api:
        for bad in ([good | {"orig": "z9"}], [good | {"source": "x"}], [good] * 21):
            assert api.post("/api/v1/chat", json=body | {"marks": bad}).status_code == 422
        found = api.post("/api/v1/chat", json=body | {"marks": [good]}).json()
    assert found["marks"] == [{"orig": "e5", "dest": None, "source": "tutor"}]

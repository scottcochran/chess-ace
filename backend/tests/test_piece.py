"""The selected piece's facts (ADR 22)."""

import chess
import pytest

from ace.engine import Line, Score
from ace.facts.models import EngineView
from ace.facts.service import build

SCHOLAR = "r1bqkbnr/pppp1ppp/2n5/4p2Q/2B1P3/8/PPPP1PPP/RNB1K1NR w KQkq - 0 4"
BACK_RANK = "6k1/5ppp/8/1N6/8/8/5PPP/r3R1K1 w - - 0 30"
PINNED = "r1bqk2r/pppp1ppp/2n2n2/1B2p3/1b2P3/2NP1N2/PPP2PPP/R1BQK2R b KQkq - 0 5"
PASSED = "4k3/8/8/3pP3/3N4/8/8/4K3 b - - 0 1"
OUTPOST = "4k3/8/8/3N4/4P3/8/8/4K3 w - - 0 1"
BAD_BISHOP = "4k3/8/8/3P4/4P3/5P2/6B1/4K3 w - - 0 1"
BLOCKADE = "4k3/8/8/8/3p4/3N4/8/4K3 w - - 0 1"


def piece(fen: str, square: str, engine: EngineView | None = None):
    board = chess.Board(fen)
    assert board.is_valid(), "the test position is not legal"
    return build(board, engine, selected=square).get("piece", [])


def text(fen: str, square: str, engine: EngineView | None = None) -> str:
    return "\n".join(f"{item.kind}: {item.text}" for item in piece(fen, square, engine))


@pytest.mark.parametrize(
    ("fen", "square", "expected"),
    [
        (SCHOLAR, "h5", "material: White's queen on h5 is worth 9 points by the usual count."),
        (SCHOLAR, "h5", "material: It could go to 13 squares now."),
        (SCHOLAR, "h5", "tactical: It attacks Black's pawn on e5, pawn on f7 and pawn on h7."),
        (SCHOLAR, "h5", "tactical: Nothing attacks it, and nothing defends it."),
        (SCHOLAR, "h5", "tactical: White's queen on h5 pins the pawn on f7 to Black's king."),
        (SCHOLAR, "h5", "tactical: It can give check: Qxf7# and Qxe5+."),
        (SCHOLAR, "f7", "tactical: It is attacked 2× (from c4 and h5) and undefended."),
        (SCHOLAR, "f7", "tactical: Taking it with Qxf7# wins 1 point for White."),
        (SCHOLAR, "f7", "positional: It shields Black's king on e8."),
        (SCHOLAR, "g1", "positional: It stands on its starting square."),
        (SCHOLAR, "e1", "positional: It may still castle kingside and queenside."),
        (PINNED, "c3", "material: It has no legal move if White were to move."),
        (PINNED, "c3", "tactical: Black's bishop on b4 pins the knight on c3 to White's king."),
        (PINNED, "c3", "tactical: Taking it wins nothing: Bxc3+ is an even trade."),
        (BACK_RANK, "e1", "tactical: It attacks Black's rook on a1."),
        (BACK_RANK, "e1", "Taking it with Rxe1# wins 5 points for Black if Black could move now."),
        (BACK_RANK, "e1", "tactical: Black threatens Rxe1#, which is checkmate."),
        (BACK_RANK, "e1", "tactical: It can capture: Rxa1 (wins 5 points)."),
        (BACK_RANK, "e1", "positional: It stands on the open e-file."),
        (BACK_RANK, "g1", "material: White's king on g1 cannot be traded"),
        (BACK_RANK, "g1", "tactical: It is the only defender of the pawn on f2."),
        (BACK_RANK, "g1", "positional: White's king on g1: 3 pawns shielding it"),
        (PASSED, "e5", "positional: It is a passed pawn, 3 squares from promotion."),
        (PASSED, "e5", "positional: It is isolated."),
        (PASSED, "e5", "material: It could go to 1 square if White were to move."),
        (OUTPOST, "d5", "positional: It stands on an outpost: a pawn defends it (from e4)"),
        (BAD_BISHOP, "g2", "It moves on light squares, and 3 of White's 3 pawns stand on light"),
        (BLOCKADE, "d3", "positional: It blocks Black's passed pawn on d4."),
    ],
)
def test_roles(fen, square, expected):
    assert expected in text(fen, square)


def test_an_empty_square_has_no_panel():
    assert "piece" not in build(chess.Board(PASSED), selected="a1")
    assert "piece" not in build(chess.Board(PASSED))


def test_ids_and_kinds():
    found = piece(SCHOLAR, "h5")
    assert [item.id for item in found] == [f"piece.{n}" for n in range(1, len(found) + 1)]
    kinds = [item.kind for item in found]
    assert kinds == sorted(kinds, key=["material", "tactical", "positional", "engine"].index)
    assert len({item.text for item in found}) == len(found)


def test_other_panels_have_no_kind():
    panels = build(chess.Board(SCHOLAR), selected="h5")
    assert all(
        item.kind is None for name, items in panels.items() if name != "piece" for item in items
    )


def test_engine_facts_only_with_an_engine():
    assert "engine:" not in text(SCHOLAR, "h5")
    view = EngineView(
        lines=[Line(moves=["h5f7"], score=Score(mate=1))],
        threat=Line(moves=["g8f6", "h5f7"], score=Score(cp=-30)),
    )
    assert "engine: Stockfish's first choice moves it: 4. Qxf7#" in text(SCHOLAR, "h5", view)
    assert "engine: Stockfish's first choice takes it: 4. Qxf7#" in text(SCHOLAR, "f7", view)
    assert "engine: If Black could move now, Stockfish would move it: 4... Nf6" in text(
        SCHOLAR, "g8", view
    )
    assert "engine:" not in text(SCHOLAR, "a1", view)


@pytest.mark.parametrize("fen", [SCHOLAR, BACK_RANK, PINNED, PASSED, OUTPOST, BAD_BISHOP, BLOCKADE])
def test_every_piece_can_be_described(fen):
    board = chess.Board(fen)
    for square in chess.SquareSet(board.occupied):
        found = piece(fen, chess.square_name(square))
        assert found and found[0].kind == "material"
        for item in found:
            assert all(chess.parse_square(s) in chess.SQUARES for s in item.squares)


# The piece agent: asked only when its group is, and chat sees the same facts


def test_the_piece_agent_runs_only_when_asked(guard):
    from ace.cache import Cache
    from ace.facts.models import Wanted
    from tests.test_analysis import FakeModel, analyze

    wanted = Wanted(piece="g1")
    model = FakeModel()
    results = analyze(model, Cache(None), guard, wanted=wanted)
    assert sorted(name for name, _, _ in model.asked) == ["cca", "mpt", "tps"]
    assert "piece" not in results

    results = analyze(model, Cache(None), guard, groups=["pce"], wanted=wanted)
    assert [name for name, _, _ in model.asked[3:]] == ["pce"]
    assert results["piece"].section
    user = model.asked[-1][2]
    assert "piece.1: White's knight on g1" in user and "material.1" not in user

    assert analyze(model, Cache(None), guard, groups=["pce"]) == {}
    assert len(model.asked) == 4


def test_chat_is_given_the_selected_piece(guard):
    import asyncio

    from ace.cache import Cache
    from ace.facts.models import Wanted
    from ace.graph.analysis import Analysis
    from ace.graph.chat import Chat
    from tests.test_analysis import settings
    from tests.test_chat import START, FakeEngine, Talker

    model = Talker("It guards the kingside.")

    async def work():
        engine = FakeEngine()
        analysis = Analysis(engine, Cache(None), guard, lambda _: model)
        talk = Chat(engine, guard, analysis, lambda _: model)
        return await talk.ask(
            START,
            [],
            "What is this piece doing?",
            [],
            settings().connection(),
            [],
            Wanted(piece="g1"),
        )

    reply = asyncio.run(work())
    assert reply.reply == "It guards the kingside." and not reply.denied
    sent = "\n".join(message.text for message in model.heard[0][0])
    assert 'Facts for "piece":\npiece.1: White\'s knight on g1' in sent

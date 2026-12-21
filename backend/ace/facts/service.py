from collections.abc import Awaitable, Callable, Sequence
from functools import partial

import chess

from ace.engine import MISSING, Engine, EngineUnavailable
from ace.facts import assess, calculate, evaluate, reference
from ace.facts.models import NO_EXTRAS, Context, EngineView, Fact, FactSheet, Wanted
from ace.facts.piece import piece_facts
from ace.facts.tools import if_passed
from ace.reference.tablebase import Tablebase, TableView

BUILDERS: dict[str, Callable[[Context], list[Fact]]] = {
    "material": assess.material,
    "position": assess.position,
    "time": assess.time,
    "checks": calculate.checks,
    "captures": calculate.captures,
    "attacks": calculate.attacks,
    "tactics": evaluate.tactics,
    "plans": evaluate.plans,
    "strategies": evaluate.strategies,
}
# Optional panels, built only when they are on show.
REFERENCE: dict[str, Callable[[Context], list[Fact]]] = {
    "opening": reference.opening,
    "tabiya": reference.tabiya,
    "endgame": reference.endgame,
}
PIECE = "piece"
LINES = 3
# How far back the score is compared.
TREND_PLIES = 6


def build(
    board: chess.Board,
    engine: EngineView | None = None,
    cards: Sequence[str] = (),
    history: Sequence[chess.Board] = (),
    table: TableView | None = None,
    selected: str | None = None,
) -> dict[str, list[Fact]]:
    """Every panel's facts, each with an ID such as ``captures.3``.

    ``cards`` names the reference panels to add. ``selected`` is the square of
    a piece to describe in a panel of its own, if a piece stands there.
    """
    context = Context(board.copy(stack=False), engine, list(history), table)
    builders = BUILDERS | {name: REFERENCE[name] for name in REFERENCE if name in cards}
    if selected and board.piece_at(chess.parse_square(selected)):
        builders[PIECE] = partial(piece_facts, square=chess.parse_square(selected))
    panels = {}
    for name, builder in builders.items():
        panels[name] = [
            item.model_copy(update={"id": f"{name}.{number}"})
            for number, item in enumerate(builder(context), start=1)
        ]
    return panels


async def fact_sheet(
    board: chess.Board,
    history: list[chess.Board],
    engine: Engine | None,
    abandoned: Callable[[], Awaitable[bool]],
    wanted: Wanted = NO_EXTRAS,
    tablebase: Tablebase | None = None,
) -> FactSheet:
    """All facts. Without an engine, only those found by rule, marked as pending.

    ``history`` holds earlier positions of the game, oldest first.
    ``abandoned`` says whether the user has already moved on.
    """
    cards = [name for name in REFERENCE if name in wanted.cards]

    def sheet(view: EngineView | None, table: TableView | None, **details: str) -> FactSheet:
        return FactSheet(
            panels=build(board, view, cards, history, table, wanted.piece),
            ask_tablebase=bool(table and table.ask),
            **details,  # type: ignore[arg-type]
        )

    table = None
    looks_up = "endgame" in cards and tablebase is not None and tablebase.covers(board)
    if looks_up and tablebase.needs_permission(board, wanted.online):
        # Known without asking anyone, so the user is asked at once.
        table = TableView(ask=True)
    if engine is None:
        return sheet(None, table, engine="pending")
    if looks_up and table is None:
        table = await tablebase.look_up(board, wanted.online)
    if not engine.available:
        return sheet(None, table, engine="unavailable", engine_message=MISSING)
    try:
        view = await _ask(board, history[-TREND_PLIES:], engine, abandoned)
    except EngineUnavailable as error:
        return sheet(None, table, engine="unavailable", engine_message=str(error))
    return sheet(view, table, engine="ready")


async def _ask(
    board: chess.Board,
    history: list[chess.Board],
    engine: Engine,
    abandoned: Callable[[], Awaitable[bool]],
) -> EngineView:
    view = EngineView(lines=await engine.lines(board, LINES))
    if not view.lines or await abandoned():
        return view
    checks = calculate.checking_moves(board)
    view.checks = await engine.lines(board, len(checks), checks)
    passed = if_passed(board)
    if passed and not await abandoned():
        threat = await engine.lines(passed, 1)
        view.threat = threat[0] if threat else None
    if len(history) >= 2 and not await abandoned():
        earlier = await engine.lines(history[0], LINES)
        if earlier:
            view.earlier = (len(history), earlier[0].score)
    return view

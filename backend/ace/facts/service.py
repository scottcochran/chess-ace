from collections.abc import Awaitable, Callable

import chess

from ace.engine import MISSING, Engine, EngineUnavailable
from ace.facts import assess, calculate, evaluate
from ace.facts.models import Context, EngineView, Fact, FactSheet
from ace.facts.tools import if_passed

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
LINES = 3


def build(board: chess.Board, engine: EngineView | None = None) -> dict[str, list[Fact]]:
    """Every panel's facts, each with an ID such as ``captures.3``."""
    context = Context(board.copy(stack=False), engine)
    panels = {}
    for name, builder in BUILDERS.items():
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
) -> FactSheet:
    """All facts. Without an engine, only those found by rule, marked as pending.

    ``history`` holds earlier positions of the game, oldest first.
    ``abandoned`` says whether the user has already moved on.
    """
    if engine is None:
        return FactSheet(panels=build(board), engine="pending")
    if not engine.available:
        return FactSheet(panels=build(board), engine="unavailable", engine_message=MISSING)
    try:
        view = await _ask(board, history, engine, abandoned)
    except EngineUnavailable as error:
        return FactSheet(panels=build(board), engine="unavailable", engine_message=str(error))
    return FactSheet(panels=build(board, view), engine="ready")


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

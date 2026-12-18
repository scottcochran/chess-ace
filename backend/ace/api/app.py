import logging
import os
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, FastAPI, Header, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, SecretStr

from ace import logs
from ace.api.logged import Logged
from ace.api.security import LocalOnly
from ace.cache import Cache
from ace.engine import BotEngine, Engine
from ace.errors import AceError
from ace.facts.marks import MAX_SHOWN, Mark
from ace.facts.models import FactSheet, Wanted
from ace.facts.service import fact_sheet
from ace.games.lichess import LichessClient
from ace.games.models import Game, LoadedGames, PlayedMove, Position
from ace.games.pgn import dump_pgn, load_pgn, new_game
from ace.games.position import describe, parse_fen, play
from ace.graph.analysis import RESULTS, Analysis
from ace.graph.bot import Bot, BotMove, Kind
from ace.graph.chat import Chat, ChatReply, Turn
from ace.policy.guard import Guard
from ace.providers.client import ChatModel, Model
from ace.providers.settings import Connection, Settings, SettingsView
from ace.reference.tablebase import Tablebase

log = logging.getLogger(__name__)

FRONTEND = Path(__file__).resolve().parents[3] / "frontend" / "dist"
DATA = Path(__file__).resolve().parents[2] / "data"


class FenRequest(BaseModel):
    fen: str


class PlayRequest(BaseModel):
    fen: str
    uci: str


class PgnRequest(BaseModel):
    pgn: str
    index: int | None = None


class LichessRequest(BaseModel):
    url: str


MAX_HISTORY = 400
Card = Literal["opening", "tabiya", "endgame"]


class PositionRequest(BaseModel):
    fen: str
    history: list[str] = Field(default_factory=list, max_length=MAX_HISTORY)
    """Earlier positions of the game, oldest first."""
    cards: list[Card] = Field(default_factory=list, max_length=4)
    """The optional reference panels on show."""
    online: bool = False
    """Whether the user allows sending endgame positions to Lichess's tablebase."""

    def wanted(self) -> Wanted:
        return Wanted(tuple(dict.fromkeys(self.cards)), self.online)


class FactsRequest(PositionRequest):
    engine: bool = True
    """False returns at once with only the facts found by rule."""


class AnalysisRequest(PositionRequest):
    groups: list[Literal["mpt", "cca", "tps", "ref"]] = Field(default_factory=list, max_length=4)
    """Which groups to run. Empty means the three ACE groups."""
    refresh: bool = False
    """Ask the model again instead of using saved commentary."""


class ChatTurn(BaseModel):
    """An earlier question and its reply, about the position in ``fen``."""

    fen: str
    question: str = Field(max_length=1000)
    reply: str = Field(max_length=4000)


class ChatRequest(PositionRequest):
    question: str = Field(min_length=1, max_length=1000)
    turns: list[ChatTurn] = Field(default_factory=list, max_length=6)
    marks: list[Mark] = Field(default_factory=list, max_length=MAX_SHOWN)
    """Squares and arrows on the board now."""


class BotRequest(BaseModel):
    """One move for a bot opponent, in the position ``fen`` (ADR 19)."""

    fen: str
    history: list[str] = Field(default_factory=list, max_length=MAX_HISTORY)
    opponent: Kind
    level: int = Field(default=0, ge=0, le=20)
    """The search bot's depth, or Stockfish's level. The policy says which are allowed."""


class ChoiceRequest(BaseModel):
    provider: str
    model: str = ""
    url: str = ""
    """Only for the custom address."""
    key: SecretStr | None = None
    """Leave out to keep the current key."""


class ProviderRequest(BaseModel):
    provider: str


class PgnResponse(BaseModel):
    pgn: str


router = APIRouter(prefix="/api/v1")


@router.get("/health")
def health(request: Request) -> dict[str, str | bool | None]:
    state = request.app.state
    return {
        "status": "ok",
        "stockfish": state.engine.available,
        "bot_stockfish": state.bot.stockfish,
        "policies": state.guard.revision,
    }


@router.post("/positions")
def position(body: FenRequest) -> Position:
    return describe(parse_fen(body.fen))


@router.post("/positions/play")
def play_move(body: PlayRequest) -> PlayedMove:
    return play(parse_fen(body.fen), body.uci)


@router.post("/facts")
async def facts(body: FactsRequest, request: Request) -> FactSheet:
    board = parse_fen(body.fen)
    history = [parse_fen(fen) for fen in body.history]
    engine = request.app.state.engine if body.engine else None
    return await fact_sheet(
        board, history, engine, request.is_disconnected, body.wanted(), request.app.state.tablebase
    )


@router.post("/analysis")
async def analysis(body: AnalysisRequest, request: Request) -> StreamingResponse:
    """Streams each group's commentary as it arrives."""
    board = parse_fen(body.fen)
    history = [parse_fen(fen) for fen in body.history]
    connection = request.app.state.settings.connection()
    log.debug(
        "analysis asked: %s, %d earlier positions, groups %s, refresh %s",
        board.fen(),
        len(history),
        ", ".join(body.groups) or "the default",
        body.refresh,
    )
    events = request.app.state.analysis.run(
        board, history, connection, list(dict.fromkeys(body.groups)), body.refresh, body.wanted()
    )

    async def stream() -> AsyncIterator[str]:
        try:
            async for results in events:
                yield f"data: {RESULTS.dump_json(results).decode()}\n\n"
        except Exception:
            log.exception("Analysis failed")
            yield 'event: failed\ndata: "The analysis stopped because of a problem."\n\n'
        else:
            yield "event: done\ndata: {}\n\n"

    return StreamingResponse(
        stream(), media_type="text/event-stream", headers={"Cache-Control": "no-store"}
    )


@router.post("/chat")
async def chat(body: ChatRequest, request: Request) -> ChatReply:
    """Answers whole, because a reply is checked before it is shown."""
    board = parse_fen(body.fen)
    history = [parse_fen(fen) for fen in body.history]
    turns = [Turn(parse_fen(turn.fen).fen(), turn.question, turn.reply) for turn in body.turns]
    connection = request.app.state.settings.connection()
    log.debug(
        "chat asked: %s, question of %d characters, %d earlier turns, %d marks",
        board.fen(),
        len(body.question),
        len(turns),
        len(body.marks or []),
    )
    return await request.app.state.chat.ask(
        board, history, body.question, turns, connection, body.marks, body.wanted()
    )


@router.post("/bot/move")
async def bot_move(body: BotRequest, request: Request) -> BotMove:
    """A bot's move, after the bot's policy has judged it. No game is held here."""
    board = parse_fen(body.fen)
    history = [parse_fen(fen) for fen in body.history]
    settings = request.app.state.settings
    connection = None
    if body.opponent == "model":
        # A missing key is told to the user as the model's own problem, not as an error.
        connection = settings.connection() if settings.view().ready else None
    log.debug("bot move asked: %s, opponent %s, level %d", board.fen(), body.opponent, body.level)
    return await request.app.state.bot.move(board, history, body.opponent, body.level, connection)


@router.get("/logs")
async def log_stream(last_event_id: str | None = Header(default=None)) -> StreamingResponse:
    """The backend's log, for the page to print in the browser's console (ADR 18).

    A reader that reconnects names the last line it saw, and is sent only later ones.
    """
    after = int(last_event_id) if last_event_id and last_event_id.isdigit() else 0
    events = logs.follow(logs.stream(), after)
    try:
        first = await anext(events)
    except logs.TooManyReaders:
        log.warning("A log reader was refused: %d are already reading", logs.MAX_READERS)
        raise AceError(
            "Too many pages are reading the log. Close one and try again.", 429
        ) from None
    log.debug("A log reader joined: %d reading", logs.stream().readers)

    async def stream() -> AsyncIterator[str]:
        try:
            yield first
            async for event in events:
                yield event
        finally:
            await events.aclose()
            log.debug("A log reader left: %d reading", logs.stream().readers)

    return StreamingResponse(
        stream(), media_type="text/event-stream", headers={"Cache-Control": "no-store"}
    )


@router.get("/settings")
def settings(request: Request) -> SettingsView:
    return request.app.state.settings.view()


@router.post("/settings")
def choose_model(body: ChoiceRequest, request: Request) -> SettingsView:
    request.app.state.settings.choose(body.provider, body.model, body.url, body.key)
    return request.app.state.settings.view()


@router.post("/settings/remove-key")
def remove_key(body: ProviderRequest, request: Request) -> SettingsView:
    request.app.state.settings.remove_key(body.provider)
    return request.app.state.settings.view()


@router.post("/settings/clear-saved", status_code=204)
def clear_saved(request: Request) -> None:
    """Forget saved commentary and engine results."""
    request.app.state.cache.clear()
    log.info("Saved commentary and engine results were cleared")


@router.post("/games/fen")
def game_from_fen(body: FenRequest) -> Game:
    return new_game(body.fen)


@router.post("/games/pgn")
def games_from_pgn(body: PgnRequest) -> LoadedGames:
    return load_pgn(body.pgn, body.index)


@router.post("/games/lichess")
async def game_from_lichess(body: LichessRequest, request: Request) -> LoadedGames:
    return await request.app.state.lichess.load(body.url)


@router.post("/games/export")
def export_game(game: Game) -> PgnResponse:
    return PgnResponse(pgn=dump_pgn(game))


async def _show_error(_: Request, error: AceError) -> JSONResponse:
    log.debug("Refused with %d: %s", error.status, error.message)
    return JSONResponse({"detail": error.message}, error.status)


async def _refuse_request(_: Request, error: RequestValidationError) -> JSONResponse:
    # The default reply repeats the input, which could hold an API key. So would the log:
    # only the places of the problems are shown, never the values.
    places = sorted({".".join(str(part) for part in problem["loc"]) for problem in error.errors()})
    log.debug("Refused with 422: not in the expected form at %s", ", ".join(places))
    return JSONResponse({"detail": "The request was not in the expected form."}, 422)


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncIterator[None]:
    yield
    await app.state.engine.close()
    await app.state.bot_engine.close()
    app.state.tablebase.close()


def create_app(
    lichess: LichessClient | None = None,
    engine: Engine | None = None,
    settings: Settings | None = None,
    cache: Cache | None = None,
    guard: Guard | None = None,
    model_for: Callable[[Connection], Model] = ChatModel,
    tablebase: Tablebase | None = None,
    bot_engine: BotEngine | None = None,
) -> FastAPI:
    cache = cache or Cache(Path(os.environ.get("ACE_DATA_DIR", DATA)) / "cache.sqlite")
    app = FastAPI(title="ACE chess tutor", lifespan=_lifespan)
    app.state.lichess = lichess or LichessClient()
    app.state.engine = engine or Engine(cache)
    app.state.cache = cache
    app.state.settings = settings or Settings()
    app.state.guard = guard or Guard()
    tables = app.state.tablebase = tablebase or Tablebase(cache)
    app.state.analysis = Analysis(app.state.engine, cache, app.state.guard, model_for, tables)
    app.state.chat = Chat(app.state.engine, app.state.guard, app.state.analysis, model_for, tables)
    app.state.bot_engine = bot_engine or BotEngine()
    app.state.bot = Bot(app.state.bot_engine, app.state.guard, model_for)
    logs.stream()
    app.add_exception_handler(AceError, _show_error)
    app.add_exception_handler(RequestValidationError, _refuse_request)
    app.add_middleware(LocalOnly)
    # Added last, so it is outermost and also logs what LocalOnly refuses.
    app.add_middleware(Logged)
    app.include_router(router)
    if FRONTEND.is_dir():
        app.mount("/", StaticFiles(directory=FRONTEND, html=True))
    else:
        log.warning("The page is not built, so only the API is served. Run: npm run build")
    view = app.state.settings.view()
    log.info(
        "Backend ready: provider %s, model %s, %s; Stockfish %s; policies %s",
        view.provider,
        view.model or "not chosen",
        "ready for AI analysis" if view.ready else "not ready for AI analysis (see Settings)",
        "found" if app.state.engine.available else "not found",
        f"revision {app.state.guard.revision}" if app.state.guard.revision else "not built",
    )
    return app

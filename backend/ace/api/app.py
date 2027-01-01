import logging
import os
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, FastAPI, Header, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, RedirectResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, SecretStr
from starlette.background import BackgroundTask

from ace import logs
from ace.api.logged import HEALTH, Logged
from ace.api.security import LocalOnly
from ace.cache import Cache
from ace.engine import BotEngine, BotPool, Engine, EnginePool, pool_size, spare_processors
from ace.errors import AceError
from ace.facts.aids import Aids, aids
from ace.facts.evaluation import Evaluation, evaluation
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
from ace.hosted import config
from ace.hosted.config import HOSTED, LOCAL, Hosting, Mode
from ace.hosted.gate import SignedIn
from ace.hosted.limits import Limits, TooMany
from ace.hosted.signin import (
    SESSION_COOKIE,
    SESSION_SECONDS,
    SIGNIN_COOKIE,
    SIGNIN_SECONDS,
    Provider,
    Sessions,
    SignInFailed,
    User,
    cookie,
    read_cookie,
)
from ace.policy.guard import Guard
from ace.providers.client import ChatModel, Model
from ace.providers.settings import (
    HOSTED_PROVIDERS,
    Connection,
    Settings,
    SettingsView,
    provider_keys,
)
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
    piece: str | None = Field(default=None, pattern=r"^[a-h][1-8]$")
    """The square of the piece the user selected, to describe it (ADR 22)."""

    def wanted(self) -> Wanted:
        return Wanted(tuple(dict.fromkeys(self.cards)), self.online, self.piece)


class FactsRequest(PositionRequest):
    engine: bool = True
    """False returns at once with only the facts found by rule."""


class AnalysisRequest(PositionRequest):
    groups: list[Literal["mpt", "cca", "tps", "ref", "pce"]] = Field(
        default_factory=list, max_length=5
    )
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


class SessionView(BaseModel):
    """What the page needs to know before anything else: the mode, and who is signed in."""

    mode: Mode
    signed_in: bool
    email: str = ""
    source: str
    """Where this copy's source is, at the commit it was built from when that is known."""


class SignedOut(BaseModel):
    next: str
    """Where the page should go now."""


NOT_HOSTED = "This is not offered on a hosted copy."

router = APIRouter(prefix="/api/v1")
# Sign-in, for a hosted copy only (ADR 21). Outside /api, so that it can be reached signed out.
auth = APIRouter(prefix="/auth")


def _user(request: Request) -> User | None:
    return getattr(request.state, "user", None)


def _settings(request: Request) -> Settings:
    """The settings to use: the one set of the local app, or the signed-in user's own."""
    state = request.app.state
    if state.mode == LOCAL:
        return state.settings
    user = _user(request)
    if user is None:
        raise AceError("Sign in to use ACE.", 401)
    if user.id not in state.users:
        # No key from the environment: on a hosted copy each user brings their own.
        state.users[user.id] = Settings({}, HOSTED_PROVIDERS)
    return state.users[user.id]


def _take(request: Request, kind: str) -> Callable[[], None]:
    """Start the user's one piece of work of this kind. Returns what ends it. Local: no limit."""
    user, limits = _user(request), request.app.state.limits
    if user is None or limits is None:
        return lambda: None
    token = limits.take(user.id, kind)
    return lambda: limits.give_back(user.id, kind, token)


def _local_only(request: Request) -> None:
    if request.app.state.mode != LOCAL:
        raise AceError(NOT_HOSTED, 403)


@router.get("/session")
def session(request: Request) -> SessionView:
    user = _user(request)
    mode = request.app.state.mode
    return SessionView(
        mode=mode,
        signed_in=mode == LOCAL or user is not None,
        email=user.email if user else "",
        source=config.source(),
    )


@auth.get("/login")
async def sign_in(request: Request) -> RedirectResponse:
    """Send the browser to the provider."""
    state = request.app.state
    try:
        url, key, pending = await state.provider.start()
    except SignInFailed as error:
        log.error("Sign-in cannot start: %s", error)
        return RedirectResponse("/?signin=unavailable", 303)
    if not state.sessions.expect(key, pending):
        log.warning("Sign-in refused: too many are under way")
        return RedirectResponse("/?signin=busy", 303)
    response = RedirectResponse(url, 303)
    # The same browser must come back: the state alone could be handed to someone else.
    response.headers.append("Set-Cookie", cookie(SIGNIN_COOKIE, key, SIGNIN_SECONDS))
    response.headers["Cache-Control"] = "no-store"
    return response


@auth.get("/callback")
async def signed_in(request: Request, code: str = "", state: str = "") -> RedirectResponse:
    """The browser is back from the provider with a code."""
    app = request.app.state
    began = read_cookie(request.headers.get("cookie"), SIGNIN_COOKIE)
    pending = app.sessions.expected(state) if state and began == state else None
    failed = RedirectResponse("/?signin=failed", 303)
    failed.headers.append("Set-Cookie", cookie(SIGNIN_COOKIE, "", 0))
    if pending is None or not code or len(code) > 2000:
        log.warning("Sign-in failed: the reply matches no sign-in this browser began")
        return failed
    try:
        user = await app.provider.finish(code, pending)
    except SignInFailed as error:
        log.warning("Sign-in failed: %s", error)
        return failed
    token = app.sessions.open(user)
    logs.user(user.tag)
    log.info("Signed in")
    response = RedirectResponse("/", 303)
    response.headers.append("Set-Cookie", cookie(SESSION_COOKIE, token, SESSION_SECONDS))
    response.headers.append("Set-Cookie", cookie(SIGNIN_COOKIE, "", 0))
    response.headers["Cache-Control"] = "no-store"
    return response


@auth.post("/logout")
def sign_out(request: Request) -> JSONResponse:
    """End the session. The user's keys go with their last session."""
    app = request.app.state
    gone = app.sessions.close(read_cookie(request.headers.get("cookie"), SESSION_COOKIE))
    if gone:
        app.forget(gone.id)
    log.info("Signed out%s", "; their keys were forgotten" if gone else "")
    response = JSONResponse(SignedOut(next=app.hosting.signed_out_url or "/").model_dump())
    response.headers.append("Set-Cookie", cookie(SESSION_COOKIE, "", 0))
    response.headers["Cache-Control"] = "no-store"
    return response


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


@router.post("/positions/aids")
def position_aids(body: FenRequest) -> Aids:
    """What each piece attacks and who attacks each square, for the board to draw (ADR 25)."""
    return aids(parse_fen(body.fen))


@router.post("/positions/evaluation")
async def position_evaluation(body: FenRequest, request: Request) -> Evaluation:
    """Stockfish's three best lines and their scores, for the evaluation bars (ADR 26)."""
    return await evaluation(parse_fen(body.fen), request.app.state.engine)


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
    connection = _settings(request).connection()
    log.debug(
        "analysis asked: %s, %d earlier positions, groups %s, refresh %s",
        board.fen(),
        len(history),
        ", ".join(body.groups) or "the default",
        body.refresh,
    )
    done = _take(request, "analysis")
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
        finally:
            done()

    # Given back when the stream ends, and again once the response is over, in case the
    # stream was never read.
    return StreamingResponse(
        stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-store"},
        background=BackgroundTask(done),
    )


@router.post("/chat")
async def chat(body: ChatRequest, request: Request) -> ChatReply:
    """Answers whole, because a reply is checked before it is shown."""
    board = parse_fen(body.fen)
    history = [parse_fen(fen) for fen in body.history]
    turns = [Turn(parse_fen(turn.fen).fen(), turn.question, turn.reply) for turn in body.turns]
    connection = _settings(request).connection()
    log.debug(
        "chat asked: %s, question of %d characters, %d earlier turns, %d marks",
        board.fen(),
        len(body.question),
        len(turns),
        len(body.marks or []),
    )
    done = _take(request, "chat")
    try:
        return await request.app.state.chat.ask(
            board, history, body.question, turns, connection, body.marks, body.wanted()
        )
    finally:
        done()


@router.post("/bot/move")
async def bot_move(body: BotRequest, request: Request) -> BotMove:
    """A bot's move, after the bot's policy has judged it. No game is held here."""
    board = parse_fen(body.fen)
    history = [parse_fen(fen) for fen in body.history]
    settings = _settings(request)
    connection = None
    if body.opponent == "model":
        # A missing key is told to the user as the model's own problem, not as an error.
        connection = settings.connection() if settings.view().ready else None
    log.debug("bot move asked: %s, opponent %s, level %d", board.fen(), body.opponent, body.level)
    done = _take(request, "bot")
    try:
        bot = request.app.state.bot
        return await bot.move(board, history, body.opponent, body.level, connection)
    finally:
        done()


@router.get("/logs")
async def log_stream(
    request: Request, last_event_id: str | None = Header(default=None)
) -> StreamingResponse:
    """The backend's log, for the page to print in the browser's console (ADR 18).

    A reader that reconnects names the last line it saw, and is sent only later ones.
    A hosted copy refuses: the log holds every user's requests (ADR 21).
    """
    _local_only(request)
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
    return _settings(request).view()


@router.post("/settings")
def choose_model(body: ChoiceRequest, request: Request) -> SettingsView:
    chosen = _settings(request)
    chosen.choose(body.provider, body.model, body.url, body.key)
    return chosen.view()


@router.post("/settings/remove-key")
def remove_key(body: ProviderRequest, request: Request) -> SettingsView:
    chosen = _settings(request)
    chosen.remove_key(body.provider)
    return chosen.view()


@router.post("/settings/clear-saved", status_code=204)
def clear_saved(request: Request) -> None:
    """Forget saved commentary and engine results.

    Not on a hosted copy: the cache is everyone's.
    """
    _local_only(request)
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
    headers = {"Retry-After": str(error.wait)} if isinstance(error, TooMany) else None
    return JSONResponse({"detail": error.message}, error.status, headers)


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
    if app.state.provider:
        await app.state.provider.close()


def create_app(
    lichess: LichessClient | None = None,
    engine: Engine | None = None,
    settings: Settings | None = None,
    cache: Cache | None = None,
    guard: Guard | None = None,
    model_for: Callable[[Connection], Model] = ChatModel,
    tablebase: Tablebase | None = None,
    bot_engine: BotEngine | None = None,
    mode: Mode | None = None,
    hosting: Hosting | None = None,
    provider: Provider | None = None,
) -> FastAPI:
    """The backend: the local app, unless ACE_MODE or the caller says hosted (ADR 21)."""
    mode = mode or config.mode()
    hosted = mode == HOSTED
    # A hosted copy that lacks a sign-in setting stops here. It never runs open.
    hosting = (hosting or config.hosting()) if hosted else None
    cache = cache or Cache(Path(os.environ.get("ACE_DATA_DIR", DATA)) / "cache.sqlite")
    app = FastAPI(title="ACE chess tutor", lifespan=_lifespan)
    app.state.mode = mode
    app.state.hosting = hosting
    app.state.sessions = Sessions() if hosted else None
    app.state.limits = Limits(hosting.requests_a_minute) if hosting else None
    app.state.provider = (provider or Provider(hosting)) if hosting else None
    app.state.users = {}
    app.state.lichess = lichess or LichessClient()
    if engine is None and hosted:
        # One user's search should not make every other user wait behind it.
        engine = EnginePool.of(cache, pool_size("ACE_ENGINES", spare_processors()))
    if bot_engine is None and hosted:
        bot_engine = BotPool.of(pool_size("ACE_BOT_ENGINES", 1))
    app.state.engine = engine or Engine(cache)
    app.state.cache = cache
    if hosted:
        # Each user brings their own key. The operator's are not read, so nobody spends them.
        found = provider_keys(dict(os.environ))
        if found:
            log.warning("A hosted copy ignores the keys in its environment: %s", ", ".join(found))
        app.state.settings = Settings({}, HOSTED_PROVIDERS)
        logs.hide(hosting.secret.get_secret_value())
    else:
        app.state.settings = settings or Settings()
    app.state.guard = guard or Guard(mode=mode)
    tables = app.state.tablebase = tablebase or Tablebase(cache)
    app.state.analysis = Analysis(app.state.engine, cache, app.state.guard, model_for, tables)
    app.state.chat = Chat(app.state.engine, app.state.guard, app.state.analysis, model_for, tables)
    app.state.bot_engine = bot_engine or BotEngine()
    app.state.bot = Bot(app.state.bot_engine, app.state.guard, model_for)
    logs.stream()
    app.add_exception_handler(AceError, _show_error)
    app.add_exception_handler(RequestValidationError, _refuse_request)
    if hosted:
        # Innermost, so a caller LocalOnly refuses is refused before anyone looks at its cookie.
        def forget(user: str) -> None:
            # Their provider, model and keys, and what the limits counted.
            app.state.users.pop(user, None)
            app.state.limits.forget(user)

        app.state.forget = forget
        app.add_middleware(
            SignedIn, sessions=app.state.sessions, limits=app.state.limits, forget=forget
        )
    app.add_middleware(LocalOnly)
    # Added last, so it is outermost and also logs what LocalOnly refuses.
    app.add_middleware(Logged, quiet=(HEALTH,) if hosted else ())
    app.include_router(router)
    if hosted:
        app.include_router(auth)
    if FRONTEND.is_dir():
        app.mount("/", StaticFiles(directory=FRONTEND, html=True))
    else:
        log.warning("The page is not built, so only the API is served. Run: npm run build")
    stockfish = "found" if app.state.engine.available else "not found"
    policies = f"revision {app.state.guard.revision}" if app.state.guard.revision else "not built"
    if hosting:
        log.info(
            "Backend ready, hosted at %s: sign-in by %s; %d analysis and %d bot engines, "
            "Stockfish %s; policies %s; %d requests a minute for each user",
            hosting.public_url,
            hosting.issuer,
            app.state.engine.size if isinstance(app.state.engine, EnginePool) else 1,
            app.state.bot_engine.size if isinstance(app.state.bot_engine, BotPool) else 1,
            stockfish,
            policies,
            hosting.requests_a_minute,
        )
        return app
    view = app.state.settings.view()
    log.info(
        "Backend ready: provider %s, model %s, %s; Stockfish %s; policies %s",
        view.provider,
        view.model or "not chosen",
        "ready for AI analysis" if view.ready else "not ready for AI analysis (see Settings)",
        stockfish,
        policies,
    )
    return app

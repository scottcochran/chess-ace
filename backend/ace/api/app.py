import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import APIRouter, FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from ace.api.security import LocalOnly
from ace.cache import Cache
from ace.engine import Engine
from ace.errors import AceError
from ace.facts.models import FactSheet
from ace.facts.service import fact_sheet
from ace.games.lichess import LichessClient
from ace.games.models import Game, LoadedGames, PlayedMove, Position
from ace.games.pgn import dump_pgn, load_pgn, new_game
from ace.games.position import describe, parse_fen, play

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


class FactsRequest(BaseModel):
    fen: str
    history: list[str] = Field(default_factory=list, max_length=6)
    """Earlier positions of the game, oldest first."""
    engine: bool = True
    """False returns at once with only the facts found by rule."""


class PgnResponse(BaseModel):
    pgn: str


router = APIRouter(prefix="/api/v1")


@router.get("/health")
def health(request: Request) -> dict[str, str | bool]:
    return {"status": "ok", "stockfish": request.app.state.engine.available}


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
    return await fact_sheet(board, history, engine, request.is_disconnected)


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
    return JSONResponse({"detail": error.message}, error.status)


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncIterator[None]:
    yield
    await app.state.engine.close()


def create_app(lichess: LichessClient | None = None, engine: Engine | None = None) -> FastAPI:
    app = FastAPI(title="ACE chess tutor", lifespan=_lifespan)
    app.state.lichess = lichess or LichessClient()
    app.state.engine = engine or Engine(
        Cache(Path(os.environ.get("ACE_DATA_DIR", DATA)) / "cache.sqlite")
    )
    app.add_exception_handler(AceError, _show_error)
    app.add_middleware(LocalOnly)
    app.include_router(router)
    if FRONTEND.is_dir():
        app.mount("/", StaticFiles(directory=FRONTEND, html=True))
    return app

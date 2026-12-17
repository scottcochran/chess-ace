from pydantic import BaseModel, Field

MAX_TEXT_CHARS = 2_000_000
MAX_NODES = 20_000


class Node(BaseModel):
    """One position in a game. Node 0 is the starting position."""

    id: int
    parent: int | None = None
    children: list[int] = Field(default_factory=list)
    """Child node IDs. The first is the main continuation."""
    uci: str | None = None
    san: str | None = None
    fen: str
    ply: int
    comments: list[str] = Field(default_factory=list)
    starting_comments: list[str] = Field(default_factory=list)
    nags: list[int] = Field(default_factory=list)
    starting_nags: list[int] = Field(default_factory=list)


class Game(BaseModel):
    """A game as a flat list of nodes, so long games never nest deeply."""

    headers: list[tuple[str, str]]
    nodes: list[Node] = Field(min_length=1, max_length=MAX_NODES)


class GameSummary(BaseModel):
    index: int
    white: str
    black: str
    result: str
    event: str
    date: str


class LoadedGames(BaseModel):
    """The games found in a file, with one of them opened if it is clear which."""

    games: list[GameSummary]
    selected: int | None = None
    game: Game | None = None
    warnings: list[str] = Field(default_factory=list)


class Position(BaseModel):
    fen: str
    turn: str
    check: bool
    dests: dict[str, list[str]]
    promotions: list[str]
    """Moves such as ``e7e8`` that need a promotion piece."""
    outcome: str | None


class PlayedMove(BaseModel):
    uci: str
    san: str
    fen: str
    ply: int

import io
import logging
import re

import chess
import chess.pgn

from ace.errors import AceError
from ace.games.models import MAX_NODES, MAX_TEXT_CHARS, Game, GameSummary, LoadedGames, Node
from ace.games.position import parse_fen

MAX_GAMES = 500
STANDARD_VARIANTS = {"", "standard", "chess", "normal", "from position"}

# Problems in a file are reported to the user as warnings, not logged.
logging.getLogger("chess.pgn").setLevel(logging.CRITICAL)


def load_pgn(text: str, index: int | None = None) -> LoadedGames:
    """List the games in a PGN and open one: ``index``, or the only game."""
    if len(text) > MAX_TEXT_CHARS:
        raise AceError("This PGN is too large. The limit is 2 MB.", 413)
    stream = io.StringIO(text.removeprefix("\ufeff"))
    summaries: list[GameSummary] = []
    offsets: list[int] = []
    warnings: list[str] = []
    while True:
        offset = stream.tell()
        headers = chess.pgn.read_headers(stream)
        if headers is None:
            break
        if len(summaries) == MAX_GAMES:
            warnings.append(f"Only the first {MAX_GAMES} games are listed.")
            break
        offsets.append(offset)
        summaries.append(_summary(len(summaries), headers))

    if not summaries:
        raise AceError("No games were found in this PGN.")
    if index is None and len(summaries) > 1:
        return LoadedGames(games=summaries, warnings=warnings)
    selected = index or 0
    if not 0 <= selected < len(summaries):
        raise AceError("That game is not in this PGN.")

    stream.seek(offsets[selected])
    parsed = chess.pgn.read_game(stream)
    if parsed is None:
        raise AceError("That game could not be read.")
    if (
        not parsed.variations
        and not parsed.comments
        and not re.search(r"^\s*\[\w+\s+\"", text, re.M)
    ):
        raise AceError("No games were found in this PGN.")
    game = _to_tree(parsed)
    warnings.extend(_warning(error) for error in parsed.errors)
    return LoadedGames(games=summaries, selected=selected, game=game, warnings=warnings)


def new_game(fen: str) -> Game:
    """Start a game from a position."""
    board = parse_fen(fen)
    game = chess.pgn.Game()
    game.setup(board)
    return _to_tree(game)


def dump_pgn(game: Game) -> str:
    """Write a game as PGN. Moves are replayed, so illegal ones are refused."""
    root = game.nodes[0]
    by_id = {node.id: node for node in game.nodes}
    if len(by_id) != len(game.nodes) or root.parent is not None:
        raise AceError("The game is not a valid tree.")

    start = parse_fen(root.fen)
    output = chess.pgn.Game()
    for name, value in game.headers:
        if name in ("FEN", "SetUp", "Variant"):
            continue
        try:
            output.headers[name] = value
        except ValueError as error:
            raise AceError(f"Invalid PGN tag: {error}") from error
    output.setup(start)
    output.comments = list(root.comments)
    output.nags = set(root.nags)

    seen = {root.id}
    stack: list[tuple[Node, chess.pgn.GameNode, chess.Board]] = [(root, output, start)]
    while stack:
        node, target, board = stack.pop()
        for child_id in node.children:
            child = by_id.get(child_id)
            if child is None or child_id in seen or child.parent != node.id:
                raise AceError("The game is not a valid tree.")
            seen.add(child_id)
            move = _checked_move(board, child.uci)
            added = target.add_variation(
                move,
                comment=list(child.comments),
                starting_comment=list(child.starting_comments),
                nags=child.nags,
                starting_nags=child.starting_nags,
            )
            after = board.copy(stack=False)
            after.push(move)
            stack.append((child, added, after))
    if len(seen) != len(by_id):
        raise AceError("The game is not a valid tree.")
    return str(output) + "\n"


def _checked_move(board: chess.Board, uci: str | None) -> chess.Move:
    try:
        move = chess.Move.from_uci(uci or "")
    except ValueError as error:
        raise AceError(f"'{uci}' is not a move.") from error
    # Annotated games use null moves ("--") to show threats.
    if move not in board.legal_moves and (move or board.is_check()):
        raise AceError(f"'{uci}' is not legal in this game.")
    return move


def _to_tree(game: chess.pgn.Game) -> Game:
    variant = game.headers.get("Variant", "").lower()
    if variant not in STANDARD_VARIANTS:
        name = game.headers["Variant"]
        raise AceError(f"{name} games are not supported. Only standard chess is.")
    start = parse_fen(game.headers.get("FEN", chess.STARTING_FEN))

    nodes = [
        Node(
            id=0,
            fen=start.fen(),
            ply=start.ply(),
            comments=game.comments,
            nags=sorted(game.nags),
        )
    ]
    # Children are stacked in reverse so the main line gets the lowest IDs.
    stack = [(child, 0, start) for child in reversed(game.variations)]
    while stack:
        source, parent_id, before = stack.pop()
        if len(nodes) == MAX_NODES:
            raise AceError("This game has too many moves and variations to open.", 413)
        board = before.copy(stack=False)
        san = board.san(source.move)
        board.push(source.move)
        node = Node(
            id=len(nodes),
            parent=parent_id,
            uci=source.move.uci(),
            san=san,
            fen=board.fen(),
            ply=board.ply(),
            comments=source.comments,
            starting_comments=source.starting_comments,
            nags=sorted(source.nags),
            starting_nags=sorted(source.starting_nags),
        )
        nodes.append(node)
        nodes[parent_id].children.append(node.id)
        stack.extend((child, node.id, board) for child in reversed(source.variations))
    return Game(headers=list(game.headers.items()), nodes=nodes)


def _summary(index: int, headers: chess.pgn.Headers) -> GameSummary:
    return GameSummary(
        index=index,
        white=headers.get("White", "?"),
        black=headers.get("Black", "?"),
        result=headers.get("Result", "*"),
        event=headers.get("Event", "?"),
        date=headers.get("Date", "????.??.??"),
    )


def _warning(error: Exception) -> str:
    match = re.match(r"(illegal|ambiguous|invalid) san: '([^']+)'", str(error))
    if match:
        kind, san = match.groups()
        problem = {
            "illegal": "is not a legal move there",
            "ambiguous": "could mean more than one move",
            "invalid": "is not a move",
        }[kind]
        return f"Skipped the line from '{san}', which {problem}."
    return f"Part of this game was skipped: {error}"

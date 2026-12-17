import chess

from ace.errors import AceError
from ace.games.models import PlayedMove, Position

STATUS_MESSAGES = {
    chess.Status.EMPTY_BOARD: "the board is empty",
    chess.Status.MISSING_KING: "each side needs a king",
    chess.Status.TOO_MANY_KINGS: "each side can have only one king",
    chess.Status.PAWNS_ON_BACKRANK: "pawns cannot stand on the first or last rank",
    chess.Status.INVALID_CASTLING_RIGHTS: (
        "the castling rights don't match where the kings and rooks stand"
    ),
    chess.Status.INVALID_EP_SQUARE: "the en passant square is not possible",
    chess.Status.OPPOSITE_CHECK: "the side that just moved is in check",
    chess.Status.IMPOSSIBLE_CHECK: "the king is in a check that cannot arise",
    chess.Status.TOO_MUCH_MATERIAL: "a side has more pieces than is possible",
}


def parse_fen(fen: str) -> chess.Board:
    """Read a FEN for standard chess, or explain what is wrong with it."""
    try:
        board = chess.Board(fen.strip())
    except ValueError as error:
        raise AceError(f"Invalid FEN: {error}") from error
    if board.has_chess960_castling_rights():
        raise AceError("Chess960 positions are not supported. Only standard chess is.")
    status = board.status()
    if status != chess.Status.VALID:
        problems = [text for flag, text in STATUS_MESSAGES.items() if status & flag]
        detail = "; ".join(problems) or "the position is not possible"
        raise AceError(f"Invalid FEN: {detail}")
    return board


def describe(board: chess.Board) -> Position:
    dests: dict[str, list[str]] = {}
    promotions: list[str] = []
    for move in board.legal_moves:
        origin = chess.square_name(move.from_square)
        target = chess.square_name(move.to_square)
        targets = dests.setdefault(origin, [])
        if target not in targets:
            targets.append(target)
            if move.promotion:
                promotions.append(origin + target)
    return Position(
        fen=board.fen(),
        turn="white" if board.turn else "black",
        check=board.is_check(),
        dests=dests,
        promotions=promotions,
        outcome=_outcome(board),
    )


def _outcome(board: chess.Board) -> str | None:
    if board.is_checkmate():
        return f"Checkmate. {'Black' if board.turn else 'White'} wins."
    if board.is_stalemate():
        return "Draw by stalemate."
    if board.is_insufficient_material():
        return "Draw. Neither side has enough pieces to checkmate."
    return None


def play(board: chess.Board, uci: str) -> PlayedMove:
    try:
        move = chess.Move.from_uci(uci)
    except ValueError as error:
        raise AceError(f"'{uci}' is not a move.") from error
    if move not in board.legal_moves:
        raise AceError(f"'{uci}' is not legal in this position.")
    san = board.san(move)
    board.push(move)
    return PlayedMove(uci=uci, san=san, fen=board.fen(), ply=board.ply())

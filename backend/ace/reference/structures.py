"""Well-known pawn structures: how to recognise each, its plans and what it turns into.

The wording follows docs/pawn-structures.md, which the user reviewed. Every entry
is written as if White were the side that has the structure. Squares in braces
are turned round when Black has it.
"""

import re
from dataclasses import dataclass
from typing import Literal

import chess

from ace.facts.tools import if_passed, value

Side = Literal["H", "O"]
"""The side that has the structure, or the other one."""


@dataclass(frozen=True)
class Change:
    """A pawn move or capture that leads to another structure."""

    kind: Literal["push", "capture", "capture on"]
    side: Side
    squares: tuple[str, ...]
    """From and to. For "capture on", only the square where something is taken."""
    text: str


@dataclass(frozen=True)
class Structure:
    name: str
    headline: str
    has: tuple[str, ...] = ()
    """Squares of the holder's pawns."""
    facing: tuple[str, ...] = ()
    """Squares of the other side's pawns."""
    without: str = ""
    """Files where the holder has no pawn."""
    facing_without: str = ""
    """Files where the other side has no pawn."""
    holder: str = ""
    other: str = ""
    changes: tuple[Change, ...] = ()
    extra: Literal["", "maroczy", "slav"] = ""


def push(side: Side, start: str, end: str, text: str) -> Change:
    return Change("push", side, (start, end), text)


def capture(side: Side, start: str, end: str, text: str) -> Change:
    return Change("capture", side, (start, end), text)


def capture_on(side: Side, square: str, text: str) -> Change:
    return Change("capture on", side, (square,), text)


STRUCTURES = (
    Structure(
        name="isolated queen's pawn",
        headline="{H} has an isolated queen's pawn on {d4}.",
        has=("d4",),
        without="ce",
        facing_without="d",
        holder=(
            "use the extra space and open lines for active pieces. Put a knight on {e5}, "
            "attack on the kingside, and look for the {d4}–{d5} break."
        ),
        other=(
            "blockade on {d5}, exchange minor pieces, and head for an endgame, "
            "where the pawn is weak."
        ),
        changes=(
            push(
                "H",
                "d4",
                "d5",
                "{d4}–{d5} is possible now. After an exchange there the isolated pawn is gone, "
                "and the centre is open and symmetrical.",
            ),
            capture_on(
                "O",
                "c3",
                "A capture on {c3}, answered by the b-pawn, gives {H} pawns on {c3} and {d4}. "
                "{c3}–{c4} would then make hanging pawns.",
            ),
        ),
    ),
    Structure(
        name="hanging pawns",
        headline="{H} has hanging pawns on {c4} and {d4}.",
        has=("c4", "d4"),
        without="be",
        facing_without="cd",
        holder=(
            "the pawns control the centre and give space. Keep them side by side, "
            "and advance one only when it gains something concrete."
        ),
        other=(
            "attack both pawns with pieces to provoke an advance, "
            "then blockade the square in front."
        ),
        changes=(
            push(
                "H",
                "d4",
                "d5",
                "{d4}–{d5} is possible now. It makes a passed d-pawn or opens the centre.",
            ),
            push(
                "H",
                "c4",
                "c5",
                "{c4}–{c5} is possible now. It leaves {d4} backward and gives {O} the {d5} square.",
            ),
            capture_on("O", "c4", "An exchange on {c4} would leave {H} an isolated pawn."),
            capture_on("O", "d4", "An exchange on {d4} would leave {H} an isolated pawn."),
        ),
    ),
    Structure(
        name="Carlsbad structure",
        headline=(
            "This is the Carlsbad structure: {H}'s pawns on {d4} and {e3} "
            "against {O}'s on {c6} and {d5}."
        ),
        has=("d4", "e3"),
        facing=("c6", "d5"),
        without="c",
        facing_without="e",
        holder=(
            "the minority attack, {b2}–{b4}–{b5}, to create a weak pawn on {c6} or {d5}. "
            "The other plan is central: {f2}–{f3} and {e3}–{e4}."
        ),
        other=(
            "play on the kingside and the half-open e-file, with a knight on {e4}. Meet the "
            "minority attack with the b-pawn on {b5} and a knight on {c4}, "
            "or with piece play against {H}'s king."
        ),
        changes=(
            capture(
                "H",
                "b5",
                "c6",
                "{b5}x{c6} is possible now. Answered by the b-pawn, "
                "it leaves a backward pawn on {c6}.",
            ),
            capture(
                "O",
                "c6",
                "b5",
                "{c6}x{b5} is possible now. It leaves the pawn on {d5} isolated.",
            ),
            push(
                "H",
                "e3",
                "e4",
                "{e3}–{e4} is possible now. Answered by a capture on {e4}, "
                "it gives {H} an isolated queen's pawn.",
            ),
        ),
    ),
    Structure(
        name="Maroczy bind",
        headline="{H} has the Maroczy bind: pawns on {c4} and {e4}.",
        has=("c4", "e4"),
        without="d",
        facing_without="c",
        extra="maroczy",
        holder=(
            "hold the space, stop the breaks with the b-pawn to {b5} and the d-pawn to {d5}, "
            "and use the {d5} square for a knight."
        ),
        other=(
            "break with the b-pawn to {b5} or the f-pawn to {f5}, "
            "and exchange pieces to ease the cramp."
        ),
        changes=(
            capture_on(
                "O",
                "d5",
                "An exchange on {d5} would change the structure. Recapturing with the e-pawn "
                "gives pressure on {e7} down the e-file. With the c-pawn it opens the c-file.",
            ),
        ),
    ),
    Structure(
        name="hedgehog",
        headline="{H} has a hedgehog: pawns on {a3}, {b3}, {d3} and {e3}.",
        has=("a3", "b3", "d3", "e3"),
        facing=("c5", "e5"),
        without="c",
        facing_without="d",
        holder=(
            "stay flexible behind the pawns, and wait for the right moment to break "
            "with the b-pawn to {b4} or the d-pawn to {d4}."
        ),
        other=(
            "keep the space, prevent both breaks, and press on {d3}. Advancing on the kingside "
            "is double-edged, because it loosens {O}'s own position."
        ),
        changes=(
            push(
                "H",
                "d3",
                "d4",
                "{d3}–{d4} is possible now. If it works, it opens the centre "
                "and usually frees {H}.",
            ),
            push("H", "b3", "b4", "{b3}–{b4} is possible now. It undermines the pawn on {c5}."),
        ),
    ),
    Structure(
        name="Scheveningen structure",
        headline=(
            "This is the Scheveningen structure: {H}'s pawns on {d3} and {e3} "
            "against {O}'s pawn on {e5}."
        ),
        has=("d3", "e3"),
        facing=("e5",),
        without="c",
        facing_without="d",
        holder=(
            "play on the queenside and the c-file, advancing the a- and b-pawns, "
            "and aim for the break with the d-pawn to {d4}."
        ),
        other=("attack on the kingside with the g-pawn or the f-pawn, or break with {e5}–{e4}."),
        changes=(
            push(
                "H",
                "e3",
                "e4",
                "{e3}–{e4} is possible now. It gives the Najdorf structure, "
                "with a backward pawn on {d3}.",
            ),
            push(
                "H",
                "d3",
                "d4",
                "{d3}–{d4} is possible now. Answered by a capture, "
                "it can leave {H} with an isolated queen's pawn.",
            ),
        ),
    ),
    Structure(
        name="Najdorf structure",
        headline=(
            "This is the Najdorf structure with the e-pawn advanced: {H}'s pawns on {d3} "
            "and {e4} against {O}'s pawn on {e5}."
        ),
        has=("d3", "e4"),
        facing=("e5",),
        without="c",
        facing_without="d",
        holder=(
            "the pawn on {d3} is backward and {d4} is a hole, but {H} gets space and active "
            "pieces. Aim for the d-pawn break to {d4}, advance the b-pawn, and use the c-file."
        ),
        other=("control {d4} and try to keep a piece there. Exchange the pieces that defend it."),
        changes=(
            capture_on(
                "H",
                "d4",
                "A capture on {d4} is possible now. If {O} recaptures with the e-pawn, {O} gets "
                "a queenside majority and {H} a kingside majority to advance with the f-pawn.",
            ),
            push("H", "d3", "d4", "{d3}–{d4} is possible now. If it works, {H} equalises."),
        ),
    ),
    Structure(
        name="King's Indian chain",
        headline=(
            "This is the King's Indian pawn chain: {H}'s pawns on {c4}, {d5} and {e4} "
            "against {O}'s on {d6} and {e5}."
        ),
        has=("c4", "d5", "e4"),
        facing=("d6", "e5"),
        holder=(
            "play on the queenside, where the pawns point. Prepare {c4}–{c5} "
            "to attack the base of {O}'s chain on {d6}."
        ),
        other=(
            "play on the kingside with the f-pawn to {f5}, and often on to {f4}, "
            "with the g-pawn to {g5}, for a direct attack."
        ),
        changes=(
            capture("H", "c5", "d6", "{c5}x{d6} is possible now. It opens the c-file."),
            push(
                "O",
                "f7",
                "f5",
                "{f7}–{f5} is possible now. If {H} takes and {O} recaptures with the g-pawn, "
                "{O} gets a mobile pawn centre.",
            ),
            push(
                "O", "c7", "c6", "{c7}–{c6} is possible now. It challenges the head of the chain."
            ),
        ),
    ),
    Structure(
        name="Benoni structure",
        headline=(
            "This is the Benoni structure: {H}'s pawns on {d5} and {e4} "
            "against {O}'s on {c5} and {d6}."
        ),
        has=("d5", "e4"),
        facing=("c5", "d6"),
        without="c",
        facing_without="e",
        holder="use the central majority. Prepare {e4}–{e5}, often supported by {f2}–{f4}.",
        other=(
            "use the queenside majority with the b-pawn to {b5}, the half-open e-file "
            "and the long diagonal."
        ),
        changes=(
            push(
                "H",
                "e4",
                "e5",
                "{e4}–{e5} is possible now. Answered by a capture, it leaves {H} a passed d-pawn.",
            ),
        ),
    ),
    Structure(
        name="French chain",
        headline=(
            "This is the French pawn chain: {H}'s pawns on {d4} and {e5} "
            "against {O}'s on {d5} and {e6}."
        ),
        has=("d4", "e5"),
        facing=("d5", "e6"),
        holder=(
            "more space on the kingside, so attack there, often with {f2}–{f4}–{f5}. "
            "Keep {d4} defended."
        ),
        other=(
            "attack the base of the chain with the c-pawn on {c5}, and the head with the "
            "f-pawn on {f6}. {O}'s queen's bishop is hemmed in by its own pawns."
        ),
        changes=(
            capture(
                "O",
                "c5",
                "d4",
                "{c5}x{d4} is possible now. Answered by the c-pawn, it fixes the centre.",
            ),
            push(
                "O",
                "f7",
                "f6",
                "{f7}–{f6} is possible now. If {H} takes, {O} has a backward pawn on {e6} "
                "but an open f-file.",
            ),
            capture(
                "H",
                "d4",
                "c5",
                "{d4}x{c5} is possible now. It gives up the chain for piece play.",
            ),
        ),
    ),
    Structure(
        name="Stonewall",
        headline="{H} has a Stonewall: pawns on {c3}, {d4}, {e3} and {f4}.",
        has=("c3", "d4", "e3", "f4"),
        holder=(
            "a firm grip on {e5}. Put a knight there and attack on the kingside. "
            "The queen's bishop is shut in and needs a route out."
        ),
        other=(
            "use the {e4} square, exchange {H}'s good king's bishop, and play on the queenside. "
            "Preparing the f-pawn to {f6} and the e-pawn to {e5} challenges the centre."
        ),
        changes=(
            capture_on(
                "O",
                "d4",
                "An exchange on {d4} is possible. Recapturing with the e-pawn opens the e-file "
                "for {H}. With the c-pawn the centre becomes symmetrical.",
            ),
        ),
    ),
    Structure(
        name="Slav and Caro-Kann structure",
        headline=(
            "This is the Slav and Caro-Kann structure: {H}'s pawns on {c3} and {e3} "
            "against {O}'s pawn on {d5}."
        ),
        has=("c3", "e3"),
        facing=("d5",),
        without="d",
        extra="slav",
        holder=(
            "solid and hard to attack, but a little short of space. Free the position "
            "with the c-pawn to {c4} or the e-pawn to {e4}."
        ),
        other=(
            "use the space and the {e4} square, and keep {H}'s freeing breaks under control. "
            "{d5}–{d4} opens the game when {O} is better developed."
        ),
        changes=(
            push(
                "H",
                "c3",
                "c4",
                "{c3}–{c4} is possible now. If {O} takes, the structure becomes symmetrical. "
                "A later exchange on {d5} can leave {O} an isolated queen's pawn.",
            ),
            push("H", "e3", "e4", "{e3}–{e4} is possible now. It opens the centre."),
        ),
    ),
)


@dataclass(frozen=True)
class Found:
    """A structure on the board, in the board's own squares and colours."""

    structure: Structure
    holder: chess.Color
    squares: tuple[chess.Square, ...]
    """The pawns that make it up."""

    def square(self, name: str) -> chess.Square:
        square = chess.parse_square(name)
        return square if self.holder == chess.WHITE else chess.square_mirror(square)

    def words(self, text: str) -> str:
        """Fills in the side names, and turns the squares round if Black has it."""
        sides = {"H": chess.COLOR_NAMES[self.holder], "O": chess.COLOR_NAMES[not self.holder]}
        text = re.sub(r"\{([HO])\}", lambda m: sides[m.group(1)].capitalize(), text)
        return re.sub(
            r"\{([a-h][1-8])\}", lambda m: chess.square_name(self.square(m.group(1))), text
        )

    def possible(self, board: chess.Board, change: Change) -> chess.Move | None:
        """The move that starts this change, if the side could play it now."""
        color = self.holder if change.side == "H" else not self.holder
        now = board if board.turn == color else if_passed(board)
        if now is None:
            return None
        squares = [self.square(name) for name in change.squares]
        for move in now.legal_moves:
            if change.kind == "capture on":
                # An exchange, not a piece given up for less.
                fair = value(now, move.from_square) <= value(now, move.to_square)
                if move.to_square == squares[0] and now.is_capture(move) and fair:
                    return move
            elif [move.from_square, move.to_square] == squares:
                is_pawn = now.piece_type_at(move.from_square) == chess.PAWN
                if is_pawn and now.is_capture(move) == (change.kind == "capture"):
                    return move
        return None


def find(board: chess.Board) -> list[Found]:
    """Every structure on the board, for either colour."""
    found = []
    for structure in STRUCTURES:
        for holder in (chess.WHITE, chess.BLACK):
            view = board if holder == chess.WHITE else board.mirror()
            if _fits(view, structure):
                names = [*structure.has, *structure.facing]
                mine = Found(structure, holder, ())
                found.append(Found(structure, holder, tuple(mine.square(n) for n in names)))
    # A hedgehog is a Scheveningen with more pawns, so the smaller one adds nothing.
    hedgehogs = {item.holder for item in found if item.structure.name == "hedgehog"}
    return [
        item
        for item in found
        if not (item.structure.name == "Scheveningen structure" and item.holder in hedgehogs)
    ]


def _fits(board: chess.Board, structure: Structure) -> bool:
    """Whether White has the structure on this board."""
    own = board.pieces(chess.PAWN, chess.WHITE)
    their = board.pieces(chess.PAWN, chess.BLACK)

    def files(pawns: chess.SquareSet) -> set[str]:
        return {chess.FILE_NAMES[chess.square_file(pawn)] for pawn in pawns}

    if not all(chess.parse_square(name) in own for name in structure.has):
        return False
    if not all(chess.parse_square(name) in their for name in structure.facing):
        return False
    if files(own) & set(structure.without) or files(their) & set(structure.facing_without):
        return False
    if structure.extra == "maroczy":
        # The other side's d- and e-pawns are still at home or one step forward.
        back = {chess.FILE_NAMES[chess.square_file(p)] for p in their if chess.square_rank(p) >= 5}
        return {"d", "e"} <= back
    if structure.extra == "slav":
        return len(files(their) & {"c", "e"}) == 1
    return True

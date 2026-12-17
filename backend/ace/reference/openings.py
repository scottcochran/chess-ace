"""Named opening lines, looked up by position so that transpositions are found.

The names come from https://github.com/lichess-org/chess-openings, which is in
the public domain (CC0). ``openings.tsv`` is made from that project's files:

    uv run python -m ace.reference.openings <folder holding a.tsv to e.tsv>
"""

import csv
import io
import re
import sys
from collections import defaultdict
from dataclasses import dataclass
from functools import cache
from pathlib import Path

import chess
import chess.pgn

DATA = Path(__file__).parent / "openings.tsv"
KINDS = "Defense|Game|Opening|Attack|Gambit|System|Variation|Countergambit"
# Short forms that are also ordinary chess words, such as "the center".
PLAIN_WORDS = {
    "Center",
    "Modern",
    "Indian",
    "Bishop's",
    "King's",
    "Queen's",
    "Bird",
    "Lion",
    "Rat",
    "Global",
    "Amazon",
}
PLAIN_ENDINGS = ("Pawn", "Knight", "Bishop")


@dataclass(frozen=True)
class Known:
    """A position on at least one named line."""

    ply: int
    """The fewest half-moves that reach it."""
    lines: int
    """How many named lines continue from it."""
    eco: str
    name: str
    """Empty if the position is only on the way to a named one."""

    @property
    def title(self) -> str:
        return f"{self.name} ({self.eco})"


@cache
def _table() -> dict[str, Known]:
    with DATA.open(encoding="utf-8", newline="") as file:
        return {
            row["epd"]: Known(int(row["ply"]), int(row["lines"]), row["eco"], row["name"])
            for row in csv.DictReader(file, delimiter="\t")
        }


def find(board: chess.Board) -> Known | None:
    return _table().get(board.epd())


@cache
def _vocabulary() -> tuple[re.Pattern[str], re.Pattern[str]]:
    """Patterns for full names in any case, and for short forms as written."""
    full, short = set(), set()
    for known in _table().values():
        family, _, rest = known.name.partition(": ")
        if not family:
            continue
        full.add(family)
        core = re.sub(rf" ({KINDS})$", "", family)
        if core != family and core not in PLAIN_WORDS and not core.endswith(PLAIN_ENDINGS):
            short.add(core)
        for part in rest.split(", "):
            if re.fullmatch(rf"\S.* ({KINDS})", part):
                full.add(part)

    def pattern(phrases: set[str], flags: int) -> re.Pattern[str]:
        longest_first = sorted(phrases, key=lambda phrase: (-len(phrase), phrase))
        return re.compile(rf"\b({'|'.join(map(re.escape, longest_first))})\b", flags)

    return pattern(full, re.IGNORECASE), pattern(short, 0)


def named_in(text: str) -> list[str]:
    """Opening names that a text mentions, each once, as written there.

    Finds full names such as "Najdorf Variation" and families such as "the
    Sicilian". A variation's short form alone, such as "the Najdorf", is not
    found, because many of those are ordinary words.
    """
    full, short = _vocabulary()
    found = [match.group(0) for match in full.finditer(text)]
    covered = full.sub(" ", text)
    found += [match.group(0) for match in short.finditer(covered)]
    return list(dict.fromkeys(found))


def rebuild(folder: Path) -> None:
    """Writes every position on every named line, with what is known about it."""
    names: dict[str, tuple[str, str]] = {}
    beyond: dict[str, set[str]] = defaultdict(set)
    first: dict[str, int] = {}
    for volume in "abcde":
        with (folder / f"{volume}.tsv").open(encoding="utf-8", newline="") as file:
            for row in csv.DictReader(file, delimiter="\t"):
                game = chess.pgn.read_game(io.StringIO(row["pgn"]))
                assert game is not None and not game.errors, row
                board = game.board()
                first.setdefault(board.epd(), 0)
                for ply, move in enumerate(game.mainline_moves(), start=1):
                    beyond[board.epd()].add(row["name"])
                    board.push(move)
                    first[board.epd()] = min(ply, first.get(board.epd(), ply))
                names[board.epd()] = (row["eco"], row["name"])
    with DATA.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, delimiter="\t", lineterminator="\n")
        writer.writerow(["epd", "ply", "lines", "eco", "name"])
        for epd in sorted(first, key=lambda epd: (first[epd], epd)):
            writer.writerow([epd, first[epd], len(beyond[epd]), *names.get(epd, ("", ""))])


if __name__ == "__main__":
    rebuild(Path(sys.argv[1]))

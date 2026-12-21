/** The piece the user selected, to be described in a panel of its own (ADR 22). */

const NAMES: Record<string, string> = {
  p: "pawn",
  n: "knight",
  b: "bishop",
  r: "rook",
  q: "queen",
  k: "king",
};

/** Such as "White knight on f3", or null if the square is empty or not a square. */
export function pieceAt(fen: string, square: string): string | null {
  if (!/^[a-h][1-8]$/.test(square)) return null;
  const rows = fen.split(" ")[0]!.split("/");
  const row = rows[8 - Number(square[1])];
  if (rows.length !== 8 || row === undefined) return null;
  let file = square.charCodeAt(0) - 97;
  for (const letter of row) {
    if (/\d/.test(letter)) {
      file -= Number(letter);
      if (file < 0) return null;
      continue;
    }
    if (file === 0) {
      const name = NAMES[letter.toLowerCase()];
      if (!name) return null;
      return `${letter === letter.toUpperCase() ? "White" : "Black"} ${name} on ${square}`;
    }
    file -= 1;
  }
  return null;
}

/** The selection after a click on a square: a piece is selected, an empty square clears it. */
export function selectionAfter(fen: string, square: string): string | null {
  return pieceAt(fen, square) ? square : null;
}

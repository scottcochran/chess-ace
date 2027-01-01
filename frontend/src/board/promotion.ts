/** Where the promotion choices stand: in a ring round the square the pawn promotes on. */

export const PROMOTIONS = [
  ["q", "Queen", "♛"],
  ["r", "Rook", "♜"],
  ["b", "Bishop", "♝"],
  ["n", "Knight", "♞"],
] as const;

/** How far each choice is from the ring's middle, and how near the board's edge the middle may be, both
    as parts of the board's width. The second keeps every choice on the board. */
export const RADIUS = 0.17;
export const MARGIN = 0.26;

export interface Spot {
  /** From the board's left and top edges, from 0 to 1. */
  x: number;
  y: number;
}

/** The middle of a square as the board is turned. */
export function middleOf(square: string, orientation: "white" | "black"): Spot {
  const file = square.charCodeAt(0) - 97;
  const rank = Number(square[1]) - 1;
  const across = (file + 0.5) / 8;
  const down = (7 - rank + 0.5) / 8;
  return orientation === "white" ? { x: across, y: down } : { x: 1 - across, y: 1 - down };
}

const within = (value: number) => Math.min(1 - MARGIN, Math.max(MARGIN, value));

/** The ring for a pawn that promotes on `square`: its middle, moved in from the edge so that the whole
    ring is on the board, and the four choices round it, the first at the top and the rest clockwise. */
export function ring(square: string, orientation: "white" | "black"): { middle: Spot; choices: Spot[] } {
  const at = middleOf(square, orientation);
  const middle = { x: within(at.x), y: within(at.y) };
  const choices = PROMOTIONS.map((_, index) => {
    const angle = (index / PROMOTIONS.length) * 2 * Math.PI;
    return { x: middle.x + RADIUS * Math.sin(angle), y: middle.y - RADIUS * Math.cos(angle) };
  });
  return { middle, choices };
}

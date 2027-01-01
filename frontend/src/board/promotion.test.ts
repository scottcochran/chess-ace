import { expect, test } from "vitest";
import { MARGIN, middleOf, PROMOTIONS, RADIUS, ring, type Spot } from "./promotion";

const SQUARES = [..."abcdefgh"].flatMap((file) => [`${file}8`, `${file}1`]);

test("a square's middle turns with the board", () => {
  expect(middleOf("a8", "white")).toEqual({ x: 0.0625, y: 0.0625 });
  expect(middleOf("h1", "white")).toEqual({ x: 0.9375, y: 0.9375 });
  expect(middleOf("a8", "black")).toEqual({ x: 0.9375, y: 0.9375 });
  expect(middleOf("e8", "black").y).toBe(0.9375);
});

test("the four choices stand round the middle: queen at the top, then clockwise", () => {
  const { middle, choices } = ring("e8", "white");
  expect(PROMOTIONS.map(([, name]) => name)).toEqual(["Queen", "Rook", "Bishop", "Knight"]);
  expect(choices).toHaveLength(4);
  const [queen, rook, bishop, knight] = choices as [Spot, Spot, Spot, Spot];
  expect(queen.y).toBeCloseTo(middle.y - RADIUS, 10);
  expect(rook.x).toBeCloseTo(middle.x + RADIUS, 10);
  expect(bishop.y).toBeCloseTo(middle.y + RADIUS, 10);
  expect(knight.x).toBeCloseTo(middle.x - RADIUS, 10);
  for (const spot of choices) expect(Math.hypot(spot.x - middle.x, spot.y - middle.y)).toBeCloseTo(RADIUS, 10);
});

test("the ring is round the promotion square's file, and is whole on the board at every square", () => {
  expect(ring("e8", "white").middle.x).toBe(0.5625);
  expect(ring("e8", "white").middle.y).toBe(MARGIN);
  expect(ring("e1", "white").middle.y).toBe(1 - MARGIN);
  for (const orientation of ["white", "black"] as const) {
    for (const square of SQUARES) {
      for (const spot of ring(square, orientation).choices) {
        // Half a choice's width is kept clear of the edge.
        expect(Math.min(spot.x, spot.y, 1 - spot.x, 1 - spot.y)).toBeGreaterThanOrEqual(MARGIN - RADIUS - 1e-9);
      }
    }
  }
  expect(MARGIN - RADIUS).toBeGreaterThanOrEqual(0.08);
});

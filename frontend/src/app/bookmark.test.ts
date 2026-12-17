import { expect, it } from "vitest";
import { bookmark, findPosition, OPEN, readShared } from "./bookmark";
import { addMove, emptyGame, START_FEN } from "./tree";

const hash = (data: unknown) => OPEN + encodeURIComponent(JSON.stringify(data));

it("reads what the bookmark sends", () => {
  expect(readShared(hash({ link: "https://lichess.org/q7ZvsdUF" }))).toEqual({
    link: "https://lichess.org/q7ZvsdUF",
  });
  const position = { fen: START_FEN, pgn: '[White "Zoë & 100%"]\n\n1. e4 *' };
  expect(readShared(hash(position))).toEqual(position);
  expect(readShared(hash({ fen: START_FEN, pgn: 3 }))).toEqual({ fen: START_FEN, pgn: "" });
});

it("survives any other address", () => {
  for (const bad of [OPEN, `${OPEN}%`, `${OPEN}{`, hash(null), hash([]), hash({ link: 1 })]) {
    expect(readShared(bad)).toBeNull();
  }
});

it("finds the position in a game, at the right repetition", () => {
  let game = emptyGame();
  const add = (parent: number, uci: string, fen: string) => {
    const added = addMove(game, parent, { uci, san: uci, fen, ply: 0 });
    game = added.game;
    return added.id;
  };
  const board = "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq";
  const first = add(0, "e2e4", `${board} - 0 1`);
  const again = add(first, "x", `${board} - 4 3`);
  expect(findPosition(game, `${board} e3 0 1`)).toBe(first);
  expect(findPosition(game, `${board} - 4 3`)).toBe(again);
  expect(findPosition(game, board)).toBe(first);
  expect(findPosition(game, "8/8/4k3/8/8/4K3/8/8 w - - 0 1")).toBeUndefined();
});

it("makes a bookmark that is one valid script", () => {
  const text = bookmark("http://127.0.0.1:8000");
  expect(text).toMatch(/^javascript:[^\s"<>#]+$/);
  const code = decodeURIComponent(text.slice("javascript:".length));
  expect(() => new Function(code)).not.toThrow();
  expect(code).toContain('"http://127.0.0.1:8000"');
});

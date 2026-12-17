import { expect, it } from "vitest";
import { detect } from "./files";
import { START_FEN } from "./tree";

it.each([
  [START_FEN, "fen"],
  ["  8/8/4k3/8/8/4K3/8/8 w - - 0 1\n", "fen"],
  ["8/8 w", "fen"],
  ["https://lichess.org/q7ZvsdUF", "lichess"],
  ["lichess.org/q7ZvsdUF/black", "lichess"],
  ["https://example.com/game", "lichess"],
  ["1. e4 e5", "pgn"],
  ['[Site "https://lichess.org/q7ZvsdUF"]\n\n1. e4 *', "pgn"],
  ["e4 e5", "pgn"],
])("detects %s", (text, source) => {
  expect(detect(text)).toBe(source);
});

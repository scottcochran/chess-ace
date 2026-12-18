import { expect, it } from "vitest";
import {
  against,
  botToMove,
  type BotMove,
  DEFAULT,
  ELO,
  KINDS,
  kindLabel,
  levelLabel,
  LEVELS,
  nameOf,
  noteKey,
  pickSide,
  type Playing,
  problem,
  readBot,
  withHeader,
  withKind,
} from "./bot";
import { emptyGame, header } from "./tree";

const playing: Playing = {
  key: 3,
  side: "white",
  opponent: { kind: "search", level: 2 },
  name: "ACE search bot, depth 2",
};

it("lists the opponents weakest first, with the levels the policy allows", () => {
  expect(KINDS).toEqual(["rules", "search", "stockfish", "model"]);
  expect(LEVELS.search).toEqual([1, 2, 3]);
  expect(LEVELS.stockfish).toEqual(Object.keys(ELO).map(Number));
  expect(ELO[1]).toBe(1320);
  expect(ELO[8]).toBeNull();
});

it.each([
  [null, DEFAULT],
  ["nonsense", DEFAULT],
  ['{"kind":"oracle","level":2,"side":"black"}', DEFAULT],
  ['{"kind":"search","level":3,"side":"black"}', { kind: "search", level: 3, side: "black" }],
  ['{"kind":"search","level":9,"side":"up"}', { kind: "search", level: 2, side: "white" }],
  ['{"kind":"stockfish","level":8,"side":"random"}', { kind: "stockfish", level: 8, side: "random" }],
  ['{"kind":"model","level":4}', { kind: "model", level: 0, side: "white" }],
])("reads the remembered choice %s", (saved, expected) => {
  expect(readBot(saved)).toEqual(expected);
});

it("gives each kind its usual level", () => {
  const choice = { kind: "rules", level: 0, side: "black" } as const;
  expect(withKind(choice, "search")).toEqual({ kind: "search", level: 2, side: "black" });
  expect(withKind(choice, "stockfish").level).toBe(1);
  expect(withKind(withKind(choice, "stockfish"), "model").level).toBe(0);
});

it("names the opponents as the backend does", () => {
  expect(nameOf({ kind: "rules", level: 0 }, "")).toBe("ACE rules bot");
  expect(nameOf({ kind: "search", level: 2 }, "")).toBe("ACE search bot, depth 2");
  expect(nameOf({ kind: "stockfish", level: 4 }, "")).toBe("Stockfish level 4");
  expect(nameOf({ kind: "model", level: 0 }, "gpt-6-luna")).toBe("gpt-6-luna");
  expect(nameOf({ kind: "model", level: 0 }, "")).toBe("AI model");
});

it("labels the menu", () => {
  expect(kindLabel("model", "gpt-6-luna")).toBe("AI model: gpt-6-luna");
  expect(kindLabel("rules", "")).toBe("Rules bot (weakest)");
  expect(levelLabel("search", 2)).toBe("Depth 2: sees your reply");
  expect(levelLabel("stockfish", 1)).toBe("Level 1 (about 1320)");
  expect(levelLabel("stockfish", 8)).toBe("Level 8 (full strength)");
});

it("picks a side", () => {
  expect(pickSide("black")).toBe("black");
  expect(pickSide("random", () => 0.2)).toBe("white");
  expect(pickSide("random", () => 0.7)).toBe("black");
});

it("moves only on the bot's turn, at the end of a line, in its own game", () => {
  expect(botToMove(playing, 3, "black", null, 0)).toBe(true);
  // The person's turn.
  expect(botToMove(playing, 3, "white", null, 0)).toBe(false);
  // Stepping back to a position that already has the bot's move.
  expect(botToMove(playing, 3, "black", null, 1)).toBe(false);
  // The game is over, or the position has not loaded yet.
  expect(botToMove(playing, 3, "black", "Checkmate. White wins.", 0)).toBe(false);
  expect(botToMove(playing, 3, "black", undefined, 0)).toBe(false);
  // Another game was loaded, or nobody is playing.
  expect(botToMove(playing, 4, "black", null, 0)).toBe(false);
  expect(botToMove(null, 3, "black", null, 0)).toBe(false);
});

it("names the bot in the game's headers", () => {
  const game = against(emptyGame(), playing);
  expect(header(game, "Black")).toBe("ACE search bot, depth 2");
  expect(header(game, "White")).toBe("?");
  expect(header(against(emptyGame(), { ...playing, side: "black" }), "White")).toBe(playing.name);
  expect(emptyGame().headers).toEqual(emptyGame().headers);
  const added = withHeader({ ...emptyGame(), headers: [] }, "White", "x");
  expect(added.headers).toEqual([["White", "x"]]);
});

it("keeps a note by where the move was made", () => {
  expect(noteKey(4, "e2e4")).toBe("4:e2e4");
  expect(noteKey(null, null)).not.toBe(noteKey(0, "e2e4"));
});

it("says why there is no move", () => {
  const none: BotMove = {
    move: null,
    by: "",
    why: [],
    reason: null,
    facts: [],
    stand_in: false,
    denied: null,
    error: null,
  };
  expect(problem({ ...none, error: "Stockfish stopped." }, "Stockfish level 1")).toEqual([
    "Stockfish level 1 could not move, so the game was stopped.",
    "Stockfish stopped.",
  ]);
  expect(problem({ ...none, denied: ["Not allowed."] }, "x")[1]).toBe("Not allowed.");
  expect(problem(none, "x")).toHaveLength(1);
});

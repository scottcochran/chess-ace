import { expect, it } from "vitest";
import type { Results } from "../ace-panels/commentary";
import { annotated } from "./annotate";
import { addMove, emptyGame } from "./tree";

const results: Results = {
  time: { section: null, error: "Failed.", denied: null },
  plans: {
    section: {
      summary: "Castle soon.",
      points: [{ text: "The king is safer there.", facts: ["plans.1"] }],
      lines: [["O-O", "d6"]],
      squares: [],
    },
    error: null,
    denied: null,
  },
};

it("adds commentary after the comments already there, without changing the game", () => {
  let game = emptyGame();
  ({ game } = addMove(game, 0, { uci: "e2e4", san: "e4", fen: "x", ply: 1 }));
  game.nodes[1]!.comments.push("Best by test.");
  const before = JSON.stringify(game);
  const made = annotated(game, (node) => (node.id === 1 ? results : {}), "m");
  expect(made.count).toBe(1);
  expect(made.game.nodes[0]!.comments).toEqual([]);
  const added =
    "AI analysis (m). PLANS: Castle soon. The king is safer there. Line: O-O d6.";
  expect(made.game.nodes[1]!.comments).toEqual(["Best by test.", added]);
  expect(JSON.stringify(game)).toBe(before);

  const again = annotated(made.game, (node) => (node.id === 1 ? results : {}), "m");
  expect(again.game.nodes[1]!.comments).toHaveLength(2);
});

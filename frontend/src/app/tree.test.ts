import { describe, expect, it } from "vitest";
import { addMove, emptyGame, type Game, history, layout, lineEnd, place, readable } from "./tree";

function play(game: Game, parent: number, san: string) {
  return addMove(game, parent, {
    uci: san,
    san,
    fen: `${game.nodes[parent]!.fen}|${san}`,
    ply: game.nodes[parent]!.ply + 1,
  });
}

function text(game: Game): string[] {
  return layout(game).map(
    ({ depth, tokens }) =>
      "  ".repeat(depth) +
      tokens
        .map((t) => (t.kind === "comment" ? `{${t.text}}` : `${t.number ?? ""}${t.text}`))
        .join(" "),
  );
}

function sample(): Game {
  let game = emptyGame();
  ({ game } = play(game, 0, "e4")); // 1
  ({ game } = play(game, 1, "e5")); // 2
  ({ game } = play(game, 2, "Nf3")); // 3
  ({ game } = play(game, 1, "c5")); // 4
  ({ game } = play(game, 4, "Nc3")); // 5
  ({ game } = play(game, 4, "d4")); // 6
  return game;
}

describe("game tree", () => {
  it("names a position", () => {
    const { nodes } = sample();
    expect([0, 3, 4].map((id) => place(nodes[id]!))).toEqual([
      "at the start",
      "after 2. Nf3",
      "after 1…c5",
    ]);
  });

  it("reuses a move that is already there", () => {
    const game = sample();
    const again = play(game, 0, "e4");
    expect(again.id).toBe(1);
    expect(again.game).toBe(game);
  });

  it("adds a different move as a variation and leaves the original alone", () => {
    const before = sample();
    const { game, id } = play(before, 0, "d4");
    expect(game.nodes[0]!.children).toEqual([1, id]);
    expect(before.nodes[0]!.children).toEqual([1]);
  });

  it("finds the end of a line", () => {
    expect(lineEnd(sample(), 0)).toBe(3);
    expect(lineEnd(sample(), 4)).toBe(5);
  });

  it("collects earlier positions along the line, oldest first", () => {
    const game = sample();
    const fens = [0, 1, 4].map((id) => game.nodes[id]!.fen);
    expect(history(game, 5)).toEqual(fens);
    expect(history(game, 5, 2)).toEqual(fens.slice(1));
    expect(history(game, 0)).toEqual([]);
  });

  it("lays out nested variations with move numbers", () => {
    expect(text(sample())).toEqual(["1.e4 e5", "  1…c5 2.Nc3", "    2.d4", "2.Nf3"]);
  });

  it("numbers Black's move after a comment", () => {
    const game = sample();
    game.nodes[1]!.comments = ["Good [%clk 0:01:00]"];
    expect(text(game)[0]).toBe("1.e4 {Good} 1…e5");
  });

  it("hides comments that hold only commands", () => {
    expect(readable(["[%clk 0:01:00]", "[%eval 0.3]"])).toBe("");
  });
});

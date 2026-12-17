import { expect, it } from "vitest";
import type { Results } from "./commentary";
import type { Fact } from "./facts";
import { allKept, inWords, type Mark, NOTHING_KEPT, pointedMarks, type Source } from "./marks";

const fact = (id: string, squares: string[], arrows: [string, string][] = []): Fact => ({
  id,
  text: "",
  squares,
  arrows,
});
const mark = (orig: string, dest: string | null, source: Source): Mark => ({ orig, dest, source });
const panels = {
  checks: [fact("checks.1", ["e4"], [["d1", "h5"]]), fact("checks.2", ["e4", "f7"], [["d1", "h5"]])],
  time: [fact("time.1", [])],
};
const results = (squares: string[]): Results => ({
  checks: { section: { summary: "", points: [], lines: [], squares }, error: null, denied: null },
});

it("marks one fact, then the tutor's squares, then every fact once", () => {
  const one = [mark("e4", null, "facts"), mark("d1", "h5", "facts")];
  expect(pointedMarks({ panel: "checks", fact: "checks.1" }, panels, results(["a1"]))).toEqual(one);
  expect(pointedMarks({ panel: "checks" }, panels, results(["a1"]))).toEqual([mark("a1", null, "tutor")]);
  expect(pointedMarks({ panel: "checks" }, panels, results([]))).toHaveLength(3);
});

it("marks nothing when there is nothing to point at", () => {
  for (const pointed of [null, { panel: "time" }, { panel: "other" }]) {
    expect(pointedMarks(pointed, panels, {})).toEqual([]);
  }
});

it("keeps the player's marks first and can leave out the app's", () => {
  const kept = {
    player: [mark("b5", "c6", "player")],
    pinned: { a: [mark("e5", null, "facts")], b: [mark("b5", "c6", "facts")] },
    tutor: { entry: 1, marks: [mark("f3", "e5", "tutor")] },
  };
  expect(inWords(allKept(kept, true))).toBe("your arrow b5–c6, fact square e5, tutor's arrow f3–e5");
  expect(allKept(kept, false)).toEqual(kept.player);
  expect(allKept(NOTHING_KEPT, true)).toEqual([]);
});

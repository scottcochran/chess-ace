import { expect, it } from "vitest";
import type { Results } from "./commentary";
import type { Fact } from "./facts";
import { highlightFor } from "./highlight";

const fact = (id: string, squares: string[], arrows: [string, string][] = []): Fact => ({
  id,
  text: "",
  squares,
  arrows,
});
const panels = {
  checks: [fact("checks.1", ["e4"], [["d1", "h5"]]), fact("checks.2", ["e4", "f7"], [["d1", "h5"]])],
  time: [fact("time.1", [])],
};
const results = (squares: string[]): Results => ({
  checks: { section: { summary: "", points: [], lines: [], squares }, error: null, denied: null },
});

it("marks one fact, then the tutor's squares, then every fact once", () => {
  const one = { panel: "checks", fact: "checks.1" };
  expect(highlightFor(one, panels, results(["a1"]))).toEqual({ squares: ["e4"], arrows: [["d1", "h5"]] });
  expect(highlightFor({ panel: "checks" }, panels, results(["a1"]))).toEqual({ squares: ["a1"], arrows: [] });
  const all = { squares: ["e4", "f7"], arrows: [["d1", "h5"]] };
  expect(highlightFor({ panel: "checks" }, panels, results([]))).toEqual(all);
});

it("marks nothing when there is nothing to point at", () => {
  expect(highlightFor(null, panels, {})).toBeNull();
  expect(highlightFor({ panel: "time" }, panels, {})).toBeNull();
  expect(highlightFor({ panel: "other" }, panels, {})).toBeNull();
});

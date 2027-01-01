import { describe, expect, test } from "vitest";
import {
  BARS,
  type Evaluation,
  evaluationInWords,
  favours,
  headline,
  lane,
  shares,
  short,
  whiteShare,
} from "./evaluation";

const cp = (value: number) => ({ cp: value, mate: null });
const mate = (value: number) => ({ cp: null, mate: value });
const line = (san: string, score: { cp: number | null; mate: number | null }, text: string) => ({
  uci: "e2e4",
  san,
  score,
  text,
});
const ready = (lines: Evaluation["lines"], result: Evaluation["result"] = null): Evaluation => ({
  engine: "ready",
  message: null,
  lines,
  result,
});

describe("how much of a bar is White's", () => {
  test("even is a half, and the two sides mirror each other", () => {
    expect(whiteShare(cp(0))).toBe(0.5);
    expect(whiteShare(cp(150)) + whiteShare(cp(-150))).toBeCloseTo(1, 10);
  });

  test("a bigger score fills more, and never all of it", () => {
    const values = [-900, -300, -100, 0, 100, 300, 900].map((value) => whiteShare(cp(value)));
    expect(values).toEqual([...values].sort((a, b) => a - b));
    expect(whiteShare(cp(100))).toBeCloseTo(0.591, 3);
    expect(whiteShare(cp(5000))).toBeLessThan(1);
  });

  test("a mate is all of the bar, whoever is to move", () => {
    expect(whiteShare(mate(3))).toBe(1);
    expect(whiteShare(mate(-1))).toBe(0);
  });
});

describe("the three bars", () => {
  test("there are three, one for each line, best first", () => {
    const found = shares(ready([line("e4", cp(30), "+0.3"), line("d4", cp(0), "0.0"), line("a4", cp(-80), "-0.8")]));
    expect(BARS).toBe(3);
    expect(found).toHaveLength(3);
    expect(found[0]!).toBeGreaterThan(found[1]!);
    expect(found[1]).toBe(0.5);
    expect(found[2]!).toBeLessThan(0.5);
  });

  test("a bar with no line is empty", () => {
    expect(shares(ready([line("Kg7", cp(500), "+5.0")]))).toEqual([whiteShare(cp(500)), null, null]);
    expect(shares(undefined)).toEqual([null, null, null]);
    expect(shares({ engine: "unavailable", message: "No Stockfish.", lines: [], result: null })).toEqual([
      null,
      null,
      null,
    ]);
  });

  test("a finished game fills all three", () => {
    expect(shares(ready([], "white"))).toEqual([1, 1, 1]);
    expect(shares(ready([], "black"))).toEqual([0, 0, 0]);
    expect(shares(ready([], "draw"))).toEqual([0.5, 0.5, 0.5]);
  });
});

describe("the lane", () => {
  const a = line("e4", cp(30), "+0.3");
  const b = line("d4", cp(-200), "-2.0");
  const c = line("a4", cp(90), "+0.9");

  test("the most for White is next to the board and the least at the edge", () => {
    expect(lane(ready([a, b, c])).map((bar) => bar.line?.san)).toEqual(["a4", "e4", "d4"]);
    // Black to move: the best line is the least for White, so it stands at the edge.
    expect(lane(ready([b, a, c])).map((bar) => bar.line?.san)).toEqual(["a4", "e4", "d4"]);
  });

  test("a mate for White is nearest the board, and one for Black at the edge", () => {
    const found = lane(ready([line("Qh5", mate(-2), ""), a, line("Ra8", mate(1), "")]));
    expect(found.map((bar) => bar.line?.san)).toEqual(["Ra8", "e4", "Qh5"]);
  });

  test("a bar with no line is at the edge, and equal bars keep their order", () => {
    expect(lane(ready([b])).map((bar) => bar.share)).toEqual([whiteShare(cp(-200)), null, null]);
    const same = lane(ready([a, { ...a, san: "Nf3" }, { ...a, san: "c4" }]));
    expect(same.map((bar) => bar.line?.san)).toEqual(["e4", "Nf3", "c4"]);
    expect(lane(ready([], "draw")).map((bar) => bar.share)).toEqual([0.5, 0.5, 0.5]);
  });
});

describe("the number", () => {
  test("a score is written short", () => {
    expect(short(cp(83))).toBe("+0.8");
    expect(short(cp(-120))).toBe("-1.2");
    expect(short(cp(0))).toBe("0.0");
    expect(short(cp(-4))).toBe("0.0");
    expect(short(cp(1234))).toBe("+12");
    expect(short(mate(3))).toBe("M3");
    expect(short(mate(-2))).toBe("-M2");
  });

  test("it is the best line's, whatever the other two say", () => {
    const found = ready([line("e4", cp(30), "+0.3"), line("d4", cp(-200), "-2.0"), line("a4", mate(-3), "")]);
    expect(headline(found)).toBe("+0.3");
    expect(favours(found)).toBe("white");
    expect(favours(ready([line("e5", cp(-30), "-0.3")]))).toBe("black");
  });

  test("a finished game shows its result, and nothing yet shows a wait", () => {
    expect(headline(ready([], "white"))).toBe("1-0");
    expect(headline(ready([], "black"))).toBe("0-1");
    expect(headline(ready([], "draw"))).toBe("½-½");
    expect(headline(undefined)).toBe("…");
    expect(headline(ready([]))).toBe("–");
    expect(favours(ready([], "black"))).toBe("black");
    expect(favours(undefined)).toBe("white");
  });
});

describe("the bars in words", () => {
  test("each line's move and score are named", () => {
    expect(evaluationInWords(ready([line("e4", cp(30), "+0.3"), line("d4", cp(0), "0.0")]))).toBe(
      "Stockfish's two best moves, from White's side: e4 +0.3; d4 0.0.",
    );
  });

  test("a wait, a missing engine and a finished game are said", () => {
    expect(evaluationInWords(undefined)).toBe("Stockfish is working out the evaluation…");
    expect(evaluationInWords({ engine: "unavailable", message: "No Stockfish.", lines: [], result: null })).toBe(
      "No Stockfish.",
    );
    expect(evaluationInWords(ready([], "black"))).toBe("Black has won.");
    expect(evaluationInWords(ready([], "draw"))).toBe("The game is drawn in this position.");
  });
});

import { describe, expect, it } from "vitest";
import {
  AID_BRUSHES,
  AID_COLOURS,
  aidsInWords,
  brushOf,
  controlShown,
  ringClass,
  ringClasses,
  ringCss,
  ringsOf,
  type SquareControl,
  sideAt,
} from "./aids";

const square = (white: number, black: number, name = "e4", by: string[] = []): SquareControl => ({
  square: name,
  white,
  black,
  by,
});

describe("the rings of a square", () => {
  it("gives one ring for each attacker", () => {
    expect(ringsOf(square(1, 0))).toBe("w");
    expect(ringsOf(square(0, 3))).toBe("bbb");
    expect(ringsOf(square(4, 3))).toHaveLength(7);
  });

  it("puts the side with more attackers outside", () => {
    expect(ringsOf(square(2, 1))).toBe("wwb");
    expect(ringsOf(square(1, 2))).toBe("bbw");
  });

  it("puts White outside when the sides are even", () => {
    expect(ringsOf(square(1, 1))).toBe("wb");
    expect(ringsOf(square(2, 2))).toBe("wwbb");
  });

  it("gives a square nobody attacks no rings and no class", () => {
    expect(ringsOf(square(0, 0))).toBe("");
    expect(ringClasses([square(0, 0)]).size).toBe(0);
  });

  it("names the class of each attacked square", () => {
    const classes = ringClasses([square(2, 1, "d5"), square(0, 1, "h7")]);
    expect(classes.get("d5")).toBe("rings-wwb");
    expect(classes.get("h7")).toBe("rings-b");
    expect(ringClass("wb")).toBe("rings-wb");
  });
});

describe("the rings' style rules", () => {
  it("writes each kind of square once, plain and described", () => {
    const css = ringCss([square(1, 0, "a1"), square(1, 0, "b1"), square(1, 2, "c1")]);
    expect(css.split("\n")).toHaveLength(4);
    expect(css).toContain(".board cg-board square.rings-w {");
    expect(css).toContain(".board cg-board square.rings-w.described {");
    expect(css).toContain(".board cg-board square.rings-bbw {");
  });

  it("draws the rings from the outside in, each with a hairline inside it", () => {
    const rule = ringCss([square(1, 2)]).split("\n")[0]!;
    const colours = [...rule.matchAll(/\) (#[0-9a-f]{6}|var\(--ring-gap\))/g)].map((match) => match[1]);
    expect(colours).toEqual([
      AID_COLOURS.black,
      "var(--ring-gap)",
      AID_COLOURS.black,
      "var(--ring-gap)",
      AID_COLOURS.white,
      "var(--ring-gap)",
    ]);
    expect(rule).toContain("calc(var(--ring) * 0.8)");
    expect(rule).toContain("calc(var(--ring) * 3)");
  });

  it("keeps the described piece's border outside the rings", () => {
    const rule = ringCss([square(1, 0)]).split("\n")[1]!;
    expect(rule).toContain("box-shadow: inset 0 0 0 4px #1f5fb0, inset 0 0 0 calc(4px + var(--ring) * 0.8)");
  });

  it("is empty when nothing is attacked", () => {
    expect(ringCss([])).toBe("");
  });
});

describe("the arrows", () => {
  it("draws White's in blue and Black's in red", () => {
    expect(brushOf({ orig: "a1", dest: "a2", side: "white", dashed: false })).toBe("aidWhite");
    expect(brushOf({ orig: "a8", dest: "a7", side: "black", dashed: false })).toBe("aidBlack");
    expect(AID_BRUSHES.aidWhite.color).toBe("#2f7bff");
    expect(AID_BRUSHES.aidBlack.color).toBe("#d32f2f");
  });

  it("gives a dashed arrow a colour of its own, which the style sheet tells it by", () => {
    expect(brushOf({ orig: "a1", dest: "a7", side: "white", dashed: true })).toBe("aidWhiteDashed");
    expect(brushOf({ orig: "a8", dest: "a2", side: "black", dashed: true })).toBe("aidBlackDashed");
    const colours = Object.values(AID_BRUSHES).map((brush) => brush.color);
    expect(new Set(colours).size).toBe(4);
  });

  it("is thinner than the marks of the facts and the tutor", () => {
    for (const brush of Object.values(AID_BRUSHES)) {
      expect(brush.lineWidth).toBeLessThan(10);
      expect(brush.opacity).toBeLessThan(1);
    }
  });
});

describe("the squares that are ringed", () => {
  // A knight on c3 and a pawn on d5: e4 is attacked by both, d5 by the knight, c4 by the pawn.
  const control = [
    square(1, 1, "e4", ["c3", "d5"]),
    square(1, 0, "d5", ["c3"]),
    square(0, 1, "c4", ["d5"]),
    square(1, 0, "c3", ["b2"]),
  ];

  it("rings nothing until a square is clicked", () => {
    expect(controlShown(control, null)).toEqual([]);
  });

  it("rings a clicked empty square alone, with all its rings", () => {
    expect(controlShown(control, "e4")).toEqual([control[0]]);
    expect(controlShown(control, "h8")).toEqual([]);
  });

  it("rings every square a clicked piece attacks, and its own, each with all its rings", () => {
    expect(controlShown(control, "c3").map((found) => found.square)).toEqual(["e4", "d5", "c3"]);
    expect(controlShown(control, "c3")[0]).toEqual(square(1, 1, "e4", ["c3", "d5"]));
    expect(controlShown(control, "d5").map((found) => found.square)).toEqual(["e4", "d5", "c4"]);
  });
});

describe("the aids in words", () => {
  const aids = {
    arrows: [
      { orig: "a1", dest: "a7", side: "white" as const, dashed: false },
      { orig: "a1", dest: "a8", side: "white" as const, dashed: true },
    ],
    control: [square(1, 0, "a2", ["a1"]), square(1, 1, "b1", ["a1", "b8"])],
  };

  it("says what each switch shows", () => {
    expect(aidsInWords(aids, true, false, null)).toBe(
      "Blue is White and red is Black. Showing 1 attacks, and 1 x-rays and pins as dashed arrows.",
    );
    expect(aidsInWords(aids, false, true, "a1")).toBe(
      "Blue is White and red is Black. Showing 2 squares ringed for a1.",
    );
    expect(aidsInWords(aids, false, true, "a2")).toContain("1 square ringed for a2");
    expect(aidsInWords(aids, true, true, "a1")).toContain("; 2 squares ringed");
  });

  it("asks for a click when Control is on and nothing is clicked", () => {
    expect(aidsInWords(aids, false, true, null)).toBe("Click a piece or a square to ring the squares it controls.");
    expect(aidsInWords(aids, true, true, null)).toMatch(/dashed arrows\. Click a piece or a square/);
  });

  it("says nothing when both are off", () => {
    expect(aidsInWords(aids, false, false, "a1")).toBe("");
  });
});

describe("whose piece is on a square", () => {
  const fen = "r1bq1rk1/pp2bppp/2n1pn2/2pp4/3P1B2/2PBPN2/PP1N1PPP/R2QK2R w KQ - 4 8";

  it("is White's for a capital letter and Black's for a small one", () => {
    expect(sideAt(fen, "f3")).toBe("white");
    expect(sideAt(fen, "a1")).toBe("white");
    expect(sideAt(fen, "h1")).toBe("white");
    expect(sideAt(fen, "f6")).toBe("black");
    expect(sideAt(fen, "a8")).toBe("black");
    expect(sideAt(fen, "g8")).toBe("black");
  });

  it("is nobody's on an empty square", () => {
    for (const square of ["e5", "b1", "h8", "a3", "g1"]) expect(sideAt(fen, square), square).toBeNull();
  });

  it("is nobody's for what is not a square, or not a position", () => {
    expect(sideAt(fen, "i9")).toBeNull();
    expect(sideAt(fen, "")).toBeNull();
    expect(sideAt("8/8", "a1")).toBeNull();
  });
});

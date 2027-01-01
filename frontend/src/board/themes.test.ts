import { expect, test } from "vitest";
import {
  BOARD_THEMES,
  boardTheme,
  contrast,
  CUSTOM,
  isColour,
  MARK_COLOURS,
  readBoardTheme,
  readCustom,
  toHex,
  toHsv,
  USUAL_THEME,
} from "./themes";

test("the usual theme is brown, and every theme has its own id and name", () => {
  expect(USUAL_THEME.id).toBe("brown");
  expect(new Set(BOARD_THEMES.map((theme) => theme.id)).size).toBe(BOARD_THEMES.length);
  expect(new Set(BOARD_THEMES.map((theme) => theme.name)).size).toBe(BOARD_THEMES.length);
  for (const { light, dark } of BOARD_THEMES) {
    expect(light).toMatch(/^#[0-9a-f]{6}$/);
    expect(dark).toMatch(/^#[0-9a-f]{6}$/);
  }
});

test("what the browser remembered is a theme's id, or the usual one", () => {
  expect(readBoardTheme('"blue"')).toBe("blue");
  expect(readBoardTheme(null)).toBe("brown");
  expect(readBoardTheme('"neon"')).toBe("brown");
  expect(readBoardTheme("not json")).toBe("brown");
  expect(readBoardTheme("{}")).toBe("brown");
  expect(boardTheme("grey").name).toBe("Grey");
  expect(boardTheme(undefined)).toBe(USUAL_THEME);
});

test("contrast is 1 for one colour and 21 for black on white", () => {
  expect(contrast("#777777", "#777777")).toBe(1);
  expect(contrast("#000000", "#ffffff")).toBeCloseTo(21, 5);
  expect(contrast("#ffffff", "#000000")).toBeCloseTo(21, 5);
});

test("the two squares of a theme can be told apart", () => {
  for (const { id, light, dark } of BOARD_THEMES) {
    expect(contrast(light, dark), id).toBeGreaterThanOrEqual(2);
  }
});

test("a black piece stands out on every dark square", () => {
  for (const { id, dark } of BOARD_THEMES) expect(contrast("#000000", dark), id).toBeGreaterThanOrEqual(4.5);
});

test("no theme hides a mark more than the brown board does, but for White's blue on purple", () => {
  const worst = (mark: string, theme: { light: string; dark: string }) =>
    Math.min(contrast(mark, theme.light), contrast(mark, theme.dark));
  const marks = Object.entries(MARK_COLOURS);
  const brown = Math.min(...marks.map(([, mark]) => worst(mark, USUAL_THEME)));
  expect(brown).toBeGreaterThan(1.09);
  // The aids' blue (ADR 25) is as bright as the purple board's dark squares. Its hue tells it apart, and
  // brightness does not: a darker square or another blue would be needed to hold the rule everywhere.
  const under = BOARD_THEMES.flatMap((theme) =>
    marks.filter(([, mark]) => worst(mark, theme) < brown).map(([name]) => `${name} on ${theme.id}`),
  );
  expect(under).toEqual(["white on purple"]);
  expect(worst(MARK_COLOURS.white, BOARD_THEMES.find((theme) => theme.id === "purple")!)).toBeGreaterThan(1.03);
});

test("the custom theme is the player's pair, and brown until there is one", () => {
  const pair = { light: "#ffeedd", dark: "#334455" };
  expect(boardTheme(CUSTOM, pair)).toEqual({ id: "custom", name: "Custom", ...pair });
  expect(boardTheme(CUSTOM, null)).toBe(USUAL_THEME);
  expect(boardTheme("blue", pair).id).toBe("blue");
  expect(readBoardTheme('"custom"')).toBe("custom");
});

test("a remembered pair is used only when both are colours", () => {
  expect(readCustom('{"light":"#ffeedd","dark":"#334455"}')).toEqual({ light: "#ffeedd", dark: "#334455" });
  expect(readCustom('{"light":"#ffeedd","dark":"#334455","more":1}')).toEqual({ light: "#ffeedd", dark: "#334455" });
  expect(readCustom(null)).toBeNull();
  expect(readCustom("not json")).toBeNull();
  expect(readCustom('{"light":"#ffeedd"}')).toBeNull();
  expect(readCustom('{"light":"red","dark":"#334455"}')).toBeNull();
  expect(readCustom('{"light":"#FFEEDD","dark":"#334455"}')).toBeNull();
  expect(readCustom('{"light":"#ffeedd","dark":"url(x)"}')).toBeNull();
  expect(isColour("#abcdef")).toBe(true);
  expect(isColour("#abcde")).toBe(false);
  expect(isColour(7)).toBe(false);
});

test("the wheel's colours are the usual ones", () => {
  expect(toHex({ hue: 0, saturation: 1, value: 1 })).toBe("#ff0000");
  expect(toHex({ hue: 60, saturation: 1, value: 1 })).toBe("#ffff00");
  expect(toHex({ hue: 120, saturation: 1, value: 1 })).toBe("#00ff00");
  expect(toHex({ hue: 180, saturation: 1, value: 1 })).toBe("#00ffff");
  expect(toHex({ hue: 240, saturation: 1, value: 1 })).toBe("#0000ff");
  expect(toHex({ hue: 300, saturation: 1, value: 1 })).toBe("#ff00ff");
  expect(toHex({ hue: 360, saturation: 1, value: 1 })).toBe("#ff0000");
  expect(toHex({ hue: -60, saturation: 1, value: 1 })).toBe("#ff00ff");
  expect(toHex({ hue: 200, saturation: 0, value: 1 })).toBe("#ffffff");
  expect(toHex({ hue: 200, saturation: 1, value: 0 })).toBe("#000000");
  expect(toHex({ hue: 200, saturation: 0, value: 0.5 })).toBe("#808080");
  expect(toHex({ hue: 0, saturation: 2, value: 7 })).toBe("#ff0000");
});

test("a colour goes to the wheel and back unchanged", () => {
  for (const { light, dark } of BOARD_THEMES) {
    expect(toHex(toHsv(light))).toBe(light);
    expect(toHex(toHsv(dark))).toBe(dark);
  }
  for (const colour of ["#000000", "#ffffff", "#808080", "#123456", "#fedcba", "#00ff7f", "#7f00ff"]) {
    expect(toHex(toHsv(colour))).toBe(colour);
  }
  expect(toHsv("#808080")).toEqual({ hue: 0, saturation: 0, value: 128 / 255 });
  expect(toHsv("#0000ff")).toEqual({ hue: 240, saturation: 1, value: 1 });
});

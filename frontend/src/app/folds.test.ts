import { describe, expect, it } from "vitest";
import { FOLDS, FOLD_NAMES, readFolded, toggled } from "./folds";

describe("the rows that fold away", () => {
  it("folds nothing at a first visit", () => {
    expect(readFolded(null)).toEqual([]);
  });

  it("reads back what was folded, in the page's order", () => {
    expect(readFolded('["game","controls"]')).toEqual(["controls", "game"]);
  });

  it("folds nothing when what was saved cannot be read", () => {
    expect(readFolded("{")).toEqual([]);
    expect(readFolded('"controls"')).toEqual([]);
    expect(readFolded('{"controls":true}')).toEqual([]);
  });

  it("leaves out names it does not know", () => {
    expect(readFolded('["play","header",3]')).toEqual(["play"]);
  });

  it("folds a row that is open and opens one that is folded", () => {
    expect(toggled([], "play")).toEqual(["play"]);
    expect(toggled(["controls", "play"], "play")).toEqual(["controls"]);
    expect(toggled(["game"], "controls")).toEqual(["controls", "game"]);
  });

  it("names every row", () => {
    for (const name of FOLDS) expect(FOLD_NAMES[name]).not.toBe("");
  });
});

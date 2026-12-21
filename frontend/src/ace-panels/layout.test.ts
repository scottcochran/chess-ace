import { expect, it } from "vitest";
import { readLayout, setHeight, setShare, share, show, shownGroups, shownIn, USUAL, width } from "./layout";

it("hides a category once all its panels are hidden", () => {
  let layout = show(USUAL, ["checks", "captures"], false);
  expect(shownGroups(layout)).toEqual(["mpt", "cca", "tps", "pce"]);
  expect(shownIn(layout, "cca")).toEqual(["attacks"]);
  layout = show(layout, ["attacks"], false);
  expect(shownGroups(layout)).toEqual(["mpt", "tps", "pce"]);
  layout = show(layout, ["captures", "captures"], true);
  expect(shownIn(layout, "cca")).toEqual(["captures"]);
});

it("moves width between two neighbours only, within limits", () => {
  const layout = setShare(USUAL, "material", "position", 70);
  expect(width(layout, "material") + width(layout, "position")).toBeCloseTo(2);
  expect([share(layout, "material", "position"), width(layout, "time")]).toEqual([70, 1]);
  expect(share(setShare(layout, "material", "position", 5), "material", "position")).toBe(20);
  expect(setHeight(USUAL, "mpt", 5).heights.mpt).toBe(64);
});

it("survives any saved text", () => {
  const layout = setHeight(setShare(show(USUAL, ["time"], false), "plans", "tactics", 60), "tps", 300);
  expect(readLayout(JSON.stringify(layout))).toEqual(layout);
  for (const bad of [null, "", "{", "null", "3", "[]", '{"hidden":3,"widths":[1],"heights":null}']) {
    expect(readLayout(bad)).toEqual(USUAL);
  }
  const odd = '{"hidden":["time","x",1],"widths":{"time":-1,"x":1,"plans":"2"},"heights":{"mpt":9999}}';
  expect(readLayout(odd)).toEqual({ ...USUAL, hidden: ["time"] });
});

it("keeps the optional panels off until they are chosen", () => {
  expect(shownGroups(USUAL)).toEqual(["mpt", "cca", "tps", "pce"]);
  // A layout saved before the Reference panels existed.
  const old = readLayout('{"hidden":["time"],"widths":{},"heights":{}}');
  expect(shownIn(old, "ref")).toEqual([]);
  let layout = show(old, ["endgame", "time"], true);
  expect([shownIn(layout, "ref"), layout.hidden]).toEqual([["endgame"], []]);
  expect(shownGroups(layout)).toContain("ref");
  expect(readLayout(JSON.stringify(layout))).toEqual(layout);
  layout = show(layout, ["endgame", "checks"], false);
  expect([layout.extra, layout.hidden]).toEqual([[], ["checks"]]);
  expect(readLayout('{"hidden":["opening"],"extra":["opening","time","x"]}').extra).toEqual(["opening"]);
  expect(readLayout('{"hidden":["opening"],"extra":["opening","time","x"]}').hidden).toEqual([]);
});

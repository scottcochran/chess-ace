import { describe, expect, it } from "vitest";
import { ENTRIES, inUse, nextAfter, OFF, QUESTIONS, readChecklist, requiredFor } from "./checklist";

describe("checklist", () => {
  const some = { ...OFF, required: ["checks", "captures"] };

  it("has a question for every entry", () => {
    expect(Object.keys(QUESTIONS)).toEqual(ENTRIES);
  });

  it("requires nothing while it is off", () => {
    expect(inUse(OFF)).toEqual([]);
    expect(requiredFor(OFF, "white")).toEqual([]);
  });

  it("applies to the player's own turns only", () => {
    const mine = { ...some, myTurn: true, side: "black" as const };
    expect(requiredFor(mine, "black")).toEqual(["checks", "captures"]);
    expect(requiredFor(mine, "white")).toEqual([]);
  });

  it("applies to both sides on every ply", () => {
    const all = { ...some, everyPly: true };
    expect(requiredFor(all, "white")).toEqual(some.required);
    expect(requiredFor(all, "black")).toEqual(some.required);
  });

  it("finds the next unfinished entry, wrapping at the end", () => {
    expect(nextAfter("checks", ["material", "plans"])).toBe("plans");
    expect(nextAfter("strategies", ["material", "plans"])).toBe("material");
    expect(nextAfter("checks", [])).toBeUndefined();
  });

  it("reads back what was saved and ignores nonsense", () => {
    const mine = { ...some, myTurn: true, side: "black" as const };
    expect(readChecklist(JSON.stringify(mine))).toEqual(mine);
    expect(readChecklist(JSON.stringify({ ...some, required: [] })).required).toEqual([]);
    expect(readChecklist('{"myTurn":"yes","side":3,"required":["checks","x",1]}')).toEqual({
      ...OFF,
      required: ["checks"],
    });
    for (const bad of [null, "", "{", "7", "null"]) expect(readChecklist(bad)).toEqual(OFF);
  });
});

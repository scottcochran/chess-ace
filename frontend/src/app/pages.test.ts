import { describe, expect, it } from "vitest";
import { BOARD, FILES_PAGE, hashOf, placeOf, TAB_NAMES, tabAfter, TABS } from "./pages";

describe("the page an address names", () => {
  it("is the board when there is no address, or one it does not know", () => {
    expect(placeOf("")).toEqual(BOARD);
    expect(placeOf("#other")).toEqual(BOARD);
    expect(placeOf("#settingsx")).toEqual(BOARD);
  });

  it("is Load / Export at #files", () => {
    expect(placeOf("#files")).toEqual(FILES_PAGE);
  });

  it("is Settings at its first tab when no tab, or an unknown one, is named", () => {
    expect(placeOf("#settings")).toEqual({ page: "settings", tab: "view" });
    expect(placeOf("#settings/")).toEqual({ page: "settings", tab: "view" });
    expect(placeOf("#settings/keys")).toEqual({ page: "settings", tab: "view" });
  });

  it("reads back the address of every page and tab", () => {
    expect(hashOf(BOARD)).toBe("");
    expect(placeOf(hashOf(FILES_PAGE))).toEqual(FILES_PAGE);
    for (const tab of TABS) {
      expect(placeOf(hashOf({ page: "settings", tab }))).toEqual({ page: "settings", tab });
    }
  });

  it("names every tab", () => {
    expect(TABS.map((tab) => TAB_NAMES[tab])).toEqual(["View", "Panels", "Checklist", "AI"]);
  });
});

describe("the tab a key moves to", () => {
  it("goes to the next and the one before, round at the ends", () => {
    expect(tabAfter("view", "ArrowRight")).toBe("panels");
    expect(tabAfter("ai", "ArrowRight")).toBe("view");
    expect(tabAfter("view", "ArrowLeft")).toBe("ai");
    expect(tabAfter("checklist", "ArrowLeft")).toBe("panels");
  });

  it("goes to the first and the last", () => {
    expect(tabAfter("checklist", "Home")).toBe("view");
    expect(tabAfter("panels", "End")).toBe("ai");
  });

  it("leaves other keys alone", () => {
    expect(tabAfter("view", "Enter")).toBeNull();
  });
});

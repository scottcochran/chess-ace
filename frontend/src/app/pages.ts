/** Which page is on show, and which tab of Settings, as the address after the # says. */

export const TABS = ["view", "panels", "checklist", "ai"] as const;
export type Tab = (typeof TABS)[number];

export const TAB_NAMES: Record<Tab, string> = {
  view: "View",
  panels: "Panels",
  checklist: "Checklist",
  ai: "AI",
};

export type Place = { page: "board" } | { page: "files" } | { page: "settings"; tab: Tab };

export const BOARD: Place = { page: "board" };
export const FILES_PAGE: Place = { page: "files" };

const FILES = "#files";
const SETTINGS = "#settings";

/** The page an address names. Anything unknown is the board, and an unknown tab is the first. */
export function placeOf(hash: string): Place {
  if (hash === FILES) return FILES_PAGE;
  if (hash === SETTINGS || hash.startsWith(`${SETTINGS}/`)) {
    const named = hash.slice(SETTINGS.length + 1);
    return { page: "settings", tab: TABS.find((tab) => tab === named) ?? TABS[0] };
  }
  return BOARD;
}

/** The address of a page: nothing for the board. */
export function hashOf(place: Place): string {
  if (place.page === "files") return FILES;
  if (place.page === "settings") return `${SETTINGS}/${place.tab}`;
  return "";
}

/** The tab an arrow key, Home or End moves to from one tab, going round at the ends. */
export function tabAfter(tab: Tab, key: string): Tab | null {
  const at = TABS.indexOf(tab);
  if (key === "ArrowRight") return TABS[(at + 1) % TABS.length]!;
  if (key === "ArrowLeft") return TABS[(at + TABS.length - 1) % TABS.length]!;
  if (key === "Home") return TABS[0];
  if (key === "End") return TABS[TABS.length - 1]!;
  return null;
}

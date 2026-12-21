/** Which panels are shown, and how big. Nothing here knows about the page. */

import type { Group } from "./commentary";
import { GROUPS, OPTIONAL } from "./facts";

export interface Layout {
  hidden: string[];
  /** Optional panels that have been turned on. */
  extra: string[];
  /** Each panel's width, compared with the others in its row. The usual width is 1. */
  widths: Record<string, number>;
  /** Pixels. Missing rows have the usual height. */
  heights: Partial<Record<Group, number>>;
}

export const USUAL: Layout = { hidden: [], extra: [], widths: {}, heights: {} };
export const HEIGHT = { min: 64, usual: 160, max: 800 };
/** How much of two neighbours' shared width the left one can have, in percent. */
export const SHARE = { min: 20, usual: 50, max: 80 };

const PANELS: string[] = GROUPS.flatMap((group) => [...group.panels]);
const clamp = (value: number, { min, max }: { min: number; max: number }) =>
  Math.min(max, Math.max(min, value));

export function shownIn(layout: Layout, group: Group): string[] {
  const { panels } = GROUPS.find(({ id }) => id === group)!;
  return panels.filter((name) => isShown(layout, name));
}

export const isShown = ({ hidden, extra }: Layout, name: string) =>
  OPTIONAL.includes(name) ? extra.includes(name) : !hidden.includes(name);

/** The categories with at least one panel on show. */
export function shownGroups(layout: Layout): Group[] {
  return GROUPS.map(({ id }) => id).filter((id) => shownIn(layout, id).length > 0);
}

/** The categories that "Analyze position" asks for. A selected piece is asked about on its own. */
export const askedGroups = (layout: Layout): Group[] =>
  shownGroups(layout).filter((id) => id !== "pce");

export function show(layout: Layout, names: readonly string[], shown: boolean): Layout {
  const usual = names.filter((name) => !OPTIONAL.includes(name));
  const hidden = layout.hidden.filter((name) => !usual.includes(name));
  const extra = layout.extra.filter((name) => !names.includes(name));
  return {
    ...layout,
    hidden: shown ? hidden : [...hidden, ...usual],
    extra: shown ? [...extra, ...names.filter((name) => OPTIONAL.includes(name))] : extra,
  };
}

export const width = (layout: Layout, name: string) => layout.widths[name] ?? 1;

export function share(layout: Layout, left: string, right: string): number {
  return Math.round((100 * width(layout, left)) / (width(layout, left) + width(layout, right)));
}

/** Gives the left panel a share of the two panels' width. The rest of the row stays put. */
export function setShare(layout: Layout, left: string, right: string, percent: number): Layout {
  const both = width(layout, left) + width(layout, right);
  const part = (both * clamp(percent, SHARE)) / 100;
  return { ...layout, widths: { ...layout.widths, [left]: part, [right]: both - part } };
}

export function setHeight(layout: Layout, group: Group, pixels: number): Layout {
  return { ...layout, heights: { ...layout.heights, [group]: Math.round(clamp(pixels, HEIGHT)) } };
}

/** Reads a saved layout, ignoring anything that does not make sense. */
export function readLayout(saved: string | null): Layout {
  let data: Partial<Record<keyof Layout, unknown>> | null;
  try {
    data = JSON.parse(saved ?? "null");
  } catch {
    return USUAL;
  }
  if (!data || typeof data !== "object") return USUAL;
  const numbers = (from: unknown, names: string[], range: { min: number; max: number }) =>
    Object.fromEntries(
      Object.entries(from && typeof from === "object" ? from : {}).filter(
        ([name, value]) =>
          names.includes(name) &&
          typeof value === "number" &&
          value >= range.min &&
          value <= range.max,
      ),
    );
  return {
    hidden: Array.isArray(data.hidden)
      ? PANELS.filter((n) => (data.hidden as unknown[]).includes(n) && !OPTIONAL.includes(n))
      : [],
    extra: Array.isArray(data.extra)
      ? OPTIONAL.filter((n) => (data.extra as unknown[]).includes(n))
      : [],
    widths: numbers(data.widths, PANELS, { min: 0.05, max: 3 }),
    heights: numbers(
      data.heights,
      GROUPS.map(({ id }) => id),
      HEIGHT,
    ),
  };
}

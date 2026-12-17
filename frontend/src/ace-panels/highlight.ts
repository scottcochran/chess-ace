/** What a panel points at, as plain squares and arrows that any board can draw. */

import type { Results } from "./commentary";
import type { Fact } from "./facts";

export interface Highlight {
  squares: string[];
  arrows: [string, string][];
}

export interface Pointed {
  panel: string;
  /** One fact in the panel, or the whole panel if missing. */
  fact?: string;
}

/** A fact's own marks, else the squares the tutor chose, else those of every fact in the panel. */
export function highlightFor(
  pointed: Pointed | null,
  panels: Record<string, Fact[]>,
  results: Results,
): Highlight | null {
  if (!pointed) return null;
  const facts = panels[pointed.panel] ?? [];
  const one = facts.find((fact) => fact.id === pointed.fact);
  if (one) return marks([one]);
  const chosen = results[pointed.panel]?.section?.squares ?? [];
  return chosen.length ? { squares: chosen, arrows: [] } : marks(facts);
}

/** Each mark once, however many facts share it. Null if there are none. */
export function marks(facts: Fact[]): Highlight | null {
  const squares = [...new Set(facts.flatMap((fact) => fact.squares))];
  const arrows = [
    ...new Map(facts.flatMap((fact) => fact.arrows).map((arrow) => [arrow.join(""), arrow])).values(),
  ];
  return squares.length || arrows.length ? { squares, arrows } : null;
}

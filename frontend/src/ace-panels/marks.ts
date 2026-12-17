/** Squares and arrows, and who put them there. Any board can draw them. */

import type { Results } from "./commentary";
import type { Fact } from "./facts";

export type Source = "player" | "facts" | "tutor";

export interface Mark {
  orig: string;
  /** Missing for a square. */
  dest: string | null;
  source: Source;
}

/** The marks kept on one position, until the user clears them or loads another game. */
export interface Kept {
  player: Mark[];
  /** Facts the user clicked, by their text, because IDs change when the engine's facts arrive. */
  pinned: Record<string, Mark[]>;
  /** The drawing from one chat reply. */
  tutor: { entry: number; marks: Mark[] } | null;
}

export const NOTHING_KEPT: Kept = { player: [], pinned: {}, tutor: null };

export interface Pointed {
  panel: string;
  /** One fact in the panel, or the whole panel if missing. */
  fact?: string;
}

/** The most marks the backend accepts with a question. */
export const MAX_SENT = 20;

export const sameMark = (a: Mark, b: Mark) => a.orig === b.orig && a.dest === b.dest;

export function unique(marks: Mark[]): Mark[] {
  return marks.filter((mark, index) => marks.findIndex((other) => sameMark(mark, other)) === index);
}

export function marksOf(facts: Pick<Fact, "squares" | "arrows">[]): Mark[] {
  return unique(
    facts.flatMap(({ squares, arrows }) => [
      ...squares.map((orig): Mark => ({ orig, dest: null, source: "facts" })),
      ...arrows.map(([orig, dest]): Mark => ({ orig, dest, source: "facts" })),
    ]),
  );
}

/** A fact's own marks, else the squares the tutor chose, else those of every fact in the panel. */
export function pointedMarks(
  pointed: Pointed | null,
  panels: Record<string, Fact[]>,
  results: Results,
): Mark[] {
  if (!pointed) return [];
  const facts = panels[pointed.panel] ?? [];
  const one = facts.find((fact) => fact.id === pointed.fact);
  if (one) return marksOf([one]);
  const chosen = results[pointed.panel]?.section?.squares ?? [];
  return chosen.length
    ? chosen.map((orig) => ({ orig, dest: null, source: "tutor" }))
    : marksOf(facts);
}

/** Everything kept on a position: the player's marks first, so they are never the ones cut. */
export function allKept({ player, pinned, tutor }: Kept, appMarks: boolean): Mark[] {
  if (!appMarks) return player;
  return unique([...player, ...Object.values(pinned).flat(), ...(tutor?.marks ?? [])]);
}

/** Such as "your arrow b5–c6, fact square e5". */
export function inWords(marks: Mark[]): string {
  const owner = { player: "your", facts: "fact", tutor: "tutor's" };
  return marks
    .map(({ orig, dest, source }) =>
      dest ? `${owner[source]} arrow ${orig}–${dest}` : `${owner[source]} square ${orig}`,
    )
    .join(", ");
}

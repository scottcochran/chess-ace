/** Which entries the player must look at before moving on. Nothing here knows about the page. */

import { GROUPS } from "./facts";

export interface Checklist {
  /** Required when the player's own side is to move. */
  myTurn: boolean;
  /** Required for both sides, which includes the player's own turns. */
  everyPly: boolean;
  side: "white" | "black";
  required: string[];
}

/** What the player has done on one position. */
export interface Progress {
  done: string[];
  skipped: boolean;
}

export const ENTRIES: string[] = GROUPS.flatMap((group) => [...group.panels]);
export const OFF: Checklist = { myTurn: false, everyPly: false, side: "white", required: ENTRIES };
export const NOT_STARTED: Progress = { done: [], skipped: false };

export const QUESTIONS: Record<string, string> = {
  material: "Who has more material, and which pieces differ?",
  position: "Who has more space, and whose king is safer?",
  time: "Who is ahead in development, and who has the initiative?",
  checks: "What checks does each side have?",
  captures: "What can be captured, and who gains from it?",
  attacks: "What is attacked or undefended, and what is the threat?",
  tactics: "Is there a pin, fork, skewer or discovery?",
  plans: "What would you do with three free moves?",
  strategies: "What matters in the long run here?",
};

/** The entries required on some positions, or none if the checklist is off. */
export const inUse = ({ myTurn, everyPly, required }: Checklist): string[] =>
  myTurn || everyPly ? required : [];

/** The entries required with this side to move. */
export const requiredFor = (checklist: Checklist, turn: "white" | "black"): string[] =>
  checklist.everyPly || turn === checklist.side ? inUse(checklist) : [];

/** The next unfinished entry after this one, starting again from the top if needed. */
export function nextAfter(name: string, left: string[]): string | undefined {
  const at = ENTRIES.indexOf(name);
  return left.find((other) => ENTRIES.indexOf(other) > at) ?? left[0];
}

/** Reads saved settings, ignoring anything that does not make sense. */
export function readChecklist(saved: string | null): Checklist {
  let data: Partial<Record<keyof Checklist, unknown>> | null;
  try {
    data = JSON.parse(saved ?? "null");
  } catch {
    return OFF;
  }
  if (!data || typeof data !== "object") return OFF;
  const { required } = data;
  return {
    myTurn: data.myTurn === true,
    everyPly: data.everyPly === true,
    side: data.side === "black" ? "black" : "white",
    required: Array.isArray(required) ? ENTRIES.filter((name) => required.includes(name)) : ENTRIES,
  };
}

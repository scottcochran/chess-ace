/** Facts as the backend sends them. Nothing here knows about the board. */

export interface Fact {
  id: string;
  text: string;
  squares: string[];
  arrows: [string, string][];
  /** For a selected piece's facts: material, tactical, positional or engine. */
  kind?: string;
}

export interface FactSheet {
  /** The nine ACE panels, and the reference panels that were asked for. */
  panels: Record<string, Fact[]>;
  /** An exact endgame result exists, but only Lichess has it and it may not be asked yet. */
  ask_tablebase?: boolean;
  engine: "ready" | "pending" | "unavailable";
  engine_message: string | null;
}

export const GROUPS = [
  { id: "mpt", name: "Assess", panels: ["material", "position", "time"] },
  { id: "cca", name: "Calculate", panels: ["checks", "captures", "attacks"] },
  { id: "tps", name: "Evaluate", panels: ["tactics", "plans", "strategies"] },
  { id: "ref", name: "Reference", panels: ["opening", "tabiya", "endgame"] },
  { id: "pce", name: "Piece", panels: ["piece"] },
] as const;

/** The ACE checklist. The Reference panels are optional, and hidden until chosen. */
export const CORE = GROUPS.filter((group) => group.id !== "ref" && group.id !== "pce");
export const OPTIONAL: readonly string[] = GROUPS.find((group) => group.id === "ref")!.panels;

/** The optional parts of a position's facts. */
export interface Extras {
  /** The reference panels on show. */
  cards: string[];
  /** Whether endgame positions may be sent to Lichess's tablebase. */
  online: boolean;
  /** The square of the selected piece, to describe it (ADR 22). */
  piece?: string | null;
}

export const NO_EXTRAS: Extras = { cards: [], online: false };

export const title = (name: string) => name[0]!.toUpperCase() + name.slice(1);

const REMEMBERED = 200;
const ENGINE_DELAY_MS = 250;

export type LoadFacts = (
  fen: string,
  history: string[],
  engine: boolean,
  signal: AbortSignal,
  extras: Extras,
) => Promise<FactSheet>;

/** Loads facts for one position at a time, showing rule-based facts first. */
export class FactLoader {
  private readonly known = new Map<string, FactSheet>();
  private current: AbortController | null = null;

  constructor(private readonly load: LoadFacts) {}

  /** Calls `show` up to twice: with facts found by rule, then with the engine's. */
  async open(
    fen: string,
    history: string[],
    show: (sheet: FactSheet) => void,
    fail: (error: unknown) => void,
    extras: Extras = NO_EXTRAS,
  ): Promise<void> {
    this.cancel();
    const key = [fen, extras.online, extras.piece ?? "", ...extras.cards, ...history].join("|");
    const known = this.known.get(key);
    if (known) {
      show(known);
      return;
    }
    const controller = new AbortController();
    this.current = controller;
    const { signal } = controller;
    try {
      // The history costs nothing here, and the opening's name depends on it.
      const quick = await this.load(fen, history, false, signal, extras);
      if (signal.aborted) return;
      show(quick);
      // Stepping quickly through a game should not start a search for every move.
      await new Promise((resolve) => setTimeout(resolve, ENGINE_DELAY_MS));
      if (signal.aborted) return;
      const full = await this.load(fen, history, true, signal, extras);
      if (signal.aborted) return;
      if (full.engine === "ready") this.remember(key, full);
      show(full);
    } catch (error) {
      if (!signal.aborted) fail(error);
    }
  }

  cancel() {
    this.current?.abort();
    this.current = null;
  }

  private remember(key: string, sheet: FactSheet) {
    this.known.set(key, sheet);
    if (this.known.size > REMEMBERED) this.known.delete(this.known.keys().next().value!);
  }
}

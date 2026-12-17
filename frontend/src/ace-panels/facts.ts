/** Facts as the backend sends them. Nothing here knows about the board. */

export interface Fact {
  id: string;
  text: string;
  squares: string[];
  arrows: [string, string][];
}

export interface FactSheet {
  panels: Record<string, Fact[]>;
  engine: "ready" | "pending" | "unavailable";
  engine_message: string | null;
}

export const GROUPS = [
  { id: "mpt", name: "Assess", panels: ["material", "position", "time"] },
  { id: "cca", name: "Calculate", panels: ["checks", "captures", "attacks"] },
  { id: "tps", name: "Evaluate", panels: ["tactics", "plans", "strategies"] },
] as const;

export const title = (name: string) => name[0]!.toUpperCase() + name.slice(1);

const REMEMBERED = 200;
const ENGINE_DELAY_MS = 250;

export type LoadFacts = (
  fen: string,
  history: string[],
  engine: boolean,
  signal: AbortSignal,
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
  ): Promise<void> {
    this.cancel();
    const key = [fen, ...history].join("|");
    const known = this.known.get(key);
    if (known) {
      show(known);
      return;
    }
    const controller = new AbortController();
    this.current = controller;
    const { signal } = controller;
    try {
      const quick = await this.load(fen, [], false, signal);
      if (signal.aborted) return;
      show(quick);
      // Stepping quickly through a game should not start a search for every move.
      await new Promise((resolve) => setTimeout(resolve, ENGINE_DELAY_MS));
      if (signal.aborted) return;
      const full = await this.load(fen, history, true, signal);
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

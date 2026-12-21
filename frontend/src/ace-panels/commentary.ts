/** AI commentary as the backend sends it. Nothing here knows about the board. */

import { type Extras, GROUPS, NO_EXTRAS } from "./facts";

export interface Section {
  summary: string;
  points: { text: string; facts: string[] }[];
  lines: string[][];
  squares: string[];
}

export interface PanelResult {
  section: Section | null;
  /** The model call failed. Asking again may help. */
  error: string | null;
  /** The policy's reasons for blocking the commentary. */
  denied: string[] | null;
  /** The panel has nothing to explain here, so no model was asked. */
  idle?: boolean;
}

export type Results = Record<string, PanelResult>;
export type Group = "mpt" | "cca" | "tps" | "ref" | "pce";

/** The ACE checklist's groups. The Reference group runs only when it is asked for. */
export const ALL_GROUPS: Group[] = ["mpt", "cca", "tps"];

/** What is known about one position so far. */
export interface Commentary {
  results: Results;
  running: Group[];
  error: string | null;
}

/** Which of these groups were never tried. After a failure none are due: only the user repeats it. */
export function groupsDue({ results, running, error }: Commentary, wanted: Group[]): Group[] {
  if (error) return [];
  return GROUPS.filter(
    ({ id, panels }) =>
      wanted.includes(id) && !running.includes(id) && !panels.some((name) => results[name]),
  ).map(({ id }) => id);
}

export const NOTHING: Commentary = { results: {}, running: [], error: null };

/** Reads the backend's event stream, handing over each group's results as they arrive. */
export async function readEvents(
  body: ReadableStream<Uint8Array<ArrayBuffer>>,
  receive: (results: Results) => void,
): Promise<void> {
  const reader = body.pipeThrough(new TextDecoderStream()).getReader();
  let waiting = "";
  for (;;) {
    const { done, value } = await reader.read();
    if (done) throw new Error("The analysis was cut off. Try again.");
    waiting += value;
    const events = waiting.split("\n\n");
    waiting = events.pop()!;
    for (const event of events) {
      const lines = event.split("\n");
      const name = lines.find((line) => line.startsWith("event: "))?.slice(7);
      const data = lines.find((line) => line.startsWith("data: "))?.slice(6) ?? "null";
      if (name === "done") return;
      if (name === "failed") throw new Error(JSON.parse(data));
      receive(JSON.parse(data));
    }
  }
}

export type Analyze = (
  fen: string,
  history: string[],
  groups: Group[],
  refresh: boolean,
  receive: (results: Results) => void,
  extras: Extras,
) => Promise<void>;

/**
 * Keeps commentary by position. An analysis carries on when the user moves
 * away, because it is already being paid for, and is there when they return.
 */
export class Commentator {
  private entries = new Map<string, Commentary>();

  constructor(
    private readonly analyze: Analyze,
    private readonly changed: () => void,
  ) {}

  /** `tag` keeps commentary about one thing in a position apart, such as a selected piece. */
  static key(fen: string, history: string[], tag = ""): string {
    return [fen, ...history, ...(tag ? [`#${tag}`] : [])].join("|");
  }

  get(key: string): Commentary {
    return this.entries.get(key) ?? NOTHING;
  }

  async run(
    fen: string,
    history: string[],
    groups = ALL_GROUPS,
    refresh = false,
    extras: Extras = NO_EXTRAS,
    tag = "",
  ): Promise<void> {
    const key = Commentator.key(fen, history, tag);
    const entries = this.entries;
    const wanted = groups.filter((group) => !this.get(key).running.includes(group));
    if (!wanted.length) return;
    const update = (change: (now: Commentary) => Partial<Commentary>) => {
      const now = entries.get(key) ?? NOTHING;
      entries.set(key, { ...now, ...change(now) });
      this.changed();
    };
    update((now) => ({ running: [...now.running, ...wanted], error: null }));
    try {
      await this.analyze(
        fen,
        history,
        wanted,
        refresh,
        (results) => update((now) => ({ results: { ...now.results, ...results } })),
        extras,
      );
    } catch (error) {
      update(() => ({ error: error instanceof Error ? error.message : String(error) }));
    } finally {
      update((now) => ({ running: now.running.filter((group) => !wanted.includes(group)) }));
    }
  }

  /** Whether anything is being written, for any position. */
  get busy(): boolean {
    return [...this.entries.values()].some((entry) => entry.running.length > 0);
  }

  /** Forgets everything, such as after switching to another model. */
  clear() {
    this.entries = new Map();
    this.changed();
  }
}

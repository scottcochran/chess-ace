/** The backend's log, printed in the browser's developer console (ADR 18). */

export interface LogLine {
  id: number;
  time: string;
  level: string;
  request: string;
  logger: string;
  message: string;
  /** Logged before this page began to read. */
  earlier?: boolean;
}

export const LOG_ADDRESS = "/api/v1/logs";

type Method = "error" | "warn" | "info" | "debug";
export type Output = Pick<Console, Method>;

/** The console method for a level, so that the browser's own level filter works. */
export function methodFor(level: string): Method {
  if (level === "ERROR" || level === "CRITICAL") return "error";
  if (level === "WARNING") return "warn";
  if (level === "INFO") return "info";
  return "debug";
}

/** One line as the terminal shows it, after the word "ace". */
export function textOf(line: LogLine): string {
  return `ace ${line.time} ${line.level.padEnd(7)} ${line.request} ${line.logger}: ${line.message}`;
}

/** The part of the browser's EventSource that is used here. */
export interface Source {
  onopen: ((event: Event) => void) | null;
  onerror: ((event: Event) => void) | null;
  onmessage: ((event: MessageEvent) => void) | null;
  addEventListener(type: string, listener: (event: MessageEvent) => void): void;
  close(): void;
}

/**
 * Print each line the backend logs until the returned function is called.
 * The browser reconnects by itself, and the backend then sends only the lines not yet seen.
 */
export function follow(open: () => Source, out: Output): () => void {
  const source = open();
  let broken = false;
  source.onopen = () => {
    out.info(
      broken
        ? "ace: reading the backend's log again."
        : "ace: showing the backend's log. Turn it off under Settings.",
    );
    broken = false;
  };
  source.onerror = () => {
    if (!broken) out.warn("ace: the backend's log can't be read. Trying again.");
    broken = true;
  };
  source.onmessage = (event) => {
    let line: LogLine;
    try {
      line = JSON.parse(event.data) as LogLine;
    } catch {
      return;
    }
    out[methodFor(line.level)](textOf(line));
  };
  source.addEventListener("dropped", (event) => {
    out.warn(`ace: ${event.data} log lines were left out, because they came too fast to read.`);
  });
  return () => source.close();
}

import { expect, it, vi } from "vitest";
import { follow, type LogLine, methodFor, type Source, textOf } from "./backendLog";

const line = (changes: Partial<LogLine> = {}): LogLine => ({
  id: 1,
  time: "21:35:10",
  level: "INFO",
  request: "72311c",
  logger: "ace.policy.guard",
  message: "policy material/pre: allow (0.4 ms)",
  ...changes,
});

it.each([
  ["ERROR", "error"],
  ["WARNING", "warn"],
  ["INFO", "info"],
  ["DEBUG", "debug"],
  ["TRACE", "debug"],
  ["SOMETHING", "debug"],
])("prints %s with console.%s", (level, method) => {
  expect(methodFor(level)).toBe(method);
});

it("writes a line as the terminal shows it, after the word ace", () => {
  expect(textOf(line())).toBe(
    "ace 21:35:10 INFO    72311c ace.policy.guard: policy material/pre: allow (0.4 ms)",
  );
  expect(textOf(line({ level: "WARNING", request: "-" }))).toContain("WARNING - ace.policy");
});

function fake() {
  const listeners: Record<string, (event: MessageEvent) => void> = {};
  const source: Source & { closed: boolean } = {
    onopen: null,
    onerror: null,
    onmessage: null,
    closed: false,
    addEventListener: (type, listener) => {
      listeners[type] = listener;
    },
    close: () => {
      source.closed = true;
    },
  };
  const out = { error: vi.fn(), warn: vi.fn(), info: vi.fn(), debug: vi.fn() };
  const message = (data: string) => ({ data }) as MessageEvent;
  return { source, out, listeners, message };
}

it("prints each line by its level and stops when asked", () => {
  const { source, out, message } = fake();
  const stop = follow(() => source, out);
  source.onmessage!(message(JSON.stringify(line())));
  source.onmessage!(message(JSON.stringify(line({ level: "TRACE", message: "whole input" }))));
  source.onmessage!(message(JSON.stringify(line({ level: "ERROR", message: "lost" }))));
  source.onmessage!(message("not json"));
  expect(out.info).toHaveBeenCalledWith(textOf(line()));
  expect(out.debug).toHaveBeenCalledWith(expect.stringContaining("TRACE   72311c"));
  expect(out.error).toHaveBeenCalledTimes(1);
  expect(source.closed).toBe(false);
  stop();
  expect(source.closed).toBe(true);
});

it("says once that the log can't be read, and when it can again", () => {
  const { source, out } = fake();
  follow(() => source, out);
  source.onopen!(new Event("open"));
  source.onerror!(new Event("error"));
  source.onerror!(new Event("error"));
  source.onopen!(new Event("open"));
  expect(out.warn).toHaveBeenCalledTimes(1);
  expect(out.info.mock.calls.map(([text]) => text)).toEqual([
    "ace: showing the backend's log. Turn it off under Settings.",
    "ace: reading the backend's log again.",
  ]);
});

it("says how many lines were left out", () => {
  const { source, out, listeners, message } = fake();
  follow(() => source, out);
  listeners.dropped!(message("7"));
  expect(out.warn).toHaveBeenCalledWith(expect.stringContaining("7 log lines were left out"));
});

import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { FactLoader, type FactSheet } from "./facts";

const sheet = (engine: FactSheet["engine"]): FactSheet => ({
  panels: {},
  engine,
  engine_message: null,
});

beforeEach(() => void vi.useFakeTimers());
afterEach(() => void vi.useRealTimers());

function setup(engine: FactSheet["engine"] = "ready") {
  const load = vi.fn(async (_fen: string, _history: string[], full: boolean) =>
    sheet(full ? engine : "pending"),
  );
  const shown: string[] = [];
  const show = (s: FactSheet) => shown.push(s.engine);
  const fail = vi.fn();
  return { loader: new FactLoader(load), load, shown, show, fail };
}

it("shows rule-based facts, then the engine's, then remembers them", async () => {
  const { loader, load, shown, show, fail } = setup();
  void loader.open("a", ["b"], show, fail);
  await vi.runAllTimersAsync();
  expect(shown).toEqual(["pending", "ready"]);
  await loader.open("a", ["b"], show, fail);
  expect(shown).toEqual(["pending", "ready", "ready"]);
  expect(load).toHaveBeenCalledTimes(2);
});

it("starts no search for positions passed over quickly", async () => {
  const { loader, load, show, fail } = setup();
  for (const fen of ["a", "b", "c"]) {
    void loader.open(fen, [], show, fail);
    await vi.advanceTimersByTimeAsync(50);
  }
  await vi.runAllTimersAsync();
  const searched = load.mock.calls.filter(([, , full]) => full).map(([fen]) => fen);
  expect(searched).toEqual(["c"]);
  expect(fail).not.toHaveBeenCalled();
});

it("tries again after the engine was unavailable", async () => {
  const { loader, load, show, fail } = setup("unavailable");
  for (let i = 0; i < 2; i++) {
    void loader.open("a", [], show, fail);
    await vi.runAllTimersAsync();
  }
  expect(load).toHaveBeenCalledTimes(4);
});

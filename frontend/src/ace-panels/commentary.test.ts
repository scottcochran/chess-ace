import { expect, it, vi } from "vitest";
import { type Analyze, Commentator, readEvents, type Results, groupsDue, ALL_GROUPS } from "./commentary";

const result = (summary: string) => ({
  section: { summary, points: [], lines: [], squares: [] },
  error: null,
  denied: null,
});

function stream(...chunks: string[]): ReadableStream<Uint8Array<ArrayBuffer>> {
  return new Response(chunks.join("")).body!.pipeThrough(
    new TransformStream({
      transform(bytes, controller) {
        // Split everywhere, even inside characters.
        for (const byte of bytes) controller.enqueue(new Uint8Array([byte]));
      },
    }),
  );
}

it("reads events however the bytes arrive", async () => {
  const seen: Results[] = [];
  const data = JSON.stringify({ time: result("Zugzwang – très bien") });
  await readEvents(stream(`data: ${data}\n\n`, "event: done\ndata: {}\n\n"), (r) => seen.push(r));
  expect(seen).toEqual([{ time: result("Zugzwang – très bien") }]);
});

it("reports a failure and a cut-off stream", async () => {
  const none = () => {};
  await expect(readEvents(stream('event: failed\ndata: "Oh no."\n\n'), none)).rejects.toThrow("Oh no.");
  await expect(readEvents(stream('data: {}\n\n'), none)).rejects.toThrow("cut off");
});

it("keeps commentary for a position the user has left", async () => {
  let finish = () => {};
  const analyze: Analyze = async (_fen, _history, _groups, _refresh, receive) => {
    await new Promise<void>((resolve) => (finish = resolve));
    receive({ time: result("Done") });
  };
  const commentator = new Commentator(analyze, () => {});
  const work = commentator.run("a", []);
  expect(commentator.get("a").running).toHaveLength(3);
  expect(commentator.get("b").running).toHaveLength(0);
  finish();
  await work;
  expect(commentator.get("a")).toMatchObject({ running: [], results: { time: result("Done") } });
});

it("does not pay twice for a group that is already running", async () => {
  const analyze = vi.fn<Analyze>(() => new Promise(() => {}));
  const commentator = new Commentator(analyze, () => {});
  void commentator.run("a", [], ["mpt"]);
  void commentator.run("a", []);
  void commentator.run("a", []);
  expect(analyze.mock.calls.map(([, , groups]) => groups)).toEqual([["mpt"], ["cca", "tps"]]);
});

it("drops late results from before a clear, and shows errors", async () => {
  let fail = (_: Error) => {};
  const commentator = new Commentator(
    () => new Promise((_, reject) => (fail = reject)),
    () => {},
  );
  const old = commentator.run("a", []);
  commentator.clear();
  fail(new Error("Late"));
  await old;
  expect(commentator.get("a").error).toBeNull();
  const work = commentator.run("a", []);
  fail(new Error("No key"));
  await work;
  expect(commentator.get("a")).toMatchObject({ running: [], error: "No key" });
});

it("analyzes automatically only where nothing was tried", async () => {
  let fail = (_: Error) => {};
  const commentator = new Commentator(
    () => new Promise((_, reject) => (fail = reject)),
    () => {},
  );
  expect(groupsDue(commentator.get("a"), ["mpt", "tps"])).toEqual(["mpt", "tps"]);
  const work = commentator.run("a", []);
  expect([commentator.busy, groupsDue(commentator.get("a"), ALL_GROUPS)]).toEqual([true, []]);
  fail(new Error("Limit reached."));
  await work;
  expect([commentator.busy, groupsDue(commentator.get("a"), ALL_GROUPS)]).toEqual([false, []]);
  const some = { results: { time: result("Done") }, running: ["cca" as const], error: null };
  expect(groupsDue(some, ALL_GROUPS)).toEqual(["tps"]);
});

it("does not ask again for a group whose panels had nothing to explain", () => {
  const idle = { section: null, error: null, denied: null, idle: true };
  const commentary = { results: { endgame: idle }, running: [], error: null };
  expect(groupsDue(commentary, ["mpt", "ref"])).toEqual(["mpt"]);
  expect(ALL_GROUPS).not.toContain("ref");
});

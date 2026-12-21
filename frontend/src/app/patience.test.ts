import { expect, test } from "vitest";
import { MAX_TRIES, MAX_WAIT_SECONDS, patiently, sleep, waitFor } from "./patience";

const answer = (status: number, retryAfter?: string) => ({
  status,
  headers: { get: (name: string) => (name === "Retry-After" ? (retryAfter ?? null) : null) },
});

test("only a 429 that says how long to wait is waited for", () => {
  expect(waitFor(answer(429, "15"))).toBe(15);
  expect(waitFor(answer(429))).toBeNull();
  expect(waitFor(answer(429, "soon"))).toBeNull();
  expect(waitFor(answer(429, "0"))).toBeNull();
  expect(waitFor(answer(200, "15"))).toBeNull();
  expect(waitFor(answer(503, "15"))).toBeNull();
  expect(waitFor(answer(429, "900"))).toBe(MAX_WAIT_SECONDS);
});

test("a refused request is sent again after the wait it was told", async () => {
  const answers = [answer(429, "15"), answer(200)];
  const waits: number[] = [];
  const got = await patiently(
    async () => answers.shift()!,
    undefined,
    async (seconds) => void waits.push(seconds),
  );
  expect(got.status).toBe(200);
  expect(waits).toEqual([15]);
});

test("an answer that is not a limit comes back at once", async () => {
  let sent = 0;
  const got = await patiently(
    async () => (sent++, answer(500)),
    undefined,
    async () => {
      throw new Error("waited");
    },
  );
  expect([got.status, sent]).toEqual([500, 1]);
});

test("it gives up after the most tries, with the last refusal", async () => {
  let sent = 0;
  const waits: number[] = [];
  const got = await patiently(
    async () => (sent++, answer(429, "2")),
    undefined,
    async (seconds) => void waits.push(seconds),
  );
  expect(got.status).toBe(429);
  expect(sent).toBe(MAX_TRIES);
  expect(waits).toHaveLength(MAX_TRIES - 1);
});

test("an abort ends the wait", async () => {
  const stop = new AbortController();
  const waiting = sleep(60, stop.signal);
  stop.abort(new Error("stopped"));
  await expect(waiting).rejects.toThrow("stopped");
  await expect(sleep(60, stop.signal)).rejects.toThrow("stopped");
});

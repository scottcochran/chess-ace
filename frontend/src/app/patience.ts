/** Waiting for a hosted copy's limit to pass, instead of failing (ADR 21, Limits). */

/** How often a request is sent at most, the first time included. */
export const MAX_TRIES = 3;
/** The backend counts requests in a window of a minute, so no wait is longer. */
export const MAX_WAIT_SECONDS = 60;

/** The seconds a refused request is told to wait, or null when it was not refused for being over a limit. */
export function waitFor(response: { status: number; headers: { get(name: string): string | null } }): number | null {
  if (response.status !== 429) return null;
  const seconds = Number(response.headers.get("Retry-After"));
  return Number.isFinite(seconds) && seconds > 0 ? Math.min(seconds, MAX_WAIT_SECONDS) : null;
}

/** Wait, and stop waiting with the signal's reason when it aborts. */
export function sleep(seconds: number, signal?: AbortSignal): Promise<void> {
  return new Promise((resolve, reject) => {
    if (signal?.aborted) return reject(signal.reason);
    const stop = () => {
      clearTimeout(timer);
      reject(signal!.reason);
    };
    const timer = setTimeout(() => {
      signal?.removeEventListener("abort", stop);
      resolve();
    }, seconds * 1000);
    signal?.addEventListener("abort", stop, { once: true });
  });
}

/**
 * Send a request, and when the backend says it is over a limit, wait as long as it says and send it again.
 * Gives the last answer back after ``MAX_TRIES``, whatever it is.
 */
export async function patiently<T extends Parameters<typeof waitFor>[0]>(
  send: () => Promise<T>,
  signal?: AbortSignal,
  pause: (seconds: number, signal?: AbortSignal) => Promise<void> = sleep,
): Promise<T> {
  for (let tried = 1; ; tried++) {
    const response = await send();
    const wait = waitFor(response);
    if (wait === null || tried >= MAX_TRIES) return response;
    await pause(wait, signal);
  }
}

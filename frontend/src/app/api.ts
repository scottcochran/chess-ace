import type { ChatReply, Turn } from "../ace-panels/conversation";
import { type Group, readEvents, type Results } from "../ace-panels/commentary";
import type { Mark } from "../ace-panels/marks";
import type { Extras, FactSheet } from "../ace-panels/facts";
import type { Aids } from "../board/aids";
import type { Evaluation } from "../board/evaluation";
import type { BotMove, Opponent } from "./bot";
import { patiently } from "./patience";
import { readVisitor, type Visitor } from "./session";
import type { Game, PlayedMove } from "./tree";

export interface Position {
  fen: string;
  turn: "white" | "black";
  check: boolean;
  dests: Record<string, string[]>;
  promotions: string[];
  outcome: string | null;
}

export interface GameSummary {
  index: number;
  white: string;
  black: string;
  result: string;
  event: string;
  date: string;
}

export interface LoadedGames {
  games: GameSummary[];
  selected: number | null;
  game: Game | null;
  warnings: string[];
}

export interface Provider {
  id: string;
  name: string;
  default_model: string;
  key_url: string;
  key_name: string;
  key_needed: boolean;
  models_url: string;
  cost: string;
  key_from: "env" | "screen" | null;
}

export interface Health {
  stockfish: boolean;
  /** Whether the bot opponent can use Stockfish. */
  bot_stockfish: boolean;
  policies: string | null;
}

export interface Settings {
  provider: string;
  model: string;
  ready: boolean;
  custom_url: string;
  providers: Provider[];
}

const signedOut = new Set<() => void>();

/** Be told when the backend refuses a request because nobody is signed in (ADR 21). */
export function onSignedOut(listener: () => void): () => void {
  signedOut.add(listener);
  return () => void signedOut.delete(listener);
}

/**
 * ``patient`` waits and asks again when a hosted copy says the user is over a limit. It is for requests that can
 * be sent twice without harm; a question or an analysis shows the refusal instead.
 */
async function request(path: string, body?: unknown, signal?: AbortSignal, patient = false): Promise<Response> {
  const send = async () => {
    try {
      return await fetch(`/api/v1${path}`, {
        method: body === undefined ? "GET" : "POST",
        headers: body === undefined ? {} : { "Content-Type": "application/json" },
        body: body === undefined ? undefined : JSON.stringify(body),
        signal,
      });
    } catch (error) {
      if (signal?.aborted) throw error;
      throw new Error("The backend isn't responding. Check that it is running.");
    }
  };
  const response = patient ? await patiently(send, signal) : await send();
  if (!response.ok) {
    if (response.status === 401) signedOut.forEach((listener) => listener());
    const data = await response.json().catch(() => null);
    throw new Error(
      typeof data?.detail === "string"
        ? data.detail
        : `The backend could not handle that (error ${response.status}). Check that it is running.`,
    );
  }
  return response;
}

async function post<T>(path: string, body: unknown, signal?: AbortSignal, patient = false): Promise<T> {
  return (await request(path, body, signal, patient)).json();
}

export const api = {
  position: (fen: string, signal?: AbortSignal) => post<Position>("/positions", { fen }, signal, true),
  aids: (fen: string, signal?: AbortSignal) => post<Aids>("/positions/aids", { fen }, signal, true),
  evaluation: (fen: string, signal?: AbortSignal) =>
    post<Evaluation>("/positions/evaluation", { fen }, signal, true),
  play: (fen: string, uci: string) => post<PlayedMove>("/positions/play", { fen, uci }, undefined, true),
  facts: (fen: string, history: string[], engine: boolean, signal: AbortSignal, extras: Extras) =>
    post<FactSheet>("/facts", { fen, history, engine, ...extras }, signal, true),
  analyze: async (
    fen: string,
    history: string[],
    groups: Group[],
    refresh: boolean,
    receive: (results: Results) => void,
    extras: Extras,
  ) => {
    const response = await request("/analysis", { fen, history, groups, refresh, ...extras });
    await readEvents(response.body!, receive);
  },
  ask: (
    fen: string,
    history: string[],
    question: string,
    turns: Turn[],
    marks: Mark[],
    extras: Extras,
  ) => post<ChatReply>("/chat", { fen, history, question, turns, marks, ...extras }),
  /** One move for a bot opponent. The backend holds no game, so each call stands alone. */
  botMove: (fen: string, history: string[], { kind, level }: Opponent, signal: AbortSignal) =>
    post<BotMove>("/bot/move", { fen, history, opponent: kind, level }, signal, true),
  health: async (): Promise<Health> => (await request("/health")).json(),
  /** Whether this is the local app or a hosted copy, and who is signed in. */
  visitor: async (): Promise<Visitor> => readVisitor(await (await request("/session")).json()),
  /** End the session on a hosted copy. Returns where to go next. */
  signOut: async (): Promise<string> => {
    const response = await fetch("/auth/logout", { method: "POST" });
    const data = await response.json().catch(() => null);
    const next = typeof data?.next === "string" ? data.next : "/";
    // Only this site, or an https page such as the provider's own sign-out.
    return next.startsWith("/") || next.startsWith("https://") ? next : "/";
  },
  settings: async (): Promise<Settings> => (await request("/settings")).json(),
  /** An empty key keeps the current one. */
  choose: (provider: string, model: string, url: string, key: string) =>
    post<Settings>("/settings", { provider, model, url, key: key || null }),
  removeKey: (provider: string) => post<Settings>("/settings/remove-key", { provider }),
  clearSaved: async () => void (await request("/settings/clear-saved", {})),
  fromFen: (fen: string) => post<Game>("/games/fen", { fen }),
  fromPgn: (pgn: string, index?: number) => post<LoadedGames>("/games/pgn", { pgn, index }),
  fromLichess: (url: string) => post<LoadedGames>("/games/lichess", { url }),
  toPgn: (game: Game) => post<{ pgn: string }>("/games/export", game),
};

import type { FactSheet } from "../ace-panels/facts";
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

async function post<T>(path: string, body: unknown, signal?: AbortSignal): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`/api/v1${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
      signal,
    });
  } catch (error) {
    if (signal?.aborted) throw error;
    throw new Error("The backend isn't responding. Check that it is running.");
  }
  const data = await response.json().catch(() => null);
  if (!response.ok || data === null) {
    throw new Error(
      typeof data?.detail === "string"
        ? data.detail
        : `The backend could not handle that (error ${response.status}). Check that it is running.`,
    );
  }
  return data as T;
}

export const api = {
  position: (fen: string, signal?: AbortSignal) => post<Position>("/positions", { fen }, signal),
  play: (fen: string, uci: string) => post<PlayedMove>("/positions/play", { fen, uci }),
  facts: (fen: string, history: string[], engine: boolean, signal: AbortSignal) =>
    post<FactSheet>("/facts", { fen, history, engine }, signal),
  fromFen: (fen: string) => post<Game>("/games/fen", { fen }),
  fromPgn: (pgn: string, index?: number) => post<LoadedGames>("/games/pgn", { pgn, index }),
  fromLichess: (url: string) => post<LoadedGames>("/games/lichess", { url }),
  toPgn: (game: Game) => post<{ pgn: string }>("/games/export", game),
};

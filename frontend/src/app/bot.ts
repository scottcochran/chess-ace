/** The bot opponent (ADR 19): who can be played, and when it is the bot's turn. */

import type { Fact } from "../ace-panels/facts";
import { type Game, type PlayedMove } from "./tree";

export type Kind = "rules" | "search" | "stockfish" | "model";
export type Side = "white" | "black";

export interface Opponent {
  kind: Kind;
  /** The search bot's depth or Stockfish's level. 0 for the others. */
  level: number;
}

/** What the Play menu remembers between visits. */
export interface BotChoice extends Opponent {
  side: Side | "random";
}

/** Weakest first. */
export const KINDS: readonly Kind[] = ["rules", "search", "stockfish", "model"];

export const LEVELS: Record<Kind, readonly number[]> = {
  rules: [0],
  search: [1, 2, 3],
  stockfish: [1, 2, 3, 4, 5, 6, 7, 8],
  model: [0],
};

/** Stockfish's own strength setting for each level. Null is full strength. */
export const ELO: Record<number, number | null> = {
  1: 1320,
  2: 1500,
  3: 1700,
  4: 1900,
  5: 2100,
  6: 2300,
  7: 2600,
  8: null,
};

const FIRST: Record<Kind, number> = { rules: 0, search: 2, stockfish: 1, model: 0 };
export const DEFAULT: BotChoice = { kind: "rules", level: 0, side: "white" };

export function readBot(saved: string | null): BotChoice {
  try {
    const found = JSON.parse(saved ?? "null") as Partial<BotChoice> | null;
    const kind = KINDS.find((item) => item === found?.kind);
    if (!kind) return DEFAULT;
    const level = LEVELS[kind].includes(found?.level as number) ? found!.level! : FIRST[kind];
    const side = (["white", "black", "random"] as const).find((item) => item === found?.side);
    return { kind, level, side: side ?? "white" };
  } catch {
    return DEFAULT;
  }
}

/** The same choice with another kind of opponent, at that kind's usual level. */
export const withKind = (choice: BotChoice, kind: Kind): BotChoice => ({
  ...choice,
  kind,
  level: FIRST[kind],
});

/** The opponent's name, as the PGN shows it. The backend uses the same names. */
export function nameOf({ kind, level }: Opponent, model: string): string {
  if (kind === "rules") return "ACE rules bot";
  if (kind === "search") return `ACE search bot, depth ${level}`;
  if (kind === "stockfish") return `Stockfish level ${level}`;
  return model || "AI model";
}

export function kindLabel(kind: Kind, model: string): string {
  if (kind === "rules") return "Rules bot (weakest)";
  if (kind === "search") return "Search bot";
  if (kind === "stockfish") return "Stockfish";
  return model ? `AI model: ${model}` : "AI model";
}

export function levelLabel(kind: Kind, level: number): string {
  if (kind === "search") {
    const sees = ["its own move", "your reply", "its answer to your reply"][level - 1];
    return `Depth ${level}: sees ${sees}`;
  }
  const elo = ELO[level];
  return elo ? `Level ${level} (about ${elo})` : `Level ${level} (full strength)`;
}

export const pickSide = (side: Side | "random", chance: () => number = Math.random): Side =>
  side === "random" ? (chance() < 0.5 ? "white" : "black") : side;

/** A game against a bot. It belongs to one loaded game and ends when another is loaded. */
export interface Playing {
  key: number;
  /** The side the person plays. */
  side: Side;
  opponent: Opponent;
  name: string;
}

/**
 * Whether the bot should move now. It answers only at the end of a line, so stepping
 * back through the game never makes it play again; a different move by the person does.
 */
export function botToMove(
  playing: Playing | null,
  key: number,
  turn: Side,
  outcome: string | null | undefined,
  replies: number,
): boolean {
  return (
    playing !== null &&
    playing.key === key &&
    turn !== playing.side &&
    outcome === null &&
    replies === 0
  );
}

/** The game with one header set, added if it is missing. */
export function withHeader(game: Game, name: string, value: string): Game {
  const found = game.headers.some(([key]) => key === name);
  const headers: [string, string][] = found
    ? game.headers.map(([key, old]) => [key, key === name ? value : old])
    : [...game.headers, [name, value]];
  return { ...game, headers };
}

/** The game with the bot named as the side it plays. */
export const against = (game: Game, playing: Pick<Playing, "side" | "name">): Game =>
  withHeader(game, playing.side === "white" ? "Black" : "White", playing.name);

export interface Why {
  name: string;
  points: number;
  text: string;
}

/** A bot's move after its checks, or why there is none. */
export interface BotMove {
  move: PlayedMove | null;
  by: string;
  why: Why[];
  reason: string | null;
  facts: Fact[];
  stand_in: boolean;
  denied: string[] | null;
  error: string | null;
}

/** Where a bot's note is kept: by the position it moved from and the move. */
export const noteKey = (parent: number | null, uci: string | null | undefined) =>
  `${parent}:${uci}`;

/** Why there is no move, in the person's words. */
export function problem(found: BotMove, name: string): string[] {
  const reasons = found.error ? [found.error] : (found.denied ?? []);
  return [`${name} could not move, so the game was stopped.`, ...reasons];
}

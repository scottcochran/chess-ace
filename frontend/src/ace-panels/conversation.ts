/** The conversation with the tutor. Nothing here knows about the board. */

import type { Fact } from "./facts";
import type { Mark } from "./marks";

export interface ChatReply {
  reply: string | null;
  /** The model call failed. Asking again may help. */
  error: string | null;
  /** The policy's reasons for blocking the question or the reply. */
  denied: string[] | null;
  /** What Stockfish said about the line it was asked to check. */
  looked_up: Fact[];
  /** What the tutor draws on the board. */
  marks: Mark[];
  /** The policy's reasons for leaving out the drawing. */
  marks_denied: string[] | null;
}

/** An earlier question and its reply, as the backend wants them. */
export interface Turn {
  fen: string;
  question: string;
  reply: string;
}

export interface Entry {
  id: number;
  fen: string;
  /** Names the position for the reader, such as "after 3. Bb5". */
  place: string;
  question: string;
  /** Missing while the tutor is thinking. */
  answer?: ChatReply;
}

export type Ask = (
  fen: string,
  history: string[],
  question: string,
  turns: Turn[],
  marks: Mark[],
) => Promise<ChatReply>;

export const MAX_QUESTION = 1000;
const MAX_TURNS = 6;

/** The latest answered questions. Blocked and failed ones are left out. */
export function earlierTurns(entries: Entry[]): Turn[] {
  return entries
    .flatMap(({ fen, question, answer }) =>
      answer?.reply ? [{ fen, question, reply: answer.reply }] : [],
    )
    .slice(-MAX_TURNS);
}

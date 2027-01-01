/** The evaluation bars (ADR 26): Stockfish's three best lines for a position, one bar for each, side by
    side in one lane. */

/** A score from White's side: hundredths of a pawn, or moves to mate. */
export interface Score {
  cp: number | null;
  mate: number | null;
}

/** One of the best lines: its first move and its score. */
export interface EvaluatedLine {
  uci: string;
  san: string;
  score: Score;
  /** The score in words, as the backend writes it. */
  text: string;
}

/** What the backend works out for a position. The page only draws it. */
export interface Evaluation {
  engine: "ready" | "unavailable";
  message: string | null;
  /** Best first. Fewer than three when the side to move has fewer moves. */
  lines: EvaluatedLine[];
  /** Who won, when the game is over in this position. Then there are no lines. */
  result: "white" | "black" | "draw" | null;
}

/** How many bars there are. */
export const BARS = 3;

/** How fast a bar fills as the score grows: the usual curve from a score to a chance of winning. */
const STEEPNESS = 0.00368208;

/** How much of a bar is White's, from 0 to 1. Even is a half, and a mate is all of it. */
export function whiteShare(score: Score): number {
  if (score.mate !== null) return score.mate > 0 ? 1 : 0;
  return 1 / (1 + Math.exp(-STEEPNESS * (score.cp ?? 0)));
}

/** White's share of each of the three bars. A bar with no line is null; a finished game fills all three. */
export function shares(evaluation: Evaluation | undefined): (number | null)[] {
  const bars: (number | null)[] = Array.from({ length: BARS }, () => null);
  if (!evaluation) return bars;
  if (evaluation.result) return bars.map(() => ({ white: 1, black: 0, draw: 0.5 })[evaluation.result!]);
  return bars.map((_, at) => (evaluation.lines[at] ? whiteShare(evaluation.lines[at].score) : null));
}

/** One bar of the lane: White's share of it, and the line it stands for. */
export interface Bar {
  share: number | null;
  line: EvaluatedLine | null;
}

/** The three bars in the order they stand, from the board out to the edge: the most for White first, the
    least last, and a bar with no line at the edge. A finished game's three bars are alike. */
export function lane(evaluation: Evaluation | undefined): Bar[] {
  const bars = shares(evaluation).map((share, at) => ({ share, line: evaluation?.lines[at] ?? null }));
  return bars
    .map((bar, at) => ({ bar, at }))
    .sort((a, b) => (b.bar.share ?? -1) - (a.bar.share ?? -1) || a.at - b.at)
    .map(({ bar }) => bar);
}

/** A score as a short number: `+0.8`, `-1.2`, `0.0`, or `M3` and `-M3` for a mate. */
export function short(score: Score): string {
  if (score.mate !== null) return `${score.mate > 0 ? "" : "-"}M${Math.abs(score.mate)}`;
  const pawns = (score.cp ?? 0) / 100;
  const text = Math.abs(pawns) >= 10 ? pawns.toFixed(0) : pawns.toFixed(1);
  if (Number(text) === 0) return "0.0";
  return pawns > 0 ? `+${text}` : text;
}

/** The number beside the bars: the best line's score, or the result of a finished game. */
export function headline(evaluation: Evaluation | undefined): string {
  if (!evaluation) return "…";
  if (evaluation.result) return { white: "1-0", black: "0-1", draw: "½-½" }[evaluation.result];
  return evaluation.lines[0] ? short(evaluation.lines[0].score) : "–";
}

/** Who the number favours: the end of the bars it is written at. */
export function favours(evaluation: Evaluation | undefined): "white" | "black" {
  const first = shares(evaluation)[0];
  return first != null && first < 0.5 ? "black" : "white";
}

/** The bars in words, for the line under the board and for people who can't see them. */
export function evaluationInWords(evaluation: Evaluation | undefined): string {
  if (!evaluation) return "Stockfish is working out the evaluation…";
  if (evaluation.engine === "unavailable") return evaluation.message ?? "Stockfish is not available.";
  if (evaluation.result === "draw") return "The game is drawn in this position.";
  if (evaluation.result) return `${evaluation.result === "white" ? "White" : "Black"} has won.`;
  if (!evaluation.lines.length) return "Stockfish gave no line.";
  const lines = evaluation.lines.map((line) => `${line.san} ${line.text}`);
  const count = ["", "best move", "two best moves", "three best moves"][lines.length];
  return `Stockfish's ${count}, from White's side: ${lines.join("; ")}.`;
}

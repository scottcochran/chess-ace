import { type CSSProperties, useRef } from "react";
import { type Evaluation, evaluationInWords, favours, headline, lane } from "./evaluation";

interface Props {
  /** The position's evaluation, or nothing while Stockfish works it out. */
  evaluation: Evaluation | undefined;
  /** Which side is at the bottom of the board. White's part of a bar is at White's end. */
  orientation: "white" | "black";
  /** The colour of the board's light squares: the white of a bar. */
  light: string;
}

/** Three upright bars in one lane at the board's left, one for each of Stockfish's three best lines
    (ADR 26). The bar with the most for White is next to the board and the one with the least is at the
    edge. The number is the best line's score.

    While Stockfish works out a new position, the last position's bars stay, a fifth less bright. When the
    answer comes they brighten again and move to it, in a quarter of a second (the style sheet's transition). */
export function EvalBars({ evaluation, orientation, light }: Props) {
  const last = useRef<Evaluation | undefined>(undefined);
  if (evaluation) last.current = evaluation;
  const shown = evaluation ?? last.current;
  const stale = !evaluation && shown !== undefined;
  // The lane is at the board's left, so the bar nearest the board is drawn last.
  const bars = lane(shown).reverse();
  const best = shown?.lines[0];
  const atBottom = favours(shown) === orientation;
  return (
    <div
      className={`eval-bars${evaluation ? "" : stale ? " stale" : " waiting"}`}
      role="img"
      aria-label={evaluationInWords(evaluation)}
      data-white={orientation === "white" ? "bottom" : "top"}
      style={{ "--board-light": light } as CSSProperties}
    >
      {bars.map(({ share, line }, at) => {
        return (
          <div
            key={at}
            className={`eval-bar${share === null ? " empty" : ""}`}
            title={line && !stale ? `${line.san} ${line.text}${line === best ? ", the best move" : ""}` : undefined}
          >
            {/* Always there, so that a bar that gains a line grows to it. */}
            <div className="eval-white" style={{ height: `${((share ?? 0) * 100).toFixed(1)}%` }} />
          </div>
        );
      })}
      <span className={`eval-number ${atBottom ? "bottom" : "top"} for-${favours(shown)}`}>
        {stale ? "…" : headline(shown)}
      </span>
    </div>
  );
}

import { type Evaluation, evaluationInWords, favours, headline, shares } from "./evaluation";

interface Props {
  /** The position's evaluation, or nothing while Stockfish works it out. */
  evaluation: Evaluation | undefined;
  /** Which side is at the bottom of the board. White's part of a bar is at White's end. */
  orientation: "white" | "black";
}

/** Three upright bars beside the board, one for each of Stockfish's three best lines (ADR 26).
    The number is the best line's score. */
export function EvalBars({ evaluation, orientation }: Props) {
  const bars = shares(evaluation);
  const atBottom = favours(evaluation) === orientation;
  return (
    <div
      className={`eval-bars${evaluation ? "" : " waiting"}`}
      role="img"
      aria-label={evaluationInWords(evaluation)}
      data-white={orientation === "white" ? "bottom" : "top"}
    >
      {bars.map((share, at) => {
        const line = evaluation?.lines[at];
        return (
          <div
            key={at}
            className={`eval-bar${share === null ? " empty" : ""}`}
            title={line ? `${at + 1}. ${line.san} ${line.text}` : undefined}
          >
            {share !== null && <div className="eval-white" style={{ height: `${(share * 100).toFixed(1)}%` }} />}
          </div>
        );
      })}
      <span className={`eval-number ${atBottom ? "bottom" : "top"} for-${favours(evaluation)}`}>
        {headline(evaluation)}
      </span>
    </div>
  );
}

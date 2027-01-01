import { type Evaluation, evaluationInWords, favours, headline, lane } from "./evaluation";

interface Props {
  /** The position's evaluation, or nothing while Stockfish works it out. */
  evaluation: Evaluation | undefined;
  /** Which side is at the bottom of the board. White's part of a bar is at White's end. */
  orientation: "white" | "black";
}

/** Three upright bars in one lane at the board's left, one for each of Stockfish's three best lines
    (ADR 26). The bar with the most for White is next to the board and the one with the least is at the
    edge. The number is the best line's score. */
export function EvalBars({ evaluation, orientation }: Props) {
  // The lane is at the board's left, so the bar nearest the board is drawn last.
  const bars = lane(evaluation).reverse();
  const best = evaluation?.lines[0];
  const atBottom = favours(evaluation) === orientation;
  return (
    <div
      className={`eval-bars${evaluation ? "" : " waiting"}`}
      role="img"
      aria-label={evaluationInWords(evaluation)}
      data-white={orientation === "white" ? "bottom" : "top"}
    >
      {bars.map(({ share, line }, at) => {
        return (
          <div
            key={at}
            className={`eval-bar${share === null ? " empty" : ""}`}
            title={line ? `${line.san} ${line.text}${line === best ? ", the best move" : ""}` : undefined}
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

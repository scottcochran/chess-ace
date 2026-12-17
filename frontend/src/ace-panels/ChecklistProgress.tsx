import type { Progress } from "./checklist";
import { title } from "./facts";

interface Props {
  /** The entries required on this position. */
  required: string[];
  progress: Progress;
  /** The player has just tried to move on too early. */
  refused: boolean;
  onSkip: () => void;
}

/** Says how far the player is, and why a move did not go through. */
export function ChecklistProgress({ required, progress, refused, onSkip }: Props) {
  const left = required.filter((name) => !progress.done.includes(name));
  const waiting = left.length > 0 && !progress.skipped;
  const count = `${required.length - left.length} of ${required.length} done`;
  return (
    <div className={waiting && refused ? "ace-progress refused" : "ace-progress"}>
      <p role="status">
        {!required.length
          ? "Checklist: not needed here"
          : !left.length
            ? "Checklist: done"
            : progress.skipped
              ? `Checklist: skipped, ${count}`
              : `Checklist: ${count}. Left: ${left.map(title).join(", ")}.`}
        {waiting && refused && <strong> Finish these or press Skip to move on.</strong>}
      </p>
      {waiting && (
        <button type="button" onClick={onSkip}>
          Skip
        </button>
      )}
    </div>
  );
}

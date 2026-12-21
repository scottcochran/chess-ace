import { closeMenu, Menu } from "../ace-panels/Menu";
import { type BotChoice, type Kind, kindLabel, KINDS, levelLabel, LEVELS, withKind } from "./bot";

interface Props {
  choice: BotChoice;
  onChange: (choice: BotChoice) => void;
  /** The model chosen in Settings, or "" if AI analysis is not ready. */
  model: string;
  /** Whether each model request costs money. */
  paid: boolean;
  stockfish: boolean;
  /** False when the position on the board has no move to play. */
  canPlayOn: boolean;
  onStart: (fresh: boolean) => void;
}

const SIDES = [
  ["white", "White"],
  ["black", "Black"],
  ["random", "Random"],
] as const;

/** Who to play against, as which side, and from where. */
export function PlayMenu({ choice, onChange, model, paid, stockfish, canPlayOn, onStart }: Props) {
  const missing = (kind: Kind) =>
    (kind === "stockfish" && !stockfish) || (kind === "model" && !model);
  const levels = LEVELS[choice.kind];
  const unavailable = missing(choice.kind);
  return (
    <Menu label="Play">
      <label>
        Opponent{" "}
        <select
          value={choice.kind}
          onChange={(event) => onChange(withKind(choice, event.target.value as Kind))}
        >
          {KINDS.map((kind) => (
            <option key={kind} value={kind} disabled={missing(kind)}>
              {kindLabel(kind, model)}
            </option>
          ))}
        </select>
      </label>
      {levels.length > 1 && (
        <label>
          {choice.kind === "search" ? "Depth" : "Level"}{" "}
          <select
            value={choice.level}
            onChange={(event) => onChange({ ...choice, level: Number(event.target.value) })}
          >
            {levels.map((level) => (
              <option key={level} value={level}>
                {levelLabel(choice.kind, level)}
              </option>
            ))}
          </select>
        </label>
      )}
      <div role="radiogroup" aria-label="I play">
        <span>I play</span>
        {SIDES.map(([side, name]) => (
          <label key={side}>
            <input
              type="radio"
              name="ace-bot-side"
              checked={choice.side === side}
              onChange={() => onChange({ ...choice, side })}
            />
            {name}
          </label>
        ))}
      </div>
      {!stockfish && <p className="ace-menu-note">Stockfish is not installed.</p>}
      {!model && <p className="ace-menu-note">The AI model needs AI analysis set up in Settings.</p>}
      {choice.kind === "model" && model && (
        <p className="ace-menu-note" role="status">
          Each move by the model uses one request, or two after a reply that cannot be used
          {paid && ". Requests cost money"}. A game of 40 moves makes at least 40.
        </p>
      )}
      <div className="row">
        <button
          type="button"
          className="primary"
          disabled={unavailable}
          onClick={(event) => {
            // The choice is made, so the menu gets out of the board's way.
            closeMenu(event.currentTarget);
            onStart(true);
          }}
        >
          New game
        </button>
        <button
          type="button"
          disabled={unavailable || !canPlayOn}
          onClick={(event) => {
            closeMenu(event.currentTarget);
            onStart(false);
          }}
        >
          Play on from here
        </button>
      </div>
    </Menu>
  );
}

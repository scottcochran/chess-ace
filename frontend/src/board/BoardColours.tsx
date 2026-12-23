import { useState } from "react";
import { Menu } from "../ace-panels/Menu";
import { ColourWheel } from "./ColourWheel";
import {
  BOARD_THEMES,
  type BoardTheme,
  contrast,
  CUSTOM,
  FAINT,
  type Hsv,
  isColour,
  type Pair,
  toHex,
  toHsv,
} from "./themes";

interface Props {
  theme: BoardTheme;
  /** The player's own pair, once they have mixed one. */
  own: Pair | null;
  /** Choose a pair by its id. */
  onChange: (id: string) => void;
  /** Set the player's own pair, which also chooses it. */
  onCustom: (pair: Pair) => void;
}

type Square = "light" | "dark";

/** Chooses the colours of the board's squares, or mixes a pair on a colour wheel (ADR 11, Board colours). */
export function BoardColours({ theme, own, onChange, onCustom }: Props) {
  const custom = theme.id === CUSTOM;
  const [square, setSquare] = useState<Square>("light");
  // Where the wheel's mark is. A grey has no hue, so the hue is kept here and not worked out from the colour.
  const [mark, setMark] = useState<Hsv>(() => toHsv(theme.light));
  const [typed, setTyped] = useState<string | null>(null);
  const pair: Pair = { light: theme.light, dark: theme.dark };

  const edit = (which: Square) => {
    setSquare(which);
    setMark(toHsv(pair[which]));
    setTyped(null);
  };
  const mix = (colour: Hsv) => {
    setMark(colour);
    setTyped(null);
    onCustom({ ...pair, [square]: toHex(colour) });
  };

  return (
    <Menu label="Board colours">
      <fieldset>
        {BOARD_THEMES.map(({ id, name, light, dark }) => (
          <label key={id} className="board-colour">
            <input type="radio" name="board-colours" checked={id === theme.id} onChange={() => onChange(id)} />
            <Swatch light={light} dark={dark} />
            {name}
          </label>
        ))}
        <label className="board-colour">
          <input
            type="radio"
            name="board-colours"
            checked={custom}
            onChange={() => {
              // The first custom pair starts from the colours now on the board. A later one is kept.
              if (own) onChange(CUSTOM);
              else onCustom(pair);
              setMark(toHsv((own ?? pair)[square]));
              setTyped(null);
            }}
          />
          <Swatch light={own?.light ?? "transparent"} dark={own?.dark ?? "transparent"} />
          Custom
        </label>
      </fieldset>
      {custom && (
        <div className="board-custom">
          <div role="radiogroup" aria-label="Which squares to colour">
            {(["light", "dark"] as const).map((which) => (
              <label key={which}>
                <input type="radio" name="board-square" checked={square === which} onChange={() => edit(which)} />
                {which === "light" ? "Light squares" : "Dark squares"}
              </label>
            ))}
          </div>
          <ColourWheel label={square === "light" ? "Light squares" : "Dark squares"} colour={mark} onChange={mix} />
          <label className="board-hex">
            Colour
            <input
              type="text"
              size={8}
              maxLength={7}
              spellCheck={false}
              value={typed ?? pair[square]}
              aria-invalid={typed !== null && !isColour(typed)}
              onChange={(event) => {
                const text = event.target.value.trim().toLowerCase();
                setTyped(text);
                if (!isColour(text)) return;
                setMark(toHsv(text));
                onCustom({ ...pair, [square]: text });
              }}
              onBlur={() => setTyped(null)}
            />
          </label>
          {contrast(theme.light, theme.dark) < FAINT && (
            <p className="ace-menu-note" role="status">
              These two colours are hard to tell apart.
            </p>
          )}
        </div>
      )}
    </Menu>
  );
}

function Swatch({ light, dark }: Pair) {
  return (
    <span className="board-swatch" aria-hidden="true">
      <span style={{ background: light }} />
      <span style={{ background: dark }} />
    </span>
  );
}

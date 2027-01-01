import { AID_COLOURS } from "./aids";
/** The colours of the board's squares, which the player chooses (ADR 11, Board colours). */
export interface BoardTheme {
  id: string;
  name: string;
  /** The light squares and the dark squares, as `#rrggbb`. */
  light: string;
  dark: string;
}

/** The colours the board has until the player chooses others: the library's own. */
export const USUAL_THEME: BoardTheme = { id: "brown", name: "Brown", light: "#f0d9b5", dark: "#b58863" };

/** The first is the usual one. Each keeps the three kinds of mark as visible as they are on brown. */
export const BOARD_THEMES: readonly BoardTheme[] = [
  USUAL_THEME,
  { id: "green", name: "Green", light: "#ecebd3", dark: "#86a666" },
  { id: "blue", name: "Blue", light: "#e3e9ee", dark: "#86a3bf" },
  { id: "purple", name: "Purple", light: "#ebe4f0", dark: "#8c74ad" },
  { id: "grey", name: "Grey", light: "#e6e6e6", dark: "#9a9a9a" },
  { id: "contrast", name: "High contrast", light: "#ffffff", dark: "#7a7a7a" },
];

/** What marks are drawn in (ADR 10). The player's are orange. The facts' and the tutor's take the side of
    the piece on their square, in the visual aids' colours (ADR 25): blue for White, red for Black, and grey
    for an empty square. They are the same on every board. */
export const MARK_COLOURS = {
  player: "#d96b00",
  white: AID_COLOURS.white,
  black: AID_COLOURS.black,
  neither: "#6e6e6e",
} as const;

/** The id of the pair the player mixes on the colour wheel. */
export const CUSTOM = "custom";

/** The two colours of the player's own pair. */
export interface Pair {
  light: string;
  dark: string;
}

const HEX = /^#[0-9a-f]{6}$/;
export const isColour = (text: unknown): text is string => typeof text === "string" && HEX.test(text);

/** The theme with this id, or the usual one. The custom theme has the player's pair, once there is one. */
export function boardTheme(id: unknown, custom: Pair | null = null): BoardTheme {
  if (id === CUSTOM && custom) return { id: CUSTOM, name: "Custom", ...custom };
  return BOARD_THEMES.find((theme) => theme.id === id) ?? USUAL_THEME;
}

/** The id the browser remembered, as it was stored. Anything else gives the usual theme. */
export function readBoardTheme(saved: string | null): string {
  try {
    const id: unknown = JSON.parse(saved ?? "null");
    return id === CUSTOM ? CUSTOM : boardTheme(id).id;
  } catch {
    return USUAL_THEME.id;
  }
}

/** The player's own pair as the browser remembered it, or null when it holds none that can be used. */
export function readCustom(saved: string | null): Pair | null {
  try {
    const pair = JSON.parse(saved ?? "null") as Partial<Pair> | null;
    return pair && isColour(pair.light) && isColour(pair.dark) ? { light: pair.light, dark: pair.dark } : null;
  } catch {
    return null;
  }
}

/** A colour as the wheel holds it: the hue in degrees, and how strong and how bright it is, each from 0 to 1. */
export interface Hsv {
  hue: number;
  saturation: number;
  value: number;
}

const clamp = (n: number) => Math.min(1, Math.max(0, n));

/** `#rrggbb` for a colour of the wheel. */
export function toHex({ hue, saturation, value }: Hsv): string {
  const turn = (((hue % 360) + 360) % 360) / 60;
  const [s, v] = [clamp(saturation), clamp(value)];
  // How much of red, green and blue the hue has, before white and black are mixed in.
  const share = (shift: number) => clamp(Math.abs(((turn + shift) % 6) - 3) - 1);
  const part = (shift: number) =>
    Math.round(255 * v * (1 - s + s * share(shift)))
      .toString(16)
      .padStart(2, "0");
  return `#${part(0)}${part(4)}${part(2)}`;
}

/** Where a `#rrggbb` colour is on the wheel. A grey has no hue of its own, so it is given 0. */
export function toHsv(colour: string): Hsv {
  const [red, green, blue] = [1, 3, 5].map((at) => parseInt(colour.slice(at, at + 2), 16) / 255) as [
    number,
    number,
    number,
  ];
  const [high, low] = [Math.max(red, green, blue), Math.min(red, green, blue)];
  const spread = high - low;
  let hue = 0;
  if (spread > 0) {
    if (high === red) hue = ((green - blue) / spread + 6) % 6;
    else if (high === green) hue = (blue - red) / spread + 2;
    else hue = (red - green) / spread + 4;
  }
  return { hue: hue * 60, saturation: high === 0 ? 0 : spread / high, value: high };
}

/** Below this the two squares are hard to tell apart, and the menu says so. */
export const FAINT = 1.3;

/** How bright a colour is, from 0 to 1, as the accessibility guideline (WCAG) counts it. */
export function luminance(colour: string): number {
  const part = (at: number) => {
    const share = parseInt(colour.slice(at, at + 2), 16) / 255;
    return share <= 0.03928 ? share / 12.92 : ((share + 0.055) / 1.055) ** 2.4;
  };
  return 0.2126 * part(1) + 0.7152 * part(3) + 0.0722 * part(5);
}

/** The contrast of two colours, from 1 (the same brightness) to 21. */
export function contrast(one: string, other: string): number {
  const [a, b] = [luminance(one), luminance(other)];
  return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
}

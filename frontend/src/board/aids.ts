/** The board's visual aids (ADR 25): the enemy pieces each piece attacks, and who controls each square. */

export type Side = "white" | "black";

/** One piece attacks a piece of the other side. `dashed` is an x-ray or a pin: one piece stands in between. */
export interface AidArrow {
  orig: string;
  dest: string;
  side: Side;
  dashed: boolean;
}

/** How many pieces of each side attack a square. */
export interface SquareControl {
  square: string;
  white: number;
  black: number;
  /** The squares of the pieces that attack it. */
  by: string[];
}

/** What the backend works out for a position. The page only draws it. */
export interface Aids {
  arrows: AidArrow[];
  control: SquareControl[];
}

/** Red is for Black's pieces and blue for White's. The dashed arrows' colours differ in their last digit
    only, which no eye can see: the style sheet tells a dashed line by its colour. */
export const AID_COLOURS = {
  white: "#2f7bff",
  black: "#d32f2f",
  whiteDashed: "#2f7bfe",
  blackDashed: "#d32f2e",
} as const;

/** Thin and see-through, so that a thick, solid arrow is still a mark of the facts or the tutor. */
export const AID_BRUSHES = {
  aidWhite: { key: "aidWhite", color: AID_COLOURS.white, opacity: 0.7, lineWidth: 4 },
  aidBlack: { key: "aidBlack", color: AID_COLOURS.black, opacity: 0.7, lineWidth: 4 },
  aidWhiteDashed: { key: "aidWhiteDashed", color: AID_COLOURS.whiteDashed, opacity: 0.8, lineWidth: 4 },
  aidBlackDashed: { key: "aidBlackDashed", color: AID_COLOURS.blackDashed, opacity: 0.8, lineWidth: 4 },
} as const;

export type AidBrush = keyof typeof AID_BRUSHES;

/** Whose piece stands on a square of a position: nobody's if it is empty, or is no square at all. */
export function sideAt(fen: string, square: string): Side | null {
  if (!/^[a-h][1-8]$/.test(square)) return null;
  const rows = fen.split(" ")[0]!.split("/");
  const row = rows[8 - Number(square[1])];
  if (rows.length !== 8 || row === undefined) return null;
  let file = square.charCodeAt(0) - 97;
  for (const letter of row) {
    if (/\d/.test(letter)) {
      file -= Number(letter);
      if (file < 0) return null;
    } else if (file === 0) {
      return letter === letter.toUpperCase() ? "white" : "black";
    } else {
      file -= 1;
    }
  }
  return null;
}

export function brushOf({ side, dashed }: AidArrow): AidBrush {
  if (side === "white") return dashed ? "aidWhiteDashed" : "aidWhite";
  return dashed ? "aidBlackDashed" : "aidBlack";
}

/** The squares that are ringed: none until a square is selected. An empty square shows its own rings. A
    piece shows the rings of every square it attacks, and of its own. Each has all its rings, whoever's. */
export function controlShown(control: SquareControl[], selected: string | null): SquareControl[] {
  if (!selected) return [];
  return control.filter((square) => square.square === selected || square.by.includes(selected));
}

/** A square's rings from the outside in, one letter for each attacker: `w` or `b`. The side with more
    attackers has the outside, and White has it when they are even. */
export function ringsOf({ white, black }: SquareControl): string {
  const first: Side = black > white ? "black" : "white";
  const lead = first === "white" ? "w".repeat(white) : "b".repeat(black);
  const rest = first === "white" ? "b".repeat(black) : "w".repeat(white);
  return lead + rest;
}

/** The class a square with these rings has. */
export const ringClass = (rings: string): string => `rings-${rings}`;

/** The class of each attacked square. */
export function ringClasses(control: SquareControl[]): Map<string, string> {
  const classes = new Map<string, string>();
  for (const square of control) {
    const rings = ringsOf(square);
    if (rings) classes.set(square.square, ringClass(rings));
  }
  return classes;
}

/** The border of the piece being described (ADR 22). A square has one `box-shadow`, so a square that is
    both described and ringed needs a rule of its own: the border, then the rings inside it. */
export const DESCRIBED = { width: "4px", colour: "#1f5fb0" } as const;

function shadows(rings: string, inside: string): string[] {
  return [...rings].flatMap((letter, index) => [
    `inset 0 0 0 calc(${inside}var(--ring) * ${index + 0.8}) ${letter === "w" ? AID_COLOURS.white : AID_COLOURS.black}`,
    `inset 0 0 0 calc(${inside}var(--ring) * ${index + 1}) var(--ring-gap)`,
  ]);
}

/** Two style rules for each kind of square there is: one plain, one for the described piece's square. A
    ring is a band of its side's colour with a hairline inside it, so that two rings of one colour can
    still be counted. `--ring` is the width of a ring. */
export function ringCss(control: SquareControl[]): string {
  const kinds = [...new Set(control.map(ringsOf).filter(Boolean))].sort();
  return kinds
    .flatMap((rings) => {
      const square = `.board cg-board square.${ringClass(rings)}`;
      const border = `inset 0 0 0 ${DESCRIBED.width} ${DESCRIBED.colour}`;
      return [
        `${square} { box-shadow: ${shadows(rings, "").join(", ")}; }`,
        `${square}.described { box-shadow: ${[border, ...shadows(rings, `${DESCRIBED.width} + `)].join(", ")}; }`,
      ];
    })
    .join("\n");
}

/** What the switches show, in words, for a reader who cannot see the board. */
export function aidsInWords(aids: Aids, attacks: boolean, control: boolean, selected: string | null): string {
  const parts: string[] = [];
  if (attacks) {
    const dashed = aids.arrows.filter((arrow) => arrow.dashed).length;
    parts.push(`${aids.arrows.length - dashed} attacks, and ${dashed} x-rays and pins as dashed arrows`);
  }
  const ringed = controlShown(aids.control, selected).length;
  if (control && selected) parts.push(`${ringed} ${ringed === 1 ? "square" : "squares"} ringed for ${selected}`);
  const shown = parts.length ? `Blue is White and red is Black. Showing ${parts.join("; ")}.` : "";
  const ask = control && !selected ? "Click a piece or a square to ring the squares it controls." : "";
  return [shown, ask].filter(Boolean).join(" ");
}

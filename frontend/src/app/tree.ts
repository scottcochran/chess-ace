export interface GameNode {
  id: number;
  parent: number | null;
  /** Child node IDs. The first is the main continuation. */
  children: number[];
  uci: string | null;
  san: string | null;
  fen: string;
  ply: number;
  comments: string[];
  starting_comments: string[];
  nags: number[];
  starting_nags: number[];
}

export interface Game {
  headers: [string, string][];
  /** A node's ID is its index here. Node 0 is the starting position. */
  nodes: GameNode[];
}

export interface PlayedMove {
  uci: string;
  san: string;
  fen: string;
  ply: number;
}

export const START_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1";

export function emptyGame(): Game {
  return {
    headers: [
      ["Event", "?"],
      ["Site", "?"],
      ["Date", "????.??.??"],
      ["Round", "?"],
      ["White", "?"],
      ["Black", "?"],
      ["Result", "*"],
    ],
    nodes: [
      {
        id: 0,
        parent: null,
        children: [],
        uci: null,
        san: null,
        fen: START_FEN,
        ply: 0,
        comments: [],
        starting_comments: [],
        nags: [],
        starting_nags: [],
      },
    ],
  };
}

export function header(game: Game, name: string): string {
  return game.headers.find(([key]) => key === name)?.[1] ?? "?";
}

export function childByMove(game: Game, parent: number, uci: string): number | undefined {
  return game.nodes[parent]!.children.find((id) => game.nodes[id]!.uci === uci);
}

/** Adds a move after `parent`, as a variation if that position already has a continuation. */
export function addMove(game: Game, parent: number, move: PlayedMove): { game: Game; id: number } {
  const existing = childByMove(game, parent, move.uci);
  if (existing !== undefined) return { game, id: existing };
  const id = game.nodes.length;
  const nodes = game.nodes.map((node) =>
    node.id === parent ? { ...node, children: [...node.children, id] } : node,
  );
  nodes.push({
    ...move,
    id,
    parent,
    children: [],
    comments: [],
    starting_comments: [],
    nags: [],
    starting_nags: [],
  });
  return { game: { ...game, nodes }, id };
}

/** Up to `limit` positions before `id`, oldest first. */
export function history(game: Game, id: number, limit = 400): string[] {
  const fens: string[] = [];
  for (let at = game.nodes[id]!.parent; at !== null && fens.length < limit; ) {
    fens.unshift(game.nodes[at]!.fen);
    at = game.nodes[at]!.parent;
  }
  return fens;
}

export function lineEnd(game: Game, from: number): number {
  let id = from;
  for (let next = game.nodes[id]!.children[0]; next !== undefined; ) {
    id = next;
    next = game.nodes[id]!.children[0];
  }
  return id;
}

/** Where a position is in the game, such as "after 3. Bb5" or "after 3…a6". */
export function place({ san, ply }: GameNode): string {
  if (!san) return "at the start";
  return `after ${Math.ceil(ply / 2)}${ply % 2 === 1 ? ". " : "…"}${san}`;
}

/** Comments without embedded commands such as `[%clk 0:10:00]`. */
export function readable(comments: string[]): string {
  return comments
    .map((text) => text.replace(/\[%[^\]]*\]/g, "").trim())
    .filter(Boolean)
    .join(" ");
}

const NAGS: Record<number, string> = {
  1: "!",
  2: "?",
  3: "!!",
  4: "??",
  5: "!?",
  6: "?!",
  10: "=",
  14: "⩲",
  15: "⩱",
  16: "±",
  17: "∓",
  18: "+−",
  19: "−+",
};

export type Token =
  | { kind: "move"; id: number; text: string; number: string | null }
  | { kind: "comment"; key: string; text: string };

export interface Line {
  depth: number;
  tokens: Token[];
}

/** Lays the game out as text lines: the main line, broken up by indented variations. */
export function layout(game: Game): Line[] {
  const lines: Line[] = [];
  let needsNumber = true;

  const push = (depth: number, token: Token, newLine: boolean) => {
    const last = lines.at(-1);
    if (last && !newLine && last.depth === depth) last.tokens.push(token);
    else lines.push({ depth, tokens: [token] });
  };
  const comment = (depth: number, key: string, comments: string[], newLine: boolean) => {
    const text = readable(comments);
    if (!text) return newLine;
    push(depth, { kind: "comment", key, text }, newLine);
    needsNumber = true;
    return false;
  };

  comment(0, "root", game.nodes[0]!.comments, true);

  type Step = { id: number; depth: number; move: boolean; starts: boolean };
  // Each step either writes a move or continues the line after one.
  const stack: Step[] = [{ id: 0, depth: 0, move: false, starts: false }];
  while (stack.length) {
    const { id, depth, move, starts } = stack.pop()!;
    const node = game.nodes[id]!;
    if (move) {
      const newLine = comment(depth, `before-${id}`, node.starting_comments, starts);
      const white = node.ply % 2 === 1;
      const startsLine = newLine || lines.at(-1)?.depth !== depth;
      const number = `${Math.ceil(node.ply / 2)}${white ? "." : "…"}`;
      const marks = node.nags.map((nag) => NAGS[nag] ?? ` $${nag}`).join("");
      push(
        depth,
        {
          kind: "move",
          id,
          text: `${node.san}${marks}`,
          number: white || needsNumber || startsLine ? number : null,
        },
        newLine,
      );
      needsNumber = false;
      comment(depth, `after-${id}`, node.comments, false);
      continue;
    }
    const [main, ...others] = node.children;
    if (main === undefined) continue;
    stack.push({ id: main, depth, move: false, starts: false });
    for (const other of others.reverse()) {
      stack.push({ id: other, depth: depth + 1, move: false, starts: false });
      stack.push({ id: other, depth: depth + 1, move: true, starts: true });
    }
    stack.push({ id: main, depth, move: true, starts: false });
  }
  return lines;
}

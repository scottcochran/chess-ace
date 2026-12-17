import type { Results } from "../ace-panels/commentary";
import { GROUPS } from "../ace-panels/facts";
import type { Game, GameNode } from "./tree";

/** The commentary on one position as a PGN comment, or null if there is none. */
export function asComment(results: Results, model: string): string | null {
  const parts = GROUPS.flatMap((group) => group.panels).flatMap((name) => {
    const section = results[name]?.section;
    if (!section) return [];
    const lines = section.lines.map((line) => `Line: ${line.join(" ")}.`);
    const text = [section.summary, ...section.points.map((point) => point.text), ...lines].join(" ");
    return [`${name.toUpperCase()}: ${text}`];
  });
  return parts.length ? `AI analysis (${model}). ${parts.join(" ")}` : null;
}

/** A copy of the game with the commentary added after the comments it already has. */
export function annotated(
  game: Game,
  commentaryFor: (node: GameNode) => Results,
  model: string,
): { game: Game; count: number } {
  let count = 0;
  const nodes = game.nodes.map((node) => {
    const comment = asComment(commentaryFor(node), model);
    if (!comment) return node;
    count += 1;
    // Already there if an earlier export was loaded again.
    if (node.comments.includes(comment)) return node;
    return { ...node, comments: [...node.comments, comment] };
  });
  return { game: { ...game, nodes }, count };
}

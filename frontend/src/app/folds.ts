/** The rows of the page that can be hidden while they are not in use. */

export const FOLDS = ["controls", "play", "game"] as const;
export type Fold = (typeof FOLDS)[number];

/** What each row is called in Settings, under View. */
export const FOLD_NAMES: Record<Fold, string> = {
  controls: "Board buttons",
  play: "Play and whose turn it is",
  game: "Moves",
};

/** The rows that were folded at the last visit. Anything unreadable folds nothing. */
export function readFolded(saved: string | null): Fold[] {
  if (!saved) return [];
  try {
    const list: unknown = JSON.parse(saved);
    if (!Array.isArray(list)) return [];
    return FOLDS.filter((name) => list.includes(name));
  } catch {
    return [];
  }
}

/** The rows folded after one is folded or opened. */
export function toggled(folded: readonly Fold[], name: Fold): Fold[] {
  return FOLDS.filter((each) => (each === name ? !folded.includes(each) : folded.includes(each)));
}

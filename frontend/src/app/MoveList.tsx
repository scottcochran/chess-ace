import { Fragment, memo, useEffect, useMemo, useRef } from "react";
import { type Game, layout } from "./tree";

interface Props {
  game: Game;
  current: number;
  onSelect: (id: number) => void;
}

export const MoveList = memo(function MoveList({ game, current, onSelect }: Props) {
  const lines = useMemo(() => layout(game), [game]);
  const list = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const box = list.current;
    const move = box?.querySelector<HTMLElement>("[aria-current]");
    if (!box) return;
    if (!move) {
      box.scrollTop = 0;
      return;
    }
    const top = move.offsetTop - box.offsetTop;
    if (top < box.scrollTop || top + move.offsetHeight > box.scrollTop + box.clientHeight) {
      box.scrollTop = top - box.clientHeight / 2;
    }
  }, [current, game]);

  return (
    <div className="moves" ref={list} role="group" aria-label="Moves">
      {lines.length === 0 && <p className="hint">Play a move on the board, or load a game.</p>}
      {lines.map(({ depth, tokens }, index) => (
        <p
          key={index}
          className={depth ? "variation" : undefined}
          style={{ marginInlineStart: `${Math.min(depth, 6) * 0.9}rem` }}
        >
          {tokens.map((token) =>
            token.kind === "comment" ? (
              <span key={token.key} className="comment">
                {token.text}{" "}
              </span>
            ) : (
              // The space sits outside the unbreakable move, so lines can wrap there.
              <Fragment key={token.id}>
                <span className="move">
                  {token.number && <span className="number">{token.number}</span>}
                  <button
                    type="button"
                    aria-current={token.id === current ? "step" : undefined}
                    onClick={() => onSelect(token.id)}
                  >
                    {token.text}
                  </button>
                </span>{" "}
              </Fragment>
            ),
          )}
        </p>
      ))}
    </div>
  );
});

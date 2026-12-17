import { Chessground } from "@lichess-org/chessground";
import type { Api } from "@lichess-org/chessground/api";
import type { Key } from "@lichess-org/chessground/types";
import { useCallback, useEffect, useRef, useState } from "react";

const PROMOTIONS = [
  ["q", "Queen"],
  ["r", "Rook"],
  ["b", "Bishop"],
  ["n", "Knight"],
] as const;

export interface BoardProps {
  fen: string;
  orientation: "white" | "black";
  turn: "white" | "black";
  check: boolean;
  /** Legal destinations by square, or null while moves are not available. */
  dests: Record<string, string[]> | null;
  promotions: string[];
  lastMove: string | null;
  highlight: { squares: string[]; arrows: [string, string][] } | null;
  /** Resolves to false if the move could not be played. */
  onMove: (uci: string) => Promise<boolean>;
}

export function Board(props: BoardProps) {
  const { fen, orientation, turn, check, dests, lastMove, highlight } = props;
  const element = useRef<HTMLDivElement>(null);
  const ground = useRef<Api | null>(null);
  const latest = useRef(props);
  latest.current = props;
  const [promoting, setPromoting] = useState<string | null>(null);

  const sync = useCallback(() => {
    const now = latest.current;
    const last = now.lastMove && now.lastMove !== "0000" ? now.lastMove : null;
    ground.current?.set({
      fen: now.fen,
      orientation: now.orientation,
      turnColor: now.turn,
      check: now.check,
      lastMove: last ? [last.slice(0, 2) as Key, last.slice(2, 4) as Key] : undefined,
      movable: {
        color: now.dests ? now.turn : undefined,
        dests: new Map(Object.entries(now.dests ?? {})) as Map<Key, Key[]>,
      },
    });
  }, []);

  const send = useCallback(
    async (uci: string) => {
      if (!(await latest.current.onMove(uci))) sync();
    },
    [sync],
  );

  useEffect(() => {
    const api = Chessground(element.current!, {
      movable: {
        free: false,
        showDests: true,
        rookCastle: false,
        events: {
          after: (from, to) => {
            if (latest.current.promotions.includes(from + to)) setPromoting(from + to);
            else void send(from + to);
          },
        },
      },
      premovable: { enabled: false },
      animation: { duration: 150 },
    });
    ground.current = api;
    sync();
    return () => {
      api.destroy();
      ground.current = null;
    };
  }, [send, sync]);

  useEffect(() => {
    setPromoting(null);
    sync();
  }, [fen, orientation, turn, check, dests, lastMove, sync]);

  useEffect(() => {
    ground.current?.setAutoShapes([
      ...(highlight?.squares ?? []).map((square) => ({ orig: square as Key, brush: "green" })),
      ...(highlight?.arrows ?? []).map(([from, to]) => ({
        orig: from as Key,
        dest: to as Key,
        brush: "blue",
      })),
    ]);
  }, [highlight]);

  const cancel = () => {
    setPromoting(null);
    sync();
  };

  return (
    <div className="board">
      <div ref={element} className="board-squares" />
      {promoting && (
        <div
          className="promotion"
          role="dialog"
          aria-label="Choose a promotion piece"
          onKeyDown={(event) => event.key === "Escape" && cancel()}
        >
          {PROMOTIONS.map(([letter, name], index) => (
            <button
              key={letter}
              type="button"
              autoFocus={index === 0}
              onClick={() => {
                setPromoting(null);
                void send(promoting + letter);
              }}
            >
              {name}
            </button>
          ))}
          <button type="button" className="quiet" onClick={cancel}>
            Cancel
          </button>
        </div>
      )}
    </div>
  );
}

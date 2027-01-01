import { Chessground } from "@lichess-org/chessground";
import type { Api } from "@lichess-org/chessground/api";
import type { DrawBrushes, DrawShape } from "@lichess-org/chessground/draw";
import type { Key } from "@lichess-org/chessground/types";
import { type CSSProperties, useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  AID_BRUSHES,
  type AidArrow,
  brushOf,
  ringClasses,
  ringCss,
  sideAt,
  type SquareControl,
} from "./aids";
import { PROMOTIONS, ring } from "./promotion";
import { type BoardTheme, MARK_COLOURS } from "./themes";

/** A square, or an arrow if it has a `dest`. The player's are orange. The others take the colour of the
    side whose piece is on the square, or the square an arrow starts from: grey if it is empty. */
export interface BoardMark {
  orig: string;
  dest: string | null;
  source: "player" | "facts" | "tutor";
}

// The player draws with the library's first brush, so that drawing the same
// mark twice removes it. Its usual green would look like the tutor's.
const PLAYER_BRUSH = "green";
const BRUSHES = {
  [PLAYER_BRUSH]: { key: "player", color: MARK_COLOURS.player, opacity: 1, lineWidth: 10 },
  markWhite: { key: "markWhite", color: MARK_COLOURS.white, opacity: 1, lineWidth: 10 },
  markBlack: { key: "markBlack", color: MARK_COLOURS.black, opacity: 1, lineWidth: 10 },
  markNeither: { key: "markNeither", color: MARK_COLOURS.neither, opacity: 1, lineWidth: 10 },
  ...AID_BRUSHES,
};

const MARK_BRUSH = { white: "markWhite", black: "markBlack", neither: "markNeither" } as const;

const toShape =
  (fen: string) =>
  ({ orig, dest, source }: BoardMark): DrawShape => ({
    orig: orig as Key,
    dest: (dest ?? undefined) as Key | undefined,
    brush: source === "player" ? PLAYER_BRUSH : MARK_BRUSH[sideAt(fen, orig) ?? "neither"],
  });

const toAidShape = (arrow: AidArrow): DrawShape => ({
  orig: arrow.orig as Key,
  dest: arrow.dest as Key,
  brush: brushOf(arrow),
});

/** The classes of the squares that are not plain: the piece described, and the rings of the attacked. */
const highlights = (selected: string | null, rings: Map<string, string>): Map<Key, string> => {
  const classes = new Map(rings) as Map<Key, string>;
  if (selected) {
    const also = classes.get(selected as Key);
    classes.set(selected as Key, also ? `described ${also}` : "described");
  }
  return classes;
};

export interface BoardProps {
  fen: string;
  orientation: "white" | "black";
  turn: "white" | "black";
  check: boolean;
  /** Legal destinations by square, or null while moves are not available. */
  dests: Record<string, string[]> | null;
  promotions: string[];
  lastMove: string | null;
  /** What the player has drawn. */
  drawn: BoardMark[];
  onDraw: (marks: BoardMark[]) => void;
  /** Marks from the app, which the player cannot draw over or erase. */
  marks: BoardMark[];
  /** Whether a plain drag draws, for screens without a right button. */
  drawing: boolean;
  /** What each piece attacks and defends, drawn under the app's marks (ADR 25). Empty when the aid is off. */
  attacks: AidArrow[];
  /** Who attacks each square, drawn as rings inside it (ADR 25). Empty when the aid is off. */
  control: SquareControl[];
  /** The square of the piece being described, which is outlined. */
  selected: string | null;
  /** The colours of the squares. */
  theme: BoardTheme;
  /** Told each square the player clicks, with or without a piece on it. */
  onSelect: (square: string) => void;
  /** Resolves to false if the move could not be played. */
  onMove: (uci: string) => Promise<boolean>;
}

export function Board(props: BoardProps) {
  const { fen, orientation, turn, check, dests, lastMove, drawn, marks, drawing, selected } = props;
  const { attacks, control } = props;
  const rings = useMemo(() => ringClasses(control), [control]);
  const ringRules = useMemo(() => ringCss(control), [control]);
  const ringsNow = useRef(rings);
  ringsNow.current = rings;
  const element = useRef<HTMLDivElement>(null);
  const ground = useRef<Api | null>(null);
  const latest = useRef(props);
  latest.current = props;
  const [promoting, setPromoting] = useState<string | null>(null);
  const [stroke, setStroke] = useState<BoardMark | null>(null);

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
      highlight: { custom: highlights(now.selected, ringsNow.current) },
      // Setting a position erases what is drawn, unless it is given again.
      drawable: { shapes: now.drawn.map(toShape(now.fen)) },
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
      events: { select: (square) => latest.current.onSelect(square) },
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
      drawable: {
        brushes: BRUSHES as unknown as DrawBrushes,
        eraseOnMovablePieceClick: false,
        onChange: (shapes) =>
          latest.current.onDraw(
            shapes.map(({ orig, dest }) => ({ orig, dest: dest ?? null, source: "player" })),
          ),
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
    ground.current?.set({ highlight: { custom: highlights(selected, rings) } });
  }, [selected, rings]);

  useEffect(() => {
    ground.current?.setShapes(drawn.map(toShape(fen)));
  }, [drawn, fen]);

  useEffect(() => {
    // The aids come first, so that the app's marks are drawn over them.
    ground.current?.setAutoShapes([
      ...attacks.map(toAidShape),
      ...[...marks, ...(stroke ? [stroke] : [])].map(toShape(fen)),
    ]);
  }, [attacks, marks, stroke, fen]);

  const squareAt = (event: { clientX: number; clientY: number }) =>
    ground.current?.getKeyAtDomPos([event.clientX, event.clientY]);

  const finishStroke = () => {
    if (!stroke) return;
    const others = drawn.filter((m) => m.orig !== stroke.orig || m.dest !== stroke.dest);
    props.onDraw(others.length < drawn.length ? others : [...drawn, stroke]);
    setStroke(null);
  };

  const cancel = () => {
    setPromoting(null);
    sync();
  };

  // The promotion choices stand in a ring round the square the pawn promotes on.
  const choosing = promoting ? ring(promoting.slice(2, 4), orientation) : null;
  const placed = (spot: { x: number; y: number }): CSSProperties => ({
    left: `${(spot.x * 100).toFixed(2)}%`,
    top: `${(spot.y * 100).toFixed(2)}%`,
  });

  return (
    <div
      className="board"
      style={{ "--board-light": props.theme.light, "--board-dark": props.theme.dark } as CSSProperties}
    >
      {ringRules && <style>{ringRules}</style>}
      <div ref={element} className="board-squares" />
      {drawing && (
        <div
          className="board-draw"
          onPointerDown={(event) => {
            const orig = event.isPrimary ? squareAt(event) : undefined;
            if (!orig) return;
            event.currentTarget.setPointerCapture(event.pointerId);
            setStroke({ orig, dest: null, source: "player" });
          }}
          onPointerMove={(event) => {
            if (!stroke) return;
            const over = squareAt(event);
            const dest = over && over !== stroke.orig ? over : null;
            if (dest !== stroke.dest) setStroke({ ...stroke, dest });
          }}
          onPointerUp={finishStroke}
          onPointerCancel={() => setStroke(null)}
          onContextMenu={(event) => event.preventDefault()}
        />
      )}
      {promoting && choosing && (
        <div
          className={`promotion for-${turn}`}
          role="dialog"
          aria-label="Choose a promotion piece"
          onKeyDown={(event) => event.key === "Escape" && cancel()}
        >
          {PROMOTIONS.map(([letter, name, glyph], index) => (
            <button
              key={letter}
              type="button"
              className="choice"
              style={placed(choosing.choices[index]!)}
              autoFocus={index === 0}
              aria-label={name}
              title={name}
              onClick={() => {
                setPromoting(null);
                void send(promoting + letter);
              }}
            >
              <span aria-hidden="true">{glyph}</span>
            </button>
          ))}
          <button
            type="button"
            className="quiet"
            style={placed(choosing.middle)}
            aria-label="Cancel"
            title="Cancel (Escape)"
            onClick={cancel}
          >
            <span aria-hidden="true">✕</span>
          </button>
        </div>
      )}
    </div>
  );
}

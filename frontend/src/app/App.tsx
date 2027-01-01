import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { AcePanels } from "../ace-panels/AcePanels";
import { Chat } from "../ace-panels/Chat";
import {
  inUse,
  NOT_STARTED,
  type Progress,
  readChecklist,
  requiredFor,
} from "../ace-panels/checklist";
import { ChecklistOptions } from "../ace-panels/ChecklistOptions";
import { closeMenu, Menu } from "../ace-panels/Menu";
import { PanelsOptions } from "../ace-panels/PanelsOptions";
import { ChecklistProgress } from "../ace-panels/ChecklistProgress";
import { Commentator, type Group, groupsDue, NOTHING } from "../ace-panels/commentary";
import { type Extras, FactLoader, type FactSheet, OPTIONAL } from "../ace-panels/facts";
import { askedGroups, isShown, readLayout, show } from "../ace-panels/layout";
import { allKept, type Kept, type Mark, NOTHING_KEPT, unique } from "../ace-panels/marks";
import { pieceAt, selectionAfter } from "../ace-panels/piece";
import { Board } from "../board/Board";
import { BoardColours } from "../board/BoardColours";
import { type Aids, aidsInWords, controlShown } from "../board/aids";
import { EvalBars } from "../board/EvalBars";
import { type Evaluation, evaluationInWords } from "../board/evaluation";
import { boardTheme, CUSTOM, readBoardTheme, readCustom } from "../board/themes";
import { annotated } from "./annotate";
import { findPosition, OPEN, readShared, type Shared } from "./bookmark";
import { api, type Position, type Settings } from "./api";
import { detect, download, readText } from "./files";
import { AttacksIcon, ClearIcon, ControlIcon, DrawIcon, EndIcon, EvalIcon, FlipIcon, ForwardIcon, BackIcon, Logo, MenuIcon, StartIcon } from "./icons";
import { FOLD_NAMES, FOLDS, readFolded, toggled } from "./folds";
import { type Choice, FilesPage } from "./FilesPage";
import { MoveList } from "./MoveList";
import { AiSettings } from "./AiSettings";
import { BOARD, FILES_PAGE, hashOf, type Place, placeOf } from "./pages";
import { SettingsPage } from "./SettingsPage";
import { Version } from "./Version";
import { commitOf, type Visitor } from "./session";
import { follow, LOG_ADDRESS } from "./backendLog";
import {
  against,
  type BotMove,
  botToMove,
  nameOf,
  noteKey,
  pickSide,
  type Playing,
  problem,
  readBot,
} from "./bot";
import { PlayMenu } from "./PlayMenu";
import { addMove, childByMove, emptyGame, type Game, header, history, lineEnd, place } from "./tree";

interface Session {
  /** Changes whenever a different game is loaded. */
  key: number;
  game: Game;
  current: number;
  /** Has moves that have not been exported. */
  unsaved: boolean;
}

const NO_ARROWS: Aids["arrows"] = [];
const NO_CONTROL: Aids["control"] = [];

type Notice = { kind: "error" | "info"; lines: string[] } | null;

/** How long to stay on a position before it is analyzed automatically. */
const PAUSE_MS = 1500;

const LAYOUT_KEY = "ace.layout";
const CHECKLIST_KEY = "ace.checklist";
const TABLEBASE_KEY = "ace.tablebase";
const LOG_KEY = "ace.log";
const BOT_KEY = "ace.bot";
const BOARD_KEY = "ace.board";
const BOARD_CUSTOM_KEY = "ace.board.custom";
const FOLDS_KEY = "ace.folded";

/** Whether endgames may be looked up on Lichess. Null until the user has answered. */
type Lookups = "allow" | "refuse" | null;
const readLookups = (saved: string | null): Lookups =>
  saved === '"allow"' ? "allow" : saved === '"refuse"' ? "refuse" : null;

const message = (error: unknown) => (error instanceof Error ? error.message : String(error));

/** State that the browser remembers between visits. */
function useRemembered<T>(key: string, read: (saved: string | null) => T) {
  const [value, setValue] = useState(() => {
    try {
      return read(localStorage.getItem(key));
    } catch {
      return read(null);
    }
  });
  useEffect(() => {
    try {
      localStorage.setItem(key, JSON.stringify(value));
    } catch {
      // Storage can be turned off. The value then lasts until the page closes.
    }
  }, [key, value]);
  return [value, setValue] as const;
}

export function App({ visitor }: { visitor: Visitor }) {
  const hosted = visitor.mode === "hosted";
  const [session, setSession] = useState<Session>(() => ({
    key: 0,
    game: emptyGame(),
    current: 0,
    unsaved: false,
  }));
  const latest = useRef(session);
  latest.current = session;
  const [position, setPosition] = useState<Position | null>(null);
  const positions = useRef(new Map<string, Position>());
  const [orientation, setOrientation] = useState<"white" | "black">("white");
  const [input, setInput] = useState("");
  const [choice, setChoice] = useState<Choice | null>(null);
  const [notice, setNotice] = useState<Notice>(null);
  const [busy, setBusy] = useState(false);
  const [sheet, setSheet] = useState<FactSheet | null>(null);
  const [factsError, setFactsError] = useState<string | null>(null);
  const [facts] = useState(() => new FactLoader(api.facts));
  const [, redraw] = useState(0);
  const [commentator] = useState(
    () => new Commentator(api.analyze, () => redraw((count) => count + 1)),
  );
  const [settings, setSettings] = useState<Settings | null>(null);
  // Never remembered between visits, because it spends requests.
  const [automatic, setAutomatic] = useState(false);
  const [appMarks, setAppMarks] = useState(true);
  const [pointed, setPointed] = useState<Mark[]>([]);
  const [drawing, setDrawing] = useState(false);
  // The visual aids (ADR 25). Off at first, and never remembered between visits.
  const [showAttacks, setShowAttacks] = useState(false);
  const [showControl, setShowControl] = useState(false);
  // The evaluation bars (ADR 26). Off at first, and never remembered, like the aids.
  const [showEval, setShowEval] = useState(false);
  /** Stockfish's three best lines by position, as the backend found them. */
  const [evaluations, setEvaluations] = useState<Record<string, Evaluation>>({});
  /** What was said the last time Stockfish could not answer, and for which position. */
  const [evalProblem, setEvalProblem] = useState<{ fen: string; found: Evaluation } | null>(null);
  /** The aids' data by position, as the backend worked it out. */
  const [aids, setAids] = useState<Record<string, Aids>>({});
  /** The square last clicked, by position: a piece's or an empty one. **Control** rings what it controls. */
  const [clicked, setClicked] = useState<Record<string, string | null>>({});
  /** Marks by position. Cleared when another game is loaded. */
  const [kept, setKept] = useState<Record<string, Kept>>({});
  /** The square of the piece being described, by position. Cleared when another game is loaded. */
  const [selections, setSelections] = useState<Record<string, string | null>>({});
  const [pieceSheet, setPieceSheet] = useState<{ key: string; sheet: FactSheet } | null>(null);
  const [pieceFacts] = useState(() => new FactLoader(api.facts));
  const [chosenLayout, setLayout] = useRemembered(LAYOUT_KEY, readLayout);
  const [checklist, setChecklist] = useRemembered(CHECKLIST_KEY, readChecklist);
  const [lookups, setLookups] = useRemembered(TABLEBASE_KEY, readLookups);
  /** Whether the backend's log is printed in the browser's console. */
  const [showLog, setShowLog] = useRemembered(LOG_KEY, (saved) => saved === "true");
  useEffect(() => {
    // A hosted copy does not offer the log: it holds every user's requests (ADR 21).
    if (!showLog || hosted) return;
    return follow(() => new EventSource(LOG_ADDRESS), console);
  }, [showLog, hosted]);
  /** The opponent, level and side last chosen. A game in progress is not remembered. */
  const [botChoice, setBotChoice] = useRemembered(BOT_KEY, readBot);
  const [boardColours, setBoardColours] = useRemembered(BOARD_KEY, readBoardTheme);
  const [ownColours, setOwnColours] = useRemembered(BOARD_CUSTOM_KEY, readCustom);
  // The rows folded away while they are not in use.
  const [folded, setFolded] = useRemembered(FOLDS_KEY, readFolded);
  // Where the panels draw the Analyze position button: the header.
  const [analyzeSlot, setAnalyzeSlot] = useState<HTMLElement | null>(null);
  const theme = boardTheme(boardColours, ownColours);
  const [playing, setPlaying] = useState<Playing | null>(null);
  const [thinking, setThinking] = useState(false);
  /** What each bot move came with, by where it was played. Cleared with the game. */
  const [botNotes, setBotNotes] = useState<Record<string, BotMove>>({});
  const [stockfish, setStockfish] = useState(false);
  /** The checklist by position. Cleared when another game is loaded. */
  const [progress, setProgress] = useState<Record<string, Progress>>({});
  /** The position the player tried to leave before finishing its checklist. */
  const [refused, setRefused] = useState<string | null>(null);
  const [showing, setShowing] = useState<Place>(() => placeOf(location.hash));
  const onFiles = showing.page === "files";
  const onBoardPage = showing.page === "board";
  const [withAnalysis, setWithAnalysis] = useState(false);

  const { game, current } = session;
  const node = game.nodes[current]!;
  const ready = position?.fen === node.fen ? position : null;
  const turn = node.fen.split(" ")[1] === "b" ? "black" : "white";

  const locked = inUse(checklist);
  const layout = useMemo(() => show(chosenLayout, inUse(checklist), true), [chosenLayout, checklist]);
  const studied = progress[node.fen] ?? NOT_STARTED;
  const required = useMemo(
    // A finished game has no move to prepare.
    () => (ready?.outcome ? [] : requiredFor(checklist, turn)),
    [ready?.outcome, checklist, turn],
  );
  const covered = useMemo(
    () => required.filter((name) => !studied.done.includes(name)),
    [required, studied],
  );
  const study = (change: (now: Progress) => Partial<Progress>) =>
    setProgress((all) => {
      const now = all[node.fen] ?? NOT_STARTED;
      return { ...all, [node.fen]: { ...now, ...change(now) } };
    });
  const waiting = useRef(false);
  waiting.current = covered.length > 0 && !studied.skipped;
  /** Whether the checklist still holds the player here. Says so if it does. */
  const held = useCallback(() => {
    const { game, current } = latest.current;
    if (waiting.current) setRefused(game.nodes[current]!.fen);
    return waiting.current;
  }, []);

  useEffect(() => {
    const known = positions.current.get(node.fen);
    if (known) {
      setPosition(known);
      return;
    }
    const controller = new AbortController();
    api
      .position(node.fen, controller.signal)
      .then((loaded) => {
        positions.current.set(node.fen, loaded);
        setPosition(loaded);
      })
      .catch((error) => {
        if (!controller.signal.aborted) setNotice({ kind: "error", lines: [message(error)] });
      });
    return () => controller.abort();
  }, [node.fen]);

  const before = history(game, current).join("|");
  const cards = OPTIONAL.filter((name) => isShown(layout, name)).join(" ");
  const extras: Extras = useMemo(
    () => ({ cards: cards ? cards.split(" ") : [], online: lookups === "allow" }),
    [cards, lookups],
  );
  useEffect(() => {
    setFactsError(null);
    void facts.open(
      node.fen,
      before ? before.split("|") : [],
      setSheet,
      (error) => {
        // Never leave another position's facts on show.
        setSheet(null);
        setFactsError(message(error));
      },
      extras,
    );
    return () => facts.cancel();
  }, [facts, node.fen, before, extras]);

  // The selected piece has facts of its own, so that selecting one leaves the other panels alone.
  const chosen = selections[node.fen] ?? null;
  const selected = chosen && pieceAt(node.fen, chosen) && isShown(layout, "piece") ? chosen : null;
  const pieceKey = `${node.fen}|${before}|${selected}`;
  const pieceExtras: Extras = useMemo(() => ({ ...extras, piece: selected }), [extras, selected]);
  useEffect(() => {
    if (!selected) return;
    void pieceFacts.open(
      node.fen,
      before ? before.split("|") : [],
      (found) => setPieceSheet({ key: pieceKey, sheet: found }),
      () => setPieceSheet(null),
      pieceExtras,
    );
    return () => pieceFacts.cancel();
  }, [pieceFacts, node.fen, before, selected, pieceKey, pieceExtras]);
  const pieceFound = selected && pieceSheet?.key === pieceKey ? pieceSheet.sheet.panels.piece : undefined;
  const shownSheet = useMemo(
    () =>
      sheet && pieceFound ? { ...sheet, panels: { ...sheet.panels, piece: pieceFound } } : sheet,
    [sheet, pieceFound],
  );

  useEffect(() => {
    api.settings().then(setSettings, () => {
      // The facts request reports a backend that isn't running.
    });
    api.health().then(
      (health) => setStockfish(health.bot_stockfish),
      () => undefined,
    );
  }, []);

  // The bot answers at the end of a line, when it is its turn (ADR 19).
  const botTurn = botToMove(playing, session.key, turn, ready?.outcome, node.children.length);
  useEffect(() => {
    if (!botTurn || !playing) return;
    const controller = new AbortController();
    const from = latest.current;
    const stop = (lines: string[]) => {
      setPlaying(null);
      setNotice({ kind: "error", lines });
    };
    setThinking(true);
    api
      .botMove(node.fen, before ? before.split("|") : [], playing.opponent, controller.signal)
      .then((found) => {
        if (controller.signal.aborted) return;
        const { move } = found;
        if (!move) return stop(problem(found, playing.name));
        setBotNotes((all) => ({ ...all, [noteKey(from.current, move.uci)]: found }));
        setSession((now) => {
          if (now.key !== from.key) return now;
          const added = addMove(now.game, from.current, move);
          const stayed = now.current === from.current;
          return {
            ...now,
            game: added.game,
            current: stayed ? added.id : now.current,
            unsaved: true,
          };
        });
      })
      .catch((error) => {
        if (!controller.signal.aborted) stop(problem({ error: message(error) } as BotMove, playing.name));
      })
      .finally(() => {
        if (!controller.signal.aborted) setThinking(false);
      });
    return () => {
      controller.abort();
      setThinking(false);
    };
  }, [botTurn, playing, node.fen, before]);
  const botNote = botNotes[noteKey(node.parent, node.uci)];

  const startGame = (fresh: boolean) => {
    if (fresh && !mayReplace()) return;
    const side = pickSide(botChoice.side);
    const opponent = { kind: botChoice.kind, level: botChoice.level };
    const started = { side, opponent, name: nameOf(opponent, settings?.model ?? "") };
    // "open" ends any game in progress, so the new one is set after it.
    if (fresh) open(against(emptyGame(), started), []);
    else setSession((now) => ({ ...now, game: against(now.game, started) }));
    setPlaying({ ...started, key: latest.current.key + (fresh ? 1 : 0) });
    setOrientation(side);
  };

  const earlier = before ? before.split("|") : [];
  const provider = settings?.providers.find((item) => item.id === settings.provider);

  const general = commentator.get(Commentator.key(node.fen, earlier));
  const aboutPiece = selected ? commentator.get(Commentator.key(node.fen, earlier, selected)) : NOTHING;
  const commentary = useMemo(
    () => ({
      results: { ...general.results, ...aboutPiece.results },
      running: [...general.running, ...aboutPiece.running],
      error: general.error ?? aboutPiece.error,
    }),
    [general, aboutPiece],
  );
  const groups = askedGroups(layout);
  const dueGroups = groupsDue(general, groups).join(" ");
  const due =
    automatic &&
    settings?.ready === true &&
    ready !== null &&
    ready.outcome === null &&
    // One at a time, so stepping through a game never builds up a queue.
    !commentator.busy &&
    covered.length === 0 &&
    dueGroups !== "";
  useEffect(() => {
    if (!due) return;
    const timer = setTimeout(
      () =>
        void commentator.run(
          node.fen,
          before ? before.split("|") : [],
          dueGroups.split(" ") as Group[],
          false,
          extras,
        ),
      PAUSE_MS,
    );
    return () => clearTimeout(timer);
  }, [due, dueGroups, commentator, node.fen, before, extras]);

  const annotate = () =>
    annotated(
      latest.current.game,
      ({ id, fen }) =>
        commentator.get(Commentator.key(fen, history(latest.current.game, id))).results,
      settings?.model ?? "",
    );
  const analyzed = annotate().count;

  const here = kept[node.fen] ?? NOTHING_KEPT;
  const aidsOn = showAttacks || showControl;
  const aidsHere = aidsOn ? aids[node.fen] : undefined;
  const clickedHere = clicked[node.fen] ?? null;
  const ringed = useMemo(
    () => (showControl && aidsHere ? controlShown(aidsHere.control, clickedHere) : NO_CONTROL),
    [showControl, aidsHere, clickedHere],
  );
  useEffect(() => {
    if (!aidsOn || aids[node.fen]) return;
    const controller = new AbortController();
    const fen = node.fen;
    api
      .aids(fen, controller.signal)
      .then((found) => setAids((all) => ({ ...all, [fen]: found })))
      .catch((error) => {
        if (!controller.signal.aborted) setNotice({ kind: "error", lines: [message(error)] });
      });
    return () => controller.abort();
  }, [aidsOn, aids, node.fen]);
  const evaluationHere = showEval ? evaluations[node.fen] : undefined;
  useEffect(() => {
    if (!showEval || evaluations[node.fen]) return;
    const controller = new AbortController();
    const fen = node.fen;
    api
      .evaluation(fen, controller.signal)
      .then((found) => {
        // A Stockfish that stopped is asked again the next time the position is opened.
        if (found.engine === "ready") setEvaluations((all) => ({ ...all, [fen]: found }));
        else if (!controller.signal.aborted) setEvalProblem({ fen, found });
      })
      .catch((error) => {
        if (!controller.signal.aborted) setNotice({ kind: "error", lines: [message(error)] });
      });
    return () => controller.abort();
  }, [showEval, evaluations, node.fen]);
  const evaluationShown = evaluationHere ?? (evalProblem?.fen === node.fen ? evalProblem.found : undefined);
  const keep = (fen: string, change: (now: Kept) => Partial<Kept>) =>
    setKept((all) => {
      const now = all[fen] ?? NOTHING_KEPT;
      return { ...all, [fen]: { ...now, ...change(now) } };
    });
  const onBoard = useMemo(() => allKept(here, appMarks), [here, appMarks]);
  const fromApp = useMemo(
    () =>
      appMarks ? unique([...pointed, ...onBoard.filter((mark) => mark.source !== "player")]) : [],
    [appMarks, pointed, onBoard],
  );

  useEffect(() => {
    const follow = () => setShowing(placeOf(location.hash));
    window.addEventListener("popstate", follow);
    return () => window.removeEventListener("popstate", follow);
  }, []);
  /** Shows a page. Moving between the tabs of Settings does not add to the browser's history. */
  const go = (to: Place) => {
    if (hashOf(to) !== location.hash) {
      const from = placeOf(location.hash);
      const address = hashOf(to) || location.pathname + location.search;
      if (from.page === "settings" && to.page === "settings") window.history.replaceState(null, "", address);
      else window.history.pushState(null, "", address);
    }
    if (to.page !== showing.page) window.scrollTo(0, 0);
    setShowing(to);
  };
  const turnTo = (files: boolean) => go(files ? FILES_PAGE : BOARD);
  const toAi = () => go({ page: "settings", tab: "ai" });

  const goTo = useCallback(
    (id: number) => setSession((now) => (now.current === id ? now : { ...now, current: id })),
    [],
  );

  const step = useCallback((where: "start" | "back" | "forward" | "end") => {
    const { game, current } = latest.current;
    const onward = where === "forward" || where === "end";
    if (onward && game.nodes[current]!.children.length && held()) return;
    setSession((now) => {
      const here = now.game.nodes[now.current]!;
      const target = {
        start: 0,
        back: here.parent ?? 0,
        forward: here.children[0] ?? here.id,
        end: lineEnd(now.game, here.id),
      }[where];
      return target === now.current ? now : { ...now, current: target };
    });
  }, [held]);

  useEffect(() => {
    const keys = { ArrowLeft: "back", ArrowRight: "forward", Home: "start", End: "end" } as const;
    const onKey = (event: KeyboardEvent) => {
      const target = event.target as HTMLElement;
      if (event.metaKey || event.ctrlKey || event.altKey) return;
      if (placeOf(location.hash).page !== "board") return;
      if (target.closest("input, textarea, select, details, [role=dialog], [role=separator]")) return;
      const where = keys[event.key as keyof typeof keys];
      if (!where) return;
      event.preventDefault();
      step(where);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [step]);

  const play = useCallback(async (uci: string) => {
    if (held()) return false;
    const from = latest.current;
    const known = childByMove(from.game, from.current, uci);
    if (known !== undefined) {
      setSession((now) => ({ ...now, current: known }));
      return true;
    }
    try {
      const move = await api.play(from.game.nodes[from.current]!.fen, uci);
      setSession((now) => {
        if (now.key !== from.key) return now;
        const added = addMove(now.game, from.current, move);
        const stayed = now.current === from.current;
        return {
          ...now,
          game: added.game,
          current: stayed ? added.id : now.current,
          unsaved: true,
        };
      });
      setNotice(null);
      return true;
    } catch (error) {
      setNotice({ kind: "error", lines: [message(error)] });
      return false;
    }
  }, [held]);

  const open = (next: Game, warnings: string[], current = 0) => {
    setSession((now) => ({ key: now.key + 1, game: next, current, unsaved: false }));
    setKept({});
    setSelections({});
    setClicked({});
    setProgress({});
    setPlaying(null);
    setBotNotes({});
    setRefused(null);
    setChoice(null);
    setInput("");
    turnTo(false);
    setNotice(warnings.length ? { kind: "info", lines: warnings } : null);
  };

  const mayReplace = () =>
    !latest.current.unsaved ||
    window.confirm("Moves you added have not been exported. Replace this game anyway?");

  /** Runs one load or export at a time and shows any problem. */
  const run = async (work: () => Promise<void>) => {
    if (busy) return;
    setBusy(true);
    setNotice(null);
    try {
      await work();
    } catch (error) {
      setNotice({ kind: "error", lines: [message(error)] });
    } finally {
      setBusy(false);
    }
  };

  const load = (text: string) =>
    run(async () => {
      const source = detect(text);
      if (source === "fen") {
        const loaded = await api.fromFen(text);
        if (mayReplace()) open(loaded, []);
        return;
      }
      const loaded = await (source === "lichess" ? api.fromLichess(text) : api.fromPgn(text));
      if (loaded.game) {
        if (mayReplace()) open(loaded.game, loaded.warnings);
      } else {
        turnTo(true);
        setChoice({ pgn: text, games: loaded.games, warnings: loaded.warnings });
      }
    });

  /** Opens what the bookmark found on a Lichess page. */
  const openShared = (shared: Shared | null) => {
    // Opening a link must never spend requests.
    setAutomatic(false);
    if (shared && "link" in shared && detect(shared.link) === "lichess") {
      void load(shared.link);
      return;
    }
    void run(async () => {
      if (!shared || "link" in shared) {
        throw new Error("The Open in ACE link could not be read. Try the bookmark again.");
      }
      const { fen, pgn } = shared;
      // The moves are a bonus, so any problem with them is ignored.
      const loaded = pgn ? await api.fromPgn(pgn).catch(() => null) : null;
      const at = loaded?.game ? findPosition(loaded.game, fen) : undefined;
      if (loaded?.game && at !== undefined) {
        if (mayReplace()) open(loaded.game, loaded.warnings, at);
        return;
      }
      const position = await api.fromFen(fen);
      if (mayReplace()) open(position, []);
    });
  };
  const receive = useRef(openShared);
  receive.current = openShared;
  useEffect(() => {
    const look = () => {
      if (!location.hash.startsWith(OPEN)) return;
      const shared = readShared(location.hash);
      window.history.replaceState(null, "", location.pathname);
      receive.current(shared);
    };
    look();
    window.addEventListener("hashchange", look);
    return () => window.removeEventListener("hashchange", look);
  }, []);

  const choose = (index: number) =>
    run(async () => {
      const loaded = await api.fromPgn(choice!.pgn, index);
      if (loaded.game && mayReplace()) open(loaded.game, loaded.warnings);
    });

  const copy = (what: string, text: () => Promise<string>, saved: boolean) =>
    run(async () => {
      const value = await text();
      try {
        await navigator.clipboard.writeText(value);
      } catch {
        throw new Error("The browser blocked copying. Use Download instead.");
      }
      if (saved) setSession((now) => ({ ...now, unsaved: false }));
      setNotice({ kind: "info", lines: [`${what} copied.`] });
    });

  const pgn = async () =>
    (await api.toPgn(withAnalysis ? annotate().game : latest.current.game)).pgn;
  const named = header(game, "White") !== "?" || header(game, "Black") !== "?";
  const details = [header(game, "Event"), header(game, "Date")].filter((v) => !v.startsWith("?"));

  const said = notice && (
    <div className={`notice ${notice.kind}`} role={notice.kind === "error" ? "alert" : "status"}>
      <div>
        {notice.lines.map((line, index) => (
          <p key={index}>{line}</p>
        ))}
      </div>
      <button type="button" className="quiet" aria-label="Dismiss" onClick={() => setNotice(null)}>
        ✕
      </button>
    </div>
  );

  return (
    <div
      className="app"
      onDragOver={(event) => event.preventDefault()}
      onDrop={(event) => {
        event.preventDefault();
        const file = event.dataTransfer.files[0];
        if (file) void readText(file).then(load, (e) => setNotice({ kind: "error", lines: [message(e)] }));
      }}
    >
      <header>
        <h1>
          <Logo />
          ACE Chess Tutor <Version />
        </h1>
        <div className="header-end">
          {hosted && (
            <span className="visitor">
              <span className="visitor-name">{visitor.email}</span>
              <button
                type="button"
                onClick={() => void api.signOut().then((next) => window.location.assign(next))}
              >
                Sign out
              </button>
            </span>
          )}
          <span className="header-slot" ref={setAnalyzeSlot} hidden={!onBoardPage} />
          <Menu name="Menu" label={<MenuIcon />} className="main-menu">
            <button
              type="button"
              onClick={(event) => {
                closeMenu(event.currentTarget);
                go({ page: "settings", tab: "view" });
              }}
            >
              Settings
            </button>
            <button
              type="button"
              onClick={(event) => {
                closeMenu(event.currentTarget);
                turnTo(true);
              }}
            >
              Load / Export
            </button>
          </Menu>
        </div>
      </header>
      {onFiles && (
        <FilesPage
          fen={node.fen}
          busy={busy}
          input={input}
          setInput={setInput}
          choice={choice}
          analyzed={analyzed}
          withAnalysis={withAnalysis}
          setWithAnalysis={setWithAnalysis}
          load={load}
          choose={choose}
          copy={copy}
          pgn={pgn}
          onDownloadPgn={() =>
            void run(async () => {
              download("game.pgn", await pgn(), "application/x-chess-pgn");
              setSession((now) => ({ ...now, unsaved: false }));
            })
          }
          onNew={() => mayReplace() && open(emptyGame(), [])}
          onCancelChoice={() => setChoice(null)}
          onFileError={(error) => setNotice({ kind: "error", lines: [message(error)] })}
          onBack={() => turnTo(false)}
        >
          {said}
        </FilesPage>
      )}
      {/* Kept while hidden, so that the chat and its replies are not lost. */}
      <main className="study" hidden={!onBoardPage}>
        <section className="board-column" aria-label="Board">
          <div className={`board-dock${showEval ? " with-eval" : ""}`}>
          <div className="board-row">
          {showEval && <EvalBars evaluation={evaluationShown} orientation={orientation} light={theme.light} />}
          <Board
            fen={node.fen}
            orientation={orientation}
            turn={turn}
            check={ready?.check ?? false}
            dests={thinking ? null : (ready?.dests ?? null)}
            promotions={ready?.promotions ?? []}
            lastMove={node.uci}
            drawn={here.player}
            onDraw={(player) => keep(node.fen, () => ({ player }))}
            marks={fromApp}
            selected={selected}
            onSelect={(square) => {
              setSelections((all) => ({ ...all, [node.fen]: selectionAfter(node.fen, square) }));
              // A second click on an empty square takes its rings away again.
              setClicked((all) => ({
                ...all,
                [node.fen]: all[node.fen] === square && !pieceAt(node.fen, square) ? null : square,
              }));
            }}
            drawing={drawing}
            attacks={showAttacks ? (aidsHere?.arrows ?? NO_ARROWS) : NO_ARROWS}
            control={ringed}
            theme={theme}
            onMove={play}
          />
          </div>
          <div className="controls" hidden={folded.includes("controls")}>
            <div className="stepper" role="group" aria-label="Step through the game">
              <button type="button" aria-label="Start" title="Start (Home)" disabled={current === 0} onClick={() => step("start")}>
                <StartIcon />
              </button>
              <button type="button" aria-label="Back" title="Back (←)" disabled={current === 0} onClick={() => step("back")}>
                <BackIcon />
              </button>
              <button type="button" aria-label="Forward" title="Forward (→)" disabled={!node.children.length} onClick={() => step("forward")}>
                <ForwardIcon />
              </button>
              <button type="button" aria-label="End" title="End (End)" disabled={!node.children.length} onClick={() => step("end")}>
                <EndIcon />
              </button>
            </div>
            <button
              type="button"
              aria-pressed={drawing}
              title="Draw squares and arrows by dragging. With a mouse, you can also drag with the right button at any time."
              onClick={() => setDrawing((on) => !on)}
            >
              <DrawIcon />
              <span className="label">
                Draw
              </span>
            </button>
            <button
              type="button"
              aria-pressed={showAttacks}
              title="Show the enemy pieces every piece attacks. Blue is White and red is Black. A dashed arrow is an x-ray or a pin."
              onClick={() => setShowAttacks((on) => !on)}
            >
              <AttacksIcon />
              <span className="label">
                Attacks
              </span>
            </button>
            <button
              type="button"
              aria-pressed={showControl}
              title="Click a piece or a square to ring the squares it controls, once for each piece that attacks them. Blue is White and red is Black. The side with more attackers has the outside."
              onClick={() => setShowControl((on) => !on)}
            >
              <ControlIcon />
              <span className="label">
                Control
              </span>
            </button>
            <button
              type="button"
              aria-pressed={showEval}
              title="Show three evaluation bars beside the board, one for each of Stockfish's three best moves. The number is the best move's score, from White's side."
              onClick={() => setShowEval((on) => !on)}
            >
              <EvalIcon />
              <span className="label">
                Evaluation
              </span>
            </button>
            <button
              type="button"
              disabled={!allKept(here, true).length}
              onClick={() => keep(node.fen, () => NOTHING_KEPT)}
            >
              <ClearIcon />
              <span className="label">
                Clear marks
              </span>
            </button>
            <button type="button" onClick={() => setOrientation((o) => (o === "white" ? "black" : "white"))}>
              <FlipIcon />
              <span className="label">
                Flip board
              </span>
            </button>
            <BoardColours
              theme={theme}
              own={ownColours}
              onChange={setBoardColours}
              onCustom={(pair) => {
                setOwnColours(pair);
                setBoardColours(CUSTOM);
              }}
            />
          </div>
          </div>
          {aidsHere && !folded.includes("controls") && (
            <p className="hint aids-key" role="status">
              {aidsInWords(aidsHere, showAttacks, showControl, clickedHere)}
            </p>
          )}
          {showEval && !folded.includes("controls") && (
            <p className="hint aids-key" role="status">
              {evaluationInWords(evaluationShown)}
            </p>
          )}
          <div className="row play" hidden={folded.includes("play")}>
            <PlayMenu
              choice={botChoice}
              onChange={setBotChoice}
              model={settings?.ready ? settings.model : ""}
              paid={provider?.cost === "paid"}
              stockfish={stockfish}
              canPlayOn={ready !== null && ready.outcome === null}
              onStart={startGame}
            />
            {playing && playing.key === session.key && (
              <>
                <span className="hint" role="status">
                  You play {playing.side === "white" ? "White" : "Black"} against {playing.name}
                  {thinking && ". It is thinking…"}
                </span>
                <button type="button" onClick={() => setPlaying(null)}>
                  Stop playing
                </button>
              </>
            )}
            <p className="status" role="status" data-turn={ready?.outcome ? undefined : turn}>
              {ready?.outcome ?? `${turn === "black" ? "Black" : "White"} to move${ready?.check ? ", in check" : ""}`}
            </p>
          </div>
          {botNote && (
            <div className="bot-said" role="status">
              <p>
                <strong>{botNote.by}</strong> played {node.san}
                {botNote.stand_in && ", standing in for the opponent you chose"}.
              </p>
              {botNote.why.length > 0 && (
                <ul className="ace-facts">
                  {botNote.why.map((item) => (
                    <li key={item.name}>{item.text}</li>
                  ))}
                </ul>
              )}
              {botNote.reason && <p className="ace-ai">{botNote.reason}</p>}
              {botNote.facts.length > 0 && (
                <ul className="ace-facts">
                  {botNote.facts.map((fact) => (
                    <li key={fact.id}>{fact.text}</li>
                  ))}
                </ul>
              )}
              {botNote.denied && <p className="hint">Not used: {botNote.denied.join(" ")}</p>}
            </div>
          )}
          {locked.length > 0 && (
            <ChecklistProgress
              required={required}
              progress={studied}
              refused={refused === node.fen}
              onSkip={() => study(() => ({ skipped: true }))}
            />
          )}
          {onBoardPage && said}

          <Chat
            key={session.key}
            fen={node.fen}
            history={earlier}
            place={place(node)}
            ask={(...question) => api.ask(...question, pieceExtras)}
            marks={onBoard}
            drawnBy={appMarks ? (here.tutor?.entry ?? null) : null}
            onDrawing={(fen, tutor) => {
              if (tutor) setAppMarks(true);
              keep(fen, () => ({ tutor }));
            }}
            onKeyNeeded={settings && !settings.ready ? toAi : null}
          />
        </section>

        <section className="game-column" aria-label="Game">
          {named && (
            <div className="players">
              <h2>
                {header(game, "White")} – {header(game, "Black")}{" "}
                <span className="result">{header(game, "Result")}</span>
              </h2>
              {details.length > 0 && <p>{details.join(", ")}</p>}
            </div>
          )}
          <div className="moves-fold" hidden={folded.includes("game")}>
            <MoveList game={game} current={current} onSelect={goTo} />
          </div>

          <AcePanels
            sheet={shownSheet}
            piece={
              selected
                ? {
                    name: pieceAt(node.fen, selected)!,
                    note: onBoard.some(
                      (mark) => mark.source === "tutor" && !mark.dest && mark.orig === selected,
                    )
                      ? "marked by the tutor"
                      : undefined,
                  }
                : null
            }
            factsError={factsError}
            analyzeIn={analyzeSlot}
            onPanels={() => go({ page: "settings", tab: "panels" })}
            commentary={commentary}
            layout={layout}
            onLayout={setLayout}
            onPoint={setPointed}
            locked={locked}
            covered={covered}
            onDone={(name) => study(({ done }) => ({ done: [...done, name] }))}
            notice={
              sheet?.ask_tablebase &&
              lookups === null && (
                <div className="notice" role="group" aria-label="Endgame lookups">
                  <p>
                    The exact result of this endgame is known. Looking it up sends the position to
                    Lichess. Allow that for endgames with 7 or fewer pieces?
                  </p>
                  <div className="row">
                    <button type="button" className="primary" onClick={() => setLookups("allow")}>
                      Allow
                    </button>
                    <button type="button" onClick={() => setLookups("refuse")}>
                      Don&apos;t allow
                    </button>
                  </div>
                </div>
              )
            }
            pinned={Object.keys(here.pinned)}
            onPin={(text, marks) =>
              keep(node.fen, ({ pinned }) => {
                const { [text]: had, ...others } = pinned;
                return { pinned: had ? others : { ...pinned, [text]: marks } };
              })
            }
            onAnalyze={(group) =>
              settings && !settings.ready
                ? toAi()
                : group === "pce"
                  ? selected &&
                    void commentator.run(
                      node.fen,
                      earlier,
                      [group],
                      // The first time is a plain request. After that it asks again.
                      aboutPiece.results.piece !== undefined,
                      pieceExtras,
                      selected,
                    )
                  : void commentator.run(
                      node.fen,
                      earlier,
                      group ? [group] : groups,
                      group !== undefined,
                      extras,
                    )
            }
          >
            {settings && !settings.ready && (
              <span className="hint">
                Finish setting up {provider?.name} to use AI analysis.{" "}
                <button type="button" onClick={toAi}>
                  Settings
                </button>
              </span>
            )}
            {automatic && (
              <span className="hint" role="status">
                Analyzing every position you stay on.
              </span>
            )}
          </AcePanels>
        </section>
      </main>
      {showing.page === "settings" && (
        <SettingsPage
          tab={showing.tab}
          onTab={(tab) => go({ page: "settings", tab })}
          onBack={() => go(BOARD)}
          panes={{
            view: (
              <div className="ace-options">
                <h3>On the page</h3>
                {FOLDS.map((name) => (
                  <label key={name}>
                    <input
                      type="checkbox"
                      checked={!folded.includes(name)}
                      onChange={() => setFolded((now) => toggled(now, name))}
                    />
                    {FOLD_NAMES[name]}
                  </label>
                ))}
                <label>
                  <input
                    type="checkbox"
                    checked={appMarks}
                    onChange={(event) => setAppMarks(event.target.checked)}
                  />
                  Show on board
                </label>
                <p className="hint">
                  A row you turn off is hidden until you turn it on again here. The arrow keys
                  still step through the game. Show on board draws the marks of the facts and the
                  tutor on the board: blue for White&apos;s piece, red for Black&apos;s, and grey on an
                  empty square. It is on whenever you open the page.
                </p>
              </div>
            ),
            panels: <PanelsOptions layout={layout} onLayout={setLayout} locked={locked} />,
            checklist: <ChecklistOptions checklist={checklist} onChange={setChecklist} />,
            ai: settings ? (
              <AiSettings
                settings={settings}
                hosted={hosted}
                lookups={lookups === "allow"}
                onLookups={(allowed) => setLookups(allowed ? "allow" : "refuse")}
                log={showLog}
                onLog={setShowLog}
                automatic={automatic}
                onAutomatic={setAutomatic}
                requests={groups.length}
                onCleared={() => {
                  setAutomatic(false);
                  commentator.clear();
                }}
                onChange={(next) => {
                  if (
                    next.provider !== settings.provider ||
                    next.model !== settings.model ||
                    next.custom_url !== settings.custom_url
                  ) {
                    commentator.clear();
                  }
                  setSettings(next);
                }}
              />
            ) : (
              <p className="hint">The settings could not be read from the backend.</p>
            ),
          }}
        />
      )}
      {hosted && (
        <footer>
          ACE is free software under the GPL.{" "}
          <a href={visitor.source} target="_blank" rel="noreferrer">
            Source{commitOf(visitor.source) ? ` at ${commitOf(visitor.source)}` : ""}
          </a>
          . Positions and questions pass through this server to the AI provider you choose.
        </footer>
      )}
    </div>
  );
}

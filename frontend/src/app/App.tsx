import { useCallback, useEffect, useRef, useState } from "react";
import { AcePanels } from "../ace-panels/AcePanels";
import { Chat } from "../ace-panels/Chat";
import { Commentator } from "../ace-panels/commentary";
import { FactLoader, type FactSheet } from "../ace-panels/facts";
import { Board } from "../board/Board";
import { api, type GameSummary, type Position, type Settings } from "./api";
import { detect, download, readText } from "./files";
import { MoveList } from "./MoveList";
import { SettingsDialog } from "./SettingsDialog";
import { addMove, childByMove, emptyGame, type Game, header, history, lineEnd, place } from "./tree";

interface Session {
  /** Changes whenever a different game is loaded. */
  key: number;
  game: Game;
  current: number;
  /** Has moves that have not been exported. */
  unsaved: boolean;
}

interface Choice {
  pgn: string;
  games: GameSummary[];
  warnings: string[];
}

type Notice = { kind: "error" | "info"; lines: string[] } | null;

const message = (error: unknown) => (error instanceof Error ? error.message : String(error));

export function App() {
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
  const [choosing, setChoosing] = useState(false);
  const filePicker = useRef<HTMLInputElement>(null);

  const { game, current } = session;
  const node = game.nodes[current]!;
  const ready = position?.fen === node.fen ? position : null;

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
  useEffect(() => {
    setFactsError(null);
    void facts.open(node.fen, before ? before.split("|") : [], setSheet, (error) => {
      // Never leave another position's facts on show.
      setSheet(null);
      setFactsError(message(error));
    });
    return () => facts.cancel();
  }, [facts, node.fen, before]);

  useEffect(() => {
    api.settings().then(setSettings, () => {
      // The facts request reports a backend that isn't running.
    });
  }, []);

  const earlier = before ? before.split("|") : [];
  const provider = settings?.providers.find((item) => item.id === settings.provider);

  const goTo = useCallback(
    (id: number) => setSession((now) => (now.current === id ? now : { ...now, current: id })),
    [],
  );

  const step = useCallback((where: "start" | "back" | "forward" | "end") => {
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
  }, []);

  useEffect(() => {
    const keys = { ArrowLeft: "back", ArrowRight: "forward", Home: "start", End: "end" } as const;
    const onKey = (event: KeyboardEvent) => {
      const target = event.target as HTMLElement;
      if (event.metaKey || event.ctrlKey || event.altKey) return;
      if (target.closest("input, textarea, select, [role=dialog]")) return;
      const where = keys[event.key as keyof typeof keys];
      if (!where) return;
      event.preventDefault();
      step(where);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [step]);

  const play = useCallback(async (uci: string) => {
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
  }, []);

  const open = (next: Game, warnings: string[]) => {
    setSession((now) => ({ key: now.key + 1, game: next, current: 0, unsaved: false }));
    setChoice(null);
    setInput("");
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
        setChoice({ pgn: text, games: loaded.games, warnings: loaded.warnings });
      }
    });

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

  const pgn = async () => (await api.toPgn(latest.current.game)).pgn;
  const named = header(game, "White") !== "?" || header(game, "Black") !== "?";
  const details = [header(game, "Event"), header(game, "Date")].filter((v) => !v.startsWith("?"));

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
        <h1>ACE Chess Tutor</h1>
      </header>
      <main>
        <section className="board-column" aria-label="Board">
          <Board
            fen={node.fen}
            orientation={orientation}
            turn={node.fen.split(" ")[1] === "b" ? "black" : "white"}
            check={ready?.check ?? false}
            dests={ready?.dests ?? null}
            promotions={ready?.promotions ?? []}
            lastMove={node.uci}
            onMove={play}
          />
          <div className="controls">
            <button type="button" aria-label="Start" title="Start (Home)" disabled={current === 0} onClick={() => step("start")}>
              ⏮
            </button>
            <button type="button" aria-label="Back" title="Back (←)" disabled={current === 0} onClick={() => step("back")}>
              ◀
            </button>
            <button type="button" aria-label="Forward" title="Forward (→)" disabled={!node.children.length} onClick={() => step("forward")}>
              ▶
            </button>
            <button type="button" aria-label="End" title="End (End)" disabled={!node.children.length} onClick={() => step("end")}>
              ⏭
            </button>
            <button type="button" onClick={() => setOrientation((o) => (o === "white" ? "black" : "white"))}>
              Flip board
            </button>
          </div>
          <p className="status" role="status">
            {ready?.outcome ?? `${node.fen.split(" ")[1] === "b" ? "Black" : "White"} to move${ready?.check ? ", in check" : ""}`}
          </p>
          {notice && (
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
          )}

          <Chat
            key={session.key}
            fen={node.fen}
            history={earlier}
            place={place(node)}
            ask={api.ask}
            onKeyNeeded={settings && !settings.ready ? () => setChoosing(true) : null}
          />

          {choice ? (
            <div className="card">
              <h3>Choose a game ({choice.games.length})</h3>
              {choice.warnings.map((line) => (
                <p key={line} className="hint">
                  {line}
                </p>
              ))}
              <ul className="choices">
                {choice.games.map((item) => (
                  <li key={item.index}>
                    <button type="button" disabled={busy} onClick={() => void choose(item.index)}>
                      <strong>
                        {item.white} – {item.black}
                      </strong>{" "}
                      {item.result}
                      <span className="hint">
                        {[item.event, item.date].filter((v) => !v.startsWith("?")).join(", ")}
                      </span>
                    </button>
                  </li>
                ))}
              </ul>
              <button type="button" onClick={() => setChoice(null)}>
                Cancel
              </button>
            </div>
          ) : (
            <form
              className="card"
              onSubmit={(event) => {
                event.preventDefault();
                if (input.trim()) void load(input);
              }}
            >
              <label htmlFor="load">Load a FEN, PGN or Lichess game link</label>
              <textarea
                id="load"
                rows={3}
                value={input}
                spellCheck={false}
                placeholder="Paste here, or drop a file anywhere on the page"
                onChange={(event) => setInput(event.target.value)}
              />
              <div className="row">
                <button type="submit" className="primary" disabled={busy || !input.trim()}>
                  {busy ? "Working…" : "Load"}
                </button>
                <button type="button" disabled={busy} onClick={() => filePicker.current?.click()}>
                  Open file…
                </button>
                <button type="button" disabled={busy} onClick={() => mayReplace() && open(emptyGame(), [])}>
                  New game
                </button>
                <input
                  ref={filePicker}
                  type="file"
                  accept=".pgn,.fen,.txt"
                  hidden
                  onChange={(event) => {
                    const file = event.target.files?.[0];
                    event.target.value = "";
                    if (file) void readText(file).then(load, (e) => setNotice({ kind: "error", lines: [message(e)] }));
                  }}
                />
              </div>
            </form>
          )}

          <div className="card">
            <h3>Export</h3>
            <code className="fen">{node.fen}</code>
            <div className="row">
              <button type="button" disabled={busy} onClick={() => void copy("FEN", async () => node.fen, false)}>
                Copy FEN
              </button>
              <button type="button" disabled={busy} onClick={() => download("position.fen", `${node.fen}\n`, "text/plain")}>
                Download FEN
              </button>
              <button type="button" disabled={busy} onClick={() => void copy("PGN", pgn, true)}>
                Copy PGN
              </button>
              <button
                type="button"
                disabled={busy}
                onClick={() =>
                  void run(async () => {
                    download("game.pgn", await pgn(), "application/x-chess-pgn");
                    setSession((now) => ({ ...now, unsaved: false }));
                  })
                }
              >
                Download PGN
              </button>
            </div>
          </div>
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
          <MoveList game={game} current={current} onSelect={goTo} />

          <AcePanels
            sheet={sheet}
            factsError={factsError}
            commentary={commentator.get(Commentator.key(node.fen, earlier))}
            onAnalyze={(group) =>
              settings && !settings.ready
                ? setChoosing(true)
                : void commentator.run(node.fen, earlier, group && [group], group !== undefined)
            }
          >
            {settings && (
              <>
                <button type="button" onClick={() => setChoosing(true)}>
                  Settings
                </button>
                <span className="hint">
                  {settings.ready
                    ? `${settings.model} on ${provider?.name}`
                    : `Add a ${provider?.name} API key to use AI analysis`}
                </span>
              </>
            )}
          </AcePanels>
        </section>
      </main>
      {choosing && settings && (
        <SettingsDialog
          settings={settings}
          onClose={() => setChoosing(false)}
          onChange={(next) => {
            if (next.provider !== settings.provider || next.model !== settings.model) {
              commentator.clear();
            }
            setSettings(next);
          }}
        />
      )}
    </div>
  );
}

import { type ReactNode, useRef } from "react";
import type { GameSummary } from "./api";
import { bookmark } from "./bookmark";
import { download, readText } from "./files";

export interface Choice {
  pgn: string;
  games: GameSummary[];
  warnings: string[];
}

interface Props {
  fen: string;
  busy: boolean;
  input: string;
  setInput: (text: string) => void;
  choice: Choice | null;
  /** How many positions have AI analysis. */
  analyzed: number;
  withAnalysis: boolean;
  setWithAnalysis: (include: boolean) => void;
  load: (text: string) => Promise<void>;
  choose: (index: number) => Promise<void>;
  copy: (what: string, text: () => Promise<string>, saved: boolean) => Promise<void>;
  pgn: () => Promise<string>;
  onDownloadPgn: () => void;
  onNew: () => void;
  onCancelChoice: () => void;
  onFileError: (error: unknown) => void;
  onBack: () => void;
  /** A message about the last load or export. */
  children: ReactNode;
}

/** Loading and exporting, on a page of its own. */
export function FilesPage(props: Props) {
  const { fen, busy, input, setInput, choice, analyzed, withAnalysis, setWithAnalysis } = props;
  const { load, choose, copy, pgn, onDownloadPgn, onNew, onCancelChoice, onFileError } = props;
  const filePicker = useRef<HTMLInputElement>(null);
  return (
    <main className="files-page">
      <div className="row">
        <button type="button" onClick={props.onBack}>
          ← Back to the board
        </button>
      </div>
      <h2>Load / Export</h2>
      {props.children}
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
          <button type="button" onClick={() => onCancelChoice()}>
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
            <button type="button" disabled={busy} onClick={() => onNew()}>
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
                if (file) void readText(file).then(load, (e) => onFileError(e));
              }}
            />
          </div>
        </form>
      )}

      <div className="card">
        <h3>Open from Lichess</h3>
        <p>
          Drag this button to your bookmarks bar. Click it there while you are on a Lichess game,
          study or analysis board.
        </p>
        <div className="row">
          <a
            className="bookmark"
            draggable
            // React refuses to set an address that is a script.
            ref={(link) => link?.setAttribute("href", bookmark(location.origin))}
            onClick={(event) => event.preventDefault()}
          >
            Open in ACE
          </a>
          <button
            type="button"
            disabled={busy}
            onClick={() =>
              void copy("Bookmark address", async () => bookmark(location.origin), false)
            }
          >
            Copy its address
          </button>
        </div>
        <p className="hint">
          If you can&apos;t drag it, copy its address and paste it into a new bookmark. Never use it
          for a game that is still being played, including correspondence games.
        </p>
      </div>

      <div className="card">
        <h3>Export</h3>
        <code className="fen">{fen}</code>
        <label className="option">
          <input
            type="checkbox"
            checked={withAnalysis}
            onChange={(event) => setWithAnalysis(event.target.checked)}
          />
          Add AI analysis to the PGN as comments ({analyzed}{" "}
          {analyzed === 1 ? "position" : "positions"} analyzed)
        </label>
        <div className="row">
          <button
            type="button"
            disabled={busy}
            onClick={() => void copy("FEN", async () => fen, false)}
          >
            Copy FEN
          </button>
          <button
            type="button"
            disabled={busy}
            onClick={() => download("position.fen", `${fen}\n`, "text/plain")}
          >
            Download FEN
          </button>
          <button type="button" disabled={busy} onClick={() => void copy("PGN", pgn, true)}>
            Copy PGN
          </button>
          <button type="button" disabled={busy} onClick={() => onDownloadPgn()}>
            Download PGN
          </button>
        </div>
      </div>
    </main>
  );
}

import { type ReactNode, useEffect, useMemo, useState } from "react";
import { type Commentary, type Group, type PanelResult } from "./commentary";
import { type Fact, type FactSheet, GROUPS } from "./facts";
import { type Highlight, highlightFor, type Pointed } from "./highlight";
import "./panels.css";

const title = (name: string) => name[0]!.toUpperCase() + name.slice(1);

interface Props {
  sheet: FactSheet | null;
  factsError: string | null;
  commentary: Commentary;
  /** Runs all groups, or asks again for one. */
  onAnalyze: (group?: Group) => void;
  /** Told what the panel or fact under the pointer, or with the focus, is about. */
  onHighlight: (highlight: Highlight | null) => void;
  /** Shown next to the Analyze button, such as the model's name. */
  children?: ReactNode;
}

/** The nine ACE panels. Shows whatever facts and commentary it is given. */
export function AcePanels({ sheet, factsError, commentary, onAnalyze, onHighlight, children }: Props) {
  const { results, running, error } = commentary;
  const [hovered, setHovered] = useState<Pointed | null>(null);
  const [focused, setFocused] = useState<Pointed | null>(null);
  const highlight = useMemo(
    () => highlightFor(hovered ?? focused, sheet?.panels ?? {}, results),
    [hovered, focused, sheet, results],
  );
  useEffect(() => onHighlight(highlight), [highlight, onHighlight]);
  const analyzed = Object.values(results).some((result) => result.section);
  // A blocked panel is finished: only Refresh asks the model for something new.
  const missing = GROUPS.some((group) =>
    group.panels.some((name) => !results[name]?.section && !results[name]?.denied),
  );
  return (
    <section className="ace" aria-label="ACE panels" aria-busy={sheet?.engine === "pending"}>
      <div className="ace-bar">
        <button
          type="button"
          className="primary"
          disabled={running.length > 0 || !missing}
          onClick={() => onAnalyze()}
        >
          {running.length ? "Analyzing…" : missing ? "Analyze position" : "Analyzed"}
        </button>
        {children}
        {sheet?.engine === "pending" && !factsError && (
          <span className="ace-pending">Stockfish is thinking…</span>
        )}
      </div>
      {factsError && (
        <p className="ace-note" role="alert">
          The panels could not be updated. {factsError}
        </p>
      )}
      {error && (
        <p className="ace-note" role="alert">
          {error}
        </p>
      )}
      {sheet?.engine === "unavailable" && (
        <p className="ace-note" role="status">
          Engine facts are missing. {sheet.engine_message}
        </p>
      )}
      {analyzed && (
        <p className="ace-warning">
          AI commentary can be wrong. Check it against the facts in each panel.
        </p>
      )}
      {GROUPS.map((group) => {
        const busy = running.includes(group.id);
        const asked = group.panels.some((name) => results[name]);
        return (
          <div key={group.id} className="ace-group" aria-busy={busy}>
            <h2>
              {group.name}
              {busy && <span className="ace-pending">Writing…</span>}
              {asked && !busy && (
                <button
                  type="button"
                  className="quiet"
                  aria-label={`Refresh ${group.name}`}
                  title="Ask the model again (uses one request)"
                  onClick={() => onAnalyze(group.id)}
                >
                  ↻ Refresh
                </button>
              )}
            </h2>
            <div className="ace-row">
              {group.panels.map((name) => (
                <article
                  key={name}
                  className="ace-panel"
                  aria-labelledby={`panel-${name}`}
                  onMouseOver={(event) => {
                    const on = (event.target as HTMLElement).closest<HTMLElement>("[data-fact]");
                    const fact = on?.dataset.fact;
                    setHovered((now) =>
                      now?.panel === name && now.fact === fact ? now : { panel: name, fact },
                    );
                  }}
                  onMouseLeave={() => setHovered(null)}
                  onFocus={() => setFocused({ panel: name })}
                  onBlur={() => setFocused(null)}
                >
                  <h3 id={`panel-${name}`}>{title(name)}</h3>
                  <div
                    className="ace-scroll"
                    tabIndex={0}
                    role="group"
                    aria-labelledby={`panel-${name}`}
                  >
                    <PanelBody facts={sheet?.panels[name] ?? []} result={results[name]} />
                  </div>
                </article>
              ))}
            </div>
          </div>
        );
      })}
    </section>
  );
}

function PanelBody({ facts, result }: { facts: Fact[]; result: PanelResult | undefined }) {
  const list = (
    <ul className="ace-facts">
      {facts.map((fact) => (
        <li key={fact.id} data-fact={fact.id}>
          {fact.text}
        </li>
      ))}
    </ul>
  );
  const section = result?.section;
  if (!section) {
    return (
      <>
        {result?.error && <p className="ace-failed">{result.error}</p>}
        {result?.denied && (
          <div className="ace-failed">
            <p>AI commentary blocked by policy:</p>
            <ul>
              {result.denied.map((reason) => (
                <li key={reason}>{reason}</li>
              ))}
            </ul>
          </div>
        )}
        {list}
      </>
    );
  }
  return (
    <>
      <p className="ace-summary">{section.summary}</p>
      {section.points.length > 0 && (
        <ul className="ace-points">
          {section.points.map((point, index) => (
            <li key={index}>{point.text}</li>
          ))}
        </ul>
      )}
      {section.lines.map((line, index) => (
        <p key={index} className="ace-line">
          {line.join(" ")}
        </p>
      ))}
      <details>
        <summary>Facts ({facts.length})</summary>
        {list}
      </details>
    </>
  );
}

import { type FactSheet, GROUPS } from "./facts";
import "./panels.css";

const title = (name: string) => name[0]!.toUpperCase() + name.slice(1);

/** The nine ACE panels. Shows whatever facts it is given. */
export function AcePanels({ sheet, error }: { sheet: FactSheet | null; error: string | null }) {
  return (
    <section className="ace" aria-label="ACE panels" aria-busy={sheet?.engine === "pending"}>
      {error && (
        <p className="ace-note" role="alert">
          The panels could not be updated. {error}
        </p>
      )}
      {sheet?.engine === "unavailable" && (
        <p className="ace-note" role="status">
          Engine facts are missing. {sheet.engine_message}
        </p>
      )}
      {GROUPS.map((group) => (
        <div key={group.name} className="ace-group">
          <h2>
            {group.name}
            {group.name === "Assess" && sheet?.engine === "pending" && !error && (
              <span className="ace-pending">Stockfish is thinking…</span>
            )}
          </h2>
          <div className="ace-row">
            {group.panels.map((name) => (
              <article key={name} className="ace-panel" aria-labelledby={`panel-${name}`}>
                <h3 id={`panel-${name}`}>{title(name)}</h3>
                <ul tabIndex={0} aria-labelledby={`panel-${name}`}>
                  {sheet?.panels[name]?.map((fact) => (
                    <li key={fact.id}>{fact.text}</li>
                  ))}
                </ul>
              </article>
            ))}
          </div>
        </div>
      ))}
    </section>
  );
}

import {
  type CSSProperties,
  Fragment,
  type ReactNode,
  useEffect,
  useMemo,
  useRef,
  useState,
} from "react";
import { createPortal, flushSync } from "react-dom";
import { nextAfter, QUESTIONS } from "./checklist";
import { type Commentary, type Group, type PanelResult } from "./commentary";
import { Divider } from "./Divider";
import { type Fact, type FactSheet, GROUPS, title } from "./facts";
import {
  HEIGHT,
  type Layout,
  setHeight,
  setShare,
  SHARE,
  share,
  show,
  askedGroups,
  shownGroups,
  shownIn,
  width,
} from "./layout";
import { type Mark, marksOf, type Pointed, pointedMarks } from "./marks";
import "./panels.css";

interface Props {
  sheet: FactSheet | null;
  factsError: string | null;
  commentary: Commentary;
  layout: Layout;
  onLayout: (layout: Layout) => void;
  /** Runs the groups on show, or asks again for one. */
  onAnalyze: (group?: Group) => void;
  /** Told what the panel or fact under the pointer, or with the focus, is about. */
  onPoint: (marks: Mark[]) => void;
  /** The texts of the facts whose marks stay on the board. */
  pinned: string[];
  onPin: (text: string, marks: Mark[]) => void;
  /** Checklist entries that stay on show. */
  locked: string[];
  /** Entries the player has yet to think about. They show a question instead of the answer. */
  covered: string[];
  onDone: (name: string) => void;
  /** The selected piece, such as "White knight on f3", and a note on it. Null if none is. */
  piece: { name: string; note?: string } | null;
  /** Shown next to the Analyze button, such as the model's name. */
  children?: ReactNode;
  /** A message above the panels, such as a question for the user. */
  notice?: ReactNode;
  /** Where the Analyze position button is drawn: the page's header. Nowhere while this is null. */
  analyzeIn?: Element | null;
  /** Opens the list of panels, in Settings. */
  onPanels?: () => void;
}

/** The nine ACE panels. Shows whatever facts and commentary it is given. */
export function AcePanels(props: Props) {
  const { sheet, factsError, commentary, layout, onLayout, onAnalyze, onPoint, children } = props;
  const { locked, covered, onDone } = props;
  const { results, running, error } = commentary;
  const [hovered, setHovered] = useState<Pointed | null>(null);
  const [focused, setFocused] = useState<Pointed | null>(null);
  const frame = useRef<HTMLDivElement>(null);
  /** The panel that fills the frame, and the height the frame had before. */
  const [large, setLarge] = useState<{ panel: string; height: number } | null>(null);
  const marks = useMemo(() => {
    const pointed = hovered ?? focused;
    // The marks would give the answer away.
    if (pointed && covered.includes(pointed.panel)) return [];
    return pointedMarks(pointed, sheet?.panels ?? {}, results);
  }, [hovered, focused, covered, sheet, results]);
  useEffect(() => onPoint(marks), [marks, onPoint]);
  const groups = shownGroups(layout);
  const heading = (name: string) => (name === "piece" && props.piece ? props.piece.name : title(name));
  // The selected piece's facts would give the checklist's answers away.
  const pieceCovered = covered.length > 0;
  // Hiding the panel from the menu also ends this.
  const maximized = large && !layout.hidden.includes(large.panel) ? large : null;
  const inFrame = (group: Group) =>
    shownIn(layout, group).filter((name) => !maximized || name === maximized.panel);
  const focusPanel = (name: string) =>
    frame.current?.querySelector<HTMLElement>(`.ace-scroll[data-panel="${name}"]`)?.focus();
  const next =
    maximized && locked.includes(maximized.panel) ? nextAfter(maximized.panel, covered) : undefined;
  const turnTo = (panel: string) =>
    flushSync(() => {
      setLarge((now) => now && { ...now, panel });
      setHovered(null);
    });
  /** The button that shows the card before or after the maximized one, going round at the ends. */
  const turner = (way: -1 | 1) => {
    const cards = groups.flatMap((group) => shownIn(layout, group));
    if (!maximized || cards.length < 2) return null;
    const to = cards.at((cards.indexOf(maximized.panel) + way) % cards.length)!;
    // Going on from an unfinished entry finishes it first, so that its facts are seen.
    const finishes = way > 0 && covered.includes(maximized.panel);
    const label = finishes
      ? `Done: show the facts for ${title(maximized.panel)}`
      : `${way < 0 ? "Previous" : "Next"} card: ${title(to)}`;
    return (
      <button
        type="button"
        className="quiet ace-turn"
        data-way={way}
        aria-label={label}
        title={label}
        onClick={() => {
          if (finishes) return onDone(maximized.panel);
          turnTo(to);
          // The other card has its own buttons, so stay on the same one.
          frame.current?.querySelector<HTMLElement>(`.ace-turn[data-way="${way}"]`)?.focus();
        }}
      >
        {way < 0 ? "<<" : ">>"}
      </button>
    );
  };
  const pointAt = (name: string, target: EventTarget): Pointed => ({
    panel: name,
    fact: (target as HTMLElement).closest<HTMLElement>("[data-fact]")?.dataset.fact,
  });
  const analyzed = Object.values(results).some((result) => result.section);
  // A blocked panel is finished: only Refresh asks the model for something new.
  const asking = askedGroups(layout);
  const missing = GROUPS.some(
    (group) =>
      asking.includes(group.id) &&
      // Every panel of an ACE group is written, shown or not. Reference panels only if shown.
      (group.id === "ref" ? shownIn(layout, group.id) : group.panels).some(
        (name) => !results[name]?.section && !results[name]?.denied && !results[name]?.idle,
      ),
  );
  const pending = sheet?.engine === "pending" && !factsError;
  return (
    <section
      className="ace"
      aria-label="ACE panels"
      aria-busy={sheet?.engine === "pending"}
      onKeyDown={(event) => {
        if (event.key === "Escape") setLarge(null);
      }}
    >
      {props.analyzeIn &&
        createPortal(
          <button
            type="button"
            className="primary"
            disabled={running.length > 0 || !missing}
            onClick={() => onAnalyze()}
          >
            {running.length ? (
              "Analyzing…"
            ) : missing || !asking.length ? (
              // A narrow header shows the first word alone.
              <>
                Analyze<span className="ace-wide"> position</span>
              </>
            ) : (
              "Analyzed"
            )}
          </button>,
          props.analyzeIn,
        )}
      {(children || pending) && (
        <div className="ace-bar">
          {children}
          {pending && <span className="ace-pending">Stockfish is thinking…</span>}
        </div>
      )}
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
      {props.notice}
      {analyzed && (
        <p className="ace-warning">
          AI commentary can be wrong. Check it against the facts in each panel.
        </p>
      )}
      {!groups.length && (
        <p className="ace-warning">
          Every panel is hidden. Choose some in Settings, under Panels.{" "}
          {props.onPanels && (
            <button type="button" onClick={props.onPanels}>
              Choose panels
            </button>
          )}
        </p>
      )}
      <div
        ref={frame}
        className={maximized ? "ace-frame maximized" : "ace-frame"}
        style={maximized ? ({ "--frame": `${maximized.height}px` } as CSSProperties) : undefined}
      >
        {GROUPS.filter((group) => inFrame(group.id).length > 0).map((group) => {
          const shown = inFrame(group.id);
          const height = layout.heights[group.id];
          const sizes = {
            "--columns": shown.map((name) => `minmax(0, ${width(layout, name)}fr)`).join(" auto "),
            ...(height && { "--height": `${height}px` }),
          } as CSSProperties;
          const busy = running.includes(group.id);
          const asked = group.panels.some((name) => results[name] && !results[name].idle);
          return (
            <div key={group.id} className="ace-group" aria-busy={busy}>
              <h2>
                {group.name}
                {busy && <span className="ace-pending">Writing…</span>}
                {group.id === "pce" &&
                  !asked &&
                  !busy &&
                  !pieceCovered &&
                  (sheet?.panels.piece?.length ?? 0) > 0 && (
                    <button
                      type="button"
                      className="quiet"
                      title="Ask the model about this piece (uses one request)"
                      onClick={() => onAnalyze(group.id)}
                    >
                      Analyze this piece
                    </button>
                  )}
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
              <div className="ace-row" style={sizes}>
                {shown.map((name, index) => (
                  <Fragment key={name}>
                    {index > 0 && (
                      <Divider
                        between="columns"
                        label={`Width of ${title(shown[index - 1]!)} and ${title(name)}`}
                        value={share(layout, shown[index - 1]!, name)}
                        {...SHARE}
                        step={5}
                        perPixel={(divider) => {
                          const beside = [
                            divider.previousElementSibling,
                            divider.nextElementSibling,
                          ];
                          const both = beside.reduce((sum, panel) => sum + panel!.clientWidth, 0);
                          return 100 / Math.max(1, both);
                        }}
                        onChange={(percent) =>
                          onLayout(setShare(layout, shown[index - 1]!, name, percent))
                        }
                        onReset={() =>
                          onLayout(setShare(layout, shown[index - 1]!, name, SHARE.usual))
                        }
                      />
                    )}
                    <article
                      className="ace-panel"
                      aria-labelledby={`panel-${name}`}
                      onMouseOver={(event) => {
                        const next = pointAt(name, event.target);
                        setHovered((now) =>
                          now?.panel === name && now.fact === next.fact ? now : next,
                        );
                      }}
                      onMouseLeave={() => setHovered(null)}
                      onFocus={(event) => setFocused(pointAt(name, event.target))}
                      onBlur={() => setFocused(null)}
                    >
                      <div className="ace-head">
                        {turner(-1)}
                        <h3 id={`panel-${name}`}>
                          {heading(name)}
                          {name === "piece" && props.piece?.note && (
                            <span className="ace-pending">{props.piece.note}</span>
                          )}
                        </h3>
                        {turner(1)}
                        <button
                          type="button"
                          className="quiet"
                          aria-label={`${maximized ? "Restore" : "Maximize"} ${title(name)}`}
                          title={maximized ? "Restore (Esc)" : "Maximize"}
                          onClick={() =>
                            setLarge(
                              maximized
                                ? null
                                : { panel: name, height: frame.current!.offsetHeight },
                            )
                          }
                        >
                          {maximized ? <RestoreIcon /> : <MaximizeIcon />}
                        </button>
                        {!locked.includes(name) && (
                          <button
                            type="button"
                            className="quiet"
                            aria-label={`Hide ${title(name)}`}
                            title="Hide. Bring it back in Settings, under Panels."
                            onClick={() => {
                              // The button goes with its card, so the focus moves to a card that stays.
                              flushSync(() => {
                                onLayout(show(layout, [name], false));
                                setLarge(null);
                                setHovered(null);
                              });
                              frame.current?.querySelector<HTMLElement>(".ace-scroll")?.focus();
                            }}
                          >
                            ✕
                          </button>
                        )}
                      </div>
                      <div
                        className="ace-scroll"
                        data-panel={name}
                        tabIndex={0}
                        role="group"
                        aria-labelledby={`panel-${name}`}
                      >
                        {name === "piece" && (pieceCovered || !props.piece) ? (
                          <p className="ace-hint">
                            {pieceCovered
                              ? "Finish the checklist first. What this piece is doing would give answers away."
                              : "Click a piece on the board to see what it is doing."}
                          </p>
                        ) : covered.includes(name) ? (
                          <div className="ace-think">
                            <p>{QUESTIONS[name]}</p>
                            <button
                              type="button"
                              aria-label={`Done with ${title(name)}`}
                              onClick={() => {
                                flushSync(() => onDone(name));
                                // The button is gone, so move on to what it uncovered.
                                focusPanel(name);
                              }}
                            >
                              Done
                            </button>
                          </div>
                        ) : (
                          <>
                            <PanelBody
                              facts={sheet?.panels[name] ?? []}
                              result={results[name]}
                              pinned={props.pinned}
                              onPin={props.onPin}
                            />
                            {maximized && next && (
                              <button
                                type="button"
                                className="ace-next"
                                onClick={() => {
                                  turnTo(next);
                                  focusPanel(next);
                                }}
                              >
                                Next: {title(next)}
                              </button>
                            )}
                          </>
                        )}
                      </div>
                    </article>
                  </Fragment>
                ))}
              </div>
              {!maximized && (
                <Divider
                  between="rows"
                  label={`Height of ${group.name}`}
                  value={height ?? HEIGHT.usual}
                  min={HEIGHT.min}
                  max={HEIGHT.max}
                  step={16}
                  perPixel={() => 1}
                  onChange={(pixels) => onLayout(setHeight(layout, group.id, pixels))}
                  onReset={() => {
                    const { [group.id]: _, ...heights } = layout.heights;
                    onLayout({ ...layout, heights });
                  }}
                />
              )}
            </div>
          );
        })}
      </div>
    </section>
  );
}

const icon = { width: 11, height: 11, viewBox: "0 0 12 12", fill: "none", stroke: "currentColor" };

function MaximizeIcon() {
  return (
    <svg {...icon} strokeWidth="1.5" aria-hidden="true">
      <rect x="1" y="1" width="10" height="10" />
    </svg>
  );
}

function RestoreIcon() {
  return (
    <svg {...icon} strokeWidth="1.5" aria-hidden="true">
      <path d="M3.5 3.5V1H11v7.5H8.5M1 3.5h7.5V11H1z" />
    </svg>
  );
}

interface BodyProps extends Pick<Props, "pinned" | "onPin"> {
  facts: Fact[];
  result: PanelResult | undefined;
}

function PanelBody({ facts, result, pinned, onPin }: BodyProps) {
  const list = facts.length > 0 && (
    <>
      <span className="ace-label">Facts</span>
      <ul className="ace-facts">
        {facts.map((fact) => {
          const marks = marksOf([fact]);
          return (
            <li key={fact.id} data-fact={fact.id}>
              {marks.length ? (
                <button
                  type="button"
                  aria-pressed={pinned.includes(fact.text)}
                  title="Keep this fact's marks on the board"
                  onClick={() => onPin(fact.text, marks)}
                >
                  {fact.kind && <span className="ace-kind">{fact.kind}</span>}
                  {fact.text}
                </button>
              ) : (
                <>
                  {fact.kind && <span className="ace-kind">{fact.kind}</span>}
                  {fact.text}
                </>
              )}
            </li>
          );
        })}
      </ul>
    </>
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
      <div className="ace-ai">
        <span className="ace-label">AI</span>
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
      </div>
      {list}
    </>
  );
}

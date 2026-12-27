import { type Checklist, ENTRIES } from "./checklist";
import { CORE, title } from "./facts";

interface Props {
  checklist: Checklist;
  onChange: (checklist: Checklist) => void;
}

/** When the checklist is required, and which entries. A tab of Settings. */
export function ChecklistOptions({ checklist, onChange }: Props) {
  const { myTurn, everyPly, side, required } = checklist;
  const on = myTurn || everyPly;
  const change = (part: Partial<Checklist>) => onChange({ ...checklist, ...part });
  const pick = (names: readonly string[], chosen: boolean) =>
    change({
      required: ENTRIES.filter((name) => (names.includes(name) ? chosen : required.includes(name))),
    });
  return (
    <div className="ace-options">
      <p className="ace-menu-note" role="status">
        {on ? "The checklist is on." : "The checklist is off."}
      </p>
      <fieldset>
        <label>
          <input
            type="checkbox"
            checked={myTurn || everyPly}
            disabled={everyPly}
            onChange={(event) => change({ myTurn: event.target.checked })}
          />
          Require before my turn
        </label>
        <div className="ace-menu-panel" role="radiogroup" aria-label="I play">
          <span>I play</span>
          {(["white", "black"] as const).map((colour) => (
            <label key={colour}>
              <input
                type="radio"
                name="ace-side"
                checked={side === colour}
                disabled={!myTurn || everyPly}
                onChange={() => change({ side: colour })}
              />
              {title(colour)}
            </label>
          ))}
        </div>
        <label>
          <input
            type="checkbox"
            checked={everyPly}
            onChange={(event) => change({ everyPly: event.target.checked })}
          />
          Require on every ply
        </label>
      </fieldset>
      <strong>Required entries</strong>
      {CORE.map((group) => {
        const chosen = group.panels.filter((name) => required.includes(name)).length;
        const all = chosen === group.panels.length;
        return (
          <fieldset key={group.id}>
            <label>
              <input
                type="checkbox"
                checked={all}
                ref={(box) => {
                  if (box) box.indeterminate = chosen > 0 && !all;
                }}
                onChange={() => pick(group.panels, !all)}
              />
              <strong>{group.name}</strong>
            </label>
            {group.panels.map((name) => (
              <label key={name} className="ace-menu-panel">
                <input
                  type="checkbox"
                  checked={required.includes(name)}
                  onChange={(event) => pick([name], event.target.checked)}
                />
                {title(name)}
              </label>
            ))}
          </fieldset>
        );
      })}
    </div>
  );
}

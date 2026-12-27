import { GROUPS, title } from "./facts";
import { isShown, type Layout, show, shownIn, USUAL } from "./layout";

interface Props {
  layout: Layout;
  onLayout: (layout: Layout) => void;
  /** Panels that must stay on show. */
  locked: string[];
}

/** Lists every panel, so that hidden ones can be brought back. A tab of Settings. */
export function PanelsOptions({ layout, onLayout, locked }: Props) {
  const { hidden } = layout;
  return (
    <div className="ace-options">
      <p className="ace-menu-note" role="status">
        {hidden.length ? `${hidden.length} of the usual panels hidden.` : "Every usual panel is on show."}
      </p>
      {GROUPS.map((group) => {
        const shown = shownIn(layout, group.id).length;
        const all = shown === group.panels.length;
        const free = group.panels.filter((name) => !locked.includes(name));
        return (
          <fieldset key={group.id}>
            <label>
              <input
                type="checkbox"
                checked={all}
                disabled={!free.length}
                ref={(box) => {
                  if (box) box.indeterminate = shown > 0 && !all;
                }}
                onChange={() => onLayout(show(layout, free, !all))}
              />
              <strong>{group.name}</strong>
            </label>
            {group.panels.map((name) => (
              <label key={name} className="ace-menu-panel">
                <input
                  type="checkbox"
                  checked={isShown(layout, name)}
                  disabled={locked.includes(name)}
                  onChange={(event) => onLayout(show(layout, [name], event.target.checked))}
                />
                {title(name)}
              </label>
            ))}
          </fieldset>
        );
      })}
      {locked.length > 0 && (
        <p className="ace-menu-note">Required checklist entries stay on show.</p>
      )}
      <button type="button" onClick={() => onLayout(USUAL)}>
        Reset layout
      </button>
    </div>
  );
}

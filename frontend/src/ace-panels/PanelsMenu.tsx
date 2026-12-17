import type { Ref } from "react";
import { GROUPS, title } from "./facts";
import { isShown, type Layout, show, shownIn, USUAL } from "./layout";
import { Menu } from "./Menu";

interface Props {
  layout: Layout;
  onLayout: (layout: Layout) => void;
  /** Panels that must stay on show. */
  locked: string[];
  ref?: Ref<{ focus: () => void }>;
}

/** Lists every panel, so that hidden ones can be brought back. */
export function PanelsMenu({ layout, onLayout, locked, ref }: Props) {
  const { hidden } = layout;
  return (
    <Menu label={hidden.length ? `Panels (${hidden.length} hidden)` : "Panels"} ref={ref}>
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
    </Menu>
  );
}

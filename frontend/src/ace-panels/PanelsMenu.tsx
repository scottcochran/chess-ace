import { type Ref, useEffect, useImperativeHandle, useRef } from "react";
import { GROUPS } from "./facts";
import { type Layout, show, shownIn, USUAL } from "./layout";

interface Props {
  layout: Layout;
  onLayout: (layout: Layout) => void;
  ref?: Ref<{ focus: () => void }>;
}

/** Lists every panel, so that hidden ones can be brought back. */
export function PanelsMenu({ layout, onLayout, ref }: Props) {
  const menu = useRef<HTMLDetailsElement>(null);
  useImperativeHandle(ref, () => ({
    focus: () => menu.current?.querySelector("summary")?.focus(),
  }));

  useEffect(() => {
    const close = (event: Event) => {
      if (!menu.current?.contains(event.target as Node)) menu.current?.removeAttribute("open");
    };
    document.addEventListener("pointerdown", close);
    document.addEventListener("focusin", close);
    return () => {
      document.removeEventListener("pointerdown", close);
      document.removeEventListener("focusin", close);
    };
  }, []);

  return (
    <details
      className="ace-menu"
      ref={menu}
      onKeyDown={(event) => {
        if (event.key !== "Escape" || !menu.current!.open) return;
        event.stopPropagation();
        menu.current!.open = false;
        menu.current!.querySelector("summary")!.focus();
      }}
    >
      <summary>Panels{layout.hidden.length > 0 && ` (${layout.hidden.length} hidden)`}</summary>
      <div className="ace-menu-list">
        {GROUPS.map((group) => {
          const shown = shownIn(layout, group.id).length;
          const all = shown === group.panels.length;
          return (
            <fieldset key={group.id}>
              <label>
                <input
                  type="checkbox"
                  checked={all}
                  ref={(box) => {
                    if (box) box.indeterminate = shown > 0 && !all;
                  }}
                  onChange={() => onLayout(show(layout, group.panels, !all))}
                />
                <strong>{group.name}</strong>
              </label>
              {group.panels.map((name) => (
                <label key={name} className="ace-menu-panel">
                  <input
                    type="checkbox"
                    checked={!layout.hidden.includes(name)}
                    onChange={(event) => onLayout(show(layout, [name], event.target.checked))}
                  />
                  {name[0]!.toUpperCase() + name.slice(1)}
                </label>
              ))}
            </fieldset>
          );
        })}
        <button type="button" onClick={() => onLayout(USUAL)}>
          Reset layout
        </button>
      </div>
    </details>
  );
}

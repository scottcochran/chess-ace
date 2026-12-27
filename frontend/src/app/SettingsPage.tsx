import type { ReactNode } from "react";
import { type Tab, TAB_NAMES, tabAfter, TABS } from "./pages";

interface Props {
  tab: Tab;
  onTab: (tab: Tab) => void;
  onBack: () => void;
  /** What each tab holds. All are kept while the page is open, so that nothing typed is lost. */
  panes: Record<Tab, ReactNode>;
}

/** Settings, on a page of their own: one tab for each kind. */
export function SettingsPage({ tab, onTab, onBack, panes }: Props) {
  return (
    <main className="settings-page">
      <div className="row">
        <button type="button" onClick={onBack}>
          ← Back to the board
        </button>
      </div>
      <h2>Settings</h2>
      <div className="tabs" role="tablist" aria-label="Settings">
        {TABS.map((name) => (
          <button
            key={name}
            type="button"
            role="tab"
            id={`settings-tab-${name}`}
            aria-selected={name === tab}
            aria-controls={`settings-pane-${name}`}
            tabIndex={name === tab ? 0 : -1}
            onClick={() => onTab(name)}
            onKeyDown={(event) => {
              const to = tabAfter(name, event.key);
              if (!to) return;
              event.preventDefault();
              onTab(to);
              document.getElementById(`settings-tab-${to}`)?.focus();
            }}
          >
            {TAB_NAMES[name]}
          </button>
        ))}
      </div>
      {TABS.map((name) => (
        <div
          key={name}
          className="card"
          role="tabpanel"
          id={`settings-pane-${name}`}
          aria-labelledby={`settings-tab-${name}`}
          hidden={name !== tab}
        >
          {panes[name]}
        </div>
      ))}
    </main>
  );
}

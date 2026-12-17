import { useEffect, useRef, useState } from "react";
import { api, type Settings } from "./api";

interface Props {
  settings: Settings;
  onChange: (settings: Settings) => void;
  onClose: () => void;
}

export function SettingsDialog({ settings, onChange, onClose }: Props) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [provider, setProvider] = useState(settings.provider);
  const [model, setModel] = useState(settings.model);
  const [key, setKey] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const chosen = settings.providers.find((item) => item.id === provider)!;

  useEffect(() => {
    const element = dialog.current!;
    element.showModal();
    return () => element.close();
  }, []);

  const run = async (work: () => Promise<void>) => {
    setBusy(true);
    setError(null);
    try {
      await work();
    } catch (problem) {
      setError(problem instanceof Error ? problem.message : String(problem));
    } finally {
      setBusy(false);
    }
  };

  return (
    <dialog ref={dialog} aria-labelledby="settings-title" onClose={onClose}>
      <form
        onSubmit={(event) => {
          event.preventDefault();
          void run(async () => {
            if (key.trim()) await api.setKey(provider, key);
            onChange(await api.choose(provider, model));
            onClose();
          });
        }}
      >
        <h2 id="settings-title">Settings</h2>
        <label htmlFor="provider">Provider</label>
        <select
          id="provider"
          value={provider}
          onChange={(event) => {
            const next = settings.providers.find((item) => item.id === event.target.value)!;
            setProvider(next.id);
            setModel(next.id === settings.provider ? settings.model : next.default_model);
            setKey("");
          }}
        >
          {settings.providers.map((item) => (
            <option key={item.id} value={item.id}>
              {item.name} ({item.free ? "free plan" : "paid"})
            </option>
          ))}
        </select>

        <label htmlFor="model">Model</label>
        <input
          id="model"
          value={model}
          placeholder={chosen.default_model}
          spellCheck={false}
          onChange={(event) => setModel(event.target.value)}
        />

        <label htmlFor="key">{chosen.name} API key</label>
        <input
          id="key"
          type="password"
          value={key}
          autoComplete="off"
          placeholder={chosen.key_from ? "Leave empty to keep the current key" : "Paste a key"}
          onChange={(event) => setKey(event.target.value)}
        />
        <p className="hint">
          {chosen.key_from === "env" && `Using ${chosen.key_name} from your environment or .env. `}
          {chosen.key_from === "screen" && "Using a key you entered here. "}
          {!chosen.key_from && (
            <>
              No key yet. <a href={chosen.key_url} target="_blank" rel="noreferrer">Get one</a>.{" "}
            </>
          )}
          Keys entered here are forgotten when the backend restarts. To keep one, put{" "}
          <code>{chosen.key_name}</code> in <code>.env</code>.
        </p>
        {error && (
          <p className="notice error" role="alert">
            {error}
          </p>
        )}
        <div className="row">
          <button type="submit" className="primary" disabled={busy}>
            Save
          </button>
          <button type="button" onClick={onClose}>
            Cancel
          </button>
          {chosen.key_from === "screen" && (
            <button
              type="button"
              disabled={busy}
              onClick={() => void run(async () => onChange(await api.setKey(provider, "")))}
            >
              Remove entered key
            </button>
          )}
        </div>
      </form>
    </dialog>
  );
}

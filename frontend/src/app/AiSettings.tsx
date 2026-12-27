import { useState } from "react";
import { api, type Settings } from "./api";

interface Props {
  settings: Settings;
  /** A hosted copy (ADR 21): keys are each user's own, and the log and the cache are not offered. */
  hosted: boolean;
  /** Whether endgames may be looked up on Lichess. */
  lookups: boolean;
  onLookups: (allowed: boolean) => void;
  /** Whether the backend's log is printed in the browser's console. */
  log: boolean;
  onLog: (shown: boolean) => void;
  onChange: (settings: Settings) => void;
  /** Saved commentary and engine results were deleted. */
  onCleared: () => void;
  /** Whether every position stayed on is analyzed without being asked. */
  automatic: boolean;
  onAutomatic: (on: boolean) => void;
  /** How many model requests one position takes. */
  requests: number;
}

/** The AI tab of Settings: the provider, model and key, and what is sent where. */
export function AiSettings(props: Props) {
  const { settings, hosted, onChange, onCleared } = props;
  const [provider, setProvider] = useState(settings.provider);
  const [model, setModel] = useState(settings.model);
  const [url, setUrl] = useState(settings.custom_url);
  const [key, setKey] = useState("");
  const [cleared, setCleared] = useState(false);
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const chosen = settings.providers.find((item) => item.id === provider)!;
  const custom = provider === "custom";
  const takesKey = chosen.key_name !== "";

  const run = async (work: () => Promise<void>) => {
    setBusy(true);
    setError(null);
    setSaved(false);
    try {
      await work();
    } catch (problem) {
      setError(problem instanceof Error ? problem.message : String(problem));
    } finally {
      setBusy(false);
    }
  };

  return (
    <form
      className="settings-form"
      onSubmit={(event) => {
        event.preventDefault();
        void run(async () => {
          onChange(await api.choose(provider, model, custom ? url : "", key.trim()));
          setKey("");
          setSaved(true);
        });
      }}
    >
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
            {item.name} ({item.cost})
          </option>
        ))}
      </select>

      {custom && (
        <>
          <label htmlFor="url">Address</label>
          <input
            id="url"
            value={url}
            required
            spellCheck={false}
            placeholder="https://example.com/v1"
            onChange={(event) => setUrl(event.target.value)}
          />
          <p className="hint">
            Any service that works like OpenAI's chat completions API. Your key goes to this
            address, so enter only one you trust.
          </p>
        </>
      )}

      <label htmlFor="model">Model</label>
      <input
        id="model"
        value={model}
        required={!chosen.default_model}
        placeholder={chosen.default_model || "The model's exact name"}
        spellCheck={false}
        onChange={(event) => setModel(event.target.value)}
      />

      {chosen.models_url && (
        <p className="hint">
          <a href={chosen.models_url} target="_blank" rel="noreferrer">
            {chosen.name}'s models
          </a>
          {provider === "ollama" && (
            <>
              . Run <code>ollama list</code> to see the ones you have.
            </>
          )}
        </p>
      )}

      {takesKey && <label htmlFor="key">{custom ? "API key, if it needs one" : `${chosen.name} API key`}</label>}
      {takesKey && <input
        id="key"
        type="password"
        value={key}
        autoComplete="off"
        placeholder={chosen.key_from ? "Leave empty to keep the current key" : "Paste a key"}
        onChange={(event) => setKey(event.target.value)}
      />}
      {takesKey && <p className="hint">
        {chosen.key_from === "env" && `Using ${chosen.key_name} from your environment or .env. `}
        {chosen.key_from === "screen" && "Using a key you entered here. "}
        {!chosen.key_from && chosen.key_url && (
          <>
            No key yet. <a href={chosen.key_url} target="_blank" rel="noreferrer">Get one</a>.{" "}
          </>
        )}
        {hosted ? (
          <>
            Your key is sent to this server, which holds it in memory and uses it only for your
            own requests to {chosen.name}. It is never written to disk, and is forgotten when
            you sign out or the server restarts. Someone who took over the server while you
            were signed in could read it.
          </>
        ) : (
          <>
            Keys entered here are forgotten when the backend restarts. To keep one, put{" "}
            <code>{chosen.key_name}</code>
            {custom && (
              <>
                {" "}and <code>ACE_CUSTOM_URL</code>
              </>
            )}{" "}
            in <code>.env</code>.
          </>
        )}
      </p>}
      {error && (
        <p className="notice error" role="alert">
          {error}
        </p>
      )}
      <label className="option">
        <input
          type="checkbox"
          checked={props.automatic}
          disabled={!settings.ready}
          onChange={(event) => props.onAutomatic(event.target.checked)}
        />
        Analyze every position
      </label>
      <p className="hint">
        {settings.ready
          ? `Each new position you stay on uses ${props.requests} model ${props.requests === 1 ? "request" : "requests"}${
              settings.providers.find((item) => item.id === settings.provider)?.cost === "paid" ? ", which cost money" : ""
            }. Saved positions use none. It is off whenever you open the page.`
          : "Save a provider, model and key first."}
      </p>
      <label className="option">
        <input
          type="checkbox"
          checked={props.lookups}
          onChange={(event) => props.onLookups(event.target.checked)}
        />
        Look up endgames on Lichess
      </label>
      <p className="hint">
        Used by the Endgame panel. Sends positions with 7 or fewer pieces to Lichess&apos;s
        tablebase.
      </p>
      {!hosted && (
        <>
          <label className="option">
            <input
              type="checkbox"
              checked={props.log}
              onChange={(event) => props.onLog(event.target.checked)}
            />
            Show the backend&apos;s log in the browser console
          </label>
          <p className="hint">
            Prints each policy decision, model call and request in the developer console. If the
            backend logs at <code>TRACE</code>, that includes your games and questions.
          </p>
        </>
      )}
      <div className="row">
        <button type="submit" className="primary" disabled={busy}>
          Save
        </button>
        {saved && (
          <span className="hint" role="status">
            Saved.
          </span>
        )}
        {chosen.key_from === "screen" && (
          <button
            type="button"
            disabled={busy}
            onClick={() => void run(async () => onChange(await api.removeKey(provider)))}
          >
            Remove entered key
          </button>
        )}
        {!hosted && <button
          type="button"
          className="apart"
          disabled={busy || cleared}
          title="Delete the saved commentary and engine results. Analyzing again uses new requests."
          onClick={() =>
            void run(async () => {
              await api.clearSaved();
              setCleared(true);
              onCleared();
            })
          }
        >
          {cleared ? "Saved analysis cleared" : "Clear saved analysis"}
        </button>}
      </div>
    </form>
  );
}

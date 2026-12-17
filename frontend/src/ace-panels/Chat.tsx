import { useEffect, useRef, useState } from "react";
import { type Ask, type ChatReply, earlierTurns, type Entry, MAX_QUESTION } from "./conversation";
import "./panels.css";

interface Props {
  fen: string;
  /** Earlier positions of the game, oldest first. */
  history: string[];
  /** Names the position for the reader, such as "after 3. Bb5". */
  place: string;
  ask: Ask;
  /** Called in place of asking when there is no API key. */
  onKeyNeeded: (() => void) | null;
}

/** One conversation. Give it a new `key` to start another. */
export function Chat({ fen, history, place, ask, onKeyNeeded }: Props) {
  const [entries, setEntries] = useState<Entry[]>([]);
  const [question, setQuestion] = useState("");
  const nextId = useRef(1);
  const log = useRef<HTMLDivElement>(null);
  const waiting = entries.some((entry) => !entry.answer);

  useEffect(() => {
    // Show the start of the newest exchange, so a long reply reads from the top.
    const newest = log.current?.lastElementChild as HTMLElement | null | undefined;
    if (newest) log.current!.scrollTop = newest.offsetTop;
  }, [entries]);

  const send = async () => {
    const text = question.trim();
    if (!text || waiting) return;
    if (onKeyNeeded) return onKeyNeeded();
    const id = nextId.current++;
    setEntries((now) => [...now, { id, fen, place, question: text }]);
    setQuestion("");
    let answer: ChatReply;
    try {
      answer = await ask(fen, history, text, earlierTurns(entries));
    } catch (error) {
      const said = error instanceof Error ? error.message : String(error);
      answer = { reply: null, error: said, denied: null, looked_up: [] };
    }
    setEntries((now) => now.map((entry) => (entry.id === id ? { ...entry, answer } : entry)));
  };

  return (
    <section className="ace-chat" aria-labelledby="chat-title">
      <h3 id="chat-title">
        Ask the tutor
        {entries.length > 0 && (
          <button type="button" className="quiet" disabled={waiting} onClick={() => setEntries([])}>
            Clear
          </button>
        )}
      </h3>
      {entries.length > 0 && (
        <div className="ace-log" ref={log} role="log" aria-label="Conversation" tabIndex={0}>
          {entries.map((entry) => (
            <article key={entry.id}>
              <p className="ace-question">{entry.question}</p>
              <p className="ace-place">{entry.place}</p>
              {entry.answer ? (
                <Answer answer={entry.answer} />
              ) : (
                <p className="ace-pending">Thinking…</p>
              )}
            </article>
          ))}
        </div>
      )}
      <form
        onSubmit={(event) => {
          event.preventDefault();
          void send();
        }}
      >
        <textarea
          rows={2}
          value={question}
          maxLength={MAX_QUESTION}
          aria-label="Your question"
          placeholder="Such as: What if I play Nf3?"
          onChange={(event) => setQuestion(event.target.value)}
          onKeyDown={(event) => {
            if (event.key !== "Enter" || event.shiftKey || event.nativeEvent.isComposing) return;
            event.preventDefault();
            void send();
          }}
        />
        <button type="submit" className="primary" disabled={waiting || !question.trim()}>
          Ask
        </button>
      </form>
      <p className="ace-place">About the position {place}. Replies can be wrong.</p>
    </section>
  );
}

function Answer({ answer }: { answer: ChatReply }) {
  return (
    <>
      {answer.reply && <p className="ace-reply">{answer.reply}</p>}
      {answer.error && <p className="ace-failed">{answer.error}</p>}
      {answer.denied && (
        <div className="ace-failed">
          <p>Reply blocked by policy:</p>
          <ul>
            {answer.denied.map((reason) => (
              <li key={reason}>{reason}</li>
            ))}
          </ul>
        </div>
      )}
      {answer.looked_up.length > 0 && (
        <div className="ace-checked">
          <p>Checked by the app:</p>
          <ul>
            {answer.looked_up.map((fact) => (
              <li key={fact.id}>{fact.text}</li>
            ))}
          </ul>
        </div>
      )}
    </>
  );
}

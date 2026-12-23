import { Logo } from "./icons";
import { Version } from "./Version";
import { useEffect, useState } from "react";
import { App } from "./App";
import { api, onSignedOut } from "./api";
import { LOCAL, mustSignIn, signInProblem, type Visitor } from "./session";

/**
 * Asks the backend who is here before showing the app. On a hosted copy
 * (ADR 21) someone who is not signed in sees the sign-in page and nothing else.
 */
export function Gate() {
  const [visitor, setVisitor] = useState<Visitor | null>(null);

  useEffect(() => {
    const look = () =>
      api.visitor().then(setVisitor, () => {
        // A backend that isn't running is reported by the app itself, as before.
        setVisitor(LOCAL);
      });
    void look();
    // A request was refused because the session ended. Ask again, and show the sign-in page.
    return onSignedOut(() => void look());
  }, []);

  if (visitor === null) return null;
  if (mustSignIn(visitor)) return <SignIn visitor={visitor} />;
  return <App visitor={visitor} />;
}

function SignIn({ visitor }: { visitor: Visitor }) {
  const problem = signInProblem(window.location.search);
  return (
    <div className="app sign-in">
      <header>
        <h1>
          <Logo />
          ACE Chess Tutor <Version />
        </h1>
      </header>
      <main>
        <p>
          Study chess positions with the ACE checklist: Assess, Calculate, Evaluate. This copy is
          for people who have been invited.
        </p>
        {problem && (
          <p className="notice error" role="alert">
            {problem}
          </p>
        )}
        <p>
          <a className="button primary" href="/auth/login">
            Sign in
          </a>
        </p>
        <h2>What this server sees</h2>
        <ul>
          <li>
            The positions you look at and the questions you ask pass through this server. It sends
            them to the AI provider you choose, with your own key.
          </li>
          <li>
            Your key is held in this server&apos;s memory while you are signed in, and is never
            written to disk. It is forgotten when you sign out or the server restarts.
          </li>
          <li>
            AI commentary is saved so that a position is not paid for twice. It is saved without
            your name, and other users who analyze the same position may be shown it.
          </li>
          <li>Your games stay in your browser.</li>
        </ul>
        <p className="hint">
          ACE is free software under the GPL. <a href={visitor.source}>Get the source</a>.
        </p>
      </main>
    </div>
  );
}

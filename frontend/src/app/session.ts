/** Who is using the page, and whether it is the local app or a hosted copy (ADR 21). */

export interface Visitor {
  mode: "local" | "hosted";
  signedIn: boolean;
  /** The signed-in user's email address, if the provider gave one. */
  email: string;
  /** Where this copy's source is, at the commit it was built from when that is known. */
  source: string;
}

export const REPOSITORY = "https://github.com/scottcochran/chess-ace";

/** The local app, as it is when the backend says nothing else. */
export const LOCAL: Visitor = { mode: "local", signedIn: true, email: "", source: REPOSITORY };

/** Only the repository, or a page of it, is ever linked as the source. */
export function sourceLink(value: unknown): string {
  if (typeof value !== "string") return REPOSITORY;
  return value === REPOSITORY || value.startsWith(`${REPOSITORY}/tree/`) ? value : REPOSITORY;
}

/** Read the backend's answer. Anything that is not clearly a hosted copy is the local app. */
export function readVisitor(data: unknown): Visitor {
  if (typeof data !== "object" || data === null) return LOCAL;
  const answer = data as Record<string, unknown>;
  const source = sourceLink(answer.source);
  if (answer.mode !== "hosted") return { ...LOCAL, source };
  return {
    mode: "hosted",
    // A hosted copy shows the page only to someone it has said is signed in.
    signedIn: answer.signed_in === true,
    email: typeof answer.email === "string" ? answer.email : "",
    source,
  };
}

export function mustSignIn(visitor: Visitor): boolean {
  return visitor.mode === "hosted" && !visitor.signedIn;
}

/** What to say after a sign-in that did not finish. The address carries ?signin=... */
export function signInProblem(search: string): string | null {
  switch (new URLSearchParams(search).get("signin")) {
    case "failed":
      return "The sign-in did not finish. Try again.";
    case "unavailable":
      return "The sign-in service could not be reached. Try again in a minute.";
    case "busy":
      return "Too many people are signing in. Try again in a minute.";
    default:
      return null;
  }
}

/** A short name for the commit in a source link, or null when the link names none. */
export function commitOf(source: string): string | null {
  const match = /\/tree\/([0-9a-f]{7,40})$/.exec(source);
  return match?.[1]?.slice(0, 7) ?? null;
}

import { describe, expect, it } from "vitest";
import {
  commitOf,
  LOCAL,
  mustSignIn,
  readVisitor,
  REPOSITORY,
  signInProblem,
  sourceLink,
} from "./session";

const COMMIT = "c113cf5186c478592fb7b7cd701d7925186495c0";

describe("the visitor", () => {
  it("is the local app when the backend says so, or says nothing usable", () => {
    for (const answer of [null, undefined, "hosted", 7, {}, { mode: "local" }, { mode: "other" }]) {
      expect(readVisitor(answer)).toEqual(LOCAL);
    }
    expect(mustSignIn(LOCAL)).toBe(false);
  });

  it("must sign in on a hosted copy until the backend says they have", () => {
    const out = readVisitor({ mode: "hosted", signed_in: false, email: "", source: REPOSITORY });
    expect(out).toEqual({ mode: "hosted", signedIn: false, email: "", source: REPOSITORY });
    expect(mustSignIn(out)).toBe(true);
    for (const claim of ["true", 1, null, undefined]) {
      expect(mustSignIn(readVisitor({ mode: "hosted", signed_in: claim }))).toBe(true);
    }
  });

  it("is named once signed in", () => {
    const ann = readVisitor({ mode: "hosted", signed_in: true, email: "ann@example.org" });
    expect(ann.signedIn).toBe(true);
    expect(ann.email).toBe("ann@example.org");
    expect(mustSignIn(ann)).toBe(false);
    expect(readVisitor({ mode: "hosted", signed_in: true, email: 7 }).email).toBe("");
  });
});

describe("the source link", () => {
  it("is the repository, or a commit of it", () => {
    expect(sourceLink(REPOSITORY)).toBe(REPOSITORY);
    expect(sourceLink(`${REPOSITORY}/tree/${COMMIT}`)).toBe(`${REPOSITORY}/tree/${COMMIT}`);
    expect(readVisitor({ mode: "local", source: `${REPOSITORY}/tree/${COMMIT}` }).source).toBe(
      `${REPOSITORY}/tree/${COMMIT}`,
    );
  });

  it("is never another address", () => {
    for (const other of [
      "https://evil.example",
      "javascript:alert(1)",
      `${REPOSITORY}.evil.example`,
      `${REPOSITORY}-other/tree/${COMMIT}`,
      "",
      null,
      7,
    ]) {
      expect(sourceLink(other)).toBe(REPOSITORY);
    }
  });

  it("names its commit briefly", () => {
    expect(commitOf(`${REPOSITORY}/tree/${COMMIT}`)).toBe("c113cf5");
    expect(commitOf(REPOSITORY)).toBeNull();
    expect(commitOf(`${REPOSITORY}/tree/main`)).toBeNull();
  });
});

describe("a sign-in that did not finish", () => {
  it("is explained", () => {
    expect(signInProblem("?signin=failed")).toMatch(/did not finish/);
    expect(signInProblem("?signin=unavailable")).toMatch(/could not be reached/);
    expect(signInProblem("?signin=busy")).toMatch(/Too many/);
  });

  it("says nothing otherwise", () => {
    expect(signInProblem("")).toBeNull();
    expect(signInProblem("?signin=<script>")).toBeNull();
    expect(signInProblem("?other=failed")).toBeNull();
  });
});

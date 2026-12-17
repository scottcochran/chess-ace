import { expect, it } from "vitest";
import { earlierTurns, type Entry } from "./conversation";

const entry = (id: number, reply: string | null): Entry => ({
  id,
  fen: `fen ${id}`,
  place: "",
  question: `q${id}`,
  answer: { reply, error: reply ? null : "Failed.", denied: null, looked_up: [], marks: [], marks_denied: null },
});

it("sends only answered questions, the latest six, oldest first", () => {
  const entries = [1, 2, 3, 4, 5, 6, 7, 8].map((id) => entry(id, id === 5 ? null : `r${id}`));
  entries.push({ id: 9, fen: "f", place: "", question: "still waiting" });
  const turns = earlierTurns(entries);
  expect(turns.map((turn) => turn.reply)).toEqual(["r2", "r3", "r4", "r6", "r7", "r8"]);
  expect(turns[0]).toEqual({ fen: "fen 2", question: "q2", reply: "r2" });
});

import { expect, it } from "vitest";
import { Commentator, type Results } from "./commentary";
import { FactLoader, type FactSheet, NO_EXTRAS } from "./facts";
import { askedGroups, shownGroups, USUAL } from "./layout";
import { pieceAt, selectionAfter } from "./piece";

const START = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1";
const SPARSE = "4k3/8/8/3pP3/3N4/8/8/4K3 b - - 0 1";

it("names the piece on a square", () => {
  expect(pieceAt(START, "g1")).toBe("White knight on g1");
  expect(pieceAt(START, "d8")).toBe("Black queen on d8");
  expect(pieceAt(START, "a2")).toBe("White pawn on a2");
  expect(pieceAt(SPARSE, "d5")).toBe("Black pawn on d5");
  expect(pieceAt(SPARSE, "e5")).toBe("White pawn on e5");
  expect(pieceAt(SPARSE, "e1")).toBe("White king on e1");
  for (const empty of ["e4", "a8", "h1", "c5", "f5"]) expect(pieceAt(SPARSE, empty)).toBeNull();
  for (const bad of ["", "i1", "a9", "e", "e44"]) expect(pieceAt(START, bad)).toBeNull();
  expect(pieceAt("nonsense", "e4")).toBeNull();
});

it("selects a piece and clears on an empty square", () => {
  expect(selectionAfter(START, "g8")).toBe("g8");
  expect(selectionAfter(START, "e4")).toBeNull();
});

it("leaves the piece's group out of what Analyze position asks for", () => {
  expect(shownGroups(USUAL)).toEqual(["mpt", "cca", "tps", "pce"]);
  expect(askedGroups(USUAL)).toEqual(["mpt", "cca", "tps"]);
});

it("keeps each piece's commentary apart", async () => {
  const asked: string[] = [];
  const commentator = new Commentator(
    async (_fen, _history, groups, _refresh, receive, extras) => {
      asked.push(`${groups.join()} ${extras.piece}`);
      const result = { section: null, error: null, denied: [String(extras.piece)] };
      receive({ piece: result } as Results);
    },
    () => undefined,
  );
  await commentator.run(START, [], ["pce"], false, { ...NO_EXTRAS, piece: "g1" }, "g1");
  await commentator.run(START, [], ["pce"], false, { ...NO_EXTRAS, piece: "b1" }, "b1");
  expect(asked).toEqual(["pce g1", "pce b1"]);
  expect(commentator.get(Commentator.key(START, [], "g1")).results.piece?.denied).toEqual(["g1"]);
  expect(commentator.get(Commentator.key(START, [], "b1")).results.piece?.denied).toEqual(["b1"]);
  expect(commentator.get(Commentator.key(START, [])).results).toEqual({});
});

it("loads facts for each selected piece separately", async () => {
  const sheet = (piece: string): FactSheet => ({
    panels: { piece: [{ id: "piece.1", text: piece, squares: [], arrows: [] }] },
    engine: "ready",
    engine_message: null,
  });
  const calls: string[] = [];
  const loader = new FactLoader(async (_fen, _history, engine, _signal, extras) => {
    calls.push(`${extras.piece} ${engine}`);
    return sheet(String(extras.piece));
  });
  const shown: string[] = [];
  const show = (found: FactSheet) => shown.push(found.panels.piece![0]!.text);
  await loader.open(START, [], show, () => undefined, { ...NO_EXTRAS, piece: "g1" });
  await loader.open(START, [], show, () => undefined, { ...NO_EXTRAS, piece: "b1" });
  await loader.open(START, [], show, () => undefined, { ...NO_EXTRAS, piece: "g1" });
  expect(calls).toEqual(["g1 false", "g1 true", "b1 false", "b1 true"]);
  expect(shown).toEqual(["g1", "g1", "b1", "b1", "g1"]);
});

# Authoring an ACE family diagram

One module per diagram: `d_<id>_<slug>.py` exposing `ID`, `SLUG` and `build() -> Canvas`. The method is TOPAK's
`generating-corpus-diagrams` skill, adopted by [ADR 15](../../../docs/adr/0015-generated-diagrams.md); this file says
what differs here. Generate from the repository root:

```bash
uv run --no-project --python 3.13 python diagrams/gen-ace-family.py [IDS]
```

A diagram is finished only when the run prints no `WARNING`, `ERROR` or `NOTE` line and both themes have been
looked at as rendered images.

## Content rules

- **Every statement traces to a record.** The records are the ADRs in `docs/adr/`, `PLAN.md`, `README.md` and the
  notes in `docs/`. Cite them as the repository does: `ADR 5`, `PLAN.md, phase 4`, `docs/pawn-structures.md`. Put the
  citation on the card or in the table, and list every source in the Canvas `sources` string.
- **Where a diagram and a record disagree, the record wins.** Where a record and the code disagree, draw what each
  says and report it. Do not reconcile them on the diagram, and do not edit a record to match a diagram.
- **Code is a check, not a source of prose.** A diagram of something the code also states (the agent groups, the
  policy entrypoints, the structures) reads the code at build time with `records.py`, holds what it expects as
  module-level literals, and compares both ways with `records.expect`. A mismatch raises, and the build fails.
  Name the file read; never take "the newest file matching a pattern".
- **Five words, kept apart** (ADR 15):

  | Word | Said of |
  |---|---|
  | *built* | code that exists on `main` |
  | *tested* | covered by the automated tests, which use a fake model |
  | *tried* | run for real at least once (the Mammouth, Ollama, Groq and Anthropic calls) |
  | *untested* | built but never run for real (OpenRouter, Gemini and OpenAI; the bookmark on lichess.org) |
  | *planned* | in a record, not built |

- **Status is shown, not implied.** `status=` pills: `accepted`, `proposed`, `built`, `tested`, `tried`,
  `untested`, `planned`, `notbuilt`, `optional`, `superseded`, `open`. An ADR is drawn with the status its file
  states. Never draw a Proposed record as settled or an untested path as tried.
- **Full tables.** When a record has a table, draw all of it.
- **The diagram's own claims.** A cross-reference no record makes is headed as the diagram's own. A number no record
  states is labelled illustrative. A paraphrase is not a quotation.
- Names in code font with backticks: `GROUPS`, `common.rego`, `find(board)`.

## Visual language

| Accent | Meaning |
|---|---|
| `blue` | computed facts: python-chess and Stockfish (the page's own colour for facts, ADR 11); Accepted |
| `green` | AI text: a model's commentary (the page's own colour for AI analysis, ADR 11); tried |
| `teal` | the backend: FastAPI, LangGraph, the cache; built |
| `violet` | policies: OPA, Rego, the Wasm bundle; planned |
| `amber` | optional or Proposed; untested |
| `red` | denied, blocked, refused, not built |
| `brown` | the player and the browser page |
| `pink` | outside services: a model provider, Lichess |
| `grey` | neutral |

- Solid arrows carry data or a request; dashed arrows (`dash="7 5"`) are a refusal, a denial or something withheld.
- Boundaries are `region(...)`: the browser, the backend process, the outside.
- Body text is 13.5–15 px, card titles 16 px, section headings 19–22 px. Width is usually 2400 to 3400 px; height
  is computed.

## Library (`lib.py`)

Copied from TOPAK's at commit 5f7fc2b and cut down. The calls are TOPAK's (`Canvas`, `card`, `table`, `region`,
`arrow`, `para`, `text`, `pill`, `status`, `label`, `line`, `legend`, `heading`; rich text `**bold**`, `` `code` ``,
`[[red|accented bold]]`, `\n`). Layout helpers (`row_cards`, `stack`, `band`, `status_strip`) are copied into a
module from the skill's `assets/diagram_template.py`, not added to the library.

**Links** stay inside the family.

- `ADR 5` in running text opens the diagram that draws that record in full (a module-level `RECORDS = ("ADR-5",)`),
  else its row on H1.
- A card or table row whose title or first cell leads with `ADR n` or one code-font name is anchored by it, and that
  name in code font elsewhere opens it: on the same diagram always, on another only when the name is distinctive
  (`common.rego`, `openings_known`, never `find`).
- `anchor="…"` names a table or card; `linked("#anchor", "…")` opens it, and `linked(poster_link(id, anchor), "…")`
  opens another diagram's (None until the manifest lists it).
- When anchors move, the generator updates `manifest.json`, prints `NOTE` and exits 1: run it again.

Sources are cited as text, not linked: links from a diagram to its sources at a pinned commit are still left
(ADR 16, Still left).

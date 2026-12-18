# ACE Chess Tutor diagrams

Diagrams of the app and its records, and the generator that draws them. A diagram is derived: it describes the
records and decides nothing. **Where a diagram and a record disagree, the record wins.**

The method is TOPAK's diagram family and its `generating-corpus-diagrams` skill, adopted by
[ADR 15](../docs/adr/0015-generated-diagrams.md). The rules for drawing one are in
[`ace/src/AUTHORING.md`](ace/src/AUTHORING.md).

Open a diagram in a browser to follow its links and to see the dark theme. Most file viewers show an SVG as a plain
image.

## The ACE diagram family (2026.12.17)

| Id | Diagram | What it shows | Reads at build time |
|---|---|---|---|
| B1 | [The system](ace/B1-system-2026.12.17.svg) | The parts of the running app, where each runs, and what moves between them (ADRs 1, 2, 3, 5, 6) | The package folders of `backend/ace` and `frontend/src` |
| B3 | [The agents](ace/B3-agents-2026.12.17.svg) | Twelve agents in four grouped requests, the facts each receives, the three optional ones, and chat (ADRs 2, 3, 14) | The agent groups in the backend and the frontend, the prompt files, the facts builders, the plan's phases |
| B4 | [The policies](ace/B4-policies-2026.12.17.svg) | ADR 5 drawn whole: the two check points, the bundle, every policy package and its entrypoints | The Rego files, the build script's entrypoints (27), the shared library's rules, the limits, the cases |
| D1 | [Twelve pawn structures](ace/D1-pawn-structures-2026.12.17.svg) | `docs/pawn-structures.md` drawn whole: each structure, how it is recognised, each side's plans, every change | The document and `structures.py`: the same structures, pawns and changes on both sides |
| H1 | [The ADR map](ace/H1-adr-map-2026.12.17.svg) | Every decision record, its status, the records it links to, and the plan's requirement it answers | Every ADR's title, status and links; the plan's Requirements table |

**Drawn 2026.12.17**, the family's first five, against ADRs 1 to 15, `PLAN.md` and the code on `main`. H1 was drawn
first, by hand; B1, B3, B4 and D1 were drawn in parallel by one agent each, then looked at in both themes and their
reports checked against the files. Nine more diagrams are listed in ADR 15 and not drawn: A1, B2, B5, C1, C2, C3, D2,
H2 and H3.

Drawing surfaced stale wording in the records. What was corrected the same day, and what was left, is in
[`findings-2026.12.17.md`](findings-2026.12.17.md).

## Regenerating

```bash
uv run --no-project --python 3.13 python diagrams/gen-ace-family.py          # all diagrams
uv run --no-project --python 3.13 python diagrams/gen-ace-family.py B3 H1    # some
```

The generator uses only the Python standard library, and each diagram is one module in `ace/src/`. **Python 3.13 is
part of the input**: another version can move coordinates in their last digits, and with them every file.

A run prints each file it wrote, then any `WARNING` (text that overlaps, or a link that lands nowhere) or `ERROR` (a
module that does not build, or a file that no longer says what the diagram expects). When a diagram's anchors move,
the run updates [`ace/manifest.json`](ace/manifest.json), prints a `NOTE` and exits 1: run it again, so that the
links between diagrams follow.

## Checking

A diagram whose inputs have not changed regenerates byte for byte. So a committed diagram that differs from what the
tree produces means something it reads has changed: a record, or the code a record describes.

- **`uv run pytest`** in `backend/` regenerates the family and fails on any difference, warning or error
  (`backend/tests/test_diagrams.py`). It puts the committed files back afterwards.
- **The skill's check** says which diagrams changed and whether each was expected. It needs the TOPAK repository
  beside this one:

  ```bash
  uv run ../TOPAK/skills/generating-corpus-diagrams/skills/generating-corpus-diagrams/scripts/regen_check.py \
    --generator diagrams/gen-ace-family.py --family-dir diagrams/ace --python 3.13 --expect B3
  ```

- **Looking** is not automated. The overlap check sees text on text and nothing else, so render both themes and
  read them (`rsvg-convert` and Chrome are needed):

  ```bash
  uv run ../TOPAK/skills/generating-corpus-diagrams/skills/generating-corpus-diagrams/scripts/render.py B3 \
    --family-dir diagrams/ace --width 1800
  ```

When a check fails because a record or the code changed on purpose, amend the diagram: change what it expects,
regenerate, look at it, and add a dated note above.

## What is left out

The repository has no GitHub remote, so these parts of TOPAK's pattern wait for one (ADR 15): links from a diagram
to its sources at a pinned commit, the workflow that regenerates on every push, signed releases with checksums, and
a published site. Until then a diagram cites its sources as text.

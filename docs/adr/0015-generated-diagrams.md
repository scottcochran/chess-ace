# 15. Generate the diagrams from code, following TOPAK's diagram family

- **Status:** Accepted. [ADR 16](0016-public-repository-and-ci.md) adds the remote, the workflows and `proof-posters.toml` that this record left until there was one
- **Date:** 2026-12-17

## Context

The repo explains itself in prose: fourteen ADRs, the plan, the README and three notes files. There are no diagrams. Some things are hard to hold in prose, such as which agent gets which facts, where the two policy checks sit, and how the twelve pawn structures turn into each other.

The TOPAK repo (`../TOPAK`, read at commit `5f7fc2b`) has a pattern for this, written up as its `generating-corpus-diagrams` skill:

- Each diagram is one Python module. A shared library measures and wraps the text, draws light and dark themes, and warns when text overlaps. Only the standard library is used.
- Every statement on a diagram cites the record it comes from. Tables are drawn whole. Status is shown, never implied.
- A diagram can read files when it is built and compare them with what it expects. If a file it draws has changed, the build fails until the diagram is amended.
- The SVGs are committed. Regenerating must give the same bytes, so any unexpected change points at something that moved.
- Every diagram is rendered and looked at in both themes before it counts as finished.

TOPAK's point is that drawing is a strict second reading. A generator that must fill every table cell finds the stale sentence that prose lets through.

Two things differ here:

- **No GitHub remote.** TOPAK's links to sources at a pinned commit, its three workflows, its signed releases and its Pages site all need one.
- **The records are different.** TOPAK draws ADRs, checkpoints and proofs. This repo has ADRs, a plan, notes and code with tests.

## Decision

**Adopt TOPAK's diagram family pattern, with its skill, in a top-level `diagrams/` folder.** Leave out the parts that need a GitHub remote until there is one.

### Layout

```text
diagrams/
  README.md              index: one row per diagram, one dated note per drawing or amendment
  gen-ace-family.py      the generator: all diagrams, or the ids given
  ace/
    <ID>-<slug>-<date>.svg
    manifest.json        each diagram's file, title, anchors and link counts
    src/
      lib.py, metrics.py the library, copied from TOPAK
      d_<id>_<slug>.py   one module per diagram: ID, SLUG, build()
      AUTHORING.md       this repo's content rules and visual language
```

### What is taken from TOPAK

| Part | How it is used here |
|---|---|
| `lib.py` and `metrics.py` | Copied from TOPAK at `5f7fc2b`, with the copy's origin noted at the top. TOPAK's own link rules, pins and status words are removed |
| `gen-topak-family.py` | Copied as `gen-ace-family.py` |
| The skill's scripts: `new_diagram.py`, `render.py`, `regen_check.py` | Run from `../TOPAK`, not copied. Each already takes the generator, folder and Python version as options |
| The skill's workflow and review checklist | Followed as written: scaffold, draw, generate with no warnings, look at both themes, verify against the records, run the regeneration check, add the README row and note |
| The grey page behind the cards | Start with TOPAK's `#eaeaea`. Measure this family with TOPAK's `measure-page.py` once the first diagrams exist |

TOPAK's code is Apache-2.0, which may be included in this GPL-3.0-or-later project ([ADR 8](0008-licensing.md)). The copied files keep their notice.

### What changes for this repo

- **Python 3.13**, the version the backend uses, pinned for every run. TOPAK pins 3.9 only because its family was first drawn under it.
- **Records.** A diagram draws from the ADRs, `PLAN.md`, the README and the notes in `docs/`, and cites them as "ADR 5" or "PLAN, phase 4". Where a diagram and a record disagree, the record wins.
- **Code as a check.** A diagram of something the code also states reads the code when built and compares it with the record. For example, the agents diagram reads the agent groups from the backend and the frontend, and fails if either differs from what it draws.
- **Vocabulary.** TOPAK keeps *checked*, *proved* and *certified* apart. Here the words are:

  | Word | Said of |
  |---|---|
  | *built* | Code that exists on `main` |
  | *tested* | Covered by the automated tests, which use a fake model |
  | *tried* | Run for real at least once, such as the Mammouth calls |
  | *untested* | Built but never run for real, such as OpenRouter, or the bookmark on lichess.org |
  | *planned* | In a record, not built |

- **Status pills.** An ADR is drawn Accepted or Proposed, as its file says. A feature is drawn built or not built, as the plan says.
- **State of record.** There are no checkpoints. Each footer names the date and the ADRs the diagram was drawn against.

### Checking

There is no CI, so the check is run by hand before a commit that touches the diagrams or anything they read:

```bash
uv run ../TOPAK/skills/generating-corpus-diagrams/skills/generating-corpus-diagrams/scripts/regen_check.py \
  --generator diagrams/gen-ace-family.py --family-dir diagrams/ace --python 3.13
```

It fails on any warning or error from the generator, and on any diagram that changed without being declared.

A backend test also regenerates the family and fails if the committed files differ. So `uv run pytest` catches a change, such as a new agent, that a diagram draws. That makes amending the diagram part of such a change.

### Links

Diagrams link to each other's cards and rows, using the manifest and the second run as TOPAK does. Sources are cited as text and not linked. TOPAK links every source to GitHub at a pinned commit, which needs a remote.

### First diagrams

Groups follow TOPAK's letters loosely. The five marked **first** are drawn first, and the look is reviewed before the rest are drawn.

| Id | Diagram | Draws from | Reads at build time |
|---|---|---|---|
| A1 | The ACE checklist: MPT, CCA, TPS and their nine entries | The ACE notes | |
| **B1, first** | The system: page, backend, engine, policies, cache | ADRs 1, 2, 3, 5, 6 | |
| B2 | One analysis, from the click to the panels | ADRs 3, 5, 6 | |
| **B3, first** | The agents: groups, facts and optional cards | ADRs 2, 3, 14 | Agent groups in the backend and frontend |
| **B4, first** | The policies: two check points, entrypoints, the bundle | ADR 5 | The policy files and their count of 27 entrypoints |
| B5 | Providers and keys | ADR 4 | The provider presets |
| C1 | The page: panels, layout and the required checklist | ADRs 11, 12 | |
| C2 | Marks shared between board and chat | ADR 10 | |
| C3 | Opening a position from Lichess | ADRs 9, 13 | |
| **D1, first** | The twelve pawn structures and what each turns into | `docs/pawn-structures.md` | The structures in `structures.py` |
| D2 | The Reference cards: Opening, Tabiya, Endgame | ADR 14 | The card limits in `reference.py` |
| **H1, first** | The ADR map: fifteen records, their status, which replaces which | `docs/adr/` | Each ADR's status line |
| H2 | The plan: phases, what is built, what is untested | `PLAN.md` | |
| H3 | The repository's folders | `PLAN.md`, README | The tree's top two levels |

**Added later:** B6, Logging (ADRs 17 and 18), and B7, The bot opponent (ADR 19), both first drawn inside B4 and C1; B8, The Docker image (ADR 20); and B9, The hosted copy (ADR 21).

### Left until there is a GitHub remote

- Links from a diagram to its sources at a pinned commit, with `check-links.py`
- The workflow that regenerates on every push
- Signed release tags, release assets with checksums, and the Pages site
- `proof-posters.toml`, which tells the proof-posters skills where those parts are

## Consequences

- A change to something a diagram reads fails the tests until the diagram is amended. That is the purpose, and it is also extra work on such changes.
- Finished diagrams need `rsvg-convert` and Chrome for the look in both themes. Both are installed on this machine.
- The checks depend on `../TOPAK` being present beside this repo. A copy of this repo alone can still generate the diagrams, but not run the skill's scripts.
- The library is a copy. Later fixes to TOPAK's library don't arrive unless they are copied again.
- GitHub's file viewer, and most Markdown previews, show an SVG as a plain image. Links and the dark theme work only when the file is opened in a browser.
- Drawing may turn up places where an ADR, the plan and the code disagree. Those are reported to you, and the record is corrected on its own, not by the diagram.

## Alternatives

- **Mermaid in the Markdown files:** quick, and shows in most viewers. It can't draw full tables, doesn't check anything against the code, and its layout changes with the renderer's version.
- **Hand-drawn SVG or a drawing tool:** nothing regenerates, so the diagrams go stale without anyone noticing.
- **Copy the skill's scripts into this repo:** removes the dependence on `../TOPAK`, and adds three more files to keep in step.
- **Install the skill as a plugin:** TOPAK packages it as one. It would work the same way; running it from the folder next door needs no setup.

## Decided at review

1. **Folder:** top-level `diagrams/`, as in TOPAK.
2. **The backend test:** `uv run pytest` fails when a diagram is out of date.
3. **First five:** B1, B3, B4, D1 and H1.
4. **The skill's scripts:** run from `../TOPAK`, not copied.

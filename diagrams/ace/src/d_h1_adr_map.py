"""H1 — The ADR map: every decision record, its status, what it links to, and the requirement it answers.

Reads docs/adr/*.md and PLAN.md's Requirements table at build time. EXPECTED holds what the diagram expects each
record's title and status to be, compared both ways: a record added, renamed or moved to another status fails the
build until this diagram is amended.

Amended 2026.12.31 for ADR 26, Show three evaluation bars beside the board, accepted: a twenty-sixth record, and a
twenty-fifth requirement that names it. Its row of the map was looked at in the light theme."""
import re

import records
from lib import Canvas, text_width

ID, SLUG = "H1", "adr-map"

W = 2400
S = 14

# (number, title, status) of every record, as docs/adr says on 2026.12.23
EXPECTED = (
    (1, "Build a local web app", "Accepted"),
    (2, "Compute facts with python-chess and Stockfish", "Accepted"),
    (3, "Run nine agents in three grouped model calls", "Accepted"),
    (4, "Default to Mammouth, with Groq as the free option", "Accepted"),
    (5, "Give every agent its own OPA policy, bundled and evaluated as Wasm", "Accepted"),
    (6, "Analyze on request and cache the results", "Accepted"),
    (7, "Use python-chess for FEN, PGN and game state", "Accepted"),
    (8, "License the project under GPL-3.0-or-later", "Accepted"),
    (9, "Import Lichess games now and leave room for an extension", "Accepted"),
    (10, "Let the player and the tutor both draw on the board", "Accepted"),
    (11, "Give the page to the board and panels, and colour text by source", "Accepted"),
    (12, "Let the player require the checklist before moving", "Accepted"),
    (13, "Open Lichess positions in ACE with a bookmark button", "Accepted"),
    (14, "Add three optional cards for openings, tabiyas and endgames", "Accepted"),
    (15, "Generate the diagrams from code, following TOPAK's diagram family", "Accepted"),
    (16, "Publish the repository on GitHub, with checks on every change", "Accepted"),
    (17, "Log to the console at five levels", "Accepted"),
    (18, "Show the backend's log in the browser's developer console", "Accepted"),
    (19, "Play against a bot: by rule, by search, Stockfish at a level, or the chosen AI model", "Accepted"),
    (20, "Offer the app as a Docker image", "Accepted"),
    (21, "Host a copy for invited users, described with OpenTofu", "Accepted"),
    (22, "Describe the selected piece", "Accepted"),
    (23, "Deploy the hosted copy from GitHub, after an approval", "Accepted"),
    (24, "Check what chat says against the position", "Accepted"),
    (25, "Show attacks and control on the board", "Accepted"),
    (26, "Show three evaluation bars beside the board", "Accepted"),
)
REQUIREMENTS = 25          # rows of PLAN.md's Requirements table
# What a record's status line says after its status: a later record that adds to it or replaces part of it.
STATUS_NOTES = {17: "ADR 18 lets the page show this log in the browser's console",
                3: "ADR 14 adds three optional agents and a fourth grouped call. ADR 22 adds an agent for the selected piece and a fifth "
                   "call, made only on request",
                9: "ADR 13 replaces the extension and its pairing with a bookmark",
                15: "ADR 16 adds the remote, the workflows and `proof-posters.toml` that this record left until there "
                    "was one"}
STATUS_ACCENT = {"Accepted": "blue", "Proposed": "amber", "Superseded": "grey", "Rejected": "red"}
NUMBERS = ("No", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten", "Eleven", "Twelve",
           "Thirteen", "Fourteen", "Fifteen", "Sixteen", "Seventeen", "Eighteen", "Nineteen", "Twenty", "Twenty-one",
           "Twenty-two", "Twenty-three", "Twenty-four", "Twenty-five", "Twenty-six")


def band(c, x, y, title, accent="ink"):
    c.text(x, y + 22, title, 22, accent, bold=True)
    return y + 54


def adr_list(ns):
    return ", ".join(f"ADR {n}" for n in ns) if ns else "—"


def build():
    adrs = records.adrs()
    records.expect("docs/adr", tuple((a["n"], a["title"], a["status"]) for a in adrs), EXPECTED)
    for a in adrs:
        note = records.plain(a["status_note"])
        note = re.sub(r"^\d{4}-\d{2}-\d{2}\W*", "", note)
        records.expect(f"{a['file']}: what follows its status", note, STATUS_NOTES.get(a["n"], ""))
    head, reqs = records.md_table("PLAN.md", "## Requirements")
    records.expect("PLAN.md: the Requirements table's columns", head, ["#", "Requirement", "Decision", "Phase"])
    records.expect("PLAN.md: the Requirements table's rows", len(reqs), REQUIREMENTS)

    # the requirements each record answers, and the phases the plan builds them in (PLAN.md's table, read back)
    answers = {a["n"]: [] for a in adrs}
    for num, _, decision, phase in reqs:
        for n in sorted({int(x) for x in re.findall(r"\[ADR (\d+)\]", decision)}):
            answers[n].append((num, phase))
    cited_by = {a["n"]: sorted(b["n"] for b in adrs if a["n"] in b["cites"]) for a in adrs}
    count = {s: sum(1 for a in adrs if a["status"] == s) for s in STATUS_ACCENT}

    c = Canvas(ID, f"{NUMBERS[len(adrs)]} decision records: the ADR map",
               "Every architecture decision record in `docs/adr`, with its status as its own file states it, the "
               "records its text links to, and the requirement of the plan it answers. A record's title is its "
               "decision. **Accepted means decided, not built**: what is built, tested and tried is in the plan "
               "(PLAN.md, Phases), not here.",
               W, "docs/adr/0001 to 0026 (each file's title, Status and Date lines, and its links to other records); "
               "PLAN.md, Requirements (the whole table) and the sentence under it")
    X0, X1 = c.x0, c.x1
    WW = X1 - X0
    y = c.y

    # ---- status strip
    c.text(X0, y + 15, "Status", 15, "faint", bold=True)
    px = X0 + 80
    px += c.pill(px, y, f"{len(adrs)} records", "grey", 11.5) + 14
    for s, acc in STATUS_ACCENT.items():
        if count[s] or s in ("Accepted", "Proposed"):
            px += c.pill(px, y, f"{count[s]} {s}", acc, 11.5, dash=None if s == "Accepted" else "6 4") + 14
    y += 44

    # ---- band 1: the records
    y = band(c, X0, y, "The records (docs/adr)")
    cols = [("Record", 110, {"bold": True}), ("Decision: the record's title", 620), ("Status", 330), ("Dated", 130),
            ("Links to", 300), ("Linked from", 300), ("Answers (PLAN.md, Requirements)", WW - 1790)]
    rows = []
    for a in adrs:
        acc = STATUS_ACCENT[a["status"]]
        status = f"[[{acc}|{a['status']}]]"
        if a["n"] in STATUS_NOTES:
            status += f"\n{STATUS_NOTES[a['n']]}"
        ans = "; ".join(f"requirement {num}, phase{'s' if ',' in ph else ''} {ph}" if ph[:1].isdigit()
                        else f"requirement {num}: “{ph}”" for num, ph in answers[a["n"]])
        cells = [f"ADR {a['n']}", a["title"], status, a["date"].replace("-", "."), adr_list(a["cites"]),
                 adr_list(cited_by[a["n"]]), ans or "—"]
        rows.append(cells if a["status"] == "Accepted" else {"cells": cells, "accent": acc})
    y += c.table(X0, y, cols, rows, size=S, anchor="records") + 18
    unanswered = [a["n"] for a in adrs if not answers[a["n"]]]
    y += c.para(X0, y, WW,
                "**Links to** and **Linked from** count only the links a record's text makes to another record's "
                f"file. {adr_list(unanswered)} are named in no row of the plan's Requirements table; the sentence "
                "under that table says ADR 1 and ADR 8 cover the app's form and licence. "
                + " ".join(f"**ADR {a['n']} is {a['status']}**: it is a proposal, not a decision, and the plan's "
                           "Requirements table gives it no phase, so it is drawn here and in the plan only."
                           for a in adrs if a["status"] == "Proposed"), 14, "muted") + 40

    # ---- band 2: the plan's requirements, whole
    y = band(c, X0, y, "The requirements the records answer (PLAN.md, Requirements)")
    rcols = [("#", 70, {"bold": True}), ("Requirement", 1100), ("Decision", 700), ("Phase", WW - 1870)]
    y += c.table(X0, y, rcols, [[r[0], records.plain(r[1]), records.plain(r[2]), r[3]] for r in reqs], size=S,
                 anchor="requirements") + 30
    return c

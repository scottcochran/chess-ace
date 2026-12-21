"""A1 — The ACE checklist: Assess, Calculate, Evaluate.

Draws `docs/Assess Calculate Evaluate(ACE).md` whole (the notes: every heading and every list; they have no
table), `docs/Lichess ACE Tutor.md` whole, and how the app applies the checklist (ADR 3, ADR 12, ADR 14, ADR 2,
PLAN.md's Architecture table). The Piece card of ADR 22 is outside the checklist and is drawn as that: one card, one table row and
a status pill.

Read at build time, and compared both ways with the literals below:
- the notes, parsed strictly: the three steps and nine entries of "The Checklist", every heading in order, and the
  number of list items under each heading (OUTLINE, STEPS, WHERE);
- `backend/ace/agents/schema.py` (`GROUPS`, `CORE`, with `ast`) and `frontend/src/ace-panels/facts.ts` (`GROUPS`,
  `CORE`, strict regex): the notes' nine entries, in the notes' order, are the nine core agents in the code's order,
  and the notes' three steps are the page's names for the three core groups; the groups outside `CORE` are `ref`
  and `pce`;
- the tutor notes' three panel lines, PLAN.md's Architecture table, ADR 2's table of agents and ADR 12's table of
  cards: the same nine names in the same order;
- every sentence drawn in quotation marks is looked up in its file (`quoted`).
A heading, an entry or an item added to, removed from or moved in the notes fails the build until this diagram is
amended.

Amended 2026.12.21 for phase 18's two tries: PLAN.md ticks both, on the hosted copy running 0.4.1, so the Piece card
is drawn tried, in a browser and with a real key."""
import ast
import re

import records
from lib import Canvas, STATUS, linked, text_width

ID, SLUG = "A1", "ace-checklist"

W = 3200
S = 14

NOTES = "docs/Assess Calculate Evaluate(ACE).md"
TUTOR = "docs/Lichess ACE Tutor.md"
SCHEMA = "backend/ace/agents/schema.py"
FACTS_TS = "frontend/src/ace-panels/facts.ts"
PLAN = "PLAN.md"
ADR2 = "docs/adr/0002-engine-grounded-facts.md"
ADR3 = "docs/adr/0003-langgraph-agent-topology.md"
ADR12 = "docs/adr/0012-required-checklist.md"
ADR14 = "docs/adr/0014-optional-reference-cards.md"
ADR22 = "docs/adr/0022-describe-the-selected-piece.md"

# ---------------------------------------------------------------------------------------------- expectations
NOTES_TITLE = "Assess, Calculate, Evaluate (ACE)"
# "The Checklist" of the notes: (step, what follows its name, its entries), in the notes' order
STEPS = (
    ("Assess", "", ("Material", "Position", "Time")),
    ("Calculate", "depth 3+", ("Checks", "Captures", "Attacks")),
    ("Evaluate", "", ("Tactics", "Plans", "Strategies")),
)
# Every heading of the notes in order: (section, ((subsection or None, top-level items, items under them), ...)).
# Calculation Order holds a text block of four lines and no list; Opening also holds one bold line, "Principles".
OUTLINE = (
    ("The Checklist", ((None, 3, 9),)),
    ("Assess", (("Position", 9, 3), ("Game State", 2, 0), ("Time", 3, 2), ("Pieces", 13, 0), ("King", 4, 0),
                ("Pawns", 5, 2), ("Piece Coordination", 6, 0))),
    ("Calculate", (("Calculation Order", 0, 0), ("Forcing Moves", 6, 3), ("Responses to Attacks", 6, 0),
                   ("Exchanges", 4, 0), ("Move Selection", 9, 0))),
    ("Evaluate", (("Tactics", 19, 4), ("Plans", 6, 0), ("Strategies", 5, 0), ("Defense", 7, 2),
                  ("Superseding Concepts", 5, 0))),
    ("Game Phases", (("Opening", 12, 2), ("Middle Game", 7, 0), ("Endgame", 8, 0))),
    ("Mating Patterns", ((None, 6, 0),)),
)
# Where the notes treat each entry: a subsection of its own under its step, or an item of another subsection
WHERE = {
    "Material": ("item", "Position"), "Position": ("section", "Position"), "Time": ("section", "Time"),
    "Checks": ("item", "Forcing Moves"), "Captures": ("item", "Forcing Moves"), "Attacks": ("item", "Forcing Moves"),
    "Tactics": ("section", "Tactics"), "Plans": ("section", "Plans"), "Strategies": ("section", "Strategies"),
}
# The tutor notes, whole: (heading, its items)
TUTOR_TITLE = "Lichess ACE Tutor"
TUTOR_NOTES = (
    ("Panels", ("**MPT:** Material, Position, Time", "**CCA:** Checks, Captures, Attacks",
                "**TPS:** Tactics, Plans, Strategies")),
    ("Board Hints", ("Hover or focus a panel to highlight board hints", "Toggle highlights on or off")),
    ("Checklist Settings", ("Toggle: require checklist before turn", "Toggle: require checklist each ply",
                            "Toggles: choose which checklist entries are required")),
)
# backend/ace/agents/schema.py
CODE_GROUPS = (
    ("mpt", ("material", "position", "time")),
    ("cca", ("checks", "captures", "attacks")),
    ("tps", ("tactics", "plans", "strategies")),
    ("ref", ("opening", "tabiya", "endgame")),
    ("pce", ("piece",)),
)
CODE_CORE = ("mpt", "cca", "tps")
# the groups outside the checklist: the optional Reference cards (ADR 14) and the selected piece (ADR 22)
CODE_REFERENCE = "ref"
CODE_PIECE = "pce"
# frontend/src/ace-panels/facts.ts: the page's name for each group
PAGE_NAMES = (("mpt", "Assess"), ("cca", "Calculate"), ("tps", "Evaluate"), ("ref", "Reference"), ("pce", "Piece"))
PAGE_CORE = 'export const CORE = GROUPS.filter((group) => group.id !== "ref" && group.id !== "pce");'
# PLAN.md, Architecture: the table's first two columns
PLAN_GROUPS = (
    ("MPT", "Material, Position, Time"), ("CCA", "Checks, Captures, Attacks"), ("TPS", "Tactics, Plans, Strategies"),
    ("Reference (optional)", "Opening, Tabiya, Endgame"), ("Piece (on request)", "Piece"), ("Chat", "Chat window"),
    ("Bot opponent", "Play menu"),
)

# This diagram's own use of the accents: one per step of the method (the legend says so).
STEP_ACCENT = {"Assess": "blue", "Calculate": "teal", "Evaluate": "violet"}


# ---------------------------------------------------------------------------------------------- build-time reads
def quoted(rel, s):
    """A sentence drawn in quotation marks, which its file must still contain word for word."""
    if s not in records.read(rel):
        raise records.RecordError(f"{rel}: no longer says {s!r}")
    return s


_STEP = re.compile(r"(\d)\. \*\*(\w+)\*\*(?: \((.+)\))?")
_ENTRY = re.compile(r"   - (\w+)")
_ITEM = re.compile(r"((?:  )*)- (\S.*)")
_HEAD = re.compile(r"\*\*(.+)\*\*")


def read_notes():
    """The notes as [(section, [(subsection or None, [(kind, depth, text)])])], kind one of step, entry, item, head,
    code. Any line that is not a heading, a list item, a bold line, a rule or a line of a text block raises."""
    lines = records.read(NOTES).split("\n")
    records.expect(f"{NOTES}: its first line", lines[0], f"# {NOTES_TITLE}")
    out, cur, code = [], None, False

    def items():
        nonlocal cur
        if not out:
            raise records.RecordError(f"{NOTES}: a line before the first section")
        if cur is None:
            cur = (None, [])
            out[-1][1].append(cur)
        return cur[1]

    for n, ln in enumerate(lines[1:], 2):
        if code:
            if ln == "```":
                code = False
            else:
                items().append(("code", 0, ln))
        elif ln == "```text":
            code = True
        elif ln in ("", "---"):
            continue
        elif ln.startswith("## "):
            out.append((ln[3:], []))
            cur = None
        elif ln.startswith("### "):
            cur = (ln[4:], [])
            out[-1][1].append(cur)
        elif _HEAD.fullmatch(ln):
            items().append(("head", 0, _HEAD.fullmatch(ln).group(1)))
        elif _STEP.fullmatch(ln):
            m = _STEP.fullmatch(ln)
            items().append(("step", 0, (int(m.group(1)), m.group(2), m.group(3) or "")))
        elif _ENTRY.fullmatch(ln):
            items().append(("entry", 1, _ENTRY.fullmatch(ln).group(1)))
        elif _ITEM.fullmatch(ln):
            m = _ITEM.fullmatch(ln)
            items().append(("item", len(m.group(1)) // 2, m.group(2)))
        else:
            raise records.RecordError(f"{NOTES}, line {n}: not a heading, a list item or a text block: {ln!r}")
    if code:
        raise records.RecordError(f"{NOTES}: a text block is not closed")
    return out


def counts(its):
    """List items at the top level and under them. A bold line and a line of a text block are not items."""
    li = [d for k, d, _t in its if k in ("item", "step", "entry")]
    return sum(1 for d in li if d == 0), sum(1 for d in li if d > 0)


def read_checklist(notes):
    """The steps and entries of the notes' "The Checklist", in order."""
    steps = []
    for kind, _, val in notes[0][1][0][1]:
        if kind == "step":
            records.expect(f"{NOTES}: the number of step {val[1]}", val[0], len(steps) + 1)
            steps.append([val[1], val[2], []])
        elif kind == "entry" and steps:
            steps[-1][2].append(val)
        else:
            raise records.RecordError(f"{NOTES}: The Checklist holds something that is not a step or an entry")
    return tuple((s, extra, tuple(es)) for s, extra, es in steps)


def read_tutor():
    lines = records.read(TUTOR).split("\n")
    records.expect(f"{TUTOR}: its first line", lines[0], f"# {TUTOR_TITLE}")
    out = []
    for n, ln in enumerate(lines[1:], 2):
        if ln == "":
            continue
        if ln.startswith("## "):
            out.append((ln[3:], []))
        elif ln.startswith("- ") and out:
            out[-1][1].append(ln[2:])
        else:
            raise records.RecordError(f"{TUTOR}, line {n}: not a heading or a list item: {ln!r}")
    return tuple((h, tuple(its)) for h, its in out)


def read_schema():
    """`GROUPS` and `CORE` of schema.py, by `ast`: the module is never imported."""
    found = {}
    for node in ast.parse(records.read(SCHEMA)).body:
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            name = node.target.id
        elif isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
        else:
            continue
        if name in ("GROUPS", "CORE"):
            if name in found:
                raise records.RecordError(f"{SCHEMA}: {name} is assigned twice")
            found[name] = ast.literal_eval(node.value)
    if set(found) != {"GROUPS", "CORE"}:
        raise records.RecordError(f"{SCHEMA}: GROUPS and CORE are not both module-level literals")
    return tuple((g, tuple(a)) for g, a in found["GROUPS"].items()), tuple(found["CORE"])


_TS_GROUPS = re.compile(r"export const GROUPS = \[\n((?:  \{ id: .*\},\n)+)\] as const;\n")
_TS_GROUP = re.compile(r'  \{ id: "(\w+)", name: "(\w+)", panels: \[((?:"\w+"(?:, )?)+)\] \},')


def read_facts_ts():
    src = records.read(FACTS_TS)
    m = _TS_GROUPS.search(src)
    if not m:
        raise records.RecordError(f"{FACTS_TS}: GROUPS is not the list of groups the diagram expects")
    groups = []
    for ln in m.group(1).rstrip("\n").split("\n"):
        g = _TS_GROUP.fullmatch(ln)
        if not g:
            raise records.RecordError(f"{FACTS_TS}: a line of GROUPS is not a group: {ln!r}")
        groups.append((g.group(1), g.group(2), tuple(re.findall(r'"(\w+)"', g.group(3)))))
    if PAGE_CORE not in src:
        raise records.RecordError(f"{FACTS_TS}: CORE is no longer every group but ref and pce")
    return tuple(groups)


# ---------------------------------------------------------------------------------------------- layout helpers
def band(c, x, y, title, accent="ink"):
    c.text(x, y + 22, title, 22, accent, bold=True)
    return y + 54


def status_strip(c, x0, x1, y, items):
    c.text(x0, y + 15, "Status", 15, "faint", bold=True)
    px0 = x0 + 80
    px = px0
    for lab, key, extra in items:
        lw = text_width(lab, 13.5, True) + 8
        pw = text_width(STATUS[key][0] + (f" · {extra}" if extra else ""), 11.5, True) + 18
        if px + lw + pw > x1:
            px = px0
            y += 34
        c.text(px, y + 15, lab, 13.5, "ink", bold=True)
        px += lw
        px += c.status(px, y, key, extra) + 26
    return y + 42


def cards_at(c, x, y, w, gap, specs, size=S):
    """A row of cards of equal height, measured over every card in the row. specs: (title, body, accent, kwargs)."""
    n = len(specs)
    cw = (w - (n - 1) * gap) / n
    h = max(c.card(0, 0, cw, t, b, draw=False, size=size, status=k.get("status"), sub=k.get("sub"))
            for t, b, _, k in specs)
    for i, (t, b, acc, k) in enumerate(specs):
        c.card(x + i * (cw + gap), y, cw, t, b, accent=acc, h=h, size=size, **k)
    return h


PAD = 16
INDENT = 22       # per level of a nested list
LGAP = 3
COLGAP = 26


def split_cols(its, ncols):
    """A list in columns, split only before a top-level line, and before a bold line when there is one."""
    if ncols == 1 or len(its) < 2:
        return [its]
    heads = [i for i, (k, _, _t) in enumerate(its) if k == "head" and i > 0]
    if heads:
        cut = heads[0]
    else:
        tops = [i for i, (_, d, _t) in enumerate(its) if d == 0 and i > 0]
        cut = min(tops, key=lambda i: (abs(i - len(its) / 2), i))
    return [its[:cut], its[cut:]]


def list_card(c, x, y, w, title, its, accent, sub=None, ncols=1, h=None, draw=True, anchor=None, dash=None):
    """A card that holds a list of the notes as the notes nest it: (kind, depth, text) lines, a dot for a top-level
    item, a dash for an item under it, a bold line for a bold line, code font for a line of a text block. The height
    is measured over its own lines; `h` only stretches it to its row."""
    head = c.card(0, 0, w, title, (), draw=False, size=S, sub=sub)
    cols = split_cols(its, ncols)
    cw = (w - 2 * PAD - (len(cols) - 1) * COLGAP) / len(cols)

    def rich(kind, text):
        return f"**{text}**" if kind == "head" else (f"`{text}`" if kind == "code" else text)

    def run(col, cx, draw_it):
        yy = y + head + 2
        for kind, depth, text in col:
            lead = 0 if kind in ("head", "code") else 16
            tx = cx + depth * INDENT + lead
            tw = cw - depth * INDENT - lead
            if draw_it and lead:
                c.text(cx + depth * INDENT + 1, yy + S, "•" if depth == 0 else "–", S, accent, bold=True)
            yy += c.para(tx, yy, tw, rich(kind, text), S, "ink", draw=draw_it) + LGAP
        return yy - y

    need = max(run(col, 0, False) for col in cols) + PAD - 6
    hh = max(need, h or 0)
    if not draw:
        return hh
    c.card(x, y, w, title, (), accent=accent, h=hh, size=S, sub=sub, anchor=anchor, dash=dash)
    for i, col in enumerate(cols):
        run(col, x + PAD + i * (cw + COLGAP), True)
    return hh


def list_row(c, x, y, w, gap, specs):
    """A row of list cards of equal height. specs: dicts with title, its, accent, sub, units, ncols, anchor, dash."""
    units = sum(s["units"] for s in specs)
    uw = (w - (len(specs) - 1) * gap) / units
    ws = [uw * s["units"] for s in specs]

    def draw(s, cx, cw, h, d):
        return list_card(c, cx, y, cw, s["title"], s["its"], s["accent"], sub=s["sub"], ncols=s["ncols"], h=h,
                         draw=d, anchor=s["anchor"], dash=s.get("dash"))

    h = max(draw(s, 0, cw, None, False) for s, cw in zip(specs, ws))
    cx = x
    for s, cw in zip(specs, ws):
        draw(s, cx, cw, h, True)
        cx += cw + gap
    return h


def slug(*parts):
    return "notes-" + "-".join(re.sub(r"[^a-z]+", "-", p.lower()).strip("-") for p in parts)


# ---------------------------------------------------------------------------------------------- the diagram
def build():
    # ---- read and compare
    notes = read_notes()
    records.expect(f"{NOTES}: its headings and the items under each",
                   tuple((h2, tuple((h3,) + counts(its) for h3, its in subs)) for h2, subs in notes), OUTLINE)
    steps = read_checklist(notes)
    records.expect(f"{NOTES}: The Checklist", steps, STEPS)
    sections = {h2: dict(subs) for h2, subs in notes}

    def where(step, entry):
        if entry in sections[step]:
            return ("section", entry)
        for h3, its in notes[[h for h, _ in notes].index(step)][1]:
            if any(k == "item" and d == 0 and t == entry for k, d, t in its):
                return ("item", h3)
        raise records.RecordError(f"{NOTES}: {entry} is neither a subsection nor a top-level item of {step}")

    records.expect(f"{NOTES}: where each entry is treated",
                   {e: where(s, e) for s, _, es in steps for e in es}, WHERE)

    groups, core = read_schema()
    records.expect(f"{SCHEMA}: GROUPS", groups, CODE_GROUPS)
    records.expect(f"{SCHEMA}: CORE", core, CODE_CORE)
    records.expect(f"{SCHEMA}: the groups outside CORE", tuple(g for g, _ in groups if g not in core),
                   (CODE_REFERENCE, CODE_PIECE))
    page = read_facts_ts()
    records.expect(f"{FACTS_TS}: GROUPS, ids and panels", tuple((g, p) for g, _, p in page), CODE_GROUPS)
    records.expect(f"{FACTS_TS}: GROUPS, names", tuple((g, n) for g, n, _ in page), PAGE_NAMES)
    agents_of = dict(groups)
    page_name = dict(PAGE_NAMES)
    # the notes' nine entries, in the notes' order, are the nine core agents, in the code's order
    records.expect("the notes' entries against the core agents of schema.py",
                   tuple(tuple(e.lower() for e in es) for _, _, es in steps), tuple(agents_of[g] for g in core))
    records.expect("the notes' steps against the page's names for the core groups (facts.ts)",
                   tuple(s for s, _, _e in steps), tuple(page_name[g] for g in core))
    group_of = {e: g for (_, _, es), g in zip(steps, core) for e in es}
    optional = {a.title() for a in agents_of[CODE_REFERENCE]}

    tutor = read_tutor()
    records.expect(f"{TUTOR}: its headings and items", tutor, TUTOR_NOTES)
    records.expect(f"{TUTOR}: Panels against the code's groups and the notes' entries",
                   tuple(tutor[0][1]), tuple(f"**{g.upper()}:** {', '.join(es)}" for (_, _, es), g in zip(steps, core)))

    phead, prows = records.md_table(PLAN, "## Architecture")
    records.expect(f"{PLAN}: the Architecture table's columns", phead, ["Group", "Panels", "Model requests"])
    records.expect(f"{PLAN}: the Architecture table's groups and panels", tuple((r[0], r[1]) for r in prows),
                   PLAN_GROUPS)
    records.expect(f"{PLAN}: the Architecture table's first three rows against the notes",
                   tuple((r[0], r[1]) for r in prows[:3]),
                   tuple((g.upper(), ", ".join(es)) for (_, _, es), g in zip(steps, core)))

    fhead, frows = records.md_table(ADR2, "## Decision")
    records.expect(f"{ADR2}: the table's columns", fhead, ["Group", "Agent", "Facts"])
    records.expect(f"{ADR2}: the table's groups and agents", tuple((r[0], r[1]) for r in frows),
                   tuple((group_of[e].upper(), e) for _, _, es in steps for e in es))
    facts_of = {r[1]: records.plain(r[2]) for r in frows}

    qhead, qrows = records.md_table(ADR12, "### What completes an entry")
    records.expect(f"{ADR12}: the table's columns", qhead, ["Card", "Question"])
    records.expect(f"{ADR12}: the nine cards", tuple(r[0] for r in qrows), tuple(e for _, _, es in steps for e in es))

    # what ADR 14 says the notes mention, looked up in the notes
    def has_item(h2, h3, text):
        return any(k == "item" and t == text for k, _, t in sections[h2][h3])

    records.expect("the notes: what ADR 14 quotes from them",
                   (has_item("Game Phases", "Opening", "Tabiya: known position with well-studied branches"),
                    has_item("Evaluate", "Plans", "Transformations"),
                    has_item("Game Phases", "Endgame", "Tables of solved endgames")), (True, True, True))

    adrs = {a["n"]: a for a in records.adrs()}
    for n in (2, 3, 12, 14, 22):
        if adrs[n]["status"].lower() not in STATUS:
            raise records.RecordError(f"{adrs[n]['file']}: a status the diagram has no pill for")

    # the headings of the notes that are not an entry of the checklist (the diagram's own observation)
    plain_heads, held, ref_heads = [], [], []
    for h2, subs in notes[1:]:
        for h3, its in subs:
            name = h3 or h2
            if h2 in STEP_ACCENT and WHERE.get(name) == ("section", name) and name in dict(
                    (s, es) for s, _, es in steps)[h2]:
                continue
            if any(v == ("item", name) for v in WHERE.values()):
                held.append(name)
            elif name in optional:
                ref_heads.append(name)
            else:
                plain_heads.append(name)
    n_itemonly = sum(1 for v in WHERE.values() if v[0] == "item")
    NUM = ("No", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine")
    total_items = sum(sum(counts(its)) for _, subs in notes[1:] for _, its in subs)

    c = Canvas(ID, "The ACE checklist: Assess, Calculate, Evaluate",
               "What the method is, as its own notes state it: three steps in order, three entries under each, and "
               "what the notes list for each entry. Then the notes whole, section by section, and how the app "
               "applies them: nine panels, one agent each, in the notes' order. **The notes are a player's "
               "checklist, not a specification**: the app's panels are named for the nine entries, and most of the "
               "notes' other sections have no panel of their own. The three optional Reference cards are not part "
               "of the checklist (ADR 14), and neither is the Piece card, which describes the piece the player "
               "clicks (ADR 22).",
               W, f"{NOTES} (every heading and list; it has no table); {TUTOR} (whole); ADR 3 (Context, Decision); "
               "ADR 12 (Context, What completes an entry, When it is required); ADR 14 (Context, Checklist); ADR 22 "
               "(Decision; Checklist); ADR 2 "
               "(Decision, its table; Consequences); PLAN.md (Architecture, its table; phases 2, 3, 6, 8 and 18; "
               "Status; Testing; "
               "Open questions); README.md (Add an API key); read as a check: backend/ace/agents/schema.py, "
               "frontend/src/ace-panels/facts.ts")
    X0, X1 = c.x0, c.x1
    WW = X1 - X0
    y = c.y

    # ---- status strip
    quoted(PLAN, "- [x] Nine panels showing facts on every position change")
    quoted(PLAN, "- [x] Cards that ask a question and cover their facts until **Done**")
    quoted(PLAN, "- [x] Board highlights when hovering over or focusing a panel, with an on/off toggle")
    quoted(PLAN, "- [x] Test Mammouth with a real key")
    quoted(PLAN, "`uv run pytest` with a fake model")
    quoted("README.md", "Only Mammouth, Ollama, Groq and Anthropic have been tested with real models so far.")
    quoted(PLAN, "| Do OpenRouter, Gemini and OpenAI work? They have been tested only with pretend replies. Groq, "
                 "Anthropic and several Mammouth models were tried on 2026.12.18, and analysis, chat and the bot "
                 "opponent worked with each |")
    quoted(PLAN, "- [x] The page: a click selects a piece, a Piece panel shows its facts, and the checklist covers it")
    quoted(PLAN, "- [x] Try it in a browser: select pieces of both colours, hide the panel, and use the checklist: "
                 "tried by the operator on 2026.12.21 on the hosted copy running 0.4.1\n")
    quoted(PLAN, "- [x] Try the Piece panel's analysis and a chat question about a piece with a real key: tried by "
                 "the operator on 2026.12.21 on the hosted copy running 0.4.1, who reported that all pass\n")
    quoted(PLAN, "Phase 18 describes the piece you click in a panel of its own; it is built, tested, and tried in a "
                 "browser and with a real model on that hosted copy.")
    y = status_strip(c, X0, X1, y, [(f"ADR {n}", adrs[n]["status"].lower(), "") for n in (2, 3, 12, 14, 22)] + [
        ("Nine panels of facts (PLAN.md, phase 2)", "built", ""),
        ("Board hints from a panel, with a toggle (PLAN.md, phase 6)", "built", ""),
        ("The required checklist (PLAN.md, phase 8)", "built", ""),
        ("Facts and graph (PLAN.md, Testing)", "tested", "with a fake model"),
        ("AI commentary through Mammouth, Ollama, Groq and Anthropic (README.md)", "tried", ""),
        ("Through OpenRouter, Gemini and OpenAI (PLAN.md, Open questions)", "untested", ""),
        ("The Piece card (PLAN.md, phase 18)", "tested", "with a fake model"),
        ("The Piece card (PLAN.md, phase 18)", "tried", "in a browser and with a real key, 2026.12.21"),
    ])
    y += c.para(X0, y, WW,
                "The notes and the tutor notes are records, not code: they have no status of their own. **Accepted "
                "means decided, not built**; what is built, tested and tried is as PLAN.md and README.md state it.",
                14.5, "muted") + 30

    # ---- band 1: the picture
    y = band(c, X0, y, f"The checklist: three steps in order, nine entries ({NOTES}, The Checklist)")
    GAP = 84
    rw = (WW - 2 * GAP) / 3
    IN = 22
    CG = 18
    cw = (rw - 2 * IN - 2 * CG) / 3
    y_region = y + 12

    def entry_body(step, entry):
        kind, h3 = WHERE[entry]
        its = sections[step][h3]
        link = linked("#" + slug(step, h3), f"{step}, {h3}")
        name = entry.lower()
        if kind == "section":
            top, nested = counts(its)
            b1 = (f"**In the notes:** a section of its own, {link}, with {top} items"
                  + (f" and {nested} more under them." if nested else "."))
            b2 = "It lists: " + " · ".join(t for k, d, t in its if d == 0)
        else:
            idx = [i for i, (k, d, t) in enumerate(its) if d == 0 and t == entry][0]
            under = []
            for k, d, t in its[idx + 1:]:
                if d == 0:
                    break
                under.append(t)
            tops = [t for _, d, t in its if d == 0]
            b1 = (f"**In the notes:** no section of its own. It is item {tops.index(entry) + 1} of {len(tops)} in "
                  f"{link}.")
            b2 = ("Under it: " + " · ".join(under)) if under else "Nothing is listed under it."
        b3 = f"**In the app:** the panel and agent `{name}`, in group `{group_of[entry]}`."
        return [b1, b2, b3]

    specs = [[(e, entry_body(s, e)) for e in es] for s, _, es in steps]
    note_of = {}
    for (s, _, es), g in zip(steps, core):
        note_of[s] = (f"The tutor notes call these three **{g.upper()}**. In the code they are group `{g}`, which "
                      f"the page names {page_name[g]}.")
    nh = max(c.para(0, 0, rw - 2 * IN, t, S, draw=False) for t in note_of.values())
    ch = max(c.card(0, 0, cw, t, b, draw=False, size=S) for row in specs for t, b in row)
    rh = 34 + nh + 12 + ch + IN
    for i, ((s, extra, es), row) in enumerate(zip(steps, specs)):
        rx = X0 + i * (rw + GAP)
        acc = STEP_ACCENT[s]
        c.region(rx, y_region, rw, rh, f"{i + 1}. {s}" + (f" ({extra})" if extra else ""), acc, size=16)
        c.para(rx + IN, y_region + 34, rw - 2 * IN, note_of[s], S, "muted")
        for j, (t, b) in enumerate(row):
            c.card(rx + IN + j * (cw + CG), y_region + 34 + nh + 12, cw, t, b, accent=acc, h=ch, size=S,
                   anchor="entry-" + t.lower())
        if i:
            c.arrow([(rx - GAP + 8, y_region + rh / 2), (rx - 8, y_region + rh / 2)], "grey", sw=2.4)
    y = y_region + rh + 26
    y += c.legend(X0, y, [
        ("box", "blue", "Assess"), ("box", "teal", "Calculate"), ("box", "violet", "Evaluate"),
        ("box", "grey", "a section of the notes that is not an entry"),
        ("box", "amber", "a section with the name of an optional Reference card", "6 4"),
        ("arrow", "grey", "the order in which the notes number the steps"),
    ], title="Legend (this diagram's own: one accent for each step of the method)") + 14
    y += c.para(X0, y, WW,
                "The notes number the steps 1, 2, 3 and write \"(depth 3+)\" after Calculate; they say nothing more "
                "about the order of the entries than the order they list them in. The abbreviations MPT, CCA and TPS "
                f"are the tutor notes' ({TUTOR}, Panels), not the notes'. Checked when this diagram is built: the "
                "notes' nine entries, in the notes' order, are the nine core agents of `GROUPS` in `schema.py`, in "
                "the code's order, and the notes' three steps are the names `facts.ts` gives the three core groups.",
                14, "muted") + 40

    # ---- bands 2 to 5: the notes, section by section
    def sub_of(h2, name):
        if h2 in STEP_ACCENT and name in dict((s, es) for s, _, es in steps)[h2] and WHERE[name][0] == "section":
            also = [e for e, v in WHERE.items() if v == ("item", name)]
            return STEP_ACCENT[h2], (f"Entry of the checklist. Panel and agent `{name.lower()}`."
                                     + (f" Also holds the entry {', '.join(also)} as an item." if also else "")), None
        holds = [e for e, v in WHERE.items() if v == ("item", name)]
        if holds and h2 in STEP_ACCENT:
            return STEP_ACCENT[h2], f"Not an entry. Holds the {'entries' if len(holds) > 1 else 'entry'} " + \
                ", ".join(holds) + " as items.", None
        if name in optional:
            return "amber", ("Not an entry. An optional Reference card has this name (ADR 14); it is not part of "
                             "the checklist."), "6 4"
        return "grey", "Not an entry: no panel has this name.", None

    def section_specs(h2):
        out = []
        for h3, its in [x for x in notes if x[0] == h2][0][1]:
            name = h3 or h2
            acc, sub, dash = sub_of(h2, name)
            lines = len(its)
            two = lines > 13
            out.append({"title": name, "its": its, "accent": acc, "sub": sub, "units": 2 if two else 1,
                        "ncols": 2 if two else 1, "anchor": slug(h2, h3) if h3 else slug(h2), "dash": dash})
        return out

    for h2 in ("Assess", "Calculate", "Evaluate"):
        subs = [x for x in notes if x[0] == h2][0][1]
        n_items = sum(sum(counts(its)) for _, its in subs)
        y = band(c, X0, y, f"{h2}: the notes' section, whole ({len(subs)} subsections, {n_items} list items)",
                 STEP_ACCENT[h2])
        y += list_row(c, X0, y, WW, 20, section_specs(h2)) + 40

    # Game Phases and Mating Patterns share a row
    gp = section_specs("Game Phases")
    mp = section_specs("Mating Patterns")
    row = gp + mp
    units = sum(s["units"] for s in row)
    uw = (WW - (len(row) - 1) * 20) / units
    x_mp = X1 - uw * mp[0]["units"]
    n_gp = sum(sum(counts(its)) for _, its in [x for x in notes if x[0] == "Game Phases"][0][1])
    n_mp = sum(sum(counts(its)) for _, its in [x for x in notes if x[0] == "Mating Patterns"][0][1])
    band(c, x_mp, y, f"Mating Patterns ({n_mp} list items)")
    y = band(c, X0, y, f"Game Phases: the notes' section, whole ({len(gp)} subsections, {n_gp} list items)")
    y += list_row(c, X0, y, WW, 20, row) + 18
    y += c.para(X0, y, WW,
                f"**The diagram's own observation, checked against `GROUPS` when it is built.** Under these five "
                f"headings the notes hold {total_items} list items. {NUM[n_itemonly]} of the nine entries have no "
                f"section of their own: Material is an item of Assess, Position, and Checks, Captures and Attacks are items of "
                f"Calculate, Forcing Moves. No entry of the checklist and no panel is named for "
                f"{', '.join(plain_heads[:-1])} or {plain_heads[-1]}. {' and '.join(ref_heads)} are also the names "
                "of optional Reference cards. The notes give no key to the notation under Calculation Order or to "
                "\"bb\" and \"ww\" under Pawn box, and none is drawn.", 14, "muted") + 40

    # ---- band 6: how the app applies it
    y = band(c, X0, y, "How the app applies the checklist (ADR 3, ADR 12, ADR 14, ADR 22, ADR 2, PLAN.md)")
    q = quoted
    y += cards_at(c, X0, y, WW, 20, [
        ("Nine panels, one agent each", [
            f"\"{q(ADR3, 'Each of the nine ACE subcategories needs its own analysis and policy.')}\" (ADR 3, "
            "Context)",
            f"\"{q(ADR3, 'An agent is a facts builder, a prompt section, an output schema and a policy.')}\" (ADR "
            "3, Decision)",
            "Agents that pass their pre-check are combined into one call per group, so the three steps are three "
            "model requests (ADR 3, Decision; PLAN.md, Architecture).",
            "B3 draws the agents.",
        ], "teal", {"status": "built", "status_extra": "PLAN.md, phases 2 and 3"}),
        ("The notes feed the prompts, and the facts set the limit", [
            "Prompts draw on the matching parts of the ACE notes (ADR 3, Decision). No record says which part "
            "matches which agent.",
            f"\"{q(ADR2, 'Some ideas in the ACE notes, such as initiative or harmony between pieces, have no exact calculation.')}"
            f" {q(ADR2, 'The model may discuss them, but must cite the facts it relies on.')}\" (ADR 2, "
            "Consequences)",
        ], "blue", {}),
        ("The checklist can be required before a move", [
            "The tutor notes ask for three settings: require the checklist before a turn, require it on each ply, "
            "and choose which entries are required (ADR 12, Context).",
            f"\"{q(ADR12, 'While an entry is required and not yet done, its card covers the facts and AI analysis and shows a question instead')}\""
            " (ADR 12, What completes an entry). The player presses **Done**; the app doesn't judge the answer.",
            f"\"{q(ADR12, 'Both requirements are off by default')}\" (ADR 12, When it is required).",
            "C1 draws ADR 12 in full.",
        ], "brown", {"status": "built", "status_extra": "PLAN.md, phase 8"}),
        ("The Reference cards are not part of the checklist", [
            f"\"{q(ADR14, 'They are knowledge to look up, not something to work out at the board, and the ACE checklist stays at nine.')}\""
            " (ADR 14, Checklist)",
            "They can't be required in the checklist (ADR 14, Checklist).",
            "In the code, `CORE` is the three groups of the checklist and `ref` is outside it (`schema.py`, "
            "`facts.ts`: read when this diagram is built).",
        ], "amber", {"status": "optional"}),
        ("The Piece card is not part of the checklist either", [
            f"\"{q(ADR22, 'Clicking a piece describes it in a card of its own, **Piece**.')}\" (ADR 22, Decision). "
            "It asks the other way round from the nine: what is this piece doing? (ADR 22, Context)",
            f"\"{q(ADR22, 'While a required entry is still covered, the Piece card is covered too, because its facts would give answers away.')}\""
            " (ADR 22, Checklist). It can't be required in the checklist (ADR 22, Checklist).",
            "In the code, `pce` is a fifth group outside `CORE`, with one agent, `piece` (`schema.py`, `facts.ts`: "
            "read when this diagram is built).",
            "Tried by the operator on 2026.12.21, on the hosted copy running 0.4.1: in a browser, with pieces of "
            "both colours, hiding the panel and using the checklist; and its analysis and a chat question about a "
            "piece with a real key, \"who reported that all pass\" (PLAN.md, phase 18). The tests use a fake model "
            "(PLAN.md, Testing).",
        ], "blue", {"status": "tried", "status_extra": "2026.12.21, on the hosted copy; PLAN.md, phase 18"}),
        ("What ADR 14 takes from the notes", [
            "The notes mention all three Reference cards (ADR 14, Context).",
            f"They define a tabiya as a \"{q(ADR14, 'known position with well-studied branches')}\", list "
            "\"Transformations\" under Plans, and list \"Tables of solved endgames\" under Endgame (ADR 14, Context).",
            "Checked when this diagram is built: the notes have those three items, under Game Phases, Opening; "
            "Evaluate, Plans; and Game Phases, Endgame.",
        ], "amber", {}),
    ]) + 34
    q(ADR14, '"Transformations" under Plans')
    q(ADR14, '"Tables of solved endgames" under Endgame')
    q(ADR14, "The new cards can't be required in the")
    q(ADR14, "mention all three")
    q(ADR22, "The Piece card can't be required in the")
    q(ADR22, "A player often asks the other way round: what is *this* piece doing?")
    q(ADR22, "A thirteenth agent, `piece`, has its own prompt and policy, in a fifth group, `pce`.")
    q(ADR3, "Agents that pass their pre-check are combined into one call per group.")
    q(ADR3, "Prompts draw on the matching parts of the")
    q(ADR12, "ask for three settings: require the checklist before a turn, require it on each ply, and choose which "
             "entries are required.")
    q(ADR12, "The app doesn't judge the answer.")

    # the tutor notes, whole
    c.text(X0, y + 19, f"The tutor notes, whole ({TUTOR})", 19, "ink", bold=True)
    y += 40
    built = {"Panels": ("teal", "Built: nine panels in these three groups (PLAN.md, phase 2; Architecture)."),
             "Board Hints": ("teal", "Built: board highlights when hovering over or focusing a panel, with an "
                                     "on/off toggle (PLAN.md, phase 6)."),
             "Checklist Settings": ("brown", "Built: before my turn, on every ply, and which entries (PLAN.md, "
                                             "phase 8; ADR 12).")}
    quoted(PLAN, "- [x] Settings: before my turn, on every ply, and which entries")
    y += list_row(c, X0, y, WW, 20, [
        {"title": h, "its": [("item", 0, t) for t in its], "accent": built[h][0], "sub": built[h][1], "units": 1,
         "ncols": 1, "anchor": slug("tutor", h)} for h, its in tutor]) + 34

    # two tables: PLAN.md's, whole, and the diagram's own cross-reference
    TW1 = 1160
    TG = 40
    TW2 = WW - TW1 - TG
    c.text(X0, y + 19, "PLAN.md, Architecture: the table, whole", 19, "ink", bold=True)
    c.text(X0 + TW1 + TG, y + 19, "The diagram's own cross-reference: each entry, from the notes to its panel",
           19, "ink", bold=True)
    y += 40
    h1 = c.table(X0, y, [("Group", 230, {"bold": True}), ("Panels", 330), ("Model requests", TW1 - 560)],
                 [[records.plain(x) for x in r] for r in prows], size=S, anchor="plan-architecture")
    rows = []
    for (s, extra, es), g in zip(steps, core):
        for e in es:
            kind, h3 = WHERE[e]
            rows.append({"cells": [
                f"{s}" + (f" ({extra})" if extra else ""), e,
                (f"its own section, {s}, {h3}" if kind == "section" else f"an item of {s}, {h3}"),
                g.upper(), f"`{g}`", page_name[g], f"`{e.lower()}`", facts_of[e]], "accent": STEP_ACCENT[s]})
    x2 = X0 + TW1 + TG
    h2_ = c.table(x2, y, [
        ("Step (notes)", 190, {"bold": True}), ("Entry (notes)", 120, {"bold": True}),
        ("Where the notes treat it", 290), ("Tutor notes", 100), ("Group in schema.py", 130),
        ("Its name on the page (facts.ts)", 150), ("Agent and panel", 140),
        ("Facts its builder computes (ADR 2, Decision, the table)", TW2 - 1120)], rows, size=S, anchor="entries")
    y += max(h1, h2_) + 16
    y += c.para(X0, y, WW,
                "The columns of the cross-reference are read from the notes, the tutor notes, `schema.py`, `facts.ts` "
                "and ADR 2's table when the diagram is built; putting them side by side is the diagram's own. ADR 12's "
                "table of nine cards is read as a check only (the same nine names in the same order); C1 draws it.",
                14, "muted") + 30
    return c

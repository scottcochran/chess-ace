"""B3 — The agents: groups, facts and optional cards.

Which agents exist, how they are grouped into model requests, what computed facts each one receives, which are
optional, and when one is skipped (ADR 2, ADR 3, ADR 14).

Read at build time, each compared both ways with the literals below, so the backend, the frontend, the records and
this diagram must agree:

- `backend/ace/agents/schema.py`: `GROUPS` and `CORE` (by `ast`)
- `frontend/src/ace-panels/facts.ts`: `GROUPS`, `CORE` and `OPTIONAL` (by strict regex)
- `backend/ace/facts/service.py`: the keys of `BUILDERS` and `REFERENCE` (by `ast`)
- `backend/ace/agents/prompts/`: one `.md` file per agent, and the two others
- `backend/ace/facts/*.py`: which builders mark a fact `aside=True`
- ADR 2's table, ADR 14's table of cards, PLAN.md's Architecture table and the boxes of phases 2, 3, 5 and 10
- `backend/tests/test_analysis.py` and `test_reference.py`: the tests the word *tested* rests on
"""
import ast
import re

import records
from lib import Canvas, STATUS, text_width

ID, SLUG = "B3", "agents"

W = 2800
S = 14

# ------------------------------------------------------------------------------------------- what is expected
# group -> agents, in order, as backend/ace/agents/schema.py and frontend/src/ace-panels/facts.ts both say
GROUPS = (
    ("mpt", ("material", "position", "time")),
    ("cca", ("checks", "captures", "attacks")),
    ("tps", ("tactics", "plans", "strategies")),
    ("ref", ("opening", "tabiya", "endgame")),
)
CORE = ("mpt", "cca", "tps")          # schema.py's CORE; facts.ts filters out the one below
OPTIONAL_GROUP = "ref"
# the name facts.ts gives each group, which is the checklist's step in the ACE notes (and ADR 14's "Reference")
FRONT_NAMES = (("mpt", "Assess"), ("cca", "Calculate"), ("tps", "Evaluate"), ("ref", "Reference"))
# backend/ace/agents/prompts/*.md that are not an agent's section
OTHER_PROMPTS = ("bot", "chat", "common")     # bot: the opponent of ADR 19, drawn on B7
# the only facts module whose builders mark a fact aside=True, and how many times
ASIDE = (("reference.py", 5),)
# PLAN.md: phase -> (title, boxes ticked); none may be unticked
PHASES = ((2, "Facts", 4), (3, "Agents", 4), (5, "Chat", 3), (10, "Reference cards", 6))
PLAN_GROUPS = ("MPT", "CCA", "TPS", "Reference (optional)", "Chat", "Bot opponent")
# the tests "tested" rests on (they run with a fake model)
TESTS = (
    ("backend/tests/test_analysis.py", ("test_three_calls_fill_nine_panels", "test_each_call_holds_only_its_own_facts",
                                        "test_one_failed_group_leaves_the_others",
                                        "test_one_bad_section_leaves_the_others_and_is_not_saved",
                                        "test_every_agent_has_a_prompt")),
    ("backend/tests/test_reference.py", ("test_cards_that_are_off_cost_nothing",
                                         "test_reference_cards_share_a_fourth_request",
                                         "test_no_request_when_no_reference_card_applies",
                                         "test_a_hidden_card_is_not_analyzed_and_default_groups_stay_three")),
)
ADR_STATUS = {"Accepted": "accepted", "Proposed": "proposed", "Superseded": "superseded"}

SCHEMA = "backend/ace/agents/schema.py"
FRONT = "frontend/src/ace-panels/facts.ts"
SERVICE = "backend/ace/facts/service.py"
PROMPTS = "backend/ace/agents/prompts"
FACTS = "backend/ace/facts"
ADR2, ADR3, ADR14 = ("docs/adr/0002-engine-grounded-facts.md", "docs/adr/0003-langgraph-agent-topology.md",
                     "docs/adr/0014-optional-reference-cards.md")


# ------------------------------------------------------------------------------------------- strict reads
def _module_value(rel, name):
    """The value node of the one module-level assignment to `name`."""
    found = []
    for node in ast.parse(records.read(rel)).body:
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.target.id == name:
            found.append(node.value)
        elif isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            found.append(node.value)
    if len(found) != 1 or found[0] is None:
        raise records.RecordError(f"{rel}: expected one module-level assignment to {name}, found {len(found)}")
    return found[0]

README_TRIED = "Only Mammouth, Ollama, Groq and Anthropic have been tested with real models so far."

def backend_groups():
    node = _module_value(SCHEMA, "GROUPS")
    try:
        value = ast.literal_eval(node)
    except ValueError as e:
        raise records.RecordError(f"{SCHEMA}: GROUPS is not a literal") from e
    if not (isinstance(value, dict) and all(isinstance(k, str) and isinstance(v, tuple) and
                                            all(isinstance(a, str) for a in v) for k, v in value.items())):
        raise records.RecordError(f"{SCHEMA}: GROUPS is not a dict of str to tuple of str")
    return tuple(value.items())


def backend_core():
    try:
        return ast.literal_eval(_module_value(SCHEMA, "CORE"))
    except ValueError as e:
        raise records.RecordError(f"{SCHEMA}: CORE is not a literal") from e


def dict_keys(rel, name):
    node = _module_value(rel, name)
    if not (isinstance(node, ast.Dict) and all(isinstance(k, ast.Constant) and isinstance(k.value, str)
                                               for k in node.keys)):
        raise records.RecordError(f"{rel}: {name} is not a dict with string keys")
    return tuple(k.value for k in node.keys)


_TS_BLOCK = re.compile(r"^export const GROUPS = \[\n(.*?)\n\] as const;$", re.S | re.M)
_TS_ROW = re.compile(r'  \{ id: "(\w+)", name: "(\w+)", panels: \[("\w+"(?:, "\w+")*)\] \},')
_TS_CORE = 'export const CORE = GROUPS.filter((group) => group.id !== "%s");'
_TS_OPTIONAL = 'export const OPTIONAL: readonly string[] = GROUPS.find((group) => group.id === "%s")!.panels;'


def frontend_groups():
    """(groups, names) out of facts.ts, and that CORE and OPTIONAL are cut from GROUPS at the optional group."""
    src = records.read(FRONT)
    blocks = _TS_BLOCK.findall(src)
    if len(blocks) != 1:
        raise records.RecordError(f"{FRONT}: expected one 'export const GROUPS = [ … ] as const;', "
                                  f"found {len(blocks)}")
    groups, names = [], []
    for ln in blocks[0].split("\n"):
        m = _TS_ROW.fullmatch(ln)
        if not m:
            raise records.RecordError(f"{FRONT}: a line of GROUPS is not {{ id, name, panels }}: {ln!r}")
        groups.append((m.group(1), tuple(re.findall(r'"(\w+)"', m.group(3)))))
        names.append((m.group(1), m.group(2)))
    lines = src.split("\n")
    for line in (_TS_CORE % OPTIONAL_GROUP, _TS_OPTIONAL % OPTIONAL_GROUP):
        if lines.count(line) != 1:
            raise records.RecordError(f"{FRONT}: expected the line {line!r} once")
    return tuple(groups), tuple(names)


def prompt_files():
    folder = records.ROOT / PROMPTS
    if not folder.is_dir():
        raise records.RecordError(f"{PROMPTS}: no such folder")
    names = sorted(p.name for p in folder.iterdir())
    if any(not n.endswith(".md") for n in names):
        raise records.RecordError(f"{PROMPTS}: holds something that is not a .md file: {names!r}")
    return tuple(n[:-3] for n in names)


def aside_sites():
    folder = records.ROOT / FACTS
    if not folder.is_dir():
        raise records.RecordError(f"{FACTS}: no such folder")
    out = []
    for p in sorted(folder.glob("*.py")):
        n = p.read_text(encoding="utf-8").count("aside=True")
        if n:
            out.append((p.name, n))
    return tuple(out)


def plan_phases():
    """(number, title, ticked) of the phases this diagram cites; an unticked box raises."""
    lines = records.read("PLAN.md").split("\n")
    out = []
    for n, _, _ in PHASES:
        heads = [i for i, ln in enumerate(lines) if re.fullmatch(rf"### {n}\. .+", ln)]
        if len(heads) != 1:
            raise records.RecordError(f"PLAN.md: expected one heading '### {n}. …', found {len(heads)}")
        i = heads[0]
        ticked = 0
        for ln in lines[i + 1:]:
            if ln.startswith("#"):
                break
            if ln.startswith("- [ ]"):
                raise records.RecordError(f"PLAN.md, phase {n}: a box is not ticked: {ln!r}")
            ticked += ln.startswith("- [x]")
        out.append((n, lines[i].split(". ", 1)[1], ticked))
    return tuple(out)


def check_tests():
    for rel, names in TESTS:
        src = records.read(rel)
        for name in names:
            if len(re.findall(rf"^def {name}\(", src, re.M)) != 1:
                raise records.RecordError(f"{rel}: no test named {name}")


def cell(md):
    """A table cell as plain words: links to their text, bold marks dropped."""
    return records.plain(md).replace("**", "")


# ------------------------------------------------------------------------------------------- layout helpers
def row_cards(c, x, y, w, gap, specs, size=S):
    """A row of cards of equal height, measured over every card in the row. specs: (title, body, accent, kwargs).
    Returns the height."""
    n = len(specs)
    cw = (w - (n - 1) * gap) / n
    h = max(c.card(0, 0, cw, t, b, draw=False, size=size, **{a: v for a, v in k.items() if a in ("status", "sub")})
            for t, b, _, k in specs)
    for i, (t, b, acc, k) in enumerate(specs):
        c.card(x + i * (cw + gap), y, cw, t, b, accent=acc, h=h, size=size, **k)
    return h


def band(c, x, y, title, accent="ink", status=None, extra=""):
    """A section heading with an optional status pill. Returns the y where content starts."""
    c.text(x, y + 22, title, 22, accent, bold=True)
    if status:
        c.status(x + text_width(title, 22, True) + 20, y + 4, status, extra)
    return y + 54


def status_strip(c, x0, x1, y, items):
    """items: (label, key, extra). Wraps at x1. Returns the y below."""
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


# ------------------------------------------------------------------------------------------- the diagram
def build():
    # ---- the checks: backend, frontend, records and this diagram must agree
    records.expect(f"{SCHEMA}: GROUPS", backend_groups(), GROUPS)
    records.expect(f"{SCHEMA}: CORE", backend_core(), CORE)
    front, names = frontend_groups()
    records.expect(f"{FRONT}: GROUPS (id and panels)", front, GROUPS)
    records.expect(f"{FRONT}: GROUPS (id and name)", names, FRONT_NAMES)
    groups = dict(GROUPS)
    records.expect("the groups that are not optional", tuple(g for g, _ in GROUPS if g != OPTIONAL_GROUP), CORE)
    core_agents = tuple(a for g in CORE for a in groups[g])
    agents = tuple(a for _, ags in GROUPS for a in ags)
    records.expect(f"{SERVICE}: the keys of BUILDERS", dict_keys(SERVICE, "BUILDERS"), core_agents)
    records.expect(f"{SERVICE}: the keys of REFERENCE", dict_keys(SERVICE, "REFERENCE"), groups[OPTIONAL_GROUP])
    records.expect(f"{PROMPTS}: the prompt files", prompt_files(), tuple(sorted(agents + OTHER_PROMPTS)))
    records.expect(f"{FACTS}: the modules that mark a fact aside=True", aside_sites(), ASIDE)
    records.expect("PLAN.md: phases 2, 3, 5 and 10, every box ticked", plan_phases(), PHASES)
    check_tests()

    head2, rows2 = records.md_table(ADR2, "## Decision")
    records.expect(f"{ADR2}: the table's columns", head2, ["Group", "Agent", "Facts"])
    records.expect(f"{ADR2}: the table's groups and agents", tuple((r[0].lower(), r[1].lower()) for r in rows2),
                   tuple((g, a) for g in CORE for a in groups[g]))
    facts_of = {r[1].lower(): cell(r[2]) for r in rows2}

    head14, rows14 = records.md_table(ADR14, "## Decision")
    records.expect(f"{ADR14}: the table's columns", head14, ["Card", "Question it answers", "Source"])
    records.expect(f"{ADR14}: the table's cards", tuple(cell(r[0]).lower() for r in rows14), groups[OPTIONAL_GROUP])
    source_of = {cell(r[0]).lower(): cell(r[2]) for r in rows14}

    headp, rowsp = records.md_table("PLAN.md", "## Architecture")
    records.expect("PLAN.md: the Architecture table's columns", headp, ["Group", "Panels", "Model requests"])
    records.expect("PLAN.md: the Architecture table's groups", tuple(r[0] for r in rowsp), PLAN_GROUPS)
    records.expect("PLAN.md: the Architecture table's panels",
                   tuple(tuple(p.lower() for p in r[1].split(", ")) for r in rowsp[:4]), tuple(a for _, a in GROUPS))
    requests_of = dict(zip([g for g, _ in GROUPS] + ["chat"], (cell(r[2]) for r in rowsp)))

    adrs = {a["n"]: a for a in records.adrs()}
    for n in (2, 3, 14):
        if adrs[n]["status"] not in ADR_STATUS:
            raise records.RecordError(f"{adrs[n]['file']}: a status this diagram has no pill for")

    name_of = dict(FRONT_NAMES)
    n_core, n_all = len(core_agents), len(agents)
    records.expect("the agents of the three core groups", n_core, 9)       # "nine agents", "three grouped calls"
    records.expect("the agents of all four groups", n_all, 12)

    c = Canvas(ID, "The agents: groups, facts and optional cards",
               "Twelve agents write the panels' AI text, and a thirteenth, chat, answers questions. A fourteenth, the bot "
               "opponent of ADR 19, chooses a move and is drawn on B7, not here. Code computes "
               "every fact an agent is given, and the model only explains them (ADR 2). The nine agents of the ACE "
               "checklist are combined into three model requests, one per group (ADR 3). Three more, **Opening, "
               "Tabiya and Endgame, are optional**: they share a fourth request, made only while one of their cards "
               "is shown and has something to explain (ADR 14). **The grouping drawn here is checked at build time** "
               "against the backend's and the frontend's own lists.",
               W, "ADR 2 (Decision and its table, Consequences); ADR 3 (Decision with both graphs, Consequences, "
               "Alternatives); ADR 14 (Decision and its table of cards, Opening, Endgame, AI analysis policies and "
               "chat, Checklist, Consequences); docs/Assess Calculate Evaluate(ACE).md (The Checklist); PLAN.md "
               "(Architecture table; phases 2, 3, 5, 10). Checked against backend/ace/agents/schema.py, "
               "backend/ace/agents/prompts/, backend/ace/facts/service.py, backend/ace/facts/*.py, "
               "frontend/src/ace-panels/facts.ts, backend/tests/test_analysis.py and test_reference.py")
    X0, X1 = c.x0, c.x1
    WW = X1 - X0
    c.note = "amended 2026.12.18"
    if README_TRIED not in records.read("README.md"):
        raise records.RecordError(f"README.md: no longer says {README_TRIED!r}")
    y = c.y

    # ---- status strip
    y = status_strip(c, X0, X1, y, [
        *[(f"ADR {n}", ADR_STATUS[adrs[n]["status"]], "") for n in (2, 3, 14)],
        ("Nine facts builders", "built", "PLAN.md, phase 2"),
        ("Three grouped calls", "built", "PLAN.md, phase 3"),
        ("The same, with a fake model", "tested", "test_analysis.py"),
        ("Mammouth, with a real key", "tried", "PLAN.md, phase 3"),
        ("Chat", "built", "PLAN.md, phase 5"),
        ("Reference cards", "built", "PLAN.md, phase 10"),
        ("Their shared request, with a fake model", "tested", "test_reference.py"),
        ("The three cards, with a real key", "tried", "PLAN.md, phase 10"),
        ("Reference cards", "optional", "ADR 14"),
    ])
    y += c.para(X0, y, WW,
                "**Accepted means decided.** What is built is what PLAN.md ticks in phases 2, 3, 5 and 10. **Tested** "
                "means the automated tests, which use a fake model. **Tried** is PLAN.md, phase 3: \"Test Mammouth "
                "with a real key\", and phase 10: \"Try all three cards with a real key\", four analyses through "
                "Mammouth. **" + README_TRIED[:-1].replace("tested", "tried").replace(" so far", "")
                + "** (README.md).", 14.5, "muted") + 34

    # =================================================================== the picture
    y = band(c, X0, y, "From facts to panels: four grouped requests, and chat apart (ADR 2, ADR 3, ADR 14)")
    y += c.legend(X0, y, [
        ("box", "blue", "computed facts: python-chess and Stockfish"),
        ("box", "green", "an agent: AI text about its own facts"),
        ("box", "amber", "an optional agent", "6 4"),
        ("box", "teal", "one model request, built by the backend"),
        ("box", "violet", "policy checks (ADR 5)"),
        ("box", "brown", "the page"),
        ("arrow", "blue", "facts"),
        ("arrow", "green", "AI text"),
    ]) + 62

    FW, PW, G1, G2 = 340, 200, 80, 90
    xf = X0
    xpre = xf + FW + G1
    xr = xpre + PW + G2
    RW = WW - 2 * (FW + G1 + PW + G2)
    xpost = xr + RW + G2
    xpan = xpost + PW + G1
    top = y
    IN, AG = 24, 20
    aw = (RW - 2 * IN - 2 * AG) / 3
    NOTE = ("A card that is not shown has no facts and no agent. A card with nothing to say is left out of the "
            "request. If none of the three applies, no request is made (ADR 14).")

    def agent_spec(g, a):
        opt = g == OPTIONAL_GROUP
        body = [facts_of[a] if not opt else f"From: {source_of[a]}"]
        return (a.capitalize(), body, "amber" if opt else "green",
                {"sub": f"`{a}` · prompt `{a}.md`", "dash": "6 4" if opt else None})

    mids, ry = {}, top
    for g, ags in GROUPS:
        opt = g == OPTIONAL_GROUP
        specs = [agent_spec(g, a) for a in ags]
        ch = max(c.card(0, 0, aw, t, b, draw=False, size=S, sub=k["sub"]) for t, b, _, k in specs)
        nh = c.para(0, 0, RW - 2 * IN, NOTE, 13.5, draw=False) + 14 if opt else 0
        rh = 34 + ch + nh + 22
        label = (f"{g.upper()} · {name_of[g]} · optional · one more model request, only while a card is shown"
                 if opt else f"{g.upper()} · {name_of[g]} · one model request")
        c.region(xr, ry, RW, rh, label, "amber" if opt else "teal", dash="10 6" if opt else None, tint=True)
        for i, (t, b, acc, k) in enumerate(specs):
            c.card(xr + IN + i * (aw + AG), ry + 34, aw, t, b, accent=acc, h=ch, size=S, **k)
        if opt:
            c.para(xr + IN, ry + 34 + ch + 14, RW - 2 * IN, NOTE, 13.5, "muted")
        mids[g] = ry + rh / 2
        ry += rh + 38
    bottom = ry - 38
    H = bottom - top

    c.card(xf, top, FW, "Facts builders", [
        "Code computes the facts, and the model only explains them (ADR 2).",
        "python-chess supplies legal moves, checks, captures, attacks, pins and material.",
        "Stockfish supplies scores and best lines. It runs with one thread and a fixed node limit, so the same "
        "position gives repeatable results.",
        "Each agent has a facts builder: the nine of ADR 2's table, and the three optional reference agents of "
        "ADR 14, whose facts come from the sources that record names. Every fact has an ID, such as `captures.3`, "
        "so that commentary can cite it (ADR 2).",
        "Three new agents, each with a facts builder, prompt and policy (ADR 14).",
        "The score trend needs the game's earlier moves. A position loaded from a FEN has no trend (ADR 2).",
    ], "blue", h=H, size=S, status="built", status_extra="PLAN.md, phases 2 and 10")
    c.card(xpre, top, PW, "Pre-checks", [
        "One per agent: \"9 pre-checks\" in ADR 3's graph.",
        "Agents that pass their pre-check are combined into one call per group (ADR 3).",
        "The policies are ADR 5's.",
    ], "violet", h=H, size=S)
    c.card(xpost, top, PW, "Post-checks", [
        "One per agent: \"9 post-checks\" in ADR 3's graph.",
        "The reply is one JSON object with a section per agent.",
        "The backend validates each section separately, so one bad section does not discard the other two "
        "(ADR 3).",
    ], "violet", h=H, size=S)
    c.card(xpan, top, FW, "Panels", [
        "Each section has a summary, key points with fact IDs, cited lines of moves, and squares or arrows to "
        "highlight (ADR 3).",
        "Facts appear in the panels without waiting for a model call (ADR 2).",
        "The board and facts are useful with no API key (ADR 2).",
        "The calls run in parallel, except with a model on this computer, where they run one at a time. Refresh "
        "works per group (ADR 3).",
        "A full analysis makes 3 model requests (ADR 3). With a Reference card shown that makes 4 requests per "
        "position instead of 3 (ADR 14).",
        "Agents in the same group share a prompt, so the model can see all three sets of facts. Separation "
        "between them is enforced on the output, through fact IDs, rather than by isolation (ADR 3).",
    ], "brown", h=H, size=S)

    mid = top + H / 2
    c.arrow([(xf + FW, mid), (xpre, mid)], "blue")
    c.arrow([(xpost + PW, mid), (xpan, mid)], "green")
    for g, _ in GROUPS:
        c.arrow([(xpre + PW, mids[g]), (xr, mids[g])], "blue")
        c.arrow([(xr + RW, mids[g]), (xpost, mids[g])], "green")
    # facts go to the panels at once, round the model
    ya = top - 34
    c.arrow([(xf + FW / 2, top), (xf + FW / 2, ya), (xpan + FW / 2, ya), (xpan + FW / 2, top)], "blue",
            label="facts, shown without waiting for a model call (ADR 2)")
    y = bottom + 64

    # ---- chat, apart
    specs = [
        ("Facts", ["It sees the current position, its facts and any finished panels (ADR 3).",
                   "Chat sees the facts of the cards on show (ADR 14)."], "blue", {}),
        ("Pre-check", ["Chat has its own policy: \"pre-check\" in ADR 3's second graph."], "violet", {}),
        ("Ask", ["A chat question makes 1 request, or 2 if it uses the tool.",
                 "A question is sent with up to six earlier ones."], "green", {}),
        ("`analyze_line`", ["One read-only tool, which plays out a line and returns the engine's view.",
                            "The graph has no path back to the tool, so a second lookup is impossible rather than "
                            "only forbidden."], "blue", {}),
        ("Answer", ["The second request, made only after the tool was used."], "green", {}),
        ("Post-check", ["Its replies are checked before display, so they arrive whole."], "violet", {}),
        ("Reply", ["What Stockfish said about the line is shown under the reply, even if the reply is blocked.",
                   "Chat replies are not saved."], "brown", {}),
    ]
    CG, CIN = 56, 30
    cw = (WW - 2 * CIN - 6 * CG) / 7
    chh = max(c.card(0, 0, cw, t, b, draw=False, size=S) for t, b, _, _ in specs)
    cy = y + 100
    crh = 100 + chh + 38
    c.region(X0, y, WW, crh, "Chat · a separate agent, with its own graph and policy (ADR 3) · not one of the grouped requests",
             "green", dash=None)
    xs = [X0 + CIN + i * (cw + CG) for i in range(7)]
    c.region(xs[3] - 16, cy - 22, 2 * cw + CG + 32, chh + 40, "at most once per question (ADR 3)", "grey",
             dash="7 5", size=12.5)
    for x, (t, b, acc, k) in zip(xs, specs):
        c.card(x, cy, cw, t, b, accent=acc, h=chh, size=S, **k)
    for i in range(6):
        c.arrow([(xs[i] + cw, cy + chh / 2), (xs[i + 1], cy + chh / 2)], "blue" if i in (0, 3) else "green"
                if i in (2, 4, 5) else "blue")
    yb = y + 40
    c.arrow([(xs[2] + cw / 2, cy), (xs[2] + cw / 2, yb), (xs[5] + cw / 2, yb), (xs[5] + cw / 2, cy)], "green",
            label="no tool used: 1 request (ADR 3)")
    y += crh + 20
    y += c.para(X0, y, WW,
                "ADR 3 draws chat as `facts -> pre-check -> ask -> (analyze_line -> answer) -> post-check -> reply`. "
                "All calls use the chat completions API. With a model that doesn't support tool calls, chat still "
                "works but cannot look up new lines (ADR 3). Chat's prompt, not its policy, tells it to name an "
                "opening only if the facts do (ADR 14).", 14, "muted") + 44

    # =================================================================== every agent
    y = band(c, X0, y, "Every agent: its group, its facts, and whether it is optional")
    cols = [("Group", 190, {"bold": True}), ("Agent", 150, {"bold": True}),
            ("Facts (ADR 2's table, whole); for the optional cards, the Source column of ADR 14's table", 760),
            ("Model requests (PLAN.md, Architecture table)", 420), ("Optional?", 430),
            ("Prompt file", 240), ("Record", WW - 2190)]
    rows = []
    for g, ags in GROUPS:
        opt = g == OPTIONAL_GROUP
        for a in ags:
            cells = [f"{g.upper()} · {name_of[g]}", a.capitalize(),
                     facts_of[a] if not opt else source_of[a], requests_of[g],
                     "[[amber|Optional]]: off until chosen under **Panels**" if opt
                     else "No: one of the nine of the ACE checklist",
                     f"`{a}.md`",
                     "ADR 14" if opt else "ADR 2 (facts), ADR 3 (grouping)"]
            rows.append({"cells": cells, "accent": "amber"} if opt else cells)
    rows.append(["Chat", "Chat", "The current position, its facts and any finished panels (ADR 3). The facts of the "
                 "Reference cards on show (ADR 14)", requests_of["chat"], "No", "`chat.md`",
                 "ADR 3; ADR 14 (the cards' facts)"])
    y += c.table(X0, y, cols, rows, size=S, anchor="agents") + 16
    y += c.para(X0, y, WW,
                f"**Checked at build time.** `GROUPS` in `{SCHEMA}` and `GROUPS` in `{FRONT}` each give these "
                f"{len(GROUPS)} groups and {n_all} agents in this order; `CORE` is the first three in both. "
                f"`{PROMPTS}/` holds one `.md` file per agent, and `bot.md`, `chat.md` and `common.md` beside them. "
                f"`BUILDERS` in `{SERVICE}` has the nine, and `REFERENCE` the three optional ones. ADR 2's table "
                "and PLAN.md's Architecture table name the same groups and agents. The **Model requests** column "
                "is PLAN.md's, word for word; its table's last row, Bot opponent, is not drawn here but on B7 (ADR 19). "
                "ADR 2's table has no row for the three optional agents: its Decision "
                "names them and leaves their facts to the sources ADR 14 names, drawn below.", 14, "muted") + 44

    # =================================================================== the optional cards
    y = band(c, X0, y, "The optional Reference cards: when one is in the request, and when none is made (ADR 14)",
             "amber", status="optional")
    y += row_cards(c, X0, y, WW, 28, [
        ("Off until chosen", [
            "A fourth category, **Reference**, with three cards. All three are off until chosen under **Panels**, "
            "including for people who already have a saved layout (ADR 14, Decision).",
            "With the cards off, nothing changes: no extra requests, cost or lookups (ADR 14, Consequences).",
        ], "amber", {"dash": "6 4"}),
        ("One shared request", [
            "Three new agents, each with a facts builder, prompt and policy, share one model request. That makes "
            "4 requests per position instead of 3, and only while a Reference card is shown (ADR 14, AI analysis).",
            "With them on, an analysis costs about a third more, or roughly $0.003 instead of $0.002 with "
            "Mammouth (ADR 14, Consequences).",
        ], "teal", {}),
        ("Left out, or no request at all", [
            "A card with nothing to say is left out of the request. If none of the three applies, no request is "
            "made (ADR 14, AI analysis).",
            "**Opening:** once the last named position is more than 20 half-moves back, the card still shows it "
            "but no longer asks the model about it (ADR 14, Opening).",
            "**Endgame:** before the endgame, only that it isn't one yet (ADR 14, Endgame, its table).",
        ], "grey", {"dash": "7 5"}),
        ("Not in the checklist", [
            "The new cards can't be required in the checklist. They are knowledge to look up, not something to "
            "work out at the board, and the ACE checklist stays at nine (ADR 14, Checklist).",
            "As in ADR 2, the knowledge has to come from data, with the model only explaining it (ADR 14, "
            "Context).",
        ], "grey", {}),
        ("In the code (this diagram's own reading, checked at build time)", [
            f"`GROUPS[\"{OPTIONAL_GROUP}\"]` holds the three, and `CORE` leaves `{OPTIONAL_GROUP}` out, in "
            "`schema.py` and in `facts.ts`, where `OPTIONAL` is that group's panels.",
            "A fact can be marked `aside`, and `idle(facts)` in `facts/models.py` is true when every fact of a "
            "panel is.",
            f"`aside=True` is written {ASIDE[0][1]} times, all in `facts/{ASIDE[0][0]}`: of the twelve builders, "
            "only the three optional ones mark a fact so.",
        ], "teal", {"status": "tested", "status_extra": "test_reference.py"}),
    ]) + 26
    c.text(X0, y + 16, "ADR 14's table of the three cards, whole", 16, "ink", bold=True)
    y += 30
    y += c.table(X0, y, [("Card", 220, {"bold": True}), ("Question it answers", 1200), ("Source", WW - 1420)],
                 [[cell(r[0]), cell(r[1]), cell(r[2])] for r in rows14], size=S, accent="amber",
                 anchor="reference-cards") + 44

    # =================================================================== failure
    y = band(c, X0, y, "When a group call fails (ADR 3)")
    y += row_cards(c, X0, y, WW, 28, [
        ("The group's panels show the error", [
            "If a group call fails, its three panels show the error and keep their facts (ADR 3, Consequences).",
            "Refresh works per group (ADR 3, Decision).",
        ], "red", {"status": "tested", "status_extra": "test_one_failed_group_leaves_the_others"}),
        ("One bad section", [
            "The backend validates each section separately, so one bad section does not discard the other two "
            "(ADR 3, Decision).",
        ], "red", {"status": "tested", "status_extra": "test_one_bad_section_leaves_the_others_…"}),
        ("A model that refuses", [
            "A model that refuses a schema or tools gets one more request without them (ADR 3, Consequences).",
        ], "teal", {}),
        ("Why three calls, not one or nine", [
            "**One call for everything:** fewest requests, but a single failure empties all nine panels.",
            "**Nine separate calls:** full isolation, at three times the requests (ADR 3, Alternatives).",
        ], "grey", {}),
    ]) + 30
    return c

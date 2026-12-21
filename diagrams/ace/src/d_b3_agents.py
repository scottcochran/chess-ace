"""B3 — The agents: groups, facts and optional cards.

Which agents exist, how they are grouped into model requests, what computed facts each one receives, which are
optional, when one is skipped (ADR 2, ADR 3, ADR 14), and the selected piece's agent, asked only on request
(ADR 22).

Read at build time, each compared both ways with the literals below, so the backend, the frontend, the records and
this diagram must agree:

- `backend/ace/agents/schema.py`: `GROUPS` and `CORE` (by `ast`)
- `frontend/src/ace-panels/facts.ts`: `GROUPS`, `CORE` and `OPTIONAL` (by strict regex)
- `backend/ace/facts/service.py`: the keys of `BUILDERS` and `REFERENCE`, and `PIECE` (by `ast`)
- `backend/ace/facts/models.py`: `Kind`, the kinds of a selected piece's facts (by `ast`)
- `backend/ace/agents/prompts/`: one `.md` file per agent, and the two others
- `backend/ace/facts/*.py`: which builders mark a fact `aside=True`
- ADR 2's table, ADR 14's table of cards, ADR 22's table of facts, PLAN.md's Architecture table and the boxes of
  phases 2, 3, 5, 10 and 18 (phase 18's two tries are expected ticked, word for word)
- `backend/tests/test_analysis.py`, `test_reference.py` and `test_piece.py`: the tests the word *tested* rests on

Amended 2026.12.21: PLAN.md ticks phase 18's two tries, made by the operator on the hosted copy running 0.4.1, so
the piece agent is drawn as tried in a browser and with a real key. This build ran no browser and no model.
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
    ("pce", ("piece",)),
)
CORE = ("mpt", "cca", "tps")          # schema.py's CORE; facts.ts filters out the two below
OPTIONAL_GROUP = "ref"
PIECE_GROUP = "pce"                   # ADR 22: one agent, asked only by its card's own button
# backend/ace/facts/models.py's Kind, and the first column of ADR 22's table of facts, in order
PIECE_KINDS = ("material", "tactical", "positional", "engine")
# the name facts.ts gives each group, which is the checklist's step in the ACE notes (and ADR 14's "Reference")
FRONT_NAMES = (("mpt", "Assess"), ("cca", "Calculate"), ("tps", "Evaluate"), ("ref", "Reference"),
               ("pce", "Piece"))
# backend/ace/agents/prompts/*.md that are not an agent's section
OTHER_PROMPTS = ("bot", "chat", "common")     # bot: the opponent of ADR 19, drawn on B7
# the only facts module whose builders mark a fact aside=True, and how many times
ASIDE = (("reference.py", 5),)
# PLAN.md: phase -> (title, boxes ticked, boxes not ticked). No phase here has an unticked box: phase 18's two
# tries were ticked on 2026.12.21
PHASES = ((2, "Facts", 4, 0), (3, "Agents", 4, 0), (5, "Chat", 3, 0), (10, "Reference cards", 6, 0),
          (18, "The selected piece", 8, 0))
# phase 18's two tries, word for word: what each asks, and what the plan says was done
PIECE_TRIES = ("Try it in a browser: select pieces of both colours, hide the panel, and use the checklist",
               "Try the Piece panel's analysis and a chat question about a piece with a real key")
PIECE_TRIED_WORDS = "tried by the operator on 2026.12.21 on the hosted copy running 0.4.1"
PIECE_PASS_WORDS = "who reported that all pass"       # said of the second try only
PIECE_TRIED = (f"- [x] {PIECE_TRIES[0]}: {PIECE_TRIED_WORDS}",
               f"- [x] {PIECE_TRIES[1]}: {PIECE_TRIED_WORDS}, {PIECE_PASS_WORDS}")
PIECE_STATUS_WORDS = "built, tested, and tried in a browser and with a real model on that hosted copy"
PLAN_STATUS_PIECE = f"Phase 18 describes the piece you click in a panel of its own; it is {PIECE_STATUS_WORDS}."
PLAN_GROUPS = ("MPT", "CCA", "TPS", "Reference (optional)", "Piece (on request)", "Chat", "Bot opponent")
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
    ("backend/tests/test_piece.py", ("test_roles", "test_an_empty_square_has_no_panel", "test_ids_and_kinds",
                                     "test_other_panels_have_no_kind", "test_engine_facts_only_with_an_engine",
                                     "test_every_piece_can_be_described", "test_the_piece_agent_runs_only_when_asked",
                                     "test_chat_is_given_the_selected_piece")),
)
ADR_STATUS = {"Accepted": "accepted", "Proposed": "proposed", "Superseded": "superseded"}

SCHEMA = "backend/ace/agents/schema.py"
FRONT = "frontend/src/ace-panels/facts.ts"
SERVICE = "backend/ace/facts/service.py"
PROMPTS = "backend/ace/agents/prompts"
FACTS = "backend/ace/facts"
MODELS = "backend/ace/facts/models.py"
ADR2, ADR3, ADR14 = ("docs/adr/0002-engine-grounded-facts.md", "docs/adr/0003-langgraph-agent-topology.md",
                     "docs/adr/0014-optional-reference-cards.md")
ADR22 = "docs/adr/0022-describe-the-selected-piece.md"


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
_TS_CORE = 'export const CORE = GROUPS.filter((group) => group.id !== "%s" && group.id !== "%s");'
_TS_OPTIONAL = 'export const OPTIONAL: readonly string[] = GROUPS.find((group) => group.id === "%s")!.panels;'


def frontend_groups():
    """(groups, names) out of facts.ts, and that CORE is GROUPS without the optional group and the piece's, and
    OPTIONAL the optional group's panels."""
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
    for line in (_TS_CORE % (OPTIONAL_GROUP, PIECE_GROUP), _TS_OPTIONAL % OPTIONAL_GROUP):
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
    """(number, title, ticked, not ticked) of the phases this diagram cites."""
    lines = records.read("PLAN.md").split("\n")
    out = []
    for n, *_ in PHASES:
        heads = [i for i, ln in enumerate(lines) if re.fullmatch(rf"### {n}\. .+", ln)]
        if len(heads) != 1:
            raise records.RecordError(f"PLAN.md: expected one heading '### {n}. …', found {len(heads)}")
        i = heads[0]
        ticked = unticked = 0
        for ln in lines[i + 1:]:
            if ln.startswith("#"):
                break
            unticked += ln.startswith("- [ ]")
            ticked += ln.startswith("- [x]")
        out.append((n, lines[i].split(". ", 1)[1], ticked, unticked))
    return tuple(out)


def piece_kinds():
    """The members of `Kind` in facts/models.py, in order."""
    node = _module_value(MODELS, "Kind")
    if not (isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name) and node.value.id == "Literal"
            and isinstance(node.slice, ast.Tuple)
            and all(isinstance(e, ast.Constant) and isinstance(e.value, str) for e in node.slice.elts)):
        raise records.RecordError(f"{MODELS}: Kind is not a Literal of strings")
    return tuple(e.value for e in node.slice.elts)


def quoted(rel, s):
    """Words this diagram takes from a record, which the record must still contain."""
    if s not in records.read(rel):
        raise records.RecordError(f"{rel}: no longer says {s!r}")
    return s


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
    records.expect("the groups that are neither optional nor the piece's",
                   tuple(g for g, _ in GROUPS if g not in (OPTIONAL_GROUP, PIECE_GROUP)), CORE)
    core_agents = tuple(a for g in CORE for a in groups[g])
    agents = tuple(a for _, ags in GROUPS for a in ags)
    records.expect(f"{SERVICE}: the keys of BUILDERS", dict_keys(SERVICE, "BUILDERS"), core_agents)
    records.expect(f"{SERVICE}: the keys of REFERENCE", dict_keys(SERVICE, "REFERENCE"), groups[OPTIONAL_GROUP])
    try:
        piece_name = ast.literal_eval(_module_value(SERVICE, "PIECE"))
    except ValueError as e:
        raise records.RecordError(f"{SERVICE}: PIECE is not a literal") from e
    records.expect(f"{SERVICE}: PIECE", (piece_name,), groups[PIECE_GROUP])
    records.expect(f"{MODELS}: Kind", piece_kinds(), PIECE_KINDS)
    records.expect(f"{PROMPTS}: the prompt files", prompt_files(), tuple(sorted(agents + OTHER_PROMPTS)))
    records.expect(f"{FACTS}: the modules that mark a fact aside=True", aside_sites(), ASIDE)
    records.expect("PLAN.md: phases 2, 3, 5, 10 and 18, their boxes ticked and not ticked", plan_phases(), PHASES)
    for box in PIECE_TRIED:
        if records.read("PLAN.md").split("\n").count(box) != 1:
            raise records.RecordError(f"PLAN.md, phase 18: expected the ticked box {box!r} once")
    quoted("PLAN.md", PLAN_STATUS_PIECE)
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

    head22, rows22 = records.md_table(ADR22, "### Facts")
    records.expect(f"{ADR22}: the table's columns", head22, ["Kind", "Facts, each only when true"])
    records.expect(f"{ADR22}: the table's kinds", tuple(r[0].lower() for r in rows22), PIECE_KINDS)

    headp, rowsp = records.md_table("PLAN.md", "## Architecture")
    records.expect("PLAN.md: the Architecture table's columns", headp, ["Group", "Panels", "Model requests"])
    records.expect("PLAN.md: the Architecture table's groups", tuple(r[0] for r in rowsp), PLAN_GROUPS)
    records.expect("PLAN.md: the Architecture table's panels",
                   tuple(tuple(p.lower() for p in r[1].split(", ")) for r in rowsp[:len(GROUPS)]),
                   tuple(a for _, a in GROUPS))
    requests_of = dict(zip([g for g, _ in GROUPS] + ["chat"], (cell(r[2]) for r in rowsp)))

    adrs = {a["n"]: a for a in records.adrs()}
    for n in (2, 3, 14, 22):
        if adrs[n]["status"] not in ADR_STATUS:
            raise records.RecordError(f"{adrs[n]['file']}: a status this diagram has no pill for")

    name_of = dict(FRONT_NAMES)
    n_core, n_all = len(core_agents), len(agents)
    records.expect("the agents of the three core groups", n_core, 9)       # "nine agents", "three grouped calls"
    records.expect("the agents of all five groups", n_all, 13)         # "thirteen agents", ADR 22's "thirteenth"
    q = quoted
    q(ADR22, "A thirteenth agent, `piece`, has its own prompt and policy, in a fifth group, `pce`. Its policy makes "
             "the same checks as the nine.")
    q(ADR22, "It is asked only by the card's own button, **Analyze this piece**, at one model request per piece. "
             "**Analyze position** and **Analyze every position** leave it out, so a click never costs a request.")
    q(ADR22, "Python works out what the piece is doing, with fact IDs such as `piece.3`. Each fact has a kind, shown "
             "as a label:")
    q(ADR22, "Chat is given the selected piece's facts")
    q(ADR22, "The chat policy's topics gain `piece`.")
    q(ADR22, "With no piece selected, nothing changes: no extra facts, requests or cost.")
    q(ADR22, "The facts appear at once and cost nothing. Selecting a piece leaves the other cards as they are.")
    q(ADR22, "Commentary is saved by position and piece, like the other cards' commentary.")
    q(ADR22, "Each selection makes two small facts requests, one by rule and one with the engine's lines, as a "
             "position does.")
    q(ADR22, "The same sentence can appear on the Piece card and on another card. That is intended: the Piece card "
             "collects, it does not replace.")
    q(ADR22, "The Piece card can't be required in the")
    q(ADR22, "While a required entry is still covered, the Piece card is covered too, because its facts would give "
             "answers away.")
    q(ADR22, "A role is what the rules and Stockfish show. The card does not say how much the piece is worth in this "
             "position, only its usual value.")
    q(ADR22, "The tactical facts about pins, forks, overloaded pieces, discoveries and threats are the same sentences "
             "the other cards show, kept when they involve this piece.")
    q(ADR22, "- **Facts only, no agent:** nothing to pay for, but no explanation of which role matters most.")
    q(ADR22, "- **Commentary on every click:** immediate, but each click would cost a request.")
    q(ADR22, "It can be hidden under **Panels**, and hiding it turns selection off.")

    c = Canvas(ID, "The agents: groups, facts and optional cards",
               "Thirteen agents write the panels' AI text, and a fourteenth, chat, answers questions. A fifteenth, the "
               "bot opponent of ADR 19, chooses a move and is drawn on B7, not here. Code computes "
               "every fact an agent is given, and the model only explains them (ADR 2). The nine agents of the ACE "
               "checklist are combined into three model requests, one per group (ADR 3). Three more, **Opening, "
               "Tabiya and Endgame, are optional**: they share a fourth request, made only while one of their cards "
               "is shown and has something to explain (ADR 14). The thirteenth, **Piece**, describes the piece the "
               "player clicks, in a fifth group of its own; only its card's own button asks it, at one request per "
               "piece (ADR 22). **The grouping drawn here is checked at build time** "
               "against the backend's and the frontend's own lists.",
               W, "ADR 2 (Decision and its table, Consequences); ADR 3 (Decision with both graphs, Consequences, "
               "Alternatives); ADR 14 (Decision and its table of cards, Opening, Endgame, AI analysis policies and "
               "chat, Checklist, Consequences); ADR 22 (Decision, Facts and its table, AI analysis policy and chat, "
               "Checklist, Consequences, Alternatives); docs/Assess Calculate Evaluate(ACE).md (The Checklist); PLAN.md "
               "(Status; Architecture table; phases 2, 3, 5, 10, 18). Checked against backend/ace/agents/schema.py, "
               "backend/ace/agents/prompts/, backend/ace/facts/service.py, backend/ace/facts/models.py, "
               "backend/ace/facts/*.py, frontend/src/ace-panels/facts.ts, backend/tests/test_analysis.py, "
               "test_reference.py and test_piece.py")
    X0, X1 = c.x0, c.x1
    WW = X1 - X0
    if README_TRIED not in records.read("README.md"):
        raise records.RecordError(f"README.md: no longer says {README_TRIED!r}")
    y = c.y

    # ---- status strip
    y = status_strip(c, X0, X1, y, [
        *[(f"ADR {n}", ADR_STATUS[adrs[n]["status"]], "") for n in (2, 3, 14, 22)],
        ("Nine facts builders", "built", "PLAN.md, phase 2"),
        ("Three grouped calls", "built", "PLAN.md, phase 3"),
        ("The same, with a fake model", "tested", "test_analysis.py"),
        ("Mammouth, with a real key", "tried", "PLAN.md, phase 3"),
        ("Chat", "built", "PLAN.md, phase 5"),
        ("Reference cards", "built", "PLAN.md, phase 10"),
        ("Their shared request, with a fake model", "tested", "test_reference.py"),
        ("The three cards, with a real key", "tried", "PLAN.md, phase 10"),
        ("Reference cards", "optional", "ADR 14"),
        ("The piece agent", "built", "PLAN.md, phase 18"),
        ("The same, with a fake model", "tested", "test_piece.py"),
        ("The piece agent, in a browser and with a real key", "tried", "PLAN.md, phase 18 · 2026.12.21"),
    ])
    y += c.para(X0, y, WW,
                "**Accepted means decided.** What is built is what PLAN.md ticks in phases 2, 3, 5 and 10, and the "
                "first five boxes of phase 18. **Tested** "
                "means the automated tests, which use a fake model. **Tried** is PLAN.md, phase 3: \"Test Mammouth "
                "with a real key\", and phase 10: \"Try all three cards with a real key\", four analyses through "
                "Mammouth. **" + README_TRIED[:-1].replace("tested", "tried").replace(" so far", "")
                + "** (README.md). **Tried** too is the piece agent: phase 18 ticks its two tries, one in a "
                "browser and one of its analysis and a chat question with a real key, each "
                f"\"{PIECE_TRIED_WORDS}\", and PLAN.md's Status says it is \"{PIECE_STATUS_WORDS}\". Neither box "
                "names a provider or a model. This diagram ran neither a browser nor a model.", 14.5, "muted") + 34

    # =================================================================== the picture
    y = band(c, X0, y, "From facts to panels: four grouped requests, the piece's own request, and chat apart "
                       "(ADR 2, ADR 3, ADR 14, ADR 22)")
    y += c.legend(X0, y, [
        ("box", "blue", "computed facts: python-chess and Stockfish"),
        ("box", "green", "an agent: AI text about its own facts"),
        ("box", "amber", "an optional agent", "6 4"),
        ("box", "teal", "one model request, built by the backend"),
        ("box", "teal", "a request only its card's own button asks for", "3 5"),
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

    PIECE_NOTE = ("Asked only by the card's own button, **Analyze this piece**, at one model request per piece. "
                  "**Analyze position** and **Analyze every position** leave it out, so a click never costs a "
                  "request. Its policy makes the same checks as the nine. The facts appear at once and cost nothing; "
                  "with no piece selected, nothing changes: no extra facts, requests or cost (ADR 22).\n"
                  "Built and tested with a fake model (`test_piece.py`). **Tried in a browser and with a real key "
                  "on 2026.12.21**, on the hosted copy running 0.4.1 (PLAN.md, phase 18).")
    PIECE_FACTS = ("What the piece is doing, in facts of four kinds, each only when true: "
                   + ", ".join(cell(r[0]) for r in rows22) + " (ADR 22, Facts; its table is drawn below)")

    def agent_spec(g, a):
        opt = g == OPTIONAL_GROUP
        if g == PIECE_GROUP:
            return (a.capitalize(), [PIECE_FACTS], "green",
                    {"sub": f"`{a}` · prompt `{a}.md`", "status": "tested", "status_extra": "test_piece.py"})
        body = [facts_of[a] if not opt else f"From: {source_of[a]}"]
        return (a.capitalize(), body, "amber" if opt else "green",
                {"sub": f"`{a}` · prompt `{a}.md`", "dash": "6 4" if opt else None})

    mids, ry = {}, top
    for g, ags in GROUPS:
        opt = g == OPTIONAL_GROUP
        pce = g == PIECE_GROUP
        specs = [agent_spec(g, a) for a in ags]
        ch = max(c.card(0, 0, aw, t, b, draw=False, size=S, sub=k["sub"], status=k.get("status"))
                 for t, b, _, k in specs)
        nh = c.para(0, 0, RW - 2 * IN, NOTE, 13.5, draw=False) + 14 if opt else 0
        if pce:      # one agent: its note stands beside its card, where the other two cards of a group would be
            ch = max(ch, c.para(0, 0, RW - 2 * IN - aw - AG, PIECE_NOTE, 13.5, draw=False))
        rh = 34 + ch + nh + 22
        label = (f"{g.upper()} · {name_of[g]} · optional · one more model request, only while a card is shown"
                 if opt else f"{g.upper()} · {name_of[g]} · on request · one model request for each piece, only when "
                 "its own button is pressed" if pce else f"{g.upper()} · {name_of[g]} · one model request")
        c.region(xr, ry, RW, rh, label, "amber" if opt else "teal", dash="10 6" if opt else "3 5" if pce else None,
                 tint=True)
        for i, (t, b, acc, k) in enumerate(specs):
            c.card(xr + IN + i * (aw + AG), ry + 34, aw, t, b, accent=acc, h=ch, size=S, **k)
        if opt:
            c.para(xr + IN, ry + 34 + ch + 14, RW - 2 * IN, NOTE, 13.5, "muted")
        if pce:
            c.para(xr + IN + aw + AG, ry + 34, RW - 2 * IN - aw - AG, PIECE_NOTE, 13.5, "muted")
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
        "For a selected piece, Python works out what the piece is doing, with fact IDs such as `piece.3`. Each fact "
        "has a kind (ADR 22).",
        "The score trend needs the game's earlier moves. A position loaded from a FEN has no trend (ADR 2).",
    ], "blue", h=H, size=S, status="built", status_extra="PLAN.md, phases 2, 10 and 18")
    c.card(xpre, top, PW, "Pre-checks", [
        "One per agent: \"9 pre-checks\" in ADR 3's graph.",
        "Agents that pass their pre-check are combined into one call per group (ADR 3).",
        "The policies are ADR 5's.",
        "The `piece` agent has its own policy, which makes the same checks as the nine (ADR 22).",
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
        "The Piece card's commentary is one request per piece, from its own button only, and is saved by position "
        "and piece (ADR 22).",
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
                   "Chat sees the facts of the cards on show (ADR 14).",
                   "Chat is given the selected piece's facts (ADR 22)."], "blue", {}),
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
                "opening only if the facts do (ADR 14). Chat is given the selected piece's facts, so \"what is "
                "this piece doing?\" can be answered, and the chat policy's topics gain `piece` (ADR 22).",
                14, "muted") + 44

    # =================================================================== every agent
    y = band(c, X0, y, "Every agent: its group, its facts, and whether it is optional")
    cols = [("Group", 190, {"bold": True}), ("Agent", 150, {"bold": True}),
            ("Facts (ADR 2's table, whole); for the optional cards, the Source column of ADR 14's table; for Piece, "
             "the kinds of ADR 22's table", 760),
            ("Model requests (PLAN.md, Architecture table)", 420), ("Optional?", 430),
            ("Prompt file", 240), ("Record", WW - 2190)]
    rows = []
    for g, ags in GROUPS:
        opt = g == OPTIONAL_GROUP
        pce = g == PIECE_GROUP
        for a in ags:
            cells = [f"{g.upper()} · {name_of[g]}", a.capitalize(),
                     PIECE_FACTS if pce else facts_of[a] if not opt else source_of[a], requests_of[g],
                     "[[amber|Optional]]: off until chosen under **Panels**" if opt
                     else "No, and not one of the nine: on request, by its own button. It can be hidden under "
                          "**Panels**, and hiding it turns selection off" if pce
                     else "No: one of the nine of the ACE checklist",
                     f"`{a}.md`",
                     "ADR 14" if opt else "ADR 22" if pce else "ADR 2 (facts), ADR 3 (grouping)"]
            rows.append({"cells": cells, "accent": "amber"} if opt else cells)
    rows.append(["Chat", "Chat", "The current position, its facts and any finished panels (ADR 3). The facts of the "
                 "Reference cards on show (ADR 14). The selected piece's facts (ADR 22)", requests_of["chat"], "No",
                 "`chat.md`", "ADR 3; ADR 14 (the cards' facts); ADR 22 (the piece's facts)"])
    y += c.table(X0, y, cols, rows, size=S, anchor="agents") + 16
    y += c.para(X0, y, WW,
                f"**Checked at build time.** `GROUPS` in `{SCHEMA}` and `GROUPS` in `{FRONT}` each give these "
                f"{len(GROUPS)} groups and {n_all} agents in this order; `CORE` is the first three in both. "
                f"`{PROMPTS}/` holds one `.md` file per agent, and `bot.md`, `chat.md` and `common.md` beside them. "
                f"`BUILDERS` in `{SERVICE}` has the nine, `REFERENCE` the three optional ones, and `PIECE` names "
                f"the thirteenth; `Kind` in `{MODELS}` has the four kinds of ADR 22's table. ADR 2's table "
                "names the nine in the same groups and order, and PLAN.md's Architecture table all five groups. "
                "The **Model requests** column "
                "is PLAN.md's, word for word; its table's last row, Bot opponent, is not drawn here but on B7 (ADR 19). "
                "ADR 2's table has no row for the three optional agents: its Decision "
                "names them and leaves their facts to the sources ADR 14 names, drawn below. ADR 2 and ADR 3 do not "
                "name the `piece` agent: its facts and its request are ADR 22's, drawn below.", 14, "muted") + 44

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
            f"`aside=True` is written {ASIDE[0][1]} times, all in `facts/{ASIDE[0][0]}`: of the thirteen builders, "
            "only the three optional ones mark a fact so.",
        ], "teal", {"status": "tested", "status_extra": "test_reference.py"}),
    ]) + 26
    c.text(X0, y + 16, "ADR 14's table of the three cards, whole", 16, "ink", bold=True)
    y += 30
    y += c.table(X0, y, [("Card", 220, {"bold": True}), ("Question it answers", 1200), ("Source", WW - 1420)],
                 [[cell(r[0]), cell(r[1]), cell(r[2])] for r in rows14], size=S, accent="amber",
                 anchor="reference-cards") + 44

    # =================================================================== the selected piece
    y = band(c, X0, y, "The Piece card: a thirteenth agent in a group of its own, asked only on request (ADR 22)",
             "teal", status="tried", extra="in a browser and with a real key, 2026.12.21 · tested with a fake model")
    y += row_cards(c, X0, y, WW, 28, [
        ("Facts at once, from code", [
            "Python works out what the piece is doing, with fact IDs such as `piece.3`. Each fact has a kind, shown "
            "as a label (ADR 22, Facts).",
            "The facts appear at once and cost nothing. Selecting a piece leaves the other cards as they are (ADR "
            "22, Facts).",
            "The tactical facts about pins, forks, overloaded pieces, discoveries and threats are the same sentences "
            "the other cards show, kept when they involve this piece (ADR 22, Facts).",
            "A role is what the rules and Stockfish show. The card does not say how much the piece is worth in this "
            "position, only its usual value (ADR 22, Facts).",
        ], "blue", {"status": "tested", "status_extra": "test_roles, test_ids_and_kinds"}),
        ("One agent, one request per piece", [
            "A thirteenth agent, `piece`, has its own prompt and policy, in a fifth group, `pce`. Its policy makes "
            "the same checks as the nine (ADR 22, AI analysis).",
            "It is asked only by the card's own button, **Analyze this piece**, at one model request per piece. "
            "**Analyze position** and **Analyze every position** leave it out, so a click never costs a request "
            "(ADR 22, AI analysis).",
            "Commentary is saved by position and piece, like the other cards' commentary (ADR 22, AI analysis).",
        ], "green", {"status": "tested", "status_extra": "test_the_piece_agent_runs_only_when_asked"}),
        ("Chat is given the piece", [
            "Chat is given the selected piece's facts, so \"what is this piece doing?\" can be answered. The chat "
            "policy's topics gain `piece` (ADR 22, AI analysis).",
        ], "green", {"status": "tested", "status_extra": "test_chat_is_given_the_selected_piece"}),
        ("No piece, no cost; and not in the checklist", [
            "With no piece selected, nothing changes: no extra facts, requests or cost. Each selection makes two "
            "small facts requests, one by rule and one with the engine's lines, as a position does (ADR 22, "
            "Consequences).",
            "The same sentence can appear on the Piece card and on another card. That is intended: the Piece card "
            "collects, it does not replace (ADR 22, Consequences).",
            "The Piece card can't be required in the checklist. While a required entry is still covered, the Piece "
            "card is covered too, because its facts would give answers away (ADR 22, Checklist).",
            "**Facts only, no agent:** nothing to pay for, but no explanation of which role matters most. "
            "**Commentary on every click:** immediate, but each click would cost a request (ADR 22, Alternatives).",
        ], "grey", {}),
        ("In the code, and what was tried", [
            f"`GROUPS[\"{PIECE_GROUP}\"]` holds the one agent, and `CORE` leaves `{PIECE_GROUP}` out, in "
            "`schema.py` and in `facts.ts`. `PIECE` in `facts/service.py` names its panel, and `Kind` in "
            "`facts/models.py` its four kinds (this diagram's own reading, checked at build time).",
            f"PLAN.md, phase 18, ticks all eight of its boxes. Two are tries: \"{PIECE_TRIES[0]}\" and "
            f"\"{PIECE_TRIES[1]}\". Of each it says \"{PIECE_TRIED_WORDS}\", and of the second, "
            f"\"{PIECE_PASS_WORDS}\".",
            "This diagram's build ran no browser and no model: the word *tried* rests on those two boxes.",
        ], "green", {"status": "tried", "status_extra": "in a browser and with a real key, 2026.12.21"}),
    ]) + 26
    c.text(X0, y + 16, "ADR 22's table of the piece's facts, whole", 16, "ink", bold=True)
    y += 30
    y += c.table(X0, y, [(head22[0], 220, {"bold": True}), (head22[1], WW - 220)],
                 [[cell(r[0]), cell(r[1])] for r in rows22], size=S, accent="blue", anchor="piece-facts") + 44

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

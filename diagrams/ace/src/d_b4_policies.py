"""B4 — The policies: two check points, one bundle. ADR 5 drawn whole, with ADR 14's opening-name rule and ADR 10's
check on drawings. The bot opponent's policy (ADR 19) is one of the packages counted here and is drawn on B7; the
log in which every policy invocation appears (ADR 17) is drawn on B6. Both were bands of this diagram until 2026.12.17.

Amended 2026.12.18 for ADR 21: the mode in every check before a call, `modes` in the config, and the new cases.
Amended 2026.12.21 for ADR 22: a fifteenth package, `piece`, and 32 entrypoints; built and tested, not tried.
Amended 2026.12.21 again: PLAN.md ticks phase 18's try of the Piece panel's analysis with a real key, made by the
operator on the hosted copy running 0.4.1, so it is drawn as tried. This build ran no browser and no model.
Amended 2026.12.23 for ADR 24, built: ADR 5 has a second amendment, chat's `post` decision needs three more rules, the
limits have `working`, and chat has 53 cases where it had 38. Tested with a fake model; not tried with a real one.

Reads at build time, strictly (a mismatch raises and the build fails):
  docs/adr/0005-opa-policy-per-agent.md   every section: its paragraphs, bullets, the Checks table, the folder listing,
                                          the build command, and the entrypoint counts it states
  docs/adr/0014-optional-reference-cards.md  the bullets of "AI analysis, policies and chat"
  docs/adr/0010-marks-shared-with-chat.md    the entrypoint counts it states
  docs/adr/0022-describe-the-selected-piece.md  the bullets of "AI analysis, policy and chat", the entrypoint counts
  PLAN.md                                 phases 4, 5, 7 (the policy items), Testing (the policies line), Architecture,
                                          phase 18 (the `piece` agent's item and the try with a real key, ticked)
  policies/agents/*.rego                  the file names, each file's package and its decisions (pre, post, marks)
  policies/lib/common.rego                its rules, in the file's order
  policies/config/data.json               providers, tools, limits
  policies/cases/*.json, policies/tests/agents_test.rego   the counts of cases and tests
  backend/ace/policy/bundle.py            the three lines that make the entrypoint list
  policies/lib/chess.rego                 that it is there (B7 reads its rules)

The point of the diagram: the entrypoint list the bundle is built with is derived twice (from the Rego files' own
decisions, and by bundle.py's rule over the file names), the two are compared, and their count is compared with
ENTRYPOINTS and with the number ADR 5 states."""
import json
import re

import records
from lib import Canvas, STATUS, linked, poster_link, text_width

ID, SLUG = "B4", "policies"
RECORDS = ("ADR-5",)

W = 2800
S = 14

ADR5 = "docs/adr/0005-opa-policy-per-agent.md"
ADR10 = "docs/adr/0010-marks-shared-with-chat.md"
ADR14 = "docs/adr/0014-optional-reference-cards.md"
ADR22 = "docs/adr/0022-describe-the-selected-piece.md"
BUNDLE_PY = "backend/ace/policy/bundle.py"
COMMON = "policies/lib/common.rego"
CHESS = "policies/lib/chess.rego"

# ---------------------------------------------------------------------------------------------- what is expected
# (number, title, status, what follows the status) of the four records drawn, as docs/adr says on 2026.12.21
EXPECTED_ADRS = (
    (5, "Give every agent its own OPA policy, bundled and evaluated as Wasm", "Accepted", "2026-12-17"),
    (10, "Let the player and the tutor both draw on the board", "Accepted", "2026-12-17"),
    (14, "Add three optional cards for openings, tabiyas and endgames", "Accepted", "2026-12-17"),
    (22, "Describe the selected piece", "Accepted", "2026-12-21"),
)

# policies/agents/*.rego, sorted: (file stem, the decisions its package defines)
PACKAGES = (
    ("attacks", ("pre", "post")),
    ("bot", ("pre", "choose", "post")),      # the bot opponent of ADR 19: its second decision names moves
    ("captures", ("pre", "post")),
    ("chat", ("pre", "post", "marks")),
    ("checks", ("pre", "post")),
    ("endgame", ("pre", "post")),
    ("material", ("pre", "post")),
    ("opening", ("pre", "post")),
    ("piece", ("pre", "post")),              # the selected piece's agent of ADR 22
    ("plans", ("pre", "post")),
    ("position", ("pre", "post")),
    ("strategies", ("pre", "post")),
    ("tabiya", ("pre", "post")),
    ("tactics", ("pre", "post")),
    ("time", ("pre", "post")),
)
ENTRYPOINTS = 32                      # 13 agents x 2, chat's 3 and the bot's 3
# "So the bundle has 32: …"; "lists all 32 entrypoints. There were 21 before ADR 14 added three agents, 27
# before ADR 19 added the bot, and 30 before ADR 22 added the selected piece"
ADR5_COUNTS = (32, 32, 21, 27, 30)
# the decisions of the two packages that have three, as bundle.py lists them
THREE = {"chat": ("pre", "post", "marks"), "bot": ("pre", "choose", "post")}
BOT_CHOOSE = 'choose := {"moves": scored, "best": best}'       # policies/agents/bot.rego: the decision that is no guard
ADR10_COUNTS = (20, 21)               # "The bundle grows from 20 entrypoints to 21"
ADR22_COUNTS = (30, 32)               # "The bundle grows from 30 entrypoints to 32"

# the three lines of bundle.py that make the list of entrypoints
BUNDLE_LINES = (
    '    return {"chat": ("pre", "post", "marks"), "bot": ("pre", "choose", "post")}.get(',
    '        agent, ("pre", "post")',
    '    agents = sorted(path.stem for path in (sources / "agents").glob("*.rego"))',
    '    return [f"ace/agents/{agent}/{check}" for agent in agents for check in checks(agent)]',
)

# ADR 5's Checks table, whole
CHECKS = (
    ("Before the call", "Is this provider and model allowed?"),
    ("Before the call", "Are the agent's facts and tools limited to its own?"),
    ("After the call", "Does every cited line of moves play legally from this position?"),
    ("After the call", "Is every move named in the text legal here, or stated by a fact?"),
    ("After the call", "Does each key point cite one of this agent's fact IDs?"),
    ("After the call", "Is the text within its length limits?"),
    ("After the call, Checks and Captures only", "Does every cited line start with a check, or with a capture?"),
    ("After the call, Opening, Tabiya and Endgame only", "Is every opening named in the text also named in the facts?"),
)
# The diagram's own cross-reference: the rule that answers each row of CHECKS, and the file it is in.
CHECK_RULES = (
    (("model_allowed", COMMON),),
    (("only_own_facts", COMMON), ("only_own_tools", COMMON)),
    (("lines_legal", COMMON),),
    (("moves_known", COMMON),),
    (("points_cited", COMMON),),
    (("within_limits", COMMON),),
    (("starts_with_checks", "policies/agents/checks.rego"), ("starts_with_captures", "policies/agents/captures.rego")),
    (("openings_known", COMMON),),
)

# the rules of policies/lib/common.rego, in the file's order, and what a record says each decides ("" = none does)
COMMON_RULES = (
    ("model_allowed", "ADR 5, Checks: is this provider and model allowed? ADR 5, amended by ADR 21: and is the "
                      "provider one the mode offers?"),
    ("only_own_facts", "ADR 5, Checks: are the agent's facts limited to its own?"),
    ("only_own_tools", "ADR 5, Checks: are the agent's tools limited to its own?"),
    ("pre_reasons", "ADR 5, Checks: each decision returns `allow` and a list of reasons"),
    ("lines_legal", "ADR 5, Checks: does every cited line of moves play legally from this position?"),
    ("moves_known", "ADR 5, Checks: is every move named in the text legal here, or stated by a fact?"),
    ("points_cited", "ADR 5, Checks: does each key point cite one of this agent's fact IDs?"),
    ("within_limits", "ADR 5, Checks: is the text within its length limits?"),
    ("limit_reasons", "ADR 5, Checks: each decision returns `allow` and a list of reasons. One reason for each "
                      "limit passed, with the size found and the limit"),
    ("over", ""),
    ("openings_known", "ADR 5, Checks: is every opening named in the text also named in the facts? ADR 14: the "
                       "three new agents' policies block a reply that names an opening missing from the facts"),
    ("opening_reasons", "ADR 14, the same rule: its reason. ADR 5, Consequences: messages use `concat`"),
    ("sound", ""),
    ("post_reasons", "ADR 5, Checks: each decision returns `allow` and a list of reasons"),
    ("owns", ""),
    ("is_true", ""),
)

# ADR 5's folder listing (### Packaging), whole
TREE = (
    ("lib/common.rego", "shared checks"),
    ("lib/chess.rego", "the rules of chess, for the bot (ADR 19)"),
    ("agents/captures.rego", "package ace.agents.captures"),
    ("agents/...", "twelve more agents, plus chat and the bot"),
    ("config/data.json", "allowed providers and models, the providers each mode offers, length limits, the bot's "
                         "weights and rays"),
    ("cases/agents.json", "allow and deny cases, shared by both test runs"),
    ("cases/chat.json", "the same for chat"),
    ("cases/bot.json", "the same for the bot, and the moves it must choose"),
    ("tests/agents_test.rego", "runs the cases with OPA"),
)
# how many bullets each section of ADR 5 has, and ADR 14's "AI analysis, policies and chat"
BULLETS = {"### Checks": 5, "### Packaging": 5, "### Evaluation": 4, "## Consequences": 12, "## Alternatives": 3}
ADR14_BULLETS = 5
ADR22_BULLETS = 4                     # ADR 22, "AI analysis, policy and chat"

# policies/config/data.json
PROVIDERS = ("anthropic", "custom", "gemini", "groq", "mammouth", "ollama", "openai", "openrouter")
TOOLS = {"chat": ["analyze_line"]}
# data.json, modes: the providers each mode offers, in the file's order (ADR 21)
MODES = (("local", ("mammouth", "groq", "ollama", "openrouter", "gemini", "openai", "anthropic", "custom")),
         ("hosted", ("mammouth", "groq", "openrouter", "gemini", "openai", "anthropic")))
MODE_LINE = "\tinput.provider in data.config.modes[input.mode].providers"     # policies/lib/common.rego, model_allowed
GUARD_PY = "backend/ace/policy/guard.py"
GUARD_MODE = (2, 1)       # guard.py: lines `"mode": self.mode,`, and `def __init__(self, path: … mode: str = "local")`
# the cases of a `pre` check, by the mode their input states ("" = none): every agent's, chat's, the bot's
PRE_MODES = ((("", 2), ("hosted", 3), ("local", 11), ("public", 1)),
             (("", 3), ("hosted", 3), ("local", 11), ("public", 1)),
             (("", 2), ("hosted", 4), ("local", 14), ("public", 1)))
# ADR 5, Evaluation: its last paragraph, a line of the file
A5_AMENDED = ("**Amended by [ADR 21](0021-multi-user-cloud-deployment.md):** every check before a call is told the "
              "mode, `local` or `hosted`. `config/data.json` lists the providers each mode offers, and a provider "
              "outside the mode's list is denied. An input with no mode is denied.")
# ADR 5, Evaluation: the paragraph after that, ADR 24's amendment, a line of the file
A5_AMENDED_24 = ("**Amended by [ADR 24](0024-check-what-chat-says.md):** chat's check after the call also asks whether"
                 ' what the reply claims is so. Python reads claims from the prose and the marks of a hidden line of '
                 'working, and works out whether each is true. The policy allows the reply only if every claim and '
                 'every mark holds, the working has no more than 12 marks, and no sentence about an attack, a defence,'
                 ' a pin or a hanging piece is left unbacked. A chat reply that fails is asked for once more. A denied'
                 ' panel still has no retry.')
# limit -> (value, the record that states the number; "" = ADR 5, 10 and 14 state none)
LIMITS = (
    ("summary_characters", 400, ""),
    ("point_characters", 400, ""),
    ("points", 3, ""),
    ("lines", 2, ""),
    ("line_moves", 12, ""),
    ("squares", 6, ""),
    ("reply_characters", 1500, ""),
    ("lookups", 1, "ADR 5, Checks: `analyze_line`, once per question"),
    ("marks", 6, "ADR 10, How chat draws: a reply can have at most 6 marks"),
    ("working", 12, "ADR 24, The model's working: at most 12 marks"),
    ("bot_reason_characters", 200, "ADR 19, The AI model: a reason of at most 200 characters"),
)
CASES = (39, 15, 53)                  # cases for every agent, for one agent, for chat
BOT_CASES = (("pre", 21), ("choose", 6), ("post", 9))      # policies/cases/bot.json, by the decision each case asks
TESTS = ("test_every_case_passes", "test_every_agent_is_covered", "test_the_bot_chooses_as_expected")

# PLAN.md
PHASE4 = (
    (True, "Policy build script: one Wasm bundle, versioned by a hash of its sources"),
    (True, "Wasm adapter in the backend, with load checks and an execution limit"),
    (True, "Shared library and nine agent policies, each with tests"),
    (True, "Checks before and after each call, with reasons shown in the panel"),
)
PHASE4_DONE = ("**Done when** an illegal cited line is blocked with a reason, and removing the bundle blocks AI text "
               "while facts still show.")
PHASE5_ITEM = (True, "Chat policy and tests")
PHASE7_ITEM = (True, "Chat that sees and draws marks, with a policy check on drawings")
PLAN_TESTING = ("- **Policies:** `opa test policies/`, with allow and deny cases for all fifteen policies. The same "
                "cases also run through the built Wasm bundle.")
PLAN_PATH = ("   |- LangGraph: facts -> pre-checks -> 3 group calls, or 4 with a Reference panel -> post-checks "
             "-> panels")
PHASE10_ITEM = (True, "Try all three cards with a real key: four analyses through Mammouth passed the policies and "
                      "read correctly")
# PLAN.md, phase 18: the `piece` agent is built; trying it with a real key is ticked, with what was done
PHASE18_ITEM = (True, "A `piece` agent in a group of its own, asked only by its own button, with a prompt and a policy")
PHASE18_TRY = (True, "Try the Piece panel's analysis and a chat question about a piece with a real key: tried by "
                     "the operator on 2026.12.21 on the hosted copy running 0.4.1, who reported that all pass")
# PLAN.md, Architecture: the group each panel is in
GROUPS = (
    ("MPT", ("material", "position", "time")),
    ("CCA", ("checks", "captures", "attacks")),
    ("TPS", ("tactics", "plans", "strategies")),
    ("Reference (optional)", ("opening", "tabiya", "endgame")),
    ("Piece (on request)", ("piece",)),
    ("Chat", ("chat",)),
    ("Bot opponent", ("bot",)),              # its Panels cell is "Play menu"
)
WORDS = {9: "nine", 12: "twelve", 13: "thirteen", 14: "fourteen", 15: "fifteen"}

# ---------------------------------------------------------------------------------------------- strict reads
def section(text, rel, heading):
    """The lines under a full heading line, up to the next heading (outside a code fence)."""
    lines = text.split("\n")
    if heading not in lines:
        raise records.RecordError(f"{rel}: no heading {heading!r}")
    out, fenced = [], False
    for ln in lines[lines.index(heading) + 1:]:
        if ln.startswith("```"):
            fenced = not fenced
        elif ln.startswith("#") and not fenced:
            break
        out.append(ln)
    return out


def bullets(text, rel, heading, n):
    found = [records.plain(ln[2:]) for ln in section(text, rel, heading) if ln.startswith("- ")]
    records.expect(f"{rel}, {heading}: its bullets", len(found), n)
    return found


def paragraph(text, rel, heading):
    """The one paragraph a section opens with."""
    lines = [ln for ln in section(text, rel, heading) if ln.strip()]
    if not lines or lines[0].startswith(("-", "|", "`")):
        raise records.RecordError(f"{rel}, {heading}: it does not open with a paragraph")
    return records.plain(lines[0])


def fence(text, rel, heading, lang, nth=0):
    """The lines of the nth code fence of a language under a heading."""
    lines, blocks, cur = section(text, rel, heading), [], None
    for ln in lines:
        if cur is None and ln == f"```{lang}":
            cur = []
        elif cur is not None and ln == "```":
            blocks.append(cur)
            cur = None
        elif cur is not None:
            cur.append(ln)
    if len(blocks) <= nth:
        raise records.RecordError(f"{rel}, {heading}: no {lang} block {nth + 1}")
    return blocks[nth]


def numbers(text, rel, pattern, expected):
    m = re.search(pattern, text)
    if not m:
        raise records.RecordError(f"{rel}: no sentence matching {pattern!r}")
    records.expect(f"{rel}: the entrypoint counts it states", tuple(int(g) for g in m.groups()), expected)


def plan_items(text, heading):
    return tuple((ln[3] == "x", ln[6:]) for ln in section(text, "PLAN.md", heading) if ln.startswith("- ["))


def requirements(body):
    """The lines of a rule's body, with an `every … { … }` block drawn as one requirement."""
    out, block = [], None
    for ln in (x.strip() for x in body.split("\n")):
        if ln.endswith("{"):
            block = [ln[:-1].strip()]
        elif ln == "}" and block is not None:
            out.append(f"{block[0]}: {' and '.join(block[1:])}")
            block = None
        elif block is not None:
            block.append(ln)
        else:
            out.append(ln)
    return out


def read_all():
    r = {}
    # ---- the records' statuses
    adrs = {a["n"]: a for a in records.adrs()}
    r["adrs"] = [adrs[n] for n, *_ in EXPECTED_ADRS]
    records.expect("docs/adr: ADR 5, 10, 14 and 22",
                   tuple((a["n"], a["title"], a["status"], a["status_note"]) for a in r["adrs"]), EXPECTED_ADRS)

    # ---- ADR 5, whole
    t5 = records.read(ADR5)
    records.expect(f"{ADR5}: its sections", [ln for ln in t5.split("\n") if ln.startswith("#")][1:],
                   ["## Context", "## Decision", "### Checks", "### Packaging", "### Evaluation", "## Consequences",
                    "## Alternatives", "## Trial result"])
    r["context"] = paragraph(t5, ADR5, "## Context")
    r["decision"] = paragraph(t5, ADR5, "## Decision")
    r["checks_lead"] = paragraph(t5, ADR5, "### Checks")
    r["trial"] = paragraph(t5, ADR5, "## Trial result")
    head, rows = records.md_table(ADR5, "### Checks")
    records.expect(f"{ADR5}: the Checks table's columns", head, ["Check", "Question"])
    records.expect(f"{ADR5}: the Checks table", tuple(tuple(x) for x in rows), CHECKS)
    for h, n in BULLETS.items():
        r[h] = bullets(t5, ADR5, h, n)
    tree = fence(t5, ADR5, "### Packaging", "text")
    records.expect(f"{ADR5}: the folder listing's first line", tree[0], "policies/")
    records.expect(f"{ADR5}: the folder listing",
                   tuple(tuple(re.split(r"\s{2,}", ln.strip(), maxsplit=1)) for ln in tree[1:]), TREE)
    lines5 = [ln for ln in t5.split("\n") if ln.strip()]
    if A5_AMENDED not in lines5 or lines5[lines5.index(A5_AMENDED) + 1:][:2] != [A5_AMENDED_24, "## Consequences"]:
        raise records.RecordError(f"{ADR5}, Evaluation: its last two paragraphs are no longer the amendments of "
                                  "ADR 21 and ADR 24")
    r["amended"] = [records.plain(A5_AMENDED), records.plain(A5_AMENDED_24)]
    r["command"] = fence(t5, ADR5, "### Packaging", "bash")
    after = [ln for ln in section(t5, ADR5, "### Packaging") if ln.startswith("The real build script")]
    records.expect(f"{ADR5}: the sentence under the build command", len(after), 1)
    r["after_command"] = records.plain(after[0])
    numbers(t5, ADR5, r"So the bundle has (\d+): thirteen agents with two each, chat's three and the bot's three\."
            r"[\s\S]*lists all (\d+) entrypoints\. There were (\d+) before \[ADR 14\]\([^)]*\) added three agents, "
            r"(\d+) before \[ADR 19\]\([^)]*\) added the bot, and (\d+) before \[ADR 22\]\([^)]*\) added the "
            r"selected piece\.", ADR5_COUNTS)
    records.expect(f"{ADR5}: the number of entrypoints it states the bundle has", ADR5_COUNTS[:2],
                   (ENTRYPOINTS, ENTRYPOINTS))

    # ---- ADR 10 and ADR 14
    numbers(records.read(ADR10), ADR10, r"The bundle grows from (\d+) entrypoints to (\d+)\.", ADR10_COUNTS)
    r["adr14"] = bullets(records.read(ADR14), ADR14, "### AI analysis, policies and chat", ADR14_BULLETS)
    t22 = records.read(ADR22)
    numbers(t22, ADR22, r"The bundle grows from (\d+) entrypoints to (\d+)\.", ADR22_COUNTS)
    records.expect(f"{ADR22}: the entrypoints it states against ADR 5's", ADR22_COUNTS,
                   (ADR5_COUNTS[4], ADR5_COUNTS[0]))
    r["adr22"] = bullets(t22, ADR22, "### AI analysis, policy and chat", ADR22_BULLETS)

    # ---- the Rego packages: the file names, then each file's package and decisions
    files = sorted(p.name for p in (records.ROOT / "policies/agents").glob("*.rego"))
    records.expect("policies/agents/*.rego", tuple(files), tuple(f"{a}.rego" for a, _ in PACKAGES))
    r["packages"] = []
    from_rego = []
    for agent, decisions in PACKAGES:
        rel = f"policies/agents/{agent}.rego"
        text = records.read(rel)
        records.expect(f"{rel}: its package", re.findall(r"^package (\S+)$", text, re.M), [f"ace.agents.{agent}"])
        found = tuple(re.findall(r'^(\w+) := \{"(?:allow": \w+_allow, "reasons|moves": scored, "best)": ', text, re.M))
        records.expect(f"{rel}: its decisions", found, decisions)
        needs = {}
        for d in decisions:
            if d == "choose":           # not a guard: it has no `choose_allow`, and answers with moves
                records.expect(f"{rel}: `{BOT_CHOOSE}`", text.split("\n").count(BOT_CHOOSE), 1)
                records.expect(f"{rel}: a rule choose_allow", "choose_allow" in text, False)
                continue
            records.expect(f"{rel}: `default {d}_allow := false`", text.count(f"default {d}_allow := false\n"), 1)
            m = re.search(rf"^{d}_allow if \{{\n(.*?)\n\}}", text, re.M | re.S)
            if not m:
                raise records.RecordError(f"{rel}: no rule {d}_allow")
            needs[d] = requirements(m.group(1))
        from_rego += [f"ace/agents/{agent}/{d}" for d in decisions]
        r["packages"].append({"agent": agent, "decisions": decisions, "needs": needs, "text": text})

    # ---- the list the bundle is built with: bundle.py's rule over the file names
    bpy = records.read(BUNDLE_PY).split("\n")
    for ln in BUNDLE_LINES:
        records.expect(f"{BUNDLE_PY}: the line {ln.strip()!r}", bpy.count(ln), 1)
    stems = sorted(f[:-5] for f in files)
    built = [f"ace/agents/{a}/{c}" for a in stems for c in THREE.get(a, ("pre", "post"))]
    records.expect(f"{BUNDLE_PY}: its entrypoints against the decisions the Rego packages define", built, from_rego)
    records.expect("the bundle's entrypoints", len(built), ENTRYPOINTS)
    r["entrypoints"] = built

    # ---- the shared library
    common = records.read(COMMON)
    records.expect(f"{COMMON}: its package", re.findall(r"^package (\S+)$", common, re.M), ["ace.lib.common"])
    rules = []
    for name in re.findall(r"^([a-z_]+)(?:\([^)]*\))? (?:if\b|:=|contains\b)", common, re.M):
        if name not in rules:
            rules.append(name)
    records.expect(f"{COMMON}: its rules", tuple(rules), tuple(n for n, _ in COMMON_RULES))
    r["signature"] = {n: re.search(rf"^{n}(\([^)]*\))?", common, re.M).group(1) or "" for n in rules}
    r["used_by"] = {n: [p["agent"] for p in r["packages"] if re.search(rf"\bcommon\.{n}\b", p["text"])] for n in rules}
    for row in CHECK_RULES:
        for name, rel in row:
            if not re.search(rf"^{name}(\([^)]*\))? if\b", records.read(rel), re.M):
                raise records.RecordError(f"{rel}: no rule {name}")

    # ---- the data, the cases and the tests
    data = json.loads(records.read("policies/config/data.json"))
    records.expect("policies/config/data.json: its keys", sorted(data), ["bot", "limits", "modes", "providers", "tools"])
    records.expect("policies/config/data.json: modes",
                   tuple((m, tuple(v["providers"])) for m, v in data["modes"].items()), MODES)
    records.expect("policies/config/data.json: modes, the keys of each", {tuple(v) for v in data["modes"].values()},
                   {("providers",)})
    records.expect("policies/config/data.json: the providers of the local mode against all providers",
                   tuple(sorted(MODES[0][1])), PROVIDERS)
    m = re.search(r"^model_allowed if \{\n(.*?)\n\}", common, re.M | re.S)
    records.expect(f"{COMMON}: model_allowed, its last line", m.group(1).split("\n")[-1] if m else None, MODE_LINE)
    guard = records.read(GUARD_PY)
    records.expect(f"{GUARD_PY}: the lines that tell a check the mode, and the default",
                   (guard.count('                "mode": self.mode,\n'),
                    guard.count('    def __init__(self, path: Path = bundle.BUNDLE, mode: str = "local") -> None:\n')),
                   GUARD_MODE)
    records.expect("policies/config/data.json: providers", tuple(sorted(data["providers"])), PROVIDERS)
    records.expect("policies/config/data.json: every provider's models",
                   {tuple(v["models"]) for v in data["providers"].values()}, {("*",)})
    records.expect("policies/config/data.json: tools", data["tools"], TOOLS)
    records.expect("policies/config/data.json: limits", tuple(data["limits"].items()),
                   tuple((k, v) for k, v, _ in LIMITS))
    ca = json.loads(records.read("policies/cases/agents.json"))
    cc = json.loads(records.read("policies/cases/chat.json"))
    records.expect("policies/cases: the lists of cases", (sorted(ca), sorted(cc)), (["every_agent", "one_agent"], ["chat"]))
    records.expect("policies/cases: how many cases", (len(ca["every_agent"]), len(ca["one_agent"]), len(cc["chat"])),
                   CASES)
    cb = json.loads(records.read("policies/cases/bot.json"))

    def pre_modes(cases):
        got = {}
        for k in cases:
            if k["check"] == "pre":
                mode = k["input"].get("mode", "")
                got[mode] = got.get(mode, 0) + 1
        return tuple(sorted(got.items()))
    records.expect("policies/cases: the `pre` cases by the mode their input states",
                   (pre_modes(ca["every_agent"]), pre_modes(cc["chat"]), pre_modes(cb["bot"])), PRE_MODES)
    records.expect("policies/cases/agents.json: `pre` cases among those for one agent",
                   sum(1 for k in ca["one_agent"] if k["check"] == "pre"), 0)
    records.expect("policies/cases/bot.json: its list of cases", sorted(cb), ["bot"])
    records.expect("policies/cases/bot.json: how many cases ask each decision",
                   tuple((d, sum(1 for k in cb["bot"] if k["check"] == d)) for d, _ in BOT_CASES), BOT_CASES)
    records.expect("policies/cases/bot.json: cases of another decision",
                   [k["name"] for k in cb["bot"] if k["check"] not in dict(BOT_CASES)], [])
    tests = records.read("policies/tests/agents_test.rego")
    records.expect("policies/tests/agents_test.rego: its tests", tuple(re.findall(r"^(test_\w+) if", tests, re.M)), TESTS)
    m = re.search(r"^agents := \{\n(.*?)\n\}", tests, re.M | re.S)
    records.expect("policies/tests/agents_test.rego: its agents", sorted(re.findall(r'"(\w+)"', m.group(1) if m else "")),
                   [a for a, _ in PACKAGES if a not in THREE])

    # ---- PLAN.md
    plan = records.read("PLAN.md")
    records.expect("PLAN.md, phase 4: its items", plan_items(plan, "### 4. Policies"), PHASE4)
    records.expect("PLAN.md, phase 4: Done when", section(plan, "PLAN.md", "### 4. Policies").count(PHASE4_DONE), 1)
    records.expect("PLAN.md, phase 5: the chat policy", PHASE5_ITEM in plan_items(plan, "### 5. Chat"), True)
    records.expect("PLAN.md, phase 7: the check on drawings",
                   PHASE7_ITEM in plan_items(plan, "### 7. Board marks and page layout"), True)
    records.expect("PLAN.md, phase 10: the try with a real key",
                   PHASE10_ITEM in plan_items(plan, "### 10. Reference cards"), True)
    p18 = plan_items(plan, "### 18. The selected piece")
    records.expect("PLAN.md, phase 18: the `piece` agent, and the try with a real key",
                   (PHASE18_ITEM in p18, PHASE18_TRY in p18), (True, True))
    records.expect("PLAN.md, Testing: the policies line", section(plan, "PLAN.md", "## Testing").count(PLAN_TESTING), 1)
    records.expect("PLAN.md, Architecture: the path", section(plan, "PLAN.md", "## Architecture").count(PLAN_PATH), 1)
    head, rows = records.md_table("PLAN.md", "## Architecture")
    records.expect("PLAN.md, Architecture: the table's columns", head, ["Group", "Panels", "Model requests"])
    records.expect("PLAN.md, Architecture: the groups",
                   tuple((g, tuple(x.strip().lower() for x in p.split(","))
                          if g not in ("Chat", "Bot opponent") else (g.split()[0].lower(),))
                         for g, p, _ in rows), GROUPS)
    records.expect("PLAN.md, Architecture: its panels against the policy files",
                   sorted(a for _, ps in GROUPS for a in ps), [a for a, _ in PACKAGES])
    records.expect(f"{CHESS}: its package", re.findall(r"^package (\S+)$", records.read(CHESS), re.M),
                   ["ace.lib.chess"])
    for n in (17, 19):                # drawn elsewhere, named here: B6 and B7
        records.expect(f"docs/adr: ADR {n}, its status", adrs[n]["status"], "Accepted")
    r["elsewhere"] = [adrs[17], adrs[19]]
    return r


# ---------------------------------------------------------------------------------------------- layout helpers
def row_cards(c, x, y, w, gap, specs, size=S):
    """A row of cards of equal height, measured over every card in the row. specs: (title, body, accent, kwargs)."""
    n = len(specs)
    cw = (w - (n - 1) * gap) / n
    h = max(c.card(0, 0, cw, t, b, draw=False, size=size, **{k_: v for k_, v in k.items() if k_ != "dash"})
            for t, b, _, k in specs)
    for i, (t, b, acc, k) in enumerate(specs):
        c.card(x + i * (cw + gap), y, cw, t, b, accent=acc, h=h, size=size, **k)
    return h


def stack(c, x, y, w, specs, gap=16, size=S):
    """Cards one under another. specs: (title, body, accent, kwargs). Returns the bottom."""
    for t, b, acc, k in specs:
        y += c.card(x, y, w, t, b, accent=acc, size=size, **k) + gap
    return y - gap


def band(c, x, y, title, accent="ink", status=None, extra=""):
    """A section heading with an optional status pill. Returns the y where content starts."""
    c.text(x, y + 22, title, 22, accent, bold=True)
    if status:
        c.status(x + text_width(title, 22, True) + 20, y + 4, status, extra)
    return y + 54


def status_strip(c, x0, x1, y, items):
    """items: (label, key, extra). key is a lib STATUS key, or ("Custom label", accent, dash). Wraps at x1."""
    c.text(x0, y + 15, "Status", 15, "faint", bold=True)
    px0 = x0 + 80
    px = px0
    for lab, key, extra in items:
        lw = text_width(lab, 13.5, True) + 8
        if isinstance(key, tuple):
            plab, acc, dash = key
            pw = text_width(plab, 11.5, True) + 18
        else:
            pw = text_width(STATUS[key][0] + (f" · {extra}" if extra else ""), 11.5, True) + 18
        if px + lw + pw > x1:
            px = px0
            y += 34
        c.text(px, y + 15, lab, 13.5, "ink", bold=True)
        px += lw
        if isinstance(key, tuple):
            px += c.pill(px, y, plab, acc, 11.5, dash=dash) + 26
        else:
            px += c.status(px, y, key, extra) + 26
    return y + 42


def code_list(names):
    return ", ".join(f"`{n}`" for n in names)


# ---------------------------------------------------------------------------------------------- the diagram
def build():
    r = read_all()
    n_files = len(PACKAGES)
    n_agents = n_files - len(THREE)
    every, one, chat = CASES
    judged = sum(n for d, n in BOT_CASES if d != "choose")
    runs = n_agents * every + one + chat + judged

    c = Canvas(ID, "The policies: two check points, one bundle",
               "Where a policy decides and what it looks at (ADR 5). Every agent has its own Rego package; each "
               "decides **before** its model call and **after** it, and chat decides a third time on its drawing "
               "(ADR 10). The packages are compiled into one bundle holding a Wasm module, which the backend "
               "evaluates itself: no OPA server runs. **Only an explicit `allow: true` lets anything through**; a "
               "missing bundle blocks AI text and leaves the board and the facts working. The checks catch illegal "
               "moves and uncited claims; **they cannot prove that the advice is good.** Every invocation, allowed or "
               "not, is a line on the backend's console (ADR 17, drawn on B6). **One policy chooses**: the bot "
               "opponent's (ADR 19, drawn on B7).",
               W, "ADR 5, every section (Context, Decision, Checks and its table, Packaging with its folder listing "
               "and build command, Evaluation, Consequences, Alternatives, Trial result); ADR 14, AI analysis, "
               "policies and chat; ADR 22, AI analysis, policy and chat, and Consequences; ADR 10, Policy, How chat "
               "draws and Consequences; PLAN.md, Architecture, phases 4, 5, 7, 10 and 18, Testing. Read as a check: policies/agents/*.rego, policies/lib/common.rego, "
               "policies/config/data.json, policies/cases/agents.json and chat.json, policies/tests/agents_test.rego, "
               "policies/cases/bot.json, backend/ace/policy/bundle.py; policies/lib/chess.rego (that it is there). "
               "ADR 17 and ADR 19: their status lines only")
    X0, X1 = c.x0, c.x1
    WW = X1 - X0
    y = c.y

    # ================================================================================== status strip
    items = [(f"ADR {a['n']}", a["status"].lower(), "") for a in r["adrs"]]
    items += [
        ("Build script, Wasm adapter, shared library, checks before and after (PLAN.md, phase 4)", "built", ""),
        ("Chat policy (PLAN.md, phase 5)", "built", ""),
        ("Check on drawings (PLAN.md, phase 7)", "built", ""),
        (f"{n_files} policy files in `policies/agents`", "built", ""),
        ("Allow and deny cases, with OPA and through the Wasm bundle (PLAN.md, Testing)", "tested", ""),
        ("The mode in every check before a call (ADR 21; PLAN.md, phase 17)", "tested", ""),
        ("The `piece` agent's policy (ADR 22; PLAN.md, phase 18)", "tested", ""),
        ("The Piece panel's analysis with a real key (PLAN.md, phase 18)", "tried", "2026.12.21"),
        ("The three Reference cards with a real key, four analyses through Mammouth (PLAN.md, phase 10)", "tried", ""),
        ("`build/bundle.tar.gz`", ("A build output, not committed · ADR 5", "grey", "2 3"), ""),
    ]
    y = status_strip(c, X0, X1, y, items)
    y += c.para(X0, y, WW,
                "**Accepted means decided.** What is built is what PLAN.md ticks; **tested** means the automated "
                "tests, which use a fake model; **tried** means run for real: PLAN.md, phase 10 says of the "
                "three Reference cards that \"four analyses through Mammouth passed the policies and read correctly\". "
                "ADR 5's own trial was of a small bundle with one agent policy, not "
                f"of these {WORDS[n_files]}. **The `piece` agent's policy (ADR 22) is built and tested, and the Piece "
                f"panel's analysis was tried with a real key**: PLAN.md, phase 18 ticks \"{PHASE18_TRY[1]}\". The "
                "box does not name the policies, a provider or a model, and this diagram ran no model. What was "
                "tried of the bot opponents is on "
                + linked(poster_link("B7"), "B7") + " (ADR 19), and of the log on " + linked(poster_link("B6"), "B6")
                + " (ADR 17).", 14.5, "muted") + 30

    # ================================================================================== the record's opening
    y = band(c, X0, y, "The record: context and decision (ADR 5)", status="accepted")
    y += row_cards(c, X0, y, WW, 40, [
        ("Context (ADR 5)", [r["context"]], "blue", {"bullets": False}),
        ("Decision (ADR 5)", [r["decision"]], "violet", {"bullets": False}),
        ("What the folder holds today (the diagram's own count, read at build)",
         [f"**{n_files} files** in `policies/agents`: {WORDS[n_agents]} agents plus chat and the bot, one package "
          "each, and two shared libraries, `common.rego` and `chess.rego`.",
          f"ADR 5's Decision counts the same {WORDS[n_files]}: the nine checklist agents, the three optional "
          "reference agents of ADR 14, the selected piece's agent of ADR 22, chat, and the bot opponent of ADR 19.",
          "What the bot's package decides, and `chess.rego`, are drawn on " + linked(poster_link("B7"), "B7")
          + " (ADR 19)."], "grey", {}),
    ]) + 44

    # ================================================================================== the picture
    y = band(c, X0, y, "One agent's path: facts, a check, the model call, a check, the panel (ADR 5; PLAN.md, "
             "Architecture)")
    y += c.para(X0, y, WW, "PLAN.md, Architecture: `facts -> pre-checks -> 3 group calls, or 4 with a Reference panel -> post-checks -> panels`. "
                "Solid arrows carry data or a request; dashed red arrows are a denial.", 14, "muted") + 22

    BRW = 640                                   # the browser region
    bx = X1 - BRW
    rx0, rw = X0, WW - BRW - 70                 # the backend region
    G = 124
    pad = 34
    cw = (rw - 2 * pad - 3 * G) / 4
    xs = [rx0 + pad + i * (cw + G) for i in range(4)]
    pw_ = BRW - 2 * 30                          # panel cards
    px_ = bx + 30

    model = ("The model call: one request for the agent's group",
             ["Outside the backend, at the model provider.",
              "An agent denied before the call is **left out of its group's prompt** (ADR 5, Consequences).",
              "Where a provider supports schemas, each section's schema allows only its own agent's fact IDs. The "
              "policies still check, because not every model enforces schemas (ADR 5, Consequences)."])
    mw = cw + 150
    mx = xs[2] + cw / 2 - mw / 2
    mh = c.card(0, 0, mw, model[0], model[1], draw=False, size=S)
    c.card(mx, y, mw, model[0], model[1], accent="pink", size=S)
    y_region = y + mh + 60
    yM = y_region + 44

    main = [
        ("Facts", ["Computed by python-chess and Stockfish. Each agent has its own, with fact IDs.",
                   "**Python works out the inputs**, such as whether a line is legal. **Rego makes the decision** "
                   "(ADR 5, Checks)."], "blue", {}),
        ("① Before the call: the agent's `pre` decision",
         ["Is this provider and model allowed?",
          "Are the agent's facts and tools limited to its own?",
          "(ADR 5, Checks, the table's first two rows)",
          "The check is told the mode, `local` or `hosted`, and \"a provider outside the mode's list is denied\" "
          "(ADR 5, amended by ADR 21)."], "violet", {}),
        ("The bundle, evaluated inside the backend",
         ["One Wasm module, loaded at startup. **No OPA server runs** (ADR 5, Decision, Evaluation).",
          "Each decision returns `allow` and a list of reasons.",
          "**Deny by default.** A missing decision, an error or exceeding the execution limit counts as a denial "
          "(ADR 5, Checks)."], "violet", {}),
        ("② After the call: the agent's `post` decision",
         ["Does every cited line of moves play legally from this position?",
          "Is every move named in the text legal here, or stated by a fact?",
          "Does each key point cite one of this agent's fact IDs?",
          "Is the text within its length limits?",
          "Checks and Captures only: does every cited line start with a check, or with a capture?",
          "Opening, Tabiya and Endgame only: is every opening named in the text also named in the facts?",
          "(ADR 5, Checks, the table's last six rows)"], "violet", {}),
    ]
    panel_ok = ("Panel: its facts and the AI text",
                ["Only an explicit `allow: true` lets a call or its output through (ADR 5, Checks).",
                 "These checks catch illegal moves and uncited claims. They cannot prove that the advice is good "
                 "(ADR 5, Consequences)."])
    hM = max(max(c.card(0, 0, cw, t, b, draw=False, size=S) for t, b, _, _ in main),
             c.card(0, 0, pw_, panel_ok[0], panel_ok[1], draw=False, size=S))
    for x, (t, b, acc, k) in zip(xs, main):
        c.card(x, yM, cw, t, b, accent=acc, h=hM, size=S, **k)
    c.card(px_, yM, pw_, panel_ok[0], panel_ok[1], accent="green", h=hM, size=S)

    fail = ("The bundle is missing or fails to load",
            ["**AI text is blocked** while the board and facts keep working (ADR 5, Consequences).",
             "Loading fails if an entrypoint is missing, or if the module needs a built-in function the adapter "
             "doesn't supply (ADR 5, Evaluation)."])
    yF = yM + hM + 46
    hF = c.card(xs[2], yF, cw, fail[0], fail[1], accent="red", dash="7 5", size=S)

    denied = ("Panel: its facts and the reason",
              ["A panel denied after the call shows its facts and the reason. **There is no automatic retry** "
               "(ADR 5, Consequences).",
               "A denial is cached with its reasons, so returning to the position does not pay for the same reply "
               "again. **Refresh** asks for a new one (ADR 5, Consequences).",
               "Checks before and after each call, with reasons shown in the panel (PLAN.md, phase 4)."])
    y_post = yM + hM + 76                        # the lane of a denial after the call
    yD = y_post - 34
    hD = c.card(0, 0, pw_, denied[0], denied[1], draw=False, size=S)
    y_pre = max(yF + hF + 34, yD + 84)           # the lane of a denial before the call
    hD = max(hD, y_pre - yD + 34)
    c.card(px_, yD, pw_, denied[0], denied[1], accent="red", dash="7 5", h=hD, size=S)
    board = ("Board and facts", ["Keep working whatever a policy decides, and when the bundle is missing or fails "
                                 "to load (ADR 5, Consequences)."])
    yB = max(yD + hD + 30, y_pre + 26)
    hB = c.card(px_, yB, pw_, board[0], board[1], accent="blue", size=S)
    y_facts = yB + hB / 2
    y_bottom = max(yB + hB, y_facts) + 34

    c.region(rx0, y_region, rw, y_bottom - y_region, "The backend process (FastAPI, LangGraph)", "teal")
    c.region(bx, y_region, BRW, y_bottom - y_region, "The browser page: one panel", "brown")

    ym = yM + 46
    # facts -> pre
    c.arrow([(xs[0] + cw, ym), (xs[1], ym)], "blue", label="inputs")
    # pre <-> bundle <-> post
    c.arrow([(xs[1] + cw, ym), (xs[2], ym)], "violet", both=True, label="asks `pre`")
    c.arrow([(xs[3], ym), (xs[2] + cw, ym)], "violet", both=True, label="asks `post`")
    # pre -> model -> post
    ymid = y + mh / 2
    c.arrow([(xs[1] + cw / 2, yM), (xs[1] + cw / 2, ymid), (mx, ymid)], "teal", label="allowed: the agent joins its "
            "group's request", lpos=0.42, lw=190)
    c.arrow([(mx + mw, ymid), (xs[3] + cw / 2, ymid), (xs[3] + cw / 2, yM)], "green", label="the reply: one section "
            "for each agent", lpos=0.58, lw=190)
    # post -> panel
    c.arrow([(xs[3] + cw, ym), (px_, ym)], "green", label="allowed", lpos=0.5)
    # the bundle cannot be used
    c.arrow([(xs[2] + cw / 2, yM + hM), (xs[2] + cw / 2, yF)], "red", dash="7 5")
    # denied after the call
    c.arrow([(xs[3] + cw / 2, yM + hM), (xs[3] + cw / 2, y_post), (px_, y_post)], "red", dash="7 5",
            label="denied after the call", lpos=0.62)
    # denied before the call
    xpre = xs[1] + cw * 0.72
    c.arrow([(xpre, yM + hM), (xpre, y_pre), (px_, y_pre)], "red", dash="7 5",
            label="denied before the call: left out of its group's prompt", lpos=0.2)
    # the facts are always shown
    c.arrow([(xs[0] + cw / 2, yM + hM), (xs[0] + cw / 2, y_facts), (px_, y_facts)], "blue",
            label="the facts reach the panel either way", lpos=0.25)
    y = y_bottom + 26
    y += c.legend(X0, y, [
        ("box", "blue", "computed facts"), ("box", "violet", "a policy decision, the bundle"),
        ("box", "pink", "outside: the model provider"), ("box", "green", "AI text"),
        ("box", "red", "denied or blocked", "7 5"), ("arrow", "grey", "data or a request"),
        ("arrow", "red", "a denial", "7 5"),
    ]) + 40

    # ================================================================================== chat
    y = band(c, X0, y, "Chat: three decisions (ADR 5, Checks; ADR 10, Policy; ADR 14)")
    y += row_cards(c, X0, y, WW, 36, [
        ("Before the call: chat's `pre`",
         ["Chat may see every topic's facts (ADR 5, Checks).",
          "It may use one tool, `analyze_line`, once per question (ADR 5, Checks).",
          "Chat sees the facts of the cards on show (ADR 14)."], "violet", {}),
        ("After the call: chat's `post`",
         ["Chat does not cite fact IDs (ADR 5, Checks).",
          "A move it names must be legal now or in the line it looked up, or be stated by a fact or by an earlier "
          "checked reply about the same position (ADR 5, Checks)."], "violet", {}),
        ("On its drawing: chat's `marks`",
         ["A third decision, next to `pre` and `post`. It allows a reply's marks only if there are no more than 6, "
          "all on real squares, and every arrow is a move or an attack that is possible now or in the line just "
          "looked up, or is already on the board or in a fact (ADR 10, Policy).",
          "The check proves that an arrow is possible, not that it is a good idea (ADR 10, Consequences)."],
         "violet", {}),
        ("When the drawing is denied",
         ["The text still shows, with a note that the drawing was withheld and why (ADR 10, Policy).",
          "The marks are withheld together, because half a drawing can mislead (ADR 10, Policy)."],
         "red", {"dash": "7 5"}),
        ("Opening names in chat: the prompt, not the policy",
         ["Its prompt, not its policy, tells chat to name an opening only if the facts do (ADR 14, AI analysis, "
          "policies and chat)."], "grey", {}),
    ]) + 44

    # ================================================================================== the checks table
    y = band(c, X0, y, "The checks (ADR 5, Checks): the table whole, and what stands under it")
    y += c.para(X0, y, WW, f"ADR 5: \"{r['checks_lead']}\"", 14, "muted") + 14
    TW = 1640
    cols = [("Check (ADR 5)", 330, {"bold": True}), ("Question (ADR 5)", 640),
            ("The diagram's own: the rule that answers it, found in the file at build", TW - 970)]
    rows = []
    for (check, question), rules in zip(CHECKS, CHECK_RULES):
        own = "; ".join(f"`{n}` in `{rel.split('/')[-1]}`" for n, rel in rules)
        rows.append({"cells": [check, question, own], "accent": None} if check.startswith("Before") else
                    [check, question, own])
    top = y
    yl = y + c.table(X0, y, cols, rows, size=S, anchor="checks") + 16
    yl += c.para(X0, yl, TW, "The table's last row is the reference agents' check on opening names, which ADR 14 "
                 "added (ADR 14, AI analysis, policies and chat, beside).", 13.5,
                 "muted")
    rxx = X0 + TW + 40
    yr = stack(c, rxx, top, WW - TW - 40, [
        ("Under the table (ADR 5, Checks): every line", r["### Checks"], "violet", {}),
        ("The reference agents and chat (ADR 14, AI analysis, policies and chat): every line", r["adr14"], "violet",
         {}),
        ("The selected piece's agent and chat (ADR 22, AI analysis, policy and chat): every line", r["adr22"],
         "violet", {"status": "tested"}),
    ])
    y = max(yl, yr) + 44

    # ================================================================================== packaging
    y = band(c, X0, y, "Packaging: from Rego files to one bundle (ADR 5, Packaging)")
    spec = [
        ("The `policies` folder",
         ["One Rego package per agent and a shared library (ADR 5, Decision).",
          "`config/data.json`: allowed providers and models, the providers each mode offers, length limits (ADR 5, "
          "Packaging)."], "violet", {}),
        ("The build: `uv run ace-policies`",
         ["Checks and tests the policies, then builds the bundle. **It stops if a test fails** (ADR 5, Packaging).",
          "OPA is needed only to build and test policies (ADR 5, Consequences)."], "teal", {}),
        ("`opa build`, target Wasm",
         ["Compiles the folder into one `bundle.tar.gz`. The `cases` and `tests` folders are left out (ADR 5, "
          "Packaging).",
          f"The real build script lists all **{ENTRYPOINTS}** entrypoints (ADR 5), counted below."], "violet", {}),
        ("The bundle: `build/bundle.tar.gz`",
         ["Holds `policy.wasm`, `data.json`, the Rego source and a manifest (ADR 5, Packaging).",
          "Its revision is a hash of the policy and data files: the policy version in the cache key (ADR 5, "
          "Packaging).",
          "A build output, not committed to git (ADR 5, Packaging)."], "violet", {}),
        ("The backend, at startup",
         ["Loads the bundle with the `wasmtime` Python package and a small adapter for OPA's Wasm interface (ADR 5, "
          "Evaluation).",
          "Changing a policy, an allowed model or a length limit means rebuilding the bundle and restarting the "
          "backend (ADR 5, Consequences)."], "teal", {}),
    ]
    PG = 84
    pcw = (WW - 4 * PG) / 5
    ph = max(c.card(0, 0, pcw, t, b, draw=False, size=S) for t, b, _, _ in spec)
    for i, (t, b, acc, k) in enumerate(spec):
        c.card(X0 + i * (pcw + PG), y, pcw, t, b, accent=acc, h=ph, size=S, **k)
        if i:
            c.arrow([(X0 + i * (pcw + PG) - PG, y + ph / 2), (X0 + i * (pcw + PG), y + ph / 2)], "violet")
    y += ph + 36

    # the folder listing, whole, beside the bullets and the command
    in_folder = [
        f"present: {len(COMMON_RULES)} rules",
        "present: package `ace.lib.chess`; " + linked(poster_link("B7"), "B7") + " draws its rules",
        "present: package `ace.agents.captures`",
        f"{n_files - 1} more files: {WORDS[n_agents]} agents in all, plus `chat.rego` and `bot.rego`",
        f"present: {len(PROVIDERS)} providers, {len(LIMITS)} limits, the tools of {code_list(TOOLS)}; a key `bot`, "
        "whose weights and rays " + linked(poster_link("B7"), "B7") + " draws",
        f"present: {every} cases run for every agent, {one} for one agent each",
        f"present: {chat} cases",
        f"present: {sum(n for _, n in BOT_CASES)} cases, {dict(BOT_CASES)['choose']} of them moves that `choose` must name",
        f"present: {len(TESTS)} tests; {runs} runs = {n_agents} × {every} + {one} + {chat} + {judged} of the bot's",
    ]
    LW = 1500
    top = y
    c.text(X0, y + 15, "ADR 5's listing of the folder, whole", 16, "ink", bold=True)
    y += 30
    yl = y + c.table(X0, y, [("Under `policies/`", 300, {"mono": True}), ("ADR 5 says", 540),
                             ("The diagram's own: what the folder holds, read at build", LW - 840)],
                     [[p, d, own] for (p, d), own in zip(TREE, in_folder)], size=S, anchor="folder") + 18
    cmd = [f"`{ln}`" for ln in r["command"]]
    yl += c.card(X0, yl, LW, "The build command ADR 5 shows (ADR 5, Packaging)", cmd + [r["after_command"]], "grey",
                 bullets=False, size=S)
    rxx = X0 + LW + 40
    rww = WW - LW - 40
    yr = stack(c, rxx, top, rww, [
        ("Packaging (ADR 5): every line", r["### Packaging"], "violet", {}),
        (f"The entrypoints: {ENTRYPOINTS}, counted at build",
         [f"**From the Rego files:** {n_agents} agent packages define `pre` and `post`, `chat` defines `pre`, "
          f"`post` and `marks`, and `bot` defines `pre`, `choose` and `post`: {n_agents} × 2 + 3 + 3 = "
          f"**{len(r['entrypoints'])}**.",
          "**From the build script:** `backend/ace/policy/bundle.py` lists `ace/agents/<file>/<check>` for every "
          "file in `policies/agents`, with `marks` for chat only and `choose` for the bot only. The two lists are "
          "the same.",
          f"**ADR 5**, Packaging: \"So the bundle has {ADR5_COUNTS[0]}: thirteen agents with two each, chat's three "
          f"and the bot's three\" (a bullet), and \"There were {ADR5_COUNTS[2]} before ADR 14 added three agents, "
          f"{ADR5_COUNTS[3]} before ADR 19 added the bot, and {ADR5_COUNTS[4]} before ADR 22 added the selected "
          "piece\" (under the command).",
          f"**ADR 10**, Consequences: \"The bundle grows from {ADR10_COUNTS[0]} entrypoints to {ADR10_COUNTS[1]}.\"",
          f"**ADR 22**, Consequences: \"The bundle grows from {ADR22_COUNTS[0]} entrypoints to {ADR22_COUNTS[1]}.\""],
         "teal", {"status": "built"}),
    ])
    y = max(yl, yr) + 44

    # ================================================================================== every package
    y = band(c, X0, y, f"Every policy package: {n_files} files, {ENTRYPOINTS} entrypoints", status="built")
    y += c.para(X0, y, WW, "Read at build time from `policies/agents/*.rego` (each file's package, its decisions and "
                "what each `…_allow` rule requires); the group is PLAN.md's, Architecture. Every decision is `false` "
                "by default in every file.", 14, "muted") + 14
    group_of = {a: g for g, ps in GROUPS for a in ps}
    pcols = [("File", 170, {"mono": True, "bold": True}), ("Package", 230, {"mono": True}),
             ("Group (PLAN.md)", 180), ("Entrypoints", 300),
             ("Before the call, `pre_allow` requires", 640), ("After the call, `post_allow` requires", 520),
             ("More than the shared checks", WW - 2040)]
    more = {"checks": "ADR 5, Checks: every cited line starts with a check",
            "captures": "ADR 5, Checks: every cited line starts with a capture",
            "opening": "ADR 5, Checks; ADR 14: no opening named that the facts do not name",
            "tabiya": "ADR 5, Checks; ADR 14: no opening named that the facts do not name",
            "endgame": "ADR 5, Checks; ADR 14: no opening named that the facts do not name",
            "piece": "Nothing more. ADR 22: its policy makes the same checks as the nine. Built and tested; the "
                     "Piece panel's analysis was tried with a real key on 2026.12.21 (PLAN.md, phase 18)",
            "chat": "ADR 5, Checks: its own rules. ADR 5, amended by ADR 24: `claims_hold`, `working_holds` and "
                    "`nothing_unbacked` ask whether what the reply claims is so; tested with a fake model, not tried "
                    "with a real one (PLAN.md, phase 20). ADR 10: `marks_allow` requires ",
            "bot": "ADR 19: between the two checks, `choose` names the best moves. It is no guard: it has no "
                   "`choose_allow`. " + linked(poster_link("B7"), "B7") + " draws it"}
    prows = []
    for p in r["packages"]:
        a = p["agent"]
        note = more.get(a, "—")
        if a == "chat":
            note += code_list(p["needs"]["marks"])
        cells = [f"{a}.rego", f"ace.agents.{a}", group_of[a],
                 "\n".join(f"`ace/agents/{a}/{d}`" for d in p["decisions"]),
                 code_list(p["needs"]["pre"]), code_list(p["needs"]["post"]), note]
        prows.append({"cells": cells, "accent": "violet"} if note != "—" else cells)
    y += c.table(X0, y, pcols, prows, size=13.5, anchor="packages") + 14
    y += c.para(X0, y, WW, f"**{n_files} packages, {ENTRYPOINTS} entrypoints** = {n_agents} × 2 + 3 + 3, counted at "
                f"build. ADR 5, Packaging: \"So the bundle has {ADR5_COUNTS[0]}\".", 14, "muted") + 44

    # ================================================================================== the shared library, the data
    y = band(c, X0, y, "The shared library, the data and the cases")
    LW = 1560
    top = y
    c.text(X0, y + 15, f"`common.rego`: its {len(COMMON_RULES)} rules, in the file's order (read at build)", 16, "ink",
           bold=True)
    y += 30
    lrows = []
    for name, says in COMMON_RULES:
        users = r["used_by"][name]
        if not users:
            used = "only inside the library"
        elif len(users) == n_files:
            used = f"all {n_files} packages"
        elif users == [a for a, _ in PACKAGES if a not in THREE]:
            used = f"the {WORDS[n_agents]} agents, not chat or the bot"
        elif users == [a for a, _ in PACKAGES if a != "chat"]:
            used = f"the {WORDS[n_agents]} agents and the bot, not chat"
        else:
            used = ", ".join(users)
        cells = [name, f"`{name}{r['signature'][name]}`", used, says or "—"]
        lrows.append({"cells": cells, "accent": "violet"} if name.startswith("opening") else cells)
    yl = y + c.table(X0, y, [("Rule", 190, {"mono": True, "bold": True}), ("As written", 250),
                             ("Named by these packages", 360), ("What a record says it decides", LW - 800)],
                     lrows, size=13.5, anchor="common.rego") + 14
    yl += c.para(X0, yl, LW, "`sound(agent)` is the four checks after the call together: `lines_legal`, "
                 "`moves_known`, `points_cited`, `within_limits`. A dash means ADR 5, 10 and 14 do not name the "
                 "rule.", 13.5, "muted")
    rxx = X0 + LW + 40
    rww = WW - LW - 40
    yy = top
    c.text(rxx, yy + 15, "`config/data.json` (read at build)", 16, "ink", bold=True)
    yy += 30
    yy += c.para(rxx, yy, rww, f"**Providers** ({len(PROVIDERS)}): {', '.join(PROVIDERS)}; each allows every model "
                 "(`*`). **Modes** (ADR 21): " + "; ".join(
                     f"`{m}` offers {len(ps)}, {', '.join(ps)}" for m, ps in MODES)
                 + f". The hosted mode leaves out {' and '.join(p for p in MODES[0][1] if p not in MODES[1][1])}. "
                 "`model_allowed` in `common.rego` needs `input.provider in data.config.modes[input.mode].providers`, "
                 "and `guard.py` puts `\"mode\": self.mode` in both inputs it builds before a call (read at build; "
                 + linked(poster_link("B9"), "B9") + " draws the hosted mode). **Tools**: `analyze_line` for chat, none for any other agent. **`bot`**: the opponents and "
                 "their levels, the topics, the weights, the values and rays of the pieces, the castling squares "
                 "(ADR 19; " + linked(poster_link("B7"), "B7") + " draws them). **Limits**:", 13.5,
                 "ink") + 10
    drows = [[k, str(v), rec or "—"] for k, v, rec in LIMITS]
    yy += c.table(rxx, yy, [("Limit", 230, {"mono": True}), ("Value", 90), ("The record that states the number",
                                                                           rww - 320)], drows, size=13.5,
                  anchor="limits") + 12
    yy += c.para(rxx, yy, rww, "ADR 5's listing says the file holds \"allowed providers and models, the providers "
                 "each mode offers, length limits, the bot's weights and rays\". A dash "
                 "means ADR 5, 10, 14 and 19 state no number.", 13.5, "muted") + 20
    yy = stack(c, rxx, yy, rww, [
        ("The cases and the two test runs",
         ["`opa test policies/`, with allow and deny cases for all fifteen policies. The same cases also run "
          "through the built Wasm bundle (PLAN.md, Testing).",
          "`opa test` uses OPA's own evaluator rather than Wasm, so the backend's tests run the same cases through "
          "the built bundle (ADR 5, Consequences).",
          f"Counted at build: {every} cases for every agent, {one} for one agent each, {chat} for chat: "
          f"{n_agents} × {every} + {one} + {chat}, and {judged} of the bot's {sum(n for _, n in BOT_CASES)} (those "
          f"that ask `pre` or `post`) = **{runs} runs**. The other {dict(BOT_CASES)['choose']} ask `choose`, and "
          "`test_the_bot_chooses_as_expected` runs them.",
          "**The mode in the cases** (read at build): of the `pre` cases, by the mode the input states, "
          + "; ".join(f"{who}: " + ", ".join(f"{n} `{m}`" if m else f"{n} with none" for m, n in pm)
                      for who, pm in zip(("every agent's", "chat's", "the bot's"), PRE_MODES))
          + ". `public` is a mode the config does not define. The diagram counts the cases; it does not read what "
          "each expects.",
          "PLAN.md, phase 4, done when: an illegal cited line is blocked with a reason, and removing the bundle "
          "blocks AI text while facts still show."], "teal", {"status": "tested"}),
    ])
    y = max(yl, yy) + 44

    # ================================================================================== the rest of the record
    y = band(c, X0, y, "Evaluation, consequences, alternatives and the trial (ADR 5): every line")
    LW = 900
    top = y
    yl = stack(c, X0, top, LW, [
        ("Evaluation (ADR 5)", r["### Evaluation"] + r["amended"], "teal", {}),
        ("Alternatives (ADR 5)", r["## Alternatives"], "grey", {}),
        ("Trial result (ADR 5)", [r["trial"]], "green", {"bullets": False}),
    ])
    yr = top + c.table(X0 + LW + 40, top, [("#", 60, {"bold": True}), ("Consequence (ADR 5, Consequences)",
                                                                       WW - LW - 100)],
                       [[str(i), t] for i, t in enumerate(r["## Consequences"], 1)], size=S, anchor="consequences")
    y = max(yl, yr) + 44

    # ================================================================================== drawn elsewhere
    y = band(c, X0, y, "Drawn on their own diagrams since 2026.12.17: the bot opponent and the log")
    a17, a19 = r["elsewhere"]
    row_cards(c, X0, y, WW, 40, [
        ("The bot opponent (ADR 19): " + linked(poster_link("B7"), "B7"), [
            "`bot.rego` is one of the " + WORDS[n_files] + " packages above, and its three decisions are among the "
            f"{ENTRYPOINTS} entrypoints. Its second decision, `choose`, is no guard: it names the best moves.",
            "The four opponents, the one path every bot move takes, the rules of chess in `chess.rego`, the "
            "weights, the levels, the tests against python-chess and the two execution limits are drawn on "
            + linked(poster_link("B7"), "B7") + ", with ADR 19 in full.",
        ], "violet", {"status": a19["status"].lower()}),
        ("Every policy invocation in the log (ADR 17): " + linked(poster_link("B6"), "B6"), [
            "Every decision drawn here is a line on the backend's console, allowed or not: the lines `_ask` and "
            "`choose` write in `guard.py`, at which level, and with what at `DEBUG` and `TRACE`.",
            "The five levels, what else is logged, the four rules that keep a key off every line, and the same "
            "log in the browser's console (ADR 18) are drawn on " + linked(poster_link("B6"), "B6") + ", with ADR "
            "17 and ADR 18 in full.",
        ], "teal", {"status": a17["status"].lower()}),
    ])
    return c

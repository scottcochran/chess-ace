"""B7 — The bot opponent: four opponents, one path, a policy that knows chess. ADR 19 in full.

Until 2026.12.17 ADR 19 was drawn as a band of B4; it was moved here, with every build-time check it had.

Reads at build time, strictly (a mismatch raises and the build fails):
  docs/adr/0019-bot-opponent.md           every section: its paragraphs, bullets, three tables and the fenced sketch
  docs/adr/0005-opa-policy-per-agent.md   the numbers of entrypoints it states, now and before ADR 19 and ADR 22 (B4
                                          compares the number with the files), and the number of packages
  policies/agents/bot.rego                its package, its three decisions, what `pre_allow` and `post_allow`
                                          require, what `counted` adds up, and exact lines
  policies/lib/chess.rego                 its rules, by name and in the file's order, and exact lines
  policies/config/data.json               "bot": the opponents' levels, the weights, the values, the topics, the rays
  backend/ace/policy/guard.py and wasm.py, engine.py, bot/search.py, graph/bot.py, api/app.py,
  frontend/src/app/bot.ts and App.tsx     the lines, constants and names ADR 19 describes (BOT_LINES, BOT_ELO)
  backend/tests/test_bot.py               ten tests by name, REFERENCE, and the counts of SPECIAL and MUTANTS;
                                          nothing is run
  PLAN.md                                 requirement 18, phase 15, Testing (The bot's chess), Architecture (the
                                          bot's path and its row of the table)
  README.md                               Play against a bot: one sentence

The point of the diagram: every bot move takes one path, facts -> bot/pre -> choose -> bot/post, whoever chooses;
and the policy that chooses for two of the four opponents finds the legal moves itself, with python-chess as the
judge of every move.

Amended 2026.12.22 for the third apply: ADR 21 now says the hosted copy was "deployed three times". No record says
a bot was played on it."""
import json
import re

import records
from lib import Canvas, STATUS, linked, poster_link, text_width

ID, SLUG = "B7", "bot-opponent"
RECORDS = ("ADR-19",)                 # drawn in full here: every section, table, bullet and the sketch

W = 2800
S = 14

ADR5 = "docs/adr/0005-opa-policy-per-agent.md"
GUARD_PY = "backend/ace/policy/guard.py"

# ---------------------------------------------------------------------------------------------- what is expected
ADR19 = "docs/adr/0019-bot-opponent.md"
ADR19_EXPECTED = (19, "Play against a bot: by rule, by search, Stockfish at a level, or the chosen AI model",
                  "Accepted", "")
# (heading, paragraphs, bullets, rows of each table, fenced blocks) of every section, in the file's order
ADR19_SHAPE = (
    ("Context", 4, 4, (), 0),
    ("Decision", 1, 0, (), 0),
    ("The four opponents", 2, 0, (4,), 0),
    ("One path for every bot move", 1, 5, (), 1),
    ("A policy that chooses, and knows the moves", 2, 5, (6,), 0),
    ("Two definitions of a legal move, compared on every move", 1, 4, (), 0),
    ("The rules bot", 0, 4, (), 0),
    ("The search bot", 0, 8, (), 0),
    ("Stockfish, at a level", 0, 7, (8,), 0),
    ("The AI model", 0, 8, (), 0),
    ("On the page", 0, 7, (), 0),
    ("The API", 1, 0, (), 0),
    ("Logging", 1, 0, (), 0),
    ("Not included", 1, 5, (), 0),
    ("Consequences", 0, 15, (), 0),
    ("Alternatives", 0, 13, (), 0),
)
ADR19_PATH = (
    "facts -> bot/pre -> choose -> bot/post -> the move is played",
    "",
    "choose:  rules bot, search bot   the policy, at bot/choose",
    "         Stockfish               the engine",
    "         AI model                the model",
)
ADR19_OPPONENTS_HEAD = ["Opponent", "Who picks the move", "From what", "Levels", "Needs"]
# ADR 19's four opponents, in its order: (its name, its Levels cell, the kind and levels in data.json's bot.opponents,
# and whether PLAN.md, phase 15 says it was played for real)
BOT_OPPONENTS = (
    ("Rules bot", "None", "rules", [0], "Chrome played it"),
    ("Search bot", "Depth 1, 2 or 3 half-moves", "search", [1, 2, 3], "Chrome played it"),
    ("Stockfish", "1 to 8", "stockfish", [1, 2, 3, 4, 5, 6, 7, 8], "Chrome played it"),
    ("AI model", "None", "model", [0], "models from Mammouth, Groq and Anthropic played, on 2026.12.18"),
)
ADR19_IDEAS = ("Movement is data", "Nothing recurses", "One definition of attack", "Legal means safe afterwards",
               "Special moves are separate sets", "A forced outcome is a property of the position")
ADR19_GROWS = (27, 30)                # "so the bundle grows from 27 entrypoints to 30"
# ADR 5, Packaging, since ADR 22 (2026.12.21): "So the bundle has 32: thirteen agents with two each, …", and "27 before
# ADR 19 added the bot, and 30 before ADR 22 added the selected piece"
ADR5_NOW = 32
ADR5_PACKAGES = "There are fifteen: "       # ADR 5, Decision: the packages, the bot's among them
# policies/config/data.json, "bot"
BOT_DATA_KEYS = ["castling", "centre", "develops", "opponents", "pieces", "topics", "values", "weights"]
BOT_WEIGHTS = (("mate", 1000000), ("material", 1000), ("capture", 100), ("hang", -100), ("save", 90),
               ("promote", 100), ("check", 30), ("castle", 40), ("develop", 20), ("centre", 10))
# what bot.rego's `counted` adds up for a move, in the file's order: the same ten names as the weights
BOT_COUNTED = ("mate", "material", "capture", "hang", "save", "promote", "check", "castle", "develop", "centre")
BOT_VALUES = {"p": 1, "n": 3, "b": 3, "r": 5, "q": 9}
BOT_TOPICS = ["bot", "material", "checks", "captures", "attacks", "tactics"]
# bot.pieces: (piece, rays, their range, their modes counted)
BOT_RAYS = (("p", 3, 1, {"move": 1, "capture": 2}), ("n", 8, 1, {"both": 8}), ("b", 4, 7, {"both": 4}),
            ("r", 4, 7, {"both": 4}), ("q", 8, 7, {"both": 8}), ("k", 8, 1, {"both": 8}))
# policies/lib/chess.rego: its rules, in the file's order
CHESS_REGO = "policies/lib/chess.rego"
BOT_REGO = "policies/agents/bot.rego"
CHESS_RULES = ("pieces", "castling", "squares", "other", "forward", "home", "owner", "kind", "letter", "names", "file",
               "rank", "rays", "turned", "directions", "paths", "along", "reach", "stop", "attackers", "attacked",
               "royal", "king_square", "lands", "placed", "ray_moves", "double_steps", "en_passants", "castles",
               "pseudo", "keeps", "after", "legal", "uci")
# Stockfish's levels: ADR 19's table, ELO in backend/ace/engine.py and ELO in frontend/src/app/bot.ts (None: no limit)
BOT_ELO = ((1, 1320), (2, 1500), (3, 1700), (4, 1900), (5, 2100), (6, 2300), (7, 2600), (8, None))
ADR19_FULL = "Full strength, with no limit"
# lines the diagram's sentences about the bot's code rest on: each is in its file exactly once
BOT_LINES = (
    (GUARD_PY, "CHOOSE_FUEL = 3_000_000_000"),
    (GUARD_PY, '        request: dict[str, Any] = {"position": rules.position(board)}'),
    (GUARD_PY, '            answer = self._policies.decide("ace/agents/bot/choose", request, CHOOSE_FUEL)'),
    (GUARD_PY, '                "legal": [legal.uci() for legal in board.legal_moves],'),
    ("backend/ace/policy/wasm.py", "FUEL = 50_000_000"),
    ("backend/ace/policy/wasm.py", "                self._store.set_fuel(fuel or self._fuel)"),
    ("backend/ace/engine.py", "BOT_SECONDS = 0.5"),
    ("backend/ace/engine.py", '        return {"UCI_LimitStrength": True, "UCI_Elo": elo}'),
    ("backend/ace/engine.py", '            return {"UCI_LimitStrength": False}'),
    ("backend/ace/bot/search.py", "DEPTHS = (1, 2, 3)"),
    ("backend/ace/bot/search.py", "CAPTURES = 6"),
    ("backend/ace/graph/bot.py", "STAND_IN_DEPTH = 2"),
    ("backend/ace/graph/bot.py", 'TOPICS = ("material", "checks", "captures", "attacks", "tactics")'),
    ("backend/ace/graph/bot.py", "        for _ in range(2):"),
    ("backend/ace/api/app.py", '@router.post("/bot/move")'),
    (CHESS_REGO, "package ace.lib.chess"),
    (CHESS_REGO, "attacked(board, sq, by) if count(attackers(board, sq, by)) > 0"),
    (CHESS_REGO, "\tnot attacked(next.board, king_square(next.board, pos.turn), next.turn)"),
    (BOT_REGO, "options := chess.legal(input.position)"),
    (BOT_REGO, "\tcount(chess.legal(option.after)) == 0"),
    (BOT_REGO, "move_legal if input.move in input.legal"),
    (BOT_REGO, "move_chosen if input.move in input.named"),
    (BOT_REGO, "reason_short if count(input.reason) <= data.config.limits.bot_reason_characters"),
    ("frontend/src/app/bot.ts", 'export const KINDS: readonly Kind[] = ["rules", "search", "stockfish", "model"];'),
    ("frontend/src/app/bot.ts", '  if (kind === "rules") return "ACE rules bot";'),
    ("frontend/src/app/bot.ts", '  if (kind === "search") return `ACE search bot, depth ${level}`;'),
    ("frontend/src/app/bot.ts", '  if (kind === "stockfish") return `Stockfish level ${level}`;'),
    ("frontend/src/app/App.tsx", 'const BOT_KEY = "ace.bot";'),
)
# backend/tests/test_bot.py
BOT_TEST_PY = "backend/tests/test_bot.py"
BOT_REFERENCE = "REFERENCE = {START: 20, KIWIPETE: 48, POSITION_3: 14, EN_PASSANT_PINNED: 6}"
BOT_SPECIAL = 9                       # positions that each test one rule
BOT_MUTANTS = (6, 6)                  # rules broken on purpose: by changing the data, by changing a line of the rules
BOT_TESTS = ("test_reference_positions_have_the_known_number_of_moves",
             "test_en_passant_that_exposes_the_king_is_refused", "test_special_moves_agree_with_python_chess",
             "test_every_position_of_played_games_agrees_with_python_chess",
             "test_the_policy_is_not_told_the_legal_moves", "test_a_broken_rule_is_caught",
             "test_a_decision_fits_its_limit_even_with_the_most_moves",
             "test_a_wrong_choice_by_the_policy_never_reaches_the_board",
             "test_search_bot_stands_in_after_two_failures", "test_model_plays_with_rule_found_facts_only")
# PLAN.md
PLAN_REQ18 = ("| 18 | A selectable bot opponent: by policy rules alone, by a shallow search, Stockfish at a level, or the "
              "chosen AI model | [ADR 19](docs/adr/0019-bot-opponent.md) | 15 |")
PLAN_PHASE15 = (True,) * 11                     # its boxes: all ticked since 2026.12.18
PLAN_PHASE15_TRIED = "Try it in a real browser: Chrome played the rules bot, the search bot and Stockfish"
PLAN_PHASE15_MODEL = ("Try the AI model as an opponent with a real provider: on 2026.12.18 models from Mammouth, "
                      "Groq and Anthropic each played as the opponent")
PLAN_STATUS_15 = "Phase 15 adds four bot opponents, each tried in a real game."     # in PLAN.md's Status line
PLAN_BOT_TESTING = ("- **The bot's chess:** the policy's legal moves are compared with python-chess's, and each rule is "
                    "broken on purpose to see that the comparison fails.")
README_BOT_CHECKED = "Every bot's move is checked by the bot's policy before it is played."
# policies/agents/bot.rego: its decisions, and the one that is no guard
BOT_DECISIONS = ("pre", "choose", "post")
BOT_CHOOSE = 'choose := {"moves": scored, "best": best}'
# PLAN.md, Architecture: the bot's line of the sketch and its row of the table
PLAN_BOT_PATH = ("   |- LangGraph: facts -> bot/pre -> the policy, Stockfish or the model chooses -> bot/post -> "
                 "the bot's move")
PLAN_BOT_ROW = ("Bot opponent", "Play menu", "None for the rules bot, the search bot and Stockfish. 1 per move for the AI "
                                             "model, or 2 after a reply that cannot be used")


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


def read_adr19(adrs):
    """ADR 19, every part, and the bot's policy, data, code and tests it describes."""
    a = adrs[19]
    records.expect("docs/adr: ADR 19", (a["n"], a["title"], a["status"], a["status_note"]), ADR19_EXPECTED)
    lines = records.read(ADR19).split("\n")
    secs, i = [], 0
    while not lines[i].startswith("## "):
        i += 1
    while i < len(lines):
        ln = lines[i]
        if re.fullmatch(r"#{2,3} .+", ln):
            secs.append((ln.lstrip("# "), {"p": [], "li": [], "flow": [], "tables": [], "code": []}))
        elif ln.startswith("```"):
            body, i = [], i + 1
            while lines[i] != "```":
                body.append(lines[i])
                i += 1
            secs[-1][1]["code"].append(tuple(body))
        elif ln.startswith("- "):
            secs[-1][1]["li"].append(records.plain(ln[2:]))
            secs[-1][1]["flow"].append(records.plain(ln[2:]))
        elif ln.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([records.plain(x.strip()) for x in lines[i].strip().strip("|").split("|")])
                i += 1
            secs[-1][1]["tables"].append((rows[0], rows[2:]))
            continue
        elif ln.strip():
            if ln[0] in " \t#>":
                raise records.RecordError(f"{ADR19}: a line this diagram cannot place: {ln!r}")
            secs[-1][1]["p"].append(records.plain(ln))
            secs[-1][1]["flow"].append(records.plain(ln))
        i += 1
    records.expect(f"{ADR19}: its sections, paragraphs, bullets, table rows and fenced blocks",
                   tuple((h, len(b["p"]), len(b["li"]), tuple(len(t[1]) for t in b["tables"]), len(b["code"]))
                         for h, b in secs), ADR19_SHAPE)
    SEC = dict(secs)
    out = {"adr": a, "S": SEC}
    records.expect(f"{ADR19}, One path: the sketch", SEC["One path for every bot move"]["code"][0], ADR19_PATH)
    numbers("\n".join(lines), ADR19, r"so the bundle grows from (\d+) entrypoints to (\d+)\.", ADR19_GROWS)
    # ADR 5 states how many entrypoints the bundle has; B4 compares that number with the Rego files and bundle.py
    t5 = records.read(ADR5)
    m5 = re.search(r"So the bundle has (\d+): thirteen agents with two each, chat's three and the bot's three\.", t5)
    if not m5:
        raise records.RecordError(f"{ADR5}: no sentence stating how many entrypoints the bundle has")
    records.expect(f"{ADR5}: the number of entrypoints it states the bundle has", int(m5.group(1)), ADR5_NOW)
    b5 = re.search(r"(\d+) before \[ADR 19\]\([^)]*\) added the bot, and (\d+) before \[ADR 22\]\([^)]*\) added "
                   r"the selected piece\.", t5)
    if not b5:
        raise records.RecordError(f"{ADR5}: no sentence stating the entrypoints before ADR 19 and before ADR 22")
    records.expect("ADR 19's 27 and 30 entrypoints against the numbers ADR 5 states, before ADR 19 and before ADR 22",
                   ADR19_GROWS, tuple(int(g) for g in b5.groups()))
    records.expect(f"{ADR5}, Decision: the words {ADR5_PACKAGES!r}", t5.count(ADR5_PACKAGES), 1)

    # ---- the data
    bot = json.loads(records.read("policies/config/data.json"))["bot"]
    records.expect("policies/config/data.json, bot: its keys", sorted(bot), BOT_DATA_KEYS)
    head, opp = SEC["The four opponents"]["tables"][0]
    records.expect(f"{ADR19}, The four opponents: the columns", head, ADR19_OPPONENTS_HEAD)
    records.expect(f"{ADR19}, The four opponents: names and levels", tuple((r[0], r[3]) for r in opp),
                   tuple((n, lv) for n, lv, *_ in BOT_OPPONENTS))
    records.expect("policies/config/data.json, bot.opponents",
                   tuple((k, v["levels"]) for k, v in bot["opponents"].items()),
                   tuple((k, lv) for _, _, k, lv, _ in BOT_OPPONENTS))
    records.expect("policies/config/data.json, bot.weights", tuple(bot["weights"].items()), BOT_WEIGHTS)
    records.expect("policies/config/data.json, bot.values", bot["values"], BOT_VALUES)
    records.expect("policies/config/data.json, bot.topics", bot["topics"], BOT_TOPICS)
    rays = []
    for k, piece in bot["pieces"].items():
        ranges = {ray["range"] for ray in piece["rays"]}
        if len(ranges) != 1:
            raise records.RecordError(f"policies/config/data.json, bot.pieces.{k}: rays of more than one range")
        modes = {}
        for ray in piece["rays"]:
            modes[ray["mode"]] = modes.get(ray["mode"], 0) + 1
        rays.append((k, len(piece["rays"]), ranges.pop(), modes))
    records.expect("policies/config/data.json, bot.pieces: the rays of each piece", tuple(rays), BOT_RAYS)
    head, ideas = SEC["A policy that chooses, and knows the moves"]["tables"][0]
    records.expect(f"{ADR19}, A policy that chooses: the table's columns", head,
                   ["Idea", "In `../chess`", "In the policy"])
    records.expect(f"{ADR19}, A policy that chooses: the ideas", tuple(r[0] for r in ideas), ADR19_IDEAS)

    # ---- the Rego and the code, by exact line
    src = {}
    for rel, line in BOT_LINES:
        src.setdefault(rel, records.read(rel).split("\n"))
        records.expect(f"{rel}: the line {line.strip()!r}", src[rel].count(line), 1)
    chess_rego = "\n".join(src[CHESS_REGO])
    rules = []
    for name in re.findall(r"^([a-z_]+)(?:\([^)]*\))? (?:if\b|:=|contains\b)", chess_rego, re.M):
        if name not in rules:
            rules.append(name)
    records.expect(f"{CHESS_REGO}: its rules", tuple(rules), CHESS_RULES)
    bot_rego = "\n".join(src[BOT_REGO])
    records.expect(f"{BOT_REGO}: what `counted` adds up",
                   tuple(re.findall(r'^\t\t"(\w+)": \w+\(option\),$', bot_rego, re.M)), BOT_COUNTED)
    records.expect("bot.rego's `counted` against the weights in data.json", sorted(BOT_COUNTED),
                   sorted(k for k, _ in BOT_WEIGHTS))
    records.expect(f"{BOT_REGO}: its package", re.findall(r"^package (\S+)$", bot_rego, re.M), ["ace.agents.bot"])
    records.expect(f"{BOT_REGO}: its decisions",
                   tuple(re.findall(r'^(\w+) := \{"(?:allow": \w+_allow, "reasons|moves": scored, "best)": ', bot_rego,
                                    re.M)), BOT_DECISIONS)
    records.expect(f"{BOT_REGO}: `{BOT_CHOOSE}`", src[BOT_REGO].count(BOT_CHOOSE), 1)
    records.expect(f"{BOT_REGO}: a rule choose_allow", "choose_allow" in bot_rego, False)
    out["needs"] = {}
    for d in ("pre", "post"):
        records.expect(f"{BOT_REGO}: `default {d}_allow := false`", bot_rego.count(f"default {d}_allow := false\n"), 1)
        m = re.search(rf"^{d}_allow if \{{\n(.*?)\n\}}", bot_rego, re.M | re.S)
        if not m:
            raise records.RecordError(f"{BOT_REGO}: no rule {d}_allow")
        out["needs"][d] = requirements(m.group(1))

    # ---- Stockfish's levels, three times
    head, levels = SEC["Stockfish, at a level"]["tables"][0]
    records.expect(f"{ADR19}, Stockfish: the table's first column", head[0], "Level")
    records.expect(f"{ADR19}, Stockfish: the levels",
                   tuple((int(r[0]), None if r[1] == ADR19_FULL else int(r[1])) for r in levels), BOT_ELO)
    for rel, opening, none in (("backend/ace/engine.py", "ELO: dict[int, int | None] = {", "None"),
                               ("frontend/src/app/bot.ts", "export const ELO: Record<number, number | null> = {",
                                "null")):
        m = re.search(r"^" + re.escape(opening) + r"\n(.*?)\n\};?$", records.read(rel), re.M | re.S)
        if not m:
            raise records.RecordError(f"{rel}: no ELO")
        records.expect(f"{rel}: ELO",
                       tuple((int(k), None if v == none else int(v))
                             for k, v in re.findall(r"^\s+(\d+): (\w+),$", m.group(1), re.M)), BOT_ELO)

    # ---- the tests, by name and by count; nothing is run
    tests = records.read(BOT_TEST_PY)
    for name in BOT_TESTS:
        if not re.search(rf"^(?:async )?def {name}\(", tests, re.M):
            raise records.RecordError(f"{BOT_TEST_PY}: no {name}")
    records.expect(f"{BOT_TEST_PY}: REFERENCE", tests.split("\n").count(BOT_REFERENCE), 1)
    m = re.search(r"^SPECIAL = \[\n(.*?)\n\]$", tests, re.M | re.S)
    records.expect(f"{BOT_TEST_PY}: SPECIAL", len(re.findall(r'^    "', m.group(1) if m else "", re.M)), BOT_SPECIAL)
    m = re.search(r"^MUTANTS = \{\n(.*?)\n\}$", tests, re.M | re.S)
    body = m.group(1) if m else ""
    records.expect(f"{BOT_TEST_PY}: MUTANTS, by a function that changes the data and by a changed line",
                   (len(re.findall(r'^    "[^"]+": _\w+,$', body, re.M)),
                    len(re.findall(r'^    "[^"]+": \(', body, re.M))), BOT_MUTANTS)

    # ---- the plan and the README
    plan = records.read("PLAN.md")
    for line in (PLAN_REQ18, PLAN_BOT_TESTING):
        if line not in plan.split("\n"):
            raise records.RecordError(f"PLAN.md: no longer has the line {line!r}")
    out["phase15"] = plan_items(plan, "### 15. Bot opponents")
    records.expect("PLAN.md, phase 15: its boxes", tuple(t for t, _ in out["phase15"]), PLAN_PHASE15)
    records.expect("PLAN.md, phase 15: the try in a browser and the try with real providers",
                   (out["phase15"][-2][1], out["phase15"][-1][1]), (PLAN_PHASE15_TRIED, PLAN_PHASE15_MODEL))
    status = [ln for ln in plan.split("\n") if ln.startswith("**Status:**")]
    records.expect("PLAN.md: its Status line says " + repr(PLAN_STATUS_15),
                   len(status) == 1 and PLAN_STATUS_15 in status[0], True)
    done = [ln for ln in section(plan, "PLAN.md", "### 15. Bot opponents") if ln.startswith("**Done when**")]
    records.expect("PLAN.md, phase 15: Done when", len(done), 1)
    out["done15"] = records.plain(done[0])
    arch = section(plan, "PLAN.md", "## Architecture")
    records.expect("PLAN.md, Architecture: the bot's path", arch.count(PLAN_BOT_PATH), 1)
    _, groups = records.md_table("PLAN.md", "## Architecture")
    records.expect("PLAN.md, Architecture: the bot's row", tuple(records.plain(x) for x in groups[-1]), PLAN_BOT_ROW)
    if README_BOT_CHECKED not in records.read("README.md"):
        raise records.RecordError(f"README.md: no longer says {README_BOT_CHECKED!r}")
    return out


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


def draw_adr19(c, X0, WW, y, a):
    """ADR 19, section by section, in its own words; the columns and sentences on the code are the diagram's own."""
    SEC = a["S"]
    G = 40

    def code_text(line):
        return "`" + re.sub(r" {2,}", lambda m: "\u00a0" * len(m.group()), line) + "`" if line else ""

    y = band(c, X0, y, "ADR 19. Play against a bot: by rule, by search, Stockfish at a level, or the chosen AI model",
             status=a["adr"]["status"].lower(), extra=a["adr"]["date"].replace("-", "."))
    y += c.para(X0, y, WW,
                "Every section of the record, read from the file, with its three tables and its sketch whole. **The "
                "columns and sentences marked as the code's, the data's or the tests' are the diagram's own**: what "
                "`policies/agents/bot.rego`, `policies/lib/chess.rego`, `policies/config/data.json`, the backend and "
                "`backend/tests/test_bot.py` say, each read when this is built. The diagram runs no policy, no "
                "engine, no test and no game. `../chess`, which the record follows, is another repository: the "
                "diagram does not read it.", 14.5, "muted") + 18
    p15 = a["phase15"]
    y += row_cards(c, X0, y, WW, G, [
        ("Context (ADR 19)", SEC["Context"]["flow"], "grey", {}),
        ("Decision (ADR 19)", SEC["Decision"]["p"] + [
            "PLAN.md, Requirements, row 18: \"" + PLAN_REQ18.split(" | ")[1] + "\", ADR 19, phase 15."], "violet",
         {"status": "built"}),
        (f"PLAN.md, phase 15: Bot opponents ({sum(t for t, _ in p15)} of {len(p15)} boxes ticked)",
         [("[[blue|ticked]] " if t else "[[red|open]] ") + records.plain(x) for t, x in p15] + [a["done15"]],
         "teal", {"status": "tried"}),
    ]) + 12
    y += c.para(X0, y, WW,
                "**Built**: the boxes for the policy, the search, Stockfish's levels, the model, the two checks and "
                "the Play menu. **Tested**: \"" + records.plain(p15[2][1]) + "\"; PLAN.md, Testing: \""
                + PLAN_BOT_TESTING[2:].replace("**", "") + "\" **Tried**: \"" + PLAN_PHASE15_TRIED + "\", a run for "
                "real of three of the four; and \"" + PLAN_PHASE15_MODEL + "\", the fourth. Each is drawn tried for "
                "what its box says and no more: the boxes do not name the models, the levels or how the games "
                "went. PLAN.md's Status line: \"" + PLAN_STATUS_15 + "\" The automated tests still use a fake "
                "model.", 14, "muted") + 30

    # ---- the four opponents
    c.text(X0, y + 17, "The four opponents (ADR 19's table, whole; the last two columns are the diagram's own)", 17,
           "violet", bold=True)
    y += 36
    head, opp = SEC["The four opponents"]["tables"][0]
    orows = []
    for row, (_, _, kind, levels, tried) in zip(opp, BOT_OPPONENTS):
        own = f"`{kind}`: levels " + ", ".join(str(n) for n in levels)
        orows.append(row + [own, "[[green|Tried]]: " + tried + " (PLAN.md, phase 15)"])
    y += c.table(X0, y, [(head[0], 150, {"bold": True}), (head[1], 170), (head[2], 640), (head[3], 250),
                         (head[4], 220), ("In `data.json`, `bot.opponents`", 330),
                         ("Run for real?", WW - 1760)], orows, size=S, anchor="bot-opponents") + 14
    y += c.para(X0, y, WW, " ".join(SEC["The four opponents"]["p"]) + " (ADR 19, The four opponents, the sentences "
                "before and after its table.)", 14, "ink") + 34

    # ---- one path
    c.text(X0, y + 17, "One path for every bot move (ADR 19)", 17, "violet", bold=True)
    y += 36
    path = SEC["One path for every bot move"]
    needs = a["needs"]
    spec = [
        ("Facts", [path["li"][0]], "blue"),
        ("`bot/pre`", [path["li"][1], "`bot.rego`, read at build: `pre_allow` requires " + code_list(needs["pre"])
                       + "."], "violet"),
        ("Choose", [path["li"][2],
                    "`bot.rego`, read at build: `" + BOT_CHOOSE + "`, over `chess.legal(input.position)`. It has no "
                    "`choose_allow`: it answers with moves, not with yes or no."], "teal"),
        ("`bot/post`", [path["li"][3], "`bot.rego`, read at build: `post_allow` requires "
                        + code_list(needs["post"]) + "."], "violet"),
        ("The move is played", [path["li"][4]], "brown"),
    ]
    PG = 84
    pcw = (WW - 4 * PG) / 5
    ph = max(c.card(0, 0, pcw, t, b, draw=False, size=S) for t, b, _ in spec)
    for i, (t, b, acc) in enumerate(spec):
        c.card(X0 + i * (pcw + PG), y, pcw, t, b, accent=acc, h=ph, size=S)
        if i:
            c.arrow([(X0 + i * (pcw + PG) - PG, y + ph / 2), (X0 + i * (pcw + PG), y + ph / 2)], "violet")
    y += ph + 20
    y += row_cards(c, X0, y, WW, G, [
        ("ADR 19's sketch of the path, whole", [code_text(ln) for ln in ADR19_PATH if ln], "grey",
         {"bullets": False}),
        ("A fourteenth agent (ADR 19, One path for every bot move)", path["p"] + [
            f"Read at build: `bot.rego` defines {code_list(BOT_DECISIONS)}. ADR 5 states that the bundle has "
            f"{ADR5_NOW} entrypoints today: {ADR19_GROWS[0]} before ADR 19 added the bot, and {ADR19_GROWS[1]} before "
            "ADR 22 added the selected piece. " + linked(poster_link("B4"), "B4") + " counts them, from the Rego files "
            "and from the build script.",
            "PLAN.md, Architecture, has the same path, `" + PLAN_BOT_PATH.split("LangGraph: ")[1] + "`, and a row "
            "for the bot in its table: \"" + PLAN_BOT_ROW[2] + "\"."], "violet", {"status": "built"}),
    ]) + 34

    # ---- a policy that chooses
    pol = SEC["A policy that chooses, and knows the moves"]
    c.text(X0, y + 17, "A policy that chooses, and knows the moves (ADR 19's table, whole; the last column is the "
           "diagram's own)", 17, "violet", bold=True)
    y += 36
    y += c.para(X0, y, WW, " ".join(pol["p"]), 14.5, "ink") + 14
    rays = {k: (n, rng, modes) for k, n, rng, modes in BOT_RAYS}
    own = [
        f"`data.json`, `bot.pieces`: a knight has {rays['n'][0]} rays of range {rays['n'][1]}, a rook "
        f"{rays['r'][0]} of range {rays['r'][1]}, and a pawn {rays['p'][0]}: {rays['p'][2]['move']} to move and "
        f"{rays['p'][2]['capture']} to capture.",
        "`chess.rego`: `paths`, `along`, `reach` and `stop` are there. The diagram did not read their bodies, or "
        "check that nothing recurses.",
        "`chess.rego`: one rule, `attacked(board, sq, by)`, over `attackers`.",
        "`chess.rego`: `legal(pos)` keeps a move when `not attacked(next.board, king_square(next.board, pos.turn), "
        "next.turn)`.",
        "`chess.rego`: `ray_moves`, `double_steps`, `en_passants` and `castles`, joined in `pseudo`.",
        "`bot.rego`: `mates(option)` requires `count(chess.legal(option.after)) == 0`.",
    ]
    head, ideas = pol["tables"][0]
    y += c.table(X0, y, [(head[0], 250, {"bold": True}), (head[1], 760), (head[2], 800),
                         ("In `policies/`, read at build", WW - 1810)],
                 [r + [o] for r, o in zip(ideas, own)], size=S, accent="violet", anchor="bot-chess") + 20
    LW = WW - 700 - G
    top = y
    yl = top + c.card(X0, top, LW, "What each move does, the weights, the order, ties (ADR 19)", pol["li"] + [
        f"`chess.rego` has {len(CHESS_RULES)} rules, read by name at build; `bot.rego`'s `counted` adds up "
        f"{len(BOT_COUNTED)} things for a move, the same {len(BOT_WEIGHTS)} names as the weights beside."], "violet",
        size=S, status="built")
    wx = X0 + LW + G
    yr = top + c.table(wx, top, [("What a move does (`bot.weights`)", 400, {"mono": True}), ("Weight", 300)],
                       [[k, f"{v:,}"] for k, v in BOT_WEIGHTS], size=S, accent="violet", anchor="bot-weights") + 12
    yr += c.para(wx, yr, 700, "`policies/config/data.json`, whole and in the file's order, read at build. "
                 "`bot.values`: " + ", ".join(f"`{k}` {v}" for k, v in BOT_VALUES.items()) + ". `material` is "
                 "counted only when a search gave a result.", 13.5, "muted")
    y = max(yl, yr) + 34

    # ---- two definitions
    two = SEC["Two definitions of a legal move, compared on every move"]
    y += row_cards(c, X0, y, WW, G, [
        ("Two definitions of a legal move, compared on every move (ADR 19)", two["flow"], "red",
         {"status": "tested"}),
        ("The tests and the code behind it, read by name at build (the diagram's own; nothing is run)", [
            f"`{BOT_TEST_PY}`: `{BOT_REFERENCE}`. The three counts the record states, and 6 for the en passant "
            "position.",
            f"`SPECIAL` has {BOT_SPECIAL} positions, \"each\" testing \"one rule\". `MUTANTS` has "
            f"{sum(BOT_MUTANTS)} broken rules: {BOT_MUTANTS[0]} change the data and {BOT_MUTANTS[1]} change a line "
            "of the rules, as the record says.",
            "Tests of these names are there: " + code_list(BOT_TESTS[:8]) + ". The diagram did not read what they "
            "assert, or count the played positions.",
            "`guard.py`, `choose`: the request is built from `rules.position(board)`, and a search's results if "
            "there are any; `after_bot` sends `[legal.uci() for legal in board.legal_moves]`, python-chess's list.",
            "`bot.rego`: `move_legal if input.move in input.legal`; `move_chosen if input.move in input.named`.",
        ], "teal", {}),
    ]) + 30

    # ---- the rules bot and the search bot
    y += row_cards(c, X0, y, WW, G, [
        ("The rules bot (ADR 19)", SEC["The rules bot"]["li"], "violet", {"status": "tried"}),
        ("The search bot (ADR 19)", SEC["The search bot"]["li"] + [
            "The code, read at build time: `DEPTHS = (1, 2, 3)` and `CAPTURES = 6` in `backend/ace/bot/search.py`. "
            "The diagram did not time a search."], "violet", {"status": "tried"}),
    ]) + 30

    # ---- Stockfish
    sf = SEC["Stockfish, at a level"]
    head, levels = sf["tables"][0]
    top = y
    c.text(X0, y + 17, "Stockfish, at a level (ADR 19's table, whole)", 17, "blue", bold=True)
    tw = 900
    yl = top + 36 + c.table(X0, top + 36, [(head[0], 110, {"bold": True}), (head[1], 400),
                                           ("`ELO` in `engine.py` and in `bot.ts`", tw - 510)],
                            [r + ["no limit: `None`, `null`" if e is None else f"`{e}`"]
                             for r, (_, e) in zip(levels, BOT_ELO)], size=S, accent="blue", anchor="bot-levels")
    yr = top + c.card(X0 + tw + G, top, WW - tw - G, "Stockfish, at a level: every line (ADR 19)", sf["li"] + [
        "The code, read at build time: `backend/ace/engine.py` sets `UCI_LimitStrength` and `UCI_Elo`, and "
        "`BOT_SECONDS = 0.5`; `bot.opponents.stockfish.levels` in `data.json` is 1 to 8. The diagram ran no "
        "engine."], "blue", size=S, status="tried")
    y = max(yl, yr) + 30

    # ---- the model, and the page
    y += row_cards(c, X0, y, WW, G, [
        ("The AI model (ADR 19)", SEC["The AI model"]["li"] + [
            "The code, read at build time: `backend/ace/graph/bot.py` asks the model in `for _ in range(2):`, "
            "has `STAND_IN_DEPTH = 2`, and gives it the topics " + code_list(BOT_TOPICS[1:]) + "; `data.json` has "
            "`limits.bot_reason_characters` 200.",
            "[[green|Tried]]: PLAN.md, phase 15, ticks \"" + PLAN_PHASE15_MODEL + "\". The box does not name the "
            "models or say how the games went, and the automated tests use a fake model."], "amber",
         {"status": "tried"}),
        ("On the page (ADR 19)", SEC["On the page"]["li"] + [
            "The code, read at build time: `frontend/src/app/bot.ts` lists the kinds as `rules`, `search`, "
            "`stockfish`, `model`, and names them \"ACE rules bot\", \"ACE search bot, depth …\" and \"Stockfish "
            "level …\"; `App.tsx` remembers the choice under `ace.bot`, which C1 draws.",
            "README.md, Play against a bot: \"" + README_BOT_CHECKED + "\""], "brown", {"status": "built"}),
    ]) + 30
    y += row_cards(c, X0, y, WW, G, [
        ("The API (ADR 19)", SEC["The API"]["p"] + [
            "The code, read at build time: `@router.post(\"/bot/move\")` in `backend/ace/api/app.py`, under the "
            "prefix `/api/v1`. B1 draws the backend."], "teal", {"status": "built"}),
        ("Logging (ADR 19)", SEC["Logging"]["p"] + [
            "The code, read at build time: `before_bot` and `after_bot` go through `_ask`, and `choose` logs its "
            "own lines. " + linked(poster_link("B6"), "B6") + " draws both, with ADR 17."], "teal", {"status": "built"}),
        ("Not included (ADR 19), and its amendment", SEC["Not included"]["li"] + SEC["Not included"]["p"] + [
            "The amendment is the record's last paragraph before its Consequences. " + linked(poster_link("B9"), "B9")
            + " draws ADR 21 and the pools; the hosted copy is tested with a pretend sign-in, and was deployed three times; no record says a bot was played on it."],
         "grey", {"dash": "6 4"}),
    ]) + 30
    y += row_cards(c, X0, y, WW, G, [
        ("Consequences (ADR 19)", SEC["Consequences"]["li"] + [
            "The code, read at build time: `FUEL = 50_000_000` in `backend/ace/policy/wasm.py`, and "
            "`CHOOSE_FUEL = 3_000_000_000` in `guard.py`, passed for `ace/agents/bot/choose` alone. "
            "`test_a_decision_fits_its_limit_even_with_the_most_moves` is there. The diagram measured nothing."],
         "violet", {}),
        ("Alternatives: considered, not chosen (ADR 19)", SEC["Alternatives"]["li"], "grey", {"dash": "2 3"}),
    ]) + 50
    return y


# ---------------------------------------------------------------------------------------------- the diagram
def build():
    adrs = {a["n"]: a for a in records.adrs()}
    a = read_adr19(adrs)

    c = Canvas(ID, "The bot opponent: four opponents, one path, a policy that knows chess",
               "Who the player can play against, and how a bot's move is made (ADR 19). Four opponents, weakest "
               "first: a rules bot, a search bot, Stockfish at a level, and the AI model chosen in Settings. "
               "**Whoever picks, the move takes one path: facts, a check before, the choice, a check after.** For "
               "the rules bot and the search bot the policy itself chooses: it holds the rules of chess as data and "
               "Rego rules, finds the legal moves, and ranks them. **python-chess stays the judge**: a move it does "
               "not list never reaches the board. The record is drawn in full, in its own words; the columns marked "
               "as the code's, the data's or the tests' are read when this is built.",
               W, "docs/adr/0019-bot-opponent.md (every section, bullet, table and the sketch); ADR 5, Decision (the "
               "number of packages) and Packaging (the numbers of entrypoints); PLAN.md, the Status line (one sentence), Requirements row 18, phase 15, Testing (The bot's chess), "
               "Architecture (the bot's path and row); README.md, Play against a bot (one sentence). Read as a "
               "check: policies/agents/bot.rego, policies/lib/chess.rego, policies/config/data.json (bot), "
               "backend/ace/policy/guard.py and wasm.py, engine.py, bot/search.py, graph/bot.py, api/app.py, "
               "backend/tests/test_bot.py (ten test names), frontend/src/app/bot.ts and App.tsx")
    X0, X1 = c.x0, c.x1
    WW = X1 - X0
    y = c.y

    y = status_strip(c, X0, X1, y, [
        ("ADR 19", a["adr"]["status"].lower(), a["adr"]["date"].replace("-", ".")),
        ("The bot's policy and its checks before and after a bot move (PLAN.md, phase 15)", "built", ""),
        ("The policy's legal moves against python-chess's (PLAN.md, Testing)", "tested", ""),
        ("Rules bot, search bot and Stockfish played in Chrome (PLAN.md, phase 15)", "tried", ""),
        ("Models from Mammouth, Groq and Anthropic as the opponent, 2026.12.18 (PLAN.md, phase 15)", "tried", ""),
    ])
    y += c.para(X0, y, WW,
                "**Accepted means decided.** What is built is what PLAN.md ticks; **tested** means the automated "
                "tests, which use a fake model; **tried** means run for real: PLAN.md, phase 15, says \""
                + PLAN_PHASE15_TRIED + "\", and \"" + PLAN_PHASE15_MODEL + "\". The diagram "
                "draws as tried only what those two boxes say; the tries are the plan's record. The diagram runs no "
                "policy, no engine, no test and no game. Until 2026.12.17 this record was drawn on "
                + linked(poster_link("B4"), "B4") + ", which still draws the bot's package and its three entrypoints. "
                "ADR 19 counts fourteen packages and 30 entrypoints, as they were when it was decided; ADR 5 has "
                f"counted fifteen and {ADR5_NOW} since ADR 22 added the selected piece's agent.", 14.5, "muted") + 30
    draw_adr19(c, X0, WW, y, a)
    return c

"""B4 — The policies: two check points, one bundle. ADR 5 drawn whole, with ADR 14's opening-name rule and ADR 10's
check on drawings; ADR 19 drawn whole, the bot opponents and the policy that chooses their moves; and ADR 17 drawn
whole, the console log in which every policy invocation appears.

Reads at build time, strictly (a mismatch raises and the build fails):
  docs/adr/0005-opa-policy-per-agent.md   every section: its paragraphs, bullets, the Checks table, the folder listing,
                                          the build command, and the entrypoint counts it states
  docs/adr/0014-optional-reference-cards.md  the bullets of "AI analysis, policies and chat"
  docs/adr/0010-marks-shared-with-chat.md    the entrypoint counts it states
  PLAN.md                                 phases 4, 5, 7 (the policy items), Testing (the policies line), Architecture
  policies/agents/*.rego                  the file names, each file's package and its decisions (pre, post, marks)
  policies/lib/common.rego                its rules, in the file's order
  policies/config/data.json               providers, tools, limits
  policies/cases/*.json, policies/tests/agents_test.rego   the counts of cases and tests
  backend/ace/policy/bundle.py            the three lines that make the entrypoint list
  docs/adr/0017-console-logging.md        every section: its paragraphs, bullets, both tables and the format line
  backend/ace/logs.py, api/logged.py, policy/guard.py, graph/analysis.py, graph/chat.py, __main__.py
                                          the constants and lines ADR 17 describes (LOG_CONSTANTS and the lists after it)

  docs/adr/0019-bot-opponent.md           every section: its paragraphs, bullets, three tables and the fenced sketch
  policies/agents/bot.rego, policies/lib/chess.rego, policies/config/data.json ("bot"), policies/cases/bot.json,
  backend/ace/policy/guard.py and wasm.py, engine.py, bot/search.py, graph/bot.py, api/app.py,
  backend/tests/test_bot.py, frontend/src/app/bot.ts and App.tsx
                                          the lines, constants and names ADR 19 describes (the literals after ADR19)

The point of the diagram: the entrypoint list the bundle is built with is derived twice (from the Rego files' own
decisions, and by bundle.py's rule over the file names), the two are compared, and their count is compared with
ENTRYPOINTS and with the number ADR 5 states."""
import ast
import json
import re

import records
from lib import Canvas, STATUS, text_width

ID, SLUG = "B4", "policies"
RECORDS = ("ADR-5", "ADR-17", "ADR-19")

W = 2800
S = 14

ADR5 = "docs/adr/0005-opa-policy-per-agent.md"
ADR10 = "docs/adr/0010-marks-shared-with-chat.md"
ADR14 = "docs/adr/0014-optional-reference-cards.md"
BUNDLE_PY = "backend/ace/policy/bundle.py"
COMMON = "policies/lib/common.rego"
ADR17 = "docs/adr/0017-console-logging.md"
LOGS_PY = "backend/ace/logs.py"
LOGGED_PY = "backend/ace/api/logged.py"
GUARD_PY = "backend/ace/policy/guard.py"

# ---------------------------------------------------------------------------------------------- what is expected
# (number, title, status, what follows the status) of the three records drawn, as docs/adr says on 2026.12.17
EXPECTED_ADRS = (
    (5, "Give every agent its own OPA policy, bundled and evaluated as Wasm", "Accepted", "2026-12-17"),
    (10, "Let the player and the tutor both draw on the board", "Accepted", "2026-12-17"),
    (14, "Add three optional cards for openings, tabiyas and endgames", "Accepted", "2026-12-17"),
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
    ("plans", ("pre", "post")),
    ("position", ("pre", "post")),
    ("strategies", ("pre", "post")),
    ("tabiya", ("pre", "post")),
    ("tactics", ("pre", "post")),
    ("time", ("pre", "post")),
)
ENTRYPOINTS = 30                      # 12 agents x 2, chat's 3 and the bot's 3
# "So the bundle has 30: …"; "lists all 30 entrypoints. There were 21 before ADR 14 added three agents, and 27
# before ADR 19 added the bot"
ADR5_COUNTS = (30, 30, 21, 27)
# the decisions of the two packages that have three, as bundle.py lists them
THREE = {"chat": ("pre", "post", "marks"), "bot": ("pre", "choose", "post")}
BOT_CHOOSE = 'choose := {"moves": scored, "best": best}'       # policies/agents/bot.rego: the decision that is no guard
ADR10_COUNTS = (20, 21)               # "The bundle grows from 20 entrypoints to 21"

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
    ("model_allowed", "ADR 5, Checks: is this provider and model allowed?"),
    ("only_own_facts", "ADR 5, Checks: are the agent's facts limited to its own?"),
    ("only_own_tools", "ADR 5, Checks: are the agent's tools limited to its own?"),
    ("pre_reasons", "ADR 5, Checks: each decision returns `allow` and a list of reasons"),
    ("lines_legal", "ADR 5, Checks: does every cited line of moves play legally from this position?"),
    ("moves_known", "ADR 5, Checks: is every move named in the text legal here, or stated by a fact?"),
    ("points_cited", "ADR 5, Checks: does each key point cite one of this agent's fact IDs?"),
    ("within_limits", "ADR 5, Checks: is the text within its length limits?"),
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
    ("agents/...", "eleven more agents, plus chat and the bot"),
    ("config/data.json", "allowed providers and models, length limits, the bot's weights and rays"),
    ("cases/agents.json", "allow and deny cases, shared by both test runs"),
    ("cases/chat.json", "the same for chat"),
    ("cases/bot.json", "the same for the bot, and the moves it must choose"),
    ("tests/agents_test.rego", "runs the cases with OPA"),
)
# how many bullets each section of ADR 5 has, and ADR 14's "AI analysis, policies and chat"
BULLETS = {"### Checks": 5, "### Packaging": 5, "### Evaluation": 4, "## Consequences": 12, "## Alternatives": 3}
ADR14_BULLETS = 5

# policies/config/data.json
PROVIDERS = ("anthropic", "custom", "gemini", "groq", "mammouth", "ollama", "openai", "openrouter")
TOOLS = {"chat": ["analyze_line"]}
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
    ("bot_reason_characters", 200, "ADR 19, The AI model: a reason of at most 200 characters"),
)
CASES = (32, 15, 31)                  # cases for every agent, for one agent, for chat
BOT_CASES = (("pre", 12), ("choose", 6), ("post", 9))      # policies/cases/bot.json, by the decision each case asks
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
PLAN_TESTING = ("- **Policies:** `opa test policies/`, with allow and deny cases for all fourteen policies. The same "
                "cases also run through the built Wasm bundle.")
PLAN_PATH = ("   |- LangGraph: facts -> pre-checks -> 3 group calls, or 4 with a Reference panel -> post-checks "
             "-> panels")
PHASE10_ITEM = (True, "Try all three cards with a real key: four analyses through Mammouth passed the policies and "
                      "read correctly")
# PLAN.md, Architecture: the group each panel is in
GROUPS = (
    ("MPT", ("material", "position", "time")),
    ("CCA", ("checks", "captures", "attacks")),
    ("TPS", ("tactics", "plans", "strategies")),
    ("Reference (optional)", ("opening", "tabiya", "endgame")),
    ("Chat", ("chat",)),
    ("Bot opponent", ("bot",)),              # its Panels cell is "Play menu"
)
PLAN_BOT_PATH = ("   |- LangGraph: facts -> bot/pre -> the policy, Stockfish or the model chooses -> bot/post -> "
                 "the bot's move")
PLAN_BOT_ROW = ("Bot opponent", "Play menu", "None for the rules bot, the search bot and Stockfish. 1 per move for the AI "
                                             "model, or 2 after a reply that cannot be used")
WORDS = {9: "nine", 12: "twelve", 13: "thirteen", 14: "fourteen"}

# ---- ADR 17 and the logging code
# ADR 18, "What changes in ADR 17", its last two sentences (the record is drawn whole on C1)
A18_CHANGES = ("That stays true of the page's own events. The page can now show the backend's log.")
ADR17_EXPECTED = (17, "Log to the console at five levels", "Accepted",
                  "2026-12-17). [ADR 18](0018-log-in-the-browser-console.md) lets the page show this log in the "
                  "browser's console")
ADR17_SECTIONS = ("Context", "Decision", "Consequences", "Alternatives")
# each part of ADR 17: (heading, its paragraphs, its bullets); tables and code fences are counted apart
ADR17_PARTS = (("## Context", 3, 0), ("## Decision", 1, 0), ("### Levels", 2, 0), ("### What is logged", 0, 4),
               ("### Format", 1, 0), ("### Keys", 2, 4), ("### Not included", 0, 3), ("## Consequences", 0, 7),
               ("## Alternatives", 0, 5))
ADR17_LEVELS_HEAD = ["Level", "Meaning", "Shown by default"]
ADR17_LOGGED_HEAD = ["Event", "`INFO`", "`DEBUG` adds", "`TRACE` adds"]
ADR17_EVENTS = ("A policy invocation", "A model call", "A request to the backend", "A call to Lichess", "The engine",
                "Saved results", "Chat", "Settings", "Start")
ADR17_FORMAT = "21:35:10 INFO    72311c ace.policy.guard: policy material/pre: allow (0.4 ms)"
# backend/ace/logs.py: its module-level constants, as written (LEVELS: name -> the expression it is given)
LOG_CONSTANTS = (
    ("TRACE", "5"),
    ("DEFAULT_LEVEL", "'INFO'"),
    ("LEVELS", "{'ERROR': logging.ERROR, 'WARNING': logging.WARNING, 'INFO': logging.INFO, 'DEBUG': logging.DEBUG, "
               "'TRACE': TRACE}"),
    ("FORMAT", "'%(asctime)s %(levelname)-7s %(request)s %(name)s: %(message)s'"),
    ("TIME_FORMAT", "'%H:%M:%S'"),
    ("MAX_SHOWN", "20000"),
    ("HIDDEN", "'[key hidden]'"),
    ("NO_REQUEST", "'-'"),
    ("KEPT_LINES", "200"), ("READER_LINES", "1000"), ("MAX_READERS", "4"), ("HEARTBEAT_SECONDS", "15"),   # ADR 18's; C1
)
LOG_LEVEL_NAMES = ("ERROR", "WARNING", "INFO", "DEBUG", "TRACE")     # ADR 17's Levels table and LEVELS, same order
LOG_SHOWN_BY_DEFAULT = ("Yes", "Yes", "Yes", "No", "No")             # ADR 17's column; INFO is DEFAULT_LEVEL
# lines of the code that ADR 17 describes: (file, the line, how many times the file has it)
LOG_LINES = (
    (LOGS_PY, 'logging.addLevelName(TRACE, "TRACE")', 1),
    (LOGS_PY, "    identifier = uuid.uuid4().hex[:6]", 1),
    (LOGS_PY, "    handler = logging.StreamHandler(sys.stderr)", 1),
    (LOGS_PY, "    root.setLevel(logging.WARNING)", 1),
    (LOGS_PY, '    logging.getLogger("ace").setLevel(level)', 1),
    (LOGS_PY, '    level, complaint = level_from(name if name is not None else os.environ.get("ACE_LOG_LEVEL"))', 1),
    (LOGGED_PY, 'PRIVATE = "/api/v1/settings"', 1),
    (LOGGED_PY, 'LOG_STREAM = "/api/v1/logs"', 1),                              # ADR 18's stream: its own request is DEBUG
    (LOGGED_PY, "        level = logging.INFO if path.startswith(API) and path != LOG_STREAM else logging.DEBUG", 1),
    (LOGGED_PY, "            if status >= 500:", 1),
    (LOGGED_PY, "            elif status in (403, 411, 413):", 1),
    (LOGGED_PY, "        show_body = logs.tracing(log) and path.startswith(API) and not path.startswith(PRIVATE)", 1),
    ("backend/ace/__main__.py", "    logs.setup()", 1),
    ("backend/ace/__main__.py", "        access_log=False,", 1),
)
# guard.py: the methods that ask a policy, each through `_ask`; and every log call inside `_ask`, in order
GUARD_ASKS = ("before", "after", "after_chat", "drawing", "before_bot", "after_bot")
# guard.py, `choose`: the bot's second decision is asked here and not through `_ask` (ADR 19); its log calls, in order
GUARD_CHOOSE_LOGS = (
    'log.debug("policy bot/choose asked: %s", logs.outline(request))',
    'logs.trace(log, "policy bot/choose input: %s", request)',
    'log.info("policy bot/choose: no answer, not asked: the bundle is not built")',
    'logs.trace(log, "policy bot/choose output: %s", answer)',
    'log.exception("policy bot/choose: no answer")',
    'log.info(',
)
GUARD_CHOOSE_INFO = '            "policy bot/choose: %d legal moves, best %s (%.1f ms)",'
GUARD_ASK_LOGS = (
    'log.debug("policy %s asked: %s", name, logs.outline(request))',
    'logs.trace(log, "policy %s input: %s", name, request)',
    'log.info("policy %s: deny, not asked: the bundle is not built", name)',
    'logs.trace(log, "policy %s output: %s", name, answer)',
    'log.exception("policy %s: deny, no decision", name)',
    'log.info("policy %s: allow (%.1f ms)", name, took)',
    'log.info("policy %s: deny (%.1f ms): %s", name, took, " ".join(decision.reasons))',
)
PLAN_REQ16 = ("| 16 | Console logging at levels from ERROR to TRACE, with every policy invocation and API call | "
              "[ADR 17](docs/adr/0017-console-logging.md) | 13 |")
PLAN_PHASE13 = 6                 # boxes of PLAN.md, phase 13, every one ticked
PLAN_LOGGING = ("- **Logging:** tests of what each level shows, and that a key is hidden at every level, in the console "
                "and in the stream to the page.")
LOG_TESTS = ("test_every_policy_invocation_is_logged_with_its_result", "test_a_denial_is_logged_with_its_reasons",
             "test_no_bundle_is_logged_as_a_denial", "test_policy_input_and_output_are_shown_at_trace_only")


# ---------------------------------------------------------------------------------------------- ADR 19, the bot opponents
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
    ("Not included", 0, 5, (), 0),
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
    ("Rules bot", "None", "rules", [0], True),
    ("Search bot", "Depth 1, 2 or 3 half-moves", "search", [1, 2, 3], True),
    ("Stockfish", "1 to 8", "stockfish", [1, 2, 3, 4, 5, 6, 7, 8], True),
    ("AI model", "None", "model", [0], False),
)
ADR19_IDEAS = ("Movement is data", "Nothing recurses", "One definition of attack", "Legal means safe afterwards",
               "Special moves are separate sets", "A forced outcome is a property of the position")
ADR19_GROWS = (27, 30)                # "so the bundle grows from 27 entrypoints to 30"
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
PLAN_PHASE15 = (True,) * 10 + (False,)          # its boxes: the last, the model with a real provider, is open
PLAN_PHASE15_TRIED = "Try it in a real browser: Chrome played the rules bot, the search bot and Stockfish"
PLAN_PHASE15_OPEN = "Try the AI model as an opponent with a real provider"
PLAN_BOT_TESTING = ("- **The bot's chess:** the policy's legal moves are compared with python-chess's, and each rule is "
                    "broken on purpose to see that the comparison fails.")
README_BOT_CHECKED = "Every bot's move is checked by the bot's policy before it is played."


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
    records.expect("docs/adr: ADR 5, 10 and 14",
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
    r["command"] = fence(t5, ADR5, "### Packaging", "bash")
    after = [ln for ln in section(t5, ADR5, "### Packaging") if ln.startswith("The real build script")]
    records.expect(f"{ADR5}: the sentence under the build command", len(after), 1)
    r["after_command"] = records.plain(after[0])
    numbers(t5, ADR5, r"So the bundle has (\d+): twelve agents with two each, chat's three and the bot's three\."
            r"[\s\S]*lists all (\d+) entrypoints\. There were (\d+) before \[ADR 14\]\([^)]*\) added three agents, "
            r"and (\d+) before \[ADR 19\]\([^)]*\) added the bot\.", ADR5_COUNTS)
    records.expect(f"{ADR5}: the number of entrypoints it states the bundle has", ADR5_COUNTS[:2],
                   (ENTRYPOINTS, ENTRYPOINTS))

    # ---- ADR 10 and ADR 14
    numbers(records.read(ADR10), ADR10, r"The bundle grows from (\d+) entrypoints to (\d+)\.", ADR10_COUNTS)
    r["adr14"] = bullets(records.read(ADR14), ADR14, "### AI analysis, policies and chat", ADR14_BULLETS)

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
    records.expect("policies/config/data.json: its keys", sorted(data), ["bot", "limits", "providers", "tools"])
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
    records.expect("PLAN.md, Testing: the policies line", section(plan, "PLAN.md", "## Testing").count(PLAN_TESTING), 1)
    records.expect("PLAN.md, Architecture: the path", section(plan, "PLAN.md", "## Architecture").count(PLAN_PATH), 1)
    head, rows = records.md_table("PLAN.md", "## Architecture")
    records.expect("PLAN.md, Architecture: the table's columns", head, ["Group", "Panels", "Model requests"])
    records.expect("PLAN.md, Architecture: the groups",
                   tuple((g, tuple(x.strip().lower() for x in p.split(","))
                          if g not in ("Chat", "Bot opponent") else (g.split()[0].lower(),))
                         for g, p, _ in rows), GROUPS)
    records.expect("PLAN.md, Architecture: the bot's row", tuple(records.plain(x) for x in rows[-1]), PLAN_BOT_ROW)
    records.expect("PLAN.md, Architecture: the bot's path",
                   section(plan, "PLAN.md", "## Architecture").count(PLAN_BOT_PATH), 1)
    records.expect("PLAN.md, Architecture: its panels against the policy files",
                   sorted(a for _, ps in GROUPS for a in ps), [a for a, _ in PACKAGES])
    r["a17"] = read_adr17(adrs)
    r["a19"] = read_adr19(adrs, r["packages"])
    return r


def read_adr19(adrs, packages):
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
    records.expect("ADR 19's 30 entrypoints against the bundle's", ADR19_GROWS[1], ENTRYPOINTS)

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
    out["needs"] = next(p["needs"] for p in packages if p["agent"] == "bot")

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
    records.expect("PLAN.md, phase 15: the try in a browser and the open box",
                   (out["phase15"][-2][1], out["phase15"][-1][1]), (PLAN_PHASE15_TRIED, PLAN_PHASE15_OPEN))
    done = [ln for ln in section(plan, "PLAN.md", "### 15. Bot opponents") if ln.startswith("**Done when**")]
    records.expect("PLAN.md, phase 15: Done when", len(done), 1)
    out["done15"] = records.plain(done[0])
    if README_BOT_CHECKED not in records.read("README.md"):
        raise records.RecordError(f"README.md: no longer says {README_BOT_CHECKED!r}")
    return out


def draw_adr19(c, X0, WW, y, a):
    """ADR 19, section by section, in its own words; the columns and sentences on the code are the diagram's own."""
    SEC = a["S"]
    G = 40

    def code_text(line):
        return "`" + re.sub(r" {2,}", lambda m: "\u00a0" * len(m.group()), line) + "`" if line else ""

    y = band(c, X0, y, "ADR 19, drawn whole: play against a bot, by rule, by search, Stockfish at a level, or the "
             "chosen AI model", status=a["adr"]["status"].lower())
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
         "amber", {"dash": "7 4"}),
    ]) + 12
    y += c.para(X0, y, WW,
                "**Built**: the boxes for the policy, the search, Stockfish's levels, the model, the two checks and "
                "the Play menu. **Tested**: \"" + records.plain(p15[2][1]) + "\"; PLAN.md, Testing: \""
                + PLAN_BOT_TESTING[2:].replace("**", "") + "\" **Tried**: \"" + PLAN_PHASE15_TRIED + "\", a run for "
                "real of three of the four, for what the box says and no more. **Untested**: the AI model as an "
                "opponent, whose box \"" + PLAN_PHASE15_OPEN + "\" is open; PLAN.md's Status line says it \"is tested "
                "with a fake model only\".", 14, "muted") + 30

    # ---- the four opponents
    c.text(X0, y + 17, "The four opponents (ADR 19's table, whole; the last two columns are the diagram's own)", 17,
           "violet", bold=True)
    y += 36
    head, opp = SEC["The four opponents"]["tables"][0]
    orows = []
    for row, (_, _, kind, levels, tried) in zip(opp, BOT_OPPONENTS):
        own = f"`{kind}`: levels " + ", ".join(str(n) for n in levels)
        ran = ("[[green|Tried]]: Chrome played it (PLAN.md, phase 15)" if tried else
               "[[amber|Untested]]: tested with a fake model only (PLAN.md, Status and phase 15)")
        orows.append(row + [own, ran] if tried else {"cells": row + [own, ran], "accent": "amber"})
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
            f"Counted at build: `bot.rego` defines {code_list(dict(PACKAGES)['bot'])}, and the bundle has "
            f"{ENTRYPOINTS} entrypoints (above, with ADR 5).",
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
            "[[amber|Untested]]: PLAN.md, phase 15, leaves \"" + PLAN_PHASE15_OPEN + "\" open, and its Open "
            "questions ask whether the model plays usable moves."], "amber",
         {"status": "tested", "status_extra": "with a fake model", "dash": "7 4"}),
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
            "own lines. ADR 17, below, draws both."], "teal", {"status": "built"}),
        ("Not included (ADR 19)", SEC["Not included"]["li"], "grey", {"dash": "6 4"}),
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


def read_adr17(adrs):
    """ADR 17, every part, and the logging code it describes."""
    a = adrs[17]
    records.expect("docs/adr: ADR 17", (a["n"], a["title"], a["status"], a["status_note"]), ADR17_EXPECTED)
    if A18_CHANGES not in records.read("docs/adr/0018-log-in-the-browser-console.md"):
        raise records.RecordError(f"ADR 18: no longer says {A18_CHANGES!r}")
    t = records.read(ADR17)
    records.expect(f"{ADR17}: its headings", tuple(ln for ln in t.split("\n") if ln.startswith("#"))[1:],
                   tuple(h for h, _, _ in ADR17_PARTS))
    out = {"adr": a, "paras": {}, "bullets": {}}
    for heading, n_paras, n_bullets in ADR17_PARTS:
        paras, bl, fenced = [], [], False
        for ln in section(t, ADR17, heading):
            if ln.startswith("```"):
                fenced = not fenced
            elif fenced or not ln.strip() or ln.startswith("|"):
                continue
            elif ln.startswith("- "):
                bl.append(records.plain(ln[2:]))
            else:
                paras.append(records.plain(ln))
        records.expect(f"{ADR17}, {heading}: its paragraphs and bullets", (len(paras), len(bl)), (n_paras, n_bullets))
        out["paras"][heading], out["bullets"][heading] = paras, bl
    head, levels = records.md_table(ADR17, "### Levels")
    records.expect(f"{ADR17}, Levels: the table's columns", head, ADR17_LEVELS_HEAD)
    records.expect(f"{ADR17}, Levels: the levels, in order", tuple(r[0] for r in levels),
                   tuple(f"`{n}`" for n in LOG_LEVEL_NAMES))
    records.expect(f"{ADR17}, Levels: shown by default", tuple(r[2] for r in levels), LOG_SHOWN_BY_DEFAULT)
    head, logged = records.md_table(ADR17, "### What is logged")
    records.expect(f"{ADR17}, What is logged: the table's columns", head, ADR17_LOGGED_HEAD)
    records.expect(f"{ADR17}, What is logged: the events", tuple(r[0] for r in logged), ADR17_EVENTS)
    out["levels"] = [[records.plain(x) for x in r] for r in levels]
    out["logged"] = [[records.plain(x) for x in r] for r in logged]
    records.expect(f"{ADR17}, Format: the line", tuple(fence(t, ADR17, "### Format", "text")), (ADR17_FORMAT,))
    if ADR17_FORMAT not in records.read("README.md").split("\n"):
        raise records.RecordError("README.md, Read the log: no longer shows ADR 17's line")

    # ---- the code
    tree = ast.parse(records.read(LOGS_PY))
    consts = tuple((n.targets[0].id, ast.unparse(n.value)) for n in tree.body
                   if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name) and n.targets[0].id.isupper())
    records.expect(f"{LOGS_PY}: its constants", consts, LOG_CONSTANTS)
    records.expect(f"{LOGS_PY}: the names in LEVELS",
                   tuple(ast.literal_eval(k) for k in ast.parse(dict(consts)["LEVELS"], mode="eval").body.keys),
                   LOG_LEVEL_NAMES)
    for rel, line, n in LOG_LINES:
        records.expect(f"{rel}: the line {line.strip()!r}", records.read(rel).split("\n").count(line), n)
    guard = records.read(GUARD_PY).split("\n")
    start = guard.index("    def _ask(self, agent: str, check: str, request: dict[str, Any]) -> Decision:")
    end = next(i for i in range(start + 1, len(guard)) if guard[i] and not guard[i].startswith("    "))
    records.expect(f"{GUARD_PY}: the log calls of _ask, in order",
                   tuple(ln.strip() for ln in guard[start:end] if ln.strip().startswith(("log.", "logs.trace("))),
                   GUARD_ASK_LOGS)
    records.expect(f"{GUARD_PY}: lines that log a policy decision outside _ask",
                   [ln.strip() for ln in guard[:start] + guard[end:] if re.search(r"log\w*\.\w+\(.*policy %s", ln)], [])
    cs = next(i for i, ln in enumerate(guard) if ln.startswith("    def choose("))
    ce = next(i for i in range(cs + 1, len(guard)) if guard[i].startswith("    def "))
    records.expect(f"{GUARD_PY}: the log calls of choose, in order",
                   tuple(ln.strip() for ln in guard[cs:ce] if ln.strip().startswith(("log.", "logs.trace("))),
                   GUARD_CHOOSE_LOGS)
    records.expect(f"{GUARD_PY}: the line {GUARD_CHOOSE_INFO.strip()!r}", guard[cs:ce].count(GUARD_CHOOSE_INFO), 1)
    records.expect(f"{GUARD_PY}: lines outside _ask and choose with a message that starts `policy `",
                   [ln.strip() for ln in guard[:cs] + guard[ce:start] + guard[end:] if '"policy ' in ln], [])
    records.expect(f"{GUARD_PY}: the methods that return self._ask(...)",
                   tuple(m for m in GUARD_ASKS
                         if re.search(rf"    def {m}\((?:.|\n)*?\n        return self\._ask\(", "\n".join(guard[:start]))),
                   GUARD_ASKS)
    records.expect(f"{GUARD_PY}: its calls of self._ask", "\n".join(guard).count("self._ask("), len(GUARD_ASKS))
    for rel in ("backend/ace/graph/analysis.py", "backend/ace/graph/chat.py"):
        records.expect(f"{rel}: log lines that say a policy blocked something",
                       [ln.strip() for ln in records.read(rel).split("\n")
                        if re.search(r"\blog\.\w+\(", ln) and re.search(r"[Bb]locked|policy", ln)], [])
    tests = records.read("backend/tests/test_logs.py")
    for name in LOG_TESTS:
        if not re.search(rf"^def {name}\(", tests, re.M):
            raise records.RecordError(f"backend/tests/test_logs.py: no {name}")

    # ---- the plan
    plan = records.read("PLAN.md")
    for line in (PLAN_REQ16, PLAN_LOGGING):
        if line not in plan.split("\n"):
            raise records.RecordError(f"PLAN.md: no longer has the line {line!r}")
    out["phase13"] = plan_items(plan, "### 13. Console logging")
    records.expect("PLAN.md, phase 13: its boxes, every one ticked",
                   (len(out["phase13"]), all(t for t, _ in out["phase13"])), (PLAN_PHASE13, True))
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
               "not, is a line on the backend's console (ADR 17, drawn whole at the end). **One policy chooses**: the "
               "bot opponent's (ADR 19, drawn whole before ADR 17).",
               W, "ADR 5, every section (Context, Decision, Checks and its table, Packaging with its folder listing "
               "and build command, Evaluation, Consequences, Alternatives, Trial result); ADR 14, AI analysis, "
               "policies and chat; ADR 10, Policy, How chat draws and Consequences; PLAN.md, Architecture, phases 4, "
               "5, 7 and 10, Testing. Read as a check: policies/agents/*.rego, policies/lib/common.rego, "
               "policies/config/data.json, policies/cases/agents.json and chat.json, policies/tests/agents_test.rego, "
               "backend/ace/policy/bundle.py. ADR 17, every section; PLAN.md, Requirements row 16, phase 13, Testing "
               "(Logging); README.md, Read the log (its sample line). Read as a check: backend/ace/logs.py, "
               "api/logged.py, policy/guard.py, graph/analysis.py, graph/chat.py, __main__.py, "
               "backend/tests/test_logs.py (four test names). ADR 19, every section; PLAN.md, Requirements row 18, "
               "phase 15, Testing (The bot's chess); README.md, Play against a bot (one sentence). Read as a check: "
               "policies/agents/bot.rego, policies/lib/chess.rego, policies/config/data.json (bot), "
               "policies/cases/bot.json, backend/ace/policy/guard.py and wasm.py, engine.py, bot/search.py, "
               "graph/bot.py, api/app.py, backend/tests/test_bot.py (ten test names), frontend/src/app/bot.ts and "
               "App.tsx")
    X0, X1 = c.x0, c.x1
    WW = X1 - X0
    y = c.y

    # ================================================================================== status strip
    a17 = r["a17"]
    items = [(f"ADR {a['n']}", a["status"].lower(), "") for a in r["adrs"] + [a17["adr"], r["a19"]["adr"]]]
    items += [
        ("Build script, Wasm adapter, shared library, checks before and after (PLAN.md, phase 4)", "built", ""),
        ("Chat policy (PLAN.md, phase 5)", "built", ""),
        ("Check on drawings (PLAN.md, phase 7)", "built", ""),
        (f"{n_files} policy files in `policies/agents`", "built", ""),
        ("Allow and deny cases, with OPA and through the Wasm bundle (PLAN.md, Testing)", "tested", ""),
        ("The three Reference cards with a real key, four analyses through Mammouth (PLAN.md, phase 10)", "tried", ""),
        ("`build/bundle.tar.gz`", ("A build output, not committed · ADR 5", "grey", "2 3"), ""),
        ("Every policy invocation logged with its result (PLAN.md, phase 13)", "built", ""),
        ("What each level shows; a key hidden at every level (PLAN.md, Testing)", "tested", ""),
        ("The bot's policy and its checks before and after a bot move (PLAN.md, phase 15)", "built", ""),
        ("The policy's legal moves against python-chess's (PLAN.md, Testing)", "tested", ""),
        ("Rules bot, search bot and Stockfish played in Chrome (PLAN.md, phase 15)", "tried", ""),
        ("The AI model as an opponent (PLAN.md, phase 15)", "untested", ""),
    ]
    y = status_strip(c, X0, X1, y, items)
    y += c.para(X0, y, WW,
                "**Accepted means decided.** What is built is what PLAN.md ticks; **tested** means the automated "
                "tests, which use a fake model; **tried** means run for real: PLAN.md, phase 10 says of the "
                "three Reference cards that \"four analyses through Mammouth passed the policies and read correctly\". "
                "ADR 5's own trial was of a small bundle with one agent policy, not "
                f"of these {WORDS[n_files]}. No record says the log in the terminal (ADR 17) was read on a real run, so "
                "it is drawn built and tested, not tried. PLAN.md, phase 14, records a try of the same lines in a "
                "browser's console (ADR 18), which C1 draws. PLAN.md, phase 15, says \"" + PLAN_PHASE15_TRIED
                + "\"; the AI model as an opponent has been tested with a fake model only (ADR 19).", 14.5, "muted") + 30

    # ================================================================================== the record's opening
    y = band(c, X0, y, "The record: context and decision (ADR 5)", status="accepted")
    y += row_cards(c, X0, y, WW, 40, [
        ("Context (ADR 5)", [r["context"]], "blue", {"bullets": False}),
        ("Decision (ADR 5)", [r["decision"]], "violet", {"bullets": False}),
        ("What the folder holds today (the diagram's own count, read at build)",
         [f"**{n_files} files** in `policies/agents`: {WORDS[n_agents]} agents plus chat and the bot, one package "
          "each, and two shared libraries, `common.rego` and `chess.rego`.",
          f"ADR 5's Decision counts the same {WORDS[n_files]}: the nine checklist agents, the three optional "
          "reference agents of ADR 14, chat, and the bot opponent of ADR 19.",
          "The bot's package and `chess.rego` are drawn with ADR 19, below ADR 5."], "grey", {}),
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
          "(ADR 5, Checks, the table's first two rows)"], "violet", {}),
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
    ])
    y = max(yl, yr) + 44

    # ================================================================================== packaging
    y = band(c, X0, y, "Packaging: from Rego files to one bundle (ADR 5, Packaging)")
    spec = [
        ("The `policies` folder",
         ["One Rego package per agent and a shared library (ADR 5, Decision).",
          "`config/data.json`: allowed providers and models, length limits (ADR 5, Packaging)."], "violet", {}),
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
        f"present: {len(CHESS_RULES)} rules, drawn with ADR 19, below",
        "present: package `ace.agents.captures`",
        f"{n_files - 1} more files: {WORDS[n_agents]} agents in all, plus `chat.rego` and `bot.rego`",
        f"present: {len(PROVIDERS)} providers, {len(LIMITS)} limits, the tools of {code_list(TOOLS)}; under `bot`, "
        f"{len(BOT_WEIGHTS)} weights and the rays of {len(BOT_RAYS)} pieces",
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
          f"**ADR 5**, Packaging: \"So the bundle has {ADR5_COUNTS[0]}: twelve agents with two each, chat's three "
          f"and the bot's three\" (a bullet), and \"There were {ADR5_COUNTS[2]} before ADR 14 added three agents, "
          f"and {ADR5_COUNTS[3]} before ADR 19 added the bot\" (under the command).",
          f"**ADR 10**, Consequences: \"The bundle grows from {ADR10_COUNTS[0]} entrypoints to {ADR10_COUNTS[1]}.\""],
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
            "chat": "ADR 5, Checks: its own rules. ADR 10: `marks_allow` requires ",
            "bot": "ADR 19: between the two checks, `choose` names the best moves. It is no guard: it has no "
                   "`choose_allow`. Drawn with ADR 19, below"}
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
                 "(`*`). **Tools**: `analyze_line` for chat, none for any other agent. **`bot`**: the opponents and "
                 "their levels, the topics, the weights, the values and rays of the pieces, the castling squares "
                 "(ADR 19, drawn below). **Limits**:", 13.5,
                 "ink") + 10
    drows = [[k, str(v), rec or "—"] for k, v, rec in LIMITS]
    yy += c.table(rxx, yy, [("Limit", 230, {"mono": True}), ("Value", 90), ("The record that states the number",
                                                                           rww - 320)], drows, size=13.5,
                  anchor="limits") + 12
    yy += c.para(rxx, yy, rww, "ADR 5 says the file holds \"allowed providers and models, length limits\"; a dash "
                 "means ADR 5, 10, 14 and 19 state no number.", 13.5, "muted") + 20
    yy = stack(c, rxx, yy, rww, [
        ("The cases and the two test runs",
         ["`opa test policies/`, with allow and deny cases for all fourteen policies. The same cases also run "
          "through the built Wasm bundle (PLAN.md, Testing).",
          "`opa test` uses OPA's own evaluator rather than Wasm, so the backend's tests run the same cases through "
          "the built bundle (ADR 5, Consequences).",
          f"Counted at build: {every} cases for every agent, {one} for one agent each, {chat} for chat: "
          f"{n_agents} × {every} + {one} + {chat}, and {judged} of the bot's {sum(n for _, n in BOT_CASES)} (those "
          f"that ask `pre` or `post`) = **{runs} runs**. The other {dict(BOT_CASES)['choose']} ask `choose`, and "
          "`test_the_bot_chooses_as_expected` runs them.",
          "PLAN.md, phase 4, done when: an illegal cited line is blocked with a reason, and removing the bundle "
          "blocks AI text while facts still show."], "teal", {"status": "tested"}),
    ])
    y = max(yl, yy) + 44

    # ================================================================================== the rest of the record
    y = band(c, X0, y, "Evaluation, consequences, alternatives and the trial (ADR 5): every line")
    LW = 900
    top = y
    yl = stack(c, X0, top, LW, [
        ("Evaluation (ADR 5)", r["### Evaluation"], "teal", {}),
        ("Alternatives (ADR 5)", r["## Alternatives"], "grey", {}),
        ("Trial result (ADR 5)", [r["trial"]], "green", {"bullets": False}),
    ])
    yr = top + c.table(X0 + LW + 40, top, [("#", 60, {"bold": True}), ("Consequence (ADR 5, Consequences)",
                                                                       WW - LW - 100)],
                       [[str(i), t] for i, t in enumerate(r["## Consequences"], 1)], size=S, anchor="consequences")
    y = max(yl, yr) + 44

    # ================================================================================== ADR 19
    y = draw_adr19(c, X0, WW, y, r["a19"])

    # ================================================================================== ADR 17
    P, B = a17["paras"], a17["bullets"]
    y = band(c, X0, y, "ADR 17, drawn whole: log to the console at five levels", status=a17["adr"]["status"].lower())
    y += c.para(X0, y, WW,
                "Every section of the record, read from the file, with its two tables whole. **The last column of the "
                "Levels table, and the two cards on the code, are the diagram's own**: what `backend/ace/logs.py`, "
                "`api/logged.py` and `policy/guard.py` say, read when this is built. The diagram runs nothing and "
                "reads no log.", 14.5, "muted") + 18
    y += row_cards(c, X0, y, WW, 40, [
        ("Context (ADR 17)", P["## Context"], "grey", {"bullets": False}),
        ("Decision (ADR 17)", P["## Decision"] + [
            "PLAN.md, Requirements, row 16: \"Console logging at levels from ERROR to TRACE, with every policy "
            "invocation and API call\", ADR 17, phase 13."], "teal", {"status": "built"}),
        (f"Where the plan builds and tests it (PLAN.md, phase 13: {PLAN_PHASE13} of {PLAN_PHASE13} boxes ticked)",
         ["✓ " + records.plain(text) for _, text in a17["phase13"]]
         + ["PLAN.md, Testing: \"" + PLAN_LOGGING[2:].replace("**", "") + "\""], "teal",
         {"status": "tested", "status_extra": "with a fake model", "bullets": False}),
    ]) + 30

    # the levels, the format and one invocation
    top = y
    TL = 1560
    levels_of = dict(ast.literal_eval(re.sub(r"(logging\.\w+|TRACE)(?=[,}])", r"'\1'", dict(LOG_CONSTANTS)["LEVELS"])))
    c.text(X0, top + 15, "Levels (ADR 17's table, whole; the last column is the diagram's own)", 15, "faint", bold=True)
    lrows = []
    for row in a17["levels"]:
        name = row[0].strip("`")
        own = f"`{levels_of[name]}`" + (", which is `5`" if name == "TRACE" else "") + (
            "; `DEFAULT_LEVEL`" if f"'{name}'" == dict(LOG_CONSTANTS)["DEFAULT_LEVEL"] else "")
        cells = row + [own]
        lrows.append(cells if row[2] == "Yes" else {"cells": cells, "accent": "amber"})
    hl = 28 + c.table(X0, top + 28, [("Level", 110, {"bold": True}), ("Meaning", TL - 110 - 170 - 330),
                                     ("Shown by default", 170), ("In `logs.py`, `LEVELS`", 330)], lrows, size=S,
                      anchor="adr17-levels")
    hl += 12 + c.para(X0, top + hl + 12, TL, "ADR 17, Levels, before the table: \"" + P["### Levels"][0]
                      + "\" After it: \"" + P["### Levels"][1] + "\" The tinted rows are the two not shown by "
                      "default.", 14, "muted")
    msg = [re.search(r'"([^"]*)"', ln).group(1) for ln in GUARD_ASK_LOGS]
    yr = stack(c, X0 + TL + 40, top, WW - TL - 40, [
        # the line's run of spaces is kept with no-break spaces: SVG text would draw it as one
        ("Format (ADR 17)", ["`" + re.sub(r" {2,}", lambda m: "\u00a0" * len(m.group()), ADR17_FORMAT) + "`",
                             P["### Format"][0],
                             "README.md, Read the log, shows the same line.",
                             "The code, read at build time: `FORMAT` is `" + dict(LOG_CONSTANTS)["FORMAT"].strip("'")
                             + "`; outside a request the ID is `" + dict(LOG_CONSTANTS)["NO_REQUEST"].strip("'")
                             + "`; an ID is `uuid.uuid4().hex[:6]`; the handler is `StreamHandler(sys.stderr)`."],
         "teal", {"bullets": False}),
        ("One policy invocation in the log: `_ask` in `guard.py` (the diagram's own, read at build time)", [
            f"`DEBUG`: `{msg[0]}`, with the outline of the input.",
            f"`TRACE`: `{msg[1]}`, and `{msg[3]}`.",
            f"`INFO`: `{msg[5]}`, or `{msg[6]}` with the reasons. With no bundle: `{msg[2]}`.",
            f"`ERROR`, with the traceback: `{msg[4]}`.",
            "The six methods that ask for a judgement (" + code_list(GUARD_ASKS) + ") each return `self._ask(…)`. "
            "**Since ADR 19** one more place logs a decision: `choose` asks `bot/choose` itself and logs the same "
            "way, with `policy bot/choose: %d legal moves, best %s (%.1f ms)` at `INFO`. No other line of "
            "`guard.py` logs a decision. `graph/analysis.py` and `graph/chat.py` have no log line about a policy (ADR 17, "
            "Consequences: two were removed).",
        ], "violet", {"status": "built"}),
    ])
    y = max(top + hl, yr) + 30

    c.text(X0, y + 15, "What is logged (ADR 17's table, whole)", 15, "faint", bold=True)
    y += 28
    y += c.table(X0, y, [("Event", 230, {"bold": True}), ("INFO", 780), ("DEBUG adds", 780),
                         ("TRACE adds", WW - 1790)], a17["logged"], size=S, anchor="adr17-logged") + 30

    y += row_cards(c, X0, y, WW, 40, [
        ("What is logged: the four points after the table (ADR 17)", B["### What is logged"] + [
            f"The diagram's own count: {WORDS[9]} panels, each with a check before and a check after, are "
            f"{9 * 2} decisions, as the first point says. `api/logged.py` has the statuses 403, 411 and 413, and 500 "
            "or more, as the third point says (read at build time)."], "teal", {}),
        ("Keys (ADR 17): four things enforce it", [P["### Keys"][0]] + B["### Keys"] + [
            P["### Keys"][1],
            "The code, read at build time: `PRIVATE` is `/api/v1/settings`; `HIDDEN` is `"
            + dict(LOG_CONSTANTS)["HIDDEN"].strip("'") + "`; the root logger is set to `WARNING` and only `ace` to the "
            "level chosen. B5 draws where a key goes and never goes."], "red", {}),
        ("Not included (ADR 17)", B["### Not included"] + [
            "**Since ADR 18:** ADR 17's status line says \"ADR 18 lets the page show this log in the browser's "
            "console\". ADR 18, What changes in ADR 17: \"" + A18_CHANGES + "\" C1 draws ADR 18 whole."],
         "grey", {"dash": "6 4"}),
    ]) + 30
    y += row_cards(c, X0, y, WW, 40, [
        ("Consequences (ADR 17)", B["## Consequences"] + [
            "The code, read at build time: `MAX_SHOWN` is `" + dict(LOG_CONSTANTS)["MAX_SHOWN"] + "`; `__main__.py` "
            "starts uvicorn with `access_log=False`."], "teal", {}),
        ("Alternatives (ADR 17)", B["## Alternatives"], "grey", {}),
    ]) + 30
    return c

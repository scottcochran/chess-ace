"""B5 — Providers and keys: where a model call goes, and what a key never touches. ADR 4 drawn whole.

Reads at build time, strictly (a mismatch raises and the build fails):
  docs/adr/0004-model-providers-and-keys.md  every section: Context, the Decision line, the presets table, the bullets
                                             of Keys and of Replies and limits, Consequences, Alternatives, Sources
  docs/adr/0003, 0005, 0006                  one sentence or table row each, checked to be there word for word
  README.md                                  "Add an API key" (its table and paragraphs), "Settings" (its table)
  PLAN.md                                    phases 3 and 6 (every item), Testing (the bullets' names; two are drawn),
                                             Open questions (the whole table), the status line
  backend/ace/providers/settings.py          with `ast`, never imported: the fields of every `Preset(...)`, the
                                             fields of what the page is sent, the environment names it reads
  backend/ace/providers/client.py            the two time limits, the retry setting, the words said at a limit
  backend/tests/*.py                         that the tests named here exist
  policies/config/data.json                  the provider ids the policy allows
  .gitignore                                 that `.env` and `*.key` are lines of it

It never opens `.env` or any `*.key` file: it reads only the lines of `.gitignore`."""
import ast
import json
import re

import records
from lib import Canvas, STATUS, linked, poster_link, text_width

ID, SLUG = "B5", "providers-and-keys"
RECORDS = ("ADR-4",)

W = 2800
S = 14

ADR4 = "docs/adr/0004-model-providers-and-keys.md"
SETTINGS_PY = "backend/ace/providers/settings.py"
CLIENT_PY = "backend/ace/providers/client.py"
DATA_JSON = "policies/config/data.json"

# ---------------------------------------------------------------------------------------------- what is expected
EXPECTED_ADR = (4, "Default to Mammouth, with Groq as the free option", "Accepted", "2026-12-17")

# ADR 4's presets table, whole
ADR4_HEAD = ["Preset", "Starting model", "Key"]
ADR4_PRESETS = (
    ("Mammouth (default)", "`gpt-6-luna`", "Required, paid"),
    ("Groq", "`openai/gpt-oss-120b`", "Required, free"),
    ("Ollama", "`gpt-oss:20b`", "None, runs locally"),
    ("OpenRouter, Gemini, OpenAI, Anthropic", "Chosen in settings", "Required"),
    ("Custom OpenAI-compatible URL", "Chosen in settings", "Depends on the service"),
)
# which row of ADR 4's table speaks of each preset id (the diagram's own reading of the grouped row)
ADR4_ROW = {"mammouth": 0, "groq": 1, "ollama": 2, "openrouter": 3, "gemini": 3, "openai": 3, "anthropic": 3,
            "custom": 4}

# README.md, "Add an API key": the table, whole
README_HEAD = ["Provider", "Key in `.env`", "Cost"]
README_PROVIDERS = (
    ("Mammouth (default)", "`MAMMOUTH_API_KEY`", "Paid"),
    ("Groq", "`GROQ_API_KEY`", "Free plan"),
    ("Ollama", "None", "Free, runs on this computer"),
    ("OpenRouter", "`OPENROUTER_API_KEY`", "Paid, with some free models"),
    ("Gemini", "`GEMINI_API_KEY`", "Paid, with a free tier for some models"),
    ("OpenAI", "`OPENAI_API_KEY`", "Paid"),
    ("Anthropic", "`ANTHROPIC_API_KEY`", "Paid"),
    ("Custom address", "`ACE_CUSTOM_KEY` with `ACE_CUSTOM_URL`, if it needs one", "Depends on the service"),
)

# README.md, "Settings": the table, whole
SETTINGS_HEAD = ["Variable", "Meaning"]
SETTINGS_ROWS = 11
SETTINGS_OF_PROVIDERS = "`ACE_PROVIDER`, `ACE_MODEL`"      # the one row that is about providers

# backend/ace/providers/settings.py: the fields of `Preset`, and every `Preset(...)` of `PRESETS`, in the file's order
PRESET_FIELDS = ("id", "name", "base_url", "model", "models_url", "key_name", "key_url", "key_needed", "cost",
                 "responses_api", "can_forbid_tools")
PRESET_DEFAULTS = {"base_url": "", "model": "", "models_url": "", "key_name": "", "key_url": "", "key_needed": True,
                   "cost": "paid", "responses_api": False, "can_forbid_tools": True}
# (id, name, base_url, model, key_name, key_needed, cost, responses_api, can_forbid_tools)
CODE_PRESETS = (
    ("mammouth", "Mammouth", "https://api.mammouth.ai/v1", "gpt-6-luna", "MAMMOUTH_API_KEY", True, "paid", False,
     True),
    ("groq", "Groq", "https://api.groq.com/openai/v1", "openai/gpt-oss-120b", "GROQ_API_KEY", True, "free plan",
     False, True),
    ("ollama", "Ollama", "http://127.0.0.1:11434/v1", "gpt-oss:20b", "", False, "on this computer", False, False),
    ("openrouter", "OpenRouter", "https://openrouter.ai/api/v1", "", "OPENROUTER_API_KEY", True, "paid", False, True),
    ("gemini", "Gemini", "https://generativelanguage.googleapis.com/v1beta/openai", "", "GEMINI_API_KEY", True,
     "paid", False, True),
    ("openai", "OpenAI", "https://api.openai.com/v1", "", "OPENAI_API_KEY", True, "paid", True, True),
    ("anthropic", "Anthropic", "https://api.anthropic.com/v1", "", "ANTHROPIC_API_KEY", True, "paid", False, True),
    ("custom", "Custom address", "", "", "ACE_CUSTOM_KEY", False, "any service", False, True),
)
# what the page is sent (settings.py): the fields of `SettingsView` and of each `ProviderStatus` in it
VIEW_FIELDS = ("provider", "model", "ready", "custom_url", "providers")
STATUS_FIELDS = ("id", "name", "default_model", "key_url", "key_name", "key_needed", "models_url", "cost", "key_from")
CONNECTION_FIELDS = (("preset", "Preset"), ("model", "str"), ("key", "SecretStr"))
ENV_NAMES = ("ACE_CUSTOM_URL", "ACE_MODEL", "ACE_OLLAMA_URL", "ACE_PROVIDER")          # besides each preset's key_name
ENV_ORDER = "            env = {**stored, **os.environ}"             # the shell's value wins over `.env`'s
DEFAULT_LINE = '        wanted = env.get("ACE_PROVIDER", "mammouth")'

# backend/ace/providers/client.py
TIME_LIMITS = (90, 600)                                             # TIMEOUT_SECONDS, LOCAL_TIMEOUT_SECONDS
CLIENT_LINES = (
    "            max_retries=0,",
    "            timeout=LOCAL_TIMEOUT_SECONDS if self._local else TIMEOUT_SECONDS,",
    "            use_responses_api=connection.preset.responses_api,",
    '        if connection.preset.id != "openai":',
    "            client.organization = client.project = None",
    "            except openai.BadRequestError:",
    '            wait = error.response.headers.get("retry-after", "")',
    '            when = f"Try again in {wait} s." if re.fullmatch(r"\\d{1,6}", wait) else "Try later."',
    '            return f"{name}\'s usage limit was reached. {when}"',
)

# policies/config/data.json: the providers the policy allows, and the models of each
POLICY_PROVIDERS = ("anthropic", "custom", "gemini", "groq", "mammouth", "ollama", "openai", "openrouter")
POLICY_MODELS = ["*"]
# ADR 4, Decision: its last paragraph, after the bullets of Replies and limits
A4_AMENDED = ("**Amended by [ADR 21](0021-multi-user-cloud-deployment.md):** on a hosted copy each signed-in user has "
              "their own provider, model and keys, held in memory under that user. Keys from the environment are not "
              "read there, and Ollama and the custom address are not offered.")
# ADR 21 (drawn whole on B9), Hosted mode: three rows of its table, each a line of the file
A21 = "docs/adr/0021-multi-user-cloud-deployment.md"
A21_ROWS = (
    "| Settings | Provider and model are kept for each user |",
    "| Keys | Each user types their own. A key is held in memory, under that user, and is gone when the backend "
    "restarts or the user's last session ends, by signing out or by running out. A session that runs out is noticed "
    "within a minute |",
    "| The operator's keys | Not read. If the environment holds a provider key, the backend logs a warning that "
    "names it and ignores it |",
    "| Custom address, Ollama | Not offered, and refused if asked for |",
)
A21_APPLIED = (
    "was applied to an AWS account on 2026-12-19, the operator signed in through Cognito, and it was taken down the "
    "same day. It ran without its alarm, which the account's organisation refused.")
A21_NOT_DONE = "two people using it at once"                    # ADR 21, Consequences, Not yet done
# data.json, modes: the providers of each (ADR 21); and the lines of the code that hold the same
MODES = (("local", ("mammouth", "groq", "ollama", "openrouter", "gemini", "openai", "anthropic", "custom")),
         ("hosted", ("mammouth", "groq", "openrouter", "gemini", "openai", "anthropic")))
HOSTED_LINES = (
    (SETTINGS_PY, 'HOSTED_PROVIDERS = frozenset(PRESETS) - {"ollama", "custom"}'),
    (SETTINGS_PY, "        self._offered = set(PRESETS if offered is None else offered) & set(PRESETS)"),
    (SETTINGS_PY, '        self._provider = wanted if wanted in self._offered else "mammouth"'),
    (SETTINGS_PY, "                if p.id in self._offered"),
    ("backend/ace/api/app.py", "        state.users[user.id] = Settings({}, HOSTED_PROVIDERS)"),
    ("backend/ace/api/app.py", "        found = provider_keys(dict(os.environ))"),
)
HOSTED_TESTS = ("test_two_users_never_see_each_others_provider_model_or_key", "test_a_key_is_never_sent_back",
                "test_the_operators_keys_are_not_used", "test_signing_out_forgets_the_users_keys",
                "test_a_hosted_copy_offers_six_providers", "test_the_offered_providers_are_the_ones_the_policies_allow",
                "test_the_server_is_never_told_where_to_call")
PLAN_17 = "- [x] Each user's own provider, model and keys, in memory; the operator's keys are not read"
GITIGNORE = (".env", "*.key")

# the tests whose names say what this diagram draws (file, test)
TESTS = (
    ("backend/tests/test_analysis.py", "test_key_never_leaks"),
    ("backend/tests/test_analysis.py", "test_each_provider_gets_only_its_own_key"),
    ("backend/tests/test_analysis.py", "test_odd_keys_are_refused_without_repeating_them"),
    ("backend/tests/test_analysis.py", "test_key_from_screen_wins_and_can_be_removed"),
    ("backend/tests/test_settings.py", "test_every_provider_is_allowed_by_the_policies"),
    ("backend/tests/test_settings.py", "test_requests_go_to_the_chosen_provider_only"),
    ("backend/tests/test_settings.py", "test_a_typed_key_is_never_sent_to_another_address"),
    ("backend/tests/test_settings.py", "test_a_key_from_the_environment_stays_with_its_address"),
    ("backend/tests/test_settings.py", "test_unsafe_addresses_are_refused"),
    ("backend/tests/test_settings.py", "test_switching_to_ollama_needs_no_key"),
    ("backend/tests/test_settings.py", "test_ollama_is_not_given_a_tool_it_may_not_use"),
    ("backend/tests/test_settings.py", "test_openai_uses_the_responses_api"),
    ("backend/tests/test_settings.py", "test_a_model_on_this_computer_gets_one_call_at_a_time"),
)

# how many bullets each list of ADR 4 has, and the diagram's own short title for each
KEYS_TITLES = ("Where a key comes from", "Where a key never goes", "One key, one provider, one URL",
               "The custom URL and its key", "What only OpenAI gets")
LIMITS_TITLES = ("Every reply is validated", "Which API", "Ollama and the tool", "A model on this computer",
                 "At a limit")
CONSEQ_TITLES = ("A key before any AI text", "What a position costs", "JSON without a guarantee",
                 "Valid JSON, wrong statements", "Each user brings a key")
ALTERNATIVES = 3
SOURCES = 3

# PLAN.md
PHASE3 = ("### 3. Agents", 4)                    # heading, number of items; every one ticked
PHASE6 = ("### 6. Settings and polish", 4)
TESTING = ("Backend", "Policies", "The bot's chess", "Diagrams", "On GitHub", "The hosted mode", "The image", "Keys", "Logging", "Live check", "Browser")
OPEN_HEAD = ["Question", "Settle by"]
OPEN_QUESTIONS = (
    ("Do OpenRouter, Gemini and OpenAI work? They have been tested only with pretend replies. Groq, Anthropic and "
     "several Mammouth models were tried on 2026.12.18, and analysis, chat and the bot opponent worked with each",
     "When keys are available"),
    ("What are Groq's real free limits? Check the account's limits page", "When a key is available"),
    ("What does Lichess's fair play page say about tools like the bookmark? Someone has to read it in a browser",
     "Before using the bookmark"),
)

# the parts of the first open question that the table of presets quotes; each must be in it
OQ_PRETEND = "tested only with pretend replies"
OQ_TRIED = ("Groq, Anthropic and several Mammouth models were tried on 2026.12.18, and analysis, chat and the bot "
            "opponent worked with each")
# sentences quoted word for word; `said` fails the build when a record no longer holds one
R_ONLY = "Only Mammouth, Ollama, Groq and Anthropic have been tested with real models so far."
R_TYPED = "A key typed into Settings works too, but is forgotten when the backend restarts."
R_ENV = "Put it in a file called `.env` in this folder, which git ignores:"
R_CHOOSE = "Choose another provider under **Settings** in the app. No restart is needed."
R_NEEDS = "AI commentary needs a key."
R_COST = ("Analyzing a position makes three model requests, which cost about $0.002 in total with Mammouth's "
          "`gpt-6-luna`.")
R_FOURTH = "A Reference panel on show can add a fourth."
R_SAVED = "Results are saved, so returning to a position is free."
R_EVERY = ("**Analyze every position** does this for each new position you stay on, and is off whenever you open "
           "the page.")
R_CHAT = "A chat question makes one request, or two if it looks up a line, and is not saved."
R_OLLAMA1 = "With Ollama, pick a model that fits in memory with room to spare."
R_OLLAMA2 = ("On a Mac with 24 GB, `gpt-oss:20b` (13 GB) took about 90 seconds per position, while an 18 GB model "
             "ran out of memory.")
R_OLLAMA3 = "Small models also get more of their commentary blocked by the policies."
R_SETTINGS = ("These environment variables are optional. The backend answers only this machine's own page unless "
              "you change the first four. The first two are comma-separated lists.")
SETTINGS_OF_OLLAMA = "`ACE_OLLAMA_URL`"                       # the row ADR 20 added for the Ollama preset
OLLAMA_IGNORED = '                log.warning("ACE_OLLAMA_URL was ignored. %s", error.message)'
OLLAMA_REPLACES = '            preset = preset.model_copy(update={"base_url": self._ollama_url})'
OLLAMA_LOCAL = "        self._local = is_local(connection.preset.base_url) or connection.preset.id == OLLAMA"
A20_OLLAMA_AT = "http://127.0.0.1:11434"       # ADR 20, Context: "Its preset points at `http://127.0.0.1:11434`."
A20_OLLAMA = ("- **A new setting, `ACE_OLLAMA_URL`,** replaces the Ollama preset's address. In a container on a Mac or "
              "Windows it is `http://host.docker.internal:11434/v1`. It may use plain HTTP to another machine, which "
              "the page's custom address may not: this setting is the operator's, not the page's. A value that is "
              "not an address is ignored with a warning.",
              "- **Ollama is still treated as this computer's model** wherever it is reached: one call at a time and "
              "the longer time limit of ADR 4.")
P_STATUS = "phases 1 to 8 and 10 are built"
P_PHASE10 = ("- [x] Try all three cards with a real key: four analyses through Mammouth passed the policies and "
             "read correctly")
A3_API = "- All calls use the chat completions API, because not every provider offers OpenAI's Responses API."
A5_ROW = "| Before the call | Is this provider and model allowed? |"
A6_CACHE = "- The cache contains positions and commentary, never keys. Settings include a button to clear it."
P_REQ2 = "| 2 | API key and model provider support |"
P_REQ3 = "| 3 | Free model API by default. **Changed:** Mammouth is the default, and Groq is the free option |"
P_FAKE = "with a fake model, so tests cost nothing"
A17_KEYS = "No key is logged at any level."                 # ADR 17, Keys
A18_KEYS = "The stream carries the records the terminal prints."     # ADR 18, Keys and callers
LOG_LEVEL_READ = '    level, complaint = level_from(name if name is not None else os.environ.get("ACE_LOG_LEVEL"))'
URL_IGNORED = '                log.warning("ACE_CUSTOM_URL was ignored. %s", error.message)'

# Run with a real model? id -> (status, the records' words). README.md and PLAN.md, nothing else.
RUN = {
    "mammouth": ("tried", "README.md: named in \"" + R_ONLY + "\" PLAN.md, Open questions: \"" + OQ_TRIED
                          + "\"; phase 3: \"Test Mammouth with a real key\", ticked; phase 10: \"four "
                          "analyses through Mammouth\""),
    "groq": ("tried", "README.md: named in the same sentence. PLAN.md, Open questions: \"" + OQ_TRIED + "\""),
    "ollama": ("tried", "README.md: named in the same sentence; \"`gpt-oss:20b` (13 GB) took about 90 seconds per "
                        "position\". PLAN.md, phase 6, ticked: done when \"switching from Mammouth to Ollama works "
                        "without a restart\""),
    "openrouter": ("untested", "PLAN.md, Open questions: \"" + OQ_PRETEND + "\""),
    "gemini": ("untested", "PLAN.md, Open questions: \"" + OQ_PRETEND + "\""),
    "openai": ("untested", "PLAN.md, Open questions: \"" + OQ_PRETEND + "\""),
    "anthropic": ("tried", "README.md: named in the same sentence. PLAN.md, Open questions: \"" + OQ_TRIED + "\""),
    "custom": ("untested", "README.md's \"Only Mammouth, Ollama, Groq and Anthropic\" leaves it out. PLAN.md's Open questions does "
                           "not name it"),
}
RUN_ACCENT = {"tried": "green", "untested": "amber"}

# Where the records and the code word a provider differently: (id, what, the records, the code). Computed in
# `differences` and compared with this.
DIFFERENCES = (
    ("ollama", "cost", "README.md: Free, runs on this computer", "on this computer"),
    ("openrouter", "cost", "README.md: Paid, with some free models", "paid"),
    ("gemini", "cost", "README.md: Paid, with a free tier for some models", "paid"),
    ("custom", "name", "ADR 4: Custom OpenAI-compatible URL", "Custom address"),
    ("custom", "cost", "README.md: Depends on the service", "any service"),
)


# ---------------------------------------------------------------------------------------------- reading
def said(rel, sentence):
    """A sentence a record must still hold, word for word."""
    if sentence not in records.read(rel):
        raise records.RecordError(f"{rel}: no longer says {sentence!r}")
    return sentence


def bullets(lines):
    out = [ln[2:] for ln in lines if ln.startswith("- ")]
    rest = [ln for ln in lines if ln.strip() and not ln.startswith("- ")]
    return out, rest


def read_adr4():
    lines = records.read(ADR4).split("\n")
    heads = [i for i, ln in enumerate(lines) if ln.startswith("## ")]
    records.expect(f"{ADR4}: its sections", [lines[i] for i in heads],
                   ["## Context", "## Decision", "## Consequences", "## Alternatives", "## Sources"])
    sec = {lines[i]: lines[i + 1:j] for i, j in zip(heads, heads[1:] + [len(lines)])}
    context = [ln for ln in sec["## Context"] if ln.strip()]
    if len(context) != 1:
        raise records.RecordError(f"{ADR4}: Context is not one paragraph")
    dec = sec["## Decision"]
    for mark in ("**Keys**", "**Replies and limits**"):
        if dec.count(mark) != 1:
            raise records.RecordError(f"{ADR4}: Decision has no line {mark}")
    ik, il = dec.index("**Keys**"), dec.index("**Replies and limits**")
    lead = [ln for ln in dec[:ik] if ln.strip() and not ln.startswith("|")]
    if len(lead) != 1:
        raise records.RecordError(f"{ADR4}: Decision does not open with one paragraph and a table")
    keys, rest_k = bullets(dec[ik + 1:il])
    limits, rest_l = bullets(dec[il + 1:])
    conseq, rest_c = bullets(sec["## Consequences"])
    alts, rest_a = bullets(sec["## Alternatives"])
    srcs, rest_s = bullets(sec["## Sources"])
    records.expect(f"{ADR4}, Decision: what follows the bullets of Replies and limits", rest_l, [A4_AMENDED])
    if rest_k or rest_c or rest_a or rest_s:
        raise records.RecordError(f"{ADR4}: a section holds more than its bullets")
    records.expect(f"{ADR4}: bullets under Keys, Replies and limits, Consequences, Alternatives, Sources",
                   (len(keys), len(limits), len(conseq), len(alts), len(srcs)),
                   (len(KEYS_TITLES), len(LIMITS_TITLES), len(CONSEQ_TITLES), ALTERNATIVES, SOURCES))
    head, rows = records.md_table(ADR4, "## Decision")
    records.expect(f"{ADR4}: the presets table's columns", head, ADR4_HEAD)
    records.expect(f"{ADR4}: the presets table", tuple(tuple(r) for r in rows), ADR4_PRESETS)
    alt = []
    for a in alts:
        m = re.fullmatch(r"\*\*(.+?):\*\* (.+)", a)
        if not m:
            raise records.RecordError(f"{ADR4}: an alternative is not '**name:** reason'")
        alt.append((m.group(1), m.group(2)))
    return {"context": context[0], "lead": lead[0], "keys": keys, "limits": limits, "conseq": conseq,
            "amended": records.plain(A4_AMENDED),
            "alts": alt, "sources": [records.plain(s) for s in srcs]}


def read_code():
    tree = ast.parse(records.read(SETTINGS_PY))
    consts = {}
    classes = {}
    presets = None
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            if isinstance(node.value, ast.Constant):
                consts[name] = node.value.value
            if name == "PRESETS":
                presets = node.value
        if isinstance(node, ast.ClassDef):
            classes[node.name] = [n for n in node.body if isinstance(n, ast.AnnAssign)]
    for cls in ("Preset", "SettingsView", "ProviderStatus", "Connection"):
        if cls not in classes:
            raise records.RecordError(f"{SETTINGS_PY}: no class {cls}")
    records.expect(f"{SETTINGS_PY}: the fields of Preset", tuple(n.target.id for n in classes["Preset"]),
                   PRESET_FIELDS)
    defaults = {n.target.id: ast.literal_eval(n.value) for n in classes["Preset"] if n.value is not None}
    records.expect(f"{SETTINGS_PY}: the defaults of Preset", defaults, PRESET_DEFAULTS)
    if not (isinstance(presets, ast.DictComp) and len(presets.generators) == 1
            and isinstance(presets.generators[0].iter, ast.Tuple)):
        raise records.RecordError(f"{SETTINGS_PY}: PRESETS is not a dict made from one tuple of Preset(...)")
    found = []
    for call in presets.generators[0].iter.elts:
        if not (isinstance(call, ast.Call) and isinstance(call.func, ast.Name) and call.func.id == "Preset"
                and not call.args):
            raise records.RecordError(f"{SETTINGS_PY}: PRESETS holds something that is not Preset(name=value, ...)")
        kw = dict(defaults)
        for k in call.keywords:
            if isinstance(k.value, ast.Name) and k.value.id in consts:
                kw[k.arg] = consts[k.value.id]
            else:
                kw[k.arg] = ast.literal_eval(k.value)
        found.append((kw["id"], kw["name"], kw["base_url"], kw["model"], kw["key_name"], kw["key_needed"],
                      kw["cost"], kw["responses_api"], kw["can_forbid_tools"]))
    records.expect(f"{SETTINGS_PY}: PRESETS", tuple(found), CODE_PRESETS)
    records.expect(f"{SETTINGS_PY}: the fields of SettingsView", tuple(n.target.id for n in classes["SettingsView"]),
                   VIEW_FIELDS)
    records.expect(f"{SETTINGS_PY}: the fields of ProviderStatus",
                   tuple(n.target.id for n in classes["ProviderStatus"]), STATUS_FIELDS)
    records.expect(f"{SETTINGS_PY}: the fields of Connection",
                   tuple((n.target.id, ast.unparse(n.annotation)) for n in classes["Connection"]), CONNECTION_FIELDS)
    text = records.read(SETTINGS_PY)
    names = sorted(set(re.findall(r'env(?:\.get\(|\[)"([A-Z_]+)"', text)))
    records.expect(f"{SETTINGS_PY}: the environment names it reads by name", tuple(names), ENV_NAMES)
    for ln in (ENV_ORDER, DEFAULT_LINE, URL_IGNORED, OLLAMA_IGNORED, OLLAMA_REPLACES):
        if text.split("\n").count(ln) != 1:
            raise records.RecordError(f"{SETTINGS_PY}: no line {ln!r}")

    client = records.read(CLIENT_PY)
    if client.split("\n").count(OLLAMA_LOCAL) != 1:
        raise records.RecordError(f"{CLIENT_PY}: no line {OLLAMA_LOCAL!r}")
    a20 = records.read("docs/adr/0020-docker-image.md").split("\n")
    if f"- **Ollama.** Its preset points at `{A20_OLLAMA_AT}`." not in "\n".join(a20):
        raise records.RecordError(f"ADR 20, Context: no longer says the Ollama preset points at {A20_OLLAMA_AT}")
    for ln in A20_OLLAMA:
        if ln not in a20:
            raise records.RecordError(f"ADR 20: no longer has the line {ln!r}")
    m1 = re.findall(r"^TIMEOUT_SECONDS = (\d+)$", client, re.M)
    m2 = re.findall(r"^LOCAL_TIMEOUT_SECONDS = (\d+)$", client, re.M)
    if len(m1) != 1 or len(m2) != 1:
        raise records.RecordError(f"{CLIENT_PY}: its two time limits are not stated once each")
    records.expect(f"{CLIENT_PY}: the time limits", (int(m1[0]), int(m2[0])), TIME_LIMITS)
    for ln in CLIENT_LINES:
        if client.split("\n").count(ln) != 1:
            raise records.RecordError(f"{CLIENT_PY}: no line {ln!r}")

    for rel, test in TESTS:
        if len(re.findall(rf"^def {test}\(", records.read(rel), re.M)) != 1:
            raise records.RecordError(f"{rel}: no test {test}")

    data = json.loads(records.read(DATA_JSON))
    records.expect(f"{DATA_JSON}: providers", tuple(sorted(data["providers"])), POLICY_PROVIDERS)
    records.expect(f"{DATA_JSON}: providers, against the presets", tuple(sorted(data["providers"])),
                   tuple(sorted(p[0] for p in CODE_PRESETS)))
    for pid, v in data["providers"].items():
        records.expect(f"{DATA_JSON}: the models of {pid}", v, {"models": POLICY_MODELS})

    ignore = records.read(".gitignore").split("\n")
    records.expect(".gitignore: the lines that keep keys out of git", tuple(g for g in GITIGNORE if g in ignore),
                   GITIGNORE)


def differences(readme):
    """Where a record and the code word a provider differently. A starting model, a key's variable or whether a
    key is needed that differed would be a disagreement, and raises."""
    out = []
    for (pid, name, _, model, key_name, needed, cost, _, _), (rname, rkey, rcost) in zip(CODE_PRESETS, readme):
        aname, amodel, akey = ADR4_PRESETS[ADR4_ROW[pid]]
        records.expect(f"README.md and {SETTINGS_PY}: the name of {pid}", rname.replace(" (default)", ""), name)
        if name not in [n.strip() for n in aname.replace(" (default)", "").split(",")]:
            out.append((pid, "name", f"ADR 4: {aname}", name))
        records.expect(f"ADR 4 and {SETTINGS_PY}: the starting model of {pid}", amodel,
                       f"`{model}`" if model else "Chosen in settings")
        records.expect(f"README.md and {SETTINGS_PY}: the key variable of {pid}", rkey.split(" with ")[0],
                       f"`{key_name}`" if key_name else "None")
        records.expect(f"ADR 4 and {SETTINGS_PY}: whether {pid} needs a key", akey.startswith("Required"), needed)
        if rcost.lower() != cost:
            out.append((pid, "cost", f"README.md: {rcost}", cost))
    records.expect("the wording that differs between the records and the code", tuple(out), DIFFERENCES)
    records.expect("ADR 4 and README.md: which preset is the default",
                   ([a[0] for a in ADR4_PRESETS if "(default)" in a[0]], [r[0] for r in readme if "(default)" in r[0]]),
                   (["Mammouth (default)"], ["Mammouth (default)"]))
    return out


def phase(heading, n):
    lines = records.read("PLAN.md").split("\n")
    if lines.count(heading) != 1:
        raise records.RecordError(f"PLAN.md: no heading {heading!r}")
    body = []
    for ln in lines[lines.index(heading) + 1:]:
        if ln.startswith("#"):
            break
        if ln.strip():
            body.append(ln)
    items = [ln for ln in body if ln.startswith("- [")]
    done = [ln for ln in body if ln.startswith("**Done when** ")]
    if len(items) + len(done) != len(body) or len(done) != 1:
        raise records.RecordError(f"PLAN.md, {heading}: not a list of items and one 'Done when'")
    records.expect(f"PLAN.md, {heading}: its items, and how many are ticked",
                   (len(items), sum(1 for i in items if i.startswith("- [x] "))), (n, n))
    return [i[6:] for i in items], done[0][len("**Done when** "):]


def testing():
    lines = records.read("PLAN.md").split("\n")
    out = {}
    for ln in lines[lines.index("## Testing") + 1:]:
        if ln.startswith("#"):
            break
        m = re.fullmatch(r"- \*\*(.+?):\*\* (.+)", ln)
        if m:
            out[m.group(1)] = m.group(2)
    records.expect("PLAN.md, Testing: its bullets", tuple(out), TESTING)
    return out


# ---------------------------------------------------------------------------------------------- layout helpers
def row_cards(c, x, y, w, gap, specs, size=S):
    """A row of cards of equal height, measured over every card in the row. specs: (title, body, accent, kwargs)."""
    n = len(specs)
    cw = (w - (n - 1) * gap) / n
    h = max(c.card(0, 0, cw, t, b, draw=False, size=size, **{a: v for a, v in k.items() if a != "anchor"})
            for t, b, _, k in specs)
    for i, (t, b, acc, k) in enumerate(specs):
        c.card(x + i * (cw + gap), y, cw, t, b, accent=acc, h=h, size=size, **k)
    return h


def band(c, x, y, title, accent="ink", status=None, extra=""):
    c.text(x, y + 22, title, 22, accent, bold=True)
    if status:
        c.status(x + text_width(title, 22, True) + 20, y + 4, status, extra)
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


def q(s):
    return f"\"{s}\""


# ---------------------------------------------------------------------------------------------- the diagram
def build():
    adr = next(a for a in records.adrs() if a["n"] == 4)
    a17 = next(a for a in records.adrs() if a["n"] == 17)
    for rel, sentence in ((a17["file"], A17_KEYS), ("backend/ace/logs.py", LOG_LEVEL_READ),
                          ("docs/adr/0018-log-in-the-browser-console.md", A18_KEYS)):
        if sentence not in records.read(rel):
            raise records.RecordError(f"{rel}: no longer says {sentence!r}")
    if "ACE_LOG_LEVEL" in records.read(SETTINGS_PY):
        raise records.RecordError(f"{SETTINGS_PY} now reads ACE_LOG_LEVEL; the diagram says it does not")
    note = re.sub(r"^\d{4}-\d{2}-\d{2}\W*", "", records.plain(adr["status_note"]))
    records.expect(f"{adr['file']}: title, status, date", (adr["n"], adr["title"], adr["status"], adr["date"]),
                   EXPECTED_ADR)
    records.expect(f"{adr['file']}: what follows its status", note, "")
    r = read_adr4()
    read_code()

    head, readme = records.md_table("README.md", "## Add an API key")
    records.expect("README.md, Add an API key: the table's columns", head, README_HEAD)
    records.expect("README.md, Add an API key: the table", tuple(tuple(x) for x in readme), README_PROVIDERS)
    diffs = differences(readme)
    shead, settings = records.md_table("README.md", "## Settings")
    records.expect("README.md, Settings: the table's columns", shead, SETTINGS_HEAD)
    records.expect("README.md, Settings: the table's rows", len(settings), SETTINGS_ROWS)
    records.expect("README.md, Settings: the rows about providers",
                   [s[0] for s in settings if "PROVIDER" in s[0] or "MODEL" in s[0] or "OLLAMA" in s[0]],
                   [SETTINGS_OF_PROVIDERS, SETTINGS_OF_OLLAMA])
    ohead, opens = records.md_table("PLAN.md", "## Open questions")
    records.expect("PLAN.md, Open questions: the table's columns", ohead, OPEN_HEAD)
    records.expect("PLAN.md, Open questions: the table", tuple(tuple(x) for x in opens), OPEN_QUESTIONS)
    p3, done3 = phase(*PHASE3)
    p6, done6 = phase(*PHASE6)
    tests = testing()
    for s in (R_ONLY, R_TYPED, R_ENV, R_CHOOSE, R_NEEDS, R_COST, R_FOURTH, R_SAVED, R_EVERY, R_CHAT, R_OLLAMA1,
              R_OLLAMA2, R_OLLAMA3, R_SETTINGS):
        said("README.md", s)
    said("PLAN.md", P_STATUS)
    said("PLAN.md", P_PHASE10)
    for s in (P_REQ2, P_REQ3, P_FAKE):
        said("PLAN.md", s)
    said("docs/adr/0003-langgraph-agent-topology.md", A3_API)
    said("docs/adr/0005-opa-policy-per-agent.md", A5_ROW)
    said("docs/adr/0006-analysis-trigger-and-cache.md", A6_CACHE)

    for row in A21_ROWS:
        if row not in records.read(A21).split("\n"):
            raise records.RecordError(f"{A21}, Hosted mode: no longer has the row {row!r}")
    said(A21, A21_APPLIED)
    said(A21, A21_NOT_DONE)
    said("PLAN.md", PLAN_17)
    for rel, line in HOSTED_LINES:
        records.expect(f"{rel}: the line {line.strip()!r}", records.read(rel).split("\n").count(line), 1)
    modes = json.loads(records.read(DATA_JSON))["modes"]
    records.expect(f"{DATA_JSON}: modes", tuple((m, tuple(v["providers"])) for m, v in modes.items()), MODES)
    records.expect("settings.py's HOSTED_PROVIDERS (PRESETS without ollama and custom) against the policy's hosted mode",
                   tuple(p[0] for p in CODE_PRESETS if p[0] not in ("ollama", "custom")), MODES[1][1])
    hosted_tests = records.read("backend/tests/test_hosted.py")
    for name in HOSTED_TESTS:
        if not re.search(rf"^def {name}\(", hosted_tests, re.M):
            raise records.RecordError(f"backend/tests/test_hosted.py: no {name}")
    a21row = [records.plain(x.strip("| ").split(" | ", 1)[1]) for x in A21_ROWS]
    n_presets = len(CODE_PRESETS)
    tried = [p[1] for p in CODE_PRESETS if RUN[p[0]][0] == "tried"]
    records.expect("the providers run with a real model", tried, ["Mammouth", "Groq", "Ollama", "Anthropic"])
    records.expect("README.md's sentence names the providers drawn tried, and no other preset",
                   [n for _, n, *_ in CODE_PRESETS if re.search(rf"\b{re.escape(n)}\b", R_ONLY)], tried)
    for part in (OQ_PRETEND, OQ_TRIED):
        if part not in OPEN_QUESTIONS[0][0]:
            raise records.RecordError(f"B5: the first open question no longer says {part!r}")

    c = Canvas(ID, "Providers and keys: where a model call goes, and what a key never touches",
               "The app can call eight model providers. **Mammouth is the default, and Groq is the free option** "
               "(ADR 4). A key comes from `.env` or from the Settings screen, is held in the backend's memory, and "
               "is sent only to its own provider's URL: it is **never logged, cached, sent to OPA or returned to "
               "the browser**. There is no request queue and no quota tracking: at a limit the panels say so. "
               "**Only Mammouth, Ollama, Groq and Anthropic have been run with a real model** (README.md); OpenRouter, "
               "Gemini and OpenAI have been tested only with pretend replies (PLAN.md, Open questions). On a "
               "hosted copy each signed-in user has their own provider, model and keys, and six of the eight providers "
               "are offered (ADR 4, amended by ADR 21, which B9 draws whole).",
               W, "ADR 4, every section (Context, Decision and its presets table, Keys, Replies and limits, "
               "Consequences, Alternatives, Sources); ADR 3, Decision (the sentence on the chat completions API); ADR 5, "
               "Checks (the row on provider and model); ADR 6, Consequences (the sentence on "
               "keys); README.md, Add an API key (its table and every paragraph) and Settings (its "
               "table); PLAN.md, the status line, phases 3 and 6, phase 10's last item, Testing (Keys, Live check), "
               "Open questions (the whole table); ADR 17, Keys (its first sentence); ADR 20, Ollama and tablebases (its first two bullets); ADR 21, Hosted mode (four rows of its table) and Decision (the sentence on what has not been run); PLAN.md, phase 17 (one box). Read as a check: backend/ace/api/app.py (two lines), backend/tests/test_hosted.py (test names), backend/ace/logs.py (the "
               "line that reads `ACE_LOG_LEVEL`), backend/ace/providers/settings.py and client.py, "
               "backend/tests/test_analysis.py and test_settings.py (test names), policies/config/data.json, "
               ".gitignore")
    X0, X1 = c.x0, c.x1
    WW = X1 - X0
    y = c.y

    # ================================================================================== status strip
    y = status_strip(c, X0, X1, y, [
        ("ADR 4", adr["status"].lower(), ""),
        ("Provider settings for Mammouth and Groq, with safe key handling (PLAN.md, phase 3)", "built", ""),
        ("Remaining provider presets and custom URLs (PLAN.md, phase 6)", "built", ""),
        ("A key never appears in logs, the cache, API responses or OPA input (PLAN.md, Testing)", "tested", ""),
        ("Mammouth (README.md; PLAN.md, phases 3 and 10)", "tried", ""),
        ("Ollama (README.md)", "tried", ""),
        ("Groq, Anthropic (README.md; PLAN.md, Open questions)", "tried", "2026.12.18"),
        ("OpenRouter, Gemini, OpenAI (PLAN.md, Open questions)", "untested", ""),
        ("Custom address (README.md)", "untested", ""),
        ("A full run on Groq, with a PGN and an export (PLAN.md, Testing, Live check)", "planned", ""),
        ("Request queue, quota tracking (ADR 4)", "notbuilt", ""),
        ("Each user's own provider, model and keys on a hosted copy (ADR 21; PLAN.md, phase 17)", "tested",
         "a pretend sign-in"),
        ("A hosted copy with real users", "untested", ""),
    ])
    y += c.para(X0, y, WW,
                f"**Accepted means decided.** **Built** is what PLAN.md ticks: it says {q(P_STATUS)}. **Tested** "
                "means the automated tests, which use a fake model, so a provider that is only tested has never "
                f"answered. **Tried** means run for real: README.md says {q(R_ONLY)} PLAN.md's Open questions "
                f"say {q(OPEN_QUESTIONS[0][0])}. The tries are the records' word; the diagram called no provider. "
                "PLAN.md's Testing section lists a live run on Groq that also loads a PGN and exports; no record "
                "says that was done.", 14.5, "muted") + 34

    # ================================================================================== the picture
    y = band(c, X0, y, "Where a key lives, where it goes, and where it never goes (ADR 4, Keys)", status="built")
    y += c.para(X0, y, WW,
                "Solid arrows are where a key goes. **Dashed red arrows are where ADR 4 says it never goes.** The "
                "numbers are explained in the key under the picture.", 14, "muted") + 30

    LWD, G, BW, PAD = 560, 230, 1210, 24
    bx = X0 + LWD + G
    ox = bx + BW + G
    OW = X1 - ox
    yr = y
    top = yr + 46
    # the browser
    xs, ws = X0 + PAD, LWD - 2 * PAD
    s_spec = ("The Settings screen",
              ["Choose a provider and a model, give a custom URL, type a key (ADR 4, Keys; README.md, Add an API "
               "key).",
               q(R_CHOOSE.replace("**", "")) + " (README.md)",
               "A key is never \"returned to the browser\" (ADR 4, Keys). What the page is sent says where each "
               "provider's key came from, `env` or `screen` (the code's `key_from`, read at build)."])
    hS = c.card(xs, top, ws, s_spec[0], s_spec[1], draw=False, size=S)
    # this machine's files
    yf = top + hS + PAD + 60
    e_spec = ("`.env`, in the project folder",
              ["One line per key, such as `MAMMOUTH_API_KEY=your-key` (README.md, Add an API key).",
               "Git ignores it (README.md): `.env` and `*.key` are lines 1 and 2 of `.gitignore`, checked at "
               "build.",
               "This diagram's generator never opens it."])
    yE = yf + 46
    hE = c.card(xs, yE, ws, e_spec[0], e_spec[1], draw=False, size=S)
    # the backend: the keys, then the model client and the three places a key never goes
    xk, wk = bx + PAD, 430
    xm = xk + wk + 220
    wm = bx + BW - PAD - xm
    k_body = ["**From `.env` or from the Settings screen** (ADR 4, Keys).",
              "A key entered on screen is **held in backend memory and is lost on restart** (ADR 4, Keys).",
              "**Each key is tied to its provider** and is sent only to that provider's URL (ADR 4, Keys).",
              "Changing the custom URL **drops the key** entered for the old one. `ACE_CUSTOM_KEY` is used only "
              "with `ACE_CUSTOM_URL` (ADR 4, Keys).",
              "In the code (read at build): a key is a `SecretStr`, \"hidden when printed\"; a key entered on "
              "screen is used before one from `.env`; and a variable set in the shell is used before the same "
              "one in `.env`."]
    m_spec = ("The model client: one call",
              ["Gets the provider's URL, the model's name and **that provider's key** for one call.",
               "Chat completions API; the Responses API for OpenAI only (ADR 4, Replies and limits).",
               "OpenAI's organization and project ID, read from the shell: \"Only OpenAI gets those\" (ADR 4, "
               "Keys)."])
    hM = c.card(xm, top, wm, m_spec[0], m_spec[1], draw=False, size=S)
    nevers = [
        ("The log",
         ["Keys are **never logged** (ADR 4, Keys).",
          "PLAN.md, Testing: a test that a key never appears in logs."]),
        ("The cache (SQLite)",
         ["Keys are **never cached** (ADR 4, Keys).",
          q(A6_CACHE[2:].split(". ")[0] + ".") + " (ADR 6, Consequences)"]),
        ("OPA: the policy checks",
         ["Keys are **never sent to OPA** (ADR 4, Keys).",
          "The check before the call asks \"Is this provider and model allowed?\" (ADR 5, Checks): the provider "
          "and the model, not the key."]),
    ]
    NG = 26
    hN = [c.card(xm, 0, wm, t, b, draw=False, size=S) for t, b in nevers]
    yN = []
    yy = top + hM + NG
    for h in hN:
        yN.append(yy)
        yy += h + NG
    right_bottom = yy - NG
    hK = max(c.card(xk, top, wk, "Settings: the keys, in memory", k_body, draw=False, size=S),
             right_bottom - top, yE + hE - top)
    y_back = top + hK + PAD
    # outside
    xp, wp = ox + PAD, OW - 2 * PAD
    p_spec = ("The chosen provider, and no other",
              ["The key is sent **only to that provider's URL** (ADR 4, Keys).",
               "Custom URLs must use HTTPS unless they are on this machine (ADR 4, Keys).",
               "Ollama needs no key and runs locally (ADR 4's table)."])
    hP = c.card(xp, top, wp, p_spec[0], p_spec[1], draw=False, size=S)
    q_spec = ("Every other provider", ["Gets no request, and never another provider's key (ADR 4, Keys: \"Each "
                                       "key is tied to its provider\")."])
    y9 = top + hM - 30
    yQ = max(top + hP + 60, y9 + 40)
    hQ = c.card(xp, yQ, wp, q_spec[0], q_spec[1], draw=False, size=S)

    # regions first, then cards, then arrows
    c.region(X0, yr, LWD, top + hS + PAD - yr, "The browser page", "brown")
    c.region(X0, yf, LWD, yE + hE + PAD - yf, "This machine's files", "grey")
    c.region(bx, yr, BW, y_back - yr, "The backend process, on this machine", "teal")
    c.region(ox, yr, OW, max(yQ + hQ + PAD, top + hM + PAD) - yr, "A model provider", "pink")
    c.card(xs, top, ws, s_spec[0], s_spec[1], accent="brown", size=S)
    c.card(xs, yE, ws, e_spec[0], e_spec[1], accent="grey", size=S)
    c.card(xk, top, wk, "Settings: the keys, in memory", k_body, accent="teal", h=hK, size=S)
    c.card(xm, top, wm, m_spec[0], m_spec[1], accent="teal", size=S)
    for (t, b), yn in zip(nevers, yN):
        c.card(xm, yn, wm, t, b, accent="red", dash="7 5", size=S)
    c.card(xp, top, wp, p_spec[0], p_spec[1], accent="pink", size=S)
    c.card(xp, yQ, wp, q_spec[0], q_spec[1], accent="red", dash="7 5", size=S)

    lx, rx_ = xs + ws, xk                                   # the gap between the left column and the backend
    c.arrow([(lx, top + hS * 0.3), (rx_, top + hS * 0.3)], "brown", label="① a typed key")
    c.arrow([(rx_, top + hS * 0.75), (lx, top + hS * 0.75)], "red", dash="7 5", label="⑤ never returned")
    c.arrow([(lx, yE + hE / 2), (rx_, yE + hE / 2)], "grey", label="② keys in `.env`")
    kx = xk + wk
    c.arrow([(kx, top + hM / 2), (xm, top + hM / 2)], "teal", label="③ one provider's key")
    for i, (yn, h, lab) in enumerate(zip(yN, hN, ("⑥ never logged", "⑦ never cached", "⑧ never sent"))):
        c.arrow([(kx, yn + h / 2), (xm, yn + h / 2)], "red", dash="7 5", label=lab)
    y4 = top + min(hM, hP) / 2
    c.arrow([(xm + wm, y4), (xp, y4)], "pink", label="④ the key, to its own URL")
    gx = bx + BW + G / 2
    c.arrow([(xm + wm, y9), (gx, y9), (gx, yQ + hQ / 2), (xp, yQ + hQ / 2)], "red", dash="7 5")
    c.label(gx, (y9 + yQ + hQ / 2) / 2 + 6, "⑨ never", "red")
    y = max(y_back, yQ + hQ + PAD) + 26
    y += c.legend(X0, y, [
        ("box", "brown", "the browser page"), ("box", "teal", "the backend"), ("box", "grey", "a file"),
        ("box", "pink", "an outside provider"), ("box", "red", "where a key never goes", "7 5"),
        ("arrow", "grey", "a key moves"), ("arrow", "red", "never (ADR 4)", "7 5"),
    ]) + 22

    kcols = [("#", 60, {"bold": True}), ("From, to", 470), ("What moves, or never does", 900),
             ("The record's words", WW - 1430)]
    y += c.table(X0, y, kcols, [
        ["①", "The Settings screen → the backend's memory", "A key typed on screen.",
         "ADR 4, Keys: \"Keys entered on screen are held in backend memory and are lost on restart.\" README.md: "
         + q(R_TYPED)],
        ["②", "`.env` → the backend's memory", "The keys in `.env`.",
         "ADR 4, Keys: \"Keys come from `.env` or the settings screen.\" README.md: " + q(R_ENV.rstrip(":") + ".")],
        ["③", "The keys → the model client", "The chosen provider's own key, with its URL and the model's name.",
         "ADR 4, Keys: \"Each key is tied to its provider and is sent only to that provider's URL.\""],
        ["④", "The model client → the chosen provider", "The request, with that provider's key.",
         "ADR 4, Keys: the same sentence; \"Custom URLs must use HTTPS unless they are on this machine.\""],
        {"cells": ["⑤", "The backend → the browser", "Never the key.",
                   "ADR 4, Keys: \"Keys are never logged, cached, sent to OPA or returned to the browser.\" "
                   "PLAN.md, Testing: a key never appears in \"API responses\""], "accent": "red"},
        {"cells": ["⑥", "The backend → its log", "Never the key.",
                   "ADR 4, Keys: the same sentence. PLAN.md, Testing: never \"in logs\". ADR 17 (" + a17["status"].lower()
                   + "), Keys: " + q(A17_KEYS) + " B6 draws its four rules. The page may show this log in the "
                   "browser's console (ADR 18, Keys and callers): " + q(A18_KEYS) + " B6 draws that too."], "accent": "red"},
        {"cells": ["⑦", "The backend → the cache", "Never the key.",
                   "ADR 4, Keys: the same sentence. PLAN.md, Testing: never in \"the cache\". ADR 6, Consequences: "
                   "\"The cache contains positions and commentary, never keys.\""], "accent": "red"},
        {"cells": ["⑧", "The backend → OPA", "Never the key.",
                   "ADR 4, Keys: the same sentence. PLAN.md, Testing: never in \"OPA input\""], "accent": "red"},
        {"cells": ["⑨", "The model client → any other provider", "Never a request, so never a key.",
                   "ADR 4, Keys: \"Each key is tied to its provider\"; \"Only OpenAI gets\" the organization and "
                   "project ID."], "accent": "red"},
    ], size=S, anchor="key-paths") + 44

    # ================================================================================== the presets
    y = band(c, X0, y, "The presets (ADR 4, Decision)", status="accepted")
    lw_ = 900
    hl = c.card(X0, y, lw_, "Decision (ADR 4)",
                [r["lead"], "ADR 4's table is on the right, whole. The table below it has one row for each of the "
                 f"{n_presets} presets."], accent="blue", bullets=False, draw=False, size=15)
    acols = [("Preset", 520, {"bold": True}), ("Starting model", 480), ("Key", WW - lw_ - 40 - 1000)]
    ht = c.table(X0 + lw_ + 40, y, acols, [list(a) for a in ADR4_PRESETS], size=S, draw=False)
    c.card(X0, y, lw_, "Decision (ADR 4)",
           [r["lead"], "ADR 4's table is on the right, whole. The table below it has one row for each of the "
            f"{n_presets} presets."], accent="blue", bullets=False, h=max(hl, ht), size=15)
    c.table(X0 + lw_ + 40, y, acols, [list(a) for a in ADR4_PRESETS], size=S, anchor="adr4-presets")
    y += max(hl, ht) + 40

    c.text(X0, y + 19, f"The {n_presets} presets, one by one: README.md's table whole, ADR 4's row for each, the "
           "code's preset, and whether it has been run with a real model", 19, "ink", bold=True)
    y += 40
    y += c.para(X0, y, WW,
                "The first three columns are README.md's table (Add an API key), whole and in its order. The two "
                "ADR 4 columns repeat the row of its table that names the preset: the four it lists together share "
                "a row. The four columns from the code are read from `PRESETS` in "
                "`backend/ace/providers/settings.py` at build time, as a check: **no record states a base URL** but Ollama's, which ADR 20's Context gives as "
                f"`{A20_OLLAMA_AT}`. "
                "The last column uses only README.md's and PLAN.md's words.", 14, "muted") + 14
    pcols = [("Provider (README.md)", 185, {"bold": True}), ("Key in `.env` (README.md)", 250),
             ("Cost (README.md)", 230), ("Starting model (ADR 4)", 215), ("Key (ADR 4)", 190),
             ("Id (code)", 110), ("Base URL (code)", 440), ("Needs a key (code)", 110), ("Cost (code)", 130),
             ("Run with a real model? (README.md, PLAN.md)", WW - 1860)]
    prow = []
    for (pid, name, url, model, key_name, needed, cost, _, _), rd in zip(CODE_PRESETS, readme):
        _, amodel, akey = ADR4_PRESETS[ADR4_ROW[pid]]
        st, words = RUN[pid]
        acc = RUN_ACCENT[st]
        prow.append({"cells": [rd[0], rd[1], rd[2], amodel, akey, f"`{pid}`",
                               f"`{url}`" if url else "none: the address given in Settings or `ACE_CUSTOM_URL`",
                               "yes" if needed else "no", cost,
                               f"[[{acc}|{STATUS[st][0]}]]\n{words}"], "accent": acc})
    y += c.table(X0, y, pcols, prow, size=13.5, anchor="presets") + 16
    y += c.para(X0, y, WW,
                f"**Checked at build.** The {n_presets} names, the three starting models, the seven key variables "
                "and which presets need a key are the same in ADR 4, README.md and the code, and Mammouth is the "
                f"default in all three. The policy's `policies/config/data.json` allows the same {n_presets} "
                "provider ids, each with every model (`\"*\"`). **Worded differently** (not a disagreement): "
                + "; ".join(f"`{pid}`'s {what} is \"{rec.split(': ', 1)[1]}\" in {rec.split(': ', 1)[0]} and "
                            f"\"{code}\" in the code" for pid, what, rec, code in diffs) + ".", 14, "muted") + 44

    # ================================================================================== ADR 4, section by section
    y = band(c, X0, y, "Context (ADR 4)", status="accepted")
    y += row_cards(c, X0, y, WW, 40, [
        ("Context (ADR 4)", [r["context"]], "blue", {"bullets": False}),
        ("What changed (PLAN.md, Requirements)",
         ["Requirement 2: \"API key and model provider support\", built in phases 3 and 6.",
          "Requirement 3: \"Free model API by default. **Changed:** Mammouth is the default, and Groq is the free "
          "option\", phase 3.",
          "ADR 4, Decision: \"This replaces \"free by default\".\""], "grey", {}),
        ("Still open (PLAN.md, Open questions)",
         [q(OPEN_QUESTIONS[1][0]) + f" Settle by: {OPEN_QUESTIONS[1][1].lower()}.",
          "ADR 4, Sources, of Groq's rate limits page: \"The page doesn't clearly say which plan its table "
          "covers.\"",
          "The diagram's own arithmetic: 100 requests a day at three requests a position is 33 positions."],
         "red", {"status": "open"}),
    ]) + 44

    y = band(c, X0, y, "Keys (ADR 4, Decision)", status="accepted")
    kacc = ("teal", "red", "pink", "pink", "pink")
    y += row_cards(c, X0, y, WW, 30, [
        (f"{t} (ADR 4, Keys)", [b], a, {"bullets": False}) for t, b, a in zip(KEYS_TITLES, r["keys"], kacc)
    ]) + 44

    y = band(c, X0, y, "Replies and limits (ADR 4, Decision)", status="accepted")
    lacc = ("teal", "pink", "pink", "teal", "red")
    y += row_cards(c, X0, y, WW, 30, [
        (f"{t} (ADR 4, Replies and limits)", [b], a, {"bullets": False})
        for t, b, a in zip(LIMITS_TITLES, r["limits"], lacc)
    ]) + 20
    y += row_cards(c, X0, y, WW, 30, [
        ("Not built: a queue, a quota (ADR 4)",
         ["\"There is no request queue or quota tracking.\" (ADR 4, Replies and limits)",
          f"Alternatives: \"**{r['alts'][2][0]}:** {r['alts'][2][1]}\""], "red", {"status": "notbuilt"}),
        ("Which API, as ADR 3 words it",
         [q(A3_API[2:]) + " (ADR 3, Decision)",
          "ADR 4 adds the exception: OpenAI, \"whose newer models need the Responses API for tools\". The two "
          "sentences are drawn as written (listed in diagrams/findings-2026.12.17.md, 12)."], "amber", {}),
        ("At a limit, in the code (read at build)",
         ["`client.py` makes one call and does not retry it (`max_retries=0`).",
          "At a provider's limit it says \"{name}'s usage limit was reached.\", then \"Try again in {wait} s.\" "
          "when the provider's `retry-after` is a number of seconds, else \"Try later.\""], "teal",
         {"status": "built"}),
        ("A model on this computer, in the code (read at build)",
         [f"`TIMEOUT_SECONDS` is {TIME_LIMITS[0]}; `LOCAL_TIMEOUT_SECONDS` is {TIME_LIMITS[1]}: ADR 4's \"longer "
          "time limit\".",
          "README.md: " + q(R_OLLAMA2)], "teal", {"status": "built"}),
        ("A schema refused, in the code (read at build)",
         ["ADR 4, Consequences: \"If a model refuses a schema, the backend asks once more without one.\"",
          "`client.py` asks again without the schema or the tool options when the provider answers with a bad "
          "request (`openai.BadRequestError`), once."], "teal", {"status": "built"}),
    ]) + 44

    y = band(c, X0, y, "Consequences (ADR 4)", status="accepted")
    cacc = ("brown", "grey", "amber", "red", "pink")
    y += row_cards(c, X0, y, WW, 30, [
        (f"{t} (ADR 4, Consequences)", [b], a, {"bullets": False})
        for t, b, a in zip(CONSEQ_TITLES, r["conseq"], cacc)
    ]) + 44

    y = band(c, X0, y, "Alternatives and sources (ADR 4)", status="accepted")
    y += row_cards(c, X0, y, WW, 30, [
        (f"Alternative: {n} (ADR 4)", [why[0].upper() + why[1:]], "grey", {"bullets": False}) for n, why in r["alts"]
    ] + [("Sources (ADR 4), named as the record names them", r["sources"], "grey", {})]) + 44

    # ================================================================================== costs
    y = band(c, X0, y, "What it costs (README.md, Add an API key; ADR 4, Consequences)")
    y += row_cards(c, X0, y, WW, 30, [
        ("A position (README.md)", [q(R_COST), q(R_FOURTH), q(R_SAVED)], "grey", {}),
        ("The same figure in ADR 4",
         ["\"A position costs about $0.002 on `gpt-6-luna`. Phase 3 measured about 3.2K tokens in and 3K out, at "
          "$0.10 and $0.50 per million.\" (ADR 4, Consequences)",
          "The diagram's own arithmetic: 3,200 × $0.10 and 3,000 × $0.50, per million, is "
          f"${(3200 * 0.10 + 3000 * 0.50) / 1e6:.5f}."], "grey", {}),
        ("Every position, and chat (README.md)", [q(R_EVERY.replace("**", "")), q(R_CHAT)], "grey", {}),
        ("Ollama: free, and slower (README.md)", [q(R_OLLAMA1), q(R_OLLAMA2), q(R_OLLAMA3)], "green",
         {"status": "tried"}),
        ("Who pays (ADR 4; README.md)",
         [q(R_NEEDS) + " (README.md)",
          "\"A new user needs a key before AI text works. Setup offers Groq to anyone who doesn't want to pay.\" "
          "(ADR 4, Consequences)",
          "\"Mammouth's terms restrict making the service available to third parties, so each user brings their "
          "own key.\" (ADR 4, Consequences)"], "pink", {}),
    ]) + 44

    # ================================================================================== the amendment by ADR 21
    y = band(c, X0, y, "On a hosted copy: each user's own provider, model and keys (ADR 4, amended by ADR 21)",
             status="tested", extra="a pretend sign-in")
    y += row_cards(c, X0, y, WW, 30, [
        ("The amendment (ADR 4, Decision, its last paragraph)",
         [r["amended"],
          "The local app is as the rest of this diagram draws it. " + linked(poster_link("B9"), "B9")
          + " draws ADR 21 whole."], "teal", {"bullets": False}),
        ("What ADR 21 says of settings and keys (Hosted mode, four rows of its table)",
         [f"**Settings:** {a21row[0]}.", f"**Keys:** {a21row[1]}.", f"**The operator's keys:** {a21row[2]}.",
          f"**Custom address, Ollama:** {a21row[3]}."], "teal", {}),
        ("Providers by mode (`data.json` and `settings.py`, read at build)",
         [f"`policies/config/data.json`, `modes`: " + "; ".join(f"`{m}` offers {len(ps)}" for m, ps in MODES)
          + ". The hosted mode offers " + ", ".join(MODES[1][1]) + ": not "
          + " or ".join(p for p in MODES[0][1] if p not in MODES[1][1]) + ".",
          "`settings.py`: `HOSTED_PROVIDERS = frozenset(PRESETS) - {\"ollama\", \"custom\"}`, the same six. A "
          "provider that is not offered is not listed for the page, and choosing it is refused.",
          "`app.py` makes each signed-in user a `Settings({}, HOSTED_PROVIDERS)`: an empty environment, so no key "
          "from `.env` or the shell.",
          "The policy denies a provider outside the mode's list (ADR 5, amended; " + linked(poster_link("B4"), "B4")
          + ")."], "violet", {"status": "built"}),
        ("Tested; one sign-in for real (PLAN.md, phase 17; ADR 21)",
         ["PLAN.md, phase 17, ticked: \"" + records.plain(PLAN_17[6:]) + "\".",
          "Tests of these names exist in `backend/tests/test_hosted.py` (checked at build, not what they assert): "
          + ", ".join(f"`{t}`" for t in HOSTED_TESTS) + ".",
          "ADR 21, Decision: the description \"" + A21_APPLIED + "\" No record says a key was typed into that "
          "copy or an analysis run on it, and ADR 21 lists \"" + A21_NOT_DONE + "\" as not yet done. So each "
          "user's own keys, on a real copy, stay untested."],
         "amber", {"status": "untested", "status_extra": "keys on a real copy"}),
    ]) + 44

    # ================================================================================== environment variables
    y = band(c, X0, y, "The environment variables (README.md, Settings)")
    y += c.para(X0, y, WW, q(R_SETTINGS) + " (README.md, Settings). The table is whole; two rows are about "
                "providers. The key variables are in README.md's other table, drawn above.", 14, "muted") + 14
    lw2 = 1500
    y0 = y
    ht2 = c.table(X0, y, [("Variable", 330, {"bold": True}), ("Meaning (README.md, Settings)", lw2 - 330)],
                  [{"cells": [s[0], records.plain(s[1])], "accent": "pink"} if s[0] in (SETTINGS_OF_PROVIDERS, SETTINGS_OF_OLLAMA)
                   else [s[0], records.plain(s[1])] for s in settings], size=S, anchor="environment")
    hc2 = c.card(X0 + lw2 + 40, y0, WW - lw2 - 40, "What the code reads (settings.py, read at build)",
                 ["By name: " + ", ".join(f"`{n}`" for n in ENV_NAMES) + ", and each preset's key variable: "
                  + ", ".join(f"`{p[4]}`" for p in CODE_PRESETS if p[4]) + ".",
                  "From `.env` and from the shell; where both set a variable, the shell's value is used. ADR 4 "
                  "names `.env` and the settings screen; README.md says `ACE_PROVIDER` and `ACE_MODEL` \"also work "
                  "in `.env`\".",
                  "A provider `ACE_PROVIDER` names that is not a preset is replaced by `mammouth`, the default.",
                  "A bad `ACE_CUSTOM_URL` is ignored, with a warning in the log.",
                  "ADR 20, Ollama and tablebases: \"" + records.plain(A20_OLLAMA[0][2:]) + "\" \""
                  + records.plain(A20_OLLAMA[1][2:]) + "\" The code, read at build: a bad value is ignored with a "
                  "warning, a good one replaces the `ollama` preset's base URL, and `client.py` treats the `ollama` "
                  "preset as local whatever its address. " + linked(poster_link("B8"), "B8") + " draws ADR 20 "
                  "whole.",
                  "`ACE_LOG_LEVEL` is not read here: `backend/ace/logs.py` reads it (ADR 17; drawn on B6)."],
                 accent="teal", status="built", size=S)
    y = y0 + max(ht2, hc2) + 44

    # ================================================================================== built, tested, tried
    y = band(c, X0, y, "Built, tested, tried: what the plan says (PLAN.md)")
    y += row_cards(c, X0, y, WW, 30, [
        ("Phase 3, Agents: every item, all ticked (PLAN.md)",
         p3 + [f"**Done when** {done3}"], "teal", {"status": "built"}),
        ("Phase 6, Settings and polish: every item, all ticked (PLAN.md)",
         p6 + [f"**Done when** {done6}"], "teal", {"status": "built"}),
        ("Testing: Keys (PLAN.md)",
         [f"\"**Keys:** {tests['Keys']}\"",
          "The automated tests use a fake model (PLAN.md, Testing, Backend: \"with a fake model, so tests cost "
          "nothing\").",
          "A test of that name is in the code: `test_key_never_leaks` in `backend/tests/test_analysis.py` "
          "(checked at build that it exists, not what it asserts)."], "teal", {"status": "tested"}),
        ("Testing: Live check (PLAN.md)",
         [f"\"**Live check:** {tests['Live check']}\"",
          "Mammouth: run (README.md; PLAN.md, phases 3 and 10). Groq: \"" + OQ_TRIED + "\" (PLAN.md, Open "
          "questions). **No record says a PGN was loaded or a game exported on Groq.**",
          "diagrams/findings-2026.12.17.md lists the bullet (from the first five diagrams, row 2) as the records "
          "stood on 2026.12.17."], "violet", {"status": "planned"}),
    ]) + 30
    c.text(X0, y + 19, "Open questions (PLAN.md), the whole table", 19, "ink", bold=True)
    y += 36
    orow = []
    for i, (qu, by) in enumerate(opens):
        about = ("OpenRouter, Gemini, OpenAI: untested. Groq, Anthropic, Mammouth: tried, also as the bot opponent "
                 "(ADR 19; B7 draws it)", "Groq",
                 "not about a provider: the bookmark of ADR 13")[i]
        cells = [qu, by, about]
        orow.append({"cells": cells, "accent": "amber"} if i < 2 else cells)
    y += c.table(X0, y, [("Question", 1500), ("Settle by", 420), ("About (the diagram's own column)", WW - 1920)],
                 orow, size=S, anchor="open-questions") + 44

    # ================================================================================== the code, as a check
    y = band(c, X0, y, "What the code says, read at build time: a check, not a source")
    y += c.para(X0, y, WW,
                "Each row is held in this diagram's module as a literal and compared with the file when the diagram "
                "is generated: a change to the file fails the build until the diagram is amended. The files are "
                "parsed, never run. The right-hand column is the diagram's own cross-reference.", 14, "muted") + 14
    ccols = [("File", 420, {"bold": True}), ("What it says", 1330), ("The record it bears on", WW - 1750)]
    y += c.table(X0, y, ccols, [
        ["`.gitignore`", "Lines 1 and 2 are `.env` and `*.key`. Only this file's lines are read: `.env` and any "
         "`*.key` file are never opened.", "README.md, Add an API key: \"a file called `.env` in this folder, which "
         "git ignores\""],
        ["`backend/ace/providers/settings.py`", f"`PRESETS` holds {n_presets} presets, in this order: "
         + ", ".join(f"`{p[0]}`" for p in CODE_PRESETS) + ". The default when `ACE_PROVIDER` is not set is "
         "`mammouth`.", "ADR 4, Decision: the presets table. README.md, Add an API key: the table"],
        ["`backend/ace/providers/settings.py`", "What the page is sent, `SettingsView`: "
         + ", ".join(f"`{f}`" for f in VIEW_FIELDS) + ". Each entry of `providers`: "
         + ", ".join(f"`{f}`" for f in STATUS_FIELDS) + ". **No field holds a key**: `key_name` is the variable's "
         "name, `key_url` where to get one, `key_from` says `env`, `screen` or nothing.",
         "ADR 4, Keys: never \"returned to the browser\""],
        ["`backend/ace/providers/settings.py`", "What one model call gets, `Connection`: "
         + ", ".join(f"`{f}`: `{t}`" for f, t in CONNECTION_FIELDS) + ".",
         "ADR 4, Keys: \"Each key is tied to its provider\""],
        ["`backend/ace/providers/settings.py`", "Two presets are marked: `openai` has `responses_api` set, and "
         "`ollama` has `can_forbid_tools` unset. No other preset differs from the default in either.",
         "ADR 4, Replies and limits: \"except OpenAI\"; \"Ollama ignores `tool_choice`\""],
        ["`backend/ace/providers/client.py`", "For every preset but `openai`, the organization and the project the "
         "OpenAI library read from the shell are cleared before a call.",
         "ADR 4, Keys: \"Only OpenAI gets those.\""],
        ["`backend/ace/providers/client.py`", f"`TIMEOUT_SECONDS = {TIME_LIMITS[0]}`, `LOCAL_TIMEOUT_SECONDS = "
         f"{TIME_LIMITS[1]}`, `max_retries=0`; the three sentences said at a usage limit.",
         "ADR 4, Replies and limits: \"a longer time limit\"; \"the panels say so and give the wait time if the "
         "provider supplies one\""],
        ["`policies/config/data.json`", f"`providers` has {len(POLICY_PROVIDERS)} ids, the same set as `PRESETS`, "
         "and each allows `\"*\"`: every model.", "ADR 5, Checks: \"Is this provider and model allowed?\""],
        ["`policies/config/data.json`", "`modes`: `local` lists all eight providers, `hosted` six. `settings.py`'s "
         "`HOSTED_PROVIDERS` is the same six (compared at build).", "ADR 4 and ADR 5, each amended by ADR 21"],
        ["`backend/tests/test_hosted.py`", ", ".join(f"`{t}`" for t in HOSTED_TESTS)
         + ". Checked: that tests of these names exist.", "ADR 21, Tests; PLAN.md, Testing, The hosted mode"],
        ["`backend/tests/test_analysis.py`", ", ".join(f"`{t}`" for f, t in TESTS if f.endswith("analysis.py"))
         + ". Checked: that tests of these names exist.", "PLAN.md, Testing, Keys"],
        ["`backend/tests/test_settings.py`", ", ".join(f"`{t}`" for f, t in TESTS if f.endswith("settings.py"))
         + ". Checked: that tests of these names exist.", "ADR 4, Keys and Replies and limits; PLAN.md, phase 6"],
    ], size=S, anchor="code-checks") + 30
    return c

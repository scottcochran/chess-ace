"""B6 — Logging: the console log, and the same log in the browser's console. ADR 17 and ADR 18, both in full.

Until 2026.12.17 ADR 17 was drawn as a band of B4 and ADR 18 as a band of C1; both were moved here, with every
build-time check they had.

Reads at build time, strictly (a mismatch raises and the build fails):
  docs/adr/0017-console-logging.md        every section: its paragraphs, bullets, both tables and the format line
  backend/ace/logs.py, api/logged.py, policy/guard.py, graph/analysis.py, graph/chat.py, __main__.py
                                          the constants and lines ADR 17 describes (LOG_CONSTANTS and the lists after
                                          it): among them every log call of `_ask` and of `choose` in guard.py
  docs/adr/0018-log-in-the-browser-console.md
                                          every section, bullet, table and fenced block (SHAPE_18, A18_BLOCKS)
  backend/ace/logs.py, api/app.py, api/logged.py, __main__.py, frontend/src/app/backendLog.ts, App.tsx and
  SettingsDialog.tsx                      by exact line (LOG_CODE, METHOD_FOR, LINE_FIELDS)
  backend/tests/test_logs.py, frontend/src/app/backendLog.test.ts
                                          the tests' names (LOG_TESTS, LOG_TESTS_PY, LOG_TESTS_TS); nothing is run
  PLAN.md                                 requirements 16 and 17, phases 13 and 14, Testing (the Logging line)
  README.md                               Read the log: the sample line and the sentence on the setting

The point of the diagram: one line of the log, from the part of the backend that writes it to the terminal and, when
the setting is on, to the browser's console; and that no key is on it at any level."""
import ast
import json
import re

import records
from lib import Canvas, STATUS, linked, poster_link, text_width

ID, SLUG = "B6", "logging"
RECORDS = ("ADR-17", "ADR-18")        # drawn in full here: every section, table, bullet and fenced line

W = 3000
S = 14

ADR17 = "docs/adr/0017-console-logging.md"
ADR18 = "docs/adr/0018-log-in-the-browser-console.md"
LOGS_PY = "backend/ace/logs.py"
LOGGED_PY = "backend/ace/api/logged.py"
GUARD_PY = "backend/ace/policy/guard.py"
APP_PY = "backend/ace/api/app.py"
MAIN_PY = "backend/ace/__main__.py"
BACKENDLOG_TS = "frontend/src/app/backendLog.ts"
SETTINGS_TSX = "frontend/src/app/SettingsDialog.tsx"
APP = "frontend/src/app/App.tsx"

# ---------------------------------------------------------------------------------------------- what is expected
# ---- ADR 17 and the logging code
# ADR 18, "What changes in ADR 17", its last two sentences (the record is drawn whole below)
A18_CHANGES = ("That stays true of the page's own events. The page can now show the backend's log.")
ADR17_EXPECTED = (17, "Log to the console at five levels", "Accepted",
                  "2026-12-17). [ADR 18](0018-log-in-the-browser-console.md) lets the page show this log in the "
                  "browser's console")
ADR17_SECTIONS = ("Context", "Decision", "Consequences", "Alternatives")
# each part of ADR 17: (heading, its paragraphs, its bullets); tables and code fences are counted apart
ADR17_PARTS = (("## Context", 3, 0), ("## Decision", 1, 0), ("### Levels", 2, 0), ("### What is logged", 0, 4),
               ("### Format", 1, 0), ("### Keys", 2, 4), ("### Not included", 1, 3), ("## Consequences", 0, 7),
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
    ("KEPT_LINES", "200"), ("READER_LINES", "1000"), ("MAX_READERS", "4"), ("HEARTBEAT_SECONDS", "15"),   # ADR 18's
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
    (LOGGED_PY, "        level = logging.INFO if path.startswith(API) and path not in self.quiet else logging.DEBUG", 1),
    (LOGGED_PY, "        self.quiet = (LOG_STREAM, *quiet)", 1),
    # ADR 21's amendment of ADR 17, in the code
    (LOGGED_PY, 'HEALTH = "/api/v1/health"', 1),
    (LOGS_PY, '    hosted = os.environ.get("ACE_MODE", "").strip().lower() == "hosted"', 1),
    (LOGS_PY, "    if hosted and level == TRACE:", 1),
    (LOGS_PY, '        complaint = "ACE_LOG_LEVEL=TRACE is refused on a hosted copy. Using DEBUG."', 1),
    (LOGS_PY, '    record.request = f"{_request.get()} u:{who}" if who else _request.get()', 1),
    (APP_PY, "    app.add_middleware(Logged, quiet=(HEALTH,) if hosted else ())", 1),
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
# ADR 17 and ADR 18, each amended by ADR 21: the last paragraph before Consequences, a line of the file
A17_AMENDED = ("**Amended by [ADR 21](0021-multi-user-cloud-deployment.md):** a hosted copy refuses `TRACE` and uses "
               "`DEBUG`, adds `u:` and a short hash of the signed-in user to the request's ID, and logs the health "
               "address at `DEBUG`.")
A18_AMENDED = ("**Amended by [ADR 21](0021-multi-user-cloud-deployment.md):** a hosted copy refuses the stream and "
               "does not show the setting, because the log holds every user's requests.")
HOSTED_LOG_TESTS = ("test_the_log_stream_and_the_clear_button_are_refused", "test_trace_is_refused_on_a_hosted_copy",
                    "test_trace_still_works_locally", "test_log_lines_name_the_user_by_a_hash_and_never_by_email")
PLAN_REQ16 = ("| 16 | Console logging at levels from ERROR to TRACE, with every policy invocation and API call | "
              "[ADR 17](docs/adr/0017-console-logging.md) | 13 |")
PLAN_PHASE13 = 6                 # boxes of PLAN.md, phase 13, every one ticked
PLAN_LOGGING = ("- **Logging:** tests of what each level shows, and that a key is hidden at every level, in the console "
                "and in the stream to the page.")
LOG_TESTS = ("test_every_policy_invocation_is_logged_with_its_result", "test_a_denial_is_logged_with_its_reasons",
             "test_no_bundle_is_logged_as_a_denial", "test_policy_input_and_output_are_shown_at_trace_only")

# ---- ADR 18, the stream and the page's part: (section, paragraphs, bullets, rows of each table)
SHAPE_18 = (
    ("Context", 3, 0, ()),
    ("Decision", 1, 0, ()),
    ("The stream", 0, 9, ()),
    ("The page", 0, 5, (4,)),
    ("Keys and callers", 2, 2, ()),
    ("The stream's own request", 1, 0, ()),
    ("What changes in ADR 17", 2, 0, ()),
    ("Consequences", 0, 6, ()),
    ("Alternatives", 0, 6, ()),
)
# ADR 18's fenced blocks: (section, language, lines)
A18_BLOCKS = (
    ("The stream", "json", ('{"id": 41, "time": "21:35:10", "level": "INFO", "request": "72311c", "logger": '
                            '"ace.policy.guard", "message": "policy material/pre: allow (0.4 ms)"}',)),
    ("The page", "text", ("ace 21:35:10 INFO    72311c ace.policy.guard: policy material/pre: allow (0.4 ms)",)),
)
A18_SETTING = "Show the backend's log in the browser console"      # ADR 18, The page; README.md; SettingsDialog.tsx
A18_METHODS_HEAD = ["Level", "Console method"]
# PLAN.md, phase 14: (ticked, how the item starts); and its row of the Requirements table
PHASE_14 = ((True, "The log as a stream at `/api/v1/logs`"), (True, "A reader that falls behind loses lines"),
            (True, "A setting, off by default"), (True, "Readers let go when the backend stops"),
            (True, "Tests that the stream never carries a key"),
            (True, "Try it in a real browser: Chrome printed the start-up lines and each new request"))
PLAN_REQ17 = ["17", "The backend's log shown in the browser's developer console", "ADR 18", "14"]
README_LOG = ("To read the same lines in the browser, turn on **Show the backend's log in the browser console** under "
              "**Settings** and open the developer console")
# the fields of one line: the keys of ADR 18's JSON, of the line `Stream.emit` builds in logs.py, and of `LogLine`
# in backendLog.ts, which also has `earlier`
LINE_FIELDS = ("id", "time", "level", "request", "logger", "message")
# `methodFor` in backendLog.ts, whole; and what it maps (None: every other level)
METHOD_FOR_SRC = ("export function methodFor(level: string): Method {\n"
                  '  if (level === "ERROR" || level === "CRITICAL") return "error";\n'
                  '  if (level === "WARNING") return "warn";\n'
                  '  if (level === "INFO") return "info";\n'
                  '  return "debug";\n}')
METHOD_FOR = (("ERROR", "error"), ("CRITICAL", "error"), ("WARNING", "warn"), ("INFO", "info"), (None, "debug"))
# lines the diagram's sentences about the code rest on: each must be in its file exactly once, or as often as given
LOG_CODE = (
    (LOGS_PY, "KEPT_LINES = 200"), (LOGS_PY, "READER_LINES = 1000"), (LOGS_PY, "MAX_READERS = 4"),
    (LOGS_PY, "HEARTBEAT_SECONDS = 15"),
    (LOGS_PY, "class Stream(logging.Handler):"),
    (LOGS_PY, "        self._kept: deque[dict[str, Any]] = deque(maxlen=KEPT_LINES)"),
    (LOGS_PY, "        root.addHandler(_stream)"),
    (LOGS_PY, "        if len(self._lines) >= READER_LINES:"),
    (LOGS_PY, "            if self.ended or len(self._readers) >= MAX_READERS:"),
    (LOGS_PY, '            return reader, [line for line in self._kept if line["id"] > after]'),
    (LOGS_PY, '    data = json.dumps({**line, "earlier": True} if earlier else line, ensure_ascii=False)'),
    (LOGS_PY, '                yield f"event: dropped\\ndata: {dropped}\\n\\n"'),
    (LOGS_PY, '                yield ": still here\\n\\n"'),
    (LOGS_PY, "    source: Stream, after: int = 0, heartbeat: float = HEARTBEAT_SECONDS"),
    (APP_PY, 'router = APIRouter(prefix="/api/v1")'),
    (APP_PY, '@router.get("/logs")'),
    (APP_PY, "async def log_stream("),
    (APP_PY, "    request: Request, last_event_id: str | None = Header(default=None)"),
    (APP_PY, "    _local_only(request)", 2),            # the log stream and the clear button: refused when hosted
    (APP_PY, "    if request.app.state.mode != LOCAL:"),
    (APP_PY, "        raise AceError(NOT_HOSTED, 403)"),
    (APP_PY, 'NOT_HOSTED = "This is not offered on a hosted copy."'),
    (APP_PY, '            "Too many pages are reading the log. Close one and try again.", 429'),
    (APP_PY, '        log.warning("A log reader was refused: %d are already reading", logs.MAX_READERS)'),
    (APP_PY, '    log.debug("A log reader joined: %d reading", logs.stream().readers)'),
    (APP_PY, '            log.debug("A log reader left: %d reading", logs.stream().readers)'),
    # once, for the log stream; the analysis stream sets the same type and header, on lines of their own
    (APP_PY, '        media_type="text/event-stream",'),
    (APP_PY, '        stream(), media_type="text/event-stream", headers={"Cache-Control": "no-store"}'),
    (LOGGED_PY, 'LOG_STREAM = "/api/v1/logs"'),
    (LOGGED_PY, "        level = logging.INFO if path.startswith(API) and path not in self.quiet else logging.DEBUG"),
    (MAIN_PY, "class Server(uvicorn.Server):"),
    (MAIN_PY, "        logs.stream().end()"),
    (MAIN_PY, "        timeout_graceful_shutdown=2,"),
    (BACKENDLOG_TS, 'export const LOG_ADDRESS = "/api/v1/logs";'),
    (BACKENDLOG_TS, "  return `ace ${line.time} ${line.level.padEnd(7)} ${line.request} ${line.logger}: ${line.message}`;"),
    (BACKENDLOG_TS, '        ? "ace: reading the backend\'s log again."'),
    (BACKENDLOG_TS, '        : "ace: showing the backend\'s log. Turn it off under Settings.",'),
    (BACKENDLOG_TS, '    if (!broken) out.warn("ace: the backend\'s log can\'t be read. Trying again.");'),
    (BACKENDLOG_TS, "    out.warn(`ace: ${event.data} log lines were left out, because they came too fast to read.`);"),
    (BACKENDLOG_TS, "    out[methodFor(line.level)](textOf(line));"),
    (APP, 'const LOG_KEY = "ace.log";'),
    (APP, '  const [showLog, setShowLog] = useRemembered(LOG_KEY, (saved) => saved === "true");'),
    (APP, "    if (!showLog || hosted) return;"),       # a hosted copy does not follow the stream (ADR 21)
    (APP, '  const hosted = visitor.mode === "hosted";'),
    (SETTINGS_TSX, "        {!hosted && (", 1),
    (APP, "    return follow(() => new EventSource(LOG_ADDRESS), console);"),
    (SETTINGS_TSX, "              Show the backend&apos;s log in the browser console"),
)
# the tests of the stream (backend/tests/test_logs.py, those named for the stream or its readers) and of the page's
# part (frontend/src/app/backendLog.test.ts, all of its tests)
LOG_TESTS_PY = ("test_stream_sends_kept_lines_first_then_new_ones",
                "test_stream_keeps_only_the_latest_lines_and_resumes_after_an_id",
                "test_a_slow_reader_loses_the_oldest_lines_and_is_told_how_many",
                "test_a_quiet_stream_shows_it_is_still_there", "test_a_fifth_reader_is_refused",
                "test_the_stream_never_carries_a_key", "test_ending_the_stream_lets_every_reader_go")
LOG_TESTS_TS = ("writes a line as the terminal shows it, after the word ace",
                "prints each line by its level and stops when asked",
                "says once that the log can't be read, and when it can again",
                "says how many lines were left out")
STATUS_18 = "Accepted"
# the picture's own claims, each resting on a constant or a line checked above
ENV_LEVEL = "ACE_LOG_LEVEL"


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


def plan_items(text, heading):
    return tuple((ln[3] == "x", ln[6:]) for ln in section(text, "PLAN.md", heading) if ln.startswith("- ["))


def sections(rel):
    """A record's sections in order: (heading, [("p", text) | ("li", text) | ("table", head, rows)])."""
    lines = records.read(rel).split("\n")
    out, i = [], 0
    while i < len(lines) and not lines[i].startswith("## "):
        i += 1
    if i == len(lines):
        raise records.RecordError(f"{rel}: no section")
    while i < len(lines):
        ln = lines[i]
        if re.fullmatch(r"#{2,3} .+", ln):
            out.append((ln.lstrip("# "), []))
        elif ln.startswith("- "):
            out[-1][1].append(("li", records.plain(ln[2:])))
        elif ln.lstrip().startswith("```"):
            body, i = [], i + 1
            while not lines[i].lstrip().startswith("```"):
                body.append(lines[i].strip())
                i += 1
            out[-1][1].append(("code", ln.strip()[3:], tuple(body)))
        elif ln.lstrip().startswith("|"):
            rows = []
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                rows.append([records.plain(x.strip()) for x in lines[i].strip().strip("|").split("|")])
                i += 1
            if len(rows) < 3 or not set("".join(rows[1])) <= set("-: "):
                raise records.RecordError(f"{rel}: a table under {out[-1][0]!r} is not a header, a rule and rows")
            out[-1][1].append(("table", rows[0], rows[2:]))
            continue
        elif ln.strip():
            if ln[0] in " \t#>":
                raise records.RecordError(f"{rel}: a line this diagram cannot place: {ln!r}")
            out[-1][1].append(("p", records.plain(ln)))
        i += 1
    return out


def shape(secs):
    return tuple((h, sum(1 for b in bl if b[0] == "p"), sum(1 for b in bl if b[0] == "li"),
                  tuple(len(b[2]) for b in bl if b[0] == "table")) for h, bl in secs)


class Record:
    def __init__(self, rel, expected):
        self.rel = rel
        self.secs = sections(rel)
        records.expect(f"{rel}: its sections, paragraphs, bullets and table rows", shape(self.secs), expected)
        self.by = dict(self.secs)

    def li(self, heading):
        return [b[1] for b in self.by[heading] if b[0] == "li"]

    def p(self, heading):
        return [b[1] for b in self.by[heading] if b[0] == "p"]

    def table(self, heading, n=0):
        t = [b for b in self.by[heading] if b[0] == "table"][n]
        return t[1], t[2]

    def blocks(self):
        return tuple((h, b[1], b[2]) for h, bl in self.secs for b in bl if b[0] == "code")


def phase(n, title):
    """PLAN.md: a phase's items as (ticked, text) and its "Done when" sentence."""
    lines = records.read("PLAN.md").split("\n")
    head = f"### {n}. {title}"
    if head not in lines:
        raise records.RecordError(f"PLAN.md: no heading {head!r}")
    items, done = [], None
    for ln in lines[lines.index(head) + 1:]:
        if ln.startswith("#"):
            break
        m = re.fullmatch(r"- \[([ x])\] (.+)", ln)
        if m:
            items.append((m.group(1) == "x", records.plain(m.group(2))))
        elif ln.startswith("**Done when**"):
            done = records.plain(ln)
        elif ln.strip():
            raise records.RecordError(f"PLAN.md, phase {n}: a line this diagram cannot place: {ln!r}")
    if not items or done is None:
        raise records.RecordError(f"PLAN.md, phase {n}: no items, or no Done when")
    return items, done


def interface(src, rel, name):
    m = re.search(r"^export interface " + name + r" \{\n(.*?)\n\}$", src, re.S | re.M)
    if not m:
        raise records.RecordError(f"{rel}: no interface {name}")
    return tuple(re.findall(r"^  (\w+)\??:", m.group(1), re.M))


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

    for rel, line in ((ADR17, A17_AMENDED), (ADR18, A18_AMENDED)):
        ls = [ln for ln in records.read(rel).split("\n") if ln.strip()]
        if line not in ls or ls[ls.index(line) + 1] != "## Consequences":
            raise records.RecordError(f"{rel}: its last paragraph before Consequences is no longer ADR 21's amendment")
    hosted_tests = records.read("backend/tests/test_hosted.py")
    for name in HOSTED_LOG_TESTS:
        if not re.search(rf"^def {name}\(", hosted_tests, re.M):
            raise records.RecordError(f"backend/tests/test_hosted.py: no {name}")

    # ---- the plan
    plan = records.read("PLAN.md")
    for line in (PLAN_REQ16, PLAN_LOGGING):
        if line not in plan.split("\n"):
            raise records.RecordError(f"PLAN.md: no longer has the line {line!r}")
    out["phase13"] = plan_items(plan, "### 13. Console logging")
    records.expect("PLAN.md, phase 13: its boxes, every one ticked",
                   (len(out["phase13"]), all(t for t, _ in out["phase13"])), (PLAN_PHASE13, True))
    return out


def read_log(a18):
    """ADR 18 against the code: every line of LOG_CODE, `methodFor`, the fields of a line, the tests' names."""
    records.expect(f"{ADR18}: its fenced blocks", a18.blocks(), A18_BLOCKS)
    src = {}
    for rel, line, *times in LOG_CODE:
        src.setdefault(rel, records.read(rel))
        n = len(re.findall(r"^" + re.escape(line) + r"$", src[rel], re.M))
        if n != (times[0] if times else 1):
            raise records.RecordError(f"{rel}: the line {line!r} is there {n} times, which the diagram does not expect")
    ts = src[BACKENDLOG_TS]
    if METHOD_FOR_SRC not in ts:
        raise records.RecordError(f"{BACKENDLOG_TS}: `methodFor` is no longer as the diagram holds it")
    found = []
    for ln in METHOD_FOR_SRC.split("\n")[1:-1]:
        method = re.search(r'return "(\w+)";', ln).group(1)
        found += [(lv, method) for lv in re.findall(r'level === "(\w+)"', ln)] or [(None, method)]
    records.expect(f"{BACKENDLOG_TS}: what `methodFor` maps", tuple(found), METHOD_FOR)
    by_level = dict(found)
    mhead, mrows = a18.table("The page")
    records.expect("ADR 18, The page: the table's columns", mhead, A18_METHODS_HEAD)
    own = []
    for level_cell, method_cell in mrows:
        levels = re.findall(r"`(\w+)`", level_cell)
        methods = {by_level.get(lv, by_level[None]) for lv in levels}
        if not levels or methods != {method_cell.strip("`").removeprefix("console.")}:
            raise records.RecordError(f"ADR 18, The page: the row {level_cell!r} does not match `methodFor`")
        own.append(" and ".join(f"`{lv}`" for lv in levels) + " → `" + methods.pop() + "`"
                   + ("" if all(lv in by_level for lv in levels) else ", by its last line: every other level"))
    named = {lv for cell, _ in mrows for lv in re.findall(r"`(\w+)`", cell)}
    extra = tuple(lv for lv, _ in found if lv and lv not in named)
    records.expect("levels `methodFor` names that ADR 18's table does not", extra, ("CRITICAL",))

    sample = json.loads(A18_BLOCKS[0][2][0])
    records.expect("ADR 18's JSON line: its keys", tuple(sample), LINE_FIELDS)
    emit = re.search(r"                line = \{\n(.*?)\n                \}", src[LOGS_PY], re.S)
    if not emit:
        raise records.RecordError(f"{LOGS_PY}: no `line = {{...}}` in Stream.emit")
    records.expect(f"{LOGS_PY}: the keys of a line", tuple(re.findall(r'^ +"(\w+)": ', emit.group(1), re.M)),
                   LINE_FIELDS)
    records.expect(f"{BACKENDLOG_TS}: LogLine", interface(ts, BACKENDLOG_TS, "LogLine"), LINE_FIELDS + ("earlier",))
    text = A18_BLOCKS[1][2][0]
    want = (f"ace {sample['time']} {sample['level'].ljust(7)} {sample['request']} {sample['logger']}: "
            f"{sample['message']}")
    records.expect("ADR 18's text line against its JSON line, joined as `textOf` joins them", text, want)
    if text.removeprefix("ace ") not in records.read("docs/adr/0017-console-logging.md"):
        raise records.RecordError("ADR 17 no longer shows the line ADR 18 shows after the word ace")
    if "`CRITICAL` is not used" not in records.read("docs/adr/0017-console-logging.md"):
        raise records.RecordError("ADR 17 no longer says '`CRITICAL` is not used'")
    if f"**{A18_SETTING}**" not in records.read(ADR18):
        raise records.RecordError(f"{ADR18}: no setting named {A18_SETTING!r}")
    if " ".join(README_LOG.split()) not in " ".join(records.read("README.md").split()):
        raise records.RecordError(f"README.md: no longer says {README_LOG!r}")
    # the page prints only through `follow`: no other use of the console under frontend/src
    for p in sorted((records.ROOT / "frontend/src").rglob("*.ts*")):
        if p.name.endswith((".test.ts", ".test.tsx")):
            continue
        rel = p.relative_to(records.ROOT).as_posix()
        uses = len(re.findall(r"\bconsole(?:\.\w|\)|\[)", p.read_text(encoding="utf-8")))
        if uses != (1 if rel == APP else 0):
            raise records.RecordError(f"{rel}: it uses the console {uses} times, which this diagram does not expect")
    tests = records.read("backend/tests/test_logs.py")
    records.expect("backend/tests/test_logs.py: its tests of the stream",
                   tuple(t for t in re.findall(r"^def (test_\w+)\(", tests, re.M)
                         if re.search(r"stream|reader", t)), LOG_TESTS_PY)
    records.expect("frontend/src/app/backendLog.test.ts: its tests",
                   tuple(re.findall(r'^it\("([^"]+)"', records.read("frontend/src/app/backendLog.test.ts"), re.M)),
                   LOG_TESTS_TS)
    head, reqs = records.md_table("PLAN.md", "## Requirements")
    records.expect("PLAN.md, Requirements: row 17", [records.plain(x) for x in reqs[16]], PLAN_REQ17)
    return own


# ---------------------------------------------------------------------------------------------- layout helpers
def row_cards(c, x, y, w, gap, specs, size=S, widths=None):
    """A row of cards of equal height, measured over every card in the row. specs: (title, body, accent, kwargs)."""
    n = len(specs)
    ws = widths or [(w - (n - 1) * gap) / n] * n
    h = max(c.card(0, 0, cw, t, b, draw=False, size=size, **{k_: v for k_, v in k.items() if k_ != "dash"})
            for cw, (t, b, _, k) in zip(ws, specs))
    cx = x
    for cw, (t, b, acc, k) in zip(ws, specs):
        c.card(cx, y, cw, t, b, accent=acc, h=h, size=size, **k)
        cx += cw + gap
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


def sub(c, x, y, title, accent="ink"):
    c.text(x, y + 17, title, 17, accent, bold=True)
    return y + 36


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


def picture(c, X0, y, WW, a17, a18):
    """One line's way: the backend's parts, the level, the terminal; the stream, the page, the browser's console."""
    K = dict(LOG_CONSTANTS)
    PG = 90
    cw = (WW - 3 * PG) / 4
    xs = [X0 + i * (cw + PG) for i in range(4)]
    setting = a18.li("The page")[0]
    spec = {
        "parts": ("The backend writes a line", [
            "ADR 17, What is logged, names nine kinds of event: " + ", ".join(e[0].lower() + e[1:] for e in ADR17_EVENTS)
            + ". Its table is drawn whole below.",
            "**Every policy invocation is logged, allowed or not**, and every request to the API (ADR 17, What is "
            "logged).",
            "The code, read at build time: `guard.py` logs each decision in `_ask` and in `choose`; "
            "`api/logged.py` logs each request.",
        ], "teal"),
        "level": ("One level decides what is shown", [
            a17["paras"]["### Levels"][0] + " (ADR 17, Levels.)",
            "Five levels: " + code_list(LOG_LEVEL_NAMES) + ". The last two are not shown by default.",
            "The code, read at build time: `DEFAULT_LEVEL` is `" + K["DEFAULT_LEVEL"].strip("'") + "`; the logger "
            "`ace` is set to the level chosen and the root logger to `WARNING`.",
        ], "teal"),
        "terminal": ("The terminal", [
            "`" + re.sub(r" {2,}", lambda m: "\u00a0" * len(m.group()), ADR17_FORMAT) + "`",
            "One line an event: time, level, request ID, logger, message (ADR 17, Format).",
            "The code, read at build time: `StreamHandler(sys.stderr)`.",
        ], "teal"),
        "keys": ("No key, at any level", [
            a17["paras"]["### Keys"][0] + " (ADR 17, Keys.)",
            "The code, read at build time: a key that reaches a line is replaced by `" + K["HIDDEN"].strip("'")
            + "` (`HIDDEN` in `logs.py`).",
            a18.p("Keys and callers")[0] + " (ADR 18, Keys and callers.)",
        ], "red"),
        "stream": ("The stream: `GET /api/v1/logs`", [
            f"The last {K['KEPT_LINES']} lines are kept and sent first; at most {K['MAX_READERS']} pages read at "
            f"once; each reader has a queue of {K['READER_LINES']} lines and loses the oldest when it is full; a comment every "
            f"{K['HEARTBEAT_SECONDS']} seconds shows it is still there (ADR 18, The stream; the four numbers are "
            "`logs.py`'s, read at build time).",
            "The same lines the terminal shows, at the level `" + ENV_LEVEL + "` allows (ADR 18, The stream).",
        ], "teal"),
        "page": ("The page, while the setting is on", [
            setting + " (ADR 18, The page.)",
            "The code, read at build time: `App.tsx` opens an `EventSource` on `/api/v1/logs` only while the "
            "setting is on, and remembers it under `ace.log`.",
        ], "brown"),
        "console": ("The browser's developer console", [
            "`" + re.sub(r" {2,}", lambda m: "\u00a0" * len(m.group()), A18_BLOCKS[1][2][0]) + "`",
            "The same line after the word `ace`, printed by `console.error`, `console.warn`, `console.info` or "
            "`console.debug` by its level (ADR 18, The page; the table is drawn whole below).",
        ], "brown"),
    }

    def height(key, w=cw):
        t, b, _ = spec[key]
        return c.card(0, 0, w, t, b, draw=False, size=S)

    def draw(key, x, yy, h, w=cw):
        t, b, acc = spec[key]
        c.card(x, yy, w, t, b, accent=acc, h=h, size=S)

    RG = 44
    h_top = max(height("stream"), height("page"))
    h_bot = max(height("terminal"), height("console"))
    h_left = max(height("parts"), height("level"), h_top + RG + h_bot)
    h_bot = h_left - RG - h_top
    c.region(xs[0] - 20, y, 3 * cw + 2 * PG + 40, h_left + 68, "The backend process (ADR 17)", "teal")
    c.region(xs[3] - 20, y, cw + 40, h_left + 68, "The browser, on this machine (ADR 18)", "brown")
    y += 40
    yb = y + h_top + RG
    draw("parts", xs[0], y, h_left)
    draw("level", xs[1], y, h_left)
    draw("stream", xs[2], y, h_top)
    draw("page", xs[3], y, h_top)
    draw("terminal", xs[2], yb, h_bot)
    draw("console", xs[3], yb, h_bot)
    mid = y + h_left / 2
    c.arrow([(xs[0] + cw, mid), (xs[1], mid)], "teal", label="a line")
    c.arrow([(xs[1] + cw, y + h_top / 2), (xs[2], y + h_top / 2)], "teal", label="the same lines")
    c.arrow([(xs[1] + cw, yb + h_bot / 2), (xs[2], yb + h_bot / 2)], "teal", label="shown at this level")
    c.arrow([(xs[2] + cw, y + h_top / 2), (xs[3], y + h_top / 2)], "brown", label="server-sent events")
    c.arrow([(xs[3] + cw / 2, y + h_top), (xs[3] + cw / 2, yb)], "brown")
    y += h_left + 28 + 26
    t, b, acc = spec["keys"]
    y += c.card(X0, y, WW, t, b, accent=acc, size=S) + 24
    return y


# ---------------------------------------------------------------------------------------------- the diagram
def build():
    adrs = {a["n"]: a for a in records.adrs()}
    a17 = read_adr17(adrs)
    records.expect(f"{adrs[18]['file']}: its status", adrs[18]["status"], STATUS_18)
    a18 = Record(ADR18, SHAPE_18)
    p14, done14 = phase(14, "The log in the browser's console")
    records.expect("PLAN.md, phase 14",
                   tuple((t, next((s for _, s in PHASE_14 if x.startswith(s)), x)) for t, x in p14), PHASE_14)
    methods_own = read_log(a18)

    c = Canvas(ID, "Logging: the console log, and the same log in the browser's console",
               "What the backend logs, at which of five levels, and where a line goes: to the terminal the backend "
               "was started in (ADR 17), and, while a setting is on, as a stream to the page, which prints it in the "
               "browser's developer console (ADR 18). Every policy invocation and every request to the API is a "
               "line. **No API key is logged at any level, and the stream carries the same lines.** Both records "
               "are drawn in full, in their own words; the columns marked as the code's are read from the code when "
               "this is built.",
               W, "docs/adr/0017-console-logging.md and docs/adr/0018-log-in-the-browser-console.md (every section, "
               "bullet, table and fenced line); PLAN.md, Requirements rows 16 and 17, phases 13 and 14, Testing "
               "(Logging); README.md, Read the log (its sample line and the sentence on the setting). Read as a "
               "check: backend/ace/logs.py, api/logged.py, api/app.py, policy/guard.py, graph/analysis.py, "
               "graph/chat.py and __main__.py; frontend/src/app/backendLog.ts, App.tsx and SettingsDialog.tsx; the "
               "names of the tests in backend/tests/test_logs.py and frontend/src/app/backendLog.test.ts")
    X0, X1 = c.x0, c.x1
    WW = X1 - X0
    y = c.y
    G = 30

    # ================================================================================== status strip
    y = status_strip(c, X0, X1, y, [
        ("ADR 17", a17["adr"]["status"].lower(), a17["adr"]["date"].replace("-", ".")),
        ("ADR 18", adrs[18]["status"].lower(), adrs[18]["date"].replace("-", ".")),
        ("Every policy invocation logged with its result (PLAN.md, phase 13)", "built", ""),
        ("What each level shows; a key hidden at every level (PLAN.md, Testing)", "tested", ""),
        ("The log read in the terminal on a real run", ("No record of a run", "grey", "2 3"), ""),
        ("PLAN.md, phase 14: the log as a stream, and the setting", "built",
         f"{sum(t for t, _ in p14)} of {len(p14)} items ticked"),
        ("The stream never carries a key (PLAN.md, phase 14; Testing, Logging)", "tested", ""),
        ("In Chrome: the start-up lines and each new request (PLAN.md, phase 14)", "tried", ""),
        ("On a hosted copy: `TRACE` and the stream refused, the user's hash on a line (ADR 21; PLAN.md, phase 17)",
         "tested", "a pretend sign-in"),
    ])
    y += c.para(X0, y, WW,
                "**Accepted means decided; built is what PLAN.md ticks; tested means the automated tests, which use "
                "a fake model.** No record says the log in the terminal (ADR 17) was read on a real run, so it is "
                "drawn built and tested, not tried. **The log in the browser's console (ADR 18) is built, tested and "
                f"tried**: PLAN.md, phase 14, ticks its tests and \"{p14[-1][1]}\". That last box is the only run "
                "for real the records state, and the diagram draws as tried only what it says. The diagram ran no "
                "browser and no backend, and reads no log. Until 2026.12.17 these two records were drawn on "
                + linked(poster_link("B4"), "B4") + " and " + linked(poster_link("C1"), "C1") + ".",
                14.5, "muted") + 30

    # ================================================================================== the picture
    y = band(c, X0, y, "One line of the log, from the backend to the terminal and to the browser's console")
    y = picture(c, X0, y, WW, a17, a18)
    y += c.legend(X0, y, [
        ("box", "teal", "the backend: what logs, the level, the terminal, the stream"),
        ("box", "brown", "the page and the browser's console"),
        ("box", "red", "what is never on a line: a key"),
        ("arrow", "teal", "a line of the log"),
    ]) + 44

    # ================================================================================== ADR 17
    P, B = a17["paras"], a17["bullets"]
    y = band(c, X0, y, "ADR 17. Log to the console at five levels", status=a17["adr"]["status"].lower(),
             extra=a17["adr"]["date"].replace("-", "."))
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
            "The diagram's own count: nine panels, each with a check before and a check after, are "
            "18 decisions, as the first point says. `api/logged.py` has the statuses 403, 411 and 413, and 500 "
            "or more, as the third point says (read at build time)."], "teal", {}),
        ("Keys (ADR 17): four things enforce it", [P["### Keys"][0]] + B["### Keys"] + [
            P["### Keys"][1],
            "The code, read at build time: `PRIVATE` is `/api/v1/settings`; `HIDDEN` is `"
            + dict(LOG_CONSTANTS)["HIDDEN"].strip("'") + "`; the root logger is set to `WARNING` and only `ace` to the "
            "level chosen. B5 draws where a key goes and never goes."], "red", {}),
        ("Not included (ADR 17)", B["### Not included"] + [
            "**Since ADR 18:** ADR 17's status line says \"ADR 18 lets the page show this log in the browser's "
            "console\". ADR 18, What changes in ADR 17: \"" + A18_CHANGES + "\" ADR 18 is drawn whole below.",
            P["### Not included"][0],
            "The code, read at build time: `logs.py` turns `TRACE` into `DEBUG` when `ACE_MODE` is `hosted`, and "
            "says \"ACE_LOG_LEVEL=TRACE is refused on a hosted copy. Using DEBUG.\"; it writes the request's ID as "
            "the ID, then `u:` and the user's tag, when there is one; `api/logged.py` has `HEALTH`, which `app.py` "
            "passes as `quiet` on a hosted copy. Tests of these names exist in `test_hosted.py`: "
            + code_list(HOSTED_LOG_TESTS[1:]) + ". **Tested, with a pretend sign-in; no hosted copy has run** "
            "(ADR 21, which B9 draws whole)."],
         "grey", {"dash": "6 4"}),
    ]) + 30
    y += row_cards(c, X0, y, WW, 40, [
        ("Consequences (ADR 17)", B["## Consequences"] + [
            "The code, read at build time: `MAX_SHOWN` is `" + dict(LOG_CONSTANTS)["MAX_SHOWN"] + "`; `__main__.py` "
            "starts uvicorn with `access_log=False`."], "teal", {}),
        ("Alternatives (ADR 17)", B["## Alternatives"], "grey", {}),
    ]) + 30

    # ================================================================================== ADR 18, section by section
    y = band(c, X0, y, "ADR 18. Show the backend's log in the browser's developer console",
             status=adrs[18]["status"].lower(), extra=adrs[18]["date"].replace("-", "."))
    y += c.para(X0, y, WW,
                "Every section of the record, in its own words, with its table and its two fenced lines. **The columns "
                "and sentences marked as the code's are the diagram's own**: what `backend/ace/logs.py`, `api/app.py`, "
                "`api/logged.py`, `__main__.py` and the page's `backendLog.ts`, `App.tsx` and `SettingsDialog.tsx` say, "
                "each an exact line read when this is built. Nothing is run. ADR 17, which this record adds to, is "
                "drawn whole above.", 14.5, "muted") + 18
    y += row_cards(c, X0, y, WW, G, [
        ("Context", a18.p("Context"), "grey", {}),
        ("Decision", a18.p("Decision") + [
            "PLAN.md, Requirements, row 17: \"" + PLAN_REQ17[1] + "\", ADR 18, phase 14."], "teal",
         {"status": "built"}),
        ("PLAN.md, phase 14: The log in the browser's console",
         [("[[blue|ticked]] " if t else "[[red|open]] ") + x for t, x in p14] + [done14], "teal",
         {"status": "tried"}),
    ], widths=[(WW - 2 * G) * 0.36, (WW - 2 * G) * 0.26, (WW - 2 * G) * 0.38]) + 12
    y += c.para(X0, y, WW,
                "**Built**: the first four boxes. **Tested**: the fifth; the diagram finds "
                f"{len(LOG_TESTS_PY)} tests of the stream by name in `backend/tests/test_logs.py`, among them "
                f"`test_the_stream_never_carries_a_key`, and {len(LOG_TESTS_TS)} in `backendLog.test.ts`, and did not "
                "read what they assert. **Tried**: the last box, a run in a real browser, for what it says: Chrome, "
                "the start-up lines, each new request. No record says a reader was seen to reconnect, fall behind or "
                "be refused in a real run, or names the backend's level on that run.", 14, "muted") + 30

    def code_text(line):
        return "`" + re.sub(r" {2,}", lambda m: "\u00a0" * len(m.group()), line) + "`"

    sw_ = 1360
    y = sub(c, X0, y, "Decision: The stream (ADR 18's nine points, whole; the right column is the diagram's own)", "teal")
    st = a18.li("The stream")
    st_code = [
        "`api/app.py`: the router's prefix is `/api/v1` and the route is `@router.get(\"/logs\")`, sent as "
        "`text/event-stream`. `LOG_STREAM` in `api/logged.py` and `LOG_ADDRESS` in `backendLog.ts` are both "
        "`/api/v1/logs`.",
        "`logs.py`: `Stream` is a `logging.Handler`, added to the root logger by `logs.stream()`. The diagram did "
        "not check which levels reach it.",
        "`logs.py`: a line has the keys " + ", ".join(f"`{k}`" for k in LINE_FIELDS) + ", the same as the record's "
        "JSON and as `LogLine` in `backendLog.ts`, which also has `earlier`. Each event carries `id:` and `data:`.",
        "`logs.py`: `KEPT_LINES = 200`, the length of the kept lines; a kept line is sent with `\"earlier\": true`.",
        "`api/app.py`: `log_stream` reads the header `Last-Event-ID`; `logs.py` sends the kept lines whose `id` is "
        "above it.",
        "`logs.py`: `HEARTBEAT_SECONDS = 15`; the comment sent is `: still here`.",
        "`logs.py`: `READER_LINES = 1000`; a full reader drops its oldest line and counts it, and the count is sent "
        "as an event named `dropped`.",
        "`logs.py`: `MAX_READERS = 4`. `api/app.py` answers 429, \"Too many pages are reading the log. Close one "
        "and try again.\"",
        "`__main__.py`: `Server.handle_exit` calls `logs.stream().end()` before uvicorn's own; "
        "`timeout_graceful_shutdown=2`, \"in case a reader does not let go\" (its comment).",
    ]
    records.expect("ADR 18, The stream: one sentence on the code for each point", len(st), len(st_code))
    st[2] += "\n" + code_text(A18_BLOCKS[0][2][0])
    y += c.table(X0, y, [("ADR 18, The stream", sw_), ("The code, read at build time", WW - sw_)],
                 [[a, b] for a, b in zip(st, st_code)], size=S, accent="teal", anchor="log-stream") + 34

    y = sub(c, X0, y, "Decision: The page (ADR 18's five points and its table, whole; the right columns are the "
            "diagram's own)", "brown")
    pg = a18.li("The page")
    pg_code = [
        f"`SettingsDialog.tsx`: a checkbox labelled \"{A18_SETTING}\". `App.tsx` remembers it under `ace.log` and "
        "reads anything but `\"true\"` as off; while it is off the effect returns before it opens an `EventSource`.",
        "`backendLog.ts`: `methodFor`, compared with the record's table on the right.",
        "`backendLog.ts`: `textOf` joins `ace`, the time, the level padded to 7, the request and the logger. The "
        "record's line is its own JSON line joined that way, and is ADR 17's line after the word `ace` (both "
        "compared at build time).",
        "`backendLog.ts`: \"ace: the backend's log can't be read. Trying again.\", once until the stream opens "
        "again; then \"ace: reading the backend's log again.\"",
        "`App.tsx` passes the console to `follow`, and no other file under `frontend/src` uses it. "
        "[[amber|The diagram's own observation]]: `follow` prints four lines of its own, each starting `ace:`: "
        "the two above, \"ace: showing the backend's log. Turn it off under Settings.\" when the stream opens, and "
        "how many lines were left out. All four are about the stream, none about what the player did.",
    ]
    records.expect("ADR 18, The page: one sentence on the code for each point", len(pg), len(pg_code))
    pg[2] += "\n" + code_text(A18_BLOCKS[1][2][0])
    pw_ = WW - 760 - 50
    yl = y + c.table(X0, y, [("ADR 18, The page", pw_ * 0.5), ("The code, read at build time", pw_ * 0.5)],
                     [{"cells": [a, b], "accent": "brown"} if i == 0 else [a, b]
                      for i, (a, b) in enumerate(zip(pg, pg_code))], size=S, accent="brown", anchor="log-page")
    mhead, mrows = a18.table("The page")
    mx = X0 + pw_ + 50
    yr = y + c.table(mx, y, [(mhead[0], 220, {"bold": True}), (mhead[1], 200), ("`methodFor` in `backendLog.ts`", 340)],
                     [r + [o] for r, o in zip(mrows, methods_own)], size=S, accent="brown", anchor="log-methods") + 14
    yr += c.para(mx, yr, 760,
                 "The first two columns are ADR 18's table, whole. [[amber|The diagram's own observation]]: "
                 "`methodFor` also sends `CRITICAL` to `console.error`, a level the table does not list; ADR 17 says "
                 "\"`CRITICAL` is not used\".", 13.5, "muted")
    y = max(yl, yr) + 34

    kc = a18.p("Keys and callers")
    y += row_cards(c, X0, y, WW, G, [
        ("Decision: Keys and callers", [kc[0]] + a18.li("Keys and callers") + [
            kc[1],
            "The diagram's own reading: `test_the_stream_never_carries_a_key` is in `backend/tests/test_logs.py`. "
            "It did not read what the test asserts, or the check on callers, which B1 draws from ADR 1. B5 draws "
            "where a key goes and never goes."], "red", {"status": "tested"}),
        ("Decision: The stream's own request", a18.p("The stream's own request") + [
            "The code, read at build time: `api/logged.py` logs a request under `/api/v1` at `INFO` unless its path "
            "is `LOG_STREAM`, which is `DEBUG`. `api/app.py` logs \"A log reader joined\" and \"A log reader left\" "
            "at `DEBUG`, and \"A log reader was refused\" at `WARNING`."], "teal", {"status": "built"}),
        ("Decision: What changes in ADR 17", a18.p("What changes in ADR 17") + [
            "ADR 17's status line now ends: \"" + records.plain(adrs[17]["status_note"]).split("). ", 1)[-1]
            + "\". ADR 17 is drawn whole above, with this beside its Not included.",
            "The second paragraph is ADR 21's amendment. A test named `" + HOSTED_LOG_TESTS[0] + "` exists in "
            "`test_hosted.py` (checked at build, not what it asserts). The code, read at build time: `app.py` answers "
            "the stream with 403 and \"This is not offered on a hosted copy.\" when the mode is not local; "
            "`App.tsx` does not follow the stream when the visitor's mode is `hosted`, and `SettingsDialog.tsx` "
            "leaves the setting out. B9 draws ADR 21 whole."], "grey", {}),
    ]) + 30
    y += row_cards(c, X0, y, WW, G, [
        ("Consequences", a18.li("Consequences") + [
            "The code, read at build time: `KEPT_LINES = 200` in `logs.py`; `frontend/vite.config.ts` was not "
            "read."], "brown", {}),
        ("Alternatives: considered, not chosen", a18.li("Alternatives"), "grey", {"dash": "2 3"}),
    ]) + 50
    return c

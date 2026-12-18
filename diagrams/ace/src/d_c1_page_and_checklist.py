"""C1 — The page: panels, layout and the required checklist (ADR 11, ADR 12 and ADR 18, all three in full).

Reads at build time, strictly:
- docs/adr/0011 and 0012: every section, paragraph, bullet and table, drawn from the file's own words. SHAPE_11 and
  SHAPE_12 hold the sections and how many paragraphs, bullets and table rows each has; a section added, a bullet
  added or removed, or a table that grows fails the build until this diagram is amended.
- PLAN.md, phases 7 and 8 (their items and "Done when"); README.md, "Use the board and panels" (five of its
  bullets); docs/Lichess ACE Tutor.md, "Checklist Settings".
- frontend/src (TypeScript and CSS, by regex; nothing is run): the keys kept in localStorage, the names
  `checklist.ts` exports and its nine questions, the panel groups of `facts.ts`, the fields of the saved layout and
  checklist, the labels of the page's buttons, and the colours of facts and AI text.
Each is compared with a module-level literal, and the questions and colours with ADR 12's and ADR 11's tables.
- docs/adr/0018 (the backend's log in the browser's console): every section, bullet, table and fenced block
  (SHAPE_18, A18_BLOCKS); PLAN.md, phase 14 and requirement 17; README.md, Read the log. As a check on it, by exact
  line: backend/ace/logs.py, api/app.py, api/logged.py and __main__.py, and frontend/src/app/backendLog.ts, App.tsx
  and SettingsDialog.tsx (LOG_CODE, METHOD_FOR, LINE_FIELDS, LOG_TESTS_PY, LOG_TESTS_TS)."""
import json
import re

import records
from lib import Canvas, STATUS, text_width

ID, SLUG = "C1", "page-and-checklist"
RECORDS = ("ADR-11", "ADR-12", "ADR-18")     # drawn in full here: every section, table and bullet

W = 3000
S = 14

ADR11 = "docs/adr/0011-page-layout-and-colours.md"
ADR12 = "docs/adr/0012-required-checklist.md"
ADR18 = "docs/adr/0018-log-in-the-browser-console.md"
TUTOR = "docs/Lichess ACE Tutor.md"
LOGS_PY = "backend/ace/logs.py"
APP_PY = "backend/ace/api/app.py"
LOGGED_PY = "backend/ace/api/logged.py"
MAIN_PY = "backend/ace/__main__.py"
BACKENDLOG_TS = "frontend/src/app/backendLog.ts"
SETTINGS_TSX = "frontend/src/app/SettingsDialog.tsx"
APP = "frontend/src/app/App.tsx"
PANELS_TSX = "frontend/src/ace-panels/AcePanels.tsx"
CHECKLIST_TS = "frontend/src/ace-panels/checklist.ts"
FACTS_TS = "frontend/src/ace-panels/facts.ts"
LAYOUT_TS = "frontend/src/ace-panels/layout.ts"
PANELS_CSS = "frontend/src/ace-panels/panels.css"
STYLES_CSS = "frontend/src/app/styles.css"

# ---------------------------------------------------------------------------------------------- expectations
# (heading, paragraphs, bullets, rows of each table) of every section, as the files say on 2026.12.17
SHAPE_11 = (
    ("Context", 0, 3, ()),
    ("Decision", 0, 0, ()),
    ("Load and export on their own page", 0, 4, ()),
    ("Panels that resize and hide", 2, 9, (2,)),
    ("Colour by source", 0, 3, (2,)),
    ("Consequences", 0, 5, ()),
    ("Alternatives", 0, 4, ()),
)
SHAPE_12 = (
    ("Context", 3, 0, ()),
    ("Decision", 0, 0, ()),
    ("What completes an entry", 2, 0, (9,)),
    ("When it is required", 1, 2, (4,)),
    ("What waits for it", 0, 3, (3,)),
    ("How it fits with the cards", 0, 3, ()),
    ("Consequences", 0, 7, ()),
    ("Alternatives", 0, 5, ()),
)
SHAPE_18 = (
    ("Context", 3, 0, ()),
    ("Decision", 1, 0, ()),
    ("The stream", 0, 9, ()),
    ("The page", 0, 5, (4,)),
    ("Keys and callers", 2, 2, ()),
    ("The stream's own request", 1, 0, ()),
    ("What changes in ADR 17", 1, 0, ()),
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
    (APP_PY, "async def log_stream(last_event_id: str | None = Header(default=None)) -> StreamingResponse:"),
    (APP_PY, '            "Too many pages are reading the log. Close one and try again.", 429'),
    (APP_PY, '        log.warning("A log reader was refused: %d are already reading", logs.MAX_READERS)'),
    (APP_PY, '    log.debug("A log reader joined: %d reading", logs.stream().readers)'),
    (APP_PY, '            log.debug("A log reader left: %d reading", logs.stream().readers)'),
    # twice: the analysis stream and the log stream ("the mechanism the analysis stream already uses", ADR 18)
    (APP_PY, '        stream(), media_type="text/event-stream", headers={"Cache-Control": "no-store"}', 2),
    (LOGGED_PY, 'LOG_STREAM = "/api/v1/logs"'),
    (LOGGED_PY, "        level = logging.INFO if path.startswith(API) and path != LOG_STREAM else logging.DEBUG"),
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
    (APP, "    if (!showLog) return;"),
    (APP, "    return follow(() => new EventSource(LOG_ADDRESS), console);"),
    (SETTINGS_TSX, "          Show the backend&apos;s log in the browser console"),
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
# ADR 19, On the page (the record is drawn whole on B4): what is and is not remembered of a bot game
A19_REMEMBERED = ("The opponent, level and side are remembered in the browser. A game in progress is not: the page "
                  "reloads to the same moves with nobody playing.")
BOT_FIELDS = (("Opponent", ("kind", "level")), ("BotChoice", ("side",)))     # frontend/src/app/bot.ts
STATUSES = {11: "Accepted", 12: "Accepted", 18: "Accepted"}
# The diagram's own titles for the nine bullets of ADR 11, "Panels that resize and hide", in the file's order
PANEL_TITLES = ("Width", "Height", "Keys and reset", "Hide", "Maximize", "A category with nothing on show",
                "Show again", "Narrow screens", "Remembered")
# PLAN.md: (ticked, how the item starts) for phases 7 and 8
PHASE_7 = ((True, "Marks from the player, facts and tutor"), (True, "Chat that sees and draws marks"),
           (True, "Load / Export page"), (True, "Panels that resize, maximize and hide"),
           (True, "Blue facts and green AI analysis"))
PHASE_8 = ((True, "Settings: before my turn, on every ply, and which entries"),
           (True, "Cards that ask a question and cover their facts until **Done**"),
           (True, "Moves, stepping forward and automatic analysis wait"))
# README.md, "Use the board and panels": how the bullets drawn here start
README_BULLETS = ("Colours show the source", "Drag the lines between and under the panels", "**Checklist** makes you",
                  "**Reference** panels are optional", "**Load / Export** opens a page")
TUTOR_SETTINGS = ("Toggle: require checklist before turn", "Toggle: require checklist each ply",
                  "Toggles: choose which checklist entries are required")

# ---- the code
# every call on localStorage under frontend/src (tests left out): (file, method, argument)
STORAGE_CALLS = ((APP, "getItem", "key"), (APP, "setItem", "key"))
# the keys, sorted, with the constant that names each and the function that reads it back
STORAGE_KEYS = (("ace.bot", "BOT_KEY", "readBot"),        # the bot opponent of ADR 19, drawn on B4
                ("ace.checklist", "CHECKLIST_KEY", "readChecklist"),
                ("ace.layout", "LAYOUT_KEY", "readLayout"),
                ("ace.log", "LOG_KEY", None),             # read back in place: `(saved) => saved === "true"`
                ("ace.tablebase", "TABLEBASE_KEY", "readLookups"))
CHECKLIST_EXPORTS = (("interface", "Checklist"), ("interface", "Progress"), ("const", "ENTRIES"), ("const", "OFF"),
                     ("const", "NOT_STARTED"), ("const", "QUESTIONS"), ("const", "inUse"), ("const", "requiredFor"),
                     ("function", "nextAfter"), ("function", "readChecklist"))
CHECKLIST_FIELDS = ("myTurn", "everyPly", "side", "required")
PROGRESS_FIELDS = ("done", "skipped")
LAYOUT_FIELDS = ("hidden", "extra", "widths", "heights")
GROUPS = (("mpt", "Assess", ("material", "position", "time")),
          ("cca", "Calculate", ("checks", "captures", "attacks")),
          ("tps", "Evaluate", ("tactics", "plans", "strategies")),
          ("ref", "Reference", ("opening", "tabiya", "endgame")))
CORE_LINE = 'export const CORE = GROUPS.filter((group) => group.id !== "ref");'
OPTIONAL_LINE = 'export const OPTIONAL: readonly string[] = GROUPS.find((group) => group.id === "ref")!.panels;'
# styles.css: (light, dark) of each custom property
COLOURS = {"fact": ("#1d4f91", "#8ab8f0"), "ai": ("#1f6b3a", "#7fcf9a"),
           "card": ("#ffffff", "#282522"), "page": ("#f4f2ee", "#1d1b19")}
# panels.css: the selectors whose text takes each colour
FACT_RULE = ".ace-facts,\n.ace-scroll > .ace-label,\n.ace-checked {\n  color: var(--fact);\n}"
AI_RULE = ".ace-ai {\n  color: var(--ai);\n}"
# ADR 11: "Every pair has a contrast of at least 5.8 to 1 with its background"
CONTRAST_FLOOR = 5.8
# the contrast ratios this diagram computes (WCAG 2 relative luminance), to two places:
# (text, theme, background) -> ratio
CONTRASTS = {("fact", "light", "card"): 8.14, ("fact", "light", "page"): 7.28,
             ("fact", "dark", "card"): 7.4, ("fact", "dark", "page"): 8.34,
             ("ai", "light", "card"): 6.52, ("ai", "light", "page"): 5.83,
             ("ai", "dark", "card"): 8.2, ("ai", "dark", "page"): 9.23}
# App.tsx: what automatic analysis waits for, and what a move and a step forward wait for
DUE_WAITS = "covered.length === 0 &&"
HELD_WAITS = "waiting.current = covered.length > 0 && !studied.skipped;"


# ---------------------------------------------------------------------------------------------- strict reads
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


def bullets_under(rel, heading):
    lines = records.read(rel).split("\n")
    if heading not in lines:
        raise records.RecordError(f"{rel}: no heading {heading!r}")
    out = []
    for ln in lines[lines.index(heading) + 1:]:
        if ln.startswith("#"):
            break
        if ln.startswith("- "):
            out.append(records.plain(ln[2:]))
        elif ln.strip():
            raise records.RecordError(f"{rel}, {heading}: a line that is not a bullet: {ln!r}")
    return out


def interface(src, rel, name):
    m = re.search(r"^export interface " + name + r" \{\n(.*?)\n\}$", src, re.S | re.M)
    if not m:
        raise records.RecordError(f"{rel}: no interface {name}")
    return tuple(re.findall(r"^  (\w+)\??:", m.group(1), re.M))


def luminance(hexa):
    def lin(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (int(hexa[i:i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return round((la + 0.05) / (lb + 0.05), 2)


def read_code():
    root = records.ROOT / "frontend/src"
    if not root.is_dir():
        raise records.RecordError("frontend/src: no such folder")
    calls, literals = [], set()
    for p in sorted(root.rglob("*.ts*")):
        if p.name.endswith((".test.ts", ".test.tsx")):
            continue
        rel = p.relative_to(records.ROOT).as_posix()
        src = p.read_text(encoding="utf-8")
        calls += [(rel, m, a) for m, a in re.findall(r"\blocalStorage\.(\w+)\(([^,)]*)", src)]
        if re.search(r"\b(?:localStorage|sessionStorage)\b(?!\.\w+\()", src) or "sessionStorage" in src \
                or "indexedDB" in src or "document.cookie" in src:
            raise records.RecordError(f"{rel}: browser storage is used in a way this diagram does not read")
        literals |= {(rel, k) for k in re.findall(r"""["'](ace\.[a-z][a-z.]*)["']""", src)}
    records.expect("frontend/src: the calls on localStorage", tuple(calls), STORAGE_CALLS)

    app = records.read(APP)
    consts = dict((v, k) for k, v in re.findall(r'^const ([A-Z_]+_KEY) = "([^"]+)";$', app, re.M))
    readers = dict(re.findall(r"useRemembered\(([A-Z_]+_KEY), (\w+)\)", app))
    records.expect(f"{APP}: the keys it remembers under",
                   tuple(sorted((k, c, readers.get(c)) for k, c in consts.items())), STORAGE_KEYS)
    records.expect("frontend/src: every string literal that starts with ace.", tuple(sorted(literals)),
                   tuple((APP, k) for k, _, _ in STORAGE_KEYS))
    due = re.search(r"\n  const due =\n(.*?);\n", app, re.S)
    if not due or DUE_WAITS not in due.group(1) or "skipped" in due.group(1):
        raise records.RecordError(f"{APP}: `due` no longer waits for `{DUE_WAITS}` alone")
    if HELD_WAITS not in app:
        raise records.RecordError(f"{APP}: no line {HELD_WAITS!r}")
    for label, rel, src in (("Load / Export", APP, app), ("Settings", APP, app), ("Analyze every position", APP, app),
                            ("Analyze position", PANELS_TSX, records.read(PANELS_TSX)),
                            ('label={on ? "Checklist (on)" : "Checklist"}',
                             "frontend/src/ace-panels/ChecklistMenu.tsx",
                             records.read("frontend/src/ace-panels/ChecklistMenu.tsx")),
                            (': "Panels"}', "frontend/src/ace-panels/PanelsMenu.tsx",
                             records.read("frontend/src/ace-panels/PanelsMenu.tsx")),
                            ('const FILES = "#files";', APP, app)):
        if label not in src:
            raise records.RecordError(f"{rel}: no {label!r}")

    chk = records.read(CHECKLIST_TS)
    records.expect(f"{CHECKLIST_TS}: what it exports",
                   tuple(re.findall(r"^export (const|function|interface) (\w+)", chk, re.M)), CHECKLIST_EXPORTS)
    if len(re.findall(r"^export ", chk, re.M)) != len(CHECKLIST_EXPORTS):
        raise records.RecordError(f"{CHECKLIST_TS}: an export this diagram does not read")
    records.expect(f"{CHECKLIST_TS}: Checklist", interface(chk, CHECKLIST_TS, "Checklist"), CHECKLIST_FIELDS)
    records.expect(f"{CHECKLIST_TS}: Progress", interface(chk, CHECKLIST_TS, "Progress"), PROGRESS_FIELDS)
    q = re.search(r"^export const QUESTIONS: Record<string, string> = \{\n(.*?)\n\};$", chk, re.S | re.M)
    if not q:
        raise records.RecordError(f"{CHECKLIST_TS}: no QUESTIONS")
    qlines = q.group(1).split("\n")
    questions = [re.fullmatch(r'  (\w+): "([^"]+)",', ln) for ln in qlines]
    if not all(questions):
        raise records.RecordError(f"{CHECKLIST_TS}: a line of QUESTIONS is not `name: \"question\",`")
    questions = tuple((m.group(1), m.group(2)) for m in questions)
    for line in ("export const ENTRIES: string[] = CORE.flatMap((group) => [...group.panels]);",
                 'export const OFF: Checklist = { myTurn: false, everyPly: false, side: "white", required: ENTRIES };'):
        if line not in chk:
            raise records.RecordError(f"{CHECKLIST_TS}: no line {line!r}")

    facts = records.read(FACTS_TS)
    g = re.search(r"^export const GROUPS = \[\n(.*?)\n\] as const;$", facts, re.S | re.M)
    if not g:
        raise records.RecordError(f"{FACTS_TS}: no GROUPS")
    rows = [re.fullmatch(r'  \{ id: "(\w+)", name: "(\w+)", panels: \[([^\]]*)\] \},', ln)
            for ln in g.group(1).split("\n")]
    if not all(rows):
        raise records.RecordError(f"{FACTS_TS}: a line of GROUPS is not a group")
    records.expect(f"{FACTS_TS}: GROUPS",
                   tuple((m.group(1), m.group(2), tuple(re.findall(r'"(\w+)"', m.group(3)))) for m in rows), GROUPS)
    for line in (CORE_LINE, OPTIONAL_LINE):
        if line not in facts:
            raise records.RecordError(f"{FACTS_TS}: no line {line!r}")
    records.expect(f"{LAYOUT_TS}: Layout", interface(records.read(LAYOUT_TS), LAYOUT_TS, "Layout"), LAYOUT_FIELDS)

    css = records.read(STYLES_CSS)
    found = {}
    for name in COLOURS:
        m = re.findall(r"^  --" + name + r": light-dark\((#[0-9a-f]{6}), (#[0-9a-f]{6})\);$", css, re.M)
        if len(m) != 1:
            raise records.RecordError(f"{STYLES_CSS}: --{name} is not one light-dark(#rrggbb, #rrggbb)")
        found[name] = m[0]
    records.expect(f"{STYLES_CSS}: the colours", found, COLOURS)
    pcss = records.read(PANELS_CSS)
    for rule in (FACT_RULE, AI_RULE):
        if pcss.count(rule) != 1:
            raise records.RecordError(f"{PANELS_CSS}: no rule {rule!r}")
    records.expect(f"{PANELS_CSS}: rules that set `color` to the facts' or the AI's colour",
                   len(re.findall(r"^  color: var\(--(?:fact|ai)\);$", pcss, re.M)), 2)
    if re.search(r"color: var\(--(?:fact|ai)\)", css):
        raise records.RecordError(f"{STYLES_CSS}: it sets a text colour to --fact or --ai, which this diagram "
                                  "expects only panels.css to do")
    ratios = {(t, th, bg): contrast(COLOURS[t][i], COLOURS[bg][i])
              for t in ("fact", "ai") for i, th in enumerate(("light", "dark")) for bg in ("card", "page")}
    records.expect("the contrast ratios computed from styles.css", ratios, CONTRASTS)
    return questions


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
    h = max(c.card(0, 0, cw, t, b, draw=False, size=size, status=k.get("status"), bullets=k.get("bullets", True))
            for cw, (t, b, _, k) in zip(ws, specs))
    cx = x
    for cw, (t, b, acc, k) in zip(ws, specs):
        c.card(cx, y, cw, t, b, accent=acc, h=h, size=size, **k)
        cx += cw + gap
    return h


def band(c, x, y, title, accent="ink", status=None, extra=""):
    c.text(x, y + 22, title, 22, accent, bold=True)
    if status:
        c.status(x + text_width(title, 22, True) + 20, y + 4, status, extra)
    return y + 54


def sub(c, x, y, title, accent="ink"):
    c.text(x, y + 17, title, 17, accent, bold=True)
    return y + 36


def status_strip(c, x0, x1, y, items):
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


def mark(c, x, y, n, accent="brown"):
    c.label(x, y, n, accent, 14)


def title_of(name):
    return name[0].upper() + name[1:]


NUM = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮"


# ---------------------------------------------------------------------------------------------- picture 1
def wireframe(c, X0, y, WW, a11, a12, questions):
    """The page as regions and cards. Returns the bottom."""
    PW = 1900                      # the page's region
    KX = X0 + PW + 60              # the key's column
    KW = X0 + WW - KX
    top = y + 14
    ix, iw = X0 + 24, PW - 48
    # header
    hy = top + 26
    c.rect(ix, hy, iw, 50, "brown", tint=True, rx=6)
    c.text(ix + 16, hy + 31, "ACE Chess Tutor", 17, "brown", bold=True)
    bw = c.pill(ix + iw - 16, hy + 13, "Load / Export", "brown", 13, anchor="end")
    mark(c, ix + iw - 16 - bw - 22, hy + 25, NUM[0])

    # left column: board, the line under it, chat
    cy = hy + 50 + 22
    LW = 560
    sq = 54
    bx = ix + (LW - 8 * sq) / 2
    c.rect(bx - 6, cy - 6, 8 * sq + 12, 8 * sq + 12, "brown", tint=False, rx=4, sw=2)
    for r in range(8):
        for f in range(8):
            if (r + f) % 2:
                c.rect(bx + f * sq, cy + r * sq, sq, sq, "brown", tint=True, rx=0, sw=0.6)
    c.label(bx + 4 * sq, cy + 4 * sq, "The board", "brown", 15)
    mark(c, bx + 8 * sq + 6, cy - 6, NUM[1])
    ly = cy + 8 * sq + 26
    c.rect(ix, ly, LW, 58, "red", tint=True, rx=6, dash="7 5")
    c.text(ix + 14, ly + 24, "Checklist: 4 of 9 done", 13.5, "red", bold=True)
    c.text(ix + 14, ly + 44, "the line under the board, with what is left", 12.5, "muted")
    c.pill(ix + LW - 14, ly + 17, "Skip", "red", 12.5, anchor="end")
    mark(c, ix + LW, ly, NUM[2], "red")
    chy = ly + 58 + 22
    chat_h = 250
    c.rect(ix, chy, LW, chat_h, "brown", tint=False, rx=6)
    c.text(ix + 14, chy + 26, "Chat", 16, "brown", bold=True)
    c.text(ix + 14, chy + 58, "The player's question", 13.5, "ink")
    c.text(ix + 14, chy + 78, "keeps its present colour", 12, "muted")
    c.rect(ix + 14, chy + 96, LW - 28, 58, "green", tint=True, rx=5)
    c.text(ix + 26, chy + 116, "AI", 10.5, "green", bold=True)
    c.text(ix + 26, chy + 138, "A chat reply, in green", 13.5, "green")
    c.rect(ix + 14, chy + 166, LW - 28, 58, "blue", tint=True, rx=5)
    c.text(ix + 26, chy + 186, "CHECKED BY THE APP", 10.5, "blue", bold=True)
    c.text(ix + 26, chy + 208, "The facts behind the reply, in blue", 13.5, "blue")
    mark(c, ix + LW, chy, NUM[3])
    left_bottom = chy + chat_h

    # right column: the bar, then the frame of panels
    rx = ix + LW + 40
    rw = ix + iw - rx
    c.rect(rx, cy, rw, 36, "grey", tint=True, rx=5, dash="4 3")
    c.text(rx + 14, cy + 23, "The move list   1. e4 e5 2. Nf3 …", 13, "muted")
    by = cy + 36 + 16
    px = rx
    for i, (lab, acc, solid) in enumerate((("Analyze position", "brown", True), ("Panels", "brown", False),
                                           ("Checklist", "red", False), ("Settings", "grey", False),
                                           ("Analyze every position", "grey", False))):
        w = c.pill(px, by, lab, acc, 13.5, solid=solid, dash="4 3" if lab.startswith("Analyze every") else None)
        mark(c, px + w / 2, by + 44, NUM[4 + i], acc if acc != "grey" else "grey")
        px += w + 30
    fy = by + 74
    gap = 22
    cw = (rw - 36 - 2 * gap) / 3
    ch = 112
    y0 = fy + 20
    group_marks = {}
    for gid, gname, panels in GROUPS:
        opt = gid == "ref"
        acc = "amber" if opt else "brown"
        c.text(rx + 18, y0 + 14, gname + ("  (optional: off until chosen under Panels)" if opt else ""), 15, acc,
               bold=True)
        ry = y0 + 26
        for i, name in enumerate(panels):
            x = rx + 18 + i * (cw + gap)
            covered = name == "checks"
            if covered:
                c.rect(x, ry, cw, ch, "red", tint=True, rx=6, dash="7 5")
                c.text(x + 12, ry + 24, title_of(name), 14.5, "red", bold=True)
                c.text(x + 12, ry + 52, dict(questions)[name], 13, "ink")
                c.pill(x + 12, ry + 70, "Done", "red", 12.5)
                group_marks["covered"] = (x + cw, ry)
            else:
                c.rect(x, ry, cw, ch, acc, tint=False, rx=6, dash="6 4" if opt else None)
                c.text(x + 12, ry + 24, title_of(name), 14.5, acc, bold=True)
                c.text(x + cw - 12, ry + 23, "maximize · hide", 11.5, "faint", anchor="end")
                c.text(x + 12, ry + 48, "AI", 10.5, "green", bold=True)
                c.text(x + 40, ry + 48, "summary, points and lines", 12.5, "green")
                c.text(x + 12, ry + 76, "FACTS", 10.5, "blue", bold=True)
                c.text(x + 62, ry + 76, "from rules and Stockfish", 12.5, "blue")
            if i == 1 and gid == "mpt":
                group_marks["card"] = (x + cw, ry)
        if gid == "mpt":
            # a width divider between the first two cards
            dx = rx + 18 + cw + gap / 2
            c.line(dx, ry + 8, dx, ry + ch - 8, "brown", sw=4)
            group_marks["width"] = (dx, ry + ch - 22)
        # the height divider under the row
        c.line(rx + 18, ry + ch + 10, rx + rw - 18, ry + ch + 10, "amber" if opt else "brown", sw=3,
               dash="6 4" if opt else None)
        if gid == "cca":
            group_marks["height"] = (rx + rw / 2, ry + ch + 10)
        if opt:
            group_marks["ref"] = (rx + rw - 18, y0 + 8)
        if gid == "tps":
            group_marks["cat"] = (rx + 18 + text_width(gname, 15, True) + 26, y0 + 9)
        y0 = ry + ch + 30
    frame_bottom = y0
    c.region(rx, fy, rw, frame_bottom - fy, "The frame of panels: three categories of three cards, and the optional Reference category", "brown", dash=None,
             sw=1.6, size=13)
    mark(c, *group_marks["card"], NUM[9])
    mark(c, *group_marks["width"], NUM[10])
    mark(c, *group_marks["height"], NUM[11])
    mark(c, *group_marks["cat"], NUM[12])
    mark(c, *group_marks["ref"], NUM[13], "amber")
    mark(c, *group_marks["covered"], NUM[14], "red")
    bottom = max(left_bottom, frame_bottom) + 26
    c.region(X0, top, PW, bottom - top, "The browser page: the board and the panels", "brown")

    # the Load / Export page, opened by the header's button
    fx, fw = KX, KW
    fy0 = top
    files = [("Load", "FEN, PGN and Lichess links (README.md)"), ("Export", "FEN and PGN (README.md)"),
             ("The games in a file", "the list to choose from"), ("New game", "")]
    fcw = (fw - 48 - 3 * 16) / 4
    fh = 0
    for i, (t, b) in enumerate(files):
        fh = max(fh, c.card(0, 0, fcw, t, [b] if b else [], draw=False, size=13, bullets=False))
    for i, (t, b) in enumerate(files):
        c.card(fx + 24 + i * (fcw + 16), fy0 + 30, fcw, t, [b] if b else [], accent="brown", h=fh, size=13,
               bullets=False, tint=False)
    f_bottom = fy0 + 30 + fh + 22
    c.region(fx, fy0, fw, f_bottom - fy0, "The Load / Export page, at its own address `#files`", "brown")
    ay = hy + 25
    c.arrow([(ix + iw, ay), (fx, ay)], "brown", both=True)

    # the key
    ky = f_bottom + 30
    c.text(KX, ky + 15, "Key: what the records say of each part", 16, "ink", bold=True)
    ky += 30
    rows = [
        [NUM[0], "**Load / Export**",
         f"\"{a11.li('Load and export on their own page')[0]}\" Back returns to the board; loading a game returns "
         "to the board; dropping a file on the board still works (ADR 11, Load and export on their own page)."],
        [NUM[1] + " " + NUM[3], "The board and chat",
         f"\"{a11.li('Consequences')[0]}\" (ADR 11, Consequences)."],
        {"cells": [NUM[2], "The line under the board",
                   "Shows progress, names what is left, says why a move didn't go through, and carries **Skip** "
                   "(ADR 12, What waits for it). \"Checklist: 4 of 9 done\" is ADR 12's own example."],
         "accent": "red"},
        [NUM[4], "**Analyze position**",
         "Disabled when every category is hidden (ADR 11, Consequences). It never waits for the checklist, though "
         "its text stays covered on unfinished cards (ADR 12, What waits for it)."],
        [NUM[5], "**Panels**",
         "Next to **Analyze position**. Lists the cards by category, with a checkbox for each card and each whole "
         "category, and **Reset layout**. It stays visible even if every card is hidden (ADR 11, Show again)."],
        {"cells": [NUM[6], "**Checklist**",
                   "Next to **Panels**. Opens the checklist's settings (ADR 12, When it is required)."],
         "accent": "red"},
        [NUM[7], "**Settings**",
         "Another provider is chosen under **Settings** (README.md, Add an API key). **No record says where "
         "the button is**: it is drawn where `App.tsx` puts it, as is the move list. The diagram's own reading. "
         f"Under it is the setting **{A18_SETTING}**, off by default (ADR 18, The page)."],
        [NUM[8], "**Analyze every position**",
         "Does nothing with every category hidden (ADR 11, Consequences). Waits until every required entry is done "
         "(ADR 12, What waits for it). Off whenever the page is opened (README.md, Add an API key)."],
        [NUM[9], "A card",
         "A hide button and a maximize button on each card (ADR 11, Hide, Maximize). Facts in blue and AI analysis "
         "in green, each with a small label (ADR 11, Colour by source)."],
        [NUM[10] + " " + NUM[11], "Dividers",
         "Width: the divider between two cards in a row. Height: the bottom edge of a row, whose cards stay the "
         "same height. Arrow keys work; a double-click resets one (ADR 11, Panels that resize and hide)."],
        [NUM[12], "A category",
         "With no visible cards it is hidden completely, including its heading, and its model request is skipped "
         "(ADR 11, Panels that resize and hide, and its table). The names are the code's `GROUPS`."],
        {"cells": [NUM[13], "Reference",
                   "A fourth category with three cards, all off until chosen under **Panels** (ADR 14, Decision). "
                   "ADR 11 says nine cards and does not mention it."], "accent": "amber"},
        {"cells": [NUM[14], "A covered card",
                   "A required entry that is not yet done covers its facts and AI analysis and shows its question, "
                   "until **Done** (ADR 12, What completes an entry). Picture 2 follows it."], "accent": "red"},
    ]
    kh = c.table(KX, ky, [("#", 70, {"bold": True}), ("Part", 190), ("What the record says", KW - 260)], rows,
                 size=13.5, anchor="page-key")
    return max(bottom, ky + kh)


# ---------------------------------------------------------------------------------------------- picture 2
def states(c, X0, y, WW):
    """Two small state diagrams: one required card, and the board. Returns the bottom."""
    GAPR = 60
    AW = 1560
    BW_ = WW - AW - GAPR
    top = y + 14
    H = 200

    # ---- A: one required card
    ax = X0 + 30
    n = 4
    cw = 300
    g = (AW - 60 - n * cw) / (n - 1)
    xs = [ax + i * (cw + g) for i in range(n)]
    cy = top + 40
    a_specs = [
        ("On show", ["No requirement applies to this entry here: its facts and AI analysis are on show, as "
                     "without the checklist."], "brown"),
        ("Covered", ["The card covers the facts and AI analysis and shows its question instead.",
                     "It can't be hidden, and pointing at it marks nothing on the board."], "red"),
        ("Uncovered: done", ["The card uncovers its facts, so the player can compare.",
                             "Complete because the player says so. The app doesn't judge the answer."], "blue"),
    ]
    ha = max([H] + [c.card(0, 0, cw, t, b, draw=False, size=S) for t, b, _ in a_specs])
    for x, (t, b, acc) in zip(xs, a_specs):
        c.card(x, cy, cw, t, b, accent=acc, h=ha, size=S, dash="7 5" if acc == "red" else None)
    hh = (ha - 24) / 2
    c.card(xs[3], cy, cw, "The next unfinished card", ["Maximized, and covered."], accent="red", h=hh, size=S,
           dash="7 5")
    c.card(xs[3], cy + hh + 24, cw, "The next card on show", ["Maximized."], accent="brown", h=hh, size=S)
    ym = cy + ha / 2
    c.arrow([(xs[0] + cw, ym), (xs[1], ym)], "red", label=NUM[0], lsize=15)
    c.arrow([(xs[1] + cw, ym), (xs[2], ym)], "blue", label=NUM[1], lsize=15)
    c.arrow([(xs[2] + cw, cy + hh / 2), (xs[3], cy + hh / 2)], "brown", label=NUM[2], lsize=15)
    c.arrow([(xs[2] + cw, cy + hh + 24 + hh / 2), (xs[3], cy + hh + 24 + hh / 2)], "brown", label=NUM[3], lsize=15)
    yr = cy + ha + 34
    c.arrow([(xs[2] + cw / 2, cy + ha), (xs[2] + cw / 2, yr), (xs[1] + cw / 2, yr), (xs[1] + cw / 2, cy + ha)],
            "red", dash="7 5", label=NUM[4], lsize=15)
    a_bottom = yr + 30
    c.region(X0, top, AW, a_bottom - top, "One required card", "brown")

    # ---- B: the board
    bx0 = X0 + AW + GAPR
    bx = bx0 + 30
    bcw = 340
    bg = (BW_ - 60 - 3 * bcw) / 2
    bxs = [bx + i * (bcw + bg) for i in range(3)]
    b_specs = [
        ("Free", ["No requirement applies here, or the game is finished: the app works exactly as it does without "
                  "the checklist."], "brown"),
        ("Held", ["Playing a move, stepping forward and **Analyze every position** wait.",
                  "The line under the board says why a move didn't go through."], "red"),
    ]
    hb = max([ha] + [c.card(0, 0, bcw, t, b, draw=False, size=S) for t, b, _ in b_specs])
    for x, (t, b, acc) in zip(bxs, b_specs):
        c.card(x, cy, bcw, t, b, accent=acc, h=hb, size=S, dash="7 5" if acc == "red" else None)
    bh = (hb - 24) / 2
    c.card(bxs[2], cy, bcw, "Released: done", ["Every required entry is done."], accent="blue", h=bh, size=S)
    c.card(bxs[2], cy + bh + 24, bcw, "Released: skipped", ["The cards stay covered."], accent="amber", h=bh, size=S)
    ymb = cy + hb / 2
    c.arrow([(bxs[0] + bcw, ymb), (bxs[1], ymb)], "red", label=NUM[5], lsize=15)
    c.arrow([(bxs[1] + bcw, cy + bh / 2), (bxs[2], cy + bh / 2)], "blue", label=NUM[6], lsize=15)
    c.arrow([(bxs[1] + bcw, cy + bh + 24 + bh / 2), (bxs[2], cy + bh + 24 + bh / 2)], "amber", label=NUM[7],
            lsize=15)
    c.arrow([(bxs[2] + bcw / 2, cy + hb), (bxs[2] + bcw / 2, yr), (bxs[1] + bcw / 2, yr), (bxs[1] + bcw / 2, cy + hb)],
            "red", dash="7 5", label=NUM[8], lsize=15)
    c.region(bx0, top, BW_, a_bottom - top, "The board, at one position", "brown")

    # ---- the keys, one under each
    ky = a_bottom + 26
    acols = [("#", 50, {"bold": True}), ("From, to", 250), ("What moves it", AW - 300 - 330), ("Stated in", 330)]
    arows = [
        [NUM[0], "On show → Covered", "The entry is required and not yet done on this position: a requirement is "
         "on, it applies to the side to move, and the entry is one of the required entries.",
         "ADR 12, What completes an entry; When it is required"],
        [NUM[1], "Covered → Uncovered", "The player presses **Done**. On a maximized card that is unfinished, "
         "`>>` acts as **Done**.", "ADR 12, What completes an entry; How it fits with the cards"],
        [NUM[2], "Uncovered → the next unfinished card", "**Next**, which a maximized card offers once **Done** "
         "has uncovered its facts, \"so the player can go through the checklist one card at a time\".",
         "ADR 12, How it fits with the cards"],
        [NUM[3], "Uncovered → the next card on show", "`>>` again: \"the next press moves on\". `<<` and `>>` are "
         "the buttons for the previous and next card on show.",
         "ADR 12, How it fits with the cards; ADR 11, Maximize"],
        [NUM[4], "Uncovered → Covered", "Another game is loaded, or the page is closed: \"A position stays done "
         "until another game is loaded or the page is closed.\" The browser doesn't store which positions were "
         "completed.", "ADR 12, What waits for it; Consequences"],
    ]
    ah = c.table(X0, ky, acols, arows, size=13.5, anchor="card-states")
    bcols = [("#", 50, {"bold": True}), ("From, to", 230), ("What moves it", BW_ - 280 - 300), ("Stated in", 300)]
    brows = [
        [NUM[5], "Free → Held", "A position where a requirement applies and a required entry is not yet done. "
         "Finished games need no checklist.", "ADR 12, When it is required; What waits for it"],
        [NUM[6], "Held → Released: done", "Every required entry is done.", "ADR 12, What waits for it, the table"],
        [NUM[7], "Held → Released: skipped", "**Skip**, on the line under the board, \"lets the player move on "
         "without finishing\".", "ADR 12, What waits for it"],
        [NUM[8], "Released → Held", "The move reaches a position that is not yet done; or another game is loaded "
         "or the page is closed, after which no position is done.", "ADR 12, What waits for it"],
    ]
    bh_ = c.table(bx0, ky, bcols, brows, size=13.5, anchor="board-states")
    return ky + max(ah, bh_)


# ---------------------------------------------------------------------------------------------- the diagram
def build():
    adrs = {a["n"]: a for a in records.adrs()}
    for n, st in STATUSES.items():
        records.expect(f"{adrs[n]['file']}: its status", adrs[n]["status"], st)
    a11, a12, a18 = Record(ADR11, SHAPE_11), Record(ADR12, SHAPE_12), Record(ADR18, SHAPE_18)
    p14, done14 = phase(14, "The log in the browser's console")
    records.expect("PLAN.md, phase 14",
                   tuple((t, next((s for _, s in PHASE_14 if x.startswith(s)), x)) for t, x in p14), PHASE_14)
    methods_own = read_log(a18)
    if A19_REMEMBERED not in records.read("docs/adr/0019-bot-opponent.md"):
        raise records.RecordError(f"ADR 19: no longer says {A19_REMEMBERED!r}")
    bot_ts = records.read("frontend/src/app/bot.ts")
    records.expect("frontend/src/app/bot.ts: Opponent", interface(bot_ts, "frontend/src/app/bot.ts", "Opponent"),
                   BOT_FIELDS[0][1])
    m = re.search(r"^export interface BotChoice extends Opponent \{\n(.*?)\n\}$", bot_ts, re.S | re.M)
    if not m:
        raise records.RecordError("frontend/src/app/bot.ts: no `BotChoice extends Opponent`")
    records.expect("frontend/src/app/bot.ts: BotChoice", tuple(re.findall(r"^  (\w+)\??:", m.group(1), re.M)),
                   BOT_FIELDS[1][1])
    p7, done7 = phase(7, "Board marks and page layout")
    p8, done8 = phase(8, "Required checklist")
    records.expect("PLAN.md, phase 7", tuple((t, next((s for _, s in PHASE_7 if x.startswith(s)), x)) for t, x in p7),
                   PHASE_7)
    records.expect("PLAN.md, phase 8", tuple((t, next((s for _, s in PHASE_8 if x.startswith(s)), x)) for t, x in p8),
                   PHASE_8)
    readme = bullets_under("README.md", "## Use the board and panels")
    drawn = []
    for start in README_BULLETS:
        hit = [b for b in readme if b.startswith(start)]
        if len(hit) != 1:
            raise records.RecordError(f"README.md, Use the board and panels: no one bullet starting {start!r}")
        drawn.append(hit[0])
    tutor = bullets_under(TUTOR, "## Checklist Settings")
    records.expect(f"{TUTOR}: Checklist Settings", tuple(tutor), TUTOR_SETTINGS)
    questions = read_code()

    # the record against the code
    qhead, qrows = a12.table("What completes an entry")
    records.expect("ADR 12's questions against QUESTIONS in checklist.ts",
                   tuple((r[0].lower(), r[1]) for r in qrows), questions)
    records.expect("ADR 12's nine cards against the first three of GROUPS",
                   tuple(r[0].lower() for r in qrows), tuple(p for g in GROUPS[:3] for p in g[2]))
    chead, crows = a11.table("Colour by source")
    records.expect("ADR 11, Colour by source: the columns", chead, ["Text", "Light theme", "Dark theme", "Where"])
    adr_colours = {}
    for row, key, word in ((crows[0], "fact", "Blue"), (crows[1], "ai", "Green")):
        m = [re.fullmatch(word + r" `(#[0-9a-f]{6})`", cell) for cell in row[1:3]]
        if not all(m):
            raise records.RecordError(f"ADR 11, Colour by source: a cell is not '{word} `#rrggbb`'")
        adr_colours[key] = tuple(x.group(1) for x in m)
    records.expect("ADR 11's colours against styles.css", adr_colours, {k: COLOURS[k] for k in ("fact", "ai")})
    lowest = min(CONTRASTS.values())
    if lowest < CONTRAST_FLOOR:
        raise records.RecordError(f"the lowest contrast computed is {lowest}, under ADR 11's {CONTRAST_FLOOR}")
    if f"at least {CONTRAST_FLOOR} to 1" not in a11.li("Colour by source")[2]:
        raise records.RecordError("ADR 11, Colour by source: no 'at least 5.8 to 1'")

    c = Canvas(ID, "The page: panels, layout and the required checklist",
               "How the page is laid out, what the player can resize, hide, maximize and restore, how text is "
               "coloured by its source, and what the browser remembers (ADR 11); and how the required checklist "
               "covers a card until **Done** and holds the board until every required entry is done (ADR 12). Both "
               "records are drawn in full, in their own words. **The checklist is off until the player turns it on, "
               "and a covered card is the player's own study aid: the app doesn't judge the answer.** A setting, off "
               "by default, prints the backend's log in the browser's developer console (ADR 18, drawn in full after "
               "ADR 12).",
               W, "docs/adr/0011-page-layout-and-colours.md, docs/adr/0012-required-checklist.md and "
               "docs/adr/0018-log-in-the-browser-console.md (every section, "
               "bullet and table); ADR 14, Decision and Endgame (the Reference category; the remembered answer); "
               "PLAN.md, phases 7, 8 and 14 and requirement 17; README.md, Add an API key, Use the board and panels and "
               "Read the log; "
               "docs/Lichess ACE Tutor.md, Checklist Settings; read as a check: frontend/src/app/App.tsx and "
               "styles.css, frontend/src/ace-panels/checklist.ts, facts.ts, layout.ts, panels.css, AcePanels.tsx, "
               "ChecklistMenu.tsx and PanelsMenu.tsx; for ADR 18, backend/ace/logs.py, api/app.py, api/logged.py and "
               "__main__.py, frontend/src/app/backendLog.ts and SettingsDialog.tsx, and the names of the tests in "
               "backend/tests/test_logs.py and backendLog.test.ts")
    X0, X1 = c.x0, c.x1
    WW = X1 - X0
    y = c.y

    # ---- status strip
    y = status_strip(c, X0, X1, y, [
        ("ADR 11", adrs[11]["status"].lower(), adrs[11]["date"].replace("-", ".")),
        ("ADR 12", adrs[12]["status"].lower(), adrs[12]["date"].replace("-", ".")),
        ("PLAN.md, phase 7: the page layout", "built", f"{sum(t for t, _ in p7)} of {len(p7)} items ticked"),
        ("PLAN.md, phase 8: the required checklist", "built", f"{sum(t for t, _ in p8)} of {len(p8)} items ticked"),
        ("Reference category (ADR 14)", "optional", "off until chosen"),
        ("ADR 18", adrs[18]["status"].lower(), adrs[18]["date"].replace("-", ".")),
        ("PLAN.md, phase 14: the log as a stream, and the setting", "built",
         f"{sum(t for t, _ in p14)} of {len(p14)} items ticked"),
        ("The stream never carries a key (PLAN.md, phase 14; Testing, Logging)", "tested", ""),
        ("In Chrome: the start-up lines and each new request (PLAN.md, phase 14)", "tried", ""),
    ])
    y += c.para(X0, y, WW,
                "**Accepted means decided; built is what PLAN.md ticks.** Neither record needs a model: ADR 12 "
                "\"all happens in the page\", with no new model requests, policies or backend changes. No record "
                "says the page's layout or checklist were tested or tried, apart from PLAN.md's Testing line "
                "\"Browser: panels, highlights, chat and the automatic toggle\"; the rules have test files beside "
                "them (`layout.test.ts`, `checklist.test.ts`), which is the diagram's own reading of the folder. "
                "**The log in the browser's console (ADR 18) is built, tested and tried**: PLAN.md, phase 14, ticks "
                f"its tests and \"{p14[-1][1]}\". That last box is the only run for real the records state, and the "
                "diagram draws as tried only what it says. The diagram ran no browser and no backend.",
                14.5, "muted") + 30

    # ---- picture 1
    y = band(c, X0, y, "Picture 1. The page, as a schematic (ADR 11; the checklist's parts from ADR 12)")
    y = wireframe(c, X0, y, WW, a11, a12, questions) + 24
    y += c.legend(X0, y, [
        ("box", "brown", "the page and what the player works"),
        ("box", "blue", "facts (the page's blue); done"),
        ("box", "green", "AI analysis (the page's green)"),
        ("box", "amber", "optional: the Reference category; skipped", "6 4"),
        ("box", "red", "covered or held by the checklist: a blocked state, not an error", "7 5"),
        ("box", "grey", "placed by the code, not by a record", "4 3"),
    ]) + 44

    # ---- picture 2
    y = band(c, X0, y, "Picture 2. The required checklist: one card, and the board (ADR 12)")
    y = states(c, X0, y, WW) + 20
    y += c.para(X0, y, WW,
                "Solid arrows are what the player does; dashed red arrows return a card to covered, or the board to "
                "held. **Never waits** (ADR 12, What waits for it): going back, or clicking a move in the list; "
                "chat, drawing, loading and exporting; **Analyze position**, though its text stays covered on "
                "unfinished cards.", 14, "muted") + 44

    # ================================================================================== ADR 11, section by section
    G = 30
    y = band(c, X0, y, "ADR 11. Give the page to the board and panels, and colour text by source",
             status=adrs[11]["status"].lower(), extra=adrs[11]["date"].replace("-", "."))
    y += row_cards(c, X0, y, WW, G, [
        ("Context", a11.li("Context"), "grey", {}),
        ("Decision: Load and export on their own page", a11.li("Load and export on their own page"), "brown", {}),
    ]) + 34
    y = sub(c, X0, y, "Decision: Panels that resize and hide", "brown")
    lis = a11.li("Panels that resize and hide")
    records.expect("ADR 11, Panels that resize and hide: one title for each bullet", len(lis), len(PANEL_TITLES))
    for i in range(0, len(lis), 3):
        y += row_cards(c, X0, y, WW, G, [(t, [b], "brown", {"bullets": False})
                                         for t, b in zip(PANEL_TITLES[i:i + 3], lis[i:i + 3])]) + 20
    y += 14
    # two tables side by side: hiding and the analysis; colour by source
    paras = a11.p("Panels that resize and hide")
    half = (WW - 60) / 2
    hx, cx = X0, X0 + half + 60
    yl = sub(c, hx, y, paras[0].rstrip(":") + " (ADR 11, Panels that resize and hide)", "brown")
    hhead, hrows = a11.table("Panels that resize and hide")
    yl += c.table(hx, yl, [(hhead[0], 330, {"bold": True}), (hhead[1], half - 330)], hrows, size=S,
                  anchor="hiding") + 14
    yl += c.para(hx, yl, half, paras[1], 14.5, "ink")
    yr = sub(c, cx, y, "Decision: Colour by source (ADR 11)", "brown")
    yr += c.table(cx, yr, [(chead[0], 170, {"bold": True}), (chead[1], 230), (chead[2], 230), (chead[3], half - 630)],
                  [{"cells": crows[0], "accent": "blue"}, {"cells": crows[1], "accent": "green"}], size=S,
                  anchor="colours") + 16
    # the four colours, each on its theme's card colour: fixed colours, the same in both themes of this diagram
    sw_w = (half - 3 * 16) / 4
    for i, (key, th, lab) in enumerate((("fact", 0, "Facts, light"), ("fact", 1, "Facts, dark"),
                                        ("ai", 0, "AI analysis, light"), ("ai", 1, "AI analysis, dark"))):
        sx = cx + i * (sw_w + 16)
        col, back = COLOURS[key][th], COLOURS["card"][th]
        c.add(f'<rect x="{sx:.1f}" y="{yr:.1f}" width="{sw_w:.1f}" height="54" rx="6" fill="{back}" '
              f'stroke="{col}" stroke-width="1.6"/>', yr + 54)
        c.add(f'<text x="{sx + 14:.1f}" y="{yr + 24:.1f}" font-family="Helvetica, Arial, sans-serif" '
              f'font-size="14" font-weight="700" fill="{col}">{lab}</text>')
        ratio = CONTRASTS[(key, ("light", "dark")[th], "card")]
        c.add(f'<text x="{sx + 14:.1f}" y="{yr + 43:.1f}" font-family="Helvetica, Arial, sans-serif" '
              f'font-size="12.5" fill="{col}">{col} on {back}: {ratio:.2f} to 1</text>')
    yr += 54 + 12
    yr += c.para(cx, yr, half,
                 "The swatches are the colours `styles.css` sets (`--fact`, `--ai`) on its card colour (`--card`); "
                 "the ratios are the diagram's own computation, by the guideline's formula.", 13, "muted") + 10
    yr += c.card(cx, yr, half, "", a11.li("Colour by source"), accent="brown", size=S)
    y = max(yl, yr) + 34
    y += row_cards(c, X0, y, WW, G, [
        ("Consequences", a11.li("Consequences"), "brown", {}),
        ("Alternatives: considered, not chosen", a11.li("Alternatives"), "grey", {"dash": "2 3"}),
    ]) + 50

    # ================================================================================== ADR 12, section by section
    y = band(c, X0, y, "ADR 12. Let the player require the checklist before moving",
             status=adrs[12]["status"].lower(), extra=adrs[12]["date"].replace("-", "."))
    y += row_cards(c, X0, y, WW, G, [
        ("Context", a12.p("Context"), "grey", {}),
        ("The origin: docs/Lichess ACE Tutor.md, Checklist Settings", tutor +
         ["These are the \"three settings\" ADR 12's Context names. The notes don't say what completes an entry "
          "(ADR 12, Context)."], "grey", {}),
    ], widths=[WW - 900 - G, 900]) + 34

    tw = 1700
    rxx = X0 + tw + 50
    rww = WW - tw - 50
    # What completes an entry
    y = sub(c, X0, y, "Decision: What completes an entry", "red")
    pp = a12.p("What completes an entry")
    yl = y + c.table(X0, y, [(qhead[0], 260, {"bold": True}), (qhead[1], tw - 260)], qrows, size=S,
                     anchor="questions")
    yr = y + c.card(rxx, y, rww, "Think first, then look", pp + [
        "The nine questions are the same strings as `QUESTIONS` in `checklist.ts`, compared at build time."],
        accent="red", size=S)
    y = max(yl, yr) + 34
    # When it is required
    y = sub(c, X0, y, "Decision: When it is required", "red")
    shead, srows = a12.table("When it is required")
    yl = y + c.table(X0, y, [(shead[0], 330, {"bold": True}), (shead[1], tw - 330)], srows, size=S,
                     anchor="checklist-settings")
    yr = y + c.card(rxx, y, rww, "The Checklist button and its defaults",
                    a12.p("When it is required") + a12.li("When it is required"), accent="red", size=S)
    y = max(yl, yr) + 34
    # What waits for it
    y = sub(c, X0, y, "Decision: What waits for it", "red")
    whead, wrows = a12.table("What waits for it")
    yl = y + c.table(X0, y, [(whead[0], tw / 2, {"accent": "red"}), (whead[1], tw / 2)], wrows, size=S,
                     accent="grey", anchor="waits")
    yr = y + c.card(rxx, y, rww, "The line under the board, and Skip", a12.li("What waits for it"), accent="red",
                    size=S)
    y = max(yl, yr) + 34
    y += row_cards(c, X0, y, WW, G, [
        ("Decision: How it fits with the cards", a12.li("How it fits with the cards"), "red", {}),
        ("Consequences", a12.li("Consequences"), "brown", {}),
        ("Alternatives: considered, not chosen", a12.li("Alternatives"), "grey", {"dash": "2 3"}),
    ]) + 50

    # ================================================================================== ADR 18, section by section
    y = band(c, X0, y, "ADR 18. Show the backend's log in the browser's developer console",
             status=adrs[18]["status"].lower(), extra=adrs[18]["date"].replace("-", "."))
    y += c.para(X0, y, WW,
                "Every section of the record, in its own words, with its table and its two fenced lines. **The columns "
                "and sentences marked as the code's are the diagram's own**: what `backend/ace/logs.py`, `api/app.py`, "
                "`api/logged.py`, `__main__.py` and the page's `backendLog.ts`, `App.tsx` and `SettingsDialog.tsx` say, "
                "each an exact line read when this is built. Nothing is run. ADR 17, which this record adds to, is "
                "drawn whole on B4.", 14.5, "muted") + 18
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
            + "\". B4 draws ADR 17 whole, with this beside its Not included."], "grey", {}),
    ]) + 30
    y += row_cards(c, X0, y, WW, G, [
        ("Consequences", a18.li("Consequences") + [
            "The code, read at build time: `KEPT_LINES = 200` in `logs.py`; `frontend/vite.config.ts` was not "
            "read."], "brown", {}),
        ("Alternatives: considered, not chosen", a18.li("Alternatives"), "grey", {"dash": "2 3"}),
    ]) + 50

    # ================================================================================== what is remembered
    y = band(c, X0, y, "What the browser remembers between visits, and what it does not")
    keys = {k: (const, reader) for k, const, reader in STORAGE_KEYS}
    rcols = [("What", 300, {"bold": True}), ("Remembered?", 170), ("The record's words", 1060),
             ("Key in the browser's storage (the code)", 380), ("What the key holds (the code)", WW - 1910)]
    rem = [
        {"cells": ["The layout", "[[brown|Remembered]]",
                   f"\"{lis[8]}\" (ADR 11, Panels that resize and hide). The Reference cards are off \"including "
                   "for people who already have a saved layout\" (ADR 14, Decision).",
                   "`ace.layout`", "`Layout`: " + ", ".join(f"`{f}`" for f in LAYOUT_FIELDS) +
                   ". `extra` is the optional cards turned on."], "accent": "brown"},
        {"cells": ["The checklist's settings", "[[brown|Remembered]]",
                   f"\"{a12.li('Consequences')[1]}\" (ADR 12, Consequences).",
                   "`ace.checklist`", "`Checklist`: " + ", ".join(f"`{f}`" for f in CHECKLIST_FIELDS)],
         "accent": "brown"},
        {"cells": ["The answer about endgame lookups on Lichess", "[[amber|Remembered]]",
                   "\"The first lookup asks for permission, and the answer is remembered.\" (ADR 14, Endgame). "
                   "**Neither ADR 11 nor ADR 12 lists it**: it came with the optional cards.",
                   "`ace.tablebase`", "`\"allow\"`, `\"refuse\"` or nothing yet"], "accent": "amber"},
        {"cells": ["Whether the backend's log is shown in the browser's console", "[[brown|Remembered]]",
                   f"\"{records.plain(a18.li('The page')[0]).split('. ', 1)[1]}\" (ADR 18, The page).",
                   "`ace.log`", "`true` or `false`; anything else, or nothing yet, is off"], "accent": "brown"},
        {"cells": ["The bot opponent, its level and the side taken", "[[amber|Remembered]]",
                   f"\"{A19_REMEMBERED}\" (ADR 19, On the page). **ADRs 11, 12 and 18 do not list it**: it came "
                   "with the bot opponents, which B4 draws.",
                   "`ace.bot`", "`BotChoice`: " + ", ".join(f"`{f}`" for _, fs in BOT_FIELDS for f in fs)],
         "accent": "amber"},
        ["A bot game in progress", "[[red|Not remembered]]", "The same sentence of ADR 19, On the page.", "—", "—"],
        ["Which card is maximized", "[[red|Not remembered]]",
         "\"This isn't remembered between visits, and doesn't change what is analyzed.\" (ADR 11, Maximize).",
         "—", "—"],
        ["Which positions were completed", "[[red|Not remembered]]",
         "\"It doesn't store which positions were completed.\" A position stays done until another game is loaded "
         "or the page is closed (ADR 12, Consequences; What waits for it).", "—",
         "`Progress`: " + ", ".join(f"`{f}`" for f in PROGRESS_FIELDS) + ", kept in the page only"],
        ["Games, questions and keys", "[[red|Never stored]]",
         "\"It stores sizes and hidden cards, never games, questions or keys.\" (ADR 11, Panels that resize and "
         "hide).", "—", "—"],
        ["**Analyze every position**", "[[red|Not remembered]]",
         "\"is off whenever you open the page\" (README.md, Add an API key).", "—", "—"],
    ]
    y += c.table(X0, y, rcols, rem, size=S, anchor="remembered") + 16
    y += c.para(X0, y, WW,
                "The first three columns are the records'. The last two are read from the code at build time: every "
                f"call on `localStorage` under `frontend/src` is in `App.tsx` ({len(STORAGE_CALLS)} calls, both in "
                f"`useRemembered`), and the keys are exactly {', '.join('`' + k + '`' for k in keys)}.",
                14, "muted") + 44

    # ================================================================================== the plan and the README
    y = band(c, X0, y, "What the plan and the README say")
    y += row_cards(c, X0, y, WW, G, [
        ("PLAN.md, phase 7: Board marks and page layout",
         [("[[blue|ticked]] " if t else "[[red|open]] ") + x for t, x in p7] + [done7], "brown",
         {"status": "built"}),
        ("PLAN.md, phase 8: Required checklist",
         [("[[blue|ticked]] " if t else "[[red|open]] ") + x for t, x in p8] + [done8], "red", {"status": "built"}),
        ("README.md, Use the board and panels: five of its eight bullets", drawn, "brown", {}),
    ], widths=[(WW - 2 * G) * 0.26, (WW - 2 * G) * 0.26, (WW - 2 * G) * 0.48]) + 16
    y += c.para(X0, y, WW,
                "Phase 7's first two items (the marks, and chat that sees and draws them) belong to ADR 10 and are "
                "not drawn here. The README's other three bullets are about drawing, pointing at a fact and the "
                f"**Open in ACE** bookmark ({len(readme)} bullets in all).", 14, "muted") + 44

    # ================================================================================== the code, read as a check
    y = band(c, X0, y, "The code, read at build time as a check on the records (the diagram's own reading)")
    core = ", ".join(title_of(p) for g in GROUPS[:3] for p in g[2])
    code_rows = [
        ["Panel groups", "`facts.ts`: `GROUPS`, `CORE`, `OPTIONAL`",
         "; ".join(f"`{gid}` {name}: {', '.join(title_of(p) for p in ps)}" for gid, name, ps in GROUPS) +
         ". `CORE` is the groups other than `ref`; `OPTIONAL` is the panels of `ref`.",
         "Nine cards in three categories (ADR 11, Show again); a fourth, Reference, with three cards (ADR 14).",
         "[[blue|Agrees]]. ADR 11 itself still says the **Panels** button \"lists all nine cards\": with ADR 14 "
         "it lists twelve."],
        ["The checklist's entries", "`checklist.ts`: `ENTRIES`, `OFF`",
         f"`ENTRIES` is the panels of `CORE`, in order: {core}. `OFF` has both requirements off, side white, every "
         "entry required.",
         "\"A checkbox for each of the nine, all on to begin with\"; \"Both requirements are off by default\" "
         "(ADR 12, When it is required).", "[[blue|Agrees]]. Only the nine can be required, never a Reference "
         "card."],
        ["The questions", "`checklist.ts`: `QUESTIONS`", f"{len(questions)} questions, keyed by card.",
         "ADR 12, What completes an entry, the table.", "[[blue|Agrees]], string for string."],
        ["The rules", "`checklist.ts`: its exports",
         ", ".join(f"`{n}`" for _, n in CHECKLIST_EXPORTS) + ". `inUse`: the entries required on some positions; "
         "`requiredFor`: those required with this side to move; `nextAfter`: the next unfinished entry, starting "
         "again from the top.",
         "**Require on every ply** includes the first setting; **Next** goes to the next unfinished card (ADR 12).",
         "[[blue|Agrees]]"],
        ["What is remembered", "`App.tsx`: `useRemembered`",
         "; ".join(f"`{k}` (`{const}`, read back " + (f"by `{reader}`)" if reader else "in place)")
                   for k, const, reader in STORAGE_KEYS),
         "The layout (ADR 11); the checklist's settings (ADR 12); the log setting (ADR 18).",
         "[[blue|Agrees]], with [[amber|two more keys than these three records name]]: `ace.tablebase`, which "
         "ADR 14 states, and `ace.bot`, which ADR 19 states."],
        ["Colours", "`styles.css`: `--fact`, `--ai`; `panels.css`",
         f"`--fact`: `{COLOURS['fact'][0]}` light, `{COLOURS['fact'][1]}` dark. `--ai`: `{COLOURS['ai'][0]}` light, "
         f"`{COLOURS['ai'][1]}` dark. `panels.css` gives `--fact` to `.ace-facts`, a panel's own `.ace-label` and "
         "`.ace-checked`, and `--ai` to `.ace-ai`.",
         "ADR 11, Colour by source, the table: the same four values, \"Blue\" and \"Green\".",
         "[[blue|Agrees]], value for value."],
        ["Contrast", "`styles.css`: `--card`, `--page`",
         "Computed here: on the card colour "
         f"{CONTRASTS[('fact', 'light', 'card')]:.2f}, {CONTRASTS[('ai', 'light', 'card')]:.2f} (light) and "
         f"{CONTRASTS[('fact', 'dark', 'card')]:.2f}, {CONTRASTS[('ai', 'dark', 'card')]:.2f} (dark); on the page "
         f"colour {CONTRASTS[('fact', 'light', 'page')]:.2f}, {CONTRASTS[('ai', 'light', 'page')]:.2f} (light) and "
         f"{CONTRASTS[('fact', 'dark', 'page')]:.2f}, {CONTRASTS[('ai', 'dark', 'page')]:.2f} (dark). Facts first, "
         "then AI analysis.",
         "\"Every pair has a contrast of at least 5.8 to 1 with its background.\" (ADR 11, Colour by source).",
         f"[[blue|Agrees]]: the lowest is {lowest:.2f}, green on the light page colour."],
        ["After **Skip**", "`App.tsx`: `due`, `waiting`",
         f"A move and a step forward wait while `{HELD_WAITS.split(' = ')[1].rstrip(';')}`. Automatic analysis is "
         "due only when `covered.length === 0`, skipped or not.",
         "**Analyze every position** is under \"Waits until every required entry is done\"; **Skip** \"lets the player "
         "move on without finishing\" (ADR 12, What waits for it). PLAN.md, phase 8: \"automatic analysis wait, "
         "with **Skip** as a way out\".",
         "[[amber|Unclear in the records]]: ADR 12's table matches the code; the plan's line reads as if **Skip** "
         "released automatic analysis too."],
    ]
    y += c.table(X0, y, [("What", 200, {"bold": True}), ("Read from", 330), ("What the code says", 1010),
                         ("What the records say", 760), ("Compared", WW - 2300)], code_rows, size=S,
                 anchor="code-check") + 30
    return c

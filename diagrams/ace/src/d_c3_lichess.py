"""C3 — Opening a position from Lichess: the import by link (ADR 9) and the Open in ACE bookmark (ADR 13).

Draws ADR 9 and ADR 13 in full, read from their files at build time: the shape of every section (paragraphs,
bullets, numbered items, tables) is held below and compared, so a section, a bullet or a table row added or removed
fails the build. Also reads PLAN.md (phases 1 and 9, Testing, Open questions), README.md, ADR 7 and
docs/Lichess ACE Tutor.md, and, as a check and never as a source of prose, the code that does the work:
backend/ace/games/lichess.py (with `ast`), frontend/src/app/bookmark.ts, App.tsx, FilesPage.tsx and the two test
files (strict regex). What the code says is held as CODE_* literals and compared both ways."""
import ast
import re

import records
from lib import Canvas, STATUS, text_width

ID, SLUG = "C3", "lichess"
RECORDS = ("ADR-9", "ADR-13")

W = 3000
S = 14

# ---------------------------------------------------------------------------------------------- what the records say
ADR_STATUS = {7: "Accepted", 9: "Accepted", 13: "Accepted"}
ADR9_NOTE = "ADR 13 replaces the extension and its pairing with a bookmark"
# every section of each record, and what it holds, in order (p paragraph, h bold line, li bullet, ol numbered, table)
ADR9_SHAPE = (
    ("## Context", "p"),
    ("## Decision", "h 6li h 4li"),
    ("## Consequences", "3li"),
    ("## Alternatives", "2li"),
    ("## Sources", "li"),
)
ADR9_HEADS = ("**Import by link**", "**Design for a later extension**")
ADR13_SHAPE = (
    ("## Context", "2p"),
    ("## Decision", "2p"),
    ("### What it sends", "table p"),
    ("### How it works", "5li p"),
    ("## Check before relying on it", "p 3ol 2p"),
    ("## Consequences", "7li"),
    ("## Alternatives", "3li"),
    ("## Sources", "p 2li"),
)
ADR7_SHAPE = (
    ("## Context", "p"),
    ("## Decision", "7li"),
    ("## Consequences", "4li"),
    ("## Alternatives", "2li"),
)
SENDS_HEAD = ["Lichess page", "What ACE opens"]
PAGE_KINDS = ("Game", "Analysis board", "Study", "Anything else")     # ADR 13, What it sends, first column
PHASE1 = (True, True, True, True)                                       # PLAN.md, phase 1: its boxes
PHASE9 = (True, True, False)                                            # PLAN.md, phase 9: its boxes
PHASE9_UNTICKED = "Try it on a real Lichess game, analysis board and study"
PLAN_STATUS = "Phase 9 is built but not yet tried on Lichess."
README_STATUS = "phase 9 is waiting for a try on Lichess"
PLAN_TESTING = ("- **Backend:** `uv run pytest` with a fake model, so tests cost nothing. Covers facts, graph, cache, "
                "invalid JSON, limit errors, PGN round trips and Lichess import.")
PLAN_BROWSER = "- **Browser:** panels, highlights, chat and the automatic toggle."
FAIR_PLAY = ["What does Lichess's fair play page say about tools like the bookmark? Someone has to read it in a "
             "browser", "Before using the bookmark"]
NOT_FIRST = "- Help during live games"
TUTOR_HEADINGS = ("# Lichess ACE Tutor", "## Panels", "## Board Hints", "## Checklist Settings")

# ---------------------------------------------------------------------------------------------- what the code says
LICHESS_PY = "backend/ace/games/lichess.py"
BOOKMARK_TS = "frontend/src/app/bookmark.ts"
CODE_EXPORT_URL = "https://lichess.org/game/export/{}"
CODE_HOSTS = ("lichess.org", "www.lichess.org")
CODE_GAME_PATH = r"/([A-Za-z0-9]{8})(?:[A-Za-z0-9]{4})?(?:/(?:white|black))?/?"
CODE_NOT_GAMES = ("analysis", "practice", "streamer", "training")
CODE_UNFINISHED = ("created", "started")
CODE_COOLDOWN_SECONDS = 60
CODE_USER_AGENT = "ace-chess-tutor"
CODE_REFUSALS = (          # the fixed messages lichess.py raises, in the order it states them
    "Enter a link to a game on lichess.org.",
    "That link is not a Lichess game. For a study, export its PGN and load the file.",
    "This game is still being played. Load it once it has finished.",
    "Lichess sent a reply that could not be read.",
    "Lichess could not be reached. Check your connection.",
    "Lichess has no game with that link.",
    "Lichess could not provide this game.",
)
CODE_EXPORTS = ("OPEN", "Shared", "bookmark", "readShared", "findPosition")     # bookmark.ts, in order
CODE_OPEN = "#open="
CODE_BM_HOST = r"^(www\.)?lichess\.org$"
CODE_BM_POSITION = r"^\/(analysis|study)(\/|$)"
CODE_BM_GAME = r"^\/(\w{8})(\w{4})?(\/(white|black))?\/?$"
CODE_BM_NOT_GAMES = ("training", "practice", "streamer", "features", "timeline")
CODE_BM_PGN_LIMIT = "100_000"
CODE_BM_ALERTS = (
    "Allow pop-ups for this site to open ACE.",
    "Open in ACE works on lichess.org pages.",
    "ACE could not find the position on this page. Copy the FEN from Lichess, then paste it into ACE under "
    "Load / Export.",
    "Open in ACE works on Lichess games, studies and the analysis board.",
)
CODE_CONFIRM = "Moves you added have not been exported. Replace this game anyway?"
CODE_BM_TESTS = ("reads what the bookmark sends", "survives any other address",
                 "finds the position in a game, at the right repetition", "makes a bookmark that is one valid script")
CODE_PY_TESTS = ("test_game_links", "test_other_links_are_refused", "test_finished_game_loads",
                 "test_unfinished_game_is_refused", "test_unusable_replies", "test_rate_limit_stops_further_requests")


# ---------------------------------------------------------------------------------------------- strict reads
def parse_md(rel):
    """A record as [(heading, [(kind, text or rows)])], after its title, Status and Date lines."""
    lines = records.read(rel).split("\n")
    out, cur, para = [], None, []

    def flush():
        if para:
            cur.append(("p", records.plain(" ".join(para))))
            para.clear()

    for ln in lines:
        if ln.startswith("#"):
            if cur is not None:
                flush()
            cur = []
            out.append((ln, cur))
            continue
        if cur is None or len(out) == 1:
            continue                                   # the title and the Status and Date lines under it
        if not ln.strip():
            flush()
        elif ln.startswith("- "):
            flush()
            cur.append(("li", records.plain(ln[2:])))
        elif re.match(r"\d+\. ", ln):
            flush()
            cur.append(("ol", records.plain(ln)))
        elif ln.startswith("|"):
            flush()
            cells = [x.strip() for x in ln.strip().strip("|").split("|")]
            if cur and cur[-1][0] == "table":
                cur[-1][1].append(cells)
            else:
                cur.append(("table", [cells]))
        elif re.fullmatch(r"\*\*[^*]+\*\*", ln):
            flush()
            cur.append(("h", ln))
        else:
            para.append(ln)
    flush()
    return out[1:]


def shape(blocks):
    out = []
    for kind, _ in blocks:
        if out and out[-1][0] == kind:
            out[-1][1] += 1
        else:
            out.append([kind, 1])
    return " ".join(f"{n if n > 1 else ''}{k}" for k, n in out)


def record(rel, expected):
    """A record's sections as a dict, after comparing their names and shapes with what the diagram expects."""
    secs = parse_md(rel)
    records.expect(f"{rel}: its sections and what each holds", tuple((h, shape(b)) for h, b in secs), expected)
    return dict(secs)


def kinds(blocks, kind):
    return [t for k, t in blocks if k == kind]


def pick(items, prefix, what):
    found = [t for t in items if t.startswith(prefix)]
    if len(found) != 1:
        raise records.RecordError(f"{what}: {len(found)} items begin {prefix!r}, the diagram expects one")
    return found[0]


def has(rel, text, sentence):
    if sentence not in text:
        raise records.RecordError(f"{rel}: it no longer says {sentence!r}")
    return sentence


def one(rel, text, pattern):
    found = re.findall(pattern, text, re.M)
    if len(found) != 1:
        raise records.RecordError(f"{rel}: {len(found)} matches of {pattern!r}, the diagram expects one")
    return found[0]


def plan_section(text, heading):
    lines = text.split("\n")
    if heading not in lines:
        raise records.RecordError(f"PLAN.md: no heading {heading!r}")
    out = []
    for ln in lines[lines.index(heading) + 1:]:
        if ln.startswith("#"):
            break
        if ln.strip():
            out.append(ln)
    return out


def read_backend():
    """The module-level constants of lichess.py and the fixed messages it raises, by `ast`."""
    src = records.read(LICHESS_PY)
    tree = ast.parse(src)
    consts = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            name, v = node.targets[0].id, node.value
            if isinstance(v, ast.Call) and ast.unparse(v.func) == "re.compile":
                consts[name] = ast.literal_eval(v.args[0])
            elif not isinstance(v, ast.Call):      # a constant; `log = logging.getLogger(__name__)` is not one
                consts[name] = ast.literal_eval(v)
    records.expect(f"{LICHESS_PY}: its module-level names", tuple(consts),
                   ("EXPORT_URL", "HOSTS", "GAME_PATH", "NOT_GAMES", "UNFINISHED", "COOLDOWN_SECONDS"))
    records.expect(f"{LICHESS_PY}: EXPORT_URL", consts["EXPORT_URL"], CODE_EXPORT_URL)
    records.expect(f"{LICHESS_PY}: HOSTS", tuple(sorted(consts["HOSTS"])), CODE_HOSTS)
    records.expect(f"{LICHESS_PY}: GAME_PATH", consts["GAME_PATH"], CODE_GAME_PATH)
    records.expect(f"{LICHESS_PY}: NOT_GAMES", tuple(sorted(consts["NOT_GAMES"])), CODE_NOT_GAMES)
    records.expect(f"{LICHESS_PY}: UNFINISHED", tuple(sorted(consts["UNFINISHED"])), CODE_UNFINISHED)
    records.expect(f"{LICHESS_PY}: COOLDOWN_SECONDS", consts["COOLDOWN_SECONDS"], CODE_COOLDOWN_SECONDS)
    msgs = []
    for node in ast.walk(tree):
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "AceError"
                and node.args and isinstance(node.args[0], ast.Constant)):
            msgs.append((node.lineno, node.args[0].value))
    seen = []
    for _, m in sorted(msgs):
        if m not in seen:
            seen.append(m)
    records.expect(f"{LICHESS_PY}: the fixed messages it raises", tuple(seen), CODE_REFUSALS)
    records.expect(f"{LICHESS_PY}: its User-Agent", one(LICHESS_PY, src, r'"User-Agent": "([^"]+)"'),
                   CODE_USER_AGENT)
    has(LICHESS_PY, src, 'params={"pgnInJson": "true", "division": "false"}')
    has(LICHESS_PY, src, "self._lock = asyncio.Lock()")


def read_frontend():
    """bookmark.ts: what it exports, the pages it recognises and what it says; and where the page uses it."""
    src = records.read(BOOKMARK_TS)
    records.expect(f"{BOOKMARK_TS}: what it exports",
                   tuple(re.findall(r"^export (?:const|function|type) (\w+)", src, re.M)), CODE_EXPORTS)
    records.expect(f"{BOOKMARK_TS}: OPEN", one(BOOKMARK_TS, src, r'^export const OPEN = "([^"]+)";$'), CODE_OPEN)
    records.expect(f"{BOOKMARK_TS}: the host test",
                   one(BOOKMARK_TS, src, r"^  if \(!/(.+)/\.test\(location\.hostname\)\) \{$"), CODE_BM_HOST)
    records.expect(f"{BOOKMARK_TS}: the analysis and study test",
                   one(BOOKMARK_TS, src, r"^  if \(/(.+)/\.test\(path\)\) \{$"), CODE_BM_POSITION)
    records.expect(f"{BOOKMARK_TS}: the game test",
                   one(BOOKMARK_TS, src, r"^  const game = /(.+)/\.exec\(path\);$"), CODE_BM_GAME)
    records.expect(f"{BOOKMARK_TS}: the pages that look like a game",
                   tuple(one(BOOKMARK_TS, src, r"^  if \(game && !/\^\\/\(([a-z|]+)\)\\b/\.test\(path\)\) \{$")
                         .split("|")), CODE_BM_NOT_GAMES)
    records.expect(f"{BOOKMARK_TS}: the longest PGN it sends",
                   one(BOOKMARK_TS, src, r"pgn: pgn\.length < ([\d_]+) \? pgn : \"\""), CODE_BM_PGN_LIMIT)
    records.expect(f"{BOOKMARK_TS}: its messages", tuple(re.findall(r'alert\(\s*"([^"]+)"', src)), CODE_BM_ALERTS)
    has(BOOKMARK_TS, src, "const address = `${ace}/#open=${encodeURIComponent(JSON.stringify(shared))}`;")
    has(BOOKMARK_TS, src, "send({ link: `https://lichess.org/${game[1]}` });")
    has(BOOKMARK_TS, src, "if (!window.open(address))")
    app = records.read("frontend/src/app/App.tsx")
    opened = one("frontend/src/app/App.tsx", app,
                 r"(?s)^  const openShared = \(shared: Shared \| null\) => \{\n(.*?)^  \};$")
    has("frontend/src/app/App.tsx, openShared", opened, "setAutomatic(false);")
    has("frontend/src/app/App.tsx", app, 'window.history.replaceState(null, "", location.pathname);')
    has("frontend/src/app/App.tsx", app, f'window.confirm("{CODE_CONFIRM}")')
    page = records.read("frontend/src/app/FilesPage.tsx")
    records.expect("frontend/src/app/FilesPage.tsx: uses of bookmark(location.origin)",
                   page.count("bookmark(location.origin)"), 2)
    tests = records.read("frontend/src/app/bookmark.test.ts")
    records.expect("frontend/src/app/bookmark.test.ts: its tests", tuple(re.findall(r'^it\("([^"]+)"', tests, re.M)),
                   CODE_BM_TESTS)
    pytests = records.read("backend/tests/test_lichess.py")
    records.expect("backend/tests/test_lichess.py: its tests", tuple(re.findall(r"^def (test_\w+)", pytests, re.M)),
                   CODE_PY_TESTS)
    has("backend/tests/test_lichess.py", pytests, "httpx.MockTransport(handle)")


# ---------------------------------------------------------------------------------------------- layout helpers
def row_cards(c, x, y, w, gap, specs, size=S):
    n = len(specs)
    cw = (w - (n - 1) * gap) / n
    h = max(c.card(0, 0, cw, t, b, draw=False, size=size, status=k.get("status")) for t, b, _, k in specs)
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


def mcard(c, x, y, w, title, blocks, accent, h=None, draw=True, size=S, **k):
    """A card of a record's section as the record sets it: paragraphs plain, bullets bulleted, numbered items
    numbered. blocks: (kind, text). Returns the height."""
    pad = 16
    inner = w - 2 * pad
    head = c.card(0, 0, w, title, [], draw=False, status=k.get("status"))
    rows = []
    for kind, t in blocks:
        mark = ""
        if kind == "li":
            mark = "•"
        elif kind == "ol":
            mark, t = t.split(" ", 1)
        indent = 0 if not mark else (20 if kind == "li" else 24)
        rows.append((mark, indent, t, c.para(0, 0, inner - indent, t, size, draw=False)))
    total = head + 6 + sum(r[3] + 7 for r in rows)
    if h is not None:
        total = max(h, total)
    if not draw:
        return total
    c.card(x, y, w, title, [], accent=accent, h=total, size=size, **k)
    cy = y + head - (pad - 4) + 6
    for mark, indent, t, ph in rows:
        if mark:
            c.text(x + pad, cy + size, mark, size, accent, bold=True)
        c.para(x + pad + indent, cy, inner - indent, t, size)
        cy += ph + 7
    return total


def row_mcards(c, x, y, w, gap, specs, widths=None):
    """A row of section cards of equal height, measured over every card. specs: (title, blocks, accent, kwargs)."""
    n = len(specs)
    widths = widths or [(w - (n - 1) * gap) / n] * n
    h = max(mcard(c, 0, 0, cw, t, b, a, draw=False, **k) for (t, b, a, k), cw in zip(specs, widths))
    cx = x
    for (t, b, a, k), cw in zip(specs, widths):
        mcard(c, cx, y, cw, t, b, a, h=h, **k)
        cx += cw + gap
    return h


def codes(names):
    return ", ".join(f"`{n}`" for n in names)


# ---------------------------------------------------------------------------------------------- the diagram
def build():
    adrs = {a["n"]: a for a in records.adrs()}
    for n, st in ADR_STATUS.items():
        records.expect(f"{adrs[n]['file']}: its status", adrs[n]["status"], st)
    note9 = re.sub(r"^\d{4}-\d{2}-\d{2}\W*", "", records.plain(adrs[9]["status_note"]))
    records.expect("docs/adr/0009-lichess-readiness.md: what follows its status", note9, ADR9_NOTE)

    a9 = record("docs/adr/0009-lichess-readiness.md", ADR9_SHAPE)
    a13 = record("docs/adr/0013-open-in-ace.md", ADR13_SHAPE)
    a7 = record("docs/adr/0007-fen-pgn-and-game-state.md", ADR7_SHAPE)
    records.expect("ADR 9, Decision: its two bold lines", tuple(kinds(a9["## Decision"], "h")), ADR9_HEADS)
    d9 = kinds(a9["## Decision"], "li")
    imp, ext = d9[:6], d9[6:]
    run_one, after_429 = pick(imp, "Requests run one", "ADR 9").split(". ", 1)
    run_one += "."
    if not after_429.startswith("After a 429"):
        raise records.RecordError("ADR 9, Import by link: the 429 sentence is not where the diagram expects it")
    sends = kinds(a13["### What it sends"], "table")[0]
    records.expect("ADR 13, What it sends: its columns", sends[0], SENDS_HEAD)
    sends = sends[2:]
    records.expect("ADR 13, What it sends: its pages", tuple(r[0] for r in sends), PAGE_KINDS)
    how = kinds(a13["### How it works"], "li")
    d7, c7 = kinds(a7["## Decision"], "li"), kinds(a7["## Consequences"], "li")

    plan = records.read("PLAN.md")
    readme = records.read("README.md")
    has("PLAN.md", plan, PLAN_STATUS)
    has("README.md", readme, README_STATUS)
    has("PLAN.md, Testing", plan, PLAN_TESTING)
    has("PLAN.md, Testing", plan, PLAN_BROWSER)
    has("PLAN.md, Not in the first version", plan, NOT_FIRST)
    p1 = plan_section(plan, "### 1. Board and files")
    p9 = plan_section(plan, "### 9. Open in ACE")
    box = lambda sec: tuple((ln[3] == "x", ln[6:]) for ln in sec if ln.startswith("- ["))   # noqa: E731
    records.expect("PLAN.md, phase 1: its boxes", tuple(t for t, _ in box(p1)), PHASE1)
    records.expect("PLAN.md, phase 9: its boxes", tuple(t for t, _ in box(p9)), PHASE9)
    records.expect("PLAN.md, phase 9: its unticked box", box(p9)[2][1], PHASE9_UNTICKED)
    _, questions = records.md_table("PLAN.md", "## Open questions")
    fair = [q for q in questions if "fair play" in q[0]]
    records.expect("PLAN.md, Open questions: the fair-play row", fair, [FAIR_PLAY])
    load_export = one("README.md", readme, r"^- (\*\*Load / Export\*\* .+)$")
    open_in_ace = one("README.md", readme, r"^- (\*\*Open in ACE\*\*, .+)$")
    tutor = records.read("docs/Lichess ACE Tutor.md")
    records.expect("docs/Lichess ACE Tutor.md: its headings",
                   tuple(ln for ln in tutor.split("\n") if ln.startswith("#")), TUTOR_HEADINGS)

    read_backend()
    read_frontend()

    c = Canvas(ID, "Opening a position from Lichess: import by link, and the Open in ACE bookmark",
               "Two ways a Lichess game or position gets into ACE. **A:** the player pastes a game link and the "
               "backend fetches the finished game from Lichess's game export API (ADR 9). **B:** on a lichess.org "
               "page the player clicks a bookmark, which opens the game's link or the position in ACE in a new tab "
               "(ADR 13); it replaces the browser extension ADR 9 left room for. **The import by link is built and "
               "tested with made-up replies. The bookmark is built and has not been tried on the real lichess.org, "
               "and nobody has yet read Lichess's fair-play page** (PLAN.md, phase 9 and Open questions).",
               W, "docs/adr/0009-lichess-readiness.md (every section); docs/adr/0013-open-in-ace.md (every section "
               "and the table of What it sends); docs/adr/0007-fen-pgn-and-game-state.md (Decision, Consequences); "
               "PLAN.md (the status line, phases 1 and 9, Testing, Not in the first version, Open questions); "
               "README.md (the status line, Use the board and panels); docs/Lichess ACE Tutor.md (its headings). "
               "Checked against, not drawn from: backend/ace/games/lichess.py, backend/tests/test_lichess.py, "
               "frontend/src/app/bookmark.ts, bookmark.test.ts, App.tsx, FilesPage.tsx")
    X0, X1 = c.x0, c.x1
    WW = X1 - X0
    y = c.y

    # ---- status strip
    y = status_strip(c, X0, X1, y, [
        ("ADR 9", adrs[9]["status"].lower(), "ADR 13 replaces its extension"),
        ("ADR 13", adrs[13]["status"].lower(), ""),
        ("ADR 7", adrs[7]["status"].lower(), ""),
        ("Import by link", "built", "PLAN.md, phase 1"),
        ("its tests", "tested", "PLAN.md, Testing"),
        ("Open in ACE bookmark", "built", "PLAN.md, phase 9"),
        ("on the real lichess.org", "untested", "PLAN.md, phase 9"),
        ("Browser extension", "notbuilt", "ADR 13"),
        ("Lichess's fair-play page", "open", "PLAN.md, Open questions"),
    ])
    y += c.para(X0, y, WW,
                f"ADR 9's status line: **{adrs[9]['status']}**. \"{ADR9_NOTE}\". PLAN.md: \"{PLAN_STATUS}\" "
                f"README.md: \"{README_STATUS}\". **Tested** means the automated tests, which never reach "
                "lichess.org; no record says the import by link has been run against the real Lichess.",
                14.5, "muted") + 34

    # ------------------------------------------------------------------------------------------ the picture
    y = band(c, X0, y, "The two paths (ADR 9, Import by link; ADR 13, What it sends and How it works)")
    G = 74
    R1W, R2W, R3W = 800, 600, 800
    R4W = WW - R1W - R2W - R3W - 3 * G
    r1x, r2x = X0, X0 + R1W + G
    r3x = r2x + R2W + G
    r4x = r3x + R3W + G
    P = 30
    yr = y + 12
    y1 = yr + 46

    # row 1: paste (ACE tab), the import (backend), the export API (Lichess)
    paste = ("A · Load / Export: paste a game link",
             [f"{pick(imp, 'The user pastes', 'ADR 9').split('. ')[0]}. (ADR 9, Import by link)",
              f"{load_export} (README.md, Use the board and panels)"], "brown", {})
    imp_card = ("The import by link",
                [pick(imp, "The user pastes", "ADR 9").split(". ", 1)[1],
                 run_one,
                 pick(imp, "Requests carry", "ADR 9") + " (ADR 9, Import by link)"], "teal", {"status": "tested"})
    api = ("Lichess's game export API", [pick(imp, "It calls", "ADR 9") + " (ADR 9)"], "pink", {})
    cw2, cw3, cw4 = R2W - 2 * P, R3W - 2 * P, R4W - 2 * P
    H1 = max(c.card(0, 0, cw2, paste[0], paste[1], draw=False),
             c.card(0, 0, cw3, imp_card[0], imp_card[1], draw=False, status="tested"),
             c.card(0, 0, cw4, api[0], api[1], draw=False))
    # row 2: ACE opens what arrived; python-chess; the refusals
    y2 = y1 + H1 + 96
    opens = ("B · ACE opens what the bookmark sent",
             [pick(how, "ACE loads it", "ADR 13"), pick(how, "If the tab", "ADR 13"),
              pick(how, "Opening a position", "ADR 13") + " (ADR 13, How it works)"], "brown", {})
    sub = (cw3 - 40) / 2
    pychess = ("python-chess reads what arrives",
               [pick(d7, "The backend reads", "ADR 7") + " (ADR 7, Decision)",
                pick(c7, "Invalid FEN", "ADR 7"),
                pick(c7, "PGN files can", "ADR 7") + " (ADR 7, Consequences)"], "blue", {})
    refused = ("Refused by the import",
               [pick(imp, "Games with status", "ADR 9"),
                after_429,
                pick(imp, "Studies and private", "ADR 9"),
                "Any other address: the backend builds the request itself, \"so it never fetches an arbitrary URL\" "
                "(ADR 9, Import by link)"], "red", {"dash": "7 5"})
    H2 = max(c.card(0, 0, cw2, opens[0], opens[1], draw=False),
             c.card(0, 0, sub, pychess[0], pychess[1], draw=False),
             c.card(0, 0, sub, refused[0], refused[1], draw=False))
    # row 3: the board
    y3 = y2 + H2 + 84
    board = ("The game or position, on the board",
             ["The frontend holds the resulting game tree and does not parse files itself (ADR 7, Decision)",
              "From a link, the whole game. From an analysis board or a study, the position shown, with its moves "
              "if the page offers them as PGN (ADR 13, What it sends)"], "brown", {})
    H3 = c.card(0, 0, cw2, board[0], board[1], draw=False)

    # region 1: the lichess.org page and the bookmark
    pw_, bgap = 270, 150
    bx = r1x + P + pw_ + bgap
    bw = R1W - 2 * P - pw_ - bgap
    page_specs = []
    for kind, what in sends:
        last = kind == PAGE_KINDS[-1]
        page_specs.append((f"{kind}{'' if last else ' page' if kind == 'Game' else ''}", [what],
                           "red" if last else "pink", {"dash": "7 5"} if last else {}))
    page_h = [c.card(0, 0, pw_, t, b, draw=False, size=13.5) for t, b, _, _ in page_specs]
    PGAP = 26
    decision = kinds(a13["## Decision"], "p")
    bm = ("The Open in ACE bookmark",
          [decision[1],
           kinds(a13["### What it sends"], "p")[0] + " (ADR 13, What it sends)",
           pick(how, "The bookmark opens", "ADR 13") + " (ADR 13, How it works)"], "brown",
          {"status": "untested", "status_extra": "on the real lichess.org"})
    bm_own = c.card(0, 0, bw, bm[0], bm[1], draw=False, status="untested")
    pages_bottom = y1 + sum(page_h) + PGAP * (len(page_h) - 1)
    bm_h = max(bm_own, pages_bottom - y1, y2 + H2 / 2 + 40 - y1)
    y_bottom = max(y3 + H3, y1 + bm_h, pages_bottom) + P

    c.region(r1x, yr, R1W, y_bottom - yr, "A lichess.org page, in the player's browser", "pink")
    c.region(r2x, yr, R2W, y_bottom - yr, "The browser: the ACE page", "brown")
    c.region(r3x, yr, R3W, y_bottom - yr, "The backend process (FastAPI)", "teal")
    c.region(r4x, yr, R4W, y_bottom - yr, "lichess.org", "pink")

    # cards
    c.card(r2x + P, y1, cw2, paste[0], paste[1], accent="brown", h=H1)
    c.card(r3x + P, y1, cw3, imp_card[0], imp_card[1], accent="teal", h=H1, status="tested",
           status_extra="made-up replies")
    c.card(r4x + P, y1, cw4, api[0], api[1], accent="pink", h=H1)
    c.card(r2x + P, y2, cw2, opens[0], opens[1], accent="brown", h=H2)
    pcx, rfx = r3x + P, r3x + P + sub + 40
    c.card(pcx, y2, sub, pychess[0], pychess[1], accent="blue", h=H2)
    c.card(rfx, y2, sub, refused[0], refused[1], accent="red", h=H2, dash="7 5")
    c.card(r2x + P, y3, cw2, board[0], board[1], accent="brown", h=H3)
    c.card(bx, y1, bw, bm[0], bm[1], accent="brown", h=bm_h, **bm[3])
    py = y1
    page_mid = []
    for (t, b, acc, k), ph in zip(page_specs, page_h):
        c.card(r1x + P, py, pw_, t, b, accent=acc, size=13.5, **k)
        page_mid.append(py + ph / 2)
        py += ph + PGAP

    # arrows: path A
    m1 = y1 + H1 / 2
    c.arrow([(r2x + P + cw2, m1), (r3x + P, m1)], "brown", label="A1")
    c.arrow([(r3x + P + cw3, m1 - 22), (r4x + P, m1 - 22)], "teal", label="A2")
    c.arrow([(r4x + P, m1 + 22), (r3x + P + cw3, m1 + 22)], "pink", label="A3")
    c.arrow([(pcx + sub / 2, y1 + H1), (pcx + sub / 2, y2)], "teal", label="A4")
    c.arrow([(rfx + sub / 2, y1 + H1), (rfx + sub / 2, y2)], "red", dash="7 5", label="refused")
    m3 = y3 + H3 / 2
    c.arrow([(pcx + sub / 2, y2 + H2), (pcx + sub / 2, m3), (r2x + P + cw2, m3)], "blue", label="A5 · B5", lpos=0.62)
    # arrows: path B
    labels = ("B1 · the link", "B1 · position", "B1 · position", "a message")
    for i, my in enumerate(page_mid):
        last = i == len(page_mid) - 1
        c.arrow([(r1x + P + pw_, my), (bx, my)], "red" if last else "brown", dash="7 5" if last else None,
                label=labels[i])
    m2 = y2 + H2 / 2
    c.arrow([(bx + bw, m2), (r2x + P, m2)], "brown", label="B2")
    bx3 = r2x + P + cw2 / 2
    c.arrow([(bx3, y2), (bx3, y1 + H1)], "brown", label="B3 · a game's link")
    c.arrow([(r2x + P + cw2, m2), (pcx, m2)], "brown", label="B4")
    y = y_bottom + 26
    y += c.legend(X0, y, [
        ("box", "pink", "lichess.org: its pages and its API"),
        ("box", "brown", "the player and the browser"),
        ("box", "teal", "the backend"),
        ("box", "blue", "python-chess: computed, not AI"),
        ("arrow", "grey", "data or a request"),
        ("arrow", "red", "a refusal or a message, nothing opened", "7 5"),
    ]) + 22

    # ---- the key
    game_row, analysis_row, study_row, else_row = sends
    kcols = [("Arrow", 110, {"bold": True}), ("From, to", 520), ("What moves, in the record's words", WW - 1010),
             ("Record", 380)]
    y += c.table(X0, y, kcols, [
        {"cells": ["A1", "The Load / Export page to the backend", pick(imp, "The user pastes", "ADR 9"),
                   "ADR 9, Import by link"], "accent": "teal"},
        ["A2", "The backend to Lichess's game export API",
         f"{pick(imp, 'It calls', 'ADR 9')} {run_one} "
         f"{pick(imp, 'Requests carry', 'ADR 9')}", "ADR 9, Import by link"],
        ["A3", "Lichess to the backend", "JSON with the PGN included.", "ADR 9, Import by link"],
        ["A4", "The import to python-chess", pick(d7, "The backend reads", "ADR 7").split(". ")[0] + ".",
         "ADR 7, Decision"],
        ["A5 · B5", "python-chess to the page", "The frontend holds the resulting game tree and does not parse "
         "files itself. " + pick(d7, "PGN keeps", "ADR 7"), "ADR 7, Decision"],
        {"cells": ["refused", "The import, back to the player",
                   f"{pick(imp, 'Games with status', 'ADR 9')} {after_429} "
                   f"{pick(imp, 'Studies and private', 'ADR 9')}", "ADR 9, Import by link"], "accent": "red"},
        {"cells": ["B1", "The page to the bookmark, when the player clicks it",
                   f"**Game:** {game_row[1]}. {kinds(a13['### What it sends'], 'p')[0]} **Analysis board:** "
                   f"{analysis_row[1]}. **Study:** {study_row[1]}.",
                   "ADR 13, What it sends"], "accent": "brown"},
        {"cells": ["a message", "The bookmark, back to the player", f"**Anything else:** {else_row[1]}.",
                   "ADR 13, What it sends"], "accent": "red"},
        ["B2", "The bookmark to a new tab", f"{decision[0].split('** ', 1)[1].split('. ', 1)[1]} "
         f"{pick(how, 'The bookmark opens', 'ADR 13')}", "ADR 13, Decision and How it works"],
        ["B3", "A game's link, to the import by link (then A1 to A5)",
         f"{game_row[1]}. {pick(how, 'ACE loads it', 'ADR 13')}", "ADR 13, What it sends and How it works"],
        ["B4", "A position, to python-chess",
         f"{pick(how, 'ACE loads it', 'ADR 13')} {pick(c7, 'Invalid FEN', 'ADR 7')}",
         "ADR 13, How it works; ADR 7, Consequences"],
    ], size=S, anchor="key") + 44

    # ------------------------------------------------------------------------------------------ built, tested, tried
    y = band(c, X0, y, "What is built, tested and tried (PLAN.md; README.md)")
    y += row_cards(c, X0, y, WW, 32, [
        ("Import by link",
         ["**Built:** \"Import finished Lichess games by link\" is ticked (PLAN.md, phase 1).",
          "**Tested:** `uv run pytest` \"Covers facts, graph, cache, invalid JSON, limit errors, PGN round trips "
          "and Lichess import\" (PLAN.md, Testing).",
          f"The diagram's own reading of the code: the {len(CODE_PY_TESTS)} tests in `test_lichess.py` answer "
          "with made-up replies through `httpx.MockTransport` and never reach lichess.org.",
          "No record says it has been run against the real Lichess."], "teal", {"status": "tested"}),
        ("The Open in ACE bookmark",
         ["**Built:** both boxes for the bookmark and for what ACE opens are ticked (PLAN.md, phase 9).",
          f"**Untested on the real lichess.org:** \"{PHASE9_UNTICKED}\" is the one unticked box (PLAN.md, phase 9). "
          f"\"{PLAN_STATUS}\" (PLAN.md).",
          "No record says the bookmark is covered by the automated tests: PLAN.md, Testing names \"panels, "
          "highlights, chat and the automatic toggle\" under Browser, not the bookmark.",
          f"The diagram's own reading of the code: `bookmark.test.ts` has {len(CODE_BM_TESTS)} tests, of reading "
          "what was sent and of the bookmark being one valid script. None runs it on a page."],
         "amber", {"status": "untested", "status_extra": "on the real lichess.org"}),
        ("The browser extension",
         ["ADR 9 designed for it and did not build it: \"Import Lichess games now and leave room for an "
          "extension\" (ADR 9, title).",
          "\"This replaces the extension as phase 9 of the plan. The pairing in ADR 9 is no longer needed.\" "
          "(ADR 13, Consequences)",
          "\"This replaces the Lichess extension planned earlier.\" (PLAN.md, phase 9)",
          "\"Help during live games\" is not in the first version (PLAN.md, Not in the first version)."],
         "red", {"status": "notbuilt"}),
        ("Lichess's fair-play page",
         [f"\"{FAIR_PLAY[0]}\". Settle by: \"{FAIR_PLAY[1]}\" (PLAN.md, Open questions).",
          "\"Lichess refuses automated requests for its rules pages, so this isn't confirmed.\" (ADR 13, Context)",
          "\"The reported extension rule doesn't seem to cover a bookmark, but that isn't confirmed either.\" "
          "(ADR 13, Check before relying on it)",
          "ADR 13's two sources are \"Search summaries only, not read in full\" (ADR 13, Sources)."],
         "red", {"status": "open"}),
    ]) + 26

    def plan_rows(n, sec):
        rows = []
        for ln in sec:
            if ln.startswith("- ["):
                done = ln[3] == "x"
                rows.append({"cells": [str(n), "[[teal|ticked]]" if done else "[[amber|not ticked]]",
                                       records.plain(ln[6:])], "accent": None if done else "amber"})
            else:
                rows.append([str(n), "", records.plain(ln)])
        return rows

    half = (WW - 32) / 2
    pcols = [("Phase", 80, {"bold": True}), ("Box", 130), ("PLAN.md, the phase whole", half - 210)]
    t1 = c.table(X0, y, pcols, plan_rows(1, p1), size=S, anchor="phase-1")
    t9 = c.table(X0 + half + 32, y, pcols, plan_rows(9, p9), size=S, anchor="phase-9")
    y += max(t1, t9) + 18
    y += c.para(X0, y, WW, f"README.md, Use the board and panels: {load_export} {open_in_ace}", 14, "muted") + 44

    # ------------------------------------------------------------------------------------------ ADR 9 in full
    y = band(c, X0, y, "ADR 9, section by section: " + adrs[9]["title"], status=adrs[9]["status"].lower(),
             extra=ADR9_NOTE)
    y += row_mcards(c, X0, y, WW, 28, [
        ("ADR 9 · Context", a9["## Context"], "grey", {}),
        ("Decision: Import by link", [("li", t) for t in imp], "teal", {"status": "tested",
                                                                       "anchor": "import-by-link"}),
        ("Decision: Design for a later extension", [("li", t) for t in ext], "teal", {"anchor": "board-independent"}),
        ("Consequences", a9["## Consequences"], "amber", {}),
        ("Alternatives", a9["## Alternatives"] + [("p", "**Sources**")] + a9["## Sources"], "grey", {}),
    ], widths=[400, 700, 620, 660, WW - 4 * 28 - 2380]) + 18
    y += c.para(X0, y, WW,
                "**What stays board-independent** is the second Decision card: the panels and chat as a module that "
                "doesn't depend on the board component, an API under `/api/v1` that takes a FEN or PGN, and "
                "highlights as plain squares and arrows. The extension these were for is not built; ADR 13 says the "
                "pairing \"is no longer needed\" and that an extension \"can be reconsidered once the rules have "
                "been read\" (ADR 13, Consequences and Alternatives).", 14, "muted") + 44

    # ------------------------------------------------------------------------------------------ ADR 13 in full
    y = band(c, X0, y, "ADR 13, section by section: " + adrs[13]["title"], status=adrs[13]["status"].lower())
    y += row_mcards(c, X0, y, WW, 28, [
        ("ADR 13 · Context", a13["## Context"], "grey", {}),
        ("Decision", a13["## Decision"], "brown", {"status": "untested", "status_extra": "on the real lichess.org",
                                                    "anchor": "bookmark-decision"}),
        ("Decision: How it works", a13["### How it works"], "brown", {"anchor": "how-it-works"}),
        ("Check before relying on it", a13["## Check before relying on it"], "amber",
         {"status": "untested", "status_extra": "none of the three answered in a record", "dash": "4 3",
          "anchor": "check-before"}),
    ], widths=[560, 540, 900, WW - 3 * 28 - 2000]) + 30

    c.text(X0, y + 17, "Decision: What it sends (ADR 13, the table whole)", 17, "ink", bold=True)
    y += 34
    tw_ = 1500
    scols = [(SENDS_HEAD[0], 260, {"bold": True}), (SENDS_HEAD[1], tw_ - 260)]
    srows = [{"cells": [records.plain(k), records.plain(v)], "accent": "red"} if k == PAGE_KINDS[-1]
             else [records.plain(k), records.plain(v)] for k, v in sends]
    th = c.table(X0, y, scols, srows, size=S, anchor="what-it-sends")
    ch = mcard(c, X0 + tw_ + 32, y, WW - tw_ - 32, "Under the table", a13["### What it sends"][1:], "brown")
    y += max(th, ch) + 30
    y += row_mcards(c, X0, y, WW, 28, [
        ("Consequences", a13["## Consequences"], "amber", {}),
        ("Alternatives", a13["## Alternatives"], "grey", {}),
        ("Sources", a13["## Sources"], "grey", {}),
    ], widths=[1400, 980, WW - 2 * 28 - 2380]) + 44

    # ------------------------------------------------------------------------------------------ ADR 7, in part
    y = band(c, X0, y, "How what arrives is loaded and checked (ADR 7, in part: B1 draws the rest)",
             status=adrs[7]["status"].lower())
    y += row_cards(c, X0, y, WW, 28, [
        ("Read by the backend", [pick(d7, "The backend reads", "ADR 7") + " (ADR 7, Decision)",
                                 pick(d7, "Load by paste", "ADR 7")], "blue", {}),
        ("What a PGN keeps", [pick(d7, "PGN keeps", "ADR 7") + " (ADR 7, Decision)",
                              pick(d7, "Exporting a game", "ADR 7")], "blue", {}),
        ("Standard chess only", [pick(d7, "The first version", "ADR 7") + " (ADR 7, Decision)"], "blue", {}),
        ("When it cannot be read", [pick(c7, "Invalid FEN", "ADR 7"), pick(c7, "PGN files can", "ADR 7"),
                                    pick(c7, "Upload size", "ADR 7") + " (ADR 7, Consequences)"], "red", {}),
    ]) + 18
    y += c.para(X0, y, WW,
                "**Where it began.** `docs/Lichess ACE Tutor.md` is titled \"Lichess ACE Tutor\" and has three "
                "headings: Panels, Board Hints and Checklist Settings. ADR 9 calls an extension first \"closer to "
                "the original tutor notes\" (ADR 9, Alternatives). The diagram's own observation: the note names "
                "Lichess only in its title, and says nothing of an import, an extension or a bookmark.",
                14, "muted") + 44

    # ------------------------------------------------------------------------------------------ the code check
    y = band(c, X0, y, "The code, read when this diagram is built, beside the records")
    y += c.para(X0, y, WW,
                f"The diagram's own comparison. The middle columns are read from `{LICHESS_PY}` (with `ast`) and "
                f"`{BOOKMARK_TS}`, `App.tsx` and `FilesPage.tsx` (strict patterns), and the build fails when "
                "either stops saying what is shown. Where the last column says the record is silent, the code "
                "does something no record states.", 14, "muted") + 14
    ccols = [("What", 300, {"bold": True}), ("The record", 760), ("The backend: `lichess.py`", 720),
             ("The bookmark and the page: `bookmark.ts`, `App.tsx`, `FilesPage.tsx`", 720),
             ("The diagram's reading", WW - 2500)]
    y += c.table(X0, y, ccols, [
        ["The host", "\"a Lichess game link\"; \"Clicking it on a Lichess page\" (ADR 9; ADR 13)",
         f"`HOSTS`: {codes(CODE_HOSTS)}, over http or https. Else: \"{CODE_REFUSALS[0]}\"",
         f"The page's host must match `{CODE_BM_HOST}`. Else: \"{CODE_BM_ALERTS[1]}\"", "The same two hosts"],
        ["The game ID", "\"The backend takes the 8-character game ID\" (ADR 9)",
         f"`GAME_PATH`: `{CODE_GAME_PATH}`. Eight letters or digits; four more (a player's own link) and "
         "`/white` or `/black` are accepted and dropped",
         f"`{CODE_BM_GAME}`. It sends `https://lichess.org/` and the first eight characters only",
         "The bookmark's `\\w` also admits an underscore, which the backend refuses. The four more characters and the "
         "colour are in no record"],
        ["Pages that look like a game", "No record lists them",
         f"`NOT_GAMES`: {codes(CODE_NOT_GAMES)}. Message: \"{CODE_REFUSALS[1]}\"",
         f"{codes(CODE_BM_NOT_GAMES)}; `analysis` and `study` are tested first", "They differ: the backend's list lacks `features` and `timeline`"],
        ["The request", f"\"{pick(imp, 'It calls', 'ADR 9')}\" (ADR 9)",
         f"`EXPORT_URL`: `{CODE_EXPORT_URL}`, with `pgnInJson` true, behind one lock. `User-Agent`: "
         f"`{CODE_USER_AGENT}`", "Makes no request to Lichess", "As recorded"],
        ["Unfinished games", f"\"{pick(imp, 'Games with status', 'ADR 9')}\" (ADR 9)",
         f"`UNFINISHED`: {codes(CODE_UNFINISHED)}. Message: \"{CODE_REFUSALS[2]}\"",
         "On a game page it sends only the link, so the backend's check applies", "As recorded"],
        ["After a 429", f"\"{after_429}\" (ADR 9)",
         f"`COOLDOWN_SECONDS`: {CODE_COOLDOWN_SECONDS}, during which no request is sent", "—", "As recorded"],
        ["Other replies", "No record lists them",
         f"\"{CODE_REFUSALS[5]}\" (404); \"{CODE_REFUSALS[4]}\"; \"{CODE_REFUSALS[6]}\"; \"{CODE_REFUSALS[3]}\"",
         "—", "The record is silent"],
        ["The pages the bookmark reads", "Game; Analysis board; Study; Anything else (ADR 13, What it sends)",
         "—", f"`{CODE_BM_POSITION}` for the analysis board and a study; the game pattern above; else: "
         f"\"{CODE_BM_ALERTS[3]}\"", "The same four rows"],
        ["A position that cannot be found",
         "\"the bookmark asks the user to copy the FEN from Lichess and paste it into ACE\" (ADR 13, Check before "
         "relying on it)", "—", f"\"{CODE_BM_ALERTS[2]}\"", "As recorded"],
        ["What is sent", f"\"{pick(how, 'The bookmark opens', 'ADR 13')}\" (ADR 13, How it works)", "—",
         f"`OPEN`: `{CODE_OPEN}`, then JSON holding either `link`, or `fen` and `pgn`. A PGN of "
         f"{CODE_BM_PGN_LIMIT.replace('_', ',')} characters or more is left out", "The record says the link, FEN or PGN. The code sends a position as FEN and PGN together. The length "
         "limit is in no record"],
        ["The address it opens", "`http://127.0.0.1:8000/#open=…`; \"It opens ACE only at its usual address\" "
         "(ADR 13, How it works; Consequences)", "—",
         "`bookmark(location.origin)`: the address of the page the button was dragged from", "The same when the button is dragged from the app at its usual address. Dragged from the development "
         "page (README.md, Develop: `http://127.0.0.1:5173`), it opens that one"],
        ["A blocked new tab", "No record mentions it", "—", f"\"{CODE_BM_ALERTS[0]}\"", "The record is silent"],
        ["On arrival", f"\"{pick(how, 'ACE loads it', 'ADR 13')}\" \"{pick(how, 'If the tab', 'ADR 13')}\" "
         f"\"{pick(how, 'Opening a position', 'ADR 13')}\" (ADR 13, How it works)", "—",
         "`readShared` reads it; `history.replaceState` removes it; `setAutomatic(false)` turns automatic analysis "
         f"off first; the page asks \"{CODE_CONFIRM}\"; `findPosition` goes to the position within the moves",
         "As recorded"],
        ["What `bookmark.ts` exports", "\"Reading the page stays in one small file\" (ADR 13, Consequences)", "—",
         codes(CODE_EXPORTS), "One file, as recorded"],
    ], size=13.5, anchor="code-check") + 30
    return c

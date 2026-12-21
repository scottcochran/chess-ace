"""D2 — The Reference cards: Opening, Tabiya, Endgame. ADR 14 drawn whole.

Reads docs/adr/0014-optional-reference-cards.md section by section at build time (every paragraph, bullet and
table), and the numbers it states. The same numbers are read from the code (`reference.py`, `evaluate.py`,
`tablebase.py`, `openings.tsv`, `App.tsx` and a few more) and held below as literals; the thresholds table draws
what the record says beside what the code says. A constant added, removed or changed fails the build until this
diagram is amended.

The selected piece's group, `pce` (ADR 22), is not a Reference card and is not drawn here. It is read because the
record's "4 requests per position instead of 3" is compared with the code's groups: `pce` is in `GROUPS` and is left
out of what **Analyze position** asks for (`askedGroups` in `layout.ts`, and ADR 22's own sentence)."""
import ast
import re

import records
from lib import Canvas, STATUS, text_width

ID, SLUG = "D2", "reference-cards"
RECORDS = ("ADR-14",)

W = 3100
S = 14

ADR14 = "docs/adr/0014-optional-reference-cards.md"
ADR2 = "docs/adr/0002-engine-grounded-facts.md"
ADR5 = "docs/adr/0005-opa-policy-per-agent.md"
STRUCTS = "docs/pawn-structures.md"
REF_PY = "backend/ace/facts/reference.py"
EVAL_PY = "backend/ace/facts/evaluate.py"
TOOLS_PY = "backend/ace/facts/tools.py"
TB_PY = "backend/ace/reference/tablebase.py"
TSV = "backend/ace/reference/openings.tsv"
APP_TSX = "frontend/src/app/App.tsx"
TREE_TS = "frontend/src/app/tree.ts"
API_PY = "backend/ace/api/app.py"
LICHESS_PY = "backend/ace/games/lichess.py"
SCHEMA_PY = "backend/ace/agents/schema.py"
LAYOUT_TS = "frontend/src/ace-panels/layout.ts"
ADR22 = "docs/adr/0022-describe-the-selected-piece.md"
TESTS_PY = "backend/tests/test_reference.py"

# ------------------------------------------------------------------------------------- what the diagram expects
EXPECTED_ADRS = ((2, "Accepted"), (5, "Accepted"), (14, "Accepted"), (22, "Accepted"))

# ADR 14: its headings, and the shape of each section (p paragraph, b bullet, q quotation, n numbered, t table)
SHAPE = (
    ("## Context", "ppp"),
    ("## Decision", "pt"),
    ("### Opening", "bbbbbb"),
    ("### Tabiya", "ppqpp"),
    ("### Endgame", "tbbbbptbbb"),
    ("### AI analysis, policies and chat", "bbbbb"),
    ("### Checklist", "p"),
    ("## Consequences", "bbbbbbb"),
    ("## Alternatives", "bbbbb"),
    ("## Build order", "pnnn"),
    ("## Sources", "bbbbbb"),
)
CARDS_HEAD = ["Card", "Question it answers", "Source"]
PIECES_HEAD = ["Pieces on the board, kings included", "What the card shows"]
SOURCES_HEAD = ["", "Lichess tablebase (suggested)", "Files on this computer"]
SOURCES_ROWS = ("Covers", "Needs", "Privacy")
STRUCTURES = 12                       # names in ADR 14's quoted list, and entries in docs/pawn-structures.md

# The numbers ADR 14 states, each found in its text by a pattern
ADR14_NUMBERS = {
    "still_recent": (r"more than (\d+) half-moves back", (20,)),
    "tabiya_lines": (r"at least (\d+) named lines continue from it", (10,)),
    "tabiya_moves": (r"by at least (\d+) different moves", (3,)),
    "tabiya_ply": (r"at least (\d+) half-moves into the game", (6,)),
    "exact": (r"\| (\d+) or fewer \|", (7,)),
    "inexact": (r"\| (\d+) or more \|", (8,)),
    "covers": (r"\| Covers \| Up to (\d+) pieces \| Up to (\d+) pieces \|", (7, 5)),
    "pause": (r"with (a minute)'s pause if Lichess asks for one, as for game imports", ("a minute",)),
    "download": (r"A (\d+) MB download", (378,)),
    "named": (r"has (\d),(\d+) named lines", (3, 865)),
    "size": (r"It is about (\d+) KB", (400,)),
    "half": (r"half of its lines are (\d+) half-moves or shorter", (9,)),
    "najdorf": (r"the Najdorf, with (\d+) lines and (\d+) moves", (31, 10)),
    "history": (r"sends up to (\d+) earlier positions for this; before this record it sent (six)", (400, "six")),
    "requests": (r"makes (\d+) requests per position instead of (\d+)", (4, 3)),
    "structures": (r"recognises (twelve) structures", ("twelve",)),
    "carlsbad": (r"has only (\d+) named lines beyond it", (4,)),
    "six_pieces": (r"(\d+) pieces need (\d+) GB", (6, 149)),
    "cost": (r"roughly \$(0\.\d+) instead of \$(0\.\d+) with Mammouth", ("0.003", "0.002")),
}

# The code
REFERENCE_INTS = {"SHOWN_MOVES": 6, "STILL_RECENT": 20, "TABIYA_LINES": 10, "TABIYA_MOVES": 3, "TABIYA_PLY": 6}
ENDGAME_POINTS = 26
PIECE_VALUES = {"KNIGHT": 3, "BISHOP": 3, "ROOK": 5, "QUEEN": 9}
TABLEBASE_CONSTANTS = {"URL": "https://tablebase.lichess.ovh/standard", "ONLINE_PIECES": 7, "COOLDOWN_SECONDS": 60}
CACHE_PREFIX = "tablebase|"
IMPORT_COOLDOWN = 60                  # backend/ace/games/lichess.py: "as for game imports"
MAX_HISTORY = 400                     # backend/ace/api/app.py, and the page's limit in tree.ts
TSV_ROWS = 7983                       # positions in openings.tsv
TSV_NAMED = 3865                      # of them, with a name
TSV_BYTES = 728695
TSV_NAMED_UPTO = {8: 1764, 9: 2071}   # named positions at most this many half-moves in: 9 is the median
NAJDORF = ("B90", "Sicilian Defense: Najdorf Variation", 10, 31)      # eco, name, ply, lines
TABLEBASE_KEY = "ace.tablebase"
LOOKUPS = ("allow", "refuse")         # App.tsx; null until the player has answered
NOTICE_PIECES = 7                     # App.tsx: "Allow that for endgames with 7 or fewer pieces?"
REF_GROUP = ("opening", "tabiya", "endgame")
CORE_GROUPS = ("mpt", "cca", "tps")
ALL_GROUPS = ("mpt", "cca", "tps", "ref", "pce")
PIECE_GROUP = "pce"                   # ADR 22: the selected piece, asked only by its card's own button
POSITION_GROUPS = ("mpt", "cca", "tps", "ref")      # what analyzing a position can ask for: every group but `pce`
# layout.ts: what "Analyze position" asks for
ASKED_LINES = ("export const askedGroups = (layout: Layout): Group[] =>",
               '  shownGroups(layout).filter((id) => id !== "pce");')
# ADR 22, AI analysis, policy and chat: the piece's request is not one of a position's
ADR22_ASKED = ("It is asked only by the card's own button, **Analyze this piece**, at one model request per piece. "
               "**Analyze position** and **Analyze every position** leave it out, so a click never costs a request.")
ADR22_GROUP = "A thirteenth agent, `piece`, has its own prompt and policy, in a fifth group, `pce`."
OPENING_CHECK_AGENTS = ("endgame", "opening", "tabiya")               # policies that use `openings_known`
REFERENCE_TESTS = 34                  # test functions in backend/tests/test_reference.py
# What each card says when it has nothing for the model to explain (`aside=True` in reference.py)
IDLE = {
    "opening": ("This position is not in the list of named openings. Load the whole game to see which opening it "
                "came from.", "No named opening was found in this game."),
    "tabiya": ("No tabiya or well-known pawn structure was recognised here.",),
    "endgame": ("The game is over.", "This is not an endgame yet."),
}
IDLE_BY_TEST = {"opening": 1, "tabiya": 0, "endgame": 0}              # `aside=` set by a test, not always

# The other records
ADR2_SENTENCE = ("Each agent has a facts builder: the nine below, and the three optional reference agents of ADR 14, "
                 "whose facts come from the sources that record names. Every fact has an ID, such as `captures.3`, "
                 "so that commentary can cite it.")
ADR2_DECISION = "Code computes the facts, and the model only explains them."
ADR5_ROW = ("After the call, Opening, Tabiya and Endgame only",
            "Is every opening named in the text also named in the facts?")
ADR5_DENIED = "A panel denied after the call shows its facts and the reason. There is no automatic retry."
STRUCTS_STATUS = ("**Status:** reviewed on 2026-12-17 and built into the app, in "
                  "`backend/ace/reference/structures.py`. Change both together.")
STRUCTS_WARNING = ("The Tabiya card (ADR 14) shows these as facts, so a mistake here is taught as true. They were "
                   "written from general chess knowledge and not checked against a book or database.")
PHASE10 = (
    (True, "An optional Reference category, off until chosen under **Panels**"),
    (True, "Opening card, from Lichess's list of named lines"),
    (True, "Endgame card, with exact results from Lichess's tablebase or files on disk"),
    (True, "Review the pawn structures for the Tabiya card"),
    (True, "Tabiya card, with known positions and twelve pawn structures"),
    (True, "Try all three cards with a real key: four analyses through Mammouth passed the policies and read "
           "correctly"),
)
PHASE10_DONE = ("**Done when** a Najdorf game names its opening and where it left the named lines, and king and "
                "pawn against king shows which moves hold the result.")
PLAN_TESTING = (
    "**Backend:** `uv run pytest` with a fake model, so tests cost nothing. Covers facts, graph, cache, invalid "
    "JSON, limit errors, PGN round trips and Lichess import.",
    "**Policies:** `opa test policies/`, with allow and deny cases for all fifteen policies. The same cases also "
    "run through the built Wasm bundle.",
)
README_PANELS = (
    "**Reference** panels are optional: turn on **Opening**, **Tabiya** or **Endgame** under **Panels**. Opening "
    "names the opening and shows where the game left the named lines. Tabiya recognises well-known positions and "
    "twelve pawn structures, with each side's usual plans and the pawn moves that would change the structure. "
    "Endgame gives the exact result once 7 or fewer pieces are left, and says which moves keep it. That lookup "
    "sends the position to Lichess, so the app asks first. While one of them is shown, analyzing a position can "
    "take a fourth request.")
README_SYZYGY = ("`ACE_SYZYGY`", "A folder of Syzygy tablebase files (`.rtbw`), to look endgames up without Lichess")
README_REAL = "Only Mammouth, Ollama, Groq and Anthropic have been tested with real models so far."
README_FOURTH = "A Reference panel on show can add a fourth."


# ---------------------------------------------------------------------------------------------- layout helpers
def row_cards(c, x, y, w, gap, specs, size=S):
    """A row of cards of equal height, measured over every card in the row. specs: (title, body, accent, kwargs)."""
    n = len(specs)
    cw = (w - (n - 1) * gap) / n
    h = max(c.card(0, 0, cw, t, b, draw=False, size=size, **k) for t, b, _, k in specs)
    for i, (t, b, acc, k) in enumerate(specs):
        c.card(x + i * (cw + gap), y, cw, t, b, accent=acc, h=h, size=size, **k)
    return h


def band(c, x, y, title, accent="ink", status=None, extra=""):
    c.text(x, y + 22, title, 22, accent, bold=True)
    if status:
        c.status(x + text_width(title, 22, True) + 20, y + 4, status, extra)
    return y + 54


def status_strip(c, x0, x1, y, items):
    """items: (label, key, extra). key is a lib STATUS key, or ("Custom label", accent, dash)."""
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


# ---------------------------------------------------------------------------------------------- strict reads
def section(text, rel, heading):
    lines = text.split("\n")
    if heading not in lines:
        raise records.RecordError(f"{rel}: no heading {heading!r}")
    out = []
    for ln in lines[lines.index(heading) + 1:]:
        if ln.startswith("#"):
            break
        out.append(ln)
    return out


def parts(lines):
    """A section as a list of (kind, content): p paragraph, b bullet, q quotation, n numbered item, t table (its
    rows, cells stripped, the rule under the header left out)."""
    out, table = [], None
    for ln in lines:
        if ln.startswith("|"):
            if table is None:
                table = []
                out.append(("t", table))
            cells = [x.strip() for x in ln.strip().strip("|").split("|")]
            if not (len(table) == 1 and set("".join(cells)) <= set("-: ")):
                table.append(cells)
            continue
        table = None
        if not ln.strip():
            continue
        if ln.startswith("- "):
            out.append(("b", records.plain(ln[2:])))
        elif ln.startswith("> "):
            out.append(("q", records.plain(ln[2:])))
        elif re.match(r"\d+\. ", ln):
            out.append(("n", records.plain(ln)))
        else:
            out.append(("p", records.plain(ln)))
    return out


def one_line(text, rel, start):
    """The one line of a file that starts so, with links reduced to their text."""
    found = [ln for ln in text.split("\n") if ln.startswith(start)]
    if len(found) != 1:
        raise records.RecordError(f"{rel}: {len(found)} lines start with {start!r}, the diagram expects one")
    return records.plain(found[0])


def constants(rel, kinds):
    """Module-level NAME = <literal of one of the kinds> assignments of a Python file."""
    out = {}
    for node in ast.parse(records.read(rel)).body:
        if (isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
                and isinstance(node.value, ast.Constant) and type(node.value.value) in kinds):
            out[node.targets[0].id] = node.value.value
    return out


def must(rel, text, pattern):
    m = re.search(pattern, text)
    if not m:
        raise records.RecordError(f"{rel}: nothing matches {pattern!r}")
    return m


def idle_messages(rel):
    """Per facts builder: the messages of `fact(..., aside=True)`, and how many `aside=` are not a plain True."""
    said, tested = {}, {}
    for fn in ast.parse(records.read(rel)).body:
        if not (isinstance(fn, ast.FunctionDef) and fn.name in IDLE):
            continue
        texts = {}
        for node in ast.walk(fn):
            if (isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
                    and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str)):
                texts.setdefault(node.targets[0].id, []).append(node.value.value)
        found, other = [], 0
        calls = [n for n in ast.walk(fn) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
                 and n.func.id == "fact"]
        for call in sorted(calls, key=lambda n: (n.lineno, n.col_offset)):
            kw = [k for k in call.keywords if k.arg == "aside"]
            if not kw:
                continue
            if not (isinstance(kw[0].value, ast.Constant) and kw[0].value.value is True):
                other += 1
                continue
            arg = call.args[0]
            if isinstance(arg, ast.Constant):
                found.append(arg.value)
            elif isinstance(arg, ast.Name) and len(texts.get(arg.id, [])) == 1:
                found.append(texts[arg.id][0])
            else:
                raise records.RecordError(f"{rel}, {fn.name}: an idle message that is not a plain string")
        said[fn.name], tested[fn.name] = tuple(found), other
    return said, tested


def read_all():
    r = {}
    adrs = {a["n"]: a for a in records.adrs()}
    r["adrs"] = [adrs[n] for n, _ in EXPECTED_ADRS]
    records.expect("docs/adr: ADR 2, 5, 14 and 22", tuple((a["n"], a["status"]) for a in r["adrs"]), EXPECTED_ADRS)

    # ---- ADR 14, whole
    t = records.read(ADR14)
    records.expect(f"{ADR14}: its sections", [ln for ln in t.split("\n") if ln.startswith("#")][1:],
                   [h for h, _ in SHAPE])
    sec = {}
    for h, shape in SHAPE:
        sec[h] = parts(section(t, ADR14, h))
        records.expect(f"{ADR14}, {h}: its paragraphs, bullets and tables", "".join(k for k, _ in sec[h]), shape)
    r["sec"] = sec
    cards = sec["## Decision"][1][1]
    records.expect(f"{ADR14}: the cards table's columns", cards[0], CARDS_HEAD)
    records.expect(f"{ADR14}: the cards table's cards", tuple(row[0] for row in cards[1:]),
                   ("**Opening**", "**Tabiya**", "**Endgame**"))
    eg = sec["### Endgame"]
    records.expect(f"{ADR14}: the pieces table's columns", eg[0][1][0], PIECES_HEAD)
    records.expect(f"{ADR14}: the pieces table's rows", len(eg[0][1]) - 1, 2)
    records.expect(f"{ADR14}: the sources table's columns", eg[6][1][0], SOURCES_HEAD)
    records.expect(f"{ADR14}: the sources table's rows", tuple(row[0] for row in eg[6][1][1:]), SOURCES_ROWS)
    quoted = sec["### Tabiya"][2][1]
    records.expect(f"{ADR14}: the structures it lists", len(quoted.split(", ")), STRUCTURES)
    adr = {}
    for key, (pattern, expected) in ADR14_NUMBERS.items():
        m = must(ADR14, t, pattern)
        found = tuple(int(g) if g.isdigit() else g for g in m.groups())
        records.expect(f"{ADR14}: {pattern!r}", found, expected)
        adr[key] = (m.group(0).strip("| "), found)
    r["adr"] = adr

    # ---- the code
    ref = records.read(REF_PY)
    records.expect(f"{REF_PY}: its whole-number constants", constants(REF_PY, (int,)), REFERENCE_INTS)
    must(REF_PY, ref, r"\n        recent = here is not None or ago <= STILL_RECENT\n")
    must(REF_PY, ref, r"reversed\(context\.history\[-STILL_RECENT:\]\)")
    must(REF_PY, ref, r"if known is None or known\.ply < TABIYA_PLY or known\.lines < TABIYA_LINES:\n        return 0")
    must(REF_PY, ref, r"return moves if moves >= TABIYA_MOVES else 0")
    must(REF_PY, ref, r"if total > ONLINE_PIECES and not is_endgame\(board\):\n"
                      r"        return \[fact\(\"This is not an endgame yet\.\", aside=True\)\]")
    must(REF_PY, ref, r"if board\.castling_rights:\n        return \[fact\(\"The exact result is not available")
    said, tested = idle_messages(REF_PY)
    records.expect(f"{REF_PY}: what a card says when it has nothing to explain", said, IDLE)
    records.expect(f"{REF_PY}: `aside=` set by a test", tested, IDLE_BY_TEST)

    ev = records.read(EVAL_PY)
    records.expect(f"{EVAL_PY}: ENDGAME_POINTS", constants(EVAL_PY, (int,)).get("ENDGAME_POINTS"), ENDGAME_POINTS)
    must(EVAL_PY, ev, r"def is_endgame\(board: chess\.Board\) -> bool:\n"
                      r"    return _piece_points\(board\) <= ENDGAME_POINTS\n")
    must(EVAL_PY, ev, r"for kind in \(chess\.KNIGHT, chess\.BISHOP, chess\.ROOK, chess\.QUEEN\)\n"
                      r"        for color in chess\.COLORS")
    values = dict((k, int(v)) for k, v in
                  re.findall(r"^    chess\.(KNIGHT|BISHOP|ROOK|QUEEN): (\d+),$", records.read(TOOLS_PY), re.M))
    records.expect(f"{TOOLS_PY}: the piece values", values, PIECE_VALUES)

    tb = records.read(TB_PY)
    records.expect(f"{TB_PY}: its constants", constants(TB_PY, (int, str)), TABLEBASE_CONSTANTS)
    records.expect(f"{TB_PY}: the cache key", must(TB_PY, tb, r'key = "([^"]+)" \+ board\.fen\(\)').group(1),
                   CACHE_PREFIX)
    must(TB_PY, tb, r'os\.environ\.get\("ACE_SYZYGY", ""\)')
    must(TB_PY, tb, r'folder\.glob\("\*\.rtbw"\)')
    must(TB_PY, tb, r'params=\{"fen": board\.fen\(\)\}')
    must(TB_PY, tb, r"if response\.status_code == 429:\n            self\._blocked_until = time\.monotonic\(\) \+ "
                    r"COOLDOWN_SECONDS")
    records.expect(f"{LICHESS_PY}: COOLDOWN_SECONDS", constants(LICHESS_PY, (int,)).get("COOLDOWN_SECONDS"),
                   IMPORT_COOLDOWN)
    records.expect(f"{API_PY}: MAX_HISTORY", constants(API_PY, (int,)).get("MAX_HISTORY"), MAX_HISTORY)
    records.expect(f"{TREE_TS}: the page's limit", int(must(
        TREE_TS, records.read(TREE_TS),
        r"export function history\(game: Game, id: number, limit = (\d+)\): string\[\]").group(1)), MAX_HISTORY)

    raw = records.read(TSV)
    rows = [ln.split("\t") for ln in raw.split("\n")[1:] if ln]
    records.expect(f"{TSV}: its columns", raw.split("\n")[0].split("\t"), ["epd", "ply", "lines", "eco", "name"])
    if any(len(row) != 5 for row in rows):
        raise records.RecordError(f"{TSV}: a row without five columns")
    named = [row for row in rows if row[4]]
    records.expect(f"{TSV}: its positions", len(rows), TSV_ROWS)
    records.expect(f"{TSV}: its named positions", len(named), TSV_NAMED)
    records.expect(f"{TSV}: its size in bytes", len(raw.encode("utf-8")), TSV_BYTES)
    records.expect(f"{TSV}: named positions by depth",
                   {n: sum(1 for row in named if int(row[1]) <= n) for n in TSV_NAMED_UPTO}, TSV_NAMED_UPTO)
    naj = [row for row in named if row[3] == NAJDORF[0] and row[4] == NAJDORF[1]]
    records.expect(f"{TSV}: the Najdorf (B90)", tuple((int(row[1]), int(row[2])) for row in naj), (NAJDORF[2:],))

    app = records.read(APP_TSX)
    records.expect(f"{APP_TSX}: the storage key",
                   must(APP_TSX, app, r'const TABLEBASE_KEY = "([^"]+)";').group(1), TABLEBASE_KEY)
    records.expect(f"{APP_TSX}: the answers",
                   must(APP_TSX, app, r'type Lookups = "(\w+)" \| "(\w+)" \| null;').groups(), LOOKUPS)
    must(APP_TSX, app, r'online: lookups === "allow"')
    must(APP_TSX, app, r"sheet\?\.ask_tablebase &&\s+lookups === null &&")
    records.expect(f"{APP_TSX}: the pieces its question names", int(must(
        APP_TSX, app, r"Allow that for endgames with (\d+) or fewer pieces\?").group(1)), NOTICE_PIECES)

    sch = records.read(SCHEMA_PY)
    groups = re.findall(r'^    "(\w+)": \(([^)]*)\),$', must(SCHEMA_PY, sch, r"GROUPS: [^\n]*\{\n((?:    .*\n)+)\}")
                        .group(1), re.M)
    records.expect(f"{SCHEMA_PY}: the groups", tuple(g for g, _ in groups), ALL_GROUPS)
    records.expect("the groups other than the piece's", tuple(g for g in ALL_GROUPS if g != PIECE_GROUP),
                   POSITION_GROUPS)
    if "\n".join(ASKED_LINES) + "\n" not in records.read(LAYOUT_TS):
        raise records.RecordError(f"{LAYOUT_TS}: askedGroups is no longer the shown groups other than pce")
    for sentence in (ADR22_ASKED, ADR22_GROUP):
        if sentence not in records.read(ADR22):
            raise records.RecordError(f"{ADR22}: no longer says {sentence!r}")
    records.expect(f"{SCHEMA_PY}: the Reference group", tuple(re.findall(r'"(\w+)"', dict(groups)["ref"])), REF_GROUP)
    records.expect(f"{SCHEMA_PY}: CORE", tuple(re.findall(r'"(\w+)"', must(SCHEMA_PY, sch, r"\nCORE = \(([^)]*)\)\n")
                                                          .group(1))), CORE_GROUPS)
    users = tuple(sorted(p.stem for p in (records.ROOT / "policies/agents").glob("*.rego")
                         if re.search(r"^\tcommon\.openings_known$", p.read_text(encoding="utf-8"), re.M)))
    records.expect("policies/agents: the policies that use `openings_known`", users, OPENING_CHECK_AGENTS)
    must("policies/lib/common.rego", records.read("policies/lib/common.rego"), r"\nopenings_known if \{\n")
    records.expect(f"{TESTS_PY}: its tests",
                   len(re.findall(r"^(?:async )?def test_\w+\(", records.read(TESTS_PY), re.M)), REFERENCE_TESTS)

    # ---- the other records
    a2 = records.read(ADR2)
    records.expect(f"{ADR2}: the facts-builder bullet", one_line(a2, ADR2, "- Each agent has a facts builder")[2:],
                   ADR2_SENTENCE)
    records.expect(f"{ADR2}: its decision", one_line(a2, ADR2, "Code computes the facts"), ADR2_DECISION)
    a5 = records.read(ADR5)
    _, checks = records.md_table(ADR5, "### Checks")
    records.expect(f"{ADR5}: the opening-name row of its Checks table",
                   tuple(tuple(row) for row in checks if "Opening" in row[0]), (ADR5_ROW,))
    records.expect(f"{ADR5}: a denied panel", one_line(a5, ADR5, "- A panel denied after the call")[2:], ADR5_DENIED)
    ps = records.read(STRUCTS)
    records.expect(f"{STRUCTS}: its status line", one_line(ps, STRUCTS, "**Status:**"), STRUCTS_STATUS)
    records.expect(f"{STRUCTS}: its warning", one_line(ps, STRUCTS, "The Tabiya card"), STRUCTS_WARNING)
    records.expect(f"{STRUCTS}: its structures",
                   [int(n) for n in re.findall(r"^### (\d+)\. ", ps, re.M)], list(range(1, STRUCTURES + 1)))
    plan = records.read("PLAN.md")
    p10 = section(plan, "PLAN.md", "### 10. Reference cards")
    records.expect("PLAN.md, phase 10: its items",
                   tuple((ln[3] == "x", records.plain(ln[6:])) for ln in p10 if ln.startswith("- [")), PHASE10)
    records.expect("PLAN.md, phase 10: done when", [ln for ln in p10 if ln.startswith("**Done when**")],
                   [PHASE10_DONE])
    testing = [ln[2:] for ln in section(plan, "PLAN.md", "## Testing") if ln.startswith("- ")]
    records.expect("PLAN.md, Testing: the backend and policies lines", tuple(testing[:2]), PLAN_TESTING)
    readme = records.read("README.md")
    records.expect("README.md: the Reference panels paragraph",
                   one_line(readme, "README.md", "- **Reference** panels are optional")[2:], README_PANELS)
    records.expect("README.md: the `ACE_SYZYGY` setting",
                   tuple(x.strip() for x in one_line(readme, "README.md", "| `ACE_SYZYGY`").strip("|").split("|")),
                   README_SYZYGY)
    for sentence in (README_REAL, README_FOURTH):
        if sentence not in readme:
            raise records.RecordError(f"README.md: no longer says {sentence!r}")
    return r


# ---------------------------------------------------------------------------------------------- the diagram
def agree(a, b):
    return "[[blue|agree]]" if a == b else "[[red|differ]]"


def build():
    r = read_all()
    sec, adr = r["sec"], r["adr"]
    c = Canvas(ID, "The Reference cards: Opening, Tabiya, Endgame",
               "Three optional cards say what is already known about a position: the opening's name, a well-known "
               "position or pawn structure, the exact result of an endgame (ADR 14). **The knowledge comes from "
               "data, and the model only explains it** (ADR 2): Lichess's openings list, a reviewed set of twelve "
               "pawn structures, and an endgame tablebase. The picture shows each card's source, the test the code "
               "applies with its threshold, what the card shows, and when the model is asked. **All three are off "
               "until chosen under Panels, and the first lookup on Lichess asks for permission.** Every threshold "
               "is read from the code when the diagram is built and set beside the number ADR 14 states.",
               W, f"{ADR14}, every section, table and bullet; {ADR2} (its decision and the facts-builder bullet); "
               f"{ADR5} (the opening-name row of its Checks table; a denied panel); {STRUCTS} (its status line and "
               "second paragraph; D1 draws the rest); PLAN.md, phase 10 and Testing; README.md, the Reference "
               f"panels paragraph, the cost paragraph and the `ACE_SYZYGY` setting. Checked against {REF_PY}, "
               f"{EVAL_PY}, {TOOLS_PY}, {TB_PY}, {TSV}, {LICHESS_PY}, {API_PY}, {SCHEMA_PY}, {APP_TSX}, {TREE_TS}, "
               f"policies/agents/*.rego, policies/lib/common.rego and {TESTS_PY}. ADR 22 (AI analysis, policy and chat: "
               f"two sentences on the selected piece's own request), checked against {LAYOUT_TS}")
    X0, X1 = c.x0, c.x1
    WW = X1 - X0
    y = c.y

    # ---- status strip
    items = [(f"ADR {a['n']}", a["status"].lower(), a["date"].replace("-", ".")) for a in r["adrs"]]
    items += [
        ("The three cards (PLAN.md, phase 10)", "built", ""),
        ("With a fake model (PLAN.md, Testing)", "tested", ""),
        ("All three cards, four analyses through Mammouth (PLAN.md, phase 10)", "tried", ""),
        ("A lookup on Lichess from the app", ("No record says it was run", "grey", "4 3"), ""),
        ("The pawn structures (docs/pawn-structures.md)", ("Reviewed on 2026-12-17", "blue", None), ""),
        ("Each card", "optional", "off until chosen"),
    ]
    y = status_strip(c, X0, X1, y, items)
    y += c.para(X0, y, WW,
                "**Built** and **tried** are the plan's words: every item of phase 10 is ticked, the last of them "
                f"\"{PHASE10[5][1]}\". **Tested** means the automated tests, which use a fake model; "
                f"`{TESTS_PY}` holds {REFERENCE_TESTS} of them (counted when this diagram is built). ADR 14's "
                "Sources say the tablebase's reply format was checked with four textbook positions; no record says "
                "whether the app itself has looked a position up on Lichess.", 14.5, "muted") + 30

    # =================================================================================== the picture
    y = band(c, X0, y, "From a source to a card: three small pipelines (ADR 14, Decision)")
    GAP = 48
    OPW, TBW, EGW = 640, 640, 1040
    OPX = X0
    TBX = OPX + OPW + GAP
    EGX = TBX + TBW + GAP
    KX = EGX + EGW + GAP
    KW = X1 - KX
    PADX = 20
    HG = 24                                                     # between the two cards of a split row
    RG = 66                                                     # between rows: room for a numbered arrow
    ytop = y + 10
    n = adr                                                     # the record's numbers, as found

    def inner(x, w):
        return x + PADX, w - 2 * PADX

    opx, opw = inner(OPX, OPW)
    tbx, tbw = inner(TBX, TBW)
    egx, egw = inner(EGX, EGW)
    EHG = 46                                                    # the Endgame column's two halves: room for ⑥
    half = (egw - EHG) / 2
    dw_op = (opw - HG) / 2
    dw_tb = (tbw - HG) / 2

    A = {  # row A: the sources
        "op": ("Source: Lichess's openings list",
               [f"Included with the app, so it works offline; public domain; 3,865 named lines (ADR 14, Opening).",
                "Matched **by position, not move order**, so transpositions are recognised.",
                f"The copy in the app: `openings.tsv`, {TSV_ROWS:,} positions, {TSV_NAMED:,} of them named (counted "
                "at build time)."], "blue"),
        "tb": ("Source: the same list, and twelve pawn structures",
               ["**Known positions** come from the openings list (ADR 14, Tabiya).",
                "**Pawn structures** cover the middlegame, where the list has little: twelve, each with a short "
                "entry in `docs/pawn-structures.md`, reviewed by the user. D1 draws all twelve.",
                "The one source here that isn't checked by data or an engine."], "blue"),
        "files": ("Source: files on this computer",
                  ["Syzygy result files (`.rtbw`) in the folder `ACE_SYZYGY` names (ADR 14, Two sources; README.md, "
                   "Settings).",
                   "Covers up to 5 pieces; a 378 MB download.",
                   "[[blue|Sends nothing.]]"], "blue"),
        "lichess": ("Source: the Lichess tablebase (suggested)",
                    ["Covers up to 7 pieces. Needs internet access, but no key (ADR 14, Two sources).",
                     "[[pink|Sends the position to Lichess.]]",
                     "With files present, Lichess covers only what they don't."], "pink"),
    }
    B = {  # row B: the code's test
        "op": ("Test: where is the last named position?",
               ["The whole game is needed to find it: the page sends up to 400 earlier positions (ADR 14, Opening).",
                "**Up to 20 half-moves back:** shown, and the model is asked about it.",
                "**More than 20 half-moves back:** still shown, no longer explained.",
                "In the code: `STILL_RECENT = 20`, `MAX_HISTORY = 400`."], "teal"),
        "tb": ("Test: is this a tabiya? Which structure is this?",
               ["**A tabiya** if at least 10 named lines continue from the position, by at least 3 different moves, "
                "and it is at least 6 half-moves into the game (ADR 14, Tabiya).",
                "**A structure** is recognised by where the pawns stand, for either colour.",
                "In the code: `TABIYA_LINES = 10`, `TABIYA_MOVES = 3`, `TABIYA_PLY = 6`."], "teal"),
        "eg": ("Test: how many pieces, kings included?",
               ["**8 or more:** no exact result. Before the endgame, only that it isn't one yet (ADR 14, Endgame).",
                "**7 or fewer:** the exact result is looked up.",
                "Positions where castling is still possible aren't in the tablebase.",
                "In the code: `ONLINE_PIECES = 7`, `ENDGAME_POINTS = 26`."], "teal"),
        "ask": ("The permission question",
                ["Turning the card on doesn't contact Lichess by itself. **The first lookup asks for permission, "
                 "and the answer is remembered** (ADR 14, Two sources).",
                 "[[green|Allow]]: lookups go to Lichess. [[red|Refuse]]: nothing is sent. Either can be changed "
                 "in Settings.",
                 "In the page: `ace.tablebase` holds `allow` or `refuse`, and nothing until the player has "
                 "answered."], "brown"),
    }
    C = {  # row C: the facts
        "op": ("Facts the Opening card shows",
               ["The name and ECO code.",
                "The last named position in the game and how many moves ago it was.",
                "Which legal moves lead to another named line.",
                "It says \"past the named lines\", never \"out of theory\" (ADR 14, Opening)."], "blue"),
        "tb": ("Facts the Tabiya card shows",
               ["The tabiya, such as the Najdorf, with 31 lines and 10 moves.",
                "The structure, with typical plans for both sides.",
                "**Transformations:** legal pawn moves and captures that change the structure, such as \"d4–d5 "
                "gives up the isolated pawn\" (ADR 14, Tabiya)."], "blue"),
        "eg": ("Facts the Endgame card shows",
               ["**8 or more pieces:** the type of endgame, such as \"rook and 4 pawns against rook and 3\", plus "
                "passed pawns and king activity.",
                "**7 or fewer:** the exact result, and which moves keep it and which throw it away: \"Only Kd6 "
                "wins; every other move draws\".",
                "When a win takes too long to beat the 50-move rule; that castling rules the tablebase out; and, "
                "if the lookup fails, that it failed, keeping its other facts (ADR 14, Endgame)."], "blue"),
    }
    ASKED = ("The model is asked", ["The card has something to explain: it joins the request of ⑨ "
                                    "(ADR 14, AI analysis)."], "green")
    D = {  # row D: asked or idle; the idle card says when
        "op": ("Idle: left out of the request",
               ["The last named position is more than 20 half-moves back, or no named opening was found."], "grey"),
        "tb": ("Idle: left out of the request",
               ["No tabiya and no structure was recognised."], "grey"),
        "eg": ("Idle: left out of the request",
               ["Before the endgame: the card says only that it isn't one yet."], "grey"),
    }

    def measure(spec, w):
        return c.card(0, 0, w, spec[0], spec[1], draw=False, size=S)

    hA = max(measure(A["op"], opw), measure(A["tb"], tbw), measure(A["files"], half), measure(A["lichess"], half))
    hB = max(measure(B["op"], opw), measure(B["tb"], tbw), measure(B["eg"], half), measure(B["ask"], half))
    hC = max(measure(C["op"], opw), measure(C["tb"], tbw), measure(C["eg"], egw))
    hD = max(measure(ASKED, dw_op), measure(ASKED, half), *(measure(D[k], dw_op) for k in ("op", "tb")),
             measure(D["eg"], half))
    yA = ytop + 34
    yB = yA + hA + RG
    yC = yB + hB + RG
    yD = yC + hC + RG
    ybot = yD + hD + 22

    c.region(OPX, ytop, OPW, ybot - ytop, "The Opening card · optional", "amber")
    c.region(TBX, ytop, TBW, ybot - ytop, "The Tabiya card · optional", "amber")
    c.region(EGX, ytop, EGW, ybot - ytop, "The Endgame card · optional", "amber")

    def draw(spec, x, yy, w, h, **k):
        c.card(x, yy, w, spec[0], spec[1], accent=spec[2], h=h, size=S, **k)

    for key, x, w, dw in (("op", opx, opw, dw_op), ("tb", tbx, tbw, dw_tb)):
        draw(A[key], x, yA, w, hA)
        draw(B[key], x, yB, w, hB)
        draw(C[key], x, yC, w, hC)
        draw(ASKED, x, yD, dw, hD)
        draw(D[key], x + dw + HG, yD, dw, hD, dash="6 4")
        mx = x + w / 2
        c.arrow([(mx, yA + hA), (mx, yB)], "blue", label="①")
        c.arrow([(mx, yB + hB), (mx, yC)], "blue", label="②")
        c.arrow([(x + dw / 2, yC + hC), (x + dw / 2, yD)], "green", label="③")
        c.arrow([(x + dw + HG + dw / 2, yC + hC), (x + dw + HG + dw / 2, yD)], "grey", dash="7 5", label="④")
    # the Endgame column: two sources, a test and the question
    fx, lx = egx, egx + half + EHG
    draw(A["files"], fx, yA, half, hA)
    draw(A["lichess"], lx, yA, half, hA)
    draw(B["eg"], fx, yB, half, hB)
    draw(B["ask"], lx, yB, half, hB)
    draw(C["eg"], egx, yC, egw, hC)
    draw(ASKED, fx, yD, half, hD)
    draw(D["eg"], lx, yD, half, hD, dash="6 4")
    c.arrow([(fx + half / 2, yB), (fx + half / 2, yA + hA)], "blue", dash="7 5", both=True, label="⑤")
    c.arrow([(fx + half, yB + hB / 2), (lx, yB + hB / 2)], "brown", label="⑥", lpos=0.5)
    c.arrow([(lx + half / 2 - 90, yB), (lx + half / 2 - 90, yA + hA)], "pink", both=True, label="⑦")
    c.arrow([(lx + half / 2, yB + hB), (lx + half / 2, yC)], "red", dash="7 5", label="⑧")
    c.arrow([(fx + half / 2, yB + hB), (fx + half / 2, yC)], "blue", label="②")
    c.arrow([(fx + half / 2, yC + hC), (fx + half / 2, yD)], "green", label="③")
    c.arrow([(lx + half / 2, yC + hC), (lx + half / 2, yD)], "grey", dash="7 5", label="④")

    # ---- row E: one request, the policy, what the card then shows
    REQ = ("One model request for the Reference cards on show",
           ["Three new agents, each with a facts builder, prompt and policy, share one model request. That makes "
            "**4 requests per position instead of 3**, and only while a Reference card is shown (ADR 14, AI "
            "analysis).",
            "A card with nothing to say is left out of the request. **If none of the three applies, no request is "
            "made.**",
            f"In the code: the group `ref` holds {', '.join(f'`{a}`' for a in REF_GROUP)}; the checklist's groups "
            f"are {', '.join(f'`{g}`' for g in CORE_GROUPS)}.",
            f"A fifth group, `{PIECE_GROUP}`, holds the selected piece's agent. It is asked only by its card's own "
            "button, and **Analyze position** leaves it out (ADR 22), so a position still takes 3 requests, or 4 "
            "with a Reference card."], "green")
    POL = ("The policy of each new agent",
           ["Blocks a reply that names an opening missing from the facts. **Code finds the names and the policy "
            "decides**, as with illegal moves (ADR 14, AI analysis).",
            f"ADR 5's Checks table: \"{ADR5_ROW[1]}\"",
            "In the policies: `openings_known`, used by "
            f"{', '.join(f'`{a}.rego`' for a in OPENING_CHECK_AGENTS)} and no other."], "violet")
    OK = ("Allowed: the card shows the commentary", ["Beside its facts, which never waited for the model (ADR 2)."],
          "green")
    NO = ("Blocked: the card shows its facts and the reason",
          [f"\"{ADR5_DENIED}\" (ADR 5, Consequences)"], "red")
    reqx, reqw = OPX, OPW + GAP + TBW
    polx, polw = EGX, 500
    outx = polx + polw + 74
    outw = EGX + EGW - outx
    hout = max(measure(OK, outw), measure(NO, outw))
    hE = max(measure(REQ, reqw), measure(POL, polw), 2 * hout + 18)
    hout = (hE - 18) / 2
    yE = ybot + 86
    bus = ybot + 40
    draw(REQ, reqx, yE, reqw, hE)
    draw(POL, polx, yE, polw, hE)
    draw(OK, outx, yE, outw, hout)
    draw(NO, outx, yE + hout + 18, outw, hout, dash="6 4")
    c.arrow([(opx + dw_op / 2, yD + hD), (opx + dw_op / 2, yE)], "green", label="⑨", lpos=0.62)
    c.arrow([(tbx + dw_tb / 2, yD + hD), (tbx + dw_tb / 2, yE)], "green", label="⑨", lpos=0.62)
    ex = reqx + reqw - 70
    c.arrow([(fx + half / 2, yD + hD), (fx + half / 2, bus), (ex, bus), (ex, yE)], "green", label="⑨", lpos=0.5)
    c.arrow([(reqx + reqw, yE + hE / 2), (polx, yE + hE / 2)], "violet", label="⑩")
    c.arrow([(polx + polw, yE + hout / 2), (outx, yE + hout / 2)], "green", label="⑪")
    c.arrow([(polx + polw, yE + hout + 18 + hout / 2), (outx, yE + hout + 18 + hout / 2)], "red", dash="7 5",
            label="⑫")
    pic_bottom = yE + hE

    # ---- the key, beside the picture
    key = [
        "**①** The position is looked up in the source: by position in the openings list; by where the pawns stand "
        "in the structures (ADR 14, Opening and Tabiya).",
        "**②** What passes the test becomes the card's facts. They come from data, not from the model (ADR 2).",
        "**③** Facts with something to explain go to the model.",
        "**④** Nothing to explain: the card is idle and is left out of the request (ADR 14, AI analysis).",
        "**⑤** Files are used when `ACE_SYZYGY` names their folder. Nothing is sent (ADR 14, Two sources).",
        "**⑥** What the files don't cover needs Lichess, and the first lookup asks for permission.",
        "**⑦** Allowed: the position is sent to Lichess, one request at a time, with a minute's pause if Lichess "
        "asks for one. Results are saved, so a position is looked up once.",
        "**⑧** Refused: nothing is sent, and the card has no exact result to show.",
        "**⑨** The cards on show with something to explain share one model request, the fourth.",
        "**⑩** After the call, each agent's policy checks its part of the reply (ADR 5).",
        "**⑪** Allowed: the commentary is shown.",
        "**⑫** A reply that names an opening the facts do not is blocked.",
    ]
    kh = c.card(KX, ytop, KW, "Key to the arrows", key, "grey", size=13.5, bullets=False, tint=False)
    y = max(pic_bottom, ytop + kh) + 30
    y += c.legend(X0, y, [
        ("box", "blue", "data and computed facts"),
        ("box", "pink", "Lichess, an outside service"),
        ("box", "teal", "the code's test"),
        ("box", "brown", "the player and the page"),
        ("box", "green", "the model is asked; AI commentary"),
        ("box", "violet", "policy"),
        ("box", "grey", "idle: nothing to explain", "6 4"),
        ("box", "red", "refused or blocked", "6 4"),
        ("box", "amber", "optional: off until chosen", "10 6"),
        ("arrow", "grey", "dashed: sends nothing, left out, refused or blocked", "7 5"),
    ]) + 44

    # =================================================================================== ADR 14, section by section
    y = band(c, X0, y, "Why: the nine cards don't know what is already known (ADR 14, Context)", status="accepted")
    ctx = [text for _, text in sec["## Context"]]
    y += row_cards(c, X0, y, WW, 32, [
        ("What the nine cards lack", [ctx[0]], "grey", {"bullets": False}),
        ("The ACE notes mention all three", [ctx[1]], "grey", {"bullets": False}),
        ("Knowledge from data (ADR 2)", [ctx[2], f"ADR 2, Decision: \"{ADR2_DECISION}\"", f"ADR 2: \"{ADR2_SENTENCE}\""],
         "blue", {"bullets": False}),
    ]) + 44

    y = band(c, X0, y, "The decision: a fourth category, Reference, with three cards (ADR 14, Decision)",
             status="optional", extra="off until chosen under Panels")
    y += c.para(X0, y, WW, sec["## Decision"][0][1], 15) + 14
    cards = sec["## Decision"][1][1]
    y += c.table(X0, y, [(cards[0][0], 300, {"bold": True}), (cards[0][1], 1300), (cards[0][2], WW - 1600)],
                 [[records.plain(x) for x in row] for row in cards[1:]], size=14.5, anchor="cards") + 44

    # ---- the three cards, each section whole
    y = band(c, X0, y, "Each card, as ADR 14 states it (Opening, Tabiya, Endgame)")
    CG = 36
    c1w, c2w = 860, 960
    c3w = WW - c1w - c2w - 2 * CG
    c2x, c3x = X0 + c1w + CG, X0 + c1w + c2w + 2 * CG
    h1 = c.card(X0, y, c1w, "Opening (ADR 14, Opening)", [t for _, t in sec["### Opening"]], "blue", size=S)
    tab = sec["### Tabiya"]
    h2 = c.card(c2x, y, c2w, "Tabiya (ADR 14, Tabiya)",
                [tab[0][1], tab[1][1], f"[[blue|{tab[2][1]}]]", tab[3][1], tab[4][1]], "blue", size=S, bullets=False)
    h2 += 16
    h2 += c.card(c2x, y + h2, c2w, "The structures' own document (docs/pawn-structures.md)",
                 [STRUCTS_STATUS, STRUCTS_WARNING,
                  "The Tabiya card takes from it, for each of the twelve: how the structure is recognised, each "
                  "side's usual plans, and the pawn moves and captures it can turn into. **D1 draws that document "
                  "in full**; it is not redrawn here."], "blue", size=S)
    eg = sec["### Endgame"]
    yy = y
    c.text(c3x, yy + 16, "Endgame (ADR 14, Endgame)", 16, "blue", bold=True)
    yy += 30
    t1 = eg[0][1]
    yy += c.table(c3x, yy, [(t1[0][0], 300, {"bold": True}), (t1[0][1], c3w - 300)], t1[1:], size=S,
                  anchor="pieces") + 14
    yy += c.card(c3x, yy, c3w, "", [t for _, t in eg[1:5]], "blue", size=S) + 14
    yy += c.para(c3x, yy, c3w, eg[5][1], 14.5) + 10
    t2 = eg[6][1]
    yy += c.table(c3x, yy, [("", 110, {"bold": True}), (t2[0][1], (c3w - 110) / 2), (t2[0][2], (c3w - 110) / 2)],
                  t2[1:], size=S,
                  anchor="sources") + 14
    yy += c.card(c3x, yy, c3w, "", [t for _, t in eg[7:10]], "pink", size=S)
    y = max(y + h1, y + h2, yy) + 44

    # ---- the thresholds
    y = band(c, X0, y, "The thresholds: what ADR 14 states, and what the code says (read when this diagram is built)")
    y += c.para(X0, y, WW,
                "Each number in the second column is found in ADR 14's text by a pattern; each in the third is read "
                "from the file named in the fourth. **The comparison is the diagram's own.** A row marked **record "
                "only** or **code only** is a number one side states and the other does not.", 14.5, "muted") + 12
    tc = TABLEBASE_CONSTANTS
    ri = REFERENCE_INTS
    upto = TSV_NAMED_UPTO
    only_r, only_c = "[[amber|record only]]", "[[amber|code only]]"
    rows = [
        ["The opening is no longer explained", f"\"{n['still_recent'][0]}\"",
         f"`STILL_RECENT = {ri['STILL_RECENT']}`: recent while `ago <= STILL_RECENT`",
         f"`{REF_PY}`, `opening`", agree(n["still_recent"][1][0], ri["STILL_RECENT"])],
        ["A tabiya the game has passed is still named", "—",
         f"The last {ri['STILL_RECENT']} earlier positions are searched: `context.history[-STILL_RECENT:]`",
         f"`{REF_PY}`, `tabiya`", only_c],
        ["A tabiya: named lines that continue from it", f"\"{n['tabiya_lines'][0]}\"",
         f"`TABIYA_LINES = {ri['TABIYA_LINES']}`", f"`{REF_PY}`, `_branches`",
         agree(n["tabiya_lines"][1][0], ri["TABIYA_LINES"])],
        ["A tabiya: different moves that stay in the named lines", f"\"{n['tabiya_moves'][0]}\"",
         f"`TABIYA_MOVES = {ri['TABIYA_MOVES']}`", f"`{REF_PY}`, `_branches`",
         agree(n["tabiya_moves"][1][0], ri["TABIYA_MOVES"])],
        ["A tabiya: how far into the game", f"\"{n['tabiya_ply'][0]}\"", f"`TABIYA_PLY = {ri['TABIYA_PLY']}`",
         f"`{REF_PY}`, `_branches`", agree(n["tabiya_ply"][1][0], ri["TABIYA_PLY"])],
        ["The tablebase gives an exact result",
         f"\"{n['exact'][0]}\" pieces, kings included; \"{n['inexact'][0]}\" shows the type of endgame; Lichess "
         f"covers \"Up to {n['covers'][1][0]} pieces\"",
         f"`ONLINE_PIECES = {tc['ONLINE_PIECES']}`; the page's question says \"{NOTICE_PIECES} or fewer pieces\"",
         f"`{TB_PY}`; `{APP_TSX}`",
         agree((n["exact"][1][0], n["inexact"][1][0], n["covers"][1][0]),
               (tc["ONLINE_PIECES"], tc["ONLINE_PIECES"] + 1, NOTICE_PIECES))],
        ["Files on this computer cover", f"\"Up to {n['covers'][1][1]} pieces\"; \"{n['download'][0]}\"",
         "No constant: the largest table among the folder's `.rtbw` file names (`local_pieces`)",
         f"`{TB_PY}`, `_open`", only_r],
        ["A position counts as an endgame",
         "\"Before the endgame, only that it isn't one yet\": no number",
         f"`ENDGAME_POINTS = {ENDGAME_POINTS}`: the knights and bishops ({PIECE_VALUES['KNIGHT']} each), rooks "
         f"({PIECE_VALUES['ROOK']}) and queens ({PIECE_VALUES['QUEEN']}) of both sides add up to "
         f"{ENDGAME_POINTS} or less. With {tc['ONLINE_PIECES']} or fewer pieces the card never says \"not an "
         "endgame yet\"",
         f"`{EVAL_PY}`, `is_endgame`; `{TOOLS_PY}`; `{REF_PY}`, `endgame`", only_c],
        ["The pause when Lichess asks for one", f"\"{n['pause'][0]}\"",
         f"`COOLDOWN_SECONDS = {tc['COOLDOWN_SECONDS']}`, after a reply with status 429; game imports: "
         f"`COOLDOWN_SECONDS = {IMPORT_COOLDOWN}`",
         f"`{TB_PY}`; `{LICHESS_PY}`", agree((60, 60), (tc["COOLDOWN_SECONDS"], IMPORT_COOLDOWN))],
        ["Where a lookup goes, and what it sends", "\"Sends the position to Lichess\"",
         f"`URL = \"{tc['URL']}\"`, with the position as `fen`",
         f"`{TB_PY}`, `_fetch`", "[[blue|agree]]"],
        ["A position is looked up once", "\"Results are saved, so a position is looked up once\"",
         f"The cache key is `\"{CACHE_PREFIX}\"` and the position's FEN", f"`{TB_PY}`, `look_up`", "[[blue|agree]]"],
        ["The permission, as remembered", "\"The first lookup asks for permission, and the answer is remembered\"",
         f"`{TABLEBASE_KEY}` holds `\"{LOOKUPS[0]}\"` or `\"{LOOKUPS[1]}\"`; the question is shown while it holds "
         "neither", f"`{APP_TSX}`", "[[blue|agree]]"],
        ["Named lines in the openings list", f"\"{n['named'][0]}\"",
         f"{TSV_NAMED:,} of the {TSV_ROWS:,} positions in the app's copy have a name",
         f"`{TSV}`", agree(n["named"][1][0] * 1000 + n["named"][1][1], TSV_NAMED)],
        ["The size of the list", f"\"{n['size'][0]}\"",
         f"The app's copy is {TSV_BYTES:,} bytes: it holds every position on every named line, not the list as "
         "published", f"`{TSV}`", "[[amber|differ: two files]]"],
        ["How deep the named lines go", f"\"{n['half'][0]}\"",
         f"{upto[9]:,} of the {TSV_NAMED:,} named positions are at most 9 half-moves in, and {upto[8]:,} at most "
         "8: the middle one is at 9", f"`{TSV}`",
         agree(True, upto[8] * 2 < TSV_NAMED <= upto[9] * 2 and n["half"][1][0] == 9)],
        ["The example tabiya", f"\"{n['najdorf'][0]}\"",
         f"{NAJDORF[1]} ({NAJDORF[0]}): {NAJDORF[3]} named lines continue from it, {NAJDORF[2]} half-moves in. "
         "The 10 moves are not counted here: that needs the chess library",
         f"`{TSV}`", agree(n["najdorf"][1][0], NAJDORF[3])],
        ["Earlier positions the page sends", f"\"{n['history'][0]}\"",
         f"`MAX_HISTORY = {MAX_HISTORY}`; the page's `history(…, limit = {MAX_HISTORY})`",
         f"`{API_PY}`; `{TREE_TS}`", agree(n["history"][1][0], MAX_HISTORY)],
        ["Model requests per position", f"\"{n['requests'][0]}\"",
         f"{len(ALL_GROUPS)} groups in `GROUPS`, {len(CORE_GROUPS)} of them in `CORE`. One, `{PIECE_GROUP}`, is "
         f"the selected piece's, which **Analyze position** leaves out (ADR 22; `askedGroups`): "
         f"{len(POSITION_GROUPS)} are left for a position",
         f"`{SCHEMA_PY}`; `{LAYOUT_TS}`", agree(n["requests"][1], (len(POSITION_GROUPS), len(CORE_GROUPS)))],
        ["Pawn structures", f"\"{n['structures'][0]}\", and {STRUCTURES} names in the list it quotes",
         f"{STRUCTURES} entries in `docs/pawn-structures.md`; D1 checks them against `structures.py`",
         f"`{STRUCTS}`", "[[blue|agree]]"],
        ["Moves a card lists before \"and more\"", "—", f"`SHOWN_MOVES = {ri['SHOWN_MOVES']}`", f"`{REF_PY}`", only_c],
        ["Named lines beyond the Carlsbad structure", f"\"{n['carlsbad'][0]}\"", "—", "—", only_r],
        ["Larger tablebase files", f"\"{n['six_pieces'][0]}\"", "—", "—", only_r],
        ["The cost of an analysis with the cards on", f"\"{n['cost'][0]}\"", "—", "—", only_r],
    ]
    y += c.table(X0, y, [("Threshold or number", 470, {"bold": True}), ("ADR 14 says", 760),
                         ("The code says", 900), ("Where", WW - 470 - 760 - 900 - 200), ("The diagram's reading", 200)],
                 rows, size=S, anchor="thresholds") + 44

    # ---- when a card is idle
    y = band(c, X0, y, "When a card has nothing to explain: what it says (the code's words; the pairing is the "
                       "diagram's own)")
    said_by = {
        "opening": ["ADR 14, AI analysis: \"A card with nothing to say is left out of the request.\" ADR 14 does "
                    "not give these words.", "The same."],
        "tabiya": ["The same."],
        "endgame": ["No record states this case.",
                    "ADR 14, Endgame: \"Before the endgame, only that it isn't one yet\""],
    }
    irows = []
    for name in REF_GROUP:
        for msg, where in zip(IDLE[name], said_by[name]):
            irows.append([name.capitalize(), f"\"{msg}\"", "always idle", where])
        if IDLE_BY_TEST[name]:
            irows.append([name.capitalize(), "\"The last named position was the …\"",
                          f"idle once it is more than {ri['STILL_RECENT']} half-moves back and the position is "
                          "past the named lines",
                          f"ADR 14, Opening: \"{sec['### Opening'][3][1]}\""])
    y += c.table(X0, y, [("Card", 150, {"bold": True}), ("What the card says (`fact(…, aside=True)`)", 1050),
                         ("When", 600), ("The record", WW - 1800)], irows, size=S, anchor="idle") + 12
    y += c.para(X0, y, WW, f"Read from `{REF_PY}`. A card is idle when every one of its facts is marked so; an idle "
                "card is shown with its facts and no commentary.", 14, "muted") + 40

    # ---- AI analysis, policies and chat; checklist
    y = band(c, X0, y, "How the cards join the analysis (ADR 14, AI analysis, policies and chat; Checklist)")
    ai = [t for _, t in sec["### AI analysis, policies and chat"]]
    y += row_cards(c, X0, y, WW, 32, [
        ("A fourth request", ai[0:2], "green", {}),
        ("The opening-name policy", ai[2:4] + [f"ADR 5, Checks: \"{ADR5_ROW[0]}\": \"{ADR5_ROW[1]}\""], "violet", {}),
        ("Chat", [ai[4]], "green", {}),
        ("Checklist: not required, and it stays at nine", [sec["### Checklist"][0][1]], "grey", {"bullets": False}),
    ]) + 44

    # ---- consequences, alternatives
    y = band(c, X0, y, "Consequences and alternatives (ADR 14)")
    cw = (WW - 32) / 2
    hc = c.card(0, 0, cw, "Consequences", [t for _, t in sec["## Consequences"]], draw=False, size=S)
    ha = c.card(0, 0, cw, "Alternatives: not chosen", [t for _, t in sec["## Alternatives"]], draw=False, size=S)
    hh = max(hc, ha)
    c.card(X0, y, cw, "Consequences (ADR 14, Consequences)", [t for _, t in sec["## Consequences"]], "blue", h=hh,
           size=S)
    c.card(X0 + cw + 32, y, cw, "Alternatives: not chosen (ADR 14, Alternatives)",
           [t for _, t in sec["## Alternatives"]], "grey", h=hh, size=S, dash="6 4")
    y += hh + 44

    # ---- build order, the plan, the README, sources
    y = band(c, X0, y, "Build order, and what the plan and the README say of it", status="built",
             extra="PLAN.md, phase 10")
    bo = sec["## Build order"]
    tick = lambda done: "[[teal|done]]" if done else "[[red|open]]"
    y += row_cards(c, X0, y, WW, 32, [
        ("Build order (ADR 14, Build order)", [bo[0][1]] + [t for _, t in bo[1:]], "blue", {"bullets": False}),
        ("PLAN.md, phase 10: Reference cards", [f"{tick(d)}  {t}" for d, t in PHASE10] + [PHASE10_DONE], "teal",
         {"bullets": False}),
        ("PLAN.md, Testing", list(PLAN_TESTING) + [
            f"`{TESTS_PY}`: {REFERENCE_TESTS} tests (counted at build time; the plan does not name the file)."],
         "teal", {}),
        ("README.md", [README_PANELS, f"Settings: {README_SYZYGY[0]}: {README_SYZYGY[1]}",
                       f"\"{README_FOURTH}\"", f"\"{README_REAL}\""], "grey", {}),
    ]) + 44

    y = band(c, X0, y, "Sources (ADR 14, Sources)")
    y += c.card(X0, y, WW, "", [t for _, t in sec["## Sources"]], "grey", size=S) + 30
    return c

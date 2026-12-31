"""C2 — Marks on the board: what the player draws, what the tutor sees and draws.

Draws ADR 10 in full. Its sections, bullets and table are read from the file at build time and drawn in its own
words; SHAPE holds how many paragraphs, bullets and tables each section has, so a section that gains or loses one
fails the build until this diagram is amended. Every sentence quoted from another record is looked up in its file.

The code is a check: the chat policy's `marks` decision (`policies/agents/chat.rego`, strict regex), the limit
(`policies/config/data.json`), the backend's marks (`backend/ace/facts/marks.py` and others, with `ast`) and the
page's (`frontend/src/ace-panels/marks.ts`, `frontend/src/board/Board.tsx`, strict regex) are read and compared with
the literals below and with ADR 10's own table.

Amended 2026.12.21 for phase 18's two tries: PLAN.md's Status says the Piece card was tried in a browser and with a
real model on the hosted copy, so the closing note says tried, with phase 18's two boxes.

Amended 2026.12.23 for the board colours (ADR 11): the brushes' colours are read from MARK_COLOURS in `themes.ts`,
which `Board.tsx`'s brushes name. The marks' colours are unchanged; no record says they were looked at on the new
boards.

Amended 2026.12.23 for ADR 24, built: ADR 10's Decision ends with a paragraph on the model's hidden working, a second
line of notation that is checked and never drawn. C2 draws the paragraph in the Policy card, where the record has
it, in the record's words. C2 does not read the working's own code or cases; B4 holds the policy's rules for it.

Amended 2026.12.30 for marks coloured by side, which the operator asked for. ADR 10's table says "By side" for the
facts and the tutor, and its first bullet says how: blue on White's piece, red on Black's, grey on an empty square,
the visual aids' colours. `Board.tsx` has four brushes for marks (the player's and three by side) and picks one by
`sideAt`; `themes.ts`'s MARK_COLOURS names two of AID_COLOURS. C2 checks each of these, and that the brushes' hues
are orange, blue, red and grey. The sentences quoted from ADR 25 and README.md are the reworded ones, and
`read_drawing`'s docstring is reworded with them. The table "ADR 10 against the code" and the aids' band were looked
at in the light theme. The blue and red marks were seen in a headless browser on three boards; a grey mark and a
tutor's mark were not seen.

Amended 2026.12.24 for the visual aids (ADR 25, phase 21), built. The aids are on the board and are not marks, so C2
gains a band that says so in ADR 25's words, each sentence looked up in the record, beside what the code gives them:
the four aid colours (`aids.ts`), the rule that dashes a line by its colour (`styles.css`), the two switches' words
(`App.tsx`) and the request (`app.py`). C2 does not draw ADR 25 in full, and no diagram does yet. The phase's try was
in a headless browser only, which the band says in the plan's words.

Amended 2026.12.24 again: the operator asked for arrows to enemy pieces only and rings for the clicked piece or
square, and ADR 25 and the plan say so. The sentences C2 quotes from ADR 25 are unchanged; the plan's sentence on the
try is longer, and the band's own line now says a switch that is on asks for the position's data and **Control**
rings what the clicked piece or square controls."""
import ast
import json
import re

import records
from lib import Canvas, STATUS, text_width

ID, SLUG = "C2", "marks"
RECORDS = ("ADR-10",)

W = 3200
S = 14

ADR10 = "docs/adr/0010-marks-shared-with-chat.md"
ADR3 = "docs/adr/0003-langgraph-agent-topology.md"
ADR5 = "docs/adr/0005-opa-policy-per-agent.md"
ADR9 = "docs/adr/0009-lichess-readiness.md"
ADR11 = "docs/adr/0011-page-layout-and-colours.md"
ADR12 = "docs/adr/0012-required-checklist.md"
ADR13 = "docs/adr/0013-open-in-ace.md"
ADR22 = "docs/adr/0022-describe-the-selected-piece.md"
NOTES = "docs/Lichess ACE Tutor.md"
REGO = "policies/agents/chat.rego"
DATA = "policies/config/data.json"
CASES = "policies/cases/chat.json"
MARKS_PY = "backend/ace/facts/marks.py"
SCHEMA_PY = "backend/ace/agents/schema.py"
MODELS_PY = "backend/ace/facts/models.py"
CHAT_PY = "backend/ace/graph/chat.py"
APP_PY = "backend/ace/api/app.py"
BUNDLE_PY = "backend/ace/policy/bundle.py"
PROMPTS_PY = "backend/ace/agents/prompts.py"
CHAT_MD = "backend/ace/agents/prompts/chat.md"
TESTS_PY = "backend/tests/test_marks.py"
MARKS_TS = "frontend/src/ace-panels/marks.ts"
BOARD_TSX = "frontend/src/board/Board.tsx"
THEMES_TS = "frontend/src/board/themes.ts"    # MARK_COLOURS: the brushes' colours, since 2026.12.23
CHAT_TSX = "frontend/src/ace-panels/Chat.tsx"
APP_TSX = "frontend/src/app/App.tsx"
ADR25 = "docs/adr/0025-board-visual-aids.md"
AIDS_TS = "frontend/src/board/aids.ts"
STYLES_CSS = "frontend/src/app/styles.css"
AIDS_PY = "backend/ace/facts/aids.py"

# ---------------------------------------------------------------------------------------------- what is expected
# ADR 10's sections, and in each the order of paragraphs (p), bullets (li) and tables (t), on 2026.12.17
SHAPE = (
    ("Context", "p p li li li"),
    ("Decision", "p t li li li li p li li li p li li li p p li li p p"),       # the last: ADR 24's amendment
    ("Consequences", "li li li li li li li"),
    ("Alternatives", "li li li li"),
    ("Trial result", "p li li li"),
)
ADR10_TABLE_HEAD = ["Source", "Colour", "How it gets on the board"]
ADR10_SOURCES = (("Facts", "By side"), ("Tutor", "By side"), ("Player", "Orange"))   # the table's first two columns
ADR10_SENT, ADR10_DRAWN = 20, 6          # "up to 20"; "at most 6" and "no more than 6"

# policies/agents/chat.rego
DECISIONS = ("pre", "post", "marks")
MARKS_ALLOW = ("every mark in input.marks {", "mark.valid == true", "mark.known == true", "}", "few_marks")
FEW_MARKS = "count(input.marks) <= data.config.limits.marks"
MARKS_REASONS = ("It marks something that is not a square: ", "It draws an arrow that is not possible here: ",
                 "It draws more than allowed.")
TOPICS = ("material", "position", "time", "checks", "captures", "attacks", "tactics", "plans", "strategies",
          "opening", "tabiya", "endgame", "piece", "question", "board")     # `piece` since ADR 22, 2026.12.21
# policies/config/data.json, limits
LIMIT_MARKS, LIMIT_SQUARES = 6, 6
# policies/cases/chat.json: the cases of the `marks` check, (name, allow)
MARKS_CASES = (("possible marks", True), ("six marks", True), ("seven marks", False), ("impossible arrow", False),
               ("not a square", False), ("mark not checked", False), ("mark not read", False),
               ("missing marks", False))

# backend/ace/facts/marks.py
MAX_SHOWN = 20
WHO = ("player", "facts", "tutor")
MARK_FIELDS = (("orig", "str"), ("dest", "str | None"), ("source", "Literal['player', 'facts', 'tutor']"))
MARK_DOC = "A square, or an arrow if it has a ``dest``."
SQUARE_PATTERN = "^[a-h][1-8]$"
DRAWN_FIELDS = (("text", "str"), ("orig", "str"), ("dest", "str | None"))
DRAWING_RE = r"\[%(?:csl|cal)\s+([^\]]*)"
ITEM_RE = r"[A-Z]?([a-h][1-8])(?:-?([a-h][1-8]))?"
POSSIBLE_DOC = "Whether an arrow is a move either side could make, or an attack or defence."
# backend/ace/agents/schema.py: one agent's commentary; backend/ace/facts/models.py: one fact
SECTION_FIELDS = ("summary", "points", "lines", "squares")
FACT_FIELDS = ("id", "text", "squares", "arrows", "kind", "aside")      # `kind` since ADR 22: a selected piece's facts
# backend/ace/graph/chat.py
REPLY_FIELDS = ("reply", "error", "denied", "looked_up", "marks", "marks_denied")
AFTER_ORDER = ("read_drawing", "after_chat", "drawing")     # in `_after`: the text is checked before the drawing
TEST_COUNT = 12                                              # test functions in backend/tests/test_marks.py

# frontend
TS_SOURCES = ("player", "facts", "tutor")
TS_MARK_FIELDS = ("orig", "dest", "source")
MAX_SENT = 20
# Board.tsx's brushes for marks, since 2026.12.30: the player's, and three by the side of the piece on the square
BRUSHES = (("player", "#d96b00"), ("markWhite", "#2f7bff"), ("markBlack", "#d32f2f"), ("markNeither", "#6e6e6e"))
BRUSH_HUE = {"player": "Orange", "markWhite": "Blue", "markBlack": "Red", "markNeither": "Grey"}
# themes.ts: MARK_COLOURS, each a hex of its own or one of AID_COLOURS
MARK_COLOURS = (("player", "#d96b00"), ("white", "AID_COLOURS.white"), ("black", "AID_COLOURS.black"),
                ("neither", "#6e6e6e"))
MARK_BY_SIDE = "MARK_BRUSH[sideAt(fen, orig) ?? \"neither\"]"      # Board.tsx: how a mark that is not the player's is coloured
PAGE_WORDS = {CHAT_TSX: ("The tutor sees: ", "The drawing was left out. "),
              APP_TSX: ("Draw", "Clear marks", "Show on board", "Attacks", "Control")}
# The visual aids (ADR 25): AID_COLOURS in aids.ts, in the file's order; the dashed ones differ in the last digit
AID_COLOURS = (("white", "#2f7bff"), ("black", "#d32f2f"), ("whiteDashed", "#2f7bfe"), ("blackDashed", "#d32f2e"))
AID_DASH = "stroke-dasharray: 0.09 0.13;"       # styles.css: what a line of a dashed colour is given
AID_ROUTE = '@router.post("/positions/aids")'    # app.py: the request the page makes when a switch is on
# ADR 11, Colour by source: the text colours ADR 10 says the marks match
ADR11_TEXT = (("Facts", "#1d4f91", "#8ab8f0"), ("AI analysis", "#1f6b3a", "#7fcf9a"))

# sentences of other records the diagram quotes, each looked up in its file: key -> (file, citation, words)
QUOTES = {
    "a25.colours": (ADR25, "ADR 25, The colours", "Red is for Black's pieces and blue is for White's, in both aids."),
    "a25.thin": (ADR25, "ADR 25, The colours", "Blue was also the colour of the facts' marks. So an aid's arrows are "
                 "**thin and see-through**: a thick, solid arrow is still a mark. Since 2026-12-30 the facts' and "
                 "the tutor's marks take these same colours by side, with grey on an empty square (ADR 10), so "
                 "blue means White and red means Black in a mark as in an aid. Orange is unchanged."),
    "a25.notmarks": (ADR25, "ADR 25, On the page", "**The aids are not marks.** They are not sent with a chat "
                     "question, they do not count against the 20 marks a question may carry, and **Clear marks** "
                     "leaves them alone. The facts already tell chat what attacks what."),
    "a25.over": (ADR25, "ADR 25, On the page", "**The facts' and the tutor's marks are drawn over the aids.** The "
                 "player's own marks are drawn under them, because the board library draws what the player drew "
                 "before anything the app gives it. They are thick and solid, so they still read."),
    "a25.switches": (ADR25, "ADR 25, On the page", "**Two switches,** beside **Draw**. Each is independent of the "
                     "other and of **Show on board**."),
    "a25.table": (ADR25, "ADR 25, Consequences", "ADR 10's table gains no fourth source. This record left its "
                  "colours unchanged; ADR 10's own amendment of 2026-12-30 changed them."),
    "a25.two": (ADR25, "ADR 25, Consequences", "**Blue meant two things on the board** until 2026-12-30: White's "
                "pieces in an aid, and the facts in a mark. Now a mark of the facts or the tutor is coloured by "
                "side as an aid is, and blue means White in both. Width and opacity still tell a mark from an "
                "aid."),
    "a25.dashed": (ADR25, "ADR 25, How it is built and tried", "A dashed arrow is an ordinary arrow whose brush "
                   "colour differs from the plain one in its last digit, which no eye can see, and the style sheet "
                   "dashes a line of that colour."),
    "plan.21": ("PLAN.md", "PLAN.md, phase 21", "tried on 2026.12.24 in a headless browser only, at both sizes and "
                "in all three, where every ring matched the backend's count. The operator then asked for arrows to "
                "enemy pieces only and rings for the clicked piece or square, which was tried the same way in a "
                "middlegame. Not yet tried by a person on the changed build, or on a phone itself"),
    "a3.section": (ADR3, "ADR 3, Decision", "Each section has a summary, key points with fact IDs, cited lines of "
                   "moves, and squares or arrows to highlight."),
    "a3.marks": (ADR3, "ADR 3, Decision, Chat", "Chat also sees and draws marks on the board (ADR 10)."),
    "a3.whole": (ADR3, "ADR 3, Decision, Chat", "Its replies are checked before display, so they arrive whole."),
    "a3.requests": (ADR3, "ADR 3, Consequences", "A chat question makes 1, or 2 if it uses the tool."),
    "a3.tools": (ADR3, "ADR 3, Consequences", "With a model that doesn't support tool calls, chat still works but "
                 "cannot look up new lines."),
    "a5.third": (ADR5, "ADR 5, Packaging", "Chat has a third, `marks`, for its drawings (ADR 10), and the bot has a "
                 "third, `choose`, which names the best moves (ADR 19). So the bundle has 32: thirteen agents with two "
                 "each, chat's three and the bot's three."),
    "a5.before": (ADR5, "ADR 5, Packaging", "There were 21 before ADR 14 added three agents, 27 before ADR 19 added the "
                  "bot, and 30 before ADR 22 added the selected piece."),
    "a5.deny": (ADR5, "ADR 5, Checks", "**Deny by default.** Only an explicit `allow: true` lets a call or its "
                "output through. A missing decision, an error or exceeding the execution limit counts as a denial."),
    "a5.python": (ADR5, "ADR 5, Checks", "Python works out the inputs, such as whether a line is legal. Rego makes "
                  "the decision."),
    "a5.good": (ADR5, "ADR 5, Consequences", "These checks catch illegal moves and uncited claims. They cannot prove "
                "that the advice is good."),
    "a9": (ADR9, "ADR 9, Decision", "Highlights are plain squares and arrows that any board can draw."),
    "a11.label": (ADR11, "ADR 11, Colour by source", "Colour is never the only sign. Facts and AI text also carry a "
                  "small label, because some people can't tell blue from green."),
    "a12": (ADR12, "ADR 12", "Pointing at a covered card marks nothing on the board, because the marks would give "
            "the answer away."),
    "a13": (ADR13, "ADR 13, Consequences", "Arrows drawn on Lichess don't come across, and marks from ACE don't "
            "appear there."),
    "a22.topics": (ADR22, "ADR 22, AI analysis, policy and chat", "The chat policy's topics gain `piece`."),
    "a22.marked": (ADR22, "ADR 22, Selecting", "A piece under a green tutor mark is described when the player "
                   "clicks it, and the card's heading then says \"marked by the tutor\"."),
    "plan.18": ("PLAN.md", "PLAN.md, Status", "Phase 18 describes the piece you click in a panel of its own; it is "
                "built, tested, and tried in a browser and with a real model on that hosted copy."),
    "plan.18a": ("PLAN.md", "PLAN.md, phase 18", "- [x] Try it in a browser: select pieces of both colours, hide the "
                 "panel, and use the checklist: tried by the operator on 2026.12.21 on the hosted copy running 0.4.1"),
    "plan.18b": ("PLAN.md", "PLAN.md, phase 18", "- [x] Try the Piece panel's analysis and a chat question about a "
                 "piece with a real key: tried by the operator on 2026.12.21 on the hosted copy running 0.4.1, who "
                 "reported that all pass"),
    "readme.status": ("README.md", "README.md, Status", "The tutor sees what is drawn on the board and can draw "
                      "too."),
    "readme.draw": ("README.md", "README.md, Use the board and panels", "**Draw** squares and arrows by dragging "
                    "with the right mouse button, or press **Draw** to use a plain drag. Drawing the same mark "
                    "again removes it."),
    "readme.point": ("README.md", "README.md, Use the board and panels", "Point at a fact to see it on the board. "
                     "Click it to keep it there, so that you can ask the tutor about it."),
    "readme.colours": ("README.md", "README.md, Use the board and panels", "Colours show the source in the panels "
                       "and chat: blue for facts, green for the AI tutor. On the board a mark goes by side, like "
                       "the visual aids: blue for White's piece, red for Black's, grey on an empty square. Your own "
                       "marks are orange."),
    "plan.req": ("PLAN.md", "PLAN.md, Requirements, row 10", "Chat sees and draws arrows and squares on the board"),
    "plan.6": ("PLAN.md", "PLAN.md, phase 6", "- [x] Board highlights when hovering over or focusing a panel, with "
               "an on/off toggle"),
    "plan.7a": ("PLAN.md", "PLAN.md, phase 7", "- [x] Marks from the player, facts and tutor, each in its own "
                "colour, kept with their position"),
    "plan.7b": ("PLAN.md", "PLAN.md, phase 7", "- [x] Chat that sees and draws marks, with a policy check on "
                "drawings"),
    "plan.7done": ("PLAN.md", "PLAN.md, phase 7", "**Done when** \"What does my arrow show?\" gets a correct answer, "
                   "and the tutor can answer with a drawing."),
    "plan.policies": ("PLAN.md", "PLAN.md, Testing", "**Policies:** `opa test policies/`, with allow and deny cases "
                      "for all fifteen policies. The same cases also run through the built Wasm bundle."),
    "plan.browser": ("PLAN.md", "PLAN.md, Testing", "**Browser:** panels, highlights, chat and the automatic "
                     "toggle."),
    "notes.hover": (NOTES, "docs/Lichess ACE Tutor.md, Board Hints", "Hover or focus a panel to highlight board "
                    "hints"),
    "notes.toggle": (NOTES, "docs/Lichess ACE Tutor.md, Board Hints", "Toggle highlights on or off"),
}
NO_PGN_MARKS = ("PLAN.md", "README.md")      # neither mentions %csl or %cal: saving marks with a game is in no plan


# ---------------------------------------------------------------------------------------------- layout helpers
def row_cards(c, x, y, w, gap, specs, size=S):
    """A row of cards of equal height, MEASURED OVER EVERY CARD IN THE ROW. specs: (title, body, accent, kwargs)."""
    n = len(specs)
    cw = (w - (n - 1) * gap) / n
    h = max(c.card(0, 0, cw, t, b, draw=False, size=size, status=k.get("status")) for t, b, _, k in specs)
    for i, (t, b, acc, k) in enumerate(specs):
        c.card(x + i * (cw + gap), y, cw, t, b, accent=acc, h=h, size=size, **k)
    return h


def stack(c, x, y, w, specs, gap=16, size=S):
    for t, b, acc, k in specs:
        y += c.card(x, y, w, t, b, accent=acc, size=size, **k) + gap
    return y - gap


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


# ---------------------------------------------------------------------------------------------- build-time reads
def adr10_blocks():
    """ADR 10 as {section: [(kind, content)]}: p and li hold their text, t holds (head, rows). Strict."""
    lines = records.read(ADR10).split("\n")
    out, name, i = {}, None, 0
    while i < len(lines):
        ln = lines[i]
        if ln.startswith("## "):
            name = ln[3:]
            out[name] = []
        elif name is None or not ln.strip():
            pass
        elif ln.startswith("- "):
            out[name].append(("li", records.plain(ln[2:])))
        elif ln.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([records.plain(x.strip()) for x in lines[i].strip().strip("|").split("|")])
                i += 1
            if len(rows) < 3 or not set("".join(rows[1])) <= set("-: "):
                raise records.RecordError(f"{ADR10}: a table under {name!r} is not a table")
            out[name].append(("t", (rows[0], rows[2:])))
            continue
        else:
            out[name].append(("p", records.plain(ln)))
        i += 1
    records.expect(f"{ADR10}: its sections and their paragraphs, bullets and tables",
                   tuple((n, " ".join(k for k, _ in b)) for n, b in out.items()), SHAPE)
    return out


def _class(tree, rel, name):
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and node.name == name:
            return node
    raise records.RecordError(f"{rel}: no class {name}")


def _fields(cls):
    return tuple((n.target.id, ast.unparse(n.annotation)) for n in cls.body if isinstance(n, ast.AnnAssign))


def _func(tree, rel, name):
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name:
            return node
    raise records.RecordError(f"{rel}: no function {name}")


def _strings(node):
    return [n.value for n in ast.walk(node) if isinstance(n, ast.Constant) and isinstance(n.value, str)]


def _one(rel, pattern, text, flags=re.M):
    found = re.findall(pattern, text, flags)
    if len(found) != 1:
        raise records.RecordError(f"{rel}: expected one match of {pattern!r}, found {len(found)}")
    return found[0]


def hue(hexcode):
    """The diagram's own reading of a colour: which of ADR 10's three words a hex is."""
    r, g, b = (int(hexcode[i:i + 2], 16) for i in (1, 3, 5))
    if b > r and b > g:
        return "Blue"
    if g > r and g > b:
        return "Green"
    if r == g == b:
        return "Grey"
    if r > g > b and g - b > 60:
        return "Orange"
    if r > g and r > b:
        return "Red"
    return "another colour"


def check_code(adr):
    """Read the three sides and compare them with the literals above, and with ADR 10's table."""
    # --- ADR 10's own table and numbers
    head, rows = adr["Decision"][1][1]
    records.expect(f"{ADR10}: the table's columns", head, ADR10_TABLE_HEAD)
    records.expect(f"{ADR10}: the table's sources and colours", tuple((r[0], r[1]) for r in rows), ADR10_SOURCES)
    text10 = records.plain(records.read(ADR10))
    records.expect(f"{ADR10}: the numbers of marks it states",
                   (tuple(int(n) for n in re.findall(r"up to (\d+), as squares", text10)),
                    tuple(int(n) for n in re.findall(r"(?:at most|no more than) (\d+)", text10))),
                   ((ADR10_SENT,), (ADR10_DRAWN, ADR10_DRAWN)))

    # --- the policy
    rego = records.read(REGO)
    records.expect(f"{REGO}: its decisions",
                   tuple(re.findall(r'^(\w+) := \{"allow": \w+_allow, "reasons": \w+_reasons\}$', rego, re.M)), DECISIONS)
    _one(REGO, r"^default marks_allow := false$", rego)
    body = _one(REGO, r"^marks_allow if \{\n(.*?)\n\}$", rego, re.M | re.S)
    records.expect(f"{REGO}: what marks_allow requires", tuple(ln.strip() for ln in body.split("\n")), MARKS_ALLOW)
    records.expect(f"{REGO}: few_marks", _one(REGO, r"^few_marks if (.+)$", rego), FEW_MARKS)
    records.expect(f"{REGO}: the reasons of the marks decision",
                   tuple(re.findall(r'"(It (?:marks|draws) [^"]*)"', rego)), MARKS_REASONS)
    topics = _one(REGO, r"^topics := \{\n(.*?)\n\}$", rego, re.M | re.S)
    records.expect(f"{REGO}: its topics", tuple(re.findall(r'"(\w+)"', topics)), TOPICS)
    limits = json.loads(records.read(DATA))["limits"]
    records.expect(f"{DATA}: limits.marks and limits.squares", (limits["marks"], limits["squares"]),
                   (LIMIT_MARKS, LIMIT_SQUARES))
    cases = json.loads(records.read(CASES))["chat"]
    records.expect(f"{CASES}: the cases of the marks check",
                   tuple((k["name"], k["allow"]) for k in cases if k["check"] == "marks"), MARKS_CASES)
    records.expect(f"{BUNDLE_PY}: chat's entrypoints",
                   len(re.findall(r'^    return \{"chat": \("pre", "post", "marks"\), "bot": \("pre", "choose", "post"\)\}\.get\($',
                                  records.read(BUNDLE_PY), re.M)), 1)

    # --- the backend
    tree = ast.parse(records.read(MARKS_PY))
    consts = {n.targets[0].id: n.value for n in tree.body if isinstance(n, ast.Assign)}
    records.expect(f"{MARKS_PY}: MAX_SHOWN", ast.literal_eval(consts["MAX_SHOWN"]), MAX_SHOWN)
    records.expect(f"{MARKS_PY}: WHO", tuple(ast.literal_eval(consts["WHO"])), WHO)
    records.expect(f"{MARKS_PY}: DRAWING", consts["DRAWING"].args[0].value, DRAWING_RE)
    mark = _class(tree, MARKS_PY, "Mark")
    records.expect(f"{MARKS_PY}: Mark's fields", _fields(mark), MARK_FIELDS)
    records.expect(f"{MARKS_PY}: Mark's docstring", ast.get_docstring(mark), MARK_DOC)
    records.expect(f"{MARKS_PY}: the pattern of a square in Mark",
                   [s for s in _strings(mark) if s.startswith("^")], [SQUARE_PATTERN, SQUARE_PATTERN])
    records.expect(f"{MARKS_PY}: Drawn's fields", _fields(_class(tree, MARKS_PY, "Drawn")), DRAWN_FIELDS)
    records.expect(f"{MARKS_PY}: is_possible's docstring",
                   ast.get_docstring(_func(tree, MARKS_PY, "is_possible")), POSSIBLE_DOC)
    records.expect(f"{MARKS_PY}: how read_drawing reads one mark",
                   ITEM_RE in _strings(_func(tree, MARKS_PY, "read_drawing")), True)
    _func(tree, MARKS_PY, "board_facts")
    records.expect(f"{SCHEMA_PY}: Section's fields",
                   tuple(n for n, _ in _fields(_class(ast.parse(records.read(SCHEMA_PY)), SCHEMA_PY, "Section"))),
                   SECTION_FIELDS)
    records.expect(f"{MODELS_PY}: Fact's fields",
                   tuple(n for n, _ in _fields(_class(ast.parse(records.read(MODELS_PY)), MODELS_PY, "Fact"))),
                   FACT_FIELDS)
    chat = ast.parse(records.read(CHAT_PY))
    records.expect(f"{CHAT_PY}: ChatReply's fields", tuple(n for n, _ in _fields(_class(chat, CHAT_PY, "ChatReply"))),
                   REPLY_FIELDS)
    calls = sorted((n.lineno, n.func.attr if isinstance(n.func, ast.Attribute) else getattr(n.func, "id", ""))
                   for n in ast.walk(_func(chat, CHAT_PY, "_after")) if isinstance(n, ast.Call))
    records.expect(f"{CHAT_PY}: the order of the checks in _after",
                   tuple(name for _, name in calls if name in AFTER_ORDER), AFTER_ORDER)
    _one(APP_PY, r"^    marks: list\[Mark\] = Field\(default_factory=list, max_length=MAX_SHOWN\)$",
         records.read(APP_PY))
    _one(PROMPTS_PY, r'^        \("Marks on the board now", about_marks\),$', records.read(PROMPTS_PY))
    prompt = records.read(CHAT_MD)
    _one(CHAT_MD, r"such as \[%csl Ge5\]\[%cal Gf3e5\]\. .* Always use the letter G\.$", prompt)
    _one(CHAT_MD, r"^- Use at most 6 marks\. Draw an arrow only for a move, an attack or a defence that you mention,",
         prompt)
    tests = ast.parse(records.read(TESTS_PY))
    records.expect(f"{TESTS_PY}: its tests",
                   sum(1 for n in tests.body if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")),
                   TEST_COUNT)

    # --- the page
    ts = records.read(MARKS_TS)
    sources = tuple(re.findall(r'"(\w+)"', _one(MARKS_TS, r"^export type Source = (.+);$", ts)))
    records.expect(f"{MARKS_TS}: Source", sources, TS_SOURCES)
    iface = _one(MARKS_TS, r"^export interface Mark \{\n(.*?)\n\}$", ts, re.M | re.S)
    records.expect(f"{MARKS_TS}: Mark's fields", tuple(re.findall(r"^  (\w+)\??:", iface, re.M)), TS_MARK_FIELDS)
    records.expect(f"{MARKS_TS}: MAX_SENT", int(_one(MARKS_TS, r"^export const MAX_SENT = (\d+);$", ts)), MAX_SENT)
    tsx = records.read(BOARD_TSX)
    records.expect(f"{BOARD_TSX}: BoardMark's sources",
                   tuple(re.findall(r'"(\w+)"', _one(BOARD_TSX, r"^  source: (.+);$", tsx))), TS_SOURCES)
    # each brush names its colour in themes.ts's MARK_COLOURS, where the board's colour tests read it too
    named = tuple(re.findall(r'^  (\w+): "?([#\w.]+?)"?,$', _one(
        THEMES_TS, r"^export const MARK_COLOURS = \{\n(.*?)^\} as const;$", records.read(THEMES_TS), re.M | re.S), re.M))
    records.expect(f"{THEMES_TS}: MARK_COLOURS", named, MARK_COLOURS)
    aid_hex = {f"AID_COLOURS.{k}": v for k, v in AID_COLOURS}
    colours = {k: aid_hex.get(v, v) for k, v in named}
    if MARK_BY_SIDE not in tsx:
        raise records.RecordError(f"{BOARD_TSX}: a mark is no longer coloured by {MARK_BY_SIDE!r}")
    brushes = tuple((k, colours.get(v)) for k, v in re.findall(
        r'^  (?:\[PLAYER_BRUSH\]|\w+): \{ key: "(\w+)", color: MARK_COLOURS\.(\w+), ', tsx, re.M))
    records.expect(f"{BOARD_TSX}: BRUSHES", brushes, BRUSHES)
    for rel, words in PAGE_WORDS.items():
        page = records.read(rel)
        for w in words:
            pat = rf"^\s*{re.escape(w)}$" if rel == APP_TSX else re.escape(w)
            if not re.search(pat, page, re.M):
                raise records.RecordError(f"{rel}: the page no longer says {w!r}")

    # --- the visual aids (ADR 25): on the board, and not marks
    aids_ts = records.read(AIDS_TS)
    block = _one(AIDS_TS, r"^export const AID_COLOURS = \{\n(.*?)^\} as const;", aids_ts, re.M | re.S)
    records.expect(f"{AIDS_TS}: AID_COLOURS", tuple(re.findall(r'^  (\w+): "(#[0-9a-f]{6})",$', block, re.M)),
                   AID_COLOURS)
    css = records.read(STYLES_CSS)
    for name, colour in AID_COLOURS:
        dashed = bool(re.search(rf'line\[stroke="{colour}"\][,\s]', css))
        if dashed != name.endswith("Dashed"):
            raise records.RecordError(f"{STYLES_CSS}: {colour} is {'now' if dashed else 'no longer'} a dashed line's")
    _one(STYLES_CSS, r'line\[stroke="#2f7bfe"\],\n\.board \.cg-shapes line\[stroke="#d32f2e"\] \{\n  '
         + re.escape(AID_DASH) + r"\n\}", css)
    if "export function controlShown(" not in aids_ts:
        raise records.RecordError(f"{AIDS_TS}: no longer has controlShown")
    if AID_ROUTE not in records.read(APP_PY):
        raise records.RecordError(f"{APP_PY}: no longer has {AID_ROUTE}")
    if '"source"' in aids_ts or "Source" in aids_ts or "source" in records.read(AIDS_PY):
        raise records.RecordError(f"{AIDS_TS}, {AIDS_PY}: an aid now has a source, which C2 says it has not")

    # --- the three sides against ADR 10's table
    adr_sources = sorted(s.lower() for s, _ in ADR10_SOURCES)
    for what, side in ((f"{MARKS_PY}: Mark.source", WHO), (f"{MARKS_TS}: Source", sources),
                       (f"{BOARD_TSX}: BoardMark's sources", TS_SOURCES)):
        records.expect(f"{what}, against ADR 10's sources", sorted(side), adr_sources)
    records.expect(f"{BOARD_TSX}: the brushes' colours, by hue", {k: hue(v) for k, v in brushes}, BRUSH_HUE)
    if "blue if White's piece is on its square, red if Black's is, and grey if the square is empty" not in text10:
        raise records.RecordError(f"{ADR10}: no longer says how a mark is coloured by side")
    records.expect("the most marks sent with a question: ADR 10, the backend, the page",
                   (MAX_SHOWN, MAX_SENT), (ADR10_SENT, ADR10_SENT))
    records.expect("the most marks in a reply: ADR 10 and the policy's limit", limits["marks"], ADR10_DRAWN)

    # --- ADR 11's text colours
    h11, r11 = records.md_table(ADR11, "### Colour by source")
    records.expect(f"{ADR11}: the colours of text",
                   tuple((r[0], *re.findall(r"#[0-9a-f]{6}", r[1] + r[2])) for r in r11), ADR11_TEXT)

    # --- quotations
    for key, (rel, _, words) in QUOTES.items():
        if words not in records.plain(records.read(rel)):
            raise records.RecordError(f"{rel}: no longer says {words!r} ({key})")
    for rel in NO_PGN_MARKS:
        if re.search(r"%csl|%cal", records.read(rel)):
            raise records.RecordError(f"{rel}: now mentions PGN's notation for marks; amend C2's Consequences table")
    return {"brushes": dict(brushes)}


def q(key, cite=True):
    rel, where, words = QUOTES[key]
    words = re.sub(r"^- \[x\] ", "", words)
    return f"{words} ({where})" if cite else words


# ---------------------------------------------------------------------------------------------- the diagram
def build():
    adr = adr10_blocks()
    code = check_code(adr)
    brush = code["brushes"]
    status = {a["n"]: a["status"].lower() for a in records.adrs()}
    ctx, dec, cons, alts, trial = (adr[n] for n, _ in SHAPE)
    D = [b[1] for b in dec]              # the Decision's blocks, by position (SHAPE)

    c = Canvas(ID, "Marks on the board: what the player draws, what the tutor sees and draws",
               "A mark is a plain square or arrow with a source, and the source sets its colour: blue for facts, green "
               "for the tutor, orange for the player (ADR 10). The player's marks go to chat with each question, as "
               "facts in words; a chat reply can end with marks of its own, which the chat policy's third decision, "
               "`marks`, allows or withholds together. **The check proves that an arrow is possible, not that it is a "
               "good idea** (ADR 10, Consequences). Saving marks with a game is not part of the decision.",
               W, "docs/adr/0010 (every section, its table and bullets, read at build time); docs/adr/0003 (Decision, "
               "Consequences); docs/adr/0005 (Checks, Packaging, Consequences); docs/adr/0009, 0011 (Colour by "
               "source), 0012, 0013, 0022 (Selecting; AI analysis, policy and chat); README.md (Status, Use the "
               "board and panels); PLAN.md (Status, Requirements, phases 6 and 7, Testing); docs/Lichess ACE Tutor.md (Board Hints). Checked against policies/agents/chat.rego, "
               "policies/config/data.json, policies/cases/chat.json, backend/ace/facts/marks.py, "
               "backend/ace/agents/schema.py, backend/ace/graph/chat.py, backend/ace/api/app.py, "
               "backend/ace/agents/prompts/chat.md, frontend/src/ace-panels/marks.ts, frontend/src/board/Board.tsx, "
               "frontend/src/ace-panels/Chat.tsx, frontend/src/app/App.tsx")
    X0, X1 = c.x0, c.x1
    WW = X1 - X0
    y = c.y

    # ---- status strip
    y = status_strip(c, X0, X1, y, [
        ("ADR 10", status[10], ""), ("ADR 3", status[3], ""), ("ADR 5", status[5], ""), ("ADR 11", status[11], ""),
        ("Marks from the player, facts and tutor (PLAN.md, phase 7)", "built", ""),
        ("Chat that sees and draws, with a policy check (PLAN.md, phase 7)", "built", ""),
        ("The `marks` decision's allow and deny cases (PLAN.md, Testing)", "tested", ""),
        ("The drawing rules in the chat prompt (ADR 10, Trial result)", "tried", "Mammouth and Ollama"),
        ("The drawing rules on any other provider (ADR 10, Trial result)", "untested", ""),
        ("Saving marks with a game (ADR 10, Consequences)", ("Not part of this decision", "grey", "2 3"), ""),
    ])
    y += c.para(X0, y, WW,
                "**Tested** is with a fake model (PLAN.md, Testing). **Tried** is ADR 10's own trial: four questions "
                "to two real models \"using the chat prompt with these rules added\"; it says the policy \"would "
                "catch\" a wrong arrow, not that the `marks` decision was run on those replies.", 14.5, "muted") + 30

    # ================================================================== the picture
    SW = 620                                   # the side column
    PW = WW - SW - 56                          # the picture
    sx = X1 - SW
    c.text(X0, y + 20, "The round trip of a mark through chat (ADR 10, Decision)", 20, "ink", bold=True)
    c.text(sx, y + 20, "The other source: pointing at a fact or panel", 20, "ink", bold=True)
    y += 58

    PGW, GAP, MW = 700, 96, 500                # page region, gap between regions, model region
    BW = PW - PGW - MW - 2 * GAP               # backend region
    pgx, bx, mx = X0, X0 + PGW + GAP, X0 + PGW + GAP + BW + GAP
    PAD, G = 28, 96
    cw = (BW - 2 * PAD - G) / 2
    xA, xB = bx + PAD, bx + PAD + cw + G
    pw1, pg = 200, 70                          # the player's card, and the gap to the board's
    px1, px2 = pgx + PAD, pgx + PAD + pw1 + pg
    pw2 = PGW - 2 * PAD - pw1 - pg
    pww = PGW - 2 * PAD
    mcw = MW - 2 * PAD
    yT = y + 44

    player = ("The player", ["Drags with the right button or Shift, or uses the **Draw** button (ADR 10, the table)."])
    board = ("The board, at this position",
             ["The player's marks are **orange**, and always show (ADR 10).",
              "Fact marks the player clicked to keep are blue; a reply's are green (ADR 10, the table).",
              "A line above the question box lists what the tutor will see, so nothing is sent unnoticed (ADR 10, "
              "What chat sees)."])
    a1 = ("The question arrives with its marks",
          ["Each question is sent with the marks on the board at that moment, **up to 20**, as squares and their "
           "source (ADR 10, What chat sees).",
           "The code: `MAX_SENT` in the page and `MAX_SHOWN` in the backend are both 20."])
    b1 = ("Python puts each mark into words",
          ["Each one becomes a fact with an ID such as `board.1` (ADR 10, What chat sees).",
           "\"The player drew an arrow from b5 to c6: White's bishop on b5 attacks Black's knight on c6.\"",
           "**The model never has to work out what an arrow means.**"])
    m1 = ("The model reads the marks as facts",
          ["Drawing costs no extra request. A question still makes one, or two with a Stockfish lookup (ADR 10, "
           "Consequences).",
           "Run for real: `gpt-6-luna` on Mammouth and `gpt-oss:20b` on Ollama (ADR 10, Trial result)."])
    hT = max(c.card(0, 0, pw1, *player, draw=False, size=S), c.card(0, 0, pw2, *board, draw=False, size=S),
             c.card(0, 0, cw, *a1, draw=False, size=S), c.card(0, 0, cw, *b1, draw=False, size=S),
             c.card(0, 0, mcw, *m1, draw=False, size=S))

    m2 = ("The reply ends with its marks",
          ["In PGN's own notation: `[%csl Gf7][%cal Gh5f7,Gc4f7]` (ADR 10, How chat draws).",
           "A reply can have **at most 6** marks (ADR 10, How chat draws)."])
    b2 = ("Python takes the drawing out of the text",
          ["Python removes the notation from the text and turns it into marks (ADR 10, How chat draws).",
           "The reader must accept a missing colour letter (ADR 10, Trial result).",
           "The code checks the text first, with `post`: a reply that is blocked draws nothing."])
    a2 = ("The backend asks, then answers the page",
          ["Python works out the inputs; Rego makes the decision (ADR 5, Checks).",
           "For each mark: is it a real square or arrow (`valid`), and is the arrow possible, on the board or in a "
           "fact (`known`)?",
           "Allowed: the reply carries its marks. Denied: it carries the reasons instead (`marks_denied`)."])
    p2 = ("Allowed: the tutor's marks are drawn, green",
          ["The newest reply's marks are shown at once (ADR 10, How chat draws).",
           "Clicking an older reply about the same position shows its marks again (ADR 10, How chat draws).",
           "Marks belong to a position (ADR 10, Decision)."])
    hB = max(c.card(0, 0, mcw, *m2, draw=False, size=S), c.card(0, 0, cw, *b2, draw=False, size=S),
             c.card(0, 0, cw, *a2, draw=False, size=S), c.card(0, 0, pww, *p2, draw=False, size=S))

    pol1 = ("The third decision, next to pre and post",
            ["It allows a reply's marks only if there are **no more than 6, all on real squares**, and",
             "**every arrow is a move or an attack that is possible** now or in the line just looked up, or is "
             "already on the board or in a fact (ADR 10, Policy).",
             "Deny by default: only an explicit `allow: true` lets anything through (ADR 5, Checks)."])
    pol2 = ("What it does not prove",
            ["**The check proves that an arrow is possible, not that it is a good idea** (ADR 10, Consequences).",
             "In the trial, `gpt-oss:20b` started one arrow on an empty square, f5 instead of h5, \"which the policy "
             "above would catch\" (ADR 10, Trial result).",
             "The limit is `limits.marks` in `data.json`: " + str(LIMIT_MARKS) + "."])
    p3 = ("Denied: the text, a note, and no marks",
          ["If marks are denied, **the text still shows**, with a note that the drawing was withheld and why (ADR "
           "10, Policy).",
           "**The marks are withheld together**, because half a drawing can mislead (ADR 10, Policy).",
           "The page's note begins \"The drawing was left out.\" and gives the policy's reasons."])
    m3 = ("No tools or schema needed",
          ["It works with models that don't support tools or schemas, including local ones (ADR 10, Consequences)."])
    hP = max(c.card(0, 0, cw, *pol1, draw=False, size=S), c.card(0, 0, cw, *pol2, draw=False, size=S),
             c.card(0, 0, pww, *p3, draw=False, size=S), c.card(0, 0, mcw, *m3, draw=False, size=S))

    LG = 84                                    # between the lanes
    yB = yT + hT + LG
    yPr = yB + hB + 84                         # the policy region's top
    yP = yPr + 40
    y_bottom = yP + hP + 24 + 26
    c.region(pgx, y, PGW, y_bottom - y, "The browser page: the board and chat", "brown")
    c.region(bx, y, BW, y_bottom - y, "The backend process (FastAPI, LangGraph)", "teal")
    c.region(mx, y, MW, y_bottom - y, "The model provider", "pink")
    c.region(bx + 12, yPr, BW - 24, hP + 40 + 24, "The chat policy, inside the backend", "violet")

    c.card(px1, yT, pw1, *player, accent="brown", h=hT, size=S)
    c.card(px2, yT, pw2, *board, accent="brown", h=hT, size=S)
    c.card(xA, yT, cw, *a1, accent="teal", h=hT, size=S)
    c.card(xB, yT, cw, *b1, accent="blue", h=hT, size=S)
    c.card(mx + PAD, yT, mcw, *m1, accent="pink", h=hT, size=S)
    c.card(mx + PAD, yB, mcw, *m2, accent="green", h=hB, size=S)
    c.card(xB, yB, cw, *b2, accent="teal", h=hB, size=S)
    c.card(xA, yB, cw, *a2, accent="teal", h=hB, size=S)
    c.card(px1, yB, pww, *p2, accent="green", h=hB, size=S)
    c.card(xA, yP, cw, *pol1, accent="violet", h=hP, size=S)
    c.card(xB, yP, cw, *pol2, accent="violet", h=hP, size=S)
    c.card(px1, yP, pww, *p3, accent="red", dash="7 5", h=hP, size=S)
    c.card(mx + PAD, yP, mcw, *m3, accent="pink", h=hP, size=S)

    ym, ymB = yT + hT / 2, yB + hB / 2
    N = 15
    c.arrow([(px1 + pw1, ym), (px2, ym)], "brown", label="①", lsize=N)
    c.arrow([(px2 + pw2, ym), (xA, ym)], "brown", label="②", lsize=N)
    c.arrow([(xA + cw, ym), (xB, ym)], "teal", label="③", lsize=N)
    c.arrow([(xB + cw, ym), (mx + PAD, ym)], "blue", label="④", lsize=N)
    c.arrow([(mx + PAD + mcw / 2, yT + hT), (mx + PAD + mcw / 2, yB)], "pink")
    c.arrow([(mx + PAD, ymB), (xB + cw, ymB)], "green", label="⑤", lsize=N)
    c.arrow([(xB, ymB), (xA + cw, ymB)], "teal", label="⑥", lsize=N)
    x7 = xA + cw * 0.82
    c.arrow([(x7, yB + hB), (x7, yP)], "violet", both=True, label="⑦", lsize=N, lpos=0.3)
    y8, y9 = yB + hB * 0.32, yB + hB * 0.72
    gx = pgx + PGW + GAP / 2
    c.arrow([(xA, y8), (px1 + pww, y8)], "green", label="⑧", lsize=N, lpos=0.42)
    c.arrow([(xA, y9), (gx, y9), (gx, yP + hP / 2), (px1 + pww, yP + hP / 2)], "red", dash="7 5", label="⑨", lsize=N,
            lpos=0.62)

    # ---- the side column: marks that never pass through chat
    side = [
        ("Point at a fact or panel: blue",
         ["Facts, blue: \"Point at a fact or panel. Click a fact to keep its marks on the board\" (ADR 10, the "
          "table).",
          q("readme.point"),
          "The tutor notes asked for it: \"" + q("notes.hover", False) + "\" (docs/Lichess ACE Tutor.md, Board "
          "Hints). Ticked in PLAN.md, phase 6."], "blue", {"status": "built"}),
        ("The squares chosen in AI analysis: green",
         ["Tutor, green: \"Part of a chat reply, or the squares chosen in AI analysis\" (ADR 10, the table).",
          q("a3.section"),
          "The code's `Section` has `squares` and no arrows; the page shows them as the tutor's when a panel is "
          "pointed at."], "green", {"status": "built"}),
        ("Show on board: a switch",
         ["**Show on board** becomes a switch for fact and tutor marks. The player's own marks always show (ADR "
          "10, Decision).",
          "The tutor notes: \"" + q("notes.toggle", False) + "\" (docs/Lichess ACE Tutor.md, Board Hints)."],
         "grey", {}),
        ("A covered card marks nothing",
         [q("a12")], "red", {"dash": "7 5"}),
        ("A kept fact mark goes to chat too",
         ["A question takes \"the marks on the board at that moment\", whatever their source (ADR 10, What chat "
          "sees): a blue or green mark that is on the board then is sent as a `board` fact, like the player's."],
         "teal", {}),
    ]
    side_bottom = stack(c, sx, y, SW, side, gap=16)
    y = max(y_bottom, side_bottom) + 26
    y += c.legend(X0, y, [("arrow", "brown", "from the page"), ("arrow", "teal", "inside the backend"),
                          ("arrow", "blue", "facts, to the model"), ("arrow", "green", "AI text and the tutor's marks"),
                          ("arrow", "violet", "a question to the policy and its decision"),
                          ("arrow", "red", "denied: the marks are withheld", "7 5")], title="Arrows") + 22

    # ---- the key
    key_cols = [("#", 60, {"bold": True}), ("Step", 400, {"bold": True}), ("What ADR 10 says, in its words", 1300),
                ("What the code states, read at build time (a check, not a source)", WW - 1760)]
    key = [
        ["①", "The player draws", f"{D[1][1][2][0]}, {D[1][1][2][1].lower()}: {D[1][1][2][2]}. {D[3]}",
         f"`Board.tsx`: the brush `player` is `{brush['player']}`. The page has **Draw** and **Clear marks** "
         "buttons (`App.tsx`)."],
        ["②", "The question is sent with the marks", f"{D[7]} {D[9]}",
         f"`MAX_SENT = {MAX_SENT}` (`marks.ts`); `MAX_SHOWN = {MAX_SHOWN}`, the most `/chat` accepts (`marks.py`, "
         "`app.py`). A mark is `orig`, `dest` and `source`. The page's line begins \"The tutor sees: \" "
         "(`Chat.tsx`)."],
        ["③", "Python puts each mark into words", D[8],
         "`board_facts` (`marks.py`) numbers them `board.1`, `board.2`, … `board` is one of the " + str(len(TOPICS)) +
         " topics chat's `pre` decision knows (`chat.rego`). " + q("a22.topics")],
        ["④", "The model is asked", f"{cons[0][1]} {cons[1][1]}",
         "The facts go into the prompt under \"Marks on the board now\" (`prompts.py`)."],
        ["⑤", "The reply ends with its marks", f"{D[11].split(' Python removes')[0]} {D[13]}",
         "The prompt: \"such as [%csl Ge5][%cal Gf3e5]\", \"Always use the letter G.\", \"Use at most 6 marks.\" "
         "(`prompts/chat.md`)."],
        ["⑥", "Python takes the drawing out", "Python removes" + D[11].split(" Python removes")[1],
         "`read_drawing` (`marks.py`) accepts a mark with or without a colour letter. In `_after` (`chat.py`) the "
         "order is `read_drawing`, the `post` check of the text, then the `marks` check: a reply `post` blocks "
         "draws nothing. ADR 10 does not state the order."],
        ["⑦", "The policy decides", f"{D[15]} {D[16]} {D[17]}",
         "`marks_allow` (`chat.rego`): every mark `valid == true` and `known == true`, and `few_marks`, which is "
         f"`{FEW_MARKS}`; the limit is {LIMIT_MARKS} (`data.json`). `default marks_allow := false`."],
        ["⑧", "Allowed: drawn on the board", f"{D[12]} {D[1][1][1][0]}, {D[1][1][1][1].lower()}: {D[1][1][1][2]}.",
         f"The reply's `marks`, each with the source `tutor` (`chat.py`); its brush is `markWhite`, `markBlack` or "
         f"`markNeither` by the piece on its square: `{brush['markWhite']}`, `{brush['markBlack']}`, "
         f"`{brush['markNeither']}` (`Board.tsx`)."],
        {"cells": ["⑨", "Denied: the text and a note", D[18],
                   "The reply's `marks_denied` holds the reasons (`chat.py`); the page says \"The drawing was left "
                   "out.\" and the reasons (`Chat.tsx`). The reasons: \"" + "…\", \"".join(
                       r.strip() + ("" if r.endswith(".") else " ") for r in MARKS_REASONS[:2]) +
                   "…\", \"" + MARKS_REASONS[2] + "\" (`chat.rego`)."], "accent": "red"},
    ]
    y += c.table(X0, y, key_cols, key, size=S, anchor="round-trip") + 44

    # ================================================================== ADR 10, section by section
    y = band(c, X0, y, "Context: what chat could not do, and what existed before (ADR 10, Context)")
    y += row_cards(c, X0, y, WW, 36, [
        ("The problem", [ctx[0][1]], "grey", {"bullets": False}),
        ("What exists today: \"today\" is before this decision", [b[1] for b in ctx[2:]], "grey", {}),
    ]) + 44

    y = band(c, X0, y, "Decision: what a mark is, and whose (ADR 10, Decision)", status=status[10])
    y += c.para(X0, y, WW, D[0], 15, "ink") + 14
    head, rows = D[1]
    ACC = {"By side": "grey", "Orange": "brown"}
    tw = 1500
    th = c.table(X0, y, [(head[0], 180, {"bold": True}), (head[1], 160), (head[2], tw - 340)],
                 [{"cells": [r[0], f"[[{ACC[r[1]]}|{r[1]}]]", r[2]], "accent": ACC[r[1]]} for r in rows], size=14.5,
                 anchor="sources")
    notes_x = X0 + tw + 40
    nh = stack(c, notes_x, y, WW - tw - 40, [
        ("Under the table (ADR 10, Decision)", [D[2], D[3], D[4], D[5]], "blue", {}),
    ]) - y
    y += max(th, nh) + 14
    y += c.para(X0, y, tw, "Orange is drawn in this family's brown, the accent of the player and the page. The "
                "table is ADR 10's, whole.", 13.5, "muted") + 40

    y = band(c, X0, y, "Decision: what chat sees, how chat draws, and the policy (ADR 10, Decision)",
             status=status[10])
    y += row_cards(c, X0, y, WW, 36, [
        ("What chat sees", [D[7], D[8], D[9]], "blue", {}),
        ("How chat draws", [D[11], D[12], D[13]], "green", {}),
        ("Policy", [D[15], D[16], D[17], D[18], D[19]], "violet", {}),      # D[19]: ADR 24's amendment
    ]) + 44

    # ---- the limits and the three sides
    y = band(c, X0, y, "The diagram's own comparison: ADR 10 and the three sides of the code")
    y += c.para(X0, y, WW,
                "No record makes this table. Each cell of the three code columns is read from the named file when "
                "the diagram is built and compared with what the diagram expects; the sources, the colours and the "
                "two limits are also compared with ADR 10's, and a difference there fails the build. The last "
                "column is the diagram's reading.", 14, "muted") + 14
    b_hex = ", ".join(f"`{k}` `{v}`" for k, v in BRUSHES)
    t11 = "; ".join(f"{n} `{lt}` light, `{dk}` dark" for n, lt, dk in ADR11_TEXT)
    cmp_cols = [("What", 250, {"bold": True}), ("ADR 10", 560), ("The policy: `chat.rego`, `data.json`", 500),
                ("The backend: `marks.py`, `schema.py`, `app.py`", 600),
                ("The page: `marks.ts`, `Board.tsx`, `themes.ts`", 520), ("Do they agree?", WW - 2430)]
    cmp_rows = [
        ["Sources", ", ".join(s for s, _ in ADR10_SOURCES) + " (the table)",
         "None. The policy is given each mark's `text`, `valid` and `known`, not its source.",
         "`Mark.source` is one of " + ", ".join(f"`{s}`" for s in WHO) + ".",
         "`Source` is " + ", ".join(f"`{s}`" for s in TS_SOURCES) + ". The player has a brush; the other two "
         "share three, by the side of the piece on the mark's square.",
         "[[teal|Yes]]: the same three, checked."],
        ["Colours", "; ".join(f"{s} {col.lower()}" for s, col in ADR10_SOURCES) + ". By side: \"blue if White's "
         "piece is on its square, red if Black's is, and grey if the square is empty\" (amended 2026.12.30).", "None.",
         "None. \"The colour letter is accepted but not used, because the app colours marks itself\" "
         "(`read_drawing`'s docstring).",
         "Brushes: " + b_hex + ".",
         "[[teal|Yes]] by hue (computed from each hex), and the brushes for White and Black are `AID_COLOURS`'s "
         "(`aids.ts`), read through `MARK_COLOURS`. ADR 11's text colours, which the marks no longer follow: " + t11 +
         "."],
        ["Kinds of mark", "\"plain squares and arrows\"", "A mark is `valid` or not; an arrow is `known` or not.",
         f"`Mark`: `orig`, an optional `dest`, `source`. \"{MARK_DOC.replace('``', '`')}\" Each square must match "
         f"`{SQUARE_PATTERN}`.",
         "`Mark`: `orig`, `dest` (null for a square), `source`.", "[[teal|Yes]]"],
        ["Marks sent with a question", f"\"up to {ADR10_SENT}\"", "No limit in the policy.",
         f"`MAX_SHOWN = {MAX_SHOWN}`: `/chat` refuses a longer list.",
         f"`MAX_SENT = {MAX_SENT}`: the page sends the first {MAX_SENT}, the player's first.",
         "[[teal|Yes]]: 20 on both sides, checked."],
        ["Marks in a reply", f"\"at most {ADR10_DRAWN}\"; \"no more than {ADR10_DRAWN}\"",
         f"`limits.marks` is {LIMIT_MARKS}; `few_marks` is `{FEW_MARKS}`.",
         "No number of its own: it asks the policy. The prompt says \"Use at most 6 marks.\"", "None.",
         "[[teal|Yes]], checked."],
        ["The notation", "\"PGN's own notation: `[%csl Gf7][%cal Gh5f7,Gc4f7]`\"", "None.",
         f"Read with `{DRAWING_RE}`; one mark is `{ITEM_RE}`, so the colour letter and a hyphen are optional.",
         "None: the page never sees the notation.",
         "[[teal|Yes]]: the trial result asks that \"the reader must accept\" a missing letter."],
        {"cells": ["What an arrow must be",
                   "\"a move or an attack that is possible now or in the line just looked up, or is already on the "
                   "board or in a fact\"", "`mark.known == true`. Python works it out.",
                   f"`is_possible`: \"{POSSIBLE_DOC}\" The prompt: \"a move, an attack or a defence that you "
                   "mention\".", "None.",
                   "[[amber|Nearly]]: the code also allows a defence, and a move by the side that is not to "
                   "move. ADR 10 names neither."], "accent": "amber"},
        {"cells": ["A panel's highlights", "\"the squares chosen in AI analysis\" (the table). ADR 3: \"squares or "
                   "arrows to highlight\".",
                   f"`limits.squares` is {LIMIT_SQUARES}, checked by the agents' `post`, not by `marks`.",
                   "`Section`: " + ", ".join(f"`{f}`" for f in SECTION_FIELDS) + ". No arrows. A `Fact` has both "
                   "`squares` and `arrows`.",
                   "A pointed panel shows the section's `squares` as `tutor` marks, else its facts' marks.",
                   "[[red|ADR 3 differs]]: it says squares or arrows; ADR 10 and the code have squares only."],
         "accent": "red"},
    ]
    y += c.table(X0, y, cmp_cols, cmp_rows, size=S, anchor="three-sides") + 44

    # ---- the cases
    y = band(c, X0, y, "What the check is tested with (PLAN.md, Testing)", status="tested")
    allow = [n for n, ok in MARKS_CASES if ok]
    deny = [n for n, ok in MARKS_CASES if not ok]
    y += row_cards(c, X0, y, WW, 36, [
        ("The plan's words", [q("plan.policies"), q("plan.7done"), q("plan.browser")], "teal", {}),
        (f"The {len(MARKS_CASES)} cases of the marks check in `policies/cases/chat.json`",
         [f"**Allowed ({len(allow)}):** " + ", ".join(allow) + ".",
          f"**Denied ({len(deny)}):** " + ", ".join(deny) + ".",
          "Read at build time; the names are the file's."], "violet", {}),
        (f"The {TEST_COUNT} tests of `backend/tests/test_marks.py`",
         ["With a fake model: marks put into words, possible arrows, the drawing taken out of the text, a drawing "
          "left out while the text shows, a blocked reply that draws nothing, marks over HTTP.",
          "Counted at build time. The summary is the diagram's reading of the test names."], "teal", {}),
    ]) + 44

    # ---- consequences
    y = band(c, X0, y, "Consequences (ADR 10, Consequences)")
    notes = [
        q("a3.requests"),
        q("a3.tools"),
        "The page's `Kept` holds, for one position, the player's marks, the facts clicked and one reply's drawing "
        "(`marks.ts`).",
        q("readme.draw"),
        q("a5.third") + " " + q("a5.before") + " 20 and 21 were the counts when ADR 10 was decided.",
        q("a5.good"),
        "PLAN.md and README.md do not mention `%csl` or `%cal`: no record plans it (checked at build time).",
    ]
    y += c.table(X0, y, [("#", 60, {"bold": True}), ("Consequence, in ADR 10's words", 1400),
                         ("The diagram's own cross-reference: another record's words, or the code", WW - 1460)],
                 [({"cells": [str(i + 1), f"**{b[1]}**", n], "accent": "violet"} if i == 5 else [str(i + 1), b[1], n])
                  for i, (b, n) in enumerate(zip(cons, notes))], size=S, anchor="consequences") + 44

    # ---- alternatives
    y = band(c, X0, y, "Alternatives, none chosen (ADR 10, Alternatives)")
    specs = []
    for _, text in alts:
        m = re.fullmatch(r"\*\*(.+?):\*\* (.+)", text)
        if not m:
            raise records.RecordError(f"{ADR10}: an alternative is not '**Name:** why not'")
        specs.append((m.group(1), [m.group(2)], "grey", {"bullets": False, "dash": "7 5"}))
    y += row_cards(c, X0, y, WW, 30, specs) + 44

    # ---- trial
    y = band(c, X0, y, "Trial result (ADR 10, Trial result)", status="tried", extra="Mammouth and Ollama")
    y += c.para(X0, y, WW, trial[0][1], 15, "ink") + 14
    y += row_cards(c, X0, y, WW, 36, [
        ("Seeing", [trial[1][1]], "green", {"bullets": False}),
        ("Drawing when asked", [trial[2][1]], "green", {"bullets": False}),
        ("Correct marks", [trial[3][1]], "amber", {"bullets": False}),
    ]) + 44

    # ---- the visual aids: on the board, and not marks
    y = band(c, X0, y, "On the board and not a mark: the visual aids (ADR 25, in part)", status="tested",
             extra="a headless browser only")
    aid_hex = ", ".join(f"`{k}` `{v}`" for k, v in AID_COLOURS)
    y += row_cards(c, X0, y, WW, 36, [
        ("Not marks, and no fourth source", [q("a25.notmarks"), q("a25.table"), q("a25.switches"),
          "The page's words are **Attacks** and **Control**, beside **Draw** (`App.tsx`). A switch that is on asks "
          "`/positions/aids` for the position (`app.py`), and **Control** rings what the clicked piece or square "
          "controls (`controlShown`, `aids.ts`). An aid has no `source` in `aids.ts` or `aids.py`."],
         "grey", {}),
        ("One colour for a side: an aid's arrow and a mark", [q("a25.colours"), q("a25.thin"), q("a25.two"),
          f"`AID_COLOURS` (`aids.ts`): {aid_hex}. The marks' brushes for White and Black are `{dict(BRUSHES)['markWhite']}` and "
          f"`{dict(BRUSHES)['markBlack']}` (`Board.tsx`), read from `AID_COLOURS` through `MARK_COLOURS` (`themes.ts`)."],
         "blue", {}),
        ("Which is drawn over which", [q("a25.over"), q("a25.dashed"),
          f"`styles.css` gives a line of either dashed colour `{AID_DASH}`",
          "Phase 21's try: " + q("plan.21") + ". The diagram ran no browser."], "amber", {}),
    ]) + 44

    # ---- the other records
    y = band(c, X0, y, "What the other records say of marks (the diagram's own collection)")
    order = ["a3.section", "a3.marks", "a3.whole", "a5.third", "a5.python", "a5.deny", "a9", "a11.label", "a12", "a13",
             "a22.marked", "readme.status", "readme.draw", "readme.point", "readme.colours", "plan.req", "plan.6", "plan.7a",
             "plan.7b", "notes.hover", "notes.toggle"]
    half = (len(order) + 1) // 2
    colw = (WW - 36) / 2
    hs = []
    for i, keys in enumerate((order[:half], order[half:])):
        hs.append(c.table(X0 + i * (colw + 36), y, [("Where", 380, {"bold": True}), ("Its words", colw - 380)],
                          [[QUOTES[k][1], q(k, False)] for k in keys], size=S))
    y += max(hs) + 14
    y += c.para(X0, y, WW, "Each sentence is looked up in its file when the diagram is built. ADR 11's table of text "
                "colours is in the comparison above. ADR 22's Piece card is built, tested and **tried**, on 2026.12.21: "
                + q("plan.18") + "; " + q("plan.18a") + "; " + q("plan.18b") + ". The diagram ran no browser and no "
                "model.", 13.5, "muted") + 30
    return c

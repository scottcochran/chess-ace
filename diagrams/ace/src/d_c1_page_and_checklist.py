"""C1 — The page: panels, layout and the required checklist (ADR 11 and ADR 12, both in full).

Reads at build time, strictly:
- docs/adr/0011 and 0012: every section, paragraph, bullet and table, drawn from the file's own words. SHAPE_11 and
  SHAPE_12 hold the sections and how many paragraphs, bullets and table rows each has; a section added, a bullet
  added or removed, or a table that grows fails the build until this diagram is amended.
- PLAN.md, phases 7, 8 and 18 (their items and "Done when") and requirement 11's row; README.md, "Use the board
  and panels" (seven of its bullets); docs/Lichess ACE Tutor.md, "Checklist Settings".
- docs/adr/0022 (the selected piece): the sentences on selecting, on the Piece card's row and on the checklist
  (A22_*), each looked up word for word. The record is not drawn in full here: the Piece card is one row of the
  schematic, two rows of its key and one row of what is remembered.
- frontend/src (TypeScript and CSS, by regex; nothing is run): the keys kept in localStorage, the names
  `checklist.ts` exports and its nine questions, the panel groups of `facts.ts`, the fields of the saved layout and
  checklist, the labels of the page's buttons, the colours of facts and AI text, and the board's colours: the six
  pairs of `themes.ts`, the menu of `BoardColours.tsx`, where `App.tsx` puts it, the two properties `Board.tsx`
  sets, the rule of `styles.css` that draws the squares, and the names of the tests in `themes.test.ts`; and the
  custom pair: its id, its threshold and how it is read back in `themes.ts`, its radio button, its field and its
  note in `BoardColours.tsx`, the wheel and its slider in `ColourWheel.tsx`, and the wheel's two rules in
  `styles.css`.
Each is compared with a module-level literal, and the questions, colours and pairs with ADR 12's and ADR 11's
tables.
- docs/adr/0018 (the backend's log in the browser's console): only the setting's name and the sentence on what is
  remembered (A18_SETTING, A18_REMEMBERED). The record was a band of this diagram until 2026.12.17 and is drawn in
  full on B6.

Amended 2026.12.21 for phase 18's two tries: PLAN.md ticks both, made by the operator on the hosted copy running
0.4.1, so the Piece card is drawn tried, in a browser and with a real key. The diagram ran no browser.

Amended 2026.12.23 for the board colours: ADR 11 gained "Board colours" (a paragraph, five bullets and a table of six
pairs) and one more consequence, PLAN.md's phase 7 a sixth ticked box and README.md a tenth bullet. The section is
drawn in full with a swatch of each pair, and the pairs are compared with `themes.ts`. It is drawn built and tested,
and looked at once in a browser at the starting position, not with marks drawn (PLAN.md, phase 7). The diagram ran
no test and no browser.

Amended again on 2026.12.23 for the custom pair: "Board colours" now has seven bullets (a seventh choice,
**Custom**, mixed on a colour wheel with a brightness slider, and the wheel's arrow keys), its tests bullet ends
with what a custom pair is held to, and there is a seventh consequence. PLAN.md's box and README.md's bullet name
the wheel and the slider, and `App.tsx` remembers the pair under a seventh key. The wheel is drawn from the two
rules of `styles.css`, with what the code says of it beside it. It is drawn built, and tested as far as the names
of four tests in `themes.test.ts` go: the pair's remembered form and the wheel's colour arithmetic. No record says
the wheel was tried in a browser, and the diagram does not say so either.

Amended 2026.12.23 for ADR 11's added part, The board stays in view: its paragraph and five bullets are drawn in
their own words beside a schematic of the one-column page, and the widths, heights and sizes the record states are
compared with `styles.css` (LAYOUT_CSS). The record does not say the layout was tested or tried, so it is drawn
built. `App.tsx` now wraps the board's buttons' words in a span, each still on a line of its own.
Merged with the board colours the same day: the part is drawn after "Board colours", as the record has it.

Amended 2026.12.24 for the visual aids (ADR 25, phase 21). README.md's "Use the board and panels" has an eleventh
bullet, on **Attacks** and **Control**: seven are drawn here and four are not, and the aids are C2's to draw.
`frontend/src/board` has a second test file, `aids.test.ts`, so the card on the wheel says `themes.test.ts` is the
only test file of the colours there.

Amended 2026.12.27 for the page's width and the rows that fold away, which the operator asked for. ADR 11, The board
stays in view, has seven bullets where it had five (**Width**, **Rows that fold away**), drawn in their own words
with the other five. `App.tsx` remembers the folded rows under an eighth key, `ace.folded`, read back by
`readFolded` of the new `folds.ts`; the table of what is remembered has a row for it. README.md's "Use the board
and panels" has a twelfth bullet, on both: eight are drawn here and four are not. The record's bullets do not say
the change was tested or tried, and the diagram ran no browser.

Amended again 2026.12.27 for the menu and the Settings page, which the operator asked for the same day. ADR 11 has
a new part, One menu, and Settings on a page (a paragraph and nine bullets), drawn in its own words; its seventh
bullet of The board stays in view is now **Rows that can be hidden**, since the fold lines became switches under
Settings; and Consequences has an eighth bullet. Picture 1 draws **Analyze position** and the menu in the header,
no row of buttons above the panels, and the Settings page with its four tabs beside the Load / Export page. The
key's rows for **Panels**, **Checklist**, **Settings** and **Analyze every position** say where each now is.
`PanelsMenu.tsx`, `ChecklistMenu.tsx` and `SettingsDialog.tsx` are `PanelsOptions.tsx`, `ChecklistOptions.tsx` and
`AiSettings.tsx`; the addresses are read from the new `pages.ts`; the fields' rule in `styles.css` names the
Settings page where it named the dialog.

Amended 2026.12.30 for marks coloured by side (ADR 10, which C2 draws). MARK_COLOURS has the player's orange, the
visual aids' blue and red, and a grey; the two aid colours are read from `aids.ts`. The closest mark to a square is
recomputed for each pair. One is now under brown's floor: White's blue on the purple board's dark squares, 1.03 to 1.
ADR 11's bullet on the tests and the test itself both name it as the one exception, and C1 checks that no other mark
on any pair is under the floor. The last table's row "The board's contrast" was looked at in the light theme.

Amended 2026.12.31 for the evaluation bars (ADR 26, phase 22). README.md's "Use the board and panels" has a
thirteenth bullet, on **Evaluation**: eight are drawn here and five are not. The board's width in `styles.css` now
gives up the bars' width when they show, and `frontend/src/board` has a third test file, `evaluation.test.ts`. C1
does not draw the bars or the switch, and no diagram draws ADR 26 yet. The same day the folder gained a fourth test
file, `promotion.test.ts`, for the promotion choices laid out in a ring, which no record or diagram describes."""
import math
import re

import records
from lib import Canvas, STATUS, fs, linked, poster_link, sonly, text_width

ID, SLUG = "C1", "page-and-checklist"
RECORDS = ("ADR-11", "ADR-12")     # drawn in full here: every section, table and bullet

W = 3000
S = 14

ADR11 = "docs/adr/0011-page-layout-and-colours.md"
ADR12 = "docs/adr/0012-required-checklist.md"
ADR18 = "docs/adr/0018-log-in-the-browser-console.md"
TUTOR = "docs/Lichess ACE Tutor.md"
APP = "frontend/src/app/App.tsx"
PANELS_TSX = "frontend/src/ace-panels/AcePanels.tsx"
CHECKLIST_TS = "frontend/src/ace-panels/checklist.ts"
FACTS_TS = "frontend/src/ace-panels/facts.ts"
LAYOUT_TS = "frontend/src/ace-panels/layout.ts"
PANELS_CSS = "frontend/src/ace-panels/panels.css"
STYLES_CSS = "frontend/src/app/styles.css"
THEMES_TS = "frontend/src/board/themes.ts"
THEMES_TEST = "frontend/src/board/themes.test.ts"
COLOURS_TSX = "frontend/src/board/BoardColours.tsx"
BOARD_TSX = "frontend/src/board/Board.tsx"
WHEEL_TSX = "frontend/src/board/ColourWheel.tsx"

# ---------------------------------------------------------------------------------------------- expectations
# (heading, paragraphs, bullets, rows of each table) of every section, as the files say on 2026.12.23
SHAPE_11 = (
    ("Context", 0, 3, ()),
    ("Decision", 0, 0, ()),
    ("Load and export on their own page", 0, 4, ()),
    ("Panels that resize and hide", 2, 9, (2,)),
    ("Colour by source", 0, 3, (2,)),
    ("Board colours", 1, 7, (6,)),
    ("The board stays in view", 1, 7, ()),
    ("One menu, and Settings on a page", 1, 9, ()),
    ("Consequences", 0, 8, ()),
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
# ADR 18, The page (the record is drawn whole on B6): the setting's name, and what the record says is remembered
A18_SETTING = "Show the backend's log in the browser console"
A18_REMEMBERED = ("It is off by default and remembered in the browser, like the layout. While it is off the page does "
                  "not connect.")
# ADR 19, On the page (the record is drawn whole on B7): what is and is not remembered of a bot game
A19_REMEMBERED = ("The opponent, level and side are remembered in the browser. A game in progress is not: the page "
                  "reloads to the same moves with nobody playing.")
BOT_FIELDS = (("Opponent", ("kind", "level")), ("BotChoice", ("side",)))     # frontend/src/app/bot.ts
STATUSES = {11: "Accepted", 12: "Accepted", 18: "Accepted", 22: "Accepted"}     # 18 is named here and drawn on B6
# ADR 22 (the selected piece), named here and not drawn in full: its words on the page's parts
A22_SELECT = ("A plain click on any piece, of either colour, selects it. Its square gets a blue outline. Clicking "
              "your own piece still shows its legal moves.")
A22_CLEAR = ("Clicking an empty square clears the selection. The selection belongs to a position: it is gone after a "
             "move and back when the player returns, until another game is loaded.")
A22_TUTOR = ("Nothing is selected for the player. A piece under a green tutor mark is described when the player "
             "clicks it, and the card's heading then says \"marked by the tutor\".")
A22_ROW = "A row of its own appears under the other cards. It can be hidden under **Panels**, and hiding it turns selection off."
A22_FACTS = "The facts appear at once and cost nothing. Selecting a piece leaves the other cards as they are."
A22_BUTTON = ("It is asked only by the card's own button, **Analyze this piece**, at one model request per piece. "
              "**Analyze position** and **Analyze every position** leave it out, so a click never costs a request.")
A22_COVERED = ("While a required entry is still covered, the Piece card is covered too, because its facts would give "
               "answers away.")
A22_NOT_REQUIRED = "The Piece card can't be required in the"
PLAN_STATUS_PIECE = ("Phase 18 describes the piece you click in a panel of its own; it is built, tested, and tried "
                     "in a browser and with a real model on that hosted copy.")
PIECE_TRIED = "2026.12.21"            # PLAN.md, phase 18: the day of both tries
PIECE_GROUP = "pce"
# The diagram's own titles for the nine bullets of ADR 11, "Panels that resize and hide", in the file's order
PANEL_TITLES = ("Width", "Height", "Keys and reset", "Hide", "Maximize", "A category with nothing on show",
                "Show again", "Narrow screens", "Remembered")
# The diagram's own titles for the seven bullets of ADR 11, "The board stays in view", in the file's order
VIEW = "The board stays in view"
VIEW_TITLES = ("Wide window", "Narrow window", "Order in one column", "Touch", "Board buttons", "Width",
               "Rows that can be hidden")
VIEW_ADDED = "2026-12-23"
# The diagram's own titles for the nine bullets of ADR 11, "One menu, and Settings on a page", in the file's order
MENU = "One menu, and Settings on a page"
MENU_TITLES = ("The menu", "Analyze position", "Settings: a page with tabs", "Tab: View", "Tab: Panels",
               "Tab: Checklist", "Tab: AI", "Above the panels", "What opens a tab")
MENU_ADDED = "2026-12-27"
PAGES_TS = "frontend/src/app/pages.ts"
PAGE_TABS = ("view", "panels", "checklist", "ai")       # pages.ts: the tabs of Settings, in order
PAGE_TAB_NAMES = ("View", "Panels", "Checklist", "AI")  # and what each is called
# what the record's bullets state in numbers: (bullet, the words)
VIEW_NUMBERS = ((0, "from 900 pixels wide, or 640 for a phone on its side"), (1, "at most 52% of the screen's height"),
                (1, "less than 600 pixels high"), (3, "at least 44 pixels high"), (3, "16-pixel text"),
                (5, "with no widest size"), (6, "a switch for each of three rows"))
# styles.css: the lines that set those numbers, each found once. 2.75rem of a 16px root is 44 pixels.
LAYOUT_CSS = (("the wide layout", "@media (min-width: 900px), (orientation: landscape) and (min-width: 640px) {"),
              ("the board's share of a narrow screen", "  --board: calc(min(100%, 52svh) - var(--eval));"),
              ("the height under which the board scrolls away", "  @media (min-height: 600px) {"),
              ("the root's text size", "  font: 16px/1.5 system-ui, -apple-system, \"Segoe UI\", Roboto, sans-serif;"),
              ("the smallest size of anything pressed on a touch screen", "    --tap: 2.75rem;"))
TOUCH_REM, ROOT_PX, TOUCH_PX = 2.75, 16, 44
# styles.css: under `@media (pointer: coarse)`, the fields' text is one rem, the root's size
FIELD_RULE = ("  textarea,\n  .settings-page input:not([type=\"checkbox\"], [type=\"radio\"]),\n  select,\n  .settings-page select {\n"
              "    font-size: 1rem;\n  }")
# PLAN.md: (ticked, how the item starts) for phases 7 and 8
PHASE_7 = ((True, "Marks from the player, facts and tutor"), (True, "Chat that sees and draws marks"),
           (True, "Load / Export page"), (True, "Panels that resize, maximize and hide"),
           (True, "Blue facts and green AI analysis"),
           (True, "Board colours: six pairs to choose from, and a custom pair mixed on a colour wheel with a "
                  "brightness slider, remembered by the browser. Looked at once in a browser at the starting "
                  "position, and not yet with marks drawn"))
# PLAN.md, Requirements: row 11, whole
REQ_11 = ("| 11 | Load and export on their own page; panels that resize and hide; facts in blue, AI analysis in green; "
          "a choice of board colours | [ADR 11](docs/adr/0011-page-layout-and-colours.md) | 7 |")
# ADR 11, Board colours: its one paragraph, the table's columns, and the words the diagram's own sentences rest on
BOARD_AMENDED = "Amended 2026-12-23."
BOARD_DAY = "2026.12.23"
BOARD_HEAD = ["Name", "Light squares", "Dark squares"]
BOARD_USUAL = ", the usual one"            # what the table adds to the name of the usual pair
BOARD_MENU = "A **Board colours** menu under the board, after **Flip board**, offers six pairs of square colours:"
# how each of its seven bullets starts, in the file's order: the menu, Custom, the arrow keys, what is remembered,
# what changes, how the squares are drawn, the tests
BOARD_BULLETS = ("A **Board colours** menu", "A seventh choice, **Custom**, is a pair the player mixes.",
                 "The wheel also works with the arrow keys.", "The browser remembers the choice and the custom pair",
                 "Only the squares change.", "The page draws the squares itself",
                 "Tests hold three rules for each of the six pairs:")
BOARD_RULES = ("the two squares differ in brightness by at least 2 to 1", "at least 4.5 to 1 against the dark squares",
               "than the closest is on brown (1.10 to 1)")
# the custom pair (the second, third and fourth bullets, and the end of the last)
BOARD_CUSTOM_SAID = ("It opens a colour wheel for the light squares or the dark squares: the angle is the hue, the "
                     "distance from the middle is how strong the colour is, and a slider under it is the brightness.",
                     "The colour can also be typed as `#rrggbb`.",
                     "The first custom pair starts from the colours then on the board, and the pair is kept when "
                     "another choice is made.")
BOARD_KEYS = "The wheel also works with the arrow keys. It is the page's own, with no new library."
BOARD_KEPT = ("The browser remembers the choice and the custom pair between visits, with the layout. The backend is "
              "not told.")
BOARD_FAINT = ("A custom pair is held to no rule: the menu only says so when its two colours are hard to tell apart, "
               "below 1.3 to 1.")
# ADR 11, Consequences: the bullet on the custom pair, whole
BOARD_HIDE = ("A custom pair can hide the pieces or the marks. That is the player's choice, and one click on another "
              "pair undoes it.")
# README.md, the Board colours bullet: its sentence on Custom
README_CUSTOM = ("**Custom** opens a colour wheel and a brightness slider, to mix the light and the dark squares "
                 "yourself.")
# ADR 11, Consequences, the bullet on the marks: how far they were looked at
BOARD_LOOKED = "were looked at on the six boards only at the starting position, with no mark drawn."
PHASE_8 = ((True, "Settings: before my turn, on every ply, and which entries"),
           (True, "Cards that ask a question and cover their facts until **Done**"),
           (True, "Moves, stepping forward and automatic analysis wait"))
# phase 18: the two tries are ticked (PIECE_TRIED); the last is the image's publication (2026.12.21)
PHASE_18 = ((True, "Facts about one piece, each with a kind"),
            (True, "The facts, analysis and chat requests name the selected piece's square"),
            (True, "A `piece` agent in a group of its own"),
            (True, "Chat is given the selected piece's facts"),
            (True, "The page: a click selects a piece, a Piece panel shows its facts, and the checklist covers it"),
            (True, "Try it in a browser: select pieces of both colours, hide the panel, and use the checklist: tried "
                   "by the operator on 2026.12.21 on the hosted copy running 0.4.1"),
            (True, "Try the Piece panel's analysis and a chat question about a piece with a real key: tried by the "
                   "operator on 2026.12.21 on the hosted copy running 0.4.1, who reported that all pass"),
            (True, "Publish `app-v0.4.1`, the first image with the Piece panel"))
# README.md, "Use the board and panels": how the bullets drawn here start
README_BULLETS = ("Colours show the source", "Drag the lines between and under the panels", "**Checklist** makes you",
                  "**Reference** panels are optional", "**Board colours**, under the board",
                  "**Piece:** click any piece", "The page is as wide as the window",
                  "**Load / Export** opens a page")
README_COUNT = 13     # the bullets under "Use the board and panels": eight drawn here, five not
FOLDS_TS = "frontend/src/app/folds.ts"
FOLDS = ("controls", "play", "game")      # folds.ts: the rows that fold, in the page's order
TUTOR_SETTINGS = ("Toggle: require checklist before turn", "Toggle: require checklist each ply",
                  "Toggles: choose which checklist entries are required")

# ---- the code
# every call on localStorage under frontend/src (tests left out): (file, method, argument)
STORAGE_CALLS = ((APP, "getItem", "key"), (APP, "setItem", "key"))
# the keys, sorted, with the constant that names each and the function that reads it back
STORAGE_KEYS = (("ace.board", "BOARD_KEY", "readBoardTheme"),     # the board's colours, since 2026.12.23
                ("ace.board.custom", "BOARD_CUSTOM_KEY", "readCustom"),     # the custom pair, since 2026.12.23
                ("ace.bot", "BOT_KEY", "readBot"),        # the bot opponent of ADR 19, drawn on B7
                ("ace.checklist", "CHECKLIST_KEY", "readChecklist"),
                ("ace.folded", "FOLDS_KEY", "readFolded"),      # the rows folded away, since 2026.12.27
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
          ("ref", "Reference", ("opening", "tabiya", "endgame")),
          ("pce", "Piece", ("piece",)))
CORE_LINE = 'export const CORE = GROUPS.filter((group) => group.id !== "ref" && group.id !== "pce");'
# layout.ts: what "Analyze position" asks for
ASKED_LINES = ("export const askedGroups = (layout: Layout): Group[] =>",
               '  shownGroups(layout).filter((id) => id !== "pce");')
# App.tsx: the selection is state of the page, by position, and no key holds it
SELECTION_LINE = "  const [selections, setSelections] = useState<Record<string, string | null>>({});"
PIECE_TEST = "frontend/src/ace-panels/piece.test.ts"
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
# ---- the board's colours (ADR 11, Board colours)
# themes.ts: BOARD_THEMES in order, as (id, name, light squares, dark squares); the first is USUAL_THEME
BOARD_THEMES = (("brown", "Brown", "#f0d9b5", "#b58863"), ("green", "Green", "#ecebd3", "#86a666"),
                ("blue", "Blue", "#e3e9ee", "#86a3bf"), ("purple", "Purple", "#ebe4f0", "#8c74ad"),
                ("grey", "Grey", "#e6e6e6", "#9a9a9a"), ("contrast", "High contrast", "#ffffff", "#7a7a7a"))
# themes.ts: MARK_COLOURS, what marks are drawn in (ADR 10, which C2 draws). Since 2026.12.30 the facts' and the
# tutor's go by the side of the piece on the square; `white` and `black` are AID_COLOURS's in aids.ts, read there
MARK_COLOURS = (("player", "#d96b00"), ("white", "#2f7bff"), ("black", "#d32f2f"), ("neither", "#6e6e6e"))
AIDS_TS = "frontend/src/board/aids.ts"
# the one mark on one pair that is under brown's floor, which the test and ADR 11 both name (since 2026.12.30)
MARK_EXCEPTION = ("purple", "white", "dark")
MARK_EXCEPTION_SAID = ("with one exception since 2026-12-30: the blue of White's marks on the purple board's dark "
                       "squares (1.03 to 1), which hue tells apart")
# themes.ts: how what the browser remembered becomes a theme's id
# and how the remembered pair becomes the custom theme's, or no pair
THEME_LINES = ("export function boardTheme(id: unknown, custom: Pair | null = null): BoardTheme {\n"
               '  if (id === CUSTOM && custom) return { id: CUSTOM, name: "Custom", ...custom };\n'
               "  return BOARD_THEMES.find((theme) => theme.id === id) ?? USUAL_THEME;\n}\n",
               '    const id: unknown = JSON.parse(saved ?? "null");\n'
               "    return id === CUSTOM ? CUSTOM : boardTheme(id).id;\n",
               "const HEX = /^#[0-9a-f]{6}$/;\n"
               "export const isColour = (text: unknown): text is string => "
               'typeof text === "string" && HEX.test(text);\n',
               "    return pair && isColour(pair.light) && isColour(pair.dark) "
               "? { light: pair.light, dark: pair.dark } : null;\n")
CUSTOM_ID = "custom"                 # themes.ts: CUSTOM, the id of the pair the player mixes
PAIR_FIELDS = ("light", "dark")      # themes.ts: Pair, what is remembered of it
FAINT = 1.3                          # themes.ts: FAINT; ADR 11, Board colours: "below 1.3 to 1"
# themes.test.ts: the names of its tests, in order, and the three floors ADR 11 names
THEME_TESTS = ("the usual theme is brown, and every theme has its own id and name",
               "what the browser remembered is a theme's id, or the usual one",
               "contrast is 1 for one colour and 21 for black on white",
               "the two squares of a theme can be told apart",
               "a black piece stands out on every dark square",
               "no theme hides a mark more than the brown board does, but for White's blue on purple",
               "the custom theme is the player's pair, and brown until there is one",
               "a remembered pair is used only when both are colours",
               "the wheel's colours are the usual ones",
               "a colour goes to the wheel and back unchanged")
RULE_TESTS = 6                       # the first six are of the six pairs; the rest are of the custom pair
# every test file in frontend/src/board: the wheel has none of its own. `aids.test.ts` is of the visual aids (ADR 25)
# `evaluation.test.ts` of the evaluation bars (ADR 26), and `promotion.test.ts` of the ring of promotion choices
BOARD_TEST_FILES = ("aids.test.ts", "evaluation.test.ts", "promotion.test.ts", "themes.test.ts")
# themes.test.ts, "the wheel's colours are the usual ones": what `toHex` gives round the rim, by its angle in degrees
WHEEL_HUES = ((0, "#ff0000"), (60, "#ffff00"), (120, "#00ff00"), (180, "#00ffff"), (240, "#0000ff"),
              (300, "#ff00ff"), (360, "#ff0000"))
THEME_FLOORS = ("    expect(contrast(light, dark), id).toBeGreaterThanOrEqual(2);",
                '  for (const { id, dark } of BOARD_THEMES) expect(contrast("#000000", dark), id)'
                ".toBeGreaterThanOrEqual(4.5);",
                '  expect(under).toEqual(["white on purple"]);')
SQUARES_FLOOR, PIECE_FLOOR = 2, 4.5          # ADR 11, Board colours: "at least 2 to 1", "at least 4.5 to 1"
# the three ratios this diagram computes for each pair, to two places: the two squares; a black piece (#000000) on
# the dark squares; and the mark closest in brightness to either square, with which mark and which square it is
BOARD_CONTRASTS = {"brown": (2.29, 6.67, 1.1, "player", "dark"), "green": (2.27, 7.66, 1.27, "player", "dark"),
                   "blue": (2.14, 8.0, 1.32, "player", "dark"), "purple": (3.24, 5.22, 1.03, "white", "dark"),
                   "grey": (2.25, 7.46, 1.23, "player", "dark"), "contrast": (4.29, 4.89, 1.1, "white", "dark")}
# BoardColours.tsx: the menu, its six pairs and that one is chosen at a time
MENU_LINES = ('    <Menu label="Board colours">', "        {BOARD_THEMES.map(({ id, name, light, dark }) => (",
              '            <input type="radio" name="board-colours" checked={id === theme.id} '
              "onChange={() => onChange(id)} />")
# BoardColours.tsx: the seventh radio button, where the first pair comes from, what opens under it, the field
# and the note
FAINT_NOTE = "These two colours are hard to tell apart."
CUSTOM_LINES = ("            checked={custom}\n",
                "              if (own) onChange(CUSTOM);\n              else onCustom(pair);\n",
                "          Custom\n        </label>\n      </fieldset>\n      {custom && (\n"
                '        <div className="board-custom">\n'
                '          <div role="radiogroup" aria-label="Which squares to colour">\n',
                '                {which === "light" ? "Light squares" : "Dark squares"}\n',
                '          <ColourWheel label={square === "light" ? "Light squares" : "Dark squares"} colour={mark} '
                "onChange={mix} />\n",
                '          <label className="board-hex">\n            Colour\n            <input\n'
                '              type="text"\n',
                "                if (!isColour(text)) return;\n",
                "          {contrast(theme.light, theme.dark) < FAINT && (\n"
                '            <p className="ace-menu-note" role="status">\n'
                "              " + FAINT_NOTE + "\n")
# ColourWheel.tsx: the wheel's role, focus and label; where a pointer picks; the arrow keys' steps; the shade; and
# the slider under it
WHEEL_LINES = ('        className="colour-wheel"\n        role="group"\n        tabIndex={0}\n'
               "        aria-label={`${label}: hue ${Math.round(hue)} degrees, strength "
               "${Math.round(saturation * 100)}%. Arrow keys change them.`}\n"
               '        style={{ "--wheel-shade": 1 - value } as CSSProperties}\n',
               "      hue: ((Math.atan2(x, -y) * 180) / Math.PI + 360) % 360,\n"
               "      saturation: Math.min(1, Math.hypot(x, y) / (box.width / 2)),\n",
               "    const step = { ArrowLeft: [-5, 0], ArrowRight: [5, 0], ArrowUp: [0, 0.05], ArrowDown: [0, -0.05] }"
               "[event.key];\n",
               "        onKeyDown={nudge}\n",
               '      <label className="colour-wheel-bright">\n        Brightness\n        <input\n'
               '          type="range"\n          min={0}\n          max={100}\n')
WHEEL_STEPS = (5, 0.05)              # the arrow keys: degrees of hue, and strength from 0 to 1
# styles.css: the wheel is white fading out over the hues, and the shade over it is the brightness
WHEEL_STOPS = ("#f00", "#ff0", "#0f0", "#0ff", "#00f", "#f0f", "#f00")
WHEEL_RULE = (".colour-wheel {\n  position: relative;\n  width: 11rem;\n  aspect-ratio: 1;\n  border-radius: 50%;\n"
              "  background:\n    radial-gradient(closest-side, #fff, transparent),\n"
              "    conic-gradient(" + ", ".join(WHEEL_STOPS) + ");\n")
SHADE_RULE = ('.colour-wheel::after {\n  content: "";\n  position: absolute;\n  inset: 0;\n  border-radius: 50%;\n'
              "  background: #000;\n  opacity: var(--wheel-shade, 0);\n  pointer-events: none;\n}\n")
# App.tsx: the board is given the remembered pair or the custom one, and the menu follows Flip board as the last of
# the controls; setting a custom pair also chooses it, and choosing another leaves it as it is
THEME_LINE = "  const theme = boardTheme(boardColours, ownColours);\n"
THEME_PROP = "            theme={theme}\n"
CONTROLS_END = ("                Flip board\n              </span>\n            </button>\n"
                "            <BoardColours\n              theme={theme}\n              own={ownColours}\n"
                "              onChange={setBoardColours}\n              onCustom={(pair) => {\n"
                "                setOwnColours(pair);\n                setBoardColours(CUSTOM);\n"
                "              }}\n            />\n          </div>\n")
# Board.tsx: the two properties it sets on the board
BOARD_STYLE = ('      style={{ "--board-light": props.theme.light, "--board-dark": props.theme.dark } '
               "as CSSProperties}\n")
# styles.css: the page draws the squares itself from the two colours
SQUARES_RULE = (".board cg-board {\n  background-color: var(--board-light);\n  background-image: conic-gradient(\n"
                "    var(--board-dark) 90deg,\n    var(--board-light) 0 180deg,\n    var(--board-dark) 0 270deg,\n"
                "    var(--board-light) 0\n  );\n  background-size: 25% 25%;\n}\n")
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
    pages = records.read(PAGES_TS)
    tabs = re.search(r"^export const TABS = \[([^\]]*)\] as const;$", pages, re.M)
    records.expect(f"{PAGES_TS}: the tabs of Settings", tuple(re.findall(r'"(\w+)"', tabs.group(1))) if tabs else None,
                   PAGE_TABS)
    records.expect(f"{PAGES_TS}: what the tabs are called",
                   tuple(re.findall(r'^  (\w+): "([^"]+)",$', pages, re.M)), tuple(zip(PAGE_TABS, PAGE_TAB_NAMES)))
    folds = re.search(r"^export const FOLDS = \[([^\]]*)\] as const;$", records.read(FOLDS_TS), re.M)
    records.expect(f"{FOLDS_TS}: the rows that fold", tuple(re.findall(r'"(\w+)"', folds.group(1))) if folds else None,
                   FOLDS)
    due = re.search(r"\n  const due =\n(.*?);\n", app, re.S)
    if not due or DUE_WAITS not in due.group(1) or "skipped" in due.group(1):
        raise records.RecordError(f"{APP}: `due` no longer waits for `{DUE_WAITS}` alone")
    if HELD_WAITS not in app:
        raise records.RecordError(f"{APP}: no line {HELD_WAITS!r}")
    for label, rel, src in (("Load / Export", APP, app), ("Settings", APP, app), ("Show on board", APP, app),
                            ('Analyze<span className="ace-wide"> position</span>', PANELS_TSX,
                             records.read(PANELS_TSX)),
                            ("          props.analyzeIn,", PANELS_TSX, records.read(PANELS_TSX)),
                            ('<span className="header-slot" ref={setAnalyzeSlot} hidden={!onBoardPage} />', APP, app),
                            ('<Menu name="Menu" label={<MenuIcon />} className="main-menu">', APP, app),
                            ("Analyze this piece", PANELS_TSX, records.read(PANELS_TSX)),
                            (SELECTION_LINE, APP, app),
                            ("export function ChecklistOptions(",
                             "frontend/src/ace-panels/ChecklistOptions.tsx",
                             records.read("frontend/src/ace-panels/ChecklistOptions.tsx")),
                            ("export function PanelsOptions(", "frontend/src/ace-panels/PanelsOptions.tsx",
                             records.read("frontend/src/ace-panels/PanelsOptions.tsx")),
                            ("        Analyze every position\n", "frontend/src/app/AiSettings.tsx",
                             records.read("frontend/src/app/AiSettings.tsx")),
                            ('const FILES = "#files";', PAGES_TS, records.read(PAGES_TS)),
                            ('const SETTINGS = "#settings";', PAGES_TS, records.read(PAGES_TS)),
                            (THEME_LINE, APP, app), (THEME_PROP, APP, app), (CONTROLS_END, APP, app),
                            (BOARD_STYLE, BOARD_TSX, records.read(BOARD_TSX)),
                            *((ln, COLOURS_TSX, records.read(COLOURS_TSX)) for ln in MENU_LINES + CUSTOM_LINES),
                            *((ln, WHEEL_TSX, records.read(WHEEL_TSX)) for ln in WHEEL_LINES)):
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
    if "\n".join(ASKED_LINES) + "\n" not in records.read(LAYOUT_TS):
        raise records.RecordError(f"{LAYOUT_TS}: askedGroups is no longer the shown groups other than pce")
    records.read(PIECE_TEST)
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
    page = re.search(r"^\.app \{\n(.*?)^\}", css, re.M | re.S)
    if not page or "max-width" in page.group(1):
        raise records.RecordError(f"{STYLES_CSS}: the page has a widest size again, which ADR 11 says it has not")
    for what, line in LAYOUT_CSS:
        if css.count("\n" + line + "\n") != 1:
            raise records.RecordError(f"{STYLES_CSS}: {what} is no longer the one line {line!r}")
    if css.count(FIELD_RULE) != 1:
        raise records.RecordError(f"{STYLES_CSS}: the fields' text on a touch screen is no longer one rule of 1rem")
    records.expect(f"{STYLES_CSS}: --tap on a touch screen, in pixels", TOUCH_REM * ROOT_PX, TOUCH_PX)
    ratios = {(t, th, bg): contrast(COLOURS[t][i], COLOURS[bg][i])
              for t in ("fact", "ai") for i, th in enumerate(("light", "dark")) for bg in ("card", "page")}
    records.expect("the contrast ratios computed from styles.css", ratios, CONTRASTS)
    if css.count(SQUARES_RULE) != 1:
        raise records.RecordError(f"{STYLES_CSS}: no rule {SQUARES_RULE!r}")
    records.expect(f"{STYLES_CSS}: the rules that use --board-light or --board-dark",
                   len(re.findall(r"var\(--board-(?:light|dark)\)", css)), SQUARES_RULE.count("var(--board-"))
    for rule in (WHEEL_RULE, SHADE_RULE):
        if css.count(rule) != 1:
            raise records.RecordError(f"{STYLES_CSS}: no rule {rule!r}")
    records.expect(f"{STYLES_CSS}: the places that use --wheel-shade", css.count("--wheel-shade"), 1)
    steps = re.findall(r"Arrow\w+: \[(-?[\d.]+), (-?[\d.]+)\]", WHEEL_LINES[2])
    records.expect(f"{WHEEL_TSX}: the arrow keys' steps", {abs(float(v)) for pair in steps for v in pair} - {0.0},
                   {float(v) for v in WHEEL_STEPS})
    read_themes()
    return questions


def read_themes():
    """themes.ts and its tests: the six pairs, the marks' colours, the ratios computed from them, and the custom
    pair's id, fields and threshold."""
    src = records.read(THEMES_TS)
    pair = r'\{ id: "(\w+)", name: "([^"]+)", light: "(#[0-9a-f]{6})", dark: "(#[0-9a-f]{6})" \}'
    usual = re.findall(r"^export const USUAL_THEME: BoardTheme = " + pair + ";$", src, re.M)
    m = re.search(r"^export const BOARD_THEMES: readonly BoardTheme\[\] = \[\n  USUAL_THEME,\n(.*?)\n\];$", src,
                  re.S | re.M)
    if len(usual) != 1 or not m:
        raise records.RecordError(f"{THEMES_TS}: no USUAL_THEME, or no BOARD_THEMES that starts with it")
    rest = [re.fullmatch("  " + pair + ",", ln) for ln in m.group(1).split("\n")]
    if not all(rest):
        raise records.RecordError(f"{THEMES_TS}: a line of BOARD_THEMES is not a theme")
    records.expect(f"{THEMES_TS}: BOARD_THEMES", (usual[0], *(x.groups() for x in rest)), BOARD_THEMES)
    m = re.search(r"^export const MARK_COLOURS = \{\n(.*?)^\} as const;$", src, re.M | re.S)
    aids = re.search(r"^export const AID_COLOURS = \{\n(.*?)^\} as const;", records.read(AIDS_TS), re.M | re.S)
    if not m or not aids:
        raise records.RecordError(f"{THEMES_TS}: no MARK_COLOURS, or {AIDS_TS}: no AID_COLOURS")
    aid = {f"AID_COLOURS.{k}": v for k, v in re.findall(r'^  (\w+): "(#[0-9a-f]{6})",$', aids.group(1), re.M)}
    records.expect(f"{THEMES_TS}: MARK_COLOURS, with the aids' colours read from {AIDS_TS}",
                   tuple((k, aid.get(v, v)) for k, v in re.findall(r'^  (\w+): "?([#\w.]+?)"?,$', m.group(1), re.M)),
                   MARK_COLOURS)
    for line in THEME_LINES:
        if line not in src:
            raise records.RecordError(f"{THEMES_TS}: no line {line!r}")
    records.expect(f"{THEMES_TS}: CUSTOM", re.findall(r'^export const CUSTOM = "([^"]+)";$', src, re.M), [CUSTOM_ID])
    records.expect(f"{THEMES_TS}: FAINT", re.findall(r"^export const FAINT = ([\d.]+);$", src, re.M), [str(FAINT)])
    records.expect(f"{THEMES_TS}: Pair", interface(src, THEMES_TS, "Pair"), PAIR_FIELDS)
    if CUSTOM_ID in (t[0] for t in BOARD_THEMES):
        raise records.RecordError(f"{THEMES_TS}: one of the six pairs has the custom pair's id")
    test = records.read(THEMES_TEST)
    records.expect(f"{THEMES_TEST}: its tests", tuple(re.findall(r'^test\("([^"]+)", ', test, re.M)), THEME_TESTS)
    folder = (records.ROOT / THEMES_TEST).parent
    records.expect("frontend/src/board: its test files",
                   tuple(sorted(p.name for p in folder.iterdir() if ".test." in p.name)), BOARD_TEST_FILES)
    if "FAINT" in test or FAINT_NOTE in test:
        raise records.RecordError(f"{THEMES_TEST}: it now reads FAINT or the note, which the diagram says no test does")
    hues = re.findall(r'expect\(toHex\(\{ hue: (\d+), saturation: 1, value: 1 \}\)\)\.toBe\("(#[0-9a-f]{6})"\);', test)
    records.expect(f"{THEMES_TEST}: the wheel's rim", tuple((int(a), col) for a, col in hues), WHEEL_HUES)
    records.expect(f"{STYLES_CSS}: the wheel's stops against the colours {THEMES_TEST} names",
                   tuple("#" + "".join(ch * 2 for ch in stop[1:]) for stop in WHEEL_STOPS),
                   tuple(col for _, col in WHEEL_HUES))
    records.expect(f"{THEMES_TEST}: the angles of the wheel's rim", tuple(a for a, _ in WHEEL_HUES),
                   tuple(range(0, 361, 360 // (len(WHEEL_STOPS) - 1))))
    for line in THEME_FLOORS:
        if line not in test:
            raise records.RecordError(f"{THEMES_TEST}: no line {line!r}")
    found = {}
    for tid, _, light, dark in BOARD_THEMES:
        near = min((contrast(col, sq), who, where) for who, col in MARK_COLOURS
                   for where, sq in (("light", light), ("dark", dark)))
        found[tid] = (contrast(light, dark), contrast("#000000", dark), *near)
    records.expect("the contrast ratios computed from themes.ts", found, BOARD_CONTRASTS)
    brown = BOARD_CONTRASTS[BOARD_THEMES[0][0]][2]
    for tid, (squares, piece, mark_, _, _) in BOARD_CONTRASTS.items():
        if squares < SQUARES_FLOOR or piece < PIECE_FLOOR:
            raise records.RecordError(f"{THEMES_TS}: the pair {tid!r} is under one of ADR 11's first two rules")
    # the third rule, mark by mark: only the named exception is under brown's floor
    under = tuple((tid, who, where) for tid, _, light, dark in BOARD_THEMES for who, col in MARK_COLOURS
                  for where, sq in (("light", light), ("dark", dark)) if contrast(col, sq) < brown)
    records.expect("the marks under brown's floor, computed from themes.ts", under, (MARK_EXCEPTION,))
    if f"({BOARD_CONTRASTS[MARK_EXCEPTION[0]][2]:.2f} to 1)" not in MARK_EXCEPTION_SAID:
        raise records.RecordError("ADR 11, Board colours: the exception's ratio is not the one computed here")


def to_hsv(hexa):
    """Where a `#rrggbb` colour is on the wheel: the hue in degrees, and its strength and brightness from 0 to 1.
    The diagram's own computation, by the usual formula; a grey is given the hue 0, as `toHsv` in themes.ts says."""
    r, g, b = (int(hexa[i:i + 2], 16) / 255 for i in (1, 3, 5))
    high, spread = max(r, g, b), max(r, g, b) - min(r, g, b)
    hue = 0 if not spread else ((g - b) / spread) % 6 if high == r else (b - r) / spread + 2 if high == g \
        else (r - g) / spread + 4
    return hue * 60, (spread / high if high else 0), high


def rim(deg):
    """The colour of styles.css's conic-gradient at an angle: between two of WHEEL_STOPS, mixed channel by channel."""
    span = 360 / (len(WHEEL_STOPS) - 1)
    i, t = int(deg // span), (deg % span) / span
    a, b = ([int(ch * 2, 16) for ch in stop[1:]] for stop in WHEEL_STOPS[i:i + 2])
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(a, b))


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


NUMBER = {8: "eight", 13: "thirteen"}      # the counts the README's card spells out
NUM = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱"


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
    bw = c.pill(ix + iw - 16, hy + 13, "≡ Menu", "brown", 13, anchor="end")
    mark(c, ix + iw - 16 - bw - 22, hy + 25, NUM[0])
    aw = c.pill(ix + iw - 16 - bw - 48, hy + 13, "Analyze position", "brown", 13, solid=True, anchor="end")
    mark(c, ix + iw - 16 - bw - 48 - aw - 22, hy + 25, NUM[4])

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
    # a selected piece's square: a blue outline (ADR 22, Selecting)
    c.rect(bx + 5 * sq, cy + 5 * sq, sq, sq, "blue", tint=False, rx=0, sw=3.2)
    mark(c, bx + 6 * sq, cy + 5 * sq, NUM[16], "blue")
    mark(c, bx + 8 * sq + 6, cy - 6, NUM[1])
    # the end of the controls under the board: Flip board, then the Board colours menu (ADR 11, Board colours)
    ky0 = cy + 8 * sq + 20
    kx = ix + LW - c.pill(ix + LW, ky0, "Board colours", "brown", 13, anchor="end") - 12
    kx -= c.pill(kx, ky0, "Flip board", "grey", 13, dash="4 3", anchor="end")
    mark(c, kx - 22, ky0 + 12, NUM[17])
    c.text(ix, ky0 + 16, "the other controls under the board", 12.5, "muted")
    ly = ky0 + 23 + 22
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
    # no row of buttons is above the panels: they are in the header and on the Settings page
    fy = cy + 36 + 16
    gap = 22
    cw = (rw - 36 - 2 * gap) / 3
    ch = 112
    y0 = fy + 20
    group_marks = {}
    for gid, gname, panels in GROUPS:
        opt = gid == "ref"
        pce = gid == PIECE_GROUP
        acc = "amber" if opt else "brown"
        c.text(rx + 18, y0 + 14, gname + ("  (optional: off until chosen under Panels)" if opt else
                                          "  (the piece the player clicked)" if pce else ""),
               15, acc, bold=True)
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
                c.text(x + 40, ry + 48, "only from its own button" if pce else "summary, points and lines", 12.5,
                       "green")
                c.text(x + 12, ry + 76, "FACTS", 10.5, "blue", bold=True)
                c.text(x + 62, ry + 76, "at once, each with its kind" if pce else "from rules and Stockfish", 12.5,
                       "blue")
            if pce:
                c.pill(x + cw + gap, ry + ch / 2 - 13, "Analyze this piece", "brown", 12.5)
                group_marks["piece"] = (x + cw, ry)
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
    c.region(rx, fy, rw, frame_bottom - fy, "The frame of panels: three categories of three cards, the optional Reference category, and the Piece card",
             "brown", dash=None,
             sw=1.6, size=13)
    mark(c, *group_marks["card"], NUM[9])
    mark(c, *group_marks["width"], NUM[10])
    mark(c, *group_marks["height"], NUM[11])
    mark(c, *group_marks["cat"], NUM[12])
    mark(c, *group_marks["ref"], NUM[13], "amber")
    mark(c, *group_marks["covered"], NUM[14], "red")
    mark(c, *group_marks["piece"], NUM[15], "blue")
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
    # the Settings page, opened from the same menu: one card for each tab
    sy0 = f_bottom + 26
    tabs = [("View", "the switches for three rows of the page, and **Show on board**", None),
            ("Panels", "every card by category, and **Reset layout**", NUM[5]),
            ("Checklist", "when it is required, and which entries count", NUM[6]),
            ("AI", "the provider, model and key; **Analyze every position** " + NUM[8] + "; endgame lookups; "
                   "the backend's log; **Clear saved analysis**", None)]
    records.expect("the Settings page's tabs, as drawn", tuple(t for t, _, _ in tabs), PAGE_TAB_NAMES)
    sh = max(c.card(0, 0, fcw, t, [b], draw=False, size=13, bullets=False) for t, b, _ in tabs)
    for i, (t, b, n) in enumerate(tabs):
        c.card(fx + 24 + i * (fcw + 16), sy0 + 30, fcw, t, [b], accent="red" if t == "Checklist" else "brown", h=sh,
               size=13, bullets=False, tint=False)
        if n:
            mark(c, fx + 24 + i * (fcw + 16) + fcw, sy0 + 30, n, "red" if t == "Checklist" else "brown")
    f_bottom = sy0 + 30 + sh + 22
    c.region(fx, sy0, fw, f_bottom - sy0,
             "The Settings page " + NUM[7] + ", at `#settings`, opened from the same menu: four tabs", "brown")

    # the key
    ky = f_bottom + 30
    c.text(KX, ky + 15, "Key: what the records say of each part", 16, "ink", bold=True)
    ky += 30
    rows = [
        [NUM[0], "The menu: **Settings** and **Load / Export**",
         f"\"{a11.li(MENU)[0]}\" \"{a11.li('Load and export on their own page')[0]}\" Back returns to the board; loading a game returns "
         "to the board; dropping a file on the board still works (ADR 11, Load and export on their own page)."],
        [NUM[1] + " " + NUM[3], "The board and chat",
         f"\"{a11.li('Consequences')[0]}\" (ADR 11, Consequences)."],
        {"cells": [NUM[2], "The line under the board",
                   "Shows progress, names what is left, says why a move didn't go through, and carries **Skip** "
                   "(ADR 12, What waits for it). \"Checklist: 4 of 9 done\" is ADR 12's own example."],
         "accent": "red"},
        [NUM[4], "**Analyze position**",
         f"\"{a11.li(MENU)[1]}\" (ADR 11, One menu, and Settings on a page). Disabled when every category is hidden (ADR 11, Consequences). It never waits for the checklist, though "
         "its text stays covered on unfinished cards (ADR 12, What waits for it)."],
        [NUM[5], "**Panels**",
         "A tab of Settings. Lists the cards by category, with a checkbox for each card and each whole "
         "category, and **Reset layout**. It is there even if every card is hidden (ADR 11, Show again). It was "
         "a menu above the panels (ADR 11, One menu, and Settings on a page)."],
        {"cells": [NUM[6], "**Checklist**",
                   "A tab of Settings, next to **Panels**. Holds the checklist's settings (ADR 12, When it is "
                   "required). It was a menu above the panels (ADR 11, One menu, and Settings on a page)."],
         "accent": "red"},
        [NUM[7], "**Settings**",
         f"\"{a11.li(MENU)[2]}\" (ADR 11, One menu, and Settings on a page). Another provider is chosen under "
         "**Settings** (README.md, Add an API key), on the **AI** tab. "
         f"On the same tab is the setting **{A18_SETTING}**, off by default (ADR 18, The page)."],
        [NUM[8], "**Analyze every position**",
         "On the **AI** tab of Settings (ADR 11, One menu, and Settings on a page). Does nothing with every "
         "category hidden (ADR 11, Consequences). Waits until every required entry is done "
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
        {"cells": [NUM[15], "Piece",
                   f"\"{A22_ROW}\" (ADR 22, Consequences). \"{A22_FACTS}\" (ADR 22, Facts). Its AI analysis comes "
                   "only from the card's own button, **Analyze this piece**; **Analyze position** and **Analyze every "
                   "position** leave it out (ADR 22, AI analysis). It can't be required in the checklist, and "
                   f"\"{A22_COVERED[0].lower() + A22_COVERED[1:]}\" (ADR 22, Checklist). ADR 11 and ADR 12 do not "
                   "mention it."], "accent": "blue"},
        {"cells": [NUM[16], "A selected piece",
                   f"\"{A22_SELECT}\" Clicking an empty square clears the selection. A piece under a green tutor mark "
                   "is described when the player clicks it, and the card's heading then says \"marked by the tutor\" "
                   "(ADR 22, Selecting)."], "accent": "blue"},
        [NUM[17], "**Board colours**",
         f"\"{a11.li('Board colours')[0].rstrip(':')}\", which the table under ADR 11 below lists. "
         f"\"{BOARD_BULLETS[1]}\" \"{a11.li('Board colours')[4]}\" (ADR 11, Board colours). The schematic's "
         "board is in the diagram's own colours, not a pair's."],
    ]
    kh = c.table(KX, ky, [("#", 70, {"bold": True}), ("Part", 190), ("What the record says", KW - 260)], rows,
                 size=13.5, anchor="page-key")
    return max(bottom, ky + kh)


def narrow(c, x, y, w):
    """The one-column page as a schematic: what stays, and the order under it. Returns the bottom."""
    top = y
    ix, iw = x + 44, w - 170
    yy = top + 34
    c.rect(ix, yy, iw, 34, "brown", tint=True, rx=5)
    c.text(ix + 12, yy + 22, "ACE Chess Tutor", 13, "brown", bold=True)
    yy += 34 + 12
    stay = yy
    sq = 26
    bx = ix + (iw - 8 * sq) / 2
    # what stays at the top, drawn first so that the board lies on it
    c.rect(ix - 14, stay - 10, iw + 28, 8 * sq + 66, "brown", tint=False, rx=6, sw=2, dash="7 5")
    c.rect(bx, yy, 8 * sq, 8 * sq, "brown", tint=False, rx=3, sw=1.6)
    for r in range(8):
        for f in range(8):
            if (r + f) % 2:
                c.rect(bx + f * sq, yy + r * sq, sq, sq, "brown", tint=True, rx=0, sw=0.6)
    c.label(bx + 4 * sq, yy + 4 * sq, "The board", "brown", 13)
    yy += 8 * sq + 10
    c.pill(ix + iw / 2, yy, "start · back · forward · end · draw · clear · flip · colours", "brown", 11.5, anchor="middle")
    yy += 26 + 10
    c.text(ix + iw + 26, stay + 6, "stays", 12.5, "brown", bold=True)
    yy += 24
    for lab, acc, dash in (("The move list", "grey", "4 3"), ("Chat", "brown", None),
                           ("The panels, one card under another", "brown", None)):
        c.rect(ix, yy, iw, 34, acc, tint=acc == "grey", rx=5, dash=dash)
        c.text(ix + 12, yy + 22, lab, 13, "muted" if acc == "grey" else acc, bold=acc != "grey")
        yy += 34 + 10
    c.text(ix + iw + 26, yy - 50, "scrolls", 12.5, "muted")
    c.text(ix + iw + 26, yy - 34, "under", 12.5, "muted")
    yy += 8
    c.region(x, top, w, yy - top, "A narrow window: one column", "brown")
    return yy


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


# ---------------------------------------------------------------------------------------------- board colours
def wheel(c, cx, cy, R, colour):
    """The colour wheel as styles.css draws it, with its mark at a colour, and the slider under it. Fixed colours,
    the same in both themes of this diagram. Returns the bottom."""
    hue, strength, value = to_hsv(colour)
    step = 5
    for a in range(0, 360, step):
        (x0, y0), (x1, y1) = ((cx + R * math.sin(math.radians(d)), cy - R * math.cos(math.radians(d)))
                              for d in (a, a + step))
        col = rim(a + step / 2)
        c.add(f'<path d="M {cx:.1f} {cy:.1f} L {x0:.2f} {y0:.2f} A {R} {R} 0 0 1 {x1:.2f} {y1:.2f} Z" '
              f'fill="{col}" stroke="{col}" stroke-width="0.6"/>', cy + R)
    c.add('<radialGradient id="wheel-white"><stop offset="0" stop-color="#fff"/>'
          '<stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>')
    c.add(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{R}" fill="url(#wheel-white)"/>')
    c.add(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{R}" fill="#000" opacity="{1 - value:.2f}"/>')
    c.add(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{R}" {sonly("line")} stroke-width="1.2"/>')
    mx = cx + R * strength * math.sin(math.radians(hue))
    my = cy - R * strength * math.cos(math.radians(hue))
    c.add(f'<circle cx="{mx:.1f}" cy="{my:.1f}" r="7.5" fill="none" stroke="#000" stroke-width="1"/>')
    c.add(f'<circle cx="{mx:.1f}" cy="{my:.1f}" r="6" fill="none" stroke="#fff" stroke-width="2"/>')
    # the slider: a label, then a track with its thumb at the colour's brightness
    ty = cy + R + 30
    c.text(cx - R, ty, "Brightness", 12.5, "ink")
    tx = cx - R + text_width("Brightness", 12.5) + 12
    c.line(tx, ty - 4, cx + R, ty - 4, "grey", sw=4)
    c.add(f'<circle cx="{tx + (cx + R - tx) * value:.1f}" cy="{ty - 4:.1f}" r="7" {fs("bg", "brown")} '
          'stroke-width="2"/>', ty + 6)
    return ty + 6


def board_colours(c, X0, y, WW, head, rows, lis, box):
    """ADR 11, Board colours: its table with a swatch of each pair, the wheel of the custom pair, and its bullets.
    Returns the bottom."""
    title = f"Decision: Board colours (ADR 11, amended {BOARD_DAY})"
    c.text(X0, y + 17, title, 17, "brown", bold=True)
    c.status(X0 + text_width(title, 17, True) + 20, y, "tested",
             "looked at once in a browser at the starting position; not with marks drawn")
    y += 36
    half = (WW - 60) / 2
    rx = X0 + half + 60
    yl = y + c.para(X0, y, half, lis[0], 14.5, "ink") + 8
    yl += c.table(X0, yl, [(head[0], half - 560, {"bold": True}), (head[1], 280), (head[2], 280)], rows, size=S,
                  anchor="board-colours") + 16
    # a swatch of each pair: two ranks of eight squares, the top left one light, as a8 is. Fixed colours, the same
    # in both themes of this diagram
    gap, n = 14, len(BOARD_THEMES)
    tw = (half - (n - 1) * gap) / n
    sq = int(tw / 8)
    for i, (tid, name, light, dark) in enumerate(BOARD_THEMES):
        sx = X0 + i * (tw + gap)
        c.add(f'<rect x="{sx:.1f}" y="{yl:.1f}" width="{8 * sq}" height="{2 * sq}" fill="{light}"/>', yl + 2 * sq)
        for r in range(2):
            for f in range(8):
                if (r + f) % 2:
                    c.add(f'<rect x="{sx + f * sq:.1f}" y="{yl + r * sq:.1f}" width="{sq}" height="{sq}" '
                          f'fill="{dark}"/>')
        c.add(f'<rect x="{sx:.1f}" y="{yl:.1f}" width="{8 * sq}" height="{2 * sq}" fill="none" stroke="{dark}" '
              'stroke-width="1.2"/>')
        c.text(sx, yl + 2 * sq + 22, name, 14, "ink", bold=True)
        c.text(sx, yl + 2 * sq + 41, f"`{light}` `{dark}`", 12, "muted")
        c.text(sx, yl + 2 * sq + 59, f"squares {BOARD_CONTRASTS[tid][0]:.2f} to 1", 12.5, "muted")
    yl += 2 * sq + 59 + 14
    yl += c.para(X0, yl, half,
                 "The swatches are the six pairs of `BOARD_THEMES` in `themes.ts`, which are the table's, value for "
                 "value; the ratio under each is the diagram's own computation, by the guideline's formula. They are "
                 "squares only: the diagram draws no pieces or marks on them and ran no browser.", 13, "muted") + 22
    # the seventh choice: the wheel, drawn from the two rules of styles.css, with what the code says of it beside it
    c.text(X0, yl + 15, "The seventh choice, **Custom**: the colour wheel and its slider, as the code makes them",
           15, "brown", bold=True)
    yl += 32
    R = 92
    usual = BOARD_THEMES[0]
    hue, strength, value = to_hsv(usual[2])
    wb = wheel(c, X0 + R + 2, yl + R + 2, R, usual[2])
    wx = X0 + 2 * R + 44
    stops = ", ".join(f"`{stop}`" for stop in WHEEL_STOPS)
    wc = yl + c.card(wx, yl, X0 + half - wx, "", [
        f"**Hues round the rim, white in the middle**: `styles.css` gives `.colour-wheel` a `radial-gradient` from "
        f"`#fff` to nothing over a `conic-gradient` of {stops}. The drawing is made from those stops, which are the "
        f"colours `themes.test.ts` expects of `toHex` every {WHEEL_HUES[1][0]} degrees.",
        "**The shade over it is the brightness**: `.colour-wheel::after` is black at the opacity `--wheel-shade`, "
        "which `ColourWheel.tsx` sets to 1 less the brightness.",
        f"**Under it, the slider**: an input of the type `range`, from 0 to 100, labelled \"Brightness\".",
        f"**The mark** is drawn where {usual[1].lower()}'s light squares, `{usual[2]}`, are: hue {hue:.0f} degrees, "
        f"strength {strength * 100:.0f}%, brightness {value * 100:.0f}%, the diagram's own computation. The page's "
        "label for the wheel reads the hue in degrees and the strength in per cent.",
        f"**Keys**: the wheel has `role=\"group\"` and can take the focus. Left and right turn the hue by "
        f"{WHEEL_STEPS[0]} degrees; up and down change the strength by {WHEEL_STEPS[1] * 100:.0f}%.",
        f"**Round it**, in `BoardColours.tsx`: \"Light squares\" or \"Dark squares\" above, a field \"Colour\" for "
        f"`#rrggbb` under, and, while the two colours are below {FAINT} to 1, the note \"{FAINT_NOTE}\"",
    ], accent="brown", size=13)
    yl = max(wb, wc) + 12
    yl += c.para(X0, yl, half,
                 "A drawing from the style sheet, not a picture of the page: the diagram ran no browser, and no record "
                 "says the wheel was tried in one.", 13, "muted")
    yr = y + c.card(rx, y, half, "", lis[1:], accent="brown", size=S) + 14
    custom_tests = THEME_TESTS[RULE_TESTS:]
    yr += c.card(rx, yr, half, "How far it was checked", [
        "**Built**: PLAN.md's phase 7 ticks it, and requirement 11 now ends \"a choice of board colours\".",
        f"**Tested, the six pairs**: `themes.test.ts` has {len(THEME_TESTS)} tests. The first {RULE_TESTS} are of "
        "the six pairs, three of them the three rules of the bullet above. The diagram ran no test; it computes the "
        "same ratios, which the last table of this diagram lists.",
        f"**Tested, the custom pair's arithmetic**: the other {len(custom_tests)} tests are named \""
        + "\", \"".join(custom_tests[:-1]) + f"\" and \"{custom_tests[-1]}\". They are read by name, not run.",
        "**Not tested, the wheel itself**: `themes.test.ts` is the only test file of the colours in "
        "`frontend/src/board`, so `ColourWheel.tsx` and `BoardColours.tsx` have none beside them, and it names "
        "neither `FAINT` nor the note. "
        f"ADR 11's bullet on the tests speaks of the six pairs, and says \"{BOARD_FAINT.split(':')[0]}\".",
        f"**Looked at, once**: \"{box}\" (PLAN.md, phase 7). The box names the custom pair and does not say whether "
        "that look took it in; no record says the wheel was tried in a browser.",
        f"**Not looked at with marks drawn**: the marks \"{BOARD_LOOKED}\" (ADR 11, Consequences). And "
        f"\"{BOARD_HIDE.split('. ')[0]}.\" (ADR 11, Consequences).",
    ], accent="teal", size=S, status="tested")
    return max(yl, yr)


# ---------------------------------------------------------------------------------------------- the diagram
def build():
    adrs = {a["n"]: a for a in records.adrs()}
    for n, st in STATUSES.items():
        records.expect(f"{adrs[n]['file']}: its status", adrs[n]["status"], st)
    a11, a12 = Record(ADR11, SHAPE_11), Record(ADR12, SHAPE_12)
    t18 = records.read(ADR18)
    if f"- **The setting:** **{A18_SETTING}**, under **Settings**. {A18_REMEMBERED}" not in t18.split("\n"):
        raise records.RecordError(f"{ADR18}, The page: the bullet on the setting is no longer as the diagram holds it")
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
    t22 = records.read("docs/adr/0022-describe-the-selected-piece.md")
    for said in (A22_SELECT, A22_CLEAR, A22_TUTOR, A22_ROW, A22_FACTS, A22_BUTTON, A22_COVERED, A22_NOT_REQUIRED):
        if said not in t22:
            raise records.RecordError(f"ADR 22: no longer says {said!r}")
    if PLAN_STATUS_PIECE not in records.read("PLAN.md"):
        raise records.RecordError(f"PLAN.md, Status: no longer says {PLAN_STATUS_PIECE!r}")
    p18, done18 = phase(18, "The selected piece")
    records.expect("PLAN.md, phase 18",
                   tuple((t, next((s for _, s in PHASE_18 if x.startswith(s)), x)) for t, x in p18), PHASE_18)
    p7, done7 = phase(7, "Board marks and page layout")
    p8, done8 = phase(8, "Required checklist")
    records.expect("PLAN.md, phase 7", tuple((t, next((s for _, s in PHASE_7 if x.startswith(s)), x)) for t, x in p7),
                   PHASE_7)
    records.expect("PLAN.md, phase 8", tuple((t, next((s for _, s in PHASE_8 if x.startswith(s)), x)) for t, x in p8),
                   PHASE_8)
    records.expect("PLAN.md, phase 7: its last item, whole", p7[-1], PHASE_7[-1])
    if REQ_11 not in records.read("PLAN.md").split("\n"):
        raise records.RecordError(f"PLAN.md, Requirements: no row {REQ_11!r}")
    readme = bullets_under("README.md", "## Use the board and panels")
    records.expect("README.md, Use the board and panels: its bullets", len(readme), README_COUNT)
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
    records.expect("the last of GROUPS is the piece's", GROUPS[-1][0], PIECE_GROUP)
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
    view = a11.li(VIEW)
    records.expect("ADR 11, The board stays in view: one title for each bullet", len(view), len(VIEW_TITLES))
    for i, words in VIEW_NUMBERS:
        if words not in view[i]:
            raise records.RecordError(f"ADR 11, {VIEW}, bullet {i + 1}: no longer says {words!r}")
    records.expect("ADR 11, One menu, and Settings on a page: one title for each bullet", len(a11.li(MENU)),
                   len(MENU_TITLES))
    if not a11.p(MENU)[0].startswith(f"**Added {MENU_ADDED}**"):
        raise records.RecordError(f"ADR 11, {MENU}: no longer starts 'Added {MENU_ADDED}'")
    if not a11.p(VIEW)[0].startswith(f"**Added {VIEW_ADDED}**"):
        raise records.RecordError(f"ADR 11, {VIEW}: no longer starts 'Added {VIEW_ADDED}'")
    lowest = min(CONTRASTS.values())
    if lowest < CONTRAST_FLOOR:
        raise records.RecordError(f"the lowest contrast computed is {lowest}, under ADR 11's {CONTRAST_FLOOR}")
    if f"at least {CONTRAST_FLOOR} to 1" not in a11.li("Colour by source")[2]:
        raise records.RecordError("ADR 11, Colour by source: no 'at least 5.8 to 1'")
    # ADR 11, Board colours, against themes.ts and the diagram's own sentences
    records.expect("ADR 11, Board colours: its paragraph", a11.p("Board colours"), [BOARD_AMENDED])
    bhead, brows = a11.table("Board colours")
    blis = a11.li("Board colours")
    records.expect("ADR 11, Board colours: the columns", bhead, BOARD_HEAD)
    records.expect("ADR 11's six pairs against BOARD_THEMES in themes.ts", tuple(tuple(r) for r in brows),
                   tuple((name + (BOARD_USUAL if i == 0 else ""), f"`{light}`", f"`{dark}`")
                         for i, (_, name, light, dark) in enumerate(BOARD_THEMES)))
    records.expect("ADR 11, Board colours: how its bullets start",
                   tuple(next((s for s in BOARD_BULLETS if b.startswith(s)), b) for b in blis), BOARD_BULLETS)
    b_menu, b_custom, b_keys, b_kept, b_only, b_draws, b_tests = blis
    records.expect("ADR 11, Board colours: its first bullet", b_menu, BOARD_MENU)
    records.expect("ADR 11, Board colours: the bullet on the custom pair", b_custom, " ".join((BOARD_BULLETS[1],
                                                                                              *BOARD_CUSTOM_SAID)))
    records.expect("ADR 11, Board colours: the bullet on the arrow keys", b_keys, BOARD_KEYS)
    records.expect("ADR 11, Board colours: the bullet on what is remembered", b_kept, BOARD_KEPT)
    for said in BOARD_RULES:
        if said not in b_tests:
            raise records.RecordError(f"ADR 11, Board colours: the bullet on the tests no longer says {said!r}")
    if not b_tests.endswith(" " + BOARD_FAINT) or f"below {FAINT} to 1" not in BOARD_FAINT:
        raise records.RecordError(f"ADR 11, Board colours: the bullet on the tests no longer ends {BOARD_FAINT!r}, "
                                  f"or that no longer holds {FAINT}")
    if FAINT_NOTE.rstrip(".").split(" are ")[1] not in BOARD_FAINT:
        raise records.RecordError("ADR 11, Board colours: the record and the menu's note no longer share their words")
    if sum(b == BOARD_HIDE for b in a11.li("Consequences")) != 1:
        raise records.RecordError(f"ADR 11, Consequences: no one bullet {BOARD_HIDE!r}")
    for said, floor in zip(BOARD_RULES, (f"{SQUARES_FLOOR} to 1", f"{PIECE_FLOOR} to 1",
                                         f"{BOARD_CONTRASTS['brown'][2]:.2f} to 1")):
        if floor not in said:
            raise records.RecordError(f"ADR 11, Board colours: {said!r} does not hold {floor!r}")
    if MARK_EXCEPTION_SAID not in a11.li("Board colours")[-1]:
        raise records.RecordError(f"ADR 11, Board colours: the tests' bullet no longer says {MARK_EXCEPTION_SAID!r}")
    if sum(b.endswith(BOARD_LOOKED) for b in a11.li("Consequences")) != 1:
        raise records.RecordError(f"ADR 11, Consequences: no one bullet ends {BOARD_LOOKED!r}")
    names = ", ".join(n.lower() for _, n, _, _ in BOARD_THEMES[:-2]) + f", {BOARD_THEMES[-2][1].lower()} or " \
        + BOARD_THEMES[-1][1].lower()
    if f"changes the colours of the squares: {names}." not in drawn[4]:
        raise records.RecordError("README.md, Use the board and panels: the Board colours bullet no longer names "
                                  f"{names!r}")
    if f"{names}. {README_CUSTOM} The browser remembers your choice." not in drawn[4]:
        raise records.RecordError(f"README.md, Use the board and panels: no {README_CUSTOM!r} after the six names")

    c = Canvas(ID, "The page: panels, layout and the required checklist",
               "How the page is laid out, what the player can resize, hide, maximize and restore, how text is "
               "coloured by its source, and what the browser remembers (ADR 11); and how the required checklist "
               "covers a card until **Done** and holds the board until every required entry is done (ADR 12). Both "
               "records are drawn in full, in their own words. **The checklist is off until the player turns it on, "
               "and a covered card is the player's own study aid: the app doesn't judge the answer.** A setting, off "
               "by default, prints the backend's log in the browser's developer console (ADR 18, drawn on B6). A "
               "**Piece** card in a row of its own describes the piece the player clicks (ADR 22): built, tested, "
               "and tried in a browser and with a real key on the hosted copy on " + PIECE_TRIED
               + " (PLAN.md, phase 18). A **Board colours** menu under the board offers six pairs of square colours, "
               "and a seventh choice, **Custom**, mixed on a colour wheel with a brightness slider "
               "(ADR 11, amended " + BOARD_DAY + "): built, tested, and looked at once in a browser at the starting "
               "position, not yet with marks drawn (PLAN.md, phase 7). The custom pair is held to no rule, and no "
               "record says the wheel was tried.",
               W, "docs/adr/0011-page-layout-and-colours.md and docs/adr/0012-required-checklist.md (every section, "
               "bullet and table); ADR 14, Decision and Endgame (the Reference category; the remembered answer); "
               "ADR 18, The page (the setting's bullet); ADR 19, On the page (one sentence); ADR 22, Selecting, Facts, "
               "AI analysis, Checklist and Consequences (the Piece card and the selection); "
               "PLAN.md, Requirements (row 11), Status and phases 7, 8 and 18; README.md, Add an API key and Use the "
               "board and panels; "
               "docs/Lichess ACE Tutor.md, Checklist Settings; read as a check: frontend/src/app/App.tsx and "
               "styles.css, frontend/src/ace-panels/checklist.ts, facts.ts, layout.ts, panels.css, AcePanels.tsx, "
               "ChecklistOptions.tsx and PanelsOptions.tsx; frontend/src/app/pages.ts, AiSettings.tsx and bot.ts; frontend/src/board/themes.ts, "
               "themes.test.ts, BoardColours.tsx, ColourWheel.tsx and Board.tsx")
    X0, X1 = c.x0, c.x1
    WW = X1 - X0
    y = c.y

    # ---- status strip
    y = status_strip(c, X0, X1, y, [
        ("ADR 11", adrs[11]["status"].lower(), adrs[11]["date"].replace("-", ".")),
        ("ADR 12", adrs[12]["status"].lower(), adrs[12]["date"].replace("-", ".")),
        ("PLAN.md, phase 7: the page layout", "built", f"{sum(t for t, _ in p7)} of {len(p7)} items ticked"),
        ("PLAN.md, phase 8: the required checklist", "built", f"{sum(t for t, _ in p8)} of {len(p8)} items ticked"),
        ("Board colours (ADR 11, amended " + BOARD_DAY + ")", "tested",
         "looked at once at the starting position, not with marks drawn"),
        ("Reference category (ADR 14)", "optional", "off until chosen"),
        ("ADR 22", adrs[22]["status"].lower(), adrs[22]["date"].replace("-", ".")),
        ("PLAN.md, phase 18: the Piece card", "built", f"{sum(t for t, _ in p18)} of {len(p18)} items ticked"),
        ("The Piece card, in a browser and with a real key (PLAN.md, phase 18)", "tried", PIECE_TRIED),
    ])
    y += c.para(X0, y, WW,
                "**Accepted means decided; built is what PLAN.md ticks.** Neither record needs a model: ADR 12 "
                "\"all happens in the page\", with no new model requests, policies or backend changes. No record "
                "says the page's layout or checklist were tested or tried, apart from PLAN.md's Testing line "
                "\"Browser: panels, highlights, chat and the automatic toggle\" and phase 18's try, which used the "
                "checklist; the rules have test files beside "
                "them (`layout.test.ts`, `checklist.test.ts`), which is the diagram's own reading of the folder. "
                "The board's colours are the exception: ADR 11 says what their tests hold, `themes.test.ts` has "
                "tests of those rules, and PLAN.md's phase 7 says how far they were looked at: \"" + p7[-1][1]
                + "\". A custom pair is held to no rule, and the tests of it are of its remembered form and the "
                "wheel's colour arithmetic; the wheel itself has no test beside it. "
                "The Piece card and selecting a piece (ADR 22) are, in PLAN.md's Status, \"built, tested, and tried "
                "in a browser and with a real model on that hosted copy\": phase 18 ticks both tries, \""
                + p18[5][1] + "\" and \"" + p18[6][1] + "\" (" + linked(poster_link("B9"), "B9") + " draws that "
                "copy), and `piece.test.ts` is beside the rule that selects. "
                "The diagram ran no browser and no backend. The setting that shows the backend's log in the "
                "browser's console (ADR 18) is drawn, with what was tested and tried of it, on "
                + linked(poster_link("B6"), "B6") + ".",
                14.5, "muted") + 30

    # ---- picture 1
    y = band(c, X0, y, "Picture 1. The page, as a schematic (ADR 11; the checklist's parts from ADR 12; the "
                       "Piece card from ADR 22)")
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
                "unfinished cards. The Piece card is not one of the nine and can't be required; while a required "
                "entry is still covered, the Piece card is covered too, because its facts would give answers away "
                "(ADR 22, Checklist).", 14, "muted") + 44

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
    y = board_colours(c, X0, y, WW, bhead, brows, blis, p7[-1][1]) + 34
    # the part added later: its seven bullets, and the one-column page as a schematic
    y = sub(c, X0, y, f"Decision: {VIEW} (ADR 11; added {VIEW_ADDED.replace('-', '.')})", "brown")
    c.status(X0 + text_width(f"Decision: {VIEW} (ADR 11; added {VIEW_ADDED.replace('-', '.')})", 17, True) + 20,
             y - 34, "built")
    y += c.para(X0, y, WW, a11.p(VIEW)[0] + " The record does not say this layout was tested or tried. The diagram "
                "ran no browser.", 14.5, "ink") + 16
    NW = 520                       # the schematic's column
    vw = WW - NW - 60
    h1 = row_cards(c, X0, y, vw, G, [(t, [b], "brown", {"bullets": False})
                                     for t, b in zip(VIEW_TITLES[:3], view[:3])])
    h2 = row_cards(c, X0, y + h1 + 20, vw, G, [(t, [b], "brown", {"bullets": False})
                                               for t, b in zip(VIEW_TITLES[3:5], view[3:5])])
    h2 += 20 + row_cards(c, X0, y + h1 + 20 + h2 + 20, vw, G, [(t, [b], "brown", {"bullets": False})
                                                             for t, b in zip(VIEW_TITLES[5:], view[5:])])
    y = max(y + h1 + 20 + h2, narrow(c, X0 + vw + 60, y, NW)) + 34
    # the part added on 2026.12.27: its nine bullets, three to a row
    menu = a11.li(MENU)
    y = sub(c, X0, y, f"Decision: {MENU} (ADR 11; added {MENU_ADDED.replace('-', '.')})", "brown")
    c.status(X0 + text_width(f"Decision: {MENU} (ADR 11; added {MENU_ADDED.replace('-', '.')})", 17, True) + 20,
             y - 34, "built")
    y += c.para(X0, y, WW, a11.p(MENU)[0] + " The record does not say this was tested or tried. The diagram ran no "
                "browser.", 14.5, "ink") + 16
    for i in range(0, len(menu), 3):
        y += row_cards(c, X0, y, WW, G, [(t, [b], "brown", {"bullets": False})
                                         for t, b in zip(MENU_TITLES[i:i + 3], menu[i:i + 3])]) + 20
    y += 14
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
    yr = y + c.card(rxx, y, rww, "The Checklist tab and its defaults",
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

    # ================================================================================== drawn elsewhere
    y += c.card(X0, y, WW, "The backend's log in the browser's console (ADR 18): " + linked(poster_link("B6"), "B6"), [
        f"Under **Settings** is the setting **{A18_SETTING}**, off by default (ADR 18, The page). What the page "
        "remembers of it is in the table below.",
        "The record was drawn in full here until 2026.12.17. The stream, its kept lines, readers and dropped lines, "
        "the console method for each level and what the page prints of its own are now on "
        + linked(poster_link("B6"), "B6") + ", with ADR 17 and ADR 18 in full.",
    ], accent="teal", size=S, status=adrs[18]["status"].lower()) + 50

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
        {"cells": ["The board's colours", "[[brown|Remembered]]",
                   f"\"{b_kept}\" (ADR 11, Board colours).",
                   "`ace.board`", "The id of the choice: " + ", ".join(f"`{t[0]}`" for t in BOARD_THEMES) +
                   f" or `{CUSTOM_ID}`. Anything else, or nothing yet, gives `{BOARD_THEMES[0][0]}`."],
         "accent": "brown"},
        {"cells": ["The custom pair", "[[brown|Remembered]]",
                   f"The same sentence, and \"{BOARD_CUSTOM_SAID[2]}\" (ADR 11, Board colours).",
                   "`ace.board.custom`", "`Pair`: " + ", ".join(f"`{f}`" for f in PAIR_FIELDS) + ", used only when "
                   "both are `#rrggbb` in lower case. Anything else, or nothing yet, is no pair."],
         "accent": "brown"},
        {"cells": ["The rows folded away", "[[brown|Remembered]]",
                   f"\"{view[6].rsplit('. ', 1)[1]}\" (ADR 11, The board stays in view).",
                   "`ace.folded`", "A list of the folded rows' names: " + ", ".join(f"`{f}`" for f in FOLDS) +
                   ". Anything else, or nothing yet, folds nothing."], "accent": "brown"},
        {"cells": ["The answer about endgame lookups on Lichess", "[[amber|Remembered]]",
                   "\"The first lookup asks for permission, and the answer is remembered.\" (ADR 14, Endgame). "
                   "**Neither ADR 11 nor ADR 12 lists it**: it came with the optional cards.",
                   "`ace.tablebase`", "`\"allow\"`, `\"refuse\"` or nothing yet"], "accent": "amber"},
        {"cells": ["Whether the backend's log is shown in the browser's console", "[[brown|Remembered]]",
                   f"\"{A18_REMEMBERED}\" (ADR 18, The page).",
                   "`ace.log`", "`true` or `false`; anything else, or nothing yet, is off"], "accent": "brown"},
        {"cells": ["The bot opponent, its level and the side taken", "[[amber|Remembered]]",
                   f"\"{A19_REMEMBERED}\" (ADR 19, On the page). **ADRs 11, 12 and 18 do not list it**: it came "
                   "with the bot opponents, which B7 draws.",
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
        ["Which piece is selected", "[[red|Not remembered]]",
         f"\"{A22_CLEAR.split('. ', 1)[1]}\" (ADR 22, Selecting). The record names no setting or key for it.", "—",
         "`selections`, by position, kept in the page only"],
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
        ("PLAN.md, phase 18: The selected piece",
         [("[[blue|ticked]] " if t else "[[red|open]] ") + x for t, x in p18] + [done18], "blue",
         {"status": "tried", "status_extra": PIECE_TRIED + ", in a browser and with a real key, on the hosted copy"}),
        (f"README.md, Use the board and panels: {NUMBER[len(drawn)]} of its {NUMBER[len(readme)]} bullets", drawn,
         "brown", {}),
    ], widths=[(WW - 3 * G) * 0.18, (WW - 3 * G) * 0.18, (WW - 3 * G) * 0.26, (WW - 3 * G) * 0.38]) + 16
    y += c.para(X0, y, WW,
                "Phase 7's first two items (the marks, and chat that sees and draws them) belong to ADR 10 and are "
                "not drawn here. Phase 18's facts, agent and chat items belong to the backend, which B3 draws. The README's "
                "other five bullets are about drawing, the visual aids, the evaluation bars (ADR 26), pointing at a "
                "fact and the "
                f"**Open in ACE** bookmark ({len(readme)} bullets in all).", 14, "muted") + 44

    # ================================================================================== the code, read as a check
    y = band(c, X0, y, "The code, read at build time as a check on the records (the diagram's own reading)")
    core = ", ".join(title_of(p) for g in GROUPS[:3] for p in g[2])
    code_rows = [
        ["Panel groups", "`facts.ts`: `GROUPS`, `CORE`, `OPTIONAL`",
         "; ".join(f"`{gid}` {name}: {', '.join(title_of(p) for p in ps)}" for gid, name, ps in GROUPS) +
         ". `CORE` is the groups other than `ref` and `pce`; `OPTIONAL` is the panels of `ref`. In `layout.ts`, "
         "`askedGroups` is the shown groups other than `pce`.",
         "Nine cards in three categories (ADR 11, Show again); a fourth, Reference, with three cards (ADR 14); a "
         "Piece card in a row of its own, which **Analyze position** leaves out (ADR 22).",
         "[[blue|Agrees]]. ADR 11 itself still says the **Panels** tab \"lists all nine cards\": with ADR 14 "
         "it lists twelve, and ADR 22 says the Piece card can be hidden under **Panels** too."],
        ["The checklist's entries", "`checklist.ts`: `ENTRIES`, `OFF`",
         f"`ENTRIES` is the panels of `CORE`, in order: {core}. `OFF` has both requirements off, side white, every "
         "entry required.",
         "\"A checkbox for each of the nine, all on to begin with\"; \"Both requirements are off by default\" "
         "(ADR 12, When it is required).", "[[blue|Agrees]]. Only the nine can be required, never a Reference "
         "card (ADR 14) or the Piece card (ADR 22, Checklist)."],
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
         "The layout, the folded rows, the board's colours and the custom pair (ADR 11); the checklist's settings (ADR 12); the log "
         "setting (ADR 18).",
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
        ["The board's colours", "`themes.ts`: `USUAL_THEME`, `BOARD_THEMES`; `BoardColours.tsx`; `App.tsx`",
         "; ".join(f"`{tid}` {name}: `{light}`, `{dark}`" for tid, name, light, dark in BOARD_THEMES) +
         ". The first is `USUAL_THEME`. `BoardColours.tsx` is a menu labelled \"Board colours\" with one radio "
         "button for each and a seventh, \"Custom\"; `App.tsx` puts it last in the controls under the board, "
         "after **Flip board**, and remembers the id under `ace.board`.",
         "ADR 11, Board colours: the menu \"under the board, after **Flip board**\", and the table's six pairs, "
         "\"Brown, the usual one\" first. README.md: \"brown, green, blue, purple, grey or high contrast\".",
         "[[blue|Agrees]], name for name and value for value."],
        ["How the squares are drawn", "`Board.tsx`; `styles.css`: `.board cg-board`",
         "`Board.tsx` sets `--board-light` and `--board-dark` on the board from the pair. One rule of `styles.css` "
         "draws the squares from the two with a `conic-gradient`, a tile of two squares by two.",
         f"\"{b_draws}\" \"{b_only.split('. ')[0]}.\" (ADR 11, Board colours).",
         "[[blue|Agrees]] that the page draws the squares from the two colours. [[amber|Not read here]]: the board "
         "library's own style sheet, so that brown is its pair is the record's word; and what stays as it is, "
         "which nothing here looks at."],
        ["The board's contrast", "`themes.ts`; `themes.test.ts`",
         "Computed here for each pair, as the two squares, a black piece on the dark squares, and the closest mark: "
         + "; ".join(f"{name.lower()} {BOARD_CONTRASTS[tid][0]:.2f}, {BOARD_CONTRASTS[tid][1]:.2f}, "
                     f"{BOARD_CONTRASTS[tid][2]:.2f}" for tid, name, _, _ in BOARD_THEMES) +
         ". The closest mark is the player's orange on the dark squares, except on purple and high contrast, where "
         "it is the blue of White's marks (since 2026.12.30, when the facts' and the tutor's marks took the visual "
         f"aids' colours). `themes.test.ts` has {len(THEME_TESTS)} tests, {RULE_TESTS} of them of the six pairs, with "
         "the floors 2, 4.5 and brown's own, and the one mark it names as under the last.",
         f"\"{b_tests[:-len(BOARD_FAINT) - 1]}\" (ADR 11, Board colours).",
         f"[[blue|Agrees]]: the lowest are {min(v[0] for v in BOARD_CONTRASTS.values()):.2f} (blue), "
         f"{min(v[1] for v in BOARD_CONTRASTS.values()):.2f} (high contrast) and "
         f"{BOARD_CONTRASTS['brown'][2]:.2f} (brown), but for the exception both name: "
         f"{BOARD_CONTRASTS[MARK_EXCEPTION[0]][2]:.2f} for White's blue on purple's dark squares, and no other mark "
         "on any pair is under brown's. The tests are read by name, not run."],
        ["The custom pair", "`themes.ts`: `CUSTOM`, `Pair`, `boardTheme`, `readCustom`; `App.tsx`; `BoardColours.tsx`",
         f"`CUSTOM` is `{CUSTOM_ID}`. `boardTheme` gives the player's pair under the name \"Custom\" when the id is "
         f"`{CUSTOM_ID}` and there is a pair, and otherwise one of the six or the usual one. `readCustom` uses what "
         "was remembered only when " + " and ".join(f"`{f}`" for f in PAIR_FIELDS) + " are both `#rrggbb` in lower "
         "case. `App.tsx` remembers the pair under `ace.board.custom`; setting a pair also chooses it, and choosing "
         "another pair leaves it as it is. In `BoardColours.tsx`, choosing \"Custom\" with no pair yet sets the pair "
         "then on the board, and a typed colour is used only once it is `#rrggbb`.",
         f"\"{BOARD_BULLETS[1]}\" \"{BOARD_CUSTOM_SAID[1]}\" \"{BOARD_CUSTOM_SAID[2]}\" \"{b_kept}\" (ADR 11, "
         f"Board colours). README.md: \"{README_CUSTOM}\"",
         "[[blue|Agrees]]. That the backend is not told is the record's word: [[amber|not read here]]."],
        ["The colour wheel", "`ColourWheel.tsx`; `styles.css`: `.colour-wheel`, `.colour-wheel::after`",
         "A pointer sets the hue to the angle from the top, clockwise, and the strength to the distance from the "
         "middle over the wheel's half width, at most 1. The wheel has `role=\"group\"` and `tabIndex={0}`; the arrow "
         f"keys turn the hue by {WHEEL_STEPS[0]} degrees and change the strength by {WHEEL_STEPS[1]}. Under it is a "
         "`range` input labelled \"Brightness\", from 0 to 100. `styles.css` draws the wheel as white fading out over "
         "a `conic-gradient` of the hues, with a black shade over it at 1 less the brightness.",
         f"\"{BOARD_CUSTOM_SAID[0]}\" \"{b_keys}\" (ADR 11, Board colours).",
         "[[blue|Agrees]]. [[amber|Not read here]]: `package.json`, so that there is no new library is the record's "
         "word. `ColourWheel.tsx` has no test file beside it."],
        ["A custom pair that is hard to see", "`themes.ts`: `FAINT`; `BoardColours.tsx`",
         f"`FAINT` is {FAINT}. While \"Custom\" is chosen and the contrast of its two colours is below `FAINT`, "
         f"`BoardColours.tsx` shows \"{FAINT_NOTE}\" with `role=\"status\"`. Nothing stops the pair being used.",
         f"\"{BOARD_FAINT}\" (ADR 11, Board colours). \"{BOARD_HIDE}\" (ADR 11, Consequences).",
         f"[[blue|Agrees]]: {FAINT} in both. No test in `themes.test.ts` names `FAINT` or the note."],
        ["The layout", "`styles.css`: its `@media` lines, `--board`, `--tap`",
         "Two columns from 900px wide, or from 640px in landscape. In one column the board is `min(100%, 52svh)`, less the evaluation bars' width when they show (ADR 26), "
         "and stays at the top only from 600px high. On a touch screen `--tap` is "
         f"{TOUCH_REM}rem of a {ROOT_PX}px root, {TOUCH_PX} pixels, and the fields' text is 1rem.",
         "\"from 900 pixels wide, or 640 for a phone on its side\"; \"at most 52% of the screen's height\"; \"less "
         "than 600 pixels high\"; \"at least 44 pixels high\"; \"16-pixel text\" (ADR 11, The board stays in view).",
         "[[blue|Agrees]], number for number. Which buttons take `--tap` is not read."],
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

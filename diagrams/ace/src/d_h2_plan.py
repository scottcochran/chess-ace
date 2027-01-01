"""H2 — The plan: twenty-one phases, what is built, what is untested.

Draws PLAN.md whole: its Status line, the phases as a timeline with every checkbox line and every "Done when", the
Architecture and Project layout sections, Testing, Not in the first version and the Open questions table. The
Requirements table is drawn whole on H1; here only its count and its Phase column are used.

Read at build time, strictly: PLAN.md (its sections, the phase headings, every checkbox, each "Done when", the
Testing bullets, the tables), README.md's Status sentence and its sentence on real models, the folders the Project
layout names, the policy files, two tests the Testing section describes, the jobs of the two workflows the Testing
section's GitHub bullet rests on, the status of every ADR, and ADR 15's list of diagrams. PHASES holds
what the diagram expects each phase's title and its counts of ticked and unticked boxes to be: ticking a box or
adding a phase fails the build until this diagram is amended.

Amended 2026.12.21 for the tries of phase 18 and the second apply of phase 17: phase 18's two try boxes are ticked,
as the operator's report on the hosted copy running 0.4.1, so the selected piece is drawn built, tested and tried;
phase 17 has a new ticked box, "Deploy a new version", and is drawn applied twice, still with no alarm.

Amended 2026.12.22 for the third apply of phase 17: its alarm box is ticked and a new ticked box, "Deploy 0.4.2 with
the heartbeat alarm", is its last, so it has 16 ticked boxes and 2 unticked; the hosted copy is drawn applied three
times and the alarm tried, as the operator's report; two people at once and AWS's prices stay untested.

Amended 2026.12.23 for ADR 23, a proposal to deploy the hosted copy from GitHub: the Status line now says ADRs 1 to
22 are accepted and ADR 23 is proposed, and the strip has ADR 23 with its own status. The plan gives it no phase.

Amended 2026.12.23 again, ADR 23 accepted and phase 19 added: the plan has a nineteenth phase, Deploy from GitHub,
with three ticked boxes and five unticked, a twenty-second requirement that names it, and a Status line that says it
is built and not yet applied or tried and that all twenty-three ADRs are accepted. H2 gains the phase's card, a
paragraph on what its boxes say, and two entries in the strip: built, and untested on GitHub and against an account.

Amended 2026.12.23 a third time, for the first deploy from GitHub: phase 19 has nine boxes, eight ticked, three of
them runs for real (the applying of `deploy/bootstrap`, the plan step, and the deploy of `app-v0.5.1` by run
51490328577), and one unticked, a deploy started by a tag. The Status line says the same. So the deploy is drawn
built, tried when started by hand, and untested when started by a tag.

Amended 2026.12.23 a fourth time: phase 19's nine boxes are all ticked. The last says `app-v0.5.2`'s deploy stopped
at the sign-in and `app-v0.5.3` was published and deployed by its tag (run 51498865801), and the Status line says
0.5.3 was deployed when started by its tag. So phase 19 has the pill of a phase whose boxes are all ticked, and the
deploy is drawn tried both ways. Going back, and a wider plan stopped on GitHub, are drawn untested.

Amended 2026.12.23 for ADR 24, a proposal: the Status line ends with ADRs 1 to 23 accepted and ADR 24 proposed, and
the strip has ADR 24 with its own status. The plan gives it no phase and no requirement.

Amended 2026.12.23 again, ADR 24 accepted: the plan has a twentieth phase, Check what chat says, with five boxes and
none ticked, a twenty-third requirement that names it, and a Status line that says it is decided and not yet built
and that all twenty-four ADRs are accepted. H2 gains the phase's card and a strip entry, planned.

Amended 2026.12.23 a third time, phase 20 built: four of its five boxes are ticked, and the Status line says it is
built and tested, and not yet tried with a real model. The box left is the try with real models, so the phase's pill
says that, and the strip draws the phase tested with a fake model and untested with a real one.

Amended 2026.12.24: phase 20 has a sixth box, ticked, for `app-v0.5.5` published and deployed. Five of its six
boxes are ticked; the try with real models is still the one left.

Amended 2026.12.24 for ADR 25, a proposal: the Status line ends with ADRs 1 to 24 accepted and ADR 25 proposed, and
the strip has ADR 25 with its own status. The plan gives it no phase and no requirement.

Amended 2026.12.24 again, ADR 25 accepted: the plan has a twenty-first phase, Show attacks and control on the board,
with four boxes and none ticked, a twenty-fourth requirement that names it, and a Status line that says it is decided
and not yet built and that all twenty-five ADRs are accepted. H2 gains the phase's card and a strip entry, planned.

Amended 2026.12.24 a third time, phase 21 built: three of its four boxes are ticked, and the Status line says it is
built and tested, and not yet tried by a person. The box left is the try in a browser, which has been made in a
headless browser only. So the phase's pill says a person has not tried it, and the strip draws it tested, with the
headless browser beside that word and not as a try for real, and untested by a person or on a phone.

Amended 2026.12.27: phase 21 has a fifth box, ticked, for `app-v0.7.0` published and deployed, which also records
`app-v0.6.0`. Four of its five boxes are ticked; the try by a person is still the one left.

Amended 2026.12.31 for ADR 26 and phase 22, Show three evaluation bars: the plan has a twenty-second phase with three
boxes, two ticked, and the try in a browser open, made so far in a headless browser only. The Status line says it is
built and tested and not yet tried by a person, and that all twenty-six ADRs are accepted. There are twenty-five
requirements. H2 gains the phase's card and a strip entry. The card was looked at in the light theme.

Amended 2026.12.31 again: phase 22 has a fourth box, ticked, for `app-v0.8.0` published and deployed. Three of its
four boxes are ticked; the try by a person is still the one left."""
import re

import records
from lib import Canvas, STATUS, linked, poster_link, text_width, wrap

ID, SLUG = "H2", "plan"

W = 4660
S = 14

# ------------------------------------------------------------------------------------------------ expectations
# (number, title, ticked boxes, unticked boxes) of every phase, as PLAN.md says on 2026.12.22
PHASES = (
    (1, "Board and files", 4, 0),
    (2, "Facts", 4, 0),
    (3, "Agents", 4, 0),
    (4, "Policies", 4, 0),
    (5, "Chat", 3, 0),
    (6, "Settings and polish", 4, 0),
    (7, "Board marks and page layout", 6, 0),
    (8, "Required checklist", 3, 0),
    (9, "Open in ACE", 2, 1),
    (10, "Reference cards", 6, 0),
    (11, "Diagrams", 7, 1),
    (12, "Public repository and CI", 6, 0),
    (13, "Console logging", 6, 0),
    (14, "The log in the browser's console", 6, 0),
    (15, "Bot opponents", 11, 0),
    (16, "Docker image", 10, 1),
    (17, "A hosted copy for invited users", 17, 2),
    (18, "The selected piece", 8, 0),
    (19, "Deploy from GitHub", 10, 0),
    (20, "Check what chat says", 5, 1),
    (21, "Show attacks and control on the board", 4, 1),
    (22, "Show three evaluation bars", 3, 1),
)
# The pill of a phase with an unticked box: what its unticked box is about (the diagram's wording of that line).
UNTICKED_PILL = {9: "Not tried on Lichess", 11: "Other findings not settled", 16: "AI analysis in a container not tried",
                 17: "Two at once, prices: not tried", 20: "Real models not tried",
                 21: "Not tried by a person", 22: "Not tried by a person"}
# The pill of a phase whose boxes are all ticked and which the Status line does not call built: the Status line's
# own words for it (the diagram's wording) and an accent: phase 12 in that of *tried*, since the records state runs on
# GitHub; phase 13 in that of the backend, since no record states a real run; phase 14 in that of *tried*, since its
# last box states a try in a real browser; phase 15 in that of *tried*, since its last two boxes state games played.
PUBLISHED_PILL = {12: ("Published and released", "green"), 13: ("Has console logging", "teal"),
                  14: ("Shows the log in the browser", "green"), 15: ("Four opponents tried", "green"),
                  19: ("Deployed, by hand and by a tag", "green")}
# A line of a phase that is neither a box nor its "Done when".
PHASE_NOTES = {9: "This replaces the Lichess extension planned earlier."}
SECTIONS = ("Requirements", "Architecture", "Project layout", "Phases", "Testing", "Not in the first version",
            "Open questions")
STATUS_LINE = ("**Status:** phases 1 to 8 and 10 are built. Phase 9 is built but not yet tried on Lichess. Phase 11 "
               "has all eighteen diagrams, with some findings still to settle. Phase 12 has published the repository, "
               "its checks and the first release of the diagrams. Phase 13 has console logging, and phase 14 shows the "
               "log in the browser's console. Phase 15 adds four bot opponents, each tried in a real "
               "game. Phase 16 adds a Docker image, first published as `app-v0.2.0`. Phase 17 adds a hosted mode for "
               "invited users, published in the image as `app-v0.3.0`, and its description for AWS, which was applied "
               "on 2026.12.19, signed in to, and taken down the same day, and applied again on 2026.12.21 with "
               "`app-v0.4.1` and on 2026.12.22 with `app-v0.4.2` and a heartbeat alarm, whose emails arrived. Phase 18 "
               "describes the piece you click in a panel of its own; it is built, tested, and "
               "tried in a browser and with a real model on that hosted copy. Phase 19 deploys a release to the hosted "
               "copy from GitHub after an approval; it deployed `app-v0.5.1` on 2026.12.23 when started by hand, and "
               "`app-v0.5.3` the same day when started by its tag. Phase 20 checks what a chat reply says against "
               "the position; it is built and tested, and not yet tried with a real model. Phase 21 shows attacks and control "
               "on the board; it is built and tested, and not yet tried by a person. Phase 22 shows three evaluation bars "
               "beside the board; it is built and tested, and not yet tried by a person. All twenty-six ADRs are "
               "accepted. "
               "See the [README](README.md) to run the app.")
# What the Status line says of the phases, sentence by sentence (each must be in STATUS_LINE).
STATUS_BUILT = re.compile(r"phases (\d+) to (\d+) and (\d+) are built\.")
STATUS_ALSO_BUILT = re.compile(r"Phase (\d+) is built but not yet tried on Lichess\.")
STATUS_OTHER = (re.compile(r"Phase (\d+) (has all eighteen diagrams, with some findings still to settle)\."),
                re.compile(r"Phase (\d+) (adds a Docker image, first published as `app-v0\.2\.0`)\."),
                re.compile(r"Phase (\d+) (adds a hosted mode for invited users, published in the image as "
                           r"`app-v0\.3\.0`, and its description for AWS, which was applied on 2026\.12\.19, signed "
                           r"in to, and taken down the same day, and applied again on 2026\.12\.21 with "
                           r"`app-v0\.4\.1` and on 2026\.12\.22 with `app-v0\.4\.2` and a heartbeat alarm, whose "
                           r"emails arrived)\."),
                re.compile(r"Phase (\d+) (checks what a chat reply says against the position; it is built and tested, "
                           r"and not yet tried with a real model)\."),
                re.compile(r"Phase (\d+) (shows attacks and control on the board; it is built and tested, and "
                           r"not yet tried by a person)\."))
# The phase the Status line calls built, tested, and tried: its boxes are all ticked, and its card has the three pills.
STATUS_TRIED = re.compile(r"Phase (\d+) (describes the piece you click in a panel of its own; it is (built, tested, "
                          r"and tried in a browser and with a real model on that hosted copy))\.")
# The boxes the diagram's own sentences quote by position: (phase, index, ticked, words the line must have). A box
# that moved, or whose tick or words changed, fails the build.
QUOTED_BOXES = (
    (17, 9, True, ("The `deploy` job passes on GitHub", "2026.12.18")),
    (17, 10, True, ("Publish `app-v0.3.0`", "2026.12.18")),
    (17, 11, True, ("Apply the description to an AWS account", "2026.12.19", "taken down the same day")),
    (17, 12, True, ("Deploy a new version: 0.4.1 applied by the operator on 2026.12.21",)),
    (17, 13, True, ("The alarm:", "the first alarm was never made and the first two copies ran without one",
                    "Since 2026.12.22 a heartbeat alarm in the copy's own region replaces it", "it read OK",
                    "when the operator set it off by hand both of its emails arrived")),
    (17, 14, False, ("Two real people use it at once",)),
    (17, 15, False, ("Check AWS's prices against the estimate in ADR 21",)),
    (17, 17, True, ("Deploy 0.4.2 with the heartbeat alarm: applied by the operator on 2026.12.22", "`v0.4.2`",
                    "`eb9bc31`")),
    (19, 2, True, ("The plan step's summary and its check that only the server changes",
                   "tried here against made-up plans")),
    (19, 3, True, ("Apply `deploy/bootstrap` to the account", "done by the operator on 2026.12.23",
                   "only the two roles were made")),
    (19, 5, True, ("Try the plan step, started by hand", "three runs failed before a plan was made",
                   "the fourth, run 51490328577")),
    (19, 6, True, ("Try a deploy from GitHub: the custodian approved run 51490328577 on 2026.12.23",
                   "it applied `app-v0.5.1`", "the alarm read OK")),
    (19, 8, True, ("Push a tag, and see it deployed after one approval", "its deploy stopped at the sign-in",
                   "`app-v0.5.3`, the same day, was published and deployed by run 51498865801 after one approval")),
    (18, 5, True, ("Try it in a browser:", "tried by the operator on 2026.12.21 on the hosted copy running 0.4.1")),
    (18, 6, True, ("Try the Piece panel's analysis and a chat question about a piece with a real key",
                   "tried by the operator on 2026.12.21 on the hosted copy running 0.4.1", "all pass")),
)
STATUS_PUBLISHED = (re.compile(r"Phase (\d+) (has published the repository, its checks and the first release of the "
                               r"diagrams)\."),
                    re.compile(r"Phase (\d+) (has console logging), and "),
                    re.compile(r", and phase (\d+) (shows the log in the browser's console)\."),
                    re.compile(r"Phase (\d+) (adds four bot opponents, each tried in a real game)\."),
                    re.compile(r"Phase (\d+) (deploys a release to the hosted copy from GitHub after an approval; "
                               r"it deployed `app-v0\.5\.1` on 2026\.12\.23 when started by hand, and "
                               r"`app-v0\.5\.3` the same day when started by its tag)\."))
# checked against each record's own status
STATUS_ADRS = "All twenty-six ADRs are accepted."
ADR_STATUSES = ("Accepted",) * 26
TESTING_NO_DEPLOY = "nothing tests the deploy from GitHub"     # words of PLAN.md's Testing section
HOSTED_TESTS = 60                      # test functions in backend/tests/test_hosted.py
LOG_TESTS = 27                         # test functions in backend/tests/test_logs.py
# What the records say of the first release (phase 12's unticked box), each a sentence of the file named.
# What the records say of the first release and of the first run on GitHub, each a sentence of the file named.
ADR16_RELEASED = ("The first release, `diagrams-v0.1.0`, was cut on 2026-12-17. The "
                  "[Pages site](https://scottcochran.github.io/chess-ace/) serves the latest release.")
ADR16_FIRST_RUN = "On the first run all 801 tests passed with none skipped."
DIAGRAMS_README_RELEASE = "**Released 2026.12.17:** `diagrams-v0.1.0`, at commit `2661a12`, release run 50200178781"
ADR16_NOT_BLOCKED = "Nothing blocks it while ruleset 03 is disabled."
# The jobs of the two workflows that run on every push and pull request (ADR 16, Workflows; Rulesets, row 03).
WORKFLOW_JOBS = ((".github/workflows/checks.yml", ("backend", "frontend", "image", "deploy")),
                 (".github/workflows/diagrams.yml", ("regenerate",)))
PHASES_INTRO = "Each phase ends with something that works and can be tried."
README_STATUS = ("**Status:** phases 1 to 8 and 10 of the [plan](PLAN.md) are built, and phase 9 is waiting for a "
                 "try on Lichess. Phase 11 has all eighteen [diagrams](diagrams/README.md), and phase 12 has published the "
                 "repository, its checks and the first release of the diagrams. Phase 13 logs to the console, and "
                 "phase 14 shows that log in the browser's console. Phase 15 adds bot opponents, and phase 16 a Docker "
                 "image. Phase 17 adds a hosted mode for invited users and its description for AWS, which has been "
                 "applied three times and signed in to. Phase 18 describes the piece you click, and has been tried "
                 "in a browser and with a real model.")
README_REAL = "Only Mammouth, Ollama, Groq and Anthropic have been tested with real models so far."
REQUIREMENTS = 25                      # rows of PLAN.md's Requirements table
REQ_NOT_A_PHASE = (("7", "Done"),)    # rows whose Phase cell is not a list of phase numbers
OPEN_QUESTIONS = 3                     # rows of PLAN.md's Open questions table
NOT_IN_FIRST = 3                       # bullets of "Not in the first version"
GROUP_ROWS = 7                         # rows of the Architecture section's table
MISSING_FOLDERS = ()                   # folders the Project layout names that the tree does not have
POLICY_FILES = 15                      # policies/agents/*.rego
TESTING_POLICIES = "all fifteen policies"   # the Testing section's words for POLICY_FILES
ADR15_DIAGRAMS = 14                    # rows of ADR 15's "First diagrams" table
# ADR 15, under that table: the diagrams added after the first fourteen; the Status line says "seventeen" of all
ADR15_LATER = ("**Added later:** B6, Logging (ADRs 17 and 18), and B7, The bot opponent (ADR 19), both first drawn "
               "inside B4 and C1; B8, The Docker image (ADR 20); and B9, The hosted copy (ADR 21).")
LATER_IDS = ("B6", "B7", "B8", "B9")
STATUS_DIAGRAMS = "eighteen"            # the Status line's word for ADR15_DIAGRAMS + len(LATER_IDS)
# The Testing bullets, in order: label, the pills the diagram gives it, and what the pill rests on.
TESTING = (
    ("Backend", ("tested",),
     "**Tested**: the bullet is the automated tests themselves, and it says they use a fake model."),
    ("Policies", ("tested",),
     "**Tested**: `opa test`, and the same cases through the bundle. No model is involved."),
    ("The bot's chess", ("tested",),
     "**Tested**: backend tests that compare the policy's moves with python-chess's. No model is involved."),
    ("Diagrams", ("tested",),
     "**Tested**: a backend test, with no model."),
    ("On GitHub", ("built", "tried"),
     "**Built**: the workflows are files in the tree. **Tried**: the records state runs on GitHub, quoted below. "
     "The diagram runs nothing and reads no run on GitHub."),
    ("The hosted mode", ("tested", "tried"),
     "**Tested**: automated tests, with a pretend sign-in provider and a fake model; the bullet's last sentence says "
     "no test reaches AWS. **Tried**: phase 17's boxes say the description was applied on 2026.12.19, on "
     "2026.12.21 and on 2026.12.22, that the operator signed in on the first two, and that on the third the alarm "
     "read OK and both of its emails arrived. Its unticked boxes say what was not."),
    ("The image", ("built", "tried"),
     "**Built**: the job is in `checks.yml`. **Tried**: phase 16's ninth box says it passed on GitHub, quoted below. "
     "The diagram reads no run on GitHub."),
    ("Keys", ("tested",),
     "**Tested**: one automated test, with a fake model."),
    ("Logging", ("tested",),
     "**Tested**: automated tests, with a fake model."),
    ("Live check", (("Mammouth: tried", "green", None), ("Groq: tried", "green", None)),
     "A run with real models, so **tried** or **untested**, never tested."),
    ("Browser", (("The Piece panel: tried", "green", None), ("The rest: no record of a run", "grey", "2 3")),
     "The plan does not say how this is checked. **Tried** for one panel and one chat question, as phase 18's two "
     "ticked boxes say; for the rest it does not say that it was."),
)
GROUP_OF_STATUS = {"tested": "teal"}


# ---------------------------------------------------------------------------------------------- layout helpers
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


def pill_w(p):
    label = STATUS[p][0] if isinstance(p, str) else p[0]
    return text_width(label, 11.5, True) + 18


def pcard(c, x, y, w, title, pills, body, accent, h=None, draw=True, size=S, tsize=16, anchor=None, dash=None,
          pad=16):
    """A card with a row (or rows) of pills under its title: pills are STATUS keys or (label, accent, dash).
    body: rich paragraphs, not bulleted. Measures exactly what it draws; returns the height."""
    inner = w - 2 * pad
    lead = round(size * 1.42, 1)
    tl = len(wrap(title, inner, tsize, bold=True))
    hh = pad + tl * (tsize + 6)
    # pills, wrapped
    rows, px = 1 if pills else 0, 0
    places = []
    for p in pills:
        pw = pill_w(p)
        if px and px + pw > inner:
            rows += 1
            px = 0
        places.append((px, rows - 1))
        px += pw + 8
    pills_y = hh + 2
    hh += rows * 28 + (4 if rows else 0)
    body_y = hh + 4
    hh = body_y
    for item in body:
        hh += len(wrap(item, inner, size)) * lead + 5
    hh += pad - 6
    if h is not None:
        hh = max(h, hh)
    if not draw:
        return hh
    mark = c.open_anchor(anchor, explicit=True) if anchor else None
    c.blocks.append((x, y, x + w, y + hh, "card " + title[:40]))
    c.rect(x, y, w, hh, accent, dash=dash)
    c.para(x + pad, y + pad - 2, inner, title, tsize, accent, lead=tsize + 6, bold=True)
    for p, (px, row) in zip(pills, places):
        if isinstance(p, str):
            c.status(x + pad + px, y + pills_y + row * 28, p)
        else:
            c.pill(x + pad + px, y + pills_y + row * 28, p[0], p[1], 11.5, dash=p[2])
    cy = y + body_y
    for item in body:
        n = len(wrap(item, inner, size))
        c.para(x + pad, cy, inner, item, size, "ink", lead=lead)
        cy += n * lead + 5
    c.close_anchor(mark, x, y, w, hh, accent)
    return hh


def mono_card(c, x, y, w, title, lines, cite, accent="grey", h=None, draw=True):
    """A record's text block, line for line, in code font."""
    hh = 16 + 22 + 6 + len(lines) * 21 + 10 + 20 + 12
    if h is not None:
        hh = max(h, hh)
    if not draw:
        return hh
    c.blocks.append((x, y, x + w, y + hh, "card " + title[:40]))
    c.rect(x, y, w, hh, accent)
    c.text(x + 16, y + 16 + 14, title, 16, accent, bold=True)
    cy = y + 16 + 22 + 6
    for ln in lines:
        if ln.strip():
            # the code font keeps a line's leading spaces only as an offset
            lead_sp = len(ln) - len(ln.lstrip(" "))
            c.text(x + 16 + lead_sp * 8.1, cy + 14, f"`{ln.strip()}`", 14)
        cy += 21
    c.text(x + 16, cy + 10 + 12, cite, 12.5, "muted")
    return hh


# ------------------------------------------------------------------------------------------------- the reads
_PHASE = re.compile(r"### (\d+)\. (.+)")
_BOX = re.compile(r"- \[([ x])\] (.+)")
_DONE = re.compile(r"\*\*Done when\*\* (.+)")
_TEST = re.compile(r"- \*\*([^*:]+):\*\* (.+)")


def read_plan():
    text = records.read("PLAN.md")
    lines = text.split("\n")
    records.expect("PLAN.md: its sections", tuple(ln[3:] for ln in lines if ln.startswith("## ")), SECTIONS)
    status = [ln for ln in lines if ln.startswith("**Status:**")]
    records.expect("PLAN.md: its Status line", tuple(status), (STATUS_LINE,))

    def section(name):
        i = lines.index("## " + name)
        out = []
        for ln in lines[i + 1:]:
            if ln.startswith("## "):
                break
            out.append(ln)
        return out

    # the phases
    body = section("Phases")
    first = [ln for ln in body if ln.strip()][0]
    records.expect("PLAN.md, Phases: its first line", first, PHASES_INTRO)
    phases, cur = [], None
    for ln in body[body.index(first) + 1:]:
        if not ln.strip():
            continue
        m = _PHASE.fullmatch(ln)
        if m:
            cur = {"n": int(m.group(1)), "title": m.group(2), "boxes": [], "done": [], "notes": []}
            phases.append(cur)
            continue
        if cur is None:
            raise records.RecordError(f"PLAN.md, Phases: a line before the first phase: {ln!r}")
        b, d = _BOX.fullmatch(ln), _DONE.fullmatch(ln)
        if b:
            if cur["done"]:
                raise records.RecordError(f"PLAN.md, phase {cur['n']}: a box after its Done when")
            cur["boxes"].append((b.group(1) == "x", b.group(2)))
        elif d:
            cur["done"].append(d.group(1))
        else:
            cur["notes"].append(ln)
    for p in phases:
        if len(p["done"]) != 1:
            raise records.RecordError(f"PLAN.md, phase {p['n']}: {len(p['done'])} 'Done when' lines, not one")
        records.expect(f"PLAN.md, phase {p['n']}: its other lines", tuple(p["notes"]),
                       (PHASE_NOTES[p["n"]],) if p["n"] in PHASE_NOTES else ())
    records.expect("PLAN.md: the phases, with their ticked and unticked boxes",
                   tuple((p["n"], p["title"], sum(1 for t, _ in p["boxes"] if t),
                          sum(1 for t, _ in p["boxes"] if not t)) for p in phases), PHASES)
    records.expect("PLAN.md: the phases with an unticked box",
                   tuple(p["n"] for p in phases if not all(t for t, _ in p["boxes"])), tuple(sorted(UNTICKED_PILL)))

    # Testing and Not in the first version
    tests = []
    for ln in section("Testing"):
        if ln.strip():
            m = _TEST.fullmatch(ln)
            if not m:
                raise records.RecordError(f"PLAN.md, Testing: not a '- **Label:** text' bullet: {ln!r}")
            tests.append((m.group(1), m.group(2)))
    records.expect("PLAN.md, Testing: its bullets", tuple(t[0] for t in tests), tuple(t[0] for t in TESTING))
    nots = []
    for ln in section("Not in the first version"):
        if ln.strip():
            if not ln.startswith("- "):
                raise records.RecordError(f"PLAN.md, Not in the first version: not a bullet: {ln!r}")
            nots.append(ln[2:])
    records.expect("PLAN.md, Not in the first version: its bullets", len(nots), NOT_IN_FIRST)

    # the two text blocks
    def block(name):
        b = section(name)
        marks = [i for i, ln in enumerate(b) if ln.startswith("```")]
        if len(marks) != 2 or b[marks[0]] != "```text":
            raise records.RecordError(f"PLAN.md, {name}: not one ```text block")
        return b[marks[0] + 1:marks[1]]

    intro = [ln for ln in lines[1:lines.index("**Status:**" + STATUS_LINE[len("**Status:**"):])] if ln.strip()]
    if len(intro) != 1:
        raise records.RecordError("PLAN.md: not one paragraph between its title and its Status line")
    return {"phases": phases, "tests": tests, "nots": nots, "arch": block("Architecture"),
            "layout": block("Project layout"), "intro": intro[0], "status": status[0]}


def layout_folders(block):
    """The folders a Project layout block names, braces expanded, nested by indentation."""
    out, stack = [], []
    for ln in block:
        depth = (len(ln) - len(ln.lstrip(" "))) // 2
        name = ln.strip().rstrip("/")
        m = re.fullmatch(r"([\w./-]*)\{([\w,-]+)\}", name)
        stack = stack[:depth]
        base = "/".join(stack)
        if m:
            head = m.group(1).rstrip("/")
            for leaf in m.group(2).split(","):
                out.append("/".join(x for x in (base, head, leaf) if x))
            stack.append(head)
        elif re.fullmatch(r"[\w./-]+", name):
            out.append("/".join(x for x in (base, name) if x))
            stack.append(name)
        elif depth == 0 and re.fullmatch(r"[\w.-]+(, [\w.-]+)*, [\w.-]+/", ln):
            *files, folder = ln.split(", ")       # files at the root, then a folder: each must be what it is called
            for f in files:
                if not (records.ROOT / f).is_file():
                    raise records.RecordError(f"PLAN.md, Project layout: names the file {f}, which the tree lacks")
            out.append(folder.rstrip("/"))
            stack.append(folder.rstrip("/"))
        else:
            raise records.RecordError(f"PLAN.md, Project layout: cannot read {ln!r}")
    return out


def phase_list(ns):
    """1, 2, 3, 10 -> '1 to 3 and 10'; 9, 11, 12 -> '9, 11 and 12' (the diagram's own wording of a set of phases)."""
    ns = sorted(ns)
    runs, i = [], 0
    while i < len(ns):
        j = i
        while j + 1 < len(ns) and ns[j + 1] == ns[j] + 1:
            j += 1
        runs += [str(ns[i])] if i == j else ([f"{ns[i]} to {ns[j]}"] if j > i + 1 else [str(ns[i]), str(ns[j])])
        i = j + 1
    return runs[0] if len(runs) == 1 else ", ".join(runs[:-1]) + " and " + runs[-1]


# ---------------------------------------------------------------------------------------------- the diagram
def build():
    plan = read_plan()
    phases = plan["phases"]
    adrs = {a["n"]: a for a in records.adrs()}

    # what the Status line says of each phase
    sl = plan["status"]
    mb, ma = STATUS_BUILT.search(sl), STATUS_ALSO_BUILT.search(sl)
    mo = [r.search(sl) for r in STATUS_OTHER]
    mp = [r.search(sl) for r in STATUS_PUBLISHED]
    mt = STATUS_TRIED.search(sl)
    if not (mb and ma and all(mo) and all(mp) and mt):
        raise records.RecordError("PLAN.md: its Status line no longer has the sentences on the phases")
    if STATUS_ADRS not in sl:
        raise records.RecordError(f"PLAN.md: its Status line no longer says {STATUS_ADRS!r}")
    records.expect("docs/adr: the status of every record, as the plan's Status line states them",
                   tuple(a["status"] for a in adrs.values()), ADR_STATUSES)
    if ADR16_NOT_BLOCKED not in records.read(adrs[16]["file"]):
        raise records.RecordError(f"{adrs[16]['file']}: no longer says {ADR16_NOT_BLOCKED!r}")
    for sentence in (ADR16_RELEASED, ADR16_FIRST_RUN):
        if sentence not in records.read(adrs[16]["file"]):
            raise records.RecordError(f"{adrs[16]['file']}: no longer says {sentence!r}")
    if DIAGRAMS_README_RELEASE not in records.read("diagrams/README.md"):
        raise records.RecordError(f"diagrams/README.md: no longer says {DIAGRAMS_README_RELEASE!r}")
    for rel, jobs in WORKFLOW_JOBS:
        wf = records.read(rel)
        m = re.search(r"^jobs:\n((?:.*\n?)*)", wf, re.M)
        if not m:
            raise records.RecordError(f"{rel}: no jobs")
        records.expect(f"{rel}: its jobs", tuple(re.findall(r"^  ([\w-]+):\s*$", m.group(1), re.M)), jobs)
    said_built = set(range(int(mb.group(1)), int(mb.group(2)) + 1)) | {int(mb.group(3))}
    said_untried = {int(ma.group(1))}
    said_other = {int(m.group(1)) for m in mo}
    said_tried = {int(mt.group(1))}
    said_published = {int(m.group(1)) for m in mp}
    records.expect("PLAN.md, Status: the phases it describes without the word built", tuple(sorted(said_published)),
                   tuple(sorted(PUBLISHED_PILL)))
    all_ticked = {p["n"] for p in phases if all(t for t, _ in p["boxes"])}
    not_ticked = {p["n"] for p in phases} - all_ticked
    unmentioned = {p["n"] for p in phases} - said_built - said_untried - said_other - said_published - said_tried
    agree = ((said_built | said_published | said_tried) == all_ticked and (said_untried | said_other) == not_ticked
             and not unmentioned)
    by_n = {p["n"]: p for p in phases}
    if TESTING_NO_DEPLOY not in records.read("PLAN.md").split("\n## Testing\n")[1].split("\n## ")[0]:
        raise records.RecordError(f"PLAN.md, Testing: no longer says {TESTING_NO_DEPLOY!r}")
    for pn, k, want, words in QUOTED_BOXES:
        got, line = by_n[pn]["boxes"][k]
        if got != want or not all(w in line for w in words):
            raise records.RecordError(f"PLAN.md, phase {pn}: box {k + 1} is no longer the "
                                      f"{'ticked' if want else 'unticked'} line with {words!r}: {line!r}")

    # README
    readme = records.read("README.md")
    rstatus = [ln for ln in readme.split("\n") if ln.startswith("**Status:**")]
    if len(rstatus) != 1 or not rstatus[0].startswith(README_STATUS + " "):
        raise records.RecordError("README.md: its Status line no longer starts as the diagram expects")
    if README_REAL not in readme:
        raise records.RecordError(f"README.md: no longer says {README_REAL!r}")
    readme_phases = {int(x) for x in re.findall(r"\d+", README_STATUS)}
    readme_named = set(range(1, 9)) | {10, 9, 11, 12, 13, 14, 15, 16, 17, 18}
    records.expect("README.md, Status: the phase numbers it writes", readme_phases,
                   {1, 8, 10, 9, 11, 12, 13, 14, 15, 16, 17, 18})
    readme_silent = sorted({p["n"] for p in phases} - readme_named)

    # the Requirements table: count, and the Phase column
    head, reqs = records.md_table("PLAN.md", "## Requirements")
    records.expect("PLAN.md: the Requirements table's columns", head, ["#", "Requirement", "Decision", "Phase"])
    records.expect("PLAN.md: the Requirements table's rows", len(reqs), REQUIREMENTS)
    answers = {p["n"]: [] for p in phases}
    odd = []
    for r in reqs:
        if re.fullmatch(r"\d+(, \d+)*", r[3]):
            for n in r[3].split(", "):
                if int(n) not in answers:
                    raise records.RecordError(f"PLAN.md, Requirements: row {r[0]} names phase {n}, which is not one")
                answers[int(n)].append(r[0])
        else:
            odd.append((r[0], r[3]))
    records.expect("PLAN.md, Requirements: rows whose Phase is not a list of phases", tuple(odd), REQ_NOT_A_PHASE)
    no_req = [n for n, v in answers.items() if not v]

    ghead, groups = records.md_table("PLAN.md", "## Architecture")
    records.expect("PLAN.md: the Architecture table's columns", ghead, ["Group", "Panels", "Model requests"])
    records.expect("PLAN.md: the Architecture table's rows", len(groups), GROUP_ROWS)
    qhead, questions = records.md_table("PLAN.md", "## Open questions")
    records.expect("PLAN.md: the Open questions table's columns", qhead, ["Question", "Settle by"])
    records.expect("PLAN.md: the Open questions table's rows", len(questions), OPEN_QUESTIONS)

    # the tree and the code, as checks on what the plan says
    folders = layout_folders(plan["layout"])
    records.expect("PLAN.md, Project layout: folders the tree does not have",
                   tuple(f for f in folders if not (records.ROOT / f).is_dir()), MISSING_FOLDERS)
    policy_files = sorted(p.name for p in (records.ROOT / "policies/agents").glob("*.rego"))
    records.expect("policies/agents: its .rego files", len(policy_files), POLICY_FILES)
    records.expect("the Testing section's count of policies",
                   {14: "all fourteen policies", 15: "all fifteen policies"}.get(len(policy_files)), TESTING_POLICIES)
    if TESTING_POLICIES not in dict(plan["tests"])["Policies"]:
        raise records.RecordError(f"PLAN.md, Testing, Policies: no longer says {TESTING_POLICIES!r}")
    if not re.search(r"^def test_key_never_leaks\(", records.read("backend/tests/test_analysis.py"), re.M):
        raise records.RecordError("backend/tests/test_analysis.py: no test_key_never_leaks")
    if not re.search(r"^def test_key_never_leaks\(.*\n    caplog\.set_level\(logs\.TRACE\)$",
                     records.read("backend/tests/test_analysis.py"), re.M):
        raise records.RecordError("backend/tests/test_analysis.py: test_key_never_leaks no longer starts at TRACE")
    if not re.search(r"^def test_the_stream_never_carries_a_key\(", records.read("backend/tests/test_logs.py"), re.M):
        raise records.RecordError("backend/tests/test_logs.py: no test_the_stream_never_carries_a_key")
    records.read("frontend/src/app/backendLog.test.ts")
    for name in ("test_reference_positions_have_the_known_number_of_moves",
                 "test_every_position_of_played_games_agrees_with_python_chess", "test_a_broken_rule_is_caught"):
        if not re.search(r"^def " + name + r"\(", records.read("backend/tests/test_bot.py"), re.M):
            raise records.RecordError(f"backend/tests/test_bot.py: no {name}")
    records.expect("backend/tests/test_logs.py: its test functions",
                   len(re.findall(r"^def test_\w+\(", records.read("backend/tests/test_logs.py"), re.M)), LOG_TESTS)
    if not re.search(r"^def test_cases_in_wasm\(", records.read("backend/tests/test_policy.py"), re.M):
        raise records.RecordError("backend/tests/test_policy.py: no test_cases_in_wasm")
    records.read("backend/tests/test_diagrams.py")
    records.read("docker/try_image.py")
    records.expect("backend/tests/test_hosted.py: its test functions",
                   len(re.findall(r"^(?:async )?def test_\w+\(", records.read("backend/tests/test_hosted.py"), re.M)),
                   HOSTED_TESTS)
    records.read("diagrams/findings-2026.12.17.md")
    _, listed = records.md_table("docs/adr/0015-generated-diagrams.md", "### First diagrams")
    listed_ids = [re.sub(r"\W|first", "", r[0]) for r in listed]
    records.expect("ADR 15: the diagrams it lists", len(listed_ids), ADR15_DIAGRAMS)
    have = {m.group(1).upper() for m in (re.fullmatch(r"d_([a-z]\d+)_\w+\.py", p.name)
                                         for p in sorted((records.ROOT / "diagrams/ace/src").glob("d_*.py"))) if m}
    drawn = [i for i in listed_ids if i in have]
    if ADR15_LATER not in records.read("docs/adr/0015-generated-diagrams.md").split("\n"):
        raise records.RecordError(f"ADR 15, First diagrams: no longer says {ADR15_LATER!r}")
    records.expect("ADR 15, Added later: the ids it names", tuple(re.findall(r"\bB\d\b(?=, [LT])", ADR15_LATER)), LATER_IDS)
    records.expect("the modules in diagrams/ace/src against ADR 15's table and its Added later sentence",
                   sorted(have), sorted(listed_ids + list(LATER_IDS)))
    records.expect("the Status line's count of diagrams",
                   {14: "fourteen", 15: "fifteen", 16: "sixteen", 17: "seventeen", 18: "eighteen"}.get(len(have)), STATUS_DIAGRAMS)
    if f"Phase 11 has all {STATUS_DIAGRAMS} diagrams" not in STATUS_LINE:
        raise records.RecordError("the Status line this diagram holds does not say how many diagrams there are")

    ticked = sum(1 for p in phases for t, _ in p["boxes"] if t)
    boxes = sum(len(p["boxes"]) for p in phases)

    c = Canvas(ID, "The plan: twenty-one phases, what is built, what is untested",
               "PLAN.md drawn whole. Each phase with its state, every checkbox line as the plan ticks it, and its "
               "“Done when”; the requirements each phase answers; then how the plan says the app is tested, what "
               "is left out of the first version, and the questions still open. **A ticked box is the plan's own "
               "statement that something is built or was done; this diagram runs nothing.** The ticks and the "
               "counts are read from PLAN.md when the diagram is built.",
               W, "PLAN.md (every section: the opening paragraph, Status, Requirements (the # and Phase columns; the "
               "table whole is on H1), Architecture, Project layout, Phases 1 to 22, Testing, Not in the first "
               "version, Open questions); README.md (the Status line's first six sentences; Add an API key, “Only "
               "Mammouth and Ollama …”); docs/adr/0001 to 0025 (each file's Status line); docs/adr/0015 (First diagrams, the "
               "row count); docs/adr/0016 (Workflows; Rulesets, row 03; First release; Consequences); diagrams/README.md (the note "
               "“Released 2026.12.17”); the tree (the folders "
               "Project layout names, `policies/agents/*.rego`, `backend/tests/test_analysis.py`, "
               "`test_policy.py`, `test_logs.py`, `test_hosted.py`, `test_diagrams.py`, `diagrams/ace/src/d_*.py`, the jobs of `.github/workflows/checks.yml` "
               "and `diagrams.yml`); diagrams/findings-2026.12.17.md "
               "(only as what phase 11's unticked box points at)")
    X0, X1 = c.x0, c.x1
    WW = X1 - X0
    y = c.y

    # ---- status strip
    y = status_strip(c, X0, X1, y, [
        ("ADR 15", adrs[15]["status"].lower(), ""),
        ("ADR 16", adrs[16]["status"].lower(), ""),
        ("ADR 17", adrs[17]["status"].lower(), ""),
        ("ADR 18", adrs[18]["status"].lower(), ""),
        ("ADR 19", adrs[19]["status"].lower(), ""),
        ("ADR 20", adrs[20]["status"].lower(), ""),
        ("ADR 21", adrs[21]["status"].lower(), ""),
        ("ADR 22", adrs[22]["status"].lower(), ""),
        ("ADR 23", adrs[23]["status"].lower(), ""),
        ("ADR 24", adrs[24]["status"].lower(), ""),
        ("ADR 25", adrs[25]["status"].lower(), ""),
        (f"Phases {phase_list(said_built)}", "built", ""),
        (f"Phase {phase_list(said_untried)}", "built", ""),
        ("on lichess.org", "untested", ""),
        *[(f"Phase {n}", (UNTICKED_PILL[n], "amber", "4 3"), "") for n in sorted(said_other)],
        *[(f"Phase {n}", "built", "") for n in sorted(said_tried)],
        *[(f"Phase {n}", (*PUBLISHED_PILL[n], None), "") for n in sorted(said_published)],
        ("Boxes", (f"{ticked} of {boxes} ticked", "teal", None), ""),
        ("Automated tests", "tested", "a fake model"),
        ("The four bot opponents (phase 15)", "tried", ""),
        ("The hosted mode (phase 17)", "tested", "a pretend sign-in"),
        ("on AWS", "tried", "applied 2026.12.19, 12.21 and 12.22"),
        ("The heartbeat alarm", "tried", "the operator, 2026.12.22"),
        ("Two people at once; AWS's prices", "untested", ""),
        ("The selected piece (phase 18)", "tested", "a fake model"),
        ("in a browser; with a real key", "tried", "the operator, 2026.12.21"),
        ("The deploy from GitHub (phase 19)", "built", ""),
        ("started by hand", "tried", "0.5.1, 2026.12.23"),
        ("started by a tag", "tried", "0.5.3, 2026.12.23"),
        ("going back; a wider plan stopped on GitHub", "untested", ""),
        ("Checking what chat says (phase 20)", "tested", "a fake model"),
        ("with a real model", "untested", ""),
        ("Attacks and control on the board (phase 21)", "tested", "and a headless browser"),
        ("Three evaluation bars (phase 22)", "tested", "and a headless browser"),
        ("by a person; on a phone", "untested", ""),
        ("Mammouth, Ollama, Groq, Anthropic", "tried", ""),
        ("OpenRouter, Gemini, OpenAI", "untested", ""),
        ("Open questions", "open", str(len(questions))),
    ])
    c.text(X0, y + 14, "PLAN.md, its opening and its Status line, whole", 13, "faint", bold=True)
    y += 26
    y += c.para(X0, y, WW, "“" + records.plain(plan["intro"]) + "”", 15) + 8
    y += c.para(X0, y, WW, "“" + records.plain(plan["status"]) + "”", 15) + 14
    c.text(X0, y + 14, "README.md, the first six sentences of its Status line, and Add an API key", 13, "faint", bold=True)
    y += 26
    y += c.para(X0, y, WW, "“" + records.plain(README_STATUS) + "”   …   “" + README_REAL + "”", 15) + 14
    verdict = ("[[teal|They agree.]]" if agree else "[[red|They disagree.]]")
    own = (f"**The diagram's own comparison.** The Status line calls phases {phase_list(said_built)} built, and says "
           + ", ".join(f"phase {m.group(1)} “{m.group(2)}”" for m in mp)
           + f", without the word built, and of phase {phase_list(said_tried)} “it is {mt.group(3)}”; the phases "
           f"whose boxes are all ticked are {phase_list(all_ticked)}. It sets phases "
           f"{phase_list(said_untried | said_other)} apart; the phases with an unticked box are "
           f"{phase_list(not_ticked)}. {verdict}")
    own += (f" Phase {phase_list(said_tried)} is drawn **built**, **tested** and **tried**: the tries are the "
            "operator's, as its boxes say, and the diagram ran none.")
    if unmentioned:
        own += f" [[red|The Status line does not mention phase {phase_list(unmentioned)}.]]"
    own += (f" The README's Status sentence names phases {phase_list(readme_named)}"
            + (f" and [[amber|says nothing of phase{'s' if len(readme_silent) > 1 else ''} "
               f"{phase_list(readme_silent)}]], which the plan's Status line does." if readme_silent else "."))
    own += (f" The Status line says “{STATUS_ADRS}” **Checked when this is built:** each of the {len(adrs)} files in "
            "`docs/adr` states Accepted.")
    own += (" The README's “tested with real models” is this family's word **tried**: here *tested* means the "
            "automated tests, which use a fake model (ADR 15, Vocabulary).")
    y += c.para(X0, y, WW, own, 14.5, "muted") + 40

    # ---- band 1: the timeline
    y = band(c, X0, y, "The twenty-one phases, in the plan's order (PLAN.md, Phases)")
    y += c.para(X0, y, WW, f"“{PHASES_INTRO}” Each card: the phase's number and title; **Built** where the Status "
                "line says so, and its own word where it uses another; the count of its boxes; an unticked box, as written; its “Done when”, whole. The "
                "arrows are the plan's numbering and nothing more: the plan states no other dependency between "
                "phases.", 14.5, "muted") + 18
    n = len(phases)
    GAP = 34
    cw = (WW - (n - 1) * GAP) / n
    specs = []
    for p in phases:
        nt = sum(1 for t, _ in p["boxes"] if t)
        pills = []
        if p["n"] in said_built | said_untried | said_tried:
            pills.append("built")
        if p["n"] in said_tried:
            pills += ["tested", "tried"]
        if p["n"] in UNTICKED_PILL:
            pills.append((UNTICKED_PILL[p["n"]], "amber", "4 3"))
        if p["n"] in PUBLISHED_PILL:
            pills.append((*PUBLISHED_PILL[p["n"]], None))
        body = [f"**{nt} of {len(p['boxes'])}** boxes ticked"]
        for t, line in p["boxes"]:
            if not t:
                body.append(f"[[amber|Not ticked:]] “{records.plain(line)}”")
        if p["n"] in PHASE_NOTES:
            body.append(f"“{PHASE_NOTES[p['n']]}”")
        body.append(f"**Done when** {records.plain(p['done'][0])}")
        specs.append((f"{p['n']} · {p['title']}", pills, body, "teal" if p["n"] in all_ticked else "amber"))
    ch = max(pcard(c, 0, 0, cw, t, pl, b, a, draw=False, size=13.5) for t, pl, b, a in specs)
    for i, (t, pl, b, a) in enumerate(specs):
        x = X0 + i * (cw + GAP)
        pcard(c, x, y, cw, t, pl, b, a, h=ch, size=13.5, anchor=f"phase-{phases[i]['n']}",
              dash=None if a == "teal" else "7 4")
        if i:
            c.arrow([(x - GAP + 4, y + 28), (x - 5, y + 28)], "grey")
    y += ch
    # the lane: requirements each phase answers
    LANE_TOP = y + 30
    h1req = poster_link("H1", "requirements")
    lane_h = 0
    cells = []
    for p in phases:
        rows, px = 1, 0
        places = []
        for r in answers[p["n"]]:
            pw = text_width(f"Requirement {r}", 11.5, True) + 18
            if px and px + pw > cw - 24:
                rows, px = rows + 1, 0
            places.append((px, rows - 1, r))
            px += pw + 8
        cells.append(places)
        lane_h = max(lane_h, rows * 28 + 20)
    for i, places in enumerate(cells):
        x = X0 + i * (cw + GAP)
        c.line(x + cw / 2, y, x + cw / 2, LANE_TOP, "line", 1.6)
        c.rect(x, LANE_TOP, cw, lane_h, "grey", tint=False)
        for px, row, r in places:
            c.pill(x + 12 + px, LANE_TOP + 11 + row * 28, f"Requirement {r}", "blue", 11.5)
    y = LANE_TOP + lane_h + 16
    lane = ("**Under each phase, the requirements it answers** (PLAN.md, Requirements: the # and Phase columns, "
            f"read when this is built). **{len(reqs)} requirements.** The table itself, with each requirement's words and its decision, is "
            f"drawn whole on {linked(h1req, 'H1')}. ")
    lane += " ".join(f"Requirement {num}'s Phase cell is “{cell}”, not a phase number." for num, cell in odd)
    lane += (" Every phase is named by at least one requirement." if not no_req else
             f" [[amber|No requirement names phase {phase_list(no_req)}.]]")
    y += c.para(X0, y, WW, lane, 14.5, "muted") + 44

    # ---- band 2: every checkbox line
    y = band(c, X0, y, f"Every checkbox line of every phase: {boxes} lines, {ticked} ticked, {boxes - ticked} not "
             "(PLAN.md, Phases)")
    y += c.para(X0, y, WW, "Each line as the plan writes it, with its tick as PLAN.md has it when this is built. "
                "**A real run** is the diagram's own column: it marks the lines that have the word “real”, the "
                "plan's way of saying something was run with a real key or on the real site. A ticked one is "
                "**tried**; an unticked one is **untested**.", 14.5, "muted") + 16
    TG = 48
    tw = (WW - TG) / 2
    cols = [("Phase", 250, {"bold": True}), ("The line, as written", tw - 250 - 130 - 170), ("Ticked", 130),
            ("A real run", 170)]

    def rows_of(ps):
        out = []
        for p in ps:
            for k, (t, line) in enumerate(p["boxes"]):
                real = re.search(r"\breal\b", line)
                cells_ = [linked(f"#phase-{p['n']}", f"{p['n']} · {p['title']}") if k == 0 else "",
                          records.plain(line),
                          "[[teal|ticked]]" if t else "[[amber|not ticked]]",
                          ("[[green|tried]]" if t else "[[amber|untested]]") if real else ""]
                out.append(cells_ if t else {"cells": cells_, "accent": "amber"})
        return out

    half = next(i for i in range(1, n) if sum(len(p["boxes"]) for p in phases[:i]) >= boxes / 2 - 2)
    hl = c.table(X0, y, cols, rows_of(phases[:half]), size=S, anchor="boxes")
    hr = c.table(X0 + tw + TG, y, cols, rows_of(phases[half:]), size=S)
    y += max(hl, hr) + 16
    p11 = (f"**Phase 11's unticked box** points at `diagrams/findings-2026.12.17.md`, which lists what drawing the "
           f"first five diagrams found. Its last ticked box says “{records.plain(by_n[11]['boxes'][-2][1])}”: "
           f"ADR 15's table lists {len(listed_ids)} diagrams, and {len(drawn)} of them have a module in "
           "`diagrams/ace/src` as this one is built"
           + (" (the diagram's own count)." if len(drawn) == len(listed_ids) else
              f" [[amber|(the diagram's own count; without one: {', '.join(i for i in listed_ids if i not in have)})]].")
           + f" Under the table ADR 15 names {len(LATER_IDS)} added later, {' and '.join(LATER_IDS)}, and each has a "
           f"module too: {len(have)} in all, the Status line's “{STATUS_DIAGRAMS}”.")
    y += c.para(X0, y, WW, p11, 14.5, "muted") + 10
    p12 = ("**Phase 12's last box** is the first release, now ticked. ADR 16, First release: “"
           + records.plain(ADR16_RELEASED) + "” `diagrams/README.md`: “" + DIAGRAMS_README_RELEASE.replace("*", "")
           + "”. Its three boxes on GitHub (“" + records.plain(by_n[12]["boxes"][3][1]) + "”; “"
           + records.plain(by_n[12]["boxes"][4][1]) + "”; “" + records.plain(by_n[12]["boxes"][5][1])
           + "”) are the records' statements of what was done and run there: the diagram reads the files in the "
           "tree, and no setting, run or release on GitHub.")
    y += c.para(X0, y, WW, p12, 14.5, "muted") + 10
    p13 = ("**Phase 13's last box** is “" + records.plain(by_n[13]["boxes"][-1][1]) + "”, ticked: ADR 17's own file "
           f"states **{adrs[17]['status']}**. Its other five boxes say the logging is built and its tests exist; "
           "no line of the plan or the README says the log in the terminal was read on a real run, so phase 13 is not "
           "drawn tried.")
    y += c.para(X0, y, WW, p13, 14.5, "muted") + 10
    p14 = ("**Phase 14's last box** is “" + records.plain(by_n[14]["boxes"][-1][1]) + "”, ticked. That is a run for "
           "real, so the log in the browser's console is drawn **tried**, for what the box says and no more: one "
           "browser, the start-up lines and each new request. The box does not say the backend's level, that a "
           "reader reconnected or fell behind, or that a fifth reader was refused; those are tested, with no model. "
           "The diagram ran no browser. B6 draws ADR 18 whole.")
    y += c.para(X0, y, WW, p14, 14.5, "muted") + 10
    b15 = by_n[15]["boxes"]
    p15 = ("**Phase 15's last two boxes** are “" + records.plain(b15[-2][1]) + "” and “"
           + records.plain(b15[-1][1]) + "”, both ticked. Each is a run for real, so the four opponents are drawn "
           "**tried**, for what the boxes say and no more: they do not name the models, the levels or how the games "
           "went. The Status line says the same: “" + mp[-1].group(2) + "”. The tries are the plan's record; the "
           "diagram ran no game. “"
           + records.plain(b15[2][1]) + "” and “" + records.plain(b15[3][1]) + "” are tests and a measurement the "
           "plan states; the diagram ran neither. B7 draws ADR 19 whole.")
    y += c.para(X0, y, WW, p15, 14.5, "muted") + 10
    b16 = by_n[16]["boxes"]
    p16 = ("**Phase 16's unticked box** is “" + "”, “".join(records.plain(x) for t, x in b16 if not t)
           + "”, so AI analysis from inside a container is drawn **untested**. The image is drawn **built**, and "
           "**tried** for what three ticked boxes say and no more: “" + records.plain(b16[6][1]) + "”; “"
           + records.plain(b16[8][1]) + "”; “" + records.plain(b16[9][1]) + "”. The Status line: “"
           + records.plain(mo[1].group(2)) + "”. The runs and the measurements are the plan's and ADR 20's; the "
           "diagram built no image, ran no container and read no tag, run or registry. B8 draws ADR 20 whole.")
    y += c.para(X0, y, WW, p16, 14.5, "muted") + 10
    b17 = by_n[17]["boxes"]
    p17 = (f"**Phase 17's {sum(1 for t, _ in b17 if not t)} unticked boxes** are “"
           + "”; “".join(records.plain(x) for t, x in b17 if not t)
           + "”. So the hosted copy is drawn **built**, **tested** for what the Testing bullet says (a pretend sign-in "
           "provider, and no test that reaches AWS), and **tried** for what six of its ticked boxes state: “"
           + records.plain(b17[9][1]) + "”; “" + records.plain(b17[10][1]) + "”; “" + records.plain(b17[11][1])
           + "”; “" + records.plain(b17[12][1]) + "”; “" + records.plain(b17[17][1]) + "”; “"
           + records.plain(b17[13][1]) + "”. So it was applied three times: on 2026.12.19, and taken down the "
           "same day, again on 2026.12.21 with 0.4.1, and again on 2026.12.22 with 0.4.2 and the heartbeat alarm. "
           "Both sign-ins, and the second and third applies, are the operator's report; no box says anyone signed in "
           "on the third. The alarm is drawn **tried**, for what its box says and no more: it read OK, and both "
           "emails arrived when the operator set it off by hand, not when the copy failed. The Status line: “"
           + records.plain(mo[2].group(2))
           + "”. Requirement 20 names phase 17. The diagram applied nothing and reached no account. B9 draws ADR 21 "
           "whole.")
    y += c.para(X0, y, WW, p17, 14.5, "muted") + 10
    b18 = by_n[18]["boxes"]
    p18 = (f"**Phase 18's {len(b18)} boxes are all ticked**, and two of them are tries: “"
           + records.plain(b18[5][1]) + "” and “" + records.plain(b18[6][1])
           + "”. Each is a run for real, so the selected piece is drawn **built**, **tested** and **tried**, for what "
           "the two boxes say and no more: one operator, on 2026.12.21, on the hosted copy running 0.4.1. They do not "
           "name the provider, the model or the positions, and “all pass” is the operator's report. Its other "
           f"{len(b18) - 2} boxes say what is built and that its image is published, and the Testing section's "
           "tests use a fake model. The Status line: “" + records.plain(mt.group(2)) + "”. Requirement "
           + " and ".join(answers[18]) + " names phase 18, "
           f"and ADR 22's own file states **{adrs[22]['status']}**. The tries are the plan's record; the diagram ran "
           "no browser and no model.")
    y += c.para(X0, y, WW, p18, 14.5, "muted") + 10
    b19 = by_n[19]["boxes"]
    p19 = (f"**Phase 19's {len(b19)} boxes are all ticked**, and four of them state runs for real: “"
           + records.plain(b19[3][1]) + "”; “" + records.plain(b19[5][1]) + "”; “" + records.plain(b19[6][1])
           + "”; “" + records.plain(b19[8][1])
           + "”. So the deploy from GitHub is drawn **built** and **tried**, for what those boxes say and no more: "
           "two deploys on one day, one started by hand and one by its tag, after four runs that failed before a "
           "plan. The applying and the environments are the operator's report; the runs' numbers are GitHub's. "
           "**Untested**, as no box says otherwise: going back, and a plan stopped on GitHub for changing more "
           "than the server. No automated test covers any of it: the Testing section says “"
           + TESTING_NO_DEPLOY + "”. The Status line: “" + records.plain(mp[4].group(2))
           + "”. Requirement " + " and ".join(answers[19]) + " names phase 19, and ADR 23's own file states "
           f"**{adrs[23]['status']}**. The diagram ran no workflow and reached no account.")
    y += c.para(X0, y, WW, p19, 14.5, "muted") + 44

    # ---- band 3: testing
    y = band(c, X0, y, "How the plan says the app is tested (PLAN.md, Testing)")
    y += c.para(X0, y, WW, "One card for each bullet, quoted whole. The pill is the diagram's reading of the bullet "
                "in ADR 15's words: **built** is code that exists, here files in the tree; **tested** is the automated "
                "tests, which use a fake model; **tried** is a run "
                "for real, and only where the plan or the README says one happened; **untested** is built and "
                "never run for real.", 14.5, "muted") + 16
    wasm = "`test_cases_in_wasm` in `backend/tests/test_policy.py`"
    notes = {
        "Backend": ["The diagram did not match the list of what is covered against the test files."],
        "Policies": [f"**Checked when this is built:** `policies/agents` holds {len(policy_files)} `.rego` files, and "
                     f"{wasm} exists.",
                     "**The diagram's own observation.** The phases' boxes name fewer: “"
                     + records.plain(next(l for _, l in phases[3]["boxes"] if "agent policies" in l))
                     + "” (phase 4) and “" + records.plain(next(l for _, l in phases[4]["boxes"] if "policy" in l))
                     + "” (phase 5) and “" + records.plain(next(l for _, l in by_n[18]["boxes"] if "policy" in l))
                     + "” (phase 18). No box names the three Reference policies."],
        "The bot's chess": ["**Checked when this is built:** `backend/tests/test_bot.py` has "
                            "`test_a_broken_rule_is_caught`, and a test named for the reference positions and one "
                            "for the played games; B7 names them. The diagram did not read what they assert, or run "
                            "them.",
                            "PLAN.md, phase 15, ticks “" + records.plain(by_n[15]["boxes"][2][1]) + "”. B7 draws "
                            "what is compared."],
        "Diagrams": ["**Checked when this is built:** `backend/tests/test_diagrams.py` exists."],
        "On GitHub": ["**Checked when this is built:** `.github/workflows/checks.yml` has the jobs `backend`, "
                      "`frontend`, `image` and `deploy`, and `diagrams.yml` has `regenerate`. ADR 16 names the first "
                      "two and `regenerate` (Workflows; Rulesets, row 03); ADR 20 adds `image` and ADR 21 `deploy`. "
                      "The bullet names neither the image nor the description. The diagram did not read "
                      "what the jobs run.",
                      "**Tried**, as the records say: PLAN.md, phase 12, ticks “"
                      + records.plain(by_n[12]["boxes"][4][1]) + f"”. ADR 16, Consequences: “{ADR16_FIRST_RUN}” "
                      "The diagram did not see a run.",
                      f"ADR 16, Consequences, of a push that breaks a check: “{ADR16_NOT_BLOCKED}”"],
        "The hosted mode": [f"**Checked when this is built:** `backend/tests/test_hosted.py` holds {HOSTED_TESTS} "
                            "test functions. The diagram did not read what they assert; B9 names what ADR 21 says "
                            "they cover.",
                            "**Tried**, as the plan says: PLAN.md, phase 17, ticks “"
                            + records.plain(by_n[17]["boxes"][11][1]) + "” and “"
                            + records.plain(by_n[17]["boxes"][12][1]) + "”. It leaves unticked “"
                            + records.plain(by_n[17]["boxes"][13][1]) + "” and “"
                            + records.plain(by_n[17]["boxes"][14][1]) + "”."],
        "The image": ["**Checked when this is built:** `checks.yml` has a job `image`, and `docker/try_image.py` "
                      "exists. The diagram did not read what they do; B8 does.",
                      "**Tried**, as the plan says: PLAN.md, phase 16, ticks “"
                      + records.plain(by_n[16]["boxes"][8][1]) + "”, and “" + records.plain(by_n[16]["boxes"][6][1])
                      + "”. The diagram did not see a run."],
        "Logging": [f"**Checked when this is built:** `backend/tests/test_logs.py` holds {LOG_TESTS} test functions, "
                    "and `test_key_never_leaks` in `test_analysis.py` sets the log to `TRACE`. The diagram did not "
                    "read what they assert.",
                    "PLAN.md, phase 13, ticks “" + records.plain(by_n[13]["boxes"][4][1]) + "”, and phase 14 “"
                    + records.plain(by_n[14]["boxes"][4][1]) + "”: `test_the_stream_never_carries_a_key` exists in "
                    "`test_logs.py`, and `frontend/src/app/backendLog.test.ts` exists.",
                    "Phase 14's last box is a try in a real browser, which is **tried**, not this bullet's tests."],
        "Keys": ["**Checked when this is built:** `test_key_never_leaks` exists in "
                 "`backend/tests/test_analysis.py`. The diagram did not read what it asserts."],
        "Live check": [
            "**Groq: tried**, for what the records say. "
            f"Open questions: “{records.plain(questions[0][0])}”. README.md: “{README_REAL}”",
            "**Mammouth: tried.** Phase 3's ticked box, “"
            + records.plain(phases[2]["boxes"][0][1]) + "”, and phase 10's, “"
            + records.plain(phases[9]["boxes"][-1][1]) + "”. No line says the full run this bullet lists (load a "
            "PGN, analyze, ask a question, export) was made in one go, on Mammouth or on Groq.",
            "**Ollama** was also run for real (README.md), and phase 6 is done when “"
            + records.plain(phases[5]["done"][0]) + "” This bullet does not name it."],
        "Browser": ["No box, and no other line of the plan or the README, says all four were looked at in a "
                    "browser, by a person or by a test. Phase 14's last box is a try in a real browser of the log "
                    "alone.",
                    "**Tried**, as the plan says, for one panel and one chat question: PLAN.md, phase 18, ticks “"
                    + records.plain(by_n[18]["boxes"][5][1]) + "” and “" + records.plain(by_n[18]["boxes"][6][1])
                    + "”. They are the operator's report; they name no other panel, no highlight and no automatic "
                    "toggle. The diagram ran no browser.",
                    "README.md, Develop, also runs `npm test` and `ruff check .`; this section names neither."],
    }
    tspecs = []
    for (label, text), (_, pills, why) in zip(plan["tests"], TESTING):
        acc = ("teal" if pills in (("tested",), ("built", "tried")) else "green" if label == "Live check"
               else "amber" if label in ("The image", "The hosted mode") else "grey")
        tspecs.append((label, pills, [f"“{records.plain(text)}”", why] + notes[label], acc))
    TGAP = 26
    tcw = (WW - (len(tspecs) - 1) * TGAP) / len(tspecs)
    th = max(pcard(c, 0, 0, tcw, t, pl, b, a, draw=False) for t, pl, b, a in tspecs)
    for i, (t, pl, b, a) in enumerate(tspecs):
        pcard(c, X0 + i * (tcw + TGAP), y, tcw, t, pl, b, a, h=th, dash="7 4" if a == "amber" else None)
    y += th + 44

    # ---- band 4: not in the first version, and the open questions
    LW = 760
    RX = X0 + LW + 60
    RW = X1 - RX
    y0 = band(c, X0, y, "Not in the first version (PLAN.md)")
    band(c, RX, y, f"Open questions: {len(questions)} (PLAN.md, Open questions, the table whole)", status="open")
    yl = y0
    for item in plan["nots"]:
        yl += pcard(c, X0, yl, LW, records.plain(item), (("Not in the first version", "red", "2 3"),), [], "red",
                    dash="2 3") + 14
    yl += c.para(X0, yl, LW, "The plan gives no reason or date for any of the three. On the third use: README.md "
                 "says of the bookmark, “Never use it for a game that is still being played, including "
                 "correspondence games.”", 14, "muted")
    qcols = [("Question", RW - 420), ("Settle by", 420, {"bold": True})]
    yr = y0 + c.table(RX, y0, qcols, [[records.plain(q), records.plain(s)] for q, s in questions], size=14.5,
                      accent="red", anchor="open-questions") + 14
    yr += c.para(RX, yr, RW, "**The diagram's own grouping.** Rows 1 and 2 wait for keys: row 1 is why OpenRouter, "
                 "Gemini and OpenAI are drawn **untested**, and Groq and Anthropic **tried**. Row 3 stands before "
                 "phase 9's unticked box, the try on Lichess.", 14, "muted")
    y = max(yl, yr) + 44

    # ---- band 5: architecture and layout, as the plan states them
    y = band(c, X0, y, "The architecture and the folders, as the plan states them (PLAN.md, Architecture; Project "
             "layout)")
    b1a, b1f = poster_link("B1", "plan-architecture"), poster_link("B1", "folders")
    y += c.para(X0, y, WW, f"The plan's two text blocks, line for line, and its table of groups, whole. The picture "
                f"of the system is {linked(b1a, 'B1')}; the folders against the tree are on "
                f"{linked(b1f, 'B1')}. **Checked when this is built:** each of the {len(folders)} folders the Project "
                "layout names, with its braces expanded, exists in the tree"
                + ("." if not MISSING_FOLDERS else f", except {', '.join(MISSING_FOLDERS)}."), 14.5, "muted") + 16
    AW, PW = 1010, 640
    GX = X0 + AW + 36
    GW = WW - AW - PW - 72
    PX = GX + GW + 36
    gcols = [("Group", 250, {"bold": True}), ("Panels", 400), ("Model requests", GW - 650)]
    grows = [[records.plain(x) for x in r] for r in groups]
    gh = c.table(0, 0, gcols, grows, size=S, draw=False)
    hh = max(mono_card(c, 0, 0, AW, "", plan["arch"], "", draw=False),
             mono_card(c, 0, 0, PW, "", plan["layout"], "", draw=False), gh)
    mono_card(c, X0, y, AW, "Architecture", plan["arch"], "PLAN.md, Architecture: the block, as written", "teal",
              h=hh)
    c.table(GX, y, gcols, grows, size=S, anchor="groups")
    c.para(GX, y + gh + 12, GW, "PLAN.md, Architecture: the table, whole. The agents and their groups are drawn on "
           "B3.", 13, "muted")
    mono_card(c, PX, y, PW, "Project layout", plan["layout"], "PLAN.md, Project layout: the block, as written",
              "grey", h=hh)
    y += hh + 30
    return c

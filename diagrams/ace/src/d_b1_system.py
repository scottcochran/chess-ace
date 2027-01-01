"""B1 — The system: a page, a backend, an engine, policies and a cache.

What the parts of the running app are, what runs where, and what moves between them, as ADRs 1, 2, 3, 5 and 6, the
plan's Architecture and Project layout sections and the README say; ADRs 4, 9 and 14 for the outside services.

Reads at build time, and fails the build when one moves:
  - docs/adr: the Status line of every record drawn (ADR_STATUS)
  - the tables of ADR 2, ADR 4, ADR 5 (Checks), ADR 6, ADR 14 (the two tablebase sources) and PLAN.md's Architecture
    table: their header rows and row counts (TABLES); the cells are drawn as read
  - PLAN.md: its Status line (PLAN_STATUS), the Architecture sketch (PLAN_SKETCH), the folders its Project layout
    names (PLAN_BACKEND, PLAN_FRONTEND, PLAN_POLICIES) and the first Open question (PLAN_OPEN)
  - README.md: the sentence on which providers were run with real models (README_TRIED)
  - the working tree: the folders of backend/ace, frontend/src and policies (BACKEND_PACKAGES, FRONTEND_FOLDERS,
    POLICY_FOLDERS)

Amended 2026.12.21 for the second apply: PLAN.md's Status line and ADR 21's "Done since" say the description was
applied again on 2026.12.21 with `app-v0.4.1`, and the Status line says phase 18 was tried on that hosted copy.

Amended 2026.12.22 for the third apply: PLAN.md's Status line and ADR 21's Decision and "Done since" say the
description was applied on 2026.12.22 with `app-v0.4.2` and a heartbeat alarm, whose emails arrived; ADR 21 now
begins "Built, and deployed three times".


Amended 2026.12.23: PLAN.md's Status line now ends with ADRs 1 to 22 accepted and ADR 23 proposed. B1 holds the
line and draws nothing new for it.

Amended 2026.12.23 again, ADR 23 accepted: the Status line now has a sentence on phase 19 and ends "All twenty-three
ADRs are accepted." B1 holds the line and draws nothing new for it.

Amended 2026.12.23 a third time, for the first deploy from GitHub: the Status line says phase 19 deployed
`app-v0.5.1` when started by hand, and that a deploy started by a tag is built and not yet tried. B1 holds the line
and draws nothing new for it.

Amended 2026.12.23 a fourth time: the Status line says phase 19 also deployed `app-v0.5.3` when started by its tag.
B1 holds the line and draws nothing new for it.

Amended 2026.12.23 for ADR 24, a proposal: the Status line ends with ADRs 1 to 23 accepted and ADR 24 proposed. B1
holds the line and draws nothing new for it.

Amended 2026.12.23 again, ADR 24 accepted: the Status line has a sentence on phase 20, decided and not yet built, and
ends "All twenty-four ADRs are accepted." B1 holds the line and draws nothing new for it.

Amended 2026.12.23 a sixth time, phase 20 built: the Status line says phase 20 is built and tested, and not yet tried
with a real model. B1 holds the line.

Amended 2026.12.24: ADR 6 has a second amendment after ADR 21's, on what is kept in the cache for chat. B1 holds the
paragraph and draws nothing new for it; B2 draws it.

Amended 2026.12.24 for ADR 25, a proposal: the Status line ends with ADRs 1 to 24 accepted and ADR 25 proposed. B1
holds the line and draws nothing new for it.

Amended 2026.12.24 again, ADR 25 accepted: the Status line has a sentence on phase 21, decided and not yet built, and
ends "All twenty-five ADRs are accepted." B1 holds the line and draws nothing new for it.

Amended 2026.12.24 a third time, phase 21 built: the Status line's sentence on phase 21 says it is built and tested,
and not yet tried by a person. B1 holds the line and draws nothing new for it.

Amended 2026.12.31 for phase 22: PLAN.md's Status line has a sentence on the evaluation bars and ends "All twenty-six
ADRs are accepted." B1 holds the line and draws nothing new for it: the bars use the analysis Stockfish that B1
already draws, through a new address that B1 does not list."""
import re

import records
from lib import STATUS, Canvas, linked, poster_link, text_width

ID, SLUG = "B1", "system"
RECORDS = ("ADR-1", "ADR-6")      # drawn in full here: Context, Decision, Consequences, Alternatives

W = 3000
S = 14            # body size for the bands
SP = 13.5         # body size inside the picture

# ---------------------------------------------------------------------------------------------- expectations
# The status each record's own file states, 2026.12.22.
ADR_STATUS = ((1, "Accepted"), (2, "Accepted"), (3, "Accepted"), (4, "Accepted"), (5, "Accepted"), (6, "Accepted"),
              (9, "Accepted"), (14, "Accepted"), (20, "Accepted"), (21, "Accepted"), (22, "Accepted"))
# The folders in the working tree (directories only, `__pycache__` ignored), sorted.
BACKEND_PACKAGES = ("agents", "api", "bot", "facts", "games", "graph", "hosted", "policy", "providers", "reference")
FRONTEND_FOLDERS = ("ace-panels", "app", "board")
POLICY_FOLDERS = ("agents", "cases", "config", "lib", "tests")
# The folders PLAN.md's Project layout names, in its order.
PLAN_BACKEND = ("api", "graph", "agents", "facts", "providers", "policy", "games", "reference", "bot", "hosted")
PLAN_POLICIES = ("lib", "agents", "cases", "config", "tests")
PLAN_FRONTEND = ("board", "ace-panels", "app")
PLAN_STATUS = ("**Status:** phases 1 to 8 and 10 are built. Phase 9 is built but not yet tried on Lichess. Phase 11 "
               "has all eighteen diagrams, with some findings still to settle. Phase 12 has published the repository, "
               "its checks and the first release of the diagrams. Phase 13 has console logging, and phase 14 shows the "
               "log in the browser's console. Phase 15 adds four bot opponents, each tried in a real "
               "game. Phase 16 adds a Docker image, first published as `app-v0.2.0`. Phase 17 adds a hosted mode for "
               "invited users, published in the image as `app-v0.3.0`, and its description for AWS, which was applied "
               "on 2026.12.19, signed in to, and taken down the same day, and applied again on 2026.12.21 with "
               "`app-v0.4.1` and on 2026.12.22 with `app-v0.4.2` and a heartbeat alarm, whose emails arrived. Phase 18 "
               "describes the piece you click in a panel of its own; it is built, tested, and tried in a browser and "
               "with a real model on that hosted copy. Phase 19 deploys a release to the hosted copy from GitHub after an "
               "approval; it deployed `app-v0.5.1` on 2026.12.23 when started by hand, and `app-v0.5.3` the same day "
               "when started by its tag. Phase 20 checks what a chat reply says against the position; it "
               "is built and tested, and not yet tried with a real model. Phase 21 shows attacks and "
               "control on the board; it is built and tested, and not yet tried by a person. Phase 22 shows three "
               "evaluation bars beside the board; it is built and tested, and not yet tried by a person. All "
               "twenty-six ADRs are accepted. "
               "See the [README](README.md) to run the app.")
# ADR 1, Decision: the paragraph after its Network bullet, a line of the file
A1_AMENDED = ("**Amended by [ADR 20](0020-docker-image.md):** `127.0.0.1` is now the default, not the only address. "
              "`ACE_HOST` can change it, which the Docker image needs, and the backend warns when it is set outside a "
              "container. The check of the two headers is unchanged.")
A1_AMENDED_21 = ("**Amended by [ADR 21](0021-multi-user-cloud-deployment.md):** the app can also run as a hosted copy, "
                 "`ACE_MODE=hosted`, where every request to the API needs a signed-in user as well as an allowed "
                 "`Host` and `Origin`. The local app is unchanged.")
# ADR 6, Decision: its last paragraph, a line of the file
A6_AMENDED = ("**Amended by [ADR 21](0021-multi-user-cloud-deployment.md):** on a hosted copy the cache is shared by "
              "all users and records nobody's name, and the button to clear it is not offered.")
# ADR 6, Decision: the paragraph after that, the amendment of 2026.12.24, a line of the file
A6_AMENDED_SHOWN = ("**Amended 2026-12-24:** the sections a group's panels last showed are kept in the cache as well, "
                    'beside the AI text and under the same key, for chat ([ADR 3](0003-langgraph-agent-topology.md)). A '
                    'group with one unusable section is still not kept for reuse, and is asked for again. Its usable '
                    'sections are shown, and chat is now given them: before, chat saw none of that group. When a request '
                    'to the model fails, the panels show the error and chat is given nothing for that group.')
# ADR 21 (drawn whole on B9): the sentences quoted here, each in the record word for word
A21_SAID = ("**Built, and deployed three times.** The hosted mode is tested with a pretend sign-in provider, and the "
            "published image starts as a hosted copy that lets nobody in.",
            "was applied to an AWS account on 2026-12-19, the operator signed in through Cognito, and it was taken "
            "down the same day.",
            "| Stockfish | A pool of processes for analysis and a pool for the bot. A request waits for a free one "
            "and gives it back however it ends |",
            "| Keys | Each user types their own. A key is held in memory, under that user, and is gone when the "
            "backend restarts or the user's last session ends, by signing out or by running out. A session that runs "
            "out is noticed within a minute |",
            "[ADR 1](0001-local-web-app.md) built the app for one person on one machine and said: \"Hosting the app "
            "later would need new decisions on accounts, key storage and cost.\" This record makes them.",
            "On 2026-12-21 it was applied again with `app-v0.4.1`: signed out, the page answered over HTTPS as "
            "`v0.4.1` and refused settings and logs, and the operator signed in and used it.",
            "On 2026-12-22 it was applied a third time, with `app-v0.4.2` and the heartbeat alarm: the alarm read OK, "
            "and when the operator set it off by hand both of its emails arrived.")
A1_NETWORK = ("- **Network:** the backend listens on `127.0.0.1` only and rejects requests whose `Host` or `Origin` "
              "header is not on its allowed list.")
# ADR 20 (drawn whole on B8): the sentences quoted here, each in the record word for word
A20_SAID = ("**Build one image that holds the backend, the built page, the policy bundle and Stockfish. Running from "
            "the tree stays as it is; the image is a second way to run the same code.**",
            "- **Two new settings, `ACE_HOST` and `ACE_PORT`.** The defaults stay `127.0.0.1` and `8000`. The image "
            "sets `ACE_HOST=0.0.0.0`, the only address a published port can reach.")
# ADR 19 (drawn whole on B7): the sentences quoted here, each in the record word for word
A5_COUNT = ("There are fifteen: the nine checklist agents, the three optional reference agents of ADR 14, the selected "
            "piece's agent of ADR 22, chat, and the bot opponent of ADR 19.")
# ADR 22, AI analysis, policy and chat: the sentence the caption of the plan's table rests on, a part of one line
A22_ASKED = ("It is asked only by the card's own button, **Analyze this piece**, at one model request per piece.")
A19_SAID = ("**The bot has its own Stockfish process.**",
            "The engine that works out the facts keeps its full strength, its fixed search and its saved results.",
            "- A second Stockfish process runs while a game against Stockfish is on.",
            "`POST /api/v1/bot/move` takes the position, the earlier positions, and the opponent",
            "the backend holds no game: each call stands alone.")
PLAN_SKETCH = (
    "React page (board, move list, 9 panels, 3 optional ones and the Piece panel, chat, files, settings, play "
    "against a bot)",
    "   | REST + server-sent events, 127.0.0.1 only",
    "FastAPI",
    "   |- LangGraph: facts -> pre-checks -> 3 group calls, or 4 with a Reference panel -> post-checks -> panels",
    "   |- The same graph, on request: facts -> pre-check -> 1 call about the selected piece -> post-check -> Piece "
    "panel",
    "   |- LangGraph: facts -> bot/pre -> the policy, Stockfish or the model chooses -> bot/post -> the bot's move",
    "   |- python-chess + Stockfish, and a second Stockfish for the bot",
    "   |- OPA policy bundle (Wasm, evaluated in the backend)",
    "   '- SQLite cache",
)
PLAN_OPEN = (
    "Do OpenRouter, Gemini and OpenAI work? They have been tested only with pretend replies. Groq, Anthropic and "
    "several Mammouth models were tried on 2026.12.18, and analysis, chat and the bot opponent worked with each",
)
README_TRIED = "Only Mammouth, Ollama, Groq and Anthropic have been tested with real models so far."
# (file, the line the table follows, its header row, its number of rows)
TABLES = {
    "adr2": ("docs/adr/0002-engine-grounded-facts.md", "## Decision", ["Group", "Agent", "Facts"], 9),
    "adr4": ("docs/adr/0004-model-providers-and-keys.md", "## Decision", ["Preset", "Starting model", "Key"], 5),
    "adr5": ("docs/adr/0005-opa-policy-per-agent.md", "### Checks", ["Check", "Question"], 8),
    "adr6": ("docs/adr/0006-analysis-trigger-and-cache.md", "## Decision", ["Cache", "Key"], 3),
    "plan": ("PLAN.md", "## Architecture", ["Group", "Panels", "Model requests"], 7),
}
ADR14 = "docs/adr/0014-optional-reference-cards.md"
ADR14_SOURCES_LEAD = "**Two sources.**"
ADR14_SOURCES_HEAD = ["", "Lichess tablebase (suggested)", "Files on this computer"]
ADR14_SOURCES_ROWS = 3


# ---------------------------------------------------------------------------------------------- reads
def folders(rel):
    p = records.ROOT / rel
    if not p.is_dir():
        raise records.RecordError(f"{rel}: no such folder")
    return tuple(sorted(d.name for d in p.iterdir() if d.is_dir() and d.name != "__pycache__"))


def table(key):
    rel, heading, head, n = TABLES[key]
    found, rows = records.md_table(rel, heading)
    records.expect(f"{rel}: the columns of the table under {heading!r}", found, head)
    records.expect(f"{rel}: the rows of the table under {heading!r}", len(rows), n)
    return [[records.plain(c) for c in r] for r in rows]


def table_after(rel, lead):
    """The table that follows the one line starting with `lead`."""
    lines = records.read(rel).split("\n")
    at = [i for i, ln in enumerate(lines) if ln.startswith(lead)]
    if len(at) != 1:
        raise records.RecordError(f"{rel}: {len(at)} lines start with {lead!r}, the diagram expects one")
    rows = []
    for ln in lines[at[0] + 1:]:
        if ln.startswith("|"):
            rows.append([c.strip() for c in ln.strip().strip("|").split("|")])
        elif rows or ln.strip():
            break
    if len(rows) < 3 or not set("".join(rows[1])) <= set("-: "):
        raise records.RecordError(f"{rel}: no table after {lead!r}")
    return rows[0], [[records.plain(c) for c in r] for r in rows[2:]]


def plan_layout():
    text = records.read("PLAN.md")
    found = [re.findall(pat, text, re.M) for pat in (r"^  ace/\{([^}]*)\}/$", r"^frontend/src/\{([^}]*)\}/$",
                                                     r"^policies/\{([^}]*)\}/$")]
    if any(len(f) != 1 for f in found):
        raise records.RecordError("PLAN.md: Project layout does not name ace/{...}/, frontend/src/{...}/ and "
                                  "policies/{...}/ once each")
    return tuple(tuple(f[0].split(",")) for f in found)


def plan_sketch():
    lines = records.read("PLAN.md").split("\n")
    i = lines.index("## Architecture") if "## Architecture" in lines else -1
    if i < 0 or lines[i + 2] != "```text":
        raise records.RecordError("PLAN.md: no sketch under ## Architecture")
    return tuple(lines[i + 3:lines.index("```", i + 3)])


# ---------------------------------------------------------------------------------------------- layout helpers
def row_at(c, y, items, size=S):
    """Cards of equal height, MEASURED OVER EVERY CARD IN THE ROW. items: (x, w, title, body, accent, kwargs).
    Returns the height."""
    def measure(w, t, b, k):
        return c.card(0, 0, w, t, b, draw=False, size=size, **{a: v for a, v in k.items() if a != "anchor"})
    h = max(measure(w, t, b, k) for _, w, t, b, _, k in items)
    for x, w, t, b, acc, k in items:
        c.card(x, y, w, t, b, accent=acc, h=h, size=size, **k)
    return h


def row_cards(c, x, y, w, gap, specs, size=S):
    n = len(specs)
    cw = (w - (n - 1) * gap) / n
    return row_at(c, y, [(x + i * (cw + gap), cw, t, b, acc, k) for i, (t, b, acc, k) in enumerate(specs)], size)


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
    """items: (label, key, extra). Wraps at x1. Returns the y below."""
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


# ---------------------------------------------------------------------------------------------- the diagram
def build():
    # ---- reads and checks
    adrs = {a["n"]: a for a in records.adrs()}
    records.expect("docs/adr: the status of the records B1 draws",
                   tuple((n, adrs[n]["status"]) for n, _ in ADR_STATUS if n in adrs), ADR_STATUS)
    records.expect("backend/ace: its folders", folders("backend/ace"), BACKEND_PACKAGES)
    records.expect("frontend/src: its folders", folders("frontend/src"), FRONTEND_FOLDERS)
    records.expect("policies: its folders", folders("policies"), POLICY_FOLDERS)
    plan_b, plan_f, plan_p = plan_layout()
    records.expect("PLAN.md, Project layout: the folders of policies", plan_p, PLAN_POLICIES)
    records.expect("PLAN.md, Project layout: the folders of backend/ace", plan_b, PLAN_BACKEND)
    records.expect("PLAN.md, Project layout: the folders of frontend/src", plan_f, PLAN_FRONTEND)
    records.expect("PLAN.md, Architecture: the sketch", plan_sketch(), PLAN_SKETCH)
    plan_lines = records.read("PLAN.md").split("\n")
    records.expect("PLAN.md: its Status line", plan_lines[4], PLAN_STATUS)
    if A5_COUNT not in records.plain(records.read("docs/adr/0005-opa-policy-per-agent.md")):
        raise records.RecordError(f"ADR 5: no longer says {A5_COUNT!r}")
    a1 = records.read("docs/adr/0001-local-web-app.md").split("\n")
    if A1_NETWORK not in a1 or [ln for ln in a1[a1.index(A1_NETWORK) + 1:] if ln.strip()][:3] != [
            A1_AMENDED, A1_AMENDED_21, "## Consequences"]:
        raise records.RecordError("ADR 1, Decision: the Network bullet is no longer followed by ADR 20's amendment, "
                                  "ADR 21's, and then Consequences")
    a6 = [ln for ln in records.read("docs/adr/0006-analysis-trigger-and-cache.md").split("\n") if ln.strip()]
    if A6_AMENDED not in a6 or a6[a6.index(A6_AMENDED) + 1:][:2] != [A6_AMENDED_SHOWN, "## Consequences"]:
        raise records.RecordError("ADR 6, Decision: its last two paragraphs are no longer ADR 21's amendment and "
                                  "the one of 2026.12.24")
    a21 = records.read("docs/adr/0021-multi-user-cloud-deployment.md")
    for said in A21_SAID:
        if said not in a21:
            raise records.RecordError(f"ADR 21: no longer says {said!r}")
    a20 = records.read("docs/adr/0020-docker-image.md")
    for said in A20_SAID:
        if said not in a20:
            raise records.RecordError(f"ADR 20: no longer says {said!r}")
    a19 = records.read("docs/adr/0019-bot-opponent.md")
    for said in A19_SAID:
        if said not in a19:
            raise records.RecordError(f"ADR 19: no longer says {said!r}")
    if A22_ASKED not in records.read("docs/adr/0022-describe-the-selected-piece.md"):
        raise records.RecordError(f"ADR 22: no longer says {A22_ASKED!r}")
    a18 = records.read("docs/adr/0018-log-in-the-browser-console.md")
    for said in ("**The backend offers its log as a stream,", "- **Address:** `GET /api/v1/logs`,"):
        if said not in a18:
            raise records.RecordError(f"ADR 18: no longer says {said!r}")
    _, open_rows = records.md_table("PLAN.md", "## Open questions")
    records.expect("PLAN.md, Open questions: the first", tuple(r[0] for r in open_rows[:1]), PLAN_OPEN)
    if README_TRIED not in records.read("README.md"):
        raise records.RecordError(f"README.md: no longer says {README_TRIED!r}")
    t_adr2, t_adr4, t_adr5, t_adr6, t_plan = (table(k) for k in ("adr2", "adr4", "adr5", "adr6", "plan"))
    head14, t_adr14 = table_after(ADR14, ADR14_SOURCES_LEAD)
    records.expect(f"{ADR14}: the columns of the table of the two sources", head14, ADR14_SOURCES_HEAD)
    records.expect(f"{ADR14}: the rows of the table of the two sources", len(t_adr14), ADR14_SOURCES_ROWS)

    def on(pid):
        return linked(poster_link(pid), pid)

    c = Canvas(ID, "The system: a page, a backend, an engine, policies and a cache",
               "The parts of the running app, where each runs, and what moves between them. A React page in the "
               "browser talks to one Python backend that listens on `127.0.0.1` unless `ACE_HOST` says otherwise "
               "(ADR 1, ADR 20). ADR 21 adds a third way to run the same code, a hosted copy for invited users, which "
               "B9 draws; this picture is the local app. The backend computes the "
               "facts with python-chess and Stockfish, runs the agents with LangGraph, checks every agent with a "
               "policy bundle evaluated inside its own process, and keeps a SQLite cache. **The records name three kinds "
               "of request that leave the machine**: model calls to the chosen provider, a game import from Lichess, and "
               "an endgame lookup on Lichess that the player must allow. **Accepted means decided**; what is "
               "built, tested and tried is in the status strip, as the plan and the README state it.",
               W, "ADR 1, ADR 2, ADR 3, ADR 5 and ADR 6 (whole; ADR 1 and ADR 6 drawn in full, with the tables of "
               "ADR 2, ADR 5 Checks and ADR 6); ADR 4 (its presets table, Keys, Replies and limits); ADR 9 (Import "
               "by link; the API's version); ADR 20 (Decision, its first sentence; How it runs, its first bullet); ADR 21 (Context, its first paragraph; Decision, “Built, and deployed three times”; Consequences, “Done since”, its last two sentences; Hosted mode, the rows Keys and Stockfish); ADR 22 (AI analysis, policy and chat, its second bullet); ADR 14 (Endgame: the two sources and their table; AI analysis, "
               "policies and chat; Consequences); PLAN.md (Status line, Architecture with its sketch and table, "
               "Project layout, phases 1 to 10, Testing, Open questions); README.md (Run it, Add an API key, "
               "Develop, Change a policy, Settings); the folders of backend/ace, frontend/src and policies in the "
               "working tree")
    X0, X1 = c.x0, c.x1
    WW = X1 - X0
    y = c.y

    # ---- status strip
    y = status_strip(c, X0, X1, y, [(f"ADR {n}", adrs[n]["status"].lower(), "") for n, _ in ADR_STATUS] + [
        ("Phases 1 to 8 and 10 (PLAN.md)", "built", ""),
        ("Facts, graph, cache, Lichess import (PLAN.md, Testing)", "tested", "with a fake model"),
        ("Mammouth, Ollama, Groq, Anthropic (README)", "tried", "real models"),
        ("OpenRouter, Gemini, OpenAI (PLAN.md, Open questions)", "untested", "only pretend replies"),
        ("A hosted copy (ADR 21; PLAN.md, phase 17)", "tried",
         "applied 2026.12.19 and taken down; again 2026.12.21 with app-v0.4.1 and 2026.12.22 with app-v0.4.2"),
    ])
    y += c.para(X0, y, WW,
                "Every part in the picture is **built**: PLAN.md ticks every item of phases 1 to 8 and 10, which "
                "cover all of them. **Tested** is said with the plan's Testing section, whose tests use a fake "
                "model. **Tried** and **untested** are said only of the model providers, where the README and the "
                "plan's Open questions say which were run with real models. The records do not say whether the "
                "Lichess game import or the tablebase lookup was run from the app against Lichess, so neither is "
                "drawn tried. **The hosted copy** of ADR 21 is built and tested with a pretend sign-in provider, and "
                "its description \"" + A21_SAID[1] + "\" (ADR 21, Decision). \"" + A21_SAID[5] + "\" \"" + A21_SAID[6]
                + "\" (ADR 21, Consequences, Done since); " + on("B9") + " draws it. PLAN.md's Status line says "
                "phase 18, the Piece panel, was \"tried in a browser and with a real model on that hosted copy\".",
                14.5, "muted") + 34

    # =================================================================================== the picture
    y = band(c, X0, y, "The mechanism: what runs where, and what moves (PLAN.md, Architecture; ADRs 1 to 6, 9, 14)")
    y += 14
    BRW, G1, BKW, G2 = 380, 140, 1608, 160
    bx, kx = X0, X0 + BRW + G1
    ox = kx + BKW + G2
    OW = X1 - ox
    PAD, CG = 24, 72
    cw = (BKW - 2 * PAD - 3 * CG) / 4
    cx = [kx + PAD + i * (cw + CG) for i in range(4)]
    py = y
    fy = py + 40

    # FastAPI, across the top of the backend
    f_h = c.card(cx[0], fy, BKW - 2 * PAD, "FastAPI (ADR 1)", [
        "Takes REST requests and sends server-sent events for panel updates (ADR 1). The API is versioned under "
        "`/api/v1` and takes a FEN or PGN (ADR 9). \"The backend offers its log as a stream\" at "
        "`GET /api/v1/logs`, which the page prints in the browser's console when a setting is on (ADR 18; C1 "
        "draws it). `POST /api/v1/bot/move` asks for a bot opponent's move; \"the backend holds no game: each call "
        "stands alone\" (ADR 19; B7 draws it).",
        "Rejects requests whose `Host` or `Origin` header is not on its allowed list (ADR 1). The lists are "
        "`ACE_ALLOWED_HOSTS` and `ACE_ALLOWED_ORIGINS`; by default the backend answers only this machine's own "
        "page (README, Settings).",
        "The backend is Python 3.13 managed with uv, FastAPI, LangGraph 1.x (ADR 1). It is started with "
        "`uv run ace` (README, Run it).",
        "**A second way to run the same code** is one image that holds \"the backend, the built page, the policy "
        "bundle and Stockfish\" (ADR 20; " + on("B8") + " draws it). \"" + A20_SAID[1][2:].replace("**", "") + "\"",
        "**A third way** is a hosted copy, `ACE_MODE=hosted`, \"where every request to the API needs a signed-in "
        "user as well as an allowed `Host` and `Origin`. The local app is unchanged.\" (ADR 1, amended by ADR 21; "
        + on("B9") + " draws it). Built, and applied three times: on 2026.12.19, signed in to, and taken down the "
        "same day (ADR 21, Decision), again on 2026.12.21 with `app-v0.4.1`, and on 2026.12.22 with `app-v0.4.2` "
        "and a heartbeat alarm, whose emails arrived (ADR 21, Consequences, Done since; PLAN.md, Status).",
    ], "teal", size=SP)

    # row 1 of the backend, and the two Lichess cards beside it
    r1y = fy + f_h + 44
    row1 = [
        ("Facts builders (ADR 2)", [
            "python-chess supplies legal moves, checks, captures, attacks, pins and material.",
            "Each agent has a facts builder: the nine of ADR 2's table, and the three optional reference agents "
            "of ADR 14. Every fact has an ID, such as `captures.3`, so that commentary can cite it.",
            "Facts update on every position change. They use no model requests (ADR 6).",
        ], "blue"),
        ("Keys (ADR 4)", [
            "Keys come from `.env` or the settings screen. Keys entered on screen are held in backend memory and "
            "are lost on restart.",
            "Keys are never logged, cached, sent to OPA or returned to the browser.",
            "Each key is tied to its provider and is sent only to that provider's URL.",
            "On a hosted copy: \"Each user types their own. A key is held in memory, under that user\" (ADR 21; B5 "
            "and B9).",
        ], "teal"),
        ("SQLite cache (ADR 6)", [
            "Three kinds of result in one cache: engine results, AI text, and tablebase results from Lichess.",
            "Contains positions and commentary, never keys. Settings include a button to clear it.",
            "Kept where `ACE_DATA_DIR` says. The default is `backend/data`, which is safe to delete (README, "
            "Settings).",
        ], "teal"),
        ("Requests to Lichess (ADR 9, ADR 14)", [
            "**Game import.** The backend takes the 8-character game ID and builds the request itself, so it "
            "never fetches an arbitrary URL (ADR 9).",
            "**Endgame lookup.** Allowed or refused in Settings. Requests go one at a time. Results are saved, so "
            "a position is looked up once (ADR 14).",
        ], "teal"),
    ]
    lich = [
        ("Lichess: game export (ADR 9)", [
            "`GET https://lichess.org/game/export/{gameId}` for JSON with the PGN included. No key is needed.",
            "Games with status `created` or `started` are refused as unfinished.",
            "[[teal|Built]] (PLAN.md, phase 1) and [[teal|tested]] (PLAN.md, Testing).",
        ]),
        ("Lichess: endgame tablebase (ADR 14)", [
            "Covers up to 7 pieces. Needs internet access, but no key.",
            "**Sends the position to Lichess.** The first lookup asks for permission, and the answer is "
            "remembered.",
            "[[teal|Built]] (PLAN.md, phase 10).",
        ]),
    ]
    ocx, ocw = ox + 22, OW - 44
    lh = [c.card(0, 0, ocw, t, b, draw=False, size=SP) for t, b in lich]
    LG = 20
    h1 = max(max(c.card(0, 0, cw, t, b, draw=False, size=SP) for t, b, _ in row1), lh[0] + LG + lh[1])
    for i, (t, b, acc) in enumerate(row1):
        c.card(cx[i], r1y, cw, t, b, acc, h=h1, size=SP)
    c.card(ocx, r1y, ocw, lich[0][0], lich[0][1], "pink", size=SP)
    l2y = r1y + h1 - lh[1]
    c.card(ocx, l2y, ocw, lich[1][0], lich[1][1], "pink", size=SP)

    # row 2 of the backend, and the model provider beside it
    RG = 100
    r2y = r1y + h1 + RG
    row2 = [
        ("Engine, managed from the backend (PLAN.md, phase 2)", [
            "The backend checks for Stockfish at startup and says how to install it if it is missing (ADR 1).",
            "Stockfish runs with one thread and a fixed node limit, so the same position gives repeatable results "
            "(ADR 2).",
            "Only the engine's results are stored for facts (ADR 6).",
            "\"The bot has its own Stockfish process.\" \"The engine that works out the facts keeps its full "
            "strength, its fixed search and its saved results.\" (ADR 19, Stockfish, at a level).",
            "On a hosted copy: \"A pool of processes for analysis and a pool for the bot.\" (ADR 21, Hosted mode).",
        ], "blue"),
        ("Policy bundle, evaluated as Wasm (ADR 5)", [
            "Loaded at startup with the `wasmtime` Python package and a small adapter for OPA's Wasm interface. "
            "No OPA server runs.",
            "**Deny by default.** Only an explicit `allow: true` lets a call or its output through.",
            "If the bundle is missing or fails to load, AI text is blocked while the board and facts keep working.",
        ], "violet"),
        ("LangGraph: two graphs (ADR 3)", [
            "One graph for analysis: facts, 9 pre-checks, one call per group, 9 post-checks, panels.",
            "One graph for chat, a separate agent with its own policy and one read-only tool, `analyze_line`.",
            "The backend validates each section of a reply separately, so one bad section does not discard the "
            "other two.",
        ], "teal"),
        ("Model calls (ADR 3, ADR 4)", [
            "A full analysis makes 3 model requests, or 4 with a Reference card. A chat question makes 1, or 2 if "
            "it uses the tool (ADR 3).",
            "Every reply is validated against the schema, whatever the provider (ADR 4).",
            "There is no request queue or quota tracking (ADR 4).",
        ], "teal"),
    ]
    prov = ("Model provider (ADR 4)", [
        "**Mammouth is the default, and Groq is the free option.** Also OpenRouter, Gemini, OpenAI, Anthropic, or "
        "a custom OpenAI-compatible URL.",
        "Custom URLs must use HTTPS unless they are on this machine.",
        "[[green|Tried with a real model:]] Mammouth, Groq and Anthropic (README, Add an API key; PLAN.md, Open "
        "questions).",
        "[[amber|Untested:]] OpenRouter, Gemini and OpenAI have been tested only with pretend replies (PLAN.md, "
        "Open questions).",
    ])
    h2 = max(max(c.card(0, 0, cw, t, b, draw=False, size=SP) for t, b, _ in row2),
             c.card(0, 0, ocw, prov[0], prov[1], draw=False, size=SP))
    for i, (t, b, acc) in enumerate(row2):
        c.card(cx[i], r2y, cw, t, b, acc, h=h2, size=SP)
    c.card(ocx, r2y, ocw, prov[0], prov[1], "pink", h=h2, size=SP)
    pbot = r2y + h2 + PAD

    # the browser
    c.card(bx + 20, fy, BRW - 40, "The React page (ADR 1)", [
        "Board, move list, 9 panels, 3 optional ones and the Piece panel, chat, files, settings, play against a bot "
        "(PLAN.md, "
        "Architecture).",
        "Vite, React, TypeScript and `@lichess-org/chessground`, managed with npm (ADR 1).",
        "Opened at `http://127.0.0.1:8000` once the page is built (README, Run it). In development Vite serves it "
        "at `http://127.0.0.1:5173` and it reloads as it is edited (README, Develop).",
        "The board and facts are useful with no API key (ADR 2).",
        "No accounts, hosting or multi-user storage are needed (ADR 1).",
    ], "brown", size=SP)

    # the regions
    c.region(bx, py, BRW, pbot - py, "The browser, on this machine", "brown")
    c.region(kx, py, BKW, pbot - py, "The backend: one Python process, listening on 127.0.0.1 by default (ADR 1, ADR 20)", "teal")
    c.region(ox, r1y - 40, OW, pbot - r1y + 40, "Outside services, over the internet", "pink")

    # programs and files beside the backend, on the same machine
    LGAP = 84
    ly = pbot + LGAP
    lcy = ly + 40
    low = [
        (cx[0], cw, "Stockfish (ADR 2)", [
            "Runs as a local program (ADR 1). It supplies scores and best lines.",
            "Without Stockfish the panels still work, but leave out engine scores and lines (README, Run it).",
            "`ACE_STOCKFISH` is its path, if it isn't found automatically (README, Settings).",
            "\"A second Stockfish process runs while a game against Stockfish is on.\" (ADR 19, Consequences).",
        ], "blue", {}),
        (cx[1], cw, "The bundle file (ADR 5)", [
            "One `bundle.tar.gz` holding `policy.wasm`, `data.json`, the Rego source and a manifest.",
            "A build output, not committed to git. It is written to `build/bundle.tar.gz` (README, Change a "
            "policy).",
        ], "violet", {}),
        (cx[2], cw, "OPA (ADR 5)", [
            "Needed to build and test policies, but not while the app runs (ADR 1).",
            "`uv run ace-policies` checks and tests the policies, then builds the bundle. It stops if a test "
            "fails.",
        ], "violet", {"dash": "7 5"}),
        (cx[3], cw, "Ollama (ADR 4)", [
            "A preset that needs no key and runs locally.",
            "A model on this computer gets one call at a time and a longer time limit.",
            "[[green|Tried with a real model]] (README, Add an API key).",
        ], "pink", {}),
        (ocx, ocw, "Files the backend reads here", [
            "`.env`: the keys, in a file git ignores (ADR 4; README, Add an API key).",
            "Lichess's openings list, included with the app, so it works offline (ADR 14).",
            "Syzygy tablebase files, used when `ACE_SYZYGY` names their folder. Lichess then covers only what "
            "they don't (ADR 14).",
            "The `policies` folder: the Rego source that OPA compiles (ADR 5).",
        ], "grey", {}),
    ]
    lh_ = row_at(c, lcy, low, size=SP)
    lbot = lcy + lh_ + PAD
    c.region(kx, ly, X1 - kx, lbot - ly, None, "grey")
    c.label(cx[2] + cw / 2, ly, "**Also on this machine: programs and files outside the backend process**", "grey",
            14)

    # the legend, under the browser
    c.text(bx, ly + 6, "Colours", 13, "faint", bold=True)
    ky = ly + 22
    for acc, lab, dash in [
        ("brown", "the player and the browser page", None),
        ("teal", "the backend", None),
        ("blue", "computed facts: python-chess, Stockfish", None),
        ("violet", "policies: OPA, Rego, the Wasm bundle", None),
        ("green", "AI text: a model's commentary", None),
        ("pink", "a model provider or Lichess", None),
        ("violet", "dashed: runs at build time only", "7 5"),
    ]:
        c.rect(bx, ky + 1, 26, 16, acc, dash=dash, rx=4)
        c.text(bx + 36, ky + 14, lab, 13, "muted")
        ky += 27
    c.para(bx, ky + 4, BRW + 60, "An arrow has the colour of what it carries. A number on an arrow is its row in "
           "the table below.", 13, "muted")

    # ---- the arrows
    a1, a2 = fy + f_h * 0.3, fy + f_h * 0.72
    c.arrow([(bx + BRW - 20, a1), (cx[0], a1)], "brown", label="1 · REST requests")
    c.arrow([(cx[0], a2), (bx + BRW - 20, a2)], "teal", label="2 · events")
    gy = r1y + h1 + RG / 2
    # 4: engine results into the facts
    c.arrow([(cx[0] + 96, r2y), (cx[0] + 96, r1y + h1)], "blue", label="4 · engine results")
    # 5: facts to the graphs, along the gap between the rows
    c.arrow([(cx[0] + cw - 50, r1y + h1), (cx[0] + cw - 50, gy), (cx[2] + 70, gy), (cx[2] + 70, r2y)], "blue",
            label="5 · facts, with their IDs", lpos=0.47)
    # 7: the graphs and the cache
    c.arrow([(cx[2] + cw - 90, r2y), (cx[2] + cw - 90, r1y + h1)], "green", both=True, label="7 · AI text")
    # 6: the graphs and the policy bundle; 8: the graphs and the model calls
    my = r2y + 46
    c.arrow([(cx[2], my), (cx[1] + cw, my)], "violet", both=True, label="6")
    c.arrow([(cx[2] + cw, my), (cx[3], my)], "green", both=True, label="8")
    c.arrow([(cx[3] + cw, my), (ocx, my)], "green", both=True, label="8 · model request")
    # 9, 10: Lichess
    c.arrow([(cx[3] + cw, r1y + lh[0] / 2), (ocx, r1y + lh[0] / 2)], "pink", both=True, label="9 · game ID")
    c.arrow([(cx[3] + cw, l2y + lh[1] / 2), (ocx, l2y + lh[1] / 2)], "pink", both=True, label="10 · position")
    # 3, 12, 8 down to the programs and files
    c.arrow([(cx[0] + cw / 2, r2y + h2), (cx[0] + cw / 2, lcy)], "blue", both=True, label="3 · searches")
    c.arrow([(cx[1] + cw / 2, lcy), (cx[1] + cw / 2, r2y + h2)], "violet", label="12 · loaded at startup")
    c.arrow([(cx[3] + cw / 2, r2y + h2), (cx[3] + cw / 2, lcy)], "green", both=True, label="8 · model request")
    oy = lcy + 46
    c.arrow([(cx[2], oy), (cx[1] + cw, oy)], "violet", dash="7 5", label="11")
    y = lbot + 44

    # ---- the key
    y = band(c, X0, y, "The arrows, one by one")
    kcols = [("#", 60, {"bold": True}), ("From, to", 520), ("What moves", 1480), ("Record", WW - 2060)]
    y += c.table(X0, y, kcols, [
        ["1", "The page to FastAPI", "REST requests. The API takes a FEN or PGN.", "ADR 1 (Transport); ADR 9"],
        ["2", "FastAPI to the page", "Server-sent events for panel updates. Facts appear in the panels without "
         "waiting for a model call.", "ADR 1 (Transport); ADR 2"],
        ["3", "The engine manager and Stockfish, both ways", "A search of the position, with one thread and a fixed "
         "node limit; scores and best lines come back. Engine results are cached, keyed by FEN, Stockfish version, "
         "node limit, number of lines and moves searched (the picture draws no arrow for that).",
         "ADR 2; ADR 6 (its table)"],
        ["4", "The engine manager to the facts builders", "Scores and best lines, which become facts: every legal "
         "check with engine score, top engine lines, the score trend.", "ADR 2 (its table)"],
        ["5", "The facts builders to the graphs", "Each agent's facts, with their IDs. Both graphs start from the "
         "facts.", "ADR 2; ADR 3 (its two sketches)"],
        ["6", "The graphs and the policy bundle, both ways", "A check before the call and a check after it. Python "
         "works out the inputs, such as whether a line is legal. Rego makes the decision, and each decision returns "
         "`allow` and a list of reasons.", "ADR 5 (Checks)"],
        ["7", "The graphs and the cache, both ways", "AI text, keyed by the group's facts, provider, model, prompt "
         "version and policy version, and by the provider's address. A denial is cached with its reasons.",
         "ADR 6; ADR 5 (Consequences)"],
        ["8", "The graphs, through the model calls, to the chosen provider or to Ollama, both ways",
         "One call per group. The calls run in parallel, except with a model on this computer, where they run one "
         "at a time. The reply is one JSON object with a section per agent. The key goes only to its provider's "
         "URL.", "ADR 3; ADR 4 (Keys)"],
        ["9", "The backend and Lichess's game export, both ways", "The 8-character game ID of a pasted link; JSON "
         "with the PGN comes back. Requests run one at a time and carry a `User-Agent` with the app's name and no "
         "personal details.", "ADR 9 (Import by link)"],
        ["10", "The backend and Lichess's tablebase, both ways", "The position, only when lookups on Lichess are "
         "allowed in Settings; the exact result comes back. With files on this computer, Lichess covers only what "
         "they don't.", "ADR 14 (Endgame)"],
        ["11", "OPA to the bundle file, at build time", "`opa build` compiles the `policies` folder into one "
         "`bundle.tar.gz`. The `cases` and `tests` folders are left out.", "ADR 5 (Packaging)"],
        ["12", "The bundle file to the backend, at startup", "The bundle, loaded once. Loading fails if an "
         "entrypoint is missing, or if the module needs a built-in function the adapter doesn't supply.",
         "ADR 5 (Evaluation)"],
    ], size=S, anchor="arrows") + 44

    # =================================================================================== ADR 1
    G = 32
    y = band(c, X0, y, "ADR 1: build a local web app", status=adrs[1]["status"].lower())
    y += row_cards(c, X0, y, WW, G, [
        ("ADR 1 · Context", [
            "The app needs a board, nine analysis panels, a chat window and FEN/PGN files.",
            "LangGraph and python-chess are Python libraries, and Stockfish runs as a local program.",
            "The first version is for one person on one machine.",
        ], "grey", {}),
        ("Decision (ADR 1)", [
            "**Build a local web app with a Python backend and a React page.**",
            "**Backend:** Python 3.13 managed with uv, FastAPI, LangGraph 1.x.",
            "**Frontend:** Vite, React, TypeScript and `@lichess-org/chessground`, managed with npm.",
            "**Transport:** REST for requests and server-sent events for panel updates.",
            "**Network:** the backend listens on `127.0.0.1` only and rejects requests whose `Host` or `Origin` "
            "header is not on its allowed list.",
            records.plain(A1_AMENDED),
            records.plain(A1_AMENDED_21),
        ], "teal", {}),
        ("Consequences (ADR 1)", [
            "No accounts, hosting or multi-user storage are needed.",
            "Stockfish must be installed. The backend checks for it at startup and says how to install it if it "
            "is missing.",
            "OPA is needed to build and test policies, but not while the app runs.",
            "Hosting the app later would need new decisions on accounts, key storage and cost.",
            "[[muted|Not ADR 1's words: ADR 21 quotes that sentence and says \"This record makes them.\" B9 draws "
            "it.]]",
        ], "teal", {}),
        ("Alternatives (ADR 1)", [
            "**Lichess browser extension first:** depends on Lichess's page structure and still needs this "
            "backend.",
            "**Desktop app:** adds packaging work without helping the analysis.",
            "**TypeScript throughout:** one language, but loses python-chess.",
        ], "grey", {}),
    ]) + 44

    # =================================================================================== ADR 2
    y = band(c, X0, y, "ADR 2: compute facts with python-chess and Stockfish", status=adrs[2]["status"].lower())
    LW = 1560
    TX = X0 + LW + G
    TW = X1 - TX
    top = y
    hl = row_cards(c, X0, y, LW, G, [
        ("Decision (ADR 2)", [
            "**Code computes the facts, and the model only explains them.**",
            "python-chess supplies legal moves, checks, captures, attacks, pins and material.",
            "Stockfish supplies scores and best lines.",
            "Each agent has a facts builder: the nine below, and the three optional reference agents of ADR 14, "
            "whose facts come from the sources that record names. Every fact has an ID, such as `captures.3`, so "
            "that commentary can cite it.",
            "Stockfish runs with one thread and a fixed node limit, so the same position gives repeatable results.",
            "Facts appear in the panels without waiting for a model call.",
        ], "blue", {}),
        ("Consequences (ADR 2)", [
            "The board and facts are useful with no API key.",
            "Facts can be tested against known positions without a model.",
            "Some ideas in the ACE notes, such as initiative or harmony between pieces, have no exact calculation. "
            "The model may discuss them, but must cite the facts it relies on.",
            "The score trend needs the game's earlier moves. A position loaded from a FEN has no trend.",
        ], "blue", {}),
    ])
    ht = c.table(TX, top, [("Group", 110, {"bold": True}), ("Agent", 190, {"bold": True}), ("Facts", TW - 300)],
                 t_adr2, size=S, anchor="adr2-facts")
    c.para(TX, top + ht + 10, TW, f"ADR 2's table, whole: the nine its Decision calls “the nine below”. The agents and their "
           f"groups are drawn on {on('B3')}.",
           13, "muted")
    y = top + max(hl, ht + 34) + 44

    # =================================================================================== ADR 3 and the plan
    y = band(c, X0, y, "ADR 3: run nine agents in three grouped model calls", status=adrs[3]["status"].lower())
    top = y
    hl = row_cards(c, X0, y, LW, G, [
        ("One graph for analysis (ADR 3)", [
            "`facts -> 9 pre-checks -> MPT call, CCA call, TPS call -> 9 post-checks -> panels`",
            "An agent is a facts builder, a prompt section, an output schema and a policy.",
            "Agents that pass their pre-check are combined into one call per group. The calls run in parallel, "
            "except with a model on this computer, where they run one at a time so that it doesn't run out of "
            "memory.",
            "The reply is one JSON object with a section per agent. The backend validates each section "
            "separately.",
            "Refresh works per group.",
            "The optional Reference group of ADR 14 is a fourth call of the same kind, with three more agents. It "
            "is made only while one of its cards is shown and has something to explain.",
        ], "teal", {}),
        ("One graph for chat (ADR 3)", [
            "`facts -> pre-check -> ask -> (analyze_line -> answer) -> post-check -> reply`",
            "Chat is a separate agent, with its own graph and policy. It sees the current position, its facts "
            "and any finished panels.",
            "It has one read-only tool, `analyze_line`, which plays out a line and returns the engine's view. The "
            "graph has no path back to the tool, so a second lookup is impossible rather than only forbidden.",
            "All calls use the chat completions API, because not every provider offers OpenAI's Responses API.",
        ], "teal", {}),
        ("Consequences (ADR 3)", [
            "A full analysis makes 3 model requests, or 4 with a Reference card. A chat question makes 1, or 2 if "
            "it uses the tool. A model that refuses a schema or tools gets one more request without them.",
            "Chat replies are not saved, and the conversation ends when another game is loaded.",
            "If a group call fails, its three panels show the error and keep their facts.",
            "Agents in the same group share a prompt, so the model can see all three sets of facts.",
        ], "teal", {}),
    ])
    ht = c.table(TX, top, [("Group", 220, {"bold": True}), ("Panels", 330), ("Model requests", TW - 550)], t_plan,
                 size=S, anchor="plan-architecture")
    c.para(TX, top + ht + 10, TW, "PLAN.md, Architecture: its table, whole. The Reference row is ADR 14's: 4 "
           "requests per position instead of 3, and only while a Reference card is shown. The Piece row is ADR 22's: "
           "its agent is asked only by its card's own button, at one model request per piece. The Bot opponent row "
           "is ADR 19's, which B7 draws.", 13, "muted")
    y = top + max(hl, ht + 54) + 44

    # =================================================================================== ADR 5
    y = band(c, X0, y, "ADR 5: every agent its own OPA policy, bundled and evaluated as Wasm",
             status=adrs[5]["status"].lower())
    top = y
    hl = row_cards(c, X0, y, LW, G, [
        ("Decision and packaging (ADR 5)", [
            "Write one Rego package per agent and a shared library. " + A5_COUNT + " Compile them into a single OPA bundle "
            "containing a Wasm module, and evaluate it inside the backend. **No OPA server runs.**",
            "`opa build` compiles the folder into one `bundle.tar.gz` holding `policy.wasm`, `data.json`, the Rego "
            "source and a manifest.",
            "The build sets the bundle's revision to a hash of the policy and data files. That revision is the "
            "policy version in the cache key.",
            "The bundle is a build output and is not committed to git.",
        ], "violet", {}),
        ("Evaluation (ADR 5)", [
            "The backend loads the bundle at startup with the `wasmtime` Python package and a small adapter for "
            "OPA's Wasm interface.",
            "Loading fails if an entrypoint is missing, or if the module needs a built-in function the adapter "
            "doesn't supply.",
            "In development, startup also compares the revision with the source files and reports an out-of-date "
            "bundle.",
            "Each evaluation has an execution limit, and access to a Wasm instance is serialized because "
            "instances are not safe to share between threads.",
        ], "violet", {}),
        ("Consequences for the system (ADR 5)", [
            "If the bundle is missing or fails to load, AI text is blocked while the board and facts keep working.",
            "There is no policy server to start, monitor or secure. OPA is needed only to build and test "
            "policies.",
            "Changing a policy, an allowed model or a length limit means rebuilding the bundle and restarting the "
            "backend.",
            "The project maintains the adapter.",
            "A denial is cached with its reasons, so returning to the position does not pay for the same reply "
            "again.",
        ], "violet", {}),
    ])
    ht = c.table(TX, top, [("Check", 330, {"bold": True}), ("Question", TW - 330)], t_adr5, size=S,
                 anchor="adr5-checks")
    c.para(TX, top + ht + 10, TW, f"ADR 5, Checks: its table, whole. The entrypoints, the policy files and the rest "
           f"of ADR 5's consequences are drawn on {on('B4')}; seven of its twelve consequences are not repeated "
           "here.", 13, "muted")
    y = top + max(hl, ht + 54) + 44

    # =================================================================================== ADR 6
    y = band(c, X0, y, "ADR 6: analyze on request and cache the results", status=adrs[6]["status"].lower())
    top = y
    hl = row_at(c, y, [
        (X0, 330, "ADR 6 · Context", [
            "Every full analysis uses three model requests, or four with a Reference card (ADR 14).",
            "Stepping through a game could trigger dozens of analyses the user never reads.",
        ], "grey", {}),
        (X0 + 330 + G, 560, "Decision (ADR 6)", [
            "Facts update on every position change. They use no model requests.",
            "AI analysis runs when the user presses **Analyze position**.",
            "Only categories with a panel on show are analyzed.",
            "An **Analyze every position** toggle is available and off by default. It warns about usage when "
            "turned on, waits for a pause in navigation, and runs one analysis at a time. It skips positions "
            "already analyzed, finished games and positions where an analysis failed. The setting is not "
            "remembered between visits.",
            "Results for a position the user has left are kept, because they are already paid for.",
            "SQLite stores three kinds of result in one cache (the table).",
        ], "teal", {}),
        (X0 + 330 + 560 + 2 * G, 330, "Consequences (ADR 6)", [
            "Returning to an analyzed position is instant and free.",
            "Changing a prompt, policy or model triggers a new analysis instead of showing old text.",
            "The cache contains positions and commentary, never keys. Settings include a button to clear it.",
        ], "teal", {}),
        (X0 + 330 + 560 + 330 + 3 * G, LW - 1220 - 3 * G, "Alternatives (ADR 6)", [
            "**Always automatic:** smoother, but wasteful.",
            "**No cache:** simpler, but pays again for every step back.",
        ], "grey", {}),
    ])
    ht = c.table(TX, top, [("Cache", 220, {"bold": True}), ("Key", TW - 220)], t_adr6, size=S, anchor="adr6-caches")
    ht += 14
    ht += c.card(TX, top + ht, TW, "Under the table (ADR 6)", [
        "Only the engine's results are stored for facts. The rules take a few milliseconds, so those facts are "
        "worked out fresh and never go out of date when a rule changes.",
        "The provider's address is part of the AI key too, so two custom services never share results.",
        "The AI key uses the facts rather than only the FEN, because the score trend depends on the game as well "
        "as the position.",
        records.plain(A6_AMENDED),
    ], "teal", size=S)
    y = top + max(hl, ht) + 44

    # =================================================================================== outside, and what stays
    y = band(c, X0, y, "What leaves this machine, and what does not (ADR 4, ADR 9, ADR 14)")
    y += row_cards(c, X0, y, WW, G, [
        ("What is sent out, and to whom", [
            "**To the chosen model provider:** the model requests. Agents in the same group share a prompt, so "
            "the model can see all three sets of facts (ADR 3). Each key is sent only to its provider's URL "
            "(ADR 4).",
            "**To Lichess, for an import:** `GET https://lichess.org/game/export/{gameId}`, with a `User-Agent` "
            "that has the app's name and no personal details (ADR 9).",
            "**To Lichess, for an endgame:** the position. Turning the card on doesn't contact Lichess by itself. "
            "The first lookup asks for permission, and the answer is remembered (ADR 14).",
            "OpenAI's library also reads an organization and project ID from the shell. Only OpenAI gets those "
            "(ADR 4).",
        ], "pink", {}),
        ("What is not sent, as the records state it", [
            "Keys are never logged, cached, sent to OPA or returned to the browser (ADR 4).",
            "The cache contains positions and commentary, never keys (ADR 6).",
            "Tablebase files on this computer: \"Sends nothing\" (ADR 14, the table of the two sources).",
            "With the Reference cards off, nothing changes: no extra requests, cost or lookups (ADR 14).",
            "The backend never fetches an arbitrary URL for an import (ADR 9).",
            "No OPA server runs (ADR 5). Facts use no model requests (ADR 6).",
        ], "teal", {}),
        ("Keys (ADR 4), whole", [
            "Keys come from `.env` or the settings screen. Keys entered on screen are held in backend memory and "
            "are lost on restart.",
            "Keys are never logged, cached, sent to OPA or returned to the browser.",
            "Each key is tied to its provider and is sent only to that provider's URL. Custom URLs must use HTTPS "
            "unless they are on this machine.",
            "Changing the custom URL drops the key entered for the old one. `ACE_CUSTOM_KEY` is used only with "
            "`ACE_CUSTOM_URL`.",
            "OpenAI's library also reads an organization and project ID from the shell. Only OpenAI gets those.",
        ], "teal", {}),
        ("Tested, and tried (PLAN.md, Testing; README)", [
            "**Tested:** \"a test that a key never appears in logs, the cache, API responses or OPA input\" "
            "(PLAN.md, Testing).",
            "**Tested:** `uv run pytest` with a fake model, so tests cost nothing. Covers facts, graph, cache, "
            "invalid JSON, limit errors, PGN round trips and Lichess import (PLAN.md, Testing).",
            "**Tried:** \"" + README_TRIED[:-1] + "\" (README, Add an API key).",
            "**Untested:** OpenRouter, Gemini and OpenAI, \"tested only with pretend replies\" (PLAN.md, Open "
            "questions).",
        ], "green", {}),
    ]) + 28
    top = y
    T4 = 1400
    h4 = c.table(X0, top, [("Preset", 520, {"bold": True}), ("Starting model", 400), ("Key", T4 - 920)], t_adr4,
                 size=S, anchor="adr4-presets")
    c.para(X0, top + h4 + 10, T4, "ADR 4, Decision: its table of presets, whole.", 13, "muted")
    T14X = X0 + T4 + G
    T14 = X1 - T14X
    h14 = c.table(T14X, top, [("", 180, {"bold": True}), (head14[1], (T14 - 180) / 2), (head14[2], (T14 - 180) / 2)],
                  t_adr14, size=S, anchor="adr14-sources")
    c.para(T14X, top + h14 + 10, T14, "ADR 14, Endgame: the table of the two tablebase sources, whole. Lookups on "
           "Lichess are allowed or refused in Settings. Files are used when `ACE_SYZYGY` names their folder, and "
           "Lichess then covers only what they don't.", 13, "muted")
    y = top + max(h4 + 34, h14 + 54) + 44

    # =================================================================================== folders
    y = band(c, X0, y, "The folders, read from the working tree when this diagram is built")
    rows, differ = [], []
    for parent, tree, plan in (("backend/ace", BACKEND_PACKAGES, plan_b), ("frontend/src", FRONTEND_FOLDERS, plan_f),
                               ("policies", POLICY_FOLDERS, plan_p)):
        only_tree = [n for n in tree if n not in plan]
        only_plan = [n for n in sorted(plan) if n not in tree]
        differ += [f"`{parent}/{n}`" for n in only_tree + only_plan]
        verdict = "the same folders" if not (only_tree or only_plan) else "[[red|" + "; ".join(
            ([f"only in the tree: {', '.join(only_tree)}"] if only_tree else [])
            + ([f"only in the plan: {', '.join(only_plan)}"] if only_plan else [])) + "]]"
        cells = [f"`{parent}/`", ", ".join(f"`{n}`" for n in tree), ", ".join(f"`{n}`" for n in sorted(plan)),
                 verdict]
        rows.append(cells if not (only_tree or only_plan) else {"cells": cells, "accent": "red"})
    FT = 1640
    top = y
    hf = c.table(X0, top, [("Folder", 190, {"bold": True}), ("Its folders in the working tree, sorted", 560),
                           ("Its folders in PLAN.md, Project layout, sorted", 560), ("Compared", FT - 1310)],
                 rows, size=S, anchor="folders")
    hf += 12
    hf += c.para(X0, top + hf, FT,
                 "Directories only, `__pycache__` ignored. The diagram holds both lists. A folder added, removed or "
                 "renamed, or a change to the plan's layout, fails the build until the diagram is amended. PLAN.md's "
                 "layout also names `backend/tests/` and `docs/adr/`, which this diagram does not check.", 13.5,
                 "muted")
    hr = stack(c, X0 + FT + G, top, X1 - X0 - FT - G, [
        ("The diagram's own comparison", [
            "No record describes what each folder holds. So the picture above names the parts as the records do "
            "and does not assign them to folders.",
            ("The plan's layout and the tree name the same folders." if not differ else
             ", ".join(differ) + ": the plan's layout and the tree differ. Where a record and the code disagree, "
             "the diagram draws what each says and reports it (AUTHORING.md)."),
        ], "red" if differ else "grey", {}),
    ], size=S) - top
    y = top + max(hf, hr) + 30
    return c

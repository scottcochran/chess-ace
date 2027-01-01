"""H3 — The repository: what each folder holds, which places are not committed, how each part is run and tested, and
the licence. ADR 7, ADR 8 and ADR 16 are drawn in full here.

Read at build time, each compared both ways with a module-level literal (a difference fails the build):
  - the working tree's top two levels with pathlib: the root's files and the folders (ROOT_FILES, TREE), and one
    level more under the three folders PLAN.md's layout opens (THIRD). Names `.gitignore` matches, and `.git`, are
    left out, and no ignored folder is listed. `.env` and `*.key` files are never read.
  - `.gitignore`, whole (GITIGNORE)
  - PLAN.md: the "Project layout" block, expanded to paths (PLAN_PATHS), and the Testing list (PLAN_TESTING)
  - README.md: its status line, every fenced block with its section (README_BLOCKS)
  - docs/adr/0007 and 0008: every section, drawn from the file (ADR_SECTIONS, the bullet counts, ADR 8's table)
  - docs/adr/0001 (its four Decision bullets), docs/adr/0005 (the Packaging listing), docs/adr/0015 (the Layout)
  - docs/adr/0016: every section and its three tables, drawn from the file; and against it the files of
    `.github/workflows` (WORKFLOWS: each file's jobs) and `.github/rulesets` (RULESETS: each JSON file's enforcement,
    bypass and required checks), and `CODEOWNERS`. The diagram reads files in the tree only: no setting, ruleset or
    run on GitHub.
  - counts: ADR files, backend test files, frontend test files, the notes in docs/, the files of policies/
  - backend/pyproject.toml and frontend/package.json: licence, scripts, dependencies; LICENSE's first two lines;
    backend/.python-version; three limits in backend/ace/games; where backend/ace/api/app.py finds the built page

Amended 2026.12.21 for the tries of phase 18 and the second apply of phase 17: PLAN.md's Status line calls the
selected piece built, tested, and tried, and phase 18's two try boxes are ticked as the operator's report on the
hosted copy; `deploy/` is drawn applied twice, with phase 17's new box, "Deploy a new version".

Amended 2026.12.22 for the third apply of phase 17: PLAN.md ticks the alarm's box and a new one, "Deploy 0.4.2 with
the heartbeat alarm", and ADR 21 says deployed three times; `deploy/` is drawn applied three times, and the heartbeat
alarm of `deploy/watch.tf` tried, as the operator's report.


Amended 2026.12.23 for ADR 23, a proposal: `docs/adr` has twenty-three files. The record is not drawn here; H1 has
its row.

Amended 2026.12.23 again, ADR 23 accepted and phase 19 built: the tree has a seventh workflow, `deploy.yml` (jobs
`plan` and `apply`), a folder `deploy/github` with four scripts, and a seventh line for `deploy/` in `.gitignore`;
ADR 16 has an eighth point under its Workflows table, ADR 23's amendment, held whole; PLAN.md's layout names
`deploy/github`. `deploy.yml` and `deploy/github` are drawn built and untested: phase 19's boxes on applying and
trying are unticked. ADR 23 itself is drawn in no diagram yet.

Amended 2026.12.23 a third time, for the first deploy from GitHub: phase 19 ticks the applying of `deploy/bootstrap`
and the deploy of `app-v0.5.1` by run 51490328577, so `deploy.yml` and `deploy/github` are drawn tried, once, as the
plan's record. `image.yml` has a fifth job, `deploy`, and the plan's box on a deploy started by a tag is unticked.

Amended 2026.12.23 a fourth time: the plan ticks that box: `app-v0.5.3` was published and deployed by its tag (run
51498865801). `deploy.yml` and `deploy/github` are drawn tried for two deploys, as the plan's record.

Amended 2026.12.23 for ADR 24, a proposal: `docs/adr` has twenty-four files. The record is not drawn here; H1 has
its row.

Amended 2026.12.23 for phase 20, built: `backend/tests` has an eighteenth test file, `test_claims.py`. The Status
line's new sentence on phase 20 is held by H2 and B1.

Amended 2026.12.24 for ADR 25, a proposal: `docs/adr` has twenty-five files. The record is not drawn here; H1 has
its row.

Amended 2026.12.24 for phase 21, built: `backend/tests` has a nineteenth test file, `test_aids.py`, and
`frontend/src` a seventeenth, `board/aids.test.ts`. The Status line's sentence on phase 21 is held by H2 and B1.

Amended 2026.12.30: `deploy/` has a thirteenth file, `invite.sh`, which invites people in the user pool. The card
says it was tried against a stand-in for the AWS CLI only, and has invited nobody yet.

Amended 2026.12.31 for ADR 26 and phase 22: `docs/adr` has twenty-six files, `backend/tests` a twentieth test file,
`test_evaluation.py`, and `frontend/src` a twentieth, `board/evaluation.test.ts`. The record is not drawn here.
The same day `frontend/src` gained a twenty-first, `board/promotion.test.ts`, for the ring of promotion choices."""
import fnmatch
import json
import re
import tomllib

import records
from lib import Canvas, STATUS, text_width

ID, SLUG = "H3", "repository"
RECORDS = ("ADR-7", "ADR-8", "ADR-16")      # drawn in full here: every section of each

W = 3800
S = 14

# ------------------------------------------------------------------------------------------- what the diagram expects
ADR_STATUS = ((1, "Accepted"), (5, "Accepted"), (7, "Accepted"), (8, "Accepted"), (15, "Accepted"), (16, "Accepted"),
              (17, "Accepted"), (18, "Accepted"), (19, "Accepted"), (20, "Accepted"), (21, "Accepted"), (22, "Accepted"))
ADR_COUNT = 26

GITIGNORE = (".env", "*.key", ".venv/", "__pycache__/", ".pytest_cache/", ".ruff_cache/", "node_modules/", "dist/",
             "build/", "*.tsbuildinfo", ".DS_Store", "backend/data/", "deploy/**/.terraform/", "deploy/**/*.tfvars",
             "deploy/**/*.tfvars.json", "deploy/**/backend.hcl", "deploy/**/*.tfstate", "deploy/**/*.tfstate.*", "deploy/**/*.tfplan")
# its comment lines, which stand before the seven lines for deploy/
GITIGNORE_COMMENTS = ("# OpenTofu (ADR 21): the values, where the state is, the downloaded providers and any state "
                      "or plan file.", "# deploy/.terraform.lock.hcl is committed.")
A21_PRIVATE = ("The name, the operator's email address and the account's identifiers are in `terraform.tfvars` and "
               "`backend.hcl`, which git ignores. Examples of both are committed.")
ROOT_FILES = (".dockerignore", ".gitignore", "CODEOWNERS", "Dockerfile", "LICENSE", "PLAN.md", "README.md",
              "SECURITY.md", "compose.yaml")
# the folders of the top two levels, ignored names left out
TREE = (
    (".github", ("rulesets", "workflows")),
    ("backend", ("ace", "tests")),
    ("deploy", ("bootstrap", "github")),
    ("diagrams", ("ace",)),
    ("docker", ()),
    ("docs", ("adr",)),
    ("frontend", ("src",)),
    ("policies", ("agents", "cases", "config", "lib", "tests")),
)
# one level more, under the folders PLAN.md's layout opens
THIRD = (
    ("backend/ace", ("agents", "api", "bot", "facts", "games", "graph", "hosted", "policy", "providers", "reference")),
    ("diagrams/ace", ("src",)),
    ("frontend/src", ("ace-panels", "app", "board")),
)
# PLAN.md, Project layout, with its braces expanded and every parent folder added
PLAN_PATHS = (
    ".github", ".github/rulesets", ".github/workflows",
    "backend", "backend/ace", "backend/ace/agents", "backend/ace/api", "backend/ace/bot", "backend/ace/facts", "backend/ace/games",
    "backend/ace/graph", "backend/ace/hosted", "backend/ace/policy", "backend/ace/providers", "backend/ace/reference", "backend/tests",
    "deploy", "deploy/bootstrap", "deploy/github", "diagrams", "diagrams/ace", "diagrams/ace/src", "docker", "docs", "docs/adr", "frontend", "frontend/src",
    "frontend/src/ace-panels", "frontend/src/app", "frontend/src/board", "policies", "policies/agents",
    "policies/cases", "policies/config", "policies/lib", "policies/tests",
)
PLAN_ROOT_LINE = "Dockerfile, compose.yaml, docker/"      # the one line of the layout that names files
BACKEND_TESTS = ("test_aids.py", "test_analysis.py", "test_api.py", "test_bot.py", "test_chat.py", "test_claims.py", "test_diagrams.py", "test_engine.py", "test_evaluation.py",
                 "test_facts.py", "test_games.py", "test_hosted.py", "test_lichess.py", "test_logs.py", "test_marks.py", "test_piece.py", "test_policy.py",
                 "test_reference.py", "test_settings.py", "test_start.py")
# README.md, Play against a bot, its first words; and the files of ADR 19's bot the cards name (existence read)
README_BOT = "**Play**, under the board, starts a game against one of four opponents"
BOT_FILES = ("backend/ace/bot/rules.py", "backend/ace/bot/search.py", "backend/ace/graph/bot.py",
             "backend/tests/test_bot.py", "frontend/src/app/bot.ts", "frontend/src/app/bot.test.ts",
             "frontend/src/app/PlayMenu.tsx", "policies/agents/bot.rego", "policies/lib/chess.rego",
             "policies/cases/bot.json")
LOG_FILES = ("backend/ace/logs.py", "backend/ace/api/logged.py", "backend/tests/test_logs.py",     # ADR 17's
             "frontend/src/app/backendLog.ts", "frontend/src/app/backendLog.test.ts")              # ADR 18's
# the files of ADR 22's selected piece the cards name (existence read), and the sentences the cards quote
PIECE_FILES = ("backend/ace/facts/piece.py", "backend/ace/agents/prompts/piece.md", "backend/tests/test_piece.py",
               "frontend/src/ace-panels/piece.ts", "frontend/src/ace-panels/piece.test.ts",
               "policies/agents/piece.rego")
A22_FACTS = "Python works out what the piece is doing"
A22_AGENT = "A thirteenth agent, `piece`, has its own prompt and policy"
A22_CARD = "Clicking a piece describes it in a card of its own, **Piece**."
A5_PIECE = "the selected piece's agent of [ADR 22](0022-describe-the-selected-piece.md)"
PLAN_PHASE18 = ("Phase 18 describes the piece you click in a panel of its own; it is built, tested, and tried in a "
                "browser and with a real model on that hosted copy.")
# phase 18's two tries, as PLAN.md ticks them: what the status strip's "tried" and its date rest on
PHASE18_TRIED = ("- [x] Try it in a browser: select pieces of both colours, hide the panel, and use the checklist: "
                 "tried by the operator on 2026.12.21 on the hosted copy running 0.4.1",
                 "- [x] Try the Piece panel's analysis and a chat question about a piece with a real key: tried by "
                 "the operator on 2026.12.21 on the hosted copy running 0.4.1, who reported that all pass")
FRONTEND_TESTS = 21              # *.test.ts* under frontend/src
DOCS_NOTES = ("Assess Calculate Evaluate(ACE).md", "Lichess ACE Tutor.md", "pawn-structures.md")
POLICY_FILES = (("agents", 15), ("cases", ("agents.json", "bot.json", "chat.json")), ("config", ("data.json",)),
                ("lib", ("chess.rego", "common.rego")), ("tests", ("agents_test.rego",)))
# the records (README.md, PLAN.md, the ADRs) that link or name each note
NOTE_LINKS = (
    ("Assess Calculate Evaluate(ACE).md", ("PLAN.md", "docs/adr/0003-langgraph-agent-topology.md",
                                           "docs/adr/0014-optional-reference-cards.md",
                                           "docs/adr/0019-bot-opponent.md")),
    ("Lichess ACE Tutor.md", ("docs/adr/0012-required-checklist.md",)),
    ("pawn-structures.md", ("README.md", "PLAN.md", "docs/adr/0014-optional-reference-cards.md",
                            "docs/adr/0015-generated-diagrams.md")),
)
DIAGRAM_FILES = ("README.md", "findings-2026.12.17.md", "gen-ace-family.py", "proof-posters.toml")   # diagrams/
DIAGRAM_SRC = ("AUTHORING.md", "lib.py", "metrics.py", "records.py")      # diagrams/ace/src, the d_*.py left out

LICENSE_HEAD = ("GNU GENERAL PUBLIC LICENSE", "Version 3, 29 June 2007")
LICENCE = "GPL-3.0-or-later"
PYTHON = "3.13"
SCRIPTS_BACKEND = (("ace", "ace.__main__:main"), ("ace-policies", "ace.policy.bundle:main"))
SCRIPTS_FRONTEND = (("build", "tsc --noEmit && vite build"), ("dev", "vite"), ("test", "vitest run"))
DEV_BACKEND = ("pytest>=8", "ruff>=0.12")
# every declared dependency, and the row of ADR 8's table that names it ("" when no row does)
DEPS_BACKEND = (("chess", "python-chess"), ("fastapi", "LangGraph, LangChain, FastAPI"), ("httpx", ""),
                ("langchain-openai", "LangGraph, LangChain, FastAPI"), ("langgraph", "LangGraph, LangChain, FastAPI"),
                ("python-dotenv", ""), ("uvicorn", ""), ("wasmtime", "Wasmtime"))
DEPS_FRONTEND = (("@lichess-org/chessground", "Chessground"), ("react", ""), ("react-dom", ""))
DEVDEPS_FRONTEND = ("@types/react", "@types/react-dom", "@vitejs/plugin-react", "typescript", "vite", "vitest")
GAMES_LIMITS = (("models.py", "MAX_TEXT_CHARS", "2_000_000"), ("models.py", "MAX_NODES", "20_000"),
                ("pgn.py", "MAX_GAMES", "500"))
# deploy/ and deploy/bootstrap: their files, ignored names left out (ADR 21); and docker/ (ADR 20)
DEPLOY_FILES = (".terraform.lock.hcl", "README.md", "backend.hcl.example", "invite.sh",
                "network.tf", "outputs.tf", "server.tf",
                "signin.tf", "start.sh.tftpl", "terraform.tfvars.example", "variables.tf", "versions.tf", "watch.tf")
BOOTSTRAP_FILES = (".terraform.lock.hcl", "main.tf")
DOCKER_FILES = ("fetch_opa.py", "healthcheck.py", "try_image.py")
HOSTED_FILES = ("__init__.py", "config.py", "gate.py", "limits.py", "signin.py")      # backend/ace/hosted
A21_DEPLOY = "Everything above, in [`deploy/`](../../deploy/README.md):"
A21_BOOTSTRAP = ("**The bucket and that key are made once** by a small configuration of their own, "
                 "`deploy/bootstrap`, because the main one needs them to start.")
A21_JOB = ("**GitHub checks the description** on every push, in a fourth job, `deploy`: formatting, `tofu validate`, "
           "that no private file is committed, and a scan by Trivy that fails on a finding rated HIGH or CRITICAL.")
BOOTSTRAP_STAYS = "The state's bucket and key from `bootstrap/` stay too."      # deploy/README.md, Take it down
A21_APPLIED = (
    "was applied to an AWS account on 2026-12-19, the operator signed in through Cognito, and it was taken down the "
    "same day. It ran without its alarm, which the account's organisation refused.")
# ADR 21, Decision: the paragraph's opening words, and its sentence on the second and third applies
A21_BUILT = "**Built, and deployed three times.**"
A21_APPLIED_AGAIN = ("It was applied again on 2026-12-21 with `app-v0.4.1`, and on 2026-12-22 with `app-v0.4.2` and "
                     "the heartbeat alarm.")
PHASE17_BOXES = ("- [x] `deploy/`: the server, sign-in, name, log, alarm and budget in OpenTofu, with the state "
                 "encrypted; formatted and valid",
                 "- [x] The `deploy` job passes on GitHub: it passed on its first run, on 2026.12.18, and Trivy found no "
                 "HIGH or CRITICAL mistake in the description",
                 "- [x] Apply the description to an AWS account, and sign in through Cognito in a real browser: "
                 "`deploy/bootstrap` and then `deploy/` applied on 2026.12.19 in `us-east-2`, under a name delegated to Route 53. The page answered over HTTPS, the "
                 "operator signed in and reported that it works, and it was taken down the same day",
                 "- [x] Publish `app-v0.3.0`, the first image with the hosted mode: published on 2026.12.18 for both "
                 "processor kinds, its provenance verified, and the published image pulled and tried here on "
                 "`linux/arm64`, as the local app and as a hosted copy that lets nobody in",
                 "- [x] Deploy a new version: 0.4.1 applied by the operator on 2026.12.21. Signed out, the page "
                 "answered over HTTPS as `v0.4.1`, named the source at `5c1a9c3`, and refused settings and logs; the "
                 "operator then signed in and used it",
                 # ticked since 2026.12.22: what the status strip's "tried" of the heartbeat alarm rests on
                 "- [x] The alarm: the account's organisation refuses an SNS topic in `us-east-1`, so the first alarm "
                 "was never made and the first two copies ran without one. Since 2026.12.22 a heartbeat alarm in the "
                 "copy's own region replaces it. Applied that day, it read OK, and when the operator set it off by "
                 "hand both of its emails arrived",
                 # the third apply
                 "- [x] Deploy 0.4.2 with the heartbeat alarm: applied by the operator on 2026.12.22. Signed out, the "
                 "page answered over HTTPS as `v0.4.2`, named the source at `eb9bc31`, and refused settings and logs")
GAMES_FILES = ("__init__.py", "lichess.py", "models.py", "pgn.py", "position.py")

README_STATUS = ("**Status:** phases 1 to 8 and 10 of the [plan](PLAN.md) are built, and phase 9 is waiting for a "
                 "try on Lichess. Phase 11 has all eighteen [diagrams](diagrams/README.md), and phase 12 has published the "
                 "repository, its checks and the first release of the diagrams.")
README_TRIED = "Only Mammouth, Ollama, Groq and Anthropic have been tested with real models so far."
# every fenced block of README.md: (section, language, lines)
README_BLOCKS = (
    ("Run it", "bash", ("cd frontend && npm install && npm run build",
                        "cd ../backend && uv run ace-policies && uv run ace")),
    ("Run with Docker", "bash", ("docker compose up --build",)),
    ("Run with Docker", "bash", ("docker build -t ace .",
                                 "docker run --rm -p 127.0.0.1:8000:8000 -v ace-data:/data --env-file .env ace")),
    ("Add an API key", "bash", ("MAMMOUTH_API_KEY=your-key",)),
    ("Develop", "bash", ("cd backend && uv run ace", "cd frontend && npm run dev")),
    ("Develop", "bash", ("cd backend && uv run pytest && uv run ruff check .",
                         "cd frontend && npm test && npm run build")),
    ("Develop", "bash", ("python3 docker/try_image.py http://127.0.0.1:8000",)),
    ("Diagrams", "bash", ("uv run --no-project --python 3.13 python diagrams/gen-ace-family.py",)),
    ("Change a policy", "bash", ("cd backend && uv run ace-policies",)),
    ("Read the log", "text", ("21:35:10 INFO    72311c ace.policy.guard: policy material/pre: allow (0.4 ms)",)),
    ("Read the log", "bash", ("cd backend && ACE_LOG_LEVEL=TRACE uv run ace",)),
)
README_SECTIONS = ("Run it", "Run with Docker", "Host a copy for others", "Play against a bot", "Add an API key", "Use the board and panels", "Develop", "Diagrams", "Change a policy",
                   "Settings", "Read the log", "Licence")
PLAN_TESTING = ("Backend", "Policies", "The bot's chess", "Diagrams", "On GitHub", "The hosted mode", "The image", "Keys", "Logging", "Live check", "Browser")
ADR_SECTIONS = {7: ("Context", "Decision", "Consequences", "Alternatives"),
                8: ("Context", "Decision", "Consequences", "Alternatives", "Sources"),
                16: ("Context", "Decision", "Consequences", "Alternatives")}
ADR_BULLETS = {(7, "Decision"): 7, (7, "Consequences"): 4, (7, "Alternatives"): 2,
               (8, "Consequences"): 4, (8, "Alternatives"): 1, (8, "Sources"): 3,
               (16, "Consequences"): 7, (16, "Alternatives"): 4}
# ADR 16: its Decision's parts, each (heading, the header of its table or None, its table's rows, its other lines)
ADR16_CONTEXT = 3                 # paragraphs
ADR16_PARTS = (
    ("", None, 0, 1),
    ("Settings", ["Setting", "Value"], 8, 1),
    ("Rulesets", ["Ruleset", "Rules", "Enforcement"], 5, 2),
    ("Workflows", ["Workflow", "Runs on", "Does"], 4, 8),
    ("First release", None, 0, 1),
    ("Still left", None, 0, 1),
)
ADR16_SETTINGS = ("Visibility", "Issues, wiki, projects, discussions", "Merging", "Actions",
                  "Private vulnerability reporting", "Dependabot alerts", "Pages", "Code owner")
# .github/workflows: each file and its jobs, in the file's order
WORKFLOWS = (("checks.yml", ("backend", "frontend", "image", "deploy")), ("deploy.yml", ("plan", "apply")),
             ("diagrams.yml", ("regenerate",)),
             ("image-trial.yml", ("trial",)), ("image.yml", ("tag", "amd64", "arm64", "publish", "deploy")),
             ("pages.yml", ("build", "deploy")), ("release.yml", ("tag", "check", "release", "pages")))
# the four ADR 16's table names; ADR 20 names the other two (ADR 16's amendment names image.yml too)
ADR16_WORKFLOWS = ("checks.yml", "diagrams.yml", "pages.yml", "release.yml")
ADR20_WORKFLOWS = ("image-trial.yml", "image.yml")
ADR23_WORKFLOWS = ("deploy.yml",)             # ADR 16's amendment by ADR 23 names it
UNNAMED_WORKFLOWS = ()
A20_TRIAL = "which `checks.yml` and `image.yml` both call."
A20_DEPENDABOT = "Dependabot proposes each base image's new digest once a month"
NOT_REQUIRED = ("image", "deploy")  # the jobs of checks.yml that ruleset 03 does not list
# .github/rulesets: each JSON file, its "enforcement", and whether it names a bypass actor
RULESETS = (("01-main-integrity.json", "active", True), ("02-main-custodian-review.json", "active", True),
            ("03-main-required-checks.json", "disabled", False), ("04-tags-immutable.json", "active", False),
            ("05-tags-custodian-creates.json", "active", True))
RULESET_OTHER_FILES = ("README.md",)
REQUIRED_CHECKS = ("backend", "frontend", "regenerate")     # ruleset 03's contexts; the jobs of the two workflows
CODEOWNERS = (("*", "@scottcochran"),)                      # its lines that are not comments, split on spaces
PHASE12 = (6, 0)                                            # PLAN.md, phase 12: ticked and unticked boxes
# PLAN.md, phase 16: the three ticked boxes the status strip rests on
PHASE16_BOXES = ("- [x] Built and tried here on `linux/arm64`: 544 MB, Stockfish 17.1, every check passed",
                 "- [x] The `image` job passes on GitHub: it passed on its first run, on 2026.12.18",
                 "- [x] Publish `app-v0.2.0`: published on 2026.12.18 for both processor kinds, its provenance "
                 "verified, and the published image pulled and tried here on `linux/arm64`")
ADR16_AMENDED = ("**Amended by [ADR 20](0020-docker-image.md):** the app is now released too, as a Docker image, under tags prefixed "
                 "`app-`. `checks.yml` gained a third job, `image`, and `image.yml` publishes on such a tag.")
ADR16_AMENDED_21 = ("**Amended by [ADR 21](0021-multi-user-cloud-deployment.md):** `checks.yml` gained a fourth job, "
                    "`deploy`, which checks the OpenTofu description of the hosted copy without touching an AWS account.")
ADR16_AMENDED_23 = ("**Amended by [ADR 23](0023-deploy-from-github.md):** a fifth workflow, `deploy.yml`, deploys a "
                    "published release to the hosted copy after the custodian approves it. GitHub signs in to AWS "
                    "with a short-lived token and no stored key. \"No secret is stored on GitHub\" now reads: no "
                    "credential is. Two environments each hold a role's name and a region as secrets, because a "
                    "role's name holds the account's number.")
# PLAN.md, phase 19: four of its boxes, all ticked
PHASE19_BOXES = (
    "- [x] `deploy.yml`: a plan step that can only read and prints addresses and actions alone, then an apply step "
    "behind an approval, with three checks after it",
    "- [x] Apply `deploy/bootstrap` to the account, and write the private values to Parameter Store: done by the "
    "operator on 2026.12.23. The account already had GitHub's identity provider, so only the two roles were made",
    "- [x] Try a deploy from GitHub: the custodian approved run 51490328577 on 2026.12.23; it applied `app-v0.5.1`, "
    "the app answered as that version three minutes later, and the alarm read OK",
    "- [x] Push a tag, and see it deployed after one approval: `app-v0.5.2` was published on 2026.12.23 and its deploy "
    "stopped at the sign-in, before a plan, because `image.yml` did not pass the environments' secrets on. "
    "`app-v0.5.3`, the same day, was published and deployed by run 51498865801 after one approval: the app answered "
    "as that version four minutes after the apply, and the alarm read OK",
)
GITHUB_README = "The scripts GitHub's deploy runs: install OpenTofu, sign in, read the private values, plan"
VALUES_FILE = "Write one file, `deploy/values.tfvars.json`, which git ignores."
GITHUB_FILES = ("install.sh", "plan.sh", "signin.sh", "values.sh")      # deploy/github (ADR 23)
ADR16_RELEASED = ("The first release, `diagrams-v0.1.0`, was cut on 2026-12-17. The "
                  "[Pages site](https://scottcochran.github.io/chess-ace/) serves the latest release.")
ADR16_FIRST_RUN = "On the first run all 801 tests passed with none skipped."
DIAGRAMS_README_RELEASE = "**Released 2026.12.17:** `diagrams-v0.1.0`, at commit `2661a12`, release run 50200178781"
README_GITHUB = ("GitHub runs the same checks on every push to `main` and every pull request "
                 "([ADR 16](docs/adr/0016-public-repository-and-ci.md)).")
ADR8_HEAD = ["Component", "Licence", "How it is used"]
ADR8_ROWS = 6
ADR1_DECISION = 4
ADR5_LISTING = (
    "policies/",
    "  lib/common.rego             shared checks",
    "  lib/chess.rego              the rules of chess, for the bot (ADR 19)",
    "  agents/captures.rego        package ace.agents.captures",
    "  agents/...                  twelve more agents, plus chat and the bot",
    "  config/data.json            allowed providers and models, the providers each mode offers, length limits, the "
    "bot's weights and rays",
    "  cases/agents.json           allow and deny cases, shared by both test runs",
    "  cases/chat.json             the same for chat",
    "  cases/bot.json              the same for the bot, and the moves it must choose",
    "  tests/agents_test.rego      runs the cases with OPA",
)
ADR15_LAYOUT = (
    "diagrams/",
    "  README.md              index: one row per diagram, one dated note per drawing or amendment",
    "  gen-ace-family.py      the generator: all diagrams, or the ids given",
    "  ace/",
    "    <ID>-<slug>-<date>.svg",
    "    manifest.json        each diagram's file, title, anchors and link counts",
    "    src/",
    "      lib.py, metrics.py the library, copied from TOPAK",
    "      d_<id>_<slug>.py   one module per diagram: ID, SLUG, build()",
    "      AUTHORING.md       this repo's content rules and visual language",
)

F7 = "docs/adr/0007-fen-pgn-and-game-state.md"
F8 = "docs/adr/0008-licensing.md"
F1 = "docs/adr/0001-local-web-app.md"
F5 = "docs/adr/0005-opa-policy-per-agent.md"
F15 = "docs/adr/0015-generated-diagrams.md"
F16 = "docs/adr/0016-public-repository-and-ci.md"


# ---------------------------------------------------------------------------------------------- reads
def quote(rel, s):
    """`s`, once it is found word for word in the file (line breaks aside)."""
    if " ".join(s.split()) not in " ".join(records.read(rel).split()):
        raise records.RecordError(f"{rel}: no longer says {s!r}")
    return s


def ignored(name, rel, is_dir):
    """Whether a line of .gitignore (GITIGNORE) matches: a line ending in / is for folders, a line with another
    / is a path from the root, any other is a name anywhere."""
    if name == ".git":
        return True
    for pat in GITIGNORE:
        if pat.endswith("/"):
            if not is_dir:
                continue
            pat = pat[:-1]
        if fnmatch.fnmatchcase(rel if "/" in pat else name, pat) or (
                "/**/" in pat and fnmatch.fnmatchcase(rel, pat.replace("/**/", "/"))):
            return True
    return False


def folders(rel):
    """The folders directly under `rel` that .gitignore does not match, sorted. Ignored folders are not opened."""
    p = records.ROOT / rel if rel else records.ROOT
    if not p.is_dir():
        raise records.RecordError(f"{rel}: no such folder")
    return tuple(sorted(d.name for d in p.iterdir()
                        if d.is_dir() and not ignored(d.name, f"{rel}/{d.name}" if rel else d.name, True)))


def files(rel, pattern="*"):
    p = records.ROOT / rel if rel else records.ROOT
    if not p.is_dir():
        raise records.RecordError(f"{rel}: no such folder")
    return tuple(sorted(f.name for f in p.glob(pattern)
                        if f.is_file() and not ignored(f.name, f"{rel}/{f.name}" if rel else f.name, False)))


def fenced(rel, lead=None):
    """Every fenced block of a Markdown file: (the ## section it is in, its language, its lines)."""
    out, section, block = [], "", None
    for ln in records.read(rel).split("\n"):
        if block is not None:
            if ln.strip() == "```":
                out.append((section, block[0], tuple(block[1:])))
                block = None
            else:
                block.append(ln)
        elif ln.strip().startswith("```"):
            block = [ln.strip()[3:]]
        elif ln.startswith("## ") or ln.startswith("### "):
            section = ln.lstrip("# ")
    if block is not None:
        raise records.RecordError(f"{rel}: a fenced block is not closed")
    return tuple(out)


def block_in(rel, section, first):
    found = [b[2] for b in fenced(rel) if b[0] == section and b[2] and b[2][0] == first]
    if len(found) != 1:
        raise records.RecordError(f"{rel}: {len(found)} blocks under {section!r} start with {first!r}")
    return found[0]


def sections(rel):
    """A record's ## sections, in order: (name, its non-empty lines)."""
    out = []
    for ln in records.read(rel).split("\n"):
        if ln.startswith("## "):
            out.append((ln[3:], []))
        elif out and ln.strip():
            out[-1][1].append(ln)
    return out


def bullets(lines):
    return [records.plain(ln[2:]) for ln in lines if ln.startswith("- ")]


def adr16_parts(lines):
    """ADR 16's Decision, by its ### headings: (heading, table lines, other lines). The lead has heading ""."""
    out = [["", [], []]]
    for ln in lines:
        if ln.startswith("### "):
            out.append([ln[4:], [], []])
        else:
            out[-1][1 if ln.startswith("|") else 2].append(ln)
    return out


def jobs_of(rel):
    """The names of a workflow's jobs: the keys two spaces in, after its `jobs:` line."""
    lines = records.read(rel).split("\n")
    if lines.count("jobs:") != 1:
        raise records.RecordError(f"{rel}: not one 'jobs:' line")
    return tuple(m.group(1) for m in (re.fullmatch(r"  ([\w-]+):", ln) for ln in lines[lines.index("jobs:") + 1:])
                 if m)


def plan_paths():
    """PLAN.md's Project layout block as paths: braces expanded, indented lines under the line above."""
    block = [b for b in fenced("PLAN.md") if b[0] == "Project layout"]
    if len(block) != 1:
        raise records.RecordError("PLAN.md: Project layout does not hold one fenced block")
    paths, parent = set(), ""
    for ln in block[0][2]:
        if ln == PLAN_ROOT_LINE:                  # files at the root, then a folder: ROOT_FILES holds the files
            paths.add("docker")
            continue
        m = re.fullmatch(r"(  )?([\w./-]*?)(?:\{([\w,-]+)\})?/", ln)
        if not m:
            raise records.RecordError(f"PLAN.md: Project layout has a line the diagram cannot read: {ln!r}")
        stem = (parent + "/" if m.group(1) else "") + m.group(2).rstrip("/")
        if not m.group(1):
            parent = stem if not m.group(3) and "/" not in stem else parent
        for leaf in (m.group(3).split(",") if m.group(3) else [""]):
            parts = [p for p in (stem + ("/" + leaf if leaf else "")).split("/") if p]
            for i in range(1, len(parts) + 1):
                paths.add("/".join(parts[:i]))
    return tuple(sorted(paths))


def children(paths, parent):
    pre = parent + "/" if parent else ""
    return tuple(sorted(p[len(pre):] for p in paths if p.startswith(pre) and "/" not in p[len(pre):]))


# ---------------------------------------------------------------------------------------------- layout helpers
def row_cards(c, x, y, w, gap, specs, size=S):
    """A row of cards of equal height, measured over every card in the row. specs: (title, body, accent, kwargs).
    Returns (height, the cards' x, the cards' width)."""
    n = len(specs)
    cw = (w - (n - 1) * gap) / n
    h = max(c.card(0, 0, cw, t, b, draw=False, size=size, status=k.get("status")) for t, b, _, k in specs)
    xs = [x + i * (cw + gap) for i in range(n)]
    for xx, (t, b, acc, k) in zip(xs, specs):
        c.card(xx, y, cw, t, b, accent=acc, h=h, size=size, **k)
    return h, xs, cw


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
        pw = text_width(STATUS[key][0] + (f" · {extra}" if extra else ""), 11.5, True) + 18
        if px + lw + pw > x1:
            px = px0
            y += 34
        c.text(px, y + 15, lab, 13.5, "ink", bold=True)
        px += lw
        px += c.status(px, y, key, extra) + 26
    return y + 42


def not_committed(c, x, y, w):
    c.pill(x + w - 14, y + 13, "not committed", "amber", 11, dash="4 3", anchor="end")


CP, CG, CTOP, CBOT = 18, 14, 34, 20     # a folder's region: side padding, gap between cards, top and bottom room


def measured(k):
    """The arguments of a card that change its height."""
    return {a: v for a, v in k.items() if a in ("status", "status_extra", "bullets")}


def col_height(c, w, intro, specs):
    h = CTOP + c.para(0, 0, w - 2 * CP, intro, 13.5, draw=False) + 14
    h += sum(c.card(0, 0, w - 2 * CP, t, b, draw=False, size=S, **measured(k)) for t, b, _, k in specs)
    return h + CG * (len(specs) - 1) + CBOT


def col_draw(c, x, y, w, H, label, accent, intro, specs):
    """One top-level folder: a region, a line on what the records say of it, and a card per place inside it. Room
    left over (H is the tallest folder's height) is shared between the cards."""
    extra = (H - col_height(c, w, intro, specs)) / len(specs)
    c.region(x, y, w, H, label, accent, dash=None)
    yy = y + CTOP
    yy += c.para(x + CP, yy, w - 2 * CP, intro, 13.5, "muted") + 14
    for t, b, acc, k in specs:
        k = dict(k)
        gone = k.pop("ignored", False)
        hh = c.card(0, 0, w - 2 * CP, t, b, draw=False, size=S, **measured(k)) + extra
        c.card(x + CP, yy, w - 2 * CP, t, b, accent=acc, h=hh, size=S, **k)
        if gone:
            not_committed(c, x + CP, yy, w - 2 * CP)
        yy += hh + CG


def code_list(names):
    return ", ".join(f"`{n}`" for n in names)


# ---------------------------------------------------------------------------------------------- the diagram
def build():
    # ---- the records
    adrs = {a["n"]: a for a in records.adrs()}
    records.expect("docs/adr: the number of records", len(adrs), ADR_COUNT)
    records.expect("docs/adr: the status of ADRs 1, 5, 7, 8, 15, 16 and 17",
                   tuple((n, adrs[n]["status"]) for n, _ in ADR_STATUS), ADR_STATUS)
    quote("README.md", README_STATUS)
    quote("README.md", README_TRIED)
    records.expect("README.md: its sections",
                   tuple(ln[3:] for ln in records.read("README.md").split("\n") if ln.startswith("## ")),
                   README_SECTIONS)
    records.expect("README.md: its fenced blocks", fenced("README.md"), README_BLOCKS)
    gi = [ln for ln in records.read(".gitignore").split("\n") if ln.strip()]
    records.expect(".gitignore: its lines that are not comments", tuple(ln for ln in gi if not ln.startswith("#")),
                   GITIGNORE)
    records.expect(".gitignore: its comments", tuple(ln for ln in gi if ln.startswith("#")), GITIGNORE_COMMENTS)

    # ---- the tree
    records.expect("the repository root: its files", files(""), ROOT_FILES)
    level1 = folders("")
    tree = tuple((d, folders(d)) for d in level1)
    records.expect("the working tree: the folders of its top two levels", tree, TREE)
    third = tuple((p, folders(p)) for p, _ in THIRD)
    records.expect("the working tree: the folders PLAN.md's layout opens", third, THIRD)
    plan = plan_paths()
    records.expect("PLAN.md: Project layout, as paths", plan, PLAN_PATHS)
    tree_paths = set(level1)
    for d, subs in tree + third:
        tree_paths |= {f"{d}/{s}" for s in subs}
    two_deep = {p for p in tree_paths if p.count("/") < 2 and p.split("/")[0] in level1}
    opened = {p for p, _ in THIRD}
    comparable = {p for p in tree_paths if p.count("/") < 2 or p.rsplit("/", 1)[0] in opened}
    only_tree = sorted(comparable - set(plan))
    only_plan = sorted(set(plan) - comparable)

    # ---- counts and named files
    records.expect("backend/tests: its test files", files("backend/tests", "test_*.py"), BACKEND_TESTS)
    n_front = sum(1 for f in sorted((records.ROOT / "frontend/src").rglob("*.test.ts*"))
                  if f.is_file() and "node_modules" not in f.parts)
    records.expect("frontend/src: its test files", n_front, FRONTEND_TESTS)
    records.expect("docs: its notes", files("docs", "*.md"), DOCS_NOTES)
    for folder, want in POLICY_FILES:
        got = files(f"policies/{folder}")
        records.expect(f"policies/{folder}: its files", len(got) if isinstance(want, int) else got, want)
    records.expect("diagrams/ace/src: its files other than the diagrams' modules",
                   tuple(f for f in files("diagrams/ace/src") if not f.startswith("d_")), DIAGRAM_SRC)
    records.expect("diagrams: its files", files("diagrams"), DIAGRAM_FILES)
    records.read("diagrams/ace/manifest.json")
    records.expect("backend/ace/games: its files", files("backend/ace/games"), GAMES_FILES)
    records.expect("deploy: its files", files("deploy"), DEPLOY_FILES)
    records.expect("deploy/bootstrap: its files", files("deploy/bootstrap"), BOOTSTRAP_FILES)
    records.expect("deploy/github: its files", files("deploy/github"), GITHUB_FILES)
    records.expect("docker: its files", files("docker"), DOCKER_FILES)
    records.expect("backend/ace/hosted: its files", files("backend/ace/hosted"), HOSTED_FILES)
    F21 = "docs/adr/0021-multi-user-cloud-deployment.md"
    if BOOTSTRAP_STAYS not in records.read("deploy/README.md"):
        raise records.RecordError(f"deploy/README.md: no longer says {BOOTSTRAP_STAYS!r}")
    for s in (A21_DEPLOY, A21_BOOTSTRAP, A21_JOB, A21_BUILT, A21_APPLIED, A21_APPLIED_AGAIN):
        quote(F21, s)
    for box in PHASE17_BOXES:
        if box not in records.read("PLAN.md").split("\n"):
            raise records.RecordError(f"PLAN.md, phase 17: no longer has the line {box!r}")
    for rel in ("frontend/src/app/Gate.tsx", "frontend/src/app/session.ts", "frontend/src/app/session.test.ts",
                "backend/tests/test_hosted.py"):
        records.read(rel)
    records.expect("ADR 5: the Packaging listing", block_in(F5, "Packaging", "policies/"),
                   ADR5_LISTING)
    records.expect("ADR 15: the Layout block", block_in(F15, "Layout", "diagrams/"), ADR15_LAYOUT)

    # ---- licence, scripts, dependencies
    lic = tuple(ln.strip() for ln in records.read("LICENSE").split("\n") if ln.strip())[:2]
    records.expect("LICENSE: its first two lines", lic, LICENSE_HEAD)
    py = tomllib.loads(records.read("backend/pyproject.toml"))
    pk = json.loads(records.read("frontend/package.json"))
    records.expect("backend/pyproject.toml: license", py["project"]["license"], LICENCE)
    records.expect("frontend/package.json: license", pk["license"], LICENCE)
    records.expect("backend/pyproject.toml: requires-python", py["project"]["requires-python"], ">=" + PYTHON)
    records.expect("backend/.python-version", records.read("backend/.python-version").strip(), PYTHON)
    records.expect("backend/pyproject.toml: scripts", tuple(sorted(py["project"]["scripts"].items())),
                   SCRIPTS_BACKEND)
    records.expect("frontend/package.json: scripts", tuple(sorted(pk["scripts"].items())), SCRIPTS_FRONTEND)
    records.expect("backend/pyproject.toml: the dev group", tuple(py["dependency-groups"]["dev"]), DEV_BACKEND)
    records.expect("backend/pyproject.toml: dependencies",
                   tuple(sorted(re.match(r"[A-Za-z0-9_.-]+", d).group(0) for d in py["project"]["dependencies"])),
                   tuple(n for n, _ in DEPS_BACKEND))
    records.expect("frontend/package.json: dependencies", tuple(sorted(pk["dependencies"])),
                   tuple(n for n, _ in DEPS_FRONTEND))
    records.expect("frontend/package.json: devDependencies", tuple(sorted(pk["devDependencies"])), DEVDEPS_FRONTEND)
    app_py = records.read("backend/ace/api/app.py")
    if len(re.findall(r'^FRONTEND = Path\(__file__\)\.resolve\(\)\.parents\[3\] / "frontend" / "dist"$', app_py,
                      re.M)) != 1:
        raise records.RecordError("backend/ace/api/app.py: FRONTEND is no longer frontend/dist")
    for fname, const, value in GAMES_LIMITS:
        found = re.findall(rf"^{const} = ([\d_]+)$", records.read(f"backend/ace/games/{fname}"), re.M)
        records.expect(f"backend/ace/games/{fname}: {const}", found, [value])
    for fname in ("pgn.py", "position.py"):
        if not re.search(r"^import chess$", records.read(f"backend/ace/games/{fname}"), re.M):
            raise records.RecordError(f"backend/ace/games/{fname}: no longer imports chess")

    # ---- ADR 7, ADR 8, ADR 1
    sec = {}
    for n, rel in ((7, F7), (8, F8), (1, F1), (16, F16)):
        found = sections(rel)
        if n in ADR_SECTIONS:
            records.expect(f"{rel}: its sections", tuple(name for name, _ in found), ADR_SECTIONS[n])
        sec[n] = dict(found)
    for (n, name), count in ADR_BULLETS.items():
        records.expect(f"ADR {n}, {name}: its bullets", len(bullets(sec[n][name])), count)
    head8, rows8 = records.md_table(F8, "## Context")
    records.expect("ADR 8: the columns of its table", head8, ADR8_HEAD)
    records.expect("ADR 8: the rows of its table", len(rows8), ADR8_ROWS)
    components = [r[0] for r in rows8]
    text8 = records.read(F8).lower()
    for dep, row in DEPS_BACKEND + DEPS_FRONTEND:
        if row and row not in components:
            raise records.RecordError(f"ADR 8: its table has no row {row!r}, where the diagram finds {dep}")
        if not row and dep.lower() in text8:
            raise records.RecordError(f"ADR 8 now names {dep}; the diagram says it does not")
    adr1 = bullets(sec[1]["Decision"])
    records.expect("ADR 1, Decision: its bullets", len(adr1), ADR1_DECISION)
    adr1_backend = quote(F1, "Python 3.13 managed with uv, FastAPI, LangGraph 1.x.")
    adr1_frontend = quote(F1, "Vite, React, TypeScript and `@lichess-org/chessground`, managed with npm.")

    # ---- ADR 16, and the files it decides
    ctx16 = [records.plain(ln) for ln in sec[16]["Context"]]
    records.expect("ADR 16, Context: its paragraphs", len(ctx16), ADR16_CONTEXT)
    parts16 = adr16_parts(sec[16]["Decision"])
    records.expect("ADR 16, Decision: its parts", tuple((h, len(o)) for h, _, o in parts16),
                   tuple((h, o) for h, _, _, o in ADR16_PARTS))
    t16, other16 = {}, {h: [records.plain(x) for x in o] for h, _, o in parts16}
    for h, head, n, _ in ADR16_PARTS:
        if head:
            got_head, got_rows = records.md_table(F16, "### " + h)
            records.expect(f"ADR 16, {h}: its table's columns", got_head, head)
            records.expect(f"ADR 16, {h}: its table's rows", len(got_rows), n)
            t16[h] = [[records.plain(x) for x in r] for r in got_rows]
    records.expect("ADR 16, Settings: the settings it names", tuple(r[0] for r in t16["Settings"]), ADR16_SETTINGS)
    setting = dict(t16["Settings"])
    quote(F16, "with TOPAK's settings and rulesets")
    quote(F16, "on GitHub on every push to `main` and every pull request")
    records.expect(".github/workflows: its files", files(".github/workflows"), tuple(f for f, _ in WORKFLOWS))
    records.expect("ADR 16, Workflows: the files its table names", tuple(sorted(r[0] for r in t16["Workflows"])),
                   tuple(f"`{f}`" for f in ADR16_WORKFLOWS))
    a20_text = records.read("docs/adr/0020-docker-image.md")
    named = lambda f: f"`{f}`" in a20_text or f"`{f}`" in records.read(F16)       # noqa: E731
    records.expect("the workflows ADR 16's table does not name: named by ADR 20 or ADR 16's amendment, or by neither",
                   (tuple(f for f, _ in WORKFLOWS if f not in ADR16_WORKFLOWS and named(f)),
                    tuple(f for f, _ in WORKFLOWS if f not in ADR16_WORKFLOWS and not named(f))),
                   (ADR23_WORKFLOWS + ADR20_WORKFLOWS, UNNAMED_WORKFLOWS))
    quote(F16, ADR16_AMENDED)
    quote(F16, ADR16_AMENDED_21)
    quote(F16, ADR16_AMENDED_23)
    for box in PHASE19_BOXES:
        if box not in records.read("PLAN.md").split("\n"):
            raise records.RecordError(f"PLAN.md, phase 19: no longer has the line {box!r}")
    records.read(".github/dependabot.yml")
    p16 = [ln for ln in records.read("PLAN.md").split("\n")]
    for box in PHASE16_BOXES:
        if box not in p16:
            raise records.RecordError(f"PLAN.md, phase 16: no longer has the line {box!r}")
    for f, jobs in WORKFLOWS:
        records.expect(f".github/workflows/{f}: its jobs", jobs_of(f".github/workflows/{f}"), jobs)
    records.expect(".github/rulesets: its files", files(".github/rulesets"),
                   tuple(sorted(tuple(f for f, _, _ in RULESETS) + RULESET_OTHER_FILES)))
    rulesets = []
    for (f, enforcement, bypass), row in zip(RULESETS, t16["Rulesets"]):
        js = json.loads(records.read(f".github/rulesets/{f}"))
        records.expect(f".github/rulesets/{f}: its enforcement and whether it names a bypass",
                       (js["enforcement"], bool(js["bypass_actors"])), (enforcement, bypass))
        # ADR 16's row: "01, …", its Enforcement cell "Active; admins bypass" / "Disabled, …" / "Active; nobody bypasses"
        records.expect(f"ADR 16, Rulesets: the row of {f}",
                       (row[0][:2], re.match(r"[A-Za-z]+", row[2]).group(0).lower(), "admins bypass" in row[2]),
                       (f[:2], enforcement, bypass))
        rulesets.append((f, js))
    checks03 = tuple(x["context"] for r in rulesets[2][1]["rules"] if r["type"] == "required_status_checks"
                     for x in r["parameters"]["required_status_checks"])
    records.expect(".github/rulesets/03: its required checks", checks03, REQUIRED_CHECKS)
    records.expect("ADR 16, Rulesets, row 03: the checks it names", tuple(re.findall(r"`(\w+)`", t16["Rulesets"][2][1])),
                   REQUIRED_CHECKS + ("main",))
    records.expect("the jobs of checks.yml and diagrams.yml: those ruleset 03 lists, and those it does not",
                   (tuple(j for j in dict(WORKFLOWS)["checks.yml"] + dict(WORKFLOWS)["diagrams.yml"] if j in REQUIRED_CHECKS),
                    tuple(j for j in dict(WORKFLOWS)["checks.yml"] + dict(WORKFLOWS)["diagrams.yml"] if j not in REQUIRED_CHECKS)),
                   (REQUIRED_CHECKS, NOT_REQUIRED))
    owners = tuple(tuple(ln.split()) for ln in records.read("CODEOWNERS").split("\n")
                   if ln.strip() and not ln.startswith("#"))
    records.expect("CODEOWNERS: its lines", owners, CODEOWNERS)
    records.read("SECURITY.md")
    quote("README.md", README_GITHUB)
    plan_text = records.read("PLAN.md").split("\n")
    i12 = plan_text.index("### 12. Public repository and CI")
    boxes12 = []
    for ln in plan_text[i12 + 1:]:
        if ln.startswith("- ["):
            boxes12.append((ln[3] == "x", records.plain(ln[6:])))
        elif ln.strip():
            break
    records.expect("PLAN.md, phase 12: its ticked and unticked boxes",
                   (sum(1 for t, _ in boxes12 if t), sum(1 for t, _ in boxes12 if not t)), PHASE12)

    testing = []
    for ln in sections("PLAN.md") and dict(sections("PLAN.md"))["Testing"]:
        m = re.fullmatch(r"- \*\*(.+?):\*\* (.+)", ln)
        if not m:
            raise records.RecordError(f"PLAN.md, Testing: a line is not '- **Kind:** text': {ln!r}")
        testing.append((m.group(1), m.group(2)))
    records.expect("PLAN.md, Testing: its kinds", tuple(k for k, _ in testing), PLAN_TESTING)

    # ================================================================================================ canvas
    c = Canvas(ID, "The repository: what each folder holds",
               "The top two levels of the working tree, read when this diagram is built, with what the records say "
               "each place holds and which record decides it; the places git does not keep; the commands that run, "
               "test and check each part; and the licence. ADR 7 (FEN, PGN and game state), ADR 8 (the licence) and "
               "ADR 16 (the public repository and its checks) are drawn in full. **No record describes most folders one by one**: PLAN.md's layout names them, "
               "and the rest is the diagram's own comparison, marked as such. **Dashed amber places are not "
               "committed**, and the diagram does not look inside them. **The diagram reads the files in the tree, and "
               "nothing on GitHub**: no setting, no ruleset in force and no run.",
               W, "the working tree's top two levels (folders; files at the root); `.gitignore` (whole); README.md "
               "(Status, Run it, Add an API key, Develop, Diagrams, Change a policy, Settings, Licence; every "
               "fenced block; Develop, the sentence on GitHub); PLAN.md (Project layout, Testing, Requirements rows 7, 8 "
               "and 15 and the sentence under the table, phases 1, 12 and 17, the Status line's sentence on phase 18 and "
               "phase 18's two tries); "
               "ADR 1 (Decision); ADR 5 (Packaging, and the Decision's sentence that counts the packages); "
               "ADR 22 (three sentences: the card, the facts and the agent); ADR 7 "
               "(whole); ADR 8 (whole); ADR 15 (Context, Layout, What is taken from TOPAK); ADR 16 (whole); "
               "ADR 20 (the workflows it names; Consequences, the sentence on Dependabot); PLAN.md, phase 16 (three "
               "boxes); ADR 21 (four sentences on `deploy/`, its job and what has not been run; the sentence on "
               "private values); `deploy/`, `deploy/bootstrap`, `docker/` and `backend/ace/hosted` (file names); "
               "diagrams/README.md; `.github/workflows` (each file's jobs); `.github/rulesets` (each JSON file's "
               "enforcement, bypass and required checks); `CODEOWNERS`; `backend/pyproject.toml`; "
               "`frontend/package.json`; `LICENSE` (its first two lines); `backend/ace/api/app.py` and "
               "`backend/ace/games` (one line and three limits)")
    X0, X1 = c.x0, c.x1
    WW = X1 - X0
    y = c.y

    # ---- status strip
    y = status_strip(c, X0, X1, y, [(f"ADR {n}", adrs[n]["status"].lower(), "") for n, _ in ADR_STATUS] + [
        ("Phases 1 to 8 and 10 (README.md, Status)", "built", ""),
        ("Phase 9, on Lichess (README.md, Status)", "untested", ""),
        (f"{len(BACKEND_TESTS)} backend test files, with a fake model (PLAN.md, Testing)", "tested", ""),
        ("Mammouth, Ollama, Groq and Anthropic only (README.md, Add an API key)", "tried", ""),
        ("The workflows and rulesets, as files (PLAN.md, phase 12)", "built", ""),
        ("The checks on main and the first release (PLAN.md, phase 12; diagrams/README.md)", "tried", ""),
        ("The Docker image, built and tried on one computer (PLAN.md, phase 16)", "tried", ""),
        ("The `image` job on GitHub; the image published as `app-v0.2.0` (PLAN.md, phase 16)", "tried", ""),
        ("The hosted mode and `deploy/` (PLAN.md, phase 17)", "built", ""),
        ("The `deploy` job on GitHub; the image published again as `app-v0.3.0` (PLAN.md, phase 17)", "tried",
         "2026.12.18"),
        ("`deploy/` applied to an AWS account, signed in to, and taken down (PLAN.md, phase 17)", "tried", "2026.12.19"),
        ("`deploy/` applied again with 0.4.1, and signed in to (PLAN.md, phase 17)", "tried",
         "the operator, 2026.12.21"),
        ("`deploy/` applied a third time with 0.4.2 and the heartbeat alarm (PLAN.md, phase 17)", "tried",
         "the operator, 2026.12.22"),
        ("The heartbeat alarm of `deploy/watch.tf`: read OK, both emails arrived (PLAN.md, phase 17)", "tried",
         "the operator, 2026.12.22"),
        ("The selected piece: its facts, agent, policy and panel (PLAN.md, Status, phase 18)", "tested", ""),
        ("The selected piece in a browser and with a real model, on the hosted copy (PLAN.md, Status and phase 18)",
         "tried", "the operator, 2026.12.21"),
        ("Links to sources at a pinned commit (ADR 16, Still left)", "planned", ""),
    ])
    y += c.para(X0, y, WW,
                "**Accepted means decided.** What is built is as README.md's status line says: \""
                + records.plain(README_STATUS.removeprefix("**Status:** ")) + "\" The tests use a fake "
                "model (PLAN.md, Testing), and \"" + README_TRIED + "\" (README.md, Add an API key). The folders, "
                "files and counts below are the working tree's on the day the diagram was built: a new folder in "
                "the top two levels, a new record or a new test file fails the build until this diagram is "
                "amended.", 14.5, "muted") + 34

    # ================================================================================================ the tree
    y = band(c, X0, y, "The tree: the root, its eight folders, and what the records say each place holds")
    RP = 28                       # the root region's padding
    top = y + 8
    ix, iw = X0 + RP, WW - 2 * RP
    yy = top + 36
    amber = {"dash": "6 4"}
    root_specs = [
        ("`README.md`: run it, use it, develop it",
         [f"{len(README_SECTIONS)} sections: {', '.join(README_SECTIONS)}.",
          "Its commands are in the table below. Its Settings table of environment variables is drawn on B5."],
         "grey", {}),
        ("`PLAN.md`: requirements, layout, phases, testing",
         ["Requirement 7, \"ADRs and plan\": \"docs/adr and this file\", phase \"Done\" (PLAN.md, Requirements).",
          "Its Project layout block is compared with the tree below. H2 draws its phases."], "grey", {}),
        ("`LICENSE`: the GNU General Public License, version 3",
         ["ADR 8, Decision: \"add a `LICENSE` file in phase 1\". PLAN.md, phase 1, ticked: \"Set up the backend, "
          "frontend and `LICENSE`\".",
          f"The file begins \"{LICENSE_HEAD[0]}\", \"{LICENSE_HEAD[1]}\" (read at build time)."], "blue",
         {"status": "built"}),
        ("`.gitignore`: what git does not keep",
         [f"{len(GITIGNORE)} lines and two comments, drawn whole below. No record describes the file; README.md says of `.env` "
          "\"which git ignores\", and ADR 5 that the bundle \"is not committed to git\"."], "grey", {}),
        ("`CODEOWNERS`: who reviews",
         [f"ADR 16, Settings: \"{setting['Code owner']}\".",
          "The file has one line: `" + " ".join(CODEOWNERS[0]) + "` (read at build time)."], "pink",
         {"status": "built"}),
        ("`SECURITY.md`: how to report a flaw",
         [f"ADR 16, Settings, Private vulnerability reporting: \"{setting['Private vulnerability reporting']}\".",
          "PLAN.md, phase 12, ticked: \"" + boxes12[2][1] + "\"."], "pink", {"status": "built"}),
        ("`.env`: the API keys",
         ["README.md, Add an API key: \"Put it in a file called `.env` in this folder, which git ignores\".",
          "`ACE_PROVIDER` and `ACE_MODEL` \"also work in `.env`\" (README.md, Settings).",
          "This diagram never reads it."], "amber", amber),
        ("`build/`: the policy bundle",
         ["README.md, Change a policy: `uv run ace-policies` \"tests the policies and compiles them into "
          "`build/bundle.tar.gz`\".",
          "ADR 5, Packaging: \"The bundle is a build output and is not committed to git.\""], "amber", amber),
    ]
    quote("README.md", "Put it in a file called `.env` in this folder, which git ignores")
    quote("README.md", "These also work in `.env`")
    quote("README.md", "It tests the policies and compiles them into `build/bundle.tar.gz`.")
    quote(F5, "The bundle is a build output and is not committed to git.")
    quote(F8, "add a `LICENSE` file in phase 1")
    quote("PLAN.md", "- [x] Set up the backend, frontend and `LICENSE`")
    quote("PLAN.md", "| 7 | ADRs and plan | [docs/adr](docs/adr/) and this file | Done |")
    hr, xs, cw = row_cards(c, ix, yy, iw, 20, root_specs)
    for i in (6, 7):
        not_committed(c, xs[i], yy, cw)
    yy += hr + 44

    # the eight folders
    CGAP = 28
    colw = (iw - 5 * CGAP) / 6
    quote("README.md", "The default is `backend/data`, which is safe to delete")
    quote("PLAN.md", "- **Backend:** `uv run pytest` with a fake model, so tests cost nothing.")
    quote("README.md", "The policies are in `policies/`.")
    quote(F5, "The `cases` and `tests` folders are left out.")
    quote(F15, "fourteen ADRs, the plan, the README and three notes files")
    quote("diagrams/README.md", "[`findings-2026.12.17.md`](findings-2026.12.17.md)")
    backend = ("`backend/`", "teal",
               f"ADR 1, Decision, Backend: \"{adr1_backend}\" `backend/.python-version` and `pyproject.toml` both "
               f"say {PYTHON}.",
               [("`backend/ace`: the app's package",
                 ["PLAN.md, Project layout names ten packages: " + code_list(children(plan, "backend/ace")) + ".",
                  "The tree has the same ten (compared below). B1 draws what runs in them.",
                  "`hosted` holds the hosted mode of ADR 21: " + code_list(HOSTED_FILES[1:]) + ". B9 draws it.",
                  "`bot` holds the search and the rule-found facts of the bot opponents (ADR 19; README.md, Play against "
                  "a bot: \"" + README_BOT + "\"), which B7 draws.",
                  "In `facts`, `piece.py`, and in `agents/prompts`, `piece.md`: the selected piece of ADR 22 (\""
                  + A22_FACTS + "\"; \"" + records.plain(A22_AGENT) + "\").",
                  "Beside them, `logs.py`, and `api/logged.py` in `api`: the console log of ADR 17, which B6 "
                  "draws.",
                  "`pyproject.toml` gives it two commands: " + ", ".join(f"`{k}` (`{v}`)" for k, v in SCRIPTS_BACKEND)
                  + "."], "teal", {"status": "built"}),
                ("`backend/tests`: the backend's tests",
                 ["PLAN.md, Testing: \"`uv run pytest` with a fake model, so tests cost nothing.\"",
                  f"{len(BACKEND_TESTS)} files named `test_*.py`: "
                  + ", ".join(t[5:-3] for t in BACKEND_TESTS) + ".",
                  "`test_diagrams.py` regenerates the diagrams and fails on any difference (diagrams/README.md, "
                  "Checking)."], "teal", {"status": "tested"}),
                ("`backend/data`: the cache",
                 ["README.md, Settings, `ACE_DATA_DIR`: \"Where the cache is kept. The default is `backend/data`, "
                  "which is safe to delete\".",
                  "ADR 6 decides what is cached. B1 draws it."], "amber", {"dash": "6 4", "ignored": True})])
    frontend = ("`frontend/`", "brown",
                f"ADR 1, Decision, Frontend: \"{adr1_frontend}\" `package.json` has three scripts: "
                + ", ".join(f"`{k}` (`{v}`)" for k, v in SCRIPTS_FRONTEND) + ".",
                [("`frontend/src`: the page",
                  ["PLAN.md, Project layout names three folders: " + code_list(children(plan, "frontend/src"))
                   + ". The tree has the same three.",
                   f"{FRONTEND_TESTS} test files named `*.test.ts` are under it; `npm test` runs them (README.md, "
                   "Develop).",
                   "In `app`, `backendLog.ts` and its test: the backend's log in the browser's console (ADR 18; "
                   "README.md, Read the log: \"turn on **Show the backend's log in the browser console** under "
                   "**Settings**\"), which B6 draws.",
                   "In `app`, `bot.ts`, its test and `PlayMenu.tsx`: the **Play** menu and the bot opponents of ADR 19, "
                   "which B7 draws.",
                   "In `app`, `Gate.tsx`, `session.ts` and its test: the sign-in page of a hosted copy (ADR 21), "
                   "which B9 draws.",
                   "In `ace-panels`, `piece.ts` and its test: the Piece card of ADR 22 (\"" + records.plain(A22_CARD)
                   + "\").",
                   "C1 and C2 draw the page."], "brown", {"status": "built"}),
                 ("`frontend/node_modules`: installed packages",
                  ["No record names it. `.gitignore` has `node_modules/`, and README.md, Run it runs `npm install`.",
                   "That `npm install` fills it is the diagram's own remark."], "amber",
                  {"dash": "6 4", "ignored": True}),
                 ("`frontend/dist`: the built page",
                  ["No record names it. `.gitignore` has `dist/`, and README.md, Run it runs `npm run build`.",
                   "The code: `backend/ace/api/app.py` looks for the page in `frontend/dist` (read at build "
                   "time)."], "amber", {"dash": "6 4", "ignored": True})])
    policies = ("`policies/`", "violet",
                "README.md, Change a policy: \"The policies are in `policies/`.\" ADR 5, Packaging lists the folder; "
                "each card quotes that listing. B4 draws ADR 5 whole.",
                [("`policies/lib`: shared checks",
                  ["ADR 5, Packaging: `lib/common.rego`, \"shared checks\"; `lib/chess.rego`, \"the rules of chess, for "
                   "the bot (ADR 19)\". The tree: " + code_list(files("policies/lib")) + "."], "violet", {}),
                 ("`policies/agents`: one package per agent",
                  ["ADR 5, Packaging: `agents/captures.rego`, \"package ace.agents.captures\", and \"twelve more "
                   f"agents, plus chat and the bot\". The tree: {POLICY_FILES[0][1]} files, one of them `bot.rego`, the "
                   "bot opponent's (ADR 19), and one `piece.rego`, \"" + records.plain(A5_PIECE)
                   + "\" (ADR 5, Decision)."], "violet", {}),
                 ("`policies/config`: providers, models, limits",
                  ["ADR 5, Packaging: `config/data.json`, \"allowed providers and models, the providers each mode "
                   "offers, length limits, the bot's weights and rays\"."], "violet", {}),
                 ("`policies/cases`: allow and deny cases",
                  ["ADR 5, Packaging: `cases/agents.json`, \"allow and deny cases, shared by both test runs\"; "
                   "`cases/chat.json`, \"the same for chat\"; `cases/bot.json`, \"the same for the bot, and the moves it "
                   "must choose\"."], "violet", {}),
                 ("`policies/tests`: the OPA test",
                  ["ADR 5, Packaging: `tests/agents_test.rego`, \"runs the cases with OPA\". \"The `cases` and "
                   "`tests` folders are left out\" of the bundle."], "violet", {})])
    docs = ("`docs/`", "grey",
            "PLAN.md, Requirements, row 7: \"ADRs and plan\", decided in \"docs/adr and this file\".",
            [("`docs/adr`: the decision records",
              [f"{ADR_COUNT} files, numbered 1 to {ADR_COUNT} without a gap. H1 draws every one with its status."],
              "grey", {}),
             ("The notes: three files beside `docs/adr`",
              ["ADR 15, Context counts \"three notes files\". The tree: " + code_list(DOCS_NOTES) + ".",
               "Named or linked by (the diagram's own search): the ACE notes by PLAN.md, ADR 3, ADR 14 and ADR 19 (README.md links "
               "the A1 diagram on the diagrams site instead); "
               "the tutor notes by ADR 12 only; the pawn structures by README.md, PLAN.md, ADR 14 and ADR 15."], "grey", {})])
    diagrams = ("`diagrams/`", "grey",
                "ADR 15, Layout, quoted on each card. The method is TOPAK's (ADR 15, Decision).",
                [("Its files: the index and the generator",
                  ["`README.md`: \"index: one row per diagram, one dated note per drawing or amendment\". "
                   "`gen-ace-family.py`: \"the generator: all diagrams, or the ids given\".",
                   "diagrams/README.md also links `findings-2026.12.17.md`, which ADR 15's layout does not name."],
                  "grey", {}),
                 ("`proof-posters.toml`: for the link check",
                  ["ADR 16, Workflows: " + other16["Workflows"][-1][2:],
                   "ADR 15's layout does not name it; ADR 15's status line says ADR 16 adds it."], "grey", {}),
                 ("`diagrams/ace`: the diagrams and their source",
                  ["`<ID>-<slug>-<date>.svg`; `manifest.json`: \"each diagram's file, title, anchors and link "
                   "counts\"; `src/` with `lib.py, metrics.py` \"the library, copied from TOPAK\", `d_<id>_<slug>.py` "
                   "\"one module per diagram: ID, SLUG, build()\", and `AUTHORING.md`.",
                   "The tree's `src` also has `records.py`, which ADR 15's layout does not name."], "grey", {})])
    enc = {n: n.replace(" ", "%20").replace("(", "%28").replace(")", "%29") for n in DOCS_NOTES}
    links = tuple((n, tuple(rel for rel in ["README.md", "PLAN.md"] + [adrs[k]["file"] for k in sorted(adrs)]
                            if enc[n] in records.read(rel) or n in records.read(rel))) for n in DOCS_NOTES)
    records.expect("the records that link each note of docs/", links, NOTE_LINKS)
    if any(w in "\n".join(ADR15_LAYOUT) for w in ("records.py", "findings", "proof-posters")):
        raise records.RecordError("ADR 15's layout now names records.py, the findings file or proof-posters.toml")
    if "proof-posters.toml" not in other16["Workflows"][-1] or "proof-posters.toml" not in adrs[15]["status_note"]:
        raise records.RecordError("ADR 16's last Workflows bullet or ADR 15's status line no longer names "
                                  "proof-posters.toml")
    github = ("`.github/`", "pink",
              "ADR 16, Decision: the repository is public, \"with TOPAK's settings and rulesets\", and the checks run "
              "\"on GitHub on every push to `main` and every pull request\". PLAN.md, phase 12 ticks both folders' "
              "files.",
              [("`.github/workflows`: the checks GitHub runs",
                [f"ADR 16, Workflows names {len(ADR16_WORKFLOWS)} in its table: " + code_list(ADR16_WORKFLOWS)
                 + f". The tree has {len(WORKFLOWS)} (compared at build time): ADR 20 names "
                 + code_list(ADR20_WORKFLOWS) + ". `image.yml` publishes the app's image on an `app-v` tag, and "
                 "`image-trial.yml` is the one \"" + quote("docs/adr/0020-docker-image.md", A20_TRIAL)[:-1]
                 + "\". B8 draws both.",
                 "`deploy.yml` is ADR 23's, named by ADR 16's third amendment: \"" + records.plain(ADR16_AMENDED_23)
                 + "\" PLAN.md, phase 19, ticks \"" + records.plain(PHASE19_BOXES[0][6:]) + "\" and \""
                 + records.plain(PHASE19_BOXES[2][6:]) + "\": **tried once**, started by hand, as the plan's "
                 "record. `image.yml`'s fifth job, `deploy`, calls it after `publish`; the plan ticks that too: \""
                 + records.plain(PHASE19_BOXES[3][6:]) + "\". No diagram draws it yet.",
                 "`checks.yml`'s fourth job, `deploy`, is ADR 21's: \"" + records.plain(A21_JOB) + "\" The plan "
                 "ticks \"" + records.plain(PHASE17_BOXES[1][6:]) + "\".",
                 "`.github/dependabot.yml` is there too: \"" + quote("docs/adr/0020-docker-image.md", A20_DEPENDABOT)
                 + "\" (ADR 20, Consequences).",
                 "Their jobs, read from the files: " + "; ".join(
                     f"`{f}` has " + code_list(j) for f, j in WORKFLOWS) + ".",
                 "README.md, Develop: \"" + records.plain(README_GITHUB) + "\"",
                 "The table is drawn whole below, under ADR 16."], "pink", {"status": "built"}),
               ("`.github/rulesets`: the branch and tag rules, as JSON",
                ["ADR 16, Rulesets: \"" + other16["Rulesets"][0] + "\"",
                 f"The tree: {len(RULESETS)} JSON files, numbered 01 to 05, and `README.md`.",
                 "Each file's enforcement and bypass are compared with ADR 16's table when this is built. The "
                 "rulesets in force are on GitHub, which the diagram does not read."], "pink", {"status": "built"})])

    deploy = ("`deploy/`", "amber",
              "ADR 21, What OpenTofu describes: \"Everything above, in `deploy/`\". PLAN.md, phase 17, ticked: \""
              + records.plain(PHASE17_BOXES[0][6:]) + "\". B9 draws ADR 21 whole.",
              [("`deploy/`: the description of one AWS server",
                [f"{len(DEPLOY_FILES)} files (read at build time): " + code_list(DEPLOY_FILES) + ".",
                 "ADR 21, Decision: the description \"" + A21_APPLIED + "\" PLAN.md, phase 17, ticked: \""
                 + records.plain(PHASE17_BOXES[2][6:]) + "\"; and, of the second apply: \""
                 + records.plain(PHASE17_BOXES[4][6:]) + "\".",
                 "ADR 21, Decision, goes on: \"" + records.plain(A21_APPLIED_AGAIN) + "\" PLAN.md, phase 17, ticked, "
                 "of the third apply: \"" + records.plain(PHASE17_BOXES[6][6:]) + "\"; and of the alarm: \""
                 + records.plain(PHASE17_BOXES[5][6:]) + "\".",
                 "`invite.sh` invites people in the user pool (deploy/README.md, Invite someone). It is not part of "
                 "what was applied: it was tried on 2026.12.30 against a stand-in for the AWS CLI only, and has "
                 "invited nobody yet.",
                 "The diagram reads the file names only, and runs no `tofu`."], "amber",
                {"status": "tried", "status_extra": "applied three times: 2026.12.19, 12.21, 12.22"}),
               ("`deploy/bootstrap`: the state's bucket and key",
                ["ADR 21: \"" + records.plain(A21_BOOTSTRAP) + "\"",
                 "The tree: " + code_list(BOOTSTRAP_FILES) + ". PLAN.md, phase 17: \"`deploy/bootstrap` and then "
                 "`deploy/` applied on 2026.12.19\". deploy/README.md, Take it down: \"" + BOOTSTRAP_STAYS + "\""],
                "amber", {"status": "tried", "status_extra": "applied once, 2026.12.19; kept"}),
               ("`deploy/github`: the scripts GitHub's deploy runs",
                ["The tree: " + code_list(GITHUB_FILES) + ". deploy/README.md, What is where: \""
                 + quote("deploy/README.md", GITHUB_README) + "\"",
                 "`deploy/bootstrap/main.tf` also describes GitHub's identity provider and the two roles the scripts "
                 "sign in as (B9 reads its resources). PLAN.md, phase 19, ticked: \""
                 + records.plain(PHASE19_BOXES[1][6:]) + "\".",
                 "They ran in the deploys of `app-v0.5.1` and `app-v0.5.3`, by the plan's boxes that the workflows' card quotes. The "
                 "diagram reads the file names only, and runs no script."],
                "amber", {"status": "tried", "status_extra": "two deploys, 2026.12.23"}),
               ("Private values and downloads",
                ["`terraform.tfvars`, `backend.hcl` and `.terraform/`. ADR 21: \"" + A21_PRIVATE + "\"",
                 "`.gitignore` has seven lines for `deploy/`, drawn below. The diagram never lists or reads these."],
                "amber", {"dash": "6 4", "ignored": True})])
    docker = ("`docker/`", "teal",
              "ADR 20: the scripts the image's build, its health check and its trial use. B8 draws ADR 20 whole.",
              [("`docker/`: three scripts",
                ["The tree: " + code_list(DOCKER_FILES) + ".",
                 "README.md, Develop runs `python3 docker/try_image.py http://127.0.0.1:8000`."], "teal",
                {"status": "built"})])
    hb = col_height(c, colw, backend[2], backend[3])
    hf = col_height(c, colw, frontend[2], frontend[3])
    hp = col_height(c, colw, policies[2], policies[3])
    hd = col_height(c, colw, docs[2], docs[3])
    hg = col_height(c, colw, diagrams[2], diagrams[3])
    hgh = col_height(c, colw, github[2], github[3])
    hdp, hdk = col_height(c, colw, deploy[2], deploy[3]), col_height(c, colw, docker[2], docker[3])
    VG = 34
    H = max(hb, hf, hp, hgh, hd + VG + hg, hdp + VG + hdk)
    spare = H - (hd + VG + hg)
    spare2 = H - (hdp + VG + hdk)
    for i, (label, accent, intro, specs) in enumerate((github, backend, frontend, policies)):
        col_draw(c, ix + i * (colw + CGAP), yy, colw, H, label, accent, intro, specs)
    x4 = ix + 4 * (colw + CGAP)
    col_draw(c, x4, yy, colw, hd + spare / 2, *docs)
    col_draw(c, x4, yy + hd + spare / 2 + VG, colw, hg + spare / 2, *diagrams)
    x5 = ix + 5 * (colw + CGAP)
    col_draw(c, x5, yy, colw, hdp + spare2, *deploy)
    col_draw(c, x5, yy + hdp + spare2 + VG, colw, hdk, *docker)
    yy += H + RP
    c.region(X0, top, WW, yy - top, "The repository root", "grey", dash=None)
    y = yy + 22
    y += c.legend(X0, y, [("box", "teal", "the backend"), ("box", "brown", "the page"), ("box", "violet", "policies"),
                          ("box", "grey", "records, notes and diagrams"), ("box", "blue", "the licence"),
                          ("box", "pink", "for GitHub, an outside service: workflows, rulesets, owners, security"),
                          ("box", "amber", "not committed: `.gitignore` matches it, and the diagram does not look "
                           "inside", "6 4")]) + 40

    # ================================================================================================ compared
    y = band(c, X0, y, "The tree against PLAN.md, Project layout: the diagram's own comparison")
    DECIDES = {
        "": "ADR 1, Decision: \"a Python backend and a React page\". ADR 5: policies. ADR 15: `diagrams/`. ADR 16: "
            "`.github/`. ADR 20: `docker/`. ADR 21: `deploy/`. PLAN.md, Requirements, row 7: `docs/adr`",
        ".github": "ADR 16, Rulesets and Workflows",
        "backend": "ADR 1, Decision, Backend",
        "backend/ace": "By the folders' names, the diagram's own reading: `facts` ADR 2; `graph`, `agents` ADR 3; "
                       "`providers` ADR 4; `policy` ADR 5; `games` ADR 7 and ADR 9; `reference` ADR 14; `api` ADR 1; `bot` ADR 19; `hosted` ADR 21",
        "deploy": "ADR 21, What OpenTofu describes",
        "diagrams": "ADR 15, Layout",
        "diagrams/ace": "ADR 15, Layout",
        "docker": "ADR 20: the three scripts the image's build, its health check and its trial use",
        "docs": "PLAN.md, Requirements, row 7",
        "frontend": "ADR 1, Decision, Frontend",
        "frontend/src": "No record assigns them. ADR 10, ADR 11 and ADR 12 decide the page",
        "policies": "ADR 5, Packaging, which names all five",
    }
    quote(F1, "Build a local web app with a Python backend and a React page.")
    rows = []
    for parent in [""] + list(level1) + [p for p, _ in THIRD]:
        t = children(comparable, parent)
        p = children(plan, parent)
        ot, op = [n for n in t if n not in p], [n for n in p if n not in t]
        verdict = "the same folders" if not (ot or op) else "[[red|" + "; ".join(
            ([f"only in the tree: {', '.join(ot)}"] if ot else [])
            + ([f"only in the plan: {', '.join(op)}"] if op else [])) + "]]"
        cells = [f"`{parent}/`" if parent else "the root", code_list(t), code_list(p), verdict, DECIDES[parent]]
        rows.append(cells if not (ot or op) else {"cells": cells, "accent": "red"})
    rows.append(["the root's files", code_list(ROOT_FILES), "`Dockerfile`, `compose.yaml`: the layout's one line that names files",
                 "not comparable", "`LICENSE`: ADR 8 and PLAN.md, phase 1. `PLAN.md`: Requirements, row 7. "
                 "`CODEOWNERS` and `SECURITY.md`: ADR 16, Settings. `Dockerfile`, `.dockerignore` and `compose.yaml`: "
                 "ADR 20. No record decides `README.md` or `.gitignore`"])
    y += c.table(X0, y, [("Folder", 190, {"bold": True}), ("Its folders in the working tree, sorted", 600),
                         ("Its folders in PLAN.md, Project layout, sorted", 600), ("Compared", 300),
                         ("Which record decides what is in it", WW - 1690)], rows, size=S, anchor="compared") + 14
    y += c.para(X0, y, WW,
                "Folders only, read with `pathlib`; names that `.gitignore` matches, and `.git`, are left out, so "
                "`build/`, `backend/data`, `frontend/dist` and `frontend/node_modules` are not in either column. "
                "The third level is read only under the three folders the plan's layout opens. "
                + (f"**The plan's layout and the tree name the same {len(plan)} folders.**" if not (only_tree or only_plan)
                   else "[[red|The plan's layout and the tree differ]]: " + code_list(only_tree + only_plan) + ".")
                + " The last column is the diagram's own: B1 notes that no record describes what each folder "
                "holds, and PLAN.md, Requirements names a record for each requirement, not for each folder.",
                13.5, "muted") + 40

    # ================================================================================================ commands
    y = band(c, X0, y, "Run, test and check each part: every command the records give")
    blocks = {(s, i): lines for i, (s, _, lines) in enumerate(README_BLOCKS)}
    run, dk1, dk2, dev, tst, tri, dia, pol, trc = (README_BLOCKS[i][2] for i in (0, 1, 2, 4, 5, 6, 7, 8, 10))
    dr = records.read("diagrams/README.md")
    regen_some = quote("diagrams/README.md",
                       "uv run --no-project --python 3.13 python diagrams/gen-ace-family.py B3 H1")
    regen_check = quote("diagrams/README.md", "--generator diagrams/gen-ace-family.py --family-dir diagrams/ace "
                        "--python 3.13 --expect B3")
    render = quote("diagrams/README.md", "--family-dir diagrams/ace --width 1800")
    if "scripts/regen_check.py" not in dr or "scripts/render.py B3" not in dr:
        raise records.RecordError("diagrams/README.md: no longer gives the skill's two commands")
    quote(F15, "--generator diagrams/gen-ace-family.py --family-dir diagrams/ace --python 3.13")
    quote("PLAN.md", "- **Policies:** `opa test policies/`, with allow and deny cases for all fifteen policies.")
    quote("README.md", "You need [uv](https://docs.astral.sh/uv/), Node.js, Stockfish and OPA (`brew install "
          "stockfish opa`).")
    quote("README.md", "`TRACE` adds whole prompts, replies, policy input and results, and request bodies, so it puts "
          "your games and questions on the console")
    quote("README.md", "No API key is logged at any level.")
    quote("README.md", "To read the same lines in the browser, turn on **Show the backend's log in the browser "
          "console** under **Settings** and open the developer console")
    for rel in LOG_FILES + BOT_FILES + PIECE_FILES:
        records.read(rel)
    for s22 in (A22_FACTS, A22_AGENT, A22_CARD):
        quote("docs/adr/0022-describe-the-selected-piece.md", s22)
    quote(F5, A5_PIECE)
    quote("PLAN.md", PLAN_PHASE18)
    for box in PHASE18_TRIED:
        if box not in records.read("PLAN.md").split("\n"):
            raise records.RecordError(f"PLAN.md, phase 18: no longer has the line {box!r}")
    quote("README.md", README_BOT)
    quote("README.md", "Open <http://127.0.0.1:8000>.")
    quote("README.md", "Run these in two terminals, then open <http://127.0.0.1:5173>. The page reloads as you edit "
          "it.")
    quote("README.md", "After a change, run this and restart the backend:")
    quote("README.md", "Until the bundle exists, AI commentary is blocked and the facts still show.")
    quote("README.md", "so `uv run pytest` fails when one is out of date")
    quote(F5, "`uv run ace-policies` checks and tests the policies, then builds the bundle. It stops if a test "
          "fails.")
    assert len(blocks) == 11
    quote("README.md", "With Docker, nothing else needs installing")
    quote("README.md", "One image holds the backend, the page, the policy bundle and Stockfish:")
    quote("README.md", "The port is published on this computer alone.")
    quote("README.md", "It also builds the Docker image and tries it. To do that here, with a container running on "
          "port 8000:")
    for rel in ("Dockerfile", "compose.yaml", "docker/try_image.py"):
        records.read(rel)
    crow = [
        [f"`{run[0]}`", "First line of two to run the app. Needs uv, Node.js, Stockfish and OPA (`brew install "
         "stockfish opa`).", "README.md, Run it",
         "`frontend/package.json`: `build` is `tsc --noEmit && vite build`"],
        [f"`{run[1]}`", "Second line: then \"Open http://127.0.0.1:8000\". \"Until the bundle exists, AI commentary "
         "is blocked and the facts still show.\"", "README.md, Run it and Change a policy",
         "`backend/pyproject.toml`: scripts `ace` and `ace-policies`"],
        [f"`{dk1[0]}`", "The other way to run the app: \"With Docker, nothing else needs installing\". \"One image "
         "holds the backend, the page, the policy bundle and Stockfish\". Then \"Open http://127.0.0.1:8000\"; \"The "
         "port is published on this computer alone.\"", "README.md, Run with Docker; ADR 20, drawn whole on B8",
         "`Dockerfile` and `compose.yaml` are there; the diagram builds no image"],
        [f"`{dk2[0]}`", "The same without Compose, first line: build the image.", "README.md, Run with Docker",
         "`Dockerfile` is there"],
        [f"`{dk2[1]}`", "Second line: run it, with the port on this computer alone, the cache in a volume and the "
         "keys from `.env`.", "README.md, Run with Docker", "not run by the diagram"],
        [f"`{dev[0]}`", "One of two terminals for developing.", "README.md, Develop", "script `ace`"],
        [f"`{dev[1]}`", "The other terminal: \"then open http://127.0.0.1:5173. The page reloads as you edit it.\"",
         "README.md, Develop", "`package.json`: `dev` is `vite`"],
        [f"`{tst[0]}`", "\"Run the tests\": the backend's tests \"with a fake model, so tests cost nothing\", "
         "which also regenerate the diagrams and fail \"if a committed one is out of date\"; then the linter.",
         "README.md, Develop; PLAN.md, Testing (Backend, Diagrams)",
         "the dev group: " + code_list(DEV_BACKEND) + f"; {len(BACKEND_TESTS)} test files"],
        [f"`{tst[1]}`", "\"Run the tests\": the page's tests, then a build, which checks the types first.",
         "README.md, Develop", f"`test` is `vitest run`; {FRONTEND_TESTS} test files; `build` starts with `tsc "
         "--noEmit`"],
        [f"`{tri[0]}`", "GitHub \"also builds the Docker image and tries it. To do that here, with a container "
         "running on port 8000\".", "README.md, Develop; ADR 20, Checks on GitHub",
         "`docker/try_image.py` is there; the diagram does not run it"],
        [f"`{pol[0]}`", "\"After a change, run this and restart the backend\". It \"checks and tests the policies, "
         "then builds the bundle. It stops if a test fails.\"",
         "README.md, Change a policy; ADR 5, Packaging", "script `ace-policies` is `ace.policy.bundle:main`"],
        [f"`{trc[0]}`", "Runs the backend with the log at its lowest level: \"`TRACE` adds whole prompts, replies, "
         "policy input and results, and request bodies, so it puts your games and questions on the console\". "
         "\"No API key is logged at any level.\"", "README.md, Read the log; ADR 17, drawn whole on B6",
         "`backend/ace/logs.py` is there; the diagram does not run it"],
        ["`opa test policies/`", "The policies' own tests, \"with allow and deny cases for all fifteen policies\".",
         "PLAN.md, Testing (Policies)", f"{POLICY_FILES[0][1]} files in `policies/agents`; the diagram does not run "
         "`opa`"],
        [f"`{dia[0]}`", "Regenerates every diagram, from the repository root. \"`uv run pytest` fails when one is "
         "out of date\".", "README.md, Diagrams; diagrams/README.md, Regenerating",
         "`diagrams/gen-ace-family.py` is there"],
        [f"`{regen_some}`", "Regenerates some diagrams, by id.", "diagrams/README.md, Regenerating", ""],
        ["`uv run ../TOPAK/…/scripts/regen_check.py " + regen_check + "`",
         "The skill's check: which diagrams changed, and whether each was expected. Needs the TOPAK repository "
         "beside this one.", "diagrams/README.md, Checking; ADR 15, Checking (without `--expect`)",
         "not run by the diagram"],
        ["`uv run ../TOPAK/…/scripts/render.py B3 " + render + "`",
         "Renders both themes to look at; `rsvg-convert` and Chrome are needed.", "diagrams/README.md, Checking",
         "not run by the diagram"],
    ]
    quote("PLAN.md", "regenerates the diagrams and fails if a committed one is out of date")
    quote("diagrams/README.md", "It needs the TOPAK repository\nbeside this one")
    y += c.table(X0, y, [("Command", 900, {}), ("What it does, as the record says", 900),
                         ("Where it is documented", 500), ("What the build checks", WW - 2300)], crow, size=S,
                 anchor="commands") + 14
    y += c.para(X0, y, WW,
                f"README.md has {len(README_BLOCKS)} fenced blocks; the diagram holds all of them and draws the "
                "nine that are commands (the other two are the one line of `.env`, `MAMMOUTH_API_KEY=your-key`, and "
                "the sample log line of Read the log). The two "
                "TOPAK commands are shortened here at `…`; diagrams/README.md gives them whole. Quoted words are "
                "the record's; the rest is a paraphrase.", 13.5, "muted") + 40

    # ================================================================================================ ignore + tests
    y = band(c, X0, y, "What git does not keep (`.gitignore`, whole) and what is tested (PLAN.md, Testing, whole)")
    LW = 1280
    G = 40
    said = {
        ".env": "README.md, Add an API key: \"Put it in a file called `.env` in this folder, which git ignores\". "
                "ADR 4: \"Keys come from `.env` or the settings screen.\"",
        "*.key": "No record names it.",
        ".venv/": "No record names it.",
        "__pycache__/": "No record names it.",
        ".pytest_cache/": "No record names it. README.md, Develop runs `uv run pytest`.",
        ".ruff_cache/": "No record names it. README.md, Develop runs `uv run ruff check .`.",
        "node_modules/": "No record names it. README.md, Run it runs `npm install`.",
        "dist/": "No record names it. README.md, Run it runs `npm run build`; the backend's code looks for the page "
                 "in `frontend/dist`.",
        "build/": "README.md, Change a policy: `build/bundle.tar.gz`. ADR 5, Packaging: \"The bundle is a build "
                  "output and is not committed to git.\"",
        "*.tsbuildinfo": "No record names it.",
        ".DS_Store": "No record names it.",
        "backend/data/": "README.md, Settings: \"The default is `backend/data`, which is safe to delete\". ADR 6: "
                         "\"The cache contains positions and commentary, never keys.\"",
        "deploy/**/.terraform/": "No record names it. The file's comment: \"the downloaded providers\".",
        "deploy/**/*.tfvars": f"ADR 21, What OpenTofu describes: \"{A21_PRIVATE}\"",
        "deploy/**/*.tfvars.json": "deploy/README.md, Deploy from GitHub: \"" + quote("deploy/README.md", VALUES_FILE)
                                   + "\" It is stored in Parameter Store and then deleted (ADR 23, Private values).",
        "deploy/**/backend.hcl": "ADR 21, the same sentence. `deploy/backend.hcl.example` is committed.",
        "deploy/**/*.tfstate": "No record names it. ADR 21 keeps the state in an S3 bucket, encrypted, not in a file here.",
        "deploy/**/*.tfstate.*": "No record names it.",
        "deploy/**/*.tfplan": "No record names it. The `deploy` job of `checks.yml` fails if a file of these "
                              "four kinds is committed.",
    }
    quote("docs/adr/0021-multi-user-cloud-deployment.md", A21_PRIVATE)
    for name in ("deploy/terraform.tfvars.example", "deploy/backend.hcl.example", "deploy/.terraform.lock.hcl",
                 "deploy/bootstrap/.terraform.lock.hcl"):
        if not (records.ROOT / name).is_file():
            raise records.RecordError(f"{name}: no such file")
    quote("docs/adr/0004-model-providers-and-keys.md", "Keys come from `.env` or the settings screen.")
    quote("docs/adr/0006-analysis-trigger-and-cache.md", "The cache contains positions and commentary, never keys.")
    records.expect("the diagram's notes on .gitignore", tuple(said), GITIGNORE)
    top = y
    hl = c.table(X0, top, [("Line", 190, {}), ("What the records say of it", LW - 190)],
                 [{"cells": [f"`{g}`", said[g]], "accent": "amber"} if not said[g].startswith("No record")
                  else [f"`{g}`", said[g]] for g in GITIGNORE], size=S, anchor="gitignore")
    hl += 12 + c.para(X0, top + hl + 12, LW,
                      f"All {len(GITIGNORE)} lines that are not comments, in the file's order. Tinted rows are the "
                      f"{sum(1 for g in GITIGNORE if not said[g].startswith('No record'))} a record speaks of. Before "
                      "the six lines for `deploy/` the file has two comment lines: \""
                      + "\" \"".join(g.lstrip("# ") for g in GITIGNORE_COMMENTS) + "\" Both lock files and both "
                      "examples exist (read at build time). "
                      "The diagram holds the lines and uses them to leave ignored names out of the tree; it does "
                      "not check which ignored places exist on this machine.", 13.5, "muted")
    in_tree = {
        "Backend": f"{len(BACKEND_TESTS)} `test_*.py` files in `backend/tests`",
        "Policies": "`policies/tests/agents_test.rego`, `policies/cases/agents.json` and `chat.json`; "
                    "`backend/tests/test_policy.py`",
        "The bot's chess": "`backend/tests/test_bot.py` and `policies/cases/bot.json`. B7 draws what they compare",
        "Diagrams": "`backend/tests/test_diagrams.py` (diagrams/README.md, Checking)",
        "The hosted mode": "`backend/tests/test_hosted.py`. No file under `deploy/` is a test. B9 draws ADR 21 whole",
        "The image": "`.github/workflows/checks.yml`, job `image`, and `docker/try_image.py`. PLAN.md, phase 16: \"" + records.plain(PHASE16_BOXES[1][6:])
                     + "\". B8 draws what it checks",
        "On GitHub": "`.github/workflows/checks.yml` (jobs " + code_list(dict(WORKFLOWS)["checks.yml"]) + ") and `diagrams.yml` (job "
                     + code_list(dict(WORKFLOWS)["diagrams.yml"]) + "). The diagram did not read a run",
        "Keys": "The diagram did not look for it",
        "Logging": "`backend/tests/test_logs.py`",
        "Live check": "Not a file. README.md: \"" + README_TRIED + "\"",
        "Browser": f"{FRONTEND_TESTS} `*.test.ts` files under `frontend/src`, which `npm test` runs. The plan does "
                   "not say whether this line means them",
    }
    RX = X0 + LW + G
    RW = X1 - RX
    hr2 = c.table(RX, top, [("Kind", 130, {"bold": True}), ("PLAN.md, Testing", 760),
                            ("In the tree: the diagram's own look", RW - 890)],
                  [[k, records.plain(t), in_tree[k]] for k, t in testing], size=S, anchor="testing")
    hr2 += 12 + c.para(RX, top + hr2 + 12, RW,
                       f"The plan's {len(testing)} lines, whole, read from the file. The right column is the diagram's own: "
                       "file names and counts from the tree, held as literals. PLAN.md, Testing names neither "
                       "`npm test` nor `ruff`; README.md, Develop runs both.", 13.5, "muted")
    for word in ("npm test", "ruff", "vitest"):
        if any(word in t for _, t in testing):
            raise records.RecordError(f"PLAN.md, Testing now names {word}; the diagram says it does not")
    y = top + max(hl, hr2) + 44

    # ================================================================================================ ADR 8
    y = band(c, X0, y, "ADR 8, drawn whole: license the project under GPL-3.0-or-later", status="accepted")
    top = y
    T8 = 1180
    c.text(X0, top + 15, "Context: the components and their licences (ADR 8's table, whole)", 15, "faint", bold=True)
    h8 = 28 + c.table(X0, top + 28, [(head8[0], 330, {"bold": True}), (head8[1], 340), (head8[2], T8 - 670)],
                      [[records.plain(x) for x in r] for r in rows8], size=S, anchor="adr8-components")
    ctx8 = [ln for ln in sec[8]["Context"] if not ln.startswith("|")]
    records.expect("ADR 8, Context: its lines outside the table", len(ctx8), 1)
    h8 += 12 + c.para(X0, top + h8 + 12, T8, "ADR 8, Context, after the table: " + records.plain(ctx8[0]), 14, "ink")
    dec8 = [ln for ln in sec[8]["Decision"]]
    records.expect("ADR 8, Decision: its lines", len(dec8), 2)
    if not dec8[1].startswith("**Amended by [ADR 20]"):
        raise records.RecordError("ADR 8, Decision: its second line is no longer the amendment by ADR 20")
    CX = X0 + T8 + G
    CW = (X1 - CX - G) / 2
    b1 = stack(c, CX, top, CW, [
        ("Decision (ADR 8)", [records.plain(dec8[0]), records.plain(dec8[1]) + " (B8 draws ADR 20 whole.)",
                              f"Checked at build time: `LICENSE` begins \"{LICENSE_HEAD[0]}\"; `backend/pyproject.toml` "
                              f"and `frontend/package.json` both say `{LICENCE}`."], "blue", {"status": "built"}),
        ("Alternatives (ADR 8)", bullets(sec[8]["Alternatives"]), "grey", {}),
    ])
    b2 = stack(c, CX + CW + G, top, CW, [
        ("Consequences (ADR 8)", bullets(sec[8]["Consequences"]), "blue", {}),
        ("Sources (ADR 8)", [re.sub(r"\[([^\]]+)\]\(https://([^)]*)\)", r"\1: `\2`", ln[2:])
                             for ln in sec[8]["Sources"] if ln.startswith("- ")], "grey", {}),
    ])
    y = max(top + h8, b1, b2) + 30

    # the declared dependencies against ADR 8's table
    c.text(X0, y + 15, "The declared dependencies against ADR 8's table: the diagram's own comparison", 15, "faint",
           bold=True)
    y += 28
    drow = []
    for where, deps in (("backend", DEPS_BACKEND), ("frontend", DEPS_FRONTEND)):
        for dep, row in deps:
            cells = [where, f"`{dep}`", row or "[[amber|no row names it]]"]
            drow.append(cells if row else {"cells": cells, "accent": "amber"})
    DT = 1180
    top = y
    hd8 = c.table(X0, top, [("Declared in", 170, {"bold": True}), ("Dependency", 330),
                            ("The row of ADR 8's table that names it", DT - 500)], drow, size=S, anchor="dependencies")
    unnamed_b = [d for d, r in DEPS_BACKEND if not r]
    unnamed_f = [d for d, r in DEPS_FRONTEND if not r]
    bd = stack(c, X0 + DT + G, top, X1 - X0 - DT - G, [
        ("What the comparison shows (the diagram's own, not ADR 8's)", [
            f"`backend/pyproject.toml` declares {len(DEPS_BACKEND)} dependencies and `frontend/package.json` "
            f"{len(DEPS_FRONTEND)}. ADR 8's table has a row for {len(DEPS_BACKEND) - len(unnamed_b)} of the "
            f"backend's and {len(DEPS_FRONTEND) - len(unnamed_f)} of the page's.",
            "**No row names** " + code_list(unnamed_b) + " (imported by the backend) or " + code_list(unnamed_f)
            + " (the page's). The diagram does not state their licences: no record does.",
            "Development tools are in neither column: " + code_list(d.split(">")[0] for d in DEV_BACKEND) + " and "
            + code_list(DEVDEPS_FRONTEND) + ".",
            "Stockfish and OPA are programs, not declared dependencies: \"The Stockfish and OPA programs are not "
            "bundled\" (ADR 8, Decision), amended by ADR 20: the app's image holds Debian's Stockfish package, and the "
            "repository still bundles neither.",
            "The diagrams' library is a copy of TOPAK's, and ADR 15 covers it: \"TOPAK's code is Apache-2.0, which "
            "may be included in this GPL-3.0-or-later project\"; \"The copied files keep their notice.\"",
        ], "amber", {}),
    ])
    quote(F8, "The Stockfish and OPA programs are not bundled.")
    quote(F15, "TOPAK's code is Apache-2.0, which may be included in this GPL-3.0-or-later project")
    quote(F15, "The copied files keep their notice.")
    y = max(top + hd8, bd) + 44

    # ================================================================================================ ADR 7
    y = band(c, X0, y, "ADR 7, drawn whole: use python-chess for FEN, PGN and game state (`backend/ace/games`)",
             status="accepted")
    ctx7 = sec[7]["Context"]
    records.expect("ADR 7, Context: its lines", len(ctx7), 1)
    top = y
    cw3 = (WW - 2 * G) / 3
    a1 = stack(c, X0, top, cw3, [
        ("Context (ADR 7)", [records.plain(ctx7[0])], "grey", {}),
        ("Consequences (ADR 7)", bullets(sec[7]["Consequences"]), "teal", {}),
        ("Alternatives (ADR 7)", bullets(sec[7]["Alternatives"]), "grey", {}),
    ])
    a2 = stack(c, X0 + cw3 + G, top, cw3, [
        ("Decision (ADR 7): all seven points", bullets(sec[7]["Decision"]), "teal", {"status": "built"}),
    ])
    a3 = stack(c, X0 + 2 * (cw3 + G), top, cw3, [
        ("Where the plan builds and tests it", [
            "PLAN.md, Requirements, row 8: \"Load and export FEN and PGN\", ADR 7, phase 1.",
            "PLAN.md, phase 1, ticked: \"Load and export FEN and PGN\". Done when \"a PGN with comments and "
            "variations survives loading and exporting\".",
            "PLAN.md, phase 6, ticked: \"Export AI analysis as PGN comments\".",
            "PLAN.md, Testing, Backend: covers \"PGN round trips and Lichess import\".",
        ], "teal", {"status": "tested"}),
        ("The code, read at build time (the diagram's own checks)", [
            "`backend/ace/games` holds " + code_list(GAMES_FILES) + ". `pgn.py` and `position.py` import `chess`, "
            "which is python-chess.",
            "ADR 7 says upload size and the number of games \"need limits\" and gives no numbers. The code sets "
            + "; ".join(f"`{cst} = {v}` (`{f}`)" for f, cst, v in GAMES_LIMITS) + ". No record states them.",
            "The page declares no chess library other than Chessground (`frontend/package.json`), as \"does not "
            "parse files itself\" would need.",
            "`backend/tests` has `test_games.py` and `test_lichess.py`.",
        ], "grey", {}),
    ])
    quote("PLAN.md", "| 8 | Load and export FEN and PGN | [ADR 7](docs/adr/0007-fen-pgn-and-game-state.md) | 1 |")
    quote("PLAN.md", "- [x] Load and export FEN and PGN")
    quote("PLAN.md", "a PGN with comments and variations survives loading and exporting")
    quote("PLAN.md", "- [x] Export AI analysis as PGN comments")
    quote("PLAN.md", "PGN round trips and Lichess import")
    quote(F7, "Upload size and the number of games read from one file need limits.")
    quote(F7, "does not parse files itself")
    y = max(a1, a2, a3) + 36

    # ================================================================================================ ADR 16
    y = band(c, X0, y, "ADR 16, drawn whole: publish the repository on GitHub, with checks on every change",
             status=adrs[16]["status"].lower())
    y += c.para(X0, y, WW,
                "Every section of the record, read from the file, with its three tables whole. **The last column of "
                "the Rulesets and Workflows tables is the diagram's own**: what the files in `.github` say, read when "
                "this is built. The diagram reads no setting, no ruleset in force and no run on GitHub, so nothing "
                "here says that a setting is as the record states it; what is said of a run or a release is the "
                "records' statement (PLAN.md, phase 12; ADR 16; diagrams/README.md), not something the diagram saw.",
                14.5, "muted") + 18
    hr16, _, _ = row_cards(c, X0, y, WW, G, [
        ("Context (ADR 16)", ctx16, "grey", {"bullets": False}),
        ("Decision (ADR 16)", [other16[""][0],
                               "PLAN.md, Requirements, row 15: \"A public repository with settings like TOPAK's, and "
                               "CI/CD including the diagram checks\", ADR 16, phase 12.",
                               f"PLAN.md, phase 12: all {PHASE12[0]} boxes ticked. H2 draws each."], "pink", {}),
        ("First release (ADR 16, Decision)", [
            other16["First release"][0],
            "PLAN.md, phase 12, ticked: \"" + boxes12[5][1] + "\"; and \"" + boxes12[4][1] + "\".",
            "diagrams/README.md: \"" + DIAGRAMS_README_RELEASE.replace("*", "") + "\".",
            f"ADR 16, Consequences: \"{ADR16_FIRST_RUN}\"",
            "These are the records' statements of runs on GitHub. The diagram did not see them."], "green",
         {"status": "tried"}),
        ("Still left (ADR 16, Decision)", [other16["Still left"][0][2:]], "violet",
         {"status": "planned", "dash": "6 4"}),
    ])
    records.expect("ADR 16, First release and Still left: the sentence and the bullet",
                   (other16["First release"][0], other16["Still left"][0][:2]), (records.plain(ADR16_RELEASED), "- "))
    quote(F16, ADR16_FIRST_RUN)
    quote("PLAN.md", "| 15 | A public repository with settings like TOPAK's, and CI/CD including the diagram checks | "
          "[ADR 16](docs/adr/0016-public-repository-and-ci.md) | 12 |")
    quote("diagrams/README.md", DIAGRAMS_README_RELEASE)
    y += hr16 + 30

    top = y
    T16 = 1240
    c.text(X0, top + 15, "Decision, Settings (ADR 16's table, whole)", 15, "faint", bold=True)
    hs = 28 + c.table(X0, top + 28, [("Setting", 330, {"bold": True}), ("Value", T16 - 330)], t16["Settings"],
                      size=S, anchor="adr16-settings")
    hs += 12 + c.para(X0, top + hs + 12, T16, "ADR 16, Settings, before the table: \"" + other16["Settings"][0]
                      + "\" Of these eight, the tree holds two files: `CODEOWNERS` and `SECURITY.md`. The rest are "
                      "settings on GitHub, which the diagram does not read.", 14, "muted")
    RX16 = X0 + T16 + G
    RW16 = X1 - RX16
    c.text(RX16, top + 15, "Decision, Rulesets (ADR 16's table, whole; the last column is the diagram's own)", 15,
           "faint", bold=True)
    rrows = []
    for row, (f, js) in zip(t16["Rulesets"], rulesets):
        own = f"`{f}`: enforcement `{js['enforcement']}`; " + (
            f"{len(js['bypass_actors'])} bypass actor" if js["bypass_actors"] else "no bypass actor")
        cells = row + [own]
        rrows.append(cells if js["enforcement"] == "active" else {"cells": cells, "accent": "amber"})
    hrs = 28 + c.table(RX16, top + 28, [("Ruleset", 300, {"bold": True}), ("Rules", 620), ("Enforcement", 300),
                                        ("The file in `.github/rulesets`, read at build time", RW16 - 1220)],
                       rrows, size=S, anchor="adr16-rulesets")
    hrs += 12 + c.para(RX16, top + hrs + 12, RW16, "ADR 16, Rulesets: \"" + other16["Rulesets"][0] + "\" After the "
                       "table: \"" + other16["Rulesets"][1] + "\" The tinted row is the one that is disabled. Ruleset "
                       "03's file names the checks " + code_list(REQUIRED_CHECKS) + ", which are the jobs of "
                       "`checks.yml` and `diagrams.yml` (compared at build time). `checks.yml` also has the jobs "
                       + code_list(NOT_REQUIRED) + ", which ruleset 03's file does not list: ADR 16's two amendments "
                       "name `image` and `deploy`, and neither says the job is required.", 14, "muted")
    y = top + max(hs, hrs) + 30

    c.text(X0, y + 15, "Decision, Workflows (ADR 16's table, whole; the last column is the diagram's own)", 15,
           "faint", bold=True)
    y += 28
    jobs = dict(WORKFLOWS)
    wrows = [r + [code_list(jobs[r[0].strip("`")])] for r in t16["Workflows"]]
    y += c.table(X0, y, [("Workflow", 200, {"bold": True}), ("Runs on", 520), ("Does", WW - 720 - 560),
                         ("Its jobs in `.github/workflows`, read at build time", 560)], wrows, size=S,
                 anchor="adr16-workflows") + 30

    hr16, _, _ = row_cards(c, X0, y, WW, G, [
        ("Decision, Workflows: the eight points after the table (ADR 16)", [x[2:] for x in other16["Workflows"]],
         "pink", {}),
        ("Consequences (ADR 16)", bullets(sec[16]["Consequences"]), "pink", {}),
        ("Alternatives (ADR 16)", bullets(sec[16]["Alternatives"]), "grey", {}),
    ])
    y += hr16 + 36

    # ---- pointers
    y += c.para(X0, y, WW,
                "**Drawn elsewhere.** README.md's Settings table of environment variables and its table of providers "
                "and keys: B5. The packages of `backend/ace` and what runs in them: B1. Every record and its "
                "status: H1. The plan's phases, with every box of phase 12: H2. The policies folder in full: B4. The Docker "
                "image, its build and the workflows that try and publish it: B8. The hosted mode and what `deploy/` "
                "describes: B9.", 14.5, "muted") + 20
    return c

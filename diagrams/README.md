# ACE Chess Tutor diagrams

Diagrams of the app and its records, and the generator that draws them. A diagram is derived: it describes the
records and decides nothing. **Where a diagram and a record disagree, the record wins.**

The method is TOPAK's diagram family and its `generating-corpus-diagrams` skill, adopted by
[ADR 15](../docs/adr/0015-generated-diagrams.md). The rules for drawing one are in
[`ace/src/AUTHORING.md`](ace/src/AUTHORING.md).

Open a diagram in a browser to follow its links and to see the dark theme. Most file viewers show an SVG as a plain
image.

[![Diagram B3, the agents: thirteen agents in five groups of requests, the facts each receives, the three optional ones, the selected piece's, and chat](ace/B3-agents-2026.12.17.svg)](ace/B3-agents-2026.12.17.svg)

## The ACE diagram family (2026.12.17)

| Id | Diagram | What it shows | Reads at build time |
|---|---|---|---|
| A1 | [The ACE checklist](ace/A1-ace-checklist-2026.12.17.svg) | The ACE notes drawn whole: three steps, nine entries, every list; and how the app applies them | The notes' headings and lists; the nine agents in the backend and the frontend, in the notes' order |
| B1 | [The system](ace/B1-system-2026.12.17.svg) | The parts of the running app, where each runs, and what moves between them; ADRs 1 and 6 in full | The package folders of `backend/ace`, `frontend/src` and `policies`, against the plan's layout |
| B2 | [One analysis](ace/B2-one-analysis-2026.12.17.svg) | The steps from the click to the panels and the five ways out, then one chat question; ADR 3 in full | Every node and edge of the two LangGraph graphs; the one-at-a-time rule for a local model |
| B3 | [The agents](ace/B3-agents-2026.12.17.svg) | Thirteen agents in five groups of requests, the facts each receives, the three optional ones, the selected piece's, and chat | The agent groups in the backend and the frontend, the prompt files, the facts builders, the plan's phases |
| B4 | [The policies](ace/B4-policies-2026.12.17.svg) | ADR 5 in full: the two check points, the bundle, every policy package and its entrypoints, the shared library, the limits and the cases | The Rego files, the build script's entrypoints (30), the shared library's rules, the limits, the cases |
| B5 | [Providers and keys](ace/B5-providers-and-keys-2026.12.17.svg) | ADR 4 in full: where a key lives, where it goes and where it never goes; the presets and which were tried | The presets in `settings.py`, the providers the policy allows, the `.gitignore` lines for keys |
| B6 | [Logging](ace/B6-logging-2026.12.17.svg) | ADRs 17 and 18 in full: one line of the log from the backend to the terminal and to the browser's console; the five levels, what is logged, how keys are kept out; the stream, its readers and the setting | The log's constants and levels, the lines of `guard.py` that log a decision, the stream's limits, address and fields, the console method for each level, the setting's label, the tests' names |
| B7 | [The bot opponent](ace/B7-bot-opponent-2026.12.17.svg) | ADR 19 in full: four opponents, the one path every bot move takes, the policy that knows the rules of chess, the weights, the search, Stockfish's levels, the model and its stand-ins | The bot's policy and `chess.rego`, the opponents' levels, weights and rays in `data.json`, Stockfish's levels in the backend and the page, the two execution limits, the tests' names and counts |
| B8 | [The Docker image](ace/B8-docker-image-2026.12.17.svg) | ADR 20 in full: the four stages of the build and what each keeps, what is and is not in the image, how the container runs, how a tag becomes a published image, and what the trial checks. Built, tried on one computer and on GitHub, and published as `app-v0.2.0` and `app-v0.3.0` | The `Dockerfile`'s stages, base images, versions, environment and labels; `.dockerignore`; `compose.yaml`; the scripts in `docker/`; the backend's lines for the address, the port and Stockfish's places; the tests of `test_start.py`; the jobs and steps of `image.yml` and `image-trial.yml`; the plan's phase 16 |
| B9 | [The hosted copy](ace/B9-hosted-copy-2026.12.17.svg) | ADR 21 in full: a request on a hosted copy from the browser through Caddy, the check of the caller, the sign-in gate and the limits to the user's own settings; the sign-in exchange and what is checked; what OpenTofu describes in the AWS account and how the state is kept; the table of hosted-mode rules. Built and tested with a pretend sign-in provider; the description has passed GitHub's check, the image is published, and it was applied once, signed in to by the operator, and taken down; the alarm was never made | The lines of `backend/ace/hosted/` and `api/app.py` for the gate, the limits, the cookies and the sign-in's checks; the pools in `engine.py`; the test names of `test_hosted.py`; every resource of `deploy/*.tf` and some settings; `start.sh.tftpl`; the `deploy` job of `checks.yml`; the plan's phase 17 |
| C1 | [The page and the checklist](ace/C1-page-and-checklist-2026.12.17.svg) | ADRs 11 and 12 in full: the page as a schematic, the required checklist as states, and what the browser remembers | The browser's saved keys, the checklist's questions, the text colours and their contrast, the layout's widths, heights and touch sizes |
| C2 | [Marks on the board](ace/C2-marks-2026.12.17.svg) | ADR 10 in full: the round trip of a mark through chat, and the policy's third decision | The `marks` decision and its limit, the backend's and the page's mark sources and colours |
| C3 | [From Lichess](ace/C3-lichess-2026.12.17.svg) | ADRs 9 and 13 in full: import by link, and the Open in ACE bookmark | The host, game ID pattern and refusals in the backend; the pages the bookmark recognises |
| D1 | [Twelve pawn structures](ace/D1-pawn-structures-2026.12.17.svg) | `docs/pawn-structures.md` drawn whole: each structure, how it is recognised, each side's plans, every change | The document and `structures.py`: the same structures, pawns and changes on both sides |
| D2 | [The Reference cards](ace/D2-reference-cards-2026.12.17.svg) | ADR 14 in full: each card from its source to what it shows, and every threshold | The thresholds in the code against the numbers ADR 14 states; the openings file's counts |
| H1 | [The ADR map](ace/H1-adr-map-2026.12.17.svg) | Every decision record, its status, the records it links to, and the plan's requirement it answers | Every ADR's title, status and links; the plan's Requirements table |
| H2 | [The plan](ace/H2-plan-2026.12.17.svg) | `PLAN.md` drawn whole: twenty phases, every checkbox, testing, open questions | Every phase's ticked and unticked boxes; the Status line; every ADR's status; the jobs of `checks.yml` and `diagrams.yml`; the log's tests |
| H3 | [The repository](ace/H3-repository-2026.12.17.svg) | What each folder holds, the commands, what git does not keep; ADRs 7, 8 and 16 in full | The tree's top two levels against the plan's layout; `.gitignore`; the declared dependencies; the workflows' jobs and the rulesets' files against ADR 16 |

**Drawn 2026.12.17**, the first five (B1, B3, B4, D1, H1), against ADRs 1 to 15, `PLAN.md` and the code on `main`. H1
was drawn first, by hand; the other four in parallel by one agent each, then looked at in both themes and their
reports checked against the files.

**Amended 2026.12.17**, the same day, twice. First B3 and H1, for the wording corrected in `PLAN.md`, `README.md` and
ADR 3. Then B1, B3, B4 and D1, for the findings corrected in ADRs 2, 5, 6 and 14: each stopped building when its
record changed, its expectations were moved to what the record now says, and remarks on the old wording were removed.

**Drawn 2026.12.17**, the other nine (A1, B2, B5, C1, C2, C3, D2, H2, H3), in parallel by one agent each against the
corrected records, then looked at in both themes. Every ADR is now drawn in full on one diagram, except ADR 2, which
B1 and B3 draw between them, and ADR 15, which is this family.

**Amended 2026.12.17** for [ADR 16](../docs/adr/0016-public-repository-and-ci.md), which publishes the repository on
GitHub with checks on every change, and for phase 12 of `PLAN.md`. Six diagrams stopped building and were amended.
H1 has the sixteenth record, requirement 15 and ADR 15's new status line. H2 has phase 12 with its six boxes, the
new Status line and the Testing section's GitHub line, drawn as built: the diagram reads the workflow files, not a
run. H3 has `.github/`, `CODEOWNERS`, `SECURITY.md` and `proof-posters.toml`, and draws ADR 16 in full, with each
ruleset file and each workflow's jobs compared with the record's tables. B1, B2 and B5 hold the plan's new Status
line or Testing list; of the three, only B2 draws the new line. Every diagram's footer now says ADRs 1 to 16, and
that is the only change in the ten other than H1, H2, H3 and B2. No diagram reads a setting or a run on GitHub. The
changed parts of H1, H2, H3 and B2 were looked at in both themes.

**Amended 2026.12.17** for the first release, `diagrams-v0.1.0`, once `PLAN.md` ticked phase 12's last box and ADR 16
recorded the release and the first run. B1, H2 and H3 stopped building and were amended; B1 changed in what it
expects only, so its file is the same. H2 draws phase 12 with all six boxes ticked and the plan's own word,
published, not built, and its GitHub line as built and tried. H3 draws the release and the checks on `main` as
tried, and only the links to pinned sources as still left. Both cite the records for the runs: no diagram reads
GitHub. The changed parts of H2 and H3 were looked at in both themes.

**Amended 2026.12.17** for three wordings corrected in the records after the release. `README.md`'s Status line now
names phases 11 and 12, so H2 no longer says it is silent on them, and H2 and H3 hold its two sentences. ADR 16's
sentence on the release moved to its own part, First release, and H2 and H3 cite it there; H3 draws that part
before Still left, as the record has it. `SECURITY.md` changed in words no diagram holds. The changed parts of H2
and H3 were looked at in both themes.

Drawing surfaced stale wording in the records and a few differences in the code. What was corrected, and what is
left, is in [`findings-2026.12.17.md`](findings-2026.12.17.md).

## Regenerating

```bash
uv run --no-project --python 3.13 python diagrams/gen-ace-family.py          # all diagrams
uv run --no-project --python 3.13 python diagrams/gen-ace-family.py B3 H1    # some
```

The generator uses only the Python standard library, and each diagram is one module in `ace/src/`. **Python 3.13 is
part of the input**: another version can move coordinates in their last digits, and with them every file.

A run prints each file it wrote, then any `WARNING` (text that overlaps, or a link that lands nowhere) or `ERROR` (a
module that does not build, or a file that no longer says what the diagram expects). When a diagram's anchors move,
the run updates [`ace/manifest.json`](ace/manifest.json), prints a `NOTE` and exits 1: run it again, so that the
links between diagrams follow.

## Checking

A diagram whose inputs have not changed regenerates byte for byte. So a committed diagram that differs from what the
tree produces means something it reads has changed: a record, or the code a record describes.

- **`uv run pytest`** in `backend/` regenerates the family and fails on any difference, warning or error
  (`backend/tests/test_diagrams.py`). It puts the committed files back afterwards.
- **The skill's check** says which diagrams changed and whether each was expected. It needs the TOPAK repository
  beside this one:

  ```bash
  uv run ../TOPAK/skills/generating-corpus-diagrams/skills/generating-corpus-diagrams/scripts/regen_check.py \
    --generator diagrams/gen-ace-family.py --family-dir diagrams/ace --python 3.13 --expect B3
  ```

- **Looking** is not automated. The overlap check sees text on text and nothing else, so render both themes and
  read them (`rsvg-convert` and Chrome are needed):

  ```bash
  uv run ../TOPAK/skills/generating-corpus-diagrams/skills/generating-corpus-diagrams/scripts/render.py B3 \
    --family-dir diagrams/ace --width 1800
  ```

When a check fails because a record or the code changed on purpose, amend the diagram: change what it expects,
regenerate, look at it, and add a dated note above.

## What is left out

Links from a diagram to its sources at a pinned commit: a diagram cites its sources as text (ADR 15). The
repository is on GitHub since ADR 16, which adds the rest of TOPAK's pattern: `diagrams.yml` regenerates on every
push and checks every link with the proof-posters plugin's `check-links.py` (`proof-posters.toml` says where the
family's parts are), and a tag `diagrams-vMAJOR.MINOR.PATCH` makes a release with checksums and publishes it to the
[Pages site](https://scottcochran.github.io/chess-ace/).

**Released 2026.12.17:** `diagrams-v0.1.0`, at commit `2661a12`, release run 50200178781: the fourteen SVGs, `pins.json`
and `SHA256SUMS`. The assets' checksums verify, each SVG is byte for byte the one in the tree at the tag, and the
site's `pins.json` names the tag.

**Released 2026.12.17:** `diagrams-v0.1.1`, at commit `4922646`, release run 50201934352: a patch, in which H2 and H3
record the first release and the other twelve are unchanged. The same checks pass, and the site now serves this tag.

**Amended 2026.12.17:** H2 and H3, for ADR 16's First release sentence, which now says the site serves the latest
release and no longer names which.

**Released 2026.12.17:** `diagrams-v0.1.2`, at commit `7ba8b3d`, release run 50205233596: a patch, with that amendment
to H2 and H3 and the other twelve unchanged. The same checks pass, and the site now serves this tag.

**Amended 2026.12.17** for [ADR 17](../docs/adr/0017-console-logging.md), console logging, and phase 13 of `PLAN.md`.
B4 draws ADR 17 in full, with its two tables, and compares the levels, the format, the statuses and the lines of
`guard.py` that log a policy decision with the code. H1 has the seventeenth record and requirement 16. H2 has phase
13, the new Status line and the Testing section's Logging line. H3 has the new files, `README.md`'s Read the log
section and its command; it also follows `README.md`'s first line, which no longer links the ACE notes. B5 has the
`ACE_LOG_LEVEL` row and cites ADR 17 where a key never reaches the log. B1, B2 and C3 changed in what they expect:
B2 draws the Logging line, and C3's reader of `lichess.py` now skips the module's logger. The logging is drawn built
and tested, not tried: no record says the log was read on a real run. Every footer now says ADRs 1 to 17. The changed
parts of B2, B4, B5, H1, H2 and H3 were looked at in both themes.

**Released 2026.12.17:** `diagrams-v0.2.0`, at commit `7e6cceb`, release run 50212304983: a minor release, in which B4 draws
ADR 17 and H1, H2, H3, B2 and B5 follow it. The same checks pass, and the site now serves this tag.

**Amended 2026.12.17** for [ADR 18](../docs/adr/0018-log-in-the-browser-console.md), the backend's log in the
browser's developer console, and phase 14 of `PLAN.md`. C1 draws ADR 18 in full, with its table and its two fenced
lines, and compares the stream's limits, its address, the fields of a line, the console method for each level, the
setting's label and the key `ace.log` with the code; its table of what the browser remembers has a fourth remembered
thing. H1 has the eighteenth record, requirement 17 and ADR 17's new status note. H2 has phase 14, the new Status
line, the Testing section's longer Logging line and `README.md`'s Status sentence, which now names every phase. H3
has the new files and `README.md`'s paragraph on the setting. B4 notes ADR 18 beside ADR 17's Not included, B5 where
a key never reaches the log, B1 on its FastAPI card, and B2 draws the longer Logging line. The log in the browser is
drawn built, tested and tried: tried only for what phase 14's last box says, that Chrome printed the start-up lines
and each new request. Every footer now says ADRs 1 to 18. The changed parts of B1, B2, B4, B5, C1, H1, H2 and H3
were looked at in both themes.

**Released 2026.12.17:** `diagrams-v0.3.0`, at commit `2b76b23`, release run 50216117998: a minor release, in which C1 draws
ADR 18 and B1, B2, B4, B5, H1, H2 and H3 follow it. The same checks pass, and the site now serves this tag.

**Amended 2026.12.17** for [ADR 19](../docs/adr/0019-bot-opponent.md), the bot opponents, and phase 15 of `PLAN.md`.
B4 draws ADR 19 in full, with its three tables and its sketch, between ADR 5 and ADR 17, and compares the opponents'
levels, the weights, the rays, Stockfish's levels, the two execution limits and the lines of the bot's policy and
code with the files; it now counts fourteen packages and 30 entrypoints, and shows that `choose` logs its own
decision. H1 has the nineteenth record and requirement 18. H2 has phase 15, the new Status line and the Testing
section's line on the bot's chess. H3 has the new files and `README.md`'s Play against a bot section. B1 has the
bot's route and its second Stockfish process, B5 the new open question, C1 the key `ace.bot`, and B3 says the
fourteenth agent is drawn on B4. B2, C2 and D2 changed in what they quote or expect. The rules bot, the search bot
and Stockfish are drawn tried, for what phase 15's box says and no more; the AI model as an opponent is drawn
untested, tested with a fake model only. Every footer now says ADRs 1 to 19. The changed parts of B1, B3, B4, B5,
C1, H1, H2 and H3 were looked at, in one theme or both.

**Released 2026.12.17:** `diagrams-v0.4.0`, at commit `788e7de`, release run 50225822150: a minor release, in which B4 draws
ADR 19 and B1, B2, B3, B5, C1, C2, D2, H1, H2 and H3 follow it. The same checks pass, and the site now serves this tag.

**Amended 2026.12.17** for two records corrected after the bot opponents: ADR 5's Packaging listing now shows
`lib/chess.rego`, the bot among the agents, the bot's weights and rays in `config/data.json`, and `cases/bot.json`;
`PLAN.md`'s Architecture sketch has the bot's path and its second Stockfish, and its table has a Bot opponent row.
B4 and H3 draw the new listing, and B4's notes that the listing and the plan's table left the bot out are gone. A1,
B1, B2 and H2 draw the plan's longer sketch or table, and B3 says the table's new row is drawn on B4. B1's card on
ADR 5's Decision said thirteen packages, unguarded; it now says fourteen, as the record does, and is compared with it. The changed
parts of A1, B1, B2, B3, B4, H2 and H3 were looked at.

**Amended 2026.12.17:** two diagrams added, for sixteen. B6, Logging, is now where ADR 17 and ADR 18 are drawn in
full, and B7, The bot opponent, where ADR 19 is. They were bands of B4 and C1, where nobody looking for them by title
would find them, and logging was split across two diagrams. The bands were moved, not copied: every build-time check
they had is in B6 or B7, B4 is again ADR 5's diagram with a card pointing to each, and C1 is ADRs 11 and 12 with a
card pointing to B6. B6 has one new picture, a line of the log from the backend to the terminal and to the browser's
console. B4 keeps the fourteen packages and 30 entrypoints, the bot's package among them; C1 keeps the remembered
keys. B1, B3, B5, H2 and H3 now name B6 or B7 where they named B4 or C1, and H1's links follow. H2 reads ADR 15's
table of fourteen and its sentence naming the two added later, and checks that those are the modules. B6 and B7 were
looked at whole in both themes, and the changed parts of B4, C1, H1 and H3.

**Released 2026.12.18:** `diagrams-v0.5.0`, at commit `d7af702`, release run 50228977822: a minor release, in which B6
(logging) and B7 (the bot opponent) are added, their bands leave B4 and C1, and A1, B1, B2, B3, B5, H2 and H3 follow. The
same checks pass on sixteen SVGs, and the site now serves this tag.

**Amended 2026.12.18** for the tries with real providers that `PLAN.md` now records: phase 15's last box is ticked, the
Status line says each of the four bot opponents was tried in a real game, and the Open questions table is down to
three rows. `README.md` names Groq and Anthropic among the providers run with real models. B7 draws the AI model as
an opponent tried, for what the plan's box says and no more. H2 has phase 15 with 11 of 11 boxes and three open
questions. B5 draws Groq and Anthropic tried and OpenRouter, Gemini and OpenAI untested, and A1, B1, B2, B3, C2, D2
and H3 follow in their status strips and quotations. The tries are the plan's record: the diagrams ran nothing. The
ten amended diagrams keep their file names and say "amended 2026.12.18" in their footers. The changed parts of B7,
H2, B5, B1, B2, A1, B3, C2 and H3 were looked at in the dark theme, and B7's phase 15 card was rendered in light.

**Released 2026.12.18:** `diagrams-v0.5.1`, at commit `82d968d`, release run 50230853539: a patch release, in which B7
draws the AI model opponent as tried and A1, B1, B2, B3, B5, C2, D2, H2 and H3 follow the plan and the README. The same
checks pass, and the site now serves this tag.

**Amended 2026.12.18** for [ADR 20](../docs/adr/0020-docker-image.md), the Docker image, and phase 16 of `PLAN.md`;
and for [ADR 21](../docs/adr/0021-multi-user-cloud-deployment.md), a hosted copy, which is Proposed and not built.
One diagram is added, for seventeen: B8, The Docker image, is where ADR 20 is drawn in full. It has three pictures:
the four stages of the build and what the last one keeps of each, the container as it runs with its port published
on this computer alone, and the way from an `app-v` tag to a published image. Beside the record it reads the
`Dockerfile`, `.dockerignore`, `compose.yaml`, the three scripts in `docker/`, the backend's lines for the address,
the port, the allowed callers and Stockfish's places, the names of the tests in `test_start.py`, and the jobs and
steps of `image.yml` and `image-trial.yml`. **The image is drawn built, and tried once on one computer, as the plan's
phase 16 says. Its three open boxes are drawn as not done:** the `image` job has not run on GitHub, nothing is
published, and AI analysis from inside a container is untried. The diagram builds no image and reads no registry.
ADR 21 has no diagram of its own: H1 lists it as Proposed, and H2 draws requirement 20 with no phase. H1 has
twenty-one records and twenty requirements. H2 has phase 16 with 8 of 11 boxes, the plan's new Testing bullet and
Status line, and reads ADR 15's sentence naming the three diagrams added later. H3, where ADRs 8 and 16 are drawn in
full, has their amendments, the new files at the root, `docker/`, six workflows and the README's Docker commands. B1, where ADR 1 is drawn in
full, has its amendment, and names the second way to run and the listen address. B5 has `ACE_OLLAMA_URL`. B2 holds the plan's Testing list. Every footer now says ADRs 1 to 21 and "amended 2026.12.18"; the
file names keep 2026.12.17. B8 was looked at whole in both themes, and the changed parts of H1, H2, H3, B1 and B5 in
one.

**Amended 2026.12.18** for the app's first release, which `PLAN.md` now records: phase 16's boxes for the `image` job
on GitHub and for publishing `app-v0.2.0` are ticked, the Status line says the image is published, ADR 20 says the
package is public, and the README names the published image. B8 draws the `image` job and the publishing band as
tried, for what those two boxes say and no more; AI analysis from inside a container stays untested. H2 has phase 16
with 10 of 11 boxes, and H3's strip follows. The runs are the plan's record: the diagrams read no tag, run or
registry. The changed parts of B8 and H2 were looked at in the dark theme.

**Released 2026.12.18:** `diagrams-v0.6.0`, at commit `8894b7d`, release run 50394795165: a minor release, with one new
diagram, B8, The Docker image, and seventeen in all. H1 has twenty-one records, with ADR 21 proposed; H2 has sixteen
phases; H3, B1 and B5 have what phase 16 added. The release's 19 files were downloaded, the checksums matched, each
SVG equals the tree's, and the site serves the tag and the same B8.

**Amended 2026.12.18** for [ADR 21](../docs/adr/0021-multi-user-cloud-deployment.md), now Accepted, and phase 17 of
`PLAN.md`: a hosted mode in the backend and the page, and a description of one AWS server in `deploy/`. One diagram
is added, for eighteen: B9, The hosted copy, is where ADR 21 is drawn in full. It has three pictures: a request on a
hosted copy, from the browser through Caddy, the check of the caller, the sign-in gate and the limits to the user's
own settings, with what every user shares below; the sign-in exchange between the browser, the backend and the
provider, with what each step checks; and what OpenTofu describes in the AWS account, beside the operator's computer,
the state and the `deploy` job. Beside the record it reads the lines of `backend/ace/hosted/` and `api/app.py` the
pictures lean on, the pools in `engine.py`, the names of tests in `test_hosted.py`, every resource of `deploy/*.tf`
and of `deploy/bootstrap`, some of their settings, the start script, the `deploy` job's steps, and nine lines of the
page. **The hosted copy is drawn built, and tested with a pretend sign-in provider. Nothing is drawn tried, and the
plan's five open boxes are drawn as not done:** the `deploy` job and Trivy have not run, `app-v0.3.0` is not
published, nothing has been applied to an AWS account, nobody has signed in through Cognito, and AWS's prices are
unchecked. The diagram runs no `tofu` and reads no account, and never reads `terraform.tfvars`, `backend.hcl` or
`deploy/.terraform`. H1 has ADR 21 Accepted and requirement 20 with phase 17. H2 has seventeen phases, phase 17 with
9 of 14 boxes, the plan's new Testing bullet and Status line, and ADR 15's sentence naming the four diagrams added
later. H3 has `deploy/` and `docker/` in the tree, the new lines of `.gitignore`, `backend/ace/hosted`, and the
fourth job of `checks.yml`. B1, B4, B5 and B6 have ADR 21's amendments to ADRs 1 and 6, 5, 4, and 17 and 18, each
drawn with its record; B4 has the mode in the check before a call and the new counts of cases, and B5 a band on each
user's own provider, model and keys. B2 holds ADR 6's amendment and the plan's Testing list. B8 has version 0.3.0 in
the tree beside 0.2.0 published, `ACE_REVISION`, and the trial's new step, for which no record of a run exists. B9
was looked at whole in both themes, and the changed parts of H1, H2, H3, B1, B4, B5, B6 and B8 in the dark one.

**Amended 2026.12.18** for the fixes that followed the first drawing of B9. A user's keys now go when their last
session ends, by signing out or by running out: B9 draws ADR 21's new Keys row and reads `forget` in `api/app.py`,
the gate's sweep at most once in 60 seconds, and `Sessions.ended()`, where it had recorded that only sign-out
dropped them. B9 also has the optional fifth sign-in setting, "Versions are held", the ten records ADR 21 now lists
as amended with where each is drawn, and 60 test functions in `test_hosted.py`. B7 has ADR 19's amendment, B8 has
ADR 20's and its Context without "proposed", and H3 has ADR 16's second amendment, the fourth job. B1 and B5 quote
the new Keys row, B4 and H3 the new line of ADR 5's listing, and H2 the test count. The sweep is drawn tested, not
run on a server. The changed parts of B9, B7, B8 and H3 were looked at in the dark theme.

**Amended 2026.12.18** for what `PLAN.md` now records of phase 17: the `deploy` job passed on GitHub on its first run,
with Trivy finding no HIGH or CRITICAL mistake, and `app-v0.3.0` is published for both processor kinds and was tried
as the local app and as a hosted copy that lets nobody in. B9 draws those two as tried, for what the two boxes say
and no more, and quotes ADR 21's new "Done since" bullet; applying the description, a sign-in through Cognito, two
real people at once and the price check stay as not done. B8 draws the publishing band as run for `app-v0.2.0` and
`app-v0.3.0`, and the README's new sentence. H2 has phase 17 with 11 of 14 boxes, and H3's strip and its card on the
workflows follow. The runs are the plan's record: the diagrams read no tag, run, registry or account. The changed
parts of B9, B8 and H2 were looked at in the dark theme.

**Released 2026.12.18:** `diagrams-v0.7.0`, at commit `13f1822`, release run 50408484562: a minor release, with one new
diagram, B9, The hosted copy, and eighteen in all. H1 has twenty-one accepted records; H2 has seventeen phases; H3, B1,
B2, B4 to B8 have what phase 17 added, and `app-v0.3.0` is drawn as published. The release's 20 files were downloaded,
the checksums matched, each SVG equals the tree's, and the site serves the tag and the same B9.

**Amended 2026.12.18** for three wordings in the records: `PLAN.md`'s Status line now says phase 16's image was first
published as `app-v0.2.0` and phase 17's as `app-v0.3.0`, with the description for AWS never applied; ADR 21's
Decision opens "Built, not yet deployed"; and the README's `ACE_MODE` row names the optional
`ACE_OIDC_SIGNED_OUT_URL`. B1, B8, B9 and H2 quote the new lines. B8's subtitle names both versions, and H2's pill
for phase 17 and its strip say "never applied", the plan's word. Nothing else is redrawn.

**Released 2026.12.18:** `diagrams-v0.7.1`, at commit `7d87472`, release run 50443798018: a patch release, in which B1,
B8, B9 and H2 quote three reworded records: the plan's status line, ADR 21's "Built, not yet deployed" and the README's
optional `ACE_OIDC_SIGNED_OUT_URL`. The release's 20 files were downloaded, the checksums matched, each SVG equals the
tree's, and the site serves the tag and the same H2.

**Amended 2026.12.19** for the first deployment, which `PLAN.md`, ADR 21 and `deploy/README.md` now record: the
description was applied to an AWS account on 2026.12.19, the page answered over HTTPS, the operator signed in through
Cognito, and the copy was taken down the same day. B9 draws the apply, the server, Caddy and the sign-in as tried,
for what phase 17's box says and no more: the sign-in is the operator's report, and no record says a key was typed, a
position analysed, a limit reached or a session run out on that copy. **The alarm is drawn as never made**, with the
plan's new open box; two people at once, the bookmark on the hosted page, the price check and a second apply on what
was kept stay as not done. B9 quotes ADR 21's new Decision paragraph, its rewritten "Not yet done" and "Done since",
and "What the first apply found", and what `deploy/README.md` says stays after taking a copy down. H2 has phase 17
with 12 of 15 boxes and the new Status lines; H3 draws `deploy/` as applied once; B1, B5, B7 and B8 follow. No
diagram names the copy's address, account or anyone's email: no record in the tree states them, and the diagrams
read no account. Every footer now says "amended 2026.12.19"; the file names keep 2026.12.17. The changed parts of B9
and H2 were looked at in the dark theme.

**Amended 2026.12.19** for two wordings: the README's "Host a copy for others" now says the copy "has been deployed
once, signed in to, and taken down again", and phase 17's box names `deploy/bootstrap` as applied before `deploy/`.
B9 quotes both, and no longer remarks on the README's older sentence. H3 draws `deploy/bootstrap` as applied once,
with its bucket and key kept, as `deploy/README.md` says. Not looked at again.

**Released 2026.12.19:** `diagrams-v0.8.0`, at commit `136faa5`, release run 50450043633: a minor release, in which B9
draws the hosted copy as applied once, signed in to and taken down, with the alarm never made, and B1, B5, B7, B8, H2
and H3 follow. The release's 20 files were downloaded, the checksums matched, each SVG equals the tree's, and the site
serves the tag and the same B9.

**Amended 2026.12.20** for the per-limit reasons in `policies/lib/common.rego`. B4 stopped building when the shared
library gained two rules, `limit_reasons` and `over`, and now lists them. No other diagram changed. Not looked at
again, and not yet released.

**Released 2026.12.20:** `diagrams-v0.9.0`, at commit `2cc19ec`, release run 50653147930: a minor release, in which B4
lists the two rules that give a reason for each length limit passed. The release's 20 files were downloaded, the
checksums matched, each SVG equals the tree's at the tag, and the site serves the tag and the same B4.

**Amended 2026.12.21** for [ADR 22](../docs/adr/0022-describe-the-selected-piece.md), which describes the piece the
player selects in a card of its own, and for phase 18 of `PLAN.md`. Twelve diagrams stopped building and were
amended, by one agent for each group of them. A1, B3, C1 and D2 have the fifth group, `pce`, and its one agent: B3
draws it as a fifth region with ADR 22's Facts table whole, and C1 draws the Piece row and the outlined square on
the page. B2 draws the piece's request as a fifth call, made only on request, and ADR 3's new bullet. B4 has the
fifteenth package and 32 entrypoints, B7 says what ADR 5 counts today, and C2 has chat's fifteenth topic and the
"marked by the tutor" note. B1 has the plan's new sketch and Piece row. H1 has the twenty-second record and
requirement 21, H2 has phase 18 with its seven boxes, and H3 has the new files. The piece is drawn as built and
tested, and not tried in a browser or with a real model, as phase 18 says. ADRs 2, 3 and 5 were amended for ADR 22,
and the diagrams that quote them follow. Every footer now says "ADRs 1 to 22" and "amended 2026.12.21", which is
the only change in the other six. No diagram draws ADR 22 in full yet: a link to it opens its row on H1. The
changed parts were looked at in the light theme, except those of the second pass (ADR 3's bullet on B2, the sketch
on B1, the status note on H1). Not yet released.

**Amended 2026.12.21** for the tree's version, raised to 0.4.1 in `backend/pyproject.toml` and
`frontend/package.json` before the tag `app-v0.4.1`. B8 stopped building and now keeps the two apart: the tree
states 0.4.1, and `compose.yaml` and the README name 0.3.0, the newest release the plan records. It draws 0.4.1 as
not yet published. Not looked at again. There is no 0.4.0 image: the tag `app-v0.4.0` was pushed on 2026.12.21 at
commit `5d58190`, before the version was raised, and its run (50884321787) stopped at the tag check, because
`backend/pyproject.toml` there says 0.3.0. A tag is never moved or deleted, so the release is 0.4.1.

**Amended 2026.12.21** for the publication of `app-v0.4.1`, at commit `5c1a9c3`, image run 50885312069: published
for both processor kinds, its provenance verified against the tag, and the published image pulled and tried on
`linux/arm64`, where it gave a piece's facts. PLAN.md's phase 18 has a ticked box for it, and `compose.yaml` and the
README now name 0.4.1. B8 draws three published releases, each by its box in the plan, and no longer draws the tree's
version as unpublished. B3, C1 and H2 stopped on the new box and now expect it; B3's drawing did not change. Not
looked at again.

**Released 2026.12.21:** `diagrams-v0.10.0`, at commit `fa62db3`, release run 50887533700: a minor release, for ADR 22
and phase 18 (the selected piece) and for the app's third published image, 0.4.1. All 18 SVGs differ from 0.9.0, five
of them in the footer alone. The release's 20 files were downloaded, the checksums matched, each SVG equals the
tree's at the tag, and the site serves the tag and the same 18 SVGs.

**Amended 2026.12.21** after `diagrams-v0.10.0`, for two things the operator did that day. Version 0.4.1 was deployed
to AWS, the second apply of `deploy/`: PLAN.md's phase 17 has a ticked box for it, and ADR 21, the README and
`deploy/README.md` say deployed twice. And the Piece panel was tried on that hosted copy, in a browser and with a real
key: phase 18's two tries are ticked, and its eight boxes are all ticked. Twelve diagrams follow: A1, B1, B2, B3, B4,
B7, B8, B9, C1, C2, H2 and H3. The selected piece is now drawn tried where it was drawn untested, and the hosted copy
as applied twice. Still drawn as not done or not on record: the alarm, two people at once, an apply that uses what a
take-down kept, and which provider the try used. Not looked at again.

**Amended 2026.12.21** for the hosted copy's ceiling, raised from 120 to 360 requests a minute after a quick game
against the rules bot reached it, and for the page, which now waits and asks again when it is told to
(`frontend/src/app/patience.ts`). ADR 21's Limits row says both. B9 reads the new ceiling in `config.py` and
`deploy/variables.tf` and draws the amended row; B5 quotes the README's settings row; H3 counts fifteen test files in
the page. No record says the wait was tried on a hosted copy. Not looked at again.

**Amended 2026.12.21** for the tree's version, raised to 0.4.2 before the tag `app-v0.4.2`. B8 draws 0.4.2 as the
tree's version and not yet published, beside the three published releases. Not looked at again.

**Amended 2026.12.22** for the publication of `app-v0.4.2`, at commit `eb9bc31`, image run 50900228440: published for
both processor kinds, its provenance verified against the tag, and the published image pulled and tried on
`linux/arm64` as the local app. PLAN.md's phase 17 has a ticked box for it, its last, and `compose.yaml` and the
README name 0.4.2. B8 draws four published releases; B9 and H2 expect the new box. The page's wait is not yet tried
on a hosted copy, as the box says. Not looked at again.

**Amended 2026.12.22** for the hosted copy's alarm, which ADR 21 now describes as a heartbeat in the copy's own
region: the server asks the app for its health once a minute and reports the answer to CloudWatch, and an alarm
there emails the operator. The Route 53 health check and everything in `us-east-1` are gone from `deploy/`, which
now describes 31 things. B9 draws the heartbeat as five cards, built and not applied, and what the alarm does not
see; H3 expects the plan's amended alarm box. No record says the alarm was applied or that its email arrived. B9's
new row was looked at once in the light theme; the rest was not looked at again.

**Amended 2026.12.22** for the third apply of `deploy/`, that day, with 0.4.2 and the heartbeat alarm. The alarm read
OK, and when the operator set it off by hand both of its emails arrived: PLAN.md's phase 17 ticks its alarm box and
has a box for the deploy, and ADR 21, the README and `deploy/README.md` say deployed three times. B1, B7, B8, B9, H2
and H3 follow. B9 draws the heartbeat's five cards as tried. Still drawn as not done or not on record: two people at
once, AWS's prices, a sign-in to the third copy, the alarm firing because the app really stopped, and the page's wait
on a hosted copy. The strips of B1, H2 and H3 were looked at once; the rest was not looked at again.

**Released 2026.12.22:** `diagrams-v0.11.0`, at commit `2f86589`, release run 51244292655: a minor release, for the
selected piece drawn as tried, the hosted copy's three applies and its heartbeat alarm, the ceiling of 360, and the
app's four published images. Thirteen SVGs differ from 0.10.0. The release's 20 files were downloaded, the checksums
matched, each SVG equals the tree's at the tag, and the site serves the tag and the same 18 SVGs.

**Amended 2026.12.23** after `diagrams-v0.11.0`: the operator reported that a quick game against the rules bot plays
through on the hosted copy running 0.4.2, where the same kind of game was stopped at the old ceiling. PLAN.md's
phase 17 has a ticked box for it, which says the report does not tell whether the ceiling was reached. B9 draws the
game as tried and the page's wait still as untested; H2 expects the new box. Not looked at again.

**Amended 2026.12.23** for the board colours, which ADR 11 now decides: a menu under the board offers six pairs of
square colours, and the browser remembers the choice. C1 draws the new section of ADR 11 with a swatch for each
pair, the menu in its schematic, and the code it checks; it compares the six pairs in `themes.ts` with the record's
table. C2 reads the marks' colours from `themes.ts`, where they now live; H2 expects phase 7's new box; H3 counts
sixteen test files in the page. The boards were looked at once in a browser at the starting position, and not with
marks drawn. C1's new section was looked at once in the light theme; the rest was not looked at again.

**Amended 2026.12.23** again, for the custom pair: a seventh choice that the player mixes on a colour wheel with a
brightness slider, for the light and the dark squares. C1 draws the wheel from the style sheet's own stops, the
record's new bullets and what is tested (the pair's remembered form and the wheel's arithmetic, not the wheel
itself). No record says the wheel was tried in a browser. C1's band was looked at once in the light theme.

**Amended 2026.12.23** for the page's design pass, which ADR 11 records in a part added that day, The board stays
in view. C1 stopped building and was amended: it draws the part's paragraph and five bullets in their own words,
beside a small schematic of the one-column page, and compares the widths, heights and touch sizes the record states
with `styles.css`. The record does not say the layout was tested or tried, so C1 draws it built. C2 stopped building
while `App.tsx` held **Draw** and **Clear marks** inside a tag; the page's source was changed to keep each word on a
line of its own, so C2 did not change for it. The design pass was merged with the board colours above: C1 draws this part after "Board colours", and expects **Flip board** inside its tag before the menu. C1's new part and the last row but one of its code table were looked at in
both themes.

**Amended 2026.12.23** for the tree's version, raised to 0.5.0 before the tag `app-v0.5.0`: a minor version, for the
board colours and the page for laptops and phones. B8 draws 0.5.0 as the tree's version and not yet published,
beside the four published releases. Not looked at again.

**Amended 2026.12.23** for the tree's version, raised to 0.5.1 before the tag `app-v0.5.1`. The tag `app-v0.5.0`
was pushed on the commit before 0.5.0's version was raised, so the image run stopped at its first job (run
51439542351) and no image was published; tags are never moved (ADR 16). B8 draws 0.5.1 as the tree's version and
not yet published. It does not draw the tag without an image, which no record states yet. Not looked at again.

**Amended 2026.12.23** for [ADR 23](../docs/adr/0023-deploy-from-github.md), a proposal to deploy the hosted copy
from GitHub after an approval. It is Proposed: nothing of it is built, and ADRs 16 and 21, which it would amend, are
unchanged until it is accepted. H1 has the twenty-third record, drawn as a proposal that the plan's Requirements
table gives no phase. H2 expects the plan's new Status sentence, "ADRs 1 to 22 are accepted, and ADR 23 ... is
proposed", and has ADR 23 in its strip. H3 counts twenty-three files in `docs/adr`. B1 holds the Status line. Every
footer now says "ADRs 1 to 23" and "amended 2026.12.23", which is the only change in the other fourteen. H1's new
row was looked at in the dark theme and H2's strip in the light.

**Amended 2026.12.23** again, for ADR 23 accepted and phase 19 built: the plan has a nineteenth phase, Deploy from
GitHub, and a twenty-second requirement; the tree has a workflow `deploy.yml`, a folder `deploy/github` with four
scripts, three more resources in `deploy/bootstrap/main.tf`, a step in `checks.yml`'s `deploy` job and a line in
`.gitignore`; ADRs 16 and 21 each carry an amendment by ADR 23. Five diagrams were amended, and B2's picture changed by the one
sentence of the plan's Testing list it draws. H1 has ADR 23 accepted and
requirement 22. H2 has phase 19's card, with 3 of its 8 boxes ticked, a paragraph on what they say, and two entries
in its strip: built, and untested on GitHub and against an account. H3 has the workflow, the folder, the ignore line
and ADR 16's eighth point, with `deploy.yml` and `deploy/github` drawn built and untested. B9 holds ADR 21's
amendment under the five steps of a deploy, the new resources and the new step. B1 holds the new Status line and
draws nothing for it. **No diagram draws ADR 23 whole yet:** its two steps, the roles' rights and the checks after
an apply are in the record and the files only. Nothing here was applied or run on GitHub, and the diagrams say so.
Looked at in the dark theme only: H2's rows for phase 19 and its strip, H3's `deploy/github` card and its workflows
card, and B9's deploy card. H2's new paragraph, H1 and B2 were not looked at.

**Amended 2026.12.23** a third time, for the first deploy from GitHub and for ADR 23's last step. PLAN.md's phase 19
now has nine boxes: it ticks the applying of `deploy/bootstrap`, the two environments, the plan step and the deploy
of `app-v0.5.1` by run 51490328577, and leaves one unticked, a deploy started by a tag. `image.yml` has a fifth job,
`deploy`, which calls `deploy.yml` after `publish`. Five diagrams were amended. H2 draws the deploy built, tried
when started by hand and untested when started by a tag, and quotes the three boxes that state runs. H3 draws
`deploy.yml` and `deploy/github` tried once, and has `image.yml`'s new job. B8 has the job and says under its third
picture that it is built and untested; it draws no card for it. B9 says the description was applied a fourth time,
by GitHub, as the plan's record. B1 holds the new Status line. The runs are the plan's and ADR 23's record: no
diagram read a run or an account. **No diagram draws ADR 23 whole yet.** Looked at in the dark theme only: H2's
strip, H3's `deploy/github` card and B8's new sentence. H2's rows and paragraph for phase 19, H3's workflows card
and B9's deploy card were not looked at.

**Amended 2026.12.23** for the tree's version, raised to 0.5.2 before the tag `app-v0.5.2`. The app is 0.5.1's: the
files of the backend, the page, the policies and the image have not changed since that tag. The release is the first
since `image.yml` gained its `deploy` job, and so the first try of a deploy started by a tag. B8 draws 0.5.2 as the
tree's version and not yet published. Not looked at again.

**Amended 2026.12.23** for the first tag to run `image.yml`'s `deploy` job, `app-v0.5.2` (run 51495103124). The image
was published, and the deploy stopped at the sign-in, before a plan: a called workflow is given an environment's
secrets only when its caller passes them on. `image.yml` now has `secrets: inherit`, and the plan's unticked box
says what happened. B8 and H3 hold the box's new words and B8 the new line; H2 draws the box as the plan words it.
A deploy started by a tag stays untested: its one try failed. Not looked at again.

**Amended 2026.12.23** for the tree's version, raised to 0.5.3 before the tag `app-v0.5.3`. The app is still
0.5.1's. `app-v0.5.2` is published and was not deployed; this tag is the second try of a deploy started by a tag,
now that `image.yml` passes the environments' secrets on. B8 draws 0.5.3 as the tree's version and not yet
published. Not looked at again.

**Amended 2026.12.23** for the first release deployed by its tag, `app-v0.5.3` (run 51498865801): published, planned,
approved once, applied, and the app answered as the new version. PLAN.md ticks phase 19's last box, so all nine are
ticked, and its Status line says 0.5.3 was deployed when started by its tag. Five diagrams were amended. H2 gives
phase 19 the pill of a phase whose boxes are all ticked, quotes the four boxes that state runs, and draws the deploy
tried both ways, with going back and a wider plan stopped on GitHub untested. H3 draws `deploy.yml` and
`deploy/github` tried for two deploys. B8 says the `deploy` job is tried, and that 0.5.2 and 0.5.3 are published
though it still draws four publishings. B9 says the description was applied a fourth and a fifth time, by GitHub.
B1 holds the Status line. All of it is the plan's record: no diagram read a run or an account. Looked at in the dark
theme: part of H2's strip only.

**Amended 2026.12.23** for the 0.5 releases. PLAN.md's phase 19 has a tenth box: `app-v0.5.3` is published for both
processor kinds, its provenance verified, and pulled and tried here on `linux/arm64`; `app-v0.5.1` and
`app-v0.5.2`, published the same day, hold the same app; `app-v0.5.0` has no image. `compose.yaml` and the README
name 0.5.3. B8 draws seven publishings: its strip has one entry for the three of 0.5, its third picture's heading
names all seven, and 0.5.3 is both the newest release and the tree's version. H2 has phase 19's tenth box.
Looked at in the dark theme: B8's strip and that heading. The seven cards under the heading were not looked at.

**Amended 2026.12.23** for [ADR 24](../docs/adr/0024-check-what-chat-says.md), a proposal to check what a chat reply
claims against the position: claims read from its prose, a hidden line of the model's working, and one more try
before a reply is blocked. It is Proposed: nothing of it is built, and ADRs 5 and 10, which it would amend, are
unchanged until it is accepted. H1 has the twenty-fourth record, drawn as a proposal that the plan's Requirements
table gives no phase. H2 expects the plan's new Status sentence and has ADR 24 in its strip. H3 counts twenty-four
files in `docs/adr`. B1 holds the Status line. Every footer now says "ADRs 1 to 24", which is the only change in the
other fourteen. H1's new row was looked at in the dark theme.

**Amended 2026.12.23** again, for ADR 24 accepted. Nothing of it is built. PLAN.md has a twentieth phase, Check what
chat says, with five boxes and none ticked, a twenty-third requirement that names it, and a Status line that says it
is decided and not yet built. ADRs 5 and 10 are not amended yet: that is the phase's first box. H1 has ADR 24
accepted and requirement 23. H2 has the phase's card, its pill "Decided, not built", and a strip entry, planned.
B1 holds the Status line. Looked at in the dark theme: H2's rows for phase 20.

**Amended 2026.12.23** a third time, for phase 20 built. Four of its five boxes are ticked; the one left is the try
with real models. The Status line says the phase is built and tested, and not yet tried with a real model. ADRs 3, 5
and 10 each have an amendment by ADR 24. B2 has the chat graph's seventh node, `again`, and its one edge that goes
back, with the lines of `chat.py` that let it be taken once; the build holds those lines and does not run them. B4
has ADR 5's second amendment, chat's three new rules, the `working` limit and 53 chat cases where there were 38. C2
draws ADR 10's new paragraph in its Policy card. H2 has the phase's pill, "Real models not tried", and draws it
tested with a fake model and untested with a real one. H3 has an eighteenth backend test file. B1 holds the Status
line. No diagram draws what the claims reader reads: ADR 24 says that, and no diagram checks it against the code.
Looked at in the dark theme: H2's rows for phase 20, B2's post-check card, C2's Policy card. In the light theme:
B2's paragraph on the edges, B4's row for `chat.rego`. Not looked at: H2's strip, B4's limits and Evaluation card,
H3.

**Amended 2026.12.24** for the tree's version, raised to 0.5.4 before the tag `app-v0.5.4`. It will be the first
release with the checks on what chat says (ADR 24, phase 20) and the chat prompt that says what the agent is given.
Neither has been tried with a real model. B8 draws 0.5.4 as the tree's version and not yet published; `compose.yaml`
and the README still name 0.5.3, the newest release. Not looked at again.

**Amended 2026.12.24** for what chat is given. ADR 6 has a second amendment: the sections a group's panels last
showed are kept in the cache for chat, so chat sees a panel shown beside one that failed. B2 draws the paragraph
under ADR 6's cache table, in the record's words, and B1 holds it; no diagram reads the code that keeps them. Tested with a fake
model. Tried with one real model through the API, where no panel failed, so the try did not reach the case. Not
looked at.

**Amended 2026.12.24** for the tree's version, raised to 0.5.5 before the tag `app-v0.5.5`. It will be the first
release in which chat is given the panels that are shown (ADR 6, as amended). `app-v0.5.4` was published and deployed
by its tag (run 51517503238), and PLAN.md does not record it yet. B8 draws 0.5.5 as the tree's version and not yet
published; `compose.yaml` and the README still name 0.5.3. Not looked at again.

**Amended 2026.12.24** for the releases 0.5.4 and 0.5.5. PLAN.md's phase 20 has a sixth box: `app-v0.5.5` is
published for both processor kinds, its provenance verified, deployed to the hosted copy by its tag, and pulled and
run here; `app-v0.5.4` was published and deployed the same day. `compose.yaml` and the README name 0.5.5. B8 draws
nine publishings, with 0.5.5 the newest and the tree's version. H2 expects the new box: five of phase 20's six are
ticked, and the try with real models is still open. Not looked at.

**Released 2026.12.24:** `diagrams-v0.12.0`, at commit `2db09b7`, release run 51527128759: a minor release, for the
deploy from GitHub (ADR 23, phase 19), the checks on what chat says (ADR 24, phase 20), the board's colours and the
page for laptops and phones, and the app's nine published images. All 18 SVGs differ from 0.11.0, nine of them in
the footer alone. The release's 20 files were downloaded, the checksums matched, each SVG equals the tree's at the
tag, and the site serves the tag and the same 18 SVGs.

**Amended 2026.12.24** for [ADR 25](../docs/adr/0025-board-visual-aids.md), a proposal to show attacks and control
on the board: thin arrows for what each piece attacks and defends, dashed arrows for x-rays and pins, and a nested
border in each square for each piece that attacks it, red for Black and blue for White. It is Proposed, and nothing
of it is built. PLAN.md's Status line says ADRs 1 to 24 are accepted and ADR 25 is proposed; the plan gives it no
phase and no requirement. H1 has its row, H2 its strip entry, H3 counts twenty-five records, and B1 holds the Status
line. Every footer now says ADRs 1 to 25. No diagram draws the aids. Not looked at.

**Amended 2026.12.24** again, for ADR 25 accepted. Nothing of it is built. PLAN.md has a twenty-first phase, Show
attacks and control on the board, with four boxes and none ticked, a twenty-fourth requirement that names it, and a
Status line that says it is decided and not yet built. Its first box is a trial of dashed arrows and nested rings.
H1 has ADR 25 accepted and requirement 24. H2 has the phase's card, its pill "Decided, not built", and a strip
entry, planned; it is titled for twenty-one phases. B1 holds the Status line. Looked at in the dark theme: the top of
H2's card for phase 21.

**Amended 2026.12.24** a third time, for phase 21 built ([ADR 25](../docs/adr/0025-board-visual-aids.md)). The
board has two switches, **Attacks** and **Control**, and the backend a request that gives them their data. PLAN.md
ticks three of phase 21's four boxes, and its Status line says the phase is built and tested, and not yet tried by
a person: the try was in a headless browser only. H2 and B1 hold the new line; H2's card for the phase has the
pill "Not tried by a person", and its strip draws the phase tested, with the headless browser beside that word, and
untested by a person or on a phone. C2 gains a band, "On the board and not a mark", which says in ADR 25's words
that the aids are not marks and have no source, and holds the four aid colours, the rule that dashes a line and
the switches' words against the code. C2 draws ADR 25 in part only, and no diagram draws it in full yet. C1 holds
README.md's eleventh bullet under "Use the board and panels" and a second test file in `frontend/src/board`. H3
holds `test_aids.py` and a seventeenth page test file. Looked at, after generating: C2's new band in the dark
theme, and H2's card and strip entry for phase 21 in the light theme. C1's and H3's changed words were not looked at.

**Amended 2026.12.24** a fourth time, for three changes the operator asked for after phase 21 was built. Arrows end
on enemy pieces only, rings show only for a clicked piece or square, and a clicked piece shows all the rings of
every square it controls. ADR 25 is amended and says what was built first. PLAN.md's requirement 24, phase 21's
second and fourth boxes and its "Done when" are reworded; three of the four boxes are ticked, as before. C2's band
holds the plan's longer sentence on the try and names `controlShown`; the sentences it quotes from ADR 25 are
unchanged. H1 and H2 draw the plan's new words, which they read from the file. Looked at, after generating: C2's
band in the dark theme. H1's and H2's changed words were not looked at.

**Released 2026.12.25:** `diagrams-v0.13.0`, at commit `ebd3ab7`, release run 51704495844: a minor release, for
attacks and control on the board (ADR 25, phase 21). All 18 SVGs differ from 0.12.0, thirteen of them in the footer
alone. The release's 20 files were downloaded, the checksums matched, each SVG equals the tree's at the tag, and
the site serves the tag and the same 18 SVGs.

**Amended 2026.12.25** for the tree's version, raised to 0.6.0 before the tag `app-v0.6.0`. It will be the first
release with the **Attacks** and **Control** switches (ADR 25). B8 draws 0.6.0 as the tree's version and not yet
published; `compose.yaml` and the README still name 0.5.5. Not looked at.

**Amended 2026.12.27** for the page's width and the rows that fold away, which the operator asked for. ADR 11, The
board stays in view, has two more bullets: the page is as wide as the window, and three small lines fold away the
board's buttons, the **Play** row, and the moves with the buttons above the panels. C1 stopped building and was
amended: it draws the seven bullets in their own words, lists the eighth key `ace.folded` with what it holds,
draws the README's twelfth bullet, and now fails if the page gets a widest size again or the fold names change. H3
counts 18 test files in the page (`folds.test.ts`). Looked at, after generating: C1's seven cards and the README
card in the light theme, and the row for `ace.folded` in the dark theme. H3's changed count was not looked at.

**Amended again 2026.12.27** for the menu and the Settings page, which the operator asked for the same day. The
header has **Analyze position** and one menu, for **Settings** and **Load / Export**. Settings is a page with four
tabs (**View**, **Panels**, **Checklist**, **AI**), which hold what the fold lines, the two menus above the panels,
the dialog, **Analyze every position** and **Show on board** held. ADR 11 has a new part for it, and ADR 12 says
the checklist's settings are a tab. C1 stopped building and was amended: picture 1 draws the new header, no row of
buttons above the panels, and the Settings page beside the Load / Export page; the new part of ADR 11 is drawn in
its own words; the key says where each control now is. B6 and B9 read the same lines from the renamed or
re-indented files (`AiSettings.tsx`, `App.tsx`). H3 counts 19 test files in the page (`pages.test.ts`). Looked at,
after generating: C1's picture 1 and its key in the light theme, and the new part's nine cards in the dark theme.
B6, B9 and H3 were not looked at.

**Amended 2026.12.27** for the tree's version, raised to 0.7.0 before the tag `app-v0.7.0`. It will be the first
release with the page as wide as the window, the header's menu, and Settings on a page with tabs (ADR 11). B8 draws
0.7.0 as the tree's version and not yet published. `app-v0.6.0` was tagged on 2026.12.25 and every job of its image
run, 51705973915, passed; the plan does not record it, and its provenance and image were not checked, so B8 does
not draw it. `compose.yaml` and the README still name 0.5.5. Not looked at.

**Amended 2026.12.27** for the releases 0.6.0 and 0.7.0. PLAN.md's phase 21 has a fifth box: `app-v0.7.0` is
published for both processor kinds, its provenance verified, pulled and run here, and deployed by hand after its
tag's deploy stopped; `app-v0.6.0` was published and deployed by its tag on 2026.12.25, with its provenance
verified and its image not pulled. `compose.yaml` and the README name 0.7.0. B8 draws eleven publishings, with
0.7.0 the newest and the tree's version. H2 expects the new box: four of phase 21's five are ticked, and the try by
a person is still open. Not looked at.

**Amended 2026.12.30** for `deploy/invite.sh`, a script that invites people to the hosted copy, sends an invitation
again, or lists who is in the pool. H3 stopped building and was amended: `deploy/` has thirteen files, and the card
says the script was tried against a stand-in for the AWS CLI only and has invited nobody yet. Not looked at.

**Released 2026.12.30:** `diagrams-v0.14.0`, at commit `0c333ba`, release run 52873420600: a minor release, for the
wider page, the header's menu and Settings on a page (ADR 11), and for app 0.6.0 and 0.7.0 on record. Seven SVGs
differ from 0.13.0 (B6, B8, C1, C3, H1, H2, H3) and eleven are the same. The release's 20 files were downloaded,
the checksums matched, each SVG equals the tree's at the tag, and the site serves the tag and the same 18 SVGs.

**Amended 2026.12.30** for marks coloured by side, which the operator asked for after the release. A mark of the facts
or the tutor is blue on White's piece, red on Black's and grey on an empty square, in the visual aids' colours (ADR
10, amended; ADR 25 and ADR 11 reworded). C2 has the new table, brushes and quotes. C1 has the new mark colours and
contrast figures, and one named exception to ADR 11's third rule: White's blue on the purple board's dark squares,
1.03 to 1. H1's map gains the two links the records now have: ADR 10 names ADR 25, and ADR 25 names ADR 10. C2's table "ADR 10 against the code" and its aids' band, and
C1's row "The board's contrast", were looked at in the light theme; the dark theme was not looked at.

**Amended 2026.12.31** for the evaluation bars (ADR 26, phase 22), which the operator asked for: three upright bars
beside the board, one for each of Stockfish's three best lines, with the best line's score as the number. H1 has the
twenty-sixth record and the twenty-fifth requirement. H2 has the twenty-second phase, with its try in a browser open.
H3 counts the new record and the new test files, with a third for the promotion choices laid out in a ring,
which the operator asked for the same day and no record describes. B1 holds the plan's new Status line. C1 holds the README's
thirteenth bullet, the board's new width rule and the new test files. No diagram draws ADR 26 or the bars yet. H1's
new row and H2's new card were looked at in the light theme; the dark theme was not looked at.

**Amended 2026.12.31** for the tree's version, raised to 0.8.0 before the tag `app-v0.8.0`. It will be the first
release with marks coloured by side (ADR 10), the three evaluation bars (ADR 26) and the promotion choices in a ring.
B8 draws 0.8.0 as the tree's version and not yet published. `compose.yaml` and the README still name 0.7.0. Not
looked at.

**Amended 2026.12.31** for the release 0.8.0. PLAN.md's phase 22 has a fourth box: `app-v0.8.0` is published for
both processor kinds, its provenance verified, pulled and run here, and deployed by its tag's own run.
`compose.yaml` and the README name 0.8.0. B8 draws twelve publishings, with 0.8.0 the newest and the tree's version.
H2 expects the new box: three of phase 22's four are ticked, and the try by a person is still open. Not looked at.

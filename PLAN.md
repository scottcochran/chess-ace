# ACE Chess Tutor plan

A local web app that applies the [ACE checklist](docs/Assess%20Calculate%20Evaluate%28ACE%29.md) to any chess position. Nine AI panels comment on the board, three optional Reference panels can join them, a Piece panel describes the piece you click, and a chat window answers questions.

**Status:** phases 1 to 8 and 10 are built. Phase 9 is built but not yet tried on Lichess. Phase 11 has all eighteen diagrams, with some findings still to settle. Phase 12 has published the repository, its checks and the first release of the diagrams. Phase 13 has console logging, and phase 14 shows the log in the browser's console. Phase 15 adds four bot opponents, each tried in a real game. Phase 16 adds a Docker image, first published as `app-v0.2.0`. Phase 17 adds a hosted mode for invited users, published in the image as `app-v0.3.0`, and its description for AWS, which was applied on 2026.12.19, signed in to, and taken down the same day, and applied again on 2026.12.21 with `app-v0.4.1` and on 2026.12.22 with `app-v0.4.2` and a heartbeat alarm, whose emails arrived. Phase 18 describes the piece you click in a panel of its own; it is built, tested, and tried in a browser and with a real model on that hosted copy. Phase 19 deploys a release to the hosted copy from GitHub after an approval; it deployed `app-v0.5.1` on 2026.12.23 when started by hand, and `app-v0.5.3` the same day when started by its tag. Phase 20 checks what a chat reply says against the position; it is built and tested, and not yet tried with a real model. Phase 21 shows attacks and control on the board; it is built and tested, and not yet tried by a person. Phase 22 shows three evaluation bars beside the board; it is built and tested, and not yet tried by a person. All twenty-six ADRs are accepted. See the [README](README.md) to run the app.

## Requirements

| # | Requirement | Decision | Phase |
|---|---|---|---|
| 1 | LangGraph agents | [ADR 3](docs/adr/0003-langgraph-agent-topology.md) | 3, 5 |
| 2 | API key and model provider support | [ADR 4](docs/adr/0004-model-providers-and-keys.md) | 3, 6 |
| 3 | Free model API by default. **Changed:** Mammouth is the default, and Groq is the free option | [ADR 4](docs/adr/0004-model-providers-and-keys.md) | 3 |
| 4 | AI analysis windows for all nine ACE subcategories | [ADR 2](docs/adr/0002-engine-grounded-facts.md), [ADR 3](docs/adr/0003-langgraph-agent-topology.md), [ADR 6](docs/adr/0006-analysis-trigger-and-cache.md) | 2, 3 |
| 5 | OPA policies for each agent | [ADR 5](docs/adr/0005-opa-policy-per-agent.md) | 4, 5 |
| 6 | One chat window for questions | [ADR 3](docs/adr/0003-langgraph-agent-topology.md) | 5 |
| 7 | ADRs and plan | [docs/adr](docs/adr/) and this file | Done |
| 8 | Load and export FEN and PGN | [ADR 7](docs/adr/0007-fen-pgn-and-game-state.md) | 1 |
| 9 | Ready for Lichess, with import by link | [ADR 9](docs/adr/0009-lichess-readiness.md), [ADR 13](docs/adr/0013-open-in-ace.md) | 1, 9 |
| 10 | Chat sees and draws arrows and squares on the board | [ADR 10](docs/adr/0010-marks-shared-with-chat.md) | 7 |
| 11 | Load and export on their own page; panels that resize and hide; facts in blue, AI analysis in green; a choice of board colours | [ADR 11](docs/adr/0011-page-layout-and-colours.md) | 7 |
| 12 | Require the checklist before moving, with a choice of entries | [ADR 12](docs/adr/0012-required-checklist.md) | 8 |
| 13 | Optional cards for opening theory, tabiyas and transformations, and endgame tablebases | [ADR 14](docs/adr/0014-optional-reference-cards.md) | 10 |
| 14 | Diagrams, following the pattern in TOPAK | [ADR 15](docs/adr/0015-generated-diagrams.md) | 11 |
| 15 | A public repository with settings like TOPAK's, and CI/CD including the diagram checks | [ADR 16](docs/adr/0016-public-repository-and-ci.md) | 12 |
| 16 | Console logging at levels from ERROR to TRACE, with every policy invocation and API call | [ADR 17](docs/adr/0017-console-logging.md) | 13 |
| 17 | The backend's log shown in the browser's developer console | [ADR 18](docs/adr/0018-log-in-the-browser-console.md) | 14 |
| 18 | A selectable bot opponent: by policy rules alone, by a shallow search, Stockfish at a level, or the chosen AI model | [ADR 19](docs/adr/0019-bot-opponent.md) | 15 |
| 19 | Docker containerization | [ADR 20](docs/adr/0020-docker-image.md) | 16 |
| 20 | Multi-user cloud deployment, described with OpenTofu | [ADR 21](docs/adr/0021-multi-user-cloud-deployment.md) | 17 |
| 21 | Describe the roles, tasks and value of a piece when it is selected on the board | [ADR 22](docs/adr/0022-describe-the-selected-piece.md) | 18 |
| 22 | Continuous deployment of a release to the hosted copy, after an approval | [ADR 23](docs/adr/0023-deploy-from-github.md) | 19 |
| 23 | Check what a chat reply claims against the position, and ask once more before blocking it | [ADR 24](docs/adr/0024-check-what-chat-says.md) | 20 |
| 24 | Show on the board which enemy pieces each piece attacks, and who controls the squares of a clicked piece or square | [ADR 25](docs/adr/0025-board-visual-aids.md) | 21 |
| 25 | Three evaluation bars beside the board, one for each of Stockfish's three best lines, with the best line's score as the number | [ADR 26](docs/adr/0026-evaluation-bars.md) | 22 |

The app's form and licence are covered by [ADR 1](docs/adr/0001-local-web-app.md) and [ADR 8](docs/adr/0008-licensing.md).

## Architecture

```text
React page (board, move list, 9 panels, 3 optional ones and the Piece panel, chat, files, settings, play against a bot)
   | REST + server-sent events, 127.0.0.1 only
FastAPI
   |- LangGraph: facts -> pre-checks -> 3 group calls, or 4 with a Reference panel -> post-checks -> panels
   |- The same graph, on request: facts -> pre-check -> 1 call about the selected piece -> post-check -> Piece panel
   |- LangGraph: facts -> bot/pre -> the policy, Stockfish or the model chooses -> bot/post -> the bot's move
   |- python-chess + Stockfish, and a second Stockfish for the bot
   |- OPA policy bundle (Wasm, evaluated in the backend)
   '- SQLite cache
```

| Group | Panels | Model requests |
|---|---|---|
| MPT | Material, Position, Time | 1 |
| CCA | Checks, Captures, Attacks | 1 |
| TPS | Tactics, Plans, Strategies | 1 |
| Reference (optional) | Opening, Tabiya, Endgame | 1, and only while one of them is shown and has something to explain |
| Piece (on request) | Piece | 1 for each piece, and only when its own button is pressed |
| Chat | Chat window | 1 per question, or 2 with an engine lookup |
| Bot opponent | Play menu | None for the rules bot, the search bot and Stockfish. 1 per move for the AI model, or 2 after a reply that cannot be used |

## Project layout

```text
backend/
  ace/{api,graph,agents,facts,providers,policy,games,reference,bot,hosted}/
  tests/
policies/{lib,agents,cases,config,tests}/
frontend/src/{board,ace-panels,app}/
docs/adr/
diagrams/ace/{src}/
Dockerfile, compose.yaml, docker/
deploy/{bootstrap,github}/
.github/{workflows,rulesets}/
```

## Phases

Each phase ends with something that works and can be tried.

### 1. Board and files

- [x] Set up the backend, frontend and `LICENSE`
- [x] Board with legal moves, move list and variations
- [x] Load and export FEN and PGN
- [x] Import finished Lichess games by link

**Done when** a PGN with comments and variations survives loading and exporting, and a finished Lichess game loads from its link.

### 2. Facts

- [x] Install Stockfish (`brew install stockfish`) and manage it from the backend
- [x] Nine facts builders with fact IDs
- [x] Nine panels showing facts on every position change
- [x] Cache of engine results

**Done when** a set of known test positions gives the expected facts in every panel.

### 3. Agents

- [x] Test Mammouth with a real key: is the JSON reliable, and what does a position cost?
- [x] Provider settings for Mammouth and Groq, with safe key handling
- [x] Analysis graph with three grouped calls, and validation of every section
- [x] Analyze button, per-group refresh, AI text cache and limit messages

**Done when** one click fills nine panels using exactly three model requests.

### 4. Policies

- [x] Policy build script: one Wasm bundle, versioned by a hash of its sources
- [x] Wasm adapter in the backend, with load checks and an execution limit
- [x] Shared library and nine agent policies, each with tests
- [x] Checks before and after each call, with reasons shown in the panel

**Done when** an illegal cited line is blocked with a reason, and removing the bundle blocks AI text while facts still show.

### 5. Chat

- [x] Chat graph with position, facts and finished panels as context
- [x] `analyze_line` tool, limited to one use per question
- [x] Chat policy and tests

**Done when** "What if I play Nf3?" gets an answer backed by an engine line.

### 6. Settings and polish

- [x] Remaining provider presets and custom URLs
- [x] **Analyze every position** toggle
- [x] Board highlights when hovering over or focusing a panel, with an on/off toggle
- [x] Export AI analysis as PGN comments

**Done when** switching from Mammouth to Ollama works without a restart.

### 7. Board marks and page layout

- [x] Marks from the player, facts and tutor, each in its own colour, kept with their position
- [x] Chat that sees and draws marks, with a policy check on drawings
- [x] Load / Export page
- [x] Panels that resize, maximize and hide, with the layout remembered
- [x] Blue facts and green AI analysis
- [x] Board colours: six pairs to choose from, and a custom pair mixed on a colour wheel with a brightness slider, remembered by the browser. Looked at once in a browser at the starting position, and not yet with marks drawn

**Done when** "What does my arrow show?" gets a correct answer, and the tutor can answer with a drawing.

### 8. Required checklist

- [x] Settings: before my turn, on every ply, and which entries
- [x] Cards that ask a question and cover their facts until **Done**
- [x] Moves, stepping forward and automatic analysis wait, with **Skip** as a way out

**Done when** a required position can't be left by a move until its entries are done or skipped, and nothing changes while the settings are off.

### 9. Open in ACE

This replaces the Lichess extension planned earlier.

- [x] A bookmark that sends a game's link, or the position on an analysis board or study
- [x] ACE opens what it sends, without ever starting AI analysis
- [ ] Try it on a real Lichess game, analysis board and study

**Done when** one click on each of those three pages opens the right position in ACE.

### 10. Reference cards

- [x] An optional Reference category, off until chosen under **Panels**
- [x] Opening card, from Lichess's list of named lines
- [x] Endgame card, with exact results from Lichess's tablebase or files on disk
- [x] Review the [pawn structures](docs/pawn-structures.md) for the Tabiya card
- [x] Tabiya card, with known positions and twelve pawn structures
- [x] Try all three cards with a real key: four analyses through Mammouth passed the policies and read correctly

**Done when** a Najdorf game names its opening and where it left the named lines, and king and pawn against king shows which moves hold the result.

### 11. Diagrams

- [x] The library and generator, copied from TOPAK and cut down, with the rules for drawing a diagram
- [x] A test that fails when a committed diagram is out of date
- [x] The first five [diagrams](diagrams/README.md): the system, the agents, the policies, the pawn structures and the ADR map
- [x] Correct the stale wording the drawing found in this plan, the README and ADR 3
- [x] Review the look of the first five
- [x] Correct what the drawing found in ADRs 2, 5, 6 and 14
- [x] The other nine diagrams listed in [ADR 15](docs/adr/0015-generated-diagrams.md)
- [ ] Settle the other [findings](diagrams/findings-2026.12.17.md), in ADR 4, this plan, the pawn structures document and the policies

**Done when** every diagram listed in ADR 15 regenerates byte for byte, and changing something a diagram draws fails the tests.

### 12. Public repository and CI

- [x] The workflows: `checks.yml`, `diagrams.yml`, `release.yml` and `pages.yml`
- [x] `diagrams/proof-posters.toml`, and `check-links.py` passing on all eighteen diagrams
- [x] `CODEOWNERS`, `SECURITY.md` and the five rulesets as files
- [x] The repository on GitHub, public, with TOPAK's settings and rulesets ([ADR 16](docs/adr/0016-public-repository-and-ci.md))
- [x] `checks` and `diagrams` green on `main`
- [x] The first release of the diagrams, `diagrams-v0.1.0`, and the [Pages site](https://scottcochran.github.io/chess-ace/)

**Done when** a push to `main` runs the tests and the diagram checks on GitHub, and a release tag publishes the diagrams.

### 13. Console logging

- [x] Five levels chosen with `ACE_LOG_LEVEL`, one format, and a short ID on every line of a request
- [x] Every policy invocation logged with its result, its input's shape at `DEBUG`, and its input and output at `TRACE`
- [x] Requests to the backend, model calls and calls to Lichess logged with status and time
- [x] The engine, saved results, chat and settings logged
- [x] Tests that no key reaches a log line at any level
- [x] Review [ADR 17](docs/adr/0017-console-logging.md)

**Done when** an analysis at `INFO` shows each policy decision and model call, and at `TRACE` shows what each was given and answered, with no key on any line.

### 14. The log in the browser's console

- [x] The log as a stream at `/api/v1/logs`: the last 200 lines first, then each new one
- [x] A reader that falls behind loses lines and is told; one that reconnects gets only what it missed; at most four readers
- [x] A setting, off by default, that prints each line in the developer console by its level
- [x] Readers let go when the backend stops
- [x] Tests that the stream never carries a key
- [x] Try it in a real browser: Chrome printed the start-up lines and each new request

**Done when** turning the setting on shows the backend's lines in the browser's console, and turning it off closes the stream.

### 15. Bot opponents

- [x] The rules of chess as policy data and Rego rules, following `../chess`: rays as data, one rule for attack, legal means the king is safe afterwards
- [x] `bot/choose` finds the legal moves, counts what each does and names the best; mate in one is found in the policy
- [x] Its moves compared with python-chess's in the reference positions and over 200 played positions, and twelve rules broken on purpose, each caught
- [x] Measured: a decision takes 16 to 97 ms, and has its own execution limit
- [x] The search bot: a minimax over material in Python, at depth 1, 2 or 3, that follows captures; the policy still chooses
- [x] Stockfish at levels 1 to 8, in its own process
- [x] The AI model as an opponent: rule-found facts only, one retry, then the search bot stands in
- [x] `bot/pre` and `bot/post` around every bot move; `POST /api/v1/bot/move`
- [x] The Play menu, the bot's reasons under the board, the bot named in the PGN
- [x] Try it in a real browser: Chrome played the rules bot, the search bot and Stockfish
- [x] Try the AI model as an opponent with a real provider: on 2026.12.18 models from Mammouth, Groq and Anthropic each played as the opponent

**Done when** a game can be played against each of the four opponents, and no move reaches the board without `bot/post` allowing it.

### 16. Docker image

- [x] `ACE_HOST` and `ACE_PORT`, with a warning when the backend can be reached from other computers; the allowed callers follow the port
- [x] `ACE_OLLAMA_URL`, so a container can reach Ollama on the computer
- [x] Stockfish found where Debian puts it, and a missing-Stockfish message that fits the system
- [x] A `Dockerfile` in four stages: the page, the backend, the policy bundle, and what runs. Base images by digest, OPA by checksum
- [x] The container runs as its own user, with its files read-only under `compose.yaml`, a health check, and the cache in a volume
- [x] `docker/try_image.py`: the page, the facts, a policy that allows and one that denies, and each bot that needs no model
- [x] Built and tried here on `linux/arm64`: 544 MB, Stockfish 17.1, every check passed
- [x] GitHub builds and tries the image on every push (`checks.yml`), and publishes it for both processor kinds on an `app-v` tag (`image.yml`)
- [x] The `image` job passes on GitHub: it passed on its first run, on 2026.12.18
- [x] Publish `app-v0.2.0`: published on 2026.12.18 for both processor kinds, its provenance verified, and the published image pulled and tried here on `linux/arm64`
- [ ] Try AI analysis and Ollama from inside a container with a real key

**Done when** `docker compose up` on a computer with only Docker gives the working app, and a published image can be traced to its commit.

### 17. A hosted copy for invited users

- [x] The policies are told the mode before every model call, and `config/data.json` lists the providers each mode offers
- [x] `ACE_MODE=hosted`: sign-in with OpenID Connect, a session cookie, and 401 at every API address without one
- [x] Each user's own provider, model and keys, in memory; the operator's keys are not read
- [x] Refused on a hosted copy: Ollama, the custom address, the log stream, the clear button and `TRACE`
- [x] One analysis, one question and one bot move at a time for each user, and a ceiling of requests a minute
- [x] Pools of Stockfish processes for analysis and for the bot
- [x] The page: a sign-in page that says what the server sees, sign-out, and a link to the source at the image's commit
- [x] `deploy/`: the server, sign-in, name, log, alarm and budget in OpenTofu, with the state encrypted; formatted and valid
- [x] GitHub checks the description on every push (the `deploy` job of `checks.yml`)
- [x] The `deploy` job passes on GitHub: it passed on its first run, on 2026.12.18, and Trivy found no HIGH or CRITICAL mistake in the description
- [x] Publish `app-v0.3.0`, the first image with the hosted mode: published on 2026.12.18 for both processor kinds, its provenance verified, and the published image pulled and tried here on `linux/arm64`, as the local app and as a hosted copy that lets nobody in
- [x] Apply the description to an AWS account, and sign in through Cognito in a real browser: `deploy/bootstrap` and then `deploy/` applied on 2026.12.19 in `us-east-2`, under a name delegated to Route 53. The page answered over HTTPS, the operator signed in and reported that it works, and it was taken down the same day
- [x] Deploy a new version: 0.4.1 applied by the operator on 2026.12.21. Signed out, the page answered over HTTPS as `v0.4.1`, named the source at `5c1a9c3`, and refused settings and logs; the operator then signed in and used it
- [x] The alarm: the account's organisation refuses an SNS topic in `us-east-1`, so the first alarm was never made and the first two copies ran without one. Since 2026.12.22 a heartbeat alarm in the copy's own region replaces it. Applied that day, it read OK, and when the operator set it off by hand both of its emails arrived
- [ ] Two real people use it at once, each with their own key
- [ ] Check AWS's prices against the estimate in ADR 21
- [x] Publish `app-v0.4.2`, with a ceiling of 360 requests a minute and a page that waits when it is over a limit: published on 2026.12.21 for both processor kinds, its provenance verified, and the published image pulled and tried here on `linux/arm64` as the local app. The wait is not yet tried on a hosted copy
- [x] Deploy 0.4.2 with the heartbeat alarm: applied by the operator on 2026.12.22. Signed out, the page answered over HTTPS as `v0.4.2`, named the source at `eb9bc31`, and refused settings and logs
- [x] A quick game against the rules bot plays through on the hosted copy running 0.4.2: the operator's report of 2026.12.23. The report does not say whether the ceiling was reached, so the page's wait may not have run

**Done when** an invited person can sign in at the hosted address, analyze a position with their own key, and see nothing of anyone else's.

### 18. The selected piece

- [x] Facts about one piece, each with a kind: material, tactical, positional or engine
- [x] The facts, analysis and chat requests name the selected piece's square
- [x] A `piece` agent in a group of its own, asked only by its own button, with a prompt and a policy
- [x] Chat is given the selected piece's facts
- [x] The page: a click selects a piece, a Piece panel shows its facts, and the checklist covers it
- [x] Try it in a browser: select pieces of both colours, hide the panel, and use the checklist: tried by the operator on 2026.12.21 on the hosted copy running 0.4.1
- [x] Try the Piece panel's analysis and a chat question about a piece with a real key: tried by the operator on 2026.12.21 on the hosted copy running 0.4.1, who reported that all pass
- [x] Publish `app-v0.4.1`, the first image with the Piece panel: published on 2026.12.21 for both processor kinds, its provenance verified, and the published image pulled and tried here on `linux/arm64`, where it gave a piece's facts. `app-v0.4.0` was tagged before the version was raised, so it has no image

**Done when** clicking a pinned piece says what pins it, and its own button adds commentary that passes the policy.

### 19. Deploy from GitHub

- [x] `deploy/bootstrap`: GitHub's identity provider and two roles, each trusting one environment; formatted and valid
- [x] `deploy.yml`: a plan step that can only read and prints addresses and actions alone, then an apply step behind an approval, with three checks after it
- [x] The plan step's summary and its check that only the server changes, tried here against made-up plans
- [x] Apply `deploy/bootstrap` to the account, and write the private values to Parameter Store: done by the operator on 2026.12.23. The account already had GitHub's identity provider, so only the two roles were made
- [x] Make the two environments on GitHub, with their secrets and the custodian's review: made by the operator on 2026.12.23
- [x] Try the plan step, started by hand: on 2026.12.23 three runs failed before a plan was made, one at the sign-in and two on values missing from Parameter Store; the fourth, run 51490328577, listed the three changes of a deploy and waited for the approval
- [x] Try a deploy from GitHub: the custodian approved run 51490328577 on 2026.12.23; it applied `app-v0.5.1`, the app answered as that version three minutes later, and the alarm read OK
- [x] `image.yml` calls `deploy.yml` after it publishes
- [x] Push a tag, and see it deployed after one approval: `app-v0.5.2` was published on 2026.12.23 and its deploy stopped at the sign-in, before a plan, because `image.yml` did not pass the environments' secrets on. `app-v0.5.3`, the same day, was published and deployed by run 51498865801 after one approval: the app answered as that version four minutes after the apply, and the alarm read OK
- [x] Publish `app-v0.5.3`, with the board's colours and the page laid out for laptops and phones: published on 2026.12.23 for both processor kinds, its provenance verified, and the published image pulled and tried here on `linux/arm64` as the local app. `app-v0.5.1` and `app-v0.5.2`, published the same day with their provenance verified, hold the same app. `app-v0.5.0` was tagged before the version was raised, so it has no image

**Done when** a pushed `app-v` tag ends with the hosted copy running that release, after one approval and nothing done by hand.

### 20. Check what chat says

- [x] Amend ADR 5 and ADR 10 for what chat's policy now checks
- [x] Read the claims from a reply's prose and the marks of its hidden working, and work out whether each is true; tests on replies written for the purpose, each claim true and each false
- [x] The chat policy's three new conditions, with cases in `policies/cases/chat.json`
- [x] The prompt asks for the working, and a reply that fails is asked for once more with the reasons
- [ ] Try it with real models, and write down for each how often a first reply fails and how often the second
- [x] Publish `app-v0.5.5`, with the checks on what chat says and chat given the panels that are shown: published on 2026.12.24 for both processor kinds, its provenance verified, deployed to the hosted copy by its tag (run 51524418827), and the published image pulled and run here on `linux/arm64`, where it answered its health check, served the page and gave facts with Stockfish; AI analysis and chat were not tried in it. `app-v0.5.4`, published and deployed by its tag the same day (run 51517503238) with its provenance verified, has the checks without that fix

**Done when** a reply that calls an impossible move possible, or puts a piece on the wrong square, is corrected or blocked, and the page still answers an ordinary question in one reply.

### 21. Show attacks and control on the board

- [x] Try dashed arrows and nested rings on the board with made-up data, on a laptop and on a phone, and amend ADR 25 if they cannot be drawn well: tried on 2026.12.24 in a headless browser at a laptop's size and a phone's, not on a phone itself. Both drew well, and ADR 25 says what changed
- [x] Work out the aids' data in Python: each piece's attacks, its x-rays and pins, and each square's attackers by side; tests on positions written for the purpose
- [x] The page asks for the data with the position, and the **Attacks** and **Control** switches draw it
- [ ] Try it in a browser, on a laptop and on a phone, in an opening, a middlegame and an endgame: tried on 2026.12.24 in a headless browser only, at both sizes and in all three, where every ring matched the backend's count. The operator then asked for arrows to enemy pieces only and rings for the clicked piece or square, which was tried the same way in a middlegame. Not yet tried by a person on the changed build, or on a phone itself
- [x] Publish `app-v0.7.0`, with the page as wide as the window, one menu in the header and Settings on a page with tabs (ADR 11): published on 2026.12.27 for both processor kinds, its provenance verified, and the published image pulled and run here on `linux/arm64`, where it answered its health check, served the page, whose script holds the menu and the Settings page, and gave the visual aids and the facts with Stockfish; AI analysis and chat were not tried in it. Its tag's deploy stopped when AWS refused to start the new server, by a rule of the organization (run 52188171549); it was deployed by hand after that (run 52191191524), where the app answered as 0.7.0. `app-v0.6.0`, published and deployed by its tag on 2026.12.25 (run 51705973915) with its provenance verified, was the first image with attacks and control, and has the page as it was; its image was not pulled here

**Done when** a learner can turn on **Attacks** and **Control** and see what each piece attacks and who holds the squares of the piece or square they click, and the facts', the tutor's and the player's marks still read on top.

### 22. Show three evaluation bars

- [x] The reply, in Python: Stockfish's three best lines from the facts' own search, best first for the side to move, and the result of a finished game; tests on lines made for the purpose and one with Stockfish itself
- [x] The arithmetic of a bar and the number in the page, with tests, and the **Evaluation** switch that draws the bars
- [ ] Try it in a browser, on a laptop and on a phone: tried on 2026.12.31 in a headless browser only, at a laptop's size and a phone's, not on a phone itself and not by a person. A level position, one lost for White, a mate in one, a checkmate and a stalemate each drew as ADR 26 says, the bars were as tall as the board, and nothing scrolled sideways. The board flipped was looked at on the laptop's size. The operator then asked for one lane ordered by White's share, and that was tried the same way: with White to move, with Black to move, and with one legal move, the most for White stood next to the board and the empty bars at the edge. After a move the bars stayed at their last heights, dimmed, and then brightened and moved to the new heights over a quarter of a second, by the styles read back from the page at four moments. A missing Stockfish was not tried in the browser
- [x] Publish `app-v0.8.0`, with marks coloured by side (ADR 10), the three evaluation bars and the promotion choices in a ring: published on 2026.12.31 for both processor kinds, its provenance verified, and the published image pulled and run here on `linux/arm64`, where it answered its health check, served the page, whose script holds the **Evaluation** switch, the marks' three brushes by side and the promotion ring, and gave three lines for the start, the result of a checkmate, and the facts with Stockfish; AI analysis and chat were not tried in it, and the page was not opened in a browser. Its tag's run deployed it (run 53085727373), where the app answered as the new version and the alarm read OK

**Done when** a learner can turn on **Evaluation** and see three bars for Stockfish's three best lines, with the best line's score as the number.

## Testing

- **Backend:** `uv run pytest` with a fake model, so tests cost nothing. Covers facts, graph, cache, invalid JSON, limit errors, PGN round trips and Lichess import.
- **Policies:** `opa test policies/`, with allow and deny cases for all fifteen policies. The same cases also run through the built Wasm bundle.
- **The bot's chess:** the policy's legal moves are compared with python-chess's, and each rule is broken on purpose to see that the comparison fails.
- **Diagrams:** `uv run pytest` regenerates the diagrams and fails if a committed one is out of date.
- **On GitHub:** every push to `main` and every pull request runs the backend, policy, page and diagram checks, and fails if a test is skipped. It also tries the image and checks the hosted copy's description.
- **The hosted mode:** tests with a pretend sign-in provider: two users never see each other's key, a signed-out request is refused at every address, and the limits and pools hold. No test reaches AWS, and nothing tests the deploy from GitHub.
- **The image:** GitHub builds it on every push, starts a container and asks it for the page, the facts, policy decisions and bot moves. It also checks that no key and no build tool is inside.
- **Keys:** a test that a key never appears in logs, the cache, API responses or OPA input.
- **Logging:** tests of what each level shows, and that a key is hidden at every level, in the console and in the stream to the page.
- **Live check:** one full run each on Mammouth and Groq: load a PGN, analyze, ask a question, export.
- **Browser:** panels, highlights, chat and the automatic toggle.

## Not in the first version

- Help during live games
- A saved library of games. Accounts and hosting came later, in [ADR 21](docs/adr/0021-multi-user-cloud-deployment.md)
- Chess variants

## Open questions

| Question | Settle by |
|---|---|
| Do OpenRouter, Gemini and OpenAI work? They have been tested only with pretend replies. Groq, Anthropic and several Mammouth models were tried on 2026.12.18, and analysis, chat and the bot opponent worked with each | When keys are available |
| What are Groq's real free limits? Check the account's limits page | When a key is available |
| What does Lichess's fair play page say about tools like the bookmark? Someone has to read it in a browser | Before using the bookmark |

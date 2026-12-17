# ACE Chess Tutor plan

A local web app that applies the [ACE checklist](Assess%20Calculate%20Evaluate%28ACE%29.md) to any chess position. Nine AI panels comment on the board, and a chat window answers questions.

**Status:** phases 1 to 8 are built. Phase 9 is built but not yet tried on Lichess. Phase 10 has two of its three cards. All fourteen ADRs are accepted. See the [README](README.md) to run the app.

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
| 11 | Load and export on their own page; panels that resize and hide; facts in blue, AI analysis in green | [ADR 11](docs/adr/0011-page-layout-and-colours.md) | 7 |
| 12 | Require the checklist before moving, with a choice of entries | [ADR 12](docs/adr/0012-required-checklist.md) | 8 |
| 13 | Optional cards for opening theory, tabiyas and transformations, and endgame tablebases | [ADR 14](docs/adr/0014-optional-reference-cards.md) | 10 |

The app's form and licence are covered by [ADR 1](docs/adr/0001-local-web-app.md) and [ADR 8](docs/adr/0008-licensing.md).

## Architecture

```text
React page (board, move list, 9 panels, chat, files, settings)
   | REST + server-sent events, 127.0.0.1 only
FastAPI
   |- LangGraph: facts -> pre-checks -> 3 group calls -> post-checks -> panels
   |- python-chess + Stockfish
   |- OPA policy bundle (Wasm, evaluated in the backend)
   '- SQLite cache
```

| Group | Panels | Model requests |
|---|---|---|
| MPT | Material, Position, Time | 1 |
| CCA | Checks, Captures, Attacks | 1 |
| TPS | Tactics, Plans, Strategies | 1 |
| Reference (optional) | Opening, Endgame | 1, and only while one of them is shown and has something to explain |
| Chat | Chat window | 1 per question, or 2 with an engine lookup |

## Project layout

```text
backend/
  ace/{api,graph,agents,facts,providers,policy,games}/
  tests/
policies/{lib,agents}/
frontend/src/{board,ace-panels,app}/
docs/adr/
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
- [ ] Review the pawn structures for the Tabiya card
- [ ] Tabiya card

**Done when** a Najdorf game names its opening and where it left the named lines, and king and pawn against king shows which moves hold the result.

## Testing

- **Backend:** `uv run pytest` with a fake model, so tests cost nothing. Covers facts, graph, cache, invalid JSON, limit errors, PGN round trips and Lichess import.
- **Policies:** `opa test policies/`, with allow and deny cases for all twelve policies. The same cases also run through the built Wasm bundle.
- **Keys:** a test that a key never appears in logs, the cache, API responses or OPA input.
- **Live check:** one full run each on Mammouth and Groq: load a PGN, analyze, ask a question, export.
- **Browser:** panels, highlights, chat and the automatic toggle.

## Not in the first version

- Help during live games
- Accounts, hosting or a saved library of games
- Chess variants

## Open questions

| Question | Settle by |
|---|---|
| Does Groq work as well? It has been tested only with a pretend reply, for lack of a key | When a key is available |
| Do OpenRouter, Gemini, OpenAI and Anthropic work? They have been tested only with pretend replies | When keys are available |
| What are Groq's real free limits? Check the account's limits page | When a key is available |
| Are the Tabiya card's pawn structures and plans right? They need a review before the card is built | Before the Tabiya card |
| What does Lichess's fair play page say about tools like the bookmark? Someone has to read it in a browser | Before using the bookmark |

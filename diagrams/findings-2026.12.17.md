# What drawing the first five diagrams found (2026.12.17)

Drawing is a second reading of the records. The first five diagrams ([README](README.md)) were drawn against ADRs 1
to 15, `PLAN.md`, `README.md`, `docs/pawn-structures.md` and the code, and each agent's report was checked against the
files before it was listed here. A diagram decides nothing: each finding is for the record's owner to settle.

## Corrected the same day

| Where | What was stale | Now |
|---|---|---|
| `PLAN.md`, intro and Architecture | "Nine AI panels", "9 panels", "3 group calls", with no mention of the Reference group | Names the three optional panels and the fourth call |
| `PLAN.md`, status | "All fourteen ADRs are accepted" | Fifteen |
| `PLAN.md`, Project layout | No `reference` package; `policies/{lib,agents}` only | Lists `reference`, and `cases`, `config` and `tests` |
| `PLAN.md`, phase 10 | No record that the Reference cards were run with a real model | A ticked line for the four Mammouth analyses |
| `PLAN.md`, Requirements | No row for the diagrams or ADR 15 | Requirement 14, phase 11 |
| `README.md`, status | "phases 1 to 8 of the plan are built" | Adds phase 10 and the Reference panels |
| ADR 3 | Nine agents in three calls, chat as "a tenth agent", "3 model requests", with no mention of ADR 14 | A note on its status line, the Reference group as a fourth call, chat as a separate agent |
| ADR 3 | "The three calls run in parallel", while the code runs them one at a time for a model on this computer | Says so |
| ADR 15 and `AUTHORING.md` | Gave "the other providers" as the example of *untested*, though Ollama was run for real | Name Groq and the other four |

## Left for review

| # | Where | Finding |
|---|---|---|
| 1 | ADR 5, Decision | "one Rego package per agent (nine plus chat)". There are thirteen: twelve agents and chat |
| 2 | ADR 5, Packaging, the folder listing | "eight more agents, plus chat". There are eleven more |
| 3 | ADR 5, Packaging | "so the bundle has 21" reads as current; the same section later says "27 since ADR 14" |
| 4 | ADR 5, Checks table | No row for the opening-name check that ADR 14 added (`openings_known`) |
| 5 | ADR 2, Decision | "Each of the nine agents has a facts builder", and its table has nine rows. The code has twelve builders |
| 6 | ADR 2, table | Tactics lists "engine lines"; the code adds an engine fact only for a mate or when one move stands out |
| 7 | ADR 6, Decision | "SQLite stores two caches". Tablebase results are saved in the same cache (ADR 14: "Results are saved") |
| 8 | ADR 6, Context | "Every full analysis uses three model requests". Context, so arguably history |
| 9 | ADR 14, Opening | "Today only the six previous positions are sent, so this limit has to grow." It has: the limit is 400 |
| 10 | ADR 14, Tabiya | "about 12 structures", and "Slav/Caro-Kann" where the document says "Slav and Caro-Kann" |
| 11 | ADR 14, Tabiya | The card lists changes "that turn this structure into another known one". Only 5 of the document's 25 changes name another of the twelve; ADR 14's own example, "d4–d5 gives up the isolated pawn", is not one of them |
| 12 | ADR 3 and ADR 4 | ADR 3: "All calls use the chat completions API". ADR 4: "Every provider uses the chat completions API, except OpenAI, whose newer models need the Responses API for tools" |
| 13 | `PLAN.md`, Testing | "Live check: one full run each on Mammouth and Groq". Open questions says Groq "has been tested only with a pretend reply"; the README says Mammouth and Ollama were run for real |
| 14 | `PLAN.md`, phase 4 | "nine agent policies"; Testing says "all thirteen policies". No phase item names the three reference policies |
| 15 | `docs/pawn-structures.md`, How to read an entry | "Each structure is described with White as the side that has it." Entries 5, 6, 7 and 12 are described with Black as the holder, and say so |
| 16 | `docs/pawn-structures.md`, Hanging pawns | "An exchange on c4 or d4 leaves an isolated pawn." An exchange on c4 leaves an isolated queen's pawn; one on d4 leaves an isolated c-pawn, which is not one of the twelve |
| 17 | `docs/pawn-structures.md` and `structures.py` | Eight of the twelve names are worded differently in the code ("Carlsbad" and "Carlsbad structure"; "Najdorf with …e5" and "Najdorf structure") |
| 18 | `docs/pawn-structures.md`, How the app's wording differs | Does not mention that the code drops some plans and squares: "and play on the dark squares" (Maroczy), "…a6 and …b5" becomes "advancing the a- and b-pawns" (Scheveningen) |
| 19 | `policies/config/data.json` | Every provider allows every model (`"*"`), so "Is this provider and model allowed?" only excludes an unknown provider. Seven of the nine length limits are stated in no record |
| 20 | `policies/agents/chat.rego` | The once-per-question limit on the tool is checked after the call, with the reply; ADR 5 reads as if it were checked before |
| 21 | `backend/tests/test_reference.py`, `test_no_request_when_no_reference_card_applies` | Replaces a string with itself, and its first half asserts that a request is made |
| 22 | ADRs 12 to 15, status line | "Accepted", where ADRs 1 to 11 say "Accepted (2026-12-17)" |
| 23 | No record | Says whether the game import or the tablebase lookup was run against Lichess from the app. ADR 14's Sources says the reply format was checked with four textbook positions |
| 24 | ADR 1 and `README.md` | ADR 1: "Stockfish must be installed". README: "Without Stockfish the panels still work". Both are drawn |
| 25 | ADR 6 and `README.md` | The button is "Analyze" in ADR 6 and "Analyze position" in the README |

Findings 1 to 5, 9, 13, 15 and 16 were read against the files by hand. The others are as the drawing agents reported
them, with the wording they quoted.

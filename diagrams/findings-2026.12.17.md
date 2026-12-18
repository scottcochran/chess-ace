# What drawing the diagrams found (2026.12.17)

Drawing is a second reading of the records. The fourteen diagrams ([README](README.md)) were drawn against ADRs 1 to
15, `PLAN.md`, `README.md`, the notes in `docs/` and the code. A diagram decides nothing: each finding is for the
record's owner to settle.

How far each was checked is said in its section. A finding marked **read** was read against the file by hand; the
others are as the drawing agent reported them, with the words it quoted.

## Corrected

After the first five diagrams:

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

Then, on review, in ADRs 2, 5, 6 and 14:

| Where | What was stale | Now |
|---|---|---|
| ADR 5, Decision | "one Rego package per agent (nine plus chat)" | Thirteen: nine, the three reference agents, and chat |
| ADR 5, Packaging | "eight more agents, plus chat"; "so the bundle has 21" beside "27 since ADR 14" | Eleven more; 27 throughout, with 21 as the earlier count |
| ADR 5, Checks table | No row for the opening-name check ADR 14 added | A row for Opening, Tabiya and Endgame |
| ADR 2, Decision | "Each of the nine agents has a facts builder" | Names the three optional agents and where their facts come from |
| ADR 2, table | Tactics: "engine lines" | The engine's line when it is a mate or one move stands out |
| ADR 6, Decision | "SQLite stores two caches"; the button called "Analyze" | Three kinds of result, with tablebase results; "Analyze position" |
| ADR 6, Context | "three model requests" | "or four with a Reference card" |
| ADR 14, Opening | "Today only the six previous positions are sent, so this limit has to grow." | The page sends up to 400 earlier positions |
| ADR 14, Tabiya | "about 12 structures"; "Slav/Caro-Kann" | "twelve structures"; "Slav and Caro-Kann" |
| ADR 14, Tabiya | The card lists changes "that turn this structure into another known one" | Changes to the structure; some lead to another of the twelve, most only describe what is left |
| ADR 14, status line | "Accepted", with no date | "Accepted (2026-12-17)" |

## Left for review: from the first five diagrams

| # | Where | Finding |
|---|---|---|
| 1 | ADR 3 and ADR 4 | ADR 3: "All calls use the chat completions API". ADR 4: "Every provider uses the chat completions API, except OpenAI, whose newer models need the Responses API for tools" |
| 2 | `PLAN.md`, Testing | "Live check: one full run each on Mammouth and Groq". Open questions says Groq "has been tested only with a pretend reply"; the README says Mammouth and Ollama were run for real. **Read** |
| 3 | `PLAN.md`, phase 4 | "nine agent policies"; Testing says "all thirteen policies". No phase item names the three reference policies |
| 4 | `docs/pawn-structures.md`, How to read an entry | "Each structure is described with White as the side that has it." Entries 5, 6, 7 and 12 are described with Black as the holder, and say so. **Read** |
| 5 | `docs/pawn-structures.md`, Hanging pawns | "An exchange on c4 or d4 leaves an isolated pawn." An exchange on c4 leaves an isolated queen's pawn; one on d4 leaves an isolated c-pawn, which is not one of the twelve. **Read** |
| 6 | `docs/pawn-structures.md` and `structures.py` | Eight of the twelve names are worded differently in the code ("Carlsbad" and "Carlsbad structure"; "Najdorf with …e5" and "Najdorf structure") |
| 7 | `docs/pawn-structures.md`, How the app's wording differs | Does not mention that the code drops some plans and squares: "and play on the dark squares" (Maroczy), "…a6 and …b5" becomes "advancing the a- and b-pawns" (Scheveningen) |
| 8 | `policies/config/data.json` | Every provider allows every model (`"*"`), so "Is this provider and model allowed?" only excludes an unknown provider. Seven of the nine length limits are stated in no record |
| 9 | `policies/agents/chat.rego` | The once-per-question limit on the tool is checked after the call, with the reply; ADR 5 reads as if it were checked before |
| 10 | `backend/tests/test_reference.py`, `test_no_request_when_no_reference_card_applies` | Replaces a string with itself, and its first half asserts that a request is made |
| 11 | ADRs 12, 13 and 15, status line | "Accepted", where the other twelve say "Accepted (2026-12-17)" |
| 12 | No record | Says whether the game import or the tablebase lookup was run against Lichess from the app. ADR 14's Sources says the reply format was checked with four textbook positions |
| 13 | ADR 1 and `README.md` | ADR 1: "Stockfish must be installed". README: "Without Stockfish the panels still work". Both are drawn |
| 14 | ADR 6, table | Its text now says "three kinds of result in one cache"; the table's column is still headed "Cache" |

## Left for review: from the other nine diagrams

In the code:

| # | Where | Finding |
|---|---|---|
| 15 | `backend/ace/games/lichess.py` and `frontend/src/app/bookmark.ts` | The two lists of Lichess paths that are not games differ: the backend has `analysis`, `training`, `practice`, `streamer`; the bookmark has `training`, `practice`, `streamer`, `features`, `timeline`. A pasted `lichess.org/features` link would be asked of Lichess as a game ID. **Read**; the consequence was not run |
| 16 | The same two files | The bookmark's game ID is `\w{8}`, which admits an underscore; the backend's is eight letters or digits |
| 17 | `backend/ace/graph/analysis.py`, `_after` | A group's reply is not saved when any one section of it is unusable, so its good sections are asked for again. ADR 3 says "one bad section does not discard the other two", which holds for what is shown. **Read** |
| 18 | `backend/ace/providers/settings.py` | Keys are also read from the shell's environment, which wins over `.env`. ADR 4 says "Keys come from `.env` or the settings screen". **Read** |
| 19 | `backend/ace/agents/schema.py` | A panel's section has `squares` only. ADR 3 says "squares or arrows to highlight". **Read** |
| 20 | `backend/ace/facts/marks.py` | An arrow may also be a defence, or a move by the side not to move. ADR 10 says "a move or an attack that is possible now or in the line just looked up" |
| 21 | `backend/ace/reference/tablebase.py` | Files on disk are used up to the largest file present, so 6-piece files would work. ADR 14 says "Up to 5 pieces" |
| 22 | `frontend/src/app/FilesPage.tsx` | The bookmark is built from the page's own address, so one dragged from the development page opens port 5173. ADR 13 gives `http://127.0.0.1:8000` |

In the records:

| # | Where | Finding |
|---|---|---|
| 23 | ADR 3, the analysis sketch | Still draws `9 pre-checks`, three calls and `9 post-checks`; the fourth call is added in words only. The chat sketch names the step `analyze_line`, which the code calls `look_up` |
| 24 | ADR 11, Show again | The Panels button "lists all nine cards by category". It lists twelve, in four categories, and ADR 11 has no note pointing to ADR 14. **Read** |
| 25 | ADR 11 and ADR 12 | Name two things the browser remembers, the layout and the checklist. There is a third, the answer about Lichess lookups, which ADR 14 states. The saved layout also holds which optional cards are on |
| 26 | ADR 13, How it works | "with the link, FEN or PGN after the `#`". The code sends the FEN and PGN together, and drops a PGN of 100,000 characters or more. The limit and the "Allow pop-ups" message are in no record |
| 27 | ADR 14, Opening | "It is about 400 KB". The included `openings.tsv` is 728,695 bytes: it lists every position on every named line. "3,865 named lines" are 3,865 named positions with 3,177 different names. **Read** for the size |
| 28 | ADR 14, Endgame | Does not say when a position counts as an endgame (the code: 26 points of material or less), nor that the Tabiya card also names a tabiya passed in the last 20 positions |
| 29 | ADR 14, Endgame | "the prompts for the other cards and chat say so". Only the Strategies, Endgame and chat prompts mention the tablebase |
| 30 | ADR 10, Decision | "Blue and green match the text colours in ADR 11". The same hues, different values. It does not say that the reply's text is checked before its marks, so a blocked reply draws nothing |
| 31 | ADR 10, Trial result | The trial tested the prompt's rules. No record says the built `marks` check was run on a real model's reply |
| 32 | ADR 7, Consequences | "Upload size and the number of games read from one file need limits", with no numbers. The code has 2,000,000 characters, 20,000 moves and 500 games |
| 33 | ADR 8, table | Six rows. The backend also declares `httpx`, `python-dotenv` and `uvicorn`, and the page bundles `react` and `react-dom` |
| 34 | ADR 4, table | "Custom OpenAI-compatible URL"; the README and the code say "Custom address". No record says whether it was run with a real model, and no record gives any provider's address |
| 35 | ADR 15, Layout | Names neither `records.py` nor this file. Its Context still says "fourteen ADRs" and "There are no diagrams", which was true when it was written |
| 36 | `PLAN.md`, Testing | Names neither the frontend's tests nor the linter, which the README runs. "Browser: panels, highlights, chat and the automatic toggle" does not say whether that is a test or a look, and no record says the bookmark is tested |
| 37 | `PLAN.md`, phase 8 | "Moves, stepping forward and automatic analysis wait, with **Skip** as a way out". In the code, Skip releases moves and stepping but not automatic analysis; ADR 12's table agrees with the code |
| 38 | `README.md`, status | Names phases 1 to 10 and says nothing of phase 11, which the plan's status does. "tested with real models" is this family's *tried* |
| 39 | The ACE notes | Four of the nine entries have no section of their own: Material is an item under Position, and Checks, Captures and Attacks are items under Forcing Moves. ADR 3 says "Prompts draw on the matching parts of the ACE notes" without saying which part matches which agent |
| 40 | The ACE notes | Notation with no key: the block under Calculation Order, "bb" and "ww" under Pawn box, and "Type 2 undefended" with no type 1 |

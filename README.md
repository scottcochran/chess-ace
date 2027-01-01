# ACE Chess Tutor

A local web app for studying chess positions with the [ACE checklist](https://scottcochran.github.io/chess-ace/diagrams/ace/A1-ace-checklist-2026.12.17.svg): Assess, Calculate, Evaluate.

**About this repo:** it is a demo of three things:

1. LangGraph agents, each scoped by role and policy
2. Open Policy Agent rules, enforced for each agent before and after its model call
3. Diagrams as a second reading of the ADRs, policy and code, and as a check of the graph against them

[![Diagram B3, the agents: thirteen agents in five groups of requests, the facts each receives, the three optional ones, the selected piece's, and chat](diagrams/ace/B3-agents-2026.12.17.svg)](https://scottcochran.github.io/chess-ace/diagrams/ace/B3-agents-2026.12.17.svg)

**Status:** phases 1 to 8 and 10 of the [plan](PLAN.md) are built, and phase 9 is waiting for a try on Lichess. Phase 11 has all eighteen [diagrams](diagrams/README.md), and phase 12 has published the repository, its checks and the first release of the diagrams. Phase 13 logs to the console, and phase 14 shows that log in the browser's console. Phase 15 adds bot opponents, and phase 16 a Docker image. Phase 17 adds a hosted mode for invited users and its description for AWS, which has been applied three times and signed in to. Phase 18 describes the piece you click, and has been tried in a browser and with a real model. You can play through games, add variations, load FEN, PGN and finished Lichess games, and export FEN and PGN. Nine panels show checked facts about every position, and the **Analyze position** button adds AI commentary. Three optional Reference panels cover openings, tabiyas and endgames. Click a piece and a **Piece** panel says what it is doing ([ADR 22](docs/adr/0022-describe-the-selected-piece.md)). [OPA policies](docs/adr/0005-opa-policy-per-agent.md) check every agent before and after its model call. Ask the tutor about the position in the chat window, such as "What if I play Nf3?", and it checks the line with Stockfish first. The tutor sees what is drawn on the board and can draw too.

## Run it

You need [uv](https://docs.astral.sh/uv/), Node.js, Stockfish and OPA (`brew install stockfish opa`). Without Stockfish the panels still work, but leave out engine scores and lines.

```bash
cd frontend && npm install && npm run build
cd ../backend && uv run ace-policies && uv run ace
```

Open <http://127.0.0.1:8000>.

## Run with Docker

With Docker, nothing else needs installing ([ADR 20](docs/adr/0020-docker-image.md)). One image holds the backend, the page, the policy bundle and Stockfish:

```bash
docker compose up --build
```

Open <http://127.0.0.1:8000>. The port is published on this computer alone. `--build` builds the image from this folder. Without it, `docker compose up` fetches the published image, `ghcr.io/scottcochran/chess-ace:0.7.0`, and then needs only `compose.yaml` from this repository.

- **Keys:** `compose.yaml` reads `.env` in this folder, if there is one. No key is in the image.
- **The cache** is kept in a Docker volume, `ace-data`. `docker compose down -v` deletes it.
- **Ollama** on this computer is another machine to a container. Add `ACE_OLLAMA_URL=http://host.docker.internal:11434/v1` to `.env`.
- **Another port:** change `"127.0.0.1:8000:8000"` in `compose.yaml` to, say, `"127.0.0.1:9000:8000"`, and add `ACE_ALLOWED_HOSTS=127.0.0.1:9000,localhost:9000` and `ACE_ALLOWED_ORIGINS=http://127.0.0.1:9000,http://localhost:9000` to `.env`.

Without Compose:

```bash
docker build -t ace .
docker run --rm -p 127.0.0.1:8000:8000 -v ace-data:/data --env-file .env ace
```

`--env-file` keeps any quotes around a value as part of it, so write `MAMMOUTH_API_KEY=your-key` without quotes, or leave the option out and type the key into Settings.

## Host a copy for others

The app can also run as a hosted copy for people you invite ([ADR 21](docs/adr/0021-multi-user-cloud-deployment.md)). With `ACE_MODE=hosted`, people sign in, each brings their own key, and the server never uses yours. [`deploy/`](deploy/README.md) describes one small AWS server for it with OpenTofu, and says how to apply it. It costs money to run. It has been deployed three times and signed in to.

## Play against a bot

**Play**, under the board, starts a game against one of four opponents ([ADR 19](docs/adr/0019-bot-opponent.md)), weakest first:

| Opponent | How it chooses | Needs |
|---|---|---|
| Rules bot | An OPA policy finds the legal moves itself and ranks them by what each does. No search | Nothing more |
| Search bot, depth 1 to 3 | A small search adds what each move wins or loses. The same policy ranks them | Nothing more |
| Stockfish, level 1 to 8 | Stockfish's own strength setting, from about 1320 to full strength | Stockfish |
| AI model | The model chosen in Settings, given the facts found by rule and no engine's answer | A provider and key |

The rules bot and the search bot say why they played each move. The model gives one sentence. Each of the model's moves uses one request. Every bot's move is checked by the bot's policy before it is played. Step back and play a different move to take one back.

## Add an API key

AI commentary needs a key. Put it in a file called `.env` in this folder, which git ignores:

```bash
MAMMOUTH_API_KEY=your-key
```

Choose another provider under **Settings** in the app. No restart is needed.

| Provider | Key in `.env` | Cost |
|---|---|---|
| Mammouth (default) | `MAMMOUTH_API_KEY` | Paid |
| Groq | `GROQ_API_KEY` | Free plan |
| Ollama | None | Free, runs on this computer |
| OpenRouter | `OPENROUTER_API_KEY` | Paid, with some free models |
| Gemini | `GEMINI_API_KEY` | Paid, with a free tier for some models |
| OpenAI | `OPENAI_API_KEY` | Paid |
| Anthropic | `ANTHROPIC_API_KEY` | Paid |
| Custom address | `ACE_CUSTOM_KEY` with `ACE_CUSTOM_URL`, if it needs one | Depends on the service |

Only Mammouth, Ollama, Groq and Anthropic have been tested with real models so far. A key typed into Settings works too, but is forgotten when the backend restarts.

Analyzing a position makes three model requests, which cost about $0.002 in total with Mammouth's `gpt-6-luna`. A Reference panel on show can add a fourth. Results are saved, so returning to a position is free. **Analyze every position** does this for each new position you stay on, and is off whenever you open the page. A chat question makes one request, or two if it looks up a line, and is not saved.

With Ollama, pick a model that fits in memory with room to spare. On a Mac with 24 GB, `gpt-oss:20b` (13 GB) took about 90 seconds per position, while an 18 GB model ran out of memory. Small models also get more of their commentary blocked by the policies.

## Use the board and panels

- **Draw** squares and arrows by dragging with the right mouse button, or press **Draw** to use a plain drag. Drawing the same mark again removes it.
- **Attacks** draws a thin arrow from each piece to every enemy piece it attacks: blue for White's pieces, red for Black's. A dashed arrow is an x-ray or a pin, with one piece in between. With **Control** on, click a piece to ring every square it controls, or click an empty square to ring that one. A square has one ring for each piece that attacks it, with the side that has more attackers on the outside, and blue outside when they are even ([ADR 25](docs/adr/0025-board-visual-aids.md)).
- **Evaluation** shows three bars in one lane beside the board, one for each of Stockfish's three best moves: the more white in a bar, the better for White. The bar with the most for White is next to the board. The number is the best move's score. A step between bars says that one move is better than another.
- Point at a fact to see it on the board. Click it to keep it there, so that you can ask the tutor about it.
- Colours show the source in the panels and chat: blue for facts, green for the AI tutor. On the board a mark goes by side, like the visual aids: blue for White's piece, red for Black's, grey on an empty square. Your own marks are orange.
- Drag the lines between and under the panels to resize them. The square button makes one panel fill the whole area, **<<** and **>>** beside its title show the previous and next one, and Escape restores the rest. Hide a panel with **✕** and bring it back in **Settings**, under **Panels**. A category with every panel hidden isn't analyzed, which saves a request.
- **Checklist** makes you look before you move. Each required card asks a question and covers its answer until you press **Done**. On a maximized card, **>>** does the same, then moves on. Require it before your own turn or on every ply, and choose which of the nine entries count. **Skip** under the board lets you move on anyway. It is off until you turn it on.
- **Reference** panels are optional: turn on **Opening**, **Tabiya** or **Endgame** under **Panels**. Opening names the opening and shows where the game left the named lines. Tabiya recognises well-known positions and twelve [pawn structures](docs/pawn-structures.md), with each side's usual plans and the pawn moves that would change the structure. Endgame gives the exact result once 7 or fewer pieces are left, and says which moves keep it. That lookup sends the position to Lichess, so the app asks first. While one of them is shown, analyzing a position can take a fourth request.
- **Board colours**, under the board, changes the colours of the squares: brown, green, blue, purple, grey or high contrast. **Custom** opens a colour wheel and a brightness slider, to mix the light and the dark squares yourself. The browser remembers your choice.
- **Piece:** click any piece to see what it is doing, in the **Piece** panel under the nine: what it attacks and defends, what pins it, its outpost or file, and where Stockfish's first choice moves it. **Analyze this piece** adds AI commentary and uses one request. Click an empty square to clear it.
- The page is as wide as the window. Zoom out in the browser for smaller text and more room for the board and cards. The menu at the top right opens **Settings** and **Load / Export**. Settings has four tabs: **View** hides the board buttons, the Play row or the moves while you are not using them, and holds **Show on board**; **Panels** and **Checklist** hold their options; **AI** holds the provider, model, key and **Analyze every position**.
- **Load / Export** opens a page for FEN, PGN and Lichess links. It is in the menu at the top right.
- **Open in ACE**, on that page, is a button to drag to your bookmarks bar. Click it on a Lichess game, study or analysis board to open the same thing here. Never use it for a game that is still being played, including correspondence games.

## Develop

Run these in two terminals, then open <http://127.0.0.1:5173>. The page reloads as you edit it.

```bash
cd backend && uv run ace
cd frontend && npm run dev
```

Run the tests:

```bash
cd backend && uv run pytest && uv run ruff check .
cd frontend && npm test && npm run build
```

GitHub runs the same checks on every push to `main` and every pull request ([ADR 16](docs/adr/0016-public-repository-and-ci.md)). It also builds the Docker image and tries it. To do that here, with a container running on port 8000:

```bash
python3 docker/try_image.py http://127.0.0.1:8000
```

## Diagrams

[Eighteen diagrams](diagrams/README.md) show the checklist, the system, the agents, the policies, logging, the bot opponent, the Docker image, the hosted copy, the page, the Reference cards, the pawn structures and the project's records. They are generated from code and read the records and the app's code when built, so `uv run pytest` fails when one is out of date:

```bash
uv run --no-project --python 3.13 python diagrams/gen-ace-family.py
```

Open them in a browser for their links and dark theme, or read the latest release on the [diagrams site](https://scottcochran.github.io/chess-ace/).

## Change a policy

The policies are in `policies/`. Allowed providers and models, and length limits, are in `policies/config/data.json`. After a change, run this and restart the backend:

```bash
cd backend && uv run ace-policies
```

It tests the policies and compiles them into `build/bundle.tar.gz`. Until the bundle exists, AI commentary is blocked and the facts still show.

## Settings

These environment variables are optional. The backend answers only this machine's own page unless you change the first four. The first two are comma-separated lists.

| Variable | Meaning |
|---|---|
| `ACE_ALLOWED_HOSTS` | Addresses the backend may be reached at |
| `ACE_ALLOWED_ORIGINS` | Pages that may call it |
| `ACE_HOST`, `ACE_PORT` | The address and port the backend listens on. The defaults are `127.0.0.1` and `8000`. The Docker image sets `ACE_HOST` to `0.0.0.0`; anywhere else that lets other computers reach the backend, and it warns when it starts |
| `ACE_PROVIDER`, `ACE_MODEL` | The provider (such as `mammouth`, `groq` or `ollama`) and model to start with. These also work in `.env` |
| `ACE_SYZYGY` | A folder of Syzygy tablebase files (`.rtbw`), to look endgames up without Lichess |
| `ACE_STOCKFISH` | Path to Stockfish, if it isn't found automatically |
| `ACE_OLLAMA_URL` | Where Ollama is, if not on this machine at port 11434. From a container: `http://host.docker.internal:11434/v1` |
| `ACE_MODE` | `local` (the default) or `hosted`. A hosted copy also needs `ACE_OIDC_ISSUER`, `ACE_OIDC_CLIENT_ID`, `ACE_OIDC_CLIENT_SECRET` and `ACE_PUBLIC_URL`, and does not start without them. `ACE_OIDC_SIGNED_OUT_URL` is optional: the provider's own sign-out page, where signing out then sends the browser. See [`deploy/`](deploy/README.md) |
| `ACE_REQUESTS_PER_MINUTE`, `ACE_ENGINES`, `ACE_BOT_ENGINES` | On a hosted copy: each user's ceiling of requests a minute (360), and how many Stockfish processes serve analysis and the bot |
| `ACE_DATA_DIR` | Where the cache is kept. The default is `backend/data`, which is safe to delete |
| `ACE_LOG_LEVEL` | The lowest level the backend logs to the console: `ERROR`, `WARNING`, `INFO` (the default), `DEBUG` or `TRACE` |

## Read the log

The backend logs to the console where it runs ([ADR 17](docs/adr/0017-console-logging.md)). At the default level, `INFO`, there is one line for each request, policy decision, model call and call to Lichess:

```text
21:35:10 INFO    72311c ace.policy.guard: policy material/pre: allow (0.4 ms)
```

The six characters after the level are the same on every line of one request. `DEBUG` adds positions, counts and timings. `TRACE` adds whole prompts, replies, policy input and results, and request bodies, so it puts your games and questions on the console:

```bash
cd backend && ACE_LOG_LEVEL=TRACE uv run ace
```

No API key is logged at any level.

To read the same lines in the browser, turn on **Show the backend's log in the browser console** under **Settings** and open the developer console ([ADR 18](docs/adr/0018-log-in-the-browser-console.md)). Each line starts with `ace`, and the console's own level filter applies.

## Licence

[GPL-3.0-or-later](LICENSE). [ADR 8](docs/adr/0008-licensing.md) explains why.

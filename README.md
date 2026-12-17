# ACE Chess Tutor

A local web app for studying chess positions with the [ACE checklist](Assess%20Calculate%20Evaluate%28ACE%29.md): Assess, Calculate, Evaluate.

**Status:** phases 1 to 5 of the [plan](PLAN.md) are built. You can play through games, add variations, load FEN, PGN and finished Lichess games, and export FEN and PGN. Nine panels show checked facts about every position, and the **Analyze position** button adds AI commentary. [OPA policies](docs/adr/0005-opa-policy-per-agent.md) check every agent before and after its model call. Ask the tutor about the position in the chat window, such as "What if I play Nf3?", and it checks the line with Stockfish first.

## Run it

You need [uv](https://docs.astral.sh/uv/), Node.js, Stockfish and OPA (`brew install stockfish opa`). Without Stockfish the panels still work, but leave out engine scores and lines.

```bash
cd frontend && npm install && npm run build
cd ../backend && uv run ace-policies && uv run ace
```

Open <http://127.0.0.1:8000>.

## Add an API key

AI commentary needs a key. Put it in a file called `.env` in this folder, which git ignores:

```bash
MAMMOUTH_API_KEY=your-key
```

You can use `GROQ_API_KEY` instead, which has a free plan, and choose Groq under **Settings** in the app. A key typed into Settings works too, but is forgotten when the backend restarts.

Analyzing a position makes three model requests, which cost about $0.002 in total with Mammouth's `gpt-6-luna`. Results are saved, so returning to a position is free. A chat question makes one request, or two if it looks up a line, and is not saved.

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

## Change a policy

The policies are in `policies/`. Allowed providers and models, and length limits, are in `policies/config/data.json`. After a change, run this and restart the backend:

```bash
cd backend && uv run ace-policies
```

It tests the policies and compiles them into `build/bundle.tar.gz`. Until the bundle exists, AI commentary is blocked and the facts still show.

## Settings

These environment variables are optional. The backend answers only this machine's own page unless you change the first two, which are comma-separated lists.

| Variable | Meaning |
|---|---|
| `ACE_ALLOWED_HOSTS` | Addresses the backend may be reached at |
| `ACE_ALLOWED_ORIGINS` | Pages that may call it |
| `ACE_PROVIDER`, `ACE_MODEL` | The provider (`mammouth` or `groq`) and model to start with. These also work in `.env` |
| `ACE_STOCKFISH` | Path to Stockfish, if it isn't found automatically |
| `ACE_DATA_DIR` | Where the cache is kept. The default is `backend/data`, which is safe to delete |

## Licence

[GPL-3.0-or-later](LICENSE). [ADR 8](docs/adr/0008-licensing.md) explains why.

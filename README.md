# ACE Chess Tutor

A local web app for studying chess positions with the [ACE checklist](Assess%20Calculate%20Evaluate%28ACE%29.md): Assess, Calculate, Evaluate.

**Status:** phases 1 and 2 of the [plan](PLAN.md) are built. You can play through games, add variations, load FEN, PGN and finished Lichess games, and export FEN and PGN. Nine panels show checked facts about every position. AI commentary and chat come in later phases.

## Run it

You need [uv](https://docs.astral.sh/uv/), Node.js and Stockfish (`brew install stockfish`). Without Stockfish the panels still work, but leave out engine scores and lines.

```bash
cd frontend && npm install && npm run build
cd ../backend && uv run ace
```

Open <http://127.0.0.1:8000>.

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

## Settings

These environment variables are optional. The backend answers only this machine's own page unless you change the first two, which are comma-separated lists.

| Variable | Meaning |
|---|---|
| `ACE_ALLOWED_HOSTS` | Addresses the backend may be reached at |
| `ACE_ALLOWED_ORIGINS` | Pages that may call it |
| `ACE_STOCKFISH` | Path to Stockfish, if it isn't found automatically |
| `ACE_DATA_DIR` | Where the cache is kept. The default is `backend/data`, which is safe to delete |

## Licence

[GPL-3.0-or-later](LICENSE). [ADR 8](docs/adr/0008-licensing.md) explains why.

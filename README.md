# ACE Chess Tutor

A local web app for studying chess positions with the [ACE checklist](Assess%20Calculate%20Evaluate%28ACE%29.md): Assess, Calculate, Evaluate.

**Status:** phase 1 of the [plan](PLAN.md) is built. You can play through games, add variations, load FEN, PGN and finished Lichess games, and export FEN and PGN. The nine analysis panels and chat come in later phases.

## Run it

You need [uv](https://docs.astral.sh/uv/) and Node.js.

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

The backend answers only this machine's own page. To change that, set these environment variables to comma-separated lists:

| Variable | Meaning |
|---|---|
| `ACE_ALLOWED_HOSTS` | Addresses the backend may be reached at |
| `ACE_ALLOWED_ORIGINS` | Pages that may call it |

## Licence

[GPL-3.0-or-later](LICENSE). [ADR 8](docs/adr/0008-licensing.md) explains why.

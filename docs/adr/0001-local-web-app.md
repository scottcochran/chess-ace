# 1. Build a local web app

- **Status:** Accepted (2026-12-17)
- **Date:** 2026-12-17

## Context

The app needs a board, nine analysis panels, a chat window and FEN/PGN files. LangGraph and python-chess are Python libraries, and Stockfish runs as a local program. The first version is for one person on one machine.

## Decision

Build a local web app with a Python backend and a React page.

- **Backend:** Python 3.13 managed with uv, FastAPI, LangGraph 1.x.
- **Frontend:** Vite, React, TypeScript and `@lichess-org/chessground`, managed with npm.
- **Transport:** REST for requests and server-sent events for panel updates.
- **Network:** the backend listens on `127.0.0.1` only and rejects requests whose `Host` or `Origin` header is not on its allowed list.

**Amended by [ADR 20](0020-docker-image.md):** `127.0.0.1` is now the default, not the only address. `ACE_HOST` can change it, which the Docker image needs, and the backend warns when it is set outside a container. The check of the two headers is unchanged.

**Amended by [ADR 21](0021-multi-user-cloud-deployment.md):** the app can also run as a hosted copy, `ACE_MODE=hosted`, where every request to the API needs a signed-in user as well as an allowed `Host` and `Origin`. The local app is unchanged.

## Consequences

- No accounts, hosting or multi-user storage are needed.
- Stockfish must be installed. The backend checks for it at startup and says how to install it if it is missing.
- OPA is needed to build and test policies, but not while the app runs. See [ADR 5](0005-opa-policy-per-agent.md).
- Hosting the app later would need new decisions on accounts, key storage and cost.

## Alternatives

- **Lichess browser extension first:** depends on Lichess's page structure and still needs this backend. See [ADR 9](0009-lichess-readiness.md).
- **Desktop app:** adds packaging work without helping the analysis.
- **TypeScript throughout:** one language, but loses python-chess.

# 8. License the project under GPL-3.0-or-later

- **Status:** Accepted (2026-12-17)
- **Date:** 2026-12-17

## Context

| Component | Licence | How it is used |
|---|---|---|
| Chessground | GPL-3.0-or-later | Bundled into the page |
| python-chess | GPL-3.0-or-later | Imported by the backend |
| Stockfish | GPL-3.0 | Separate program, installed by the user, or by Debian's package in the app's image |
| LangGraph, LangChain, FastAPI | MIT | Imported by the backend |
| Wasmtime | Apache-2.0 with LLVM exception | Imported by the backend |
| OPA | Apache-2.0 | Build tool; its compiled output is in the policy bundle |

Chessground's README says a website using it "may be distributed only under the GPL" and that its source must be released to the site's users.

## Decision

License this project as GPL-3.0-or-later and add a `LICENSE` file in phase 1. The Stockfish and OPA programs are not bundled.

**Amended by [ADR 20](0020-docker-image.md):** the repository still bundles neither. The app's Docker image holds Debian's Stockfish package, and its labels say where the source of the app and of Stockfish is. OPA is not in the image.

## Consequences

- Private use on your own machine does not require publishing anything.
- Anyone who receives the app, or uses a hosted copy of the page, must be offered its source code.
- A closed-source version would mean replacing both Chessground and python-chess.
- This is a summary, not legal advice. Get advice before selling or hosting the app.

## Alternatives

- **Permissively licensed libraries:** would allow other licences, but means giving up python-chess, which the facts depend on.

## Sources

- [Chessground README](https://github.com/lichess-org/chessground)
- [python-chess README](https://github.com/niklasf/python-chess)
- [Stockfish README](https://github.com/official-stockfish/Stockfish)

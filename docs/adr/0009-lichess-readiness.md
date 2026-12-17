# 9. Import Lichess games now and leave room for an extension

- **Status:** Accepted (2026-12-17). [ADR 13](0013-open-in-ace.md) replaces the extension and its pairing with a bookmark
- **Date:** 2026-12-17

## Context

The app may later move onto lichess.org as a browser extension. A few choices now would avoid a rewrite. Importing Lichess games by link is useful straight away.

## Decision

**Import by link**

- The user pastes a Lichess game link. The backend takes the 8-character game ID and builds the request itself, so it never fetches an arbitrary URL.
- It calls `GET https://lichess.org/game/export/{gameId}` for JSON with the PGN included. No key is needed.
- Games with status `created` or `started` are refused as unfinished.
- Requests run one at a time. After a 429 response, the app asks the user to wait at least a minute.
- Requests carry a `User-Agent` with the app's name and no personal details.
- Studies and private games are loaded as PGN files.

**Design for a later extension**

- The panels and chat are a frontend module that doesn't depend on the board component.
- The API is versioned under `/api/v1` and takes a FEN or PGN.
- Highlights are plain squares and arrows that any board can draw.
- Allowed callers are a configurable list, limited to this app by default. Pairing for other callers is added with the extension.

## Consequences

- An extension could reuse the backend, panels and chat. It would still need code to read the Lichess board and draw on it, and that code could break when Lichess changes its pages.
- The extension must never run during live games. Lichess's API documentation says engine assistance in Board API games is forbidden.
- Lichess's fair-play page and terms could not be read while writing this ADR. **Check both before starting the extension**, including any rules on browser extensions.

## Alternatives

- **Extension first:** closer to the original tutor notes, but fragile and harder to build.
- **No preparation:** slightly less work now, with more rework later.

## Sources

- [Lichess API specification](https://github.com/lichess-org/api)

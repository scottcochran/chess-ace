# 6. Analyze on request and cache the results

- **Status:** Accepted (2026-12-17)
- **Date:** 2026-12-17

## Context

Every full analysis uses three model requests. Stepping through a game could trigger dozens of analyses the user never reads.

## Decision

- Facts update on every position change. They use no model requests.
- AI analysis runs when the user presses **Analyze**.
- An **Analyze every position** toggle is available and off by default. It warns about usage when turned on, waits for a pause in navigation, and drops results for positions the user has left.
- SQLite stores two caches:

| Cache | Key |
|---|---|
| Engine results | FEN, Stockfish version, node limit, number of lines, moves searched |
| AI text | The group's facts, provider, model, prompt version, policy version |

Only the engine's results are stored for facts. The rules take a few milliseconds, so those facts are worked out fresh and never go out of date when a rule changes.

The AI key uses the facts rather than only the FEN, because the score trend depends on the game as well as the position.

## Consequences

- Returning to an analyzed position is instant and free.
- Changing a prompt, policy or model triggers a new analysis instead of showing old text.
- Dropping a late result does not refund the request if the provider has already processed it.
- The cache contains positions and commentary, never keys. Settings include a button to clear it.

## Alternatives

- **Always automatic:** smoother, but wasteful.
- **No cache:** simpler, but pays again for every step back.

# 6. Analyze on request and cache the results

- **Status:** Accepted (2026-12-17)
- **Date:** 2026-12-17

## Context

Every full analysis uses three model requests, or four with a Reference card ([ADR 14](0014-optional-reference-cards.md)). Stepping through a game could trigger dozens of analyses the user never reads.

## Decision

- Facts update on every position change. They use no model requests.
- AI analysis runs when the user presses **Analyze position**.
- Only categories with a panel on show are analyzed ([ADR 11](0011-page-layout-and-colours.md)).
- An **Analyze every position** toggle is available and off by default. It warns about usage when turned on, waits for a pause in navigation, and runs one analysis at a time. It skips positions already analyzed, finished games and positions where an analysis failed. The setting is not remembered between visits.
- Results for a position the user has left are kept, because they are already paid for.
- SQLite stores three kinds of result in one cache:

| Cache | Key |
|---|---|
| Engine results | FEN, Stockfish version, node limit, number of lines, moves searched |
| AI text | The group's facts, provider, model, prompt version, policy version |
| Tablebase results from Lichess ([ADR 14](0014-optional-reference-cards.md)) | FEN |

Only the engine's results are stored for facts. The rules take a few milliseconds, so those facts are worked out fresh and never go out of date when a rule changes.

The provider's address is part of the AI key too, so two custom services never share results.

The AI key uses the facts rather than only the FEN, because the score trend depends on the game as well as the position.

**Amended by [ADR 21](0021-multi-user-cloud-deployment.md):** on a hosted copy the cache is shared by all users and records nobody's name, and the button to clear it is not offered.

**Amended 2026-12-24:** the sections a group's panels last showed are kept in the cache as well, beside the AI text and under the same key, for chat ([ADR 3](0003-langgraph-agent-topology.md)). A group with one unusable section is still not kept for reuse, and is asked for again. Its usable sections are shown, and chat is now given them: before, chat saw none of that group. When a request to the model fails, the panels show the error and chat is given nothing for that group.

## Consequences

- Returning to an analyzed position is instant and free.
- Changing a prompt, policy or model triggers a new analysis instead of showing old text.
- The cache contains positions and commentary, never keys. Settings include a button to clear it.

## Alternatives

- **Always automatic:** smoother, but wasteful.
- **No cache:** simpler, but pays again for every step back.

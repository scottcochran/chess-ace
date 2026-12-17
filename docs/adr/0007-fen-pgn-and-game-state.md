# 7. Use python-chess for FEN, PGN and game state

- **Status:** Accepted (2026-12-17)
- **Date:** 2026-12-17

## Context

Users need to load and export positions and games without losing comments or variations.

## Decision

- The backend reads and writes both formats with python-chess. The frontend holds the resulting game tree and does not parse files itself.
- Load by paste or file. Export by copy or download. Both are on their own page ([ADR 11](0011-page-layout-and-colours.md)).
- PGN keeps headers, comments and variations. A file with several games shows a list to choose from.
- Playing a different move from an earlier position adds a variation.
- Exporting a game that started from a custom position includes the `SetUp` and `FEN` tags.
- Adding AI analysis as PGN comments is an export option, off by default. It covers positions analyzed since the page was opened, one comment for each, naming the model.
- The first version supports standard chess, including custom starting positions. Other variants get a clear message.

## Consequences

- Invalid FEN gives a specific error and leaves the current game unchanged.
- PGN files can contain recoverable errors. The app loads what it can and lists what it skipped.
- Upload size and the number of games read from one file need limits.
- Exports may differ from the original in spacing and line breaks, but not in content.

## Alternatives

- **Parse in the browser:** fewer requests, but two chess libraries could disagree.
- **Store games in a database:** useful for a library of games, but not needed yet.

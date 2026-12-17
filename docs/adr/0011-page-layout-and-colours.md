# 11. Give the page to the board and panels, and colour text by source

- **Status:** Accepted (2026-12-17)
- **Date:** 2026-12-17

## Context

- The load and export cards are always on the page, though they are used only at the start and end of a session.
- All nine ACE panels have the same fixed size and can't be put away, so long commentary scrolls in a small box while unused panels take up space.
- Facts come from exact rules and Stockfish, and AI analysis can be wrong. Both use the same text colour.

## Decision

### Load and export on their own page

- A **Load / Export** button in the header opens a page with both cards, the list of games in a file, and **New game**.
- It has its own address, `#files`, so the browser's Back button returns to the board. The game, chat and analysis stay as they were.
- Loading a game returns to the board. If loading fails, the page stays open and shows why.
- Dropping a file on the board still works.

### Panels that resize and hide

- **Width:** drag the divider between two cards in a row. One grows as the other shrinks.
- **Height:** drag the bottom edge of a row. Its cards stay the same height, so the rows stay tidy.
- Dividers also work with the arrow keys. A double-click resets one.
- **Hide:** each card has a hide button. The rest of the row fills the space.
- **Maximize:** each card has a button that makes it fill the space all the cards had, with larger text. The same button, or Escape, restores the layout. Its title reads `<< Title >>`, with buttons for the previous and next card on show. This isn't remembered between visits, and doesn't change what is analyzed.
- **A category with no visible cards is hidden completely**, including its heading.
- **Show again:** a **Panels** button next to **Analyze position** lists all nine cards by category, with a checkbox for each card and for each whole category, and **Reset layout**. It stays visible even if every card is hidden.
- On a narrow screen the cards stack, so only their height can be changed.
- The browser remembers the layout between visits. It stores sizes and hidden cards, never games, questions or keys.

Hiding also affects the analysis:

| Hidden | Effect |
|---|---|
| A whole category | Its model request is skipped, so **Analyze position** makes one fewer. Showing it again lets you analyze it |
| Some cards in a category | No saving. The category is one request, so the hidden cards are ready if shown again |

Chat still gets the facts of all nine topics, whatever is hidden.

### Colour by source

| Text | Light theme | Dark theme | Where |
|---|---|---|---|
| Facts | Blue `#1d4f91` | Blue `#8ab8f0` | Facts in panels, "Checked by the app" in chat |
| AI analysis | Green `#1f6b3a` | Green `#7fcf9a` | Summaries, points and lines in panels, chat replies |

- Headings, buttons, the player's questions and errors keep their present colours.
- Colour is never the only sign. Facts and AI text also carry a small label, because some people can't tell blue from green.
- Every pair has a contrast of at least 5.8 to 1 with its background. The accessibility guideline (WCAG AA) asks for 4.5.

## Consequences

- The left column holds only the board and chat, so chat can be taller.
- Loading or exporting takes one more click.
- The analysis code must accept any set of categories, which the API already does.
- With every category hidden there is nothing to analyze, so **Analyze position** is disabled and **Analyze every position** does nothing.
- Resizing needs no new library, but dividers, keyboard support and the saved layout are ours to test.

## Alternatives

- **Load and export in a dialog:** less to build, but cramped for a long list of games.
- **A free layout where cards can be dragged anywhere:** more flexible, but needs a library, and cards could lose their place in the checklist's order.
- **The browser's built-in resize corner on each card:** almost no code, but it works only with a mouse and leaves gaps in the rows.
- **Hide cards without skipping requests:** simpler, but pays for text nobody sees.

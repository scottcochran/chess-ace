# 11. Give the page to the board and panels, and colour text by source

- **Status:** Accepted (2026-12-17)
- **Date:** 2026-12-17

## Context

- The load and export cards are always on the page, though they are used only at the start and end of a session.
- All nine ACE panels have the same fixed size and can't be put away, so long commentary scrolls in a small box while unused panels take up space.
- Facts come from exact rules and Stockfish, and AI analysis can be wrong. Both use the same text colour.

## Decision

### Load and export on their own page

- **Load / Export**, in the header's menu, opens a page with both cards, the list of games in a file, and **New game**.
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
- **Show again:** the **Panels** tab of Settings lists all nine cards by category, with a checkbox for each card and for each whole category, and **Reset layout**. It is there even if every card is hidden.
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

### Board colours

Amended 2026-12-23.

- A **Board colours** menu under the board, after **Flip board**, offers six pairs of square colours:

| Name | Light squares | Dark squares |
|---|---|---|
| Brown, the usual one | `#f0d9b5` | `#b58863` |
| Green | `#ecebd3` | `#86a666` |
| Blue | `#e3e9ee` | `#86a3bf` |
| Purple | `#ebe4f0` | `#8c74ad` |
| Grey | `#e6e6e6` | `#9a9a9a` |
| High contrast | `#ffffff` | `#7a7a7a` |

- A seventh choice, **Custom**, is a pair the player mixes. It opens a colour wheel for the light squares or the dark squares: the angle is the hue, the distance from the middle is how strong the colour is, and a slider under it is the brightness. The colour can also be typed as `#rrggbb`. The first custom pair starts from the colours then on the board, and the pair is kept when another choice is made.
- The wheel also works with the arrow keys. It is the page's own, with no new library.
- The browser remembers the choice and the custom pair between visits, with the layout. The backend is not told.
- Only the squares change. The pieces, the marks' colours (ADR 10) and the highlights of the last move, the selected piece and check stay as they are.
- The page draws the squares itself from the two colours. Brown is the board library's own pair, so the board looks as it did.
- Tests hold three rules for each of the six pairs: the two squares differ in brightness by at least 2 to 1, a black piece has at least 4.5 to 1 against the dark squares, and no mark is closer in brightness to a square than the closest is on brown (1.10 to 1), with one exception since 2026-12-30: the blue of White's marks on the purple board's dark squares (1.03 to 1), which hue tells apart. Brightness is a rough guide to what can be seen, because hue also tells colours apart. A custom pair is held to no rule: the menu only says so when its two colours are hard to tell apart, below 1.3 to 1.

### The board stays in view

**Added 2026-12-23**, in a design pass for laptops and phones. The same things are on the page, in the same columns, with the same colours. Amended 2026-12-27 by the operator: the page's width, and the rows that can be hidden.

- **Wide window:** from 900 pixels wide, or 640 for a phone on its side, the board's column stays put while the moves and panels scroll. The board is never larger than lets its buttons fit under it in the window. A column taller than the window scrolls on its own.
- **Narrow window:** one column. The board and its buttons stay at the top while the rest scrolls under them, so a fact's marks can be seen while it is read. The board takes at most 52% of the screen's height. On a screen less than 600 pixels high it scrolls away with the rest.
- **Order in one column:** the moves come right under the board, before the chat. The Tab key still reaches the chat first.
- **Touch:** buttons and menus are at least 44 pixels high on a touch screen. Moves and facts, which sit in running text, get more room around them instead. Fields use 16-pixel text there, so that the browser does not zoom in on them. On a narrow screen, Settings open from the bottom.
- **Board buttons:** start, back, forward and end are one control. **Draw**, **Clear marks**, **Flip board** and the **Board colours** menu show only their drawings under a narrow board, and keep their names for screen readers.
- **Width:** the page is as wide as the window, with no widest size. Zooming out makes the text smaller and gives the board and the cards the room, not the margins. Before 2026-12-27 the page stopped at 1560 pixels.
- **Rows that can be hidden:** Settings, under **View**, has a switch for each of three rows, to hide it while it is not in use: the board's buttons with the sentence about the visual aids, the **Play** menu with whose turn it is, and the moves. A hidden row still works from the keyboard where it did, so the arrow keys still step through the game. The browser remembers which rows are hidden, with the layout.

### One menu, and Settings on a page

**Added 2026-12-27**, by the operator, to give the board and the cards the room the buttons took.

- **Menu:** one button at the end of the header, drawn as three lines, opens a list of two: **Settings** and **Load / Export**. Each opens a page of its own, with **Back to the board**, and the chat and the analysis are kept meanwhile.
- **Analyze position** is in the header, before the menu, while the board is on show. A narrow header shows **Analyze** alone.
- **Settings** is a page with four tabs. Each tab has its own address, so a link can open one.
- **View:** the three switches for rows, and **Show on board**.
- **Panels:** every card by category, with a checkbox for each card and each whole category, and **Reset layout**. It was a menu above the panels.
- **Checklist:** when the checklist is required, and which entries count ([ADR 12](0012-required-checklist.md)). It was a menu above the panels.
- **AI:** the provider, model and key, **Analyze every position** with what it uses, endgame lookups, the backend's log, and **Clear saved analysis**. It was a dialog. **Save** keeps the page open and says that it saved.
- Above the panels nothing is left but notes: that Stockfish is thinking, that every position is being analyzed, or that the provider still needs setting up.
- Anything that needs a key opens Settings at **AI**. The line that says every panel is hidden opens it at **Panels**.

## Consequences

- The left column holds only the board and chat, so chat can be taller.
- Loading or exporting takes one more click.
- The analysis code must accept any set of categories, which the API already does.
- With every category hidden there is nothing to analyze, so **Analyze position** is disabled and **Analyze every position** does nothing.
- A green or blue board lies closer to the tutor's green and the facts' blue marks than brown does in hue, though not in brightness. The marks are wide arrows and rings over several squares, and were looked at on the six boards only at the starting position, with no mark drawn.
- A custom pair can hide the pieces or the marks. That is the player's choice, and one click on another pair undoes it.
- Resizing needs no new library, but dividers, keyboard support and the saved layout are ours to test.
- Turning the checklist on, hiding or showing a card from a list, and **Analyze every position** each take more clicks than they did: the menu, **Settings**, and a tab. A hidden row can be brought back only from Settings.

## Alternatives

- **Load and export in a dialog:** less to build, but cramped for a long list of games.
- **A free layout where cards can be dragged anywhere:** more flexible, but needs a library, and cards could lose their place in the checklist's order.
- **The browser's built-in resize corner on each card:** almost no code, but it works only with a mouse and leaves gaps in the rows.
- **Hide cards without skipping requests:** simpler, but pays for text nobody sees.

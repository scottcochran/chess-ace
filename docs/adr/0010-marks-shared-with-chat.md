# 10. Let the player and the tutor both draw on the board

- **Status:** Accepted (2026-12-17)
- **Date:** 2026-12-17

## Context

Chat knows the position but not what is drawn on the board, so "Is this arrow a real threat?" can't be answered. It also can't draw, so it has to describe squares in words.

What exists today:

- The player can already draw by dragging with the right button or with Shift. The board forgets the drawing as soon as it updates, and the backend never sees it.
- Pointing at a panel or fact shows its marks, but they disappear when the pointer leaves, such as on the way to the chat box.
- The app's marks are green squares and blue arrows, whoever they come from.

## Decision

**Marks** are plain squares and arrows, as in [ADR 9](0009-lichess-readiness.md). Each has a source. The player's marks have a colour of their own, and the others take the colour of a side:

| Source | Colour | How it gets on the board |
|---|---|---|
| Facts | By side | Point at a fact or panel. Click a fact to keep its marks on the board |
| Tutor | By side | Part of a chat reply, or the squares chosen in AI analysis |
| Player | Orange | Drag with the right button or Shift, or use the **Draw** button |

- **By side**, amended 2026-12-30 by the operator: a mark of the facts or the tutor is blue if White's piece is on its square, red if Black's is, and grey if the square is empty. An arrow goes by the square it starts from. They are the colours of the visual aids ([ADR 25](0025-board-visual-aids.md)), so one colour means one side everywhere on the board. Before that the facts' marks were blue and the tutor's green, to match the text colours in [ADR 11](0011-page-layout-and-colours.md); the text keeps those colours. The board no longer shows whether a mark is the facts' or the tutor's: the fact or reply pointed at does. Orange is the player's, because the board library's usual green would have looked like the tutor's.
- The **Draw** button is for touch screens and trackpads. **Clear marks** removes everything drawn.
- Marks belong to a position. They disappear when the player moves on and return when they come back, until another game is loaded or the page is closed.
- **Show on board** becomes a switch for fact and tutor marks. The player's own marks always show.

**What chat sees**

- Each question is sent with the marks on the board at that moment, up to 20, as squares and their source.
- Python turns each one into a fact with an ID such as `board.1`: "The player drew an arrow from b5 to c6: White's bishop on b5 attacks Black's knight on c6." The model never has to work out what an arrow means.
- A line above the question box lists what the tutor will see, so nothing is sent unnoticed. It also serves people who can't see the board.

**How chat draws**

- The model ends its reply with marks in PGN's own notation: `[%csl Gf7][%cal Gh5f7,Gc4f7]`. Python removes the notation from the text and turns it into marks.
- The newest reply's marks are shown at once. Clicking an older reply about the same position shows its marks again.
- A reply can have at most 6 marks.

**Policy**

The chat policy gets a third decision, `marks`, next to `pre` and `post`. It allows a reply's marks only if:

- there are no more than 6, all on real squares, and
- every arrow is a move or an attack that is possible now or in the line just looked up, or is already on the board or in a fact.

If marks are denied, the text still shows, with a note that the drawing was withheld and why. The marks are withheld together, because half a drawing can mislead.

**Amended by [ADR 24](0024-check-what-chat-says.md):** a reply may end with a second line of notation, `[%ace ...]`, after the drawing. It is the model's working, not a drawing: Python removes it with the rest of the notation, checks it, and shows nothing of it on the board. The drawing and its `marks` decision are as above. A question now makes one more request when its first reply fails a check, so three at most.

## Consequences

- Drawing costs no extra request. A question still makes one, or two with a Stockfish lookup.
- It works with models that don't support tools or schemas, including local ones.
- The app must keep the player's marks itself and put them back after each board update.
- The board library has no draw mode for touch, so the **Draw** button needs its own pointer handling.
- The bundle grows from 20 entrypoints to 21. Changing the policies also means saved AI commentary is written again when next asked for.
- The check proves that an arrow is possible, not that it is a good idea.
- The notation is the one PGN files use for arrows, so saving and loading marks with a game could follow. It isn't part of this decision.

## Alternatives

- **A drawing tool the model can call:** clearer in theory, but it needs another request per question, competes with the one-lookup limit, and is lost on models without tools.
- **A JSON reply with text and marks:** some models refuse a schema and tools together.
- **Send a picture of the board:** needs a model that can see images, costs more and is less exact than squares.
- **Let the app draw by finding moves in the reply:** no change to the model's job, but it would draw every move mentioned, including bad ones.

## Trial result

Four questions were put to `gpt-6-luna` on Mammouth and `gpt-oss:20b` on Ollama, using the chat prompt with these rules added.

- Both explained the player's arrow correctly from its `board` fact.
- Both drew for the two questions that asked for it, and not for the other two.
- `gpt-6-luna`'s marks were all correct. `gpt-oss:20b` started one arrow on an empty square, f5 instead of h5, which the policy above would catch. It also left out the colour letter once, so the reader must accept that.

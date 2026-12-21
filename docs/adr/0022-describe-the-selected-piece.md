# 22. Describe the selected piece

- **Status:** Accepted (2026-12-21)
- **Date:** 2026-12-21

## Context

The nine cards describe a position by topic: material, checks, plans and so on. A player often asks the other way round: what is *this* piece doing? Its jobs are spread over several cards. That it is pinned is under Tactics, that it is the only defender of a pawn is under Attacks, and that it stands on an outpost is nowhere.

As in [ADR 2](0002-engine-grounded-facts.md), the answer has to come from code, with the model only explaining it.

## Decision

Clicking a piece describes it in a card of its own, **Piece**.

### Selecting

- A plain click on any piece, of either colour, selects it. Its square gets a blue outline. Clicking your own piece still shows its legal moves.
- Clicking an empty square clears the selection. The selection belongs to a position: it is gone after a move and back when the player returns, until another game is loaded.
- Nothing is selected for the player. A piece under a green tutor mark is described when the player clicks it, and the card's heading then says "marked by the tutor".

### Facts

Python works out what the piece is doing, with fact IDs such as `piece.3`. Each fact has a kind, shown as a label:

| Kind | Facts, each only when true |
|---|---|
| Material | What it is and its usual value. How many squares it could go to now, or if its side were to move |
| Tactical | What it attacks, what attacks it, and what taking it would win. What it defends, and what it alone defends. Pins, skewers, forks and discovered attacks it is part of. Captures and checks it can make |
| Positional | An outpost. A rook or queen on an open or half-open file, a rook on the seventh rank. A bishop's colour of square, and its own pawns in its way. A pawn that is passed, isolated, doubled or backward, or that shields its king. A piece that blocks a passed pawn, guards a weak square or stands on one. A minor piece on its starting square. The king's shelter and castling rights |
| Engine | Whether Stockfish's first choice moves it or takes it, now or if the other side could move |

- The tactical facts about pins, forks, overloaded pieces, discoveries and threats are the same sentences the other cards show, kept when they involve this piece.
- The facts appear at once and cost nothing. Selecting a piece leaves the other cards as they are.
- A role is what the rules and Stockfish show. The card does not say how much the piece is worth in this position, only its usual value.

### AI analysis, policy and chat

- A thirteenth agent, `piece`, has its own prompt and policy, in a fifth group, `pce`. Its policy makes the same checks as the nine.
- It is asked only by the card's own button, **Analyze this piece**, at one model request per piece. **Analyze position** and **Analyze every position** leave it out, so a click never costs a request.
- Commentary is saved by position and piece, like the other cards' commentary.
- Chat is given the selected piece's facts, so "what is this piece doing?" can be answered. The chat policy's topics gain `piece`.

### Checklist

The Piece card can't be required in the checklist of [ADR 12](0012-required-checklist.md). While a required entry is still covered, the Piece card is covered too, because its facts would give answers away.

## Consequences

- With no piece selected, nothing changes: no extra facts, requests or cost.
- Each selection makes two small facts requests, one by rule and one with the engine's lines, as a position does.
- The bundle grows from 30 entrypoints to 32. Adding a policy changes the policy version, so saved commentary is written again once.
- A row of its own appears under the other cards. It can be hidden under **Panels**, and hiding it turns selection off.
- The same sentence can appear on the Piece card and on another card. That is intended: the Piece card collects, it does not replace.
- The outpost, blocked-bishop and blockade rules are simple and exact, so they miss cases a player would count, such as an outpost held by a piece and not a pawn.

## Alternatives

- **Facts only, no agent:** nothing to pay for, but no explanation of which role matters most.
- **Commentary on every click:** immediate, but each click would cost a request.
- **The tutor chooses a piece:** a reply could name its subject and select it. It needs a change to the chat prompt and policy, and takes the selection out of the player's hands. It could follow.
- **A popover on the board:** close to the piece, but it covers part of the board.
- **Marking the square instead of clicking:** keeps a click as it was, but two steps for a common question.

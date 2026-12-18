# 14. Add three optional cards for openings, tabiyas and endgames

- **Status:** Accepted (2026-12-17)
- **Date:** 2026-12-17

## Context

The nine cards work everything out from the position. They don't know what is already known about it: the opening's name, the typical plans of a familiar structure, or the exact result of a solved endgame. Chat is even told never to name an opening, because it would be guessing.

The [ACE notes](../Assess%20Calculate%20Evaluate%28ACE%29.md) mention all three. They define a tabiya as a "known position with well-studied branches", list "Transformations" under Plans, and list "Tables of solved endgames" under Endgame.

As in [ADR 2](0002-engine-grounded-facts.md), the knowledge has to come from data, with the model only explaining it.

## Decision

Add a fourth category, **Reference**, with three cards. All three are off until chosen under **Panels**, including for people who already have a saved layout.

| Card | Question it answers | Source |
|---|---|---|
| **Opening** | What is this opening called, and where did the game leave known lines? | Lichess's openings list, included with the app |
| **Tabiya** | Which well-known position or structure is this, and what can it turn into? | The same list, and a set of pawn structures written for this app |
| **Endgame** | Is this won, drawn or lost, and which moves keep the result? | Endgame tablebase |

### Opening

- The [openings list](https://github.com/lichess-org/chess-openings) has 3,865 named lines and is in the public domain. It is about 400 KB, so it is included and works offline.
- Openings are matched by position, not move order, so transpositions are recognised.
- Facts: the name and ECO code, the last named position in the game and how many moves ago it was, and which legal moves lead to another named line.
- Once the last named position is more than 20 half-moves back, the card still shows it but no longer asks the model about it.
- It says "past the named lines", never "out of theory". Theory goes much deeper than this list: half of its lines are 9 half-moves or shorter.
- The whole game is needed to find the last named position. The page sends up to 400 earlier positions for this; before this record it sent six.

### Tabiya

**Known positions** come from the openings list. A position counts as a tabiya if at least 10 named lines continue from it, by at least 3 different moves, and it is at least 6 half-moves into the game. In a quick test this picked out positions such as the Najdorf, with 31 lines and 10 moves.

**Pawn structures** cover the middlegame, where the list has little. The Carlsbad structure, for example, has only 4 named lines beyond it. The app recognises twelve structures by where the pawns stand, for either colour:

> Isolated queen's pawn, hanging pawns, Carlsbad, Maroczy bind, Hedgehog, Scheveningen, Najdorf with …e5, King's Indian chain, Benoni, French chain, Stonewall, Slav and Caro-Kann

Each has a short entry with typical plans for both sides, in [pawn-structures.md](../pawn-structures.md). The user reviewed them, because they are the one source here that isn't checked by data or an engine.

**Transformations** are read here as changes of pawn structure. The card lists legal pawn moves and captures that change the structure, such as "d4–d5 gives up the isolated pawn". Some lead to another of the twelve, and the entry says so; most only describe what the change leaves.

### Endgame

| Pieces on the board, kings included | What the card shows |
|---|---|
| 8 or more | The type of endgame, such as "rook and 4 pawns against rook and 3", plus passed pawns and king activity. Before the endgame, only that it isn't one yet |
| 7 or fewer | The exact result, and which moves keep it and which throw it away |

- "Only Kd6 wins; every other move draws" is the kind of fact this card is for.
- It says when a win takes too long to beat the 50-move rule, which makes it a draw.
- Positions where castling is still possible aren't in the tablebase. The card says so.
- The exact result outranks Stockfish's score, and the prompts for the other cards and chat say so.

**Two sources.** Lookups on Lichess are allowed or refused in Settings. Files are used when `ACE_SYZYGY` names their folder, and Lichess then covers only what they don't:

| | Lichess tablebase (suggested) | Files on this computer |
|---|---|---|
| Covers | Up to 7 pieces | Up to 5 pieces |
| Needs | Internet access, but no key | A 378 MB download. Only the result files (`.rtbw`) are needed |
| Privacy | Sends the position to Lichess | Sends nothing |

- Turning the card on doesn't contact Lichess by itself. The first lookup asks for permission, and the answer is remembered.
- Requests go one at a time, with a minute's pause if Lichess asks for one, as for game imports. Results are saved, so a position is looked up once.
- If the lookup fails, the card says so and keeps its other facts.

### AI analysis, policies and chat

- Three new agents, each with a facts builder, prompt and policy, share one model request. That makes 4 requests per position instead of 3, and only while a Reference card is shown.
- A card with nothing to say is left out of the request. If none of the three applies, no request is made.
- The policies of the three new agents block a reply that names an opening missing from the facts. Code finds the names and the policy decides, as with illegal moves.
- It finds full names such as "Najdorf Variation" and families such as "the Sicilian". A variation's short form alone, such as "the Najdorf", gets through, because many short forms are ordinary words.
- Chat sees the facts of the cards on show. Its prompt, not its policy, tells it to name an opening only if the facts do.

### Checklist

The new cards can't be required in the [checklist](0012-required-checklist.md). They are knowledge to look up, not something to work out at the board, and the ACE checklist stays at nine.

## Consequences

- With the cards off, nothing changes: no extra requests, cost or lookups.
- With them on, an analysis costs about a third more, or roughly $0.003 instead of $0.002 with Mammouth.
- Several places assume nine cards in three groups: facts, agents, prompts, policies, layout and PGN comments. All have to change.
- Adding policies changes the policy version, so saved commentary is written again once. That costs requests for positions analyzed before.
- The openings list is a copy and has to be updated by hand now and then.
- A wrong entry in the pawn structures would be shown as a fact. Keeping the set small and reviewed limits this.
- None of this may be used for games still being played. The rules in [ADR 9](0009-lichess-readiness.md) still apply.

## Alternatives

- **Lichess opening explorer:** shows how often masters played each move and how it scored, which is closer to real theory. Reports from 2026 say it now needs a Lichess token. It could be added later for users who have one.
- **Let the model name openings and plans from memory:** nothing to build, but it would state mistakes with confidence.
- **Add these facts to the existing cards:** no new cards, but it crowds Strategies and Plans, and can't be turned off.
- **Larger tablebase files:** 6 pieces need 149 GB.
- **Show the cards automatically by game phase:** saves choosing, but cards would come and go while stepping through a game. Saying "not an endgame yet" is calmer.

## Build order

Each step is useful by itself:

1. The Reference category and the Opening card
2. The Endgame card
3. The Tabiya card, after the structures have been reviewed

## Sources

- [Lichess openings list](https://github.com/lichess-org/chess-openings). Counts come from a test on the copy of 2026-12-17
- [Lichess tablebase server](https://github.com/lichess-org/lila-tablebase)
- [python-chess: Syzygy tablebases](https://python-chess.readthedocs.io/en/latest/syzygy.html)
- The tablebase's reply format was checked with four textbook positions on 2026-12-17
- [Chess Programming Wiki: Syzygy file sizes](https://www.chessprogramming.org/Syzygy_Bases)
- [A report that the opening explorer needs a token](https://github.com/mcmd/chess-coach/issues/35), from a search summary

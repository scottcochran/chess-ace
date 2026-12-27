# 12. Let the player require the checklist before moving

- **Status:** Accepted
- **Date:** 2026-12-17

## Context

The [tutor notes](../Lichess%20ACE%20Tutor.md) ask for three settings: require the checklist before a turn, require it on each ply, and choose which entries are required.

The point of a checklist is to build the habit of looking before moving. Today the app works against that: the facts for all nine entries appear as soon as a position opens, so there is nothing left to look for.

The notes don't say what completes an entry. That is the main decision here.

## Decision

### What completes an entry

**Think first, then look.** While an entry is required and not yet done, its card covers the facts and AI analysis and shows a question instead:

| Card | Question |
|---|---|
| Material | Who has more material, and which pieces differ? |
| Position | Who has more space, and whose king is safer? |
| Time | Who is ahead in development, and who has the initiative? |
| Checks | What checks does each side have? |
| Captures | What can be captured, and who gains from it? |
| Attacks | What is attacked or undefended, and what is the threat? |
| Tactics | Is there a pin, fork, skewer or discovery? |
| Plans | What would you do with three free moves? |
| Strategies | What matters in the long run here? |

The player thinks about it and presses **Done**. The card then uncovers its facts, so they can compare. The entry is complete because the player says so. The app doesn't judge the answer.

### When it is required

The **Checklist** tab of Settings, next to **Panels**, holds the settings:

| Setting | Effect |
|---|---|
| Require before my turn | Applies when the side the player has chosen is to move |
| Require on every ply | Applies to both sides' moves, which trains seeing the opponent's ideas too |
| I play | White or Black. Used by the first setting only |
| Required entries | A checkbox for each of the nine, all on to begin with |

- Both requirements are off by default, and then the app works exactly as it does now.
- **Require on every ply** includes the first setting, so turning it on greys that one out.

### What waits for it

| Waits until every required entry is done | Never waits |
|---|---|
| Playing a move on the board | Going back, or clicking a move in the list |
| Stepping forward (button, arrow key or End) | Chat, drawing, loading and exporting |
| **Analyze every position** | **Analyze position**, though its text stays covered on unfinished cards |

- A line under the board shows progress, such as "Checklist: 4 of 9 done", and names what is left. It is also where the app says why a move didn't go through.
- **Skip** on that line lets the player move on without finishing. The cards stay covered.
- A position stays done until another game is loaded or the page is closed. Finished games need no checklist.

### How it fits with the cards

- A required card can't be hidden while a requirement is on. Requiring a hidden entry shows its card again.
- Pointing at a covered card marks nothing on the board, because the marks would give the answer away.
- Maximizing still works. Pressing **Done** on a maximized card uncovers its facts and offers a **Next** button for the next unfinished one, so the player can go through the checklist one card at a time. On an unfinished card, `>>` acts as **Done**, and the next press moves on.

## Consequences

- It all happens in the page. There are no new model requests, policies or backend changes.
- The browser remembers the settings, as it does the layout. It doesn't store which positions were completed.
- **Done** can be pressed without thinking. This is a study aid and trusts the player.
- Chat can give answers away, because it knows all the facts. That is the player's choice.
- Nine entries on every ply is slow. Choosing a few entries, such as Checks, Captures and Attacks, keeps it usable.
- A game loaded for study can't be stepped through quickly with the requirement on, but the move list still reaches any position.
- It doesn't make the app suitable for live games. [ADR 9](0009-lichess-readiness.md) still applies.

## Alternatives

- **Tick boxes with the facts visible:** simplest, but it trains ticking rather than looking.
- **A written answer for each entry:** makes the player commit to an answer, but nine typed answers per move is too much. An optional note could be added later.
- **Let the AI mark written answers:** the most instructive, but it costs at least one request per position, and a wrong mark would teach the wrong thing. It deserves its own decision.
- **Complete an entry by opening its card:** less effort, but looking at the answer isn't the same as thinking first.
- **A warning instead of a block:** easier to ignore, and the notes say "require".

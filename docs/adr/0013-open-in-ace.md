# 13. Open Lichess positions in ACE with a bookmark button

- **Status:** Accepted
- **Date:** 2026-12-17

## Context

[ADR 9](0009-lichess-readiness.md) left room for a browser extension that shows the panels on lichess.org. Search summaries say Lichess has a newer rule against extensions that help a player make moves, and that players who have one can't play until they remove it. Lichess refuses automated requests for its rules pages, so this isn't confirmed.

Finished games can already be imported by link. What's missing is a quick way to bring over a position from the analysis board or a study.

## Decision

**Build an Open in ACE button instead of an extension.** It is a bookmark in the browser's bookmarks bar. Clicking it on a Lichess page opens what is on that page in ACE, in a new tab.

A bookmark installs nothing, has no access to any page until it is clicked, and adds nothing to the Lichess page.

### What it sends

| Lichess page | What ACE opens |
|---|---|
| Game | The whole game, through the existing import by link. The backend refuses unfinished games |
| Analysis board | The position shown, with its moves if the page offers them as PGN |
| Study | The same as the analysis board |
| Anything else | Nothing. A message says the page isn't supported |

On a game page it sends only the link and never reads the position, so it can't be used to get round the check for unfinished games.

### How it works

- The **Load / Export** page has an **Open in ACE** link to drag to the bookmarks bar, with short instructions. Its address can also be copied, for anyone who can't drag it.
- The bookmark opens `http://127.0.0.1:8000/#open=…` with the link, FEN or PGN after the `#`. Browsers don't send that part to any server.
- ACE loads it as if it had been pasted, with the same validation, then removes it from the address.
- If the tab has moves that haven't been exported, ACE asks before replacing them, as it does now.
- Opening a position never starts AI analysis, so it never costs anything.

Any website could make a link like this. The most it can do is open a chess position, because the link can't change settings, ask the tutor or start an analysis.

## Check before relying on it

These need a real browser on Lichess, so the user tries them once the button is built:

1. Does the bookmark run on Lichess pages? Some sites' security settings may block it.
2. Can it find the position on analysis and study pages, including whose turn it is and castling rights?
3. Does Chrome open the local address without a warning?

If the second fails, the bookmark asks the user to copy the FEN from Lichess and paste it into ACE, which already works.

Please also read Lichess's [fair play page](https://lichess.org/page/fair-play) before using it. The reported extension rule doesn't seem to cover a bookmark, but that isn't confirmed either.

## Consequences

- Much less to build than an extension. The backend doesn't change, and no new caller needs access to it.
- Studying happens in a separate tab. ACE doesn't follow along as the user moves on Lichess, so each new position needs another click.
- Arrows drawn on Lichess don't come across, and marks from ACE don't appear there.
- It can break when Lichess changes its pages. Reading the page stays in one small file, and a change means dragging the bookmark again.
- It opens ACE only at its usual address, and the backend must be running.
- ACE can't tell whether a position on the analysis board comes from a game still being played. Not using it that way remains the user's responsibility. Correspondence games count as ongoing.
- This replaces the extension as phase 9 of the [plan](../../PLAN.md). The pairing in ADR 9 is no longer needed.

## Alternatives

- **Extension with a side panel:** keeps everything next to the Lichess board and follows each move. It is far more work, breaks more easily, and could affect the user's account if the reported rule applies. It can be reconsidered once the rules have been read.
- **Extension with only a button:** works like the bookmark, but has to be installed, which brings back the same rule.
- **Copy and paste only:** already works and needs nothing new, but takes several steps for each position.

## Sources

Search summaries only, not read in full:

- [Lichess fair play](https://lichess.org/page/fair-play)
- [Lichess on extensions and play](https://lichess.org/page/play-extensions)

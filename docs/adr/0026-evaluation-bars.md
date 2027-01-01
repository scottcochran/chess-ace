# 26. Show three evaluation bars beside the board

- **Status:** Accepted (2026-12-31)
- **Date:** 2026-12-31

## Context

Chess sites show one evaluation bar beside the board: a tall bar, part white and part black, that says who stands better by the engine's best line. One bar hides a useful thing: whether the position has one good move or several. A position that is +1.0 by three moves is not the same as one that is +1.0 by one move and lost by the rest.

What exists today:

- Stockfish's three best lines are already found for each position, at full strength, for the facts ([ADR 2](0002-engine-grounded-facts.md)). The facts list them in words, as "Stockfish line 1" and so on. Nothing draws them.
- The bot opponent's Stockfish has levels 1 to 8, and level 8 is full strength ([ADR 19](0019-bot-opponent.md)). The Stockfish that works out the facts is never weakened.
- The board has two visual aids, each with a button, both off at first ([ADR 25](0025-board-visual-aids.md)).

The operator asked for three bars in place of the usual one, from Stockfish's top three lines at level 8 or the most there is, with the top line's score as the number.

## Decision

**The board gets three upright evaluation bars, one for each of Stockfish's three best lines, behind a button that is off at first.** Python asks Stockfish and says what each bar holds. The page only draws it.

### What a bar shows

- **One bar for one line,** in one lane at the board's left, as tall as the board. The three bars touch, with one border round the lane and none between them.
- **The most for White is next to the board, and the least is at the edge.** So the white in the lane steps down from the board outward, whoever is to move. With White to move the best line is next to the board; with Black to move it is at the edge.
- A level step says the moves are as good as each other. A tall step says one is better.
- **A bar is part white and part black.** White's part is at White's end of the board, and turns with the board when it is flipped. Its white is the colour of the board's light squares, whichever board colours are chosen ([ADR 11](0011-page-layout-and-colours.md)); the black part is the same dark grey on every board.
- **White's part grows with the score** by the usual curve from a score to a chance of winning: an even position is a half, a pawn up is about 59 in 100, three pawns up about 75, and no score fills the bar. A mate fills it for the side that mates.
- A thin line across the middle of each bar marks an even position.
- **Python gives the lines best first, for the side to move.** Stockfish's lines can end a search a little out of order, so Python sorts them. The page puts them in the lane's order.
- **Fewer moves, fewer bars.** A side with two legal moves has two bars filled, and the third is drawn empty, at the edge.
- **A finished game** fills all three bars alike: for the winner in a checkmate, and half and half in a stalemate or when neither side has the material to mate. Stockfish is not asked.

### The number

- **The number is the best line's score,** whatever the other two say. It is written from White's side, as the rest of the app writes scores: `+0.8`, `-1.2`, `0.0`, and `M3` or `-M3` for a mate.
- It is written over the bars at the end of the side it favours, as chess sites write it.
- A finished game shows its result instead: `1-0`, `0-1` or `½-½`.
- **The other two scores are in words:** a line under the board names each line's first move and score, best first, and each bar's title names its own, and says which is the best move. That line also serves people who can't see the bars.

### Where it is worked out

- **The search is the facts' own:** full strength, which is what level 8 means for the bot, with the same fixed node count and three lines ([ADR 2](0002-engine-grounded-facts.md)). "The most there is" is that search: the app has no stronger one.
- **So the bars agree with the facts' Stockfish lines,** and a position whose facts were worked out costs no second search: the result is in the cache.
- The page asks at a new address, `/positions/evaluation`, with the position. The reply has each line's first move, its score, the score in words, and the result of a finished game.
- **When Stockfish is missing or stops,** the reply says so in words and is not an error. The bars are drawn empty and the line under the board says why. The position is asked for again the next time it is opened.

### On the page

- **One switch, Evaluation,** beside **Attacks** and **Control**. It is independent of them and of **Show on board**.
- **It is off at first and not remembered** between visits, like the aids. It stays on while the player steps through a game.
- **After a move the last bars stay, dimmed,** until Stockfish answers for the new position: their white keeps its colour and is a fifth less bright. The number shows a wait. Then the bars brighten again and move to the new evaluation, in a quarter of a second. Nobody who asks for less motion sees the movement.
- **The board gives up the bars' width.** The board and the bars together are as wide as the board was alone.
- **The bars are not marks,** and are not sent with a chat question.
- **The checklist does not cover the bars** ([ADR 12](0012-required-checklist.md)). A bar answers part of what a covered card asks, such as who stands better. The player who wants to look first leaves the switch off.
- **They show in a game against a bot too.** That is help during the game, and the player's choice.

### How it is built and tried

1. The reply, in Python, with tests on lines made for the purpose and one with Stockfish itself.
2. The arithmetic of a bar and the number, in the page, with tests.
3. The switch and the bars.
4. A try in a browser, on a laptop and on a phone: a level position, a winning one for each side, a mate, a finished game, and the board flipped.

**Amended 2026-12-31 by the operator, after it was built.** It was first built as three bars apart, each with its own border, in the order best, second, third from the left. The operator asked for one lane with no borders between the bars, ordered from the most for White at the board to the least at the edge. The text above now says so.

**Amended 2026-12-31 again, by the operator.** It was first built to empty the bars while Stockfish worked on a new position. The operator asked for the last bars to stay in light grey, and for the change to the new evaluation to be animated over 0.25 seconds. The text above now says so. The operator also asked for the bars' white to be the board's light square colour, where it was one near-white on every board, and for the waiting bars to keep that colour a fifth less bright, where they were light grey.

## Consequences

- A learner sees at a glance whether one move holds the position or several do.
- **Three bars can look like one.** In a quiet position the three scores are close, and with no border between them the lane reads as one bar. That is the answer: several moves are as good.
- **A bar's place does not say its rank.** The best line is next to the board for White and at the edge for Black. The number, the titles and the line under the board say which is best.
- **The bars cost a search** for each position the facts have not already searched, when the switch is on. On the hosted copy it counts toward the minute's ceiling and waits for a free engine, as the facts do ([ADR 21](0021-multi-user-cloud-deployment.md)).
- The page asks the backend once more for each position, when the switch is on.
- **A fixed node count is not a deep search.** The scores are the facts' scores, and can miss what a longer search finds.
- The board is a little smaller while the bars show.
- A hosted engine's scores can be misused in a live game elsewhere, as ADR 21 already says of the facts.

## Alternatives

- **Three bars apart, best first from the left:** a bar's place says its rank. It was built first. The operator chose one lane ordered by how much each gives White.

- **One bar, as chess sites have:** familiar. It does not show whether the best move is the only one. The operator asked for three.
- **A longer or deeper search for the bars:** stronger scores. The bars would then disagree with the facts' Stockfish lines beside them, and each position would cost a second search.
- **The bot's Stockfish at level 8:** it is the same strength, and it plays a move in a set time and saves nothing, so its answers change from one asking to the next.
- **Read the lines from the facts the page already has:** no new address. The bars would then need the panels' engine switch, and would wait on everything else the facts work out.
- **On at first, or remembered:** handier. It would show who stands better before a required checklist has been looked at.

# 25. Show attacks and control on the board

- **Status:** Accepted (2026-12-24)
- **Date:** 2026-12-24

## Context

The facts say which pieces attack which, what is pinned, and who has more space. They say it in words, one fact at a time. A fact's marks show on the board only while the player points at that fact ([ADR 10](0010-marks-shared-with-chat.md)).

A learner asks a simpler question first: what does each piece see, and who holds each square? Nothing on the board answers it whole.

What exists today:

- The board draws three kinds of mark, each in its source's colour: the facts' in blue, the tutor's in green, the player's in orange (ADR 10, [ADR 11](0011-page-layout-and-colours.md)).
- The chess rules are python-chess's, in the backend ([ADR 1](0001-local-web-app.md)). The page has none of its own: it asks the backend what a position is and what a move does.
- The board library draws arrows with a brush that sets colour, width and opacity. It also takes a shape with its own SVG, and a second list of shapes that the app owns and the player cannot erase.

## Decision

**The board gets two visual aids, each with its own button, both off at first.** One draws what every piece attacks and defends. The other draws who controls each square. Python works out what to draw. The page only draws it.

### The colours

Red is for Black's pieces and blue is for White's, in both aids.

Blue is also the colour of the facts' marks. So an aid's arrows are **thin and see-through**: a thick, solid blue arrow is still a fact's mark. Green and orange are unchanged.

### Attack arrows

A button, **Attacks**, draws an arrow from each piece to every piece it attacks or defends.

- **An attack** is an arrow to a piece of the other side. **A defence** is an arrow to a piece of the same side. Both are in the colour of the piece the arrow starts from.
- **Empty squares get no arrow.** The control borders show them.
- **A pinned piece's attacks are drawn.** It still guards those squares against the king, and whether it can move there is another question.
- A pawn's arrows are its two captures, never its push. A king has arrows as any piece has.
- **No arrow ends on a side's own king,** plain or dashed. A king is not defended: it is kept out of check, and the facts say how.

### X-rays and pins

With **Attacks** on, a bishop, rook or queen also gets a **dashed** arrow to a piece it would attack or defend if exactly one piece in between were gone.

| The piece in between | The piece behind | Called |
|---|---|---|
| The other side's | That side's king | A pin: the piece in between cannot move off the line |
| The other side's | Worth more than the one in between | A pin to a piece |
| The other side's | Worth less, or the same | A skewer, when the one in between must move |
| The same side's | Either side's | An x-ray: a battery, or an attack that opens when the piece moves |

- The dashed arrow is drawn the same way for all four. It runs from the long-range piece to the piece behind, through the one in between. The page does not name which it is: the facts do that, where they state it.
- **Only one piece in between.** Two or more are not drawn.
- The dashed arrow has the colour of the piece it starts from.
- **The start has dashed arrows already.** Each rook looks through the pawn in front of it at the other side's pawn, and through its knight at its bishop. The rule draws them, and no rule here hides them.

### Control borders

A second button, **Control**, draws a border inside each square for each piece that attacks it.

- **One ring for each attacker,** nested inside one another, in the attacker's colour. A square attacked three times by White and once by Black has four rings.
- **The side with more attackers has the outside.** Its rings are drawn outermost, together, and the other side's inside them. So the outer colour says who holds the square.
- **When the sides are even, blue is outside.**
- **Every attacker counts,** pinned or not, and the king too. A piece attacks the squares of its own side's pieces as well, so a defended piece's square has its defenders' rings.
- **A piece behind another does not count.** X-rays are not control.
- **No limit on rings.** A square with six attackers has six. A ring is a twentieth of a square wide, with a pale hairline inside it, so that two rings of one colour can be counted. On a phone's board that is about two pixels.
- A square that nothing attacks has no border.

Control here counts pieces. It does not weigh them: a square held by a queen against a pawn is drawn as even.

### Where it is worked out

- **Python works it out with python-chess,** as it works out every other fact about a position. No engine and no model is asked, so it costs nothing and comes at once.
- The page asks for the aids' data with the position. The reply lists the arrows, each with its side and whether it is dashed, and for each attacked square the number of attackers of each side.
- The data is worked out for the position on the board, whoever is to move.

### On the page

- **Two switches,** beside **Draw**. Each is independent of the other and of **Show on board**.
- **They are not remembered** between visits, and they stay on while the player steps through a game.
- **The aids are not marks.** They are not sent with a chat question, they do not count against the 20 marks a question may carry, and **Clear marks** leaves them alone. The facts already tell chat what attacks what.
- **The facts' and the tutor's marks are drawn over the aids.** The player's own marks are drawn under them, because the board library draws what the player drew before anything the app gives it. They are thick and solid, so they still read. The border of the piece being described ([ADR 22](0022-describe-the-selected-piece.md)) stays outside the rings.
- A line under the board says in words what the switches show: which colour is which side, and how many arrows and ringed squares there are. The detail is in the facts' text, under Attacks and Position.
- **Under a phone's board the buttons take two rows:** the four steps on one, and the rest below. Seven buttons do not fit one row there.

### How it is built and tried

1. **A trial first:** dashed arrows and nested rings drawn on the board with made-up data, on a laptop and on a phone. The board library has no dashed brush and no border shape, so both need their own SVG. If they cannot be drawn well, this record is amended before anything else is built.
2. The data, in Python, with tests on positions written for the purpose: each kind of arrow, each row of the table above, and squares that are held, lost and even.
3. The two switches and the drawing.
4. A try in a browser, on a laptop and on a phone, in an opening, a middlegame and an endgame.

**Amended 2026-12-24, as it was built.** The trial drew both well, with made-up data on the real board, in a headless browser at a laptop's size and a phone's: a 640-pixel board and a 360-pixel one at twice the pixels, on the brown board and the blue one. Six rings could be counted on the phone's. So the decision stands. What the trial and the build changed:

- **Neither needs its own SVG.** A dashed arrow is an ordinary arrow whose brush colour differs from the plain one in its last digit, which no eye can see, and the style sheet dashes a line of that colour. A ring is an inset shadow on the square, set by a class the library is given for that square.
- **The arrows are less see-through than first drawn:** thin blue was faint on the blue board.
- No arrow ends on a side's own king, the start already has dashed arrows, the player's marks are under the aids, and the buttons take two rows on a phone. Each is said above, where it belongs.

## Consequences

- A learner can see at a glance what each piece does and who holds each square, without reading a fact.
- **The board can get busy.** Attacks and defences together are often 30 to 50 arrows in a middlegame. Thin, see-through arrows help. The try in a browser is what shows whether they help enough.
- **Rings get thin.** With no limit, a much-attacked square on a phone has rings too thin to count. The outer colour still reads.
- **Blue means two things on the board:** White's pieces in an aid, and the facts in a mark. Width and opacity tell them apart, and colour alone does not.
- **An even square looks like White's.** Blue outside is the rule for even, so the outer ring alone cannot tell even from a lead of one. Counting the rings can.
- The page asks the backend once more for each position, when an aid is on.
- The aids show what is attacked, not what is good. A square with more attackers is not always safe to take on.
- ADR 10's table of sources and colours is unchanged, and gains no fourth source.

## Alternatives

- **Arrows for attacks on the other side's pieces only:** half the arrows. It hides what is defended, which is what decides whether an attack matters.
- **An arrow to every attacked square:** complete. It is 60 or more arrows in a middlegame, and the control borders show the same thing.
- **Arrows for the selected piece only:** the least clutter. It gives no view of the whole board, and the Piece panel already describes one piece ([ADR 22](0022-describe-the-selected-piece.md)).
- **Full-strength red and blue, with the other marks hidden while an aid is on:** easier to see. The player would lose the facts' and the tutor's marks whenever an aid was on.
- **Move the facts off blue:** no colour would mean two things. It changes ADR 10, ADR 11 and the text colour the marks match.
- **A white ring when even:** it says "nobody's". It disappears on light squares and on the light boards the player can choose.
- **At most three rings, then a number:** readable on a phone. It is not one ring for each attacker, which is the point of the aid.
- **Only the lead, as rings:** fewest rings. It hides how hard a square is fought over.
- **Work it out in the page:** no request. The page would need chess rules of its own, and a second place where a rule can be wrong.
- **A heat map, shading each square:** common elsewhere. It cannot show how many pieces of each side, and it fights with the board colours the player chose.

## Sources

- [python-chess: `Board.attackers`, `Board.attacks`, `Board.is_pinned`, `SquareSet.between`](https://python-chess.readthedocs.io/en/latest/core.html)
- [Chessground](https://github.com/lichess-org/chessground): in the version this page uses, 10.5.0, `DrawBrush` has `color`, `opacity` and `lineWidth`, a `DrawShape` may carry `customSvg`, and `Drawable` has `autoShapes`. Read from the package's own type definitions.
- [ADR 1](0001-local-web-app.md), [ADR 10](0010-marks-shared-with-chat.md), [ADR 11](0011-page-layout-and-colours.md), [ADR 22](0022-describe-the-selected-piece.md)

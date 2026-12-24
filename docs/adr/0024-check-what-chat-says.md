# 24. Check what chat says against the position

- **Status:** Accepted (2026-12-23)
- **Date:** 2026-12-23

## Context

[ADR 5](0005-opa-policy-per-agent.md) checks a chat reply after the model writes it. It finds the moves the reply names, and allows the reply only if each is legal now or in the line looked up, or is stated by a fact or by an earlier checked reply. [ADR 10](0010-marks-shared-with-chat.md) checks the reply's drawing the same way.

That leaves three gaps:

- **A move the player asked about passes whatever is said of it.** When the player asks about an impossible move, a fact says so: "Qxf7 is not a move for White". The move is then "stated by a fact", so "Qxf7 is a strong move here" passes. So does calling a legal move illegal.
- **The rest of the prose is not read.** "The knight on e5 is pinned" and "White is a pawn up" are compared with nothing. The panels' agents cite fact IDs for their key points. Chat does not.
- **The drawing is checked, but it is not tied to the words.** It is optional, and it is for the player to look at.

The prompt asks the model to rest every claim on the facts. Nothing checks that it did.

## Decision

**A chat reply is checked for what it claims, and not only for the moves it names.** Two things are checked: claims that Python can read from the prose, and a hidden line of working that the model writes for the purpose. Python works out whether each is true. The chat policy decides. A reply that fails is asked for once more, with the reasons, and blocked if it fails again.

### Claims read from the prose

Python reads these shapes from the reply's text, as it reads moves now:

| Claim | Such as | True when |
|---|---|---|
| A piece on a square | "the knight on e5", "Black's bishop on g7" | That kind of piece stands there, and is that side's when a side is named |
| A move is possible, or is not | "Nf3 is legal", "you cannot play Qxf7" | The move is, or is not, legal for the side to move |
| Check, checkmate, stalemate | "White is in check", "Qh7 is mate" | The position says so, now or after the move named |
| Who is ahead in material | "White is a pawn up", "material is level" | The pieces on the board say so. Only the side is checked, not the amount |
| Who stands better | "Black is winning", "the position is equal" | Stockfish's score in the facts points the same way |

- **A claim is read against the positions the reply may speak of:** the one on the board, and those in the line looked up for this question. It is true if it is true in one of them. This is the rule the drawing has now.
- **A move called impossible is read against the board alone.** That a fact names the move no longer settles it. A move called possible must be legal on the board, for either side, or in the line looked up.
- **A sentence that supposes or denies is not read.** "If the knight were on e5" and "there is no knight on e5" claim nothing that these patterns can judge, so a claim that follows such a word in its sentence is left alone. "Mate in three" is not read either.
- **"Who stands better" needs Stockfish's score.** With no score in the facts, the claim fails: the prompt already says to answer that it cannot tell.
- **Only English is read.** A reply in another language has no claims found, and passes this part unchecked.

### The model's working

The model ends its reply with one more line, after the drawing if there is one. It states each relation between pieces that the reply relies on, in the form PGN uses for marks:

```
[%ace attacks g5f7, defends d1d4, pinned f6, hangs c6, legal Nf3, illegal Qxf7]
```

| Mark | Says | True when |
|---|---|---|
| `attacks g5f7` | The piece on g5 attacks f7 | It does, or a fact draws that arrow |
| `defends d1d4` | The piece on d1 defends the piece on d4 | Both are one side's, and the first attacks the second's square |
| `pinned f6` | The piece on f6 is pinned to its king | It is, or a fact marks it so |
| `hangs c6` | The piece on c6 is attacked and not defended | So |
| `legal Nf3`, `illegal Qxf7` | The move is, or is not, possible | So, for the side to move |

- **The line is never shown.** Python removes it with the drawing's notation. It is the model's working, not the player's drawing: nothing of it reaches the board.
- **Each mark is checked with python-chess,** against the same positions as a claim.
- **At most 12 marks.** A mark that cannot be read fails.
- **The words must be backed.** A sentence that says a piece attacks, defends, protects or pins another, or is pinned, hanging or undefended, needs a mark of that kind about a piece the sentence names, or a fact that says the same. A reply with no such sentence needs no working.

### The policy

The chat policy's `post` decision gains three conditions. It allows a reply only if, as well as today's:

- every claim read from the prose is true,
- every mark of the working can be read and is true, and there are no more than 12,
- no sentence is left unbacked.

Each failure has a reason the player can read, such as "It says something that is not so here: Qxf7 is possible." or "It does not show what backs this: The knight on e5 is pinned." Deny by default holds, as in ADR 5: a claim or a mark that was not judged counts as false.

### When a reply fails

- **The model is asked once more.** The reasons are sent back to it as the next message, and it writes a corrected reply. That reply is checked in the same way.
- **It may not look anything up the second time.** One lookup per question still holds.
- **If the second reply fails, it is blocked,** and the player sees its reasons, as now.
- **This is for chat alone.** A denied panel still has no retry (ADR 5): its denial is cached, and the player asks again with **Refresh**.
- **The second call is a call to the model.** It is part of the same question: a hosted copy's limits count requests to the app, so it is not counted again there. The log says that a reply failed, how many checks, and how many replies the question took.
- **Every check after the call is retried this way,** the older ones too: a move that is not possible, or a reply that is too long.

### What is still not checked

- **Judgements:** "this plan is slow", "the bishop is bad". No fact settles them.
- **Forks, skewers, discovered attacks and pins to a piece that is not the king,** unless a fact states them. The working has no mark for them yet.
- **A claim the patterns do not read,** and a relation the model did not mark and worded another way.
- **Whether a true statement is the point.** A reply can be accurate and unhelpful.

### How it is built and tried

1. This record, and the amendments to ADR 5 and ADR 10.
2. The reading of claims and of the working, in Python, with tests on replies written for the purpose: each claim true, and each false.
3. The policy's conditions, with cases in `policies/cases/chat.json`.
4. The prompt, and the second call.
5. A try with real models. How often a first reply fails, and how often the second, are written down for each model tried, before this is called tried.

## Consequences

- A reply that calls an impossible move possible, puts a piece on the wrong square, or names the wrong side as ahead no longer reaches the player.
- **More replies fail.** Each check is one more way to. The second call is there for that. A weaker model may fail often, and its user then waits twice as long for some answers.
- **The model must write its working.** That is more to ask of it, and a model that forgets the line is treated as wrong whenever it speaks of an attack or a pin.
- **A true sentence can be blocked.** A pattern can misread a supposition, such as "if the knight were on e5", as a claim. The reply is then asked for again, and may be blocked. The patterns are kept few so that this stays rare, and the try with real models is what shows whether it is.
- **A false sentence can still pass,** when no pattern reads it. The page and the records must not say that chat is checked in full.
- The prompt grows, and each reply carries a few more tokens that the player does not see.
- ADR 5's sentence on chat and ADR 10's on its drawing each gain an amendment. So does ADR 3, whose chat graph gains the step that asks again.

## Alternatives

- **Leave it to the prompt:** nothing to build. The gaps above stay.
- **A second model reads the reply and the facts and judges it:** it could read any sentence. It would be a second call on every reply, and its answer would not be the same twice. ADR 5 keeps the decision in rules that can be tested.
- **Have chat cite fact IDs, as the panels do:** a known pattern. A chat reply is one short answer in plain words, and the prompt forbids mentioning facts. A citation after each sentence would spoil that.
- **Read the prose alone:** asks nothing new of the model. Attacks, defences and pins are worded too freely to read reliably.
- **The working alone:** exact, for what is marked. A claim the model does not mark is not checked, and the illegal-move gap would depend on the model owning up.
- **Block at once, with no second call:** simpler, and as strict. Every new check would then cost the player answers.
- **Show the reply with its failed claims listed:** nothing is withheld. A wrong statement still reaches a learner, who is the person least able to weigh it.
- **Check against the visible drawing:** no new notation. The drawing is for the player, is limited to six marks, and cannot say "pinned" or "illegal".

## Build result

Built and tested on 2026-12-23. Not yet tried with a real model.

- The readers are in `backend/ace/facts/claims.py`, with a test for each claim and each mark, true and false.
- The chat policy has the three conditions, and `policies/cases/chat.json` has 53 cases, 15 of them new.
- The chat graph has one more step, `again`, after `after`. Tests with a fake model cover a first reply that fails and a second that passes, a second that fails, and a second that never arrives.
- How often a real model's first reply fails, and how often its second, is not known. Nothing here should be read as saying that it is rare.

## Sources

- [python-chess: `Board.attackers`, `Board.is_pinned`, `Board.is_legal`](https://python-chess.readthedocs.io/en/latest/core.html)
- [ADR 5](0005-opa-policy-per-agent.md), [ADR 10](0010-marks-shared-with-chat.md), [ADR 15](0015-architecture-diagrams.md) for the words *tested* and *tried*

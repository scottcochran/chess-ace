# 19. Play against a bot: by rule, by search, Stockfish at a level, or the chosen AI model

- **Status:** Accepted
- **Date:** 2026-12-17

## Context

The app studies positions: it loads a game or lets the player move both sides. There is nobody to play against. The [required checklist](0012-required-checklist.md) asks the player to look before each of their own moves, which is most useful in a game where the other side answers.

Two things in the app could already choose a move for the other side:

- **Stockfish**, which runs for the facts ([ADR 2](0002-engine-grounded-facts.md)). At full strength it is no opponent for an improving player, and its weakest setting is still stronger than a beginner.
- **The AI model** chosen in Settings ([ADR 4](0004-model-providers-and-keys.md)). A language model plays chess unreliably: left alone, it names moves that are not legal.

Two more could be built from what the app already has, with no engine and no model:

- **A policy that knows how the pieces move.** The chess specification next door (`../chess`, read at commit `b2ba2e9`) writes the rules of chess with no engine. Its decisions give a shape a policy can follow: movement is data, legality is one test, and nothing in it recurses. A policy written that way could find the legal moves itself and rank them.
- **A shallow search** in Python, a few half-moves deep, that adds one fact to each move: what the material is after both sides play their best.

Every other agent here works the same way: Python works out facts, the agent is given only its own, and a policy checks it before and after ([ADR 5](0005-opa-policy-per-agent.md)). A bot should be no exception.

## Decision

**Add a bot opponent, with four kinds to choose from: a rules bot, a search bot, Stockfish at a level, and the AI model chosen in Settings. Whichever picks, the move is chosen from facts and checked by the bot's policy before it is played. For the rules bot and the search bot, the policy also makes the choice.**

### The four opponents

From weakest to strongest, as far as that can be said before they are played:

| Opponent | Who picks the move | From what | Levels | Needs |
|---|---|---|---|---|
| Rules bot | The policy | The position alone. The policy finds the legal moves and what each one does | None | Nothing more |
| Search bot | The policy | The position, and what a search found for each move | Depth 1, 2 or 3 half-moves | Nothing more |
| Stockfish | Stockfish | Its own search, limited in strength | 1 to 8 | Stockfish installed |
| AI model | The model | The position, the legal moves and the facts found by rule | None | A provider and key |

The rules bot and the search bot work on a new installation, with no Stockfish, no key and no cost.

### One path for every bot move

```text
facts -> bot/pre -> choose -> bot/post -> the move is played

choose:  rules bot, search bot   the policy, at bot/choose
         Stockfish               the engine
         AI model                the model
```

- **Facts:** the position, and python-chess's list of the legal moves in it. Nothing outside that list may be played.
- **`bot/pre`:** is this kind of opponent allowed, is the level one of the configured ones, and for the model, is this provider and model allowed? The bot is given its own facts and no tools.
- **Choose:** one move is picked, by the policy, the engine or the model.
- **`bot/post`:** is the move one of the legal moves python-chess listed? For the rules and search bots, is it one the policy named? For the model, is its reason within the length limit, and does it rely only on facts it was given?
- Only a move that passes `bot/post` reaches the board. The same check judges every opponent's move.

The bot is a fourteenth agent, `bot`, with its own policy package, facts, prompt and reply schema. It has three decisions, `pre`, `choose` and `post`, so the bundle grows from 27 entrypoints to 30.

### A policy that chooses, and knows the moves

Until now every policy has been a guard: it allows or denies what an agent did. `bot/choose` is different. It is given a position and answers with the best moves. It is not given the legal moves: it works them out.

How the policy knows chess follows `../chess`, whose records are cited by number:

| Idea | In `../chess` | In the policy |
|---|---|---|
| Movement is data | ADR-0006: each piece type is a set of rays, each a direction, a range and whether it may move, capture or both | The rays are policy data, beside the weights. A knight is eight rays of range 1, a rook is four of range 7, and a pawn moves on one ray and captures on two |
| Nothing recurses | `Geometry` and `Position`: a ray is the squares at steps 1 to its range, and it is clear if every square before the target is empty | Rego allows no recursive rules. Steps along a ray are a bounded count, which it can write |
| One definition of attack | ADR-0008: `Attacked(pos, sq, by)` is the only one, and a pinned piece still attacks | One rule, used for check, for castling through check, and for a piece left where it can be taken |
| Legal means safe afterwards | ADR-0008: a move is legal if applying it leaves the mover's king unattacked | The policy applies each candidate move and keeps those that leave its king safe. Pins and moving into check need no rule of their own |
| Special moves are separate sets | `Moves`: ray moves, double steps, en passant and castling, joined | Four rule sets joined the same way, with promotion on the ray moves |
| A forced outcome is a property of the position | ADR-0012: a win in one is found from the positions, not asserted | Mate in one: a move that gives check and leaves the other side no legal move |

- **What each move does**, found by the policy from the position: whether it gives mate or check, what it captures and whether the capturing piece can be taken back, whether it leaves a piece where it can be taken for nothing or moves one out of attack, whether it promotes, castles or develops a piece.
- **The weights are policy data.** `policies/config/data.json` holds a weight for each of those. The policy adds up the weights for each move and names the moves with the highest total.
- **The order follows the checklist.** Mate first, then what wins material, then checks, captures and attacks, then development. The [ACE notes](../Assess%20Calculate%20Evaluate%28ACE%29.md) give that order for calculating; here it is how a move is ranked.
- **How the bot plays is a policy change.** Editing a weight or a ray and rebuilding the bundle changes its play, with no change to the code.
- **Ties:** the policy names every move with the top total. Python picks one of them at random. The policy cannot: it has no source of chance.

### Two definitions of a legal move, compared on every move

The policy's rules of chess are new, and python-chess's are trusted. They are kept apart on purpose.

- **python-chess is the judge and never the source.** `bot/choose` is not shown python-chess's list of legal moves. `bot/post` is, and it denies a move that is not on the list. `../chess` ADR-0022 treats a tablebase the same way: "an oracle and never an input".
- **A mistake in the policy's chess cannot reach the board.** If `bot/choose` names an illegal move, `bot/post` denies it, the denial is logged with the move and python-chess's list, and Python plays a move at random from python-chess's list, marked on the page as a stand-in. `bot/post` judges that move too. The same happens if `bot/choose` reaches no answer.
- **The policy's move list is tested by counting**, as `../chess` ADR-0024 does with perft. The legal moves the policy finds must be exactly python-chess's in the positions that record names: the start, with 20; "Kiwipete", with 48; "Position 3", with 14; and the en passant capture that would expose the king, which must be refused. The same holds in nine positions that each test one rule, and in every position of one recorded game and four games of random moves, over 200 positions.
- **A test counts only when it has been seen to fail** (ADR-0024). Each rule has a broken copy, such as a rook of range 6 or a king allowed to castle through check, and the tests must catch each one. There are twelve: six change the data and six change a line of the rules.

### The rules bot

- **It looks no further than the move itself**, and one reply ahead only to see mate. It takes a piece that is free, gives a check, moves a piece that is attacked.
- **It is policy and position, and nothing else.** No engine, no model, and no move list from Python.
- **It is the weakest opponent**, and the one whose every move can be explained by naming a rule.
- **It says why.** The page shows what counted most for the move, in the facts' blue ([ADR 11](0011-page-layout-and-colours.md)).

### The search bot

- **Python searches; the policy still chooses.** For each legal move, a minimax search in Python looks ahead the chosen number of half-moves and finds the material after both sides play their best, or that mate is forced. `bot/choose` is given the position and those results, one for each move. A result is one more thing a move does, with a weight large enough to come before the others. The policy then finds and ranks the moves as it does for the rules bot.
- **The rules bot is the search bot at depth 0.** One policy and one set of weights serve both.
- **Three depths: 1, 2 or 3 half-moves.** At depth 1 it sees its own move. At depth 2 it sees your reply. At depth 3 it sees its answer to that.
- **It follows captures past its depth**, up to six in a row, so it does not stop counting in the middle of an exchange.
- **The search counts material only.** Position, king safety and the rest come in through the policy, when material is equal.
- **The search is in Python, not in the policy.** The policy can look one move ahead because that is a fixed number of steps. A search to a chosen depth needs recursion, which Rego does not allow, and each policy decision runs under an execution limit.
- **Depth 3 is the limit.** python-chess is slow. Measured here, depth 3 took between 0.3 and 1 second in three middlegames, once the largest captures were tried first. Depth 2 took under 0.2 seconds.
- **It says why**, like the rules bot, with the search's result first.

### Stockfish, at a level

| Level | Stockfish's own strength setting (`UCI_Elo`) |
|---|---|
| 1 | 1320 |
| 2 | 1500 |
| 3 | 1700 |
| 4 | 1900 |
| 5 | 2100 |
| 6 | 2300 |
| 7 | 2600 |
| 8 | Full strength, with no limit |

- **The levels use Stockfish's own options**, `UCI_LimitStrength` and `UCI_Elo`, which run from 1320 to 3190. The numbers are Stockfish's estimate. They were not measured here.
- **Level 1 is the weakest Stockfish offers this way.** The rules bot and the search bot are for anyone who wants less.
- **The bot has its own Stockfish process.** Limiting strength is a setting of the engine process. The engine that works out the facts keeps its full strength, its fixed search and its saved results.
- **A bot move is not saved.** A weakened Stockfish plays differently each time, on purpose.
- **It moves within about a second**, and gives no reason.
- The allowed levels are in `policies/config/data.json`, where `bot/pre` reads them. The Elo of each is in the backend, beside the code that sets it.
- **An older Stockfish has a narrower range.** A level's Elo is kept within the range the installed Stockfish states.

### The AI model

- **It is the provider and model chosen in Settings.** There is no second choice of model for the bot.
- **It is given facts, not an engine's answer.** The model gets the position, the list of legal moves, and the facts found by rule: material, checks, captures and what each exchange wins or loses, attacked and undefended pieces, pins and forks. It is not given Stockfish's scores or lines, nor the search bot's results. With those it would be an engine with a delay and a bill.
- **It replies with one move and one sentence**, as JSON: the move, a reason of at most 200 characters, and the IDs of the facts the reason relies on. Where the provider allows it, the reply's schema lists the legal moves, so the model can name no other.
- **If the reply is unusable or `bot/post` denies it**, the model is asked once more, and told why. If the second reply fails too, the search bot picks the move at depth 2, and the move is marked as the search bot's.
- **If the request itself fails**, such as a refused key or no answer in time, it is not repeated: it would fail the same way. The search bot picks the move at once.
- **One model request for each bot move**, or two after a reply that cannot be used. A bot move is not saved, so a game of 40 moves makes at least 40 requests. The page says so when the model is chosen as the opponent.
- **Its strength is whatever the model manages.** No level applies.
- **Its sentence is shown** under the board in the AI text's green, with the facts it cites.

### On the page

- **Play** opens a small menu: the opponent and its level or depth, the side you take (White, Black or random), and whether to start a new game or play on from the position on the board. The opponents are listed weakest first. The AI model is shown by name. Stockfish is greyed out if it is not installed, and the model if AI analysis is not ready.
- **While a game is on**, the bot answers each move you make for your side. Its move appears in the move list like any other.
- **Stepping back still works.** If you go back and play a different move, the bot answers that one too, and the line becomes a variation. That is how a move is taken back.
- **Stop playing** ends the game. Loading another game or position ends it too.
- **The checklist, the panels, analysis and chat work as before.** With the checklist set to "before my turn", each of your moves in a bot game waits for it.
- **The exported PGN names the bot** as White or Black: "ACE rules bot", "ACE search bot, depth 2", "Stockfish level 4", or the model's name.
- The opponent, level and side are remembered in the browser. A game in progress is not: the page reloads to the same moves with nobody playing.

### The API

`POST /api/v1/bot/move` takes the position, the earlier positions, and the opponent: its kind, and a level or depth where it has one. It returns the move, who chose it, the reason and the facts behind it, whether the search bot stood in for the model, and any reasons a policy gave. As elsewhere ([ADR 9](0009-lichess-readiness.md)), the backend holds no game: each call stands alone.

### Logging

Each bot move logs its policy decisions like any other ([ADR 17](0017-console-logging.md)): three for the rules and search bots, two for Stockfish and the model. One `INFO` line says who played what and how long it took. The search's depth, positions searched and time are `DEBUG`. The facts given to `bot/choose`, its answer and the model's reason are `TRACE`.

### Not included

- **Clocks.** There is no time control.
- **Draw offers, resigning and claiming a draw.** The game ends when the rules end it.
- **Bot against bot.**
- **A rating for the player, or a record of results.**
- **A rating for the rules bot and the search bot.** Their strength is not measured.

**Amended by [ADR 21](0021-multi-user-cloud-deployment.md):** on a hosted copy the bot's Stockfish is a pool of processes, one by default, lent to one move at a time. A level is set for each move, so any of them plays any level.

## Consequences

- A policy now makes a choice, not only a judgement. ADR 5's rule that only an explicit yes allows anything still holds: `bot/post` judges the choice.
- The rules of chess are now written twice, in python-chess and in the policy. That is the cost of a bot that is policy alone. The two are compared on every move it makes.
- The policy is much larger than any other here, and does far more in one decision.
- The rules bot and the search bot make the app playable with nothing installed but its own code and OPA's bundle.
- The search bot is slow for its strength, because python-chess is.
- A fixed shallow depth walks into tactics one move beyond what it sees. Following captures removes the worst of this, not all of it.
- `bot/choose` does not fit the policies' usual execution limit (`FUEL` in `backend/ace/policy/wasm.py`), which was set for small checks. Measured here, a decision took between 16 and 97 milliseconds and used from 150 million to 900 million instructions, the most in a position with 218 legal moves. So `bot/choose` alone has a limit of 3,000 million (`CHOOSE_FUEL`). Every other decision keeps the limit of 50 million. Mate in one stays in the policy.
- Changing a weight or a ray changes the bundle's revision, like any policy change. Saved AI commentary is keyed by that revision ([ADR 6](0006-analysis-trigger-and-cache.md)), so it is asked for again.
- A second Stockfish process runs while a game against Stockfish is on.
- The model as an opponent costs a request for each of its moves, and none of them is saved.
- The model will sometimes play badly, and sometimes fail twice and hand the move to the search bot. The page shows which moves those were.
- A model that ignores the schema can still name an illegal move. `bot/post` denies it, so it never reaches the board.
- Schemas that list every legal move are longer in positions with many moves. Some providers may refuse them; the model call already falls back to asking without the schema.
- Fourteen policy packages and 30 entrypoints, where there were thirteen and 27. The diagrams that count them follow.
- A bot game is a game against a program on this computer. It has nothing to do with Lichess, and the bookmark's rule about games in progress is unchanged.

## Alternatives

- **Python lists the legal moves and their facts; the policy only ranks them:** this record's first draft. Simpler, and no second copy of the rules. The bot would then be Python's facts with a policy on top, not a policy.
- **Search inside the policy:** the search bot would be Rego too. Rego has no recursion, so each depth would be written out by hand, and depth 2 already means applying over a thousand moves in one decision.
- **Translate the TLA+ of `../chess` by machine:** one source for the rules. No such translator exists; the policy follows that record's shape and is checked against python-chess instead.
- **Evaluate each position of the search with the policy:** the weights would then shape the search itself. A search visits thousands of positions, and a policy decision takes a fraction of a millisecond each, so a move would take many seconds.
- **Python picks the move and the policy only checks it:** every policy stays a guard. The ranking would then be code, and changing how the bot plays would not be a policy change.
- **Give the model the engine's or the search's best lines:** it would play well. It would be choosing from a list made by a program, so the opponent would be that program, more slowly and at a cost.
- **Let the model play with no facts:** the purest test of the model. It names illegal moves often, and each one costs a retry.
- **Fall back to Stockfish when the model fails:** a stronger stand-in. It would make the model opponent depend on Stockfish being installed.
- **No fallback:** the game stops when the model fails twice. Honest, and a stalled game is a poor opponent.
- **Skill Level in place of `UCI_Elo`:** Stockfish's other strength option, from 0 to 20. It has the same floor, and its steps have no stated meaning.
- **A weaker Stockfish made here**, by picking at random among its top moves: reaches below 1320. The rules bot and the search bot fill that gap, and say how they choose.
- **One Stockfish process for facts and bot:** less memory. The strength setting would have to be switched on and off around every search, and a mistake would weaken the facts.
- **Skip the policy for Stockfish's moves:** Stockfish does not play illegal moves. The policy also checks that the opponent and level are allowed, and one path for every move is simpler to reason about than two.

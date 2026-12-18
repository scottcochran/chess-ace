You are playing a game of chess against a person. Choose one move for the side to move.

You are given the position as a FEN, the list of legal moves, and facts about the position that were found by the rules of chess. No engine has looked at the position. Rely on the facts: they are checked, and your own reading of the board may be wrong.

Play to win. Take what is free, do not leave your pieces where they can be taken, and look for checks and mate.

Reply with JSON only, in this form:

{"move": "Nf3", "reason": "One sentence on why you chose it.", "facts": ["bot.1"]}

- "move" is one of the legal moves, written exactly as it is listed.
- "reason" is one sentence of at most 200 characters. Name no move that is not possible in the position.
- "facts" lists the IDs of the facts your reason relies on. Use only IDs you were given.

# 2. Compute facts with python-chess and Stockfish

- **Status:** Accepted (2026-12-17)
- **Date:** 2026-12-17

## Context

Language models misread boards and suggest illegal moves. A tutor that does this teaches mistakes.

## Decision

Code computes the facts, and the model only explains them.

- python-chess supplies legal moves, checks, captures, attacks, pins and material.
- Stockfish supplies scores and best lines.
- Each agent has a facts builder: the nine below, and the three optional reference agents of [ADR 14](0014-optional-reference-cards.md), whose facts come from the sources that record names. Every fact has an ID, such as `captures.3`, so that commentary can cite it.
- **Amended by [ADR 22](0022-describe-the-selected-piece.md):** a thirteenth facts builder describes one piece, the one the player selects. Its facts have IDs such as `piece.3`, and each has a kind.
- Stockfish runs with one thread and a fixed node limit, so the same position gives repeatable results.
- Facts appear in the panels without waiting for a model call.

| Group | Agent | Facts |
|---|---|---|
| MPT | Material | Piece counts, imbalance, bishop pair |
| MPT | Position | Space, pawn structure, open files, king safety |
| MPT | Time | Development, side to move, castling, mobility |
| CCA | Checks | Every legal check, with engine score |
| CCA | Captures | Every legal capture, with exchange result |
| CCA | Attacks | Attacked, undefended and overloaded pieces; threats |
| TPS | Tactics | Pins, forks, skewers, discoveries; the engine's line when it is a mate or one move stands out |
| TPS | Plans | Top engine lines, weak squares, piece activity |
| TPS | Strategies | Game phase, long-term imbalances, score trend |

## Consequences

- The board and facts are useful with no API key.
- Facts can be tested against known positions without a model.
- Some ideas in the ACE notes, such as initiative or harmony between pieces, have no exact calculation. The model may discuss them, but must cite the facts it relies on.
- The score trend needs the game's earlier moves. A position loaded from a FEN has no trend.

## Alternatives

- **python-chess only:** nothing extra to install, but no scores or best lines.
- **Model only:** simplest, but unreliable about the position.

# Pawn structures for the Tabiya card

**Status:** reviewed on 2026-12-17 and built into the app, in `backend/ace/reference/structures.py`. Change both together.

The Tabiya card ([ADR 14](adr/0014-optional-reference-cards.md)) shows these as facts, so a mistake here is taught as true. They were written from general chess knowledge and not checked against a book or database.

## How to read an entry

- Each structure is described with **White** as the side that has it. The app also recognises it with colours swapped, and turns the squares round.
- **Recognised when** is the exact test the app uses. Only the pawns named matter. Other pawns can be anywhere.
- **Can turn into** lists pawn moves or captures that lead to another structure. The app shows one only when that move is legal, now or if the other side passed.
- An exchange counts only if the capturing piece is worth no more than what it takes. A queen taking a defended pawn is not an exchange.

## The structures

### 1. Isolated queen's pawn

- **Recognised when:** White has a pawn on d4 and no pawns on the c- and e-files. Black has no d-pawn.
- **White:** use the extra space and open lines for active pieces. Put a knight on e5, attack on the kingside, and look for the d4–d5 break.
- **Black:** blockade on d5, exchange minor pieces, and head for an endgame, where the pawn is weak.
- **Can turn into:** d4–d5 and an exchange dissolves it into an open, symmetrical centre. A capture on c3 answered by bxc3 gives pawns on c3 and d4, and c3–c4 then makes hanging pawns.

### 2. Hanging pawns

- **Recognised when:** White has pawns on c4 and d4 and no pawns on the b- and e-files. Black has no c- or d-pawn.
- **White:** the pawns control the centre and give space. Keep them side by side and advance one only when it gains something concrete.
- **Black:** attack both pawns with pieces to provoke an advance, then blockade the square in front.
- **Can turn into:** d4–d5 makes a passed d-pawn or opens the centre. c4–c5 leaves d4 backward and gives Black the d5 square. An exchange on c4 or d4 leaves an isolated pawn.

### 3. Carlsbad

- **Recognised when:** White has pawns on d4 and e3 and no c-pawn. Black has pawns on c6 and d5 and no e-pawn.
- **White:** the minority attack, b2–b4–b5, to create a weak pawn on c6 or d5. The other plan is central: f2–f3 and e3–e4.
- **Black:** play on the kingside and the half-open e-file, with a knight on e4. Meet the minority attack with …b5 and a knight on c4, or with piece play against White's king.
- **Can turn into:** b5xc6 answered by …bxc6 leaves a backward pawn on c6. If Black takes on b5, the d5 pawn is isolated. e3–e4 answered by …dxe4 gives White an isolated queen's pawn.

### 4. Maroczy bind

- **Recognised when:** White has pawns on c4 and e4 and no d-pawn. Black has no c-pawn and still has d- and e-pawns that have not passed their third rank.
- **White:** hold the space, stop …b5 and …d5, and use the d5 square for a knight.
- **Black:** break with …b5 or …f5, exchange pieces to ease the cramp, and play on the dark squares.
- **Can turn into:** a knight exchanged on d5 changes it. Recapturing exd5 gives pressure on e7 down the e-file. Recapturing cxd5 opens the c-file.

### 5. Hedgehog

- **Recognised when:** Black has pawns on a6, b6, d6 and e6 and no c-pawn. White has pawns on c4 and e4 and no d-pawn. (Here Black is the side that has it.)
- **Black:** stay flexible behind the pawns and wait for the right moment to break with …b5 or …d5.
- **White:** keep the space, prevent both breaks, and press on d6. Advancing on the kingside is double-edged, because it loosens White's own position.
- **Can turn into:** a successful …d5 opens the centre and usually frees Black. …b5 undermines c4.

### 6. Scheveningen

- **Recognised when:** Black has pawns on d6 and e6 and no c-pawn. White has a pawn on e4 and no d-pawn. (Black is the side that has it.)
- **Black:** play on the queenside and the c-file with …a6 and …b5, and aim for the …d5 break.
- **White:** attack on the kingside with g2–g4 or f2–f4–f5, or break with e4–e5.
- **Can turn into:** …e5 gives the Najdorf structure below. …d5 answered by exd5 can leave Black with an isolated queen's pawn.

### 7. Najdorf with …e5

- **Recognised when:** Black has pawns on d6 and e5 and no c-pawn. White has a pawn on e4 and no d-pawn. (Black is the side that has it.)
- **Black:** the d6 pawn is backward and d5 is a hole, but Black gets space and active pieces. Aim for …d5, play …b5, and use the c-file.
- **White:** control d5 and try to keep a piece there. Exchange the pieces that defend d5.
- **Can turn into:** a piece exchanged on d5 and recaptured exd5 gives White a queenside majority and Black a kingside majority, which Black advances with …f5. A successful …d5 equalises.

### 8. King's Indian chain

- **Recognised when:** White has pawns on c4, d5 and e4. Black has pawns on d6 and e5.
- **White:** play on the queenside, where the pawns point. Prepare c4–c5 to attack the base of Black's chain on d6.
- **Black:** play on the kingside with …f5, and often …f4 and …g5 for a direct attack.
- **Can turn into:** c5xd6 opens the c-file. …f5 answered by exf5 gives Black a mobile pawn centre if Black recaptures with the g-pawn. …c6 challenges the head of the chain.

### 9. Benoni

- **Recognised when:** White has pawns on d5 and e4 and no c-pawn. Black has pawns on c5 and d6 and no e-pawn.
- **White:** use the central majority. Prepare e4–e5, often supported by f2–f4.
- **Black:** use the queenside majority with …b5, the half-open e-file, and the long dark diagonal.
- **Can turn into:** e4–e5 answered by …dxe5 leaves White a passed d-pawn.

### 10. French chain

- **Recognised when:** White has pawns on d4 and e5. Black has pawns on d5 and e6.
- **White:** more space on the kingside, so attack there, often with f2–f4–f5. Keep d4 defended.
- **Black:** attack the base of the chain with …c5, and the head with …f6. Black's light-squared bishop is hemmed in by its own pawns.
- **Can turn into:** …cxd4 answered by cxd4 fixes the centre. …f6 answered by exf6 leaves Black a backward pawn on e6 but an open f-file. dxc5 gives up the chain for piece play.

### 11. Stonewall

- **Recognised when:** White has pawns on c3, d4, e3 and f4.
- **White:** a firm grip on e5. Put a knight there and attack on the kingside. The dark-squared bishop is shut in and needs a route out.
- **Black:** use the e4 square, exchange White's good light-squared bishop, and play on the queenside. Preparing …f6 and …e5 challenges the centre.
- **Can turn into:** an exchange on d4 answered by exd4 opens the e-file for White. Answered by cxd4, the centre becomes symmetrical.

### 12. Slav and Caro-Kann

- **Recognised when:** Black has pawns on c6 and e6 and no d-pawn. White has a pawn on d4, and exactly one of the c- and e-pawns. (Black is the side that has it.)
- **Black:** solid and hard to attack, but a little short of space. Free the position with …c5 or …e5.
- **White:** use the space and the e5 square, and keep Black's freeing breaks under control. d4–d5 opens the game when White is better developed.
- **Can turn into:** …c5 answered by dxc5 gives a symmetrical structure. …c5 followed by …cxd4 can leave White an isolated queen's pawn. …e5 opens the centre.

## How the app's wording differs

- Bishops are named by their starting side, such as "queen's bishop", and squares are not called light or dark. Both would be wrong with colours swapped.
- Black's moves are written as squares, such as "the b-pawn to b5", not as "…b5".
- When a Hedgehog is found, the Scheveningen structure inside it isn't listed as well.

## Questions settled in the review

1. **Is each test right?** Some are loose on purpose. The Stonewall test, for example, ignores Black's pawns.
2. **Are any plans wrong or too confident?** The model will explain these as given.
3. **Is the list right?** Kept at twelve. Left out: the symmetrical open centre, the Closed Sicilian, the Ruy Lopez closed centre, the Grünfeld centre and the Catalan.
4. **Two matches at once:** a position can fit two entries, such as the hedgehog and the Maroczy bind. Both are shown.

# The rules of chess, for the bot's policy (ADR 19).
#
# The shape follows the chess specification in ../chess: how a piece moves is
# data (its rays), one rule says what attacks a square, and a move is legal if
# it leaves the mover's king unattacked. Nothing here recurses.
#
# A position is {"board", "turn", "castling", "ep"}. The board is 64 strings,
# a1 first and h8 last: a FEN letter, or "" for an empty square. "ep" is the
# square a pawn has just stepped over, or -1.
package ace.lib.chess

pieces := data.config.bot.pieces

castling := data.config.bot.castling

squares := numbers.range(0, 63)

other := {"w": "b", "b": "w"}

# Which way a side's pawns go, and the rank its pieces start on.
forward := {"w": 1, "b": -1}

home := {"w": 0, "b": 7}

owner := {
	"P": "w", "N": "w", "B": "w", "R": "w", "Q": "w", "K": "w",
	"p": "b", "n": "b", "b": "b", "r": "b", "q": "b", "k": "b",
}

kind := {
	"P": "p", "N": "n", "B": "b", "R": "r", "Q": "q", "K": "k",
	"p": "p", "n": "n", "b": "b", "r": "r", "q": "q", "k": "k",
}

letter := {
	"w": {"p": "P", "n": "N", "b": "B", "r": "R", "q": "Q", "k": "K"},
	"b": {"p": "p", "n": "n", "b": "b", "r": "r", "q": "q", "k": "k"},
}

names := [
	"a1", "b1", "c1", "d1", "e1", "f1", "g1", "h1",
	"a2", "b2", "c2", "d2", "e2", "f2", "g2", "h2",
	"a3", "b3", "c3", "d3", "e3", "f3", "g3", "h3",
	"a4", "b4", "c4", "d4", "e4", "f4", "g4", "h4",
	"a5", "b5", "c5", "d5", "e5", "f5", "g5", "h5",
	"a6", "b6", "c6", "d6", "e6", "f6", "g6", "h6",
	"a7", "b7", "c7", "d7", "e7", "f7", "g7", "h7",
	"a8", "b8", "c8", "d8", "e8", "f8", "g8", "h8",
]

file(sq) := sq % 8

rank(sq) := (sq - (sq % 8)) / 8

# A side's rays for each kind of piece. The data is written for White; Black's
# are the same rays turned round. "back" is the ray seen from its far end.
# These tables are whole values, so each is worked out once in a decision.
rays := {colour: {k: turned(piece.rays, way) | some k, piece in pieces} | some colour, way in forward}

turned(listed, way) := [ray |
	some r in listed
	ray := {
		"df": r.dir[0],
		"dr": r.dir[1] * way,
		"bdf": 0 - r.dir[0],
		"bdr": 0 - (r.dir[1] * way),
		"range": r.range,
		"mode": r.mode,
	}
]

directions := {d |
	some colour, _ in forward
	some k, _ in pieces
	some ray in rays[colour][k]
	some d in [[ray.df, ray.dr, ray.range], [ray.bdf, ray.bdr, ray.range]]
}

# The squares along a ray from a square, nearest first, as far as the board goes.
paths := {[sq, d[0], d[1], d[2]]: along(sq, d) | some sq in squares; some d in directions}

along(sq, d) := [s |
	some step in numbers.range(1, d[2])
	f := file(sq) + (d[0] * step)
	r := rank(sq) + (d[1] * step)
	f >= 0
	f <= 7
	r >= 0
	r <= 7
	s := (r * 8) + f
]

# The squares a ray reaches on this board: up to and including the first piece.
reach(board, sq, df, dr, range) := array.slice(path, 0, stop(board, path) + 1) if {
	path := paths[[sq, df, dr, range]]
}

stop(board, path) := min(blocked) if {
	blocked := [i | some i, s in path; board[s] != ""]
	count(blocked) > 0
}

stop(board, path) := count(path) if {
	every s in path {
		board[s] == ""
	}
}

# The one definition of attack: the kinds of piece of one side that attack a
# square. Each is found by looking back along its ray from the square. A piece
# that is pinned still attacks.
attackers(board, sq, by) := [k |
	some k, _ in pieces
	some ray in rays[by][k]
	ray.mode != "move"
	seen := reach(board, sq, ray.bdf, ray.bdr, ray.range)
	n := count(seen)
	n > 0
	board[seen[n - 1]] == letter[by][k]
]

attacked(board, sq, by) if count(attackers(board, sq, by)) > 0

royal := {colour: letter[colour][k] |
	some colour, _ in forward
	some k, piece in pieces
	piece.royal == true
}

king_square(board, colour) := sq if {
	some sq in squares
	board[sq] == royal[colour]
}

# Moves, before asking whether the mover's king is safe. Each move says what
# it changes on the board.

lands(pos, to, mode) if {
	pos.board[to] == ""
	mode != "capture"
}

lands(pos, to, mode) if {
	owner[pos.board[to]] == other[pos.turn]
	mode != "move"
}

# What stands on the square after the move: the piece, or what it promotes to.
placed(colour, k, to) := [{"letter": letter[colour][p], "promotion": p} | some p in becomes] if {
	becomes := pieces[k].promotes
	rank(to) == home[other[colour]]
} else := [{"letter": letter[colour][k], "promotion": ""}]

ray_moves(pos) := [move |
	some from in squares
	piece := pos.board[from]
	owner[piece] == pos.turn
	k := kind[piece]
	some ray in rays[pos.turn][k]
	some to in reach(pos.board, from, ray.df, ray.dr, ray.range)
	lands(pos, to, ray.mode)
	some put in placed(pos.turn, k, to)
	move := {
		"from": from,
		"to": to,
		"piece": k,
		"captured": object.get(kind, pos.board[to], ""),
		"promotion": put.promotion,
		"special": "",
		"ep": -1,
		"changes": {from: "", to: put.letter},
	}
]

double_steps(pos) := [move |
	some k, piece in pieces
	piece.double == true
	way := forward[pos.turn]
	some from in squares
	pos.board[from] == letter[pos.turn][k]
	rank(from) == home[pos.turn] + way
	over := from + (8 * way)
	to := over + (8 * way)
	pos.board[over] == ""
	pos.board[to] == ""
	move := {
		"from": from,
		"to": to,
		"piece": k,
		"captured": "",
		"promotion": "",
		"special": "double",
		"ep": over,
		"changes": {from: "", to: pos.board[from]},
	}
]

en_passants(pos) := [move |
	pos.ep >= 0
	pos.board[pos.ep] == ""
	some k, piece in pieces
	piece.double == true
	some from in squares
	pos.board[from] == letter[pos.turn][k]
	some ray in rays[pos.turn][k]
	ray.mode == "capture"
	paths[[from, ray.df, ray.dr, ray.range]] == [pos.ep]
	taken := pos.ep - (8 * forward[pos.turn])
	move := {
		"from": from,
		"to": pos.ep,
		"piece": k,
		"captured": kind[pos.board[taken]],
		"promotion": "",
		"special": "ep",
		"ep": -1,
		"changes": {from: "", pos.ep: pos.board[from], taken: ""},
	}
]

castles(pos) := [move |
	some right in pos.castling
	c := castling[right]
	c.colour == pos.turn
	pos.board[c.king] == letter[pos.turn].k
	pos.board[c.rook] == letter[pos.turn].r
	every s in c.empty {
		pos.board[s] == ""
	}
	every s in c.safe {
		not attacked(pos.board, s, other[pos.turn])
	}
	move := {
		"from": c.king,
		"to": c.king_to,
		"piece": "k",
		"captured": "",
		"promotion": "",
		"special": "castle",
		"ep": -1,
		"changes": {
			c.king: "",
			c.rook: "",
			c.king_to: pos.board[c.king],
			c.rook_to: pos.board[c.rook],
		},
	}
]

pseudo(pos) := array.concat(
	array.concat(ray_moves(pos), double_steps(pos)),
	array.concat(en_passants(pos), castles(pos)),
)

# A castling right is lost when its king or rook moves, or its rook is taken.
keeps(move, right) if {
	c := castling[right]
	not move.changes[c.king]
	not move.changes[c.rook]
}

after(pos, move) := {
	"board": [cell | some s in squares; cell := object.get(move.changes, s, pos.board[s])],
	"turn": other[pos.turn],
	"castling": [right | some right in pos.castling; keeps(move, right)],
	"ep": move.ep,
}

# Legal: the moves that leave the mover's own king unattacked. Each comes with
# the position it leads to.
legal(pos) := [{"move": move, "after": next} |
	some move in pseudo(pos)
	next := after(pos, move)
	not attacked(next.board, king_square(next.board, pos.turn), next.turn)
]

uci(move) := concat("", [names[move.from], names[move.to], move.promotion])

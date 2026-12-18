# The bot opponent (ADR 19).
#
#   pre     may this opponent play, at this level, with these facts?
#   choose  the rules bot and the search bot: which legal moves are best?
#   post    may this move be played?
#
# "choose" is given the position and finds the legal moves itself. "post" is
# given python-chess's list of them, which "choose" never sees.
package ace.agents.bot

import data.ace.lib.chess
import data.ace.lib.common

bot := data.config.bot

# Before the move

default pre_allow := false

pre_allow if {
	level_allowed
	no_tools
	model_ready
}

pre := {"allow": pre_allow, "reasons": pre_reasons}

level_allowed if input.level in bot.opponents[input.opponent].levels

no_tools if count(input.tools) == 0

# Only the model opponent has a provider, a model and facts.
model_ready if input.opponent != "model"

model_ready if {
	common.model_allowed
	only_known_topics
}

only_known_topics if {
	count(input.fact_ids) > 0
	every id in input.fact_ids {
		some topic in bot.topics
		common.owns(topic, id)
	}
}

pre_reasons contains "This opponent or level is not allowed." if not level_allowed

pre_reasons contains "The bot was given a tool. It may use none." if not no_tools

pre_reasons contains "This provider or model is not allowed." if {
	input.opponent == "model"
	not common.model_allowed
}

pre_reasons contains "The bot was given facts from an unknown topic." if {
	input.opponent == "model"
	not only_known_topics
}

# Choosing a move

mover := input.position.turn

them := chess.other[mover]

options := chess.legal(input.position)

choose := {"moves": scored, "best": best}

scored := [{"uci": chess.uci(option.move), "total": sum([p | some _, p in found]), "why": found} |
	some option in options
	found := counted(option)
]

best := [move.uci |
	top := max([move.total | some move in scored])
	some move in scored
	move.total == top
]

# What a move does, and the points for each. Zero points are left out.
counted(option) := {name: points |
	some name, points in {
		"mate": mate(option),
		"material": material(option),
		"capture": capture(option),
		"hang": hang(option),
		"save": save(option),
		"promote": promote(option),
		"check": check(option),
		"castle": castle(option),
		"develop": develop(option),
		"centre": centre(option),
	}
	points != 0
}

gives_check(option) if {
	board := option.after.board
	chess.attacked(board, chess.king_square(board, them), mover)
}

# Mate in one: check, and the other side has no legal move.
mates(option) if {
	gives_check(option)
	count(chess.legal(option.after)) == 0
}

mate(option) := bot.weights.mate if {
	mates(option)
} else := bot.weights.mate if {
	input.search[chess.uci(option.move)].mate == "wins"
} else := 0 - bot.weights.mate if {
	input.search[chess.uci(option.move)].mate == "loses"
} else := 0

check(option) := bot.weights.check if {
	gives_check(option)
	not mates(option)
} else := 0

# What the search found: the material won or lost, in pawns, with best play.
material(option) := bot.weights.material * input.search[chess.uci(option.move)].material if {
	true
} else := 0

capture(option) := bot.weights.capture * bot.values[option.move.captured] if {
	true
} else := 0

# The piece that moved, and what it is worth where it lands.
landed(option) := option.move.promotion if {
	option.move.promotion != ""
} else := option.move.piece

# What a piece stands to lose on a square: all of it if nothing defends it,
# or the difference if something cheaper attacks it.
at_risk(board, sq, worth, colour) := worth if {
	chess.attacked(board, sq, chess.other[colour])
	not chess.attacked(board, sq, colour)
} else := worth - cheapest if {
	cheapest := min([bot.values[k] | some k in chess.attackers(board, sq, chess.other[colour])])
	cheapest < worth
} else := 0

hang(option) := bot.weights.hang * at_risk(option.after.board, option.move.to, bot.values[landed(option)], mover) if {
	true
} else := 0

# It moves a piece that stood to be lost to where it does not.
save(option) := bot.weights.save * was if {
	was := at_risk(input.position.board, option.move.from, bot.values[option.move.piece], mover)
	was > 0
	at_risk(option.after.board, option.move.to, bot.values[landed(option)], mover) == 0
} else := 0

promote(option) := bot.weights.promote * (bot.values[option.move.promotion] - bot.values[option.move.piece]) if {
	true
} else := 0

castle(option) := bot.weights.castle if {
	option.move.special == "castle"
} else := 0

develop(option) := bot.weights.develop if {
	option.move.piece in bot.develops
	chess.rank(option.move.from) == chess.home[mover]
	chess.rank(option.move.to) != chess.home[mover]
} else := 0

centre(option) := bot.weights.centre if {
	option.move.to in bot.centre
} else := 0

# After the move

default post_allow := false

post_allow if {
	move_legal
	move_chosen
	reason_short
	reason_cited
}

post := {"allow": post_allow, "reasons": post_reasons}

move_legal if input.move in input.legal

# The rules bot and the search bot play only what "choose" named.
move_chosen if not input.opponent in {"rules", "search"}

move_chosen if input.move in input.named

reason_short if count(input.reason) <= data.config.limits.bot_reason_characters

reason_cited if {
	every id in input.facts {
		id in input.fact_ids
	}
}

post_reasons contains reason if {
	not move_legal
	reason := concat("", ["The move is not legal here: ", input.move, "."])
}

post_reasons contains "The move is not one the policy chose." if not move_chosen

post_reasons contains "The reason is longer than allowed." if not reason_short

post_reasons contains "The reason relies on a fact the bot was not given." if not reason_cited

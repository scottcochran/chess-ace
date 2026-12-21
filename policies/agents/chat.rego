# The chat agent sees every topic's facts, and facts about the question itself.
# It may look up one line with Stockfish, and draw on the board.
package ace.agents.chat

import data.ace.lib.common

topics := {
	"material", "position", "time",
	"checks", "captures", "attacks",
	"tactics", "plans", "strategies",
	"opening", "tabiya", "endgame",
	"piece", "question", "board",
}

default pre_allow := false

pre_allow if {
	common.model_allowed
	only_known_topics
	common.only_own_tools("chat")
}

pre := {"allow": pre_allow, "reasons": pre_reasons}

only_known_topics if {
	count(input.fact_ids) > 0
	every id in input.fact_ids {
		some topic in topics
		common.owns(topic, id)
	}
}

pre_reasons contains "This provider or model is not allowed." if not common.model_allowed

pre_reasons contains "The agent was given facts from an unknown topic." if not only_known_topics

pre_reasons contains "The agent was given a tool it may not use." if not common.only_own_tools("chat")

default post_allow := false

post_allow if {
	moves_known
	within_limits
	within_lookups
}

post := {"allow": post_allow, "reasons": post_reasons}

moves_known if {
	every move in input.reply.moves {
		move.known == true
	}
}

within_limits if {
	count(input.reply.text) > 0
	count(input.reply.text) <= data.config.limits.reply_characters
}

within_lookups if {
	input.reply.lookups >= 0
	input.reply.lookups <= data.config.limits.lookups
}

post_reasons contains reason if {
	some move in input.reply.moves
	not common.is_true(move, "known")
	reason := concat("", ["It mentions a move that is not possible here: ", move.text, "."])
}

post_reasons contains "It is empty or longer than allowed." if not within_limits

post_reasons contains "It looked up more lines than allowed." if not within_lookups

# The drawing in a reply. If it is denied, the reply's text still shows.

default marks_allow := false

marks_allow if {
	every mark in input.marks {
		mark.valid == true
		mark.known == true
	}
	few_marks
}

marks := {"allow": marks_allow, "reasons": marks_reasons}

few_marks if count(input.marks) <= data.config.limits.marks

marks_reasons contains reason if {
	some mark in input.marks
	not common.is_true(mark, "valid")
	reason := concat("", ["It marks something that is not a square: ", mark.text, "."])
}

marks_reasons contains reason if {
	some mark in input.marks
	common.is_true(mark, "valid")
	not common.is_true(mark, "known")
	reason := concat("", ["It draws an arrow that is not possible here: ", mark.text, "."])
}

marks_reasons contains "It draws more than allowed." if not few_marks

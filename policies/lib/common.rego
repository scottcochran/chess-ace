# Checks shared by the agents' policies.
#
# Each check states what must be true. A missing input field makes a check
# undefined, so the policy that needs it denies.
package ace.lib.common

# Before the call

# A provider must also be one that the mode offers. A hosted copy offers
# fewer than the local app: no model on the server's own machine, and no
# address a user gives (ADR 21). An input that states no mode, or one that
# the config does not define, is denied.
model_allowed if {
	some model in data.config.providers[input.provider].models
	model in {"*", input.model}
	input.provider in data.config.modes[input.mode].providers
}

only_own_facts(agent) if {
	count(input.fact_ids) > 0
	every id in input.fact_ids {
		owns(agent, id)
	}
}

only_own_tools(agent) if {
	every tool in input.tools {
		tool in data.config.tools[agent]
	}
}

pre_reasons(agent) := union({
	{"This provider or model is not allowed." | not model_allowed},
	{"The agent was given facts from another topic." | not only_own_facts(agent)},
	{"The agent was given a tool it may not use." | not only_own_tools(agent)},
})

# After the call

lines_legal if {
	every line in input.section.lines {
		line.legal == true
	}
}

moves_known if {
	every move in input.section.moves {
		move.known == true
	}
}

points_cited(agent) if {
	every point in input.section.points {
		count(point.facts) > 0
		every id in point.facts {
			owns(agent, id)
			id in input.fact_ids
		}
	}
}

within_limits if {
	limits := data.config.limits
	count(input.section.summary) <= limits.summary_characters
	count(input.section.points) <= limits.points
	every point in input.section.points {
		count(point.text) <= limits.point_characters
	}
	count(input.section.lines) <= limits.lines
	every line in input.section.lines {
		line.length <= limits.line_moves
	}
	count(input.section.squares) <= limits.squares
}

# One reason for each limit that is passed, with the size found and the size
# allowed. A part that is missing or of the wrong kind gives no reason here.
limit_reasons := reasons if {
	limits := data.config.limits
	reasons := union({
		{over("The summary has", size, "characters", limits.summary_characters) |
			size := count(input.section.summary)
			size > limits.summary_characters
		},
		{over("It makes", size, "points", limits.points) |
			size := count(input.section.points)
			size > limits.points
		},
		{over("A point has", size, "characters", limits.point_characters) |
			some point in input.section.points
			size := count(point.text)
			size > limits.point_characters
		},
		{over("It gives", size, "lines", limits.lines) |
			size := count(input.section.lines)
			size > limits.lines
		},
		{over("A line has", line.length, "moves", limits.line_moves) |
			some line in input.section.lines
			line.length > limits.line_moves
		},
		{over("It highlights", size, "squares", limits.squares) |
			size := count(input.section.squares)
			size > limits.squares
		},
	})
}

over(start, size, unit, limit) := concat("", [
	start, " ", format_int(size, 10), " ", unit,
	", and the limit is ", format_int(limit, 10), ".",
])

# For the reference agents: an opening may be named only if the facts name it.
openings_known if {
	every opening in input.section.openings {
		opening.known == true
	}
}

opening_reasons := {reason |
	some opening in input.section.openings
	not is_true(opening, "known")
	reason := concat("", ["It names an opening that the facts do not: ", opening.text, "."])
}

# What every agent's commentary must satisfy.
sound(agent) if {
	lines_legal
	moves_known
	points_cited(agent)
	within_limits
}

post_reasons(agent) := union({
	{reason |
		some line in input.section.lines
		not is_true(line, "legal")
		reason := concat("", ["It cites a line that cannot be played here: ", line.text, "."])
	},
	{reason |
		some move in input.section.moves
		not is_true(move, "known")
		reason := concat("", ["It mentions a move that is not possible here: ", move.text, "."])
	},
	{"It makes a point without citing this panel's own facts." | not points_cited(agent)},
	limit_reasons,
	{"Its length could not be checked." | not within_limits; count(limit_reasons) == 0},
})

owns(agent, id) if startswith(id, concat("", [agent, "."]))

is_true(item, field) if item[field] == true

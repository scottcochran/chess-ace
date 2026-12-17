# Lines in this panel must start with a capture.
package ace.agents.captures

import data.ace.lib.common

default pre_allow := false

pre_allow if {
	common.model_allowed
	common.only_own_facts("captures")
	common.only_own_tools("captures")
}

pre := {"allow": pre_allow, "reasons": common.pre_reasons("captures")}

default post_allow := false

post_allow if {
	common.sound("captures")
	starts_with_captures
}

post := {"allow": post_allow, "reasons": common.post_reasons("captures") | topic_reasons}

starts_with_captures if {
	every line in input.section.lines {
		line.starts_with_capture == true
	}
}

topic_reasons contains "It shows a line that does not start with a capture." if not starts_with_captures

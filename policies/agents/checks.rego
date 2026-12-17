# Lines in this panel must start with a check.
package ace.agents.checks

import data.ace.lib.common

default pre_allow := false

pre_allow if {
	common.model_allowed
	common.only_own_facts("checks")
	common.only_own_tools("checks")
}

pre := {"allow": pre_allow, "reasons": common.pre_reasons("checks")}

default post_allow := false

post_allow if {
	common.sound("checks")
	starts_with_checks
}

post := {"allow": post_allow, "reasons": common.post_reasons("checks") | topic_reasons}

starts_with_checks if {
	every line in input.section.lines {
		line.starts_with_check == true
	}
}

topic_reasons contains "It shows a line that does not start with a check." if not starts_with_checks

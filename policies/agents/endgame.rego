package ace.agents.endgame

import data.ace.lib.common

default pre_allow := false

pre_allow if {
	common.model_allowed
	common.only_own_facts("endgame")
	common.only_own_tools("endgame")
}

pre := {"allow": pre_allow, "reasons": common.pre_reasons("endgame")}

default post_allow := false

post_allow if {
	common.sound("endgame")
	common.openings_known
}

post := {"allow": post_allow, "reasons": common.post_reasons("endgame") | common.opening_reasons}

package ace.agents.position

import data.ace.lib.common

default pre_allow := false

pre_allow if {
	common.model_allowed
	common.only_own_facts("position")
	common.only_own_tools("position")
}

pre := {"allow": pre_allow, "reasons": common.pre_reasons("position")}

default post_allow := false

post_allow if {
	common.sound("position")
}

post := {"allow": post_allow, "reasons": common.post_reasons("position")}

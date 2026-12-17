package ace.agents.tactics

import data.ace.lib.common

default pre_allow := false

pre_allow if {
	common.model_allowed
	common.only_own_facts("tactics")
	common.only_own_tools("tactics")
}

pre := {"allow": pre_allow, "reasons": common.pre_reasons("tactics")}

default post_allow := false

post_allow if {
	common.sound("tactics")
}

post := {"allow": post_allow, "reasons": common.post_reasons("tactics")}

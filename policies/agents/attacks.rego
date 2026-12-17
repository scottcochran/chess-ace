package ace.agents.attacks

import data.ace.lib.common

default pre_allow := false

pre_allow if {
	common.model_allowed
	common.only_own_facts("attacks")
	common.only_own_tools("attacks")
}

pre := {"allow": pre_allow, "reasons": common.pre_reasons("attacks")}

default post_allow := false

post_allow if {
	common.sound("attacks")
}

post := {"allow": post_allow, "reasons": common.post_reasons("attacks")}

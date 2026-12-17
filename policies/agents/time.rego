package ace.agents.time

import data.ace.lib.common

default pre_allow := false

pre_allow if {
	common.model_allowed
	common.only_own_facts("time")
	common.only_own_tools("time")
}

pre := {"allow": pre_allow, "reasons": common.pre_reasons("time")}

default post_allow := false

post_allow if {
	common.sound("time")
}

post := {"allow": post_allow, "reasons": common.post_reasons("time")}

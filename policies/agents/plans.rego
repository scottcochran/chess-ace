package ace.agents.plans

import data.ace.lib.common

default pre_allow := false

pre_allow if {
	common.model_allowed
	common.only_own_facts("plans")
	common.only_own_tools("plans")
}

pre := {"allow": pre_allow, "reasons": common.pre_reasons("plans")}

default post_allow := false

post_allow if {
	common.sound("plans")
}

post := {"allow": post_allow, "reasons": common.post_reasons("plans")}

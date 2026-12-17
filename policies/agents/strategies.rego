package ace.agents.strategies

import data.ace.lib.common

default pre_allow := false

pre_allow if {
	common.model_allowed
	common.only_own_facts("strategies")
	common.only_own_tools("strategies")
}

pre := {"allow": pre_allow, "reasons": common.pre_reasons("strategies")}

default post_allow := false

post_allow if {
	common.sound("strategies")
}

post := {"allow": post_allow, "reasons": common.post_reasons("strategies")}

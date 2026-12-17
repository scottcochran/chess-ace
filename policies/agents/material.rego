package ace.agents.material

import data.ace.lib.common

default pre_allow := false

pre_allow if {
	common.model_allowed
	common.only_own_facts("material")
	common.only_own_tools("material")
}

pre := {"allow": pre_allow, "reasons": common.pre_reasons("material")}

default post_allow := false

post_allow if {
	common.sound("material")
}

post := {"allow": post_allow, "reasons": common.post_reasons("material")}

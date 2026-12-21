package ace.agents.piece

import data.ace.lib.common

default pre_allow := false

pre_allow if {
	common.model_allowed
	common.only_own_facts("piece")
	common.only_own_tools("piece")
}

pre := {"allow": pre_allow, "reasons": common.pre_reasons("piece")}

default post_allow := false

post_allow if {
	common.sound("piece")
}

post := {"allow": post_allow, "reasons": common.post_reasons("piece")}

package ace.agents.opening

import data.ace.lib.common

default pre_allow := false

pre_allow if {
	common.model_allowed
	common.only_own_facts("opening")
	common.only_own_tools("opening")
}

pre := {"allow": pre_allow, "reasons": common.pre_reasons("opening")}

default post_allow := false

post_allow if {
	common.sound("opening")
	common.openings_known
}

post := {"allow": post_allow, "reasons": common.post_reasons("opening") | common.opening_reasons}

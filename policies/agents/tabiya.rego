package ace.agents.tabiya

import data.ace.lib.common

default pre_allow := false

pre_allow if {
	common.model_allowed
	common.only_own_facts("tabiya")
	common.only_own_tools("tabiya")
}

pre := {"allow": pre_allow, "reasons": common.pre_reasons("tabiya")}

default post_allow := false

post_allow if {
	common.sound("tabiya")
	common.openings_known
}

post := {"allow": post_allow, "reasons": common.post_reasons("tabiya") | common.opening_reasons}

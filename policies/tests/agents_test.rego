# Runs the cases in cases/. The backend's tests run the same cases
# through the Wasm bundle.
package ace.tests

agents := {
	"material", "position", "time",
	"checks", "captures", "attacks",
	"tactics", "plans", "strategies",
	"opening", "tabiya", "endgame",
	"piece",
}

# Each run is one agent with one case. AGENT stands for the agent's name.
runs contains {"agent": agent, "case": case, "request": request} if {
	some agent in agents
	some case in data.cases.every_agent
	request := json.unmarshal(replace(json.marshal(case.input), "AGENT", agent))
}

runs contains {"agent": case.agent, "case": case, "request": case.input} if {
	some case in data.cases.one_agent
}

runs contains {"agent": case.agent, "case": case, "request": case.input} if {
	some case in data.cases.chat
}

runs contains {"agent": case.agent, "case": case, "request": case.input} if {
	some case in data.cases.bot
	case.check != "choose"
}

passes(run) if {
	found := decision(run.agent, run.case.check) with input as run.request
	as_expected(found, run.case)
}

decision(agent, "pre") := data.ace.agents[agent].pre

decision(agent, "post") := data.ace.agents[agent].post

decision(agent, "marks") := data.ace.agents[agent].marks

as_expected(found, case) if {
	case.allow
	found.allow == true
	count(found.reasons) == 0
}

as_expected(found, case) if {
	not case.allow
	found.allow == false
	reason_given(found, case)
}

reason_given(_, case) if case.reason == null

reason_given(found, case) if {
	some reason in found.reasons
	contains(reason, case.reason)
}

test_every_case_passes if {
	failed := {sprintf("%s: %s", [run.agent, run.case.name]) | some run in runs; not passes(run)}
	print("failed:", failed)
	count(failed) == 0
}

test_every_agent_is_covered if {
	{agent | some agent, _ in data.ace.agents} == agents | {"chat", "bot"}
	shared := count(agents) * count(data.cases.every_agent)
	judged := {case | some case in data.cases.bot; case.check != "choose"}
	count(runs) == ((shared + count(data.cases.one_agent)) + count(data.cases.chat)) + count(judged)
}

# The bot's policy also chooses. A case names the moves it must call best,
# or null where the backend's tests say what to expect.
test_the_bot_chooses_as_expected if {
	failed := {case.name |
		some case in data.cases.bot
		case.check == "choose"
		case.best != null
		found := data.ace.agents.bot.choose with input as case.input
		sort(found.best) != sort(case.best)
	}
	print("failed:", failed)
	count(failed) == 0
}

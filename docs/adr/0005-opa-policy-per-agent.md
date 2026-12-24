# 5. Give every agent its own OPA policy, bundled and evaluated as Wasm

- **Status:** Accepted (2026-12-17)
- **Date:** 2026-12-17

## Context

Each agent needs explicit rules about what it may use and what it may say. Keeping them outside the prompts and Python code makes them testable and easy to review.

## Decision

Write one Rego package per agent and a shared library. There are fifteen: the nine checklist agents, the three optional reference agents of [ADR 14](0014-optional-reference-cards.md), the selected piece's agent of [ADR 22](0022-describe-the-selected-piece.md), chat, and the bot opponent of [ADR 19](0019-bot-opponent.md). Compile them into a single OPA bundle containing a Wasm module, and evaluate it inside the backend. No OPA server runs.

### Checks

Each policy makes a decision at two points.

| Check | Question |
|---|---|
| Before the call | Is this provider and model allowed? |
| Before the call | Are the agent's facts and tools limited to its own? |
| After the call | Does every cited line of moves play legally from this position? |
| After the call | Is every move named in the text legal here, or stated by a fact? |
| After the call | Does each key point cite one of this agent's fact IDs? |
| After the call | Is the text within its length limits? |
| After the call, Checks and Captures only | Does every cited line start with a check, or with a capture? |
| After the call, Opening, Tabiya and Endgame only | Is every opening named in the text also named in the facts? |

- Python works out the inputs, such as whether a line is legal. Rego makes the decision.
- Each decision returns `allow` and a list of reasons.
- **Deny by default.** Only an explicit `allow: true` lets a call or its output through. A missing decision, an error or exceeding the execution limit counts as a denial.
- Rules state what must be true to allow something. A rule such as "allow if nothing is denied" could pass when an input field is missing.
- Chat may see every topic's facts and does not cite fact IDs. It may use one tool, `analyze_line`, once per question. A move it names must be legal now or in the line it looked up, or be stated by a fact or by an earlier checked reply about the same position.

### Packaging

```text
policies/
  lib/common.rego             shared checks
  lib/chess.rego              the rules of chess, for the bot (ADR 19)
  agents/captures.rego        package ace.agents.captures
  agents/...                  twelve more agents, plus chat and the bot
  config/data.json            allowed providers and models, the providers each mode offers, length limits, the bot's weights and rays
  cases/agents.json           allow and deny cases, shared by both test runs
  cases/chat.json             the same for chat
  cases/bot.json              the same for the bot, and the moves it must choose
  tests/agents_test.rego      runs the cases with OPA
```

- `opa build` compiles the folder into one `bundle.tar.gz` holding `policy.wasm`, `data.json`, the Rego source and a manifest. The `cases` and `tests` folders are left out.
- `uv run ace-policies` checks and tests the policies, then builds the bundle. It stops if a test fails.
- Each agent has two entrypoints, `pre` and `post`. Chat has a third, `marks`, for its drawings ([ADR 10](0010-marks-shared-with-chat.md)), and the bot has a third, `choose`, which names the best moves ([ADR 19](0019-bot-opponent.md)). So the bundle has 32: thirteen agents with two each, chat's three and the bot's three.
- The build sets the bundle's revision to a hash of the policy and data files. That revision is the policy version in the [cache key](0006-analysis-trigger-and-cache.md).
- The bundle is a build output and is not committed to git.

```bash
opa build -t wasm \
  -e ace/agents/captures/pre -e ace/agents/captures/post \
  --ignore cases --ignore tests --revision "$POLICY_HASH" \
  -o build/bundle.tar.gz policies
```

The real build script lists all 32 entrypoints. There were 21 before [ADR 14](0014-optional-reference-cards.md) added three agents, 27 before [ADR 19](0019-bot-opponent.md) added the bot, and 30 before [ADR 22](0022-describe-the-selected-piece.md) added the selected piece.

### Evaluation

- The backend loads the bundle at startup with the `wasmtime` Python package and a small adapter for OPA's Wasm interface.
- Loading fails if an entrypoint is missing, or if the module needs a built-in function the adapter doesn't supply.
- In development, startup also compares the revision with the source files and reports an out-of-date bundle.
- Each evaluation has an execution limit, and access to a Wasm instance is serialized because instances are not safe to share between threads.

**Amended by [ADR 21](0021-multi-user-cloud-deployment.md):** every check before a call is told the mode, `local` or `hosted`. `config/data.json` lists the providers each mode offers, and a provider outside the mode's list is denied. An input with no mode is denied.

**Amended by [ADR 24](0024-check-what-chat-says.md):** chat's check after the call also asks whether what the reply claims is so. Python reads claims from the prose and the marks of a hidden line of working, and works out whether each is true. The policy allows the reply only if every claim and every mark holds, the working has no more than 12 marks, and no sentence about an attack, a defence, a pin or a hanging piece is left unbacked. A chat reply that fails is asked for once more. A denied panel still has no retry.

## Consequences

- An agent denied before the call is left out of its group's prompt.
- A panel denied after the call shows its facts and the reason. There is no automatic retry.
- If the bundle is missing or fails to load, AI text is blocked while the board and facts keep working.
- There is no policy server to start, monitor or secure. OPA is needed only to build and test policies.
- Changing a policy, an allowed model or a length limit means rebuilding the bundle and restarting the backend.
- Some Rego built-ins are not compiled into Wasm. `sprintf` is one, so policies use `concat` for messages. The load check catches others.
- The project maintains the adapter. The existing `opa-wasm` Python package was last released in 2022 and depends on the older `wasmer` runtime.
- `opa test` uses OPA's own evaluator rather than Wasm, so the backend's tests run the same cases through the built bundle.
- A denial is cached with its reasons, so returning to the position does not pay for the same reply again. **Refresh** asks for a new one.
- A square such as "e4" in the text could be a move or a place, so the check on moves in the text skips it.
- Where a provider supports schemas, each section's schema allows only its own agent's fact IDs. The policies still check, because not every model enforces schemas.
- These checks catch illegal moves and uncited claims. They cannot prove that the advice is good.

## Alternatives

- **Local OPA server:** no adapter to maintain, but a separate process to start, monitor and secure.
- **One shared policy:** less code, but agents could not have different rules.
- **Checks in Python only:** nothing extra to run, but rules would be mixed with application code.

## Trial result

A small bundle with one agent policy was built with OPA 1.10.1 and evaluated from Python 3.13 with `wasmtime` 51.0.0. It allowed the valid case and denied an illegal line, another agent's fact ID, text over the limit and an empty input. It loaded in about 20 ms, and each evaluation took about 0.1 ms.

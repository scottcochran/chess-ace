# 3. Run nine agents in three grouped model calls

- **Status:** Accepted (2026-12-17). [ADR 14](0014-optional-reference-cards.md) adds three optional agents and a fourth grouped call. [ADR 22](0022-describe-the-selected-piece.md) adds an agent for the selected piece and a fifth call, made only on request
- **Date:** 2026-12-17

## Context

Each of the nine ACE subcategories needs its own analysis and policy. Nine model calls per position would be slower, cost more and use up free plans quickly.

## Decision

Build one LangGraph graph for analysis and one for chat.

```text
facts -> 9 pre-checks -> MPT call -> 9 post-checks -> panels
                      -> CCA call ->
                      -> TPS call ->
```

- An agent is a facts builder, a prompt section, an output schema and a policy.
- Agents that pass their pre-check are combined into one call per group. The calls run in parallel, except with a model on this computer, where they run one at a time so that it doesn't run out of memory.
- The reply is one JSON object with a section per agent. Each section has a summary, key points with fact IDs, cited lines of moves, and squares or arrows to highlight.
- The backend validates each section separately, so one bad section does not discard the other two.
- Prompts draw on the matching parts of the [ACE notes](../Assess%20Calculate%20Evaluate%28ACE%29.md).
- Refresh works per group.
- The optional Reference group of [ADR 14](0014-optional-reference-cards.md) is a fourth call of the same kind, with three more agents. It is made only while one of its cards is shown and has something to explain.
- The Piece group of [ADR 22](0022-describe-the-selected-piece.md) is a fifth call, with one agent. It is made only when the player asks for it, about the one piece they selected.

**Chat** is a separate agent, with its own graph and policy. It sees the current position, its facts and any finished panels. It has one read-only tool, `analyze_line`, which plays out a line and returns the engine's view. It may use the tool once per question. Its replies are checked before display, so they arrive whole.

```text
facts -> pre-check -> ask -> (analyze_line -> answer) -> post-check -> reply
```

- Chat also sees and draws marks on the board ([ADR 10](0010-marks-shared-with-chat.md)).
- The graph has no path back to the tool, so a second lookup is impossible rather than only forbidden.
- What Stockfish said about the line is shown under the reply, even if the reply is blocked.
- Code also works out whether the moves named in a question can be played and, where one reason is clear, why not. Without that, the model guessed the reason and got it wrong.
- A question is sent with up to six earlier ones. Those about another position are marked.
- **Amended by [ADR 24](0024-check-what-chat-says.md):** a reply that fails its post-check is asked for once more, with the reasons and without the tool. The code's graph has a step for it, `again`, which leads back to the post-check. So a chat question makes one more request when its first reply fails: 3 at most.
- All calls use the chat completions API, because not every provider offers OpenAI's Responses API.

## Consequences

- A full analysis makes 3 model requests, or 4 with a Reference card. A chat question makes 1, or 2 if it uses the tool. A model that refuses a schema or tools gets one more request without them.
- Chat replies are not saved, and the conversation ends when another game is loaded.
- If a group call fails, its three panels show the error and keep their facts.
- Agents in the same group share a prompt, so the model can see all three sets of facts. Separation between them is enforced on the output, through fact IDs, rather than by isolation.
- With a model that doesn't support tool calls, chat still works but cannot look up new lines.

## Alternatives

- **Nine separate calls:** full isolation, at three times the requests.
- **One call for everything:** fewest requests, but a single failure empties all nine panels.

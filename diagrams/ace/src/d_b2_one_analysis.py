"""B2 — One analysis, from the click to the panels; and one chat question. ADR 3 drawn whole, with ADR 6's
decision and cache table, and the request counts and costs as ADR 3, 6, 11, 14, PLAN.md and README.md state them.

Reads at build time, strictly (a mismatch raises and the build fails):
  docs/adr/0003-langgraph-agent-topology.md   every section: paragraphs, both text sketches, every bullet
  docs/adr/0006-analysis-trigger-and-cache.md every section, and its cache table
  docs/adr/0011-page-layout-and-colours.md    the table under "Hiding also affects the analysis"
  docs/adr/0001, 0002, 0005, 0010, 0011, 0014, 0022, PLAN.md, README.md   the sentences the picture paraphrases (GUARDS)
                                              and the ones the costs table quotes (COSTS)
  PLAN.md                                     phases 3 to 6 (items and Done when), Testing, the Architecture table
  backend/ace/graph/analysis.py, chat.py      with `ast`: every `graph.add_node`, `add_edge` and
                                              `add_conditional_edges` call, in order (ANALYSIS_BUILD, GROUP_BUILD,
                                              CHAT_BUILD); and the lines of analysis.py that hold the rule for a
                                              model on this computer, the cache lookup and the cache write
  backend/ace/agents/schema.py                with `ast`: GROUPS and CORE

The point of the diagram: the order of the steps is drawn from the records, and the two graphs the code builds are
read back and compared with ADR 3's two sketches (SKETCH_ANALYSIS, SKETCH_CHAT), step by step. From the chat graph's
edges the build also works out that nothing leads back to the tool's node, which is what ADR 3 claims.

Amended 2026.12.21 for ADR 22: a fifth group, `pce`, with one agent, `piece`, asked only by the Piece card's own
button; built and tested, not tried (PLAN.md, phase 18). ADR 3's sketch and counts do not name it.
Amended 2026.12.21 again: PLAN.md ticks phase 18's try of the Piece panel's analysis and of a chat question with a
real key, made by the operator on the hosted copy running 0.4.1, so the Piece group is drawn as tried. This build
ran no browser and no model.
Amended 2026.12.23 for ADR 24, built: the chat graph has a seventh node, `again`, and one edge that goes back, from
`again` to `after`. ADR 3 has a seventh chat bullet that says so. The build holds the edge, and the two lines of
chat.py that let it be taken once only. The second try is tested with a fake model and not tried with a real one
(PLAN.md, phase 20).
Amended 2026.12.24: ADR 6 has a second amendment under its cache table: the sections a group's panels last showed
are kept for chat. B2 draws the paragraph with the others under the table, in the record's words. The build does not
read the lines of analysis.py that keep them; a test with a fake model covers them."""
import ast
import re

import records
from lib import Canvas, STATUS, text_width

ID, SLUG = "B2", "one-analysis"
RECORDS = ("ADR-3",)

W = 3200
S = 14

ADR1 = "docs/adr/0001-local-web-app.md"
ADR2 = "docs/adr/0002-engine-grounded-facts.md"
ADR3 = "docs/adr/0003-langgraph-agent-topology.md"
ADR5 = "docs/adr/0005-opa-policy-per-agent.md"
ADR6 = "docs/adr/0006-analysis-trigger-and-cache.md"
ADR10 = "docs/adr/0010-marks-shared-with-chat.md"
ADR11 = "docs/adr/0011-page-layout-and-colours.md"
ADR14 = "docs/adr/0014-optional-reference-cards.md"
ADR22 = "docs/adr/0022-describe-the-selected-piece.md"
ANALYSIS_PY = "backend/ace/graph/analysis.py"
CHAT_PY = "backend/ace/graph/chat.py"
SCHEMA_PY = "backend/ace/agents/schema.py"

# ---------------------------------------------------------------------------------------------- what is expected
# (number, title, status, what follows the status) of the records drawn or cited, as docs/adr says on 2026.12.21
EXPECTED_ADRS = (
    (1, "Build a local web app", "Accepted", "2026-12-17"),
    (2, "Compute facts with python-chess and Stockfish", "Accepted", "2026-12-17"),
    (3, "Run nine agents in three grouped model calls", "Accepted",
     "2026-12-17). ADR 14 adds three optional agents and a fourth grouped call. ADR 22 adds an agent for the "
     "selected piece and a fifth call, made only on request"),
    (5, "Give every agent its own OPA policy, bundled and evaluated as Wasm", "Accepted", "2026-12-17"),
    (6, "Analyze on request and cache the results", "Accepted", "2026-12-17"),
    (10, "Let the player and the tutor both draw on the board", "Accepted", "2026-12-17"),
    (11, "Give the page to the board and panels, and colour text by source", "Accepted", "2026-12-17"),
    (14, "Add three optional cards for openings, tabiyas and endgames", "Accepted", "2026-12-17"),
    (22, "Describe the selected piece", "Accepted", "2026-12-21"),
)

# ADR 3: its sections, its two sketches and how many bullets each part has
ADR3_SECTIONS = ["## Context", "## Decision", "## Consequences", "## Alternatives"]
SKETCH_ANALYSIS = (
    "facts -> 9 pre-checks -> MPT call -> 9 post-checks -> panels",
    "                      -> CCA call ->",
    "                      -> TPS call ->",
)
SKETCH_CHAT = ("facts -> pre-check -> ask -> (analyze_line -> answer) -> post-check -> reply",)
ADR3_BULLETS = {"analysis": 8, "chat": 7, "## Consequences": 5, "## Alternatives": 2}
ADR3_LEAD = "Build one LangGraph graph for analysis and one for chat."

# ADR 6: its sections, bullets, and its cache table whole
ADR6_SECTIONS = ["## Context", "## Decision", "## Consequences", "## Alternatives"]
ADR6_BULLETS = {"## Decision": 6, "## Consequences": 3, "## Alternatives": 2}
ADR6_CACHE = (
    ("Engine results", "FEN, Stockfish version, node limit, number of lines, moves searched"),
    ("AI text", "The group's facts, provider, model, prompt version, policy version"),
    ("Tablebase results from Lichess (ADR 14)", "FEN"),
)
ADR6_AFTER_TABLE = 5          # the paragraphs under the table; the last two are the amendments: by ADR 21, and of 2026.12.24

# ADR 11: the table under "Hiding also affects the analysis:", whole
ADR11_HIDING = (
    ("A whole category", "Its model request is skipped, so **Analyze position** makes one fewer. Showing it again "
                         "lets you analyze it"),
    ("Some cards in a category", "No saving. The category is one request, so the hidden cards are ready if shown "
                                 "again"),
)

# PLAN.md, Architecture: the table, whole
PLAN_GROUPS = (
    ("MPT", "Material, Position, Time", "1"),
    ("CCA", "Checks, Captures, Attacks", "1"),
    ("TPS", "Tactics, Plans, Strategies", "1"),
    ("Reference (optional)", "Opening, Tabiya, Endgame", "1, and only while one of them is shown and has something "
                                                         "to explain"),
    ("Piece (on request)", "Piece", "1 for each piece, and only when its own button is pressed"),
    ("Chat", "Chat window", "1 per question, or 2 with an engine lookup"),
    ("Bot opponent", "Play menu", "None for the rules bot, the search bot and Stockfish. 1 per move for the AI model, "
                                  "or 2 after a reply that cannot be used"),
)
# PLAN.md: the phases drawn, how many items each has (every one ticked), and Testing's bullets
PLAN_PHASES = (("### 3. Agents", 4), ("### 4. Policies", 4), ("### 5. Chat", 3), ("### 6. Settings and polish", 4))
PLAN_TESTING = 11

# backend/ace/agents/schema.py
GROUPS = {
    "mpt": ("material", "position", "time"),
    "cca": ("checks", "captures", "attacks"),
    "tps": ("tactics", "plans", "strategies"),
    "ref": ("opening", "tabiya", "endgame"),
    "pce": ("piece",),                    # ADR 22: asked only by the Piece card's own button
}
CORE = ("mpt", "cca", "tps")

# backend/ace/graph/analysis.py, Analysis.__init__: every call that builds the graph, in order
ANALYSIS_BUILD = (
    ("add_node", "'facts'", "self._facts"),
    ("add_node", "'before'", "self._before"),
    ("add_edge", "START", "'facts'"),
    ("add_edge", "'facts'", "'before'"),
    ("for", "group", "GROUPS"),
    ("add_node", "group", "self._group_graph(group)"),
    ("add_edge", "group", "END"),
    ("end for",),
    ("add_conditional_edges", "'before'", "_groups_to_run", "[*GROUPS, END]"),
)
# Analysis._group_graph: the subgraph of one group
GROUP_BUILD = (
    ("add_node", "'ask'", "partial(self._ask, group)"),
    ("add_node", "'after'", "partial(self._after, group)"),
    ("add_edge", "START", "'ask'"),
    ("add_conditional_edges", "'ask'", "lambda state: 'after' if state.get('sections') else END", "['after', END]"),
    ("add_edge", "'after'", "END"),
)
# backend/ace/graph/chat.py, Chat.__init__
CHAT_BUILD = (
    ("for", "name", "('facts', 'before', 'ask', 'look_up', 'answer', 'after', 'again')"),
    ("add_node", "name", "getattr(self, f'_{name}')"),
    ("end for",),
    ("add_edge", "START", "'facts'"),
    ("add_edge", "'facts'", "'before'"),
    ("add_conditional_edges", "'before'", "_unless_over('ask')", "['ask', END]"),
    ("add_conditional_edges", "'ask'", "_after_asking", "['look_up', 'after', END]"),
    ("add_edge", "'look_up'", "'answer'"),
    ("add_conditional_edges", "'answer'", "_unless_over('after')", "['after', END]"),
    ("add_conditional_edges", "'after'", "_unless_over('again')", "['again', END]"),
    ("add_conditional_edges", "'again'", "_unless_over('after')", "['after', END]"),
)
# The edges that go back, by graph. Chat has one (ADR 24): a reply that fails is asked for once more.
BACK_EDGES = {"analysis": [], "group": [], "chat": [("again", "after")]}
# lines of chat.py that must each be there once: the second try is the only one, and it has no tool
CHAT_LINES = (
    ("two replies at most for a question", "TRIES = 2"),
    ("the edge back is taken only under that", '        if not decision.allow and state["tries"] < TRIES:'),
    ("each try is counted", '            return {"messages": [*state["messages"], again], "tries": state["tries"] + 1}'),
)
CHAT_AGAIN = ("    async def _again(self, state: State) -> State:\n"
              '        return await self._converse(state, state["messages"], may_call=False)\n')
# lines of analysis.py that must each be there once: (what it holds, the line)
ANALYSIS_LINES = (
    ("the rule for a model on this computer", "        local = is_local(connection.preset.base_url)"),
    ("the rule for a model on this computer", '        config: RunnableConfig = {"max_concurrency": 1} if local else {}'),
    ("results leave as updates", '        async for update in self._graph.astream(start, config, stream_mode="updates"):'),
    ("the cache lookup, skipped on a refresh", '        cached = None if state["refresh"] else self._cache.get(key)'),
    ("the cache write, not after an error", "        if not any(result.error for result in results.values()):"),
    ("the cache write", "            self._cache.put(state[\"key\"], RESULTS.dump_json(results).decode())"),
)
# the functions of analysis.py's Analysis in the file's order: the cache lookup is in `_ask`, after `_before`
ANALYSIS_METHODS = ("__init__", "_group_graph", "run", "finished", "_facts", "_before", "_ask", "_after")

# The diagram's own cross-reference: each step of ADR 3's two sketches, and the node of the code's graph that does it.
SKETCH_TO_CODE_ANALYSIS = (
    ("facts", "`facts`", "The same."),
    ("9 pre-checks", "`before`", "One node asks the policy of every agent in the groups asked for: up to 12 with "
     "the Reference cards on show, or the `piece` agent's when its group is asked. The sketch still says 9; ADR 3's "
     "last bullet adds the fourth group in words, and ADR 22 the fifth."),
    ("MPT call, CCA call, TPS call", "`mpt`, `cca`, `tps`, `ref`, `pce`: in each, `ask`",
     "The code has a fourth node, `ref`, and a fifth, `pce` (ADR 22), which the sketch does not draw. `ask` also "
     "holds the cache lookup, a step the sketch does not have: it comes after the pre-checks, and a refresh skips "
     "it."),
    ("9 post-checks", "in each group, `after`", "The sketch draws the post-checks as one step after the three "
     "calls. In the code each group checks its own reply and writes the cache, so its results do not wait for the "
     "other groups."),
    ("panels", "the end of the graph", "Each group's results leave as one update of the stream."),
)
SKETCH_TO_CODE_CHAT = (
    ("facts", "`facts`", "The same."),
    ("pre-check", "`before`", "The same step under another name."),
    ("ask", "`ask`", "The same."),
    ("analyze_line", "`look_up`", "The sketch names the step after the tool, `analyze_line`; the node is `look_up`."),
    ("answer", "`answer`", "The same."),
    ("post-check", "`after`", "The same step under another name. The code has one more node, `again`, which the "
     "sketch does not draw: a reply that fails the check is asked for once more, and `again` leads back to `after` "
     "(ADR 3's last chat bullet, ADR 24)."),
    ("reply", "the end of the graph", "The same."),
)
# the nodes each sketch names, in order, as the code names them (compared with the graph read from the code)
CODE_ORDER_ANALYSIS = ("facts", "before", ("mpt", "cca", "tps", "ref", "pce"), "ask", "after")
CODE_ORDER_CHAT = ("facts", "before", "ask", "look_up", "answer", "after", "again")

# PLAN.md, phase 18: the try of the Piece group with a real key, what the plan says was done, and its Status line
PIECE_TRY = "- [x] Try the Piece panel's analysis and a chat question about a piece with a real key"
PIECE_TRIED = "tried by the operator on 2026.12.21 on the hosted copy running 0.4.1, who reported that all pass"
PIECE_STATUS = "built, tested, and tried in a browser and with a real model on that hosted copy"
# Sentences the picture and its keys paraphrase: each must be in its record, once, word for word.
GUARDS = (
    (ADR1, "- **Transport:** REST for requests and server-sent events for panel updates."),
    (ADR2, "Code computes the facts, and the model only explains them."),
    (ADR2, "- Facts appear in the panels without waiting for a model call."),
    (ADR2, "- The board and facts are useful with no API key."),
    (ADR3, "- Agents that pass their pre-check are combined into one call per group. The calls run in parallel, "
           "except with a model on this computer, where they run one at a time so that it doesn't run out of memory."),
    (ADR3, "- The reply is one JSON object with a section per agent. Each section has a summary, key points with "
           "fact IDs, cited lines of moves, and squares or arrows to highlight."),
    (ADR3, "- The backend validates each section separately, so one bad section does not discard the other two."),
    (ADR3, "- Refresh works per group."),
    (ADR3, "- The optional Reference group of ADR 14 is a fourth call of the same kind, with three more agents. It "
           "is made only while one of its cards is shown and has something to explain."),
    (ADR3, "- If a group call fails, its three panels show the error and keep their facts."),
    (ADR3, "- The graph has no path back to the tool, so a second lookup is impossible rather than only forbidden."),
    (ADR3, "- What Stockfish said about the line is shown under the reply, even if the reply is blocked."),
    (ADR3, "- A question is sent with up to six earlier ones. Those about another position are marked."),
    (ADR3, "- Chat replies are not saved, and the conversation ends when another game is loaded."),
    (ADR3, "- With a model that doesn't support tool calls, chat still works but cannot look up new lines."),
    (ADR3, "- Chat also sees and draws marks on the board (ADR 10)."),
    (ADR5, "| Before the call | Is this provider and model allowed? |"),
    (ADR5, "| Before the call | Are the agent's facts and tools limited to its own? |"),
    (ADR5, "- **Deny by default.** Only an explicit `allow: true` lets a call or its output through. A missing "
           "decision, an error or exceeding the execution limit counts as a denial."),
    (ADR5, "- An agent denied before the call is left out of its group's prompt."),
    (ADR5, "- A panel denied after the call shows its facts and the reason. There is no automatic retry."),
    (ADR5, "- If the bundle is missing or fails to load, AI text is blocked while the board and facts keep working."),
    (ADR5, "- A denial is cached with its reasons, so returning to the position does not pay for the same reply "
           "again. **Refresh** asks for a new one."),
    (ADR5, "- Chat may see every topic's facts and does not cite fact IDs. It may use one tool, `analyze_line`, "
           "once per question. A move it names must be legal now or in the line it looked up, or be stated by a "
           "fact or by an earlier checked reply about the same position."),
    (ADR5, "- Each agent has two entrypoints, `pre` and `post`. Chat has a third, `marks`, for its drawings "
           "(ADR 10), and the bot has a third, `choose`, which names the best moves (ADR 19). So the bundle has 32: "
           "thirteen agents with two each, chat's three and the bot's three."),
    (ADR6, "- Facts update on every position change. They use no model requests."),
    (ADR6, "- AI analysis runs when the user presses **Analyze position**."),
    (ADR6, "- Only categories with a panel on show are analyzed (ADR 11)."),
    (ADR6, "- An **Analyze every position** toggle is available and off by default. It warns about usage when "
           "turned on, waits for a pause in navigation, and runs one analysis at a time. It skips positions already "
           "analyzed, finished games and positions where an analysis failed. The setting is not remembered between "
           "visits."),
    (ADR6, "- Results for a position the user has left are kept, because they are already paid for."),
    (ADR6, "The provider's address is part of the AI key too, so two custom services never share results."),
    (ADR6, "- The cache contains positions and commentary, never keys. Settings include a button to clear it."),
    (ADR11, "Chat still gets the facts of all nine topics, whatever is hidden."),
    (ADR11, "- With every category hidden there is nothing to analyze, so **Analyze position** is disabled and "
            "**Analyze every position** does nothing."),
    (ADR11, "- The analysis code must accept any set of categories, which the API already does."),
    (ADR14, "- A card with nothing to say is left out of the request. If none of the three applies, no request is "
            "made."),
    (ADR14, "- Chat sees the facts of the cards on show. Its prompt, not its policy, tells it to name an opening "
            "only if the facts do."),
    (ADR22, "- A thirteenth agent, `piece`, has its own prompt and policy, in a fifth group, `pce`. Its policy makes "
            "the same checks as the nine."),
    (ADR22, "- Commentary is saved by position and piece, like the other cards' commentary."),
    (ADR22, "- Chat is given the selected piece's facts, so \"what is this piece doing?\" can be answered. The chat "
            "policy's topics gain `piece`."),
    (ADR22, "- The facts appear at once and cost nothing. Selecting a piece leaves the other cards as they are."),
    ("PLAN.md", "- [x] The facts, analysis and chat requests name the selected piece's square"),
    ("PLAN.md", "- [x] A `piece` agent in a group of its own, asked only by its own button, with a prompt and a policy"),
    ("PLAN.md", PIECE_TRY + ": " + PIECE_TRIED),
    ("PLAN.md", "Phase 18 describes the piece you click in a panel of its own; it is " + PIECE_STATUS + "."),
    ("PLAN.md", "- [x] Checks before and after each call, with reasons shown in the panel"),
    ("PLAN.md", "- [x] Analyze button, per-group refresh, AI text cache and limit messages"),
    ("README.md", "Only Mammouth, Ollama, Groq and Anthropic have been tested with real models so far. A key typed into "
                  "Settings works too, but is forgotten when the backend restarts."),
    ("PLAN.md", "| Do OpenRouter, Gemini and OpenAI work? They have been tested only with pretend replies. Groq, "
                "Anthropic and several Mammouth models were tried on 2026.12.18, and analysis, chat and the bot "
                "opponent worked with each | When keys are available |"),
    ("PLAN.md", "- **Live check:** one full run each on Mammouth and Groq: load a PGN, analyze, ask a question, "
                "export."),
)

# The request counts and costs, as the records state them: (where, the words, quoted). Each must be in its file once.
COSTS = (
    (ADR3, "ADR 3, Consequences", "A full analysis makes 3 model requests, or 4 with a Reference card. A chat "
     "question makes 1, or 2 if it uses the tool. A model that refuses a schema or tools gets one more request "
     "without them."),
    (ADR3, "ADR 3, Context", "Nine model calls per position would be slower, cost more and use up free plans "
     "quickly."),
    (ADR3, "ADR 3, Alternatives", "**Nine separate calls:** full isolation, at three times the requests."),
    (ADR6, "ADR 6, Context", "Every full analysis uses three model requests, or four with a Reference card "
     "(ADR 14). Stepping through a game could trigger dozens of analyses the user never reads."),
    (ADR6, "ADR 6, Consequences", "Returning to an analyzed position is instant and free."),
    (ADR6, "ADR 6, Consequences", "Changing a prompt, policy or model triggers a new analysis instead of showing "
     "old text."),
    (ADR5, "ADR 5, Consequences", "A denial is cached with its reasons, so returning to the position does not pay "
     "for the same reply again. **Refresh** asks for a new one."),
    (ADR14, "ADR 14, AI analysis, policies and chat", "Three new agents, each with a facts builder, prompt and "
     "policy, share one model request. That makes 4 requests per position instead of 3, and only while a Reference "
     "card is shown."),
    (ADR14, "ADR 14, Consequences", "With the cards off, nothing changes: no extra requests, cost or lookups."),
    (ADR14, "ADR 14, Consequences", "With them on, an analysis costs about a third more, or roughly $0.003 instead "
     "of $0.002 with Mammouth."),
    (ADR14, "ADR 14, Consequences", "Adding policies changes the policy version, so saved commentary is written "
     "again once. That costs requests for positions analyzed before."),
    (ADR22, "ADR 22, AI analysis, policy and chat", "It is asked only by the card's own button, **Analyze this "
     "piece**, at one model request per piece. **Analyze position** and **Analyze every position** leave it out, so "
     "a click never costs a request."),
    (ADR22, "ADR 22, Consequences", "With no piece selected, nothing changes: no extra facts, requests or cost."),
    (ADR22, "ADR 22, Consequences", "Each selection makes two small facts requests, one by rule and one with the "
     "engine's lines, as a position does."),
    (ADR22, "ADR 22, Consequences", "Adding a policy changes the policy version, so saved commentary is written "
     "again once."),
    ("README.md", "README.md, Use the board and panels", "**Analyze this piece** adds AI commentary and uses one "
     "request."),
    ("README.md", "README.md, Add an API key", "Analyzing a position makes three model requests, which cost about "
     "$0.002 in total with Mammouth's `gpt-6-luna`. A Reference panel on show can add a fourth. Results are saved, "
     "so returning to a position is free. **Analyze every position** does this for each new position you stay on, "
     "and is off whenever you open the page. A chat question makes one request, or two if it looks up a line, and "
     "is not saved."),
    ("README.md", "README.md, Add an API key", "On a Mac with 24 GB, `gpt-oss:20b` (13 GB) took about 90 seconds "
     "per position, while an 18 GB model ran out of memory."),
    ("README.md", "README.md, Use the board and panels", "A category with every panel hidden isn't analyzed, which "
     "saves a request."),
    ("README.md", "README.md, Use the board and panels", "While one of them is shown, analyzing a position can take "
     "a fourth request."),
    ("PLAN.md", "PLAN.md, phase 3, Done when", "**Done when** one click fills nine panels using exactly three model "
     "requests."),
    ("PLAN.md", "PLAN.md, phase 5, Done when", "**Done when** \"What if I play Nf3?\" gets an answer backed by an "
     "engine line."),
)


# ---------------------------------------------------------------------------------------------- strict reads
def section(text, rel, heading):
    """The lines under a full heading line, up to the next heading (outside a code fence)."""
    lines = text.split("\n")
    if heading not in lines:
        raise records.RecordError(f"{rel}: no heading {heading!r}")
    out, fenced = [], False
    for ln in lines[lines.index(heading) + 1:]:
        if ln.startswith("```"):
            fenced = not fenced
        elif ln.startswith("#") and not fenced:
            break
        out.append(ln)
    return out


def parts(text, rel, heading):
    """A section as a list of ("p", text), ("b", text), ("fence", [lines]) and ("table", n) in the file's order."""
    out, cur = [], None
    for ln in section(text, rel, heading):
        if ln.startswith("```"):
            if cur is None:
                cur = []
            else:
                out.append(("fence", cur))
                cur = None
        elif cur is not None:
            cur.append(ln)
        elif ln.startswith("- "):
            out.append(("b", records.plain(ln[2:])))
        elif ln.startswith("|"):
            if out and out[-1][0] == "table":
                out[-1] = ("table", out[-1][1] + 1)
            else:
                out.append(("table", 1))
        elif ln.strip():
            out.append(("p", records.plain(ln)))
    if cur is not None:
        raise records.RecordError(f"{rel}, {heading}: a code fence is not closed")
    return out


def kinds(ps):
    return "".join({"p": "p", "b": "b", "fence": "f", "table": "t"}[k] for k, _ in ps)


def plan_items(text, heading):
    return tuple((ln[3] == "x", ln[6:]) for ln in section(text, "PLAN.md", heading) if ln.startswith("- ["))


def graph_calls(rel, cls, func):
    """Every `graph.add_…(…)` call of one method, in the file's order, with `for` loops marked."""
    tree = ast.parse(records.read(rel))
    found = [f for c in tree.body if isinstance(c, ast.ClassDef) and c.name == cls
             for f in c.body if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)) and f.name == func]
    if len(found) != 1:
        raise records.RecordError(f"{rel}: no method {cls}.{func}")
    out = []

    def walk(body):
        for st in body:
            if isinstance(st, ast.For):
                out.append(("for", ast.unparse(st.target), ast.unparse(st.iter)))
                walk(st.body)
                out.append(("end for",))
            elif (isinstance(st, ast.Expr) and isinstance(st.value, ast.Call)
                  and isinstance(st.value.func, ast.Attribute) and isinstance(st.value.func.value, ast.Name)
                  and st.value.func.value.id == "graph" and st.value.func.attr.startswith("add_")):
                if st.value.keywords:
                    raise records.RecordError(f"{rel}: {cls}.{func} builds its graph with keyword arguments")
                out.append((st.value.func.attr, *[ast.unparse(a) for a in st.value.args]))
    walk(found[0].body)
    return tuple(out)


def edges(build, loops):
    """(nodes, edges) of a graph from its build calls. loops: the values a `for` variable takes. An edge is
    (from, to, "always" or "if")."""
    nodes, out, var, vals = [], [], None, ()
    for call in build:
        if call[0] == "for":
            var, vals = call[1], loops[call[1]]
            continue
        if call[0] == "end for":
            var, vals = None, ()
            continue
        for v in (vals or (None,)):
            def name(s):
                if s == var:
                    return v
                return s.strip("'") if s.startswith("'") else s
            if call[0] == "add_node":
                nodes.append(name(call[1]))
            elif call[0] == "add_edge":
                out.append((name(call[1]), name(call[2]), "always"))
            elif call[0] == "add_conditional_edges":
                for t in call[3].strip("[]").split(", "):
                    for tt in (loops["*" + t[1:]] if t.startswith("*") else (t,)):
                        out.append((name(call[1]), name(tt), "if"))
            else:
                raise records.RecordError(f"an unknown graph call {call[0]}")
    return tuple(nodes), tuple(out)


def reach(es, start):
    seen, todo = set(), [start]
    while todo:
        n = todo.pop()
        for a, b, _ in es:
            if a == n and b not in seen:
                seen.add(b)
                todo.append(b)
    return seen


def module_value(rel, name):
    for st in ast.parse(records.read(rel)).body:
        target = st.targets[0] if isinstance(st, ast.Assign) else st.target if isinstance(st, ast.AnnAssign) else None
        if isinstance(target, ast.Name) and target.id == name:
            return ast.literal_eval(st.value)
    raise records.RecordError(f"{rel}: no {name}")


def read_all():
    r = {}
    adrs = {a["n"]: a for a in records.adrs()}
    r["adrs"] = [adrs[n] for n, *_ in EXPECTED_ADRS]
    records.expect("docs/adr: the records drawn",
                   tuple((a["n"], a["title"], a["status"], records.plain(a["status_note"])) for a in r["adrs"]),
                   EXPECTED_ADRS)

    # ---- ADR 3, whole
    t3 = records.read(ADR3)
    records.expect(f"{ADR3}: its sections", [ln for ln in t3.split("\n") if ln.startswith("#")][1:], ADR3_SECTIONS)
    ctx = parts(t3, ADR3, "## Context")
    records.expect(f"{ADR3}, Context: its shape", kinds(ctx), "p")
    r["3ctx"] = ctx[0][1]
    dec = parts(t3, ADR3, "## Decision")
    records.expect(f"{ADR3}, Decision: its shape", kinds(dec),
                   "pf" + "b" * ADR3_BULLETS["analysis"] + "pf" + "b" * ADR3_BULLETS["chat"])
    records.expect(f"{ADR3}, Decision: its first sentence", dec[0][1], ADR3_LEAD)
    records.expect(f"{ADR3}: the analysis sketch", tuple(dec[1][1]), SKETCH_ANALYSIS)
    n = 2 + ADR3_BULLETS["analysis"]
    r["3analysis"] = [t for _, t in dec[2:n]]
    r["3chat_lead"] = dec[n][1]
    if not r["3chat_lead"].startswith("**Chat** is a separate agent, with its own graph and policy."):
        raise records.RecordError(f"{ADR3}: the chat paragraph no longer opens as expected")
    records.expect(f"{ADR3}: the chat sketch", tuple(dec[n + 1][1]), SKETCH_CHAT)
    r["3chat"] = [t for _, t in dec[n + 2:]]
    for h in ("## Consequences", "## Alternatives"):
        ps = parts(t3, ADR3, h)
        records.expect(f"{ADR3}, {h}: its shape", kinds(ps), "b" * ADR3_BULLETS[h])
        r["3" + h] = [t for _, t in ps]

    # ---- ADR 6, whole
    t6 = records.read(ADR6)
    records.expect(f"{ADR6}: its sections", [ln for ln in t6.split("\n") if ln.startswith("#")][1:], ADR6_SECTIONS)
    ctx = parts(t6, ADR6, "## Context")
    records.expect(f"{ADR6}, Context: its shape", kinds(ctx), "p")
    r["6ctx"] = ctx[0][1]
    dec = parts(t6, ADR6, "## Decision")
    records.expect(f"{ADR6}, Decision: its shape", kinds(dec),
                   "b" * ADR6_BULLETS["## Decision"] + "t" + "p" * ADR6_AFTER_TABLE)
    r["6dec"] = [t for k, t in dec if k == "b"]
    r["6after"] = [t for k, t in dec if k == "p"]
    head, rows = records.md_table(ADR6, "## Decision")
    records.expect(f"{ADR6}: the cache table's columns", head, ["Cache", "Key"])
    records.expect(f"{ADR6}: the cache table", tuple((records.plain(a), records.plain(b)) for a, b in rows),
                   ADR6_CACHE)
    for h in ("## Consequences", "## Alternatives"):
        ps = parts(t6, ADR6, h)
        records.expect(f"{ADR6}, {h}: its shape", kinds(ps), "b" * ADR6_BULLETS[h])
        r["6" + h] = [t for _, t in ps]

    # ---- ADR 11's table on hiding
    lines = records.read(ADR11).split("\n")
    lead = "Hiding also affects the analysis:"
    records.expect(f"{ADR11}: the line {lead!r}", lines.count(lead), 1)
    i = lines.index(lead)
    table = [[x.strip() for x in ln.strip().strip("|").split("|")] for ln in lines[i + 2:i + 6]]
    records.expect(f"{ADR11}: the table under {lead!r}", (table[0], tuple(tuple(x) for x in table[2:])),
                   (["Hidden", "Effect"], ADR11_HIDING))
    records.expect(f"{ADR11}: where that table ends", lines[i + 6], "")

    # ---- the sentences paraphrased and quoted
    plain = {}
    for rel, sentence in GUARDS + tuple((rel, s) for rel, _, s in COSTS):
        if rel not in plain:
            plain[rel] = records.plain(records.read(rel))
        records.expect(f"{rel}: the words {sentence[:60]!r}…", plain[rel].count(sentence), 1)

    # ---- PLAN.md
    plan = records.read("PLAN.md")
    r["phases"] = []
    for h, n in PLAN_PHASES:
        items = plan_items(plan, h)
        records.expect(f"PLAN.md, {h}: its items, all ticked", (len(items), all(t for t, _ in items)), (n, True))
        done = [ln for ln in section(plan, "PLAN.md", h) if ln.startswith("**Done when**")]
        records.expect(f"PLAN.md, {h}: its Done when", len(done), 1)
        r["phases"].append((h, items, records.plain(done[0])))
    testing = parts(plan, "PLAN.md", "## Testing")
    records.expect("PLAN.md, Testing: its shape", kinds(testing), "b" * PLAN_TESTING)
    r["testing"] = [t for _, t in testing]
    head, rows = records.md_table("PLAN.md", "## Architecture")
    records.expect("PLAN.md, Architecture: the table", (head, tuple(tuple(x) for x in rows)),
                   (["Group", "Panels", "Model requests"], PLAN_GROUPS))

    # ---- the code: the groups, the two graphs, and the lines the picture leans on
    records.expect(f"{SCHEMA_PY}: GROUPS", module_value(SCHEMA_PY, "GROUPS"), GROUPS)
    records.expect(f"{SCHEMA_PY}: CORE", module_value(SCHEMA_PY, "CORE"), CORE)
    records.expect(f"{ANALYSIS_PY}: Analysis.__init__ builds", graph_calls(ANALYSIS_PY, "Analysis", "__init__"),
                   ANALYSIS_BUILD)
    records.expect(f"{ANALYSIS_PY}: Analysis._group_graph builds",
                   graph_calls(ANALYSIS_PY, "Analysis", "_group_graph"), GROUP_BUILD)
    records.expect(f"{CHAT_PY}: Chat.__init__ builds", graph_calls(CHAT_PY, "Chat", "__init__"), CHAT_BUILD)
    src = records.read(ANALYSIS_PY)
    for what, ln in ANALYSIS_LINES:
        records.expect(f"{ANALYSIS_PY}: {what}: the line {ln.strip()!r}", src.split("\n").count(ln), 1)
    tree = ast.parse(src)
    methods = tuple(f.name for c in tree.body if isinstance(c, ast.ClassDef) and c.name == "Analysis"
                    for f in c.body if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)))
    records.expect(f"{ANALYSIS_PY}: the methods of Analysis", methods, ANALYSIS_METHODS)
    ask = src[src.index("    async def _ask("):src.index("    async def _after(")]
    records.expect(f"{ANALYSIS_PY}: the cache lookup is in _ask, before the model is asked",
                   0 < ask.find("self._cache.get(key)") < ask.find("model.reply("), True)
    after = src[src.index("    async def _after("):src.index("def _groups_to_run(")]
    records.expect(f"{ANALYSIS_PY}: the cache write is in _after, after the policy's decision",
                   0 < after.find("self._guard.after(") < after.find("self._cache.put("), True)

    names = tuple(GROUPS)
    a_nodes, a_edges = edges(ANALYSIS_BUILD, {"group": names, "*GROUPS": names})
    g_nodes, g_edges = edges(GROUP_BUILD, {})
    chat_names = ast.literal_eval(CHAT_BUILD[0][2])
    c_nodes, c_edges = edges(CHAT_BUILD, {"name": chat_names})
    records.expect("the analysis graph's nodes, in the order ADR 3's sketch names them",
                   (a_nodes[0], a_nodes[1], a_nodes[2:], *g_nodes), CODE_ORDER_ANALYSIS)
    records.expect("the chat graph's nodes, in the order ADR 3's sketch names them", c_nodes, CODE_ORDER_CHAT)
    # every node is on a path from START, and the paths run in the sketch's order
    for what, nodes, es in (("analysis", a_nodes, a_edges), ("group", g_nodes, g_edges), ("chat", c_nodes, c_edges)):
        records.expect(f"the {what} graph: what START reaches", reach(es, "START"), set(nodes) | {"END"})
        order = {n: i for i, n in enumerate(("START", *nodes, "END"))}
        if what == "analysis":
            order.update({g: 3 for g in names}, END=4)
        records.expect(f"the {what} graph: the edges that go back",
                       [(a, b) for a, b, _ in es if order[a] >= order[b]], BACK_EDGES[what])
    chat_src = records.read(CHAT_PY)
    for what, ln in CHAT_LINES:
        records.expect(f"{CHAT_PY}: {what}: the line {ln.strip()!r}", chat_src.split("\n").count(ln), 1)
    records.expect(f"{CHAT_PY}: `_again` asks without the tool", chat_src.count(CHAT_AGAIN), 1)
    # ADR 3: "The graph has no path back to the tool"
    records.expect("the chat graph: what leads to `look_up`", [a for a, b, _ in c_edges if b == "look_up"], ["ask"])
    records.expect("the chat graph: `look_up` cannot be reached again", "look_up" in reach(c_edges, "look_up"), False)
    # the sketches' steps, against the cross-reference drawn
    steps = [s.strip() for s in SKETCH_ANALYSIS[0].split("->")]
    calls = [ln.strip(" ->") for ln in SKETCH_ANALYSIS]
    records.expect("ADR 3's analysis sketch against the cross-reference",
                   (steps[0], steps[1], ", ".join([steps[2], *calls[1:]]), steps[3], steps[4]),
                   tuple(s for s, _, _ in SKETCH_TO_CODE_ANALYSIS))
    records.expect("ADR 3's chat sketch against the cross-reference",
                   tuple(s.strip(" ()") for s in SKETCH_CHAT[0].split("->")),
                   tuple(s for s, _, _ in SKETCH_TO_CODE_CHAT))
    r["a_edges"], r["g_edges"], r["c_edges"] = a_edges, g_edges, c_edges
    return r


# ---------------------------------------------------------------------------------------------- layout helpers
def row_cards(c, x, y, w, gap, specs, size=S):
    """A row of cards of equal height, measured over every card in the row. specs: (title, body, accent, kwargs)."""
    n = len(specs)
    cw = (w - (n - 1) * gap) / n
    h = max(c.card(0, 0, cw, t, b, draw=False, size=size, **{k_: v for k_, v in k.items() if k_ != "dash"})
            for t, b, _, k in specs)
    for i, (t, b, acc, k) in enumerate(specs):
        c.card(x + i * (cw + gap), y, cw, t, b, accent=acc, h=h, size=size, **k)
    return h


def cards_at(c, xs, y, cw, specs, size=S):
    """Cards of one width at given xs, all at the height of the tallest. Returns the height."""
    h = max(c.card(0, 0, cw, t, b, draw=False, size=size, **{k_: v for k_, v in k.items() if k_ != "dash"})
            for t, b, _, k in specs)
    for x, (t, b, acc, k) in zip(xs, specs):
        c.card(x, y, cw, t, b, accent=acc, h=h, size=size, **k)
    return h


def band(c, x, y, title, accent="ink", status=None, extra=""):
    """A section heading with an optional status pill. Returns the y where content starts."""
    c.text(x, y + 22, title, 22, accent, bold=True)
    if status:
        c.status(x + text_width(title, 22, True) + 20, y + 4, status, extra)
    return y + 54


def status_strip(c, x0, x1, y, items):
    """items: (label, key, extra). key is a lib STATUS key. Wraps at x1. Returns the y below."""
    c.text(x0, y + 15, "Status", 15, "faint", bold=True)
    px0 = x0 + 80
    px = px0
    for lab, key, extra in items:
        lw = text_width(lab, 13.5, True) + 8
        pw = text_width(STATUS[key][0] + (f" · {extra}" if extra else ""), 11.5, True) + 18
        if px + lw + pw > x1:
            px = px0
            y += 34
        c.text(px, y + 15, lab, 13.5, "ink", bold=True)
        px += lw
        px += c.status(px, y, key, extra) + 26
    return y + 42


def sketch(lines):
    """A text sketch as code-font lines that keep their spaces."""
    return ["`" + ln.replace(" ", "\u00a0") + "`" for ln in lines]


def edge_words(es):
    return "; ".join(f"`{a}` → `{b}`" + (" (conditional)" if k == "if" else "") for a, b, k in es)


# ---------------------------------------------------------------------------------------------- the diagram
def build():
    r = read_all()
    c = Canvas(ID, "One analysis, from the click to the panels",
               "What happens, in order, between the player pressing **Analyze position** (or the automatic toggle "
               "firing) and AI text appearing in the panels: what is skipped, what comes from the cache, and what a "
               "refresh, a failed call, a denial and a player who has already moved on each do. Then the same for "
               "one chat question. ADR 3 is drawn whole, with ADR 6's decision and cache table and every request "
               "count and cost the records state. **The automated tests use a fake model; only Mammouth, Ollama, "
               "Groq and Anthropic have been run with real models** (README.md). The two graphs are read from the code at build time "
               "and compared with ADR 3's two sketches.",
               W, "docs/adr/0003 (every section); docs/adr/0006 (every section, its cache table); docs/adr/0005 "
               "(Checks: the two rows before the call, the bullets; Packaging: the entrypoints; Consequences); "
               "docs/adr/0001 (Transport); docs/adr/0002 (Decision, Consequences); docs/adr/0010 (as ADR 3 and "
               "ADR 5 cite it); docs/adr/0011 (the table on hiding, Consequences); docs/adr/0014 (AI analysis, "
               "policies and chat; Consequences); docs/adr/0022 (Facts; AI analysis, policy and chat; "
               "Consequences); PLAN.md (the Status line, Architecture's table, phases 3 to 6 and 18, Testing, Open "
               "questions); README.md (Add an API key, Use the board and panels); backend/ace/graph/analysis.py and "
               "chat.py (the graphs' nodes and edges, the rule for a model on this computer, the cache lookup and "
               "write); backend/ace/agents/schema.py (GROUPS, CORE)")
    X0, X1 = c.x0, c.x1
    WW = X1 - X0
    y = c.y

    # ---- status strip
    items = []
    for a in r["adrs"]:
        note = "ADR 14 adds a fourth grouped call, ADR 22 a fifth on request" if a["n"] == 3 else ""
        items.append((f"ADR {a['n']}", a["status"].lower(), note))
    items += [
        ("The analysis graph and the chat graph (PLAN.md, phases 3 and 5)", "built", ""),
        ("Graph, cache, invalid JSON, limit errors (PLAN.md, Testing)", "tested", "with a fake model"),
        ("Mammouth, Ollama, Groq and Anthropic (README.md)", "tried", ""),
        ("OpenRouter, Gemini, OpenAI (PLAN.md, Open questions)", "untested", "pretend replies only"),
        ("The Piece group, asked by its own button (ADR 22; PLAN.md, phase 18)", "tested", "with a fake model"),
        ("The Piece panel's analysis and a chat question with a real key (PLAN.md, phase 18)", "tried",
         "2026.12.21"),
    ]
    y = status_strip(c, X0, X1, y, items)
    y += c.para(X0, y, WW,
                "**Accepted means decided.** What is built is what PLAN.md ticks: every item of phases 3 to 6 is "
                "ticked. The backend's tests run both graphs with a fake model, so they cost nothing (PLAN.md, "
                "Testing). README.md says only Mammouth, Ollama, Groq and Anthropic have been run with real "
                "models; OpenRouter, Gemini and OpenAI have had pretend replies only (PLAN.md, Open questions). "
                "**The fifth group, Piece (ADR 22), is built, tested and tried:** PLAN.md's Status line says phase "
                f"18 is \"{PIECE_STATUS}\", and the box \"{PIECE_TRY[6:]}\" is ticked: \"{PIECE_TRIED}\". The box "
                "names no provider and no model. This diagram ran neither a browser nor a model.",
                14.5, "muted") + 34

    # ================================================================================== picture 1: one analysis
    y = band(c, X0, y, "One analysis: the steps in order, and the five ways out (ADR 3, ADR 5, ADR 6)")
    y += c.para(X0, y, WW,
                "Read left to right. Solid arrows carry a request or a result; dashed arrows are a denial, a failure "
                "or something kept back. The numbers and letters are explained in the key under the picture.",
                14.5, "muted") + 26

    GAP, PADX = 44, 26
    cw = (WW - 2 * PADX - 6 * GAP) / 7
    xs = [X0 + PADX + i * (cw + GAP) for i in range(7)]
    mid = [x + cw / 2 for x in xs]

    # -- top row: what is not asked (left), the provider (right)
    y_top = y + 40
    skipped = ("What is never asked",
               ["Only categories with a panel on show are analyzed (ADR 6). A whole category hidden: its model "
                "request is skipped. Some cards hidden: no saving, the category is one request (ADR 11).",
                "The Reference group is asked only while one of its cards is shown and has something to explain "
                "(ADR 3). If none of the three applies, no request is made (ADR 14).",
                "The Piece group is asked only by its card's own button; **Analyze position** and **Analyze every "
                "position** leave it out, so a click never costs a request (ADR 22).",
                "With every category hidden, **Analyze position** is disabled and **Analyze every position** does "
                "nothing (ADR 11).",
                "If the policy bundle is missing or fails to load, AI text is blocked while the board and facts "
                "keep working (ADR 5)."])
    sk_w = 2 * cw + GAP
    pcw = (xs[6] + cw - xs[2] - 2 * 22 - 4 * 30) / 5
    pxs = [xs[2] + 22 + i * (pcw + 30) for i in range(5)]
    calls = [
        ("MPT: one request", ["Material, Position, Time (PLAN.md, Architecture)."], "pink", {}),
        ("CCA: one request", ["Checks, Captures, Attacks (PLAN.md, Architecture)."], "pink", {}),
        ("TPS: one request", ["Tactics, Plans, Strategies (PLAN.md, Architecture)."], "pink", {}),
        ("Reference: a fourth request", ["Opening, Tabiya, Endgame. Optional: only while one of them is shown and "
                                         "has something to explain (ADR 3; PLAN.md, Architecture)."], "amber",
         {"status": "optional", "dash": "6 4"}),
        ("Piece: a request of its own", ["The selected piece's agent, `piece`, in a fifth group, `pce`. Only when "
                                         "the Piece card's own button is pressed: 1 for each piece (ADR 22; PLAN.md, "
                                         "Architecture). Tried with a real key on 2026.12.21 (PLAN.md, phase 18)."],
         "amber", {"status": "tried", "status_extra": "2026.12.21", "dash": "6 4"}),
    ]
    h_calls = max(c.card(0, 0, pcw, t, b, draw=False, size=S, status=k.get("status")) for t, b, _, k in calls)
    h_top = max(h_calls + 30, c.card(0, 0, sk_w, skipped[0], skipped[1], draw=False, size=S))
    c.card(xs[0], y_top, sk_w, skipped[0], skipped[1], accent="grey", h=h_top, size=S)
    for px, (t, b, acc, k) in zip(pxs, calls):
        c.card(px, y_top, pcw, t, b, accent=acc, h=h_top - 30, size=S, **k)
    c.region(xs[2], y_top - 34, xs[6] + cw - xs[2], h_top + 34, "The model: a provider's service, or a model on this "
             "computer (ADR 3)", "pink")
    reg_bottom = y_top + h_top

    # -- middle row: the backend's steps
    y_fan = reg_bottom + 58                       # the lane where the five calls fan out
    y_mid = y_fan + 96
    steps = [
        ("① The request arrives",
         ["One request from the page: REST for requests, server-sent events for panel updates (ADR 1).",
          "It names the categories to analyze; the analysis code accepts any set of them (ADR 11).",
          "A **Refresh** is the same request for one group (ADR 3)."], "teal", {}),
        ("② Facts",
         ["Code computes the facts, and the model only explains them (ADR 2).",
          "They use no model requests (ADR 6).",
          "With a piece selected, the request names its square (PLAN.md, phase 18), and that piece's facts are "
          "worked out too (ADR 22).",
          "Only the engine's results come from the cache; the rules' facts are worked out fresh (ADR 6)."],
         "blue", {}),
        ("③ Pre-checks",
         ["Each agent's policy decides before the call: is this provider and model allowed, and are the agent's "
          "facts and tools limited to its own? (ADR 5, Checks)",
          "Deny by default (ADR 5).",
          "A card with nothing to say is left out of the request (ADR 14).",
          "Agents that pass are combined into one call per group (ADR 3)."], "violet", {}),
        ("④ Cache lookup, per group",
         ["The key of AI text: the group's facts, provider, model, prompt version, policy version, and the "
          "provider's address (ADR 6).",
          "Found: no request. Not found: ask the model.",
          "**Refresh** asks for a new reply (ADR 5), per group (ADR 3)."], "teal", {}),
        ("⑤ One model call per group",
         ["3 requests, or 4 with a Reference card. In parallel, except with a model on this computer: one at a "
          "time (ADR 3).",
          "The Piece card's button: one model request per piece (ADR 22).",
          "The reply is one JSON object with a section per agent; each section is validated separately (ADR 3).",
          "A model that refuses a schema or tools gets one more request without them (ADR 3)."], "teal", {}),
        ("⑥ Post-checks",
         ["Each agent's policy decides on its own section, after the call (ADR 5, Checks; all eight checks are "
          "drawn on B4).",
          "Only an explicit `allow: true` lets output through (ADR 5).",
          "There is no automatic retry (ADR 5)."], "violet", {}),
        ("⑦ Cache write",
         ["What was allowed is saved, so returning to an analyzed position is instant and free (ADR 6).",
          "A denial is cached with its reasons (ADR 5).",
          "The cache contains positions and commentary, never keys (ADR 6)."], "teal", {}),
    ]
    h_mid = cards_at(c, xs, y_mid, cw, steps)
    y_bus = y_mid + h_mid + 50
    BUS_H = 40
    teal_bottom = y_bus + BUS_H + 24
    c.region(X0, y_mid - 38, WW, teal_bottom - (y_mid - 38), "The backend: FastAPI and the analysis graph (ADR 1, "
             "ADR 3)", "teal")
    # the bus: results on their way to the page
    bx0, bx1 = xs[2], xs[6] + cw
    c.rect(bx0, y_bus, bx1 - bx0, BUS_H, "teal", rx=6)
    c.text((bx0 + bx1) / 2, y_bus + 25, "**⑧ Server-sent events** (ADR 1): a group's results go to the page when "
           "that group has been checked, without waiting for the other groups (the timing is `analysis.py`'s; no "
           "record states it)", 14, "teal", anchor="middle")

    # -- bottom row: the page
    y_page = teal_bottom + 46
    y_bot = y_page + 40
    outs = [
        ("The player asks",
         ["Presses **Analyze position** (ADR 6).",
          "Or **Analyze every position** is on: off by default, it warns about usage, waits for a pause in "
          "navigation and runs one analysis at a time. It skips positions already analyzed, finished games and "
          "positions where an analysis failed (ADR 6).",
          "Or presses **Refresh** on one group (ADR 3; PLAN.md, phase 3).",
          "Or presses **Analyze this piece** on the Piece card: the selected piece's agent alone, in a group of its "
          "own (ADR 22; PLAN.md, phase 18)."], "brown", {}),
        ("Facts: in the panels before any click",
         ["Facts update on every position change (ADR 6).",
          "They appear in the panels without waiting for a model call (ADR 2).",
          "The board and facts are useful with no API key (ADR 2)."], "blue", {}),
        ("A · Denied before the call",
         ["The agent is left out of its group's prompt (ADR 5).",
          "The reasons are shown in the panel (PLAN.md, phase 4).",
          "Its facts are there without a model call (ADR 2)."], "red", {"dash": "7 5"}),
        ("B · Cache hit",
         ["The saved result is shown: no request. Returning to an analyzed position is instant and free (ADR 6).",
          "A saved denial comes back with its reasons, so the same reply is not paid for again (ADR 5)."],
         "teal", {}),
        ("C · The group's call fails",
         ["Its three panels show the error and keep their facts (ADR 3).",
          "One bad section does not discard the other two (ADR 3).",
          "Limit messages are built (PLAN.md, phase 3)."], "red", {"dash": "7 5"}),
        ("D · Denied after the call",
         ["The panel shows its facts and the reason (ADR 5).",
          "The denial is cached; **Refresh** asks for a new reply (ADR 5)."], "red", {"dash": "7 5"}),
        ("AI text in the panel",
         ["A summary, key points with fact IDs, cited lines of moves, and squares or arrows to highlight (ADR 3).",
          "Green, with a label; facts are blue (ADR 11)."], "green", {}),
    ]
    h_bot = cards_at(c, xs, y_bot, cw, outs)
    left = ("E · The player has already left the position",
            ["Results for a position the user has left are kept, because they are already paid for (ADR 6). The "
             "diagram's reading: kept means saved at step ⑦, so coming back is a cache hit (B)."])
    y_left = y_bot + h_bot + 44
    lx0 = xs[3]
    h_left = c.card(lx0, y_left, xs[6] + cw - lx0, left[0], left[1], accent="brown", dash="7 5", size=S)
    page_bottom = y_left + h_left + 24
    c.region(X0, y_page, WW, page_bottom - y_page, "The browser page (ADR 1)", "brown")

    # -- arrows
    ym = y_mid + 30
    for i, acc in enumerate(("teal", "blue", "violet", "teal", "green", "green")):
        c.arrow([(xs[i] + cw, ym), (xs[i + 1], ym)], acc)
    # the click
    c.arrow([(mid[0] + 70, y_bot), (mid[0] + 70, y_mid + h_mid)], "brown", label="the request (ADR 1)", lpos=0.78)
    # the five calls
    for px, acc, dash in zip(pxs, ("pink", "pink", "pink", "amber", "amber"), (None, None, None, "7 5", "7 5")):
        c.arrow([(mid[4], y_mid), (mid[4], y_fan), (px + pcw / 2, y_fan), (px + pcw / 2, reg_bottom - 30)], acc,
                dash=dash, both=True)
    c.label(mid[4] + 14 + 150, y_fan + 44, "request and reply, once per group", "pink", maxw=280)
    # down to the bus, and from the bus to the panels
    for i, acc, dash in ((2, "red", "7 5"), (3, "teal", None), (4, "red", "7 5"), (5, "red", "7 5"), (6, "green", None)):
        c.arrow([(mid[i], y_mid + h_mid), (mid[i], y_bus)], acc, dash=dash)
        c.arrow([(mid[i], y_bus + BUS_H), (mid[i], y_bot)], acc, dash=dash)
    for i, lab, acc in ((2, "A", "red"), (3, "B", "teal"), (4, "C", "red"), (5, "D", "red"), (6, "allowed", "green")):
        c.label(mid[i], y_page - 2 - 20, lab, acc)
    # left the position
    c.arrow([(mid[6], y_bot + h_bot), (mid[6], y_left)], "brown", dash="7 5")
    c.arrow([(mid[3], y_left), (mid[3], y_bot + h_bot)], "teal", dash="7 5")
    y = page_bottom + 26
    y += c.legend(X0, y, [
        ("box", "brown", "the player and the page"), ("box", "teal", "the backend and its cache"),
        ("box", "blue", "computed facts"), ("box", "violet", "policy checks"), ("box", "pink", "the model"),
        ("box", "green", "AI text"), ("box", "red", "denied or failed", "7 5"),
        ("box", "amber", "optional", "6 4"),
        ("arrow", "grey", "a request or a result"), ("arrow", "red", "a denial, a failure, or something kept back",
                                                     "7 5"),
    ]) + 30

    # -- the key
    c.heading(X0, y, "Key to the picture")
    y += 38
    key = [
        ["①", "The page asks for an analysis of the position: the player pressed **Analyze position**, the "
              "**Analyze every position** toggle fired, the player pressed **Refresh** on one group, or pressed "
              "**Analyze this piece** on the Piece card, which asks for the Piece group alone. Only categories with "
              "a panel on show are asked for.", "ADR 6; ADR 11; ADR 3 (Refresh works per group); ADR 1 (REST); "
                                                "ADR 22 (the Piece card's own button)"],
        ["②", "The facts are computed by code: python-chess and Stockfish. No model request.", "ADR 2; ADR 6"],
        ["③", "Every agent's policy decides before the call. Agents that pass are combined into one call per group; "
              "a card with nothing to say is left out.", "ADR 3; ADR 5, Checks; ADR 14"],
        ["④", "The cache is looked up for the group's AI text, by the group's facts, provider, model, prompt "
              "version, policy version and the provider's address. A **Refresh** asks for a new reply.",
         "ADR 6 (the key); ADR 5 (Refresh). That the lookup comes after the pre-checks is `analysis.py`'s order: no "
         "record says where it falls"],
        ["⑤", "One model request per group: 3, or 4 with a Reference card; in parallel, except one at a time with "
              "a model on this computer. The reply is one JSON object with a section per agent, each validated "
              "separately. The Piece card's button makes one request per piece.", "ADR 3; ADR 14; ADR 22"],
        ["⑥", "Every agent's policy decides on its section of the reply.", "ADR 5, Checks"],
        ["⑦", "The group's results are saved, a denial with its reasons.", "ADR 6; ADR 5"],
        ["⑧", "The results go to the page as server-sent events, and the panels show them.",
         "ADR 1. That each group is sent when it is ready is `analysis.py`'s: no record states it"],
        {"cells": ["A", "**Denied before the call:** the agent is left out of its group's prompt, and the panel "
                        "shows the reasons.", "ADR 5, Consequences; PLAN.md, phase 4"], "accent": "red"},
        {"cells": ["B", "**Cache hit:** the saved result is shown and no request is made. Returning to an analyzed "
                        "position is instant and free; a saved denial is shown again and not paid for again.",
                   "ADR 6, Consequences; ADR 5, Consequences"], "accent": "teal"},
        {"cells": ["C", "**The group's call fails:** its three panels show the error and keep their facts. One bad "
                        "section does not discard the other two.", "ADR 3, Consequences and Decision"],
         "accent": "red"},
        {"cells": ["D", "**Denied after the call:** the panel shows its facts and the reason. There is no automatic "
                        "retry; the denial is cached, and **Refresh** asks for a new reply.",
                   "ADR 5, Consequences"], "accent": "red"},
        {"cells": ["E", "**The player has already left the position:** the results are kept, because they are "
                        "already paid for.", "ADR 6, Decision"], "accent": "brown"},
    ]
    y += c.table(X0, y, [("Step", 90, {"bold": True}), ("What happens", 1900), ("Record", WW - 1990)], key, size=S,
                 anchor="analysis-key") + 44

    # ================================================================================== picture 2: one chat question
    y = band(c, X0, y, "One chat question: a second, smaller graph (ADR 3, Decision)")
    y += c.para(X0, y, WW,
                "Chat is a separate agent, with its own graph and policy (ADR 3). One question makes 1 model "
                "request, or 2 if it uses the tool, and one more when its first reply fails the post-check (ADR 3, "
                "as ADR 24 amends it). Nothing is cached: chat replies are not saved (ADR 3).",
                14.5, "muted") + 26
    G2, P2 = 40, 24
    INNER = 30                                     # between a region's edge and the next region
    cw2 = (WW - 6 * P2 - 2 * INNER - 5 * G2) / 8
    q_x = X0 + P2
    k_x = [q_x + cw2 + P2 + INNER + P2 + i * (cw2 + G2) for i in range(6)]
    a_x = k_x[5] + cw2 + P2 + INNER + P2
    m2 = [x + cw2 / 2 for x in k_x]

    y_prov = y + 40
    prov = ("The model: 1 request, or 2 if it uses the tool",
            ["All calls use the chat completions API, because not every provider offers OpenAI's Responses API "
             "(ADR 3).",
             "With a model that doesn't support tool calls, chat still works but cannot look up new lines (ADR 3).",
             "A model that refuses a schema or tools gets one more request without them (ADR 3)."])
    pv_x, pv_w = k_x[2], k_x[4] + cw2 - k_x[2]
    h_prov = c.card(pv_x + 22, y_prov, pv_w - 44, prov[0], prov[1], accent="pink", size=S)
    c.region(pv_x, y_prov - 34, pv_w, h_prov + 34 + 22, "The model: a provider's service, or a model on this "
             "computer", "pink")
    prov_bottom = y_prov + h_prov
    note = ("What chat is given",
            ["The current position, its facts and any finished panels (ADR 3).",
             "The facts of all nine topics, whatever is hidden (ADR 11), and of the Reference cards on show "
             "(ADR 14).",
             "The marks on the board (ADR 10).",
             "The selected piece's facts (ADR 22). A chat question about a piece was tried with a real key on "
             "2026.12.21 (PLAN.md, phase 18)."])
    c.card(k_x[0], y_prov, k_x[1] + cw2 - k_x[0], note[0], note[1], accent="blue", size=S, h=h_prov)

    y2 = prov_bottom + 22 + 84
    chat_steps = [
        ("① Facts",
         ["The position's facts, as for the panels (ADR 2).",
          "Code also works out whether the moves named in the question can be played and, where one reason is "
          "clear, why not (ADR 3)."], "blue", {}),
        ("② Pre-check",
         ["Chat's own policy, before the call: provider and model allowed; facts and tools limited to its own "
          "(ADR 5).",
          "It may use one tool, once per question (ADR 5)."], "violet", {}),
        ("③ Ask",
         ["The first request: the question, with up to six earlier ones. Those about another position are marked "
          "(ADR 3).",
          "The model answers, or asks for the tool."], "teal", {}),
        ("④ The tool: one line, played out",
         ["`analyze_line` is read-only: it plays out a line and returns the engine's view (ADR 3).",
          "Stockfish, not a model."], "blue", {}),
        ("⑤ Answer",
         ["The second request, with what the engine said.",
          "The graph has no path back to the tool, so a second lookup is impossible rather than only forbidden "
          "(ADR 3)."], "teal", {}),
        ("⑥ Post-check",
         ["Replies are checked before display, so they arrive whole (ADR 3).",
          "A move it names must be legal now or in the line it looked up, or be stated by a fact or by an earlier "
          "checked reply about the same position (ADR 5).",
          "What it claims must be so, and its hidden working must hold. A reply that fails is asked for once more, "
          "without the tool, and blocked if it fails again (ADR 24). Tested with a fake model; not tried with a "
          "real one.",
          "Its drawings have their own decision, `marks` (ADR 5, ADR 10)."], "violet", {}),
    ]
    ask = ("The player asks",
           ["A question about the position, such as \"What if I play Nf3?\" (PLAN.md, phase 5).",
            "The page sends it as one request (ADR 1)."])
    reply = ("⑦ The reply",
             ["Shown whole, in green (ADR 3, ADR 11).",
              "What Stockfish said about the line is shown under the reply, even if the reply is blocked (ADR 3).",
              "Not saved. The conversation ends when another game is loaded (ADR 3)."])
    h2 = max(max(c.card(0, 0, cw2, t, b, draw=False, size=S) for t, b, _, _ in chat_steps),
             c.card(0, 0, cw2, ask[0], ask[1], draw=False, size=S),
             c.card(0, 0, cw2, reply[0], reply[1], draw=False, size=S))
    for x, (t, b, acc, k) in zip(k_x, chat_steps):
        c.card(x, y2, cw2, t, b, accent=acc, h=h2, size=S, **k)
    c.card(q_x, y2, cw2, ask[0], ask[1], accent="brown", h=h2, size=S)
    c.card(a_x, y2, cw2, reply[0], reply[1], accent="green", h=h2, size=S)
    ly1, ly2, ly3, ly4 = (y2 + h2 + d for d in (40, 84, 128, 172))    # the lanes under the row
    r_bottom = ly4 + 34
    r_top = y2 - 38
    c.region(X0, r_top, cw2 + 2 * P2, r_bottom - r_top, "The browser page", "brown")
    c.region(k_x[0] - P2, r_top, k_x[5] + cw2 + P2 - (k_x[0] - P2), r_bottom - r_top, "The backend: the chat graph "
             "(ADR 3)", "teal")
    c.region(a_x - P2, r_top, cw2 + 2 * P2, r_bottom - r_top, "The browser page", "brown")
    yr = y2 + 30
    c.arrow([(q_x + cw2, yr), (k_x[0], yr)], "brown")
    for i, acc in enumerate(("blue", "violet", "teal", "blue", "teal")):
        c.arrow([(k_x[i] + cw2, yr), (k_x[i + 1], yr)], acc)
    c.arrow([(k_x[5] + cw2, yr), (a_x, yr)], "green")
    # the two requests
    c.arrow([(m2[2], y2), (m2[2], prov_bottom)], "pink", both=True, label="request 1")
    c.arrow([(m2[4], y2), (m2[4], prov_bottom)], "pink", both=True, label="request 2")
    # no lookup: ask -> post-check
    c.arrow([(m2[2], y2 + h2), (m2[2], ly1), (m2[5] - 60, ly1), (m2[5] - 60, y2 + h2)], "teal",
            label="no lookup: straight to the check, 1 request", lpos=0.5)
    # what the engine said goes to the page whatever the check decides
    c.arrow([(m2[3], y2 + h2), (m2[3], ly3), (a_x + cw2 / 2, ly3), (a_x + cw2 / 2, y2 + h2)], "blue",
            label="what Stockfish said: shown even if the reply is blocked", lpos=0.42)
    # denied after
    c.arrow([(m2[5] + 60, y2 + h2), (m2[5] + 60, ly2), (a_x + cw2 / 2 - 80, ly2), (a_x + cw2 / 2 - 80, y2 + h2)], "red",
            dash="7 5", label="denied after: the reply is blocked", lpos=0.5)
    # denied before
    c.arrow([(m2[1], y2 + h2), (m2[1], ly4), (a_x + cw2 / 2 + 80, ly4), (a_x + cw2 / 2 + 80, y2 + h2)], "red",
            dash="7 5", label="denied before: no request is made", lpos=0.3)
    y = r_bottom + 30

    # ================================================================================== the graphs, read from the code
    y = band(c, X0, y, "ADR 3's two sketches against the graphs the code builds (the diagram's own comparison)",
             status="built")
    y += c.para(X0, y, WW,
                "The build reads every `add_node`, `add_edge` and `add_conditional_edges` call of "
                "`backend/ace/graph/analysis.py` and `chat.py` and fails if one changes. **The order is the same "
                "in both sketches and both graphs.** The differences are in the names, in the fourth and fifth groups, and in "
                "where the cache and the post-checks sit. The third column is the diagram's, not a record's.",
                14.5, "muted") + 20
    half = (WW - 40) / 2
    cols = [("ADR 3's sketch", 250, {"bold": True}), ("The code's node", 290), ("How they compare", half - 540)]
    c.text(X0, y + 16, "Analysis", 16, "teal", bold=True)
    c.text(X0 + half + 40, y + 16, "Chat", 16, "teal", bold=True)
    y += 30
    ha = c.table(X0, y, cols, [list(row) for row in SKETCH_TO_CODE_ANALYSIS], size=S)
    hc = c.table(X0 + half + 40, y, cols, [list(row) for row in SKETCH_TO_CODE_CHAT], size=S)
    ya = y + ha + 14
    yc = y + hc + 14
    ya += c.para(X0, ya, half, "**Edges, as the code builds them.** The outer graph: "
                 + edge_words([e for e in r["a_edges"] if e[0] in ("START", "facts")]) + "; `before` → each of "
                 + ", ".join(f"`{g}`" for g in GROUPS) + " or `END` (conditional: only groups with an agent that "
                 "passed); each group → `END`. Inside a group: " + edge_words(r["g_edges"]) + ".", S, "muted")
    yc += c.para(X0 + half + 40, yc, half, "**Edges, as the code builds them.** " + edge_words(r["c_edges"])
                 + ". **Nothing leads to `look_up` except `ask`, and `look_up` cannot be reached from itself**: "
                 "the build works this out from the edges, which is ADR 3's \"no path back to the tool\". **One edge "
                 "goes back, `again` → `after`** (ADR 24). `_after` takes the way to `again` only while the count of "
                 "tries is under `TRIES`, which is 2, and `_again` asks without the tool: so a question has two "
                 "replies at most and still one lookup. The build holds those lines of `chat.py`; it does not run "
                 "them.", S, "muted")
    yc += 10
    yc += c.para(X0 + half + 40, yc, half, "**A model on this computer.** `analysis.py` still sets "
                 "`max_concurrency` to 1 when the provider's address is local, which is ADR 3's \"one at a time\". "
                 "The build expects those two lines.", S, "muted")
    y = max(ya, yc) + 40

    # ================================================================================== ADR 3, section by section
    y = band(c, X0, y, "ADR 3, section by section", status=r["adrs"][2]["status"].lower(),
             extra="ADR 14 adds three optional agents and a fourth grouped call. ADR 22 adds an agent for the "
                   "selected piece and a fifth call, made only on request")
    col3 = (WW - 2 * 36) / 3
    ya = y
    ya += c.card(X0, ya, col3, "Context", [r["3ctx"]], accent="grey", size=S, bullets=False) + 16
    ya += c.card(X0, ya, col3, "Decision", [f"**{ADR3_LEAD}**"], accent="teal", size=S, bullets=False) + 16
    ya += c.card(X0, ya, col3, "Decision: the analysis graph, as the record sketches it", sketch(SKETCH_ANALYSIS),
                 accent="teal", size=13, bullets=False) + 16
    ya += c.card(X0, ya, col3, "Decision: the chat graph, as the record sketches it", sketch(SKETCH_CHAT),
                 accent="teal", size=12, bullets=False) + 16
    ya += c.card(X0, ya, col3, "Alternatives", r["3## Alternatives"], accent="grey", size=S)
    yb = y
    yb += c.card(X0 + col3 + 36, yb, col3, "Decision: analysis (the seven bullets)", r["3analysis"], accent="teal",
                 size=S) + 16
    yb += c.card(X0 + col3 + 36, yb, col3, "Consequences", r["3## Consequences"], accent="grey", size=S)
    yc = y
    yc += c.card(X0 + 2 * (col3 + 36), yc, col3, "Decision: chat (the paragraph and its seven bullets)",
                 [r["3chat_lead"]] + r["3chat"], accent="teal", size=S)
    y = max(ya, yb, yc) + 44

    # ================================================================================== ADR 6
    y = band(c, X0, y, "ADR 6: when an analysis runs, and what the cache keeps", status=r["adrs"][4]["status"].lower())
    ya = y
    ya += c.card(X0, ya, col3, "Context", [r["6ctx"]], accent="grey", size=S, bullets=False) + 16
    ya += c.card(X0, ya, col3, "Decision: the six bullets", r["6dec"], accent="teal", size=S)
    xb = X0 + col3 + 36
    yb = y
    c.text(xb, yb + 16, "Decision: the three kinds of result in the cache (ADR 6's table, whole)", 16, "teal",
           bold=True)
    yb += 30
    yb += c.table(xb, yb, [("Cache", 330, {"bold": True}), ("Key", col3 - 330)],
                  [list(row) for row in ADR6_CACHE], size=S, accent="teal", anchor="cache-keys") + 14
    for p in r["6after"]:
        yb += c.para(xb, yb, col3, p, S) + 8
    xc = X0 + 2 * (col3 + 36)
    yc = y
    yc += c.card(xc, yc, col3, "Consequences", r["6## Consequences"], accent="grey", size=S) + 16
    yc += c.card(xc, yc, col3, "Alternatives", r["6## Alternatives"], accent="grey", size=S)
    y = max(ya, yb, yc) + 44

    # ================================================================================== requests and costs
    y = band(c, X0, y, "Requests and costs, in the records' own words")
    y += c.para(X0, y, WW, "Each row is quoted, and the build fails if the words are no longer in the file. The "
                "diagram adds no number of its own.", 14.5, "muted") + 18
    left_w = 1900
    hl = c.table(X0, y, [("Where", 360, {"bold": True}), ("What it says", left_w - 360)],
                 [[where, words] for _, where, words in COSTS], size=S, anchor="costs")
    xr = X0 + left_w + 40
    wr = X1 - xr
    yr = y
    c.text(xr, yr + 16, "PLAN.md, Architecture: the table, whole", 16, "ink", bold=True)
    yr += 30
    yr += c.table(xr, yr, [("Group", 190, {"bold": True}), ("Panels", 250), ("Model requests", wr - 440)],
                  [list(row) for row in PLAN_GROUPS], size=S, anchor="groups") + 30
    c.text(xr, yr + 16, "ADR 11: hiding also affects the analysis (the table, whole)", 16, "ink", bold=True)
    yr += 30
    yr += c.table(xr, yr, [("Hidden", 230, {"bold": True}), ("Effect", wr - 230)],
                  [list(row) for row in ADR11_HIDING], size=S, anchor="hiding") + 14
    yr += c.para(xr, yr, wr, "Chat still gets the facts of all nine topics, whatever is hidden (ADR 11).", S, "muted")
    y = max(y + hl, yr) + 44

    # ================================================================================== PLAN.md
    y = band(c, X0, y, "What the plan says is built and tested (PLAN.md, phases 3 to 6 and Testing)", status="built")
    specs = []
    for h, items, done in r["phases"]:
        specs.append((f"Phase {h[4:]}", [("✓ " if t else "☐ ") + text for t, text in items] + [done], "teal",
                      {"bullets": False}))
    specs.append(("Testing", r["testing"], "teal", {"status": "tested", "status_extra": "with a fake model"}))
    cwp = (WW - 4 * 30) / 5
    h = max(c.card(0, 0, cwp, t, b, draw=False, size=S, **k) for t, b, _, k in specs)
    for i, (t, b, acc, k) in enumerate(specs):
        c.card(X0 + i * (cwp + 30), y, cwp, t, b, accent=acc, h=h, size=S, **k)
    y += h + 18
    y += c.para(X0, y, WW, "The plan's Testing list names a live check: \"one full run each on Mammouth and Groq: load a "
                "PGN, analyze, ask a question, export.\" Since 2026.12.18 README.md names Groq among the providers "
                "run with real models, and the plan's Open questions say analysis, chat and the bot opponent worked "
                "with it. No record says a PGN was loaded or a game exported in that run.", 14, "muted") + 30
    return c

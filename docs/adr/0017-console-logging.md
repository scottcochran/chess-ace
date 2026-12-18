# 17. Log to the console at five levels

- **Status:** Accepted (2026-12-17). [ADR 18](0018-log-in-the-browser-console.md) lets the page show this log in the browser's console
- **Date:** 2026-12-17

## Context

The backend printed little: a line for each model call, a line when a policy blocked something, a few warnings at start, and uvicorn's own list of requests. A policy that allowed something left no trace. Nor did a call to Lichess, a saved result used in place of a model call, or the engine.

The repository is a demonstration of agents scoped by policy. Someone running it should be able to watch each policy being asked and what it answered.

An earlier decision limits what a log may hold. [ADR 4](0004-model-providers-and-keys.md) says keys are never logged. A log line that repeats a request, a provider's error or a model's settings could break that.

## Decision

**The backend logs to the console with Python's `logging`, at five levels, chosen with `ACE_LOG_LEVEL`. Every policy invocation, every model call, every call to Lichess and every request to the backend is logged.**

### Levels

`ACE_LOG_LEVEL` names the lowest level shown. The default is `INFO`. A name that is not in this table is ignored, with a warning.

| Level | Meaning | Shown by default |
|---|---|---|
| `ERROR` | Something failed and a result was lost: a request that crashed, a policy that could not decide | Yes |
| `WARNING` | Something is degraded or was refused, and the app carries on: a failed model call, Lichess unreachable, Stockfish missing, a caller that is not allowed | Yes |
| `INFO` | One line for each event: a request, a policy decision, a model call, a call to Lichess | Yes |
| `DEBUG` | How an event went: positions, counts, sizes, cache keys, which agents were asked. No text written by the user or the model | No |
| `TRACE` | Whole inputs and outputs: prompts, replies, policy input and results, request bodies | No |

`TRACE` is this project's own level, below `DEBUG`. Python has no such level; it is registered as level 5. `CRITICAL` is not used: nothing the backend does is worse than a lost result.

### What is logged

| Event | `INFO` | `DEBUG` adds | `TRACE` adds |
|---|---|---|---|
| A policy invocation | The agent, the check and the result: `policy material/pre: allow (0.4 ms)`, or `deny` with the policy's reasons | The shape of the input: its keys and how long each part is | The input and the policy's output, whole |
| A model call | Provider, model, which call, tokens in and out, and the time | The number of messages and their length | Each message sent, the reply, and any tool the model asks for |
| A request to the backend | Method, path, status and time | The position and counts for analysis and chat; why a request was refused | The request's body, except for settings |
| A call to Lichess | Address, status, time and size | The position looked up | The reply |
| The engine | Stockfish starting | Each search: position, number of lines, time, or that it came from the cache | The lines found |
| Saved results | A saved analysis used in place of a model call; saved results cleared | Cache keys; whether a result was saved | |
| Chat | The outcome, and each engine lookup the model asked for | The moves looked up; the reply's length | |
| Settings | Provider and model chosen; that a key was entered or forgotten | | |
| Start | What is ready: provider, model, Stockfish, the policy bundle's revision | The bundle's path and number of entrypoints | |

- **Every policy invocation is logged, allowed or not.** An analysis of all nine panels logs 18 decisions. A denial is `INFO`, not a warning: blocking is the policy working. A policy that fails to decide is an `ERROR`, with the traceback.
- **A failed model call is a `WARNING`** with the kind of error and the status code. A reply that was cut off, or that has no usable section for an agent, is a `WARNING` too.
- **A refused caller** (status 403, 411 or 413) is a `WARNING`. A status of 500 or more is an `ERROR`. Requests for the page's own files are `DEBUG`.
- **One ID for each request.** Every line logged while a request is handled carries the same six-character ID, so the policy decisions and model calls of one analysis can be told from another's.

### Format

```text
21:35:10 INFO    72311c ace.policy.guard: policy material/pre: allow (0.4 ms)
```

Time, level, request ID (`-` outside a request), the module, and the message. The log goes to standard error. Nothing is written to a file.

### Keys

No key is logged at any level. Four things enforce it:

- **Settings requests are never shown.** The body of a request to `/api/v1/settings` can hold a key, so it is not logged even at `TRACE`. A refused settings value is not logged either, because it could be a key typed into the wrong field.
- **The provider's own error text is never logged.** It can repeat part of a key. Only the kind of error and the status code are.
- **Known keys are replaced.** Every key the backend holds is registered, and any log record whose text holds one has it replaced with `[key hidden]`, whatever printed it. This is a second defence, not the first.
- **Other libraries stay at `WARNING`.** The model and HTTP libraries can log requests in full at their own debug levels. Their output is not checked for keys, so `ACE_LOG_LEVEL` does not lower their level.

A test runs an analysis and several settings requests at `TRACE` and fails if the key appears in any record.

### Not included

- **A log file, rotation or JSON lines.** The console is enough for an app run by one person. Redirect standard error to keep a log.
- **The page.** It logs nothing. Each of its calls appears in the backend's log.
- **The policy build.** `uv run ace-policies` prints OPA's own output, as before.

**Amended by [ADR 21](0021-multi-user-cloud-deployment.md):** a hosted copy refuses `TRACE` and uses `DEBUG`, adds `u:` and a short hash of the signed-in user to the request's ID, and logs the health address at `DEBUG`.

## Consequences

- At `INFO` the console shows one line for each policy decision. That is many lines for one analysis, and it is the point of the demonstration.
- `TRACE` puts the user's questions, loaded games and the model's replies on the console. The backend warns of this when it starts at `TRACE`.
- `TRACE` lines are cut off at 20,000 characters for each value.
- Uvicorn's own request lines are turned off, because the backend logs requests itself. Uvicorn's start and stop lines remain.
- Importing the logging module changes how every log record in the process is made, so that key replacement holds for any handler.
- Two lines that said a policy had blocked something were removed from the analysis and chat code: the policy's own line now says it.
- A new log line that holds text from a user or a model belongs at `TRACE`. Nothing checks that.

## Alternatives

- **Keep uvicorn's request log:** less code. It has no request ID and a different format, and can't show the time taken.
- **Log policy decisions at `DEBUG`, and only denials at `INFO`:** a quieter default. The decisions that allow are half of what the policies do.
- **A structured logging library such as structlog:** key-value lines that a tool can read. One more dependency, for a console read by a person.
- **Call the lowest level `DEBUG` and split by logger name:** no custom level. Whole prompts and bodies would then appear whenever someone turns on `DEBUG` to see timings.
- **Log to a file as well:** a record that survives the terminal. It would hold the user's games and questions on disk, and need a place and a size limit.

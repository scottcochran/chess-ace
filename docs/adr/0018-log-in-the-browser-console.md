# 18. Show the backend's log in the browser's developer console

- **Status:** Accepted (2026-12-17)
- **Date:** 2026-12-17

## Context

[ADR 17](0017-console-logging.md) sends the backend's log to the terminal the backend runs in. It says of the page: "It logs nothing."

Someone using the app looks at the browser, not the terminal. To see a policy decision beside the panel it allowed or blocked, they have to arrange two windows. When the backend was started by something else, such as a script or an assistant, there may be no terminal to look at.

The browser already has a console, with a filter for each level and a search box.

## Decision

**The backend offers its log as a stream, and the page prints each line in the browser's developer console when a setting is on. The setting is off by default.**

### The stream

- **Address:** `GET /api/v1/logs`, as server-sent events, the mechanism the analysis stream already uses.
- **Content:** the same lines the terminal shows, at the level `ACE_LOG_LEVEL` allows. There is no second level setting: the browser's own filter narrows what is seen.
- **One event for each line**, as JSON. Lines are numbered from 1 since the backend started:

  ```json
  {"id": 41, "time": "21:35:10", "level": "INFO", "request": "72311c", "logger": "ace.policy.guard", "message": "policy material/pre: allow (0.4 ms)"}
  ```

- **Earlier lines first.** The backend keeps its last 200 lines in memory. A new reader gets those, marked as earlier, then each new line as it is logged. So the lines from when the backend started can still be read.
- **A reader that reconnects gets only what it missed.** The browser sends the number of the last line it saw, and the backend sends the kept lines after it.
- **A quiet stream says it is still there** every 15 seconds, with a comment the page ignores.
- **A slow reader loses lines, never slows the backend.** Each reader has a queue of 1,000 lines. When it is full the oldest are dropped, and the reader is told how many.
- **At most four readers at once.** A fifth is refused with status 429.
- **Readers are let go when the backend is asked to stop.** An open stream would otherwise keep it running.

### The page

- **The setting:** **Show the backend's log in the browser console**, under **Settings**. It is off by default and remembered in the browser, like the layout. While it is off the page does not connect.
- **Each line is printed with the console method for its level**, so the browser's level filter works:

  | Level | Console method |
  |---|---|
  | `ERROR` | `console.error` |
  | `WARNING` | `console.warn` |
  | `INFO` | `console.info` |
  | `DEBUG` and `TRACE` | `console.debug` |

- **The text is the terminal's line**, after the word `ace`, so the lines can be searched for and told from the browser's own:

  ```text
  ace 21:35:10 INFO    72311c ace.policy.guard: policy material/pre: allow (0.4 ms)
  ```

- **If the stream breaks**, the page says so once in the console and tries again, as the browser's event stream does by itself.
- **The page still logs nothing of its own.** It prints the backend's lines and adds none about what the page did.

### Keys and callers

Nothing new protects the stream, because what protects the log and the API already covers it:

- **Keys:** a key is replaced when a log record is made, before any handler sees it, and settings requests are never logged (ADR 17). The stream carries the records the terminal prints.
- **Callers:** the stream is behind the same check as the rest of the API ([ADR 1](0001-local-web-app.md)): only this computer's own page may call it. Another website that tries is refused, and the refusal is logged.

A test reads the stream at `TRACE` while an analysis and settings requests run, and fails if the key appears.

### The stream's own request

The stream is one long request. It is logged like any other when it ends, at `DEBUG`, as are a reader joining and leaving. A refused fifth reader is a `WARNING`. The lines the stream carries are not logged again.

### What changes in ADR 17

Its "Not included" section says the page logs nothing and that each of its calls appears in the backend's log. That stays true of the page's own events. The page can now show the backend's log.

**Amended by [ADR 21](0021-multi-user-cloud-deployment.md):** a hosted copy refuses the stream and does not show the setting, because the log holds every user's requests.

## Consequences

- With the setting on, every log line is sent to the browser as well as the terminal. At `TRACE` that includes whole prompts and replies, so the traffic between the backend and the page grows.
- `TRACE` text, which holds the user's games and questions, now also appears in the browser's console, where a browser extension with access to the page can read it. The setting's label says what it shows.
- The backend keeps 200 lines in memory, at most 20,000 characters for each value in a line.
- The browser's console is cleared when the page reloads, unless its own "preserve log" option is on. The 200 earlier lines are then printed again.
- A browser limits how many connections one page keeps open to one address. The log stream uses one of them for as long as the setting is on.
- In development, the stream passes through Vite's proxy, as the analysis stream does.

## Alternatives

- **A log panel in the page:** visible without opening the developer tools. It needs its own filter, search and layout, which the console already has.
- **Attach each request's log lines to its reply:** no extra connection. Lines logged outside a request, such as the start and the engine, would never arrive, and the analysis stream would need a second kind of event.
- **A WebSocket:** two-way, so the page could ask for a level. Nothing here needs the second direction, and server-sent events are already in use.
- **The page asks for new lines every second:** simpler to write. Lines arrive late and in bursts, and an idle page keeps asking.
- **On by default:** nothing to find and turn on. Every open page would then hold a stream that most people never read.
- **A separate level for the stream:** `INFO` in the terminal and `TRACE` in the browser, or the reverse. One more setting to explain, when the browser can already hide levels.

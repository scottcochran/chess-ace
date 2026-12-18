# Security policy

ACE Chess Tutor runs on your own computer. Its backend answers only the page it serves, on `127.0.0.1`, and holds the
model provider's key you give it. [ADR 4](docs/adr/0004-model-providers-and-keys.md) says how keys are handled and
[ADR 5](docs/adr/0005-opa-policy-per-agent.md) how the AI's text is checked before it is shown.

## What to report

- A way for a key to reach a log, the cache, the browser, a policy's input or any service but its own provider.
- A way for another website, or another computer, to call the backend.
- A way for a loaded file, a Lichess link or a model's reply to make the backend read or write files, or reach an
  address it was not meant to.
- AI text that reaches the page without passing its policy.

## How to report

Report it privately: on this repository's **Security** tab, choose **Report a vulnerability**. Please don't open a
public issue or pull request for it.

This is one person's project, with no release of the app and no supported version: the fix goes to `main`. You should
hear back within two weeks.

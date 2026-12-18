# 4. Default to Mammouth, with Groq as the free option

- **Status:** Accepted (2026-12-17)
- **Date:** 2026-12-17

## Context

The original requirement was a free model API by default, plus support for other providers and keys. Groq's documentation appears to show a free limit of 100 requests a day per model, which is about 33 positions. Mammouth is a paid service with an OpenAI-compatible API and about 30 models. Its plans include some API credit.

## Decision

**Mammouth is the default, and Groq is the free option.** This replaces "free by default".

| Preset | Starting model | Key |
|---|---|---|
| Mammouth (default) | `gpt-6-luna` | Required, paid |
| Groq | `openai/gpt-oss-120b` | Required, free |
| Ollama | `gpt-oss:20b` | None, runs locally |
| OpenRouter, Gemini, OpenAI, Anthropic | Chosen in settings | Required |
| Custom OpenAI-compatible URL | Chosen in settings | Depends on the service |

**Keys**

- Keys come from `.env` or the settings screen. Keys entered on screen are held in backend memory and are lost on restart.
- Keys are never logged, cached, sent to OPA or returned to the browser.
- Each key is tied to its provider and is sent only to that provider's URL. Custom URLs must use HTTPS unless they are on this machine.
- Changing the custom URL drops the key entered for the old one. `ACE_CUSTOM_KEY` is used only with `ACE_CUSTOM_URL`.
- OpenAI's library also reads an organization and project ID from the shell. Only OpenAI gets those.

**Replies and limits**

- Every reply is validated against the schema, whatever the provider. Schema-constrained output is used where a provider supports it.
- Every provider uses the chat completions API, except OpenAI, whose newer models need the Responses API for tools.
- Ollama ignores `tool_choice`, so the tool is left out once chat has used it.
- A model on this computer gets one call at a time and a longer time limit, because three at once can use up its memory.
- There is no request queue or quota tracking. When a limit is reached, the panels say so and give the wait time if the provider supplies one.

**Amended by [ADR 21](0021-multi-user-cloud-deployment.md):** on a hosted copy each signed-in user has their own provider, model and keys, held in memory under that user. Keys from the environment are not read there, and Ollama and the custom address are not offered.

## Consequences

- A new user needs a key before AI text works. Setup offers Groq to anyone who doesn't want to pay.
- A position costs about $0.002 on `gpt-6-luna`. Phase 3 measured about 3.2K tokens in and 3K out, at $0.10 and $0.50 per million.
- Mammouth doesn't document guaranteed JSON output, but it works with `gpt-6-luna`: all 18 test replies matched the schema. If a model refuses a schema, the backend asks once more without one.
- Valid JSON can still hold wrong statements. In trials the model sometimes mixed up the two sides or misjudged a plan, so the page warns users to check the commentary against the facts.
- Mammouth's terms restrict making the service available to third parties, so each user brings their own key.

## Alternatives

- **Groq by default:** free, but with a low daily limit.
- **Ollama by default:** no key or quota, but slower.
- **Request queue and quota display:** too much machinery for the benefit.

## Sources

- [Mammouth API quick start](https://info.mammouth.ai/docs/api-quick-start/)
- [Mammouth terms](https://info.mammouth.ai/docs/terms-of-service/)
- [Groq rate limits](https://console.groq.com/docs/rate-limits). The page doesn't clearly say which plan its table covers.

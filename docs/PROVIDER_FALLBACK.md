> Latest authoritative recheck: OpenRouter free-only inference returned HTTP 429 daily cap; Hugging Face authenticates but inference credit is unverified. See CURRENT_STATUS.md and docs/evidence/provider-access-recheck.json. Historical preparation below is preserved.

# Prepared fallback, not an active provider switch

Checked 26 December 2026. The current candidate remains Groq GPT-OSS-120B. Its completed trials and credential epochs stay intact. OpenRouter and Hugging Face findings below are contingency planning, not live performance measurements.

OpenRouter lists `openai/gpt-oss-120b:free` with zero token price. Keeping the same model family is a reasonable first compatibility test; it is not proof of equivalent inference, routing, latency or accuracy. [Model page](https://openrouter.ai/openai/gpt-oss-120b:free). Free variants currently allow 20 requests/minute, with a 50/day ceiling for accounts below the documented credit-purchase threshold and 1,000/day at the higher tier. Account-specific availability must be checked. No credit purchase is authorised. [Limits](https://openrouter.ai/docs/api_reference/limits).

Structured output support varies by endpoint. Require all request parameters, validate output locally, disable endpoint fallback and pin a verified provider before a comparative batch. [Structured outputs](https://openrouter.ai/docs/guides/features/structured-outputs). The staged adapter also caps prompt, completion and request prices at zero. [Routing controls](https://openrouter.ai/docs/guides/routing/provider-selection).

Hugging Face currently documents no included inference credits for free accounts; purchased credits or an eligible subscription are needed. The older workspace token previously encountered a billing requirement. Do not assume a new token alone supplies inference credit. [Pricing](https://huggingface.co/docs/inference-providers/pricing). GPT-OSS-120B is supported by Inference Providers, but endpoint/schema support and access still require a separate preflight. [GPT-OSS guide](https://huggingface.co/docs/inference-providers/guides/gpt-oss).

## Local preparation completed

`revisions/openrouter-v5/` contains provider/configuration/checkpoint overlays derived from transport v2; it does not include the separate exclusive-transport v4 hypothesis. `.runtime/candidate-openrouter-v5` is a credential-free runnable workspace with no copied results. `tools/openrouter_run.py` defaults to a plan, blocks competing live evaluation, accepts only the named free model, requires a successful separate live smoke and pinned route before its full benchmark, and passes a locally configured key only into the child environment. No OpenRouter API request has been made, and no OpenRouter key is currently configured.

When capacity is actually blocked and the user supplies OPENROUTER_API_KEY locally, the agent can run the preflight itself. Do not put the secret in chat. Any fallback result set must be labelled OpenRouter and compared on its own completed matched units. Do not merge new-provider outcomes into the Groq batch or rerun Groq failures until they pass. Paid models, plugins, top-ups and billing changes require explicit user agreement.

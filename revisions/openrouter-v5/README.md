# Staged OpenRouter fallback v5

Provider-only branch from transport v2, not from the exclusive v4 hypothesis. It adds an OpenRouter configuration and OpenAI-compatible endpoint while retaining the v2 strict wire/local validation. No current Groq results use this code; no OpenRouter request has been made.

The adapter accepts only `openai/gpt-oss-120b:free`, requires all requested parameters, disables endpoint fallback, and caps prompt/completion/per-request price at zero. It requests low effort and excludes reasoning output. It records returned provider/model when available. Before a comparative evaluation, verify availability and structured output support, pin the actual provider slug with OPENROUTER_PROVIDER, record routing in new-batch provenance, and create a separate provider-labelled result set. No paid-model fallback or paid plugin is configured.

Do not use this code inside the frozen candidate v2 workspace. Endpoint availability, structured-output enforcement and latency still need live validation using a locally configured OpenRouter key. A free model being listed is not proof of available account capacity.

Checkpoint-only changes also preserve the pinned route in run_all identity and recognise explicit OpenRouter daily free limits. These do not alter agent/tool behaviour.

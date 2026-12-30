# Transport resilience v23

Isolated continuation of v22. Socket/connection/URL transport errors are explicitly retryable without inventing an HTTP status. Existing agent retry limits (two retries), call budgets and effect gates remain unchanged; every failed attempt remains logged with unknown token usage. HTTP400 configuration errors do not become transport retries. New runtime uses an explicitly recorded120-second request timeout; it does not change v22 or its measurements. No model/provider fallback or case-specific answers.

Offline/live validation pending. Earlier common benchmark is v21 and workflow proof is v22; do not report them as new v23 runs.

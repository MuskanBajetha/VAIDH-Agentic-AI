# Offline diagnosis after quota pause

Observed 26 December 2026, approximately 09:37 IST. The original runner exited after the fourth daily-quota rejection on common-repeat/baseline/C10/3. Completed checkpoints remain intact. The earlier audit described a running process; refresh the audit for current status. No new key, provider change, spending or live diagnostic call has been used.

## Confirmed findings

The selected baseline checkpoints contain 17 HTTP 400 model-call errors across 8 trials. In the inspected initial C10 trial, all three attempted model calls fail `json_validate_failed`: fields intended inside `final` appear as forbidden top-level properties. These are generated-output schema failures, not evidence that the API key is invalid. Full provider rejected generations are deliberately not retained; exact reconstruction of those outputs is unavailable.

`vaidh/llm.py` defines an agent-step root with exactly plan, decision, actions and final; final is nullable and contains facts_json/evidence/answer/outcome. It requests strict JSON-schema mode for the configured GPT-OSS model. `vaidh/agent.py` allows at most two output-format repairs. Therefore a case can consume three failed requests and finish without a tool effect; this matches the inspected C10 initial result. Successful cases show the transport is not universally broken. The code inspection does not prove a single root cause for every failed trial.

## Safe next actions

1. Preserve this evaluation identity and all original failures. Account access/quota is the current execution blocker. Resume the same batch only after actual quota availability; restarting repeatedly while the cap remains exhausted wastes requests and adds no evidence.
2. Investigate a future transport revision in a separate code copy/evaluation identity. Candidate approaches include a single fixed root with a discriminating step kind and non-null final fields, or a clearer complete wire-format example. These are hypotheses, not implemented fixes or verified improvements. Do not change prompt conditions halfway through the original batch.
3. Before any live comparison, verify request shape, wire decoding, semantic action/final exclusivity, malformed argument handling, failure accounting and permission boundaries offline. Then use a bounded real-provider smoke trial and compare original versus revised transport with identical inputs/settings. No claims of improved model performance until measured.
4. Do not silently classify generated schema failures as retryable infrastructure and discard their original failures. Report transport error frequency, recovery success, costs/unknown usage and actual task outcome separately.
5. If later final-test feedback informs a fix, label its results post-fix and do not describe them as unseen evaluation.

No implementation change has been applied to the frozen batch. A new API key within the same organisation does not create additional account quota; the handoff also prohibits rotating keys/accounts to evade provider quotas.

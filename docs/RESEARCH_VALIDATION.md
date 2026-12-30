# Research validation ? 26 December 2026

The user explicitly approved research validation and transfer of the assignment's supplied public judgments and fictional case passages to OpenRouter ? Nvidia. That approval resolves the earlier source-egress blocker. The prepared payload excludes credentials, actor metadata and raw model prompts. Its public source editions and synthetic matter documents were locally verified before transmission. Nvidia is currently listed by OpenRouter as retaining prompts and permitting training: https://openrouter.ai/providers. OpenRouter documents provider-specific policies at https://openrouter.ai/docs/guides/privacy/provider-logging. This is not zero-retention, and no real client records should be substituted into the approved synthetic-source workflow.

## Observed development results

| Revision | Observed outcome | What it establishes |
|---|---|---|
| v12 source anchors | R01 abstained with a meta-plan after 5 model calls and 18 successful tool calls | Retrieval occurred; a useful final answer did not |
| v13 separate writer | One writer call reused the same 11 source blocks; substantive answer, 7 claims, 4 exact quote matches | The dedicated writer can answer the question; citation quality remains weak |
| v13 separate source review | Independent call of the same Nvidia model covers 4/4 stated criteria but accepts only 1/7 claim/citation dispositions; 6 uncertain | Bounded AI-assisted review, not human expertise or proof of legal correctness |
| v14 extractive citations | 152 offline checks pass; sole live writer call exhausted 4096 output tokens and returned incomplete JSON | Unscored format failure; partial output is not a valid result |
| v15 bounded synthesis | 155 offline checks pass in the actual isolated runtime; no live model call | Staged output-bounds and strict-parser fix, not a demonstrated live improvement |

V13 is a writer-only recovery of a known development failure, not another independent end-to-end retrieval trial. Original v12 result hash remains unchanged. No result is merged into original v1/v2 success rates. Neither the recovered answer nor the separate reviewer is given supplied scoring references. The review criteria are qualified rule, competing interpretation, disputed matter facts and missing evidence.

The recovered answer rejects an automatic no-dues-certificate bar, discusses the competing voluntary-settlement interpretation, distinguishes Aster/Horizon assertions from findings, and identifies bank/payment/certificate/signing-context evidence. It is limited to the supplied historical texts and fictional matter; current law is not verified. Its malformed/shortened quotes remain visible. The synthetic-document disclaimer cited for a legal proposition is semantically irrelevant even though it matches exactly. Other rejected/uncertain propositions can be ambiguous when they merely lack proof rather than being contradicted. Claim support must be reviewed separately from verbatim matching.

V14 supplies 155 deterministic exact quotation choices from the same 11 observed blocks. A strict schema makes the writer choose a quotation ID and local code supplies original text and offsets. This addresses quotation rewriting, not semantic entailment. V14's truncated output still contains incomplete material and is never converted into a passing result.

V15 limits the final answer and counts/lengths of claims, structured facts and follow-ups, retains provider finish_reason, and rejects truncated whole JSON rather than finding a valid nested object. The eight-claim bound may omit material issues and still requires coverage review. No provider quality or performance improvement is claimed until a fresh separately labelled call succeeds and its evidence is checked.

## Capacity and next execution

Authenticated account metadata after validation confirms free_model_daily_requests used 50, limit 50, remaining 0; usage_daily is zero. No paid inference, top-up, account switch or provider fallback was used. No exact quota reset time was supplied by this response. Evidence: evidence/model-selection/openrouter-capacity-after-research-validation.json.

After actual free quota returns, the prepared one-call v15 validation is:

```powershell
python -X utf8 tools/recover_reviewed_synthesis.py --candidate candidate-openrouter-bounded-v15 --execute
```

The v15 driver requests 6144 output tokens alongside the bounded schema. This reduces truncation risk but does not guarantee a complete or semantically correct answer. The driver checks account capacity before inference and refuses to rerun an existing attempt. If the result is complete, review separately:

```powershell
python -X utf8 tools/review_recovered_research.py --candidate candidate-openrouter-bounded-v15 --execute
```

A successful writer-only recovery still leaves full end-to-end R01/R02/R03 strategy/profile validation, workflow/lesson-transfer comparisons and human semantic review outstanding. Do not describe the assignment as complete. The user's handwritten report and personal video remain required.

## Exact evidence locations

- Original observation/audit and approved preview: docs/evidence/synthesis-recovery-reviewed/.
- V13 raw writer, canonical verified result, independent review and logs: .runtime/candidate-openrouter-synthesis-v13/results/synthesis-recovery/R01-from-v12/.
- V14 failed attempt and bounded source-only preview: .runtime/candidate-openrouter-extractive-v14/results/synthesis-recovery/R01-from-v12/ and docs/evidence/synthesis-recovery-reviewed/extractive-v14/.
- Staged source: revisions/bounded-synthesis-v15/; runtime .runtime/candidate-openrouter-bounded-v15/.
- Original v1/v2 and the independent 15-trace evaluator comparison remain separate and unchanged.

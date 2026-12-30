# Final engineering release - 27 December 2026

The working primary build is `candidate-google-grounded-v33`, using Google `gemini-3.5-flash-lite`. Provider access was verified for the recorded evaluation. Credentials are excluded from deliverables; future access depends on the configured account and quota.

## Verified primary results

| Check | Actual result |
|---|---|
| New common comparison | Proposed 18/18; baseline 12/18; six matched gains and zero regressions |
| Fixed additional repeats | Proposed C10 3/3 and C12 3/3; baseline C10 3/3 and C12 0/3 |
| Supplied checker replay | All 36 saved decisions agree; zero additional model calls |
| Offline tests | 217 pass in the actual Google runtime |
| Desktop/mobile UI | 21 checks pass; zero browser errors or model calls during UI QA |
| Full adaptive workflow | All 16 events pass; one injected fault, one actual restart, one committed effect, zero duplicates |
| R02 source validation | 6/6 exact quotations; one NLP resource read and two court searches |
| R03 changed context | 8/8 exact quotations; one NLP resource read and two court searches |
| Separate AI source review | All 14 claims accepted and 4/4 criteria covered for each answer; same-model AI review, not expert review |
| Independent state/source audit | 39 databases match saved exports; 50/50 selected final quotes match originals; zero duplicate ledger IDs |
| Real frontend API check | HTTP 200; listed the actual saved calendar entries; no effect-state changes |

The old Google/v25 result remains 17/18 versus 9/18. It has not been overwritten or combined with the new comparison. Both are known-case development experiments, not unseen estimates or guarantees of universal reliability. The six negative baseline results are preserved. Exact quotation matching does not establish full semantic or legal correctness, and the source audit covers selected final structured claims rather than every intermediate narrative.

The new common batch logs 124 model calls with complete reported usage and no provider errors: 216,709 input tokens, 28,157 output tokens and 740.669 summed case seconds. The adaptive story uses 35 model/39 tool calls in 208.438 seconds, with 2/2 exact final claims. Actual API expenditure remains unknown. Do not count replay timing as inference time or call missing usage zero cost.

## Groq improvement and actual quota boundary

`candidate-groq-layout-v35`, Groq `openai/gpt-oss-120b`, passes 223 offline tests and 21 UI checks. A fresh brief has 5/5 exact quotations with one model call and no additional alignment call. Four draft quotations were mapped locally to exact observed original text using whitespace and standard Latin PDF ligatures only. The original draft, support labels and source offsets remain auditable; facts and outcomes are not promoted or rewritten. The initial calendar entry is preserved, and no requested effect was created.

Its separate proposed-only benchmark is checkpointed at 3 PASS and 1 FAIL from 4 completed trials. Fourteen planned trials are unscored/not run; this is not a full 18-trial score or a matched baseline comparison. C03 fails memory ingestion after tool-output errors and remains a genuine FAIL. C05 was blocked by the actual 200,000-token daily bucket: used 197,520, requested 4,488. The retry hint means enough refill for the next request, not a guaranteed full reset. No automatic quota watcher is running. The working primary Google profile needs no new key or quota workaround.

Earlier Groq v32/v33/v34 failures remain preserved. The forced-function transport was rejected; the final profile uses the original JSON transport plus strict source-layout repair and budget-counted anchor alignment where needed. A corrected posthoc audit notes that the initial fixture already had one calendar entry; the old v34 all-quotes gate still fails because one actual quotation was unmatched. Prior Groq public research remains inadequate; no broad legal-research improvement is claimed. A separate Groq20B capacity probe succeeds, but that model has not been validated for this assignment and is not silently substituted.

## Subsequent focused repair and review

Groq v37 passes the focused C03 memory restart/recall check and 231 offline tests; run_groq.ps1 selects this profile. The earlier v35 failure remains preserved and no new full Groq score is claimed. See evidence/groq-v37-memory-repair.json. The 34-claim user source review is complete with AI suggestions; this is not independent expert review. See evidence/source-review-status.json. Both frontend processes have been stopped; the commands below launch them. Raw results are distributed separately in the evidence archive; Git excludes runtimes and raw results. Recent documentation/review changes postdate the last archive snapshot.

## Run and inspect

- Primary frontend: `./run_current.ps1`, then http://127.0.0.1:8769.
- Optional Groq frontend: `./run_groq.ps1`, then http://127.0.0.1:8770; fresh inference remains subject to its actual quota.
- Both workspaces include visibly labelled real saved validation material. New requests are live inference and separate from the frozen experiments. Reset affects only the interactive demo.
- Setup: `REPRODUCE_CURRENT_BUILD.md`. Requirement mapping: `ASSIGNMENT_COVERAGE.md`.
- Main evidence: `docs/evidence/google-v33-release-review.json`, `docs/evidence/google-v33-validation-audit.json`, `docs/evidence/groq-v35-review.json` and the raw per-profile results.
- Human review preparation: `output/final-evidence-review.html` and `output/pdf/report-reference-notes.pdf`. No human review decisions have been invented.
- Source/evidence ZIP: `output/VAIDH-interim-source-and-evidence.zip`. It is published after credential scanning and independent member/CRC checks; `output/package-verification.json` records the external SHA256.

All five assignment task areas have implementation and recorded experiments. Historical component comparisons remain labelled with their actual source/model and are not relabelled as new v33 trials. Candidate-created handwritten Q1-Q10/D1-D3, personal 3-5 minute face/voice video and accessible submission links remain the final stage. Deadline: 28 December 2026, 11 AM IST.

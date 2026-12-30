> Latest measured comparison and limitations: [LATEST_FINDINGS.md](LATEST_FINDINGS.md). Historical checkpoints below are retained.

# Measured candidate findings ? interim

Observed 26 December 2026. These are report preparation notes, not a replacement for the candidate?s handwritten Q1?Q10, diagrams or personal judgement. The frozen candidate is Groq `openai/gpt-oss-120b`, code/data fingerprint `9243ee92ddc7585265b7397fbb549e5f03ceed2c8ed6d8cc0e4ec833b53a6b9c`, local compatible embeddings enabled. Credential epochs are disclosed in `docs/evidence/candidate-credential-epochs.json`. Original v1 remains separate.

## Common end-to-end comparison

| Approach | Initial common cases | Additional C10/C12 repeats | Total |
|---|---:|---:|---:|
| Baseline | 2/12 | 0/6 | 2/18 |
| Proposed | 9/12 | 1/6 | 10/18 |

Across all 18 matched pairs, proposed gains nine passes and regresses on one. The supplied unchanged checker agrees with the project assessment for all 36 exact saved outputs; replay is not additional inference. The proposed method combines orchestration, memory and prompt changes, so this comparison cannot attribute its gain to one component. Repeated reliability is insufficient: proposed C10 is 0/3 and C12 is 1/3 on the separate repeats. Keep every failed result.

## Orchestration and resources

| Method | C02 unavailable search | C06 rule/exception | Source coverage C06 |
|---|---|---|---:|
| Single | FAIL | FAIL | 1/3 |
| Sequential | PASS | FAIL | 1/3 |
| Adaptive | PASS | PASS | 3/3 |

The six selected runs show no overlapping tool intervals. They support better evidence exposure in the adaptive C06 run, not a demonstrated parallel speedup. R2 is useful to inspect because it is the disputed citation, even though it is a payment rule rather than the desired notice rule. A sensible initial unavailable search is not automatically redundant work.

## Memory and inference settings

| Policy | C03 separate-session recall | C05 selective repair | Item checks passed |
|---|---|---|---:|
| Recent | FAIL | FAIL | 3/8 |
| Full | PASS | PASS | 8/8 |
| Retrieval | PASS | FAIL | 8/8 |
| Evidence-aware | PASS | FAIL | 8/8 |

The four C03 item checks separately test persisted and recalled assignment and complete format. The four C05 checks test current hearing, dependent summary repair, unrelated fee preservation and unchanged checklist. Source values come only from the provided input fixture. Passing all four state items does not imply whole-request success: evidence-aware C05 saved the corrected hearing and summary but wrongly ended needs_approval for a prepared redundant action. Retrieval C05 likewise retains correct state despite its failed outcome.

For the successful C03 evidence-aware run, final-request selected context is 87.72% of available context, compared with 100% for full history. Both retain and recall the two required facts in those runs. Recent-only selects 51.19% in its C03 run but fails recall. These are small fixtures, not proof of general memory efficiency. Aggregate existing context metrics include earlier ingestion sessions; the item audit separately records the last request selection.

With evidence-aware memory fixed, temperature 0.0 passes C03/C05 at 1/2, while 0.3 passes 2/2. Each is one trial per case, and available context/ingestion outputs can vary; do not infer universal superiority or deterministic reliability from this sample.

## Source, state and support review

An explicitly AI-assisted review of all 23 emitted common claims finds 22 substantively supported and one unsupported current-hearing claim quoting a superseded order. This is a selected claim subset, not a complete-answer or evidence-coverage rate. Invalid empty quotes, state-backed claims and ambiguous labels remain citation/support-contract defects even where the underlying fact is true. Human validation remains outstanding.

The latest read-only effect audit at 39 completed units found exact exports, zero duplicate ledger IDs and 14 matching committed approval/payload/effect receipts. Refresh before final reporting. Correct single effects can coexist with incorrect final outcomes or worker timeouts. Text match, current legal/source authority, saved-state integrity, and complete user-goal success are distinct checks.

## Outstanding

Investigation is now running; workflow, prompt/frozen-final evaluation, independent trace judges, ablation and budget remain unfinished. The experiential transfer study is queued after the main batch and has no transfer result yet. The exclusive transport v4 and free-only OpenRouter v5 overlays are separately staged and offline-tested; neither changes or improves the reported v2 results. No whole-project completion claim is justified yet.

## Evidence files

Under `.runtime/candidate-transport-v2/docs/evidence/`: `matched-common-comparison.json`, `supplied-checker-replay/summary.json`, `orchestration-source-overlap-audit.json`, `memory-item-audit.json`, `candidate-common-review-snapshot.json`, `candidate-common-assistant-review.json`, `candidate-common-assistant-review-summary.json`, `selected-failure-triage.json`, `saved-effects-audit.json`, and `selected-efficiency-audit.json`. Reproduce their audits with corresponding root `tools/` scripts. Live manifest status is authoritative for work completed after this note.


## Research comparison update

All six strategy/question pairs have completed. Several agent runs failed, and the successful transport responses did not supply the required analysis. None of these outcomes establishes a successful Task 3 implementation.

| Selected trial | Agent outcome | Reference document proxy | Original judge coverage |
|---|---|---:|---:|
| investigation/direct/R01/complete | failed | 0/4 | unscored |
| investigation/direct/R02/complete | abstained | 0/4 | 0.0 |
| investigation/iterative/R01/complete | failed | 0/4 | unscored |
| investigation/iterative/R02/complete | abstained | 0/4 | 0.0 |
| investigation/adversarial/R01/complete | failed | 0/4 | unscored |
| investigation/adversarial/R02/complete | failed | 0/4 | unscored |

Use research-judge-completeness.json before interpreting error rates: missing reference-claim decisions are unknown in the supplemental audit. Plan-only steps and private-only discovery are diagnosed in source traces. The integrated v7 source/workspace addresses these as a post-fix hypothesis and passes 119 offline tests; no live research improvement is claimed. The evolving-context R03 and workflow groups remain underway/pending at this update.


R03 evolving context update: agent outcome success and judge coverage 3/3, with both reference matter documents cited. Seven of eight explicit quotations fail exact matching. A separate AI-assisted source checklist finds 6/7 expanded items present; it flags the omitted Arjun research-note deadline (11 April), distinguishes changed assertions from proven payment, and cautions that a certificate copy alone cannot prove voluntariness. See evolving-context-source-review.json. This is useful partial performance, not a verified complete answer.


Independent evaluator comparison is complete: 15 frozen/synthetic traces, nine checker-labelled failures. Final outcome detects 2/9; state/trace and independent Nvidia judge each detect 4/9, all with zero false positives in this small sample. Judge agreement is 10/15. The projection can omit evidence; this is not legal expert validation. Exact metrics: docs/evidence/frozen-evaluators-reviewed/comparison-summary.json. V12 R01 still abstained after retrieval; v13 passes 146 offline tests but awaits explicit source-egress approval for live synthesis.


## Latest checkpoint: source transfer approved; research validation completed with limitations

The user explicitly approved the requested research validation and public/synthetic source transfer to OpenRouter ? Nvidia. Do not ask for that approval again within this scope. The later privacy question was answered by checking official OpenRouter policies: Nvidia is listed as retaining prompts and permitting training. Only the verified public judgments and fictional assessment sources were sent; no keys, actor metadata or real client records were included. Earlier pending-approval notes are historical.

Read docs/RESEARCH_VALIDATION.md and docs/evidence/research-validation-summary.json. V13 writer-only recovery made one free call over 11 observed source blocks: substantive answer, 7 claims, only 4 exact quotes. A separate same-model AI source-review call covers 4/4 criteria but accepts only 1/7 claim/citation dispositions (6 uncertain). Not expert validation or a new end-to-end agent trial. V12 original failure is unchanged. V14 exact-quotation-choice revision passes 152 offline checks, but its sole live call exhausted 4096 output tokens and was preserved as an unscored format failure. The old parser selected a nested object in truncated JSON; do not salvage partial output or count it as success.

Latest staged source revisions/bounded-synthesis-v15 and runtime candidate-openrouter-bounded-v15 pass all155 offline checks. They bound final output, reject incomplete whole JSON, and record finish_reason. NO LIVE V15 CALL HAS RUN. Original v1/v2 and all earlier source identities/results remain untouched. Current UI localhost:8768 still serves v12; do not imply it runs v15.

Actual authenticated OpenRouter allowance now confirms used50/limit50/remaining0 free requests, zero daily spend. Stop model calls until actual quota returns; no purchase/paid fallback is authorised. Exact reset time is not established. The recovery driver checks current capacity before inference and refuses duplicate attempts. Future command: python -X utf8 tools/recover_reviewed_synthesis.py --candidate candidate-openrouter-bounded-v15 --execute; then, only if a complete result exists, tools/review_recovered_research.py with the same candidate and --execute. These are development recovery calls, never unseen trials. User requests autonomous continued execution; run prepared commands when capacity permits, not repeated confirmations. No quota watcher was started in this step.

Independent 15-trace evaluator comparison remains completed (final outcome recall2/9, state/trace4/9, independent judge4/9). Research semantic quality and full strategy/profile studies, live workflows/lesson transfer and personal handwritten report/video remain incomplete. Refreshed ZIP includes latest staged source and preserved failure history; it remains an interim snapshot.

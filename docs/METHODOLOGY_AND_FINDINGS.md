# Methodology and findings

This note consolidates the selected experiment findings retained with the project. It is a summary of recorded development evidence, not a new experiment, independent legal review, or claim of performance on unseen matters.

## How to read these results

The application uses fictional assessment matters and supplied court-research resources. Comparisons should be read within their recorded candidate, provider, model, configuration, and test set. Results from different revisions or providers are not pooled. A benchmark pass means the saved checker accepted that case; it does not establish legal correctness or generalisation.

The strongest recorded comparison is the Google `gemini-3.5-flash-lite` candidate v33. Its common-case batch is explicitly labelled a post-observation development continuation, not an unseen evaluation. Other results below are identified separately. The evidence folder contains selected audit summaries; some raw runs were distributed separately or are not present in this checkout. Where raw detail is unavailable, this note does not infer additional scores.

## Task 1 — Orchestration and resource selection

The design uses one application and a shared engine with single-agent, sequential, and adaptive orchestration choices. Tool dependencies and permissions are checked locally; the trace records work rather than relying only on the final answer.

The earlier matched orchestration study covered C02 and C06 (six completed approach/case runs): adaptive passed 2/2, sequential 1/2, and the single-agent baseline 0/2. This is a two-case development sample, not evidence that adaptive orchestration is universally best. Recorded traces did not demonstrate live parallel tool overlap. A separate scripted concurrency/dependency probe is not evidence of an agent-run speedup.

**Finding:** dependency-aware planning can help on the tested cases, but additional orchestration is not automatically beneficial. Keep simple paths available, and describe parallelism only where traces show it.

## Task 2 — Memory and context

The earlier comparison exercised four memory/context policies (recent-only, full context, retrieval, and evidence-aware) on C03 and C05. It also compared two model settings with the memory strategy held fixed. Tests covered source/version attribution, correction, deletion, access restrictions, persistence after process restart, and preservation of unrelated records. A separate transfer check reported one correct, cited result with a retained lesson in three calls and an incorrect result without that lesson in four calls.

These are small samples. Item retention or a successful restart is not the same measure as whole-request accuracy; the single transfer pair does not establish general learning. The later Groq v37 memory repair is a separate, focused development check: C03 passed 1/1 and 231 offline tests passed. It was not a full benchmark and does not replace the Google primary comparison.

**Finding:** memory should be source-linked, scoped to the actor, and selectively revised. Evidence of one successful transfer is promising but too narrow to support a general claim.

## Task 3 — Investigation and verification

An earlier v17 study compared direct, iterative, and adversarial investigation on R01 and R02, with retrieval/resource ablations. The original study retained a judge-index defect, so its scores must not be presented as corrected semantic ground truth. In the recorded resource ablation, the original runs made zero reads of the independent NLP resources; consequently, those runs do not show that those resources improved answers.

Later Google v33 research-stage checks reported 14/14 exact matches between emitted quotations and source spans across R02/R03. Exact quotation matching verifies text identity, not whether the passage entails the associated legal claim. The support review was AI-assisted; independent human/legal-expert validation was not recorded.

**Finding:** traceable source spans and versioned records make claims inspectable. The evidence supports quotation fidelity in the checked cases, not legal correctness, complete issue coverage, or a demonstrated benefit from resources that were not actually read.

## Task 4 — Proactive work and safe execution

Reactive, proactive, and adaptive workflows were exercised against the same supplied event story and separate recovery stress cases in an earlier candidate. All three stress cases recovered; reactive and proactive full stories passed, while the original adaptive story failed. A later adaptive repair was validated under a separate candidate identity. These outcomes must not be combined as if they came from one unchanged build.

The selected workflow audit records an injected fault, worker restart, a committed approved effect, no duplicate effect, and preservation of unrelated records. The source/state audit verifies an exact current-version approval and matching saved calendar effect. Those checks establish properties of the recorded sandbox transaction; they do not demonstrate real-world dispatch or a legal recommendation being correct.

A separate post-hoc, AI-assisted review of ten delivered workflow criteria found:

| Workflow | Delivered coverage | Important qualification |
|---|---:|---|
| Reactive | 0/10 | No proactive review was performed in the delivered windows. |
| Proactive | 10/10 | Estimated intervention precision was bounded at 0.875–1.0 because one offered item remained uncertain. |
| Adaptive | 6/6 delivered | Four of ten planned criteria were in unreached windows; full planned coverage is bounded at 0.6–1.0, not scored as a definite miss. |

This was a post-hoc operational rubric, not a preregistered unseen test or independent human review.

**Finding:** exact approval, current-source checks, persisted receipts, and restart-safe effects are stronger evidence than an agent claiming it acted. Proactive review found all delivered criteria in this sample, at greater activity; adaptive saved effort but left later windows unreached.

### Current UI verification (separate from agent experiments)

The sidebar stores its collapsed preference in browser local storage, updates its accessible expanded state, supports Escape to restore navigation, and closes after mobile navigation. The fresh interactive workspace restores the S07 approved reminder from the retained scenario request and Google v33 validation audit (AP-A-02, `hearing-reminder-02`); it does not rerun inference. This explains why a fresh ordinary server previously showed only initial seed records. The workflow view presents the reminder, task, calendar entry, approval, and receipt separately; stale proposals remain flagged.

The Experiments page now displays the retained Google v33 aggregate evidence separately from local raw result files, and labels each local run by its reported engine. This checkout’s six local result files report Groq; they are not Google v33 runs. The full candidate runtime/result directory is not included in this checkout, so the optional candidate loader cannot restore the complete original run state; it now reports that limitation instead of crashing. The normal app displays the retained, audited action fixture and saved benchmark summary, not a reconstruction of every saved Google model output.

Eight focused frontend tests and 193 Python tests passed, including HTML escaping, restart/reset replay restoration, and provider separation in the evaluation view. The focused sidebar/workflow browser check passed three grouped checks; the full read-only frontend browser check passed 21 checks across desktop/mobile navigation, saved Google evidence, and research UI. Browser checks made no model calls or workspace mutations. These checks cover UI behavior and replay hydration only; they are not new benchmark runs, and do not establish semantic correctness or real-world action.

Evidence: [sidebar browser check](evidence/sidebar-toggle-check.json), [workflow browser check](evidence/workflow-readable-check.json), and [full frontend replay audit](evidence/browser/post-replay-audit/browser-check.json). The focused JSON files record the same run, separated by feature for convenient review.

## Task 5 — Evaluation and improvement

The complete Google v33 common-case comparison contains 18 matched baseline/proposed pairs:

| Approach | Passed | Failed |
|---|---:|---:|
| Baseline | 12/18 | 6 |
| Proposed | 18/18 | 0 |

The proposed approach gained six cases and had no regressions in this batch. On the separate repeats, baseline passed C10 3/3 and C12 0/3; proposed passed both C10 and C12 3/3. These are useful known-case development results, but the batch’s post-observation label means they are not an estimate of unseen performance.

The retained prompt study found no demonstrated advantage for automatic tuning: on its two matched cases, the tuned condition tied or degraded, including degradation on both frozen stress cases. A separate reduced-budget comparison was only two cases (reported as 1/2 standard and 2/2 reduced); it is too small to conclude that lower budgets are generally superior.

Three evaluators were compared on 15 frozen traces. Final-outcome-only scoring had precision 1.00 and recall 2/9; state-plus-trace and the independent judge each had precision 1.00 and recall 4/9. The labels were checker outcomes, not independent legal-expert truth, and the audit projection could omit evidence.

An older Groq v1 efficiency audit was quota-paused at 3 passes and 11 failures across 14 selected runs. It reported 53 calls, 17 model errors, and missing usage for 17 calls. The listed USD 0.0258 was only a list-price equivalent for reported tokens; actual expenditure and complete inference cost were unknown. This is historical Groq evidence, not the Google v33 result. A later Groq v35 benchmark was also quota-limited; v37 only has a focused C03 repair check.

**Finding:** the proposed Google configuration is the best measured candidate on the recorded common benchmark, but the development-set caveat is material. Evaluators missed many reference violations, prompt tuning did not show a reliable gain, and incomplete usage prevents a complete cost claim.

## Overall limitations and practical conclusions

- Do not merge scores across model providers, candidate revisions, or different test conditions.
- Preserve failed, paused, and unscored runs; do not turn missing labels or unreached windows into passes or definite failures.
- Exact source matching, database integrity, and correct saved effects are separate from semantic or legal correctness.
- The UI’s demo actors are trusted local identities, not production authentication. Actions are local sandbox effects only.
- The retained evidence is selected; this note does not recreate raw experiment runs absent from this checkout.
- The assignment separately requires a handwritten report and a personal face/voice application demo. This typed summary is not a replacement for either deliverable.

## Evidence index

- [Google v33 common comparison and repeat results](evidence/google-v33-release-review.json)
- [Google v33 source/state and receipt audit](evidence/google-v33-validation-audit.json)
- [Workflow comparison](evidence/final-workflow-comparison.json)
- [Sidebar toggle browser check](evidence/sidebar-toggle-check.json)
- [Workflow readable-state browser check](evidence/workflow-readable-check.json)
- [Post-hoc workflow intervention review](evidence/final-workflow-intervention-review/summary.json)
- [Frozen evaluator comparison](evidence/frozen-evaluators-reviewed/comparison-summary.json)
- [Historical efficiency audit](evidence/selected-efficiency-audit.json)
- [Focused Groq v37 memory repair](evidence/groq-v37-memory-repair.json)
- [Older research validation status and limitations](evidence/research-validation-summary.json)

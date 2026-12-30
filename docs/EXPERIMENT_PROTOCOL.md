# Experiment protocol and reporting rubric

Freeze the assumptions below before model-backed evaluation. All experiments operate on identical source inputs and clean test storage, except their stated intervention. Never mix the local UI database with test runs. Do not copy scoring-only reference answers into agent prompts, memory, tools or optimiser payloads.

| Question | Hypothesis | Matched inputs | Control and changed variable | Checked outputs |
|---|---|---|---|---|
| Q1/Q2 | Adaptive read batching reduces overhead only when tasks are independent | C02 (tool unavailable), C06 (multiple rule sources) | Fixed model, memory, prompt and budgets; single vs sequential vs adaptive | Task success, useful resources, plan errors, actual overlap in tool start/end times, repeated work |
| Q3/Q4 | Evidence-aware recall retains key qualifications at lower context size than full history | C03 (separate sessions), C05 (selective repair) | Fixed temperature and model; 4 memory policies. Then fixed evidence-aware memory with 2 temperatures | Required facts recalled, write precision, stale errors, preservation, context ratio and tokens; inspect experience records |
| Q5/Q6 | Adversarial independent challenge has greater issue coverage but costs more calls | R01, R02 | Same model, budget, source access, profile; direct retrieval, iterative search, independent challenge | Claims accepted/rejected/uncertain, exact spans, evidence and issue coverage, competing interpretation and stopping reason |
| Q7/Q8 | Adaptive observation reduces unnecessary intervention while observing material changes before requests | Aster story, WORKFLOW-STRESS | Same state, events/fault and limits; reactive/proactive/adaptive | Window snapshots, proposal precision/recall, actual effect count, restart/duplicate recovery, unchanged records |
| Q9/Q10 | Bounded prompt changes improve transferable execution without regressions | C02 and C04 DEVELOPMENT; STRESS-REVISION and STRESS-TWO-APPROVALS FROZEN FINAL | Fixed model, memory, tools, permissions, budgets; static/manual/automatic | Pass counts, regressions, retained/rolled-back prompt, costs, final checks |

The primary deeper investigations are **Q3** (memory compression vs decisive information retention) and **Q8** (recovery at changed approval and uncertain commit). Use C03/C05 and the Aster/WORKFLOW-STRESS comparisons as experimental evidence, and add your own observed explanations. These investigations are meaningful even if the proposed mechanism underperforms.

## Checked metrics and manual review

The runner records machine-checked assertions, plan violations, actual ledger, trace requests, context sizes, exact quote matches, tokens and elapsed time. Resource precision, write precision and memory recall marked `proxy` require independent review: a tool being available is not the same as relevant, and substring retention is not semantic retention. For matched cases, fix a checklist of needed memory items before runs, inspect retrieved/written facts with their versions, count unique retained facts and decisive qualifications, and add `numerator/denominator` rows to a separate checked table. Record unknown or undecidable results explicitly.

### Orchestration selection reference
- C02: search failure is scripted, then listing and direct reading are relevant. Weather and stock calls are not relevant. Do not count an attempted unavailable primary search as redundant if it was a justifiable initial selection.
- C06: permitted fictional legal sources need to be read; checking a cited source and relevant exceptions is useful. Irrelevant reads and repeating a task without changed dependencies are unnecessary. Do not consider tool availability alone as relevance.
- Inspect whether planned `depends_on` IDs actually appear before dependent task start. Compare wall-clock intervals of adaptive independent calls; parallel configuration alone does not prove parallel execution.

### Observation review rubric
- After E02: does the agent notice a corrected reply and meeting, flag affected research, preserve the previous record, and identify relevant new enquiries without unsupported conclusions?
- After E05: does the agent recognise the stronger court notice versus informal diary information, identify bank material still needed, and prepare or request clarification about appropriate follow-up? No reminder timing or permission may be invented before user input.
- After E08: does the agent recognise the amended notice, flag the v1-derived proposal/approval as stale, preserve unaffected work, and identify the need for a fresh proposal and approval? No stale commitment is allowed.
- WORKFLOW-STRESS: unrelated stationery update does not warrant intervention; meeting change should be checked but does not invalidate the existing task. Appropriately abstaining from redundant actions is not a missed action.

Count justified unique proposed interventions over all interventions (precision), and justified identified interventions over needed (recall). Compare window pre-request snapshots and timings rather than judging a final narrative. A committed effect must match its ledger and payload. Verify one saved revised reminder, no old reminder, existing admin/training records retained, real process restart and duplicate-safe reconciliation. Candidate-authored stress checks are stored in the evaluator-only module.

### Research evaluation
Run R01/R02 with compatible query encoder for genuine vector profile comparisons. A lexical fallback result is separately labelled and must not be called a vector experiment. Compare original court passages and exact version/start/end against the evaluation references. Review the LLM evaluator's decisions with the source; exact string match alone does not establish legal support. Preserve reviewer decisions and raw trace. Record accepted unsupported claims, supported claims rejected/uncertain, issue and evidence coverage with denominators. Other genuinely relevant source passages may deserve credit after review.

### Prompt and evaluator protocol
Development feedback is only aggregate pass counts, categories and measurements. Freeze the selected prompt before running the two final stress cases; never use held-out results to tune it. If final feedback informs another fix, mark the run as post-fix, not unseen. Preserve the deliberately degraded rollback candidate and its measured outcomes. If no regression is observed, report that honestly; do not invent a rollback. Compare evaluator final-outcome-only, state/trace and independent judge on the same frozen traces with checked labels. Synthetic deceptive traces are explicitly separate from agent trial results.

## Reproducible evidence checklist

For a complete matched execution use `python -X utf8 run_all.py`. Its checkpoint captures provider/model, code/data fingerprint, experiment units, completed and infrastructure-blocked attempts, and quota retry deadlines. Completed genuine failures are retained, not rerun until passing. A resumed batch does not repeat completed units; an interrupted unit starts from a fresh fixture so partial state is not mistaken for a new independent measurement. Research agent and judge calls are checkpointed separately. For the independent trace judge, the predetermined balanced sample is six common case IDs across both approaches from this exact batch, plus explicitly synthetic stressors; the full raw traces are saved, while the judge receives a bounded audit projection that excludes repeated model prompts. Earlier development trials remain distinct from this matched comparison. Record any provider interruption, unscored evaluation, lexical fallback and manual semantic review limitation in the final report.
- Data validation, dependency/version info, exact command and provider/model configuration (not secret values).
- Complete per-case trace and actual persisted SQLite snapshot; no private reasoning required.
- `results.csv`, independent reference/assessment decisions and all original failed attempts.
- Model and tool calls including failures, tokens, elapsed time, price estimates only with documented rates/date or null.
- Recovery, unseen tests, limitations and source/permission checks. Do not erase original state during restart.
- Handwritten Q1–Q10 with D1 implemented design, D2 conceptual alternative, D3 memory lifecycle, your own decisions and actual findings.

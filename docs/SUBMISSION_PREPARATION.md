> Current Q1-Q10 evidence and personal deliverable checklist: [FINAL_REPORT_EVIDENCE_MAP.md](FINAL_REPORT_EVIDENCE_MAP.md). The numerical checkpoints below are historical.

> Latest measured comparison and limitations: [LATEST_FINDINGS.md](LATEST_FINDINGS.md). Historical checkpoints below are retained.

﻿# Submission preparation and measured evidence

Audit date: 26 December 2026. This is preparation material, not the required handwritten report. The candidate must review findings, handwrite Q1-Q10 and D1-D3, scan one PDF, and record a personal 3-5 minute face/voice/application demo. Deadline recorded in the supplied assignment: 28 December 2026, 11:00 AM IST.

## Current measured findings

Current candidate results are in `MEASURED_FINDINGS.md` and its linked candidate evidence. The following initial audit describes original v1 only. See `evidence/checkpoint-audit.json` and `evidence/checkpoint-audit.csv`. Refresh without API calls with:

```powershell
.\drdoom\Scripts\python.exe -X utf8 docs/audit_checkpoint.py
```

At the initial audit: 14/36 common trials completed, all baseline; 3 PASS and 11 FAIL. The 12 initial baseline cases pass C02, C07 and C08 (3/12); two separate C10 repeats fail (0/2 so far). The third C10 repeat, C12 repeats and all proposed trials remain incomplete. These denominators describe completed checkpoints, not overall final success rates. No claim about superiority, all-three consistency or generalisation is justified yet.

There are 17 HTTP 400 model errors across 8 completed trials; inspected C10 errors report `json_validate_failed` and disallowed top-level final fields. This supports a transport/schema failure attribution for those calls, not an assertion that every failed check has that cause. One trial with model errors (C08) ultimately passes. Preserve all failures and failed-call costs. Missing token usage remains unknown; do not total known tokens as though complete. Cost remains null because no verified pricing is configured.

All 14 selected SQLite files pass read-only `PRAGMA quick_check`; this establishes database integrity, not semantic correctness or effect/approval matching. The 44 deterministic tests pass; they are infrastructure evidence, not live LLM success. The frozen code/data fingerprint matches the manifest. The saved batch summary/CSV are earlier exports; use current checkpoints until the runner exports again. Never overwrite runner-owned files to make them appear current.

Historical v1 checkpoint (superseded for current execution): the original runner was quota-blocked. It preserves completed runs and waits before retrying; the pending unit already has three daily-quota blocks and the implementation pauses on the fourth. If it exits for that reason, wait for actual account quota availability and resume the same command once; do not start a duplicate, switch credentials/models or rerun completed failures. Current `local_embeddings=0` does not establish a genuine vector comparison. Keep any later encoder/configuration change in a separately identified batch.

## Report evidence map

| Question | Evidence to inspect before handwriting | Present limitation |
|---|---|---|
| Q1 orchestration design | D1/D2 below; orchestration group on C02/C06; dependency and overlapping task intervals | All six complete; adaptive 2/2, sequential 1/2, single 0/2; no measured overlapping tools |
| Q2 resource discovery/replanning | Plans, tool starts/ends, unavailable search handling, stop/clarification events | Attribute each failure from actual trace, not outcome alone |
| Q3 memory lifecycle | Four policies on C03/C05; permitted context, corrected records, retained unrelated items | Proxy metrics need item-level checking |
| Q4 experiential learning | Source execution, retained lesson, selection event and different target request | No verified live transfer conclusion yet |
| Q5 investigation | R01/R02 for all three strategies; source versions, competing evidence and changed enquiries | Semantic review outstanding |
| Q6 retrieval/stopping | Matched profile/resource ablation; supported/unsupported claim counts, calls and time | Candidate v2 encoder verified and enabled; full live research/ablation still pending. Original v1 remains lexical. |
| Q7 proactive work | Three workflows, two scenarios; E02/E05/E08 pre-request snapshots and stress abstention | Live comparison outstanding |
| Q8 recovery/authority | Saved exact approval, source version, effect payload/ledger, real restart, unrelated state | Database integrity alone does not prove effect correctness |
| Q9 prompt improvement | Development feedback, candidate version, frozen final cases, degraded rollback check | No completed final prompt comparison yet |
| Q10 evaluation pitfalls | All 36 common runs, frozen evaluator sample, deceptive traces, ablation/budget | All 36 candidate common trials complete: baseline 2/18, proposed 10/18; supplied checker agrees. Other groups pending. |

Use Q1 and Q7 as two deeper investigations from different tasks, following the hypotheses and controls in `EXPERIMENT_PROTOCOL.md`. Reuse those required runs; do not spend quota on an additional matrix. Report all negative findings and how they affect the decision. No measured result should be filled in from an expectation.

## Drawing guides for the candidate

D1: Draw UI, CLI/common adapter and story replay feeding the request supervisor. Connect the supervisor to LLM planner, dependency scheduler and capability registry; connect these to policy-checked tools, eight NLP resources, versioned source retrieval and scoped SQLite memory/artifacts. Draw the exact-approval gate before the atomic task/calendar/outbox ledger. Connect receipts and source checks to final output and observable trace, and traces/state to the evaluator. Put actor permissions around reads and derived outputs. Draw evaluation references outside agent/optimiser boundaries.

D2: Draw one generalist with full permitted conversation and sequential tool calls as a conceptual alternative. Explain its simpler coordination and possible lower overhead on small requests, versus context growth, stale information and limited parallelism. The implemented single-agent baseline is experimental evidence only once measured; the conceptual drawing is not a fourth executed method.

D3: Draw arrival -> source/version registration -> visibility classification -> scoped persistence -> select/compress/retrieve -> evidence-checked use -> correction/invalidation/deletion -> persisted restart reload. Connect derived artifacts and approvals to their source versions; stale dependencies require review. Keep unaffected valid records. Add a separate bounded lesson path from observed execution to sanitised lesson selection and transfer check.

## Personal demo outline (about four minutes)

1. 0:00-0:35: Explain the fictional matter, your contribution and shared UI/CLI engine; show architecture.
2. 0:35-1:30: Show the running UI, selected actor and permitted sources, plan and evidence-backed output. Use existing saved evidence while the batch consumes quota.
3. 1:30-2:20: Show a corrected source, scoped memory and exact approval; demonstrate saved state/recovery from an existing trace.
4. 2:20-3:15: Show actual research and workflow evidence if completed. Otherwise explicitly show what is implemented and what remains unverified.
5. 3:15-4:15: Show final available measured comparison, one failure/schema error, lexical fallback limitation, costs/unknowns and AI assistance. Never describe an unexecuted comparison as passed.

## Packaging and final checks

Include source, web assets, README, requirements and optional requirements, `.env.example`, supplied data as permitted, experiment protocol, final selected batch with every raw referenced run/config/assessment/trace/state, and separately labelled development history. Include this audit with its observation timestamp. Exclude `.env`, credentials, `drdoom`, caches and transient interactive state. Review repository/ZIP contents for secrets locally without printing secret values. Do not publish or submit automatically.

For a clean installation, follow README setup and dataset validation. Interactive reset concerns only the UI workspace; resuming committed experiment state is different. Preserve original raw failures. Final evidence must include all three C10/C12 repeats per approach; incomplete repeats cannot support all-three success. Record exact model/settings/fingerprint, actual calls including failures, measured/unknown tokens and cost assumptions.

Remaining candidate deliverables: checked handwritten Q1-Q10 with deeper investigations and D1-D3; one scanned PDF; personal video; review AI/reuse disclosure; accessible submission links. Remaining project evidence: finished matched batch, source/state semantic review, actual vector comparison or explicit gap, frontend interaction verification. Candidate v2 is currently running on the final user-supplied Groq account key; no spending or silent model change is authorised.


Current continuation (26 December 2026, 12:45 IST): v2 common repeat reliability is weak: proposed C10 0/3 and C12 1/3. The main batch has progressed into orchestration; preserve its genuine failures. A separate experiential transfer study is queued behind complete main-batch status, with no competing API requests. Compatible CPU encoder and both candidate desktop/mobile frontend checks are verified; source semantics, later task groups and personal deliverables remain incomplete. Use the live manifest rather than treating this timestamped document as a process monitor.

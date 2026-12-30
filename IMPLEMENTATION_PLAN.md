> Current execution and provider status: [docs/CURRENT_STATUS.md](docs/CURRENT_STATUS.md). Historical experiment records below remain preserved.

# VAIDH — Implementation and experiment plan

## Goal and scope
Build one local, inspectable agentic legal workspace. Use a real LLM for planning, tool selection, reasoning and prompt proposals. The browser UI and CLI adapters share the same engine; test runs never use the interactive workspace database. No login, cloud hosting, real email/calendar, legal advice or model training. All case actions are sandboxed.

## Architecture (D1)
Browser (Neo-Brutalist) / common adapter / story replay / experiment runner → request supervisor → LLM planner + capability registry → policy-checked tools → SQLite state, immutable action ledger, versioned sources → evidence verifier and trace evaluator → measured results / bounded prompt optimiser. Actor identity is trusted runtime input; document content is untrusted. The evaluation-only references are loaded only by evaluation scripts, never by resource loaders, prompts or memory.

## Implemented work packages and acceptance checks
| Phase | Build | Acceptance |
|---|---|---|
| 0 | `drdoom` environment, secret-free config, dataset integrity | Verify manifest, run tests; keys supplied locally |
| 1 | Data access, 8 independent units, plain/metadata retrieval, exact source spans, scope controls | Independently call each unit; test blocked cross-matter reads |
| 2 | SQLite persistence, revisions, artifacts, proposals, exact approvals, idempotent commit receipts | Restart persistence, stale approval blocked, timeout-after-commit reconciled |
| 3 | LLM interface and configurable orchestration (single, sequential, adaptive parallel) | Observable plans, dependency ordering, parallel interval traces, bounded stops |
| 4 | Four memory policies (recent, full, lexical retrieval, evidence-aware), source versions, selective correction, lessons | Compare recall, context sizes, stale errors, repair and preservation; real restart |
| 5 | Research loop over supplied records/annotations; source verification and adversarial review | R01 and R02 for each strategy; unsupported claims/contradictions checked; R03 context |
| 6 | Connected story supervisor with staged events, three observation policies and real restart | 16 ordered events, snapshots, stale approval, duplicate delivery, scoped requests |
| 7 | Common benchmark adapters and controlled experiments | 12 baseline + 12 proposed + C10/C12 x3 each = 36 runs; retain every trace |
| 8 | Three frozen prompts, automatic candidate + regression rollback, evaluator comparison, ablation and reduced budget | Never feed final labels to optimiser; separate development/final tests |
| 9 | Frontend and reproducible delivery | Case workspace, chat, research, source versions, memory, approvals, traces, experiments |

## Evaluation matrix
* Task 1: single agent, sequential plan, adaptive batches; at least two different-complexity inputs. Record task/selection success, plan errors, redundant work, calls, tokens, elapsed time.
* Task 2: recent-history-only, full permitted memory, query retrieval, evidence-aware. Same model and cases, then two inference settings with memory fixed. Measure needed facts, recall, write precision, context retention/loss, stale errors and repair/preservation.
* Task 3: direct retrieval, iterative research, adversarial evidence review on R01 and R02; source-version and citation support checked independently. Compare retrieval profiles plus resource ablation. Use compatible BGE-M3 vectors for real vector comparison; clearly label lexical fallback.
* Task 4: reactive, proactive, adaptive; same event windows and caps. Compare at least two scenarios, with injected failure and real worker restart for each. Measure timely proposals, missed changes, false interventions, committed effects, duplicates and recovery.
* Task 5: static/manual/automatically optimised instructions, 3 evaluator approaches (final outcome, trace/state rules, evidence-aware judge). Common cases and repetitions, two held-out stress tests, one ablation, one separate reduced-budget comparison. Results and original failures retained.

## Measurement rules
Use exact checker assertions only in the evaluator. Fix development/final splits and labelled metrics before evaluation. Do not claim a passing benchmark from fixtures, mocks, unexecuted experiments or guessed answers. Record invocation settings, prompts, model calls (including failures), tool requests, elapsed wall time, token data (or estimates), costs (unknown when pricing unspecified), source and state snapshots. Use `results/results.csv` and individual immutable run folders. Preserve final-case feedback outside optimiser. Record genuinely incomplete experiments.

## Design alternatives (D2) and memory lifecycle (D3)
Alternative: one unconstrained conversational agent reading all records. Simpler and cheap for trivial questions, but harder to isolate permissions, avoid stale state, recover effects and audit why a source was chosen. Compare single tool-using baseline instead of assuming worse quality. Memory lifecycle: ingest → classify/source-tag → access filter → select/compress → use and verify → version/invalidate/revise/delete → persist → restore at restart; lessons are bounded, anonymised operational guidance, not copied benchmark answers.

## Dependencies and key decisions
Python 3.11, standard-library HTTP/SQLite for portable local app, NumPy for provided vectors. Optional SentenceTransformers with the supplied BGE-M3 revision for new query vectors. Groq default, Google AI Studio and Hugging Face configurable; credentials only in untracked `.env`. No key appears in model traces. Framework-free responsive frontend with strong black outlines, cream/pastel palette, bold typography, keyboard-accessible controls and clearly distinguished status. No arbitrary system writes.

## Submission work still performed by candidate
Personally review all code/design decisions, run and analyse experiments using your own API account, record the required 3–5 minute video with own face and voice, and handwrite/scan answers and diagrams. Identify AI assistance and all failed/incomplete experiments honestly.

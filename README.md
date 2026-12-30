# VAIDH - Agentic legal workspace

A local legal-assistant prototype for fictional matters and supplied historical judgments. It combines document retrieval, traceable citations, scoped memory, dependency-aware tool use, approval-gated simulated actions and persistent recovery. The browser frontend provides matter, assistant, evidence, research, memory, workflow and experiment views.

## Run from a GitHub clone

Prerequisites: Windows PowerShell, Python 3.11, internet access for dependency/model downloads and an available Google API account. A GPU, paid subscription, login system and hosted deployment are not required.

From the repository folder:

```powershell
python -m venv drdoom
./drdoom/Scripts/python.exe -m pip install -r requirements.txt
./drdoom/Scripts/python.exe -m pip install -r requirements-optional.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
# Set GOOGLE_API_KEY in your local .env.
./drdoom/Scripts/python.exe tools/build_candidate_workspace.py --name candidate-google-grounded-v33 --variant grounded-quotes-v33 --provider google --google-model gemini-3.5-flash-lite --with-vector
./run_current.ps1
```

Open http://127.0.0.1:8769. Do not overwrite an existing configured `.env`. Local environments, credentials, runtime databases and raw experiment results are excluded from Git. The build command creates a fresh runtime without importing recorded results; compatible embedding weights may download on first use.

See [reproduction instructions](docs/REPRODUCE_CURRENT_BUILD.md) for archive setup, reset, optional Groq and offline validation. The default primary profile is Google `gemini-3.5-flash-lite`; the optional Groq profile uses `openai/gpt-oss-120b`.

## What the application demonstrates

The continuing fictional matter is Aster Components v. Horizon Assemblies: conflicting payment accounts and a disputed no-dues certificate. The assistant must distinguish allegations from established facts, retain changing evidence and respect each user's matter and visibility permissions.

| Assignment task | Implementation and comparison |
|---|---|
| T1: orchestration and resource selection | Single-agent, sequential and adaptive modes; dependency planning, bounded tools and observable execution traces. |
| T2: memory and context | Recent, full, retrieval and evidence-focused policies; provenance, selective revision, lessons, confidentiality and real worker restarts. |
| T3: investigation | Direct, iterative and adversarial strategies; original judgments, eight independently accessible NLP outputs and plain/metadata retrieval profiles. |
| T4: proactive workflow | Reactive, proactive and adaptive event review; proposals, exact approvals, stale-source checks, persistent receipts and duplicate prevention. |
| T5: evaluation and improvement | Baseline/proposed benchmark, repeated reliability trials, static/manual/automatic prompt comparisons, evaluator comparisons, component ablation and reduced-budget tests. |

The [coverage matrix](docs/ASSIGNMENT_COVERAGE.md) identifies the actual revisions, measured comparisons and gaps. Historical experiments are not relabelled as the latest Google build. Automatic prompt optimisation is implemented; the recorded small-sample comparison does not demonstrate a tuning or rollback advantage. Live orchestration traces did not establish a parallel speedup; the separate scripted concurrency probe is explicitly labelled.

![VAIDH matter overview from recorded desktop UI validation](docs/evidence/browser/google-v33/overview-desktop.png)

## Try the workflow

After launch, select a trusted demo user and open **AI associate**. Ask for a matter brief that separates the parties' assertions, supporting records and missing evidence. Inspect **Documents & evidence** and **Research library** for original sources and available resources. Use **Memory & activity** to inspect retained context and **Work & approvals** to examine proposed work and saved receipts.

Writes affect local sandbox records. They require the current actor's permissions and an exact valid approval; a model's narrative is not evidence that an action happened. **Reset demo workspace** restores only interactive state. A fresh GitHub clone starts from the initial fixture; it does not contain the saved validation replay. Replaying an entire workflow or running new experiments uses real model calls and quota.

## Recorded validation

| Validation | Observed result |
|---|---|
| Google v33 common benchmark | Proposed 18/18; baseline 12/18 |
| Google adaptive workflow | 16/16 events |
| Google offline / desktop-mobile checks | 217 tests / 21 UI checks |
| R02/R03 final source quotations | 14/14 exact source matches |
| Groq v37 memory repair | One focused live restart/recall case passed; 231 offline tests |

These are known-case development results, not unseen generalisation estimates. Groq v37 has not completed a full 18-trial benchmark. Its earlier v35 benchmark remains 3 passes and 1 failure from 4 completed trials, with further work quota-blocked. Original failures are retained separately; scores from different revisions/providers are not combined. Exact text matching does not prove semantic or legal correctness. The completed 34-claim user review was AI-assisted, not independent expert review.

[Final release](docs/FINAL_RELEASE.md) | [Assignment coverage](docs/ASSIGNMENT_COVERAGE.md) | [Experiment protocol](docs/EXPERIMENT_PROTOCOL.md) | [Architecture](docs/ARCHITECTURE_DIAGRAMS.md) | [Hardcoding audit](docs/evidence/case-hardcoding-audit.json)

Raw execution traces, saved results and runtime snapshots are supplied separately in the source/evidence submission archive. That archive is excluded from Git due to its size. Selected measured summaries remain in `docs/evidence/`. The original root `run_all.py` belongs to the preserved v1 experiment; the selected runtime is built from its named source overlay.

## Verify and reproduce

Validate the supplied data and run offline tests in the selected runtime:

```powershell
./drdoom/Scripts/python.exe VAIDH_Agentic_AI_Data_230/verify_data.py
Push-Location .runtime/candidate-google-grounded-v33
../../drdoom/Scripts/python.exe -X utf8 -m unittest discover -s tests -q
Pop-Location
```

The offline tests make no provider requests. The recorded 217-test result belongs to the frozen evaluated runtime; a fresh checkout's test output is a new verification, not an inherited benchmark result.

The selected runtime's `agent.py` and `baseline.py` are the common CLI adapters: each accepts a case JSON path as its final argument and prints a result JSON object. They use the same agent engine as the UI, with isolated per-case state. Provider credentials must be available to the adapter process. Follow the supplied [benchmark guide](VAIDH_Agentic_AI_Data_230/docs/BENCHMARK_GUIDE.md) and [adapter contract](VAIDH_Agentic_AI_Data_230/common/README.md); invoke the adapters inside the selected runtime, rather than the preserved root v1 implementation. The evaluated profile uses a 420-second worker allowance; the supplied checker defaults to 180 seconds, so declare and match any timeout changes in fresh comparisons.

Recorded verification includes the unchanged supplied-checker replay, source-span checks, SQLite/export comparison and receipt audits. Entry points:

- [Google release evidence](docs/evidence/google-v33-release-review.json) and [source/state audit](docs/evidence/google-v33-validation-audit.json).
- [Experiment protocol](docs/EXPERIMENT_PROTOCOL.md), [efficiency accounting](docs/EFFICIENCY_ACCOUNTING.md) and [report evidence map](docs/FINAL_REPORT_EVIDENCE_MAP.md).
- [Architecture diagrams](docs/ARCHITECTURE_DIAGRAMS.md) and [setup/reset details](docs/REPRODUCE_CURRENT_BUILD.md).

## Repository and submission contents

| Location | Purpose |
|---|---|
| `vaidh/`, root adapters | Preserved original implementation and common adapter contract. |
| `revisions/grounded-quotes-v33/` | Source overlay for the selected Google release. |
| `revisions/person-values-v37/` | Optional Groq memory repair; separate validation identity. |
| `tools/`, `tests/`, `web/` | Build/audit utilities, tests and browser interface. |
| `VAIDH_Agentic_AI_Data_230/` | Supplied fixtures, judgments, annotations, vectors and evaluation-only references. |
| `docs/evidence/` | Selected measured summaries and provenance; model/revision identities remain distinct. |
| Separate source/evidence ZIP | Raw results, traces, SQLite snapshots and evaluated runtimes, excluded from Git. |

The assignment asks for code/results, a personal 3-5 minute face/voice/application video and one scanned handwritten report PDF. The repository is the code entry point. The submission must also provide an accessible download link to the evidence archive and viewable links to the personal video/report. Those links have not yet been added here; uploading source alone does not deliver all required evidence. If the repository stays private, reviewers need access. Production hosting is explicitly not required by the supplied assignment.

## Scope and AI assistance

This project was developed with substantial AI assistance for implementation, debugging, experiments, documentation and review suggestions. Candidate understanding, verification and contribution must be described honestly in the submission. AI-suggested user review is not an independent legal opinion.

All actions affect a local simulation. Demo actors are trusted identities rather than production authentication. Saved validation replays are visibly labelled and separate from fresh live inference. API access and quotas affect availability; actual API expenditure is unknown. This prototype is not production legal advice.

The handwritten report/diagrams, personal demo video and submission links are separate assignment deliverables. The typed report notes are AI-assisted reference material, not a handwritten submission.

Maintained by [Aryan-1947](https://github.com/Aryan-1947). The final report and video should identify personal contributions and reused/AI-assisted work explicitly.

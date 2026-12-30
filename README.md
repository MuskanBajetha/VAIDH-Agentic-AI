# VAIDH AGENTIC AI - LEGAL WORKSPACE

VAIDH is a local, browser-based legal-workspace prototype developed for submission to the **Agentic AI Developer Assignment**, an individual project from the **Exploration Lab, IIT Kanpur**. Built around fictional assessment matters, it demonstrates source-grounded research, document versioning, matter-scoped access, persistent memory, and approval-gated simulated work. It is **not** a legal service and does not provide legal advice.

## Start the application

You need Python 3.11 or newer and PowerShell on Windows. From the repository root:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -X utf8 -m vaidh.server --port 8765
```

Open <http://127.0.0.1:8765>. Keep the terminal open while using the app; press `Ctrl+C` there to stop it.

The UI and saved scenario materials work without a model key. To enable live AI requests, set a provider key in the current PowerShell session before launching:

```powershell
$env:GOOGLE_API_KEY = "your-key"
.\.venv\Scripts\python.exe -X utf8 -m vaidh.server --port 8765
```

The default provider is Google. The app may make external model requests only when a user submits an AI task; opening the app or browsing saved documents does not run an experiment. Provider access and quota affect live requests. Do not commit API keys.

## Demo matters and documents

Choose a trusted demo user in the frontend. Matter A users see permitted Aster Components v. Horizon Assemblies records; Matter B users see permitted Malabar Trading records. The workspace stores the complete synthetic scenario corpus, including document revisions and historical notices. The frontend applies the selected user's matter and visibility permissions when showing records.

All parties, events, notices, messages, and documents are fictional assessment materials. They are not filed or authentic court records. Documents contain competing assertions and should not be treated as findings.

Current frontend captures: [overview](docs/evidence/browser/current/overview-desktop.png), [Matter A documents](docs/evidence/browser/current/documents-matter-a.png), and [Matter B documents](docs/evidence/browser/current/documents-matter-b.png).

Changes to the interactive workspace are persisted in `.runtime/workspace.sqlite3`. Starting the app adds any missing scenario documents without removing existing workspace records. **Reset demo workspace** resets interactive state; it does not erase source fixtures or experiment results.

## What is included

- **AI associate** — ask questions about permitted matter sources and inspect citations and evidence.
- **Documents & evidence** — review current and historical versions and open their source files.
- **Research library** — inspect the supplied judgment collection and retrieval resources.
- **Memory & activity** — review retained context and operational history.
- **Work & approvals** — inspect proposed work and simulated actions subject to permissions and approval checks.
- **Experiments and results** — inspect saved evaluations. Running a new experiment is separate from browsing the demo and may make model calls.

## Verify the checkout

Validate the supplied data and run the root test suite:

```powershell
.\.venv\Scripts\python.exe VAIDH_Agentic_AI_Data_230\verify_data.py
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -q
```

The workspace hydration and matter-visibility regression test can be run by itself:

```powershell
.\.venv\Scripts\python.exe -m unittest tests.test_server_workspace -v
```

Tests and saved evaluations are different: passing a local test does not reproduce or extend a recorded model benchmark. The consolidated [Methodology and Findings](docs/METHODOLOGY_AND_FINDINGS.md) note summarizes the experiment design, recorded results, evidence links, and limitations. Supporting evidence files remain under `docs/evidence/`.

## Repository map

| Path | Contents |
|---|---|
| `vaidh/` | Application, agent, storage, and server code |
| `web/` | Browser frontend |
| `VAIDH_Agentic_AI_Data_230/` | Synthetic matters, supplied research corpus, and validation fixtures |
| `tests/` | Offline tests |
| `tools/` | Build, validation, audit, and experiment utilities |
| `revisions/` | Versioned candidate source overlays |
| `docs/METHODOLOGY_AND_FINDINGS.md` | Consolidated experiment methodology, findings, and evidence links |
| `docs/evidence/` | Selected audit evidence, results, and current frontend screenshots |
| `results/` | Local experiment outputs |

Runtime databases, credentials, and some large experiment artifacts are local or distributed separately; a GitHub clone may not contain every saved runtime or result referenced by historical reports.

## Safety and limitations

This prototype uses trusted demo identities, not production authentication. Simulated actions are not external filings, messages, or transactions. Source matching and citations do not guarantee that an interpretation is legally correct. Review primary sources and obtain qualified legal advice for real matters.

## AI assistance disclosure

AI tools provided significant assistance with implementation, debugging, tests, and documentation. The project author remains responsible for reviewing and verifying the submitted work.

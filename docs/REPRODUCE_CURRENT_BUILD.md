# Reproduce the current build

The default profile is `candidate-google-grounded-v33`, Google `gemini-3.5-flash-lite`. Its code/data identity is in CURRENT_IDENTITY.json and ENGINE_CONFIGURATION.json. Source overlay: revisions/grounded-quotes-v33. It passes 217 offline tests, 21 UI checks, the new 18/18 proposed comparison, full 16-event story and R02/R03 validation. Read FINAL_RELEASE.md for measured scope and remaining limitations.

## Setup and run

From the extracted source/evidence archive root on Windows (GitHub clones first need the isolated build command in README.md):

```powershell
python -m venv drdoom
./drdoom/Scripts/python.exe -m pip install -r requirements.txt
./drdoom/Scripts/python.exe -m pip install -r requirements-optional.txt
if (-not (Test-Path -LiteralPath .env)) { Copy-Item -LiteralPath .env.example -Destination .env }
./run_current.ps1
```

Do not overwrite an existing configured .env. Add GOOGLE_API_KEY only to that local file; never publish it. Open http://127.0.0.1:8769. The launcher accepts the engine under .runtime/ in development or directly under the archive root, verifies its fingerprint and pins model/configuration. It makes zero startup model calls. If the port is already occupied, inspect the existing service or select another port.

Compatible CPU BGE embeddings download public weights on first use when no local cache exists. No GPU is required. Exact environment versions are in docs/evidence/current-runtime-environment.json; caches, environments and weights are excluded. Live inference needs provider access. Saved validation data, original sources and local resources remain usable without new inference.

The Google profile uses six-second request spacing, 120-second HTTP timeout and an explicit 420-second worker allowance. Each run preserves its actual model/tool budgets, temperature and context settings. Common trials request 18000 context characters; research stage checks request 12000. The Groq-only context/output caps in shared engine configuration do not apply to Google. Actual per-run config.json and job files are authoritative.

## Optional Groq profile

Configure GROQ_API_KEY locally and run `./run_groq.ps1`; open http://127.0.0.1:8770. This selects candidate-groq-person-v37 with openai/gpt-oss-120b, context cap 4000, output cap 2048, HTTP timeout 120 and worker allowance 420. Its diagnostic benchmark explicitly requests 1000 context characters and evidence memory. Literal source-layout repair preserves the original text and support labels.

Its fresh brief has 5/5 exact quotes, but its common diagnostic is daily-quota paused at 3 passes/4 completed with 14 units unscored/not run. The actual 200000-token bucket was reached. This is not a full 18-trial result or a new matched baseline comparison. The subsequent v37 memory repair passes a separate focused C03 check and 231 offline tests; this does not replace the v35 benchmark or establish broad research reliability. Google is the primary model. Groq20B was only capacity-probed and is not silently selected.

## Reset and saved replay

Reset demo workspace affects only interactive state. It does not erase original results. The visible replay banner distinguishes actual saved validation data from new live requests.

To load a completed real replay into a genuinely untouched/reset workspace, use:

```powershell
python tools/load_saved_demo.py --candidate candidate-google-grounded-v33 --execute
python tools/load_saved_demo.py --candidate candidate-groq-layout-v35 --execute
```

The helper refuses to overwrite changed user state, makes a backup when necessary, verifies the original result hash and makes no model call. The Google source is its actual 16-event story; the Groq source is its actual brief pilot. It does not manufacture conversations or effects.

## Inspect and validate

For the included Google engine in an extracted archive:

```powershell
python tools/compare_common.py --root candidate-google-grounded-v33 --name development-continuation-v33
python tools/verify_supplied_checker.py --root candidate-google-grounded-v33 --name development-continuation-v33
python tools/audit_release_validation.py --candidate candidate-google-grounded-v33 --output output/google-state-audit.json
```

Use.runtime/candidate-google-grounded-v33 as --root in the development workspace. These are cached/offline audits, not new agent trials. The unchanged checker agrees on 36/36 decisions. Review HTML: output/final-evidence-review.html; source validation summaries and separate AI reviews are in the engine's results/research-stage-validation directory.

For a fresh isolated rebuild, only when the named .runtime directory is absent:

```powershell
python tools/build_candidate_workspace.py --name candidate-google-grounded-v33 --variant grounded-quotes-v33 --provider google --google-model gemini-3.5-flash-lite --with-vector
python tools/build_candidate_workspace.py --name candidate-groq-person-v37 --variant person-values-v37 --provider groq --with-vector
```

A rebuild creates no credential or result copies and does not inherit a live validation claim. Run the appropriate interpreter's `-m unittest discover -s tests -q` inside that engine to repeat offline checks. Recorded historical results are not new rebuild outcomes. Optional frontend QA uses Node and playwright-core 1.66.1 with Chrome; it blocks model/action requests.

The root run_all.py is the preserved original v1 experiment. Do not use it to pretend to resume the current profile. Current new comparison scripts preserve completed failures and stop at infrastructure/quota checkpoints; do not resume a completed trial until it passes. Exact source/model settings and old revisions remain separate. Package only after all model jobs have ended, then verify the resulting archive externally.

If PowerShell script execution is restricted, use `python -X utf8 tools/serve_current_candidate.py --execute` for the primary UI, or pass `--candidate candidate-groq-layout-v35 --port 8770` for the optional profile.

## Optional report reproduction

The application does not require these packages. To regenerate the included figures/PDF with the tested report environment:

```powershell
./drdoom/Scripts/python.exe -m pip install -r requirements-report.txt
npm install --prefix .runtime/browser-test playwright-core@1.66.1
python tools/render_current_comparison.py
node tools/print_report_reference.cjs
```

The PDF printer uses an installed Chrome browser through Playwright. The generated PDF remains typed reference material, not the candidate's required handwritten submission. The pinned Matplotlib/Pillow/PyMuPDF versions are the observed local report-tool versions, not a claim about latest releases.

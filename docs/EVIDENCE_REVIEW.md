# Reviewing evidence and the current UI

The UI at `http://127.0.0.1:8765` now displays recorded structured findings, explicit unknown values, unresolved clarification questions, per-claim source/version/offsets, quotation status and the agent's own support assessment. Text matching and semantic support are deliberately separate. Experiment tables label the agent outcome; success prose is not a benchmark pass.

Run frontend checks without spending model quota:

```powershell
node --check web/app.js
node --test tests/frontend.test.cjs
```

Generate a local review page from completed selected checkpoints:

```powershell
.\drdoom\Scripts\python.exe -X utf8 tools/review_workbench.py
```

Open `output/evidence-review.html`. It contains the frozen answer, failed checks, actual saved effects, provider errors and source context for available structured claims. Enter your own reviewer name. For each claim, inspect the source passage and its qualifications, choose supported/unsupported/uncertain, and write a source-based reason. Leave undecided work unreviewed. Export checked decisions as JSON before closing; browser-local saving is only a convenience.

To produce a separate summary after exporting, use the real downloaded review path:

```powershell
.\drdoom\Scripts\python.exe -X utf8 tools/review_workbench.py --score PATH_TO_REVIEW_JSON
```

The scorer checks the exact evidence snapshot, requires reasons for reviewed decisions, retains unreviewed/uncertain counts, and reports numerator/denominator counts. Unknown denominators produce null, not an invented zero. Original result files, reference labels and assessments are never modified. An updated evidence snapshot can invalidate an old review; keep the original HTML with its matching export.

This supports source-based review; it is not a completed legal evaluation. No review decisions have been fabricated. Claims lacking a saved source passage require inspection of the original public source/version. Published claims alone do not define complete material-evidence coverage; missing findings and competing interpretations still need the assignment rubric.

The generated page is evaluator-only. Do not provide its labels, notes, final-test feedback or scoring references to the agent or prompt optimiser. Explain any post-fix use of final feedback honestly.


## Candidate common review: 26 December 2026

The frozen candidate v2 common snapshot covers all 36 selected trials and 23 explicit emitted claims. `candidate-common-assistant-review.json` and its matching snapshot/summary are under `.runtime/candidate-transport-v2/docs/evidence/`. The review is explicitly AI-assisted; candidate human validation remains outstanding. Twenty-two claims are substantively supported by source/state; one accepts a superseded hearing date. Ten supported claim texts are labelled uncertain/unsupported by the agent, including invalid empty quotations, state-backed action receipts and ambiguous rejection-of-original-proposition labels. These counts do not establish whole-answer completeness or citation validity, and the single unsupported example cannot support a stable error-rate estimate.

The source-based common checker decisions remain baseline 2/18 and proposed 10/18. The separate memory item audit distinguishes saved facts, actual recall, dependent repair and unrelated-data preservation, with four explicit checks per selected fixture. Orchestration traces show zero overlapping tool pairs in the six selected trials, so no measured parallel speedup is claimed; adaptive retrieval did expose all three relevant C06 sources.

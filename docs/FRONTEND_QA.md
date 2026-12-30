# Frontend verification - 26 December 2026

The original app is served at `http://127.0.0.1:8765`. Desktop CUA initialization failed because its Windows sandbox helper could not start. A separately installed headless Chrome test runner then successfully verified the actual working app; no browser or user-profile installation was changed.

Run the reproducible check with:

```powershell
npm.cmd install --prefix .runtime/browser-test --ignore-scripts --no-audit --no-fund playwright-core
node tools/frontend_browser_check.cjs
```

The installed Chrome channel was used. All 19 checks passed with zero uncaught page errors:

- Initial page load.
- Seven main pages at 1440px desktop width and 390px mobile width, with no root horizontal overflow.
- Court search on both plain and metadata profiles using an exact supplied example query; both returned `cosine_bge_m3`.
- Independent NLP resource loading and Escape-key modal closing.

Screenshots and the machine-readable report are under `docs/evidence/browser/`. The desktop overview and mobile assistant screenshots were visually inspected for clipping and layout defects. The screenshots show actual initial interactive state, with no fabricated model output.

The harness blocks model, story, experiment, approval, action and reset POST requests. It made zero model calls and did not change the current actor or workspace content. Research/unit requests only read supplied public resources. This validates interface behavior and source access, not live legal answer quality or complete recovery. Role isolation and derived confidentiality still have their separate backend tests.

UI changes outside the frozen code/data fingerprint show structured findings, unknown facts, clarification questions, explicit agent claim assessment and quotation-match status. They distinguish the agent's outcome from the checked benchmark result. Five frontend rendering/escaping tests pass in addition to the Python suite. The frozen batch fingerprint still matches after these UI changes.

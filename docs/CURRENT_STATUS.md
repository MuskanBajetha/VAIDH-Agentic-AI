# Current project status

The selected primary runtime is Google `candidate-google-grounded-v33`: 18/18 proposed versus 12/18 baseline on the known-case common benchmark, 16/16 adaptive workflow events, 217 offline tests and 21 UI checks. Earlier results and failures remain distinct. See [FINAL_RELEASE.md](FINAL_RELEASE.md) for evidence and limitations.

The optional Groq v37 repair passes one focused memory restart/recall check and 231 offline tests. It is not a full new Groq benchmark. The earlier v35 diagnostic remains 3 passes/4 completed, with a genuine memory failure and additional trials blocked by quota.

All model jobs and both local frontend servers are stopped. Launch with `run_current.ps1` or `run_groq.ps1`; a fresh GitHub clone first needs the build steps in README.md.

The 34-claim user review is complete, with AI-provided suggestions. It is not independent expert review. See evidence/source-review-status.json. Personal reviewer exports and conversation handoffs are kept locally, outside Git. Failed experiments, technical limitations and required AI-assistance disclosures remain documented.

The source/evidence archive retains runtime snapshots and raw results separately from the GitHub repository. The handwritten report/diagrams, personal demo video and accessible submission links remain personal deliverables. Recent documentation and review exports postdate the last archive build.

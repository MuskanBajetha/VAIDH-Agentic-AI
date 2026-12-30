# Semantic duration v31
Derived from v30; only additional core change is generic duration-field synonym normalization, following the existing workspace contract. Values remain model supplied. Ambiguous units are not converted; canonical fields retain priority. No case IDs or expected values in production code. Cached replay of captured Groq output is labelled cached, not a new model trial; original FAILs remain.

Also introduces an explicit configurable worker wall-clock deadline,420seconds in this Groq deployment, to accommodate real token-pacing waits. Model/tool limits remain unchanged and elapsed time includes pacing. This is not a like-for-like latency gain or a pure synonym ablation. Previous170second timed-out trials remain preserved.

Groq also enforces the selected context character budget by dropping whole optional historical session/record/lesson items and marking omissions; the old recursive compactor could exceed its requested budget. Canonical source reads and current goal are not fabricated or rewritten. Google context behaviour is unchanged. v30 public-citation input still hit413; this final profile therefore requires a distinct fresh size check.

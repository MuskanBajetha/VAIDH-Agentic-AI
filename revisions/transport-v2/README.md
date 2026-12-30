# Isolated JSON transport candidate

This directory is a reviewable candidate, not the active implementation. `llm.patch` shows changes against the frozen `vaidh/llm.py`; `llm.py` is the proposed complete module. Never copy it into the original evaluation while continuing that batch.

Changes: explicit complete nesting example in the strict agent prompt; local validation of root/final/action/claim shapes, action/final mutual exclusion, typed offsets and nested dynamic JSON objects before tool execution. No evaluator answers or fixture-specific values were introduced. The same provider/model, strict schema and permission-checked tool engine are retained.

Six new offline tests exercise flattened fields, extra root fields, conflicting actions/final, arbitrary new source IDs/versions, malformed JSON payload types, invalid spans and request construction. They pass as part of the 62-test continuation suite. Tests use mocked provider responses and do not establish live Groq reliability, better accuracy or successful final evaluation.

Live validation requires a new separately identified evaluation after enough quota is available. Keep original failures. If final feedback informs this candidate, report subsequent tests as post-fix. A future test should compare transport error rate, repair calls, task/state success and context/token overhead; the new example adds context cost.

## CPU encoder loading correction

The optional latest Transformers loader attempted to fetch an additional automatic safetensors-conversion PR after the original pinned weights had downloaded. The isolated validator and candidate `corpus.py` now explicitly select the original pinned weights with `model_kwargs={"use_safetensors": false}`. The supplied encoder model/revision, CPU device and normalization are unchanged; no remote repository code is enabled. This avoids a redundant multi-gigabyte download and worker startup timeout. Original `vaidh/corpus.py` remains frozen and unchanged. The candidate therefore differs in `llm.py` and this encoder-loading option, both separately reviewable in this directory. Do not claim compatibility until the actual fresh-vector audit passes.

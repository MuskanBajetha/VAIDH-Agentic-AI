# Compatible vector retrieval - verified 26 December 2026

The optional CPU encoder is now available in the separate `.runtime/vector-venv` environment. The exact supplied BAAI/bge-m3 revision `5617a9f61b028005a4858fdac845db406aefb181` reproduced all four supplied example query vectors at 1,024 dimensions, with cosine similarity approximately 1.0 (small floating-point excess above 1 in one raw value is numerical rounding). Normalization and CPU execution match the declared setup. Source embeddings were not regenerated or changed.

`docs/evidence/fresh-query-vector-audit.json` contains four fresh-query retrieval runs: full R01 and R02 on plain and metadata profiles, top 10 each. All 40 source spans match exactly. The isolated candidate runtime also encoded a genuinely unfamiliar query and returned three exact-source vector hits; see `candidate-runtime-vector-check.json`. This is genuine query encoding, not a lexical fallback or reuse of the four demonstration vectors.

## Supplementary ranking results

| Full question | Plain reference-document recall at 10 | Metadata reference-document recall at 10 |
|---|---:|---:|
| R01 | 3/4 | 1/4 |
| R02 | 2/4 | 0/4 |

These are evaluator-only document-identity proxies from `fresh-vector-reference-document-proxies.json` and CSV. They do not establish semantic passage relevance, complete issue/evidence coverage, or legal support. The reference bundle is not exhaustive. The negative metadata result is retained; enriched context is not assumed to improve this query formulation. Complete LLM-led investigation comparisons remain pending provider capacity.

## Reproduce without changing original evaluation

```powershell
.\.runtime\vector-venv\Scripts\python.exe -X utf8 tools/validate_query_encoder.py --local-only
.\drdoom\Scripts\python.exe -X utf8 tools/score_vector_retrieval.py
```

The public model cache is under `.runtime/model-cache`; dependencies are recorded in `docs/evidence/optional-encoder-dependencies.txt`. Download the exact pinned minimal snapshot if the cache is absent. The isolated candidate loader explicitly excludes optional ONNX and converted-PR weight downloads and loads only the required pinned local files. No provider key is required for public encoder download or CPU inference.

The original v1 batch remains on its frozen `ENABLE_LOCAL_EMBEDDINGS=0` setting and original engine. Do not retroactively call its arbitrary-query retrieval vector-based. The separately identified candidate v2 evaluation has enabled the verified CPU encoder and frozen its identity; common trials are complete and later task groups are running. Its changed engine modules are `llm.py` and `corpus.py`; review both patches under `revisions/transport-v2/`.

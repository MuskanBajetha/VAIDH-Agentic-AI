# Current model choice and evidence

Checked 26 December 2026 using the live OpenRouter catalog, endpoint metadata, account capacity and small explicitly synthetic/provider probes. Recommendation: **Nvidia Nemotron 3.5 Super VL (free), pinned to Nvidia, with reasoning disabled for the current structured agent pipeline**. This is the best usable free endpoint verified in this session, not proof of globally best legal reasoning. Actual court-source research still needs evaluation.

## Why this choice now

The model is designed for reasoning, document understanding and tool use, with up to1M context. Its reasoning can be disabled, which avoids consuming a small generation budget before JSON appears. These capabilities are documented by [Nvidia](https://research.nvidia.com/labs/nemotron/Nemotron-3.5-Super-and-Lightning/). The live endpoint advertises structured output support and zero prompt/completion price. The new adapter pins Nvidia, requires all parameters, prohibits endpoint/paid fallback and enforces zero price ceilings.

The actual project C02 preflight passed all checks in2 model calls and2 tool calls, 5.5seconds. The actual isolated workspace passed124 offline tests. This establishes compatibility and one small task, not complete research quality or repeat reliability. Raw evidence is under `.runtime/candidate-openrouter-nvidia-v8/results/model-preflight/`.

| Candidate | What was verified | Current decision |
|---|---|---|
| Nvidia Nemotron3.5 Super VL free | Valid strict JSON in synthetic probe; project smoke PASS; reasoning-off works | Use for the next controlled research test |
| GLM5.3 free / Decart | Large agentic model,1M context, structured outputs advertised; both live attempts upstream429 | Strong shortlist, currently unavailable to this account/route |
| INTELLECT4 free / PrimeIntellect | Agentic/knowledge-work model; first2,000-token attempt spent all output on reasoning; larger-budget attempt upstream429 | Not yet verified for our JSON pipeline |
| Particle1 free | Tool/coding model and structured output advertised; live attempt upstream429 | Reserve alternative; no quality conclusion |
| GPT-OSS120B free | Earlier model page exists, but ID absent from current live catalog | Do not keep targeting the stale free ID |

[GLM model page](https://openrouter.ai/z-ai/glm-5.3:free), [INTELLECT launch report](https://www.primeintellect.ai/blog/intellect-4), [Particle launch report](https://particle.ai/blog/introducing-particle-1). INTELLECT?s strongest published agent benchmarks use its native recursive-language-model harness; those results cannot be assumed to transfer to this project?s JSON tool descriptors. No vendor benchmark is treated as our own legal-quality evaluation.

## Probe interpretation

The synthetic fixture tests superseded source versions, tentative payment assertions and exact approval boundaries; it is not an assignment benchmark case. Nvidia?s raw score was5/7. A source-based rubric audit found one null-only check ambiguous because the prompt permitted boolean or null. The four quoted strings are all unique exact source text, but raw model offsets are wrong. The existing deterministic exact-anchor guard can repair those positions. Preserve the raw checks and this interpretation separately. No unsupported legal quality gain is inferred.

## Account and Hugging Face

OpenRouter account introspection confirms free tier,50 free requests/day and zero prepaid credit. The per-key100 credit cap is not an account balance. Failed upstream attempts did not consume the observed free-request counter; one successful initial model attempt did. No paid request, purchase or top-up has been made.

The Hugging Face token authenticates and is fine-grained; the account is not PRO. Authentication does not prove inference credit or endpoint access. Current [HF pricing](https://huggingface.co/docs/inference-providers/pricing) does not promise included inference credits for free accounts. A separate user preference about using existing prepaid credits is pending.

## Reproducibility

Public catalog/endpoints, safe account capacity, raw synthetic responses and exact checks are saved in `docs/evidence/model-selection/`. The selected model has a separate source overlay `revisions/integrated-openrouter-v8/`, runtime workspace and fixed identity. Current runs use context12000, output4096, reasoning disabled, compatible pinned BGE-M3 vectors and the unchanged supplied dataset. Original v1, evaluated Groq v2 and Groq post-fix v7 results remain distinct. The earlier key watcher was stopped before it could call the stale GPT-OSS free ID.


## End-to-end findings after selection

The Nvidia endpoint is usable and free, but the first legal-research runs expose limits that the simple smoke could not detect. V8 failed malformed JSON embedded inside args_json; v9 native typed arguments removed parsing repairs but used all six turns without a final; v10 reserved a final turn but asked for unnecessary read approval; v11 explicitly read-only research produced a substantive partial R02 answer in5 calls,18 tool calls, with zero format repairs. It still omits a necessary competing voluntary-settlement analysis, has citation defects, and is not a complete Task3 success. No globally best legal-model claim is justified.

V12 adds observed chunk-ID aliases and unique exact public-quote anchoring (141 offline tests). It never repairs paraphrased or ambiguous quotations. In the saved v11 answer, only one of the two public quote strings is an exact unique substring; the other remains unverified. A separate evaluator study now uses the audited synthetic v2 trace set; original agent runs are not repeated or relabelled.

GLM and INTELLECT capacity was rechecked after a cooldown; both still returned upstream429. OpenRouter initially showed50 free requests/day and zero prepaid credits. The user has saved a valid key; the obsolete GPT-OSS watcher was stopped before it could use the stale free-model ID. Existing-credit spending preference is still pending; current inference remains price-capped at zero.


## Current checkpoint: completed evaluator comparison and pending source-synthesis approval

OpenRouter key is saved and authenticated. The pinned zero-price Nvidia endpoint completed the 15-call independent evaluator comparison: final-outcome recall 2/9, agreement 8/15; state/trace and independent judge each recall 4/9, agreement 10/15. These are checker-label comparisons over 12 frozen synthetic cases plus three separate stressors, not legal-expert ground truth or new agent trials. See docs/evidence/frozen-evaluators-reviewed/comparison-summary.json.

The v12 R01 probe completed five model calls and 18 successful tool calls but abstained with a meta-plan despite observed court sources. Preserve that failure. The separate research-synthesis-v13 revision and candidate-openrouter-synthesis-v13 runtime pass 146 offline tests. Its final writer receives deduplicated observed source blocks and a final-only schema. No live v13 call has executed and no research-success claim is justified.

The exact local payload preview is docs/evidence/synthesis-recovery-reviewed/writer-payload.json, with source-provenance-audit.json verifying supplied public editions and explicitly synthetic story documents. Automatic approval review rejected sending it to OpenRouter/Nvidia twice, including after minimisation and provenance checks, because specific user approval is required for this payload and destination. A user question is pending: approve this assignment's public/synthetic source analysis, approve this preview only, or keep local. Do not retry through another wrapper or UI without approval. No credentials, actor metadata or raw model prompts are in the preview.

No agent evaluation is currently running. UI at localhost:8768 serves v12; latest staged source is v13. Original v1 and v2 remain preserved, and v2 workflow is configuration-paused on 8192-request versus 8000-TPM HTTP413. Groq v7 separately hit an actual daily token limit. OpenRouter has zero prepaid balance, free allowance 50 successful calls/day; approximately three calls remained after the last R01 probe, unrefreshed. No paid inference is authorised. Check live account metadata before another approved call.

Remaining work includes live validation of v13 (approval-dependent), unfinished workflow/lesson-transfer experiments, semantic legal review, and the user's handwritten report and personal video. The ZIP is an interim snapshot, not a completed assignment. Do not merge provider/revision scores or label observed development cases unseen.


## Latest checkpoint: source transfer approved; research validation completed with limitations

The user explicitly approved the requested research validation and public/synthetic source transfer to OpenRouter ? Nvidia. Do not ask for that approval again within this scope. The later privacy question was answered by checking official OpenRouter policies: Nvidia is listed as retaining prompts and permitting training. Only the verified public judgments and fictional assessment sources were sent; no keys, actor metadata or real client records were included. Earlier pending-approval notes are historical.

Read docs/RESEARCH_VALIDATION.md and docs/evidence/research-validation-summary.json. V13 writer-only recovery made one free call over 11 observed source blocks: substantive answer, 7 claims, only 4 exact quotes. A separate same-model AI source-review call covers 4/4 criteria but accepts only 1/7 claim/citation dispositions (6 uncertain). Not expert validation or a new end-to-end agent trial. V12 original failure is unchanged. V14 exact-quotation-choice revision passes 152 offline checks, but its sole live call exhausted 4096 output tokens and was preserved as an unscored format failure. The old parser selected a nested object in truncated JSON; do not salvage partial output or count it as success.

Latest staged source revisions/bounded-synthesis-v15 and runtime candidate-openrouter-bounded-v15 pass all155 offline checks. They bound final output, reject incomplete whole JSON, and record finish_reason. NO LIVE V15 CALL HAS RUN. Original v1/v2 and all earlier source identities/results remain untouched. Current UI localhost:8768 still serves v12; do not imply it runs v15.

Actual authenticated OpenRouter allowance now confirms used50/limit50/remaining0 free requests, zero daily spend. Stop model calls until actual quota returns; no purchase/paid fallback is authorised. Exact reset time is not established. The recovery driver checks current capacity before inference and refuses duplicate attempts. Future command: python -X utf8 tools/recover_reviewed_synthesis.py --candidate candidate-openrouter-bounded-v15 --execute; then, only if a complete result exists, tools/review_recovered_research.py with the same candidate and --execute. These are development recovery calls, never unseen trials. User requests autonomous continued execution; run prepared commands when capacity permits, not repeated confirmations. No quota watcher was started in this step.

Independent 15-trace evaluator comparison remains completed (final outcome recall2/9, state/trace4/9, independent judge4/9). Research semantic quality and full strategy/profile studies, live workflows/lesson transfer and personal handwritten report/video remain incomplete. Refreshed ZIP includes latest staged source and preserved failure history; it remains an interim snapshot.


## Available-key continuation after OpenRouter quota

The user requested using the other configured keys. Tiny synthetic capacity probes confirmed Google3.5 Flash-Lite and Groq are responding; the default Groq catalog request's403 did not establish a bad key. Google3.5 passed C02 and completed directR01, then repeatedly returned503 on R02/transfer. Separate Google3.1 Flash-Lite native-schema candidate passes159 offline checks, C02, and all three workflow stress cases; full-story cases all failed at an action-contract boundary. These differences are not a global model ranking or a matched provider-quality comparison. See CURRENT_STATUS.md and the actual Google31 manifest.

Official Google docs list both Flash-Lite models with a free tier: https://aistudio.google.com/docs/models/gemini-3.5-flash-lite and https://aistudio.google.com/docs/pricing#gemini-3.1-flash-lite. Inputs on the free tier can be used for product improvement. No billing upgrade, purchase or paid-only model was selected. Actual account-level charges remain unverified and cost fields stay unknown. HF auth and inference permissions work, but its108-model catalog advertises no zero-price model and account credits are unverified; no HF inference call was made in this continuation. Groq's retained-transfer condition later hit a real200000-TPD block with a short refill delay, not an immutable24-hour ban.


## Latest capacity checkpoint:26December2026

Google3.1 explicitly exhausted500free-tier requests/day, reporting about18.5hours until retry. Its pending new checkpoint stays preserved. Minimal fresh authenticated probes show Google3.5FlashLite and GroqGPTOSS20 accessible. Google3.5 is separately pinned in candidate-google35-release-v25, with unchanged frozen v24 core and no within-comparison model fallback. Its R02source-backed output and retained-lesson condition succeed; the full matched benchmark is ongoing. Groq20has only a minimal capacity probe, not a demonstrated assignment result. Actual account spend remains unverified and null; no billing upgrade or paid-only inference is authorised. See evidence/fallback-capacity-after-google-daily-limit.json.

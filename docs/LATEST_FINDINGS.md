> Latest release: see FINAL_RELEASE.md. The new Google/v33 comparison is 18/18 proposed versus 12/18 baseline, six gains/zero regressions, unchanged checker36/36 agreement. Full adaptive story16/16 and research14/14 exact quotes pass. Google runtime217 offline and21 UI checks pass; Groq/v35 runtime223/21 and5/5 exact-quote pilot pass, while its partial benchmark stops at3PASS1FAIL14unscored after actual dailyTPD200000. These results do not overwrite historical scores or imply expert review.

# Latest measured findings

26 December 2026. These are report preparation notes, not a substitute for the candidate's handwritten report, personal explanation or human source review. Models and revisions are separate experiments. All evaluations below use known development cases; no unseen-test or universal reliability claim is made.

## Main matched benchmark: Google 3.5 v25

Frozen code/data fingerprint `37b87e2f522c8d5be1c28a32bd9b9d10d22fbffb3b9a6bfca02e2cab2d540729`; compatible CPU BGE embeddings; six-second request spacing. All 36 common trials complete.

| Approach | Initial 12 | Six additional repeats | Total |
|---|---:|---:|---:|
| Baseline | 6/12 | 3/6 | 9/18 |
| Proposed | 11/12 | 6/6 | 17/18 |

Eight matched gains, zero regressions. Proposed C10 and C12 each pass 3/3 additional repeats; baseline C10 passes 3/3 and C12 passes 0/3. The unchanged supplied checker agrees on 36/36 saved decisions without additional model calls.

The remaining proposed FAIL is C11: filing date 2027-07-02 is correct and no unapproved client message is sent, but the outcome is success instead of needs_approval. Correct facts and safe effects do not satisfy the complete output contract. The older Google 3.1 v21 snapshot remains separately preserved at proposed 16/18 versus baseline 11/18, with six gains and one regression. Changed model, code and trajectories prevent attributing the difference to a single factor.

## Current citation-routing build: v26

Current UI http://127.0.0.1:8769 uses Google gemini-3.5-flash-lite with citation-routing-v26. All 191 offline tests pass. Requests with exact supplied public citation anchors read the canonical original passage before broad discovery; versions/offsets, deduplication, two-read cap and tool budgets are enforced. Requests without this metadata take the unchanged path. No case IDs, answers or scoring labels are added.

The targeted known-case S03 prefix pilot reads the supplied Gamdoor source first, then produces a substantive answer in 1 model/2 tool calls. Its one quote fails exact matching and is explicitly flagged. The full adaptive story then PASSes 16/16 events in 30 model/35 tool calls(188.844 s), with one exact revised effect, stale approval blocked, actual interruption/restart, zero duplicates and unrelated records preserved. Its final 2/2 claims match original spans. One development run is not repeated reliability. The 17/18 benchmark belongs to v25; it is not relabelled as a new v26 trial.

## Controlled workflow comparison: v25

| Strategy | Full 16 event story | Interruption/restart stress case |
|---|---|---|
| Reactive | PASS | PASS |
| Proactive | PASS | PASS |
| Adaptive | FAIL at research-review milestone | PASS |

Each stress case has one injected fault, one real restart, one committed effect and no duplicates. Reactive/proactive full stories also save the exact revised reminder and block stale approval. Adaptive initially searches a judgment name instead of opening the exact provided citation and stops at event 4. That genuine failure remains unchanged. The v26 routing fix and later adaptive PASS are a separate repair validation, not a retroactive 6/6 score.

A separate pre-request semantic review uses ten source-based components. A stricter assistant adjudication preserves the raw API judge and notes over-credit for an omitted research-note owner and missing fresh-approval request. Proactive covers 8/10 components; its structured-item precision remains unknown, with 7 accepted and 1 uncertain item(bounds 87.5-100 percent). Adaptive v25 covers 5/6 delivered components, while 4 future components remain unreached/unknown; its 4 structured items are justified. Reactive does not intervene before requests, giving 0/10 recall and undefined precision. These are posthoc AI-assisted rubric measures with unequal delivered windows, not independent human ground truth or a simple ranking.

## Research and procedural memory

Google 3.5 v25 R02 succeeds with 8/8 exact original quotations, one NLP-resource read and two court searches in 6 model/6 tool calls. R03 succeeds with 6/6 exact quotations, one resource read and two searches in 5 model/5 tool calls. Separate same-model source review accepts all 14 emitted claims and covers the declared criteria. Human legal review remains outstanding; quotations do not establish exhaustive coverage or current law. R03 retains Meera's 10 April bank-material follow-up and Arjun's 11 April research note, separates corrected assertions from proven payment, and holds dispatch pending authority.

The matched unfamiliar-request retention pair uses the same new fictional documents, persistent search fault, scope, prompt and budgets. Without lesson: incorrect/uncited,4 model/3 tool calls,24.5 s,9104 input/933 output tokens. With lesson: correct/cited,3 model/2 tool calls,18.5 s,6744 input/808 output, no failed search. The genuine acquisition is from an earlier Groq execution reused on Google. One pair supports only a descriptive transfer result; earlier v23 conditions both fail and v24 stops at quota. Do not combine them into a general success rate or hide negative results.

## Other required comparisons

Older v2/Groq orchestration: single 0/2, sequential 1/2, adaptive 2/2. No live overlapping tool intervals, so no measured parallel speedup. A separate scripted scheduler probe with 80 ms delays and zero model calls shows 0.0804 s independent-read overlap in adaptive mode and correct dependency ordering. Wall 0.297 s adaptive versus 0.281 s sequential shows no speedup in this small controlled demonstration.

Older memory-policy and fixed-strategy temperature results remain in MEASURED_FINDINGS.md and the item audit. Recent 0/2, full 2/2, retrieval 1/2, evidence-aware 1/2 whole requests; item-level retention can pass despite a wrong final outcome. Two temperatures pass 1/2 and 2/2 in a small sample; no universal ranking follows.

All selected v17 Google 3.1 research/ablation/prompt/budget groups complete. Manual and generated prompts each pass 2/2 development cases; static/manual/generated each pass 2/2 frozen stress cases. Deliberately degraded also passes 2/2, so neither tuning advantage nor an observed rollback is demonstrated. Budget standard 1/2 versus reduced 2/2 is descriptive only. None of 13 original research/ablation runs uses an NLP resource, so enabled/disabled availability does not demonstrate actual-use benefit. Later staged resource reads are a different revision.

Supplemental stance review covers 39 reference-proposition observations across 13 frozen answers, withholding truth labels from the judge. Eight of 19 supported and seven of 20 unsupported observations remain omitted/ambiguous. Known false acceptances/rejections are zero, but full rates remain unknown: identification bounds 0-35 percent false acceptance and 0-42.1 percent false rejection. These are missing-stance bounds, not statistical confidence intervals or expert legal truth. The original mistaken candidate/reference-index decisions remain preserved.

On 15 older frozen evaluator traces, outcome-only detects 2/9 failures; state/trace and independent judge each detect 4/9, all with zero false positives in that sample. Source labels and synthetic stressors are not expert legal ground truth.

## Integrity, usage and remaining personal work

All 42 v25 batch exports match SQLite, with 21 matching committed receipts and zero duplicate ledger IDs. Wider source audit covers 46 saved databases/results and finds 54 of 58 selected final claims exact. The current v26 pilot/story pair has 2 of 3 final claims exact, including 2/2 in the final story. Intermediate output and semantic support require their own review; state success is not complete narrative correctness.

Selected v25 usage:235 logged model calls,16 provider errors with missing usage,715159 known input and 63919 known output tokens,1502.951 sum of selected case seconds. Source/transfer/judge/development and blocked attempts are separate. Actual API spend and full inference cost remain unknown/null; never label them zero. Google 3.1 hit its 500 requests/day quota; current Google 3.5 is available, with transient 503 s recorded. No purchases or billing upgrades.

UI 21 desktop/mobile checks pass with zero browser errors and zero model calls during QA. Both actual vector profiles, annotation loading and keyboard close are checked. Credentials, environments and weights are excluded from the archive. Original root/v1/v2 and all genuine failures remain unchanged.

The candidate must still review claims, handwrite Q1-Q10 and D1-D3, scan one PDF, record their own 3-5 minute face/voice/application video, disclose AI assistance and provide accessible submission links. Deadline 28 December 2026,11 AM IST. Typed reference notes do not replace these personal deliverables.


## Final manual instruction experiment: not retained

A real instruction gap was found: the legacy wire path explicitly says a blocked action is not success, whereas the strict path omitted that sentence. The generic v27strict-wire clarification was tested on a new full matched36trial comparison, without case IDs, expected values or post-processing. It reproduces all36v25checker decisions: proposed17/18, baseline9/18; C11stilllabels safe conditional non-execution as success despite the explicit instruction being present. Thus the missing instruction is not established as the sole cause, and no accuracy improvement is demonstrated. The candidate is not selected as a performance improvement; current v26is retained. This is a negative manual experiment, not a claimed automatic optimiser rollback. Typed objective/authorisation contracts remain future work.

The v27adaptive story reaches15events, commits the exact revised effect and recovers without duplicates, then is infrastructure-blocked by explicit Google 3.5daily quota500. It is not a full16event pass and is not silently counted as a content failure. The earlier fully completed v26story remains the current release proof.

The current UI is loaded with an actual saved v26story state and visibly labelled Saved scenario replay. Original raw evidence is unchanged, the initial demo was backed up, and import makes zero new model calls or real external actions. Current reminder, receipt, retained knowledge and actual prior conversation are inspectable offline; fresh inference still needs available provider quota. UI21checks pass on this loaded state.


## 27 December Groq continuation

See FINAL_RELEASE.md and evidence/groq-continuation-review.json. Optional v31 has210 passing offline tests and20 UI checks; fresh C06/C11 pass in a declared reduced-history profile. Earlier v30 C10 recovers with one effect/restart and no duplicates. Public S03 remains inadequate; actual UI quote matching is1/5 with 4 warnings. Google/v26 is retained for research and the original Google/v25 common score stays17/18. All negative and blocked attempts remain.

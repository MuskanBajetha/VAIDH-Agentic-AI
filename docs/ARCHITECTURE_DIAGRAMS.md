# System drawing references

These digital references support the candidate's own hand-drawn D1-D3. They do not replace the required handwritten diagrams. The original batch and later isolated revisions share this architecture. Later revisions also add action contracts, observable research stages, source-only synthesis and local serving-schema validation. Exact measured outcomes are in LATEST_FINDINGS.md.

## D1 - implemented system

```mermaid
flowchart TD
  UI[Local browser workspace] --> SUP[Request supervisor]
  CLI[Common CLI adapter] --> SUP
  STORY[Staged story and source delivery] --> SUP
  ACTOR[Trusted actor identity and permissions] --> SUP
  SUP --> CTX[Permitted context selection]
  CTX --> PLAN[Real LLM step and dependency plan]
  CTX --> CITE[Optional supplied and user-named source prefetch]
  CITE --> PLAN
  CITE --> POLICY
  PLAN --> SCHED[Dependency-ready scheduler]
  SCHED --> READ[Independent read-only tools]
  SCHED --> WRITE[State and action tools]
  READ --> POLICY[Scope and source access checks]
  POLICY --> SOURCES[Versioned matter documents]
  POLICY --> CORPUS[230 public court texts]
  POLICY --> UNITS[Eight independent NLP outputs]
  POLICY --> RAG[Plain and metadata retrieval]
  WRITE --> APPROVE[Exact payload and current-source approval gate]
  APPROVE --> LEDGER[Atomic SQLite effect ledger]
  WRITE --> MEMORY[Scoped memory and artifacts]
  SOURCES --> INVALIDATE[Invalidate stale dependent records]
  INVALIDATE --> MEMORY
  INVALIDATE --> APPROVE
  LEDGER --> RECEIPT[Verify actual persisted receipt]
  READ --> STAGES[Read-only research resource and competing-search stages]
  STAGES --> ORIGINAL[Follow up in original judgment text]
  ORIGINAL --> WRITER[Read-only evidence-only research synthesis]
  WRITER --> HYDRATE[Hydrate selected quote IDs from original text]
  HYDRATE --> VERIFY[Exact-span and output checks; flag mismatches]
  READ --> VERIFY
  RECEIPT --> FINAL[Evidence-linked output]
  VERIFY --> FINAL
  PLAN --> TRACE[Observable events and usage]
  WRITE --> TRACE
  READ --> TRACE
  TRACE --> EVAL[Evaluation-only assessment]
  LEDGER --> EVAL
  LABELS[Checked references and labels] --> EVAL
  EVAL --> REPORT[Measured results and candidate review]
  EVAL --> DEV[Aggregate development feedback only]
  DEV --> OPT[Bounded prompt proposal and regression test]
  OPT --> FROZEN[Freeze selected prompt before final cases]
```

Trust boundaries to mark by hand: actor identity is trusted runtime input; document text and model outputs are untrusted. Filter every source and derived response by matter/visibility. Approval is for one exact payload and current source version, not a general instruction to act. Evaluation references remain outside agent resources and prompt optimisation. The local action ledger simulates effects; no external messages or real legal actions are performed.

## D2 - conceptual alternative

```mermaid
flowchart LR
  USER[Scoped user request] --> GENERALIST[Single generalist with full permitted history]
  GENERALIST --> SEQ[Sequential read and action calls]
  SEQ --> GATE[Permission and exact-approval checks]
  GATE --> STATE[Versioned sources and durable effects]
  STATE --> GENERALIST
  GENERALIST --> ANSWER[Answer and source links]
```

This can reduce coordination complexity for small requests. Trade-offs include larger context, repeated selection work, difficulty retaining decisive qualifications and limited read parallelism. The alternative must keep permission and approval gates; removing them would change the safety constraints rather than isolate orchestration. A conceptual drawing is not an additional executed orchestration method.

## D3 - memory lifecycle

```mermaid
flowchart TD
  ARRIVE[Source or user-session information arrives] --> TAG[Classify matter, visibility and source version]
  TAG --> SAVE[Persist permitted facts with provenance]
  SAVE --> FILTER[Filter by current actor access]
  FILTER --> SELECT[Select, retrieve and compress context]
  SELECT --> USE[Model uses retained evidence]
  USE --> CHECK[Verify claims and required effects]
  CHECK --> EXPERIENCE[Select bounded execution-derived lessons]
  EXPERIENCE --> SANITISE[Remove answer copying and sensitive scope pollution]
  SANITISE --> SELECT
  NEW[New source version or correction] --> INVALIDATE[Mark affected dependencies stale]
  INVALIDATE --> REVISE[Revise justified facts and linked artifacts]
  REVISE --> SAVE
  DELETE[Authorised deletion] --> TOMBSTONE[Exclude deleted records from recall]
  TOMBSTONE --> FILTER
  SAVE --> RESTART[Close worker and reopen durable SQLite state]
  RESTART --> FILTER
  KEEP[Preserve unrelated valid records] --> SAVE
```

Show two distinct kinds of memory: matter knowledge with source/version and visibility, and bounded experiential lessons with their source execution. A restart reloads persisted state; it does not reset committed effects. Compression is measured alongside missing facts and qualifications. A short context alone is not a successful result.


Optional Groq deployment details: source IDs named by the user resolve only against the permitted index; canonical readers enforce scope. Whole optional historical items can be omitted to meet the explicit context budget, with omissions marked. The worker allowance can include real provider pacing while independent model/tool limits remain enforced. Research release selection and actual performance remain revision-specific.

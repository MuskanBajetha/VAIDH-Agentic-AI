# Bounded research output v15

Separate staged development revision after the v14 writer output was truncated. Adds strict whole-object parsing, explicit finish_reason logging and a distinct output-budget-exhausted error. A valid nested object inside a truncated outer response is never accepted as the final result. The extractive writer schema limits answer length, claim count (eight), fact entries (six), and follow-up lengths/counts, with matching local validation. Eight claims can omit material issues; coverage must still be evaluated. Quotation choices remain exact observed text and are not semantic proof.

All 155 offline checks pass in the actual candidate-openrouter-bounded-v15 runtime. No live v15 call has been run because the authenticated free account is at 50/50 requests today. No paid/provider fallback or automatic repeated trial is used. Original v1/v2 and every v8-v14 outcome remain preserved.

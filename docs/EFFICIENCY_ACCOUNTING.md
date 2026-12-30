# Efficiency accounting notes

`tools/report_efficiency.py` produces separate selected-run accounting under `docs/evidence/`. It preserves original costs and flags missing token usage rather than treating unknown failed-call tokens as zero. Its default scope is only the 14 completed selected baseline checkpoints; it excludes historical development and infrastructure-blocked attempts, which must remain separate in a complete report.

On 26 December 2026, [Groq's supported-model page](https://console.groq.com/docs/models) listed GPT-OSS 120B at USD 0.33 per million input tokens and USD 0.71 per million output tokens. The supplemental report calculates an **uncached list-price equivalent for reported tokens only**. This is not a bill, a complete inference cost, proof of expenditure, or an upgrade to a paid plan. Original `cost: null` fields remain unchanged.

Unknown usage from schema-validation failures is material. A run with a known successful call and unknown failed-call tokens does not have complete token accounting merely because its sum is numeric. The report counts calls with known and missing usage explicitly. Actual expenditure and total inference cost remain null without complete provider usage/billing data.

Per-case elapsed time includes its measured pacing and retries. Summing selected cases excludes waits between attempts, quota pauses and manual downtime. Pair time and tokens with quality, state correctness and policy outcomes; a failed case that ended quickly is not a successful optimisation.

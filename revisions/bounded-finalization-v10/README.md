# Bounded finalization v10

Separate post-observation revision from v9. Native argument parsing eliminated all format repairs in the R02 probe, but the model used all six turns on further actions and never finalised. This revision reserves the last model turn (or a no-tools-remaining turn) for a final-only schema, using only already observed evidence and saved state. Missing evidence requires explicit abstention; it never fabricates completion. Tool requests during finalization are blocked independently of model transport. The local wire validator checks the same offered-capability schema as the provider.

Durable session ingestion and observation turns are exempt so a one-call trusted memory write can still return its verified receipt. Same model/endpoint, source data, permissions, budgets and context as v9. Existing v9 result remains a genuine unsuccessful development probe; no unseen improvement is claimed.

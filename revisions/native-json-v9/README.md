# Native JSON transport v9

Post-observation development revision from v8. V8 research performed10 tool calls but terminated on malformed JSON text inside args_json. V9 represents tool arguments as native typed objects, with separate closed schemas per capability and allowed public source editions. Only offered capabilities enter the request schema; local tools continue checking actor scope, source authority and exact approvals. Local validation rejects extra fields, wrong types, unsupported tools, bad editions and non-finite numbers before execution.

Structured final facts and prepared payloads use typed key/value records converted to the engine?s dictionaries. Values support string, finite number, boolean, null and lists of strings. Nested arbitrary fact/memory objects are explicitly outside this scalar contract; text artifacts remain strings. This representational limit is disclosed rather than silently approximated. Optional null tool arguments are omitted; a null memory value is retained. Duplicate keys fail closed.

The Nvidia endpoint and free-only routing remain fixed; reasoning disabled, context12000 and output4096. All134 tests pass in the actual isolated runtime. No live improvement is claimed before separate preflight. Every previous revision and its failures remain intact; this is not unseen-test evidence.

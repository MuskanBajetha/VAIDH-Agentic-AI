# Staged exclusive transport v4

This is a post-common-evaluation hypothesis based on v2 mixed action/final failures. It is not installed in the frozen v2 workspace, and no live improvement is claimed.

The strict root remains an object with plan, decision and step. A nested anyOf permits an object containing one required action plus optional additional actions, or an object containing only final. Both branches prohibit additional properties. This avoids depending on array minItems/maxItems support. The required first action prevents a schema-valid plan-only no-op; the local validator also rejects malformed or empty phases and translates the envelope into the existing engine contract. Invalid action JSON, invalid final fields, unknown fields, both phases and empty phases fail closed. Tool permissions and approval enforcement remain unchanged.

Groq documents nested union composition and required/closed object schemas at https://console.groq.com/docs/structured-outputs (checked 26 December 2026). Actual acceptance and generation still require a separate live smoke after the current batch releases capacity. Do not loosen constraints or switch transport silently if the provider rejects this schema. No current batch result can be attributed to this code.

Live v2 direct R01 initially returned two plan-only steps with actions=[] and final=null. This reinforces the staged required-first-action design; those original outputs remain unchanged.

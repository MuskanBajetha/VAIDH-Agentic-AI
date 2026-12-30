# Current-endpoint OpenRouter candidate v8

Separate model/provider revision from integrated v7. Uses only nvidia/nemotron-3.5-super-vl:free, pinned to Nvidia, reasoning disabled as documented and live-tested, strict schema/local validation, zero price caps and no endpoint or paid fallback. Context selection12000, output4096; supplied data unchanged. This is a post-fix development revision, not an unseen test or a continuation of Groq outcomes.

Selection was capacity-aware: advertised GLM/INTELLECT/Particle free endpoints returned upstream429; GPT-OSS120 free was absent from the live catalog. Nvidia returned valid structured output and respected source versions/approval, with raw offset defects requiring the existing unique exact-quote anchor guard. The probe allowed boolean/null confirmation, so its null-only check is not a reliable semantic failure label. No claim of proven best legal model is made. End-to-end tests and actual research are required.

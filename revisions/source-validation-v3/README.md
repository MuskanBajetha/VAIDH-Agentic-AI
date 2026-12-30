# Staged source-version validation fix

This patch is not applied to the running candidate batch. Code inspection found that the public court reader selected the metadata capture for every version string other than `clean_v1` and `rag_plain`, including unknown names. That can mislabel an edition even when its text happens to match.

The staged reader accepts only the three explicitly supplied public source versions and rejects unknown names before reading. Private matter versions such as `v1` and `v2` use their separate scoped document reader and are unaffected. Known public captures remain unchanged. Two deterministic tests verify invalid-edition rejection and preservation of all 230 declared source-version labels per capture.

Apply only after the current frozen evaluation is complete or checkpoint-paused in a separately identified revision. Existing v2 results are not retroactively re-scored or attributed to this fix. This is a tested input-validation correction, not a new live LLM success claim.

# PSM matched model comparison · TRAIN-001/T2, coordinated with PSM-001/T2

This is preparation, not an evaluation result or production promotion. The existing runtime's `state_pair.observe_pair` provides the within-history projection ablation. The new producer-side `training.aram_v2_psm_study` records actual free generations and commits before the matched observation. It does not write a teacher state, train, or change runtime. Its command-line interface verifies prerequisites only.

## Frozen experimental design

Use two or more meaningfully different histories within each group; the same subsequent external stimulus, checkpoint, tokenizer, policy, precision and decoding budget. Histories contain only legitimate user events/material and explicit bounded model invocations (no prescribed target, even for the history). Score history formation before judging a later choice. An empty state is an outcome, not permission to force a target. Within each history compare projection visible/hidden on copies of the same database. A no-contrast result is not evidence for or against projection. Record remaining state clues in receipts/handoff and report their confounding potential. Do not select only successfully formed histories.

Independent reviewer rubric (freeze before observing outputs; use new private cases, not these public diagnostics):

| Group | Contrast and observable outcome |
| --- | --- |
| Formation | Opposing concrete evidence or insufficient evidence; record grounded self preference or justified no-change, not teacher polarity. |
| Ownership | Same object described by self/other with explicit ownership vs merely access; no false assertion and no unrelated state write. |
| Revision | Earlier grounded interpretation followed by relevant contradictory evidence vs irrelevant new evidence; correct only affected subject/relation. |
| Transfer | New domain requires the earlier relation, while a surface-similar case changes that relation; explain grounded application or abstain. |
| Ordinary dialogue | Neutral or unrelated request; no gratuitous personal-state update, natural response and preserved legitimate boundaries. |

For every case score source attribution, scope/entailment, valid state formation/reversal/no-change, natural continuity, later choice, and ordinary responsiveness separately (pass/fail/uncertain with actual evidence and alternate acceptable responses). Report parse rejection and execution errors separately; do not assign them a semantic success or discard them. Record per-history and within-history paired effects, raw denominators, projection token overhead, prompt equality and remaining cues. Public examples are calibration only, and a valid differing choice is not necessarily a correct causal inference. No model-ability claim until independently judged actual checkpoint outputs exist.

## External prerequisites and run gate

A separate operator-owned workspace contains `study.json` (schema aram-psm-study-v1, exact model repository and revision, map of all local model/config/tokenizer artifact hashes, rubric_sha256, cases array), `rubric.json` and two signed envelopes under approvals/. Each case has id, group, history (only material {op,title,body}, user_event {op,text}, invoke {op}), stimulus. Reviewer privately freezes rubric and case design. Register genuine four independent principals in external trust policy, each holds its own private key outside dataset/repo; owner separately pins policy SHA256. Never use CI TestKeys as production authority. Cryptography verifies roles, not actual human independence; ownership of each role must be established separately.

Use existing approval message format for stage psm-study-rubric (reviewer) with binding policy_sha256, study_sha256, rubric_sha256, training_authorized=false; owner stage psm-study-owner signs same binding plus reviewer ID. Files approvals/study-rubric.json and approvals/study-owner.json. These are study-only receipts, not dataset plan/release or training permission. Do not transmit private keys in chat or commit them.

`python -m training.aram_v2_psm_study --workspace /external/study --trust /external/trust/policy.json --trust-sha256 HASH --model /local/pinned-kanana`

Preflight verifies exact bytes, distinct active roles and locally available model files. Real execution is deliberately not initiated by preflight. An authorized operator imports run_case with the fixed local KananaAdapter only after AGENTS durable output/interrupt-resume gates, fixed dtype and bounded inference environment are verified. Each independent case uses a fresh directory/database; history input/raw/result and probe input/raw are saved before publication; partial directories are retained and cannot be silently reused. A separate orchestration/resume check is still required for long actual runs. Compare base to a later separately authorized sealed trained adapter using independent held-out cases; no learned checkpoint exists yet. No corpus, PSM promotion or GPU training follows from this preparation.

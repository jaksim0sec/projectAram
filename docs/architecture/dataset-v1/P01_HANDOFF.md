# RUNTIME-001/T7 — P01 data and trajectory handoff

2026-12-01. Current state: candidate intake, no accepted data or actual model training. Resume here rather than redesigning V1. User explicitly assigns GPT responsibility for implementation of real state trajectories and their integration into training data. Claude is an offline candidate author, not a repository collaborator. Other independent sessions cannot be assumed to access the private repository. The user did not request GPT's separate 12-episode allocation and chose to proceed with Claude's batch only; do not require additional manual user production.

## Frozen reference and source artifacts

Reference implementation: main at 8d38a5880ff09d498682999056e16253bd68cd81 (code ec8e91a; actual CPU 69/69 + TRACE 4/4 PASS, run 46586461316). Curriculum: 120 topics, independent topic/skill/difficulty/register/context axes, review and content sidecars, flat-v1 output compiled into typed v2, SQLite knowledge/experience tag distinction. Runtime cognition-mode model writes remain restricted. ICD-001 J2 FAIL/T4 BLOCKED unchanged.

The following are conversation attachments, not files in Git. Recover the exact revised archive from the current conversation/library or ask for reattachment only if inaccessible. Never substitute the initial revision or regenerate it merely to obtain a file.

- Instructions: ARAM_PILOT_DATA_PRODUCTION_STANDALONE.md, SHA-256 d7d7c5ddcaffce37464689fbaec6a12a5f2c41b398f44d6437dc357a71c361c4. Self-contained for authors without repository access.
- Current source: aram-p01-claude-candidates (1).zip, SHA-256 d8b64f2e4eef3701c9ad72d233eecbfebfa46a01bf5c925e0590fa93071fe9f6. Initial aram-p01-claude-candidates.zip (SHA-256 8d7647e445917ebc439f74d7a5992fdd7007b8185621bd936c864eac95d1b2a9) is superseded.
- Revised archive contains plans.jsonl (SHA-256 761d07a343871c3ea23bb74398d734f8b1fea11ad595b382d9c440658f3d3869), content.jsonl (38f349b15350038e0ec1c7878b0d0e5f7121af67a3e13fafb55d72ca42642736), manifest.json (634d738371a0de81f32b07b244e1c1ae791f69ce8fd670932b9025934f86e543), REPORT.md (1300a211eeb190f35232eebacf5e4d2a7aff5c6be9f18d9a4d782c08c0a3412a).
- Directly checked at handoff: ZIP integrity PASS, both manifest-listed file hashes match, parsed 12 plans and 12 sidecars, 8 groups, 55 user turns, 67 proposed calls, train 9/validation 3, all protocol mode and all measurement_receipt null. No test partition. These are proposed calls, not executed rows. Producer report claims local structure PASS; full JSON schema, actual replay, tokenizer, independent facts/review, global semantic dedup NOT RUN. No accepted SFT rows.

| Group prefix | Topic | Episodes | Split |
|---|---|---:|---|
| pilot1-cl-01-00 | daily.routine | 2 | train |
| pilot1-cl-02-02 | daily.food | 1 | train |
| pilot1-cl-03-28 | daily.music | 1 | validation |
| pilot1-cl-04-01 | learning.math | 2 | train |
| pilot1-cl-05-00 | learning.japanese | 1 | train |
| pilot1-cl-06-00 | technical.database | 2 | train |
| pilot1-cl-07-01 | social.cooperation | 1 | train |
| pilot1-cl-08-34 | novel.invented_game | 2 | validation |

Revised producer report: cl-01-b removes unsupported 09:00 start and meal assumption, cl-03 reframes unsupported guitar technique/tempo claims as conditional hypotheses/examples, cl-07 removes photo-wall assumption. cl-05 four language claims and cl-06-b atomicity claim explicitly UNVERIFIED; independent source check needed before acceptance. cl-06-a search assumes exactly two records, cl-06-b assumes zero hits; verify actual runtime outputs and alias references rather than trusting author. Repeated context skeleton risk across cl-01/05/08, low-information acknowledgement turns, cl-04 a/b mostly ratio variation; evaluate semantic value and preserve intentional contrast pairs together. No repeat generation requested. Any repair must preserve source originals, assigned groups/splits and new digests, then rerun review.

## User-assigned trajectory integration responsibility

Protocol candidates contain no numeric cognition states (seed is a reproducibility identifier, difficulty is curriculum metadata, not affect). This is deliberate. GPT must implement the state-dependent track, not ask Claude or the user to invent q/e/M/E/delta values. Do not append arbitrary values, retrospectively compute future-dependent state, or attach states to existing answers and claim cognition training.

1. Build independently specified synthetic world/observation sequences, outcome evidence and elapsed units. Teacher supplies semantic observations and dialogue only; independent environment supplies measured outcomes/fulfillment and authority receipt. Use actual runtime state transitions, frozen expectation, reachability, and replay; record before/after state at each call, source IDs, policy version, time, seed and group, provenance. No numeric emotion labels or fixed valence mapping. 
2. Generate candidate responses/choices from the actually available call-time context and state; independent judge must evaluate state-sensitive choices/expressions with evidence. Same factual premises must yield the same logical/factual answer; state may change relevant information acquisition, association, or expression only where justified. Use trajectories as linked sequences, not unrelated shuffled state values. Include actual reversal and neutral/no-expression cases.
3. Separate protocol/preservation/observation/expression SFT from ICD hidden-state and z research. Existing cognition-mode mutation restriction remains until provenance implemented; no fake writes. Existing independent-world objective and context/full-history/shuffle/no-state controls preserved. Distinguish numeric audit metadata from actual model input projection; only features explicitly available at that call may enter the training prompt. No leakage from final snapshots.
4. Implement integration and independent measurement validation as GPT's development task. Do not bypass curriculum gates merely because the user approved the direction. Actual model training still requires baseline, accepted rows, tokenizer and noninferiority checks. 

## Scale proposal (not a measured optimum or fixed commitment)

User asked about data scale; assistant proposed P0 12 existing candidates, P1 100–300 episodes, P2 500–1,000, P3 3,000–5,000 only if pilot results support expansion. Separate initial target of 500–1,000 independent cognition trajectories, not arbitrary state rows or automatically additive to the main corpus. Count actual completion tokens, turns, call rows, independent worlds/families and unique trajectories separately. Pilot 12 is sufficient for initial calibration although earlier 20–30/24 allocation was planned; no forced quota fill. Existing candidate skill mixture 40% preservation, 25% context, 20% protocol, 10% observation, 5% expression by completion tokens; topic mixture and 120-leaf limits remain as in CURRICULUM.md. Actual tokenizer, T4 capacity, quality and OOD performance determine scale; no mass generation until gates pass. 

## Resume order and completion criteria

- Immediate next: recover revised attachment, check archive hashes, schema and assignment/plan digests, replay all 12 via the actual dataset_v1 replay harness, preserve failures and actual emitted rows; check paired flat/JSON and no future data. Report per-episode PASS/FAIL, not just author matching. Verify source claims and independent semantic review (nine axes), contextual contrast, unnecessary reads, group leaks and duplicates. Never mark an unreviewed row accepted.
- In parallel after shared interface confirmation: implement independent synthetic-world/measurement authority and trajectory-to-call-time dataset pipeline, with reproducibility, no future leakage, correction/deletion and state intervention tests. No mass cognition-mode generation before this boundary passes.
- Then complete minimal allocator/semantic dedup, split and review gate, actual tokenizer and baseline; small P1 only when justified. Preserve native Korean, logic, factual and multi-turn ability with actual baseline/adapter tests. 
- P2/P3 remain conditional. No GPU run or HF upload has occurred in this intake. V1 PARTIAL; ICD gate unchanged. Existing knowledge tag behavior and flat protocol remain; no unrelated architecture changes. 

Read [curriculum](CURRICULUM.md), [runtime task](../../tasks/active/RUNTIME-001.md) and [consolidated dynamics](../COGNITION_DYNAMICS_CONSOLIDATED.md) for the binding constraints. This record is a handoff, not a new architecture approval.

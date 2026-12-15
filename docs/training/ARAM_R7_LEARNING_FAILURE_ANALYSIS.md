# R7 학습 실패 원인 분석 — 2026-12-16

## 관측 근거
Drive: AramV2/r7-pilot-v1/runs/fp16-r16-s42-20steps/{train-history.json,baseline.json,after.json,open-evaluation/comparison.json}. Kanana-2-3B-Instruct, fresh rank-16 LoRA, FP16, lr 5e-5, accumulation 8, 20 optimizer steps, 1 epoch, greedy rollout. 25 histories/173 calls, 159 supervised rows, 20658 target tokens. Prior pilot: 71 rows, 6291 target tokens, 10 steps.
- Validation loss: base 3.4584117, prior pilot 2.7946026, R7 2.5719414 (25.63% below base).
- Base and prior pilot committed 0/16 planned calls. R7 committed 5/16, attempted 10, rejected 5, unattempted 6. First call 4/5, second 1/4, third 0/1. No full history completed.
- V04 1/3, V05 0/3, V08 2/4, V09 1/3, V22 1/3. Four incomplete generations with repeated carry, one unescaped reserved line. V05 repeats Self; V22 repeats prior rationale despite changed evidence; V08 fails transfer to new example. One committed say receipt, queued not delivered. Structural commit is not semantic success.
- R7 has 2 Self writes and 6 q events across authored calls; sparse formation supervision. Open evaluation only, semantic acceptance and independent sealed evaluation NOT RUN.

## Hypotheses (not causal findings)
1. Exposure bias: teacher-forced gold histories differ from self-generated rollout contexts; errors may compound. Call-depth pattern supports testing, but small sample and first-call failure preclude causal attribution.
2. Shortcut learning/objective mismatch: token cross-entropy rewards reference prediction, not directly semantic progression, premise use or selective revision. Copying Self/Previous Thought is observed; causal training mechanism unverified.
3. Repetition in data: repeated input fields are inherent to runtime; measure target copying and repeated spans before attributing degeneration to corpus. Exact row uniqueness does not establish semantic diversity.
4. Limited supervision: 20 updates and sparse Self/q events plausibly undertrain behavior. No established minimum corpus size; rank/capacity limitations unproven.
5. Greedy decoding may amplify repetition; distinguish decoding from learned distribution. Repetition penalties alone do not establish cognitive capability.

## Literature
- Arora et al., Why Exposure Bias Matters: An Imitation Learning Perspective of Error Accumulation in Language Generation (2022), https://arxiv.org/abs/2204.01171
- Geirhos et al., Shortcut Learning in Deep Neural Networks (2020), https://arxiv.org/abs/2004.07780
- Repetition In Repetition Out (NeurIPS 2023): https://arxiv.org/search/?query=Repetition+In+Repetition+Out&searchtype=all
- Holtzman et al., The Curious Case of Neural Text Degeneration (ICLR 2020), https://arxiv.org/abs/1904.09751
- Welleck et al., Neural Text Generation with Unlikelihood Training (ICLR 2020), https://arxiv.org/abs/1908.04319
Literature motivates hypotheses, not proof for Aram. Bibliographic links not independently rechecked in this registration.

## Proposed diagnostic sequence (NOT RUN)
- Gold vs self-generated Previous Thought, matched inputs: measure structural validity and semantic progression by depth.
- Greedy vs seeded sampling: report repeated spans, completion, protocol validity and semantic quality; keep weights fixed.
- Counterfactual Self changes with same external input: test premise use rather than quotation.
- Inspect EOS/carry logits and completion masks; quantify target copying from Self and previous thought, separate necessary continuity from redundant copying.
- Compare 1/2/4 epochs on matched data and held histories, with persistence/recovery gates and separate approval. Distinguish undertraining from overfitting.
- Consider rollout correction on training-side histories only, never train on open evaluation examples. Unlikelihood objective is a later candidate; protect legitimate recurrence.

## Combined candidate
[Combined data](../../data/candidates/cognition-v1/combined-four-theme-r7/train.jsonl): prior 71 + R7 159 = 230 rows, 45 families, expected 26949 target tokens; separate 16-row validation. Exact prompt/target disjointness and remote content identity checked. Combined tokenizer replay and runner integration NOT RUN. Preserve both adapters and source datasets. No new training, architecture change, production admission or T8 expansion authorized by this note.

## Conclusion
Protocol learning improved; cognitive objective remains unmet. Diagnose before selecting intervention. This document records observations and proposed experiments, not a completed causal investigation.

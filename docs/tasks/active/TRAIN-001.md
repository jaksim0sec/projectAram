# TRAIN-001 — Aram V2 training experiment 1

- Owner request 2026-12-10: register experiment 1 and build its own Colab trainer for the actual V2 runtime, applying prior checkpoint lessons. Preparation authorized; no corpus production or GPU execution authorized by this registration.
- Baseline: main `74aa82590f2a5889d9b5fe7b09838c3d98d37731`. CHAIN-002 structural closure retained; V1/RUNTIME-001/ICD-001 holds retained.
- Status: PROTOTYPED; validation PARTIAL (structural CPU PASS, actual tokenizer/GPU/fault injection NOT RUN). New experiment-only trainer and notebook committed; schema is a provisional **trainer intake** contract, not final scenario source schema or production approval.
- Intent: use Kanana-2-3B-Instruct as initialization, learn independent first-person cognitive continuity, grounded experience use, natural Korean expression and counterbalanced assessment/relevance roles. Preserve useful general abilities, ordinary affective expression, legitimate safety behavior and operator-controlled permissions. Independent external action verification remains defense-in-depth; never remove model safeguards or train blanket refusal suppression.
- Decisions: maintain exact current runtime transport (no_think template, escaped input, runtime EOS); raw text is not the current runtime interface. FP16 LoRA first, optional NF4 QLoRA on a separate run identity if memory demands it. Initial conservative pilot r16, attention+MLP, lr 5e-5, batch1/accum8, 20 optimizer steps; compare r32/64 and alternative LR only after pilot. 1k/5k/20k trajectories are candidate staged scales, not approved corpus quotas. Mixtures, base retention allocation and final training schedule remain open.

## T1 — Runtime-compatible trainer and durable Colab preparation

Artifacts: [trainer](../../../training/aram_v2_exp1.py), [Colab notebook](../../../notebooks/aram_v2_experiment_1.ipynb), [intake contract](../../training/ARAM_V2_EXPERIMENT_1.md). Reuses the read-only persistence helpers from aram_runtime/protocol_sft.py rather than modifying the held legacy trainer. Runtime code is unchanged.

| Requirement | Executable acceptance | Evidence |
| --- | --- | --- |
| E01 exact runtime cognitive/scoring input and target masks | python -m unittest discover -s tests -p test_aram_v2_exp1.py -v; actual tokenizer preflight on reviewed runtime replay | PARTIAL: CPU mask/grammar tests PASS; real tokenizer NOT RUN |
| E02 export review, provenance, no split/family overlap or truncation | same unit tests; actual independently audited export manifest and token coverage | PARTIAL: synthetic manifest/leakage tests PASS; actual export NOT RUN |
| E03 durable checkpoint full state, integrity, no silent restart | new exact-trainer CPU fault injection: SIGKILL, partial save, corruption, fresh process, final-step resume; review receipt | NOT RUN; historical T7 23/23 is precedent only |
| E04 actual Colab mount, finite FP16/optional QLoRA training, recovery | pinned notebook preflight then separately approved probe and new-session resume, inspect next verified step and Drive flush | NOT RUN |
| E05 independent semantic/retention validation | held-out cognitive rollout, appraisal/relevance calibration, base Korean/reasoning/safety retention, resource and merged local checkpoint tests | NOT RUN |

The initial trainer deliberately refuses GPU execution without an approved corpus and exact-trainer reviewed fault-test receipt. No receipt generated. New tests and proof must exercise the new trainer path; copying old T7 results is not acceptable. Review of the receipt is an operator requirement, not cryptographic proof of test truth. New dataset generation and actual training need separate approval.

## T2 — Approved pilot export and verified recovery

Freeze the scenario source/replay exporter and production schema, generate and independently review a small pilot only when authorized. Implement and execute same-trainer fault injection; pass E01–E03 before GPU probe. Then E04 for each precision separately. Preserve raw failure artifacts. Explicitly report target-token distributions and role interference, no sealed split optimization.

## T3 — Learned model acceptance and independent checkpoint

After separately approved staged training, evaluate E05 and export an unquantized merged local Qwen3-compatible checkpoint with pinned identity, tokenizer and generation config; verify runtime loading and profile-specific recalibration. No claim of cognitive efficacy or completed experiment before actual evidence.

Next: TRAIN-001/T1 — direct structural unit tests, same-trainer CPU fault injection and reviewed receipt; dataset source/export and actual Colab test remain gated.

### Structural CI evidence

At test commit `b29b41761056a3d82c85eae94e1180bcf168fa35`, [CI 48475987172](https://github.com/jaksim0sec/projectAram/actions/runs/48475987172), job 148911564959: TRACE checker and Node contract tests PASS; Python **191/191 PASS (23.871 s)**, including all four `test_aram_v2_exp1` cases (cognitive prefix/target mask/EOS; scoring continuation only; grammar/review/length refusal; manifest/lineage leakage). Tests use fake character tokenizer and synthetic rows; not actual Kanana, actual runtime replay, training, or new-trainer fault injection. No receipt created. Next verify new-trainer full-state interruption and recovery before GPU execution.

### T1 checkpoint recovery follow-up — 2026-12-10

New exact shared `fit()` path used by the production CLI and the tiny CPU harness. No GPU authorized. Source review found an interruption window after sealing a later checkpoint before recording recovery evidence, stale final adapter/after-eval identity, and skipped rotation after a kill immediately following the final seal. Changed the fit path to reconstruct recovery from verified later seals, bind final adapter and post-eval artifacts to final checkpoint seal and reconcile retention on resume. No legacy/runtime code touched. New CPU harness `tests/aram_v2_exp1_fault_injection.py` compares actual Trainer/PEFT optimizer-step parameter hashes and final tensors/eval loss against an uninterrupted baseline, tests SIGKILL, partial optimizer save, corruption, final-seal interruption, fresh-process resume, all-corrupt fail-closed and completed reopen. Command: `python tests/aram_v2_exp1_fault_injection.py --work exp1-fault-injection` (requires pinned CPU ML dependencies). Dedicated workflow `.github/workflows/aram-v2-exp1-recovery.yml`, raw logs/report uploaded. Candidate revision `6f2f26f0e9a18c5c2c7be0dfb72873bff661f2b1`. Execution evidence pending CI; NOT RUN until logs are verified; no approved receipt.

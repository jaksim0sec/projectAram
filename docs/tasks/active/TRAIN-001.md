# TRAIN-001 — Aram V2 training experiment 1

- Owner request 2026-12-10: register experiment 1 and build its own Colab trainer for the actual V2 runtime, applying prior checkpoint lessons. Preparation authorized; no corpus production or GPU execution authorized by this registration.
- Baseline: main `74aa82590f2a5889d9b5fe7b09838c3d98d37731`. CHAIN-002 structural closure retained; V1/RUNTIME-001/ICD-001 holds retained.
- Status: PROTOTYPED; validation PARTIAL overall (structural and actual CPU fault injection PASS; actual tokenizer/export/GPU NOT RUN). New experiment-only trainer and notebook committed; schema is a provisional **trainer intake** contract, not final scenario source schema or production approval.
- Intent: use Kanana-2-3B-Instruct as initialization, learn independent first-person cognitive continuity, grounded experience use, natural Korean expression and counterbalanced assessment/relevance roles. Preserve useful general abilities, ordinary affective expression, legitimate safety behavior and operator-controlled permissions. Independent external action verification remains defense-in-depth; never remove model safeguards or train blanket refusal suppression.
- Decisions: maintain exact current runtime transport (no_think template, escaped input, runtime EOS); raw text is not the current runtime interface. FP16 LoRA first, optional NF4 QLoRA on a separate run identity if memory demands it. Initial conservative pilot r16, attention+MLP, lr 5e-5, batch1/accum8, 20 optimizer steps; compare r32/64 and alternative LR only after pilot. 1k/5k/20k trajectories are candidate staged scales, not approved corpus quotas. Mixtures, base retention allocation and final training schedule remain open.

## T1 — Runtime-compatible trainer and durable Colab preparation

Artifacts: [trainer](../../../training/aram_v2_exp1.py), [Colab notebook](../../../notebooks/aram_v2_experiment_1.ipynb), [intake contract](../../training/ARAM_V2_EXPERIMENT_1.md). Reuses the read-only persistence helpers from aram_runtime/protocol_sft.py rather than modifying the held legacy trainer. Runtime code is unchanged.

| Requirement | Executable acceptance | Evidence |
| --- | --- | --- |
| E01 exact runtime cognitive/scoring input and target masks | python -m unittest discover -s tests -p test_aram_v2_exp1.py -v; actual tokenizer preflight on reviewed runtime replay | PARTIAL: CPU mask/grammar tests PASS; real tokenizer NOT RUN |
| E02 export review, provenance, no split/family overlap or truncation | same unit tests; actual independently audited export manifest and token coverage | PARTIAL: synthetic manifest/leakage tests PASS; actual export NOT RUN |
| E03 durable checkpoint full state, integrity, no silent restart | new exact-trainer CPU fault injection: SIGKILL, partial save, corruption, fresh process, final-step resume; review receipt | PASS for new exact shared CPU fit path, 8/8; independent receipt approval and actual Drive/GPU still pending |
| E04 actual Colab mount, finite FP16/optional QLoRA training, recovery | pinned notebook preflight then separately approved probe and new-session resume, inspect next verified step and Drive flush | NOT RUN |
| E05 independent semantic/retention validation | held-out cognitive rollout, appraisal/relevance calibration, base Korean/reasoning/safety retention, resource and merged local checkpoint tests | NOT RUN |

The initial trainer deliberately refuses GPU execution without an approved corpus and exact-trainer reviewed fault-test receipt. Raw CPU PASS report now exists; independent review/approval and Drive placement remain pending. New tests exercise the new trainer path; old T7 evidence is not substituted. Review of the receipt is an operator requirement, not cryptographic proof of test truth. New dataset generation and actual training need separate approval.

## T2 — Approved pilot export and verified recovery

Freeze the scenario source/replay exporter and production schema, generate and independently review a small pilot only when authorized. Implement and execute same-trainer fault injection; pass E01–E03 before GPU probe. Then E04 for each precision separately. Preserve raw failure artifacts. Explicitly report target-token distributions and role interference, no sealed split optimization.

## T3 — Learned model acceptance and independent checkpoint

After separately approved staged training, evaluate E05 and export an unquantized merged local Qwen3-compatible checkpoint with pinned identity, tokenizer and generation config; verify runtime loading and profile-specific recalibration. No claim of cognitive efficacy or completed experiment before actual evidence.

Next: TRAIN-001/T2 — separately authorized source/export and reviewed pilot design, actual tokenizer preflight, independent receipt review; actual Colab/GPU remains separately gated.

### Structural CI evidence

At test commit `b29b41761056a3d82c85eae94e1180bcf168fa35`, [CI 48475987172](https://github.com/jaksim0sec/projectAram/actions/runs/48475987172), job 148911564959: TRACE checker and Node contract tests PASS; Python **191/191 PASS (23.871 s)**, including all four `test_aram_v2_exp1` cases (cognitive prefix/target mask/EOS; scoring continuation only; grammar/review/length refusal; manifest/lineage leakage). Tests use fake character tokenizer and synthetic rows; not actual Kanana, actual runtime replay, training, or new-trainer fault injection. No receipt created. Next verify new-trainer full-state interruption and recovery before GPU execution.

### T1 checkpoint recovery follow-up — 2026-12-10

New exact shared `fit()` path used by the production CLI and the tiny CPU harness. No GPU authorized. Source review found an interruption window after sealing a later checkpoint before recording recovery evidence, stale final adapter/after-eval identity, and skipped rotation after a kill immediately following the final seal. Changed the fit path to reconstruct recovery from verified later seals, bind final adapter and post-eval artifacts to final checkpoint seal and reconcile retention on resume. No legacy/runtime code touched. New CPU harness `tests/aram_v2_exp1_fault_injection.py` compares actual Trainer/PEFT optimizer-step parameter hashes and final tensors/eval loss against an uninterrupted baseline, tests SIGKILL, partial optimizer save, corruption, final-seal interruption, fresh-process resume, all-corrupt fail-closed and completed reopen. Command: `python tests/aram_v2_exp1_fault_injection.py --work exp1-fault-injection` (requires pinned CPU ML dependencies). Dedicated workflow `.github/workflows/aram-v2-exp1-recovery.yml`, raw logs/report uploaded. Candidate revision `6f2f26f0e9a18c5c2c7be0dfb72873bff661f2b1`. Execution evidence pending CI; NOT RUN until logs are verified; no approved receipt.

### T1 actual CPU recovery closure — 2026-12-10

- Before correction: [CI 48476519535](https://github.com/jaksim0sec/projectAram/actions/runs/48476519535), job 148913298324, revision 07890dcc23ba4a04fa522f4c03c0e8dcb98e7c0b, **7/8 FAIL overall**. final_checkpoint_resume retained checkpoint-10/15/20 instead of two; no parameter mismatch or extra optimizer step. Root cause: SIGKILL after sealing checkpoint-20 but before retention callback rotation. Preserve failed evidence.
- After correction: [CI 48476574595](https://github.com/jaksim0sec/projectAram/actions/runs/48476574595), job 148913481136, revision 6f2f26f0e9a18c5c2c7be0dfb72873bff661f2b1, **8/8 PASS**, actual CPU HF Trainer/PEFT, 20 optimizer steps, tiny randomly initialized Llama, FP32, synthetic tokenized rows. The existing shared persistence module was not changed. Recovery tests compared all observed optimizer-step hashes and final adapter tensors/evaluation loss with uninterrupted baseline, not merely return codes.

| Case | Before | After | Measured outcome after fix |
| --- | --- | --- | --- |
| reference | PASS | PASS | 20 steps, adapter hash below |
| sigkill | PASS | PASS | actual -9 after step 12, new process resumes, identical weights/eval |
| interrupted_save | PASS | PASS | -9 during partial optimizer write at 15; incomplete checkpoint quarantined; identical weights/eval |
| fresh_process_resume | PASS | PASS | -9 after seal at 10; marker reconstructed; identical weights/eval |
| final_checkpoint_resume | FAIL | PASS | -9 after seal at 20; zero extra optimizer steps; only checkpoint-15/20 retained |
| corruption | PASS | PASS | optimizer byte corruption detected, quarantine and fallback; identical weights/eval |
| all_corrupt | PASS | PASS | return code 1, no new steps, both invalid checkpoints quarantined |
| completed_reopen | PASS | PASS | return code 0, no new steps |

All five recovery arms had mismatch_steps=[] and adapter_equal=true, metrics_equal=true, final_step=20, verified_checkpoints=[checkpoint-15,checkpoint-20]. Reference final adapter tensor SHA256 fd4c57635316972097d21cce5c32dafd73ccda2aa7c0667704d8a6fe89cdc951, eval loss 4.130720615386963 -> 4.129559516906738 (synthetic baseline only, not Aram performance). Corrected revision also passed [TRACE/Node/Python CI 48476574650](https://github.com/jaksim0sec/projectAram/actions/runs/48476574650), job 148913481694, Python 191/191 in 26.828 s.

Evidence archives were retrieved, SHA256 matched GitHub artifact digests, and fault-tests.json was opened and inspected; each ZIP contains eight event streams and 23 attempt logs. Failed [artifact 16369030212](https://github.com/jaksim0sec/projectAram/actions/runs/48476519535/artifacts/16369030212): ZIP SHA256 98b6e0bd5b054d0fc2296a511b4d9132cab5c912cf8a2d9e12da5f6436aa399a; raw report SHA256 a1b3d13743792d6a4d94b021e56e01b74231e1935f2265bcfab61c640633bcc1. Passed [artifact 16367727844](https://github.com/jaksim0sec/projectAram/actions/runs/48476574595/artifacts/16367727844): ZIP SHA256 b2049cf93a5f2c5e88291780a48eb5ed34982154c3b8f02bc1ebe6962273bb5d; raw report SHA256 eac1a7dad4962ea35ddd52da540e6adb2a327e3a17f0dcd31a7b033f277127a2. Both expire 2027-03-10; this durable summary retains findings. Corrected report trainer SHA256 e9dfc4dc1597278d2db42fa6675836bc174ecac6f93c4a3252c8e7ee618c23d1, persistence SHA256 097caf4b502eac6d5dc0472f8839cd38feda896bb011f6c34bbdcf94cabb740e. Current main at f97308c9351f4945c1bccd6bebda9fcea19c3251 has identical trainer blob b6fdc6c0e70da87131f93ef651b48cf376e5dd2b, persistence blob f133a7144f654d3cfbbbce4d60fdbab9f7d353f8 and harness blob a41d6500e68e095f3b977919069e726115aa1039 as passing revision. Colab notebook pins that trainer commit; notebook cells themselves NOT RUN. The raw PASS report is available for independent review; no independent approval claimed or GPU receipt placed in Drive. No corpus generated, GPU executed or production weights changed.

CPU preparation and checkpoint-recovery scope complete. E01/E02 real tokenizer and actual reviewed export remain T2 prerequisites; E04 real T4/Drive persistence, scaler and QLoRA compatibility, and E05 semantic evaluation NOT RUN. Next TRAIN-001/T2 only with separate data-design/pilot authorization; no automatic GPU training.

### T2 production design freeze — 2026-12-10

Owner authorized design and requirement checks only, expressly no main corpus or GPU training. Start main 0f20db21f04d45fe832e471dec6f75e3decd7024. New normative [production contract](../../training/ARAM_V2_PRODUCTION_CONTRACT.md) and [machine contract](../../training/ARAM_V2_PRODUCTION_CONTRACT.json) fix source, replay, independent review, coverage/allocation, family split, conversion and durable file contracts, without changing the existing trainer's wire schema or runtime. Decisions: initial 80/10/10 connected-family split target, 1,000-row shard target, five developed history profiles per representative collection; existing 60/40 logic and overlapping 20% eligible appraisal retained. Final pilot size, optimizer role/token mixture and empirical allocation remain pending. Dictionary metadata and hashes checked against registration; archive missing from repository, exact library filename search no match; raw dictionary audit NOT RUN, do not invent its content. Existing safety, privacy, operator authority and base capability retention preserved.

| Requirement | Current evidence |
| --- | --- |
| D01 | PASS registry/table parity, command coverage IDs 75 and allocation/consumer contract tests; actual coverage and dictionary bytes NOT RUN |
| D02 | PASS actual benign local Chain ticket/handoff/receipt fixture; production linked replay NOT RUN |
| D03 | PASS invalid reference rejected with state unchanged and unreviewed row rejected; production diagnostics pending |
| D04 | PARTIAL: actual appraisal candidate/episode and counterbalanced prompts accepted by trainer check_row in CPU fixture; real scorer/tokenizer, independent label review, actual selection and production extraction NOT RUN |
| D05 | DESIGNED: independent review/rights/privacy/safety/semantic criteria contract; actual review NOT RUN |
| D06 | PARTIAL: existing trainer exact family/duplicate gates and prior tests; real group/semantic dedup and split coverage NOT RUN |
| D07 | PARTIAL: existing fake-tokenizer masking tests and new actual-ticket consumer fixture; real tokenizer, complete export and schema-validator implementation NOT RUN |
| D08 | PASS prior T1 CPU recovery 8/8 on unchanged trainer; production replay/export resumability NOT RUN; no training launched |
| D09 | Initial regression at cfbcccd5ac255bafde5c291824c7b02c4b8d20e6 [CI 48477811743](https://github.com/jaksim0sec/projectAram/actions/runs/48477811743), job 148917599328, Python 195/195 (14.598 s), all four new contract tests PASS; corrected relevance fixture at fb1ceb5a6261c389d168c2ddb7f26376362c4f86 uses full required messages list rather than just user content, [CI 48477865514](https://github.com/jaksim0sec/projectAram/actions/runs/48477865514) job 148917779426 completed success, Python 195/195 (18.573 s), four new tests PASS. Main diff from start through 27d12c6 confirms only docs and new contract tests changed; trainer, runtime, notebook and weights untouched. |

Design frozen; validation PARTIAL, production pipeline implementation and independent pilot acceptance not complete. Next TRAIN-001/T2: implement schema/semantic validators and deterministic replay/export orchestration with bounded benign fixtures, verify interruption/restart and actual tokenizer preflight; separately authorize pilot data and actual GPU. Do not move to T3 or generate a corpus automatically. No new model weights or runtime/trainer changes in this phase.

### T2 local fixture pipeline implementation and recovery — 2026-12-10

Owner authorized implementation and small non-training fixtures only; production corpus and GPU explicitly prohibited. Start HEAD 10a98d2d4b4df26a8fcac72940ad545c2d679f98. Added `training/aram_v2_production.py`, `tests/test_aram_v2_production_pipeline.py`, contract §9. Existing runtime, trainer, Colab notebook, checkpoint evidence and model weights unchanged. Local mechanics: strict frozen-schema subset; plan/fixture hash/rights metadata and lineage checks; actual local Chain prepare/submit and state/receipt capture; separate actual appraisal candidate and relevance prompt capture with abstaining diagnostic scorer; independent-review record validation, exact evidence binding; deterministic consumer rows, bounded 1000-row shard buffers and streamed lineage; existing trainer preflight; fixture-only blocked manifest. Real production plan IDs, unavailable dictionary references and training publication fail closed. Review fixture identities are synthetic, not human/independent semantic approval. No model inference, network provider, or GPU.

| Requirement | Direct evidence / remaining boundary |
| --- | --- |
| D01 | Registry parity preserved; strict schema and fixture identity negative tests PASS; real corpus coverage/dictionary pending |
| D02 | Actual local sequential Chain and linked parent snapshot, real receipt and handoff PASS; forged snapshot blocked |
| D03 | Unknown read reference rejected, state unchanged, diagnostic omitted; oracle mismatch retains failure evidence PASS |
| D04 | Actual appraisal candidate and recorded relevance pair, exact permutations and existing consumer encoding PASS with fake character tokenizer and abstaining scorer; real tokenizer/model and semantic gold pending |
| D05 | Review author/reviewer separation, required criteria, critical NA, invalid locator, missing item rejected PASS; genuine independent semantic/rights/privacy review pending |
| D06 | Exact consumer family/duplicate checks, collection/shared fixture constraints, deterministic split mapping and source lineage; actual semantic dedup and representative split coverage pending |
| D07 | 24 fixture rows accepted by transient existing consumer preflight: each split cognition 4, appraisal 2, relevance 2; target token counts train 135/2/2, validation 140/2/2, sealed 140/2/2 (character tokenizer only). Published fixture manifest explicitly rejected by trainer PASS |
| D08 | Actual SIGKILL during replay before operation publish and before export publish, new processes recover, prior sealed op hash preserved, no partial public export; corrupt committed operation blocked; completed export reopen idempotent PASS. Prior T1 8/8 unchanged; actual Drive/production-scale persistence pending |
| D09 | Regression 202/202, seven new integration tests PASS; no changes to runtime/trainer/weights |

Failed [CI 48478640876](https://github.com/jaksim0sec/projectAram/actions/runs/48478640876), job 148920367793, source schema validator lacked maximum keyword; five new tests failed before replay. Fixed in 5e7ba312049cf8330d4c0dd926b9b6bb734ef8f0, [CI 48478757475](https://github.com/jaksim0sec/projectAram/actions/runs/48478757475) 200/200 PASS. Evidence retained. Intermediate streaming revision [CI 48478956134](https://github.com/jaksim0sec/projectAram/actions/runs/48478956134) 200/200 PASS. Final code/test revision 241d65af060ada8a858fbdc6b9ddc2f46e8ff0de, [CI 48479088338](https://github.com/jaksim0sec/projectAram/actions/runs/48479088338), job 148921864595: 202/202 Python PASS (26.851 s), all 7 integration tests PASS. SIGKILL replay=-9 export=-9; preserved operation record SHA256 4bdb890c10853d77e7dd37a72fcb9663e820ad8e37aa4d96a377f0e7a5debc81; final manifest SHA256 874e2fc5e10743539271c9277652089931e18fc09d26c3914a67852469c171ff. These are log-derived hashes of temporary fixtures; no durable corpus archive is claimed. Actual local filesystem SIGKILL recovery is not power-loss/Drive certification. Export restarts unpublished conversion from verified replays, not mid-shard continuation; existing consumer preflight still stores global identity indices in RAM.

Requested local implementation and fixture verification complete; T2 overall PARTIAL because actual tokenizer/dictionary, real production plan admission/independent audit, real pilot and separate Colab verification remain. Next TRAIN-001/T2: independently verify source dictionary bytes, real tokenizer and production approval/audit gates, no automatic corpus generation/GPU. No need for new trainer or runtime changes to claim this mechanical result.

### T2 actual tokenizer/dictionary and readiness audit — 2026-12-10

[Readiness audit and exact CI evidence](../../training/ARAM_V2_PRODUCTION_READINESS.md). Actual pinned tokenizer + existing pipeline/consumer preflight 24/24 fixture rows PASS ([CI 48480472828](https://github.com/jaksim0sec/projectAram/actions/runs/48480472828)); initial Jinja dependency failure CI 48480313905 preserved and corrected. Original dictionary ZIP recovered, registered hash exact, CRC and 15/15 internal checks PASS, 2462 entries training_allowed=false. Git archive ingestion and production dictionary reference gate not yet implemented. Global index memory isolation 12k rows 8.5 MiB, 120k rows 97.11 MiB extra RSS; tokenization/IO/GPU excluded. Independent reviewer identity currently string-only, proposed authenticated reviewer/release receipt, production publication remains blocked. Existing runtime/trainer/checkpoint evidence unchanged. No corpus/model inference/GPU. T2 PARTIAL: actual tokenizer fixture and dictionary recovery complete; production admission, semantic review, disk-backed global indices and real pilot pending. Next: implement independently authenticated review/release receipt and verified dictionary ingestion; separately address disk index with same-trainer regression/fault tests if trainer changes. No automatic generation/training.

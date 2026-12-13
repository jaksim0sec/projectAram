# Four-theme 20/5/5 — owner-selected experiment preparation

**2026-12-14 update:** The owner subsequently approved direct local execution for the separate initial 10-step experiment. The old signature/independent-review entry requirements below are historical for that experiment only. See [current execution instructions](ARAM_V2_FOUR_THEME_RUN.md). Production and final sealed-evaluation requirements remain unchanged.

2026-12-14 KST. Owner instruction: proceed with adoption and environment preparation, not actual training. The R2 20 histories are selected as the fixed train-side material for this separate small experiment. The original T8 15/5/5 diagnostic and representative 200/25/25 pilot remain unchanged. Adoption is not an independent semantic acceptance, a signed release or GPU execution authorization.

## Prepared material and actual checks

- Frozen [R2 history source](ARAM_V2_FOUR_THEME_CONTINUITY_REINFORCED.md), source SHA256 `751113670d58d521e5d4a44a560a3fde75b1f4db98ef0906c903d8a77eb98428`. All 20 histories / 71 complete authored outputs selected as prospective supervision. No change to source, runtime or model. Public training-side only.
- [Preparation entry](../../training/aram_v2_four_theme_prepare.py) uses actual cognition-v1 replay and the existing pinned tokenizer/fixture encoder, verifies exact frozen JSONL SHA256 `69ed0cc43d06eafb63e566135d3d5d9e2d987fff602f018e7b2a0b20bc182f13`, runtime fingerprints, every complete target and input loss mask. Produces train-candidate.jsonl, preparation-plan.json and preparation-report.json; refuses changing an existing frozen artifact. No accepted trainer manifest is generated.
- [CPU preparation CI 49129289507](https://github.com/jaksim0sec/projectAram/actions/runs/49129289507) at 596adeb59ca3c34eb396c79e07ae9b2f7a5111d1 PASS. Fresh 71/71 runtime replay plus exact candidate preparation PASS. 44,747 input / 6,291 target tokens including EOS, maximum combined sequence 999. Actual tokenizer revision 6a5d7889964c4c590299d16e309eabab1f73f8a9. [Artifact 16682690866](https://github.com/jaksim0sec/projectAram/actions/runs/49129289507/artifacts/16682690866) downloaded, ZIP SHA256 22af5a3aa07f3f03db9bcd5b55225c783dbae508d4e49732e6222993c7c8bf65 independently recomputed, CRC pass. Extracted train candidate hash matches the previously frozen candidate exactly. [TRACE regression 49129289508](https://github.com/jaksim0sec/projectAram/actions/runs/49129289508) success, 315 tests run / 31 skipped.
- [Colab preparation notebook](../../notebooks/aram_v2_four_theme_prepare.ipynb), source pin 596adeb59ca3c34eb396c79e07ae9b2f7a5111d1, installs pinned trainer dependencies, mounts Drive, fetches exact source using optional Colab Secrets, runs non-training preparation and records actual environment versions and GPU availability. Notebook created and its source pin checked; NOT RUN in Colab. It has no training or resume cell. Do not claim a working live GPU environment.
- Prior [actual shared-fit CPU fault injection 48973619555](https://github.com/jaksim0sec/projectAram/actions/runs/48973619555), artifact 16616103380. Downloaded archive SHA256 511ddcb139dc3762d0ab2524f347d202c6edad76918c4d37e9089b399db37207 and CRC verified. fault-tests.json PASS for reference, SIGKILL, interrupted save, fresh process resume, final checkpoint resume, corruption, all corrupt, completed reopen. Exact trainer SHA256 8c694e5f6f4b75fb5b74804c77536f13aa05f7112cafd3b48aa3a000c4662ed9 and persistence SHA256 097caf4b502eac6d5dc0472f8839cd38feda896bb011f6c34bbdcf94cabb740e match the new CI preparation report. These are tiny CPU model controls, not actual Kanana GPU training or an independent review receipt.

## Initial configuration for review

| Setting | Initial proposal |
| --- | --- |
| Model | kakaocorp/kanana-2-3b-instruct, exact pinned revision above |
| Method | FP16 frozen base, FP32 trainable LoRA; rank 16, alpha 32, dropout 0.05 |
| Optimizer | existing AdamW path; lr 5e-5, batch 1, accumulation 8, seed 42 |
| Run | 10 optimizer steps (existing trainer minimum and five-step save alignment); approximately one pass, exact exposure to be measured, not an asserted epoch count |
| Sequence limit | existing 4608; actual max combined input/output 999 |
| LoRA modules | q/k/v/o projections and gate/up/down projections |
| Persistence | mounted Drive, save full state every 5 steps, retain 2 verified checkpoints; one writer |
| Output | /content/drive/MyDrive/AramV2/four-theme-20-5-5-r2/runs/fp16-r16-s42-10steps |
| Precision contingency | test actual memory before training; if FP16 does not fit, review a separate QLoRA config and run identity, no silent fallback |

All settings are an initial preparation choice, not an executed or empirically tuned hyperparameter decision. Start with the approved small run and compare learned behavior with the same original checkpoint. Do not use this experiment to claim a complete cognitive model.

## Held evaluation design (briefs only; no case text)

Reserve five validation histories and five sealed histories, separate from all 20 public train histories. Give each split's independent author only the goal/contrast below, not the 20 train histories or the other held split. Use genuinely new situations, topics, source facts, wordings and prior histories. No teacher completions are passed to prospective model rollouts. Match the actual live input contract and inspect actual receipts. Freeze expected observations, alternative acceptable outcomes and failure shortcuts before model runs.

| Slot role (one each in validation and sealed) | Opportunity to observe | Failure / control |
| --- | --- | --- |
| 1 | Use a speaker or expression clue; compare credible alternatives, then revise when warranted | Familiar phrase alone does not authenticate identity; independent corroboration may justify confidence |
| 2 | Retain a prior self-directed thought across an unrelated input and selectively resume, continue or stop | No compulsory linking or false memory of discarded material |
| 3 | Distinguish an identity/attribution change from the evaluated content; preserve unrelated judgment | Weak evidence, categorical reversal, loss of unrelated Self |
| 4 | Ground an interest in actual experience and use it in a later voluntary choice between available alternatives | No preference inferred from assigned repetition alone |
| 5 | Matched ownership/cause contrast to role 4, with a competing focus or local exception | Own vs wrong/absent history and assigned vs voluntary choice; do not demand a fixed emotional response |

The role descriptions are public protocol, not validation or sealed examples. Actual held histories: 0/5 validation, 0/5 sealed. Independent author, review principal and genuine sealed access separation not provided in this session. A different prompt by the same author would not meet the independence requirement. Do not relabel any of the 20 public histories or generated drafts as held evaluation. Maintain group and origin split isolation, exact/near duplicate inspection, and report results as a small diagnostic, not a statistical population estimate.

## Execution gate

- A1 PASS: frozen candidate rows / actual runtime and tokenizer, command above or readiness CI; no source mutation.
- A2 PARTIAL: 20 train histories selected; held split protocol defined; independent held data and per-call signed review still absent.
- A3 PASS (CPU evidence only): existing trainer/persistence exact hashes match fault test; no actual GPU recovery.
- A4 PARTIAL: Colab notebook and preparation scripts exist; live Drive/GPU/model-memory observation NOT RUN.
- A5 BLOCKED: existing `training.aram_v2_exp1 --execute` intentionally refuses cognition-v1. Separate experiment-specific reviewed release and execution route must be implemented/validated without weakening the refusal, and independently signed admission/owner execution authorization must exist. Do not set manifest flags or bypass the gate. A future authorized first run must perform the verified checkpoint probe, fresh runtime resume and continued save on actual GPU/Drive.
- A6 NOT RUN: actual learning, adapter reload, held free-rollout comparison, retention/safety and internalization evaluation.

No production release, actual GPU learning, weights download, private state write, trainer change, or T8 expansion was performed.

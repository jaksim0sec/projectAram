# Aram V2 — training experiment 1 intake and Colab contract (draft 1)

This is the unchanged training consumer interface for the [v1 production contract](ARAM_V2_PRODUCTION_CONTRACT.md) and [machine contract](ARAM_V2_PRODUCTION_CONTRACT.json). The source/replay/review design is now frozen for Experiment 1; production exporter and reviewed data are pending. This does not certify the dataset, authorize training, or modify runtime. See [TRACE TRAIN-001](../tasks/active/TRAIN-001.md), [V2 rules](ARAM_V2_DATA_RULES.md), [final runtime](../architecture/ARAM_V2_RUNTIME_FINALIZATION.md#11-final-episode-hv-profile-and-owner-revised-runtime-closure).

## Input directory

`manifest.json` has schema `aram-v2-exp1-export-draft-1`, runtime_files (mapping of SHA256 of the six named runtime source paths from trainer fingerprint()), review_status "approved", replay_status "pass", splits (train/validation/sealed each list of {path,sha256,rows} descriptors). A separate owner approval must set experiment1_training_authorized true for an actual run. These metadata fields alone are not independent proof. The producer must preserve actual replay artifacts, independent review evidence, source and family lineage, dedup results, and approval outside the model-visible payload.

JSONL rows:
- common fields: id, family, role ("cognition"/"appraisal"/"relevance"), review ("accepted"), replay_sha256 (actual replay evidence hash), messages (exact two runtime system/user messages), target (exact completion).
- cognition: commands (exact ticket policy order), messages from PreparedInvocation.model_input(), target is the reviewed completed generation, including actual final @conclude. Parser validates command structure; it cannot validate truth or replay by itself.
- appraisal: exact appraisal.messages_for() input; symbols, gold_label (one of appraisal.KOREAN), pair_id; target is the correct label symbol for this mapping.
- relevance: exact episode.relevance() input and symbols, gold_label (one of episode.LABELS), pair_id; target correct label symbol. Both scoring roles require matched normal/reverse mappings and same semantic label. No q/H/V target tokens.
- family must remain within one split; rows and exact examples may not repeat. Actual semantic near-duplicate checks and independent review are producer gates, not replaced by this consumer.

Training uses LocalTransformersAdapter.encode(), actual escaped chat template, pinned Kanana snapshot, no_think transport, exact completion token suffix and runtime EOS for cognition; label_plan() for scoring continuation without EOS. Prompt tokens are masked -100. Overlong examples fail rather than truncate (4096 input, 512 output, 4608 total by current adapter defaults); lower total budget can be tested only on a separately reviewed compatible export. The sealed split gets structural/token checks only, no optimizer updates or ordinary validation loss. Report target-token counts by role; no final optimizer mixture decided. No raw prompt rewrite or removal of safety restrictions.

## Colab and persistence

Open [experiment notebook](../../notebooks/aram_v2_experiment_1.ipynb). Source pinned to trainer revision, install candidate dependency versions; actual T4 compatibility NOT RUN. Set data/output paths within Drive as shown, preflight by default. Use HF/GitHub credentials only through Colab Secrets. No auto upload. Default FP16 LoRA, optional separate QLoRA NF4 (bitsandbytes must be separately validated). Checkpoint every five optimizer steps; full adapter/optimizer/scheduler/RNG/trainer_state/scaler where required, hash seal, retain two verified checkpoints, quarantine incomplete/corrupt evidence, never restart silently, final checkpoint resume without extra optimizer step. Exact run identity includes model revision, manifest, runtime/source hashes, dependencies and settings. A resume uses the same path and exact identity. The new exact shared fit path passed CPU fault injection 8/8 at 6f2f26f (CI 48476574595); the previous 7/8 failure is retained. Old T7 results were not substituted. See TRACE for hashes and evidence.

Before training, a real independently reviewed JSON receipt must record status PASS, trainer_sha256, persistence_sha256 and cases SIGKILL (sigkill), interrupted_save, corruption, fresh_process_resume and final_checkpoint_resume all PASS. A raw CPU PASS report is available in the verified CI artifact; independent approval and Drive placement remain pending. The notebook's probe intentionally kills the child process at a sealed checkpoint; flush Drive, start a fresh Colab runtime, mount and resume; check a later verified checkpoint. Drive FUSE cloud durability and actual GPU resume remain unverified. No launch under missing receipts or approval.

Baseline/post validation loss, role token accounting, trainer history and sealed adapter saved to Drive. Final merged checkpoint and independent semantic, calibration, retention and resource evaluation are separate acceptance gates. Loss reduction is not proof of learned experience utilization.

### Recovery implementation follow-up

The CPU harness calls the same production `fit()` function with a tiny randomly initialized local model, FP32 CPU and synthetic tokenized rows; the public CLI cannot select these test modes. Final adapter and after-eval cache are bound to the final checkpoint seal, and resume reconciles skipped retention and missing recovery marker after a later sealed checkpoint. Dedicated CI preserves actual per-step hashes, logs and raw report. Neither a CPU pass nor receipt alone establishes real T4 FP16/QLoRA or Drive durability; independent review and all corpus/actual-GPU gates remain required.

### Disk-backed preflight revision (TRAIN-001/T2)

Trainer inspect_export now uses exact SQLite disk indices (4 MiB page cache) for global duplicate/family/pair checks, not Python global row dictionaries. Colab pins 25f13dc474a8cb4db61ea3b6a0d657f6cec00ad2; new exact trainer CPU recovery 8/8 PASS, CI 48488652568. Older T1 report is preserved but does not authorize this revision. Obtain independently reviewed new report before any actual GPU probe. Producer signed release never grants training authorization. [Readiness evidence](ARAM_V2_PRODUCTION_READINESS.md).

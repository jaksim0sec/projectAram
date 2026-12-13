# Four-theme initial diagnostic — direct operator execution

2026-12-14. Owner approved replacing four mandatory signatures and independent review prerequisites **for this limited 10-step experiment only**. This is not a production release or independent acceptance. The previous signed experimental design is preserved in Git history (7a350992a2188f7f22fee920ef8e7917f5c1bc76). The existing production approval implementation, original exp1 successor refusal, T8, personal weights and independent sealed-evaluation requirements remain unchanged.

## Run from one Colab notebook

[Colab notebook](../../notebooks/aram_v2_four_theme_run.ipynb), implementation pin a015cd1ed029620eb7c5d11c82a44e4e0bc750d3.

Select a GPU runtime and run all cells. Running all cells explicitly opts into the bounded experiment. No ACTION or checkpoint-interval approval variable is needed. The notebook retains implementation pin a015cd1ed029620eb7c5d11c82a44e4e0bc750d3 and the existing data/run directories; it does not change the training or evaluation implementation.

- Fresh run: verify data and GPU, run 5 steps in a child process, verify sealed checkpoint and intentional SIGKILL, persist elapsed evidence, sync the mounted filesystem, revalidate the checkpoint, start a new child process to resume through step 10.
- Existing run: inspect sealed checkpoints and probe record. Resume from the existing verified checkpoint; never rerun from step 0 over progress. If step 10 exists, validate or finalize the saved adapter rather than train again.
- Finish: run the paired open evaluation and sync the mounted filesystem. The original implementation's identity checks, checkpoint and corruption protection, exclusive fit lock and explicit opt-in record remain intact. The previous manual approval/restart sequence is superseded. The 300-second probe elapsed bound (including setup) implements the existing five-minute example conservatively. Missing or excessive timing evidence, missing/invalid checkpoint, or environment mismatch remains an error, not a request for routine approval. A new OS training process with the same mounted storage is used instead of requiring a manual Colab kernel restart. This is not an actual fresh VM recovery test.

The previous Drive inspection observed checkpoint 5 and a probe elapsed record of 118.764 seconds; no step 10 or post-training score was observed then. The automatic notebook workflow is implemented; actual target GPU continuation has not yet been observed for the new notebook.

New data path: /content/drive/MyDrive/AramV2/four-theme-20-5-5-r2/direct-run-bundle-v2. Run path: /content/drive/MyDrive/AramV2/four-theme-20-5-5-r2/runs/fp16-r16-s42-10steps-direct-v2. Older preparation/evidence paths are not overwritten.

## Existing-file recovery

Owner reported an existing-file error in Colab; exact traceback unavailable. Drive inspection still showed checkpoint 5, with no observed step 10. Existing mutable-report rename collisions are handled by a scoped Colab compatibility wrapper: identical bytes are reused and previous differing bytes are archived before installing a new report on EEXIST. Frozen trainer, data/run paths, identity and checkpoint seals are unchanged. Notebook checkout adds the wrapper at eb2aea502269630e44f7e837192915e63f862cba while retaining the original implementation/probe pin. Regression tests exercise simulated EEXIST; actual Colab continuation remains unverified.

## Requirements and checks

- [Runner](../../training/aram_v2_four_theme_run.py) reconstructs exact native-tokenizer rows, loss masks, family/prompt/target isolation, hashes, fixed settings and source pins. The default never loads weights. --execute requires --approve-initial-diagnostic and exactly one of --recovery-probe or --resume; initial opt-in writes an immutable operator-approval.json binding the data, code, actual preflight receipt, recovery receipt and output. Resumption requires the identical record and a real sealed probe. This is local opt-in, not cryptographic proof of identity.
- [Actual CPU shared-fit recovery receipt](evidence/four-theme-shared-fit-fault-tests.json) is the exact 2222-byte fault-tests.json extracted from artifact 16616103380, [CI 48973619555](https://github.com/jaksim0sec/projectAram/actions/runs/48973619555), archive SHA256 511ddcb139dc3762d0ab2524f347d202c6edad76918c4d37e9089b399db37207, receipt SHA256 58bdb54036034c75b66a83439b7bcb3c2661e9d43e4dc2770fdcfc642fe82147. Both actual trainer and persistence hashes must match. All corrupt/interrupted-save/resume controls are prior actual tiny CPU fits, not GPU proof. No fabricated review or approval.
- GPU preflight loads pinned Kanana FP16 and untrained FP32 LoRA, performs no-grad forward on longest row, records actual device, dependency versions, memory and plan hash. This does not establish optimizer/backward peak memory. If incompatible, stop instead of silently changing precision. Mounted Drive and exclusive writer lock enforced, full checkpoint every 5 steps, prior session intent persisted, no overwrite/restart over lost or corrupt progress. The notebook checks full checkpoint 5 and 10, recovery observation and final adapter seal.
- [Evaluator](../../training/aram_v2_four_theme_evaluate.py) verifies the completed run lineage and unchanged opt-in record, loads exact base and trained adapter in separate processes. Five fixed open stimulus histories are run without teacher output; own generated carry is passed through actual runtime, each call saved. Paired outputs, reference loss and rubric are recorded. No automatic semantic acceptance or sealed evaluation is claimed. Interrupted histories restart only from their seed and retain partial evidence.

## Verification evidence

| Requirement | Actual result |
| --- | --- |
| Frozen data and native encoding | PASS, 71 train / 16 validation, 6,291 / 1,103 target tokens incl EOS, no exact cross-split duplication |
| Explicit direct opt-in | PASS, missing approval, stale/tampered/wrong-run identity and attempted fresh restart rejected |
| CPU recovery receipt | PASS, exact pinned prior actual receipt and trainer/persistence match |
| Free-rollout harness | PASS, scripted own-carry and incomplete-output rejection with actual runtime/tokenizer; not learned generation |
| Actual Colab GPU / probe / resume / adapter | NOT RUN |
| Actual learned-model comparison / semantic acceptance | NOT RUN |
| Independent review and sealed evaluation | NOT PERFORMED; required before any final independent performance claim, not a prerequisite for this initial diagnostic |

[CPU readiness 49138504919](https://github.com/jaksim0sec/projectAram/actions/runs/49138504919) at a015cd1ed029620eb7c5d11c82a44e4e0bc750d3 passed all direct-opt-in controls. Previous evidence: [signed-path diagnostics 49130969089](https://github.com/jaksim0sec/projectAram/actions/runs/49130969089), [free-rollout integration 49137121075](https://github.com/jaksim0sec/projectAram/actions/runs/49137121075), [notebook syntax/guards 49137411222](https://github.com/jaksim0sec/projectAram/actions/runs/49137411222). Historical signed experiment is superseded only here. No model weights updated in the current work.

## Mounted Drive lifecycle correction

Notebook 7ec1919 removes all explicit Drive unmount/remount calls. Initial guarded mount remains; training resumes in a fresh child process with the same mounted Drive, os.sync and sealed-checkpoint revalidation. Local sync is not independent evidence of remote upload. Existing checkpoint, trainer pin and paths unchanged. Regression cfa78a6; actual Colab run not yet verified.

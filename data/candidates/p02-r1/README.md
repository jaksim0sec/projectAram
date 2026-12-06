# P02-R1 candidate intake — PARTIAL (2026-12-02)

RUNTIME-001/T7. Reference runtime: `258c91e8108466f6d8f3104a8ecc433d7afbdcff`. Candidate status: **REPAIRED_UNREVIEWED**. Both exact archives are present on main as of commit `124c940defe840b01b1e4224c6a64a8bdc82dd99`. Git blob SHA-1 hashes were matched against local original bytes; runtime and schema files are unchanged from the reference.

## Exact archives (upload PASS)

| Filename | Bytes | SHA-256 |
| --- | ---: | --- |
| aram-p02-gpt-repaired-r1.zip | 337307 | 417920a35fe171fd5ff951661808048c5ebc27e63e063251359162bb57695e3e |
| aram-p02-claude-repaired-r1.zip | 156824 | 6999ef633f2a4e22c4ff5fca57e4a588ffd2dcbdcbad6ffc048ca98827a75fec |

Both ZIPs were directly checked with Python zipfile.testzip(): no CRC failures. Source attachments are retained in the conversation; recover exact R1 archives, not normalized or original drafts. Both remote Git blobs match the original byte hashes: GPT d828d15969cc70487c099f9f752a42331f612c9f; Claude adb489714fb4efc9f731df3b0b875424f632c915. Do not alter immutable R1 archives.

## Repair scope and validation

See [aram-p02-r1-summary.json](aram-p02-r1-summary.json) for exact episode identifiers and changed fields. 200 GPT + 50 Claude protocol candidates; 18 revised sidecars (3 GPT / 15 Claude), 15 changed executable plans, 174 groups, 76 pairs, 919 user turns, 1041 proposed calls. All 250 are unapproved; not a released training corpus. Historical self/pair reports are not independent review. No invented cognition-state numbers.

Archive integrity, schema, and actual replay PASS (see executed audit below); independent fact/semantic review, tokenizer and model training NOT RUN. Once both archives are present, extract verify_runtime.py from one of them and run with the actual pinned checkout and jsonschema: `python verify_runtime.py /path/to/pinned/projectAram <gpt.zip> <claude.zip>`. Use only root plans.jsonl and content.jsonl; batch copies are partitions, not additional examples. Preserve original files, groups/splits and audit history. Do not train until existing curriculum gates pass. GPT remains responsible for independent trajectory creation, not offline authors. P01 handoff remains separately recorded; ICD J2 FAIL / T4 BLOCKED unchanged.

## Reproducible audit

Run `python -m pip install jsonschema==4.23.0` and `python data/candidates/p02-r1/audit_replay.py p02-r1-replay-report.json` from the repository root. The dedicated Actions job checks exact archive hashes, schemas, sidecar identity/digest, actual runtime replay and assigned split, and records per-episode failures plus batch and cross-group consistency. No automatic acceptance or training. Actual job evidence is recorded below.

## Executed audit results (2026-12-02)

**Mechanical gates PASS / semantic acceptance NOT RUN.** Tested commit `bf7e0a9f1708ef10ccd4f46f3135df7d97d7e2a4`. [Candidate audit run 46798095963](https://github.com/jaksim0sec/projectAram/actions/runs/46798095963), job 143177117892; [per-episode report artifact](https://github.com/jaksim0sec/projectAram/actions/runs/46798095963/artifacts/15563699144); [committed summary](replay-summary.json). SHA-256 and ZIP CRC both PASS, plan/content schema + identity/digest + runtime replay + assigned split all 250/250 PASS, 1041 actual emitted replay rows, batch replay PASS, group/world/transcript conflicts 0. [TRACE regression run](https://github.com/jaksim0sec/projectAram/actions/runs/46798096074): infrastructure PASS, Node 4/4, Python 69/69 PASS. This tests scripted teacher outputs against the real CPU runtime, not LLM inference or semantic correctness. Current acceptance 0/250. Next: independent claim verification and nine-axis semantic review with call-time snapshots, semantic family/dedup and holdout checks; revise with fresh digest/replay on failures. Tokenizer, baseline, model training, independent cognition trajectories still not run. No automatic acceptance, no changes to frozen archives or ICD gates. The GitHub runner emits a Node20 action deprecation warning; it did not prevent either job from succeeding.

See [targeted semantic triage](SEMANTIC_TRIAGE.md) for additional candidate defects and source checks. Status PARTIAL; 0 accepted.

## P02-R2 review handoff

The [R2 revision records](r2-revisions.json) resolve four targeted answer defects and update the Cambridge Dictionary evidence for one existing answer. Each record binds the R1 plan and sidecar digests and cites the relevant call position. The command applies the overlay in memory and recomputes plan, content and replay digests. The original archives, producer assignments, user turns, family groups and 200 train / 50 validation split are preserved.

```sh
python data/candidates/p02-r1/audit_replay.py p02-r2-replay-report.json --r2 --review-packets p02-r2-review
```

Local execution using the source blobs from `9662c941` plus the R2 overlay passed archive integrity, schema, identity, replay and split for 250/250 episodes and all 1,041 call rows. Four replay digests and five content digests changed. The command produces three JSONL files under a new directory only after mechanical checks pass. Each export uses fresh packet IDs, so retain the matching coordinator file while reviewing.

| File | Recipient and review input |
| --- | --- |
| `judge.jsonl` | Independent language judge. 250 episodes with actual flat prompts and completions in call order. Score each call against its own prompt, citing the zero-based turn and one-based call. Later observations cannot support an earlier output. Use the [curriculum rubric](../../../docs/architecture/dataset-v1/CURRICULUM.md#4-agent-facing-production-artifacts). |
| `fact-verifier.jsonl` | Separate fact verifier. 392 authored claims and model-visible calls for the relevant turns. Check the actual source or derive the claim independently. Record unsupported, missing and conflicting claims. |
| `coordinator.jsonl` | Keep with the coordinator. Joins packet IDs to producer, episode and exact digests. Use targets and related families for adjudication after first-pass review, and apply semantic duplicate and split checks before registering any acceptance. |

Reviewer exports omit producer labels and use shuffled row order. Give reviewers only their own file and the rubric. The files capture scripted runtime replay evidence. Independent review, semantic dedup, sealed holdout, tokenizer, real model baseline and training are pending. Acceptance remains 0/250.

## P02-R2 pilot decision (2026-12-03)

The project owner waived independent judge and independent fact-verifier review for this P02-R2 pilot. Both reviews are SKIPPED, and the candidate approval count remains 0/250. This exception applies to this pilot only.

The [holdout reservation](r2-holdout-topics.json) reserves ten leaf topics across five domains, all absent from the existing 250 candidates. Comparing registered family IDs, world-law IDs and normalized exact skeletons found zero cross-split matches. Six same-split pairs have identical normalized skeletons and remain available for contrast checks. Semantic near-duplicate analysis and test episode authoring are pending. Train/validation remain 200/50 with zero sealed test episodes.

## T7 P02-R2 export, dedup/leakage, tokenizer and LoRA preparation (2026-12-06)

**Mechanical export PASS / approval 0/250 / training NOT RUN.** Code [7d2da92](https://github.com/jaksim0sec/projectAram/commit/7d2da92d605b1016c57fbc74cb999dfbc40cc780): [t7_export.py](t7_export.py) and [t7_lora.py](t7_lora.py), plus the `t7-export` job in the existing candidate workflow. Executed in [P02 candidate audit 47642127773](https://github.com/jaksim0sec/projectAram/actions/runs/47642127773) (job 146058664916; R1/R2 replay jobs 146058664972/146058664669 PASS) and [TRACE 47642127772](https://github.com/jaksim0sec/projectAram/actions/runs/47642127772) (check-infra PASS, Node 4/4, Python 73/73). The immutable R1 archives were read from Git, hash/CRC checked, and the registered R2 overlay applied in memory (5 revised episodes, revision file SHA-256 d53edc11…be9). No dataset was regenerated or re-authored.

```sh
python data/candidates/p02-r1/audit_replay.py p02-r2-replay-report.json --r2
python data/candidates/p02-r1/t7_export.py p02-t7-export --audit-report p02-r2-replay-report.json
python data/candidates/p02-r1/t7_lora.py p02-t7-export --tokenizer-check --dry-run   # transformers==4.57.6
```

| Check | Actual result |
| --- | --- |
| Replay | 250/250 episodes, 1,041/1,041 call rows (all `dialogue`); train 200 / validation 50 episodes, 828 / 213 rows. Independent re-replay matched the audit report's per-episode replay digest and row count for all 250 (0 mismatches). |
| Exact dedup (NFKC, casefold, whitespace-normalized prompt+completion) | 0 within-split duplicate rows, 0 cross-split duplicate rows, 0 prompts shared across splits. The `dedup` files are therefore byte-identical to `all`. |
| Lexical near-duplicate (char 3-gram Jaccard; thresholds pre-registered in code: ≥0.80 near-dup, 0.60–0.80 review band) | User transcripts: 42 near-dup pairs, 29 review-band pairs, **0 cross-split**. Completions: 12 near-dup, 37 review-band, 0 cross-split. All listed near-dup transcript pairs are registered `-a/-b` contrast pairs in the same group. Embedding-based semantic dedup NOT RUN. |
| Split / holdout | Episode-level 200/50 split and group assignment preserved; exact and near-dup cross-split leakage gates PASS. 10 reserved test topics: 0 hits among the 250 candidates. Topic level: train 85, validation 34, shared 25 — validation is not a topic-OOD set. Sealed test episodes: 0 (authoring not done). |
| Export | One JSON object per call: model-visible flat-v1 `prompt` messages and `completion` (completion-only loss), `split`, `review` (REPAIRED_UNREVIEWED, `approved: false`, judge/fact-verifier SKIPPED by the pilot-only owner waiver) and `provenance` (archive + SHA-256, R2 file SHA-256, producer, group/family/world/world-law, topic, turn/call, row/plan/content/replay digests). `sft-train.all.jsonl` 828 rows, 3,857,489 bytes, SHA-256 d706b86aa09da961c864de9d4eeb19abc490032443f86e5f0cca86b2570e43f8; `sft-validation.all.jsonl` 213 rows, 1,002,531 bytes, SHA-256 5fd20b90a605181fcf699db195390ff441436feb9597dd04ac227666ba336e9b; plus `manifest.json`. Deterministic; stored as the run artifact `p02-t7-export` (Actions retention applies), not committed. |
| Tokenizer | `kakaocorp/kanana-2-3b-instruct` @ 6a5d7889964c4c590299d16e309eabab1f73f8a9, PreTrainedTokenizerFast, vocab 128,256, eos `<|im_end|>`, pad `<|end_of_text|>`, transformers 4.57.6 / tokenizers 0.22.2, `trust_remote_code=False`. Existing `encode_example` (stable prompt/completion boundary, no truncation, max_length 4096): 1,041/1,041 encoded, 0 failures, 0 over length. Train prompt tokens median 759 / max 1,529, label tokens median 16 / max 121, sum 20,240 labels of 714,419 tokens; validation label tokens sum 5,352 of 184,546, full max 1,453. Special-token strings in content 0; completion decode round-trip mismatches 0. The template inserts an empty `<think>` block before every assistant turn. |
| LoRA preparation | Meta-device dry run (no weights loaded): Qwen3ForCausalLM, 3,180,636,672 base parameters, LoRA r=8/α=16/dropout 0.05 on q/k/v/o: 5,242,880 trainable. Estimated bf16 weight size 6.36 GB. `--train` exists but refuses without CUDA and without explicit `--allow-unreviewed` and `--output`. |

Not done: actual LoRA training and base-model loss/quality baseline (no GPU; and all rows remain unapproved — curriculum gates have not passed), embedding semantic dedup, sealed test authoring for the reserved topics, and committing the JSONL itself to Git. The pilot waiver remains pilot-only: nothing here is an independent review or an acceptance.


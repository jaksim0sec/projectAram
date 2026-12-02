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

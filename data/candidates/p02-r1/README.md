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

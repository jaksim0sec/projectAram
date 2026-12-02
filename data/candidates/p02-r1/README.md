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

Archive integrity PASS; prior static checks reported PASS, actual replay, original JSON Schema, independent fact/semantic review, tokenizer and model training NOT RUN. Once both archives are present, extract verify_runtime.py from one of them and run with the actual pinned checkout and jsonschema: `python verify_runtime.py /path/to/pinned/projectAram <gpt.zip> <claude.zip>`. Use only root plans.jsonl and content.jsonl; batch copies are partitions, not additional examples. Preserve original files, groups/splits and audit history. Do not train until existing curriculum gates pass. GPT remains responsible for independent trajectory creation, not offline authors. P01 handoff remains separately recorded; ICD J2 FAIL / T4 BLOCKED unchanged.

## Reproducible audit

Run `python -m pip install jsonschema==4.23.0` and `python data/candidates/p02-r1/audit_replay.py p02-r1-replay-report.json` from the repository root. The dedicated Actions job checks exact archive hashes, schemas, sidecar identity/digest, actual runtime replay and assigned split, and records per-episode failures plus batch and cross-group consistency. No automatic acceptance or training. Results NOT RUN until actual job evidence is recorded.

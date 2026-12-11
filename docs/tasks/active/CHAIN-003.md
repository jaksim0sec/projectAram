# CHAIN-003 — Aram V2 successor cognitive runtime (확정1안)

- Address: **CHAIN-003/T1** — one integrated delivery stage, as requested by the owner on 2026-12-11.
- Repository/ref: `jaksim0sec/projectAram`, `main`. Registration baseline: `c1ec311a4db3aa3963080768f2ee6f3d75dd2b7a`.
- Execution baseline: `e5146b25070ace6d1158f84c0f42f29a037d724e`. Owner started T1 on 2026-12-11.
- Implementation status: REGISTERED, with isolated candidate probes executed. Integrated successor verification: NOT RUN. Gate A answer sheet and owner-derived cross-check recorded; disputed runtime policies remain open. No production data or GPU training authorized.
- TRACE compatibility: the existing task schema, entrypoint, ownership records and check-infra tooling are compatible. Retrieved and hash-checked the baseline GitHub blob tree for local verification.
- Governing successor direction: [Astra runtime handoff](../../architecture/ARAM_V2_ASTRA_RUNTIME_HANDOFF.md), including R01–R12, C01, Gate A01–A18, Gate B01–B18 and deferred Gate C; [확정1안](../../architecture/ARAM_V2_CONFIRMED_PLAN_1.md).
- Preserve the [original four-turn fixture](../../training/pilot-preview/history/aram_v2_cognition_scenario_01-original.json) byte-for-byte. It is an illustrative draft, not a valid training export or proof of runtime replay.

## T1 — Implement and verify the successor runtime end to end

**Independent completion condition:** an executable versioned Aram cognition profile, integrated into the actual invocation/adapter, persistence, parser, state transition, memory retrieval and replay/training-interface path, that satisfies the approved handoff requirements and all applicable structural acceptance gates. Not merely a new design, mock, standalone parser, or passing legacy tests. T1 includes understanding, resolving implementation contracts, implementation, integration, tests and final evidence as one outcome. No separate T2 is created.

### Entry and ownership gate

1. Refresh main, read AGENTS and the full handoff, original fixture and linked contracts, inspect actual code and prior test evidence. Follow the existing TRACE workflow and preserve old evidence.
2. Perform Gate A01–A18 before changing the affected implementation. Record concrete expected behavior, actual file/function, delta, counterexample, independent oracle and open choices. Review against the owner-derived answer key; fix misunderstandings before implementation.
3. Current active owners at registration: PSM-001 owns runtime paths (including aram_chain/__init__.py and trained_model.py); TRAIN-001 owns trainer/replay/export and production contract paths. This task is deliberately `planned`, not an overlapping active claim. Before claiming shared paths, coordinate and record precise scope transfer or a compatible isolated implementation and corresponding integration ownership. Refresh ownership and run TRACE checks. Do not silently pause, archive, overwrite or restart other tasks. Update the structured scope to the exact changed paths, including new tests/fixtures/contract files, before active work. Existing held tasks and archived CHAIN-002 are not reopened.
4. Resolve material unapproved contract choices in the handoff (§4–7), with evidence and explicit owner agreement where required; use isolated candidate tests for undecided policies. No arbitrary default promoted as a decision. Continue independent work while a specific unresolved choice blocks another part.

### Required outcome and acceptance mapping

| Requirement | Required implementation / verification (handoff is the full oracle) | Registration result |
| --- | --- | --- |
| R01 | Actual H/V values in cognition model input tokens, exact prepare/submit identity; B01 | NOT RUN |
| R02 | Bounded continuous H, derivative V; signed q plus temperament can weaken, strengthen or reverse the existing trend; neutral continuation; B03 | NOT RUN |
| R03/R08 | One raw natural output string with ordered local q events and source spans, no total-only target, no duplicate perturbation or partial malformed commit; B02/B04 | NOT RUN |
| R04 | Whole current self document replacement, explicit accumulated Note records separate from thought logs, versions/deletion/history; B05/B06 | NOT RUN |
| R05/R06 | Emphasis-based automatic related Note lookup for next invocation, H-dependent count nominally three, anti-lock-in, relevance selection then newest-first display, empty/budget cases; B07–B09/B12 | NOT RUN |
| R07 | Model-authored @carry boundary, exact natural suffix, control/command separation, EOF and interruption cases, no mandatory old @conclude in successor profile; B10/B11 | NOT RUN |
| R09/R10/R11 | Real receipt/source separation and optional external input, no runtime semantic conclusions; preserve the owner's learning intent and continuous natural target; B12/B13/B15 | NOT RUN |
| C01 | Versioned storage/content/outer-template separation; A/B/C tokenizer compatibility screen, shared prefix/target/EOS, escaping, manifest and loader compatibility; B15–B17. No forced custom-template adoption. | NOT RUN |
| R12 / preservation | ICAE deferred; no new neural modules or training; lifecycle, rights, budgets, atomic persistence, provenance, replay and legacy compatibility; B14/B18 | NOT RUN |

Before executing tests, add concrete test file/function names and commands for every B01–B18 item and expected values independent of the implementation. Use the original fixture for exact carry checks, and separate executable seed/history fixtures for actual replay with valid state and actual retrieved records. The original fixture's null H/V and hypothetical memory are not valid training input. Test the complete production-relevant call path with bounded local fixtures, actual pinned tokenizer where available, and correct completion-only encoding. Preserve existing safety/authorization/approval checks and do not relax failed legacy tests to force a pass.

### Final acceptance and handoff

- Gate A: 18/18 understood and checked; disputed semantics resolved before affected implementation.
- Gate B: all 18 required structural tests addressed; actual results, commands, commit, environment, artifacts and failures recorded. Mandatory unmet gates prevent T1 closure. Isolated candidate evidence must remain labeled and cannot substitute for an approved active policy.
- Verify real multi-turn execution: H/V input, local q state transitions, explicit self/note registration, automatic retrieval, carry, no-user continuation, receipts and replay/trainer compatibility through the same successor contract. Test stop/cancellation, rollback, retry, reset/delete and old profile regression.
- Run relevant existing tests and `node tools/check-infra.mjs`; recheck integrated main and actual diff. Report real tokenizer/model availability honestly. Gate C (learned cognitive capability and post-training comparison) is deferred to separately authorized learning; do not claim that a structural PASS demonstrates learned cognition.
- Update actual changed contracts and current state, record preserved historical evidence, exact limitations and final integration. No corpus production, GPU training, ICAE implementation, forced template change, or expansion of operator permissions. Do not claim model consciousness.
- Registration evidence: handoff reopened, unique task ID checked, task schema and active owners inspected. Runtime implementation, A/B/C execution and full TRACE checker NOT RUN.

## 2026-12-11 — Gate A and isolated verification checkpoint

See the [A01–A18 answer sheet, B01–B18 test mapping and evidence](../evidence/CHAIN-003_GATE_A.md). Baseline Python 234/234, TRACE CLI and Node 4/4 passed. The isolated parser/curve/Note probe passed 7/7, including exact carry across all three locked-fixture transitions. User direction for the Note limit is an integer value of a decreasing function. Prototype: round `3 - H` to nearest integer with ties toward the larger count. The owner also restated that Aram chooses the carry start for continuity, its standing Self document accumulates and updates authored traits through whole-document replacements, and Notes accumulate as separate records. Live ranking, actual exposure, memory persistence and edge grammar remain unverified. Actual pinned Kanana tokenizer A/B/C decoded the four original targets and accepted EOS. All three concatenated encodings broke prefix identity for a leading newline. Separately encoding that target preserved exact prefix IDs and decoded output in the probe. Base weights, successor replay/trainer integration and Gate C were not run.

This checkpoint touches only its own records and new evidence/probe paths. PSM-001 and TRAIN-001 retain their shared product paths. No successor profile is enabled.

**Next:** CHAIN-003/T1 — resolve the disputed curve, control grammar and versioned training boundary; document approved Note policy and exact shared-path coordination; implement and verify all required B gates through the live successor runtime. Preserve the original fixture and legacy profile. No artificial stage split.

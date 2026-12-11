# CHAIN-003 — Aram V2 successor cognitive runtime (확정1안)

- Address: **CHAIN-003/T1** — one integrated delivery stage, as requested by the owner on 2026-12-11.
- Repository/ref: `jaksim0sec/projectAram`, `main`. Registration baseline: `c1ec311a4db3aa3963080768f2ee6f3d75dd2b7a`.
- Execution baseline: `e5146b25070ace6d1158f84c0f42f29a037d724e`. Owner started T1 on 2026-12-11.
- Implementation status: INTEGRATED through the opt-in `cognition-v1` runtime and trainer interface. Gate A and the required structural Gate B are verified as recorded below. Gate C and production training remain separately scoped.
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

## 2026-12-11 — Integrated implementation and acceptance

The owner directed implementation from the existing agreement, clarified that H continuity requires no additional approval, and delegated resolution of the tokenizer boundary. The [versioned profile contract](../../architecture/ARAM_V2_SUCCESSOR_PROFILE.md) records the implementation choices: retained-goal dynamics with sign-specific temperament and the existing call clock, ordered local q without semantic deduplication, explicit carry grammar with complete EOF actions, bounded Note selection using a decreasing integer cap with versioned exposure history, and native Kanana serialization with a verified completion-only boundary.

Only the shared hooks in `aram_chain/__init__.py`, `aram_chain/__main__.py`, `aram_chain/trained_model.py` and `training/aram_v2_exp1.py` were coordinated with PSM-001 and TRAIN-001 for integration. Their structured scopes are restored upon closure. Their legacy runtime, typed state, review, corpus and training paths retain their existing route. Existing source-hash seals still require an exact matching revision. The original example Git blob is unchanged at `528ef52342d2c482b1a26f2ea77f8ffc703b4cfd`.

Commands ran on Python 3.12.16 / CPU Torch 2.6.0 / Transformers 4.57.6 / PEFT 0.18.0, Node v24.24.0, with the official pinned tokenizer artifacts at `6a5d7889964c4c590299d16e309eabab1f73f8a9`. The full `python -m unittest discover -s tests -p 'test_*.py' -v` run passed 250/250, including the 234 prior tests and 16 successor tests. The outputs below are structural evidence.

| Gate | Actual test or command | Observation |
| --- | --- | --- |
| B01 | `test_actual_adapter_hv_and_ticket`, pinned check | Changed H/V changed actual Kanana input IDs under fixed content. Both H/V values decoded correctly. A tampered token ticket failed before effect. |
| B02 | `test_raw_ordered_q_and_rollback` | Raw target and all ordered offsets survived. Mixed signs and explicit zero remained distinct. Invalid or out-of-range q barred all writes. |
| B03 | `test_curve_continuity_and_signs` | Rising and falling curves matched independent numeric checks for continuation, opposition, reversal, reinforcement, saturation and temperament. Finite differences agreed with V. |
| B04 | `test_replay_q_exactly_once` | Reopening and retrying the same committed request preserved generation count, q records and projection. The legacy scorer stayed inactive. |
| B05 | `test_self_replacement_and_version_conflict` | Latest full Self appeared once, previous version remained inspectable, and stale or conflicting replacement left storage unchanged. |
| B06 | `test_registered_note_lifecycle` | Only explicit registered Note entered optional retrieval. Authorized read/revise updated the record version; deletion removed it and invalidated derived context. |
| B07 | `test_korean_emphasis_and_quoted_literals` | Korean inflection matched its underlying expression. Duplicate, code, quoted, escaped, malformed and action-argument emphasis did not supply extra cues. |
| B08 | `test_note_count_budget_and_display_order` | Caps 4/3/2, relevance before recency, capacity-limited empty search and newest-first display with the mandatory context preserved. |
| B09 | `test_note_exposure_does_not_lock_selection` | Comparable unused Notes displaced repeatedly supplied records. Irrelevant records stayed outside selection. |
| B10 | `test_locked_fixture_carry` | All three original transitions match the carried raw text in the actual successor Chain. |
| B11 | `test_control_order_eof_and_lifecycle` | Complete EOF ask, ordered controls and exact escaped carry. Invalid and interrupted outputs failed atomically. Park, explicit resume, finish and new/reset projection exercised. |
| B12 | `test_no_user_event_can_continue` | Second authorized invocation after empty search retained actual prior thought, with empty Memory and no fabricated external event. |
| B13 | `test_receipts_and_actor_identity` | Read and local ask results appeared after dispatch with provenance. Missing answer stayed a real `no_answer` receipt. Ambiguous user words were retained. |
| B14 | `test_transaction_rights_restart_reset_and_delete` plus B04 | Stale ticket, interrupted generation, operator stop, capacity, next-token-budget rollback, reset, close/reopen and deletion invalidation passed. |
| B15 | `test_replay_to_completion_only_encoding`; `python tests/chain003_pinned_check.py /path/to/pinned-tokenizer`; replay CLI | Four fixture turns derived their actual contexts. Runtime and trainer prefixes matched, inputs were masked from loss, completions and EOS round-tripped. A tiny CPU Qwen3/LoRA diagnostic exercised finite causal loss, nonzero gradients, matching prompt/teacher-forced logits and controlled generation through the real adapter and live submit. |
| B16 | `python tests/chain003_candidate_probe.py --tokenizer /path/to/pinned-tokenizer` and pinned check | Real tokenizer A/B/C differences measured. All three had a concatenated boundary failure for a leading newline. The selected native renderer preserves input IDs and makes the exact leading newline, target and EOS round-trip. Learned or base-weight A/B/C behaviors were not measured. |
| B17 | `test_manifest_and_trained_loader_incompatibility` and pinned check | Version, runtime hash, tokenizer pin and review gate checked. Sealed legacy and successor adapter expectations were checked against missing and mismatched profiles. Role-marker input was escaped and reserved completion tokens were rejected. The shared artifact writer and successor loader were exercised with tiny adapters using the pinned tokenizer. |
| B18 | Full Python command above; `node tools/check-infra.mjs`; `node --test tests/trace-contract.mjs`; local CLI smoke | 250 Python tests passed, TRACE checker passed, Node assertions 4/4 passed, and the real CLI ran two scripted cognition calls. |

The tokenizer loader reported upstream regex and RoPE configuration warnings when opening the pinned assets. Their files were not altered. No optimizer step, production release, actual Kanana weight comparison, or Gate C learned-capability evaluation ran. Gate B is complete at its structural scope.

## Integrated CI follow-up

The first integration revision `c0a4919db569163009e765530bf004030be1bb55` passed [TRACE](https://github.com/jaksim0sec/projectAram/actions/runs/48803650923), [trained runtime](https://github.com/jaksim0sec/projectAram/actions/runs/48803651022) and [CPU recovery](https://github.com/jaksim0sec/projectAram/actions/runs/48803650907). The [production readiness job](https://github.com/jaksim0sec/projectAram/actions/runs/48803651011) failed in the existing `lived-v1` speech check. Calling `training.aram_v2_commission.run` for that fixture with the pinned tokenizer reproduced the identical split error on the pre-successor baseline `e5146b2` and the integrated revision.

The existing diagnostic was splitting the raw target on a literal backslash plus n. The fixture contains actual newlines and had already produced the expected queued speech in the runtime. The verification-only fix in `training/aram_v2_commission.py` checks that each relevant call has exactly one queued speech receipt and measures that receipt's request text. The existing correction-length, detail contrast, and delivery assertions still apply. The actual pinned-tokenizer `lived-v1` replay passed in all three trajectories (14 supervised, one context-only), with training authorization false. TRAIN-001 retains ownership of the commissioning path.

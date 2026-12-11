# RESEARCH-001 — Resource-constrained V2 self-state and continuity selection

- Owner-authorized scope (2026-12-11): register previous research and reproducible evidence; conduct independent conceptual/analytical research, compare candidates, and design a minimum-cost discriminating experiment. Do not write prompts as a substitute for repository work. One coherent Astra execution for the difficult problems; GPT owns ordinary compatibility/resource/evidence review and final synthesis.
- Baseline: main, `522d36582c3812715d5bee10a42ad0f0d5e18b3c`. Pinned Kanana revision: `6a5d7889964c4c590299d16e309eabab1f73f8a9` (as identified in source reports).
- Status: research only; implementation PROPOSED, real-model verification NOT RUN, adoption NOT APPROVED. No new model inference, training, runtime changes, corpus production, production approval, remote operation or change to existing holds. Keep current training/runtime contracts and calibration/authority boundaries.
- Dependencies: CHAIN-002 is the structural baseline. TRAIN-001 and PSM-001 are active, independent owners; this task reads their contracts but does not occupy their paths or implicitly reopen or approve them. No changes to approved design until research selection and separately authorized verification.
- Evidence entry: [source manifest and GPT R1–R3](../../research/neural-self-state/README.md).
- [G1–G3 technical assessment](../../research/neural-self-state/GPT_ASSESSMENT.md).
- Governing [charter](../../architecture/COGNITIVE_CONTINUITY_CHARTER.md), [final runtime](../../architecture/ARAM_V2_RUNTIME_FINALIZATION.md), [PSM](../../architecture/ARAM_PERSONAL_STATE_MODEL_V1.md), [research boundary](../../architecture/V2_RESEARCH_BOUNDARY.md), [data rules](../../training/ARAM_V2_DATA_RULES.md).

## Requirements and verification

| ID | Outcome and evidence | Status |
| --- | --- | --- |
| R01 | Preserve all three supplied reports and the original simulation ZIP byte-for-byte; trace to supplied hashes and baseline. | PASS: all four original Git blob identities match the integrated main tree. |
| R02 | Re-run supplied Sol simulation without changing its source; compare entire results JSON. | PASS: local Python/NumPy 2.3.5, OPENBLAS_NUM_THREADS=1, fresh temp dir, exit 0, JSON equality across all groups. Synthetic only. |
| R03 | G1–G3 source-level compatibility, cost, and evidence audit; explicit structural exclusions vs unknown semantic effects. | PASS for documented conceptual scope; hardware/model efficacy NOT RUN. |
| R04 | One Astra turn: resolve difficult representational and cumulative-adaptation questions with decision-relevant analysis/new simulations only; design minimum-cost empirical gate. | PASS for analytical scope: [A1–A3 decision memo](../../research/neural-self-state/ASTRA_ASSESSMENT.md). Real model NOT RUN. |
| R05 | Synthesize into at most two justified candidate routes (including typed-text fallback), with explicit residual uncertainties and prospective stop rules. No premature adoption. | PASS for research-only synthesis: [T3 selection and next-observation contract](../../research/neural-self-state/T3_SELECTION.md). Real-model verification and adoption remain NOT RUN / NOT APPROVED. |
| R06 | Preserve contracts, existing evidence, ownership, safety, user stop/delete, source attribution, training approval and current parser semantics; no runtime or training file changes. | PASS: remote tree diff limited to the ten research/routing files; manual active scope/dependency/link checks and TRACE contract CI succeeded at the evidence commit. No runtime/training changes. |

## T1 — Evidence package and ordinary technical triage (GPT)

Outcome: registration of the original source package, reproducible simulation check, and independent source-level G1–G3 assessment at the pinned baseline. G1–G3 are delivered together because the same adapter/cache/authority analysis determines compatibility, cost and interpretation. No claims of learned-model success. Scope restricted to this research directory, task record and routing links. See assessment and manifest. Local replay matched supplied results in full; this does not validate language-level competence. The current adapter creates input tensors on each call and the existing trained loader merges sealed LoRA at startup; the charter mandates conclude and prohibits automatic weight changes. Alternatives are proposals only.

## T2 — Difficult discriminating research (Astra; one execution)

Owner: Astra. Single coherent result, not three separate handoffs. Read the four source artifacts, G1–G3 assessment and governing contracts. Reuse the existing results; avoid repeated oracle simulations or generic compatibility/resource surveys. Deliver `docs/research/neural-self-state/ASTRA_ASSESSMENT.md` and, only if needed, reproducible bounded CPU experiments in this research directory.

A1: Formalize the representability of new self-traits, decisions, unknown/absence and scoped exact relations. Compare A, B, soft/activation state, hypernetwork, fast weights, recurrence and the typed-text baseline only for appropriate roles. Separate encoder collisions, fixed subspace limitations and learned generalization. Identify cases where a generated low-rank factor cannot substitute for input-dependent addressing. State conditions, not sweeping impossibility.

A2: Attack existing synthetic evidence and characterize interference, revision/delete/restart, role and target collisions, multiple simultaneous facts, stale derived state, irrelevant behavior, and gate errors. Use a stronger analytical or small CPU experiment only if it resolves a live selection question: e.g. learned vs oracle routing/compilation with matched held-out composition and controls, equal capacity and realistic overlapping features. Do not claim language efficacy; avoid a battery of redundant simulations. Preserve negative findings. If a hard question cannot be resolved without actual Kanana, name the smallest decisive observation and stop rather than adding speculative experiments.

A3: Use A1/A2 to define the minimum real-model work for a shortlist, not one training run per candidate. Start with existing matched PSM/control observations and same-checkpoint, same-token cold-restart comparisons. Separate oracle write/read transport, actual model formation, semantic transfer and preservation. Specify prospective test cases, held-out grouping, independent rubric, control arms, failure/stop conditions, exact checkpoint requirements, model calls, token and GPU budgets with assumptions, and staged fallback. Separate current-base probe from eventual V2 behavior; no premature full V2 training. If direct testing would require user authorization, record it without executing.

Acceptance: one integrated report covers all three, gives decisions per role and concrete exclusions/unknowns, includes reproducible commands/seeds/results only for novel necessary probes, and provides one or two minimum-cost empirical routes with failure alternatives. No actual Kanana inference or GPU work. Update this task and JSON next to T3 after substantive completion; do not change existing contracts or self-approve adoption. Astra should complete all feasible T2 work in one turn, not stop after each subsection.

## T3 — Selection synthesis (GPT)

Integrate T1/T2 evidence, including contrary findings. Decide which methods are redundant, structurally unsuitable for the required role, or still plausible. Select at most two *provisional* configurations/empirical routes, not two per feature; compare against current compact typed-text PSM and current exact handoff. Preserve an exact-data fallback and distinguish fixed-rule reduction, personal-state encoding, procedure transfer, continuity and compute caching. Include a resource envelope, rollout/reversibility plan, unresolved semantic gates, and precise impact on current training and runtime contracts. No final architecture approval or implementation. Report results and request owner approval only for any subsequent actual experiment or incompatible contract change.

Next: research scope complete (R01–R06 within their documented scopes). Separate owner approval is required for the proposed bounded real-model screen; PSM-001 and TRAIN-001 ownership and all existing gates remain unchanged.

### T1 integration evidence

Evidence commit [`964337e`](https://github.com/jaksim0sec/projectAram/commit/964337eda79952cfc6d24079df629646b1b8d2a0) verified as main after publication; exactly ten research/routing files changed, all four source blob identities match. Remote manual scope, dependency, and changed Markdown link checks: PASS, eight task records, zero errors. [TRACE contract check 48682589988](https://github.com/jaksim0sec/projectAram/actions/runs/48682589988): completed, success. Local full-repository checkout unavailable (GitHub DNS failure); CI is the repository checker evidence. No model or runtime behavior verified. T1 complete within research-only scope. At that checkpoint T2 had not yet run.

### T2 protocol correction

The [assessment](../../research/neural-self-state/ASTRA_ASSESSMENT.md) now specifies independent fresh-process workers, snapshot/token identity checks and disjoint crossed-input versus explicit-conflict scoring. The repository helper was inspected at `1018d18`; a cold-worker driver and real-model results remain NOT RUN. At that checkpoint T3 remained the next synthesis stage.

### T3 advisor input

[Decision and evidence accounting](../../research/neural-self-state/T3_ADVISOR.md) is advisory input. At that checkpoint R05 and final synthesis remained with the T3 owner.

### T3 research closure

[T3 selection](../../research/neural-self-state/T3_SELECTION.md) integrates G1–G3, A1–A3 and the advisor's reduced evidence accounting. Provisional routes: typed PSM + exact conclude reference/fallback; one conditional function-vector procedure probe only after exact-state gates and full-text rescue. The original parameter-level goal is not satisfied by reference selection; hypernetwork is deferred, not disproven. Reduced reference ceiling 56 calls; conditional full maximum 84 calls and 90 GPU-min total, all prospective. No training, inference, runtime, corpus, calibration or product change; R05 research synthesis PASS, empirical validation NOT RUN, adoption NOT APPROVED. Original source/simulation evidence preserved. T3 is complete within the expressly research-only scope. Next is owner authorization for the bounded experiment, not an automatic execution step.

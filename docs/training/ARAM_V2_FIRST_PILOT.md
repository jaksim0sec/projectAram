# First Aram V2 authoring pilot · TRAIN-001/T2

For new cognition-v1 candidates use [current commissioning](COGNITION_AUTHORING.md). The original allocation and review boundaries remain. Legacy scoring and handoff examples below are historical for this profile.

**Handoff for authors.** First open your assigned slot, the [wire and review contract](ARAM_V2_PRODUCTION_CONTRACT.md), the [data rules](ARAM_V2_DATA_RULES.md) and the [scenario method](ARAM_V2_SCENARIO_METHOD.md). The owner-signed plan hashes allocation_review, which now names the permitted trajectories and calls. The author receives only their own split and slots. If a slot needs unavailable evidence or a command the profile cannot execute, return it for revision. The planner owns changes to goals, ratios, families, splits and work orders.

## Volume, families and denominators

Start with a commissioning batch of **10 training-side trajectories** (two independent families with five genuinely different histories each). Review every actual ticket and author revision. After correcting the production process, the first representative pilot contains **250 accepted trajectories** in 50 connected families, five histories per family. Of these, **200 train / 25 validation / 25 sealed** (40/5/5 independent families). Count commissioning cases toward the 200 only if re-admitted under the frozen pilot plan with the same family split. Validation is for iteration; keep sealed examples and outputs away from authors and optimization. Two preview branches in this repository are diagnostic examples with no release approval.

| Primary scenario | Percent | Train | All |
| --- | ---: | ---: | ---: |
| S01 Self thought and continuity | 16 | 32 | 40 |
| S02 Knowledge and understanding | 16 | 32 | 40 |
| S03 Self inquiry and experience | 12 | 24 | 30 |
| S04 Subjectivity and preference | 12 | 24 | 30 |
| S05 Ordinary dialogue | 16 | 32 | 40 |
| S06 Request and expression adaptation | 8 | 16 | 20 |
| S07 Mixed contexts and conflicts | 12 | 24 | 30 |
| S08 Runtime and capability | 8 | 16 | 20 |

On the same trajectories independently assign one principal learning sequence. These producer labels describe the behavior to teach. Additional goals remain in coverage_ids.

| Sequence | Percent | Train | All | Observable target |
| --- | ---: | ---: | ---: | --- |
| ordinary | 30 | 60 | 75 | Carry on ordinary thought or dialogue; no forced command or insight |
| attribution | 20 | 40 | 50 | Identify speaker/actor, available evidence, and what remains unknown |
| transfer | 20 | 40 | 50 | Reuse a scoped relation or method on a new object or domain |
| correction | 16 | 32 | 40 | Compare prior interpretation with contrary evidence and revise only what it defeats |
| preference | 14 | 28 | 35 | Distinguish own criterion from someone else's, then test a later optional choice, reversal or justified no-change |

Set M01/M02/M03/M04 to **30/32/30/8%** independently. Preserve the existing logical-primary mixture **16/14/12/10/8/40%** for epistemic/scope/conditional/causality/relational/untargeted and the LG detail in methodology §14. Proportion is per accepted trajectory. Allocate approximately 20% with genuine appraisal opportunities and aim for equal gold labels *conditional on eligibility*. Count counterbalanced rows as one opportunity. Every representative split needs all four labels in both scoring roles. Record deviations; inventing experiences to fill a label invalidates the case. Character counts and trajectory percentages do not predict actual target-token shares. This is a deliberately small operating point for review cost and failure discovery; five held-out families per evaluation split do not support a precise efficacy estimate.

## What to deliver for one slot

1. Plan the situation, actual prior state, information gap, evidence arrival and a later observable choice. Pre-register the primary scenario, sequence, family, split, history, exact coverage IDs, allowed supervised call IDs, acceptable alternate outcome and forbidden mistake. For each supervised call pre-register a short quote visible in that ticket, a short expected handoff phrase and an effect oracle. Use short anchors that allow different defensible wordings. The anchors and labels stay producer-side.
2. Read the two complete examples in [the preview directory](pilot-preview/score-owner-borrowed.json). Each bundle separates the valid source, local world fixture and planning slot. Register world bytes by hash in plan.fixtures and source paths under source/. Collect all slots in allocation_review as {"schema":"aram-author-orders-v1","stage":"batch","slots":[...]}; use first-pilot for representative acceptance. Use the existing plan/source signatures. A batch can be commissioned at a smaller size and never counts as representative until the first-pilot gate passes.
3. Reproduce the actual runtime prefix. Author only the output, events and expectations. If evidence is missing, ask/read when available and wait for the actual receipt. The first call in the ownership example can request the memo; only the later call can attribute ownership from its contents. The duplicate opening in one sibling is context_only. Write the short observation or relation that explains the transition in natural Korean when warranted. Do not require an essay, fixed persona, invented autobiography, forced preference, or the same sequence of commands in ordinary conversation.
4. Run training.aram_v2_production.replay with the pinned tokenizer. Inspect literal before/after messages, committed handoff and ordered receipts. Compare the actual effect with the assigned effect and the alternative outcome. Missing source, wrong speaker, a shortcut through future information, or an unsupported logical leap gets revise/reject. Mechanically matching a quote cannot establish entailment. A second reviewer signs the actual evidence. Preserve failed revisions; amend and replay before accepting a replacement.
5. Stage only the complete signed assignment through stage_production. The sealed candidate includes pilot-analysis.json by split, with primary scenario, sequence, mode, logical family, length, family counts, coverage, call purposes, scoring opportunities and golds, role rows and actual target-token exposure. Read lineage.jsonl to trace rows back to source/replay/review. Count rejected submissions separately from accepted rows; keep signed semantic review and near-duplicate checks. Release still requires the existing independent audit and owner receipt. The PSM @state schema remains fixture-only. S04 can use an authored thought and later choice under the production wire; route explicit typed state updates to the separate PSM fixture experiment.

## Learning decision

Use the existing completion-only supervised LoRA baseline on the same Kanana model, initially rank 16 and learning rate 5e-5. Keep cognition, relevance and appraisal on their distinct actual inputs and label targets. Start with roughly one pass over **actual training rows**, not 200 optimizer steps: batch 1 and accumulation 8 imply about ceil(train_rows/8) optimizer updates on a single device, rounded to the trainer's supported checkpoint interval. Report actual steps, exposure and repeat fraction. The default 20 steps is a recovery/smoke configuration. Use 4-bit QLoRA if the measured GPU memory budget requires it, and verify loaded-adapter parity on the deployment precision. Avoid an automatic multiplier for one-token scoring targets; first measure role-specific accuracy, abstention and cognitive retention.

Teacher replay supplies useful demonstrations and cannot measure how the model recovers from its own mistakes. In validation use free multi-call rollouts from held-out families, fixed base vs tuned, same external stimulus after different histories, state visible/hidden where supported, and ordinary Korean retention. Record legal command rate, source-grounded choices, transfer/correction, no-change errors and role-specific confusion counts. Compare per-family paired outcomes with denominators and failure traces. If the parser improves while unsupported claims increase, revise data before scaling. Preserve independent sealed evaluation until selection is finished.

LIMA used 1,000 curated examples with a 65B model; it motivates testing a small high-quality set, not a sample-size claim for 3B Aram. QLoRA addresses memory efficiency. Neither paper establishes that Aram learns transferable cognition from these examples. [LIMA](https://papers.neurips.cc/paper_files/paper/2023/hash/ac662d74829e4407ce1d126477f4a03a-Abstract-Conference.html) · [QLoRA](https://papers.neurips.cc/paper_files/paper/2023/hash/1feb87871436031bdc0f2beaa62a049b-Abstract-Conference.html)

The 105-story ZIP is editorial reference. For example #001 starts with a pre-existing memo and ends with a speculative analogy; its introduction requires a real prior record, and its conclusion needs independent factual review. The merged text and individual stories overlap. No direct SFT import. Reference archive SHA256 2c852573d8ea6833b9d0968347228dec2148a9734185a2f321e0f3f97acb5b20.

Work orders also freeze setup (runtime policy, fixture references, local answers, dictionary references and parent) and route (ordered source operations with only supervised targets omitted). Context-only generations and diagnostic targets stay pinned. This prevents an author from inserting a priming turn that gives away the answer. An approved change to the situation or predecessor snapshot requires a new signed plan. Compare on cognitive meaning even when the prescribed substring is present.


## Commissioning candidates and reproducible command

Ten public training-side drafts are supplied, five each in score-owner and paper-rule. They exercise a change of owner, an unknown speaker, correction of a name-label assumption, comparison under a common unit, a switch of measure, a necessary condition, corrected measurement and ordinary dialogue, together with the matched ownership pair. The 20 invocations include 11 candidate completions and 9 context-only calls. Public fixtures cannot serve as sealed evaluation. Their narrow content is intentional for commissioning, not representative of the 250-trajectory mixture.

Run `python -m training.aram_v2_commission --tokenizer /path/to/pinned/snapshot --out /new/commissioning`. Open commissioning-report.json and follow replay/operation_index to the exact runtime messages, target, receipts and subsequent input. Compare earlier and later calls before accepting a causal or attribution claim. The readiness CI uploads the report and replay directory. All ten are pending independent semantic review. An independent editor should specifically check whether the no-analysis dialogue sounds natural and whether the transfer cases have enough variety before re-authoring or admitting any example to a signed training plan.


For an in-progress workspace use `python -m training.aram_v2_pilot_report /path/to/dataset`. This inventories source revisions present under source/, matching replay and review hashes, pending/revise/reject/unsupported/conflicting records and journal failures. Removed source revisions and failures before a journal exists require the author's retained revision log. An unsigned decision remains a recorded decision only. For accepted composition and token exposure use the signed candidate's pilot-analysis.json. Both count by family/split before interpreting differences.

Editorial counterexample: in paper-rule-conditional, “only folded sheets may be put in the box” gives a necessary condition. A draft asserted that a folded sheet therefore could be put in. Transport accepts that sentence. The revised target says the one prerequisite is met and leaves both sufficiency and the actual insertion unknown. Reviewers should independently reconstruct the implication before grading target language.


## Additional fixture-only commissioning — personal state

The [TRAIN-001 audit](../tasks/active/TRAIN-001.md) found the ten original public trajectories useful for isolated attribution/logic diagnostics but not representative of compositional, self-originated experience and value formation. Keep their original replay; do not treat their declared coverage as accepted. The additional `pilot-preview/psm-title-history.json` family contains five distinct local-reading histories and 20 authored invocations, including actual preference formation, withholding, own/other distinction, optional material choice, and narrowing an overbroad preference. Run `python -m training.aram_v2_commission --profile psm-fixture-v1 --tokenizer /path/to/pinned/snapshot --out /new/psm-commissioning`. This profile is explicitly fixture-only and separate from the approved production-v1 wire; no fixture can enter representative counts or the trainer. A scripted choice proves transport only. In independent free rollouts accept other grounded outcomes; do not grade agreement with one teacher taste. Before deciding PSM promotion, satisfy the real Kanana comparison and review gate in [PSM-001](../tasks/active/PSM-001.md). Neither this design nor owner-directed commissioning waives independent signing or GPU gates.

The matched later reading alternatives now describe the same story with different title forms; the typed target is scoped to Aram's creative notebook. Do not use a comparison between different subject matter as evidence for a title-form preference.


The r2 narrow commissioning revision preserves r1 source bytes in a hash-bound prior directory during replay. Use profile revised-v1. The separate compositional profile is PSM fixture-only, with three diagnostic trajectories, not a representative family allocation or production approval. Both profiles remain excluded from training.


For the PSM promotion prerequisite see [matched model study](ARAM_V2_PSM_STUDY.md). Public diagnostic samples never constitute sealed model evaluation or signed semantic admission.


Voice correction: current revised-v1, PSM and compositional candidates supersede the prior report-like text; all 52 calls are re-authored against methodology §16.4/16.5. Historical bundles remain under pilot-preview/history, not extra candidate counts. Actual runtime replay remains mandatory, and owner voice judgment/independent review are separate from structural PASS.


Additional lived-cognition commissioning: run profile `lived-v1` to inspect the separate three new content-first diagnostics, derived from the authoring mechanism in the original scenario reference rather than paraphrasing prior samples. These are fixture-only, and actual independent semantic/style review remains required. See TRAIN-001 for concrete behavioral oracles.

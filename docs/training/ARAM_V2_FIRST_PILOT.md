# First Aram V2 authoring pilot · TRAIN-001/T2

## 적용 범위 — 2026-12-13

현재 코드의 대표 파일럿은 아래 250개 이력(200/25/25) 계획이다. T8의 15/5/5는 T01·T17·T29 A–E를 쓰는 별도 최소 진단으로 대표 모집단의 비율을 충족했다고 해석하지 않는다. 현재 세 A 슬롯만 생산·검토 범위다. 새 슬롯, 전체 생산, 실제 학습은 별도 승인 대상이다. A1–D5 준비 묶음, I01–I20 정체성 대조, 이전 profile의 작업표 역시 서로 합산하지 않는다. 이전/현행 비율과 실제 배정 코드를 보존한다. 변경 비율의 사용자 승인 근거는 이번 정리에서 재확인되지 않았으므로 변경/복원 결정은 보류한다. 교육 목적 충돌은 [작성 진입점의 보류 항목](COGNITION_AUTHORING.md#unresolved-design-questions--do-not-settle-during-authoring)으로 전달한다.

## cognition-pilot-v2 · 현재 배정

[작성 진입점](COGNITION_AUTHORING.md)에서 시작한다. [40개 훈련 계열](cognition-families.json)과 [배정 코드](../../training/aram_v2_curriculum.py)가 현행 작업표다. `python -m training.aram_v2_author --curriculum`으로 재계산한다. 아래 수치는 대표 파일럿의 **독립 이력 수**다. 발화 횟수, 토큰 비율, 검증된 최적값과 구분한다.

| 주 논리 | 이전 | 현행 | 이력 |
| --- | ---: | ---: | ---: |
| 지식·출처·불확실성 | 16% | 16% | 40 |
| 범위·수량·부정 | 14% | 10% | 25 |
| 조건·방향·예외 | 12% | 14% | 35 |
| 인과·대안·비교 | 10% | 14% | 35 |
| 관계·동일성·구조 | 8% | 10% | 25 |
| 특정 논리 목표 없음 | 40% | 36% | 90 |

조건이 바뀌면 멈추는 능력, 다른 원인을 찾는 능력, 표면이 달라도 같은 관계를 찾는 능력에 자리를 더 준다. 범위와 출처는 다른 계열에서도 부차적으로 검토한다. 논리 목표가 없는 90개도 자연스럽게 추론할 수 있다. 거기에 정답 과제를 얹지 않는다.

| 활동 모드 | 이전 | 현행 | 이력 |
| --- | ---: | ---: | ---: |
| M01 대화 중심 | 30% | 24% | 60 |
| M02 독립 사고 중심 | 32% | 42% | 105 |
| M03 대화와 독립 사고 혼합 | 30% | 26% | 65 |
| M04 예외 | 8% | 8% | 20 |

상황 S01–08은 각각 40·40·35·35·30·20·30·20개다. S05에서 5개씩 S03 자기 탐구와 S04 주관·취향으로 옮겨 이전 행동을 다시 해석할 기회를 늘렸다. 활동과 상황, 논리, H/V는 같은 이력에 겹치는 축이다. M02에도 혼잣말이 가능하고 M01에도 발화 없는 생각이 이어질 수 있다.

- 50계열 × 5개. 훈련 40계열 200개만 작성자에게 연다. 검증 5계열 25개와 봉인 5계열 25개는 수량만 예약한다. 별도 작성자가 소재와 인과 구조, 출처까지 분리한다. 먼저 쓰는 A1–D5 준비 묶음은 여기 합산하지 않는다.
- T01–26은 계열마다 발견, 가까운 전이, 먼 전이, 적용 경계, 판단 수정 순으로 배정한다. T27–40은 첫 경험, 재접촉, 우선순위 변화, 변화 또는 예외, 조용한 마무리다. 다섯 이력은 서로의 내용을 모른다. [작성 예시와 판정](ARAM_V2_SCENARIO_METHOD.md#19-reuse-review)을 따른다.
- T27–30은 훈련 200개 중 20개다. 특정 편집자와 작곡가, 스스로 발견한 중의성과 대사 리듬을 다룬다. 20회 언급을 요구하지 않는다. 반례와 무관한 상황도 이 수에 포함한다.
- 훈련에서 60개는 전 구간 혼자, 20개는 대화 발생, 10개는 사용자 사건 뒤 연속 독립 사고를 직접 검사한다. 나머지 110개는 흐름을 열어 두고 모드 적합성을 사람이 읽는다. 모든 이력의 길이를 통일하지 않는다.
- H 10쌍, V 10쌍 중 훈련은 각 9쌍이다. 첫 판단만 비교한다. 학습 뒤에는 독립 평가에서 같은 입력의 축을 바꿔 재실행하고 진행·재검토·보류 분포와 강한 반증 수용률을 함께 본다. 소수 쌍으로 인과나 보편적 효과를 확정하지 않는다.
- 확대 전 계열별 실제 감독 토큰, 길이, 명령, 충격과 발화 편중을 확인한다. 같은 단어만 바꾼 변형은 교체한다. 차이가 크면 과대표집된 긴 이력을 먼저 읽고 재작성한다. 검증·봉인으로 옮겨 비율을 맞추지 않는다.

## Historical pilot v1

The following tables, quotas, packet formats and signed plan describe the earlier profile only. Retain split isolation and independent review. Do not apply the old scorer or allocation to cognition-v1.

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

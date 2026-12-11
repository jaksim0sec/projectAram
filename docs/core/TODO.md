# Aram 전역 TODO

사용자의 요청이 우선이다. 아래 항목은 자동 착수 지시가 아니라 다음 작업 후보이며, 실제 진행은 [작업 색인](../tasks/INDEX.md)과 최신 main에서 확인한다. 미완료는 체크 해제 상태로 둔다.

## P0 · Current route — 2026-12-10

- [ ] [RESEARCH-001](../tasks/active/RESEARCH-001.md): complete difficult methodological investigation and resource-constrained candidate selection; current V2 contracts remain unchanged pending separate approval and minimum real-model validation.

- [ ] Research note (not an implementation task): evaluate runtime-side TF-IDF keyword extraction for Korean memory/current thought/handoff and retrieval candidate support. Compare morphology or character n-grams, short-text behavior, corpus statistics and cost against existing lexical retrieval; preserve explicit model-generated queries and calibrated episode retrieval. No implementation or training authorized.

- [x] [CHAIN-002](../tasks/archive/CHAIN-002.md): final executable runtime and structural verification completed (187/187 CPU). See the [frozen final episode/HV contract](../architecture/ARAM_V2_RUNTIME_FINALIZATION.md#11-final-episode-hv-profile-and-owner-revised-runtime-closure).
- [x] [TRAIN-001/T1](../tasks/active/TRAIN-001.md): CPU trainer recovery preparation and exact shared-fit fault injection 8/8 PASS; 191/191 regression.
- [ ] [TRAIN-001/T2](../tasks/active/TRAIN-001.md): frozen production-v1 and fixture mechanics verified; revised/PSM/compositional commissioning replay PASS, latest regression 227/227. Genuine independent semantic review and trust provisioning remain pending. [PSM matched study](../training/ARAM_V2_PSM_STUDY.md) prepared and synthetically tested; supply pinned real checkpoint, independent rubric and approved durable inference environment before actual comparison or PSM promotion. Separately authorized pilot/Colab gates remain; no automatic corpus/GPU training.
- [ ] Next separately authorized V2 data design: use actual model-facing input/output, cognitive continuity and separate appraisal/relevance interfaces; then authorized data generation and training. Actual V2 experience utilization, independent evaluator calibration, held-out semantic and hardware/resource checks are post-training work, NOT RUN; retain the original F02/F06–F09 evidence and gates. CHAIN-001 is historical PARTIAL; no automatic training or resumption of held legacy tasks.

- Historical predecessor (not an independent executable task): [CHAIN-001](../tasks/active/CHAIN-001.md): source audit, [owner intent supplement](../architecture/ARAM_V2_OWNER_HANDOFF.md) and [reconciled interaction model](../architecture/ARAM_V2_INTERACTION_MODEL.md) registered; T1 revised first-person isolated CPU runtime and local model boundary implemented/tested (§11); actual Kanana tokenizer and paired local-model validation remain under [governing charter](../architecture/COGNITIVE_CONTINUITY_CHARTER.md). The older TODO sections below are retained historical pending work, not executable while RUNTIME-001/ICD-001 are held. [Experience-transfer research](../architecture/ARAM_V2_EXPERIENCE_TRANSFER.md) now specifies ET01–ET12; §§7–9 complete the research and bounded Phase P implementation-readiness audit (IP01–IP09, ET01–ET12); Phase P is structurally verified; runtime-first matched experience delivery, material lifecycle and concept provenance passed CI; ET delivery diagnostic structurally verified; 2/2 designed lexical hard-negative counterexamples retained. Actual model/ET semantic validation remains unmeasured. No new model training or destructive migration.

## P1 · ICD-0 기술 검증

- [ ] [ICD-001](../tasks/active/ICD-001.md): T1–T3(합성 전이, 소형 신경망·공정 대조) 측정 완료. T3.1 전체 예산 재검증 완료: 사전 기준 J2(held-out 조합 일반화) FAIL로 LLM 결합 미정당화. T3.2 중립 가산 대조 및 원인 분석 완료; 별도 실제 LM 은닉 표현 탐색 후보. T4 실제 모델 결합은 아키텍처 결정 및 사용자 승인 대기.

## P1 · Colab/Hugging Face 실행 검증

- [ ] 비공개 GitHub 노트북을 Colab에서 열고, T4와 Colab Secrets의 `HF_TOKEN`으로 HF 읽기/쓰기 접근을 검증한다.
- [ ] 최소 20개 이상의 허가·검수된 한국어 `prompt/completion` 대화를 HF Dataset에 등록하고 데이터 로드와 유효성 검사를 통과한다.
- [ ] FP16 LoRA 최소 학습의 GPU 사용량·소요시간·완료 어댑터 업로드를 실측한다. OOM 발생 시 모델 크기/길이/양자화 전략 재평가.
- [ ] Colab 중단 뒤 체크포인트 자동 복구 흐름과 분리된 한국어 자연스러움 평가셋을 마련한다.

## P1 · 모델 설계와 기준 결정

- [ ] **대화 모델의 목표·제약 정의**: 목표 언어·존댓말/반말 전환·다중 턴 맥락·일관성·자원 한계를 측정 가능한 기준으로 정한다.
- [ ] **독립 아키텍처 계약 설계**: 신경망, 토크나이저, 대화 상태, 지속 기억/선호·내부 상태, 입출력 인터페이스의 경계를 논의하고 승인한 범위만 문서화한다.
- [ ] **학습/평가 데이터 명세**: 상황과 대화 흐름, 역할/말투 조건, 검증 분할과 품질 기준을 정한다.
- [ ] **실행 환경과 측정 방식**: Colab/접속 가능한 환경의 제약을 확인하고 성능·메모리·시간 기준을 실측한다.

## P2 · 검증 확장

- [ ] 첫 실제 개발 작업에서 TRACE 작업 주소 재개·기록·검증·인계가 되는지 확인한다.
- [ ] 동시 작업이 생기면 `scope`의 충돌 검사와 최신 main 통합 흐름을 실증한다.

아직 승인되지 않은 외부 가중치·모델 구조·성격 모듈은 구현 항목이 아니라 검토 대상으로만 남긴다.

- [x] ICD-001/T3.2: 동결 중립 가산 대조 전체 예산 및 보류 조합 분석 완료(2026-12-01). 기존 J2 유지(FAIL), T4 별도 결정.
- [ ] ICD-001 다음 단계(사용자 결정): 실제 소형 LM 은닉 표현에서 유계 중립 가산 vs 혼합 ICD 탐색 실험. T4 아님.

## P1 · 데이터 및 인지 런타임

- [x] [RUNTIME-001/T1](../tasks/active/RUNTIME-001.md): CPU 데이터·맥락 프로토타입과 직접 테스트 9/9 PASS.
- [x] RUNTIME-001/T2: CPU 선택적 실행 경계·학습 진입점 구현, 20/20 PASS. 실제 모델 미검증.
- [ ] RUNTIME-001/T3: 실제 tokenizer/Kanana 로드 및 GPU 비용·통로 선택 기준선, 최소 LoRA 전후 비교 후 쌍둥이 축소 실험. 기존 평가와 구분.
- [ ] RUNTIME-001/T4: 실패 원인에 따른 최소 개선. 학습 및 ICD 결합은 별도 판단.

- [ ] [감정 동역학 후속 설계](../architecture/EMOTION_DYNAMICS_REVIEW.md): 본능 및 결과/기대/시간 단위·관찰 경계 계약 검토, 독립 궤적 실험과 상태 개입 평가. RUNTIME-001/T3 기준선 연계, ICD-001/T4 BLOCKED 유지.

- [ ] [통합 인지 동역학 설계 후보](../architecture/COGNITION_DYNAMICS_CONSOLIDATED.md): 공유 trajectory/삭제 의존 계약 검토, GPT의 런타임 및 독립 과업 환경 병렬 설계·개발(사용자는 구성 협의·지원), q 정보 가치 사전 검증 후 공정 대조. 기존 T3/T4 승인 게이트 유지.

## V1 실행 우선

- [x] RUNTIME-001/T5 독립 상태 동역학 기준선 구현·독립 테스트 6/6.
- [x] RUNTIME-001/T6 synthetic execution-boundary implementation: observation/measurement, pending expectation, other/unknown review, trajectory export, correction/reset, and toy-world probe. CPU 62/62 + TRACE PASS.
- [ ] RUNTIME-001/T6 remaining V1 integration: full provenance for cognition-mode model mutations; actual observer/tokenizer/LLM and semantic quality, broader deletion guarantees. V1 PARTIAL; [audit](../architecture/V1_IMPLEMENTATION_AUDIT.md).
- [ ] V1 실제 입출력/궤적 기반 학습 데이터 구조 정형화 → 독립 과업/실제 모델·최소 학습 → 인과 대조·통합 평가 → V2. 기존 T3/T4/ICD 승인 게이트 유지.

- [ ] [Flat-v1](../architecture/FLAT_PROTOCOL_V1.md): CPU 통합 회귀 47/47 및 TRACE PASS; 실제 tokenizer 길이·형식/의미 정확도 및 JSON과 paired SFT 데이터 정형화.

- [x] T7 candidate content/knowledge curriculum, 120 leaf topics, independent axes, context contrast and review schema recorded ([contract](../architecture/dataset-v1/CURRICULUM.md)).
- [ ] T7 implement allocation/accepted-token accounting, semantic dedup and independent claim/measurement verification, frozen split manifests, real tokenizer and baseline gates; pilot before full generation. No training until review and approval.

- [x] T7 minimal knowledge/experience distinction and acquisition/application/correction fixture, CPU 69/69 + TRACE PASS.
- [ ] T7 small manually allocated protocol-mode candidate pilot (20–30 calibration episodes, all unreviewed; independent review and replay before acceptance). Production-scale generation and training remain gated by allocator/dedup/source/split/tokenizer/model checks above.

- [ ] T7 P01: replay and independently review the revised 12 Claude candidates; do not require second producer. [Handoff and exact source hashes](../architecture/dataset-v1/P01_HANDOFF.md).
- [ ] T7 P02-R2: use the [review handoff](../../data/candidates/p02-r1/README.md#p02-r2-review-handoff) for independent nine-axis review and claim checks; resolve semantic duplicates and register a sealed holdout. CPU replay PASS, 0 accepted.
- [x] T7 P02-R2 export: replay 250/1,041, exact/lexical dedup, split/holdout-topic leakage 0, provenance JSONL, Kanana tokenizer and LoRA meta dry run ([record](../../data/candidates/p02-r1/README.md#t7-p02-r2-export-dedupleakage-tokenizer-and-lora-preparation-2026-12-06)). 0 approved.
- [x] T7 P02-R2: 50 sealed test episodes (unreviewed, evaluation-only), bge-m3 semantic dedup PASS, gated experimental LoRA + Colab notebook [635c585](https://github.com/jaksim0sec/projectAram/commit/635c585163870c60fae2bdf49188702a855eea09); JSONL handed off as ZIP (GPT uploads). 0 approved.
- [ ] T7 P02-R2: use updated Colab notebook with original verified package + pinned trainer overlay; validate actual GPU checkpoint interruption/restart and complete before/after validation + sealed-test loss/exact/first-command. Previous run interrupted 72/104 (reported, no artifacts); independent review still pending.
- [ ] T7 checkpoint audit follow-up ([audit](../../data/candidates/p02-r1/T7_CHECKPOINT_AUDIT.md)): confirm the fault-injection CI job PASS; at the live run's end record train_loss from trainer_state log_history (bc8d15b under-reports after resume); verify on real Colab that `/content/drive` is a mount point and that a fresh-runtime resume reads the last sealed checkpoint; `aram_runtime/protocol_sft.py` guards applied 2026-12-08 (local fault injection 23/23 PASS); check whether `t7_lora.py` also runs one extra HF step when resuming from a final checkpoint (seen in protocol_sft d2).
- [ ] T7 GPT-owned independent measured trajectory generation and call-time integration; validate state/outcome provenance and causal controls before state-conditioned production. Conditional scale P1 100–300, P2 500–1,000, P3 3,000–5,000 episodes; trajectory target 500–1,000, not measured or approved for immediate generation.

- [ ] T7 first-stage curriculum revision: audit owner-reported CPU response testing against the matched baseline and D01–D16 in [revised experience-first profile v2](../architecture/dataset-v1/first-stage-profile.json); audit old scenario/command distribution, then prepare separately versioned candidates and holdout, enforcing the new skill/scenario and command opportunity controls, with existing review, preservation and durability gates. No new training or subsequent-stage work authorized by this revision.

- CHAIN-001/T1: [source-bound scenario register §12](../architecture/ARAM_V2_EXPERIENCE_TRANSFER.md#12-owner-source-bound-concrete-scenario-register--2026-12-10) — instantiate concrete fixtures and independent oracles from owner evidence before claiming new ET acceptance; actual model gate remains separate.


- [PSM-001](../tasks/active/PSM-001.md): verify opt-in state runtime; coordinate versioned training interface and real-model gate. Do not start corpus production or training.

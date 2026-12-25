# Aram 연구 이력

- [HARNESS-001/T4](../tasks/active/HARNESS-001.md) V3.2 전면 재설계. SQLite 원시 로그, 실행 경계, 문맥 이동, 모델 주도 기억 및 교훈, Ollama 연결 구현. Linux 구조 시험 23건 PASS. Windows 실모델의 자연 도구 사용, 캐시 효율 및 판단 개선은 NOT RUN.

2026-12-16 · [R7 actual learning failure analysis](../training/ARAM_R7_LEARNING_FAILURE_ANALYSIS.md): Drive evidence confirms 20 steps and adapter saved, validation loss 2.5719414 vs base 3.4584117; 5/16 planned calls committed, 5 rejected, 6 unattempted. No complete history or semantic acceptance. Exposure bias, shortcut learning, data repetition, limited supervision and decoding are hypotheses; controlled diagnostics NOT RUN. Combined 230-row candidate registered separately; native revalidation and training NOT RUN. Owner requested documentation only; existing holds preserved.

2026-12-16 · Owner-requested [R7 Colab pilot](../../notebooks/aram_r7_pilot.ipynb) prepared with separate [runner](../../data/candidates/cognition-v1/r7/run_pilot.py) at 329bd703909c597725866a18c82bde0c03d52081 and pinned runtime ef018c442af36cd4380a1a2522e5367c33e77212. [CPU CI 49627575984](https://github.com/jaksim0sec/projectAram/actions/runs/49627575984) actual replay and two consecutive bundle loads PASS: 159 train rows (124136 input / 20658 target tokens), 16 previous open-reference validation rows (9894 input / 1103 target tokens), exact prompt/target separation and native completion mask verified. Artifact 16922101352. 20 optimizer steps, rank 16, FP16, accumulation 8, full-state Drive saves every 5 steps; explicit local pilot opt-in, sealed probe and fresh-process continuation; prior shared-fit recovery receipt checked. Actual GPU forward, training, Drive recovery and free rollout NOT RUN. Open validation is not independent sealed evaluation; no production release, source changes or T8 changes.

2026-12-16 · R7 actual integrated candidate verification: [CI 49626691732](https://github.com/jaksim0sec/projectAram/actions/runs/49626691732) job 152836331649 logs report PASS: actual SQLite 173/173; actual SQLite + pinned Kanana tokenizer 173/173, 159 supervised rows, 124136 input / 20658 target tokens, max sequence 1245/4608, zero errors. [Artifact 16921755552](https://github.com/jaksim0sec/projectAram/actions/runs/49626691732/artifacts/16921755552), ZIP digest 6a69c561a73348dcc1b14246f72a51829aa19cf872fdaa9733a5fb717cd414cd. Original source and trace unchanged. Tokenizer regex and RoPE configuration warnings observed; no model weights loaded or fit. Candidate compatible with fixture encoding, not signed training admission: independent held splits, review and authorized export absent; 2 Self writes and 6 q events limit formation coverage. No training initiated.

2026-12-16 · Owner-directed R7 candidate registration: [R7 data and evidence](../../data/candidates/cognition-v1/r7/README.md) recovered verbatim from the prior self-contained verification notebook (25 histories / 173 calls, 159 supervised / 14 context-only). Archive and source/trace hashes, call allocation, carry headers, no duplicate outputs, trace correspondence, verifier Python syntax and remote source blob identity checked. Actual R7 SQLite/native-tokenizer replay NOT RUN (local clone unavailable); semantic acceptance, production admission and learning remain unverified/not authorized. This is a separate candidate registration, not a reversal of the previously discarded X/O drafts or an automatic training release.

2026-12-14 · Four-theme pilot actual Drive evidence: checkpoint-5 resumed to step 10 and adapter saved; open paired rollout comparison persisted. Baseline loss 3.458411693572998, adapted 2.794602632522583. Both models committed 0/16 planned calls (5 attempted, 11 unattempted); adapted errors 2 missing/empty carry, 3 incomplete generation. No semantic acceptance or independent sealed evaluation. Owner rejected both newly drafted expansion pools (X and O); their draft files, review document and dedicated tests are removed from main. No expansion candidates were admitted or trained. Existing pilot artifacts and prior data are retained. Further expansion is on hold pending explicit owner direction.

2026-12-14 · Notebook 7ec1919 removes all explicit Drive unmount/remount calls. Initial guarded mount remains; training resumes in a fresh child process with the same mounted Drive, os.sync and sealed-checkpoint revalidation. Local sync is not independent evidence of remote upload. Existing checkpoint, trainer pin and paths unchanged. Regression cfa78a6; actual Colab run not yet verified.

2026-12-14 · [Four-theme mountpoint recovery](../tasks/active/TRAIN-001.md): actual user traceback identified a nonempty unmounted `/content/drive` directory, not a training report collision. Initial mount and remount use the same preservation helper. [CI 49154951460](https://github.com/jaksim0sec/projectAram/actions/runs/49154951460) PASS (297 passed, 31 skipped), including occupied mountpoint and nested active mount controls. Existing training identity/checkpoints unchanged; real Colab remount and continuation not yet observed.

2026-12-14 · [Four-theme Colab report collision handling](../training/ARAM_V2_FOUR_THEME_RUN.md): Owner reported an existing-file error in Colab; exact traceback unavailable. Drive inspection still showed checkpoint 5, with no observed step 10. Existing mutable-report rename collisions are handled by a scoped Colab compatibility wrapper: identical bytes are reused and previous differing bytes are archived before installing a new report on EEXIST. Frozen trainer, data/run paths, identity and checkpoint seals are unchanged. Notebook checkout adds the wrapper at eb2aea502269630e44f7e837192915e63f862cba while retaining the original implementation/probe pin. Regression tests exercise simulated EEXIST; actual Colab continuation remains unverified.

2026-12-14 · [Four-theme automatic continuation](../training/ARAM_V2_FOUR_THEME_RUN.md): notebook run-all workflow implemented without manual ACTION or interval approval, preserving existing trainer pin and directories. Drive step 5 and elapsed 118.764s observed before this change; new notebook GPU continuation and post-training comparison not yet observed. No automatic reset of invalid progress; production/T8 unchanged.

2026-12-14 · [Four-theme direct diagnostic](../training/ARAM_V2_FOUR_THEME_RUN.md): owner approved direct local opt-in for the initial 10-step experiment; signed experimental gates below are historical. Notebook probe triggers automatic GPU preflight then first 5 steps, fresh resume finishes and evaluates. Real CPU recovery receipt and actual tokenizer/direct opt-in/refusal controls PASS. Actual GPU and learning NOT RUN; production/T8 unchanged; no independent sealed scores.

2026-12-14 · [Four-theme complete execution notebook](../training/ARAM_V2_FOUR_THEME_RUN.md): all cells through 5-step probe, fresh-kernel resume to 10, adapter verification and paired open base/adapted rollout implemented. CPU tokenizer and scripted rollout controls PASS. Real review and execution receipts, actual Colab GPU and training/evaluation still pending. No weights updated; no sealed scores.

2026-12-14 · [Four-theme initial runner](../training/ARAM_V2_FOUR_THEME_RUN.md): 71 train / 16 open-validation reference rows connected to shared LoRA fit; pinned CPU integration and temporary signature controls PASS. Colab preflight notebook pinned. Actual GPU, genuine signed execution authorization and sealed evaluation pending; no learning. T8 and existing successor execution refusal preserved.

2026-12-14 · [TRAIN-001 four-theme experiment](../training/ARAM_V2_FOUR_THEME_EXPERIMENT_PREP.md). Owner selected separate 20/5/5 preparation; 20 histories/71 candidate rows frozen, exact native tokenizer and preparation CI PASS. Colab prep notebook registered, shared-fit CPU recovery evidence matches. Independent held data, signed admission, separate execution entry, and actual GPU/Drive checks pending. No learning. Existing T8 unchanged.

2026-12-13 · [TRAIN-001/T2](../tasks/active/TRAIN-001.md) Current cognition-v1 authoring documentation reconciled through the [single source route](../training/COGNITION_AUTHORING.md). Earlier examples, case IDs and allocation values preserved; obsolete wire/scoring rules historically scoped. Educational conflicts and ratio approval provenance unresolved. Three existing drafts remain pending review; no runtime, data or training change.

2026-12-13 · [RESEARCH-003/T8](../tasks/active/RESEARCH-003.md) T01A, T17A and T29A only. Ten authored calls passed pinned replay. Await owner review before expansion.

2026-12-13 · [RESEARCH-003/T8](../tasks/active/RESEARCH-003.md) Approved minimum revision implemented. T8 authoring and signed review tooling verified. No corpus or training permission.

2026-12-13 · [RESEARCH-003/T8](../tasks/active/RESEARCH-003.md) Minimum education revision proposed for all 15 train slots. Design complete, adoption pending. No implementation or production.

2026-12-13 · [RESEARCH-003/T8](../tasks/active/RESEARCH-003.md) Foundational readiness partial. Keep 15/5/5. Uncertain self-reports may remain in Self without personal weight changes. All production and execution holds remain.

2026-12-13 · [RESEARCH-003/T8](../tasks/active/RESEARCH-003.md) Pre-training inquiry stopped. Self is provisional write-side evidence. First heart remains unverified. Production and training held.

2026-12-13 · [RESEARCH-003/T8](../tasks/active/RESEARCH-003.md) Authored document changes supply write-side features only. A1 has no Self receipt. Hidden access and one-event conversion remain open.

2026-12-13 · [RESEARCH-003/T8](../tasks/active/RESEARCH-003.md) Equal visible reasoning can hide incompatible personal access. Test operand versus action transfer before changing supervision. Training unchanged and held.

2026-12-13 · [RESEARCH-003/T8](../tasks/active/RESEARCH-003.md) Token protection can leak through causal attention. Two guarded mixtures defeat a locally exact linear O solution in the numeric example. Semantic access remains open.

2026-12-13 · [RESEARCH-003/T8](../tasks/active/RESEARCH-003.md) Three values separate relative owner effects in a balanced additive design. Causal access and use remain untested. No further single-context sweeps.

2026-12-13 · [RESEARCH-003/T8](../tasks/active/RESEARCH-003.md) Isolated public inputs and local grouped attention identity passed. Single-anchor transfer failed against no change. Score one-step use only where evidence-visible reasoning works.

2026-12-13 · [RESEARCH-003/T8](../tasks/active/RESEARCH-003.md) Separate linguistic self knowledge from learned dispositions. First heart requires premise use after restart, selective correction and device checks. Existing controls disclose the initial name.

2026-12-13 · [RESEARCH-003/T8](../tasks/active/RESEARCH-003.md) Temporary signed release, tiny adapter reload and fault recovery passed separately. Real production and training remain on hold.

2026-12-12 · [RESEARCH-003/T8](../tasks/active/RESEARCH-003.md) Proposed separate 15/5/5 diagnostic. Successor signing and trainer identity remain unresolved. No corpus or learning.

2026-12-12 · [RESEARCH-003/T8](../tasks/active/RESEARCH-003.md) Two evaluation-only history pairs rendered in cognition-v1. Retrospective interpretation and autonomous formation remain untested.

2026-12-12 · [RESEARCH-003/T8](../tasks/active/RESEARCH-003.md) 1차 목표는 경험에 따른 판단 형성, 재시작 후 무단서 전이, 새 근거에 따른 수정의 실기기 입증이다. A1은 연속 사고 자료이며 독립 검증 이력이 부족하다.

2026-12-12 · [RESEARCH-003/T7](../tasks/active/RESEARCH-003.md) r=16 압축 후 독립인 입력 방향 16개를 보호하면 바꿀 방향이 남지 않았다. 보호 순서를 바꾼 후보는 출력 효과 미검증이다. 독립 이력 부족으로 공동 학습 보류. Windows 읽기 전용 검사와 Linux CPU 검사 통과.

2026-12-12 · [RESEARCH-003/T6](../tasks/active/RESEARCH-003.md) 동일 후보의 수치 전달·캐시·복원 검증 통과. 무작위 소형 모델 A1 후속 턴에서는 두 위치 모두 미편집보다 오차가 컸다. 이 설정의 규모 확장은 중단한다. 카나나 학습 후의 전이는 미검증이다.

2026-12-12 · [RESEARCH-003/T5](../tasks/active/RESEARCH-003.md) 맥락 대조·독립 약화·이진 선택 검사를 실험 경로에 추가했다. 모든 조건에서 같은 관측을 만드는 원인은 구분할 수 없다. 자동 편입과 학습 후 의미 판정은 보류한다.

2026-12-12 · [RESEARCH-003/T4](../tasks/active/RESEARCH-003.md) 부분 약화의 최대 증폭을 미리 검사한다. 고정 관측점 밖의 간섭은 남는다. 실험 경로에만 적용했다.

2026-12-12 · [RESEARCH-003/T3](../tasks/active/RESEARCH-003.md) 연구 재결정. 합성 편집 간섭 확인. 학습 후 형성·지속 판정은 미실행.

2026-12-12 — [RESEARCH-003/T1](../tasks/active/RESEARCH-003.md) isolated CPU weight-edit and KV prototype. [Local instructions](../../experiments/local_heart/README.md). Not the default adapter. No Kanana weight run, device measurement or behavior claim.

2026-12-12 — TRAIN-001/T2 [seven retained Note slots](../architecture/ARAM_V2_SUCCESSOR_PROFILE.md) and [selective use](../training/COGNITION_AUTHORING.md). A1 updated. Earlier per-call disappearance assumptions superseded.

2026-12-12 — TRAIN-001/T2 [A1](../../data/candidates/cognition-v1/A1.json) now starts mid-history. Supplied past is allowed. Unseen facts cannot enter a target. Empty starts are special controls.

2026-12-12 — TRAIN-001/T2 [shortcut checks](../training/COGNITION_AUTHORING.md) extend identity to 20 openings and 15 comparisons. Review repetitions, author exposure and masked H/V decisions before expanding.

2026-12-12 — TRAIN-001/T2 [identity comparisons](../training/COGNITION_AUTHORING.md) add 15 independent training-side openings and 12 matched comparisons outside the pilot count. No authored targets or learned results.

2026-12-12 — TRAIN-001/T2 cognition-v1 uses [상대] in new tickets. [Preference review](../training/COGNITION_AUTHORING.md) distinguishes formation, Self, intensity and exceptional revision.

2026-12-12 — TRAIN-001/T2 [current pilot](../training/ARAM_V2_FIRST_PILOT.md) replaces old population ratios for cognition-v1. 200 training assignments and 50 independent evaluation reservations. No corpus or learned results.

2026-12-12 — [TRAIN-001/T2 commissioning](../training/COGNITION_AUTHORING.md). Ten core assignments and ten separate optional selective-interest assignments in the [authoring plan](../training/cognition-commission.json). Per-slot five-layer briefs and verified call-flow checks separate user input, self-directed continuation, audible self-talk and addressed speech. Body-only Note workflow, Self-based chosen name, per-event impact review and live ticket binding. No authored corpus, signed successor release or training.

2026-12-12 — [CHAIN-004/T1](../tasks/archive/CHAIN-004.md) corrects cue competition and title/body boundary matches, preserves read access to oversized Notes within budget and exposes a fixed-history local q sensitivity trace. No selected shock calibration or learned-model result.

## Opt-in Aram V2 successor cognition profile

The local `Chain` and CLI support `cognition-v1` with a profile-specific database, numeric H/V input, ordered local q events, whole Self replacement, persistent Notes, emphasis recall and authored carry. The fixture replay feeds the versioned completion-only trainer with the exact inference input IDs. Structural verification includes the pinned Kanana tokenizer and tiny CPU Qwen3 model controls. Learned behavior with Kanana weights is pending Gate C. [Profile contract](../architecture/ARAM_V2_SUCCESSOR_PROFILE.md) · [T1 verification](../tasks/archive/CHAIN-003.md).

기준: `main`, 2026-12-01 ICD-0 실험 및 RUNTIME-001/T1–T2 로컬 데이터 및 통로 계층.

| 항목 | 사실로 확인된 상태 | 아직 확인되지 않은 범위 |
| --- | --- | --- |
| 프로젝트 | 신규 비공개 GitHub 저장소 | 배포/데모 없음 |
| TRACE | 저장소 문서, 작업 색인/양식, 정적 검사 및 CI 구성 | 실제 장기·병렬 작업의 실효성 |
| 모델 아키텍처 | ICD 합성 실험 및 로컬 데이터·통로 프로토타입 | 실제 신경망·토크나이저·LLM 추론·인지 품질 |
| 학습 파이프라인 | Colab 실행 노트북과 학습 계약 등록, HF 비공개 저장소 2개 생성 | 실제 GPU 로드·학습·업로드/재개 검증, 데이터셋 생성 |
| 모델 가중치 | 아람 자체 가중치 없음; 외부 모델은 시험 후보 | 자체 학습·외부 가중치 채택 최종 결정 |

실측 전의 노트북은 구현 등록 상태(PROTOTYPED)이지 학습 완료가 아니다. 자세한 내용은 [학습 환경](../training/README.md). TRACE는 모델의 기능을 구현하지 않는다.

ICD-0의 독립적인 합성 상태 전이 실험이 등록되었다: 선형 조건부 회귀(T1)와 순수 JavaScript 소형 신경망(T2–T3, `tools/icd1-nn-experiment.mjs`, 외부 패키지 없음). ICD 형태 z′=z+G⊙F+H는 법칙이 같은 분해형인 합성 환경에서만 동일 규모 q 연결 MLP보다 우수했고, q가 얽힌 대조 환경에서는 크게 뒤졌다. 발생 항 H의 필요성은 절제로 확인됐다. LLM 결합(T4)·실제 기억·행동·인지 모델은 구현하지 않았다. 상세 결과와 제약: [ICD-001](../tasks/active/ICD-001.md).

T3.1 문맥 결합 후보 단기 스크리닝(18회): 얽힘 합성 환경 ID MSE 0.004096→0.000493, 동일 예산 concat 0.000715. 구조 일치 환경에서는 기존 ICD 대비 후퇴. 전체 예산 및 연속 궤적 재검증 미실시. 실제 LLM 결합은 미착수.

T3.1 전체 예산 재검증(990회 학습, 시드 5, held-out 환경 3종 포함): 문맥 결합과 발생 항 H는 필수임이 절제로 확인됐고, 동결 기반 위 ICD 헤드는 일반 가산 어댑터보다 일관되게 우수했다. 그러나 v0.3·공유형·혼합형 모두 held-out 보류 조합 일반화에서 같은 규모 MLP 대비 1.9–2.9배 나빠 사전 기준상 LLM 결합 정당성은 **미확보(아니오)**. 실제 LLM은 변경·학습하지 않았다. 상세: [ICD-001](../tasks/active/ICD-001.md).

T3.2 단기 중립 가산 대조(헤드 학습 30회): 중립성 자체가 큰 개선을 설명하며 혼합 ICD의 추가 이득은 환경에 따라 다름. 전체 예산 및 연속 궤적 미검증, T4 BLOCKED.

T3.2 전체 예산(2026-12-01, 학습 900회, 시드 5): 동결 기반 우위 대부분은 q=0 중립성으로 설명되고, 곱셈 변성의 추가 이득은 동결 혼합형 ID 3/5 환경에서만 작게 나타남(전체 학습 0/5). 보류 조합 실패는 기반 오차가 아니라 학습 범위 밖 q 세기 외삽이며 유계 확대가 아닌 용량 확대로 줄어든다. 원래 J2 FAIL 유지, 권고는 실제 소형 LM 은닉 표현 탐색 실험. T4 BLOCKED. 원시값 `experiments/icd-001/`.

2026-12-01 [RUNTIME-001/T1](../tasks/active/RUNTIME-001.md): Python/SQLite 데이터·맥락 계층 구현(운영자 전용, 실제 LLM 없음). 한국어 검색, 경험 해석 버전, 근거 기반 Self, 수동 Goals, 원문·WorkingContext·발췌 digest, revision/중복/삭제 테스트 9/9 PASS. 구현 범위 및 제한은 [런타임 사용법](../../aram_runtime/README.md). T2 실행 경계 및 모델 연결 준비 미착수. 실제 GPU/학습/능동적 인지 검증 없음.

2026-12-01 [RUNTIME-001/T2](../tasks/active/RUNTIME-001.md): 배타적 read/update/finish, 실제 observation 재진입, 다중/명시 무응답 발화, 제한된 상태 변경 및 원자적 finalize, 선택적 Transformers 어댑터, 프로토콜 SFT 생성기 및 LoRA 진입점 등록. CPU 20/20 PASS, synthetic train 56/validation 28. 실제 Kanana 추론/학습 및 품질 NOT RUN. 다음 T3 기준선/최소 실험. 기존 T1 기록은 당시 상태를 보존한다.

2026-12-01 [감정 동역학 후속 검토](../architecture/EMOTION_DYNAMICS_REVIEW.md): 본질적 인지 인과 구조 방향 기록 및 독립 스칼라 기준선 산술 탐침(PARTIAL). 감정 런타임·ICD 잔차 학습·LLM 결합은 미구현; 기존 작업 상태와 가중치 변경 없음.

2026-12-01 기억–내부 상태 양방향 결합 후보를 [감정 동역학 검토](../architecture/EMOTION_DYNAMICS_REVIEW.md)에 추가 기록. 기존 사실/해석 버전 및 검색 구현을 보존하고 실제 회상 상태 전이·ICD는 미구현. 검증 NOT RUN.

2026-12-01 [통합 인지 동역학 검토](../architecture/COGNITION_DYNAMICS_CONSOLIDATED.md): 50개 보장 요구·원본 16개 유의사항·최신 Claude 반론 4개 문서 교차 추적. 최초/후속 원문 확보, 학습 환경/공유 q 궤적/z 삭제 재생성/기억 회상 비교 방향 보강. 코드·학습·새 기능 검증 NOT RUN; 기존 작업 상태 유지.

2026-12-01 사용자 역할 정정: 런타임 구성 지원은 사용자 역할이나 전체 개발 전담은 아님. GPT가 양쪽 개발·검증을 진행하는 방향으로 통합 문서/추적표/TODO 갱신. 구현 및 기존 작업 상태 변화 없음.

2026-12-01 [RUNTIME-001/T5](../tasks/active/RUNTIME-001.md): V1 상태 동역학 독립 Python 모듈과 직접 CPU 6/6 PASS. 기존 SQLite/통로 통합, 기억 회상, 실제 모델 및 학습 NOT RUN. V1 실제 구현 이후 데이터 정형화→학습→평가 순서 채택.

2026-12-01 [RUNTIME-001/T6](../tasks/active/RUNTIME-001.md): SQLite/기존 통로와 상태·선택적 기억 회상·삭제/재해석 재생 opt-in 기준선 구현. 실제 Store/Runtime CPU 직접 검증 15/15 PASS(신규 9+T5 6); 이전 20개 전체 회귀, TRACE CLI/CI, 실제 LLM/GPU/학습 NOT RUN. T6 PARTIAL, V1 전체 미완료. 기존 승인 게이트 유지.

2026-12-01 RUNTIME-001/T6 flat-v1: 선택적 모델 출력 통역, 내부 v2/SQLite 보존. 최초 구현 [CI](https://github.com/jaksim0sec/projectAram/actions/runs/46578483958) Python 44/44, TRACE CLI·4/4 PASS. 추가 원래 해석 및 Self/Goal/alias 회귀 등록. 후속 검증·실제 tokenizer/LLM/학습 별도. [규격](../architecture/FLAT_PROTOCOL_V1.md).

2026-12-01 최신 코드 `ccd2b3b3aba90ffffabd8262d2fd530580b4b17b`의 [CI 실행 46578637351](https://github.com/jaksim0sec/projectAram/actions/runs/46578637351) 실제 로그 확인: Python 47/47 PASS (기존 35 + flat 12, 0.823s), TRACE CLI 및 Node 4/4 PASS. Self 독립 근거, Goal alias 및 종료, 다중 검색 참조 안정성과 턴 격리, 원래 해석 투영 추가 테스트 모두 통과. 실제 tokenizer/LLM/학습 NOT RUN.

2026-12-01 [V1 자체검증](../architecture/V1_IMPLEMENTATION_AUDIT.md): RUNTIME-001/T6 기존 전체 회귀 및 4개 결함 수정, 코드 869e97cebbd22bf6666476f24944487566c18d92 [CI](https://github.com/jaksim0sec/projectAram/actions/runs/46578972686) Python 51/51 PASS, TRACE CLI/4/4 PASS. 50개 요구 전수 감사 PASS 7/PARTIAL 27/NOT RUN 16. V1 전체 PARTIAL, 실제 모델·학습 NOT RUN. 이전 기록은 당시 상태.

2026-12-01 RUNTIME-001/T6 execution-boundary expansion: semantic observation + independent measurement, pending prediction lifecycle, reviewed other/unknown events, versioned trajectory, correction/reset and provenance-aware category replay, independent toy-world probe. Code be045650 [CI](https://github.com/jaksim0sec/projectAram/actions/runs/46580123098): Python 62/62, TRACE CLI and Node 4/4 PASS. q equals compact/full history in the constructed task; no unique ICD advantage established. Synthetic runtime boundary implemented; V1 overall PARTIAL, model/tokenizer/learning and complete dependent mutation provenance remain. See [task record](../tasks/active/RUNTIME-001.md).

2026-12-01 T7 paired replay pilot CPU 65/65 PASS ([CI](https://github.com/jaksim0sec/projectAram/actions/runs/46581139491)); [curriculum contract](../architecture/dataset-v1/CURRICULUM.md) registered 120 concrete leaf topics, content/review schema, OOD/context/dedup and baseline retention criteria. Candidate design; production allocator/semantic checks and real model NOT RUN.

2026-12-01 T7 knowledge/experience minimal distinction: ec8e91a [CI](https://github.com/jaksim0sec/projectAram/actions/runs/46586461316) Python 69/69, TRACE CLI and Node 4/4 PASS. Existing schema/wire and old journal preserved; new knowledge records excluded from optional affective recall. Fictional-word acquisition/application/correction fixture replayed. Small manually allocated protocol candidate pilot permitted, not bulk data or SFT. Semantic classification, automated production gates and real model NOT RUN.

2026-12-01 [P01 handoff](../architecture/dataset-v1/P01_HANDOFF.md): Claude revised 12 protocol candidates received (55 turns/67 proposed calls), archive integrity and manifest file hashes checked; replay, independent review and model training NOT RUN. GPT responsible for independent state trajectory creation and integration, not author-supplied numeric states. Current next: replay/review and trajectory pipeline. V1 PARTIAL, ICD T4 BLOCKED.

2026-12-02 [P02-R1 candidate intake](../../data/candidates/p02-r1/README.md): 250 repaired-unreviewed protocol candidates, 18 revised sidecars/15 changed plans, exact archive hashes recorded. Binary archive upload PARTIAL; only metadata committed. Actual replay, JSON Schema, independent review, tokenizer/model training NOT RUN. No approved data or changed cognition/ICD gates.

2026-12-02 P02-R1 archive upload PASS: both Git blob hashes match exact original ZIP bytes at 124c940; actual replay/schema/split audit registered, results NOT RUN pending evidence. 0 approved candidates; no training or cognition/ICD gate changes.

2026-12-02 P02-R1 mechanical audit PASS: [actual candidate audit](https://github.com/jaksim0sec/projectAram/actions/runs/46798095963) schema/identity/replay/split 250/250, 1041 replay rows, batch PASS, no group/world/transcript conflicts. [TRACE](https://github.com/jaksim0sec/projectAram/actions/runs/46798096074) Node 4/4 and Python 69/69 PASS. Tested bf7e0a9f1708ef10ccd4f46f3135df7d97d7e2a4. [Evidence](../../data/candidates/p02-r1/README.md). Independent review/claim verification/semantic dedup/OOD/tokenizer/model training NOT RUN; 0 candidates accepted. V1 PARTIAL and ICD T4 BLOCKED unchanged.

2026-12-02 T7: targeted P02 semantic triage PARTIAL and independent trajectory calibration code registered. [Triage](../../data/candidates/p02-r1/SEMANTIC_TRIAGE.md); [calibration](../architecture/dataset-v1/TRAJECTORY_CALIBRATION.md). Runtime replay already PASS for 250/250; no independent acceptance, trajectory execution NOT RUN until CI evidence, no training.

2026-12-02 T7 [independent trajectory calibration](../architecture/dataset-v1/TRAJECTORY_CALIBRATION.md) actual CPU PASS on 074db95245a6b6b7ad92442b054c28ee405fae1d: 8 worlds, 72 observed events, 72 dialogue + 72 observer rows; TRACE Python 73/73, Node 4/4 PASS. Calibration only, not SFT. P02 semantic triage PARTIAL, 0 accepted; real LLM/tokenizer/GPU and independent state-sensitive utility evaluation NOT RUN, ICD T4 BLOCKED.

2026-12-02 T7 [P02-R2 review handoff](../../data/candidates/p02-r1/README.md#p02-r2-review-handoff): four dialogue fixes and one source-evidence update. Local schema, replay and split PASS 250/250, 1,041 actual calls. Produced 250 role-linked call-time packets and 392 claims for independent verification. Independent review, semantic dedup, sealed test and model/tokenizer NOT RUN. Accepted 0/250. V1 PARTIAL, ICD T4 BLOCKED.

2026-12-03 T7 P02-R2 pilot only: owner waived independent judge and fact verification. Exact family/world-law/skeleton cross-split checks found zero matches. Ten unused leaf topics reserved for future sealed test authoring. Semantic near-duplicate analysis, sealed test episodes and actual tokenizer/model baseline remain pending. [Pilot decision](../../data/candidates/p02-r1/README.md#p02-r2-pilot-decision-2026-12-03)

2026-12-06 T7 [P02-R2 export](../../data/candidates/p02-r1/README.md#t7-p02-r2-export-dedupleakage-tokenizer-and-lora-preparation-2026-12-06): actual CI ([run](https://github.com/jaksim0sec/projectAram/actions/runs/47642127773)) replay 250/250, 1,041 rows, 200/50 split preserved, exact/near-dup cross-split leakage 0, reserved holdout topics 0 hits. Training-format JSONL (828/213 rows, deterministic SHA-256 recorded, CI artifact). Kanana-2-3B-instruct tokenizer 1,041/1,041 PASS; LoRA meta dry run only. 0/250 approved; LoRA training, model baseline, sealed test and embedding dedup NOT RUN. ICD T4 BLOCKED.

2026-12-06 T7 [sealed test, semantic dedup, experimental LoRA](../../data/candidates/p02-r1/README.md#t7-sealed-test-semantic-dedup-and-experimental-lora-preparation-2026-12-06) [635c585](https://github.com/jaksim0sec/projectAram/commit/635c585163870c60fae2bdf49188702a855eea09): owner conditionally approved an experimental LoRA (distinct from data approval; rows stay approved=false). 50 sealed holdout episodes / 522 rows (5 × 10 reserved topics, unreviewed, evaluation-only, content not committed, lineage/exact overlap 0). bge-m3 semantic dedup with pre-registered thresholds: 0 cross-split, 0 substantive, 0 deleted, PASS. Gated Colab LoRA notebook prepared; actual GPU baseline/LoRA NOT RUN. ICD J2 FAIL / T4 BLOCKED unchanged.

2026-12-06 T7 [CI source-dump cleanup](../../data/candidates/p02-r1/README.md#t7-ci-source-dump-cleanup-and-sealed-test-exposure-check-2026-12-06): source-bundle log step removed, logs of runs 47643805400/47645959966 deleted (artifacts kept), credential scan 0 hits, sealed test content absent from logs/main (two generic quoted closings redacted; history not rewritten). No GPU reachable from the box; Colab run pending owner.

2026-12-07 T7 [Colab persistence repair](../tasks/active/RUNTIME-001.md): owner-reported 72/104-step T4 interruption, no surviving result files. Full Trainer checkpoint every five steps, checksum verification/fallback, run identity, staged evaluation and private Drive notebook registered. CPU tests registered; real GPU resume/training/final evaluation NOT RUN; no formal approval or quality claim.

2026-12-08 T7 [checkpoint-loss audit](../../data/candidates/p02-r1/T7_CHECKPOINT_AUDIT.md): 첫 실행 유실 원인 확정(635c585 `save_strategy="no"`, VM 로컬 출력, 재개 불가). bc8d15b 결함 4건(영속 출력·체크포인트 정책 미검사, 전부 손상 시 무음 0스텝 재학습, 재개 후 train_loss 과소) 수정, CPU 결함 주입 23/23 PASS(bc8d15b 5/23). 라이브 run은 bc8d15b로 계속; 실제 Colab/Drive 동작 미확인.

2026-12-08 RUNTIME-001 [protocol_sft persistence](../tasks/active/RUNTIME-001.md#protocol_sftpy-persistence-guards-and-fault-injection-2026-12-08): `aram_runtime/protocol_sft.py`의 `save_strategy="no"`를 주기 체크포인트(5스텝, 봉인, 2개 유지)로 바꾸고 영속 출력·체크포인트 정책 검사, 손상본 격리, 무음 재시작 거절, partial train_loss 표시를 넣었다. 로컬 결함 주입 23/23 PASS. 수정 전 코드는 12스텝 뒤 SIGKILL 후 처음부터 재학습. 라이브 T7 파일은 변경 없음.


2026-12-09 owner direction: [cognitive continuity charter](../architecture/COGNITIVE_CONTINUITY_CHARTER.md) adopted as governing research direction; legacy RUNTIME-001 and ICD-001 development held, no implementation or measured model changes. Baseline `832098f7dbf780600099a889293daa4710418634` preserved. CPU/GPU live process status not verified. New design route [CHAIN-001](../tasks/active/CHAIN-001.md).

2026-12-09 [CHAIN-001/T1](../tasks/active/CHAIN-001.md): owner authorized isolated score-free [aram_chain](../../aram_chain/__init__.py). Implemented local SQLite journal/frontier and versioned meaning/self records, title-first keyword search, runtime-offered short refs, full-read-before-revision, natural Korean input, ordered actual receipts, local outbox and bounded run/park/finish/restart. CPU scripted integration: 20 new tests, 103 total PASS at 4b24c49 (CI [48290009823](https://github.com/jaksim0sec/projectAram/actions/runs/48290009823)); actual tokenizer/model quality NOT RUN. Separate database, legacy code/assets untouched. No scalar, training, external provider or deployment. See [executable contract §9](../architecture/ARAM_V2_INTERACTION_MODEL.md#9-owner-approved-t1-executable-contract--2026-12-09) for limits.

2026-12-09 [CHAIN-001/T1 §11](../architecture/ARAM_V2_INTERACTION_MODEL.md#11-owner-approved-first-person-runtime-and-model-boundary): implemented revised first-person identity ("나는 아람이다."), complete numbered self document adjacent to exact conclude, dictionary/later, normalized Korean search, explicit immutable prepare/submit, local Kanana adapter and CLI. CPU integration 112/112 PASS (29 T1) at 1f39bdb984125157b29cb4fb0ff0ff1d2eddccf8, [CI 48298420300](https://github.com/jaksim0sec/projectAram/actions/runs/48298420300). Actual Kanana tokenizer/weights and cognitive quality NOT RUN. Existing V1 code/data/weights preserved; no training, scalar or external deployment.


2026-12-09 [CHAIN-001/T1](../tasks/active/CHAIN-001.md): owner-authorized opt-in H/V prior-context tendency integrated with the existing V2 SQLite journal, actual prepared input/commit path, observed-evidence admission, separate attributed feedback, and no new model-facing command. [Implementation](../../aram_chain/README.md) at f252260829dd1398dfa493837cf76ef32ee6b6e4, [CI 48329099021](https://github.com/jaksim0sec/projectAram/actions/runs/48329099021) 128/128 Python PASS. H-only actual anchor inclusion and V-only actual outcome order confirmed in matched scripted snapshots; reversal, repeated-evidence exclusion and active deletion tested. Default score-free path preserved, m=0. Actual Kanana, automatic semantic appraisal, learned reinforcement, alternative curves/conditioning, full LC01–LC15 replay NOT RUN. T1 PARTIAL, legacy holds unchanged.

2026-12-10 CHAIN-001/T1: integrated result-informed reviewed appraisal at actual next interpretation, reviewed default/explicit historical trusted control, optional measured active generation-time coordinate. [Acceptance §9](../architecture/ARAM_V2_LEARNING_CONTEXT_ACCEPTANCE.md#9-re-execution-after-the-three-lc14-root-corrections-2026-12-10), verified 9ba608aa2740b37bb1fc12d7a09c868d10573269 [CI 48343231264](https://github.com/jaksim0sec/projectAram/actions/runs/48343231264): 132/132 Python, 45/47 diagnostic checks, two old-control failures retained. General evaluator, longer delay, actual model/tokenizer, normal generation and learned effects NOT RUN; active scale uncalibrated. T1 PARTIAL, legacy holds unchanged.

2026-12-10 CHAIN-001/T1: longer-delay appraisal requires actual full historical reread and latest interpretation; explicit local source-bound proposal, independent reviewed admission; historical choice read preserves actual original alternatives. [Acceptance §10](../architecture/ARAM_V2_LEARNING_CONTEXT_ACCEPTANCE.md#10-source-bound-proposal-and-longer-delay-replay-2026-12-10), 300b39bd945dbb04e11dd08dd3f33f5122aa443c [CI 48345043892](https://github.com/jaksim0sec/projectAram/actions/runs/48345043892): 134/134 Python, 51/53 oracles, 99 events, two old-control failures. General semantic calibration, compatible local model/tokenizer and actual learned behavior NOT RUN. T1 PARTIAL; legacy holds unchanged.


2026-12-10 — [CHAIN-001/T1](../tasks/active/CHAIN-001.md): bounded Phase P optional lexical experience projection, sealed input plan, source-version exposure and token budget preflight implemented and structurally verified in isolated V2 (see task evidence at 0decd89, 148/148 Python). Default off; uncalibrated diagnostic threshold only, no actual Kanana, training, encoder, durable index or legacy migration. Historical implementation and hold remain preserved.


2026-12-10 — CHAIN-001/T1 runtime-first continuation: operator-controlled exact source delivery for matched probes, non-destructive withdrawal of active material offers, and per-field concept citation provenance implemented; structural verification passed (152/152, see CHAIN-001 evidence). No actual model, training, persistent index or default behavior change.


2026-12-10 — CHAIN-001/T1: final bounded runtime and delivery verification 153/153 Python at b963f09; 16/16 matched delivery arms, actual historical self-choice fixture, two uncalibrated lexical hard-negative selections. See task and replay for evidence. Default off; no actual model or semantic validation.


- V2 temperament pilot: operator-selected sign-specific rate multipliers .25–4, neutral default, per-event frozen rate. Real Chain natural-text fixture replay 4 profiles/12 reviewed appraisals, CI 48429337318 156/156. [Measured record](../../aram_chain/diagnostics/temperament-replay.json). Actual model and automatic personality learning NOT RUN; legacy holds unchanged.


2026-12-10 [CHAIN-002/T2](../tasks/archive/CHAIN-002.md): integrated bounded same-model forward-only appraisal, separate opt-in model-scored admission and exact snapshots/attempt journal, combined normalized lexical RRF/H/V retrieval, durable validation harness and independent review gates. Final product revision 83d1cc108d5ce2c3fc57924655301d67b38e627d, [CI 48442823537](https://github.com/jaksim0sec/projectAram/actions/runs/48442823537): Python 178/178 (156 original +22 new), TRACE 4/4. CPU scripted/tensor fixtures establish structural execution, not actual Kanana quality. Numeric adverse stress: zero-error parity, worst H MAE 1.4143 and sign disagreement .95 across 1,200 synthetic controls. Default score-free behavior unchanged; no calibrated real model or actual model-scored profile verified, no training. T3 real checkpoint/tokenizer, causal behavior and semantic acceptance NOT RUN. [Final contract](../architecture/ARAM_V2_RUNTIME_FINALIZATION.md).

2026-12-10 [CHAIN-002/T3](../tasks/archive/CHAIN-002.md): candidate 30 gold/16 retrieval fixtures registered and directly replayed; 181/181 CPU tests at 8fda8b8 ([CI 48444837125](https://github.com/jaksim0sec/projectAram/actions/runs/48444837125)). Actual gold input changes 2/30 at min=1, 0/30 at candidate min=24; fixed-cue second call 16/30 and 2/30. Mandatory input parity 30/30; H continuous at event, lexical gate limits coverage. Artificial counter/scripted outputs only; candidate threshold not calibrated. T3 PARTIAL, actual model/semantic/independent review and hardware NOT RUN, no product/training change or handoff waiver.


2026-12-10 [CHAIN-002/T3](../tasks/archive/CHAIN-002.md): opt-in episode recall integrated in existing Chain using committed decision/result/interpretation records and sealed optional input, separate scripted relevance/conditional response emitter. First integrated CI [48447196443](https://github.com/jaksim0sec/projectAram/actions/runs/48447196443): 3/3 structural scenarios and 184/184 Python PASS; strengthened process-restart/mandatory parity/legacy calibration tests at 5ac0b61 [CI 48447496940](https://github.com/jaksim0sec/projectAram/actions/runs/48447496940) pending observation. Original defaults and H/V profile retained; episode profile is measurement-only, no H/V weighting of episode rank, no dense index or calibrated actual model. T3 remains PARTIAL, actual model/semantic gates NOT RUN, no training.


2026-12-10 [CHAIN-002/T3](../tasks/archive/CHAIN-002.md): final episode/HV integration and matching automatic q appraisal path implemented; identical-history automatic q counterfactual produced the expected actual selected-input crossover (negative at elapsed call 1, positive at call 2, neutral unchanged) and conditional emitter changes with mandatory parity. Product and test revision `903a6d6e5de37c0ec9dc834b60509e00c649d548`, [CI 48450318326](https://github.com/jaksim0sec/projectAram/actions/runs/48450318326), job 148824559471: Python 187/187 (25.282 s), TRACE CLI PASS (5 task records, 37 documents), Node 4/4. Runtime COMPLETE for owner-revised structural scope. Existing H/V formulas, default/legacy paths, failure/abstention and prior evidence retained. Actual trained V2 semantic behavior, tokenizer/device cost and real calibration NOT RUN; next separate data design authorization, then training and learned-model evaluation. No model weights/data changed.

2026-12-10 — Owner registered [Subject and Expression Dictionary v1.0](../training/ARAM_V2_DICTIONARY_V1.md), 1,950 subject seeds and 512 editorial expression forms; exact archive and principal file hashes recorded, local ZIP integrity PASS. Repository binary intake PARTIAL (archive not uploaded); semantic audit, raw source replay, corpus generation, model training and CI NOT RUN for this registration. Existing V2 authoring rules, runtime and training authorization boundaries unchanged.

2026-12-10 — [TRAIN-001](../tasks/active/TRAIN-001.md) registered: dedicated Aram V2 experiment 1 runtime-compatible trainer, provisional reviewed-export consumer schema, pinned Colab notebook, durable checkpoint gates and CPU structural test source added. Existing V1/runtime unchanged. Actual new-trainer fault injection, tokenizer/GPU, corpus and training NOT RUN; no model weights changed.

2026-12-10 — [TRAIN-001/T1](../tasks/active/TRAIN-001.md): actual tiny-model CPU shared-fit recovery 8/8 PASS at 6f2f26f ([CI 48476574595](https://github.com/jaksim0sec/projectAram/actions/runs/48476574595)); prior 7/8 failure retained, final-seal retention correction verified, no weight/eval mismatch against uninterrupted 20-step baseline. Python 191/191 and TRACE/Node PASS. Raw artifact hashes and report verified. CPU recovery scope complete; independent receipt approval, actual reviewed export, tokenizer, Colab/GPU and learned-model evaluation pending; no production weights/data changed.

2026-12-10 — [TRAIN-001/T2](../tasks/active/TRAIN-001.md): production contract v1 design and machine-readable source/replay/review fields and coverage registry frozen. Four structural contract tests passed in initial CI 48477811743 (195/195 Python); corrected full-message relevance fixture CI 48477865514 also PASS, 195/195 Python (18.573 s). Actual production validator/export orchestration, semantic review, dictionary intake, real tokenizer, corpus and GPU NOT RUN; trainer/runtime unchanged. T2 PARTIAL.

2026-12-10 — TRAIN-001/T2 local production mechanics implemented and verified: 7/7 new integration tests, 202/202 total Python at 241d65a ([CI 48479088338](https://github.com/jaksim0sec/projectAram/actions/runs/48479088338)). Actual Chain replay, linked snapshot, review negatives, 24 consumer-compatible non-training fixture rows, SIGKILL recovery at replay/export, corruption fail-closed. Fixture manifest explicitly blocked; real corpus/tokenizer/dictionary, independent review and GPU NOT RUN. Existing runtime/trainer unchanged. T2 PARTIAL.

2026-12-10 — TRAIN-001/T2 actual pinned Kanana tokenizer local fixture replay/export/consumer preflight PASS, 24 rows ([CI 48480472828](https://github.com/jaksim0sec/projectAram/actions/runs/48480472828)); dictionary original recovered and exact SHA/15 internal hashes verified. CPU global index memory measured 8.5/97.11 MiB increments at 12k/120k synthetic rows. Independent production approval, dictionary ingestion, disk-backed index and real semantic pilot remain pending. Existing runtime/trainer/weights unchanged. No corpus or GPU.

2026-12-10 — TRAIN-001/T2: dictionary original intake/reference gate, Ed25519 external trust/author/review/audit/release, exact SQLite consumer indices implemented. Actual dictionary module/ZIP PASS; 207/207 regression CI 48489594479, 24-row signed actual tokenizer fixture PASS CI 48489389549, new trainer CPU recovery 8/8 PASS CI 48488652568 (artifact verified). Index additional RSS 97.11 -> 4.96 MiB at 120k synthetic identities; no real corpus/GPU. Colab pins exact tested new trainer. Final follow-up CI pending; real trust/semantic approval/pilot not run. T2 PARTIAL.


2026-12-10 [PSM-001/T1](../tasks/active/PSM-001.md): opt-in typed personal-state events, deterministic bounded Korean projection, atomic Chain connection and CLI/test fixtures registered; CI and target model efficacy NOT RUN at registration. Existing profiles unchanged; training interface T2 pending.

2026-12-10 PSM-001/T1 initial revision `8dc8db20271c9ff8a4010c366a19dc7cad737e0d`: [CI 48495533074](https://github.com/jaksim0sec/projectAram/actions/runs/48495533074) Python 216/216 and TRACE PASS. T2 adds explicitly fixture-only source profile to actual production replay/review/encoder/export; final CI and pinned tokenizer pending. No production release or model training.

2026-12-10 PSM-001 integrated code `d4812e51da176743095ea1216f6149b158667068`: 220/220 regression and TRACE PASS (48502592022); pinned tokenizer 87/87 fixture rows PASS (48502592236). No learned-model behavior evidence; production PSM not enabled. Recovery gate: CI 48502592105 completed with conclusion success; exact receipt artifact validation remains pending.

2026-12-10 PSM-001: recovery CI 48502592105 8/8 PASS (CPU tiny-model fixture), both readiness/recovery archive hashes and CRC verified locally. Actual PSM model behavior and production profile promotion pending; no GPU training.

PSM-001/T2 research runtime: sealed adapter loading and same-history projection ablation added. See [research handoff](../architecture/V2_RESEARCH_BOUNDARY.md) for exact boundaries, commands and open target-model gates.

TRAIN-001/T2: [first pilot and authoring procedure](../training/ARAM_V2_FIRST_PILOT.md). Signed slot/route review, causal replay and split inventory implemented. Ten public training-side drafts (two families, 20 calls, 11 supervised candidate outputs) passed actual tokenizer replay at 3833c9d, readiness 48557312031 and regression 48557311840. A necessary-condition error was found on editorial inspection despite structural success and corrected. Actual independent review, signed admission and model learning remain open.


2026-12-11 — TRAIN-001/T2: actual ticket audit of ten public commissioning drafts and separate five-history PSM fixture family completed at `6fd73f8`. [Readiness CI 48588036531](https://github.com/jaksim0sec/projectAram/actions/runs/48588036531) and [regression 48588036564](https://github.com/jaksim0sec/projectAram/actions/runs/48588036564) PASS. Corrected hidden-future-title leakage and title-topic confound; downloaded artifact digest/CRC verified. Original ten and new five remain public unapproved previews, 40 total calls, 31 supervised candidate outputs; no production data, independent semantic admission, target model inference or GPU training. See [TRAIN-001](../tasks/active/TRAIN-001.md) for audit and next gates.

2026-12-11 — TRAIN-001/T2: `d6ba505` amended ten narrow candidates and three new compositions; five prior PSM fixtures retained. [Readiness 48589921411](https://github.com/jaksim0sec/projectAram/actions/runs/48589921411) and [regression 48589921560](https://github.com/jaksim0sec/projectAram/actions/runs/48589921560) PASS, 227/227 tests. Current 18 public trajectories / 52 calls / 43 supervised outputs; artifact verified and exact tickets reviewed. Prior originals preserved. [Matched PSM study](../training/ARAM_V2_PSM_STUDY.md) preparation and synthetic tests PASS; real Kanana inference and independent signed acceptance NOT RUN. All fixtures remain excluded from production/training. [Task evidence and candidate-specific semantic limits](../tasks/active/TRAIN-001.md).

2026-12-11 — TRAIN-001/T2: owner-requested natural Korean voice correction to all 52 calls at `c176ac33`. Actual pinned-tokenizer replay PASS (48596082557), exact prior source bytes and all 18 prior hash links verified; events, policy, command ordering and expected receipts preserved. Owner naturalness judgment and independent semantic approval remain pending. See [TRAIN-001](../tasks/active/TRAIN-001.md). No production/training.

2026-12-11 — [RESEARCH-001/T3](../tasks/archive/RESEARCH-001.md): research-only selection complete, [T3 synthesis](../research/neural-self-state/T3_SELECTION.md). Exact typed PSM + current conclude reference/fallback; conditional function-vector procedure probe after text rescue. 56 reference / up to 84 total calls, 90 GPU-min prospective cap; not measurements. No model inference, training, architecture adoption, runtime or production change. Actual semantic/hardware/calibration gates NOT RUN and separate owner authorization required.

2026-12-11 — [RESEARCH-002/T1](../tasks/active/RESEARCH-002.md): Colab cold-process R-A preparation and prospective durable/review gates registered; CPU/TRACE CI pending observation. Actual inference and training NOT RUN, production unchanged. [Run contract](../research/neural-self-state/COLAB_SCREEN.md).

2026-12-11 — [RESEARCH-002/T1](../tasks/active/RESEARCH-002.md) refined cold-process driver CPU/TRACE regression PASS at `d1d59685c3ead178f1fa7267117421ff2e547a85` ([CI 48692494600](https://github.com/jaksim0sec/projectAram/actions/runs/48692494600)); notebook source pinned. Actual target run blocked by independently frozen/approved private study and immediate revision receipt vs isolated-prompt design confound. No runtime/training/model changes or actual inference.

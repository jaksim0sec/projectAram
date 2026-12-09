# RUNTIME-001 · 최소 인지 런타임

- 목표: 데이터 계층과 맥락 계약을 CPU 환경에서 작동하게 하고 실제 모델 연결/대조 실험으로 이어간다.
- 기준: main / ca1875b9fa0eaa2a0a8d1d6f601388ce8d10e68a.
- 구현 상태: PROTOTYPED (T1 데이터 및 T2 통로·학습 진입점).
- 검증 상태: T1/T2 CPU V2/V3 제한 범위 PASS (20개 Python 테스트); 실제 모델 및 GPU 학습 NOT RUN.
- 사용자 승인 범위: 2026-12-01 T1 구현 및 통로/비1:1 발화/프로토콜 파인튜닝 보강 구현 요청. 실제 GPU 학습 및 ICD 결합 완료를 뜻하지 않는다.
- 계약: [데이터·인지 런타임](../../architecture/DATA_COGNITION_RUNTIME_V0_1.md), [Claude 연구 검토](../../architecture/CLAUDE_RESEARCH_01_REVIEW.md), [검증 정책](../../validation/VALIDATION_POLICY.md).
- 범위: aram_runtime/, tests/test_runtime.py, tests/test_protocol.py, 작업 문서 및 저장소의 로컬 DB 무시 규칙. ICD-001의 코드·가중치·노트북·공리·T4 차단 상태 보존.
- 다음 주소: RUNTIME-001/T3 (Kanana 실제 로드/토큰/비용 기준선, 프로토콜 및 쌍둥이 축소 실험).

## T1 · 로컬 데이터 및 맥락 계층

- 구현: [사용법](../../../aram_runtime/README.md), [SQLite 저장소](../../../aram_runtime/store.py), [맥락 구성 및 테스트 어댑터](../../../aram_runtime/context.py), [테스트](../../../tests/test_runtime.py).
- 표준 라이브러리 Python + SQLite. 초기 스키마 version 1, 외래 키, 트랜잭션, 고유 ID, revision 비교, idempotency receipt; 지원되지 않는 schema version 거절. 초기 스키마 외 실제 migration은 향후 버전 추가 때 검증.
- 세션의 원문과 WorkingContext 분리, 단일 사용자 프로필의 장기 경험/자기 상태 공유. 한국어 trigram FTS5와 짧은 검색/미지원 환경용 literal substring fallback. 후보/상세 구분, 해석 버전 및 근거 원문 연결.
- Self 변화는 초기 실험 정책으로 독립된 두 세션의 서로 다른 경험 ID 및 필드/version 제한을 요구한다. 연기/실제 인지에 대한 증명이나 최종 U는 아님. Goal은 실행되지 않는 제한된 메모, 제목 literal 관련성이 있을 때만 맥락에 포함.
- ContextBundle은 현재 USER 원문과 명시 WorkingContext를 보존하고 최신 원문 및 이전 원문의 제한된 발췌 digest를 예산에 맞게 구성. 필수 데이터가 넘으면 명시적 실패. Digest는 매회 원문에서 결정적으로 재구성하여 삭제 시 별도 stale summary를 남기지 않음. ScriptedAdapter는 UTF-8 바이트 예산의 테스트 fixture이며 실제 tokenizer/LLM은 아님.
- 삭제: memory 삭제와 session 삭제를 별도 운영자 API로 제공, 직접 근거를 참조한 Self/목표/receipt를 보수적으로 무효화. 과거 반환본 및 백업/포렌식 삭제는 범위 밖. 실제 개인정보 사용 금지. 일반 쓰기 API는 운영자/테스트 전용이며 모델 호출에 직접 노출 금지.

| 요구 | 검증 및 결과 |
| --- | --- |
| 경험 저장/후보/상세, 한국어 FTS, 재해석 | PASS: test_search_detail_reinterpret |
| stale/중복/atomic rollback, Core 수정 불가 | PASS: test_idempotency_stale_atomic |
| 50턴/요구 정정/재시작/digest/원문 재조회 | PASS: test_context_50_turns_correction_restart |
| 세션 격리/긴 입력 overflow/어댑터 | PASS: test_session_isolation_budget_and_script |
| 독립 근거 Self 및 세션 삭제 | PASS: test_self_independent_evidence_and_delete |
| 개별 경험 삭제, 원문 보존, replay 무효화 | PASS: test_delete_experience_preserves_raw_and_invalidates_receipt |
| 수동 Goal 메모 및 삭제 전파 | PASS: test_goal_notes_and_purge |
| FTS 비활성 fallback | PASS: test_fallback_search |
| 두 DB 연결에서 stale revision 거절 | PASS: test_two_connections_revision |

직접 실행: 로컬 Linux, Python 3.13.5, SQLite 3.46.1, `python -m unittest discover -s tests -p test_runtime.py -v`: 9 tests, 0.242s, OK. 코드/테스트/README의 Git blob SHA를 테스트한 로컬 파일과 대조하여 동일함을 확인했다. TRACE CI 전체 실행은 별도 확인 전 NOT RUN.

### 남은 범위
T1은 최소 기반의 작동 검증이지 상세 설계 전체 구현이 아니다. 자동 맥락 추출 및 정정, 의미 기반 요약/회수, 시각 범위·연관 기억·Goal parked 상태 전이 등 전체 데이터 계약, 보존 정책/백업·복원, 엄격한 모델 출력 검증, token budget, 회기·취소·내부 tick 및 실제 모델 추론은 미구현/미실측. 별도 외부 실행 기능이나 상주 실행은 추가하지 않았다.

## T2 · 선택적 인지 실행 경계 및 모델 연결 준비

구현: [protocol.py](../../../aram_runtime/protocol.py), [loop.py](../../../aram_runtime/loop.py), [model_adapter.py](../../../aram_runtime/model_adapter.py), [protocol_data.py](../../../aram_runtime/protocol_data.py), [protocol_sft.py](../../../aram_runtime/protocol_sft.py), [tests/test_protocol.py](../../../tests/test_protocol.py).

- 사용자 요청에 따라 Ovll식 배타적 read/update/finish 통로와 SFT의 결합을 계약 v2로 채택했다. 조회/변경과 최종 발화 혼합 금지, 실제 observation/receipt가 다음 입력에 들어가며 입력과 발화 개수 분리(일반 1~3, 명시적 무응답 허용 0~3). 자동 백그라운드 실행은 없음.
- Store의 기존 batch 검증을 재사용하고 finish와 독립적 변경·발화를 하나의 SQLite 트랜잭션으로 처리한다. 완료 receipt로 무발화 재실행도 차단한다. 모델 변경은 운영자 opt-in 및 허용 목록/근거/revision 검증을 거친다. 기본 3회/명시 설정 최대 4회, 읽기 반복 및 예산 차단. 취소는 모델이 반환한 미확정 결과의 폐기이며 실행 중 모델 자체 선점은 아직 없다.
- 선택적 Transformers 어댑터와 실제 런타임에서 재생한 합성 프로토콜 SFT 데이터 생성기, completion-only LoRA 학습 진입점을 등록했다. 기존 학습 노트북 및 모델 가중치에는 손대지 않았다.
- CPU 테스트: Python 3.13.5, SQLite 3.46.1, `python -m unittest discover -s tests -p 'test_*.py' -v`: 20 tests / OK(기존 9 + 신규 11, 0.397s). 신규 테스트: 후보→상세→발화, 조기 발화/중복 JSON/NaN/미허용 필드 거절, 세션·후보 범위, 무발화/복수 및 재실행, 변경 receipt와 atomic rollback, 호출·출력·취소·stale·필수 observation 예산, 합성 재현성/분할/계약, completion-only mask 및 절단 금지, 가짜 tokenizer template 계수.
- `python -m aram_runtime.protocol_data /tmp/aram-protocol-data`: train 56, validation 28. `python -m aram_runtime.protocol_sft --help`: 정상. 7개 변경 코드/테스트 blob SHA가 로컬 검증본과 동일. 실제 토크나이저/GPU/LoRA 학습/의미적 route 평가 NOT RUN. seed는 검증된 구조의 최소 예제이고 실용적 훈련 데이터 품질은 미확인. TRACE CI 결과 별도 확인 필요.
- T2 완료 범위: CPU 통로 및 학습 진입점 프로토타입. 실제 모델 추론·학습 검증은 T3에서 비용 기준선부터 진행한다. 모델이 조회가 필요한데 finish를 잘못 고르는 오류는 아직 보장할 수 없다. 내부 tick/스케줄러 미구현, 자동화하지 않는다. 기본 opt-in 상태 업데이트는 실험용이며 운영자 정지/권한 불변.

## T3 · 경험에 따른 변화의 최소 실험

미착수. 실제 모델의 프로토콜 준수/조회 판단 기준선과 토큰·GPU 비용부터 측정한다. 이후 최소 LoRA 전후 비교 및 Claude의 쌍둥이 실험 축소판과 강한 대조군을 사용한다. 기능적 상태 변화와 의식의 존재를 구분한다.

## T4 · 실측 기반 개선

미착수. 대화/구조화 출력/기억 형성의 실패 원인에 따라 필요한 변경만 수행한다.

## V1 실행 우선순위 (사용자 2026-12-01 방향)

장기 논의를 반복하지 않고 V1 실행 아키텍처 → 실제 입출력/상태 궤적 기반 학습 데이터 정형화 → 최소 학습 → 비교·통합 평가 → V2 개선으로 진행한다. 기존 [50개 요구](../../architecture/COGNITION_DYNAMICS_CONSOLIDATED.md)는 보존한다. 미검증 후보를 최종 계약으로 승격하지 않는다. T3/T4 의미 및 ICD-001/T4 BLOCKED, J2 FAIL을 보존하며 독립 런타임 결과는 새 T5로 기록한다. GPT가 양쪽 개발을 맡고 사용자는 구성 협의/지원. V1은 구현 가능한 기준선이며 전체 인지 효과 및 학습 성공은 별도 검증한다.

### T5 · V1 상태 동역학의 독립 CPU 기준선

PROTOTYPED / 직접 독립 CPU 6/6 PASS. [dynamics.py](../../../aram_runtime/dynamics.py), [test_dynamics.py](../../../tests/test_dynamics.py). 운영자 제공 합성 Observation, 명시적 Drive 설정, 상태 d/q, 빠른 e/느린 mood, 측정된 결과/예상/예측 오차, 희소 주변·관측 조합 기대, 동일 이벤트 재시도 중복 억제/충돌 거절, 선언된 원천 의존 삭제 및 남은 이벤트 재생. 실제 세계 관찰로부터 fulfillment/progress 추정하는 부분은 아직 없음; 모델이 감정 수치를 쓰지 않음. 감정 라벨 없음. τ_fast=3, τ_slow=20, 기대 수축 4, 0.5 혼합은 초기 임시 설정. 기대 갱신은 관측 누적 평균을 쓰는 기준선으로 기존 EMA 후보를 폐기하지 않음. 희소 기대는 count/sum만, 분산/시간 가중/예약 기대는 미구현.

검증: 독립 Linux Python namespace-package fixture에서 `python -m unittest discover -s tests -p test_dynamics.py -v` 6 tests / OK (0.018s); 기존 aram_runtime/store/protocol와 함께 실행한 통합 검증은 NOT RUN. 테스트: 초기 중립·idle/충족, 기대에 따른 실패 차이 및 빠른/느린 역전, 희소 키, 중복·비유한 입력 검증, 선언된 의존의 전이적 삭제/replay, 1000개 합성 이벤트 boundedness. 테스트한 Git blob SHA: source c58dc93afa5f81645e10645af781b20eec59b390, tests f10b73cf35e98cefcf57f59f612b623eba1b74cd. 실제 인지 변화, SQLite 지속성, 전체 사용자 삭제, 학습·GPU 미검증. 삭제 재생은 남은 합성 이벤트 단위 시간 기준; 실제 경과 시간·누락 원천 및 중복 raw source 처리 정책 필요. 메모리 내 운영자용 참조 엔진이며 production 개인 기록 사용 금지.

### T6 · V1 런타임 통합 (진행 중)

전체 목표: 독립 상태 엔진을 SQLite/기존 read-update-finish 흐름과 연결할 명시적 observation/state/trajectory 계약 확정, 회상 활성화와 상태 전이 및 관련 기억 선택의 양방향 경로 구현, 삭제/정정의 원천 및 모든 파생 상태 재생/초기화, 실제 모델 전 상태 확정·재진입 중복 방지, 기존 20개 테스트 회귀. pending prediction, 사건 unknown/승격 후보, provenance/원자성 및 지속성 구현 범위를 검증하고 미완료는 명시. 자동 상주/외부 접근 없음. 기존 T3 실제 모델/비용 기준선은 별도 유지.

#### 2026-12-01 통합 기준선 구현·직접 검증

PROTOTYPED / 해당 코드·직접 검증 PASS / 전체 T6 PARTIAL. [cognition.py](../../../aram_runtime/cognition.py), [dynamics.py](../../../aram_runtime/dynamics.py), [loop.py](../../../aram_runtime/loop.py), [test_cognition.py](../../../tests/test_cognition.py).

- 기존 Store/Runtime에 명시적 `cognition=CognitionV1(store, drives)` opt-in. 운영자 합성 관찰을 현재 사건 ID에 결합, SQLite journal 순서대로 재생해 q/e/mood/기대 상태를 복원. 동일 관찰 재시도 중복 억제, 충돌 거절, DB 설정 일치 검증. 일반 Runtime에는 변화된 상태 투영을 강제하지 않음.
- 선택적 회상은 기존 의미 후보 검색 결과를 현재 상태에 따른 유계 점수로 재정렬한다. 실제 모델 입력에 선택된 경험을 넣기 직전에 activation을 저장하며 한 사건당 한 번만 허용. 최근 두 관찰의 동일 기억 회상은 제한. 일반 명시적 검색은 회상 전이와 분리. 입력 예산에 회상이 맞지 않으면 선택적 회상 생략.
- 기억의 원래 관찰에서 계산한 contribution을 회상으로 빠른 상태에 반영(임시 계수 0.25); 새로운 시간 경과/기대 갱신/본능 충족으로 중복 처리하지 않음. 당시 총 기분을 기억 전하로 복사하지 않음. 느린 기분은 후속 시간 관찰에서 반영. 상태→기억 선택→내용 투영/빠른 상태 갱신 경로 연결. 학습 가능한 은닉 결합이나 의미적 효과 검증은 아님.
- 삭제·정정 시 SQLite 트리거로 영향받은 회상과 그 이후 회상 선택을 보수적으로 폐기하고 남은 독립 관찰로 상태 재생. 경험 삭제 시 원래 원문 관찰은 기존 Store 의미대로 보존되며 세션 purge는 원천을 삭제. 이 범위에서는 원천 제거 재생과 참조 엔진 상태 일치 확인. 실제 개인 정보, 모델 생성 파생 상태/가중치, 전체 삭제권 보장은 범위 밖. V1 opt-in 경로에서 모델 쓰기는 명시적으로 제한하며 일반 런타임의 기존 기능은 유지.

직접 로컬 Linux Python/SQLite 실행: `python -m unittest discover -s tests -p 'test_*.py' -v` (로컬에 복원한 T5/T6 관련 테스트 15개): 15/15 PASS. 신규 9개: 실제 Store/Runtime에 상태·기억 투영, 편향 점수 및 명시 검색 분리, 재시도·충돌, cooldown/관련성, 예산에 따른 회상 생략, 삭제 후 재생, 원천 purge 및 DB 재열기, 재해석/모델 쓰기 경계, 기본 Runtime/잘못된 원천. 기존 T5 6개 통과. 검증한 4개 변경 Python blob SHA: dynamics 0df198c9fd5ce32ac649eec3c4bd4f8f05e132c9; cognition b4ffcae6d1bd9221e4af1ac7f9142b6ab6a0ffd7; loop 24118e544ebba6be8d53ebab5da2f25c6c33ea66; test_cognition bae2b37bad62625eedaa6cf8b251fc221f26f252. 원격 tree에서 동일 blob을 대조함. 이전 T1/T2 20개 전체 회귀, TRACE CLI/CI, 실제 tokenizer/LLM/GPU/학습 NOT RUN. 따라서 전체 V1 종료나 인지 인과성 검증으로 해석하지 않는다.

다음: 기존 20개 전체 회귀와 50개 요구사항 대비 실제 구현 경계 확인, 관찰/결과의 자동 의미 연결, pending prediction·기타 사건 승격 및 데이터 궤적/삭제 의존의 남은 범위를 확정하고 보강. 운영자 합성 관찰, 고정 계수, 어휘 후보 검색, 언어 상태 힌트는 검증용 기준선이다. 기존 T3/T4 승인·차단 상태 보존.

### V1 이후 데이터·학습

실제 V1 계약의 관찰/사건/상태/회상/선택/결과를 구조화한다. 표현 SFT, protocol SFT, 독립 과업 및 모델 의미 어댑터 학습을 분리. 데이터 구조 정형화 후 독립 세계·정보 이득 목표와 q의 실제 도달 궤적을 검증, 모델/학습 승인 후 진행. 기존 ICD-001/T4 차단 및 실제 GPU NOT RUN 유지. 단순 연결 진단은 학습 완료나 인지 검증이 아니다.

### T6 보강 · flat-v1 통역 계층

PROTOTYPED / CPU 테스트 등록, CI 확인 전 NOT RUN. [설계 및 자체 공격](../../architecture/FLAT_PROTOCOL_V1.md). FlatTransformersAdapter 명시 선택, 참조/원문 근거/버전/권한/원문 출력 예산 검증. 기존 내부 v2/SQLite 및 인지 read-only 보존. 실제 모델·학습 미검증, paired 데이터 정형화 후속. TRACE CI에 Python 회귀 추가.


최초 구현 `3f19ea4be5b93d6aac394abeb0054152e38c2fb5`: [GitHub Actions 46578483958](https://github.com/jaksim0sec/projectAram/actions/runs/46578483958) 실제 로그 확인. Python 전체 44/44 PASS (기존 35 + flat 9), TRACE CLI 및 Node 4/4 PASS. 이후 회상에서 원래 해석을 누락하지 않도록 투영에 추가하고 Self 독립 근거/Goal alias/다중 검색 alias·턴 격리의 3개 신규 회귀를 등록한다. 이 추가 변경의 CI는 별도 확인 전 NOT RUN. 실제 모델·토크나이저·flat SFT는 NOT RUN.

최신 코드 `ccd2b3b3aba90ffffabd8262d2fd530580b4b17b`의 [CI 실행 46578637351](https://github.com/jaksim0sec/projectAram/actions/runs/46578637351) 실제 로그 확인: Python 47/47 PASS (기존 35 + flat 12, 0.823s), TRACE CLI 및 Node 4/4 PASS. Self 독립 근거, Goal alias 및 종료, 다중 검색 참조 안정성과 턴 격리, 원래 해석 투영 추가 테스트 모두 통과. 실제 tokenizer/LLM/학습 NOT RUN.

### T6 자체검증 (2026-12-01)

[50개 항목 구현 감사](../../architecture/V1_IMPLEMENTATION_AUDIT.md): PASS 7, PARTIAL 27, NOT RUN 16. 최신 기준 전체 47/47 PASS. 2개 재현 결함 및 2개 추가 일관성 결함 수정; 수정 코드 869e97cebbd22bf6666476f24944487566c18d92 [CI 46578972686](https://github.com/jaksim0sec/projectAram/actions/runs/46578972686) 실제 로그 Python 51/51, TRACE CLI 및 Node 4/4 PASS. 기존 20개 회귀 해소. V1 전체 PARTIAL 유지, 실제 모델/학습 NOT RUN. 다음 관찰 경계·pending 기대·기타/불명·trajectory version·파생 삭제 정합성. 기존 ICD/T3/T4 게이트 보존.

### T6 execution-boundary implementation and verification (2026-12-01)

Implemented the remaining executable boundary prototypes requested after the 50-item audit, without changing approved model weights or ICD gates.

- [Semantic observations](../../../aram_runtime/observation.py): flat `@observe` proposal, exact source quotation validation, bounded fields, known/other/unknown types; independent Measurement controls state transition, and unknown is not automatically a failure. [Model adapter](../../../aram_runtime/model_adapter.py) provides explicit source-only `observe` with separate token budget; the runtime accepts ObservedTurn. No automatic observer scheduling or model affect writes. A validated quote does not establish semantic correctness, and measurement evidence is operator-supplied.
- [Cognition journal](../../../aram_runtime/cognition.py): persisted pending expectation registration, frozen expected value, target-checked resolution/cancellation and exactly-once protection; pending registration does not update the observed expectation. No due-time scheduler. Other candidates retain evidence IDs and session counts; five events/three sessions are initial minimums, with operator review and held-out evidence attestation. This is not automatic semantic validation or proof of predictive gain.
- Versioned trajectory export contains before/after snapshots, raw input, effective target, policy version, synthetic time unit, revision, predictions, reviews and digest. Explicit correction/reset and conservative source-deletion/review-revocation invalidate derived predictions and recall selections; old reviewed labels are replayed as other unless the original review remains valid. Reapproval cannot resurrect the previous classification. Policy affect-v1.3 explicitly migrates earlier synthetic config; v1.2 dependent approvals/predictions/recalls are discarded. Existing external trajectory exports are not automatically revoked.
- [Independent toy-world probe](../../../aram_runtime/world_probe.py): independently sampled two-bit worlds, one already acquired clue, one optional additional clue; actual SQLite/Runtime q before the choice, independent utility equal to log-loss reduction minus cost. Seed 41, 64 trials, cost 0.1: no-history 0.2032518915; shuffled q 0.2682344397; q 0.5931471806; compact history summary 0.5931471806; full-history oracle 0.5931471806; stop 0.0. q is intentionally a history compression in this constructed setting and does not encode hidden bit values. No unique q advantage over a sufficient history summary, trained model, causal semantic cognition, or held-out generalization established.

Verification on exact code [be045650](https://github.com/jaksim0sec/projectAram/commit/be045650a06e8ca0a9da06bca63721071bd9d322): [CI 46580123098](https://github.com/jaksim0sec/projectAram/actions/runs/46580123098), job 142412259905, actual logs: Python 62/62 PASS (2.070s), TRACE CLI PASS, Node 4/4 PASS, no failures. Previous increments [66fd29a](https://github.com/jaksim0sec/projectAram/commit/66fd29ab74a60fd81a11491fd1c63259698c109f) 58/58 and [2b91e84](https://github.com/jaksim0sec/projectAram/commit/2b91e84958f607a43c06ef5388e3505dc228cf03) 60/60 PASS. The final suite includes 51 previous tests plus 9 boundary tests and 2 world-probe tests.

**Status:** executable synthetic boundary PROTOTYPED / CPU PASS; overall V1 and RUNTIME-001 remain PARTIAL / in progress. The new adapter path was tested with a scripted model and fake tokenizer, not actual Kanana/GPU. General cognition-mode model mutations remain read-only until full dependent-memory provenance is implemented; broader raw/source/response deletion, independent semantic observation accuracy, actual tokenizer/LLM/LoRA, data split/paired format, persistent z and G/H are not complete. No real personal data or automatic background execution. Next formalize the synthetic runtime trajectory and paired flat/JSON data with strict input-time filtering, then run the real model baseline and approved experiments. Do not use future outcomes or the final predictions table as pre-action input. Preserve ICD-001 J2 FAIL and T4 BLOCKED.

### T7 dataset curriculum (2026-12-01)

Existing replay pilot [CI 46581139491](https://github.com/jaksim0sec/projectAram/actions/runs/46581139491): Python 65/65 and TRACE 4/4 PASS. [Curriculum contract](../../architecture/dataset-v1/CURRICULUM.md) now defines 120 leaf topics, knowledge modes, independent axes, context contrast, duplicate controls, independent review schemas and preservation gates. DESIGNED / candidate, no mass generation or actual model training. Production allocator, semantic dedup, claim verification and measurement provenance still required. V1 PARTIAL; J2 FAIL/T4 BLOCKED unchanged.

### T7 minimal knowledge/experience boundary (2026-12-01)

User requested only a small enhancement. [Code ec8e91a](https://github.com/jaksim0sec/projectAram/commit/ec8e91ac4fec9ede9417a3beb00d1f4ee1201137): existing schema and commands unchanged; reserved knowledge/experience tags normalized, new mixed-tag records rejected; knowledge excluded from new optional affective recall, explicit search/get unaffected. Prior untagged records and committed activations preserved; policy migration affect-v1.4. New [fictional word fixture](../../architecture/dataset-v1/knowledge-example.json) replays acquisition, topic switch, cross-session application, correction, and later retrieval of both source claims. [CI 46586461316](https://github.com/jaksim0sec/projectAram/actions/runs/46586461316), job 142433455509, actual logs: Python 69/69 PASS (1.154s), TRACE CLI PASS, Node 4/4 PASS. Four new tests: explicit knowledge read without affect activation, mixed-tag rejection and experience recall, v1.3 migration preservation, new-word replay. No semantic truth certification or automatic knowledge supersession. New records can be mislabeled by model; no actual model inference tested.

Readiness: a manually allocated small protocol-mode candidate pilot is allowed; all generated rows remain unreviewed and not SFT eligible. Start with 20–30 diverse episodes (5 domains, contrasting contexts, knowledge transfer/correction, short and long turns), manually track source and group assignments, freeze test groups, replay, independently review. This is a calibration subset of the previously proposed 100–300 episode pilot, not a changed production quota. Do not scale, train, upload or generate cognition-mode measurements until missing production gates are implemented and validated. Central quota allocator, semantic dedup, independent claim/measurement evidence, frozen OOD split manifest, actual tokenizer accounting and model baseline are still missing; actual model and GPU NOT RUN. Existing V1 PARTIAL/ICD J2 FAIL/T4 BLOCKED maintained.

### T7 P01 candidate intake and trajectory ownership

[Handoff](../../architecture/dataset-v1/P01_HANDOFF.md): revised Claude 12 candidates, 55 turns, 67 proposed calls, 8 groups; ZIP/manifest file hash PASS, actual replay and independent review NOT RUN. GPT owns independent state trajectory generation and actual runtime-to-training integration; no other author repository access assumed. Scale targets conditional, no SFT or bulk production. See handoff for exact attachment hashes, remaining checks and next actions.

### T7 P02-R1 candidate repair intake (2026-12-02)

[Candidate intake record](../../../data/candidates/p02-r1/README.md): 250 repaired-unreviewed protocol candidates (18 revised, 15 executable plan changes); exact archive hashes and repair summary recorded. ZIP CRC checks PASS; binary upload PARTIAL (archives not yet in Git), actual replay/schema/independent review/model training NOT RUN. Recover exact R1 archives and complete the existing gates; P01 separately remains unreviewed. No changes to cognition provenance, ICD J2 FAIL/T4 BLOCKED, or SFT eligibility.

### T7 P02-R1 upload confirmation and executable audit

Both archives uploaded by user at 124c940defe840b01b1e4224c6a64a8bdc82dd99; remote Git blob SHA-1s matched local original bytes, and reference runtime/schema tree unchanged. Upload PASS. Dedicated audit script and read-only candidate CI registered; actual results NOT RUN until job log is inspected. No candidate accepted. See [candidate intake](../../../data/candidates/p02-r1/README.md).

### T7 P02-R1 executed candidate audit (2026-12-02)

Tested `bf7e0a9f1708ef10ccd4f46f3135df7d97d7e2a4`; [audit 46798095963](https://github.com/jaksim0sec/projectAram/actions/runs/46798095963), job 143177117892. Both exact SHA-256/CRC PASS; schemas, identity/digest, actual replay and split 250/250 PASS, batch PASS, 1041 replay rows, zero group/world/transcript conflicts. [TRACE regression](https://github.com/jaksim0sec/projectAram/actions/runs/46798096074) infrastructure/Node 4/4/Python 69/69 PASS. [Summary and full report link](../../../data/candidates/p02-r1/README.md). Scripted CPU execution only, 0/250 approved; independent claims/semantic review, semantic dedup/OOD, tokenizer/model/learning NOT RUN. P01 and independent trajectory work remain separately pending. ICD J2 FAIL/T4 BLOCKED preserved.

### T7 P02 semantic triage and independent world calibration (2026-12-02)

[Targeted semantic triage](../../../data/candidates/p02-r1/SEMANTIC_TRIAGE.md): 389 ledger entries, 10 stable-public/linguistic entries checked for targeted support, 5 revision/verification candidates, no accepted episodes. Actual call-time blinded review and semantic dedup/OOD remain NOT RUN. [Independent trajectory calibration](../../architecture/dataset-v1/TRAJECTORY_CALIBRATION.md): operator receipt regeneration and binding, source-only scripted teacher, optional causal replay export with linked state, 8 controlled worlds; tests and artifact workflow registered, actual evidence NOT RUN until CI logs. No SFT/weights or ICD changes.

T7 independent world calibration actual execution PASS at `074db95245a6b6b7ad92442b054c28ee405fae1d`: [calibration run](https://github.com/jaksim0sec/projectAram/actions/runs/46799341399) 4/4; [TRACE](https://github.com/jaksim0sec/projectAram/actions/runs/46799341367) Python 73/73, Node 4/4. 8 controlled worlds/72 observations/144 emitted rows, all calibration-only. [Evidence](../../architecture/dataset-v1/TRAJECTORY_CALIBRATION.md). Semantic triage PARTIAL; no training eligible data or real LLM evidence.

### T7 P02-R2 candidate revision and review inputs (2026-12-02)

[R2 overlay and review packets](../../../data/candidates/p02-r1/README.md#p02-r2-review-handoff) reproduce the five targeted candidate revisions against immutable R1 archives. Local schema, digest, split and CPU replay PASS 250/250 (1,041 calls). The same calls feed role-separated packets for an independent judge and claim verifier. TRACE CLI PASS, Python 73/73, Node 4/4. Next: nine-axis review and independent claim checks, semantic dedup and sealed holdout, then actual tokenizer and model baseline. No accepted data. V1 PARTIAL; ICD J2 FAIL and T4 BLOCKED.

### T7 P02-R2 pilot exception (2026-12-03)

Independent nine-axis judging and independent claim verification are SKIPPED for this pilot at the owner's request. [Holdout reservation](../../../data/candidates/p02-r1/r2-holdout-topics.json) records the observed overlap checks and ten previously unused leaf topics. Next: semantic near-duplicate triage and held-out case authoring, then actual tokenizer and base model measurement. No approved candidates.

### T7 P02-R2 export, leakage and tokenizer preparation (2026-12-06)

Code [7d2da92](https://github.com/jaksim0sec/projectAram/commit/7d2da92d605b1016c57fbc74cb999dfbc40cc780); [candidate audit run](https://github.com/jaksim0sec/projectAram/actions/runs/47642127773) job 146058664916 and [TRACE run](https://github.com/jaksim0sec/projectAram/actions/runs/47642127772) (check-infra PASS, Node 4/4, Python 73/73), actual logs. Immutable R1 archives + registered R2 overlay replayed through the actual runtime: 250/250 episodes, 1,041/1,041 call rows, train/validation 200/50 episodes (828/213 rows), audit digest cross-check 0 mismatches. Exact row duplicates within/across split 0/0; char 3-gram near-duplicate (thresholds fixed in code before the run) 42 transcript pairs, all within split, 0 cross-split; 10 reserved test topics with 0 candidate hits; 25 topics shared by train and validation. Deterministic flat-v1 prompt/completion JSONL with full provenance, every row `approved: false` and judge/fact verification SKIPPED by the pilot-only waiver ([details](../../../data/candidates/p02-r1/README.md#t7-p02-r2-export-dedupleakage-tokenizer-and-lora-preparation-2026-12-06)). Kanana-2-3B-instruct tokenizer (pinned revision) encoded 1,041/1,041 with the existing completion-only `encode_example`, max 1,581 tokens, 0 over 4,096. LoRA r8 q/k/v/o meta dry run: 5,242,880 trainable of 3,180,636,672. PASS for these mechanical checks; approval 0/250. Actual LoRA training, base-model baseline, embedding semantic dedup and sealed test episodes NOT RUN. V1 PARTIAL; ICD J2 FAIL/T4 BLOCKED unchanged.

### T7 sealed test, semantic dedup and experimental LoRA preparation (2026-12-06)

Owner decisions on 2026-12-06:
- An experimental LoRA is conditionally approved, distinct from formal data approval and gated on dedup/leakage PASS. The same evaluation sets are used before and after, and the notebook targets Colab.
- 50 sealed holdout episodes.
- An embedding semantic dedup with no similarity-only deletion.
- ZIP handoff.

Code is in [635c585](https://github.com/jaksim0sec/projectAram/commit/635c585163870c60fae2bdf49188702a855eea09). Actual CPU results:
- **Sealed test:** 50 episodes (5 × 10 reserved topics), 490 turns, 522 rows, all verifier gates PASS. Lineage and exact overlap with train/validation are 0. Archive SHA-256 5cfabbb8…6b20; JSONL SHA-256 cd936412…157d. The rows are unreviewed, evaluation-only and not committed.
- **Semantic dedup:** bge-m3 with pre-registered thresholds. 76 episode and 423 row pairs flagged: all intended contrast, except 5 short session-closing pairs within the test split. 0 cross-split pairs, 0 substantive candidates, 0 deletions; gate PASS.
- **Tokenizer:** sealed test 522/522 encoded, max 2,716 tokens.
- **LoRA:** the gated experimental `--train` (fixed hyperparameters, before/after on validation and sealed test) passed a CPU smoke test. The actual run is NOT RUN, because there is no GPU.

Details: [P02 README](../../../data/candidates/p02-r1/README.md#t7-sealed-test-semantic-dedup-and-experimental-lora-preparation-2026-12-06). Approval remains 0/250. ICD T4 BLOCKED.

### T7 CI source-dump cleanup (2026-12-06)

- Removed the workflow step that printed the source bundle.
- Deleted the logs of the two runs that carried it (47643805400, 47645959966). Run records and artifacts are kept.
- Credential scan of logs and bundles: 0 hits. Only the masked, read-only, job-scoped GITHUB_TOKEN appears, so no revoke is needed.
- Sealed test content: absent from logs, bundles and main.
  - Exception: two generic closing utterances had been quoted in the P02 README at 6b06a88. They are redacted now, but history is not rewritten.
- Details: [P02 README](../../../data/candidates/p02-r1/README.md#t7-ci-source-dump-cleanup-and-sealed-test-exposure-check-2026-12-06).
- GPU run: NOT RUN. No GPU is reachable from the box (no nvidia-smi, no Kaggle/HF/Modal credentials). Colab requires the owner's sign-in.


### T7 Colab interrupted run and persistence repair (2026-12-07)

Owner relayed an interrupted T4 execution: 72/104 steps, no surviving adapter/checkpoint/report. Reported baseline validation loss 3.048 / first-command 0.859; sealed loss 2.605 / first-command 0.897; training loss 2.81 to 1.88 near 68%, ~63 s/step, 13.3/15 GB VRAM. These are reported partial observations, not verified artifacts or completed training. Cause of runtime reclamation is suspected, not proven. No retrospective reconstruction or quality claim.

Persistence repair: five-step full Trainer checkpoints with checksum completion markers and two verified generations; fallback on incomplete/corrupt writes; explicit resume guarded by run identity (model/revision, data manifest, code, package versions, GPU/precision, training/evaluation config). Private Drive stores original ZIP, checkpoint and evaluation stages, adapter and final report. The notebook can apply the pinned trainer-only overlay to the original verified package; sealed data and approval remain unchanged. Baseline from the interrupted run cannot be reused without full matching artifacts; first new run repeats it, subsequent resumes reuse completed stages. Fixed training/evaluation settings retained; no model/data changes. CPU persistence tests registered; CI result pending; actual interruption/restart on T4, GPU training and final before/after evaluation NOT RUN. Single writer per run directory required.

### T7 checkpoint-loss audit and fault-injection verification (2026-12-08)

FAIL 원인 확정 / 저장·재개 결함 4건 수정 / CPU 결함 주입 23/23 PASS / 실제 Colab·Drive 동작 미확인. 전체: [T7 체크포인트 감사](../../../data/candidates/p02-r1/T7_CHECKPOINT_AUDIT.md).

- 원인(확인됨): 첫 실행은 635c585 `t7_lora.py`를 썼다. 이 파일은 `save_strategy="no"`(187행)에 `exist_ok=False`(176행)라 재개가 불가능했다. 출력은 2e4dd98 노트북의 VM 로컬 `/content/t7-lora-run`이었고 Drive는 마운트되지 않았다. 저장 정책은 7d2da92의 `--steps` 스모크 경로에서 그대로 넘어왔다. 이 박스에서 Grok Bot이 작성했다.
- 요구 기록: 같은 요구가 c1d7736(11-27)의 TODO "Colab 중단 뒤 체크포인트 자동 복구 흐름"과 이전 노트북의 주기 체크포인트로 이미 있었다. 그런데 T7 명세·완료 조건에는 연결되지 않았다.
- 단계 판정: 요구 분석(근원)·구현·검수·실행 게이트 모두 FAIL. 검수는 CPU plumbing 스모크뿐이었다. 사용자의 원 지시 원문·시각은 이 감사에서 확인하지 못했다.
- bc8d15b 감사 결과: 핵심 저장·재개 경로는 CPU에서 비트 단위로 PASS했다. 단, 결함 4건을 발견했다.
  - D1: 영속 출력 검사가 없었다.
  - D2: 체크포인트 비활성화 검사가 없었다.
  - D3: 유효한 체크포인트가 하나도 없으면 손상본을 삭제하고 0스텝부터 조용히 재학습했다.
  - D4: 재개 후 `train_loss`가 과소 보고됐다.
- 수정(같은 커밋 묶음): `t7_lora.py` 새 blob 583ea357…, sha256 76f8ded0…. 바뀐 것은 다음과 같다.
  - `require_durable_output`, `require_checkpointing` 추가.
  - 손상본은 지우지 않고 `trainer/quarantine`으로 옮긴다. 0스텝 재시작은 `--allow-restart-from-scratch`를 줄 때만 한다.
  - 재개했으면 `train_result.scope`에 표시하고 `train_log_history`를 남긴다.
  - 노트북 `TRAINER_BLOB`을 갱신했다.
  - 하이퍼파라미터·평가 사양·게이트·데이터는 바꾸지 않았다.
- 검증 하네스 `tests/t7_fault_injection.py`: 실제 `main()/train()` 경로에 작은 무작위 Llama와 합성 행(sealed test 미사용)을 넣고, 실제 SIGKILL로 종료시킨다.
  - 결과: bc8d15b 5/23, 수정본 23/23(2회).
  - 시나리오: 학습 중 SIGKILL, 무작위 시각 SIGKILL, 저장 도중 종료 5종, 손상 6종, 새 경로 재시작, 학습 후/평가 중 종료, 영속성·정책·identity 거절.
  - 판정 기준: 재개 후 모든 스텝의 LoRA 지문과 최종 어댑터·평가가 무중단 실행과 동일해야 한다.
- CPU 단위 테스트 `tests/test_t7_lora_persistence.py`: 5/5 OK.
- CI: `p02-r1-audit.yml` t7-export 잡에 하네스를 추가했다. [P02 candidate audit 47975101547](https://github.com/jaksim0sec/projectAram/actions/runs/47975101547)(408cafb, Python 3.11, torch 2.15.0+cpu)에서 SUMMARY 23/23 PASS. TRACE contract check는 408cafb·aebbdc9 모두 success.
- 라이브 run(checkpoint-60)은 bc8d15b(blob 736ca9c6)로만 재개할 수 있다. 수정본은 run identity 불일치로 거절한다(실측, 학습 0스텝). Drive 사본은 바꾸지 않았다. 따라서 라이브 run에는 D3·D4가 남아 있다. 최종 train_loss는 체크포인트 `trainer_state.json`의 log_history로 판단해야 한다.
- 미확인: Drive FUSE의 fsync/replace 원자성과 업로드 시점, `/content/drive` 마운트 판정, GPU 재현성.
- 재발 방지: [AGENTS.md](../../../AGENTS.md)에 "장기 실행·GPU 학습 필수 규칙"과 실행 직전 체크리스트를 넣었다.

### protocol_sft.py persistence guards and fault injection (2026-12-08)

같은 결함 유형(save_strategy="no")이 남아 있던 T2 시험 진입점 aram_runtime/protocol_sft.py에 수정본 t7_lora.py(blob 583ea357)와 같은 보호 장치를 최소 변경으로 넣었다. 라이브 T7 run(bc8d15b, checkpoint-60)이 쓰는 t7_lora.py·노트북·Drive run 폴더는 건드리지 않았다(blob 583ea357/cbb8c455 그대로).

- 변경: aram_runtime/protocol_sft.py.
  - save_strategy="steps", save_steps=5. Trainer 체크포인트는 <output>/trainer에 쓰고 검증된 2개를 유지한다. sha256 완료 봉인(complete-files.json)을 한다.
  - require_durable_output: 출력이 마운트된 영속 루트(Colab /content/drive/MyDrive, 또는 ARAM_DURABLE_OUTPUT_ROOT) 아래가 아니면 작업 전에 거절한다.
  - require_checkpointing: 주기적 전체 상태 체크포인트가 꺼졌거나 바뀌면 거절한다.
  - --resume과 run-identity.json(model, lora, steps, max_length, 패키지 버전, GPU, protocol_sft sha256)으로 같은 run만 재개한다.
  - 손상·부분 체크포인트는 지우지 않고 trainer/quarantine으로 옮긴다.
  - 검증되는 체크포인트가 없는데 격리본이 있으면 거절한다. --allow-restart-from-scratch를 줄 때만 0스텝부터 시작한다.
  - 재개했으면 train_result.scope에 partial을 표시하고 train_log_history를 남긴다.
  - 최종 어댑터는 <output>/adapter에 봉인본으로 저장한다. 기존 위치인 출력 루트에도 어댑터·토크나이저를 그대로 저장한다.
  - encode_example과 LoRA/학습 하이퍼파라미터는 바꾸지 않았다.
- 새로 발견한 결함(실측): 학습이 끝난 뒤 최종 어댑터를 봉인하기 전에 종료되면, 마지막 체크포인트(global_step=max_steps)에서 trainer.train(resume_from_checkpoint=...)이 optimizer step을 하나 더 실행한다(lr 0, global_step 22 > max_steps 21, epoch 1.57). 가중치는 바뀌지 않았지만 스텝 수와 epoch 기록이 달라진다. 그래서 마지막 체크포인트의 global_step이 steps 이상이면 train을 다시 부르지 않고 그 체크포인트에서 어댑터를 복원한다. 수정본 t7_lora.py에도 같은 HF 동작이 있을 수 있으나 확인하지 않았고, 라이브 run 보호를 위해 t7_lora.py는 수정하지 않았다.
- 결함 주입 하네스 tests/protocol_sft_fault_injection.py: tests/t7_fault_injection.py의 드라이버 클래스를 import해서 재사용한다. 실제 train() 경로에 작은 무작위 Llama, 합성 토크나이저, 합성 행을 넣고 실제 SIGKILL로 종료시킨다. --steps 21.
  - 수정본: 로컬 23/23 PASS.
  - 수정 전(424abb7): ref 실행은 체크포인트를 하나도 만들지 않았다. a1(12스텝 뒤 SIGKILL)에서는 다음 프로세스가 1~21스텝을 처음부터 다시 학습했다. 손상 시나리오 c1은 손상시킬 체크포인트가 없어 하네스가 중단됐다.
- CI: 커밋 232d38f의 [P02 candidate audit 47991402384](https://github.com/jaksim0sec/projectAram/actions/runs/47991402384)에서 protocol_sft 결함 주입 단계가 success, 아티팩트 protocol-sft-fault-injection의 results.json이 23/23 PASS(target sha256 097caf4b…). 같은 run의 T7 결함 주입도 23/23 PASS. [TRACE contract check 47991402275](https://github.com/jaksim0sec/projectAram/actions/runs/47991402275) success.
- CPU 단위 테스트 tests/test_protocol_sft_persistence.py: 5/5 OK. 전체 unittest discover 10/10 OK(T7 5개 포함).
- 미확인: 실제 GPU/Colab, Drive FUSE 내구성, --allow-restart-from-scratch 경로의 실제 재학습.


### T7 first-stage curriculum revision and CPU response audit (2026-12-09)

Owner direction: concentrate first-stage learning on language, logic, context management, instructions/runtime, unknown handling, acquiring and transferring knowledge from experience, and selective correction of the model's own previous reasoning/wording/memory/artifacts. User opinions are handled conditionally, not automatically accepted or rejected. Owner reports ongoing CPU response testing; no checkpoint identity, transcripts or CPU evaluation scores have been supplied here. The last repository evidence remains the prior pilot/persistence record; the CPU test is not proof that the reported Colab run completed.

[Revised first-stage curriculum](../../architecture/dataset-v1/CURRICULUM.md#9-first-stage-revision--2026-12-09-owner-direction) and [profile](../../architecture/dataset-v1/first-stage-profile.json) specify the new prospective distribution, contrasts and observable acceptance. Existing P02-R2 train/validation/sealed sets, trainer and live run identity remain immutable; the new profile does not change the v1 schema or exporter. TRACE compatible (existing task and scope reused; no new stage or ownership conflict). The old primary-skill mix is retained for historical reproduction, not the target for new candidates. No formal approval inherited from the pilot waiver.

| Requirement | Direct acceptance evidence | Status |
| --- | --- | --- |
| T7-F1 language, logic and existing general competence retained | Matched base/adapter Korean, logic and fact retention; existing curriculum noninferiority gates | NOT RUN |
| T7-F2 own prior commitment consistency and scoped error correction | D01–D06 fixed-history contrast and actual rollout, immediate plus delayed decisions; independent semantic review | NOT RUN |
| T7-F3 conditional handling of user input and authorized requests | D01/D02/D08–D10 action-wise scores, both contrast members correct, unchanged authority/receipt invariants | NOT RUN |
| T7-F4 learn unknown information, later transfer and correction | D07 unseen world/rule and absent-premise controls; delayed transfer after distractors and correction | NOT RUN |
| T7-F5 valid protocol and bounded execution | D10 actual runtime traces, existing replay and forbidden mutation/receipt checks | NOT RUN |
| T7-F6 data and run integrity | New profile allocation accounting, independent review/claim verification, replay/dedup/frozen manifest/tokenizer, matched baseline, owner training authorization, existing AGENTS persistence gates | NOT RUN for new data |

Next within first-stage scope: obtain CPU evaluation run identity/transcripts (or execute matched inference if runtime and weights are accessible), audit failure families and preserve old results; only then allocate revised candidates and independent holdout under the new profile. Do not launch training or alter an active run in this revision. Existing Colab recovery/evaluation follow-up remains separately open; ICD J2 FAIL/T4 BLOCKED unchanged.


### T7 experience-first scenario and command exposure refinement (2026-12-09)

Owner requested increased command use without request-execution bias; prioritize experience formation/personalized interpretation, reasoning, acquiring and applying unknown knowledge. [Curriculum §10](../../architecture/dataset-v1/CURRICULUM.md#10-experience-first-scenario-mix-and-command-exposure--2026-12-09) and [profile v2](../../architecture/dataset-v1/first-stage-profile.json) now separate primary skill and scenario-purpose token allocations, command exposure from call-rate, and evidence-based memory interpretation from persona injection. Ten publication-grounded design precedents with limitations recorded. Existing flat-v1 commands, runtime authority, P02-R2 data/holdout/checkpoints, CPU testing and later stages preserved. Prior v1 allocation remains traceable at `af8dc76bd0b0258c29551deb63b27a5760ada93d`.

| Requirement | Direct acceptance evidence | Status |
| --- | --- | --- |
| T7-F7 experience-first and non-task bias | Audit actual scenario × skill token/episode distributions; delegated task cap; D11/D12/D14 matched histories and delayed application, ordinary dialogue controls | NOT RUN |
| T7-F8 meaningful expanded command use | Profile command exposure/cross-tab audit; D10/D13 actual authorized calls and receipts, necessary-call precision/recall, no-call, stale/miss/denial controls | NOT RUN |
| T7-F9 experience/knowledge causal transfer and feedback | D07/D15/D16 held-out structures, independent feedback and memory present/absent/irrelevant comparisons; fixed vs actual rollout, weakest-family report | NOT RUN |

Static profile arithmetic and unique diagnostic IDs checked during authoring. Profile v2 is not yet wired to candidate allocation or validation; no model performance claim. Next: audit existing CPU response output with exact adapter identity and candidate distribution, then preregister profile and construct new candidates/holdout under existing gates. No new training, live test changes, or second stage.


### Owner-directed development hold — 2026-12-09

Preserve all existing implementation, experiment evidence, artifacts, and previous gates. Do not continue this task automatically. See [governing charter](../../architecture/COGNITIVE_CONTINUITY_CHARTER.md) and [CHAIN-001](CHAIN-001.md). The hold does not imply external process termination or approval of any unverified result.

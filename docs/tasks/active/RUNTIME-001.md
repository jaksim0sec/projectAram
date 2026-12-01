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

### T6 · V1 런타임 통합 (다음)

미착수. 독립 상태 엔진을 SQLite/기존 read-update-finish 흐름과 연결할 명시적 observation/state/trajectory 계약 확정, 회상 활성화와 상태 전이 및 관련 기억 선택의 양방향 경로 구현, 삭제/정정의 원천 및 모든 파생 상태 재생/초기화, 실제 모델 전 상태 확정·재진입 중복 방지, 기존 20개 테스트 회귀. pending prediction, 사건 unknown/승격 후보, provenance/원자성 및 지속성 구현 범위를 검증하고 미완료는 명시. 자동 상주/외부 접근 없음. 기존 T3 실제 모델/비용 기준선은 별도 유지.

### V1 이후 데이터·학습

실제 V1 계약의 관찰/사건/상태/회상/선택/결과를 구조화한다. 표현 SFT, protocol SFT, 독립 과업 및 모델 의미 어댑터 학습을 분리. 데이터 구조 정형화 후 독립 세계·정보 이득 목표와 q의 실제 도달 궤적을 검증, 모델/학습 승인 후 진행. 기존 ICD-001/T4 차단 및 실제 GPU NOT RUN 유지. 단순 연결 진단은 학습 완료나 인지 검증이 아니다.

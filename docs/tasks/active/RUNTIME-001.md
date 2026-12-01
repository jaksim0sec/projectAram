# RUNTIME-001 · 최소 인지 런타임

- 목표: 데이터 계층과 맥락 계약을 CPU 환경에서 작동하게 하고 실제 모델 연결/대조 실험으로 이어간다.
- 기준: main / ca1875b9fa0eaa2a0a8d1d6f601388ce8d10e68a.
- 구현 상태: PROTOTYPED (T1 로컬 데이터 계층).
- 검증 상태: T1 V2/V3 제한 범위 PASS (9개 Python 테스트); 전체 런타임 및 실제 모델 NOT RUN.
- 사용자 승인 범위: 2026-12-01 최소 런타임 T1 구현 요청. 아래 세부 기술 선택은 구현 후보이고 학습/ICD 결합 승인 아님.
- 계약: [데이터·인지 런타임](../../architecture/DATA_COGNITION_RUNTIME_V0_1.md), [Claude 연구 검토](../../architecture/CLAUDE_RESEARCH_01_REVIEW.md), [검증 정책](../../validation/VALIDATION_POLICY.md).
- 범위: aram_runtime/, tests/test_runtime.py, 작업 문서 및 저장소의 로컬 DB 무시 규칙. ICD-001의 코드·가중치·노트북·공리·T4 차단 상태 보존.
- 다음 주소: RUNTIME-001/T2 (모델 경계/실행 루프 및 실제 소형 모델 연결 준비). 이후 T3에서 쌍둥이 실험의 축소판부터 측정.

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

미착수. 먼저 실제 모델 출력과 운영자 전용 저장소 사이의 검증 경계를 마련한다. 동일한 scripted adapter로 조회 장벽, 재진입 상한, 취소, 실패, 단순 대화 1회 경로를 검증하고 소형 모델을 연결한다. 학습 및 ICD 통합은 선행하지 않는다.

## T3 · 경험에 따른 변화의 최소 실험

미착수. 실측 비용 확인 후 Claude의 쌍둥이 실험 축소판과 강한 대조군을 사용한다. 기능적 상태 변화와 의식의 존재를 구분한다.

## T4 · 실측 기반 개선

미착수. 대화/구조화 출력/기억 형성의 실패 원인에 따라 필요한 변경만 수행한다.

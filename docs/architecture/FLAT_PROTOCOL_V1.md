# Flat model wire v1 — Semantic Protocol Bridge

2026-12-01 · RUNTIME-001/T6 보강 · 구현 후보, 실제 LM/토크나이저 NOT RUN.

## 경계
LLM 생성 문자열을 평면 문법으로 바꾼다. 입력은 JSON 데이터 envelope 유지. 기존 v2 read/update/finish, SQLite schema, 권한, 트랜잭션, cognition read-only 실험 제한 유지. 통역 계층은 결정론적이며 SQL, DB 접근 및 별도 LLM 호출 없음. FlatTransformersAdapter 명시 선택, JSON TransformersAdapter 대조군 유지.

## 자기 공격
| 위험 | 방어 |
| --- | --- |
| 발화 본문 명령 혼동, 잘린 블록 | 한 줄 @say 또는 @end로 닫는 블록; literal @/backslash escape, unknown/중복/누락 거절 |
| 전체 원문 자동 저장/사실과 해석 혼동 | quote 필수: 현재 원문의 정확한 일부 또는 명시 @event; meaning 별도 |
| 조회 전 결론/의존 변경 | read 단독, 변경 단독은 update 후 실제 receipt, 독립 쓰기만 발화와 함께 |
| 재진입 alias 변경/미제공 참조 | 누적 성공 검색 결과 순서 유지; context/goal은 ID 기반 hash 별칭 및 충돌 거절 |
| stale version | 상세 조회 당시 버전과 snapshot 버전 전달; 기존 revision 검증 유지 |
| budget probing 부작용/변환 JSON 비용 오산 | snapshot으로 참조 순수 재구성, 실제 생성 원문 예산 검사 후 compile |
| SQL/권한 우회/부분 실행 | 전체 파싱 후 typed v2 실행 객체; 기존 Store/Runtime 검증 및 atomic commit |
| 형식 우회/과장 | 명시 format만 허용, JSON fallback 없음. 자연어 주장 정확도와 3B 비용 개선은 별도 평가 |

## 문법
한 줄: @say 내용, @search 키워드, @recall m1 m2, @context 1 2 또는 @context cRef, @goal 제목, @close gRef, @silent.
여러 줄: @say + 본문 + @end, @search + query/tag/limit + @end, @remember + title/quote/meaning/(tags) + @end, @working field + quote + @end, @reinterpret m1 + meaning + @end, @self field + value/evidence + @end.
필드 한 줄에 하나, 첫 colon 구분, tags comma 구분. 의미 필드 개행 미지원, 전체 원문 @event는 개행 가능. @say 블록 literal 줄 시작 @는 backslash로 escape. 쓰기만 출력하면 update, @silent는 무발화 허용 시 finish. 기존 0~3 발화/1~4 변경/호출 예산 유지. 현재 의도 자체의 의미 정확도는 보장하지 않음. ID/시각/버전/상태 수치는 모델 출력 아님.

## 구현
- [flat_protocol.py](../../aram_runtime/flat_protocol.py), [model_adapter.py](../../aram_runtime/model_adapter.py), [loop.py](../../aram_runtime/loop.py).
- [test_flat_protocol.py](../../tests/test_flat_protocol.py): SQLite/Runtime 기반 회기, 원문, 저장/receipt, 권한/공격/원문 예산, 버전, 맥락, 모델 template. 실행 결과는 CI 확인 후 기록.
- 기존 protocol_data/SFT는 JSON 대조군 유지. 다음 데이터 정형화에서 paired completion 및 실제 토큰 비용/형식·의미 정확도 비교. 기존 ICD 차단 유지. 실제 모델/학습 미검증.

## 검증 기록

최신 코드 `ccd2b3b3aba90ffffabd8262d2fd530580b4b17b`의 [CI 실행 46578637351](https://github.com/jaksim0sec/projectAram/actions/runs/46578637351) 실제 로그 확인: Python 47/47 PASS (기존 35 + flat 12, 0.823s), TRACE CLI 및 Node 4/4 PASS. Self 독립 근거, Goal alias 및 종료, 다중 검색 참조 안정성과 턴 격리, 원래 해석 투영 추가 테스트 모두 통과. 실제 tokenizer/LLM/학습 NOT RUN.

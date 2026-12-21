# HARNESS-001 아람 V3 실험 엔진

main edc3072ebe658e716c84b44816382f4e6a0cdc4e 기준. PROTOTYPED / PARTIAL.
개발 착수 범위. 기존 V2 계약과 학습 산출물은 보존한다. 정식 출생, 학습, 장시간 추론은 실행하지 않는다.

목표는 외부 입력 없이 탐색을 이어가거나 쉬고, 경험에 근거해 판단을 수정할 수 있는 환경이다. 말이 많아지는 현상은 개선 근거로 인정하지 않는다.

## 설계 결정

- 프롬프트는 첨부 V3의 SOUL v0 원문과 주체, 실제 사건, 도구 스키마로 제한한다. 가설이나 감정, 다음 행동, 반성문을 매번 요구하지 않는다.
- 기존 기술은 SQLite 트랜잭션, 단일 이벤트 루프, Gemma 네이티브 도구와 llama.cpp 캐시를 쓴다. 후자 둘은 T2에서 연결한다. 전용 요약자나 평가 모델은 상주시키지 않는다.
- 직접 개발할 부분은 수신과 전달의 순서를 구별하는 기록, 근거 변화에 따른 반복 판단, 선택적 사고 재개, 경험 기반 행동 개선의 분리 평가다.
- 시간 경과만으로 예산을 재충전하지 않는다. 예약은 실행 허가가 아니다. 대기 중에는 모델을 호출하지 않는다. 연속 모드에서도 침묵은 존중한다.
- 상태 한 줄은 진행 단서다. 자기 주장을 외부 근거로 승격하지 않는다. 가중치와 캐시는 교체 가능하고 기록은 보존한다.

## T1 실행 경계 및 복구

[엔진](../../../aram_v3/__init__.py)과 [회귀 시험](../../../tests/test_harness_v3.py).
단일 소유 스레드에서 Engine(path, continuous=True).drive(model, wait)를 호출한다.
model은 한 경계까지만 생성하여 Action을 반환한다. wait(0)은 외부 큐 확인, wait(None)은 이벤트 대기, 그 외는 초 단위 제한이다. False 반환 시 중지한다.
send는 생성 중에도 같은 스레드에서 가능하다. 운영 명령은 경계에서만 적용한다.
상태 조회 /status, 중단 /pause, 복원 /resume, 예산 /refill, 모드 /continuous on 또는 off.
재실행 시 DB 설정이 우선한다. 별도 시험 DB만 사용한다.

| 기준 | 검증 | 결과 |
|---|---|---|
| 침묵과 예약, 예산 중지, 유휴 호출 없음 | 가상 시계와 호출 횟수 | PASS |
| 수신 즉시 기록, 다음 경계 전달, 예외 재시도 | 재개 후 순서와 검색 노출 | PASS |
| 반복 검색 및 중복 노트, 짧은 한국어 검색 | 결정적 행동 입력 | PASS |
| 입력 보존, 출력 공간 예약 | 모의 토큰 렌더러 | PASS |
| 실제 KV 재사용, 의미적 진전, 장기 기억 | 실기기 | NOT RUN |

python -m unittest discover -s tests -p test_harness_v3.py 로 8건 통과. 모델 호출 0회.
현재 최근 행동 16개 내 정규화 일치만 감지한다. 바꿔 말한 반복 및 새 입력 이후 중복은 미해결이다. 검색은 선형 스캔이다. 엔진이 반환하는 invalid/repeat는 모델의 자발적 침묵이 아니다. 재개는 확정된 경계까지만 지원한다.

## T2 모델 연결 및 맥락 보존

사용자 환경에 맞춰 기본 전송 계층은 [Ollama](../../../aram_v3/ollama.py)로 변경했다. 기존 llama.cpp 계획은 보류한다. 설치된 ssfdre38/gemma4-turbo:e4b만 요청한다. [CLI](../../../aram_v3/__main__.py)는 Python 3.10 이상 표준 라이브러리로 동작한다.

저장소 루트에서 실행한다.

```powershell
python -m aram_v3 --check
python -m aram_v3
```

--check는 /api/show만 호출한다. tools 미지원 또는 확인 불가 시 시작을 멈춘다. --think는 thinking 지원 시에만 사용한다. 기본 컨텍스트 16384, 새 시험 DB의 연속 모드는 켜짐, 생성 예산 2000이다. 기본 위치는 사용자 홈의 .aram/sandbox-v3.sqlite다. --db로 시험별 경로를 분리한다. 정식 출생 DB에는 사용하지 않는다. 종료 후 같은 경로로 시작하면 중단 상태도 복원한다.

CLI는 /stats로 최근 완료 요청의 실제 계측값을 출력한다. /quit과 운영 명령은 생성 경계에서 처리한다. 입력은 그때까지 메모리 큐에 있으며 강제 종료 시 큐는 유실될 수 있다. /resume은 수동 정지만 해제한다. 반복·오류 상태는 새 입력을 기다린다.

활동 중 도구 요청 및 결과를 한 묶음으로 보존하고 다음 사용자 입력에서 이전 thinking을 제외한다. 출력 한도 도달, 복수 호출, 인자 오류는 실행하지 않는다. 같은 노트의 재저장은 새 입력 후에도 차단한다. 미완료 스트림은 DB에 반영하지 않고 자동 재시도하지 않는다. raw 응답과 추론은 로컬 DB에 평문으로 남는다.

[전송 시험](../../../tests/test_ollama_v3.py) 포함 python -m unittest discover -s tests -p '*_v3.py' 18건 PASS. 실제 루프백 HTTP 모의 서버와 SQLite 재시작 포함. 실모델 호출 0건. 실제 Windows와 모델 템플릿은 NOT RUN. 현재 /api/chat에서는 입력 JSON의 UTF-8 크기와 여유분으로 예산을 추정한다. 활성 흐름이 넘치면 생성 전에 중단한다. 정확한 토큰 수와 KV 적중률은 보장하지 않는다. /stats의 prompt_eval_count는 캐시 적중률이 아니다. 첫 자연스러운 검색 후속 응답에서 도구 지원과 메시지 순서만 확인한다. T1의 모의 행동 이력은 Ollama 교환 형식으로 자동 변환하지 않는다. T3 전까지 SOUL에 언급된 슬롯은 미구현이다.

## T3 지속 기억과 실험 통제

슬롯 5개, 노트 정정 이력, 출처와 시각, 세션과 종료 복구, 주제별 미결 단서, 실험 설정과 재생을 연결한다. 기록에서 상태를 재구축하고 원본과 대조한다. 같은 모델의 재진술이나 새 노트만으로 외부 증거가 늘었다고 판단하지 않는다. 무관한 대화 뒤에도 원래 질문과 보류 이유가 보존돼야 한다.

## T4 자기 개선 검증

실제 실패가 발생한 경우에만 해당 경험을 참조한 후속 선택과 미참조 대조를 격리된 재생 환경에서 비교한다. 정답 문구 암기를 피하기 위해 표면 조건을 바꾸고 근거가 뒤집힌 경우도 포함한다. 진전당 실제 처리 토큰, 수정 성공, 잘못된 기억과 불필요한 호출을 비교한다. 효과가 없으면 상시 주입하지 않는다. LoRA나 벡터 학습은 별도 결정이다.

다음 주소 HARNESS-001/T2. 전체 완료 조건은 V3 명세의 재시작·도구·주체·침묵·캐시 기준과 위 T3 및 T4의 행동 검증이다.

## T3 및 T4 — 2026-12-21 전면 재설계

T1/T2 기술 내용과 18개 시험은 이전 커밋 05d8a1c의 역사 기록이다. 사용자가 전체 엔진 재개발을 승인하였다. [새 V3.2 설계 및 실행 안내](../../architecture/ARAM_V3_HARNESS.md)가 현재 구현의 기준이다. 상태 INTEGRATED(커밋 반영 후)/PARTIAL. 기존 V1 DB 원시 이벤트는 보존하며 V2 모델·학습 작업에 변경 없음.

| 요구 | 검증 명령 및 근거 | 결과 |
|---|---|---|
| 실제 원시 로그 보존, 모델 교체, DB 이관, 프로세스 종료, 트랜잭션 중단 | tests/test_harness_v3.py의 legacy, new_model, kill_and_restart, transaction_death, projection_recovery | PASS |
| 단일 모델, 상태 출력, 주체별 입력 순서 및 도구 결과 | tests/test_ollama_v3.py의 tool_prefix, split_status, malformed, real_loopback 및 runtime boundary 시험 | PASS |
| 부팅/휴식/예약, bounded, 예산 및 실패 처리 | test_silence_and_deferred, test_bounded, test_failure_reserved_budget, test_large_input | PASS |
| 컨텍스트 유지와 캐시 계측 | test_rollover, test_no_rollover, test_tool_prefix | 구조 PASS, 실제 토큰/KV NOT RUN |
| 노트 수정·슬롯 유지·한국어 검색·반복 감지 | test_slots_notes_and_projection_recovery, test_equivalent_search, test_repeat_progress | PASS |
| 교훈 근거와 조회 ablation, 정정 및 계측 | test_experience_ablation_without_training, test_audit_and_lesson_revision | 전달 구조 PASS, 모델 행동 개선 NOT RUN |
| 실제 Windows 및 Gemma | python -m aram_v3 --check (현재 작업 VM 127.0.0.1:11434 연결 거부) | NOT RUN |

검증 환경 Linux Python 3.12, 단일 프로세스 및 별도 강제 종료 프로세스, 실제 loopback HTTP 서버. `python -m unittest discover -s tests -p '*_v3.py' -v` 23건 PASS. `python -m compileall -q aram_v3` PASS. 실모델 생성 0회.
다음 T4 검증은 사용자 장비에서 --check 후 자연스러운 검색/수정/재개 한 흐름과 --audit의 실제 수치를 비교한다. 이전 학습된 모델의 성능으로 오인하지 않도록 별도 기록한다. 실제 모델 자체의 판단 개선 및 물리 KV 연속성은 미검증이다.

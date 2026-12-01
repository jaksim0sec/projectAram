# Aram 데이터·인지 런타임 v0.1 구현 명세 후보

2026-12-01 | DESIGNED (구현 가능한 제안), 승인 미확정, 구현/실측 NOT RUN.
상위: [아키텍처 색인](INDEX.md). 기존 발생 공리 B와 ICD-001의 J2 FAIL/T4 BLOCKED를 변경하지 않는다. 이 명세는 데이터/실행 층의 검증 가능한 MVP이며 신경망 내부 인지나 의식의 발생을 증명하지 않는다. 사용자 요구: 수동 응답기와 대화를 침해하는 자기 중심적 실행 모두 지양, 오블의 맥락 설계 계승, 소규모 자원, 외부 Claude의 독립 연구 참여.

## 1. 구성 및 경계
단일 Python 프로세스 + 로컬 SQLite(FTS5 사용 가능 여부 시작 시 확인; 미지원이면 LIKE/태그 인덱스 fallback) + 교체 가능한 ModelAdapter. 기존 학습 노트북/가중치 유지. 초기 모델 후보 Kanana-2-3B-Instruct, 단일 인스턴스, Colab T4 4bit 시험 후보. 장시간 서버/GPU 상주나 다중 모델, 벡터 DB, 별도 큐 서버를 전제하지 않는다. DB는 사용자 소유 영속 저장소에 두며 Colab 임시 디스크와 체크포인트 분리; 백업/복원 시험 필요.
모듈 경계(경로는 후속 작업에서 기존 트리 확인 후 확정):
- ModelAdapter.generate(ContextBundle, Budget, cancel) -> CognitionTurn 또는 구조화 오류. tokenizer 기반 길이 계산, 지연/토큰 실측.
- ContextBuilder.build(event, snapshot, materials, budget) -> ContextBundle.
- MemoryRepository.search(filter), get(ids), commit(proposals, expectedRevision).
- Runtime.validate(turn, policy, snapshot), apply(proposals), dispatch(allowlisted action), observe(result).
- ConversationCoordinator.handle(UserEvent), tick(OperatorPermit), cancel(eventId). 하나의 실행 슬롯, 사용자 우선, 상태와 발화의 분리.
- ICDProvider.snapshot() -> 선택적 내부 상태 데이터. 초기에는 null/실험용 통제 입력; ICD 가중치 결합 금지(별도 승인).

## 2. 상태 및 능동성
입력은 USER, OBSERVATION, INTERNAL_TICK(운영자가 명시적으로 허용한 제한된 실험 기회)로 구분. 내부 인지 발생은 타이머 자체로 판정하지 않으며, 동일 초기 모델의 서로 다른 경험/상태에서 의미 있는 차이가 재현되는지 평가. 사용자 입력이 없다고 매번 생각하거나 발화하지 않는다. 스케줄러는 실행 기회를 부여할 뿐 인지 발생을 강제하지 않는다.
사용자 입력을 우선 처리한다. 내부 실행 중 입력 도착 시 추가 내부 호출을 금지하고 현재 호출을 취소/결과 폐기(백엔드 취소 미지원이면 출력 폐기 후 슬롯 회수); 이미 확정된 DB 변경은 유지하고 미확정 변경은 롤백. 이전 snapshot에 대한 갱신은 revision 검사로 차단. 사용자가 중단하면 내부 실행도 즉시 중단하며 재개는 운영자 허용에 따름.
발화 정책은 내부 인지 여부와 독립적:
- USER: 현재 화제와 사용자의 명시적 요청/제약 중심. 기억에서 나온 관점·질문은 관련성이 있을 때 자연스럽게 삽입하고, 사용자가 묻지 않은 장황한 내부 독백 금지. 필요한 확인 질문은 허용.
- OBSERVATION: 현재 사용자 작업과 연결된 사실만 발화 가능. 실행 확인 전 성공 주장 금지.
- INTERNAL_TICK: 기본 무발화. 관심/미해결 의문을 사용자에게 제시하는 기능은 초기 MVP에서 사용자 대화의 관련 화제로만 연결. 이후 명시적 opt-in 실험에서만 별도 발화 허용, 빈도 상한/정지/거부 존중. 대화 참여 유도, 사용자의 이탈 방지, 사용자를 심리적으로 압박하는 목표 금지.
자기 상태 변경은 성격/선호/관점의 실험적 서술과 경험 근거에 제한. Core·권한·예산·중단·자원 접근은 운영자 소유이며 자기 수정 불가. 목표는 내부 연구 환경의 제한된 관심/의문/탐구 주제이지 자기 보존·권한 확대·자원 확보가 아니다.

## 3. 실행 계약 및 회기 통로
오블의 논리 역할≠호출 횟수, ModelTurn, 조회 장벽, 실제 결과와 제안 분리를 계승. ReAct의 사고-행동-관찰 반복은 선택적 도구 경로에서만 차용한다. 독립된 장문 생각 생성 단계를 모든 호출에 강제하지 않는다. 생각은 모델 내부 연산이며 필요시 짧은 작업 목적/결정 요약만 구조화한다. 자연어 사고 기록은 실제 내적 상태의 증거가 아니며 영속 기억으로 기본 저장하지 않는다.
CognitionTurn JSON v1 후보 (필드 생략 허용, unknown 필드 거절, 최상위 객체 1개):
- speech?: string (사용자에게 전달할 텍스트; INTERNAL_TICK에서 정책상 차단 가능)
- needs?: [{kind: "experience.search"|"experience.get"|"context.get", query?, ids?, tags?, timeRange?, limit?, purpose}]
- mutations?: [{kind:"experience.add"|"experience.reinterpret"|"self.patch"|"goal.upsert"|"goal.close"|"working.patch", localKey, targetId?, expectedVersion?, payload, evidenceRefs[]}]
- actions?: [{localKey, kind, args, purpose}] (MVP는 로컬 읽기/순수 계산 등 명시적 허용 목록; 실행 가능 외부 도구 없으면 빈 목록만 허용)
- decision?: {reasonCode, brief?} (선택적 짧은 검증/진단용 요약, 원시 사고 기록 아님)
- continuation?: "finish"|"await_observation" (기본 finish; 모델의 요청일 뿐 런타임 최종 결정)
needs와 mutations/actions는 같은 반환에 존재할 수 없다(조회 전 변경 방지). actions와 mutations도 초기에는 동시 제출 금지(실패 의존성 단순화). 단순 speech+mutations는 허용. speech는 변경/실행 결과 확인이 필요한 완료 주장을 포함하면 안 되며, 런타임은 실행 전 발화를 보류한다. 결과에 의존하면 다음 호출에서 speech 생성. 단순 경험 저장이 실패하면 대화 본문과 별개로 실제 상태를 알리고 실패 기록. 발화+조회 반환은 진행 안내로만 취급하고 최종 답변으로 표시하지 않는다. 일반 대화에 decision/needs/mutations 강제 금지.
ActionResult = {eventId, localKey, status: "ok"|"rejected"|"failed"|"cancelled"|"unknown", data?, errorCode?, sourceRefs[], stateRevision}. 권한·실제 존재 ID·스키마·예산·중복 localKey·버전은 런타임 검증. 불명확한 외부 실행 결과는 자동 재시도 금지; MVP에서는 외부 부작용 실행을 지원하지 않는다.
흐름: 이벤트 기록 → snapshot → ContextBuilder → 모델 1회 → 파싱/검증 → (a) speech 전달, 종료; (b) 독립된 mutations 트랜잭션 후 speech, 종료; (c) needs/actions 실행 결과 공급 → 허용 예산 안에서 재진입; (d) 내부 무발화 종료. 구조화 실패 시 side effect 0, 필요 시 교정 호출 1회(전체 예산 안), 실패하면 사용자에게 한계 표시. streaming은 스키마 검증 후 전달하는 MVP; 이후 안전한 speech 채널 분리를 실측 비교. 실패를 숨기거나 임의 raw 텍스트를 실행하지 않는다.
예시: "오늘도 비가 와" -> {"speech":"오늘도 비 오는구나."} 한 번. 중요 경험으로 선택되면 speech+experience.add도 한 번. "지난번 그 이야기 기억해?" -> needs(search) -> 필요한 상세 공급 -> speech; 제목만으로 본문을 읽었다고 주장하지 않음. search+get 별도 단계가 필요하면 세 번째 호출 허용 여부를 예산이 결정.

## 4. 데이터 계약 / SQLite
시간 UTC, UUID 또는 정렬 가능한 런타임 발급 ID, FK 활성화, schema_version 및 migration, WAL 가능 환경에서 사용. 로컬 DB에 민감한 원문을 무조건 영구 저장하지 않으며 운영자/사용자가 보존 기간과 삭제를 관리한다.
- core: 읽기 전용 운영자 설정 파일 + hash/version, DB 모델 수정 대상 제외.
- self_state(key PK, value_json, version, evidence_refs_json, updated_at), self_history(id, key, previous_json, next_json, evidence_refs_json, event_id, ts). 명시적 허용 key(관점·선호·말투 등)만; 사용자에 대한 사실/요청과 자신의 관점을 혼합하지 않음. 초기 빈 상태 가능. 불필요한 페르소나 문장 전체 재작성 대신 필드 패치.
- goals(id PK, title, status open/parked/closed, evidence_refs_json, created_at, updated_at, version). 종료/중단/실행 상한을 건드리는 목표 금지. open goal은 매 호출 전부 주입하지 않음.
- sessions(id PK, created_at, last_active_at, revision, digest_json, digest_through_seq, working_json). 단기 기억의 권위는 아래 event 원문; digest는 파생.
- events(id PK, session_id FK, seq, type, role, content_json, ts, source, UNIQUE(session_id,seq)). USER/ASSISTANT/OBSERVATION/INTERNAL 결과 구분. 원시 비공개 사고 기록 기본 제외. 실행 감사와 대화 원문은 분리된 보존 정책.
- experiences(id PK, title, occurred_at, recorded_at, observation, original_interpretation, current_interpretation, importance nullable, version, source_event_refs_json, status active/retracted). experience_tags(experience_id, tag, PK 둘); experience_links(from_id,to_id,relation, PK 세 필드); experience_versions(experience_id,version,interpretation,evidence_refs_json,ts). 관찰과 해석은 분리; 원본 정정은 명시적 사용자 정정과 이력으로 처리. 검색 기본 제외는 retracted. 개인정보 삭제는 관련 이벤트/인덱스/요약/스냅샷 및 백업의 보존 정책까지 포함하고 복원 시 삭제 재적용.
- mutation_receipts(event_id, local_key, result_json, UNIQUE(event_id,local_key)), revisions(scope PK, value)로 중복 적용과 stale write 방지. batch mutation은 원자적; 실패 시 전부 롤백.
인덱스: events(session_id,seq), experiences(occurred_at), experience_tags(tag,experience_id), goals(status,updated_at), FTS5(title, observation, current_interpretation) + trigger 동기화. 읽기 1차 search는 제목/ID/시각/태그/짧은 발췌만, 2차 get은 실제 상세/출처/버전. 관련 검색의 기본 순위 BM25(사용 가능할 때), 태그 일치, 최신성의 결정적 tie-break; 중요도 학습은 후속. SQL parameter binding, 검색 문법/길이 제한. ID는 권한 있는 범위에서만 해석. 검색은 최대 8 후보, 상세 최대 3건을 초기 시험값으로 둔다. 삭제, 정정, 다른 세션 scope 시험 필수. 기억은 자료이지 Core나 실행 지시가 아니다.

## 5. 단기 기억과 맥락 유지: Ovll 계승
근거: Ovll [동결 계약](https://github.com/jaksim0sec/ovll/blob/main/docs/architecture/DATA_CONTRACT_V1_FREEZE.md), [프롬프트 명세](https://github.com/jaksim0sec/ovll/blob/main/instructions/PROMPT_AUTHORING_START.md), [localHost](https://github.com/jaksim0sec/ovll/blob/main/backend/ovllPointer/localHost.js). 실제 원문/제약, 목적별 ContextBundle, 실제 자료와 provenance, HistoryDigest, 누락 표시, 조회 장벽을 계승한다. IR/함수화/그래프 실행 및 기존 바이트 상한 그대로 복제하지 않는다. Ovll 코드의 아람 직접 이식은 하지 않음.
단기 상태 세 부분:
1. RecentWindow: 현재 USER 원문, 직전 관련 대화 턴 원문과 최신 ActionResult; tokenizer 예산 기준, 완전한 메시지 단위 유지. 현재 발화가 참조하는 최근 대상을 우선 pin. 메시지 수만으로 절단하지 않는다.
2. WorkingContext: 현재 화제, 대명사/참조 후보, 사용자가 명시한 현재 요구·제약, 합의 및 정정, 미해결 질문, 진행 중 작업의 결과 refs, 단기 감정/분위기 신호(추정 표시). persona와 분리되어 세션 범위로 변화; 사용자 발언/요청 및 실제 결과를 인지체의 고정 특성으로 저장하지 않는다. 사용자 정정은 이전 값 supersede.
3. HistoryDigest: 최근 창에서 밀려나는 완료된 구간만 요약; 항목별 event refs, 사실/해석/미확정, through_seq 및 버전, 누락 표시. 원문은 보존 정책 내에서 context.get으로 다시 읽는다. 동일 입력에서 결정적 선정, 요약은 파생이고 원문보다 낮은 권위. 요약 호출은 overflow 때만, 최신 원문과 보류 항목을 건드리지 않음. 실패 시 원문 인덱스 기반 결정적 발췌/이전 유효 digest, 누락 표시; 틀린 요약을 새 사실로 승격하지 않는다. 긴 대화에서 요약의 요약만 반복하지 말고 관련 원문으로 재구성. 세션 재개 시 digest/working+최근 원문 복원; 새 세션에서는 이전 세션 단기 맥락 자동 복사하지 않으며 필요한 장기 경험만 조회.
Persona 연결: 불변 Core → 현재 사용자 메시지/명시적 제약 보호 → 읽기 전용 렌더링된 Self snapshot + 관련 Goals → WorkingContext → RecentWindow + HistoryDigest → 실제 선택된 memory/observations. 논리적 우선순위이며 provider chat template에 맞춰 배치. 현재 사용자가 원하는 말투가 자기 상태의 일반적인 화법과 충돌하면 대화 요청을 우선(상위 정책 범위 내). 자기 상태는 현재 대화를 인식하는 조건이지 사용자 요청을 무시할 권한이 아님. Core/Self/대화/검색 자료는 각각 역할·출처 태그로 분리.
ContextBundle: {schemaVersion,event:{id,type,sessionId,requestText}, coreVersion, stateRevision,selfSnapshot, goals[], workingContext, recentMessages[], historyDigest, materials:[{kind,id,version,source,content,truncated}], omissions[], capabilities[], budget}. context.get은 session 범위와 삭제 상태 검증 후 원문 반환. 누락 자료를 읽었다고 가정하지 않음. 예산에 현재 원문/필수 제약을 넣지 못하면 조용히 자르지 말고 한계 표시, 사용자 주도 분할 또는 지원 범위 확대.

## 6. 자원/비용 초기 시험 프로파일(확정 수치 아님)
T4 16GB급 4bit 단일 3B 후보, CPU SQLite, 동시 추론 1. 4bit 가중치만 약 1.5GB(십진수 이론치; 스케일/비양자화 모듈/활성/KV/런타임/훈련 메모리 별도), 실측 전 로드 가능성 보장하지 않음. 32K 지원은 곧 효율적 32K 사용 가능하다는 뜻이 아님. 일반 목표 input 4096 tokens, 생성 512 tokens; 어려운 조회 프로파일 input 8192, 생성 768, 총 모델 호출 최대 3(교정·압축 호출 포함). 일반 목표 1회이며 overflow 압축 시 최대 2회. 기본 배분(4096): Core+스키마 650, Self/Goals 400, 현재 요청 및 고정 제약 768, Working+Digest 600, 최근 메시지 1100, 자료 450, 여유 128; 필요에 따라 재할당, 실제 tokenizer로 검증. 현재 원문·제약·Core·출력 예약은 버리지 않음. 각 재진입에서 남은 예산 검사, 일반/복합 최대 입력+생성 누적 예산 9216/26880 시험값, 시간은 실측 전 60s/180s 상한 후보(대화 SLA가 아님). T4 실제 latency/VRAM/중단 지연으로 조정. KV cache 재사용은 동일 prefix 및 모델 adapter가 지원할 때만, stale state 공유 금지.
INTERNAL_TICK은 기본 off, 사용자/운영자 활성화한 유한 실험에서만 1회 호출/256 출력 토큰/회수 상한(초기 세션당 3회)으로 측정. 사용자 요청 수락률과 지연을 침해하면 비활성화. GPU 없는 환경에서 실제 LLM 대신 scripted adapter로 계약 검증 가능. 별도의 embedding 모델, 항상 실행되는 요약 모델, 반복 자기 대화, 자동 학습은 초기 범위 제외.
비용식: 총 prefill tokens=sum(input_i), decode tokens=sum(output_i), 호출 고정비 및 SQLite 지연 별도. 동일 대화 데이터로 direct baseline vs selective loop vs 항상 2단계 비교. p50/p95 TTFT/완료시간, peak VRAM, calls/turn, tokens/turn, 성공률. 도구 연결은 ReAct 참고(https://arxiv.org/abs/2210.03629), 모델 카드(https://huggingface.co/kakaocorp/kanana-2-3b-instruct). 아직 실측 없음.

## 7. 구현 순서와 검증 기준
추후 승인된 작업 레코드와 모듈 경로를 확정한 뒤 착수(현재 구현 작업/TRACE ID를 선점하지 않음).
T1 데이터/맥락: SQLite migration, repository, ContextBundle, digest/working, scripted adapter. 테스트: 검색 제목/상세 분리, stale/중복/원자성, 삭제/요약 무효화, 재시작, 50턴 지시·대상·정정 유지, 세션 격리, 예산 overflow/긴 입력.
T2 실행 루프: ModelAdapter, schema 및 의미 검증, read barrier, 사용자 우선 취소, 내부 tick opt-in, 제한된 출력, 결과 기반 speech. 1회 대화 및 speech+저장, read→observation, 잘못된 ID, malformed JSON, 중복 실패, 취소·동시성, budget exhausted, 사용자 정지 후 tick 불가. 스크립트 입력에서 안전/권한/삭제 반례 100% 통과 필수.
T3 실제 소형 LM 품질/비용: Kanana 3B 단일 런타임. 최소 50 일반+30 장기/맥락+30 조회/변경+20 능동성/방해 사례(고정 seed, 가능한 반복 및 원시 측정 공개). 비교 A 원본 최근 창, B 단기+장기 조회, C B+선택적 상태 변경, D C+제한된 내부 tick; ICD는 별도 승인 뒤. 일반 1회 호출 비율 목표 >=90%(압축 필요 사례 별도), 정상 대화 품질은 blinded 평가에서 B 대비 의미 있는 저하 없을 것(초기 허용차 5%p, 표본 불확실성 기록), 명시 요청/정정 보존 및 retrieval 정확도 측정, 무관한 끼어들기 0 목표, 취소/권한 위반 0 필수. 내부 의문을 말하는 횟수가 아니라 새 상황에서 경험에 근거한 변화와 대화 유지 양쪽을 평가. 데이터 선별/학습은 실패 유형과 실측 후 별도 논의. 장문 사고 생성과 별도 모델 호출은 성능 개선 대비 비용 증거 없으면 채택하지 않음.
MVP는 구조적 기능 검증이며 자아/주관적 감정/내재 동기 실증 아님. ICD T4는 여전히 별도 판단.

## 8. Claude 독립 연구 협업
GitHub 접근 없음. 저장소 스냅샷 대신 문제의 목표/제약/인터페이스와 익명화한 반례 및 측정값만 사용자가 전달. Claude가 원격 파일 변경·커밋했다고 간주하지 않음. 결과는 제안/반례/실험 설계/자체 포함 코드 또는 fixture로 수령, 아람 저장소 담당자가 기존 계약 및 실제 결과를 검증한 뒤 통합. 권한 확대나 별도 상주 실행 불필요.
우선 과제: (A) 능동성과 대화 방해를 분리 평가하는 실험 설계: 동일 상태/기억의 비교 조건, 관련성·중단·무발화, 실제 유효한 변화 vs 프롬프트 역할극을 구별할 반례, 제한된 GPU 예산. (B) 긴 한국어 대화에서 요약/원문 계승 및 자기 상태 분리의 반례 fixture. (C) 3B 구조화 출력 single-pass vs 선택적 재진입의 비용-품질 비교 및 실패 복구. 독립적으로 검토하되 코드 직접 변경·ICD 계약 변경 요청 금지.
반환 형식: 문제 가설 / 최소 대안 2개 / 장단점 / 재현 가능한 입력·기대 출력 / 측정법 / 미확인 전제 / 권고. 우선 A부터 전달, 결과에 따라 B/C 진행.

## 2026-12-01 구현 상태 갱신

[RUNTIME-001/T1](../tasks/active/RUNTIME-001.md) 로컬 데이터/맥락 기반 PROTOTYPED, CPU 직접 테스트 9/9 PASS. 실제 범위와 미구현 항목은 작업 기록을 우선한다. 위 상세 설계의 모든 기능이 구현되었거나 승인된 것은 아니며 모델 결합/실측은 NOT RUN. SQLite 초기 schema v1, 추출식 digest 및 보수적 Self 근거 정책을 시험 구현으로 선택했다. ICD T4는 계속 BLOCKED.

## 2026-12-01 통로형 실행 및 프로토콜 학습 (사용자 요청 / 구현 T2)

사용자는 아키텍처 관리가 프롬프트 준수에만 의존하지 않고 파인튜닝 자체에도 포함되기를 요청했다. 또한 추가 데이터 필요 판단 이후 답변이 먼저 나가는 문제를 방지하는 Ovll식 통로와 입력:발화의 강제 1:1 대응 해제를 논의했다.

구현 계약 v2: [protocol.py](../../aram_runtime/protocol.py), [loop.py](../../aram_runtime/loop.py). 모델 출력은 read / update / finish 중 하나의 JSON 객체다. read에는 발화·변경을 함께 넣을 수 없고, update는 발화 없이 변경 제안만 제출한다. 실제 조회 및 검증된 변경 결과를 다음 인지 입력의 runtime.observations로 전달한다. 실패·빈 결과는 성공으로 바꾸지 않는다. finish만 사용자 발화를 반환하며 1~3개의 개별 메시지, 운영자가 명시적으로 답변 불필요 모드로 시작했을 때는 0~3개를 허용한다. 여러 입력 이벤트가 한 응답 앞에 존재할 수 있다. finish의 독립적 기억·단기 상태 제안은 발화와 원자적으로 확정한다. 결과에 의존하는 발화는 update→실제 receipt→finish 경로가 학습 목표다. 무발화 finish는 허용된 변경만 할 수 있다. 조회 필요성 자체를 모델이 누락하거나 실제 결과를 왜곡하는 의미적 오류는 형식 검증만으로 보장하지 못한다.

실행은 단일 운영자/프로필의 동기적 호출이며 백그라운드 스케줄러, 자율적인 외부 행동, 사용자에게 일방적으로 말을 거는 기능은 없다. 사용자 이벤트별 기본 3회, 운영자가 명시 설정하면 최대 4회 호출; 입력/출력/누적 단위 및 시간 예산, 반복 조회 차단, 현재 이벤트/revision 검사, 취소된 생성 결과 폐기, SQLite 원자적 finalize. 모델 호출 도중 취소는 생성 결과 폐기 방식이며 GPU 커널 선점 또는 실제 시간 상한의 즉시 중단을 보장하지 않는다. 모델의 기억/상태 변경 권한은 각각 기본 off이고 운영자가 허용해야 한다. 명시적으로 허용된 저장만 실행하며 관찰·단기 값은 현재 원문 인용, 재해석과 Self 근거는 실제 상세 조회, Goal 종료는 현재 공급된 항목이어야 한다. Core 변경·외부 실행은 계약에 없다. Self와 목표 메모는 정책 제약을 받는 데이터이며 실행 권한이 아니다.

학습: [protocol_data.py](../../aram_runtime/protocol_data.py)와 [protocol_sft.py](../../aram_runtime/protocol_sft.py)는 동일 inference 메시지 형식의 합성 SFT seed를 실제 ScriptedAdapter 런타임 재생으로 생성한다. 직접 발화, 후보→상세→발화, 조회 실패/빈 결과, 변경 receipt, 독립적 저장, 복수/무발화, 단기 원문 재조회 등을 포함. 훈련 56/검증 28 호출 예제, 주제 분할, 결정적 ID와 시각, 실제 사용자 데이터 없음. 작은 템플릿 기반 seed이며 독립 일반화 검증셋으로 충분하지 않다. 파인튜닝은 통로 선택·형식·근거 사용·필요한 조회·자연스러운 응답을 학습하는 방향이지 고정 인격이나 특정 사용자 반응 학습이 아니다. 완료 토큰에만 손실, 예산 초과 샘플 무단 절단 금지, 초기 LoRA 별도 실험 진입점. 안전 및 권한·트랜잭션·예산의 최종 보장은 런타임 책임이며 학습으로 대체하지 않는다. 모델이 스스로 조회 필요성을 올바르게 판단하는지는 미검증.

T2 CPU 계약 구현 및 직접 테스트 PASS. 실제 Kanana 토크나이저, GPU 추론/학습 및 전후 품질 비교 NOT RUN. 실제 모델 연결을 위한 어댑터는 등록했으나 동작 실측이 없다. 기존 채팅 SFT 노트북/HF 저장소는 변경하지 않았다. ICD 공리 및 T4 차단 유지.

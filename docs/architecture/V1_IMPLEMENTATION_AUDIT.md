# Aram V1 구현 자체 검증 — RUNTIME-001/T6

2026-12-01 · 기준 main 4c501025b3c1770cf346472fc47affe3ce11bac2 · 수정 코드 869e97cebbd22bf6666476f24944487566c18d92. 원본 [50개 요구사항](COGNITION_DYNAMICS_CONSOLIDATED.md) 보존. **T6 통합 기준선 구현 및 전체 CPU 회귀 PASS, V1 전체 PARTIAL / 종료 불가.** 감사의 PASS는 각 행의 명시 범위만 뜻하고 연구 효과 전체 증명이나 사용자 승인과 동일하지 않다.

## 1. 실행 증거

- 수정 전 [CI 46578712174](https://github.com/jaksim0sec/projectAram/actions/runs/46578712174), job 142407577169, 실제 로그: Python 47/47 (0.708s), TRACE CLI PASS, Node 4/4, 실패 0.
- 로컬에 보존된 이전 T6 fixture에서 두 결함 재현: 새 세션 관찰 후 이전 unfinished turn retry status=ok; recall 적용 후 후속 budget fallback이 첫 입력 recalled=True, 다음 입력 False, journal 1회인 채 status=ok. 최신 코드의 동일 분기 확인. fixture 재현은 최신 flat-v1 전체 실행과 구별한다.
- 수정 후 [CI 46578972686](https://github.com/jaksim0sec/projectAram/actions/runs/46578972686), job 142408443570, 실제 로그: `python -m unittest discover -s tests -p "test_*.py" -v` 51/51 (0.757s), `node tools/check-infra.mjs` PASS, `node --test tests/trace-contract.mjs` 4/4, 실패 0. 최신 flat-v1 포함 전체 CPU 실행. 기존 47개 및 추가 4개 전부 통과.
- 실제 Kanana/tokenizer/LoRA/은닉 ICD·의미 품질 NOT RUN. 개인 경험으로 학습하지 않았음. 실측 CPU 통과는 합성 상태/회상/통로 경계의 검증이다.

## 2. 발견 및 수정

| 문제 | 수정 파일/근거 | 추가 회귀 |
| --- | --- | --- |
| 과거 사건 retry가 새로운 프로필 상태를 받음 | cognition.py: 이미 기록된 관찰 재시도는 최신 관찰 ID만 허용. 신규 관찰 순서는 운영자 처리 순서. | test_stale_retry_after_other_session_observation |
| 회상 journal commit 이후 재진입 budget에서 pre-recall projection으로 되돌아감 | loop.py: 아직 commit하지 않은 optional activation만 omit 가능. 확정 회상은 필수 문맥, 부족하면 실패. | test_committed_recall_never_omitted_on_reentry |
| 회상 impulse의 arousal 재구성에 Δq 항 누락 | dynamics.py: Snapshot.impulse에 실제 비평활 event-specific (v,a) 보존; cognition.py contribution에서 재사용. idle은 None. | test_event_trace_retains_drive_change_arousal |
| 모델 호출 준비 중 DB revision 변경 시 오래된 bundle dispatch 가능 | loop.py: dispatch 직전 revision 검사. 단일 동기 실행 기준이며 다른 연결과 검사/호출 사이 race를 완전히 제거하는 보장은 아님. | test_revision_change_before_dispatch_rejected |

기존 SQLite table, flat-v1 및 JSON 호환, 모델 read-only cognition opt-in, 상태 수치 소유권, 사용자 권한·예산 경계 보존. 합성 journal은 현재 구현으로 재생하므로 impulse 수정 전 DB의 재생 결과가 달라질 수 있다. 실제 개인 데이터·학습 trajectory의 불변성과 정책 변경에 대한 명시적 version/migration은 아직 보장하지 않으므로 데이터 정형화 전에 확정해야 한다. 회상은 dispatch 직전 기록되며 외부 모델의 실제 처리 성공을 의미하지 않는다. 외부 모델 호출 실패와 취소의 정확한 activation receipt 정책, 프로세스 간 원자적 실행 및 이전 반환 응답의 삭제는 남은 제한이다.

## 3. 50개 요구 전수 대조

PASS 7 / PARTIAL 27 / NOT RUN 16, 총 50. 각 행의 요구명은 원본 R ID를 참조하고, 구현 또는 관측된 증거와 남은 검증을 분리한다. 미착수/연구 후보는 실패로 위장하지 않고 NOT RUN으로 기록한다. 수학·정책 후보 전체를 강제로 V1 확정 계약으로 바꾸지 않는다.

| ID | 판정 | 구현/검증 근거 | 잔여·한계 |
| --- | --- | --- | --- |
| R01 | PARTIAL | dynamics.py / cognition.py: 경험에 따른 q/e/M 및 회상 입력 변화; 고정 감정 행동 라벨 없음 | 실제 모델의 새 상황 판단·선호·가치 변화 쌍둥이 검증 없음 |
| R02 | NOT RUN | 수동 Observation idle은 상태 계산만; 자동 스케줄러 없음 | 공리 B의 새로운 인지 발생 및 제한된 idle 인지 비교 미구현 |
| R03 | PARTIAL | Snapshot q/e/mood 및 impulse; 감정 종류 분류 없음 | 전체 본능별 변화량·궤적 인터페이스 미정형 |
| R04 | PARTIAL | Drive/Dynamics 및 test_drive_and_idle, test_long_bounded | 명시된 합성 단위·임시 계수만 검증; 실제 시간/본능 목록·범위 계약 미확정 |
| R05 | NOT RUN | 독립 operator Observation.fulfillment/progress 입력 허용 | 행동→독립 결과 관찰→본능 충족의 실제 폐루프 및 절제 없음 |
| R06 | PASS | test_expectation_and_reversal: 동일 음의 결과와 다른 과거 기대의 error 비교 | 합성 수학 기준선 한정; 실제 모델의 의미 영향은 R36 |
| R07 | PASS | test_drive_and_idle, test_expectation_and_reversal: idle·빠른/느린 역전 순서 | 합성 단위의 기계적 필터 성질만 검증 |
| R08 | PARTIAL | Dynamics outcome/error 분리; 반복 음의 결과 성분 유지 수식; 이전 산술 탐침 | 실제 런타임에서 장기 기대 수렴 및 독립 결과의 구분을 더 직접 검증 필요 |
| R09 | PARTIAL | Observation.progress/fulfillment는 측정값; 고정 사건 종류→가치표 없음 | 의미 관찰·목표별 근거, signed progress, 중복 계산 검증 없음 |
| R10 | PARTIAL | 측정 Observation은 운영자 전용, flat/JSON mutation allowlist에서 수치 상태 쓰기 없음 | LLM의 상태 독립 사건/목표/근거 관찰 스키마와 정확성 검증 없음 |
| R11 | PARTIAL | Store 원문/원래 해석/현재 해석 분리·버전 테스트 | 상태 독립 관찰의 의미·불확실성 추출, 사실 정정의 전체 전달 미구현 |
| R12 | PARTIAL | test_sparse_expectation, 관측 조합과 주변키/수축 | 분산·시간·근거별 통계/정책 버전 및 대규모 저장량 측정 미완 |
| R13 | NOT RUN | 사건 전 E 계산 구현, 미래 예상 별도 엔티티 없음 | pending prediction의 등록·해소·취소·exactly-once 미구현 |
| R14 | NOT RUN | target tuple에 종류 문자열 보관 가능 | unknown/other 설명·근거/독립 사례/승격 검증·alias/rollback 미구현 |
| R15 | PARTIAL | Store self.patch 독립 세션 근거 테스트, 감정으로 Self 직접 수정 없음 | 느린 학습 파라미터 및 경험 기반 성격 변화 미검증 |
| R16 | PARTIAL | 기존 read/update/finish, 0~3 발화, 예산·취소·stale 검사; stale cognition retry 수정 | 제한 idle tick/전역 개체 single-step 없음; Lock은 Runtime instance 단위 |
| R17 | PARTIAL | flat-v1 통역, 내부 v2 유지, 원문/버전/receipt/alias 검증 12개 PASS | 실제 tokenizer 비용, 평면 SFT 및 모델 형식/의미 준수 NOT RUN |
| R18 | PARTIAL | WorkingContext/Goal은 명시 메모; 질문 완료 Boolean 인지 모델 없음 | 호출 간 연속 관심 상태 z 및 새 단서에 따른 의문 재구성 미구현 |
| R19 | PASS | 설계·코드가 회상/실행 경로를 G/H 의미 변성으로 주장하지 않음; ICD 차단 보존 | 책임 구분 원칙 한정; 의미 인과 효과는 미실측 |
| R20 | NOT RUN | 은닉 G/H 저랭크 후보 문서만 존재 | 실제 모델 결합/학습·중립 가산 비교 미구현; T4 BLOCKED |
| R21 | NOT RUN | CognitionV1 journal은 d/q/e/mood만 재생, z/KV 동일시 없음 | 지속 인지 z 및 읽기·갱신 헤드 미구현 |
| R22 | PARTIAL | test_delete_recall_suffix_and_replay, test_purge_raw_source_and_reopen, test_reinterpret_invalidation_and_model_write_boundary | 독립 합성 journal만 clean replay; 전체 파생 상태·raw/응답·z·학습 삭제 범위 미검증 |
| R23 | PARTIAL | Dynamics q=0 초기 중립, boundedness; 실험 중 모델 가중치 변경 없음 | LLM logits 동일성/유계 G/H·일반 능력 비열등성 NOT RUN |
| R24 | PASS | 런타임 기준선 명시, 잔차/의미 어댑터 구현하지 않음, 독립 목적 보존 | 설계 경계 보존 한정; 학습 비교 R49 미실시 |
| R25 | NOT RUN | 통합 문서 §7/§15 독립 과업과 정보 가치 기준 정의 후보 | 실행 가능한 세계/오라클/환경 효용·누설 사전검증 없음 |
| R26 | PARTIAL | SQLite cognition_steps에서 관찰에 따른 도달 q 재생 | 버전 고정 trajectory export 및 실제 모델 실험 전달 계약 없음 |
| R27 | PARTIAL | 역전 테스트와 감정 숫자 출력 금지; 기존 SFT는 protocol 중심 | 실제 상태 궤적과 표현/의미 학습의 연속 데이터·평가 없음 |
| R28 | NOT RUN | 데이터 분포 추출 절차는 문서에 기록 | 상태 도달 분포 수집/희귀 층화/누설 방지 분할 미구현 |
| R29 | NOT RUN | protocol SFT seed 분할 테스트만 존재 | 상태 대조/비표출/표현 다양성 및 일반 과업 평가 데이터 없음 |
| R30 | PARTIAL | CognitionV1 fast/slow/drive 구간 힌트, 수치 모델 출력 금지 | 변화량 힌트 및 L/N·힌트 제거 실험 없음 |
| R31 | PARTIAL | ranking_score 단위 시험, 의미 후보 제한, 명시 검색 분리/쿨다운 | 같은 실제 후보의 상태 교환 E2E/관련성·다양성 품질 검증 필요 |
| R32 | PARTIAL | Recall impulse, 실제 모델 입력 직전 activation, retry·budget 테스트; 각성 누락 수정 | 상태와 사건 기여 재생은 있음; LLM 내부 실제 채택·가변 재평가 흔적 검증 없음 |
| R33 | PARTIAL | 원문·원래 해석 보존, current version 수정 및 후속 회상 무효화 | 근거 기반 재평가/가변 전하 및 사실 정정의 포괄적 통합 미완 |
| R34 | PARTIAL | 사건당 recall 1회, 2개 선행 observation 쿨다운, 유계 impulse, 검색 관련성 | 장기 양방향 폐루프 스트레스/다양성 미검증 |
| R35 | NOT RUN | 일반/회상 경로 opt-in 가능, 별도 실험군 설계 | 회상 편향-only/전하-only/양방향/ICD 동일 조건 비교 없음 |
| R36 | NOT RUN | 관찰 전후 기계적 회상 상태 변화는 단위/E2E fixture 검증 | 실제 LLM 의미 차이의 인과 개입·절제/내용 측정 없음 |
| R37 | NOT RUN | 합성 수식 및 경계 테스트 일부 | 사전 정의 용량-반응 탐침·신뢰구간·피드백 절제 없음 |
| R38 | NOT RUN | 쌍둥이 발산 실험 계획 보존 | 실제 동일 모델 비교 C0–C3, 강제 선택/일반화 실험 없음 |
| R39 | PARTIAL | Core 우선, opt-in read-only, 금지 mutation, budget/cancel, dispatch revision 검사 | 운영자 전체 초기화 계약 및 프로세스 간 완전 격리 없음 |
| R40 | PARTIAL | 기존 SQLite/FTS/경험 해석 버전/선택 mutation 및 삭제 회귀; opt-in journal replay | 인지 모드 모델 mutation 제한, 모든 간접 파생/정정 삭제 및 정책 migration 미완 |
| R41 | PASS | 기능적 인지 동역학 기준선으로 명시, 실제 의식/감정 실증 주장 없음 | 문서·검증 해석 원칙 한정 |
| R42 | PASS | ICD-001 기존 J2 FAIL 및 T4 BLOCKED 유지; 이번 수정은 Runtime/test 범위 | 이전 결과 및 차단 보존 한정 |
| R43 | NOT RUN | steering/soft prompt 후보 보존 | 실제 동일 예산 및 q=0 대조 없음 |
| R44 | PARTIAL | 사용자 구성 지원, GPT 양쪽 개발, Claude 검토; TRACE scope·lease와 main 반영 | 버전 고정 trajectory handoff 미완 |
| R45 | PARTIAL | 운영자 합성 elapsed/fulfillment/progress, unknown은 idle로 처리 | 실제 독립 신규성·의미 진척/근거·불확실성 산출 미구현 |
| R46 | PARTIAL | 기억별 raw hidden state 저장/개인 가중치 학습 없음, synthetic-only journal | z/checkpoint·모델 버전 교체·clean rebuild 정책 검증 없음 |
| R47 | PARTIAL | 관찰/recall 분리, 생성 전 상태 확정, retry/continuation/dispatch revision 회귀 수정 | 동시 프로세스 원자적 선점/실제 model consumption 관측 및 후속 파생 증명 미완 |
| R48 | NOT RUN | Core에서 정상 과업 우선, 감정이 권한 변경 못 함 | 실제 한국어·사실 정확도/비열등성 비교 없음 |
| R49 | NOT RUN | 독립 목적 및 q 정보 가치 조건 문서 보존 | context/RAG/summary/q/shuffle/oracle 실험 없음 |
| R50 | PASS | 임시 기준선·제안·실측 및 실패 상태 분리; 이번 50개 감사 기록 | 문서 추적 원칙 한정; 구현 완료를 뜻하지 않음 |

## 4. V1 판정 및 다음 실행 기준

기본 CPU 런타임은 작동한다. 전체 V1을 완료 처리할 수 없다. 50개 중 PASS는 합성 기준선이나 원칙 보존 범위뿐이며 학습 후 검증해야 하는 주장도 포함한다. 연구 후보를 모두 구현하기 전에 V1의 실제 실행 인터페이스를 고정할 수는 있으나 다음 **실행상 누락**을 숨기면 안 된다.

1. 우선 V1 관찰 경계: 모델/독립 세계의 관찰·근거·unknown을 실제 measured observation으로 연결. 모델은 감정/상태 수치 자체를 쓰지 않음. 상태 갱신 전후/실제 근거와 time unit을 고정.
2. 기대/기억: 특정 미래 사건의 pending prediction과 일반 기대 분리, 기타/불명·사건 승격 기준의 실제 처리 경계. 회상 전후의 source/activation·상태/정책 버전 일관성, 전체 파생 상태 삭제/정정 및 reset; 명시 조회 유지. 현재 cognition 모드의 모델 mutation 제한은 제거 전 provenance·재생 및 권한 회귀가 필요.
3. 학습 입력의 전제: versioned replay/trajectory 인터페이스, 독립 환경에서 결과와 행동 비용·정답 확인. q 효용 검증 및 q-only/shuffle·history/RAG 대조를 실제 실행한 뒤 학습 데이터 정형화. 평면/JSON paired 데이터는 다음 단계. z 및 은닉 G/H는 학습·검증 목적과 승인된 결합 구조가 정해지기 전 임의 구현하지 않음.
4. 실제 모델/최소 학습 후 동일 맥락/다른 상태의 인지 내용 및 정확도 검증, 회상 경로 절제와 일반 과업 비열등성. ICD-001 J2 FAIL/T4 BLOCKED 그대로 유지.

작업 상태 RUNTIME-001/T6 PARTIAL 유지. 이전 20개 전체 회귀 및 TRACE 검증은 이번에 PASS로 해소했다. 위 실행상 누락과 연구 검증을 별도로 관리하며 새 모델, 학습 정책, 사용자 역할을 임의 변경하지 않는다.

## 5. Follow-up execution audit (2026-12-01)

Code [be045650](https://github.com/jaksim0sec/projectAram/commit/be045650a06e8ca0a9da06bca63721071bd9d322), [CI 46580123098](https://github.com/jaksim0sec/projectAram/actions/runs/46580123098): actual logs Python 62/62 PASS, TRACE CLI and Node 4/4 PASS. Prior 50-item audit is retained as historical evidence; the four previously NOT RUN requirements R13/R14/R25/R49 now have partial executable evidence. Current scope-adjusted total: PASS 7, PARTIAL 31, NOT RUN 12, with all other prior classifications preserved.

| Requirements | Updated verdict | New evidence | Remaining limitation |
| --- | --- | --- | --- |
| R10,R11,R45 | PARTIAL | Flat source-only observation adapter; exact quote and unknown validation; independent measurement boundary | Actual semantic extraction and truth verification not tested |
| R13 | PARTIAL | Persisted prediction registration/frozen expectation/resolution/cancellation/duplicate protection, verified | No due-time handling or real-world outcome matching |
| R14 | PARTIAL | Other/unknown evidence, independent session minimum, reviewed promotion and rollback, verified | Semantic coherence, predictive benefit and held-out classification are operator attestations, not independently measured |
| R22,R39,R40,R46,R47 | PARTIAL | Versioned replay, correction/reset, conservative prediction/recall invalidation and review provenance, verified | All indirect model outputs/mutations, z/checkpoints, process isolation and external copies not covered |
| R26,R44 | PARTIAL | Versioned synthetic trajectory export and actual runtime handoff to toy-world probe | Actual model training handoff, leakage-safe data split and immutable dataset manifest remain |
| R25,R49 | PARTIAL | Independent objective, q/shuffle/no-history/compact/full-history controls, measured 64 trials | Constructed toy setting, no unique q advantage or held-out generalization; actual LM and RAG comparisons not run |

The independent synthetic probe (64 trials, seed 41) measured mean utility q = compact history = full history 0.593147, no history 0.203252, shuffled q 0.268234 and stop 0. The outcome objective is independent of state, but the chosen environment and drive mapping make q a sufficient history summary by construction. Do not infer learned cognition, a unique benefit over summary, or generalization. Actual model/learning remain NOT RUN. The runtime boundary prototype is now executable; the full V1 completion gate is not met. The pending tasks in the previous section are narrowed accordingly, not erased. [Task record](../tasks/active/RUNTIME-001.md).

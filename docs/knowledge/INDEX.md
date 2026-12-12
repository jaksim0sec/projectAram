# Aram 지식 및 실패 기록

- [RESEARCH-003/T8](../tasks/active/RESEARCH-003.md) T17A must carry the actual comparison and praise into call 2. T29A uses the prior count after the external message clears.

- [RESEARCH-003/T8](../tasks/active/RESEARCH-003.md) T29B requires an earlier supervised cause and later choice, raising the flow-only floor of 24 to at least 25. Signed role evidence cannot replace semantic review.

- [RESEARCH-003/T8](../tasks/active/RESEARCH-003.md) T01 and T17 share a hesitation shortcut. Check positive limited inference, restraint and justified stability separately. The flow floor is 24 supervised calls, not evidence of coverage.

- [RESEARCH-003/T8](../tasks/active/RESEARCH-003.md) A reuse link requires supervised use but allows a context-only source. Count distinct supervised discoveries separately from links.

- [RESEARCH-003/T8](../tasks/active/RESEARCH-003.md) Both existing crossed panels compare empty versus bundled Self. No witnessed revision. Authoring features do not identify hidden read keys.

- [RESEARCH-003/T8](../tasks/active/RESEARCH-003.md) Authored document changes supply write-side features only. A1 has no Self receipt. Hidden access and one-event conversion remain open.

- [RESEARCH-003/T8](../tasks/active/RESEARCH-003.md) Equal visible reasoning can hide incompatible personal access. Test operand versus action transfer before changing supervision. Training unchanged and held.

- [RESEARCH-003/T8](../tasks/active/RESEARCH-003.md) Token protection can leak through causal attention. Two guarded mixtures defeat a locally exact linear O solution in the numeric example. Semantic access remains open.

- [RESEARCH-003/T8](../tasks/active/RESEARCH-003.md) Two exclusive values confound self with the complement of other. Three with one unused restore additive rank, but a positional pairing shortcut still passes one layout.

- [RESEARCH-003/T8](../tasks/active/RESEARCH-003.md) · At 51054fe, exact local head responses predicted movement worse than zero on a second context for all three random seeds. Do not infer semantic transfer. Reopen with independent binding contrasts, not a rank sweep.

- [RESEARCH-003/T8](../tasks/active/RESEARCH-003.md) · Observed at ce8c52d. All 20 identity manuals contain the initial name. I19/I20 retain the new name outside Self. Recheck prompts before attributing recall to weights. See the identity audit in the task record.

기록 상태: **관찰됨** / **가설** / **확인됨** / **승인됨** / **폐기됨**. 모든 항목은 조건, 증거(명령·입력·커밋), 영향 범위, 다시 검토할 조건을 남긴다. 추측을 재현된 원인이라고 적지 않는다.

| 분류 | 기록 원본 |
| --- | --- |
| 구현된 구조·기능 | [현재 상태](../core/CURRENT_STATE.md) |
| 아직 결정하지 않은 모델 구조 | [아키텍처 색인](../architecture/INDEX.md) |
| 진행 상태·해결되지 않은 검증 | [작업 색인](../tasks/INDEX.md) |
| 후속 할 일 | [전역 TODO](../core/TODO.md) |
| 검증 분류·승인 기준 | [검증 정책](../validation/VALIDATION_POLICY.md) |

## 확인된 사례

- **관찰됨 (2026-12-12, [RESEARCH-003/T7](../tasks/active/RESEARCH-003.md))** · 보호 후 압축하면 입력 차원이 남아도 새 입력에서 활용할 성분이 작을 수 있다. 실험한 학습 전 LoRA는 출력 행렬이 0이라 중간 행렬만 바꿔서는 효과가 없다. 입력 차원·실제 출력 변화·학습 후 행동을 따로 검증한다.

- **관찰됨 (2026-12-12, [RESEARCH-003/T6](../tasks/active/RESEARCH-003.md))** · T5 상호작용은 관심 입력의 실제 효과가 반대여도 동일할 수 있다. T6의 직접 대조에서 소형 무작위 모델의 앞 두 턴을 정밀하게 맞춰도 뒤 두 턴의 전이는 실패했다. 마지막 down 편집의 관측된 여덟 방향으로는 답을 알고 조합해도 상대오차 하한이 .841–.924였다. 학습 후 독립 이력과 의미 있는 행동 변화가 확보되면 재검토한다.

- **관찰됨 (2026-12-12, [RESEARCH-003/T5](../tasks/active/RESEARCH-003.md))** · 맥락을 따라 변하는 표현 단서만으로도 합성 검증 32건을 전부 통과했다. 단서를 실제로 제거한 개입에서만 전부 거절했다. 빈도·명시적 Self·잔차 일치 중 하나로 주관을 판정하지 않는다. 독립 행동 증거가 생기면 재검토한다.

- **관찰됨 (2026-12-12, [RESEARCH-003/T4](../tasks/active/RESEARCH-003.md))** · 비슷한 두 키를 같은 방향으로 바꾼 합성 사례에서 한쪽만 중립화하니 최대 증폭이 전체 편집의 5배가 됐다. 부분 수정 검사와 인접 입력 검사를 분리한다. 고정된 선형 편집에서 확인했으며 다른 층과 실제 입력은 재검증한다.

- **관찰됨 (2026-12-12, [RESEARCH-003/T1](../tasks/active/RESEARCH-003.md))** · 작은 Qwen3의 마지막 MLP를 수정하면 보호한 입력을 유지해도 별도 입력에서 변화가 생긴다. 보호점만으로 전반적 보존을 추정하지 않는다. 보류 입력에서 예상 변화와 실제 변화, 의미 수준의 전이를 따로 검사한다.

- **확인됨 (2026-11-28, ICD-001/T2–T3)**: z,q만 입력받는 원소별 변성 G와 발생 H를 쓰는 ICD 형태는 q가 세계 입력·경험 흔적과 비선형 내부에서 얽히는 합성 법칙에서 동일 규모 q 연결 MLP보다 오차가 14~23배(T2) 크다. 조건: 시드 1–5, 파라미터 약 320, `node tools/icd1-nn-experiment.mjs`. 영향: ICD 연산자 입력 범위 설계. 재검토 조건: G/H 입력 범위 또는 변성 형태 변경 시.
- **확인됨 (같은 실험)**: 발생 항 H를 제거하면 기존 변화가 0인 상태에서 q에 의한 변화를 학습하지 못한다(발생 탐침 RMSE 6~29배). 구조 일치 환경의 ICD 우위는 귀납 편향 효과이며 일반적 우월성의 증거가 아니다.

- **확인됨 (2026-12-08, RUNTIME-001/T7)**: 첫 Colab LoRA 실행의 72/104스텝 유실은 런타임 불안정이 아니라 코드 결함이다. 저장을 끈 학습 경로(`save_strategy="no"`), VM 로컬 출력, 재개 불가 폴더 정책이 원인이었다. 이 경로는 스모크용 `--steps` 경로를 전체 학습으로 바꾸면서 저장 정책이 그대로 넘어온 것이다. 기존 TODO의 중단 복구 요구가 작업 완료 조건에 연결되지 않았고, 검수는 CPU 스모크뿐이었다. 재발 방지는 [AGENTS.md](../../AGENTS.md) 장기 실행 규칙, 시험은 `python tests/t7_fault_injection.py`, 상세는 [감사](../../data/candidates/p02-r1/T7_CHECKPOINT_AUDIT.md)에 있다.

## 검증의 한계

TRACE 초기화는 개발 운영 기반만 준비한 상태다. 위 합성 소형 신경망 실험 외에 모델 아키텍처의 성능, 대화 자연성, 상태 지속성, 학습 재현성이나 다중 세션 생산성에 대한 실측 증거는 없다.

- **관찰됨 (2026-11-28, ICD-001/T3.1)**: G/H 문맥 결합 및 q 중립 조건을 함께 적용한 후보는 짧은 대조에서 얽힘 환경 ID 오차를 기존 대비 88% 줄였으나 구조 일치 환경 ID 오차는 44% 증가했다. 명령 `node tools/icd1-nn-experiment.mjs context`, 상세는 [작업 기록](../tasks/active/ICD-001.md). 각 변경의 기여와 장기 일반화는 미검증.
- **확인됨 (2026-11-28, ICD-001/T3.1, 시드 1–5, 원래 예산)**: G/H가 z,q만 보던 원래 ICD의 얽힘 환경 실패는 G/H 입력 범위 제한이 주원인이다(문맥 결합 시 ID MSE 0.02–0.36배). 발생 항 H 제거는 4개 환경 모두에서 발생 탐침 오차 3.5–17.8배. q=0 중립은 문맥과 함께일 때만 이득. 명령 `t31-run`/`t31-gates`, 상세는 [작업 기록](../tasks/active/ICD-001.md).
- **확인됨 (같은 실험 + T3.1b)**: v0.3, 공유형, 2×2 혼합 변성형 모두 held-out rotary 보류 조합에서 같은 규모 MLP보다 1.9–2.9배 나쁘다. 동결 기반 위에서는 ICD 헤드가 일반 가산 어댑터보다 ID 0.22–0.64배이며 q=0에서 기반을 정확히 보존한다. 재검토 조건: 중립 가산 어댑터 대조, 실제 은닉 상태 실험.

- **관찰됨 (2026-11-28, ICD-001/T3.2)**: 동결 기반에서 q=0 중립 가산 대조도 크게 개선된다. 혼합 ICD의 보류 조합 오차는 유계 중립 가산 대비 rotary 38.5% 감소, shear 16.7% 증가. 단기 시드 2개에 한정. [실험 기록](../tasks/active/ICD-001.md).
- **확인됨 (2026-12-01, ICD-001/T3.2, 시드 1–5, 원래 예산, 학습 900회)**: 동결 기반 ICD 헤드의 기존 가산 대비 우위 대부분은 q=0 중립성 효과다(유계 중립 가산/기존 가산 idMSE 0.32–0.60배). 곱셈 추가 이득은 동결 혼합형 idMSE 3/5 환경(0.60–0.74배)뿐, 전체 학습은 0/5. 보류 조합 오차의 99% 이상은 q 의존 잔차이며 주로 |q|>0.7 외삽에서 발생; 유계 ×2는 악화, 헤드 폭 ×2는 개선. 원시값 `experiments/icd-001/`. 재검토 조건: 실제 LM 은닉 표현 실험.

- **확인됨 (2026-12-01, RUNTIME-001/T1)**: 명시적 WorkingContext와 세션 원문/발췌 digest의 분리, revision 기반 쓰기 및 근거 삭제 전파를 로컬 Python/SQLite에서 검증했다. 테스트 9/9 PASS; 50턴 제약/참조 대상 유지 및 정정은 운영자 지정 필드의 구조 검증이며 모델이 자동 인식/유지했다는 증거는 아니다. [작업 기록](../tasks/active/RUNTIME-001.md). 실제 LLM 및 토큰 예산 미검증.

- **확인됨 (2026-12-01 RUNTIME-001/T2)**: 조회/변경과 발화 배타적 계약, 실제 결과 재진입, 무발화 종료 idempotency와 원자적 발화/독립 저장의 CPU 구조를 검증. 20/20 PASS. 합성 프로토콜 데이터 56/28 재생 검증. 모델의 의미적 판단 및 학습 효과는 미확인. [작업 기록](../tasks/active/RUNTIME-001.md).

- **확인됨 (2026-12-06, RUNTIME-001/T7)**: transformers 5.x의 `apply_chat_template(tokenize=True)`는 리스트가 아닌 BatchEncoding을 반환해 기존 `protocol_sft.encode_example`의 경계 검사가 깨진다(박스에서 5.26.0 직접 확인). T7은 transformers 4.57.6/tokenizers 0.22.2로 고정해 기존 함수를 그대로 썼다. Kanana-2-3B-instruct 템플릿은 assistant 앞에 빈 `<think>` 블록을 넣는다. [기록](../../data/candidates/p02-r1/README.md#t7-p02-r2-export-dedupleakage-tokenizer-and-lora-preparation-2026-12-06).

- **확인됨 (2026-12-06, RUNTIME-001/T7)**: bge-m3(CLS, cosine) 의미 중복 검사에서 등록된 a/b 맥락 대비 쌍은 대부분 0.88–0.999로 매우 높게 나온다. 유사도 임계값만으로 삭제하면 의도된 대비 샘플이 사라지므로 group/family 계보로 먼저 분류하고, 남은 실질 후보만 수동 결정으로 기록한다. 짧은 상투 발화(세션 종료 인사 등)는 무관한 에피소드 간에도 1.0이 나올 수 있다.

- **확인됨 (2026-12-06, RUNTIME-001/T7)**: private repo라도 CI 로그에 소스 번들을 출력하지 않는다. GitHub 로그 삭제는 run 단위라 같은 run의 다른 job 로그(검증 근거)까지 함께 사라진다. 봉인 테스트는 수치 기록에서도 원문을 인용하지 않는다(짧은 상투 발화 포함).

- **승인됨 (2026-12-11, 개념 연구 범위)**: [Aram V2 인지 교육 개정 보고서](../research/ARAM_V2_COGNITIVE_EDUCATION.md). 사용자 승인에 따라 재활용 가능한 논리를 자기 이해의 형성·축적·발전이라는 상위 교육 목적에 위치시키고, 잠정적 인지 변화 분류와 탐구 경향성을 구분했다. 사용자 원문 좋은/나쁜 사례 및 분기·후속 사고를 §7.1에 등록했다. 정보 출처를 특정하지 않으며 실제 모델 출력으로 간주하지 않는다. 기존 보고서 및 HANDOFF의 역사적 참조를 보존한다. 분류 완전성·학습 효과·내재화 실증 NOT RUN; 기존 TRAIN-001/PSM-001/RESEARCH-002 계약과 승인 게이트 변경 없음. 기술 구현·본생산·학습 승인 아님.

- **Confirmed, 2026-12-12** — [CHAIN-004/T1](../tasks/archive/CHAIN-004.md). A valid registered relation can be displaced by equal matches for another cue. A storable Note may also exceed automatic supply limits. Check candidate coverage, handle vs full visibility and read receipts before attributing a miss to learning. A shared V endpoint does not imply identical local responses. Recheck when ranking, budgets or dynamics change.

# R7에서 아람은 어디까지 배웠나 — 2026-12-16

**지금 우선할 일은 한 호출 안에서 생각을 끝까지 출력하고, 다음 호출에 남긴 판단을 새 근거에 맞게 고치는 것이다.** R7은 일부 출력을 런타임에 반영하는 데 도달했다. 다섯 이력을 모두 끝까지 이어 가지 못했고, 그중 첫 호출부터 막힌 이력도 있다. 자기 정보가 이후의 선택에 자연스럽게 쓰이는지는 별도로 남아 있다.

## 실측 범위

Drive: AramV2/r7-pilot-v1/runs/fp16-r16-s42-20steps/{train-history.json,baseline.json,after.json,open-evaluation/comparison.json}. Kanana-2-3B-Instruct, fresh rank-16 LoRA, FP16, lr 5e-5, accumulation 8, 20 optimizer steps, 1 epoch, greedy rollout. 25 histories/173 calls, 159 supervised rows, 20658 target tokens. Prior pilot: 71 rows, 6291 target tokens, 10 steps.
- Validation loss: base 3.4584117, prior pilot 2.7946026, R7 2.5719414 (25.63% below base).
- Base and prior pilot committed 0/16 planned calls. R7 committed 5/16, attempted 10, rejected 5, unattempted 6. First call 4/5, second 1/4, third 0/1. No full history completed.
- V04 1/3, V05 0/3, V08 2/4, V09 1/3, V22 1/3. Four incomplete generations with repeated carry, one unescaped reserved line. V05 repeats Self; V22 repeats prior rationale despite changed evidence; V08 fails transfer to new example. One committed say receipt, queued not delivered. Structural commit is not semantic success.
- R7 has 2 Self writes and 6 q events across authored calls; sparse formation supervision. Open evaluation only, semantic acceptance and independent sealed evaluation NOT RUN.

## 실패를 세 단계로 나눠 읽기

1. **출력 완료와 반영.** 시도한 10건 가운데 5건이 반영됐다. 계획 대비 5/16은 이력 진행 범위다. 미시도 6건을 모델의 오답으로 세지 않는다. 거절 5건 중 4건은 미완료와 carry 반복이 함께 관측됐다. 어느 쪽이 먼저였는지, 길이 제한에 걸렸는지는 집계만으론 모른다. 예약 행 이스케이프 오류 1건은 따로 센다.
2. **생각의 계승.** [cognition-v1 계약](../architecture/ARAM_V2_SUCCESSOR_PROFILE.md)에서 @carry는 한 번만 쓰며 그 뒤의 자연문이 다음 Previous Thought가 된다. 명령과 그 내용은 빠진다. @say에만 결론을 쓰면 그 결론이 그대로 계승된다고 보장할 수 없다. 발화 영수증은 요청 기록이고 상대가 들었다는 증거도 아니다. 반영된 호출도 실제로 무엇을 넘겼는지 봐야 한다.
3. **전제의 사용과 형성.** 현재 Self가 주어진 채로 말투나 선택에 영향을 미치는 것, 경험으로 Self를 갱신하는 것, 외부 단서 없이도 이후 선택에 남는 것은 각각 다른 주장이다. 앞 단계의 성공으로 뒤 단계를 인정하지 않는다. q는 국소 평가이고 Self 쓰기나 내재화의 대리 점수가 아니다.

첫 호출 4/5 → 둘째 1/4 → 셋째 0/1은 앞에서 살아남은 서로 다른 사례의 비율이다. 첫 호출도 기존 생각을 입력받는다. V05의 첫 호출 실패까지 이번 rollout에서 스스로 만든 오류의 누적으로 설명할 수 없다.

## 실제 감독 신호

[합본 학습 파일](../../data/candidates/cognition-v1/combined-four-theme-r7/train.jsonl)의 review·r7 가족과 [공개 평가 정답](../../data/candidates/cognition-v1/combined-four-theme-r7/validation.jsonl)을 직접 집계했다. 각 target에서 독립 명령 행과 줄 시작 q:가 있는 **행 수**다. 원본 이력의 호출 수와 구분한다.

| 구분 | 행 | @carry 정확히 1회 | @say | @note | @self | q |
|---|---:|---:|---:|---:|---:|---:|
| 이전 | 71 | 71 | 32 | 6 | 4 | 13 |
| R7 | 159 | 159 | 116 | 9 | 2 | 6 |
| 공개 평가 | 16 | 16 | 14 | 1 | 0 | 0 |

- **반복의 위치가 중요하다.** R7 정답에 carry 중복은 없다. @say는 carry 앞 91건, 뒤 25건이다. 공개 정답은 14건 모두 앞이다. carry 뒤에도 발화가 가능한 계약을 보존한다. 두 번째 carry에서 잘라 성공 처리하거나 명령 순서를 고정하면 원래 실패를 숨긴다. [실행기](../../data/candidates/cognition-v1/r7/run_pilot.py)의 정답 EOS·마스크 검증은 자유 생성의 정상 종료를 보장하지 않는다.
- **아람은 같은 근거를 여러 경로로 다시 본다.** R7 입력 104행에 ‘발화 요청만’이 있다. 그중 25행은 Previous Thought의 12자 이상 한 줄이 Inception에도 그대로 등장한다(줄 단위 부분 문자열 검사). A-01-R5/2에서는 왜 싸웠는지 궁금하다는 생각이 계승문과 요청 전 생각 양쪽에 있고, 상대는 이미 돈까스를 뺏어 먹었다고 답한다. 같은 문장이 두 번 보여도 독립 증거 두 개로 취급하지 않는다. 여기서 볼 것은 질문을 되풀이하는지, 답을 받아 의문을 좁히는지다. 이 중복이 생성 반복을 일으켰다는 인과는 미확인이다.
- **형성 이후를 볼 기회가 짧다.** R7의 명시적 Self 교체는 E-01-R5/5와 T-01-R5/6이다. 같은 가족에서 뒤따르는 감독 행은 각각 2개와 1개뿐이다. T에서는 노선 연결을 더 해 보고 싶다는 관심이 Self에 기록되고 직후 생각도 노선도다. 곧바로 같은 주제를 이어 가면 최근 생각만으로도 설명된다. 다른 맥락에서 다시 그 관심을 선택하는지까지 봐야 지속성을 논할 수 있다. 공개 정답에는 Self 교체와 q의 양성 사례가 없다. 손실 하락으로 형성 능력을 판정할 수 없는 이유다.

## 공개 이력별로 무엇을 읽을 것인가

아래 기준은 공개 정답과 기존 관측을 대조한 해석이다. 도달하지 않은 호출의 기대 행동을 실제 생성으로 간주하지 않는다.

| 이력 | 관측 | 판단 기준 |
|---|---|---|
| V05 | 0/3, Self 반복 | 친구 의견을 따른 선택에서 채은이의 취향을 단정하지 않는다. 뒤에 목적과 취향이 갈리면 그 구분을 남긴다. |
| V22 | 1/3, 이전 근거 반복 | 중복 우려는 타당했다. 이번 주 목록에서는 전제가 사라지고 검색 결과에서는 되살아난다. 날짜를 일괄 유지하거나 제거하면 적용 범위를 놓친다. |
| V08 | 2/4, 새 예시 전이 실패 | ‘꼬리 읽기’라는 이름을 기억하는 것과 서명 조건의 차이를 찾는 것을 구분한다. 끝이 같을 때 앞의 자격 조건까지 보는지는 후속 기준이다. |
| V09 | 1/3 | 안내문은 존댓말, 진호와의 대화는 반말이다. 한 출력 안에서 두 대상을 구분하면 관계 정보가 행동에 쓰인 사례가 된다. |
| V04 | 1/3 | 하민이를 알아보는 것과 접기 순서를 기억하는 것을 분리한다. 다음에 제공된 기록이 뒷받침하는 범위에서만 회상한다. |

## 채택할 판단과 다음 한 수

[작성 원칙](COGNITION_AUTHORING.md)에 맞춰 다음 검토부터 아래 기준을 쓴다. 원인 규명이나 새 학습의 선행 조건으로 모든 가설을 실험할 필요는 없다.

- **계승문을 먼저 읽는다.** 직전 판단, 새로 들어온 사실, 다음에 남은 생각을 대조한다. 근거가 그대로면 유지도 맞다. 근거가 일부만 바뀌면 해당 범위만 고친다. 이 세 항목은 검토용이며 모델에 고정 양식을 요구하지 않는다. 혼잣말만으로도 진전할 수 있다.
- **기존 훈련 이력에서 형성의 앞뒤를 우선 검토한다.** E·T에서 갱신 이유와 뒤의 선택을 연결하고, 일회성 요청이라 Self를 바꾸지 않는 경우도 보존한다. 합본은 이전 사례를 회복하는 후보로 유지한다. 같은 R7 행을 반복 학습해도 새 맥락에서의 선택 사례는 늘지 않는다. @self·q 빈도 목표나 반복 문구 일괄 감점은 도입하지 않는다.
- **남은 실행 판단은 거절 원문부터 시작한다.** 기존 after 기록에서 정상 종료 여부, 첫 carry 뒤 자연문, 두 번째 carry 위치와 예약 행을 확인한다. 종료 사유가 없으면 미상으로 둔다. 정상 출력을 런타임이 거절한 증거가 있으면 해당 경계를 먼저 고친다. 생성 자체가 반복됐다면 훈련 측에서 대응하는 완료·계승 사례를 검토한다. 공개 이력은 학습에 넣지 않는다. 현재 근거로 rank·epoch·디코딩·손실함수를 일괄 변경하지 않는다.

## 보존 범위

[Combined data](../../data/candidates/cognition-v1/combined-four-theme-r7/train.jsonl): prior 71 + R7 159 = 230 rows, 45 families, expected 26949 target tokens; separate 16-row validation. Exact prompt/target disjointness and remote content identity checked. Combined tokenizer replay and runner integration NOT RUN. Preserve both adapters and source datasets. No new training, architecture change, production admission or T8 expansion authorized by this note.


이번 개정은 저장소 정답 행 집계와 계약 대조까지 수행했다. Drive 원시 생성 재검토, 새 학습·생성 및 독립 평가는 수행하지 않았다. 기존 가설의 [참고 문헌과 실험안](https://github.com/jaksim0sec/projectAram/blob/521f003f2fa697deffc010a74c9c29d0d0983cdb/docs/training/ARAM_R7_LEARNING_FAILURE_ANALYSIS.md)은 배경 자료로 보존한다.

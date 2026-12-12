# RESEARCH-003 · Local CPU and experience-dependent weight changes

Baseline main 486bbb267fc6e2c84c5e5693554ec82cf71a5428. Owner asks for an efficient 4700U/16 GiB prototype. Isolate from live chains, held experiments and training. No dataset generation, automatic writes, downloads of model weights, lifecycle changes or model adoption. Preserve source checkpoints. [Design and use](../../../experiments/local_heart/README.md).

## T1 · CPU prototype

| ID | Acceptance | Direct check |
| --- | --- | --- |
| E1 | Bounded paired residual fit, reject conflicting controls and excessive writes | python -m unittest discover -s tests -p test_local_heart.py |
| E2 | Changed logits with identical IDs, protected context, persistence without runtime hook, undo | same suite with tiny CPU Qwen3, save and reload |
| E3 | Warm and cold logits agree within tolerance before/after edit, no stale suffix, generated IDs match reference | same CPU suite |
| E4 | Weight-only CPU path, exact prefix accounting on existing A1 without production or weight downloads | CPU CI and pinned tokenizer diagnostic |

## T2 · Device and behavioral evidence

NOT RUN on actual Yoga/Kanana. Measure load, peak RAM, prompt and token latency, held-out and unrelated drift independently. No semantic claims from synthetic tests. Real long-running jobs require separate durable recovery tests per AGENTS.md.

## 실험 기록

PROTOTYPED. T1은 소형 모델의 구조 시험, T2는 실모델과 장치의 독립 검증이다. 이전 RESEARCH-002는 계속 보류한다.

- E1 · 로컬 AMD EPYC 9V74, NumPy 2.3.5, OPENBLAS_NUM_THREADS=1. `python -m unittest discover -s tests -p test_local_heart.py -v`로 수치 제약 2건 PASS, Torch 의존 1건은 CI에서 검사했다. seed 19의 표준정규 입력으로 K=8192, D=2560, 보호점 16개, 목표는 기존 벡터에 표준편차 .12 교란을 더했다. 1/8/16쌍을 순서대로 생성하고 각 1회 준비 후 25회 fit 중앙값 4.87/5.08/7.04 ms. 이 수치는 모델 측정, KV 처리, 행렬 병합과 저장을 제외한다.
- E2–E4 · [6c825dc CPU 검사](https://github.com/jaksim0sec/projectAram/actions/runs/48942042946) Windows/Linux, PyTorch 2.9.1 CPU, AVX2 경로 요청, Transformers 4.57.6. 임의 초기화 3층 Qwen3, hidden 64, MLP 192, 묶인 임베딩, FP32 및 W8. 캐시 유지·제거, 편집 예측·실행, 일반 Transformers 재로드 간 최대 절대 로짓 차이가 각 비교에서 2.4e-7 이하였다. 동일 입력 효과와 강제 보호점은 통과했다. 새 문맥 동일성은 입증하지 않았다.
- 부정적 관찰 · W8 Linux 목표 Δlogits L2 0.241018, 보호하지 않은 마지막 토큰 변경 사례 0.100408. 약 41.7%의 상대 크기다. 관련 없는 질문에 대한 오답률로 해석할 수 없다. 동일 입력의 드리프트 예상과 실측은 일치한다. 실험은 0% 한계의 거절과 80% 한계의 시험 병합을 검증한다. 로컬 도구의 10% 기준이라면 이 후보는 거절된다. 임계값은 학습된 기준이 아니다.
- A1 공식 고정 토크나이저 · 실제 입력 길이 609/685/693/696. 연속 세 번 각 433개 ID 일치. 전체 2683개 중 1299개를 재사용할 수 있다. 입력 계산량의 일부이며 실제 시간 절감률과 구분한다. H/V가 앞쪽에서 바뀌므로 뒤에 같은 Self가 나타나도 KV를 재활용하지 않는다.
- 다음 판정 · 같은 규칙을 표면이 다른 선택에서 적용하는지, 사용자 주장과 자기 경험의 혼동은 없는지, 통제 질문에서 안정적인지, 상반된 새 경험으로 수정 가능한지 분리한다. 한 토큰의 효과가 전이되지 않으면 마지막 층 장기 편입을 보류한다.
- E5 · [aaba4c5 최종 CPU 검사](https://github.com/jaksim0sec/projectAram/actions/runs/48942287606) Windows/Linux PASS. 새 W8 엔진에서 변경 인자 복원 후 로짓 재현, FP32 기반 인자의 오적용 거절, 잘린 파일 거절, 원본 복원 및 E1–E4 재검사. SHA256은 저장 오류 확인용이며 작성자 인증을 제공하지 않는다. 실제 노트북의 저장·복원 비용과 카나나 결과는 NOT RUN.

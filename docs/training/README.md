# Aram learning data and experiments

## Current writing route

Start at [Cognition-v1 authoring](COGNITION_AUTHORING.md) for the five-layer catalog, assigned histories, solo calls, interest contrasts, current command map, replay and review. The [task record](../tasks/active/TRAIN-001.md) holds evidence. Candidate preparation does not authorize release or training.

## Signed publishing and earlier experiments

[Production v1](ARAM_V2_PRODUCTION_CONTRACT.md) and [its schema](ARAM_V2_PRODUCTION_CONTRACT.json) describe earlier runtime exports and the independent approval boundary. Do not submit cognition drafts to that exporter. The current T8 signed successor bridge is implemented in [aram_v2_cognition_release.py](../../training/aram_v2_cognition_release.py); preparation/release under signed authority are distinct from learned-model validation and actual training. Read the [current source routing and unresolved decisions](COGNITION_AUTHORING.md) before using older specifications. Current three drafts await owner review; expansion and training remain held.

[Experiment 1 intake and Colab contract](ARAM_V2_EXPERIMENT_1.md) · [TRACE TRAIN-001](../tasks/active/TRAIN-001.md) · [Open dedicated notebook](https://colab.research.google.com/github/jaksim0sec/projectAram/blob/main/notebooks/aram_v2_experiment_1.ipynb). New trainer candidate, preflight only by default. Actual new-trainer CPU fault injection 8/8 PASS; raw report available, independent receipt approval, approved corpus and GPU training pending. The following instructions are legacy V1; do not use them for V2.

## 원칙
- 학습 코드는 GitHub `main`의 [aram_train.ipynb](../../notebooks/aram_train.ipynb)가 원본. 파일 교환·로컬 업로드 불필요.
- 학습 GPU는 Google Colab 무료 T4 (할당 보장 없음). Hugging Face 계정 `2ru0x`의 비공개 모델/데이터셋 저장소에 결과 보관.
- 외부 가중치 기반 실험을 위한 **훈련 인프라**이며 아람의 최종 LLM 또는 인지 아키텍처를 확정하지 않는다.

## 노트북 열기
1. [Colab에서 GitHub 노트북 열기](https://colab.research.google.com/github/jaksim0sec/projectAram/blob/main/notebooks/aram_train.ipynb). 저장소가 비공개이므로 최초 사용 때 GitHub 로그인 후 Colab에 비공개 저장소 접근을 승인할 수 있다. 직접 링크가 안 열리면 Colab → GitHub 탭에서 `jaksim0sec/projectAram` 검색/선택.
2. Colab에서 T4 GPU 선택. 왼쪽 🔑 Secrets에 **HF_TOKEN** 추가, 노트북 접근 허용. 본인의 Hugging Face에서 해당 비공개 모델·데이터셋에 읽기/쓰기가 허용된 토큰을 직접 생성한다. 토큰 값은 채팅이나 GitHub에 올리지 않는다.
3. 셀 순서: 의존성 설치 → GPU/HF 인증 → 데이터셋 검사 → FP16 LoRA 학습 → 비공개 HF 저장. 코드를 바꿀 때는 GitHub 원본을 갱신하고 노트북 링크를 다시 열면 된다. 개인 수정본을 GitHub 원본에 덮어쓰지 말 것.
4. [비공개 학습 데이터셋](https://huggingface.co/datasets/2ru0x/aram-chat-sft), [비공개 어댑터](https://huggingface.co/2ru0x/aram-chat-lora). 저장소는 생성되어 있지만 데이터/학습 결과는 아직 없다.

## 데이터 계약
`train.jsonl`에 줄마다 아래 형태 하나씩 저장. 학습은 최소 20건으로 시작하되 실제 품질 실험은 충분한 데이터와 분리 평가셋이 필요함.

```json
{"prompt":[{"role":"user","content":"ㅎㅇ"}],"completion":[{"role":"assistant","content":"ㅎㅇ 뭐하고 있었어?"}]}
```

- `prompt`: 역할·내용이 있는 메시지 배열. 이전 턴을 포함할 수 있음.
- `completion`: 학습시킬 assistant 메시지 배열.
- 학습은 completion 부분에만 손실을 적용. 사용자가 작성한 텍스트까지 정답으로 학습하지 않도록 함.
- 검수·허가받지 않은 사적 대화, 민감 정보는 업로드하지 않음. 실제 학습 전 평가셋 분리 예정.

## 제약·검증 상태
- 사용한 `Kanana-2-3B-Instruct`는 **후보**일 뿐. 이전 구어체·거절 문제 해결이 검증된 모델이 아님.
- Colab T4에서 **FP16 LoRA**로 첫 실험. 이전 `bitsandbytes` 감지 오류를 피하려고 4비트 QLoRA는 사용하지 않음. 메모리 부족 시 시퀀스 길이를 조정하거나 작은 모델로 먼저 사전 점검.
- 학습 중 HF Hub에 20 스텝마다 체크포인트를 업로드하도록 작성. 체크포인트 업로드 전에 Colab이 종료되면 중간 진행은 사라질 수 있음. 자동 재개는 아직 구현하지 않음.
- 현재 코드 형식과 Hub 저장소 생성만 확인. **실제 Colab GPU 학습, 학습 데이터 적합성, HF 체크포인트 업로드는 NOT RUN**.

## 프로토콜 학습 (RUNTIME-001/T2, 별도 실험)
기존 자연어 채팅 SFT와 섞거나 기존 HF 데이터셋/어댑터를 덮어쓰지 않는다. [런타임](../../aram_runtime/README.md)에서 read/update/finish와 실제 관측에 따른 재진입을 학습 데이터에 포함한다.

```sh
python -m aram_runtime.protocol_data /tmp/aram-protocol-data
# 실제 GPU 환경에서만 선택 실행 (별도 의존성 설치 필요)
python -m aram_runtime.protocol_sft --model kakaocorp/kanana-2-3b-instruct --output /tmp/aram-protocol-adapter
```

훈련 56/검증 28 synthetic seed, 주제 분할, completion-only label mask 및 길이 초과 거절. 12 step 기본 FP16 LoRA 시험이며 GPU/토크나이저/모델 미검증. 학습 전후에 실제 route 정확도, 필요한 조회의 누락, 불필요한 조회, 응답 품질을 측정해야 한다(손실만으로 성공 선언 금지). 로컬 저장만 하며 자동 HF 업로드 없음. 모델이 정책을 학습하더라도 런타임 권한 검증을 제거하지 않는다.

## T7 content curriculum (candidate)

[Curriculum and production contract](../architecture/dataset-v1/CURRICULUM.md) supplements the earlier seed format. Use the versioned topic registry, content/review sidecars and actual runtime replay; unreviewed output is not training eligible. The old 20-row smoke minimum is not a production corpus gate. Actual tokenizer/LLM and large-scale generation NOT RUN.

[Production readiness audit](ARAM_V2_PRODUCTION_READINESS.md): actual pinned Kanana tokenizer fixture compatibility PASS, original dictionary recovered, memory and independent approval gaps recorded. No corpus or GPU authorization.

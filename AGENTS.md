# Aram 작업 진입점

저장소: `jaksim0sec/projectAram`. 통합 기준: `main`. 작업 전 원격 HEAD·작업 중인 파일·최근 커밋을 확인한다. 사용자 지시 없는 새 브랜치, 다른 세션 변경 덮어쓰기, 무관한 기능 추가를 금지한다. 작업 종료 시 변경이 `main`에 실제 반영됐는지 검증한다.

개발 운영은 **TRACE (Task Routing & Agent Continuity Environment)**를 따른다. TRACE는 작업의 계승·검증을 위한 저장소 기반 문서/검사 구조이며 **아람의 모델 아키텍처나 추론 체계가 아니다**. TRACE 규칙의 원본은 [인프라 명세](docs/core/INFRASTRUCTURE_SPEC.md)다.

## 2026-12-09 — architecture direction and development hold

[Highest-priority cognitive continuity charter](docs/architecture/COGNITIVE_CONTINUITY_CHARTER.md) governs new Aram architecture work. RUNTIME-001 and ICD-001 are on owner-directed hold; do not resume old implementation, generation or training from stale TODOs. Preserve artifacts/checkpoints and prior evidence. Original V2 design work is preserved in [CHAIN-001](docs/tasks/active/CHAIN-001.md). No replacement implementation or new training is authorized by the charter alone. External runtime termination is not implied.

## 2026-12-10 — successor runtime finalization

[CHAIN-002](docs/tasks/archive/CHAIN-002.md) completed the owner-approved executable runtime scope. The [final runtime contract](docs/architecture/ARAM_V2_RUNTIME_FINALIZATION.md#11-final-episode-hv-profile-and-owner-revised-runtime-closure) is the historical CHAIN-002 training interface (current cognition-v1 uses the [successor profile](docs/architecture/ARAM_V2_SUCCESSOR_PROFILE.md)); subsequent V2 data design/generation/training require separate authorization, with actual learned-model capability and calibration verified after V2 exists. CHAIN-001 remains PARTIAL historical evidence, not a parallel implementation route. Existing holds and training authorization boundaries remain unchanged.

## 2026-12-10 — V2 training data rules

For all future V2 dataset design, authoring and review, read [Aram V2 training data rules](docs/training/ARAM_V2_DATA_RULES.md) together with the governing charter and final runtime contract. The owner-directed five-layer requirement catalog supersedes conflicting legacy data-authoring guidance for V2, not the actual wire contract. Do not generate a corpus or start training solely from this document registration.

For current V2 capability claims and successor-model experiments, read the [runtime and research handoff](docs/architecture/V2_RESEARCH_BOUNDARY.md) first.

## 작업 진입 경로

| 요청 유형 | 먼저 확인 | 연결 대상 |
| --- | --- | --- |
| 현재 코드·진행 상태 | [현재 상태](docs/core/CURRENT_STATE.md) | 실제 소스와 확인한 커밋 |
| 모델/인지/기억/상태 아키텍처 | [아키텍처 색인](docs/architecture/INDEX.md) | 확정된 계약이 생겼을 때만 코드에 반영 |
| 학습·데이터·추론 구현 | [아키텍처 색인](docs/architecture/INDEX.md), [검증 정책](docs/validation/VALIDATION_POLICY.md) | 제안과 구현/실측을 구분 |
| 신규 기능·다단계/병렬 작업 | [작업 색인](docs/tasks/INDEX.md), [개발 흐름](docs/workflows/DEVELOPMENT.md) | `AREA-NNN/Tn` 작업 주소로 재개 |
| 버그·성능·회귀 | [지식/실패 기록](docs/knowledge/INDEX.md), [검증 정책](docs/validation/VALIDATION_POLICY.md) | 재현 조건과 실제 실행 근거 |
| 다음 할 일 | [전역 TODO](docs/core/TODO.md) | 기존 활성 작업의 범위/의존성 확인 |
| TRACE 자체 개편 | [인프라 명세](docs/core/INFRASTRUCTURE_SPEC.md) | `node tools/check-infra.mjs` |

## 작업 규칙

- 요구·보존 기준·완료 조건을 먼저 명시한다. 사실, 가설, 미구현, 제안을 구분한다. 기존 가중치, 모델 구조 또는 외부 의존 기술을 근거 없이 전제하지 않는다.
- 단순 수정(S)은 최소 검증 후 바로 마친다. M은 1~3T, L은 2~4T를 기본으로 한다. XL은 근거가 있는 만큼만 단계로 분할한다. T는 독립 기능/결과 단위이며 조사·코딩·검증·커밋만을 이유로 별도 T를 만들지 않는다.
- 장기·다단계·병렬 작업은 [작업 양식](docs/tasks/templates/task.md)과 구조화 JSON을 작성한다. 같은 ID의 Markdown과 JSON은 `docs/tasks/active/`에 둔다. 작업 ID와 단계 ID의 의미는 재사용하거나 임의 재번호화하지 않는다.
- 다른 활성 작업의 소유 범위와 계약을 확인한다. 경로 중복·문서 링크·작업 레코드 검사는 `node tools/check-infra.mjs`. 검사는 기록상 충돌만 찾으므로 Git 변경 중첩도 별도로 확인한다.
- 해당 변경에 필요한 직접 검증을 수행하고 결과를 `PASS / FAIL / PARTIAL / NOT RUN`으로 기록한다. 코드 실행 성공, 기능 완성, 품질 승인, 사용자 승인은 서로 다르다.
- 작업 후 [현재 상태](docs/core/CURRENT_STATE.md), [지식 기록](docs/knowledge/INDEX.md), 관련 계약, [전역 TODO](docs/core/TODO.md) 중 실제로 바뀐 것만 갱신한다. 미확인 성과를 완료로 쓰지 않는다.
- 사용자 요청이 우선이다. 여유가 있을 때만 TODO를 추가 검토하고, 사용자가 합의하지 않은 모델·정체성·학습 정책 변경은 선행하지 않는다.

## 장기 실행·GPU 학습 필수 규칙 (2026-12-08, RUNTIME-001/T7 체크포인트 유실 후)

근거: [T7 체크포인트 감사](data/candidates/p02-r1/T7_CHECKPOINT_AUDIT.md). 첫 Colab 학습은 사용자가 미리 경고한 런타임 종료로 72/104스텝을 잃었다. 코드가 `save_strategy="no"`, VM 로컬 출력으로 실행됐고, 요구 정리·구현·검수·실행 게이트가 모두 이를 놓쳤다. 아래 규칙은 수 분 이상 걸리는 학습·평가·생성 작업, 그리고 GPU·Colab·원격 런타임 작업 전부에 적용한다.

1. **요구 → 수용 시험 매핑**: 사용자 지시와 저장소에 이미 있는 요구(TODO, 이전 하네스 포함)를 작업 문서에 요구 ID로 적는다. 요구마다 실행 가능한 수용 시험(명령, 통과 기준)을 1:1로 연결한다. 시험이 없는 요구가 있으면 실행하지 않는다.
2. **영속 저장 게이트(코드 강제)**: 학습 상태(가중치/어댑터, optimizer, scheduler, RNG, trainer_state)와 평가 단계 산출물을 주기적으로 영속 저장소에 기록한다. Colab에서 영속 저장소는 마운트된 Drive다. 런타임이 사라져도 남아야 한다. 학습 코드는 시작 전에 두 가지를 검사하고, 아니면 거절한다.
   - 출력이 마운트된 영속 루트 아래인가.
   - 주기 체크포인트가 켜져 있는가.

   장기 실행 경로에서 금지하는 것: `save_strategy="no"`, VM 로컬(`/content`, `/tmp`) 출력, 재개할 수 없는 출력 폴더(`exist_ok=False`만 있고 `--resume` 없음).
3. **실제 강제 종료·재개 시험**: 전체 실행 전에 같은 코드 경로로 결함 주입 시험을 돌린다. 수단은 CPU 소형 모델 하네스(예: `python tests/t7_fault_injection.py`)나 그와 동등한 것이다. 다음 상황을 모두 실행하고 PASS 증거(로그, 해시, 스텝 수)를 TRACE에 남긴다.
   - 학습 중 SIGKILL
   - 저장 도중 종료
   - 체크포인트 손상
   - 새 프로세스(런타임 재시작)에서 재개

   실제 GPU 환경에서는 본 실행 초반에 한 번 강제 중단하고 재개한다. 그 뒤 다음 체크포인트가 영속 저장소에 생긴 것을 확인하고 계속한다.
4. **무음 재시작·증거 삭제 금지**: 검증되지 않는 체크포인트는 지우지 않고 격리한다. 진행 흔적이 있는데 재개할 검증본이 없으면 거절한다. 0스텝부터 다시 시작하려면 사용자의 명시 승인과 명시 플래그가 필요하다.
5. **구현 ≠ 검증**: 보고, 커밋 메시지, 노트북 설명에서 다음 세 가지를 구분해 쓴다.
   - 구현됨: 코드가 있다.
   - 시험됨: 어떤 환경에서 어떤 시나리오가 PASS했다.
   - 요구 충족: 실제 대상 환경에서 확인했다.

   설명문은 코드 동작과 대조한 뒤에만 쓴다. 예: "출력이 Drive에 남는다"고 썼는데 Drive를 마운트하지 않은 경우가 금지 대상이다. 확인하지 못한 것은 NOT RUN이나 미확인으로 적는다.
6. **실행 직전 체크리스트**: 실행자가 아래 결과를 TRACE에 적는다. 하나라도 비면 실행하지 않는다.
   - [ ] 요구–시험 매핑표의 모든 시험이 PASS(명령과 결과 위치)
   - [ ] 실행할 스크립트·노트북의 해시가 시험한 해시와 같음
   - [ ] 출력 경로가 마운트된 영속 루트 아래임을 실행 환경에서 확인
   - [ ] 체크포인트 간격 × 스텝 시간 ≤ 허용 손실(예: T7은 5스텝 ≈ 5분)
   - [ ] 재개 방법(같은 출력 경로, `--resume`, 단일 writer)을 문서화
   - [ ] 실제 환경에서 짧은 중단 → 재개를 확인
   - [ ] 최종 산출물(어댑터·평가·보고서)이 영속 저장소에 기록됨

For cognition-v1 data work use [the single authoring entry and current source routing](docs/training/COGNITION_AUTHORING.md). The successor profile and actual ticket/policy govern the current wire; earlier finalization, casebook grammar and scoring/export interfaces remain historical where incompatible. Read the assigned L1–L5 descriptions, actual relevant owner examples and existing allocation before drafting; log unavailable references and unresolved educational conflicts. No silent change of ratios, educational direction or model architecture. Resolve the assigned slot with `python -m training.aram_v2_author --brief SLOT`. Respect its five layers, the current ticket and alternatives. Calls can be entirely private. Distinguish an earned interest from repetition and preserve ordinary conversation. No automatic production, release or training.

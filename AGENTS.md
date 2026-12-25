# Aram 작업 진입점

현재 개발 기준은 [V3.2 하네스](docs/architecture/ARAM_V3_HARNESS.md)와 [현재 상태](docs/core/CURRENT_STATE.md)다. 관련 코드와 검증 기록에서 구현과 실제 모델 성능을 구분한다. 통합 기준은 `main`이다.

- 새 인지 구조는 [연속성 헌장](docs/architecture/COGNITIVE_CONTINUITY_CHARTER.md)을 따른다. RUNTIME-001과 ICD-001은 보류 중이다. 과거 TODO로 작업을 재개하거나 외부 실행을 중단하지 않는다.
- V2 및 cognition-v1은 [연구·데이터 규칙](docs/core/RESEARCH_RULES.md)을 적용한다. 기존 증거와 체크포인트를 보존한다. V2 데이터 설계·생성·학습은 별도 승인이 필요하다.
- 장기 실행 및 GPU 학습에는 [영속 저장과 복구 시험](docs/core/LONG_RUN.md)이 필수다.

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

## TRACE 기록과 검증

작업 방법과 분할은 실제 위험과 의존성에 맞춘다. T는 독립적인 결과 단위다. 작은 수정에는 직접 관련된 검증만 수행한다.
- 장기·다단계·병렬 작업은 [작업 양식](docs/tasks/templates/task.md)과 구조화 JSON을 작성한다. 같은 ID의 Markdown과 JSON은 `docs/tasks/active/`에 둔다. 작업 ID와 단계 ID의 의미는 재사용하거나 임의 재번호화하지 않는다.
- 다른 활성 작업의 소유 범위와 계약을 확인한다. 경로 중복·문서 링크·작업 레코드 검사는 `node tools/check-infra.mjs`. 검사는 기록상 충돌만 찾으므로 Git 변경 중첩도 별도로 확인한다.
- 해당 변경에 필요한 직접 검증을 수행하고 결과를 `PASS / FAIL / PARTIAL / NOT RUN`으로 기록한다. 코드 실행 성공, 기능 완성, 품질 승인, 사용자 승인은 서로 다르다.
- 작업 후 [현재 상태](docs/core/CURRENT_STATE.md), [지식 기록](docs/knowledge/INDEX.md), 관련 계약, [전역 TODO](docs/core/TODO.md) 중 실제로 바뀐 것만 갱신한다. 미확인 성과를 완료로 쓰지 않는다.

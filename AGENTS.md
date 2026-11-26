# Aram 작업 진입점

저장소: `jaksim0sec/projectAram`. 통합 기준: `main`. 작업 전 원격 HEAD·작업 중인 파일·최근 커밋을 확인한다. 사용자 지시 없는 새 브랜치, 다른 세션 변경 덮어쓰기, 무관한 기능 추가를 금지한다. 작업 종료 시 변경이 `main`에 실제 반영됐는지 검증한다.

개발 운영은 **TRACE (Task Routing & Agent Continuity Environment)**를 따른다. TRACE는 작업의 계승·검증을 위한 저장소 기반 문서/검사 구조이며 **아람의 모델 아키텍처나 추론 체계가 아니다**. TRACE 규칙의 원본은 [인프라 명세](docs/core/INFRASTRUCTURE_SPEC.md)다.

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

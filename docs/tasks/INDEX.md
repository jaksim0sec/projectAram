# 작업 상태 및 주소 색인

프로젝트 전체의 다음 할 일은 [전역 TODO](../core/TODO.md), 세부 진행·검증은 이 작업 기록이 원본이다.

## 작업 주소 규약

- 작업 ID: `AREA-NNN` (예: `MODEL-001`). 단계 ID: `AREA-NNN/Tn` (예: `MODEL-001/T2`). ID는 재사용하지 않는다.
- 새 다단계·병렬 작업은 [Markdown 양식](templates/task.md)과 [JSON 양식](templates/task.json)을 복제하여 `active/AREA-NNN.md` 및 같은 ID의 `.json`으로 저장한다.
- 재개 순서: 최신 main → [AGENTS](../../AGENTS.md) → 이 색인 → 작업 JSON의 `detail` → 해당 Markdown의 마지막 검증/미완료 단계 → 실제 코드.
- 완료 후 결과와 근거를 보존하고 양쪽 파일을 `archive/`로 이동한다. 부분 완료나 검증 미실행을 완료로 표기하지 않는다.
- 구현 상태 `PROPOSED / DESIGNED / PROTOTYPED / REGISTERED / INTEGRATED`와 검증 `PASS / FAIL / PARTIAL / NOT RUN`, 승인 `APPROVED`를 분리한다.
- S(간단 수정)는 작업 파일을 강제하지 않는다. M은 1~3T, L은 2~4T가 기본이고, XL은 의존성·위험이 근거일 때만 확대한다. T는 결과 단위이며 조사·코드·시험·커밋을 절차별로 분할하지 않는다.
- 각 T에서 관련 필수 검증만 직접 통과하면 종결 가능하다. 전체 통합/실기기 검증은 필요 시 최종 게이트에 모으고 미실행 항목은 그대로 남긴다.

## 병렬 작업의 기계 검사

JSON 필수 필드: `id`, `status`, `baseline` (40자리 커밋 SHA), `detail`, `scope` (상대경로 배열), `contracts` (상대경로 배열), `dependencies` (작업 ID 배열), `next`. 상태는 `planned / in_progress / blocked / done`. `in_progress`·`blocked`만 `scope`를 점유하며, 같은 파일 또는 부모/하위 경로 중복은 검사 실패다. 경로는 실제 Git 충돌까지 보장하지 않는다.

`node tools/check-infra.mjs`가 JSON 규격, 동일 ID 중복, 파일 링크, 경로 점유 충돌을 검사한다.

## 진행 중인 V3 작업

- [HARNESS-001](active/HARNESS-001.md) 자율 실행과 사고 연속성

## 보관된 작업

- [CHAIN-004/T1](archive/CHAIN-004.md) Stage 0 delayed Note continuity, bounded read handles and relative q diagnostics.

- [CHAIN-003/T1](archive/CHAIN-003.md): opt-in cognition-v1 runtime and trainer compatibility, structural Gate B complete; learned-model Gate C deferred.

- [INFRA-001: TRACE 기본 틀 적용](archive/INFRA-001.md) (초기 스캐폴드, 추가 실전 검증은 TODO)
- [CHAIN-002](archive/CHAIN-002.md): executable Aram V2 runtime complete under owner-revised structural acceptance; actual learned-model verification deferred until V2 exists.

- [RESEARCH-001](archive/RESEARCH-001.md): T1–T3 research-only synthesis complete; [selection](../research/neural-self-state/T3_SELECTION.md), exact typed PSM reference and conditional function-vector probe. Actual experiment separately authorized, NOT RUN; no adoption.

## Current route — 2026-12-10

- [RESEARCH-003](active/RESEARCH-003.md) · isolated CPU prototype for prefix reuse and reversible final-layer edits. T6 random tiny transfer failed. T8 pre-training internalization inquiry closed. Signed education checks implemented under TRAIN-001/T2. Three discovery drafts pending owner review. Expansion held. Reopening requires visible capability for one-step premise use. Isolated controls passed, single-anchor attention transfer failed. Relative attribution is identifiable only under tested design assumptions. Disposition change is tracked separately. Successor execution remains blocked. Model changes held.


- [RESEARCH-002](active/RESEARCH-002.md): Colab reference screen preparation; actual model and independent review not run.

- [Aram V2 인지 교육 및 재활용 가능한 논리 형성 연구 보고서 (2026-12-11)](../research/ARAM_V2_COGNITIVE_EDUCATION.md): owner-discussed conceptual research, REGISTERED / empirical validation NOT RUN. Read alongside existing training rules before subsequent curriculum discussion; the [application handoff](../research/ARAM_V2_COGNITIVE_EDUCATION_HANDOFF.md) maps proposed work to existing owners. Contract adoption remains separate. No runtime change, corpus generation or training authorized.

- [TRAIN-001](active/TRAIN-001.md): Aram V2 training experiment 1; dedicated trainer/Colab candidate, T1 verification pending; three T8 drafts only. No GPU training or expansion.

- [CHAIN-001](active/CHAIN-001.md): bounded V2 runtime, experience and temperament structural evidence; T1 PARTIAL, actual model unverified. Historical evidence preserved, runtime/test ownership transferred to CHAIN-002; no concurrent implementation. RUNTIME-001 and ICD-001 remain owner-held.

## 진행 중인 작업 (historical entries; held)

- [ICD-001: ICD-0 최소 기술 검증](active/ICD-001.md) (T1–T3 완료·결과 혼합, T3.1 전체 재검증 FAIL(J2)·사용자 결정 대기, T4 blocked)

ICD-001/T3.2: 중립 가산 대조 단기 측정 완료, 전체 예산 미검증; T4 blocked.
ICD-001/T3.2 전체 예산 완료(2026-12-01): 곱셈 고유 이득 미확인, J2 FAIL 유지, 실제 LM 은닉 표현 탐색 권고; T4 blocked.

- [RUNTIME-001: 최소 인지 런타임](active/RUNTIME-001.md) (T1/T2 CPU 데이터·통로·학습 진입점 20/20 PASS; T3 실제 모델 기준선 및 축소 실험; GPU NOT RUN)

- RUNTIME-001/T5: V1 독립 상태 동역학 첫 기준선 6/6 CPU PASS; T6 상태·선택적 회상·SQLite/통로 연결 및 삭제 재생 기준선 구현; CPU 직접 15/15 PASS, 전체 T6 PARTIAL(기존 회귀 및 계약 미완). 기존 T3/T4 유지.

- RUNTIME-001/T6 자체검증: 50개 감사 및 수정 후 전체 CPU 51/51·TRACE PASS. 전체 V1 PARTIAL, 관찰 경계/기대/사건/궤적/삭제 보강 남음. [상세 감사](../architecture/V1_IMPLEMENTATION_AUDIT.md).

- RUNTIME-001/T6 execution-boundary expansion: synthetic CPU baseline 62/62 + TRACE PASS, measured independent toy-world controls; overall V1 PARTIAL pending full mutation provenance and real model validation. [Task record](active/RUNTIME-001.md).

- [PSM-001](active/PSM-001.md): opt-in typed personal state runtime; T1 structural PASS; T2 fixture replay/actual tokenizer and CPU recovery PASS; actual model gate pending.

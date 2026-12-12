# Aram / 아람

아람은 대화 중심의 자체 AI 아키텍처를 연구·개발하기 위한 프로젝트다.

[Cognition-v1 data authoring and review](docs/training/COGNITION_AUTHORING.md)

## 비전

아람은 단순히 입력에 응답하거나 감정을 흉내 내는 언어 모델을 넘어, 자신에 대한 이해와 기억, 선호, 내부 상태를 지속적으로 형성하고 발전시키는 인공지능을 지향한다.

독립적인 인지 아키텍처를 통해 경험의 연속성과 정체성을 유지하고, 자신의 상태를 평가하며 변화시키는 **지속적 자기 모델 기반 AI**를 장기 목표로 한다. 이는 기능적 자기인식을 지향하는 비전이며, 주관적 의식의 구현을 전제하지 않는다.

이 비전은 구현 방향을 확정한 기술 명세가 아니다.

V2는 로컬 모델의 호출, 경험 조회와 개인 상태의 저장·전달을 구현한다. 경험에 따른 판단 개선은 실제 모델로 검증할 연구 대상이다. [런타임과 연구 대상 인수인계](docs/architecture/V2_RESEARCH_BOUNDARY.md)에서 구현 경로와 대조 실험 기준을 확인할 수 있다.

개발 작업의 인수인계와 검증은 **TRACE (Task Routing & Agent Continuity Environment)** 규약으로 관리한다. TRACE는 개발 프로세스의 기반이며 아람의 신경망 구조 자체를 뜻하지 않는다.

- [작업 진입점](AGENTS.md)
- [현재 구현](docs/core/CURRENT_STATE.md)
- [전역 TODO](docs/core/TODO.md)
- [TRACE 명세](docs/core/INFRASTRUCTURE_SPEC.md)
- [작업 색인](docs/tasks/INDEX.md)

검증: `node tools/check-infra.mjs` (Node.js 22.x, 외부 패키지 불필요).

# Aram / 아람

아람은 대화 중심의 자체 AI 아키텍처를 연구·개발하기 위한 프로젝트다.

현재 저장소는 초기 구성 단계이며, 모델 구현·학습 데이터·가중치·추론 런타임은 아직 확정되거나 추가되지 않았다. 외부 사전학습 가중치나 특정 모델 구조를 기본 전제로 채택하지 않는다.

개발 작업의 인수인계와 검증은 **TRACE (Task Routing & Agent Continuity Environment)** 규약으로 관리한다. TRACE는 개발 프로세스의 기반이며 아람의 신경망 구조 자체를 뜻하지 않는다.

- [작업 진입점](AGENTS.md)
- [현재 구현](docs/core/CURRENT_STATE.md)
- [전역 TODO](docs/core/TODO.md)
- [TRACE 명세](docs/core/INFRASTRUCTURE_SPEC.md)
- [작업 색인](docs/tasks/INDEX.md)

검증: `node tools/check-infra.mjs` (Node.js 22+, 외부 패키지 불필요).

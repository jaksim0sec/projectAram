# Aram 현재 상태

- [HARNESS-001/T4](../tasks/active/HARNESS-001.md) V3.2 전면 재설계. SQLite 원시 로그, 실행 경계, 문맥 이동, 모델 주도 기억 및 교훈, Ollama 연결 구현. Linux 구조 시험 23건 PASS. Windows 실모델의 자연 도구 사용, 캐시 효율 및 판단 개선은 NOT RUN.

[실행 구조](../architecture/ARAM_V3_HARNESS.md)와 실제 코드가 V3.2의 기준이다. 구조 시험만으로 자율적인 도구 사용이나 학습된 자기 개선을 입증할 수 없다.

## Opt-in Aram V2 successor cognition profile

V2와 cognition-v1은 별도 연구 경로다. [적용 규칙](RESEARCH_RULES.md)과 [연구 이력](RESEARCH_HISTORY.md)을 참조한다. R7은 계획한 16회 중 5회만 유효하게 기록됐다. [실험 분석](../training/ARAM_R7_LEARNING_FAILURE_ANALYSIS.md)의 손실 감소만으로 의미적 성공을 판정하지 않는다.

장기 실행과 GPU 학습의 단계별 조건은 [실행 정책](LONG_RUN.md)에 있다.

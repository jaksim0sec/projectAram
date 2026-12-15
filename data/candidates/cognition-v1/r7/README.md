# R7 실제 검증 실행 준비 — CI 기준 대조

데이터 본문과 예상 상태는 R7 원본 그대로 유지. 새 학습 데이터 생성, 원격 저장소 변경, 학습 없음.

- GitHub Actions 49138504919 / artifact 16686471553에서 이전 71회 실제 Chain 및 Kanana 토크나이저 실행 결과 확보.
- 당시와 현재 고정 커밋의 런타임 소스 8개 Git blob 일치.
- 기존 소스 기반 파서·H/V 계산을 실측 71회에 적용해 426/426 항목 일치. 신규 173회 실기 결과는 아님.
- 실기 검증기에 예상 trace SHA256, 실제 슬롯 본문, 명령 payload, H/V 후속값, 발화 outbox 비교 추가. 코드 구문 확인만 수행.
- R7 후보의 최장 출력 E5 885자, T6 717자; 이전 실제 CI 최장 출력 569자. Memory 우선 확인 O8 532자(보수적 상한), J7 485자. 글자 수는 토큰 수가 아니며 한도 위반 판정이 아님.

## 실행
Python 및 인터넷 가능한 환경에서 압축 해제 후 기존 R7과 동일한 방식으로 실행.
```sh
git clone https://github.com/jaksim0sec/projectAram.git aram-verify-repo
git -C aram-verify-repo checkout --detach ef018c442af36cd4380a1a2522e5367c33e77212
python -m pip install transformers==4.57.6 jinja2==3.1.6
python verify_first25.py --repo aram-verify-repo --output first25_actual_report.json
```
별도 Colab 노트북은 데이터와 검증기를 내장하고 동일 명령을 한 셀에서 실행하며 보고서를 다운로드한다. 모델 가중치, GPU, LoRA, GitHub 쓰기 불필요. Colab 실행 자체는 미검증. 실제 검증 보고서를 확보하기 전 신규 후보는 PARTIAL.

## 2026-12-16 registration
Owner requested basic verification and registration of the existing R7 candidate, not training or production admission. The original data and supporting files were recovered from aram_R7_actual_verify.ipynb without regeneration. ZIP CRC and original archive SHA-256 matched; candidate and trace SHA-256 matched the verifier; 25 distinct histories / 173 calls (159 supervised, 14 context-only), 1 carry header per call, no duplicate output, aligned trace histories and call counts. Runtime/real tokenizer replay NOT RUN in this session (repository clone unavailable from local environment). Semantic acceptance and training authorization remain separate. All expected traces and recall/calibration reports are historical projections or prior evidence as labeled, not new R7 runtime evidence.

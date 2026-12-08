# RUNTIME-001/T7 체크포인트 유실 감사 (2026-12-08 KST)

범위: 첫 Colab 실행(12/06~07)의 학습 상태 유실 경위, 현재 저장·복구 코드(bc8d15b) 결함 감사, 실제 강제 종료/손상/재시작 검증, 재발 방지 규칙.
모든 시각은 KST(UTC+9). 숫자는 전부 실제 실행·파일·커밋 조회 결과이며, 확인하지 못한 항목은 **미확인**으로 표시한다.
라이브 Colab 실행과 Drive의 `MyDrive/projectAram-t7/t7-lora-run`은 이 감사에서 건드리지 않았다.

## 0. 결론

| 항목 | 판정 | 근거 |
| --- | --- | --- |
| 첫 실행 유실의 직접 원인 | **확인됨**: 체크포인트 저장을 끈 코드로 실행 | 635c585 `t7_lora.py` 187행 `save_strategy="no"`, 176행 `args.output.mkdir(parents=True, exist_ok=False)`(재개 불가 설계), 2e4dd98 노트북 `OUT = "/content/t7-lora-run"`(VM 로컬), `drive.mount` 없음 |
| 실패 단계 | **요구사항 분석 → 구현 → 검수 → 실행 게이트 전부 FAIL** (근원은 요구사항 분석) | §1.4 |
| 현재 코드(bc8d15b)의 같은 계열 결함 | **4건 발견, 4건 수정** (핵심 저장·재개 경로 자체는 실측 PASS) | §2, §3 |
| 수정본 검증 | CPU 결함 주입 23/23 PASS (2회 독립 실행) | §3 |
| 수정본으로 라이브 run(checkpoint-60) 재개 | **불가(의도된 거절)** — run identity가 trainer sha256을 고정 | §4 |

## 1. 요구사항 추적

### 1.1 사용자 원 지시
- 사용자 진술(2026-12-08, t115u): "학습 시작 이전에 Colab 런타임 종료로 인한 학습 결과 유실을 방지하라고 명시적으로 지시했다."
- **원문·시각: 이 감사 세션에서 찾지 못함(미확인).** 감사 서브에이전트는 메인 대화 기록을 읽을 수 없었고, 박스 파일·저장소 문서·커밋 메시지·봇 메모리 검색에서 해당 원문은 나오지 않았다. 원문 인용은 메인 대화 기록에서 보충해야 한다.
- 저장소에는 같은 요구가 **첫 실행 9일 전부터** 기록돼 있었다(확인됨):
  - c1d7736 (2026-11-27 01:30): `docs/core/TODO.md` 14행 `- [ ] Colab 중단 뒤 체크포인트 자동 복구 흐름과 분리된 한국어 자연스러움 평가셋을 마련한다.` — 첫 실행 시점까지 미완료로 남아 있음.
  - 같은 커밋 `notebooks/aram_train.ipynb`: "**Colab 세션 종료 시 RAM/로컬 파일은 소실됨**. 완료된 어댑터 및 주기적 체크포인트만 HF에 보존됨." + `save_strategy="steps", save_steps=20` + 체크포인트 업로드 콜백. 즉 이전 하네스는 이 위험을 알고 대비했었다.

### 1.2 시간선 (KST)
| 시각 | 사건 | 근거 |
| --- | --- | --- |
| 11-27 01:30 | c1d7736: 위 TODO·노트북(주기 체크포인트) 등록 | GitHub 커밋, 파일 내용 |
| 12-01 | T2 `aram_runtime/protocol_sft.py` 12스텝 시험 진입점: `save_strategy="no"` (짧은 시험용) | 현 main 파일 |
| 12-06 20:06 | 박스 `/workspace/runtime-t7/fake/…/t7_lora.py` (CPU 스모크용 가짜) | mtime |
| 12-06 20:07 | 7d2da92 푸시: `t7_lora.py` 신설, `--steps` 스모크 학습 경로 `save_strategy="no"`, `output_dir=args.output` | 박스 `push1.json`(20:07:37, 커밋 메시지 동일), `audit/x-b0654e5/…/t7_lora.py` 126·129행 |
| 12-06 20:43:23 | 박스 `/workspace/runtime-t7/src/…/t7_lora.py` 수정 (sha256 1cdd4ab4…e05f = 635c585와 동일) | mtime, sha256 |
| 12-06 20:50:35 | **635c585** 푸시: 스모크 경로를 1 epoch 전체 학습 경로로 전환. `save_strategy="no"` 유지, `exist_ok=False` 추가 | GitHub 커밋 (11:50:35Z) |
| 12-06 21:04:52 / 21:05:34 | 노트북 수정 / **2e4dd98** 푸시: `OUT="/content/t7-lora-run"`, Drive 마운트 없음, 설명문 "Outputs stay in this runtime / your Drive" | mtime, GitHub |
| 12-06 21:10:02 | Drive에 실행 노트북 생성(= 실행 시작) | 포렌식 보고서 §1 |
| 12-06 ~23:16 → 12-07 00:32 | 학습 시작 → 72/104 마지막 출력 저장 | 포렌식 보고서 §2 |
| 12-07 01:31 | bc8d15b: 저장·재개 시스템 | GitHub (16:31:06Z) |

- 작성자: 모든 커밋의 author는 커넥터가 쓰는 소유자 계정 "이루이루". **7d2da92·635c585의 코드는 이 박스에서 Grok Bot이 작성** (근거: P02 README "Everything was run on CPU by Grok Bot against a source bundle of main b0654e5", 박스 작업 사본 mtime·해시, 7d2da92 푸시 페이로드). bc8d15b는 봇 메모리 기록상 GPT가 반영(커밋 메타데이터로는 구분 불가).

### 1.3 `save_strategy="no"`가 들어간 경위 (확인됨)
1. 7d2da92의 `--train`은 `max_steps=args.steps` 스모크 경로였고 `save_strategy="no"`였다(12/01 `protocol_sft.py`와 같은 패턴).
2. 635c585가 이 함수를 실제 1 epoch(104스텝, 약 63초/스텝 → 약 1시간 50분) 학습으로 바꾸면서 `max_steps→num_train_epochs`, lr/precision/출력 구조는 바꿨지만 **저장 정책은 그대로 두었고**, 출력 폴더를 `exist_ok=False`로 만들어 재개 자체가 불가능한 구조가 됐다.
3. 노트북은 출력 경로를 VM 로컬 `/content`로 지정했고 Drive를 마운트하지 않았다. 설명문에는 Drive가 적혀 있었지만 코드에는 Drive 쓰기가 없었다.

### 1.4 단계별 판정
| 단계 | 판정 | 근거 |
| --- | --- | --- |
| 요구사항 분석 | **FAIL (근원)** | 2e4dd98 시점 RUNTIME-001.md·P02 README T7 절에 중단/영속성 요구 0건(grep: 런타임/중단/체크포인트/resume/Drive 해당 없음). README의 "Owner decisions (2026-12-06)" 4개 항목에도 없음. 기존 TODO 14행 요구가 T7 완료 조건으로 연결되지 않음 |
| 구현 | **FAIL** | `save_strategy="no"`, VM 로컬 출력, `exist_ok=False`, `--resume` 없음 |
| 검수 | **FAIL** | 수행된 검증은 "1-layer 무작위 Qwen3, 분할당 3행, plumbing check only" CPU 스모크뿐. 강제 종료·재개 시험 없음. 노트북 문구("your Drive")와 실제 동작 불일치를 아무도 대조하지 않음 |
| 실행 게이트 | **FAIL** | 실행 전 영속성 확인 절차 자체가 없었음(TRACE·노트북 어디에도 체크리스트 없음) |

## 2. 현재 시스템(bc8d15b) 감사 — 행 번호는 bc8d15b `t7_lora.py`

정상으로 확인된 부분(코드 + §3 실측):
- 저장: `save_strategy="steps", save_steps=SAVE_STEPS(5)`, `save_total_limit=None` (300행). 회전은 자체 콜백이 새 체크포인트 봉인·검증 **후에만**, 검증된 것 2개를 남기고 수행(307–316행). 따라서 "최신이 손상됐는데 limit=2가 마지막 정상본을 지우는" 경로는 없다 — 손상본은 검증 수에 안 들어간다(c1–c5).
- 봉인: `complete-files.json` = 체크포인트 안 모든 파일의 sha256, HF 파일 기록 후 원자적으로 작성(185–191, 210–224행). 유효 조건 = 필수 파일 + trainer_state의 global_step = 폴더 번호 + 봉인과 실제 해시 일치(227–238행). 잘림·같은 크기 비트 반전·봉인 누락·봉인 tmp만 있는 경우 모두 거부됨(b4, c1–c5).
- 원자적 JSON: tmp에 쓰고 fsync 후 `os.replace` (185–191행).
- run identity: 모델/리비전/LoRA/TRAIN/패키지 버전/GPU/trainer·protocol·manifest 해시 일치할 때만 재개(198–207, 278–290행) (e5).
- 평가 단계 캐시(256–261행), 학습 완료 표지 `training-complete.json`은 어댑터 봉인 검증 후 기록(345–370행) (d2, d3).
- RNG·dataloader·scheduler: HF Trainer의 `rng_state.pth`/`scheduler.pt`/`optimizer.pt` 복원. CPU에서 재개 후 매 스텝 LoRA 파라미터 지문이 무중단 실행과 **비트 단위 동일**(§3).

발견된 결함:
| ID | 결함 | 영향 | 조치 |
| --- | --- | --- | --- |
| D1 | 출력이 영속 저장소(마운트된 Drive)인지 코드가 확인하지 않음. 199행 `mkdir(parents=True)`는 Drive가 안 붙은 상태면 `/content/drive/MyDrive/…`를 **VM 로컬에 조용히 생성** | 첫 실행과 같은 유형의 무음 유실 가능 | 수정: `require_durable_output` — 시작 전, Colab에선 `/content/drive`가 마운트 지점이고 출력이 `MyDrive` 아래가 아니면 거절 (e1, e2) |
| D2 | 체크포인트 비활성화를 막는 검사 없음(이번 사고의 정확한 결함 유형) | 누가 `save_strategy`를 바꿔도 그대로 실행 | 수정: `require_checkpointing` — `steps`/5/limit None/full state 아니면 거절 (e3) |
| D3 | `--resume`에서 유효 체크포인트가 하나도 없으면 손상본을 **삭제(252행 rmtree)한 뒤 0스텝부터 조용히 재학습**(rc 0) | 증거 소실 + 진행분 손실을 정상 재개처럼 보이게 함. Drive 지연으로 일시적으로 못 읽힌 정상본도 삭제될 수 있음 | 수정: 삭제 대신 `trainer/quarantine/`로 격리, 진행 흔적이 있는데 검증된 체크포인트가 없으면 거절. 0스텝 재시작은 `--allow-restart-from-scratch` 명시 시에만 (c6) |
| D4 | 재개 후 `lora-report.json`의 `train_result.train_loss`가 **재개 이후 구간 손실합 / 전체 스텝**이라 과소 보고(무중단 4.2269 vs checkpoint-10 재개 2.2124, 마지막 체크포인트 재개 0.0) | 라이브 run은 30·60에서 재개했으므로 최종 train_loss가 틀리게 기록될 것 | 수정: 재개 시 `train_result.scope`에 partial 표시 + 전체 `train_log_history` 기록. (bc8d15b 라이브 run은 최종 체크포인트의 `trainer_state.json` log_history로 확인해야 함) |

설명/비결함:
- **baseline-report.json·generations-before.json mtime 02:32 재작성(크기 동일)**: 매 실행 시작 시 `evaluate("before")`가 캐시된 `before-*.json`을 읽어 `generations-before.json`(339행)과 `baseline-report.json`(351행)을 `atomic_json`으로 다시 쓰기 때문. 내용은 캐시에서 결정적으로 재구성되므로 바이트 동일 — 모든 재개 시나리오에서 실측(`baseline_bytes_unchanged_by_resume=true`). 재계산이 아니라 동일 내용 재작성.
- Colab "Interrupt execution": 셀 7의 `subprocess.run`은 KeyboardInterrupt 시 자식에 `process.kill()`(SIGKILL) — CPython 표준 라이브러리 코드 확인. 하네스 시나리오 a와 같은 종료 방식(실제 Colab에서의 동작은 미확인).
- `aram_runtime/protocol_sft.py`(T2 12스텝 시험 진입점)에도 `save_strategy="no"`가 남아 있음. T7 경로가 아니고 최대 100스텝 시험용이라 이번에 수정하지 않음 — 새 규칙상 장기 실행에 쓰면 안 됨.

미확인(박스에서 검증 불가):
- Google Drive FUSE에서 `fsync`/`os.replace`의 실제 원자성·업로드 시점. fsync는 FUSE 계층까지만 보장하고 클라우드 업로드는 비동기일 수 있음 → VM 소실 직전 체크포인트가 불완전하게 올라가면 봉인 검사로 거부되고 이전 것으로 되돌아가는 설계지만, 실제 Colab에서 그 상황을 재현하지 못함.
- 학습 완료 직후 VM이 죽을 때 최종 어댑터·보고서가 Drive에 올라갔는지(노트북에 `drive.flush_and_unmount()` 없음).
- 라이브 Drive의 checkpoint-55/60이 봉인 검증을 통과하는지(Drive 미접촉 원칙으로 열람 안 함; 재개 시 코드가 검증하고 `P02_T7_RESUME`로 출력함).
- 수정본의 Colab 기본 경로 판정(`os.path.ismount("/content/drive")`)이 실제 Colab에서 True인지 — 박스에서는 "마운트 안 됨 → 거절"만 검증됨. 틀리면 조용한 유실이 아니라 시작 거절로 드러남.
- GPU에서의 비트 단위 재현성(cuBLAS 비결정성 때문에 기대하지 않음). T4에서 재개 연속성은 손실·스텝 수로만 확인 가능.

## 3. 실측 검증 — `tests/t7_fault_injection.py`

방법: 실제 `t7_lora.py`의 `main()/train()` 경로(HF Trainer, DurableCheckpoint 콜백, 체크포인트 탐색·검증, `--resume`, 평가 단계 캐시, 최종 어댑터 봉인)를 그대로 실행. 대체한 것은 하네스 내부에서만: 고정 시드의 작은 무작위 Llama(2층, hidden 32), 합성 word-level 토크나이저, 합성 행(학습 168행 → 21 optimizer step; **실제 sealed test 미사용**), `t7_lora.py`에서 부른 경우에만 CUDA/bf16 가능으로 응답, `TrainingArguments(use_cpu=True)`, 생성 4토큰·2행. LORA/TRAIN(accum 8 포함)/SAVE_STEPS/KEEP_CHECKPOINTS는 그대로. 종료는 실제 `SIGKILL`.
판정: 재개 후 실행된 **모든 스텝의 LoRA 파라미터 sha256 지문**이 무중단 기준 실행의 같은 스텝과 일치 + 최종 어댑터 텐서 동일 + 사후 평가 수치 동일 + 21스텝 도달 + 예상한 체크포인트에서 재개 + baseline 파일 바이트 불변 + train_loss가 기준과 같거나 partial로 표시.
대조군: 무중단 2회 실행이 비트 단위로 일치하는지(z). 1차 시도에서 2스레드·병렬 부하일 때 무중단 실행끼리도 미세하게 달라지는 것을 발견해 하네스를 1스레드·deterministic 모드로 고정했고, 4개 동시 실행에서도 어댑터 해시 4/4 동일(8d4170647f5a19ad…) 확인 후 본 실행.

명령: `python tests/t7_fault_injection.py --trainer <t7_lora.py> --work <dir>` (torch 2.15.0+cpu, transformers 4.57.6, peft 0.22.0, accelerate 1.16.0, Python 3.13). 전체 약 3분.

| 시나리오 | bc8d15b (c3e7e8dd…) | 수정본 (76f8ded0…) | 핵심 증거(수정본) |
| --- | --- | --- | --- |
| ref 무중단 | PASS | PASS | 21스텝, 체크포인트 20·21 유지, train_loss 4.226894242422921, 로그 손실 5:4.2219 10:4.2389 15:4.2219 20:4.2221 |
| z 결정성 대조 | PASS | PASS | 지문 불일치 0/21, 어댑터 동일 |
| a1 12스텝 후 SIGKILL → 재개 | 저장·재개 PASS / train_loss 미표시로 FAIL | PASS | checkpoint-10에서 재개, 지문 불일치 0, 어댑터·사후평가 동일 |
| a2 무작위 시각 SIGKILL ×3 | 저장·재개 PASS / train_loss 미표시 FAIL | PASS | 재개 지점 None→checkpoint-5→checkpoint-15, 종료코드 -9,-9,0; 지문 불일치 0 |
| b1 optimizer.pt 절반 기록 중 종료 | 〃 | PASS | checkpoint-15 격리, 10에서 재개, 동일 결과 |
| b2 adapter safetensors 절반 기록 중 종료 | 〃 | PASS | 동일 |
| b3 파일 기록 후 봉인 전 종료 | 〃 | PASS | 동일 |
| b4 봉인 tmp 기록 중 종료 | 〃 | PASS | 동일 |
| b5 회전(checkpoint-5 삭제) 중간 종료 | 〃 | PASS | 반쯤 지워진 5 격리, 15에서 재개 |
| c1 최신 adapter 잘림 | 〃 | PASS | 10으로 폴백 |
| c2 최신 optimizer.pt 잘림 | 〃 | PASS | 10으로 폴백 |
| c3 최신 optimizer.pt 같은 크기 비트 반전 | 〃 | PASS | 봉인 해시로 탐지, 10으로 폴백 |
| c4 최신 trainer_state.json 깨짐 | 〃 | PASS | 10으로 폴백 |
| c5 최신 봉인 파일 삭제 | 〃 | PASS | 10으로 폴백 |
| c6 보존된 2개 모두 손상 | **FAIL**: 둘 다 삭제 후 0스텝부터 재학습, rc 0 | PASS | rc 1 "no verified checkpoint to resume … Restarting from step 0 needs --allow-restart-from-scratch", 학습 0스텝, 손상본 `quarantine/checkpoint-10.0, -15.0` 보존 |
| d1 런타임 재시작(출력 폴더만 새 경로로 복사, 원본 삭제, 새 프로세스) | 저장·재개 PASS / train_loss FAIL | PASS | 새 경로의 checkpoint-10에서 재개, 동일 결과 |
| d2 학습 종료 후 어댑터 봉인 전 종료 | 저장·재개 PASS / train_loss 0.0 미표시 FAIL | PASS | checkpoint-21에서 재개, 어댑터 동일, scope partial 표시 |
| d3 사후 생성 평가 중 종료 | PASS | PASS | 완료 표지로 어댑터 재적재, 동일 결과 |
| e1 출력이 영속 루트 밖 | **FAIL**: 그대로 21스텝 학습 완료 | PASS | rc 1, 학습 0스텝, 출력 폴더 미생성 |
| e2 영속 루트 미마운트 | **FAIL**: 그대로 21스텝 학습 완료 | PASS | rc 1, 학습 0스텝, 출력 폴더 미생성 |
| e3 체크포인트 비활성(`save_strategy="no"` 주입) | **FAIL**: 그대로 학습 완료 | PASS | rc 1 "periodic full-state checkpointing is disabled or changed" |
| e4 `--resume` 없이 기존 출력 재사용 | PASS | PASS | FileExistsError |
| e5 다른 run identity로 재개 | PASS | PASS | "run identity mismatch" |
| 합계 | **5/23** | **23/23** (재실행 T7H_SEED=11도 23/23) | |

bc8d15b 해석: a1–d2의 "FAIL"은 저장·재개 자체가 아니라 D4(train_loss 미표시) 때문이다 — 지문·어댑터·평가는 전부 기준과 동일했다. 실제 저장 실패 유형은 c6(D3), e1–e3(D1, D2).

CPU 단위 테스트(`tests/test_t7_lora_persistence.py`, torch 불필요): 5/5 OK (기존 2 + 격리·영속 루트·체크포인트 정책 검사 3).

## 4. 변경과 라이브 run 호환성
- `data/candidates/p02-r1/t7_lora.py`: D1–D4 수정(설계 변경·새 라이브러리 없음, LORA/TRAIN/평가 사양/게이트 불변). 새 git blob **583ea3571c07965d3a869099f347adcb666403ad**, sha256 76f8ded09aa0abf830f10961e8c30df607b027d337b94c7167b1e9f627096dcc.
- `t7_lora_colab.ipynb`: `TRAINER_BLOB`을 새 blob으로, 설명문 갱신.
- **라이브 run(checkpoint-60)은 bc8d15b(blob 736ca9c6…)로만 재개 가능.** run identity에 trainer sha256이 들어 있어 수정본은 거절한다 — 박스에서 bc8d15b로 만든 run 폴더에 수정본으로 `--resume` → rc 1 "run identity mismatch", 학습 0스텝(실측). Drive의 노트북·`t7_lora.py`는 갱신하지 않았다. 라이브 run에는 D1–D4가 남아 있다: D1·D2는 Drive 출력·저장 설정이 이미 맞으므로 실영향 없음, D3는 체크포인트 2개가 모두 손상될 때만 발생, D4는 최종 train_loss가 과소 기록되므로 최종 체크포인트 `trainer_state.json`의 log_history로 판단해야 함.

## 5. 재발 방지
- `AGENTS.md` "장기 실행·GPU 학습 필수 규칙"과 실행 전 체크리스트 추가.
- CI: `.github/workflows/p02-r1-audit.yml`의 t7-export 잡(이미 CPU torch 설치)에 결함 주입 하네스 실행 추가, 결과 JSON을 artifact로 업로드.
  - 실측: GitHub Actions [47975101547](https://github.com/jaksim0sec/projectAram/actions/runs/47975101547) (커밋 408cafb, Python 3.11.18, torch 2.15.0+cpu) SUMMARY 23/23 PASS (trainer sha256 76f8ded09aa0abf8), artifact t7-fault-injection. TRACE contract check: 408cafb, aebbdc9 success.
- 커밋: 408cafb(코드·테스트·노트북·CI), aebbdc9(감사·AGENTS 규칙·TRACE 기록).

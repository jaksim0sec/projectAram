# Aram runtime T1 (local data prototype)

Python 3.11+ standard library only. From the repository root:

```sh
python -m unittest discover -s tests -p test_runtime.py -v
```

This is a single-operator, single-profile local store, not a service or a model. `Store.session`, `append`, `commit` and deletion methods are operator-facing; never expose them directly to untrusted model output. `commit` accepts versioned, idempotent batches tied to actual user events. `build_context` composes a bounded snapshot, preserving current user input and explicit working constraints; `ScriptedAdapter` is a CPU-only fixture. Its byte counter is not a tokenizer. Session raw events are scoped; explicitly selected long-term experiences and self state are shared within the profile. `goals` are passive notes, not executable jobs.

The initial state update rule requires distinct experience records from two independent sessions for a Self field change. This is a testable conservative policy, not a learned update rule or a final research contract. Working context is explicitly patched by the operator; there is no automatic extraction, model integration, or autonomous scheduling. Experience search uses FTS5 trigram if supported and literal substring fallback for short queries. The digest is an extractive, on-demand projection from original rows; older originals remain available through scoped range reads.

`delete_experience` removes derived memory and invalidates dependent Self/receipts; `purge_session` also removes raw events and dependent records. This is logical deletion within the active DB, not forensic deletion, backup deletion, or revocation of copies previously returned to callers. Store paths and permissions are controlled by the operator. Do not use production personal information in the prototype. T2 must add validation/permissions at the model boundary, actual tokenizer budgeting, selective execution and end-to-end tests. No GPU or training is required for T1.

## T2: 통로 실행 및 프로토콜 학습

```python
from aram_runtime import Store, ScriptedAdapter
from aram_runtime.loop import Runtime, Policy

store = Store(":memory:")
sid = store.session()
eid = store.append(sid, "user", "안녕")
adapter = ScriptedAdapter([{"route": "finish", "speech": ["안녕!", "오늘은 무슨 이야기를 할까?"]}])
print(Runtime(store, adapter, Policy()).run(sid, eid))
store.close()
```

read(검색/상세/세션 조회), update(허용된 변경 및 receipt), finish(0~3 발화, 기본은 1~3)를 분리한다. read/update는 발화를 포함할 수 없고 실제 관측을 다음 호출에 공급한다. 권한 opt-in, 원자적 독립 변경+발화, revision·중복·예산·취소 결과 폐기를 CPU에서 검증했다. 실제 모델은 운영자가 명시적으로 공급한 TransformersAdapter로 연결할 수 있으며 token 단위 Policy를 따로 설정한다(예: input_budget=4096, output_budget=512, total_budget=13824, max_calls=3). 실제 모델은 미실측. 동기적 호출이며 자동 일정·외부 실행 없음.

```sh
python -m unittest discover -s tests -p 'test_*.py' -v
python -m aram_runtime.protocol_data /tmp/aram-protocol-data
# CUDA 환경에서 선택 실행; transformers, torch, peft, accelerate 설치 필요
python -m aram_runtime.protocol_sft --model kakaocorp/kanana-2-3b-instruct --output /tmp/aram-protocol-adapter
```

CPU 20/20 테스트 PASS, 합성 56/28 예제. 모델 토크나이저/추론/실제 LoRA 학습은 NOT RUN. 기존 T1 설명은 이전 단계의 기록이다. 실제 의미적 조회 판단과 대화 품질은 다음 평가에서 검증한다.

## T5: V1 상태 동역학 독립 기준선

```python
from aram_runtime.dynamics import Dynamics, Drive, Observation
engine = Dynamics([Drive(.3, .1, .3)])
engine.apply(Observation('idle', 2))
print(engine.apply(Observation('learn', 1, (1.,))))
```

`python -m unittest discover -s tests -p test_dynamics.py -v` — 독립 CPU fixture 6/6 PASS. 합성 관찰만, 메모리 내 기준선. 기존 Runtime/Store, LLM/학습 또는 실제 사용자 데이터와 아직 연결하지 않음. 전체 통합 및 회상/삭제 정책은 T6에서 검증.

## T6: V1 상태·회상 연결 (합성 관찰용 opt-in)

```python
from aram_runtime import Store, ScriptedAdapter
from aram_runtime.dynamics import Drive, Observation
from aram_runtime.cognition import CognitionV1
from aram_runtime.loop import Runtime

store = Store(":memory:")
cognition = CognitionV1(store, [Drive(.3, .1, .3)])
sid = store.session()
eid = store.append(sid, "user", "synthetic observation")
result = Runtime(store, ScriptedAdapter([{"route": "finish", "speech": ["ok"]}]),
                 cognition=cognition).run(sid, eid, observation=Observation(eid, 1, progress=.5))
print(result, cognition.snapshot())
store.close()
```

`recall_query`는 관련 기억의 선택적 활성화를 요청하는 운영자 입력. 일반 명시적 검색과 분리한다. 현재 상태는 읽기 전용 context hint이며 모델의 상태 변경 권한이나 학습된 은닉 상태가 아니다. V1에서 모델 쓰기는 제한된다. SQLite journal 재생 및 관련 원천 삭제/정정 시 이후 회상 선택 폐기. `python -m unittest discover -s tests -p test_cognition.py -v` 신규 9개 PASS, T5 6개 재실행 PASS. 실제 모델, 전체 기존 회귀와 사용자 데이터 삭제 전체 범위는 미검증. 합성 테스트만 사용.

## T6: V1 semantic boundary and replay

The optional observer generates a flat evidence proposal, not affect values. With a supplied local model and tokenizer, call `adapter.observe(source, elapsed=1, measurement=measurement)` explicitly, then pass the returned ObservedTurn to Runtime.run. Observer and dialogue budgets are separate. The following is a CPU fixture, not actual model inference.

```python
from aram_runtime import Store, ScriptedAdapter
from aram_runtime.cognition import CognitionV1
from aram_runtime.dynamics import Drive
from aram_runtime.observation import ObservedTurn, Measurement
from aram_runtime.loop import Runtime

store = Store(":memory:")
cognition = CognitionV1(store, [Drive(.3, .1, .3)])
sid = store.session()
eid = store.append(sid, "user", "result")
proposal = """@observe known
quote: result
entity: machine
topic: test
kind: task_result
detail: observed result
@end"""
observed = ObservedTurn(proposal, 1, Measurement("independent fixture", progress=.5))
adapter = ScriptedAdapter([{"route": "finish", "speech": ["ok"]}])
print(Runtime(store, adapter, cognition=cognition).run(sid, eid, observation=observed))
print(cognition.trajectory())
store.close()
```

Operator APIs: `predict`, `cancel_prediction`, `other_candidates`, `review_kind`, `revoke_kind`, `correct_observation`, `reset`, `trajectory`. Read-only cognition-mode model mutation boundary remains. State is replayed from synthetic observations; corrections and revoked/deleted sources invalidate dependent predictions and selections conservatively. The exported whole journal includes results and therefore must be filtered by input-time visibility before training. This is not a full user-data deletion guarantee.

```sh
python -m unittest discover -s tests -p "test_*.py" -v
python -m aram_runtime.world_probe
```

Full code CI 62/62 PASS and TRACE checks PASS ([run](https://github.com/jaksim0sec/projectAram/actions/runs/46580123098)). Actual model and tokenizer NOT RUN; see task record for constraints.

# Aram V2 isolated reference runtime — CHAIN-001/T1

No scheduler, network, training, V1 migration or numeric state. Use a separate database path. Python standard library for scripted tests.

```bash
python -m unittest discover -s tests -p 'test_chain_v2.py' -v
python -m unittest discover -s tests -p 'test_*.py' -v
```

Example of a no-user chain, using fixed scripted outputs (not LLM evidence):

```python
from aram_chain import Chain, ScriptedAdapter

c = Chain("aram-v2-local.db")
try:
    result = c.run(ScriptedAdapter([
        "@remember\nhere\n색의 관계\n색 자체보다 대비가 궁금하다.\n\n@conclude\n이 생각을 기록하자.",
        "@search\n색 관계\n\n@conclude\n제목을 보고 다음에 고르자.",
    ]), max_calls=2, run_id="local-example-unique-1")
    print(result)
    print(c.preview()[1]["content"])
finally:
    c.close()
```

Use actual offered ref from the result/next input; no guessed ID. A new operator invocation can read it, followed by a separate revision invocation with new title and content. `@finish` closes current context; `new=True` explicitly starts another. `@park` requires `resume=True`. `run_id`/step `request_id` are unique operator retry identifiers, not model arguments; use a new ID for new work. `user_event` stores actual external speech; `acknowledge` is operator service confirmation. `take_outbox` only returns queued messages, `acknowledge_delivery` is explicit confirmation, not actual network delivery. `delete` and `reset` are operator controls and can invalidate dependent context.

Actual local inference adapter (requires independently provided local model/tokenizer):
```python
from aram_chain import Chain, LocalTransformersAdapter
# model and tokenizer supplied by operator; do not auto-download or train.
adapter = LocalTransformersAdapter(model, tokenizer, max_input_tokens=4096, max_new_tokens=512)
c = Chain("aram-v2-local.db")
try:
    print(len(adapter.encode(c.preview())))
    print(c.run(adapter, max_calls=2, run_id="local-model-probe-unique-1"))
finally:
    c.close()
```

For exact tokenizer comparison, tokenize the real V1 `aram_runtime.flat_protocol.INSTRUCTION` and V2 `aram_chain.manual(Policy().commands)` as strings and use the actual chat template on each real input snapshot. Compare matched user-source memory/search/read/revision traces where both support them, total input/output tokens and failed attempts, then V2 no-user trajectories separately (V1 cannot start them). Actual model/quality NOT RUN at T1. No automatic model download.

See [executable contract and limits](../docs/architecture/ARAM_V2_INTERACTION_MODEL.md#9-owner-approved-t1-executable-contract--2026-12-09).

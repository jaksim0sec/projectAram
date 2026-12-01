# Aram runtime T1 (local data prototype)

Python 3.11+ standard library only. From the repository root:

```sh
python -m unittest discover -s tests -p test_runtime.py -v
```

This is a single-operator, single-profile local store, not a service or a model. `Store.session`, `append`, `commit` and deletion methods are operator-facing; never expose them directly to untrusted model output. `commit` accepts versioned, idempotent batches tied to actual user events. `build_context` composes a bounded snapshot, preserving current user input and explicit working constraints; `ScriptedAdapter` is a CPU-only fixture. Its byte counter is not a tokenizer. Session raw events are scoped; explicitly selected long-term experiences and self state are shared within the profile. `goals` are passive notes, not executable jobs.

The initial state update rule requires distinct experience records from two independent sessions for a Self field change. This is a testable conservative policy, not a learned update rule or a final research contract. Working context is explicitly patched by the operator; there is no automatic extraction, model integration, or autonomous scheduling. Experience search uses FTS5 trigram if supported and literal substring fallback for short queries. The digest is an extractive, on-demand projection from original rows; older originals remain available through scoped range reads.

`delete_experience` removes derived memory and invalidates dependent Self/receipts; `purge_session` also removes raw events and dependent records. This is logical deletion within the active DB, not forensic deletion, backup deletion, or revocation of copies previously returned to callers. Store paths and permissions are controlled by the operator. Do not use production personal information in the prototype. T2 must add validation/permissions at the model boundary, actual tokenizer budgeting, selective execution and end-to-end tests. No GPU or training is required for T1.

# CHAIN-004/T1 — Stage 0, preserve authored cognition

Baseline main `06a684616ed3a27c8e7e4084761eaa33b09338f0`. One bounded correction to the [successor profile](../../architecture/ARAM_V2_SUCCESSOR_PROFILE.md). No changes to PSM, data, learned inference, legacy execution or training. The research goal of developing and reusing one's own understanding predates this task. See the [education report](../../research/ARAM_V2_COGNITIVE_EDUCATION.md) and [scenario method](../../training/ARAM_V2_SCENARIO_METHOD.md).

## Evidence

Local CPU Python 3.12.16. Run `python -m unittest discover -s tests -p test_chain_continuity.py`. The baseline lost a registered motivation distinction behind two newer practice notes at H=1, returned a false cross-boundary substring, and omitted a long registered Note without a readable handle. It lacked shock_trace. Corrected one initial test counting blank separators as Notes and restricted handle assertions to the actual user envelope.

| Requirement | Evidence after correction |
| --- | --- |
| Preserve learning opportunities without choosing a lesson | PASS delayed_relation and late_recovery. Two unrelated turns can intervene. Only an explicit Note becomes eligible, including after a real search/read. |
| Respect retrieval scope and permissions | PASS no_synthetic_match, oversize_reference, token_limit and ticket guidance. Full and title-only inputs, actual read, unauthorized revision rejection, deletion, disabled read, zero and tiny budgets covered. Token tests use a deterministic surrogate locally. |
| Preserve event-level variation and avoid calibration by anecdote | PASS owner_relative_shocks and saturation_order. Original adjusted fixture counts 0/2/2/0/1, fixed-history multipliers 0, 1 and 2, invalid scale, clipping, zero, order and no mutation. |

On the owner fixture the second output's V goes 0.042045 → 0.021250 → -0.020338 → 0.000456. Half and double relative q give 0.021250 and -0.041133 at its endpoint. These are sensitivities, not an optimal scale. The original did not register the inference as a Note. Separate structural controls exercise registration without editing the owner source.

Full local `python -m unittest discover -s tests -p 'test_*.py' -v`: 258 run, 257 PASS, 1 skipped trained-adapter dependency (also skipped on baseline). TRACE checker and Node regression run separately. Target tokenizer and adapter checks belong to integrated CI. No claim of learned selection, paraphrase understanding, long-term retention quality or personal judgment. Evidence of judgment formation with Kanana and the proposed training method comes before persistence/internalization work.

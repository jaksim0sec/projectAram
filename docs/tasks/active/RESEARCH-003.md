# RESEARCH-003 · Local CPU and experience-dependent weight changes

Baseline main 486bbb267fc6e2c84c5e5693554ec82cf71a5428. Owner asks for an efficient 4700U/16 GiB prototype. Isolate from live chains, held experiments and training. No dataset generation, automatic writes, downloads of model weights, lifecycle changes or model adoption. Preserve source checkpoints. [Design and use](../../../experiments/local_heart/README.md).

## T1 · CPU prototype

| ID | Acceptance | Direct check |
| --- | --- | --- |
| E1 | Bounded paired residual fit, reject conflicting controls and excessive writes | python -m unittest discover -s tests -p test_local_heart.py |
| E2 | Changed logits with identical IDs, protected context, persistence without runtime hook, undo | same suite with tiny CPU Qwen3, save and reload |
| E3 | Warm and cold logits agree within tolerance before/after edit, no stale suffix, generated IDs match reference | same CPU suite |
| E4 | Weight-only CPU path, exact prefix accounting on existing A1 without production or weight downloads | CPU CI and pinned tokenizer diagnostic |

## T2 · Device and behavioral evidence

NOT RUN on actual Yoga/Kanana. Measure load, peak RAM, prompt and token latency, held-out and unrelated drift independently. No semantic claims from synthetic tests. Real long-running jobs require separate durable recovery tests per AGENTS.md.

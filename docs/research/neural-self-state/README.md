# V2 neural self-state research evidence — 2026-12-11

Research package for [RESEARCH-001](../../tasks/archive/RESEARCH-001.md). All source documents are proposals and research evidence, not accepted architecture or verified Kanana capabilities. Runtime baseline `522d36582c3812715d5bee10a42ad0f0d5e18b3c`; model revision `6a5d7889964c4c590299d16e309eabab1f73f8a9` as cited by the reports. No model weights, private user records, production corpus, or credentials included.

## Original uploaded artifacts

| Original attachment | Repository copy | SHA-256 of supplied bytes |
| --- | --- | --- |
| aram_self_state_research.md | [Initial Astra study](sources/aram_self_state_research.md) | 7434df1ca33687b2c242497804eedb1a6e3e2452ab1091736abd0987615fb81e |
| aram_internal_state_candidates.md | [Astra A/B and continuity study](sources/aram_internal_state_candidates.md) | 0b83e51d4b23e0d519e601627ece3981086ffbe56646e3cbbab0d56f5942cad8 |
| aram_v2_five_approaches(1).md | [Sol five independent candidates](sources/aram_v2_five_approaches.md) | a6d68528475319fd87867bd8720a6e1df44518a54d4ec11028016a8afee4adce |
| aram_v2_simulation_evidence(1).zip | [Sol simulation archive](sources/aram_v2_simulation_evidence.zip) | a84051ad9b223c71fa759a80ffb868935a80c4899d7f1bd10fd2fcf094325081 |

The three Markdown files were retrieved as full text with original terminal newline restored; Git blob hashes match local originals. ZIP is exact binary. ZIP contains README.md, simulate.py, results.json. Replay in a disposable directory with Python and NumPy 2.3.5: extract ZIP, retain original results.json, run `OPENBLAS_NUM_THREADS=1 python simulate.py`, compare parsed original and new JSON. This was executed locally at registration: exit 0, every result group matched. No actual LLM calls. Different BLAS may affect tiny residuals; retain raw results.

## GPT prior research R1–R3 — consolidated from conversation

R1: ICL changes conditional activations without modifying weights. [Task vectors](https://aclanthology.org/2023.findings-emnlp.624/), [function vectors](https://arxiv.org/abs/2310.15213), and [in-context vectors](https://proceedings.mlr.press/v235/liu24bx.html) show transfer of some demonstrated behavior by activation intervention. EDAS was a *proposed* experience-derived activation state, not an established algorithm: matched contrasts, calibrated extraction/injection, scope-aware application, and versioned retention. No evidence that arbitrary preferences, exact facts, or complete prior reasoning can be extracted from a final hidden state. Sol's task/persona reports are more concrete and overlap this proposal; do not treat EDAS as another mandatory component.

R2: [Prompt Baking](https://arxiv.org/abs/2409.13697), [context distillation](https://arxiv.org/abs/2209.15189), and [Toolformer](https://arxiv.org/abs/2302.04761) motivate learning stable conventions rather than repeating their entire prompt. Compare direct SFT with prompt-conditioned teacher distillation only if the teacher can do the task; no extra distillation phase by default. Teach first-person attribution, concepts, command semantics and ability to interpret current capabilities, without predetermining personal preferences. Keep authority, actual observations, reference scopes and available capabilities explicit and trusted. Initial replay measured 292/320 tokens in the system block (identity only 5); PSM block separately 27–32 tokens. Counts are not measured latency or cognitive interference. Current manual remains required unless a prospective comparison and owner contract change support reduction.

R3: [MemGPT](https://arxiv.org/abs/2310.08560), [Lost in the Middle](https://aclanthology.org/2024.tacl-1.9/), [StreamingLLM](https://arxiv.org/abs/2309.17453), [RMT](https://arxiv.org/abs/2207.06881), [AutoCompressors](https://aclanthology.org/2023.emnlp-main.232/), and [COCONUT](https://arxiv.org/abs/2412.06769) motivate separating recent explicit working text, durable evidence, disposable exact-prefix cache and learned latent continuity. CCS is a proposed bounded prior-note plus authoritative event continuation, with optional authored handoff only after replacing all current conclude functions. Astra's 27 transitions included 22 with prior notes; among those 22, median substitution +10 input tokens, isolated prior conclude span median 28 tokens; five transitions lacked notes. These are tokenizer observations, not semantic or combined per-turn savings. Sol recurrence stress shows retention/overwriting tradeoff only. Preserve current required conclude (charter C11–C17), parser and runtime until explicitly approved successor contract and empirical evidence. Cache does not itself guarantee semantic continuity.

Earlier conversation ranked several candidates before independent evidence; owner corrected this. No candidate is adopted. Current research purpose is evidence-based shortlisting under limited resources, then concentrated real-model testing; no full factorial training program. [Current technical review](GPT_ASSESSMENT.md).

## Selection synthesis

[T2 analysis](ASTRA_ASSESSMENT.md) and [advisor](T3_ADVISOR.md) are integrated by [T3 selection](T3_SELECTION.md). Research scope complete only; real-model efficacy, implementation and adoption remain unverified/unapproved.

[Colab reference experiment preparation](COLAB_SCREEN.md) (RESEARCH-002): no actual model execution or adoption.

[Carrier v3 retained transport observations](CARRIER_V3_EVIDENCE.md) — supplied run evidence only; no semantic selection or adoption.

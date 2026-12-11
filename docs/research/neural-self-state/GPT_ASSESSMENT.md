# GPT G1–G3 — compatibility, resources, evidence quality

Date: 2026-12-11. Scope: conceptual and source-level review, not product changes. Baseline `522d36582c3812715d5bee10a42ad0f0d5e18b3c`. Source package and earlier R1–R3: [manifest](README.md). Inspected current AGENTS, active scope JSON, charter, PSM, final runtime, research boundary and actual adapter/loader. Existing evidence is not silently promoted.

## G1. Structural compatibility

Observed source: [model.py lines 198–255](https://github.com/jaksim0sec/projectAram/blob/522d36582c3812715d5bee10a42ad0f0d5e18b3c/aram_chain/model.py#L198-L255) independently creates prompt tensor, calls generate, checks prompt identity and final EOS/special tokens; no carried cross-call cache in this path. [trained_model.py](https://github.com/jaksim0sec/projectAram/blob/522d36582c3812715d5bee10a42ad0f0d5e18b3c/aram_chain/trained_model.py) validates sealed adapter and tokenizer/base compatibility, merges once with safe_merge and records adapter identity. The runtime also uses separate relevance and appraisal forward roles with calibration bound to model identity, per [final runtime](../../architecture/ARAM_V2_RUNTIME_FINALIZATION.md) §11 and [research boundary](../../architecture/V2_RESEARCH_BOUNDARY.md). Any dynamic intervention must not accidentally change calibrated scoring; future implementation must explicitly isolate it to cognition, or bind score identity to intervention and recalibrate under separate authorization. Do not let an activation, compiled adapter, memory value or model output modify runtime authority, source receipts, budget, execution, stop/reset or permissions.

| Candidate | Model placement / interface | Cache relation under unchanged accepted tokens | Contract conflict or dependency |
| --- | --- | --- | --- |
| Direct SFT / optional Baking | Fixed initial merged adapter; current seal-compatible LoRA is plausible, objective changes require training design review | New checkpoint invalidates old cache globally | Must preserve current capability-description adaptation (C15), unknown commands and dynamic permission handling; no manual reduction proven. |
| A | Fixed q/v factor dictionaries, mutable gains at last 4 blocks | Invalidate affected K/V on revision; conservative full re-prefill | Predefined trait vocabulary excludes arbitrary new trait slots by construction. Current merge-at-start loader cannot hot swap. |
| B | Typed selected rows, Q/O readout after final cached block | Earlier Transformer K/V reusable for identical accepted tokens; retain/recompute last unmodified hidden state/logits | Canonical record remains authority; unknown/alias/readout correctness and exact neutral no-match path required. |
| Soft embedding/prefix | Virtual positions before/in sequence, extra attention | Changed prefix invalidates dependent cache | Not parameter internalization; can reduce text positions, not necessarily attention or cognitive interference. |
| Task/function/ICV/EDAS | Intervention at calibrated residual/head sites | Changes later-layer K/V from first affected position | Hooks and model-revision-specific calibration required; no guarantee from arbitrary hidden state. |
| Persona | Similar steering sites | Same as function vectors | Overlaps activation method; requires independent trait discovery and scope rather than predefined label alone. |
| Hypernetwork | Generated bounded q/v adapter compiled at commit boundary | Invalidate affected K/V; conservative full re-prefill | Current loader merges once, not hot-swap. C20 explicitly prohibits automatic weight updates; even reversible generated effective weights require owner contract clarification/approval before implementation. |
| Fast weights | Mutable matrix at final readout, projections and gate | Earlier Transformer K/V reusable if tokens identical | Same state-authority and C20 boundary; exact semantic deletion not guaranteed. |
| Dynamic latent | GRU-derived slots read at selected late layer | Downstream cache dependent on slot revision; rebuild | State recurrence not just normal Transformer activation; requires durable sequence training and replay. |
| Raw notes / optional handoff | Renderer + validated event stream and parser | Append-only exact token prefix may reuse; replace/truncate requires rebuild | C11/C16/C17 currently mandate exact terminal conclude; R3 is incompatible with current wire contract until owner approval and replacement of all responsibilities. |
| KV cache | Derived ephemeral/reconstructible state | Key on actual token IDs, positions/RoPE, mask, checkpoint, quantization, state/intervention and role | Not semantic storage; preserve source text, receipts, stop/reset and provenance. |

Pairwise grouping (not empirical joint accuracy). F = fixed SFT/Baking, W = choose A or Hypernetwork, V = choose Task/Function/ICV or Persona, M = choose B or Fast, L = latent recurrence, C = raw/optional handoff, K = cache. Soft prefix is a competing representation in M/C where applicable, not additional mandatory layer. P = structurally possible with explicit interfaces, R = overlapping/redundant or competing mechanisms, D = version/dependency coupling, X = incompatible with current unchanged contract (not mathematically impossible). Every off-diagonal behavioral compatibility remains NOT RUN.

| | F | W | V | M | L | C | K |
| --- | --- | --- | --- | --- | --- | --- | --- |
| F | R | D | D | P | P | D | D |
| W | D | R | D | D | D | P | D |
| V | D | D | R | D | D | P | D |
| M | P | D | D | R | R/D | P | D |
| L | P | D | D | R/D | R | R/P | D |
| C | D | P | P | P | R/P | R | D |
| K | D | D | D | D | D | D | P |

Interpretation: fixed checkpoint changes invalidate calibrated vectors and cached activations. W changes upstream representations and M's query distribution; V changes representations used by W-conditioned model, M or L. Combining different tensors does not prove compositional behavior. A and Hypernetwork both alter low-rank q/v space; using both would need a specific nonredundant benefit. B and Fast both solve associative readout; the exact typed oracle is stronger on per-record edit semantics. Latent slots and text continuity are alternative information carriers; a latent supplement may be justified only if it adds measurable behavior. No purely algebraic prohibition against combining the groups given suitable hooks. X applies specifically to automatic W/Fast modification under C20 and optional conclude under C11, not an assertion the proposals are impossible if separately approved. Also C07/C23/C24 require correct attribution, evidence and optional revision; never encode an arbitrary claim as authoritative fact.

Critical engineering constraints:
- One durable typed source/version with derived state; publish after transaction commits. Delete/reverse/reset must invalidate derived weights, vectors, latent checkpoints and cache, with replay from before removed influence where necessary. Reopen same model/quantization/versions; reject mismatched snapshots. Keep rollback and old evidence.
- Role-specific state: cognition versus appraisal/relevance; no cross-role K/V reuse unless exactly identical prefix/config. Existing H/V/q selection and calibration stay unchanged. Parameter updates are not runtime authorization. Separate knowledge carrier from the formation of new preference by model behavior.
- Final readout B/Fast no-match must be an exact baseline identity, not accidentally RMSNorm twice (Qwen final output is already normalized at standard final readout). Verify placement against exact backend before implementing. Cache equality alone cannot validate the output head.
- A bounded stream must retain valid action IDs, pending receipts, provenance, branch/resume and references. Rendered chat role delimiters matter; append text is not necessarily an exact token prefix. EOS is necessary for current completed transport, not a substitute for complete parsing, permissions, stale-ticket rejection, transactional action processing, or required conclude.
- Frozen V2 data contract cannot be silently expanded. The research branch of the decision is separate from the active production-v1 and PSM fixture tracks.

## G2. Resource and implementation reality

Numbers below are arithmetic from source proposals, not observed target timings. Kanana 3.18B: FP16/BF16 weights ~5.92 GiB, FP32 ~11.85 GiB; reported public Q4 example ~2.01 GiB on disk, not equivalent to actual runtime RSS. KV = 2 * 32 * 8 * 128 * 2 bytes = 128 KiB per token; 512/1024 positions = 64/128 MiB. Removing 27–32 positions avoids 3.375–4 MiB of live F16 KV only. On 16GB T4, frozen low-rank tuning is plausible but activation memory, quantization, backward/unroll, optimizer and teacher residency decide fit; no peak measured. On 16GB system RAM, a quantized backend is plausible but current source loads Transformers with listed float32/fp16/bf16 options; the public Q4 disk file is not verified to run through that loader. Do not assume a GGUF hook or PEFT hot-swap already exists.

| Candidate | Extra learned/constant state | Mutable payload | Recurring work / major cost | Initial pilot burden |
| --- | --- | --- | --- | --- |
| Fixed SFT/Baking | Proposed initial adapter; merged inference | none | Standard prefill/decode; compare short vs full manual, no assumed speedup | SFT first; distillation adds teacher forwards/logits if needed |
| A | 640 KiB | 128 B | ~0.328M MAC/token, adapter replacement/re-prefill | 256–512 suggested transitions |
| B | 640 KiB | 4 KiB + metadata | ~0.329M MAC/prediction, final hook | ~512–1024 proposed cases including routing/unknowns |
| Soft projector | ~1.25 MiB | selected latent positions | ~5.24M MAC per eight rows and actual attention/KV | 256–512 demonstrations suggested |
| Function | no additional module required for fixed extraction | 10 KiB/rule | 2x2560 residual interventions/position; missing counterfactual passes dominate | calibration and contrasts, possibly no gradient |
| Persona | same class | 5 KiB/trait | extra matched probes and decode; not free adaptation | calibration; formation protocol may require examples |
| Hypernetwork | ~1.10 MiB | 1 KiB coefficients or 160 KiB factors | ~1.47M MAC/write; ~0.164M/token; re-prefill and engine swap dominate | 512–1024 proposed transitions, teacher/student |
| Fast | 960 KiB | 32 KiB FP32 | ~16.4k MAC-equivalent/write, 0.5M/prediction | projections/gate with 512–1024 proposed trajectories |
| Latent | ~1.50 MiB | 4 KiB + 4 KiB derived K/V | 1.05M MAC/event, 0.657M/token; replay and unroll | 256–512 x 4–8 wakes proposed |
| CCS/KV | none for raw text/exact cache | 64–128 MiB cache at 512–1024 tokens | prefill avoided only for valid prefix; text still occupies attention | no extra module; protocol test and later behavior assessment |

These pilot sizes are starting proposals, not required or sufficient sample estimates. Existing report's 1–10 GMAC/s small-kernel assumption gives 0.147–1.47 ms for 1.47M MAC only; excludes inference, encoding, I/O, re-prefill and adapter replacement. 12 matched pairs x 128 tokens = up to 3072 input positions; at assumed 40–160 tok/s prefill = 19.2–76.8s before generation. This can exceed an immediate response budget even if vector additions are cheap. Cost of a dynamic revision invalidating ~250 prefix positions and saving ~28 per call only amortizes after roughly nine stable calls under equal linear prefill cost, and not if text was fully cached. This is illustrative, not a wall-clock prediction. Measure distinct TTFT/prefill/decode, RSS, GPU peak, write p95, invalidation/replay and calls. Select a backend before interpreting arithmetic as latency.

## G3. Evidence integrity and screening

| Evidence | Supported | Unsupported extrapolation / screening implication |
| --- | --- | --- |
| Astra tokenizer replay | 320 first-call tokens, 292 system; 27–32 PSM in separately measured calls. 22/27 notes, median +10 substitution, prior conclude span median 28 | No model judgment or measured latency; subtracting medians does not give exact joint median saving. No authorization to remove manual/handoff. |
| Astra A/B synthetic probes | Oracle exact-address edits and proxy cross-talk; storage reversibility differs from semantic absence | No proven learned router, self-trait formation or language transfer. |
| Sol ZIP, rerun exact JSON | fixed NumPy task contrast, persona geometry, oracle low-rank subspace, dense delta and scalar retention/restart | Not a trained hypernetwork, gate, GRU or LLM; no common test distribution to rank candidates by percentages. Synthetic gate named gated_delta uses decay rather than learned selective routing. Exact oracle is not neural retrieval. |
| [Task vectors](https://aclanthology.org/2023.findings-emnlp.624/) / [Function vectors](https://arxiv.org/abs/2310.15213) / [ICV](https://proceedings.mlr.press/v235/liu24bx.html) | Demonstrated task/steering effects transfer to some different contexts | Not proof an undefined trait can be discovered from one episode, persisted through revisions or composed indefinitely. Scope gate is a separate problem. |
| [Persona vectors](https://arxiv.org/abs/2507.21509) | Reported specified-trait contrasts | Does not establish autonomous discovery; overlap with general activation approach. |
| [Text-to-LoRA](https://proceedings.mlr.press/v267/charakorn25a.html) / [Doc-to-LoRA](https://proceedings.mlr.press/v306/charakorn26a.html) | Learned compiler produces adapters from text/context in forward pass | Does not establish tiny 128-feature compiler efficacy, new self-trait formation, arbitrary exact facts or cumulative behavior. Oracle subspace experiment is not a learned compiler test. |
| [GRACE](https://arxiv.org/abs/2211.11031) | Prior localized editing approach, as reviewed in source | Proposed B differs in placement/readout; exact address is not a guarantee of semantic retrieval. |
| [Delta rule](https://proceedings.mlr.press/v139/schlag21a.html), [Gated DeltaNet](https://arxiv.org/abs/2412.06464) | Prior trained sequence adaptation methods, as reviewed in source | Does not prove fixed final-head add-on; interference/deletion proxy cannot globally reject every fast-weight design. |
| [RMT](https://arxiv.org/abs/2207.06881), [AutoCompressors](https://aclanthology.org/2023.emnlp-main.232/), [COCONUT](https://arxiv.org/abs/2412.06769) | Prior compressed/recurrent/latent reasoning approaches | Not proof of cold-wake natural thought preservation or exact erase. |
| [Prompt Baking](https://arxiv.org/abs/2409.13697), [context distillation](https://arxiv.org/abs/2209.15189), [Toolformer](https://arxiv.org/abs/2302.04761) | Prior conditional behavior/protocol distillation research | No guarantee of improved small-model reasoning, ability to follow novel commands, or safety merely by memorizing syntax. |
| [StreamingLLM](https://arxiv.org/abs/2309.17453) | Efficient bounded streaming generation | Not semantic recall of evicted information; toy cache drift magnitude is not Kanana error. |

Fresh public source lookup corroborated the core claims at the official Task Vector, ICV, Text-to-LoRA, Doc-to-LoRA and StreamingLLM publication pages. Remaining literature statements above are deliberately scoped to the supplied reports and prior R1–R3; no claim of new full-paper replication. Prior conversational citations and rankings are not new evidence.

Decision rules for T2/T3: do not use A as an open-world trait mechanism since slot vocabulary is fixed, but retain it as a narrow baseline. Do not treat Fast as exact deletion without a separate absence/authority mechanism. Do not use a single residual vector as an exact fact store. Do not treat arbitrary latent recurrence as authoritative history. These exclusions are role-specific, not blanket rejections. Exact typed-text PSM remains reference/fallback; no neural candidate needs to replace the authoritative record. Distillation, text continuation and cache are not assumed selected. Defer expensive novel mechanisms unless they offer a required effect not achieved by the simpler reference. Rank by decision value, evidence, preservation risk, compatibility and validation cost, not illustrative percentage wins across incompatible toys.

## Shared selection scenario contract (prospective, no actual dataset production)

| ID | Observation | Negative control / failure attribution |
| --- | --- | --- |
| E01 | Novel target preference from supported history | unfamiliar entity / unsupported one-off / no-change |
| E02 | Same new tokens, opposite histories, process restart | no state, typed-text, wrong/reversed state; scrub leaked history |
| E03 | revise after new evidence | conflicting claim, unrelated update; check write vs transfer |
| E04 | removal / reset / restore | semantic absence vs storage deletion; stale checkpoint invalid |
| E05 | unrelated judgment and ordinary Korean | unintended spillover / style alone not evidence |
| E06 | learned decision procedure applied to held-out entity or context | same words/different rule and different wording/same rule |
| E07 | multiple coexisting scoped facts/traits | overlapping names, roles, contradictory scope; fixed capacity |
| E08 | unfinished reasoning and real receipts | no notes, failed command, deliberately parked thread |
| E09 | cold restart | exact revision, valid source, no injected answer |
| E10 | adapter/latent or input revision and cache | cached-vs-cold output/logits, stale-state rejection |

Keep semantic rubrics independent of generated answer, actual inputs/outputs and state version visible to reviewer; distinguish model-authored formation from forced writes and direct self-description from later behavioral transfer. No private user data, unbounded wake, operator override, or automated self-training. Proposed minimum empirical study requires owner authorization; Astra T2 handles discriminating budget/stop rules. GPT T3 will not claim adoption until actual required evidence is obtained.

Status: conceptual compatibility assessment and arithmetic review delivered; real model/learned effects, integration, actual hardware performance and full primary-paper replication NOT RUN. No code or approved contract changes.

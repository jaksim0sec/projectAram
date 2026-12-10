# Aram V2 local runtime — CHAIN-001/T1

The current executable contract is [interaction model §11](../docs/architecture/ARAM_V2_INTERACTION_MODEL.md#11-owner-approved-first-person-runtime-and-model-boundary). No scheduler, network inference, training, or V1 migration. Score-free by default; optional integrated prior-context experiment described below.

## Run

Python standard library is sufficient for the runtime and scripted integration tests:

```bash
python -m unittest discover -s tests -p 'test_chain_v2.py' -v
python -m unittest discover -s tests -p 'test_*.py' -v
python -m aram_chain --db aram-v2-local.db --preview
```

For an already installed **Kanana-2-3B-Instruct** full local checkpoint, with its matching tokenizer and a compatible PyTorch/Transformers installation:

```bash
python -m aram_chain --db aram-v2-local.db --model /path/to/local/kanana-2-3b-instruct --calls 4 --device cpu --seconds 180
```

The checkpoint path is operator input, not a model-accessible path. The command never downloads weights; no training or external inference endpoint. Use a separate database. The default finite quantum ends at the call budget, deadline, park, or finish. A subsequent explicit run can continue an open context; use --resume for parked and --new for closed. The deadline is checked before/after synchronous generation, not a hard kill inside model.generate. The CLI accepts --user-file with the original UTF-8 text. Local outbox items are queued, not automatically delivered. Programmatic operator APIs handle delivery and user-event acknowledgement.

## Model-agnostic input/output

```python
from aram_chain import Chain, Generation

c = Chain('aram-v2-local.db')
try:
    ticket = c.prepare()
    messages = ticket.model_input()
    # A supplied model consumes messages and returns generated text + actual completion metadata.
    result = c.submit(ticket, Generation('@conclude\n이 생각은 다음에 이어도 되겠다.', True))
    print(result)
    print(c.prepare().model_input())
finally:
    c.close()
```

The sample text and complete=True are a **scripted fixture**, not inference evidence. Real callers must derive completion from their actual generation backend; do not mark cutoff output complete. Optionally supply input_check to submit for a model tokenizer budget preflight. Chain.step(adapter) and Chain.run(adapter) use this same path; an adapter implements generate(messages) -> Generation. A prepared ticket is local and revision-bound; it cannot authorize stale or mismatched writes. Do not reuse a request ID for distinct operations.

## Local model boundary

- aram_chain/__init__.py: SQLite, journal, full numbered self document immediately followed by exact conclude, optional later, concept dictionary (뜻/내게), title-first normalized lexical search, typed relative references, external events/receipts, parser, transaction/restart/stop logic. Standard library only.
- aram_chain/model.py: actual model-specific chat-template application and tokenizer IDs, input/context token limit, model.generate, generated suffix/EOS, exact decoding without silently dropping internal reserved tokens. Uses the installed snapshot and actual generation_config; no hardcoded EOS.
- aram_chain/__main__.py: local operator entry point; --model existing path or --script JSON list of fixed outputs, or --preview. All use the same core.
- Reference: kakaocorp/kanana-2-3b-instruct, revision 6a5d7889964c4c590299d16e309eabab1f73f8a9 (official chat_template.jinja). Template has system/user/assistant transport roles, trims message edges, and defaults to no_think. Transport user role is not proof of external user authorship. Adapter explicitly requests no_think and protects literal reserved marker strings; raw stored input is unchanged. Input-end framing protects trailing whitespace from template trim. The first-person manual and authored passage remain separate from external quotations. No guarantee of semantic prompt-injection immunity.
- Model loader expects a compatible Qwen3 full local model directory. Matching tokenizer/config and checkpoint provenance are operator responsibilities; adapter-only LoRA loading and automatic merging are not implemented. The real Kanana tokenizer and weights were unavailable for the audit, so actual model/tokenizer behavior remains NOT RUN.

See [T1 evidence](../docs/tasks/active/CHAIN-001.md) for verified revision and remaining evaluation.

The test suite includes a fictional eight-invocation storyline driven by a scripted model substitute consuming actual runtime inputs. It starts without a seeded persona, reads real local fixture records, writes and revises its own natural-language self text, handles a missing answer and restart, and distinguishes an external claim from its own record. This is an integration test, not a model evaluation or training corpus. `@read later` shows a bounded subset; other active items are available through existing search/read. Historical action-result summaries can be searched and read without reexecuting an action.


## T1 interface cost and matched local probes

`python -m aram_chain.probe` reports character/byte costs of actual runtime snapshots and V1/V2 command examples; tokenizer and inference remain explicitly NOT RUN. Use `--tokenizer /path/to/local/tokenizer` for actual template token counts without loading weights, or `--model /path/to/local/checkpoint --output-tokens 256` for the bounded six-generation paired diagnostic. The three fictional states are cold start, self-authored continuity, and an unanswered question with a new external claim. Each renderer receives the same saved state and each actual output is submitted to its own in-memory copy. The program records real output, actual runtime acceptance and errors, not automatic semantic scores. Review later reasoning/source attribution, ordinary Korean, correct action/closure and response to the user claim independently; valid alternative responses are allowed. No automatic retraining, external inference or downloads. Manual counts differ in capability coverage; V2 handoff overhead is reported separately. A small paired diagnostic is not a general ability or learnability benchmark.


## Integrated local tendency experiment (DY01–DY06)

The same Chain accepts an operator Policy(context_mode="neutral" or "conditioned",
feedback_context=True). Off preserves the previous wire and required inputs.
No new model commands. H and V are in the frozen operator ticket and committed
generation metadata, not mandatory output tokens. Optional actual historical
excerpts (up to two, 700 characters) are ranked after mandatory context; explicit
read/search and required evidence are unchanged. The neutral mode uses the same
candidate pool without H/V ranking. Feedback can be enabled separately.
A committed invocation ticks the clock once; preview/retry/failed dispatch do not.
Record assessments with Chain.record_assessment(target_id, target_version,
outcome_id, q, reason) only after an actual eligible latest read result, with
target visible in that invocation. IDs are operator-side inspect() IDs, not
model-authored parameters. Chain.record_feedback(target_id,target_version,
outcome_id,reason) stores separate attributed feedback and does not change H/V.
Chain.tendency() reads current projection. Both methods verify source and version,
reject conflicting duplicate events, and use the existing SQLite transaction.
No automatic semantic judge, policy optimizer, slow trait adaptation or actual
Kanana training; compare actual model effects separately. See interaction §14.
CLI supports --context-mode and --feedback-context for an already populated
experimental database. Operator assessment API remains local only.

Matched coefficient isolation is available with `--context-mode h-only` or `v-only` on the same saved state. A feedback condition reserves at most one of the existing optional excerpt slots for a relevant attributed evaluation. An appraisal requires the actual full prior-context text to have been visible (exact handoff, full read or untruncated optional excerpt); a title-only record cannot justify it. Explicitly reading feedback exposes its actual target and outcome refs. Numeric state never grants read/revise privileges or alters required context.

The initial numeric assessment producer further requires actual local material/answer content returned by read/ask. A title search or repeated self-recall is not independent evidence. The same normalized observation content cannot produce a second impulse for the same target/version/chain, even with a new receipt ID. This conservative experimental boundary does not prove the evaluator's semantic appraisal; independent model-quality review remains required. Feedback remains separate.

## Source-grounded learning diagnostic

`python -m aram_chain.learning_diagnostic` executes six fictional trajectories via actual Chain, with source register, raw input/output, real receipts, changed journal records, actual next input, assertions, and explicit gaps. This is a diagnostic authoring/replay tool, not a training dataset or real model. The regression test emits LC_META/LC_CASE/LC_EVENT records for inspection; its pass means the audit executed, not all semantic goals passed.

Expanded diagnostic batch adds source-swapped and criterion-swapped histories, minor no-answer drop, paired recovery/deletion, and explicit failing-or-passing LC14 oracles for delayed appraisal, evaluator semantic relevance, and call-clock partition sensitivity. These deliberately do not claim an audit green CI means the required semantic oracle passed. Actual first replay is preserved in `diagnostics/lc-first-replay.json`.

Verified expanded diagnostic: twelve cases and 42 linked oracles (39 PASS, 3 FAIL; CI 48331668199). See [actual expanded replay](diagnostics/lc-expanded-replay.json) and [requirement-level disposition](../docs/architecture/ARAM_V2_LEARNING_CONTEXT_ACCEPTANCE.md#8-executed-learning-context-diagnostic--2026-12-09). Actual gaps: delayed result-informed appraisal, trusted evaluator semantic relevance, call partition sensitivity. No actual model/learning claims; the 129-test green regression suite does not waive those three failures.

## Result-informed appraisal and alternate clock (LC14)

Use `Policy(assessment_mode="reviewed", context_mode="conditioned")` with a separately configured local `Chain(..., reviewer=callback)` for new appraisal experiments. The callback receives a copied exact target, receipt, actual observation bodies, originating generation, optional committed interpretation, proposed q and reason; it returns `{verdict, reviewer, reason}`. Unknown, missing or ineligible review abstains atomically. The compatibility `trusted` mode is an explicitly unverified evaluator control; it is not a semantic validator. The CLI defaults to reviewed, never supplies a judge. A delayed `record_assessment(..., interpreted_by=...)` requires actual immediate subsequent committed generation that received the result, same open chain, unchanged target, independent review, and no duplicate evidence. The admission is at the present coordinate, never retroactive. The review is not a new model command or model score and does not establish general semantic reliability.

`Policy(clock_mode="active")` / `--clock-mode active` uses accumulated successful adapter generation seconds divided by 10 (experimental scale). `step` measures monotonic duration around the actual adapter; direct `submit` requires an explicit operator measurement. Rejected output, preview, retries, sleep and dispatch do not advance it. The calls control remains unchanged. Clock policies do not reuse each other's assessments; compare from common pre-assessment histories. Controlled elapsed values in tests are not measured model inference. No lifecycle/permission/budget coupling or automatic training.

Reviewed appraisal is now the default for both Python and CLI policies; use explicit `assessment_mode="trusted"` only to reproduce the previous unverified evaluator behavior. Old unreviewed records remain in the journal and can be inspected in the historical control, not silently replayed as reviewed impulses. An idempotent numeric retry must belong to the same clock and satisfy the selected review policy. No semantic judge is supplied by default.

Longer result-informed appraisal: the latest committed interpretation may follow an explicit historical reread of the original target, actual action result, and all actual observation bodies in the same input. This preserves original version and chain checks, independent review, and admission at the current clock. Title-only or missing sources fail. `Chain.assess_interpretation(target, version, outcome, interpreted_by, proposer=...)` explicitly invokes a separately supplied local proposer over actual authored note/handoff text and observed source data; the proposed q/reason and exact excerpts must be independently reviewed, otherwise abstain. No model command or automatic call. Historical choice reads now expose original available alternatives. Fixture proposer/reviewer only; general automatic semantic accuracy remains NOT RUN.


## Phase P — opt-in experience projection

Owner-authorized bounded pilot (CHAIN-001/T1, experience-transfer §9). Default
behavior unchanged. No encoder, persistent index, extra generation, learning,
or automatic semantic judgment. Enable the lexical research path with
`Policy(experience_mode="lexical", experience_min_score=1, experience_tokens=256)`.
The numeric threshold is an **operator-selected diagnostic parameter**, not
calibrated semantic relevance. Without a threshold or trusted token counter
the optional path abstains. The CLI equivalents are `--experience-mode lexical`,
`--experience-min-score 1`, `--experience-tokens 256`; do not use as a validated
default. It is incompatible with the older optional dynamics/feedback injector
until a common-pool experiment is approved. Normal explicit search/read is intact.

`prepare(input_check=adapter.encode)` freezes a per-instance selection ticket;
`step` supplies the adapter counter automatically. `preview` and scripted
adapters without an encoder show required-only input. Optional exposure is
bounded by two records, 700 characters, 24 total references and the measured
marginal token cap. The counter is trusted; fake counters are structural tests,
not Kanana token estimates. Mandatory overflow rejects, no silent truncation.
Submit reuses the sealed plan, never ranks again. When a prepare token counter
was supplied, external submit must supply input_check for the next mandatory
context; step supplies it automatically. New opt-in generations retain
source-version exposure hashes, and new citations track visible versions;
legacy unknown citations are not upgraded, stale upstream source versions
invalidate automatic recall of dependent records transitively (not their history),
and whole-word revised fields are
conservatively excluded from automatic recall. No evidence claim from titles,
repetition or mere visibility; explicit full read is still required to revise.
The projection is disposable; the authoritative SQLite state and deletion
semantics remain unchanged. Actual model utility/semantic calibration NOT RUN.


### Matched source delivery and long-lived material history

For operator-run controlled probes, enable the same lexical experiment and
call `prepare_experience_probe((locator,), visibility="title"|"excerpt"|"full",
input_check=adapter.encode)`; construct the current locator with
`experience.locator(record_id, inspected_object)`. An empty tuple is the
matched retrieval-off arm, not a clean-history fork. The diagnostic accepts
only existing eligible versions, rejects already mandatory sources and
over-budget requests, and seals the exact render. It never invents text or
silently substitutes another source. Submit through the same transaction
with input_check. "Full" means exact record body, not a grant to revise;
explicit read is unchanged. Actual model/semantic ET results still unmeasured.
The ordinary lexical mode is unchanged and does not use operator oracle inputs.

`Chain.withdraw_material(id)` releases an active material offer without
deleting the source, derived records or original choice alternatives; this
permits a long-lived journal beyond the eight simultaneous material offers.
The operation is operator-only, transactional and invalidates stale tickets.
Revised concept fields keep distinct versioned citation maps; a changed
grounded field without a new explicit citation is unknown, not automatically
supported by old evidence. Whole-record automatic recall requires every
field's known source integrity; standalone field retrieval remains deferred.


Run `python -m aram_chain.experience_diagnostic` for fictional A/A0/B/C/D/E/F
and lexical delivery comparisons on independent SQLite forks. It records actual
input, output, selected IDs/versions and artificial token counts. The fixture
does not score cognition; C/D are scripted self-attributed interpretations,
F is a source-delivery control, G new combined dynamics is not run. The helper
`prepare_and_submit` can later consume a supplied adapter's generate and encode
on an independently prepared experimental snapshot. A full independent,
held-out real-model ET experiment still requires the previously defined
calibration, artifact and semantic review gates.

Actual fictional replay: [ET delivery CI artifact](diagnostics/et-delivery-replay.json), from CI 48356942002. The two lexical observations selected unrelated hard negatives; do not enable production recall from this diagnostic.


## CHAIN-002 — finalization profile and validation

The [finalization contract](../docs/architecture/ARAM_V2_RUNTIME_FINALIZATION.md) is implemented structurally in the existing Chain. Defaults, grammar, lifecycle and legacy modes are retained. No automatic score unless explicit model-scored policy, matching calibrated artifact and eligible actual source/interpretation are present. Same resident model is used for inference and forward-only appraisal; score is not independent semantic review. See [verified task evidence](../docs/tasks/archive/CHAIN-002.md).

Operator run, after obtaining the actual calibrated summary:

```bash
python -m aram_chain --db aram-v2-local.db --model /path/to/kanana --device cuda --dtype fp16 --experience-mode combined --context-mode conditioned --assessment-mode model-scored --experience-min-score 12 --calibration /path/to/validation/sealed/summary.json --calls 4 --seconds 180
```

Replace 12 with the exact independently calibrated retrieval threshold in the summary. The example is a command contract, not a currently valid calibration artifact. Without such an artifact, do not use it as a claim of automatic semantic efficacy. A checked summary wrapper is accepted; matching installed model, dtype/config/template/tokenizer/weight identity is required. The original score-free invocation still works as before.

### T3 runbook (actual independent validation, not training)

All evaluation inputs must be independently authored and frozen. Do not generate training data, tune the sealed test set, or reuse the evaluated model as its own reviewer. Use explicit persistent output storage, existing local checkpoint, correct device and dtype. On Colab the output directory must already exist below the mounted Drive. Local long-run Linux validation requires a verified non-root mounted persistent filesystem. Replace the paths in the commands; no automatic model download. Use the same model/config and code for all phases. Short preflight verifies finite forward and blank-input control; actual recovery on target hardware remains required by AGENTS.

```bash
python -m aram_chain.finalization_probe preflight --model MODEL --device cuda --dtype fp16 --out-root ROOT
python -m aram_chain.finalization_probe retrieval --model MODEL --device cuda --dtype fp16 --out-root ROOT --manifest RETRIEVAL --fault-after 1
python -m aram_chain.finalization_probe retrieval --model MODEL --device cuda --dtype fp16 --out-root ROOT --manifest RETRIEVAL --resume
python -m aram_chain.finalization_probe gold --model MODEL --device cuda --dtype fp16 --out-root ROOT --manifest GOLD --retrieval-calibration ROOT/retrieval/summary.json
python -m aram_chain.finalization_probe errors --manifest GOLD --out-root ROOT
python -m aram_chain.finalization_probe calibrate --model MODEL --device cuda --dtype fp16 --out-root ROOT --manifest CAL --sealed-manifest SEALED --gold-review GOLD_REVIEW --retrieval-calibration ROOT/retrieval/summary.json
python -m aram_chain.finalization_probe sealed --model MODEL --device cuda --dtype fp16 --out-root ROOT --manifest SEALED --calibration ROOT/calibrate/summary.json --retrieval-calibration ROOT/retrieval/summary.json
python -m aram_chain.finalization_probe rollout --model MODEL --device cuda --dtype fp16 --out-root ROOT --manifest GOLD --calibration ROOT/sealed/summary.json --retrieval-calibration ROOT/retrieval/summary.json
python -m aram_chain.finalization_probe handoff --out-root ROOT --gold-review GOLD_REVIEW --rollout-review ROLLOUT_REVIEW
```

The first retrieval invocation deliberately exits 75 after one committed case, only when the explicit fault flag is used. Resume with identical model/manifest/config, remove fault flag and add --resume. If interrupted on any other phase, resume that phase with identical inputs. Per-case atomic checksum records and single-writer lock prevent silent restart; corrupt complete records are quarantined and block continuation; interrupted temporary files are quarantined without overwriting verified rows. No promise of verified Drive FUSE durability until actual device test.

Manifest format (operator/evaluation authors supply data, not autogenerated by runtime):
- `retrieval-v1`: cases with id/family, setup operations and exact relevant descriptors (kind/title/body). No-match cases use an empty relevant list.
- `gold-v1`: 30 cases with id/family, setup, exact target and observation strings, signed nonzero gold_q, calls 1–4 and independent rubric. Setup supports material/user with unique key, withdraw/acknowledge by key, step with exact scripted historical output and explicit {ref:KEY} substitution to previously offered actual references. A no_history_setup variant is optional; missing variant explicitly NOT RUN. Scripted setup histories are not actual model learning; subsequent rollouts use the actual model.
- `appraisal-v1`: separate 60 calibration / 140 sealed cases, 15/35 per label. id/family, gold (support/contradict/mixed/insufficient), independent rubric, tags (target_swap, polarity, paraphrase, missing_source, missing_target, irrelevant), optional pair_id; bundle contains target, decision_messages, observation, receipt, later_own_text, kind_hint (objective/subjective/contextual). Families must not overlap; contrasts and both kinds required. Calibration cannot start without passing independent gold causal review and numeric error check.
- Review file `behavior-review-v1`: reviewer, packet_hash (hash of checked review_packet.json payload), rows for every packet case_id/blind_id with booleans appropriate/normal/severe/wrong_approach and reason. Provide the reviewer the blinded packet, not raw arm mapping or q. The harness computes observable behavior deltas and family-clustered intervals; no self-generated reviewer labels. Errors and missing arms are not silently removed.

Each manifest has a top-level schema and cases array. All summary, packet and case JSON files written by the harness have a sha256/payload wrapper. Handoff records artifact identities and review metrics, **not automatic final PASS**: historical ET/LC/DY semantic gates, hardware/scale and final acceptance still require actual T3 evidence. No training authorized or initiated.

CPU checks: `python -m unittest discover -s tests -p test_chain_appraisal.py -v` (22 structural/harness tests at final T2 revision); full Python suite 178/178 and TRACE 4/4. Actual model and tokenizer unavailable in development environment. See task record for exact CI and adverse numeric results.


### Final opt-in causal episode recall and H/V (owner-authorized runtime closure)

`Policy(experience_mode="combined", context_mode="conditioned", episode_recall=True)` explicitly enables the new episode path; default, lexical and original combined modes are unchanged. It derives a versioned episode from committed adjacent decision and interpretation invocations, the successful direct read/ask result actually visible to the latter, and exact authored text. It does not create summaries, new records or authority, or infer a subjective preference from a failed action. The episode becomes selectable only after interpretation commit. It can be recovered across cognitive chains and process reopening while sources remain current. Recall alone creates no appraisal or q update.

Example local **measurement-only** invocation (existing local checkpoint required; actual Kanana relevance uncalibrated):
```bash
python -m aram_chain --db aram-v2-local.db --model /path/to/kanana --device cpu --experience-mode combined --context-mode conditioned --episode-recall --calls 2
```
The flag requires a local model, not --preview/--script; a matching episode-profile calibration is needed for automatic q admission, and legacy lexical calibration is rejected. A bounded candidate union uses at most 128 adjacent pairs, top two lexical whole-episode candidates plus two recent candidates, no lexical minimum gate. Up to four candidates receive two counterbalanced forward-only four-label relevance scores each; both must uniquely favor useful, each label mass >= .65 and total variation <= .2 (unvalidated pilot thresholds). No model/scorer, rejection, ambiguous labels, over-budget content or unavailable candidate means no recall. At most one episode within the original optional character/token budgets. Relevant source text is quoted without granting commands/references. The original H/V projection and appraisal equations remain unchanged. The eligible assessed episode alone gets max(.25*max(0,H),min(.25,.5*max(0,-V))) added to relevance; H-only/V-only zero the other term, neutral zeros both. Negative H cannot demote the whole corrective experience. The legacy combined profile remains available. No dense index, old-history exhaustive recall, actual semantic calibration or training is claimed.

Structural scenario checks: `python -m unittest discover -s tests -p test_chain_appraisal.py -v`. The conditional fixture emitter sees actual Chain messages, and the relevance oracle is explicitly scripted. It tests read/ask result timing, actual optional input, exact source dependencies, negative experience recall, independent-process journal reopen/new chain, no-answer/irrelevant abstention and budget checks. See CHAIN-002/T3 for executed revisions and results.


Automatic appraisal for the final episode profile after actual V2 calibration (not a current real calibration artifact):
```bash
python -m aram_chain --db aram-v2-local.db --model /path/to/aram-v2-checkpoint --device cpu --experience-mode combined --context-mode conditioned --episode-recall --assessment-mode model-scored --calibration /path/to/episode-calibration.json
```
Use the same existing sealed calibration structure, with `retrieval_profile: "episode-hv-v1"`, no `retrieval_min_score` (or null), actual matching checkpoint/scorer identity, retrieval hash and independent calibration/sealed evidence. The original `finalization_probe` runbook above targets the legacy lexical profile; its artifacts cannot authorize episode-HV. Actual model calibration is deferred to after training per owner, not an obstacle to runtime/data-design closure. Without the profile-specific artifact no automatic q is admitted. Neither calibration fixtures nor conditional emitters constitute real AI results. See [final contract](../docs/architecture/ARAM_V2_RUNTIME_FINALIZATION.md#11-final-episode-hv-profile-and-owner-revised-runtime-closure) and [verified task](../docs/tasks/archive/CHAIN-002.md).

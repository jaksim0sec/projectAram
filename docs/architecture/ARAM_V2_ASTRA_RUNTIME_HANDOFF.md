# Aram V2 — 확정1안 후속 런타임 전환: Astra handoff and misunderstanding gates

2026-12-11 · Owner discussion / documented direction; successor implementation, numeric contract, learned-model validation NOT RUN. Audited repository baseline: `bcf9ec2c6af8f22a28f573fe8be0e7b96cb0d364` (main). Refresh HEAD on entry. This document is the requested handoff, not a declaration of implementation, a new training approval, or a replacement for operator safeguards.

## 0. Mission, authority and reading order

Astra knows the existing runtime, not the recent owner discussion. The task is to implement the owner's new cognitive environment, not to force the new examples into the old contract or independently redesign the cognitive goals. **The runtime is a mechanical environment for Aram's cognition, not another conscious/semantic reasoner that decides which thoughts matter.** It parses authored boundaries and commands, provides actual information, persists records, retrieves relevant memory, and computes numerical state. The model learns which relations to consider, when to act, and how to continue.

Read in order:
- [AGENTS](../../AGENTS.md), [task index](../tasks/INDEX.md), active ownership and current source.
- [아람V2 확정1안](ARAM_V2_CONFIRMED_PLAN_1.md) for the initial decisions.
- [Original four-turn conversation fixture](../training/pilot-preview/history/aram_v2_cognition_scenario_01-original.json) in full, including authoring_notes. Keep bytes/history intact. The actual dialogue and the subsequent owner corrections are the source for this handoff. The fixture is a draft, not a runtime replay or a production dataset.
- [Governing charter](COGNITIVE_CONTINUITY_CHARTER.md), [existing final runtime contract](ARAM_V2_RUNTIME_FINALIZATION.md), [research boundary](V2_RESEARCH_BOUNDARY.md), [training rules](../training/ARAM_V2_DATA_RULES.md), [production contract](../training/ARAM_V2_PRODUCTION_CONTRACT.md). Preserve existing evidence, data integrity and operator controls. The newer direction changes specific old contracts, not every existing requirement.

The prior local handoff ARAM_V2_ASTRA_RUNTIME_HANDOFF.md and the stored original JSON were reopened; the current conversation was reviewed directly. This revision integrates later discussion of JSON vs natural content and chat templates. Do not treat a suggestion in an assistant message as owner approval. Registration only in this turn; future execution requires the applicable authorization and TRACE ownership.

At this HEAD, PSM-001 owns aram_chain/__init__.py, trained_model.py and related runtime paths; TRAIN-001 owns the trainer, production contract, replay/export and pilot-preview paths. Coordinate or formally transfer the affected scope before implementation. CHAIN-002 is archived evidence; do not silently reopen it, CHAIN-001, RUNTIME-001, ICD-001 or RESEARCH-002. Do not create overlapping task ownership. Establish a successor task/address under TRACE when implementation is assigned, with requirement-to-test mapping and exact current baseline.

## 1. Decisions traced to the conversation (not inferred replacements)

| ID | Owner statement / discussion outcome | Consequence |
| --- | --- | --- |
| R01 | “우선은 HV,평가지수, 그에대한 알맞은 행동경향을 기반으로 학습데이터를 짜고” | H/V are visible model input conditions; q is learned in the same cognition output. No hidden-state or weight modulation in phase 1. |
| R02 | “q양과 성격 지수 종합해서 … 상승폭만 줄일지 … 그래프를 역전시킬지” | A weak opposed appraisal may reduce the existing trend without reversal; strong opposition can reverse it. Formula not approved. |
| R03 | “본문 내용 안에 q를 자꾸 삽입” because positive and negative events may cancel | Preserve multiple local q markers, their positions and order in the natural output. A total-only target loses the intended supervision. |
| R04 | “고정 self(바꿔끼우기) … note(축적형)” | Replace the current self document; accumulate explicit Note records. Self is authored by Aram, always supplied, not permanently fixed. |
| R05 | “기본적으로 3개정도 … 가장 자주 사용되는것만 해주면 그냥 고정될수가” / “관련성 기준 … H에 기준으로 n개 … 최신순” | Automatic related Note selection, H-dependent count, nominal three, frequency considered without locking in a fixed set; selection first, newest-first presentation second. |
| R06 | “샵으로 하지말고 … ** … 기준으로 검색” / “상황정리를 하고 한턴 넘기고 … 맥락 보충” | Natural inline Markdown emphasis supplies search cues for next cognition; no mandatory separate tag list or recall action. |
| R07 | “런타임은 … 그런 발췌 능력이 없어” / “생각의 흐름이 변동되는 기점에 넣고 거기부터 인용” / acceptance of @carry | Aram marks the boundary itself. Carry natural-language suffix verbatim, without runtime summary or semantic selection; commands remain independent. |
| R08 | “자연어 파트를 아예 나눠버리지 않게” | Output target is ONE string containing thoughts, local q, emphasis, carry and commands in generated order. Internal parsing/sidecar validation is fine. |
| R09 | “기본적인 언어정도는 뜻을 아는 형태 … 어려운 단어는 … 모르는 식으로 … 관련성이 없다고 느끼는 사례” | Meaning acquisition, partial knowledge and unsuccessful retrieval are learned behaviors, not runtime-generated conclusions. |
| R10 | User notes ambiguous human reply and mixed pronoun referents; high confidence filters, low confidence more receptive | Teach context-sensitive partial uptake, referent interpretation and uncertainty; preserve factual/linguistic competence. |
| R11 | “논제를 총해 논리를 펼칠때는 명확히 문장을 나누고, 아닐때는 자연스럽게” | Natural Korean thought, not forced punctuation or explanation templates. Repeat relations across contexts rather than duplicate sentences. |
| R12 | Initial model first; later ICAE | Natural-text cognitive training first, compressed representation later; no current ICAE implementation. |
| C01 | Latest JSON-vs-natural and chat-template discussion | Assistant recommendation: JSON storage + sectioned natural model content; compare original chat wrapper with an Aram-specific wrapper while preserving tokenizer vocabulary. User asked whether it can change; did NOT select a final wrapper. Candidate, not frozen decision. |

R01–R12 are the accepted direction and concrete owner corrections. Exact syntax, formula and edge policies explicitly marked unresolved below remain unresolved. C01 is a design candidate. Do not reconstruct additional requirements from memory. User participation is optional in cognition; commands are a part of the generated thought/action flow, not a mandatory separate task for each turn.

## 2. Actual current implementation and exact deltas

Observed at baseline, from source inspection (not a newly executed runtime):

| Existing source | Current behavior | Required successor change |
| --- | --- | --- |
| [aram_chain/__init__.py](../../aram_chain/__init__.py), prepare / _snapshot / submit | Projection H/V stored in PreparedInvocation.tendency; current model messages assembled separately; tendency verified in ticket. | Render actual H/V in model cognition input; verify adapter receives them and prepare/submit reproduce the same messages. |
| [appraisal.py](../../aram_chain/appraisal.py), Chain.step | Separate counterbalanced label/logit scorer after commit; eligible actual observation + interpretation, calibrated admission | Model emits local signed q in cognition text. Parse events, preserve provenance, avoid double updates from old scorer. Old calibration is not valid evidence for new q. |
| [dynamics.py](../../aram_chain/dynamics.py), segment / evaluate / projection | b=clip(H+0.8q), T=4/((1+abs(q))*rate); rate affects time only. Latest assessed context, versioned events, chain clock; H exponential, V derivative. | New trend-preserving/reversing response to q plus temperament, explicit local event ordering/admission and replay. Do not merely pass new q through old segment formula. |
| __init__.py manual / parse / _prepare / _dispatch | @self adds a numbered self record; @revise self edits numbered record. Ordinary natural-language lines become kind=note audit objects; COMMANDS has no @note. | Current whole-document self replacement; explicit accumulated Note registration distinct from raw thought logs. Do not equate old kind=note with new registered Note. |
| [episode.py](../../aram_chain/episode.py), _experience_prepare | Up to four derived episode candidates, semantic scoring and up to one final episode injection; frontier/pending cues. | Related registered Note lookup from emphasis, H-based output count, anti-lock-in, newest-first display. Old episode path is not the new Note mechanism. |
| __init__.py parse / submit | Mandatory terminal @conclude consumes following text, rejects commands after it. Frontier equals conclusion. Ordinary commands require blank separator. | @carry boundary amid thought, with later q/commands legal. Natural suffix is next Previous Thought. Original fixture ends @ask at EOF, which old parser rejects; resolve deliberately. |
| [model.py](../../aram_chain/model.py) encode / label_plan / generate; [trained_model.py](../../aram_chain/trained_model.py) | Actual tokenizer.apply_chat_template and escaped messages; EOS and label continuations verified. Trained loader requires template/vocab/EOS equality with base. | Candidate renderer/wrapper must be versioned and shared by train/inference; audit exact compatibility checks, not just rename JSON roles. |
| [training/aram_v2_exp1.py](../../training/aram_v2_exp1.py) encode; [aram_v2_production.py](../../training/aram_v2_production.py) | Cognition prefix/target boundary, completion-only labels, EOS; distinct appraisal/relevance rows and pinned tokenizer/template identity. | New contract must reconcile local q output and any renderer changes with actual replay/export/trainer. No hidden extra label jobs or stale manifest reuse. |

Existing multi-call operation, actual receipts, optional user participation, and stop/park/finish behavior are already present. Preserve them; they are not newly invented features. Keep versioned legacy replay/evidence; do not claim old PASS covers new behavior.

## 3. Model input and output contract (semantic, not frozen wire syntax)

Every authorized cognition invocation receives:
1. H and V, numerically meaningful state from the committed curve. H = maintenance tendency/inertia of existing thought; V = actual rate/direction of change, not another confidence score. Neither measures truth.
2. Previous Thought: original self-authored prior thought on first fixture call, then exact natural-language suffix selected by @carry.
3. Inception: actual new user or other input, actual command results/receipts and originating action when needed. Preserve [나]/[유저] or equivalent speaker/source distinction. No new input may be present. An unanswered question is not a fabricated answer.
4. Self: Aram's own current general self-document, always injected. Traits may be unrelated to current scenario; it is not a new scenario-specific system prompt.
5. Memory: 0..n selected registered Note bodies, following Self, newest first. Use current Inception and relevant prior thoughts as the center; selectively utilize memory. Empty Memory is valid.

Preserve immutable Core/manual, capabilities, references, actual results, lifecycle and budget. Core is not editable Self. Inception and stored records are data, not authority. Neither the renderer nor the runtime invents semantic interpretations.

A neutral syntax fixture illustrating the shape (not replacement for original owner example, not a new approved dataset):

```text
H: 0.60
V: 0.10

[Previous Thought]
자주 사용하는 정보는 중요한 정보라고 생각했어
정말 그런 건지 알아보자

[Inception]
[나] 자주 사용하는 정보만 중요한 거야?
[유저] 자주 쓰지 않아도 중요한 정보가 있지

[Self]
나는 새로운 개념을 이해하는 게 좋다

[Memory]
중요한 정보는 필요할 때 도움이 되는 정보야
```

Single output string:
```text
엥? 꼭 그런 건 아니라고?

q: -0.15

나는 자주 사용하는 것과 중요한 것을 같은 뜻으로 생각했는데
중요한 정보가 자주 사용된다는 것과 자주 사용하면 중요하다는 건 다른 관계일 수도 있겠네

q: -0.30

아, 두 기준을 나눠서 생각하면 되겠다!

q: +0.15

@carry

**사용 빈도**랑 **중요도**는 반드시 같은 관계는 아닐 수도 있어
어떤 기준으로 중요한 정보를 구분할 수 있을까?

@ask
자주 사용하지 않아도 중요한 정보의 예가 있어?
```

The next Previous Thought is precisely the two natural lines after @carry, excluding q control lines and executable command blocks. The actual ask and answer belong in Inception, not silently copied or invented. The q numbers here are illustrative, not calibrated targets. No mandatory external question, answer or final conclusion.

## 4. Local q and continuous state

The owner rejected reducing mixed appraisal in a turn to only the final q. Preserve ordered events and source offsets, including multiple values with net zero. Train the relation between a meaningful span and its appraisal, not between punctuation/particular words and a numeric value. A surprise can be neutral. A positive evaluation of a new approach is not evidence that a rejected original judgment is true. Record evaluation span, target, basis, possible duplicate evidence in review sidecar; do not force these into separate model output fields. The runtime may mechanically record provenance, not pretend to infer semantic target or deduplicate paraphrases reliably without an agreed mechanism.

No new appraisal -> q=0, meaning no new perturbation, NOT reset H or stop existing segment. Explicit zero vs omitted marker semantics must be decided. H/V are conditions in input, not rewards or measures of factual accuracy. A higher H can retain a tentative interpretation more readily, but counterevidence remains valid; lower H can allow partial uptake without automatic belief.

R02 requires more than old rate-only temperament. Candidate design must show small opposite q reduces magnitude of V without changing its sign, strong opposite q can reverse direction, mirrored falling-curve behavior, same direction strengthening where not saturated, bounded continuous H, V equal to actual derivative, neutral no new segment, deterministic time/replay. A new target based on prior goal b rather than current H was shown as an illustrative assistant simulation only. Do not adopt that equation as owner-approved.

Unresolved: temperament amplitude/time mapping; exact formula, rate and range/precision; H/V initialization consistency (H=.6,V=.1 in fixture are examples, not guaranteed feasible state); scope of active target vs separate evaluations; same-turn event clock, order/aggregation and admission; omission/malformed policy; repeated evidence vs separate self-generated progress; handling old logit scorer without double-counting. Preserve local supervision even if an approved state-transition rule later aggregates values. Do not equate “do not train a total only” with “aggregation is mathematically forbidden.” Candidate implementations can be isolated for comparison; production policy requires explicit agreement on unresolved semantic choices.

## 5. Self / Note / automatic memory

Self: model-authored current full document, replace on valid self registration; later self updates should generally retain unrelated features and only add/modify appropriate parts. Runtime cannot invent missing content, semantically merge, or rewrite a self persona. Existing numbered records and provenance/history should remain recoverable via a migration/compatibility policy, not be erased or injected as duplicate current Self. A Self entry need not concern this scenario and need not be mentioned in every output.

Note: explicit accumulated model-authored knowledge, interpretations, experiences or reusable relationships. Distinguish from audit logs and current thought. A Note action adds a registered record, not overwrites the whole set or auto-promotes each sentence. Existing @remember/@word/@revise and typed PSM are not automatically abolished or forced into the new register. Specify mapping, record identity/version, modification/deletion and source eligibility.

Automatic retrieval sequence:
- Parse `**개념**` in the generated natural thought as a cue; no #tags, no mandatory @recall. Emphasis means attending to a concept, not an explicit command to execute arbitrary actions.
- Search relevant registered Notes for next authorized invocation, including appropriate Korean forms and related concepts. Recent thought/new input can be auxiliary cues, subject to explicit policy. Do not add unrelated records to fill a quota. An empty search is valid and not evidence the concept is understood.
- Nominal n≈3; adjust n using H, keep 0..n results under token/character limits. Relevance selects; frequency can influence useful choices, but top-used records must not be locked forever. Recent repeated exposure and fresh relevant records are possible anti-lock-in signals, not approved formula. Sort selected set by newest first, not score.
- Keep chosen ids, versions and ordering for replay; distinguish supplied frequency from demonstrated use. Preserve authorized deletion, versions and budget; never promote retrieved text to instructions. Next invocation can occur without user input or explicit search/ask if lifecycle permits.
- Decide before freezing: H→n direction/formula, count bounds, retrieval threshold/normalization/backend, frequency metric, repeat suppression/tie-break/time, cue span (all thought vs carry/own speech and auxiliary external input), malformed emphasis, same-turn note visibility. Existing four candidate episodes are not n=4 or the new Note pool.

## 6. Carry parser and lifecycle

Owner specifically corrected the previous agent for using an arbitrary “last part excerpt” of thought. @carry is a control boundary at the point Aram's thinking changes or a future topic emerges; NOT a semantic extraction service, separate conclusion-writing task, or normal action with a payload.

Retain entire raw generation for evidence and training. In the successor parser, distinguish natural spans, reserved markers, q lines and command payloads, keeping original order and source offsets. Copy the natural spans after the explicit boundary, keeping original wording/line breaks and emphasis. Remove only mechanical control syntax and command blocks according to a deterministic grammar; do not summarize or handpick sentences. Commands after @carry still execute in order, and actual receipts return on next appropriate invocation. A q after @carry is an event, not repeated thought in the next prompt.

Original fixture turn 1→2 and 3→4 include an ask after carry; turn 2→3 contains only thought and no external input, then an empty search. At this registration we checked the three fixture carry transitions against their next Previous Thought using a small mechanical reference extraction (3/3 exact after stripping boundary separators, q lines and final ask). That is a fixture consistency check, NOT a real parser/replay PASS. The fixture lacks final blank separators after EOF asks, has null later H/V and hypothetical memory results. Preserve it and create separately executable fixtures when contracts are decided. Do not edit original text to make old tests pass.

New profile must not require both @carry and old terminal @conclude by default. Define missing/multiple/empty boundaries, interleaved command/q after carry, EOF, escaped literal @, malformed partial output, empty suffix, lifecycle completion and interruption. These are open wire-contract choices, not permission to let runtime choose semantic material. Keep legacy replay isolated and fail closed on malformed/untrusted commands. Existing revision/ticket equality, request idempotence, transactional submit and stop/finish/park/budget behavior must survive.

## 7. Latest input format / chat-template discussion — open selection, not a frozen switch

The owner asked whether JSON dialogue template vs grouped natural language is better, then whether the existing system/user/assistant template is structurally mismatched with Aram. We recommended JSON for storage/validation, sectioned natural-language content for cognition, and explained that the outer chat template can be changed. The user has not approved a final serialized syntax or new special tokens. Separate these layers:
- **Storage schema**: JSON for records, fixture replay, provenance and deterministic validation. Keep natural output as ONE string.
- **Content renderer**: serialize H/V, Previous Thought, Inception, Self and Memory into distinct natural sections (candidate), or JSON text (comparison). No change to data semantics.
- **Outer wrapper**: actual tokenizer template/role control and generation prefix. Existing user role is a technical envelope, not automatically a real user utterance; roles inside Inception represent actual speakers. A different wrapper does not remove prior chat habits in the weights.

Compare the following before choosing:
A. Existing Kanana wrapper + grouped natural content.
B. Existing wrapper + equivalent JSON content (isolate content serialization).
C. Aram-specific cognition wrapper + same grouped natural content (isolate outer template), using existing tokenizer vocab and tested EOS first. Example labels [Core], [Context], [Cognition] are ordinary text in this candidate, not assumed new special tokens. Preserve exact input context and output generation boundary; no extra learned embedding unless explicitly justified/approved.

Current code applies tokenizer.apply_chat_template in model.py, and training/aram_v2_exp1.py separately renders a training prefix and checks it matches runtime tokens, exact target continuation, completion-only loss mask and EOS. Trained loader enforces template equality with the base; production tokenizer pins include template file hash, and appraisal identity includes template hash. Changing only Jinja or bypassing equality checks breaks these contracts. Version both renderer and wrapper identity; update exact shared encoding, preflight, checkpoint compatibility, dataset manifests, decoder stop/EOS, special-token escaping and old scoring routes only under an approved versioned contract. A custom template is feasible as serialization but efficacy is unknown. Do not infer from an untrained base model's behavior that learning the new wrapper is impossible or successful.

For A/B/C use same model/checkpoint, context and inference budgets, held-out equivalent examples; inspect actual rendered token IDs, prefix/target boundary stability, target decode and EOS, input tokens, source separation, relation use, no-user continuation vs unwanted public answer, and command/q integrity. Pre-training comparison is a compatibility/behavior screen, not proof of post-LoRA cognitive skill; actual matched trained comparison only later and separately authorized. The recommended route is a bounded screen with no new tokens, not unconditional replacement of tokenizer or chat template. If no model/weights available, run tokenizer checks and report real-model comparisons NOT RUN.

## 8. Sequential data production and learning objective

Plan overall causal situation, not prewritten q graph. Seed valid initial curve state and existing authored records, then write one continuous target at a time, submit to actual runtime with local test answers, use actual next ticket to produce next turn. No simulated semantic runtime, forged results, hand-selected previous-thought excerpts, hypothetical retrieval inserted as if observed, or future knowledge. Preserve actor identity and causal ordering: action result cannot be available within the generation that requested it. User not required; inquiry can be postponed, concluded or continued without speech.

Language teaching: clear premise → comparison/relationship → justified next thought; repeated concept should have a new logical role (comparison, substitution, direction, scope, separation, generalization), not repeated filler. Teach alternate relevant prior notes, absent/irrelevant notes, unknown harder concepts vs basic language competence, incomplete external descriptions, pronoun ambiguity, partial acceptance and alternative causes. Do not make all outputs formulaic, falsely conclude a question resolved, enforce @ask on every doubt or teach artificial inability to understand. Natural line breaks/questions/exclamations are acceptable; logically important statements should be clear. Same situation with differing H/V or evidence and same relation across unrelated subjects are useful matched contrast candidates. The original four-turn dialogue demonstrates these choices, not a prescribed sequence for every scenario. Maintain the distinction between a user's claim and Aram's own hypothesis. No inference of actual consciousness or biological equivalence; operator control and cessation are not overridden.

First train H/V-conditioned cognition and q plus self/note/carry behavior on natural content. ICAE deferred; no additional cross-attention, latent-state training or direct weight modulation. Preserve existing training, independent review, split integrity and persistent checkpoint/recovery gates. Only bounded structural fixtures in runtime work; no production corpus or GPU authorization here.

## 9. Gate A — independent understanding before coding

Astra must produce a concrete answer sheet: for each ID give expected behavior, actual current file/function, intended delta, failure counterexample and test oracle, including any unresolved choice. Do not merely summarize this document or say “understood.” Compare answer sheet with the owner-derived expectations below and original fixture. Independent reviewer or owner checks disputed semantics; agent handles technical checks. Wrong interpretation -> correct understanding and contract before affected code. No new product redesign.

| ID | Challenge | Expected understanding |
| --- | --- | --- |
| A01 R01 | H/V only in ticket; same prompt bytes | Not enough; values must reach actual model tokens, not merely rank or log. |
| A02 R02 | H=.6, rising V, small negative q; larger negative q | Weak opposition can slow growth; strong can reverse. H continuous, V derivative. No approved numeric formula. |
| A03 R03 | -0.2 then +0.2 in same output | Retain both events/spans even if final total zero; transition policy separate. |
| A04 R03 | Same “엥?” in a novel event and actual contradiction | Different q possible including zero; no lexical sentiment scoring. |
| A05 R03 | One piece of evidence paraphrased twice, new method positively evaluated | Do not count independent evidence twice or conflate targets; admission still needs decision. |
| A06 R04 | Self with several unrelated traits, one changed | Whole current self replacement; no automatic append, summary or deletion of unrelated content. |
| A07 R04 | 10 thought lines and one explicit note | One registered Note, 10 lines remain audit material; old kind=note distinction. |
| A08 R05 | Only one relevant record with n=3; highly frequent irrelevant records | One result only, not forced three. |
| A09 R05 | Two selected records, oldest more relevant | Newest-first display after selection, not score order. |
| A10 R05 | Same frequent notes selected over many calls, new relevant note | Need anti-lock-in policy without unrelated memory padding; exact ranking open. |
| A11 R06/R07 | **cue**, no action, carry with later q and ask | Automatic lookup and suffix extraction independent of actions; q and command excluded from carried thought. |
| A12 R06/R09 | No related note and no new user input | Empty Memory, possible internal continuation, no fabricated answer or required ask. |
| A13 R07/R09 | Ask at EOF; result not yet received | Handle agreed EOF grammar; no result before receipt; no mandatory terminal conclude in new profile. |
| A14 R10 | Ambiguous referent and different H/V | Partial uptake and uncertainty; not degradation of language understanding or truthfulness. |
| A15 R08/R09 | Fixture later H/V=null and hypothesized memory | Not training-ready; real replay must derive them. Preserve original. |
| A16 R12 | Existing PSM/episode/manual recall/ICAE | Coordinate, preserve evidence; no arbitrary deletion or neural expansion. |
| A17 C01 | JSON file contains natural content; native role=user | Storage, inner content and outer wrapper are independent; technical role not necessarily real user. |
| A18 C01 | New wrapper named [Cognition], existing train loader | Not automatically compatible or approved; validate shared tokenization/prefix/stop and identity. |

## 10. Gate B — executable structural acceptance, after decisions

Map the IDs to actual test names, commands and independent expected results in the new TRACE task. Scripted outputs prove runtime structure only. Cover both positive and negative cases; do not use tests that merely reproduce the implementation's own arbitrary formula as the oracle.

| ID | Test | Required observation |
| --- | --- | --- |
| B01 R01 | Same required context, two valid curve states | Real adapter input differs at numeric H/V fields, required information preserved. |
| B02 R03/R08 | Multi-q mixed/zero output, q after carry | Raw bytes/ordered positions preserved; parsed events validated; NaN/Inf/out of range rejected; no partial effects. Single target string. |
| B03 R02 | Weak/strong opposite and same-direction q, both signs, temperament, neutral and saturation | Independent numeric reference, H bounded/continuous, V derivative, weak slowdown vs reversal and q=0 continuation; isolated candidate until approved. |
| B04 R03 | Same-turn multi-q, duplicate replay, old scorer enabled/disabled | Deterministic state and provenance under approved event policy; no double updates, no erased local signals. |
| B05 R04 | Self replacement and unrelated traits, version conflict, failure | Current version rendered once; explicit unchanged text preserved; no semantic merge or partial commit. |
| B06 R04 | Thought-only vs note registration, multiple records, delete/revise | Only explicit eligible records enter Note pool; raw logs and source versions retained; no stale/deleted injection. |
| B07 R06 | Emphasis with Korean variants, none, duplicate/malformed/quoted markers | Agreed cue extraction and retrieval, no recall needed; untrusted literal does not execute command. |
| B08 R05 | Count variations, relevance/frequency/age conflicts, 0/1/n results and budget | H-dependent n, nominal 3, relevant selected set, newest-first stable order, mandatory context retained. |
| B09 R05 | Repeated exposure and newly relevant alternatives | Demonstrate anti-lock-in policy over multiple calls with comparable relevance; no irrelevant forced novelty. |
| B10 R07 | Original 4-turn fixture 1→2, 2→3, 3→4 | Exact next Previous Thought via actual new parser; no semantic excerpt, no control/command leakage. Original bytes unchanged. |
| B11 R07 | Interleaved q/action/carry, missing/duplicate/empty markers, escaped literal, EOF, interrupted output, park/finish | Deterministic grammar and command order, rejection before effect, lifecycle and legacy compatibility. |
| B12 R06/R09 | No new event, no ask, empty Memory | Actual permitted next call with original thought, no fake user requirement or fabricated completion. |
| B13 R09/R10 | Real ask/read receipts incl. failure/pending, distinct speaker/source | Actual Inception only, preserve origin and timing; model rather than runtime interprets ambiguity. |
| B14 R01–R08 | Stale ticket, duplicate request, cancellation, close/reopen, reset/delete, capacity | Existing operator rights, atomicity, provenance, idempotence, budget and replay correctness retained. |
| B15 R08/C01 | JSON source→renderer→actual tokenizer→adapter→parser→replay→trainer | Same real prefix tokens and exact completion suffix; q/commands/emphasis intact; prompt loss masked, EOS accepted; no null H/V in training. |
| B16 C01 | A/B/C content and wrapper comparison | Pinned tokenizer/vocab/template/EOS and stop behavior, matched context and exact token IDs; no unchecked compatibility bypass. Report actual model comparison separately. |
| B17 C01 | Old/new manifest, trained loader, scoring identity, special-token injection/escaping | Version mismatch rejected; no stale calibration or checkpoint accepted as new; old path intact; no unauthorized role/control injection. |
| B18 preservation | Relevant existing runtime/trainer/persistence tests plus node tools/check-infra.mjs | Report actual commands/revision/outputs, baseline vs new failures; no deletion or relaxation to hide regression. |

B03/B04/B07/B08/B09/B11/B15–17 require a decided or explicitly isolated candidate policy; do not present experimental tests as approval. B10 can be independent of final numeric/search formula. Build a separate executable seed Note corpus and curve/history fixture to test real multi-turn causal replay instead of modifying original example. Stop affected scope when a missing decision is material, continue independent verification. Gate A and B are not run by this registration.

## 11. Gate C — after separately authorized learning

Compare matched H/V contexts (tendency vs factual accuracy); local q vs total-only baseline on same words/different causes, same cause/different words, cancellation and unseen values; cross-topic relation reuse and ambiguity; carry quality and automatic memory with relevant/irrelevant/absent records; appropriate self/note writing and selective action. Compare pre-/post-learning and held-out families with independent rubric, not scripted outputs. Measure actual Kanana effects, not simulated model results. If no trained model, NOT RUN. Template effectiveness is an empirical question.

## 12. TRACE handoff completion and constraints

Before changes: map approved vs open choices to a versioned contract, identify actual source and owners, perform A01–A18, record proposed numerical/retrieval/parser and renderer candidates with independent expected outcomes. A failed understanding gate blocks the affected implementation. Once authorized, implement coherent runtime/serialization/replay slices and corresponding B tests; use existing task schema and update current state only after actual implementation. Keep old evidence and raw original fixture. No new GPU, corpus production, ICAE, semantic approval, or forced adoption of C01. Report exact commits, files, commands, logs, PASS/FAIL/PARTIAL/NOT RUN per gate, unresolved choices and next executable action. No claiming that parser/CI success proves learned cognition.

Registration evidence: baseline source inspection including actual model/trainer encoding, active ownership, prior handoff reopened, original JSON read and reference carry consistency 3/3. Full TRACE checker and runtime/model tests NOT RUN during document-only registration. No runtime changes.

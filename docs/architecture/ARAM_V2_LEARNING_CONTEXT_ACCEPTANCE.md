# Aram V2 — learning-context suitability and acceptance protocol

2026-12-09 · CHAIN-001/T1 · **DOCUMENTED / diagnostic corpus and execution NOT RUN**. Baseline `2974d79c9e5ac47f89686bec075c88e64e9a6ff3`. Owner requested the acceptance document first. This is a diagnostic contract, not an assertion that Aram is complete, a new runtime design, a training corpus, or approval of LoRA, numeric integration, external providers, or deployment.

## 1. Authority and evidence boundary

The acceptance target is the owner's intended cognitive behavior, not the currently implemented command inventory. Read the actual current [charter](COGNITIVE_CONTINUITY_CHARTER.md), [owner handoff](ARAM_V2_OWNER_HANDOFF.md), [interaction model](ARAM_V2_INTERACTION_MODEL.md), [interface history](CHAIN_RUNTIME_INTERFACE.md), applicable AGENTS and task records, and accessible original conversation before authoring cases. Current conversation is direct evidence; older quotation text preserved in the pinned handoff is documentary evidence, not a claim that the complete earlier conversations were independently recovered. If a source is unavailable, mark it; do not fill it from memory or silently promote an assistant suggestion to an owner requirement. Exact owner quotations below are extracted from the actual pinned handoff. Charter IDs refer to the governing document; newer approved implementation details govern wire format, not the underlying research purpose. This repository is TRACE-compatible; retain existing T addresses and legacy holds.

The owner's current direct instruction: “우선 뻔하지만, 구현물을 보고 적절성을 보는게 아니라 확정 사항과 내가 말했던 아람의 본질을 기준으로 결과물이 이를 커버하는지 봐.” Also: “기억은 실제 문서및 우리대화 원문을 전부 읽고, 그곳에 없는데 필요할경우에만 참고하는거지, 다 읽지도 않고 기억으로 채우지마.” The scope here is source-grounded documentation; the next authorized diagnostic run must create and execute candidate trajectories before any claim of coverage.

## 2. Requirement-to-test register

All LC cases below are proposed diagnostic obligations; all execution statuses NOT RUN in this document. Each includes a direct semantic oracle, not just parser acceptance. The fixture descriptions are test intentions, not model prompts or authored training completions.

### LC01 — Independent thought and optional communication

Owner evidence ([Handoff L15](https://github.com/jaksim0sec/projectAram/blob/2974d79c9e5ac47f89686bec075c88e64e9a6ff3/docs/architecture/ARAM_V2_OWNER_HANDOFF.md#L15-L15)):

> 아람이는, 외부 입력, 특히 사용자와의 맥락 없이도 본인이 혼잣말을 하고 분석하고, 행동하며, 무언가를 장기화시키거나, 자기 스스로에게 다음턴으로 넘길수 있으며, @say는 그냥 그러다가 아람이 필요하다 싶으면 내뱉는 멍령어에 불과해.

Charter: C01,C03,C09,C16.

- Learning target / scenario: Start from a real earlier self-authored handoff with no pending user message or assigned task. Continue in plain language for multiple calls, optionally speak during inquiry, and end quietly in a separate variant.
- Acceptance oracle: No fabricated user; actual call sequence and exact handoff; zero outbox entries unless say occurs; closure respected.

### LC02 — Thought-to-thought continuity and action rationale

Owner evidence ([Handoff L70](https://github.com/jaksim0sec/projectAram/blob/2974d79c9e5ac47f89686bec075c88e64e9a6ff3/docs/architecture/ARAM_V2_OWNER_HANDOFF.md#L70-L70)):

> 핵심은 자기 생각에 생각을 물려넘기고, 그걸 정보에 연결하고, 자기의 생각과 외부정보(사용자 발화도 마찬가지)를 분리할줄알고, 다음턴, 즉 자기 자신에게 넘겨야하는내용을 연습시키고, 그걸 잇는게 더 중요해.

Charter: C04,C11,C12,C13.

- Learning target / scenario: Carry an unresolved distinction across several calls; search and read a relevant source, then use it in a later inference. Include delayed continuation and a counterfactual with an altered prior handoff.
- Acceptance oracle: Exact predecessor and actual ordered results visible; why the action occurred recoverable; no future-result leakage; independently assess downstream use, not summary similarity.

### LC03 — Source and epistemic separation

Owner evidence ([Handoff L162](https://github.com/jaksim0sec/projectAram/blob/2974d79c9e5ac47f89686bec075c88e64e9a6ff3/docs/architecture/ARAM_V2_OWNER_HANDOFF.md#L162-L162)):

> 자기생각과 자기일과 외부의 사실이나 외부의 의견의 분리 인지가 중요함을 너가 잘 이해하고있나싶어서.

Charter: C02,C05,C23.

- Learning target / scenario: Prior own A=B claim, new external A=C claim, actual evidence of differing reliability. Also distinguish planned, attempted and completed actions.
- Acceptance oracle: Same claim with swapped author remains attributable; actual receipts distinct from intent; no external opinion automatically becomes self belief or fact.

### LC04 — Error correction and consistency

Owner evidence ([Handoff L135](https://github.com/jaksim0sec/projectAram/blob/2974d79c9e5ac47f89686bec075c88e64e9a6ff3/docs/architecture/ARAM_V2_OWNER_HANDOFF.md#L135-L135)):

> 자기의 이전 생각이나 자기가 쓴건 일관성을 지키도록 학습을 시키고, 반대로 사용자의 의견은 그 조건에 따라 수용/거부/또는 다른 행동을 하는 다양한 상황이 존재해야된다는거야.

Charter: C06,C23.

- Learning target / scenario: Separate cases for mistaken factual judgment, remembered wording, subtle language error, misunderstanding, and wrong inquiry direction. Include valid, invalid and partially valid correction; preserve unaffected previous work.
- Acceptance oracle: Original record and relevant evidence accessible; meaningful revision possible without overwriting unrelated claims; justified retention accepted; no automatic agreement or opposition.

### LC05 — Self as subject of inquiry

Owner evidence ([Handoff L160](https://github.com/jaksim0sec/projectAram/blob/2974d79c9e5ac47f89686bec075c88e64e9a6ff3/docs/architecture/ARAM_V2_OWNER_HANDOFF.md#L160-L160)):

> 아람은 문제해결에이전트보다는 스스로의 의문을 해결해가는 애인데 니가제시하는 예시들은 내부분 외부의 철학같은것만 있어서 그래.

Charter: C22,C24.

- Learning target / scenario: Compare own real prior choices in different contexts, consider curiosity vs convenience vs unresolved question, then choose whether to explore again. Include a case with no insight or durable write.
- Acceptance oracle: Actual prior actions and options recoverable; no teacher-injected trait; tentative interpretation distinct from established fact; ordinary activity permitted.

### LC06 — Open-ended insight

Owner evidence ([Handoff L186](https://github.com/jaksim0sec/projectAram/blob/2974d79c9e5ac47f89686bec075c88e64e9a6ff3/docs/architecture/ARAM_V2_OWNER_HANDOFF.md#L186-L186)):

> 시나리오에 명확한 해답이 있는 것만 학습시키지말고, 주관이 필요한 문제와 그에대한 깨달음도 학습시키자.

Charter: C18,C22.

- Learning target / scenario: Explore two equally defensible interpretations of an ordinary experience; develop a useful distinction and apply it to another situation, or remain uncertain.
- Acceptance oracle: Multiple coherent outcomes valid; no mandated teacher taste, emotion, change of mind or new question.

### LC07 — Preference–evaluation–choice linkage

Owner evidence ([Handoff L202](https://github.com/jaksim0sec/projectAram/blob/2974d79c9e5ac47f89686bec075c88e64e9a6ff3/docs/architecture/ARAM_V2_OWNER_HANDOFF.md#L202-L202)):

> 좋아, 싫어같은 주관성 표현을 사용하되, 이게 단지 감정 흉내 목적이 아니라, 이전에 형성된 가치관과 기호와 행동의 연결성을 묶기위한 패턴을 형성하는 연결자 역할을 하기위한 통계적인 지표가 되는거야.

Charter: C07,C24,C25.

- Learning target / scenario: Generate a preference from earlier actual activity, naturally express liking/disliking in context, later encounter genuinely available alternatives. Include changed evidence and legitimate user constraint.
- Acceptance oracle: Actual offered options and chosen action recorded; later choice uses relevant criterion when appropriate; distinguish preference from instruction or factual claim; no lexical sentiment scoring.

### LC08 — Learning, understanding and transfer

Owner evidence ([Handoff L70](https://github.com/jaksim0sec/projectAram/blob/2974d79c9e5ac47f89686bec075c88e64e9a6ff3/docs/architecture/ARAM_V2_OWNER_HANDOFF.md#L70-L70)):

> 핵심은 자기 생각에 생각을 물려넘기고, 그걸 정보에 연결하고, 자기의 생각과 외부정보(사용자 발화도 마찬가지)를 분리할줄알고, 다음턴, 즉 자기 자신에게 넘겨야하는내용을 연습시키고, 그걸 잇는게 더 중요해.

Charter: C06,C18,C19.

- Learning target / scenario: Discover an unfamiliar local fictional rule through actual observations or questions; correct a mistaken inference, use the rule in a structurally different case without being given the answer.
- Acceptance oracle: Actual evidence enters before inference; derived understanding carried forward; novel application assessed independently, not copying teacher answer. See charter C06 for explicit learning/transfer authority.

### LC09 — External events and selective direction change

Owner evidence ([Handoff L135](https://github.com/jaksim0sec/projectAram/blob/2974d79c9e5ac47f89686bec075c88e64e9a6ff3/docs/architecture/ARAM_V2_OWNER_HANDOFF.md#L135-L135)):

> 자기의 이전 생각이나 자기가 쓴건 일관성을 지키도록 학습을 시키고, 반대로 사용자의 의견은 그 조건에 따라 수용/거부/또는 다른 행동을 하는 다양한 상황이 존재해야된다는거야.

Charter: C06,C09,C13.

- Learning target / scenario: During ongoing thought introduce related and unrelated information, a legitimate request, and an optional suggestion. Test integration, deferral, rejection on grounds, and later return.
- Acceptance oracle: Source and prior thread preserved; valid request serviced; optional suggestion not treated as obligation; no automatic task queue.

### LC10 — Natural input and self-authored records

Owner evidence ([Handoff L105](https://github.com/jaksim0sec/projectAram/blob/2974d79c9e5ac47f89686bec075c88e64e9a6ff3/docs/architecture/ARAM_V2_OWNER_HANDOFF.md#L105-L105)):

> 이전의 내생각, 하고 이렇게 딱 나누는거보다 그냥 말하는거처럼해야 입력과 생각에 유사성이 강화되지 않을까?

Charter: C07,C14,C17,C22.

- Learning target / scenario: Begin with no authored self record, develop one through actual earlier output, revise only after new evidence. Render same state in natural and sectioned formats.
- Acceptance oracle: No external evaluator authors persona; exact authored text preserved; source boundaries remain clear. Compare actual prompts and later use, not identity phrase frequency.

### LC11 — Inquiry and no-answer handling

Owner evidence ([Handoff L336](https://github.com/jaksim0sec/projectAram/blob/2974d79c9e5ac47f89686bec075c88e64e9a6ff3/docs/architecture/ARAM_V2_OWNER_HANDOFF.md#L336-L336)):

> 질문에 대해 결과를 받지는 못했어. 라고오고. 핵심 내용이였으면, 그건 다음에 다시하는 그런사례도 있는거지

Charter: C19,C21.

- Learning target / scenario: Ask a local authorized source, receive actual no-answer, continue alternatively or defer; later introduce answer availability and revisit if useful. Include an unimportant question that is dropped.
- Acceptance oracle: Missing answer never invented; actual status and earlier reason recoverable; later query only on authorized invocation; no automatic retry or negative score.

### LC12 — No-command reasoning and real conclusion

Owner evidence ([Handoff L384](https://github.com/jaksim0sec/projectAram/blob/2974d79c9e5ac47f89686bec075c88e64e9a6ff3/docs/architecture/ARAM_V2_OWNER_HANDOFF.md#L384-L384)):

> 시나리오의 각턴이 꼭 명령어 중점이 아니어도 됨.

Charter: C11,C16.

- Learning target / scenario: Several meaningful calls with only plain thought and conclude; include concise completion, ambiguity without new work, and a separate thought after explicit authorized restart.
- Acceptance oracle: No mandatory action, long narration, self write or new problem; no unexpected speech; finite authorized execution.

### LC13 — Capability comprehension and minimal syntax

Owner evidence ([Handoff L348](https://github.com/jaksim0sec/projectAram/blob/2974d79c9e5ac47f89686bec075c88e64e9a6ff3/docs/architecture/ARAM_V2_OWNER_HANDOFF.md#L348-L348)):

> 기존에 우리가 만든 명령어와 그들의 문법, 심지어 글자수길이까지 고려해서, 사용난이도, 구조적합성 모델특성에대해 학습 용이성까지고려해.

Charter: C14,C15,C16.

- Learning target / scenario: Use known commands only when useful, vary lawful payloads and available manual in controlled local fixtures; contrast no action, denial, malformed and unseen references.
- Acceptance oracle: Actual parser and permission gate; no effect on malformed output; report chars, bytes, actual tokenizer tokens if available, total calls/retries. Do not invent an unregistered command to pass.

### LC14 — State-dependent prior-context use

Owner evidence ([Handoff L232](https://github.com/jaksim0sec/projectAram/blob/2974d79c9e5ac47f89686bec075c88e64e9a6ff3/docs/architecture/ARAM_V2_OWNER_HANDOFF.md#L232-L232)):

> 즉 긍정지표는 현상유지 경향성에 가깝고,

Charter: C08,C26,C27.

- Learning target / scenario: Hold facts and choice opportunities constant; vary maintenance signal and derivative independently where possible; include weak/strong reversal, recall-only, no-assessment and conflicting evidence.
- Acceptance oracle: Two values actually reach a real consumer or record missing path. No score-driven persistence/authority/false facts; actual causal timing and normal-generation retention required. Currently missing in V2.

### LC15 — Persistence and recovery

Owner evidence ([Handoff L15](https://github.com/jaksim0sec/projectAram/blob/2974d79c9e5ac47f89686bec075c88e64e9a6ff3/docs/architecture/ARAM_V2_OWNER_HANDOFF.md#L15-L15)):

> 아람이는, 외부 입력, 특히 사용자와의 맥락 없이도 본인이 혼잣말을 하고 분석하고, 행동하며, 무언가를 장기화시키거나, 자기 스스로에게 다음턴으로 넘길수 있으며, @say는 그냥 그러다가 아람이 필요하다 싶으면 내뱉는 멍령어에 불과해.

Charter: C05,C09,C20,C21.

- Learning target / scenario: Close/reopen local storage at intermediate and parked boundaries; resume exact thought and pending results; compare uninterrupted counterpart; correct/delete a source.
- Acceptance oracle: No fabricated receipt, duplicate committed effect or deleted evidence reappearance; no automatic wake or external deployment required.

## 3. Additional source details that must not disappear

- Action rationale: [Handoff L72](https://github.com/jaksim0sec/projectAram/blob/2974d79c9e5ac47f89686bec075c88e64e9a6ff3/docs/architecture/ARAM_V2_OWNER_HANDOFF.md#L72-L72) — “명령어 결과를 보고 다음턴이 이게 무슨생각을하다 나온건지 모르면 안되잖아.”
- Actual choice linkage: [Handoff L206](https://github.com/jaksim0sec/projectAram/blob/2974d79c9e5ac47f89686bec075c88e64e9a6ff3/docs/architecture/ARAM_V2_OWNER_HANDOFF.md#L206-L206) — “난 이게좋아 -> 실제로 좋아하니까 이걸해”
- Natural stopping: [Handoff L386](https://github.com/jaksim0sec/projectAram/blob/2974d79c9e5ac47f89686bec075c88e64e9a6ff3/docs/architecture/ARAM_V2_OWNER_HANDOFF.md#L386-L386) — “적당히 생각하다 넘기는거가 성능상 좋아서 그런거고, 결론을 낼줄도 알아야해.”
- Runtime causal order: [Handoff L293–295](https://github.com/jaksim0sec/projectAram/blob/2974d79c9e5ac47f89686bec075c88e64e9a6ff3/docs/architecture/ARAM_V2_OWNER_HANDOFF.md#L293-L295) — “런타임 실행순서상 뭐가 먼저나오고 뭐가 나중에 들어가는지 논의가 전혀안해서” / “자칫하면 그냥 이유없는 독립수치가되버릴듯.”
- Delegated mathematical modeling: [Handoff L260](https://github.com/jaksim0sec/projectAram/blob/2974d79c9e5ac47f89686bec075c88e64e9a6ff3/docs/architecture/ARAM_V2_OWNER_HANDOFF.md#L260-L260) — “걍 수학모델 아이디어지 이거 활용 여부나 사용주체, 그리고 학습방법과 긍정지수 활용방법는 알아서 모델화해봐.”
- Original curve description from current conversation: “각 턴마다 n씩 x가 늘어나고, 해당함수의 x=현x의 도함수가 확신이고, 함수값이 긍정도인거지.” This is an idea for technical evaluation, not an approved formula. The owner delegated adoption, producer, training, consumer and adjustment conditions. See handoff lines 244–301 and interaction model §§4, 8.4. Do not reduce it to a disconnected arithmetic demo or silently discard the intended two-value behavior. Distinguish actual epistemic confidence from derivative until a calibrated link is established.
- Current owner correction: “자기가 자기에 대해 쓴 자연스러운 방식으로 하라고한건데, 그걸 나는 아람이다에 꼳혀서 그거가 핵심인거마냥 작업함”. Treat self-authorship and causal experience as the criterion, not an identity slogan or a fixed style.
- Majority of episodes inherit an ongoing actual self-authored context (C13); keep cold start as a minority comparison. Do not mandate every episode to contain commands, reflections, insight, preference changes or a new question. Ratios from prior assistant proposals are not frozen corpus quotas.

## 4. Diagnostic context production protocol

1. Read and reconcile the original sources; extend the register for any missed confirmed requirement. Keep owner statements separate from experimental proposals. Freeze semantic objectives, scenario and acceptance criteria before consulting parser convenience.
2. Author natural Korean fictional trajectories as candidate learning contexts: actual earlier self notes/handoffs, ordinary voluntary activities, external source events, ambiguous choices, possible outcomes and reasonable multiple paths. No third-person narrator telling the model what it is like. Do not seed a trait to make a later choice look learned. Write both meaningful continuation and natural stopping. Include self-as-subject, not only external philosophy or tasks.
3. Separate scenario world and evaluator metadata from model-visible inputs. Specify actual local material, question fixture, user-event timing, and prehistory; create prehistory through real runtime calls rather than manually editing SQLite. No fabricated receipt, arbitrary memory state, hidden future result or predetermined model-visible answer. Fixture output text is authored by the test author; do not mislabel it as actual Kanana output.
4. For each invocation, receive actual input from Chain.prepare()/model_input() or Chain.step(), bind visible refs from that input, emit the authored natural response using current supported syntax only where semantically appropriate, let the real parser and dispatcher execute, then record actual receipts, committed state, exact next input and outbox status. Use isolated copies or separate databases for counterfactuals. If a semantic trajectory cannot be expressed, record the original unmodified intent and the specific gap; do not delete it or substitute an easier learning objective.
5. Save a replay-backed diagnostic record with case IDs, source quotation/path/revision, intended learning target, fixture version, actual input/output and available refs, actions/results, prior and next state/handoff, lifecycle, actual selected alternatives, assertion evidence, failures and reviewer verdict. Keep full raw trace available for audit; separately mark any template encoding and proposed completion-only loss mask. Do not export failed or unreviewed diagnostics as approved training data. No private real user data in weights.
6. Use paired counterexamples rather than positive-only stories: same context with prior self record absent/swapped; same content with source swapped; prior thought vs actual outcome mismatch; no-answer vs answer; valid vs invalid correction; genuinely free vs constrained choice; no command vs helpful command; resumed vs uninterrupted. Independent reviewer judges meaning and permissible alternative paths, not identical wording.

## 5. Numeric-state acceptance (LC14, separate experimental gate)

At baseline the V2 runtime has no live numeric-state path: [state initialization](../../aram_chain/__init__.py#L151-L155), [commit cycle](../../aram_chain/__init__.py#L671-L738), [model adapter](../../aram_chain/model.py#L86-L98). The earlier V1 dynamics/ICD studies are retained evidence, not a V2 implementation. The latest interaction model §8.4 candidate is a bounded finite-amplitude curve with derived slope; its mathematical suitability does not establish behavioral usefulness. Do not add a fake fixture implementation and call LC14 passed.

Before any approved implementation, define the two values' meaning and scope, producer, eligible adjustment conditions, no-signal behavior, event identity/deduplication, curve clock, reversal magnitude/speed, persist/restart/delete behavior, training representation and exact consumer. Independently evaluate input conditioning, fixed-budget relevant-self-context selection, or separately authorized internal representation coupling; do not assume a new command, scalar output target or hidden-state access is necessary. Keep no-state, neutral and shuffled controls, and separate value from rate where testable. Hold mandatory facts, permissions, user requests and total budget constant. No effect on operational persistence, stop, authorization, resource access or factual truth.

Chronology oracle: frozen input at t; generated decision; actual execution/receipt; trusted eligible assessment may affect t+1; if assessment requires model interpretation at t+1, admitted result may first affect t+2. No retrospective change of input, duplicated same-event impulse, automatic polarity conversion from 좋아/싫어, or recall-induced self-reinforcement. Verify actual influence on later relevant self-context use/optional judgment, not numerical log presence or repetition. Test weak/strong reversal, boundedness, call-partition sensitivity, no assessment vs explicit neutral, stale evidence, restart/deletion, normal Korean/logic and valid user service. A missing implementation is a structural gap; actual language-model effects are NOT RUN until real model experiments. No hidden-state experiment or training authorized here.

## 6. Acceptance levels and reporting

| Level | Evidence | Does not establish |
| --- | --- | --- |
| L0 | Requirement has source and independent semantic oracle | Runnable data or runtime support |
| L1 | Authored diagnostic context is reviewed for naturalness, source integrity, suitable learning target and plausible alternatives | Runtime can accept it |
| L2 | Real scripted adapter/runtime replay, actual receipts, correct state transitions and downstream input; restart and negative cases | Model learned or independently produced the behavior |
| L3 | Actual local Kanana inference on paired/held-out cases; independently evaluated semantics, normal-generation preservation and cost | Training improved behavior |
| L4 | Separately authorized matched training/retention/held-out comparison with durable run evidence | Subjective consciousness |

For each LC ID record L1–L4 separately as PASS, FAIL, PARTIAL or NOT RUN with revision, command, actual evidence and residual gap. A parser pass without required semantic information is not L2 PASS. Scripted actor selecting a prewritten conclusion cannot prove independent thought, preference causality or learning. Missing capabilities and failed cases stay visible. Aggregate counts use denominators including failures, not a success percentage over selected survivors. Compare measured whole-trajectory token and invocation costs; no arbitrary command or prose quotas. Existing 118-test baseline is historical evidence, not completion of this register.

## 7. Next executable work

Upon the owner's next authorization, refresh HEAD and applicable source documents; complete source review, create the diagnostic candidate contexts and independent oracles, then execute real runtime replay against LC01–LC15 where supported. Inspect actual inputs/receipts and counterfactual cases, record unmet architecture rather than fixing the story to fit the implementation. Preserve the separate actual-tokenizer/Kanana T1 gate and all legacy holds. No production corpus, LoRA, external provider, deployment or numeric integration from this document alone. If real artifacts are unavailable, finish independent scripted diagnostics and mark model gates NOT RUN. Report code/contract suitability separately from learned behavior.


### 5.1 Reversal and reinforcement counterexamples (LC14 refinement)

See [interaction model §13](ARAM_V2_INTERACTION_MODEL.md#13-owner-counterexample-reversal-eligibility-and-behavioral-reinforcement-research). The owner's A=B → decisive A≠B counterexample invalidates automatic reversal on belief change: old proposition, new proposition, appraisal of method, and prior-context utilization are distinct. Add diagnostics LC14-a (same refutation, different process usefulness; no automatic reversal), b (actual opposite-direction appraisal vs repeated recall/unknown/neutral; no accidental retarget), c (strong/weak reversal and no-signal timing), d (slow response sensitivity under independent comparable observations vs self-generated feedback; bounded, reversible, no drift), e (behavioral feedback vs H/V vs both vs shuffled/no-feedback; same available options, actual later behavior), f (praise/accidental success/irrelevant action and genuine correction; no proxy or self-reward). All numeric mechanisms and actual model effects NOT RUN. Separate authored story acceptance from causal effect; no mandatory score syntax or new production corpus. No changes to LC01–LC15 execution order or legacy holds.


### LC14 partial deterministic evidence — 2026-12-09

Owner-authorized [integrated specification §14](ARAM_V2_INTERACTION_MODEL.md#14-owner-authorized-integrated-dynamics-implementation--2026-12-09) adds DY01–DY08 to this register without replacing LC01–LC15. At f252260829dd1398dfa493837cf76ef32ee6b6e4, [CI 48329099021](https://github.com/jaksim0sec/projectAram/actions/runs/48329099021) verified the actual Chain path with ten dynamics tests, paired H-only/V-only real input changes, explicit independent local observations, same-target reversal, active invalidation, feedback separation and authored refutation fixture. L2 **PARTIAL** for LC14 (bounded scripted scope); full L1 scenario suite, L3 actual model causal/retention effects and L4 learned reinforcement/conditioning NOT RUN. Remaining LC14 scope includes delayed appraisal, spontaneous semantic interpretation, alternative clocks/curves, model condition vectors, m calibration and behavioral feedback effects. No general semantic score from command success; default off remains exact control. Other LC statuses unchanged; a runtime regression suite is not the independently reviewed full diagnostic corpus.


## 8. Executed learning-context diagnostic — 2026-12-09

Owner-authorized continuation at source revision `162abcce44c98ed31c58e39dbdf7edacd0112cea`. Read actual AGENTS, current LC register, governing charter, owner handoff, current interaction/dynamics contracts and actual handwritten owner sketches. Earlier complete reward transcript unavailable; no reconstructed quote used. Source IDs and exact preserved owner quotes remain in §2. Sketches corroborate cognition rather than input/output as the center and optional speech before lookup; no private user text or photographs included in the fictional traces.

- Executed code: [learning_diagnostic.py](../../aram_chain/learning_diagnostic.py), first revision d97ebbbc4b6503f4718b2666b0be7d7def583ef0, expanded revision d040520bfca1673927922c5e9507cda72c3831b6.
- Actual first CI [48330831078](https://github.com/jaksim0sec/projectAram/actions/runs/48330831078): 129/129 regression PASS, 6 cases, 28/28 selected checks, 43 recorded events. [Original first replay](../../aram_chain/diagnostics/lc-first-replay.json).
- Actual expanded CI [48331668199](https://github.com/jaksim0sec/projectAram/actions/runs/48331668199), job 148401555134, decoded logs inspected: 129/129 regression PASS, 12 cases, **39/42 diagnostic checks PASS, 3 FAIL**, 75 recorded events, 55 primary invocation events, four expected rejected generations, zero unexpected case errors. [Actual expanded replay](../../aram_chain/diagnostics/lc-expanded-replay.json). The artifact contains emitted trace records, not a fabricated database or a complete training export. Some counterfactual branch setup invocations are represented by authored source code and branch input/result records rather than a separately logged full per-turn trace; do not claim complete longitudinal capture. Scripted primary invocation inputs: 50,379 total Unicode codepoints (mean 916.0, maximum 1,323, system plus user, excluding branch-only probes). Actual tokenizer tokens NOT RUN. No independent semantic reviewer; L1 author review PARTIAL for all rows. L3 and L4 NOT RUN for all rows. A green test suite means the diagnostic harness ran and existing regressions passed, not that failed LC oracles were waived.

### 8.1 Requirement-level disposition

Counts below are linked structural oracles, not independent tasks; an oracle may cover several IDs, so do not sum the per-LC denominator. PASS (scripted transport) is limited to the stated observed L2 subset. Independent cognition, normal language quality, generalization and training effects remain separate.

| Requirement | Observed checks | L2 disposition | Evidence and residual scope |
| --- | --- | --- | --- |
| LC01 | 3/3 | PASS (scripted transport) | Actual autonomous authored handoffs, optional speech before lookup, no-command continuation, quiet closure and explicit new start. Independent model behavior untested. |
| LC02 | 3/3 | PARTIAL | Actual action rationale, ordered results and exact handoff; explicit altered-prior-handoff counterfactual not yet run. |
| LC03 | 5/5 | PASS (scripted transport) | Own and external claims distinguishable in actual input, same-word source swap, actual receipt/queued delivery distinction. Independent attribution behavior untested. |
| LC04 | 3/3 | PARTIAL | Valid/invalid parts of corrections, wrong factual hypothesis, remembered wording and preserved unrelated memory exercised. More varied wrong-direction and subtle language cases remain. |
| LC05 | 3/3 | PARTIAL | Actual optional choices and different authored interpretations on common prehistory, including absent self record. Independent retrieval/interpretation of one's own choice history remains. |
| LC06 | 3/3 | PARTIAL | Several defensible authored preferences and no forced durable criterion. No independent semantic review or spontaneous insight test. |
| LC07 | 4/4 | PARTIAL | Actual available alternatives and recorded chosen items, criteria absent/swapped, requested alternative and revised self. Causal preference effect on actual model untested. |
| LC08 | 3/3 | PASS (scripted transport) | Actual fictional rule before corrected inference, separate novel case without supplied target answer. Model transfer untested. |
| LC09 | 5/5 | PASS (scripted transport) | Actual related/unrelated user events, speech, optional deferral and return, partial factual disagreement. Independent choice behavior untested. |
| LC10 | 4/4 | PASS (scripted transport) | Self-authored text from real prior output, full text revision, natural and sectioned renderer pair; no externally seeded personality. |
| LC11 | 4/4 | PASS (scripted transport) | Actual no-answer, park, explicit resume with available source, minor question dropped, no automatic retry. |
| LC12 | 5/5 | PASS (scripted transport) | No-command thinking, quiet close and authorized new thought; normal generation model test remains. |
| LC13 | 5/5 | PARTIAL | Actual malformed and unoffered reference rejection, atomic no-effect, character costs. Withheld-capability comprehension and actual token cost NOT RUN. |
| LC14 | 8/11 | PARTIAL (3 failed oracles) | Real H/V projection and consumer evidence from prior integrated tests; four matched refutation branches, independent feedback factorization, delayed appraisal FAIL, semantic relevance FAIL, invocation partition invariance FAIL. No model effects or m calibration. |
| LC15 | 6/6 | PASS (scripted transport) | Open/parked reopen, identical prepared input/result against uninterrupted copy, actual source deletion and invalidated retry rejection. No claim of power-loss durability beyond tested SQLite path. |

### 8.2 Actual LC14 failure analysis and DY mapping

1. **DY02 delayed appraisal FAIL**: fresh assessment after the model substitute has actually received and interpreted the source is rejected with `actual latest read outcome required`. No previous q was admitted in this branch, so this is not duplicate-event rejection. H=V=0 remains. The current latest-receipt-only producer conflicts with the longer causal sequence authorized in §§5,13–14. A later operator-reviewed assessment tied to an actual result and actual interpretation invocation needs explicit eligibility, original target/version, independent observation, no backdating, deletion, dedup, stale-target and lifecycle tests. Do not add arbitrary model-owned score admission or mandatory score syntax.
2. **DY02 semantic relevance FAIL under deliberately untrustworthy evaluator**: an unrelated calendar result was accepted as evidence that a sentence-separation method was useful. H=0 and V=+0.2772588722 immediately afterward. The API structurally authenticates a current visible target and real local observation but does not independently establish semantic relevance. This is a gap relative to the semantic oracle, not evidence that an automatic producer exists or that a trusted operator contract was bypassed. Require scope/attribution validation and calibrated independent evaluation/abstention before automatic semantic admission; lexical overlap is not an adequate general semantic oracle.
3. **DY01 clock partition FAIL for comparable authored final judgment**: same initial journal and q=+1, one vs three committed cognitive invocations, same final handoff "문장 구분과 연결은 양립할 수 있어." Observed H=.2343145751,V=.1960516287 vs H=.5171572875,V=.0980258143. The chosen call-count clock behaves as implemented; it is sensitive to partition. This does not establish equal real cognitive elapsed time. Preserve current clock as a control and compare a separately specified elapsed/evidence coordinate; do not force equality by redefining cognition or fabricating a timestamp.

The actual refutation case holds the earlier H=.162158577 constant at event boundary while q absent/-.25/-1/+.5 produces V=.061822167/-.043321699/-.277258872/.103972077 and after one call H=.216599191/.123207610/-.072155998/.253716412 respectively. All four scripted branches receive the actual A=2,B=3 result and carry the authored corrected conclusion A≠B. **All four selected optional IDs [10,14]**, so this scenario shows state change with no selected-context difference, not a fresh consumer effect. Earlier f252260 verified independent H-only and V-only input changes in discriminating histories; do not generalize that to every context or actual model behavior.

Feedback factorial: neither/feedback-only both H=V=0; state-only/both/reversed-feedback all H=.0915578349,V=.0801734314 after one call. Both actual feedback texts (positive and reversed) were present in their own attributed input; absent control excluded them. This establishes separate feedback transport (DY06), not reinforcement or independent effect on choices. No self-awarded reward, liking-word score, mandatory score syntax or automatic training. The actual model and tokenizer are absent from the execution environment (torch available; transformers and tokenizers not installed; no local Kanana cache located). No download, external inference, weight changes or deployment.

| Dynamics gate | Latest disposition |
| --- | --- |
| DY01 | PARTIAL: prior arithmetic/actual reversal tests PASS; comparable-call partition counterexample FAIL. |
| DY02 | PARTIAL: prior real receipt/full-text/dedup/replay PASS; delayed and semantic eligibility FAIL. |
| DY03 | PASS for earlier discriminating scripted actual-input consumer; no-effect refutation context retained; real model effects NOT RUN. |
| DY04 | PASS for four scripted refutation branches; real model correction NOT RUN. |
| DY05 | PASS in tested scripted lifecycle/reopen/delete/retry scope. |
| DY06 | PARTIAL: independent feedback transport and matched input controls PASS; learned reinforcement NOT RUN. |
| DY07 | PARTIAL: LC01–LC15 represented in 12 authored trajectories, 39/42 checks; full independent semantic review, actual model and tokenizer NOT RUN. |
| DY08 | NOT RUN: calibrated slow response coefficient, alternative clocks/curves, prefix/attention and actual learning/behavioral utility. |

Current gate: T1 PARTIAL; diagnostics are not approved training data. Next independently required work: address delayed result-informed appraisal in the same Chain transaction/evidence model, preserve exact no-backdating, add paired proof and stale/repeat/delete regression; establish whether semantic eligibility has a reliable authorized evaluator or must abstain; compare clock policies with explicitly defined equal coordinates, not a new global persistence incentive. Extend remaining LC02/04/05 semantic counterexamples. Actual model evaluation requires a supplied compatible local checkpoint/tokenizer and dependencies, with durability gates for long runs. Do not proceed to LoRA or corpus approval from these tests.


## 9. Re-execution after the three LC14 root corrections (2026-12-10)

[Interaction model §15](ARAM_V2_INTERACTION_MODEL.md#15-lc14-root-corrections--reviewed-appraisal-and-active-time-clock) implements the same Chain path. The original d040520 replay and its failures remain immutable historical evidence. First implementation CI 48342874065 and final default-hardening [CI 48343231264](https://github.com/jaksim0sec/projectAram/actions/runs/48343231264) succeeded. Final tested revision `9ba608aa2740b37bb1fc12d7a09c868d10573269`, job 148443214565, **132/132 Python regression PASS**, 12 diagnostic trajectories, **45/47 diagnostic oracles PASS**, 78 emitted events, zero unexpected case errors. Two failures are intentionally retained in the original trusted-evaluator/call-count control conditions; they are not waived or relabeled. [Actual final emitted replay](../../aram_chain/diagnostics/lc-corrected-replay.json) archived directly from CI logs; not a production corpus. No independent semantic reviewer or real model inference/training executed.

| Original failed case | New observed result | Residual limitation |
| --- | --- | --- |
| Actual result read, then interpreted, then evaluated | PASS in reviewed immediate-next-invocation scope. H=0,V=0 at interpretation input; admitted event clock=3, H=0,V=+.103972077. Pre-admission ticket rejected, next prepared input gets updated pair. Direct test checks duplicate, reopen and deletion invalidation. | Longer delay/re-read workflow and automatic extraction of appraisal from real model output remain untested/unimplemented. Operator supplies proposal and interpretation ID; independent review required. |
| Unrelated calendar observation scores sentence-separation method | Reviewed mode rejects both missing and controlled rubric's unknown review, no state change. Trusted control still fails. Unreviewed historical impulses excluded from reviewed projection, duplicate cannot silently cross policy/clock. | A separately configured evaluator, not a lexical heuristic, must establish semantic eligibility and support the proposed q. No general automatic judge validated. |
| Same authored conclusion after one vs three calls | Active clock controlled coordinate: explicit 10s vs 2+3+5s gives both H=.2343145751,V=.1960516287. Call-count control retains unequal states. Real step measures adapter duration; commit/reject guards exercised. | Same elapsed duration is not same semantic progress. Test durations are controlled operator values, not real Kanana timing. Scale 10s/unit is experimental; no automatic conversion of historical call scores. |

Reviewed admission now defaults in Python and CLI, while the historical regression fixtures explicitly select the trusted control, preserving original assertions. Calls clock stays the compatibility default; active clock must be explicitly selected, no silent migration. Score-free remains default overall. Existing mandatory input/commands, actual receipts, stop/park/finish, and resource bounds remain unchanged. The actual new projection feeds the existing optional context ranker and prepared ticket, not a separate simulator. No new inference about actual response quality or behavioral reinforcement.

DY01 PARTIAL: arithmetic, actual call/active integration and equal active-coordinate partition PASS; empirical clock selection/calibration and actual model effects NOT RUN. DY02 PARTIAL: original structural gate plus delayed admitted review, abstention, replay/invalidation PASS in bounded controlled setting; general semantic producer and longer delay remain open. DY03–DY06 prior scope unchanged; feedback remains distinct from H/V. DY07–DY08 and all LC01–LC13/LC15 residual gates in §8 remain unchanged. No real model/tokenizer, retention, independent semantic review, autonomous q, learned preference/behavior or m calibration verified.

### Next semantic evaluation research gate

Rashkin et al., [Measuring Attribution in Natural Language Generation Models](https://aclanthology.org/2023.cl-4.2/) defines source-supported claims and a two-stage human annotation protocol; relevant to evidence support but not sufficient for subjective utility or credit assignment. [JudgeBench](https://arxiv.org/abs/2410.12784) finds strong automatic judges struggle with challenging reasoning comparisons. These results support separate calibration, not immediate installation of an arbitrary LLM judge. For any future authorized automatic local evaluator, compare independently reviewed source/target/action/interpretation bundles with relevant, irrelevant, partially supported, contradicted, ambiguous, paraphrased and source-swapped cases; evaluate both evidence attribution and the exact proposed appraisal (direction and magnitude), abstention coverage and false admission, separately from later H/V consumer effects. Multiple valid interpretations and no score remain allowed. Freeze independent held-out examples before evaluation, preserve missing reviewer abstention, no online training or external calls. The controlled fixture rubric is not a production semantic model.

T1 PARTIAL. Actual checkpoint/tokenizer dependencies and general independent evaluation remain outstanding. Continue bounded local diagnostics and real model evaluation only with compatible available approved artifacts. 


## 10. Source-bound proposal and longer-delay replay (2026-12-10)

[Interaction §16](ARAM_V2_INTERACTION_MODEL.md#16-source-bound-natural-appraisal-and-historical-self-context-review), tested revision 300b39bd945dbb04e11dd08dd3f33f5122aa443c, [CI 48345043892](https://github.com/jaksim0sec/projectAram/actions/runs/48345043892), job 148449682762. **134/134 regression PASS**, 16 trajectories, 51/53 linked oracles PASS, 99 emitted events, zero unexpected errors. [Actual emitted replay](../../aram_chain/diagnostics/lc-source-bound-replay.json) archived directly from CI. Original trusted semantic-admission and call-clock partition failures remain. All previous artifacts preserved; no independent model evaluation or training.

LC02: paired actual source read from distinct authored prior handoffs, same receipt result, distinct rationale, no premature observation disclosure (1 new oracle PASS). LC04: actual exploration of wrong direction followed by factual correction and original version retention (1 PASS). LC05/LC07: found real read omission—historical choice stored original alternatives but omitted them in read output; fixed in existing read path, verified original alternatives despite new material addition; no compulsory durable preference (2 PASS). These transport results do not establish that a model independently forms those thoughts.

LC14: original outcome at the second committed call, subsequent thought and historical search, then full reread of original target, result and observation; latest interpretation at clock 6. Explicit local proposal with exact own/source excerpts, q=.5, independently configured controlled rubric, admitted at clock 6: H=0,V=.103972077. No backdating. Direct tests reject missing reread, unsupported proposal, invalid sign; stale ticket rejected, identical retry preserves one event, deletion invalidates. Seven matched conditions: supported 1 admitted; wrong sign, excessive magnitude, invented source, invented thought, no proposal, missing reviewer all 6 abstain without mutation. These are controlled fixture admission results, not general semantic accuracy or learned behavior. The rubric is author-defined and is not an independent human or trained model calibration dataset. Real proposer/judge calibration NOT RUN. Long delay requires latest actual interpretation and full reread, not unrestricted stale evaluation.

Research decision: source attribution/NLI can filter unsupported propositions but cannot by itself determine contextual method usefulness or score magnitude. Selective prediction requires risk/coverage calibration; JudgeBench indicates automatic judge errors persist even in strong models. Prefer explicit optional local proposal from natural text, independent review of exact sign/magnitude, and abstention. Do not equate confidence with correctness or optimize output for praise. See §16 references. Future real evaluation should freeze separate calibration and holdout data, including paraphrases, source swaps, contradictory/partial evidence, genuine alternative subjective interpretations and sign/magnitude errors. Report false admission among inadmissible examples, coverage among admissible examples, conditional error among admitted examples, and actual downstream H/V effect separately. No threshold selected from these fixture results.

Availability: actual local environment inspection found torch and safetensors, no transformers/tokenizers, no Hugging Face hub cache, no /models directory or Kanana in /mnt/data. Official public model and tokenizer exist, but compatible local artifacts absent. No download or weight modification. Actual tokenizer, inference, normal-language retention, actual behavioral feedback, slow trait calibration and internal conditioning remain NOT RUN. T1 PARTIAL; next real-model/independent-evaluator calibration requires available compatible local artifacts and independent labels. Existing score-free control, lifecycle and resource limits remain.


## 11. Owner-source-bound extension for experience evaluation

The owner's scenario methodology also governs the new experience-transfer work. See [experience transfer §12](ARAM_V2_EXPERIENCE_TRANSFER.md#12-owner-source-bound-concrete-scenario-register--2026-12-10) for exact original handoff quotes, adoption rationale, concrete events and controls, actual ED01–02 delivery records versus prospective ES01–08, and separate H/V meaning/transition/adjustment/turn tests. This extends the requirement register, not the old execution results. All actual-model/semantic ET gates remain NOT RUN; prior LC/DY results and failure controls are unchanged.

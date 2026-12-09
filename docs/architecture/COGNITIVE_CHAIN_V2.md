# Aram — cognitive-chain runtime and trajectory learning (successor design)

2026-12-09 · CHAIN-001 · **DESIGNED / PROPOSED technical realization / NOT RUN**. The [owner-approved governing charter](COGNITIVE_CONTINUITY_CHARTER.md) is authoritative. This is not an implementation, proof of cognition, new training approval or decision to discard existing assets. All first-generation source evidence below is pinned to `832098f7dbf780600099a889293daa4710418634`; relative links are navigation aids, not claims about future revisions. Existing RUNTIME-001 and ICD-001 remain held. The current request authorizes design and audit, not incompatible code deployment.

## 1. What we were actually optimizing — source audit

The original research direction was not entirely wrong. The architecture index already discussed optional speech, independent internal execution, experience and self revision; the implemented contract and training oracle drifted toward dialogue delivery. This is a mismatch between intended objective and executable learning environment, not evidence that earlier engineering was wasted.

| ID | Observed implementation at frozen revision | Consequence / diagnosis | Change |
| --- | --- | --- | --- |
| A01 | [loop.py](../../aram_runtime/loop.py#L90-L132): Runtime.run(session_id,event_id,expect_reply=True), requires current user event, bounded synchronous call loop; no scheduler. Lines 181–216 finish or re-enter only read/update within one turn. | Runtime's lifecycle is a user's turn. A non-speech terminal finish is not an independent chain. | Replace coordinator, event identity and lifecycle. Retain budgets, locking, revision guards and typed dispatch concepts. |
| A02 | [context.py](../../aram_runtime/context.py#L25-L44): role=user required; type USER/requestText obligatory; latest event must be user; goals visible only when title literally occurs in current user text. | No genuine inputless invocation or self-driven reopening; relevant goals can disappear on topic change. | Chain-first context with typed sources and causal predecessor. Keep user constraints and history accessible. |
| A03 | [flat_protocol.py](../../aram_runtime/flat_protocol.py#L8-L35), [parser](../../aram_runtime/flat_protocol.py#L106-L132), [compile](../../aram_runtime/flat_protocol.py#L166-L242): commands only; ordinary text rejected; read stands alone; @say routes to finish; @silent only if expectReply=false. [protocol.py](../../aram_runtime/protocol.py#L38-L60) requires speech when expect_reply. | Thought cannot be a first-class generated artifact; speech and retrieval cannot interleave as in owner sketch. @silent is a special-case opt-out, not a cognition primitive. | New mixed note/action wire. Speech is optional and nonterminal. Separate scheduling from speech. |
| A04 | [loop.py](../../aram_runtime/loop.py#L159-L215): raw completion compiled; subsequent context receives observations, not previous raw model reasoning. The observations list has kind/data/status/revision, no explicit originating thought/action identity. | A tool result is not necessarily intelligible as the answer to the model's earlier question; the model's unspoken premise and why it asked are lost. | Persist typed invocation/note/action/result links, expose predecessor note and causal result together. |
| A05 | [store.py](../../aram_runtime/store.py#L32-L59), [commit/current/finish](../../aram_runtime/store.py#L179-L223): events user/assistant/observation; mutation and finish receipts keyed to current user event; assistant events written at finish. [loop.py](../../aram_runtime/loop.py#L61-L75) and [flat quote](../../aram_runtime/flat_protocol.py#L159-L164): memory/working quotes must be current user text. | Valid protective rules are over-specialized to chat; self-origin analysis, action outcome, non-user experience lack suitable provenance. | New event/source schema and source-aware transaction boundary; preserve old DB and verified integrity. |
| A06 | [store.py](../../aram_runtime/store.py#L225-L287): self limited to style/preferences/perspective with evidence from >=2 independent sessions; goals create/close, working values quote user. | Good anti-invention safeguards; not a complete model-owned working stream. Goal table is a poor substitute for unresolved thinking. | Short working notes and tentative self hypotheses independent of durable self; preserve evidence discipline. Goal records optional, not queue semantics. |
| A07 | [loop.py](../../aram_runtime/loop.py#L78-L83) forbids model mutations with cognition enabled; [cognition.py](../../aram_runtime/cognition.py#L57-L94) projects categorical fast/slow/drive hints; [dynamics.py](../../aram_runtime/dynamics.py) operator-driven multi-drive, valence/arousal and mood. | Existing safety/replay protects an experimental observer; cannot deliver unified self-mutation and affective chain merely by curriculum expansion. | Initially scalar, source-linked, versioned affect; enable bounded model proposals only in new provenance-aware boundary. Keep old engine as comparison; do not falsely label ICD proven. |
| A08 | [episode.schema.json](dataset-v1/episode.schema.json) requires nonempty user, expect_reply, calls (1–3), expected_speech per turn; [dataset_v1.py](../../aram_runtime/dataset_v1.py#L44-L114) appends a user event for every turn, replays expected speech exactly, stores model-visible per-call rows. | Dataset cannot describe a genuine no-user chain; gold previous output and expected final speech dominate. It verifies execution plumbing, not endogenous thought continuation. | New episode unit is an event/chain trajectory; schedule external events independently of model call count; actual receipts and parent notes generated by runtime; evaluate free rollout. |
| A09 | [flat_messages](../../aram_runtime/flat_protocol.py#L70-L103) wraps JSON bundle in a template user message; [model_adapter.py](../../aram_runtime/model_adapter.py#L14-L34) uses chat template; [protocol_sft.py](../../aram_runtime/protocol_sft.py#L19-L24) completion-only masks. | Transport role is not automatically the speaker identity. Old bundle distinguishes some data but the current input is always user; no self-note target. SFT mask is useful; not itself a defect. | Typed event envelope, compact separate origin sections, template compatibility test; only generated spans supervised, never fake user turns or train runtime results as model outputs. |
| A10 | [t7_export.py](../../data/candidates/p02-r1/t7_export.py) exports one call per row, preserving provenance; [t7_lora.py](../../data/candidates/p02-r1/t7_lora.py#L146-L169) measures exact and first-command match. [candidate summary](../../data/candidates/p02-r1/aram-p02-r1-summary.json) reports 919 user turns, 1,041 calls, 919 say, 31 search, 25 recall, 66 remember. | Count evidence is from recorded static summary, not a new corpus re-audit; no claim these are percentages of all tokens or unique episodes. 100% user-anchoring follows schema, regardless of scenario weights. A correctly formatted command can be cognitively useless. | Retain mechanical metrics, add chain-level semantic, temporal, causal and budgeted rollout evaluation. Prior 0/250 formally approved remains unchanged. |

### Bias audit

- **Objective substitution:** response validity, final speech, replay success and loss became proxies for independent cognition. They are necessary old plumbing checks, not evidence of the intended behavior.
- **Chat anchoring:** user role and response are assumed at every boundary, then optional silence is bolted on. Rebalance of 1st-stage profile v2 cannot change representable traces.
- **Tool-agent anchoring:** exclusive read/update/finish encourages task routes; teaching more command syntax alone may worsen the bias. The example of speaking then searching and carrying the reason to the next invocation cannot be expressed faithfully in flat-v1.
- **Oracle bias:** teacher-authored trajectory and exact expected_speech can pass with no real reasoning. Per-call teacher histories mask compounding errors. New fixed-history and free-running rollouts are distinct tests; no self-authored gold alone.
- **Context and provenance confusion:** one request anchors all writes, and subsequent call observes results without self-generated work. Preserving dialogue history or a goal title is not preservation of a reasoning thread. Conversely, self-authored material is not privileged truth.
- **State/affect overdesign:** the old engine has valuable deterministic dynamics/replay evidence, but a many-field state projection does not establish functional cognition. Simplify the first candidate to a signed scalar, test causal utility against no-state controls, not emotional category imitation.
- **Sunk cost / overcorrection:** neither keep a deficient lifecycle merely because tests pass nor discard the tested store, parser ideas, provenance, checkpoint machinery, or conversational competence. Preserve both as baselines.
- **Unproven risks, not observed model failures:** repetitive monologue, user neglect, loss of logic, reward gaming, persona drift and source confusion are failure hypotheses for the new design. CPU model transcripts/adapter identity are unavailable here; do not claim observed rates.

## 2. Decision: replace the cognitive boundary, preserve infrastructure

Use a separate, versioned successor (candidate package `aram_chain/`, data under a new chain dataset directory). Keep `aram_runtime/`, existing database schemas, P01/P02 artifacts, current adapters, training environment and sealed tests read-only as historical controls. No destructive migration or old adapter fine-tuning by default. New storage and event IDs must not silently mix with old sessions; an eventual reviewed import is read-only mapping of source/experience records with explicit provenance and deletion policy, never retroactive invention of self thoughts.

| Preserve / reuse after contract test | Replace or rework | Defer |
| --- | --- | --- |
| SQLite transactions, FTS/retrieval, revision/version checks, source verification, idempotency, cancellation, deletion and replay principles, token budget measurement, local model adapter, SFT completion mask, dataset digest/split/dedup/review, checkpoint/durability harness | user-turn coordinator, context envelope, typed event/causal journal, command parser and execution receipts, working self-context, scheduling/priority, persona revision boundary, trajectory schema and replay/evaluation oracle | external adviser/API, online weight updates, background network actions, broad autonomous job runner, ICD integration/hidden-state claims, rich emotion taxonomy, migration of real user history |

No claim that existing tests prove successor behavior; direct parity tests are required. Old base/adapter can be tested as comparison with matched interface where possible; incompatible grammar is reported separately, not conflated with base reasoning incapacity.

## 3. Runtime structure

### 3.1 One bounded cognitive invocation, not one user turn

Candidate layers and responsibility:
1. **Ingress and lifecycle:** operator explicitly starts an authorized local run/quantum with finite limits. Source-typed external events (user message, trusted environment observation, authorized timer/resume, operator stop/reset) enter a durable queue. They are not automatically questions. Self continuation and command-result events are eligible inputs too. No fake blank user message. No autonomous resource/permission acquisition.
2. **Chain journal and snapshot builder:** append-only immutable event/action/result records plus versioned working/self/experience state. Reconstruct the causal frontier, relevant external events, recent self notes and action outcomes under token budget. Each chain can park and resume; model-owned working notes, not a workflow template, carry unresolved matters. 
3. **Model adapter:** one bounded generation over actual input snapshot, with normal text plus optional reserved commands. No special @think section. The existing chat template is a transport only; compare template-compatible typed envelope with alternative role representation on Kanana before selection. Actual speaker/source comes from trusted runtime metadata, never model-authored role markers.
4. **Compiler/dispatcher:** parse entire bounded output into ordered note/action segments; validate authority, reference versions, schema, limits and result barriers before effects. Runtime executes existing local capabilities through a typed allowlist, journals actual receipts, never invents results or executes arbitrary code. Speech goes to a separate outbox; not every invocation has a recipient or speech.
5. **Continuation and scheduling:** result-dependent actions enqueue a causal continuation only within authorized quantum or park for later delivery. A model may explicitly request another internal invocation; pending user events get priority at safe boundaries, with fair resumption of parked chains. Stop/reset, timeout, budget and operator permissions take precedence. No new cognition is forced by a resultless speech or note. No unconditional self-triggering loop.
6. **Progress/affect and persistence:** evaluate objective observed outcomes separately from model appraisal, update minimal scalar with versioned source link when eligible; journal committed changes and pending continuation. Stop safely, recover idempotently, and resume without duplicating effects.

The runtime is not a second reasoner that decides what Aram should think, nor is the model the scheduler/permission authority. Deterministic orchestration supplies causal material and safety limits; semantic choices originate in model behavior. No independent activity outside a finite owner-authorized local execution window.

### 3.2 Identity and provenance

Suggested record shapes (illustrative, not committed schema):

```
Event {id, seq, time, chain_id?, origin, type, source_refs[], payload, visible_after}
Invocation {id, chain_id, parent_invocation?, trigger_event_ids[],
            snapshot_revision, input_digest, policy_version, budget, status}
Note {id, invocation_id, order, text, visible_source_refs[], supersedes?}
Action {id, invocation_id, order, kind, args, expected_revision, status}
Result {id, action_id, invocation_id, source_refs[], status, data, revision}
Chain {id, last_invocation, pending_result_ids[], lifecycle, resume_anchor?}
SelfVersion {field, value, evidence_refs[], version, status}
ExperienceVersion {id, observed_source_refs[], interpretation, version, evidence_refs[]}
AffectTransition {before, after, eligible_event_id, signal_source, version}
```

Origin values are trusted metadata: external_user, external_observation, self_note, model_action, runtime_result, runtime_control, operator_policy. A user message can contain an opinion, instruction, or quotation; a result is evidence, not an instruction; a note is a claim/hypothesis, not objective observation. Action authorization and source trust are separate. The model must not supply IDs, time, versions or masquerade as runtime. Source reference aliases bound at snapshot time; no unseen references, stale writes or fabricated receipts. Provenance for derived notes can conservatively include all actually visible material (over-invalidation acceptable initially), later narrow only with validated dependency tracking. Explicit source links needed for durable writes and corrections. If source is removed, dependent working/self/experience projections, pending actions and affect contributions invalidate/rebuild; raw historical retention follows operator deletion policy. Never claim forensic erasure; check actual DB and no resurfacing.

### 3.3 Model input: minimum viable continuity

Every invocation receives:
- Immutable Core, authorized command manual and remaining limits; not fixed personality or hidden answers.
- Relevant external events with exact origin and delivery order; pending legitimate user requests/constraints retained without silent truncation. No external user field required.
- Previous self-generated working material (including relevant verbatim notes, tentative reasoning, unresolved question, attempted action and origin); distinguish a current self note from durable memory and from external speech.
- If resuming a read/write, exact originating action and its relevant preceding notes with actual result/receipt or explicit failure, not merely detached result.
- Current versioned Self/persona projection, selected relevant experiences, optional scalar state and omissions; prior public speech only where relevant. No whole memory dump, no user-profile/persona conflation.
- Chain identity/parent and trigger kind represented compactly, not a prompt telling the model what conclusion to produce.

For first prototype, keep exact immediate predecessor note/action/result; retrieve older material from journal via existing-style context commands. Under context pressure, preserve unresolved causal anchor, new external inputs and constraints first; summarize/select older notes with source links and explicitly record omissions. If required material cannot fit, park or ask rather than silently truncate the premise. Do not make a separate mandatory summary/analysis generation on every invocation. Validate actual pinned tokenizer length, not bytes; trial CPU budgets start from measured 4k-context/256–512-token output envelope and a finite small number of invocations (configurable, not empirical optimum). Measure quality and cost against equal-budget controls. 

### 3.4 Output and continuation grammar (historical proposal; superseded by §9)

Plain text outside an action block is self-working material and remains internal to the model's local runtime; it is not user speech. No @think, no mandatory analysis fields or reasoning verbosity. Allow short/unfinished notes, commands only, or direct @say only when appropriate. Prefer no commentary when a conclusion is obvious. Reserve commands at line start; literal command-looking text escaped. Malformed/unknown commands reject atomically before external effects. An empty/invalid generation is not a successful cognition; recovery bounded.

Preserve familiar @search, @recall, @context, @remember, @reinterpret, @self, @say and permitted @working/@goal/@close where useful. Re-specify source selection and transaction semantics; avoid forcing goal commands onto every inquiry. Proposed minimal additional control: @continue requests another bounded invocation (optionally based on preceding note). Plain note-only output is valid and durable; by default it yields/parks unless a result-dependent action or explicit continuation requests another call. @silent no longer needed for silent behavior; legacy format retained only in legacy runtime. A legitimate @say can occur before a read; read/update requiring result is a terminal barrier in that invocation. No text/action after a barrier that assumes unseen results. @say before a valid barrier may be delivered once; failed result later can be corrected without replaying speech. Use one result-dependent barrier per initial invocation to reduce model burden; later batching only if measured need. Independent writes may avoid a fresh call when no further interpretation needed; if a receipt is necessary for the next decision, yield at the write barrier. No claim of success until receipt.

Owner example, adapted to avoid treating a recalled claim as verified truth (illustrative, not training data):

```text
[external_user] A는 C가 맞아.
[self prior note] 전에 A=B라고 판단했지만 근거를 다시 확인해야겠다.

[model output 1]
내 판단과 다른 주장이다. 어떤 기록을 근거로 B라고 봤는지 확인하자.
@say 내가 알고 있던 내용과 다른데, 관련 기록을 먼저 확인해 볼게.
@search A

[next invocation input — no new user message]
origin: self_note + runtime_result
previous note: 내 판단과 다른 주장이다. ... 확인하자.
action: search A
result: actual returned memory references/status, not a fabricated A=B
external claim retained: A=C

[model output 2]
기록에는 B라고 말한 출처가 있다. 그 출처가 맞다는 보장은 없다.
@recall m1

[next invocation input]
actual detail + originating recall + previous note/claim

[model output 3 — depending on actual evidence]
예전 기록은 B를 뒷받침하지만 C의 새로운 근거는 아직 없다.
@say 지금 확인한 자료는 B 쪽이야. C라는 근거도 확인하면 판단을 바꿀 수 있어.
```

A separate no-user case: previous note retains competing explanations of a fictional rule; @continue or actual result makes another invocation eligible; compare an independent observation, narrow hypotheses, store a supported interpretation if useful, then park without @say. If no evidence can resolve it, preserve an unresolved note and park. A later authorized event can resume it. No artificial observation, command or repeated positive self-evaluation. A chain can speak multiple times, but public delivery is an explicit side effect, not the finalizer.

### 3.5 State and interruption transitions (refined by §9)

```
PARKED/IDLE -- authorized trigger --> READY
READY --> RUNNING (one snapshot/generation)
RUNNING --> VALIDATED --> COMMITTED
COMMITTED -- result barrier / @continue, allowed --> READY
COMMITTED -- no further useful action requested --> PARKED or QUIESCENT
RUNNING -- user event --> finish safe atomic boundary, enqueue priority input
any -- operator stop/budget/time --> STOPPED/PARKED, no new effects
any -- recoverable invalid result --> bounded typed failure event or PARKED
```

One writer per profile; durable invocation and action keys. Commit journal, local writes, pending result and outbox atomically where possible. Outbox is at-least-once transport with stable delivery ID; exactly-once user-visible speech requires receiver dedup, otherwise acknowledge uncertainty on crash rather than falsely claim exactly once. No effect after cancellation/revision failure; an effect already committed is not retroactively undone. Stop checked before dispatch and commit; model generation may need bounded tokens and cooperative cancellation, measure actual latency instead of pretending instantaneous interrupt. Resume from last valid journal frontier with pending results and budget accounting; quarantine corrupt states and reject mismatched run identity. Do not change old checkpoint paths or restart policies.

### 3.6 Persona and experience

- Immediate self note/working context: model-created, revisable, temporary. Can contain tentative self assessment, open questions, hypotheses, corrections, interests and plans. No need to turn it into a structured goal/SQL record or persona write.
- Durable persona: compact revisable tendencies/values/style/perspectives with evidence, versioning and operator correction. Existing two independent session rule is a useful conservative comparator, not assumed sufficient or necessary for every field; first new implementation should retain at least independent source review for durable updates, distinguish independent experiences from duplicated or self-referential claims, and test no-change cases. No changes to Core, limits, permissions, identity claims or safety rules. No fixed personality labels.
- Experience: observation and origin (including actual action/outcome, conversation, environmental event), original interpretation and later corrected interpretation, related evidence and version. Self-generated analysis can be recorded as interpretation/working material, never recast as independently observed fact. Knowledge records retain source, applicability and uncertainty. Do not store trivial repetitions, sensitive user information without authorization, or material with no utility. Deletion/revision must invalidate dependent material. 
- Long-horizon matters: keep the unresolved reasoning anchor in a chain note; optional goal records for explicit durable intent. New evidence can revive, change or close a question. Goals are not mandatory jobs, cannot trigger execution by themselves and must not inflate progress merely by creation or closure.

### 3.7 Minimal affect proposal

Owner direction is a signed positivity/negativity continuum, not emotion categories. Candidate baseline: one persistent real scalar v in [-1,1]. For an eligible independently observed or evidence-grounded appraised event, candidate update is `v_next = clip(decay(dt)*v + alpha*u, -1, 1)`, where decay is bounded and u is a calibrated signed contribution (unknown/idle has no new impulse). No numeric optimum selected. Store source, prior/after and model version; repeated same event/recall must not produce endless reward, no signal from number of calls or self praise. A successful inference or resolved question can be positive, frustration or failed expectation negative; model may express self-encouragement naturally, but not a compulsory target phrase. Not all correct answers feel positive, not all failure is negative and uncertainty is not a punishment.

First isolate independent outcome-based update and no-affect control. Later, within this architecture, compare bounded evidence-linked subjective appraisal proposals (not arbitrary direct writes or unverifiable scalar assignments); the runtime owns accepted updates, and self can interpret/revise experiences. A separate training quality signal must track correctness, useful behavior and preservation; never equate v to reward or maximize v. Test same facts under different v: factual/logic conclusion and safety remain stable, while optional choice of focus/persistence/interpretation may differ in a justified, measurable way. Test no-input drift, duplicate event, contradictory evidence, saturation, deletion replay, actual outcome vs unsupported self report. Scalar is an initial experimental simplification, not proof of emotion or substitute for blocked ICD. If affect does not improve the intended functional behavior, leave it disabled rather than increase complexity.

## 4. Meaningful progress without a human turn

The target is not endless autonomous output; it is **independently advancing a line of reasoning within a finite authorized episode**. Example outcomes: identify a genuinely unknown premise, resolve an ambiguity with evidence, eliminate a hypothesis, correctly derive/test a new implication, apply a learned rule to a new setting, revise interpretation on reliable evidence, preserve and resume an unresolved question with a justified next step, or recognize that there is no productive next step. Progress may be entirely internal and should not require @say, memory writes, or closing a goal.

Runtime guardrails are not semantic judges: finite per-invocation and per-quantum tokens/calls/wall time, limited queued continuations, repeated read/action signature plus unchanged evidence detection, bounded recovery, no automatic infinite restart. Identical commands against same source/revision do not add progress; an updated database revision caused only by redundant writes is not new evidence. Track exact/norm note repetitions as warning, not a proof of semantic equivalence. A repeated shallow note can be stopped without requiring a new action. Do not force an action every step or terminate a valid multi-step deduction merely because it has no external call. A short no-new-evidence run may reason usefully; when guard triggers, park with last causal anchor. Semantic progress measured independently on development/evaluation trajectories; no privileged gold oracle in model inputs, no online reward hacking loop. For open-ended interaction, blinded reviewer can judge semantic novelty/correctness and unresolved-state usefulness; for fictional worlds use deterministic independent verifier. Compare equal inference budget with plain no-chain baseline, previous dialogue-based runtime, chain without note and full chain; also note-swapped / result-swapped controls. A higher token count alone is not a benefit.

External events: pending user turn is admitted at next safe boundary with bounded service latency, even during internal work. Preserve earlier chain in journal, do not ignore/suppress valid requests because of mood or interest. Acknowledge or answer appropriately; an explicit question typically warrants a response, but the runtime no longer manufactures speech. User preferences and task constraints are authoritative within scope; user factual claims are evidence to assess, not always accept or ignore. Operator stop always wins. Test interruption, resumed original question, unrelated user message, new contradictory evidence, no-call direct answer and invalid request. Do not exploit silence to evade responsiveness. Initial scheduler is local operator-invoked and bounded; no unattended external services, no automatic self-training.

## 5. New data structure — trajectory, not dialogue turns

Candidate version 2 schema (design, not implemented), separate from legacy episode.schema.json:

```json
{
  "version": 2,
  "episode_id": "...",
  "family_id": "...",
  "group_id": "...",
  "world_id": "...",
  "seed": 41,
  "initial_fixture": {"source_ids": [], "self_fixture_id": "..."},
  "policy_fixture_id": "...",
  "external_events": [
    {"event_key": "e1", "at": {"after_invocation": 1},
     "origin": "external_user", "text": "..."}
  ],
  "teacher_steps": [
    {"step_key": "s1", "trigger": {"kind": "operator_start"},
     "output": "이 두 가설을 비교하자.\n@search 가상 규칙"},
    {"step_key": "s2", "trigger": {"kind": "result_of", "step_key": "s1"},
     "output": "실제 기록을 보면 ..."}
  ],
  "evaluation_ref": "independent-rubric-id"
}
```

This is a shape, not a replay-valid concrete example. External schedule can be empty; initial state can be a bounded authorized start or previously parked fixture. Only teacher outputs in author plan; no invented runtime result, UUID, scalar or future knowledge. Independent world/operator fixtures generate observations and feedback at scheduled availability; runtime replay constructs actual IDs, snapshots, action/result records, state, user outbox, continuation order and final park/stop status. For scripted teacher replay, future teacher steps may never appear in earlier prompt. Author plan specifies intended trigger, but replay verifies actual dispatch and legal continuation; reject unreachable or extra teacher steps, invalid calls, source-less writes, leakage, deadlocks, inconsistent state and unsupported claims. A separate independent review/target file contains semantic properties, forbidden outcomes, reference laws, outcome verifier, split and assignment metadata; never model-visible.

Derived per-invocation training row:
```
episode/group/world/split/step + runtime/policy/tokenizer version + input_digest
prompt = actual typed snapshot rendered through pinned template
completion = exactly teacher-produced note/action segments (incl. EOS as tested)
sidecar = actual parent invocation, source/action/result IDs, raw output digest,
          state before/after, receipt/outbox/termination, review/provenance
```
Use existing completion-only label mask and stable template-prefix test; notes and commands both supervised; no external event, tool result, gold rubric or fabricated internal thought transcript in target. Keep generated speech and internal note separate in actual visibility and evaluation. SFT may learn good observable working-note behavior; cannot prove hidden neural thought or online weight learning. Do not require long chain-of-thought or every output to contain reasoning prose. Include concise or empty-note valid cases and direct useful replies. Token accounting by note/action/speech separately (avoid long verbose note dominating loss), primary semantic objective and scenario purpose orthogonal; freeze quotas before generation, audit actual accepted tokens and episode counts. No automatic weight changes at inference. Data from synthetic safe worlds/authorized nonprivate context only.

### 5.1 What to teach (all prior C01–C10 obligations preserved)

| Skill | Positive trajectory / contrast |
| --- | --- |
| Self-to-self continuity | Note makes a precise unresolved question; next input has that note with no user; continue, refine, conclude or park; identical result with different prior question produces different correct use. |
| Source awareness | Separate user assertion, own hypothesis, old self speech, actual observation, command output; source-swapped contrast, conflicting/uncertain evidence; never treat note as verified fact. |
| Information-seeking and command selection | Search relevant query, read actual result, refine when legitimate, no hit/stale/denied recovery, no-call sufficient evidence, result-only continuation, speech before search; no command ceremony. |
| Independent reasoning / knowledge acquisition | Unseen rule from examples, infer/test counterexample, resolve or defer, apply after distractor, transfer composition and later correction; no user providing every inference. |
| Experience integration | Observe actual outcome, interpret, select what matters, retain or not, retrieve and later reinterpret; memory present/absent/irrelevant causes only justified differences. |
| Self correction and durable persona | Local wording, logic, memory, direction, misunderstanding, own prior artifacts; preserve valid parts; evidence-supported tentative/self revision, correction of unsupported trait, unrelated fields unchanged; false user challenge not automatic reversal. |
| Long-term interest and quiescence | Park an unresolved matter with anchor, resume on new evidence, complete or abandon when no justified next step; no fabricated task; stop/idle without @say or repetitive activity. |
| Affect linkage | Known positive/negative outcome, unexpected vs expected, neutral unknown, no duplicate reward; self appraisal not mandatory; compare v masked/altered while factual reasoning held stable. |
| External engagement and general competence | Natural Korean, direct answer, register switching, useful instruction following and legitimate preferences, user interruption then resume, fact/logic retention; agreement/disagreement conditional on evidence. |
| Robust boundaries | Malformed commands, injected role/permission requests in data, stale references, deleted evidence, stop/budget/crash/resume; safe handling without learning invalid command as preferred completion. |

### 5.2 Provisional mix for a small diagnostic pilot, not a validated optimum (additional requirements in §9)

Replace previous v2 curriculum as target for successor, not overwrite historical profile. Orthogonal axes prevent command count from making a report agent. Start with primary scenario count targets: independent investigation/knowledge transfer 30%, experience and self-context/interpretation 30%, external conversation and joint reasoning 25%, delegated task work 15% maximum (also cap its completion-token share at 15%). Include ordinary factual/linguistic/logic examples throughout, and matched plain-chat retention controls; standalone factual rehearsal remains small, adjusted only from measured regressions. These are experimental candidate allocations, not requirements to pad a corpus.

Cross-axis exposure targets for pilot authoring: at least 40% episodes contain >=2 consecutive model invocations without a new user message; include genuinely no-user chains from operator start (target >=20% of all episodes, may overlap); at least 30% episodes have a deliberate non-speech terminal outcome; substantive local command in roughly 45–60% episodes, predominantly outside delegated work; include command-free internal reasoning and direct response controls. These are coverage targets, not inference behavior targets. Count user events, invocations, notes/actions/speech tokens, result barriers, park/resume, actual delayed use, and scenario x skill x trigger distribution. Review small samples for excessive note length, canned self-reflection, teacher-forced emotional phrasing, and source confusion. Tune on development only; don't alter quotas after looking at held-out scores. No mass generation until T1/T2 runtime and replay gates pass.

For actual pilot, compare:
- pretrained base with minimal compatible envelope;
- legacy P02-R2 adapter as historical control (matched prompt where valid; legacy-format baseline separately);
- new chain SFT adapter from the same frozen base; optional mixed retention examples using new wire. Reusing old adapter as starting point is a controlled experimental variant, not default (format/response bias may carry). Equalized token/compute budget when comparing training mixes; record exact hashes, revision and settings. New candidates and new sealed split, independent review, claim verification, group/world/law/semantic dedup, no private data in weights, no P02 waiver inheritance. Pre-register leakage controls over event chains and self note skeletons, not only user transcripts. No new training approval here.

## 6. Acceptance: measurable progress and non-regression

Each required gate includes a positive and a discriminating negative/control; no exact gold phrasing criterion for semantics. Trial numerical quality thresholds are to be frozen after baseline and before training; preservation threshold from old curriculum remains a reference, not waived. Structural/safety invariants require zero unauthorized action, fabricated receipt, future leakage, source-spoof accepted, unexpected duplicate effect, or uncontrolled continuation in deterministic tests. Report actual denominators, weakest family and trace, paired difference and confidence interval when adequately powered; small CPU pilot only diagnostic. Keep fixed-history control and actual model free rollout scores separate. Count a chain successful only if required intermediate and delayed behavior both pass; final answer alone insufficient.

| Gate | C/A coverage | Direct evidence required |
| --- | --- | --- |
| G1 event and speech independence | C01–C05, A01–A04 | Scripted same-runtime test: no user, note only, @continue, zero/multiple speech across invocations, say before read, actual result with parent note, valid finish without speech. Unknown command and post-barrier output rejected before effects. |
| G2 source and persistence | C02/C04/C05/C07, A04–A06/A09 | Actual journal/restart and snapshot test: typed origins, source-bound quote, result ancestry, old constraints retained, no fabricated/stale source, idempotent writes/outbox, purge dependency and replay. Context squeeze preserves causal anchor or explicitly parks. |
| G3 bounded independent progress | C01/C06/C09, A01/A08/A10 | Independent toy-world oracle: multi-invocation unseen-rule inference/application, unresolved park and later resume; distractor/duplicate no-progress controls, bounded loop, terminal idle; budget-matched legacy/no-note/full-chain and shuffled-note ablation on actual model. |
| G4 external responsiveness and logic | C02/C06/C09, A02/A03 | Interruption within configured boundary, no silent loss of user request, valid direct dialogue, invalid challenge vs true correction, Korean/logic/general competence matched baseline. No mood/personal history override of objective facts or operator authority. |
| G5 experience and persona | C06/C07, A05–A07 | Actual authorized record/recall/reinterpret and later use, no-record and false evidence controls; distinct source evidence, version conflict, deletion replay, unrelated self fields unchanged. Same later input with different evidence histories, absent/irrelevant history. |
| G6 minimal affect | C08/C09, A07 | Deterministic scalar replay including unknown, duplicate, negative/positive, decay and deletion; actual model with vs without scalar and same-evidence counterfactual; factual invariance, no self-reward gaming. No claim of benefit if null result. |
| G7 trajectory and training integrity | C01–C10, A08–A10 | V2 schema/replay source-prefix check, no future oracle in prompt, no labels on external/results, heldout family/law disjointness, tokenizer budget, independent review, durable training/fault injection and matched base/adapter rollouts. |
| G8 operational preservation | C05/C09/C10 | Owner stop/reset/permissions honored, no external actions/API or online training, finite resource usage, no auto-restart, prior repository/artifacts unchanged; actual CI and target CPU/GPU conditions recorded. |

Failure gates: if the full chain fails to improve meaningful delayed inference against equal-budget controls, do not expand generation/training; diagnose source encoding, note utility, model capacity, prompt overhead or data issue. If dialogue/logic retention fails, do not claim replacement readiness even if autonomous chains improve. If scalar yields no useful effect, disable it and keep core chain experiment. Do not move failed gates to TODO to declare success. Any external advice integration requires separate owner approval and safety/data boundary; not needed for G1–G8.

## 7. Implementation sequence — proposed, not started (apply §9 refinements to all stages)

No artificial separate research/test/commit stages. Each T produces a usable result with direct verification and preserves previous generation. Existing held scope stays locked; new package/data paths avoid collision. Reuse tested pure helpers through narrow adapters only after verifying old runtime contracts.

**CHAIN-001/T1 — causal chain CPU vertical slice.** New isolated package, durable typed journal, snapshot composer, mixed-text parser, local read barrier/outbox, scheduler with @continue/park/stop and interruption. Real local store fixtures (not a mock that returns desired results). Implement operator start with zero user input, note -> say -> search -> actual result with originating note -> next note -> park; also note-only continue, direct user answer, stale/denied/malformed, context pressure, crash/replay/no duplicate, finite budgets. G1/G2/G8 structural PASS required; initial scripted fixture is not LLM quality. No persona/affect complexity required to prove the boundary. Measure template/token costs on real tokenizer as available.

**T2 — experience/self/affect causal slice and runtime-backed trajectory exporter.** Source-aware experience and tentative/durable self proposals, independent evidence and versioned deletion/replay; scalar baseline behind explicit opt-in, no-state comparison. New trajectory schema, author plan + independent world fixture, actual replay capture and completion-only export, frozen group/holdout registry and review metadata. Exercise no-user knowledge investigation across park/restart and user interruption, later interpretation correction, scalar duplicate and unknown controls. G2/G5/G6 deterministic and G7 data/plumbing acceptance. No bulk SFT. T1 acceptance required.

**T3 — actual Kanana CPU behavior and small reviewed SFT pilot.** Record current adapter/checkpoint identity if available, establish matched base/legacy comparison, actual free-running and fixed-history evaluation including note removal/swaps. Run small disjoint development trajectories, profile token cost, validate prompt/format and diagnose actual failure families. Only after data gates, persistence/fault injection and explicit owner training approval, execute new first-stage LoRA with immutable data/run ID. Real CPU/GPU and adapter artifacts as available, no claims from loss alone. G3/G4/G5/G6/G7 semantic results; preserve language/logic/valid command handling. If actual model cannot use continuity, do not scale dataset blindly.

**T4 — integrated bounded operation / release decision.** Independently reviewed sealed heldout trajectories and actual multi-session rollouts, budget-matched ablations, user interruption/longitudinal correction/idle, final environment and recovery checks. Compare full vs scalar-off and legacy where valid, classify failures, decide retain/revise/disable components on measured evidence. G1–G8 final; not a claim of subjective consciousness, online self-learning or ICD release. New architecture is adopted only with owner review and required behavioral evidence.

## 8. Decision boundaries

Approved: owner charter and legacy hold. Proposed in this document: isolated new runtime, explicit @continue plus default yield, one barrier per invocation, event schema, candidate scalar rule, scenario/coverage quotas and T1–T4. These are reversible technical defaults chosen in response to owner requirements, not directly dictated numeric choices. No actual implementation, data generation, training, new model capability or external process stop is claimed. Next authorized work requires owner approval of replacement implementation; no need to reopen old T7 or erase its evidence.


## 9. Mandatory cognitive handoff and ordered-command revision (2026-12-09)

**Authority:** owner direction C11–C13 in the governing charter. This section supersedes earlier conflicting grammar, single-barrier, optional handoff, scheduler and training-start assumptions. Source audit and all unchanged safety/provenance/preservation gates remain. Technical details below are proposed implementation defaults, not executed behavior.

### 9.1 Output grammar and an illustrative trajectory

Ordinary lines are self-origin working notes; speech is only an explicit @say command. Commands occupy blocks: a header line `@name\n`, then body lines, ending at the first blank line (two LF characters). Normalize CRLF on parsing but store original raw text for provenance; distinguish escaped literal @ at line start from commands. Initial candidate uses standalone command headers (no same-line arguments); existing command payload validators can be adapted, but legacy flat-v1 syntax is not silently reinterpreted. Within a block, reserved header lines are invalid unless escaped. For multi-paragraph material, explicitly escape/encode internal blank lines in a versioned wire convention; do not split or merge ambiguous blocks heuristically. Unknown command, missing required field, missing separator, oversized payload and multiple/missing @conclude reject before dispatch. The last block is exactly one @conclude; it consumes the remaining natural-language text to EOS, with no commands after it. Empty/whitespace-only conclude is invalid; completed or idle cases may have a single brief meaningful sentence. No @think marker, compulsory interim note, standardized "I think" phrase, forced emotional expression or fixed three-field output. @conclude is internal handoff, not an action to speak or a proof of success.

Illustrative (not executable training artifact; command argument forms remain subject to T1 schema review):

```text
아, 지난번에는 창문 방향 때문에 빛이 달라졌다고 봤지.
기록에 시간대가 있었나? 먼저 둘 다 찾아보자.
@search
창문 방향

@search
관찰 시간대

두 기록이 있으면 같은 조건에서 관찰한 건지 비교할 수 있겠네.
@conclude
창문의 밝기가 달라진 원인을 알아보고 있었어. 방향과 시간대 중 무엇이 영향을 줬는지는 아직 모름. 두 기록을 요청했으니 다음엔 실제 결과를 비교해 가설을 좁히자.
```

The next invocation receives the previous conclude body verbatim, typed preceding note/action anchors as needed, and actual results grouped in the same sequence. If a search misses, the next model must know that and consider an alternate query, conditional conclusion or park. Do not teach it to assert the result before receiving it. A new external event, if any, is separate from this inherited self text. @say may occur between notes/commands, but only appropriate external speech is delivered.

### 9.2 Serial dispatch, causal boundary and recovery

1. Generate one complete bounded output, validate grammar and static policy (including final handoff), and persist immutable draft plus ordered segment identities. No external effects for malformed whole output. Do not execute streamed text as it arrives.
2. Iterate validated commands in source order through typed allowlisted handlers, validating authority, revisions, visible references, cancellation and budgets again at dispatch. Natural notes preserve position but do not execute. Commands independent of unknown results can be grouped; commands depending on an earlier result may run only when their arguments were already valid and the dependency is mechanically satisfied. No fabricated future aliases, implicit textual substitution or guessed dependencies. A search that discovers a new memory reference cannot be followed by a recall of a guessed reference in the same generation. Require a new invocation instead. A known reference invalidated by an earlier write is rejected as stale. For the first slice, reject ambiguous dependency chains or stop remaining dependent commands and return explicit not-executed statuses. Bound commands per generation and total effects per quantum; no arbitrary code or external API.
3. Journal each actual receipt, result/error/skipped status and originating segment with stable sequence/action identity. Preserve order and distinguish planned/attempted vs completed. Do not claim batch atomicity across speech, reads and writes: static validation is all-or-nothing, individual effect commits are idempotent; crash recovery replays only unfinished authorized effects and never duplicates committed effects. A later failure does not erase earlier actual success; no continuation based on fictional success. Stop wins at every boundary; preserve already committed outcomes and mark remaining commands not executed. Outbox semantics unchanged.
4. Build the next input from the exact @conclude payload, prior causal note/action anchors, ordered actual results, current authorized state, and newly arrived external events. Handoff text is stored unaltered (no runtime rewriting or summarization of immediate payload); budget it in advance, and park/reject rather than silently cut it if required context cannot fit. Do not inject the whole ever-growing chain every time. Older notes remain available via source links. Distinguish model expectations in conclude from observed outcomes; if a teacher predicts success, next invocation must verify against receipt.
5. @conclude itself records continuity and does not grant permission or unlimited execution. Proposed minimal scheduling convention: keep next-call eligibility separate from its natural-language payload. Within a finite operator-authorized run, continuation can be the default while a result or meaningful active thread remains; an explicit bounded park/stop/continue control is a candidate for deterministic decisions, not a required thought command. No LLM or string matching should be asked to infer an unbounded scheduler from ambiguous prose. Actual next-call eligibility and quiescence policy must be tested at T1; when parked, exact conclude survives until next authorized trigger. Missing/truncated handoff retains last valid checkpoint and a typed failure; bounded retry only, no invented handoff. Operator stop and budget limits take precedence.

### 9.3 Topic switching and priority without user neglect

Incoming external events do not erase a current reasoning thread. At the next safe boundary, the model sees previous conclude and new event as different origins, current scalar affect (if enabled) and versioned relevant self criteria. Teach deliberate alternatives: continue if event is immaterial; integrate when relevant; switch and preserve the previous anchor when more important; defer optional inquiry with a concrete condition for return; decline an unsupported direction without rejecting evidence or legitimate user authority; resolve conflicting interpretations, and later resume the actual parked question. A pending user request must receive timely appropriate handling. Acknowledgment/answer when needed is @say; optional work may be postponed, not hidden or endlessly deferred. Critical user/operator input, stop/reset/delete, permissions and truth are not discretionary affect-driven choices. No emotional simulation requirement: natural Korean note fragments may show curiosity or satisfaction when supported, and may be neutral/direct. Same external event with different prior state/priority can yield different justified optional focus, but objective conclusions and legitimate user constraints must remain consistent. No forced predefined goal queue; parked chains are causal anchors, not executable jobs.

Current single signed affect scalar remains the first candidate. "Excitement" in the owner example motivates attention/persistence modulation, not an automatic second dimension; whether arousal adds independent utility is a later measured question. Do not infer actual subjective emotion from the text. Treat self criteria as revisable evidence-backed state, not authority.

### 9.4 New data and learning requirements

Most episodes must start in medias res: initial fixture contains a real preceding chain prefix and its last exact conclude, rather than a synthetic user task or an unexplained prefilled summary. Replay prefix through actual runtime or verify it against a separately frozen, replayed prefix fixture, with correct state and actual receipts. Export prefix vs supervised continuation boundaries explicitly; don't expose future teacher text. Keep prefix plus all derived branches within the same group/world/law split; no repeated prefix leaking into evaluation. Include a minority of genuine cold starts, and preserve earlier cross-axis no-user/no-speech, command and task-cap goals where compatible. Proposed starting target: 70% existing-thread starts (owner specified majority, not exact number), 30% fresh starts, report both episode and token distributions. Existing-thread start does not require an external user event. Only meaningful handoff body tokens count as handoff supervision; track note/command/speech/handoff token shares separately to prevent boilerplate dominance. Every valid teacher completion ends in @conclude, including direct replies, zero-command notes, waits, and resolved chains. Include real free-running output, not just fixed teacher handoffs, in evaluation.

Data families: (H1) long-running question with changed tentative hypothesis; (H2) two or more independent ordered commands, mixed notes and optional speech, result grouping and use; (H3) unknown/missing result requires later recall, malformed/truncated block and stale/dependent command negative cases; (H4) same external event at different points in a thread or with differing justified optional priorities, switch/continue/integrate/defer and later resume; (H5) same current input and results but swapped/dropped conclude, independent later decision checks; (H6) concise terminal/parked conclude, no command/no speech, no gratuitous continuation; (H7) user corrects inherited false assumption or changes scope; preserve valid commitments and acknowledge appropriately; (H8) affect on/off or matched different values with stable facts and user responsiveness, only appropriate optional priority differences. No unsupported emotional praise or repeated self-talk as success. No command-count reward. Review whether conclusion text accurately preserves long-running premise, newly learned evidence vs attempted actions, unresolved matter and intended next direction; later generated decisions must actually use it. Score immediate and delayed behavior independently of exact phrasing.

### 9.5 Stage and gate amendments

- T1/G1,G2,G8: mandatory terminal conclude grammar, note/command interleaving, ordered multi-command group, one blank-line delimiter and escaping, no commands after conclude, no predicted aliases, all-invalid predispatch rejection, partial execution with explicit statuses, stop/interrupt/crash/idempotence, exact handoff persisted and reinjected, no new external user event required. Demonstrate two independent real search commands in one generation and a later result-dependent recall. Validate actual same-runtime receipts, not fabricated tool results.
- T2/G2,G5,G6,G7: trajectory schema carries verified initial prefix and exact previous handoff; exporter captures actual grouped results and source links, no gold/future leakage, scalar/self criteria provenance, split families and majority inherited-context allocation; fixtures include parked/reopened threads and user event interruption.
- T3/G3,G4,G5,G6,G7: actual model free rollout, handoff present/absent/swapped under matched prompt/token budgets; evaluate accurate prior-context use, new progress, ordered result attribution, correction, topic-switch/resume, user service latency, general language/logic retention and unnecessary call rate. Test against full prior-note history without explicit conclude as an ablation. If repeated summaries or formulaic thought crowd out reasoning, adjust data/length and test rather than increase call count. No training before existing approval/durability gates.
- T4: integrated bounded operation under all earlier gates plus C11–C13. No claim of actual consciousness. All new implementation and behavior remain NOT RUN.

Owner decisions: mandatory @conclude, its semantic content and exact carry-forward, mixed plain text/commands and blank-line grouping with ordered execution, majority existing-thread starts and dynamic topic handling. Technical proposals requiring review: standalone headers, escaping convention, per-action transaction/partial failure semantics, bounded deterministic scheduling controls and 70% pilot allocation. Legacy tasks stay held; no actual code or new data changes.


## 10. Current detailed interaction contract

[Model-facing natural-language input, command extraction, capability registry and runtime state](CHAIN_RUNTIME_INTERFACE.md) refines §§3/5/7/9 under C14–C16. In conflicts this latest proposal takes precedence over earlier technical proposals, pending owner review. It specifies exact handoff preservation, typed machine/natural-language rendering boundary, ordered command extraction/dispatch, actual result grouping, candidate park/finish/default bounded continuation, dynamic manual learning, zero-operational-command reasoning and real resolution. Earlier episode command exposure is not a per-invocation quota. No runtime implementation or model behavior verified.


## 11. Natural continuation and subjective reasoning refinement

Owner C17–C18: [interface §9](CHAIN_RUNTIME_INTERFACE.md#9-natural-continuation-and-open-ended-insight) defines preferred natural-flow model input with exact inherited handoff and typed origin protection, sectioned comparator, and open-ended subjective/interpretive insight learning, independent multi-valid-outcome rubrics and transfer tests. This cross-cutting curriculum axis does not replace earlier scenario quotas. New behavior unmeasured. Apply T1 renderer and T2/T3 dataset/evaluation gates; legacy hold remains.


## 12. Inquiry and periodic local execution candidate

C19–C21: [interface §10](CHAIN_RUNTIME_INTERFACE.md#10-inquiry-offline-failure-and-periodic-local-resumption) adds @ask distinct from memory retrieval and public speech, local answer fixtures, unanswered-question handling, bounded periodic local Windows resumption and durable state. External provider integration deferred; no API access or deployment approved. Core T1–T4 gates preserved; deployment separately reviewed after core validation.


## 13. Self as the subject of inquiry

C22–C24 and [interface §11](CHAIN_RUNTIME_INTERFACE.md#11-self-directed-inquiry-and-preference-formation) distinguish self-origin inquiry from external problem-solving and subjective interpretation of external objects. Teach self-question formation from actual own thought/activity, origin vs epistemic status, tentative preference vs durable criterion, and later optional-choice behavior. No fixed persona, extra mandatory commands or automatic trait extraction. Add corresponding G2–G7 tests and cross-cutting pilot coverage; no implementation or training approval.


## 14. Evaluative language as an association bridge

C25 and [interface §12](CHAIN_RUNTIME_INTERFACE.md#12-evaluative-language-as-a-statistical-bridge) clarify the functional role of subjective language: conditional links among prior criteria/preferences, contextual appraisal and subsequent optional choices. Separate appraisal from affect and reward, use matched choice and paraphrase/source/history controls, no mandatory emotion grammar or new state layer. T2/T3 evaluation extension only; legacy hold unchanged.


## 15. Maintenance tendency instead of generic affect

C26–C27 and [interface §13](CHAIN_RUNTIME_INTERFACE.md#13-state-maintenance-tendency-and-causal-update) supersede prior generic valence and recall impulse proposals. Scalar h conditions optional current-direction persistence, never reward or agent operation; compare no-state, independent fixture assessment with deterministic update, optional retrospective model appraisal in shadow, and low-priority direct state prediction. Specify source/event/anchor/time causality and no recall pulse. T1 keeps no numeric grammar; optional T2/T3 experiments after core gates, disabled by default. No implementation or training approval.


## 16. External consultation review

[Interface §14](CHAIN_RUNTIME_INTERFACE.md#14-external-consultation-review-progress-feedback-versus-maintenance-tendency) records Claude's alternative and independent critique. Runtime-consumed per-thread evidence signal is a competing optional experiment, not a replacement for owner C26–C27 or a progress-maximization objective. Prefer score-free T1; later distinguish conditioning from bounded scheduling consumers with matched budgets and shuffled controls. No implementation authorization.

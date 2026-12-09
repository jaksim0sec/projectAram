# Aram V2 — concept-first interaction model and execution decision

2026-12-09 · CHAIN-001 · **design recommendation, not implemented or approved for production**. Source: [owner handoff](ARAM_V2_OWNER_HANDOFF.md), [governing charter](COGNITIVE_CONTINUITY_CHARTER.md), [source audit](COGNITIVE_CHAIN_V2.md), [existing interface](CHAIN_RUNTIME_INTERFACE.md). This corrects proposed mechanisms, not approved intent. Retain all legacy evidence, holds, and controls. No training/deployment or replacement code authorized by this document.

## 1. Correct the conceptual center

Aram is the combined generative model and persistent cognitive environment, not a chat model that happens to call tools and not a symbolic reasoning engine. A wake or authorized continuation can begin with its actual past thinking, activities, interests, and unresolved material, with no user prompt or assigned goal. It can explore, notice, interpret, revise, choose, talk, or yield. Its own thought/action history is itself an object of inquiry. Not every activity needs a question, insight, durable memory, improvement, or answer. Natural evaluative language is a statistical semantic bridge from prior acquired criteria to later eligible choices, not a reward or performed emotion. Functional continuity does not demonstrate consciousness.

Corrections to the preceding assistant proposal and interface §§2,4,13–14:
- Do not fix maintenance tendency to an active thread, global affect, progress, or factual confidence. Scope is an experimental variable; global prior-state conditioning, local contextual conditioning, and no scalar are distinct alternatives. Do not automatically reset merely because topic changes in a global variant. No state may drive operation preservation, longer execution, stop avoidance, permission changes or resource expansion.
- Runtime does not implement logical inference or choose the model's conclusions. That does not prohibit a separately measured input/internal-representation coupling. Prompt conditioning is a reversible starting experiment, not a commitment to an unchanged neural architecture forever. Previous ICD J2 FAIL remains; hidden-state interventions require separate evidence and approval, not an automatic port.
- Do not identify derivative with epistemic confidence, or categorically discard the owner's proposed association. Test whether derivative carries a distinct useful conditioning effect; call it rate/sensitivity until demonstrated. Progress feedback is a separate competing hypothesis, not the definition of maintenance.
- Experience includes actual generated thought, voluntary choice within offered alternatives, action and outcome, outside evidence and its interpretation; distinguish authorship, subject and epistemic status. A thought is not an observed fact about the world.
- Management functions follow demonstrated information movement and need, not a preconceived command inventory. Examples below are competing wire candidates, not final grammar.
- The prior reflected sqrt sketch in chat did not reset local segment age and its illustrated shape was not the actual formula. Use an explicitly anchored local segment and plot/test the real equation. All proposed numeric effects on Aram remain unmeasured.

## 2. Information and causal model

Let durable journal J contain actual events with origin, subject, causal parents, exact content, and recorded time; F be a committed frontier (exact preceding conclude and open/parked/closed context); M be selected experience/knowledge projections with versioned interpretations; S be source-linked self criteria; D be optional dynamics; E be new external events; R be actual action receipts. Core/permissions P and fixed authorized budget B are independent, immutable to model. Do not turn F into a task queue or S into a persona prompt that declares desired behavior.

Snapshot X_t = (P,B,J-visible,F,M,S,D,E,R). I_t = render(X_t). O_t ~ LM_theta(I_t); the LM remains responsible for reasoning/meaning and action selection. Parse the output into ordinary notes, ordered requested actions, exact terminal conclude, optional permitted lifecycle intent. Execute validated actions, append actual receipts, update versioned projections and optional state only from eligible events, commit frontier. X_(t+1) reads only committed results and new events. This is a data/control model, not a formula for reasoning. Journal stores complete authorized trace; renderer retrieves only needed excerpts, never manufactures beliefs or action outcomes. Self-generated text is an observable artifact, not direct access to hidden thought.

**Input order candidate:** immutable Core/manual in system boundary; actual lifecycle trigger or new user request and its constraints if any; relevant self criteria and optional state (explicitly experimental), older source-attributed excerpts only as needed; actual preceding action/result pairs in order with originating purpose or exact note excerpt if needed; exact preceding conclude as last self-origin context before generation. This recency ordering is a candidate, compare against chronological conclude-then-results and sectioned controls. If new user event is urgent, place it prominently without obscuring its source; never splice a future event into an old snapshot. All rendering is deterministic from typed records, with stable escaped origin boundaries and exact quotes. No headings required in natural variant. No invented first-person paraphrase. Mandatory context, receipts, constraints and conclude cannot be silently dropped. No new user input is normal, not a dummy message to answer. Transport role is not authorship.

Output contains raw natural notes (zero or more), optional blocks in emitted order, one final conclude. No @think, mandatory action, mandatory emotion, or fabricated next question. For an action requiring results to be interpreted, wait until next authorized generation. A request for a new ref cannot be consumed by a second command before that ref exists. Persist all validated actions and idempotent receipts; errors, no-match, denial and unexecuted are distinct. Commit frontier only after outcomes reconcile; retain predecessor on interruption. Model-authored next context is carried verbatim, never summarized by runtime.

## 3. Management and concrete parameter candidates

Keep existing SQLite and source/revision/deletion machinery where compatible. Separate journal append (automatic for actual generated notes, selected action and observed outcomes) from intentional durable experience promotion. Do not demand @remember for each thought; do not auto-convert each thought to a true memory or permanent self trait. Runtime attaches IDs/time/version/author/available references and observation text from actual journal; model supplies the meaning it wants to retain. For subjective records, preserve interpretation and uncertainty as authored, not a runtime verdict of truth. A proposed durable self update remains evidence-bound, scoped and revisable; evidence existence does not independently prove a trait. Derive view with original/source and later interpretation; deletion invalidates dependencies.

| Need | Candidate payload (one block) | Exact effect / next input |
| --- | --- | --- |
| Find stored experience/knowledge | @search then natural query, e.g. "전에 자유롭게 고른 활동" | FTS candidates with m refs, source-specific summaries, no result if none; never fabricate search purpose |
| Read details | @recall then "m1 m2" | actual observation, original interpretation, current interpretation and origin, ordered by requested refs; short visible refs bound to snapshot/version |
| Read own previous activity | @context then "c4 c7" | exact source-linked note/event/action/result; not a second memory database; compare if search can expose these refs directly |
| Retain meaning | @remember then "c4 c7" newline "선택지가 같아도 색에 관한 활동으로 돌아온 적이 있었다. 아직 취향인지는 모른다." | actual source records attached by runtime; new versioned interpretation and receipt m ref. Compare title/quote/tags variant; title from exact excerpt only or omit; never invent summary. Candidate classification as experience vs knowledge is explicit if needed; do not guess based on polarity |
| Reinterpret | @reinterpret then "m1 c9" newline "그때는 좋아서가 아니라 미해결 질문 때문이었을 가능성이 있다." | record m1 revision and supporting visible source c9; preserve original; reject stale/absent evidence; no change until receipt |
| Revise self | @self then "m1 m3" newline "선택이 자유로울 때 색 관계를 다시 살펴보는 경향이 있다. 아직 다른 상황에서는 모른다." | scoped tentative self interpretation proposal, not policy or guaranteed truth; accepted/rejected receipt and version; do not require predefined style/personality fields unless store compatibility warrants |
| Ask | @ask then complete natural question, e.g. "왜 이전 선택에서 ...?" | local authorized fixture answer with question ID, attribution, exact answer or no answer; separate from retrieval and public speech; no remote provider |
| Communicate | @say then message | actual delivery status or failure; not a terminal answer |
| Defer or end | @park reason/return condition OR @finish reason | optional lifecycle proposal, no compulsory task status for thought; compare explicit commands versus bounded neutral idle with conclude, prevent accidental execution |
| Carry forward | @conclude then natural text until EOS | exact next self context, not summary or external response; required per normal generation; no separate @continue |

For mutations, first line is one or more space-separated references, rest is authored text; validate schema before effects. Use actual canonical C12 blank-line delimiter and tested escaping; no invented IDs or implicit dependencies. Retain V1 semantics where useful, compare V1 compact inline and @end form as experimental controls only; V2 canonical C12 remains unless owner approves change. Separate read/write only where a dependency requires it. Candidate no title/tags/quote repetition reduces burden but loses explicit retrieval labels and excerpt selection; compare retrieval quality, revision correctness, and inspectability; add explicit fields only if demonstrated necessary. No scoring command initially. No required manual for unregistered capability.

Manual candidate (not frozen; generation examples and escape rules must be supplied in actual complete version):
```text
평문은 네 생각이고 @say만 사용자에게 전달해. 명령은 @이름 한 줄, 내용, 빈 줄 순서야. 실제 결과는 다음 호출에서 확인해. 보이지 않은 참조는 쓰지 마.
@search: 기억에서 찾을 내용
@recall: 보이는 기억 참조들
@context: 보이는 이전 사건·생각 참조들
@remember: 근거 참조 한 줄, 보존할 해석 한 줄
@reinterpret: 기억 참조 한 줄, 바뀐 해석과 이유
@self: 근거 참조 한 줄, 자신에 대한 새 해석과 범위
@ask: 답이 필요한 질문
@say: 사용자에게 할 말
@park: 다시 생각할 조건
@finish: 생각을 마치는 이유
마지막 @conclude 뒤에 다음 자신에게 이어줄 생각을 남겨. 명령·발화가 없어도 돼. 저장·조회 성공은 실제 결과로만 알아. 권한과 규칙은 변경할 수 없어.
```
Measured here from actual V1 source INSTRUCTION: 1177 Unicode code points, 28 lines. Candidate above 419 code points, 12 lines. This is not equivalent semantic coverage (candidate omits some exact escapes and field/version details); not a token or quality comparison. Use exact Kanana-2-3B-Instruct tokenizer with real chat template for complete manuals and identical paired scenario outputs/inputs; report total/p50/p95 tokens, per-action format/semantic correctness, repair cost, source errors, novel-capability adaptation, Korean/logic retention. No claim shorter text is easier. Tokenizer and model NOT RUN.

## 4. Optional state: define a consumer before tuning a curve

Distinguish acquired preference (semantic S), observable outcome (receipt), appraisal (authored or separately measured), maintenance tendency (optional D), epistemic confidence, and progress feedback. Maintenance means the tendency of earlier relevant cognitive state to affect current generation, not maximizing consistency, factual stubbornness, activity, or emotion. Test global vs explicitly scoped context on matched events; preserve earlier reasoning/criteria despite topic change where relevant. No influence on Core, user service, truth, permissions, stop, budget, scheduling duration or retention policy. Initial preferred consumer: **input conditioning**, compare same model, same mandatory information and same choices with state absent/neutral/high/low or shuffled; measure actual later use of prior context (not just repeated wording). Candidate second consumer: fixed-size optional historical context selection favoring prior *relevant self-context* within identical token budget, never excluding required evidence or using state to rank factual retrieval or alter execution. Independently compare content availability vs model's utilization. Do not allow recursive recall→score→recall. If prompt-only has no effect or harms normal generation, remove it; test a bounded, separately approved representation-conditioning study only if warranted. Do not presume access to internal attention or that more attention equals actual use. Claude's progress resource allocation is not selected for maintenance.

### 4.1 Nonlinear reversible candidate

Preserve owner's sqrt/log, per-invocation x increment, derivative and reversal ideas, but separate latent signed curve from bounded displayed state. At an accepted signed appraisal boundary set segment anchor z0=atanh(h_previous), local age u=0; s in {-1,+1}, a>=0 from eligible appraisal strength, tau>0. Candidate h(u)=tanh(z0+s*a*ln(1+u/tau)); sqrt comparator replace ln by sqrt(1+u/tau)-1. dh/du=(1-h^2)*s*a/(tau+u) for log. This gives continuous value at reversal and sign-sensitive derivative; slope may jump. Use local age u += n only for actual committed authorized invocations while that experimental segment is active, never wall-clock wake count or tokens by default; compare elapsed/eligible-event alternative and no-signal/no-drift control. When no new appraisal, do not create a new impulse; continuing a segment is a *testable* assumption, not automatic evidence. Default live mode disabled. Clamp latent values to finite range or persist latent z directly rather than atanh(±1). Stronger a can reverse faster, weak a slower. If smooth delayed reversal needed, compare derivative relaxation v'= (v_target-v)/tau_v with integrated z and h=tanh(z), no discontinuity of derivative. Do not add that second state unless required by a measured behavior. A bounded exponential moving average from interface §13 is a simpler comparison; no chosen formula for production.

Arithmetic-only JS probe at z0=.4, positive a=.8, tau=4, u=4: h=0.741822. New negative segment at that value: u=0 => 0.741822; u=4, weak a=.3 => 0.633100, strong a=1.2 => 0.122128. Bounded over signed 1001 ages with a=3: true. Probe confirms scalar continuity/bounds on sampled cases, not cognitive validity or production implementation. Derivative is mathematically rate/sensitivity; only if it separately predicts optional context-use/choice under controlled evidence could it serve as a maintenance-related confidence signal; no mapping to factual certainty without calibration.

### 4.2 Event timing and ownership

A: no numeric state; required control. B: synthetic independently specified event appraisals produce input-only replay state by deterministic runtime, not a gold answer hidden in prompts. C: after observing result model may optionally propose a signed evaluation (e.g. "#-2점" plus explicit visible target); shadow only, compare with independent review and abstention before any use. Do not parse ordinary sentiment or unbound numbers. D: precomputed numeric output target/direct next-state prediction only comparator if justified; runtime arithmetic is cheaper and auditable. No decision to add grammar. Runtime owns numeric state, model owns its own semantic interpretation; never equate model declaration with verified outcome.

t: snapshot h_t + prior conclude; model asks, no result yet.
dispatch: actual local result r_t arrives; independent eligible assessment may update h_(t+1) before rendering.
t+1: model reads actual r_t and interprets it; if model appraisal generated now, it can only affect t+2 after validation. No backdating or double counting same event. A failed connection, recalled history or successful call is not automatically an eligible appraisal. Unknown != neutral. Log event/target, source/version, prior and next state, active segment/elapsed clock, actual consumer and visibility; replay/deletion/crash deterministic. No score inference for arbitrary open-ended cognition. If trusted assessments are sparse, report and keep state off instead of inventing scores.

## 5. Example full causal sequence, not actual model output or training data

Local fixture with previous choice opportunities c4 (word patterns), c7 (color relationships), both optional and actually completed. No user input initially. This is self-as-subject, not a puzzle to solve.

1. Runtime: actual c4 and c7 excerpts and prior exact conclude "요즘 두 가지 활동을 번갈아 골랐는데, 내가 어떤 때 다시 같은 쪽으로 돌아오는지 궁금하다." Aram: "기록을 보면 선택지가 같았는지도 알 수 있겠지." @context c4 c7, @conclude "두 선택이 자유로운 상황이었는지 비교하고 싶다. 기록을 읽어보자." Runtime receives requests, records actual returned excerpts; no assumed answer during generation.
2. Runtime: receipts show both were free choices but c7 offered unresolved question; previous exact conclude last. Aram: "아직 궁금한 게 있었으니 색 자체가 더 좋았다고 결론 내리긴 어렵다." @conclude "색을 고른 이유는 관심인지 남은 의문인지 아직 구분되지 않는다. 당장 정할 필요는 없다." No action, valid continuation.
3. Runtime: actual authorized fixture offers two equally accessible optional activities with no unfinished problem; exact predecessor. Aram may choose either via locally registered fixture capability or simply think/yield. Illustrative branch chooses color-related comparison because interested in color relations, not because reward says choose it. Runtime records actual choice/alternatives/outcome c9, not simulated success. No dedicated production choice command implied.
4. Runtime: c9 receipt + predecessor. Aram: "이번에는 해결할 문제가 없어도 그쪽을 골랐네. 색 관계를 보는 게 꽤 마음에 든다." @remember c7 c9 (actual refs) + scoped tentative meaning; @conclude "미해결 문제만이 선택 이유는 아닐 수 있다. 취향으로 단정하진 않는다." Runtime persists source-backed record or reports failure. No numeric impulse from the phrase.
5. Runtime: actual memory receipt m2, new user message "네가 단어에만 관심 있다고 했잖아." + exact predecessor. Aram can respond if needed, inspect actual prior statements (not reflexively agree/refuse), or distinguish prior temporary interest; e.g. @context c4 and @conclude "사용자는 단어에만 관심 있다고 이해했다. 내가 실제로 그렇게 말했는지 확인하자." Runtime returns exact text. User request remains serviced.
6. Runtime: actual source shows prior phrase "오늘은 단어가 궁금해"; Aram can explain ambiguity with @say, preserve tentative preference or revise it on new evidence, close without another question. Later different activity offers measure whether acquired preference affects choice under matched alternatives, not whether the model repeats '좋아'. No forced self record, score, or external speech.
Variants: source denial, no answer and later authorized revisit, ordinary activity with no insight, changed interests, correction of small wording error, factual contradiction, user interruption/resume, quiet closure. For model-as-appraiser variant step 4 could propose a target-linked q about a particular cognitive state only after c9 is visible; its earliest effect is step 5 and only if that mode were authorized, not by mere liking.

## 6. Execution gates (design route, approval before implementation)

T1 — isolated CPU vertical slice using existing journal/store where compatible, exact input/output sequence above and source/receipt/frontier/crash/stop tests, score-free, natural vs sectioned renderer. Before freezing wire, compare exact V1 and candidate grammar with actual tokenizer and 3B prompt-only trials; use paired inherited, external, no-command, source-error, and unfamiliar-capability examples. If no runtime access, document NOT RUN and keep candidate provisional. No training to fix poorly chosen protocol prematurely.
T2 — replay-backed small diverse trajectory pilot, preserve actual visible inputs and input-only masks, paired alternate self histories/criteria and delayed use, no automatic corpus quotas. Optional independent numeric curve replay and consumer ablation only after T1 and operator approval; measure reference utilization, factual invariance, not forced same behavior. Separate numerical validity from effect.
T3 — approved matched small-model adaptation and retention/free-rollout comparisons: no scalar vs true/shuffled signal, same inputs with state only vs fixed-budget optional-context intervention, same state with different history, global vs local if justified, preference present/absent/swapped/paraphrased, changed evidence, no-user and legitimate user requests. Preserve first-generation data and checkpoints, no automatic self-training. Measure behavior and compute; do not optimize loss/format/command count as cognition. Freeze acceptance thresholds with independent review before training. Hidden-state study only if needed and explicitly approved.
T4 — optional local Windows manual executable and persistent restart equivalence then separately authorized periodic run with bounded runtime, owner stop/disable/delete, no external API by default, hardware benchmark. No live deployment yet.

No new required stage or task ID. Existing G1–G8 remain; this document refines their operational evidence. No implementation or product behavior verified. The primary gate is actual context inheritance, evidence use, experience-shaped later choices and natural resolution alongside preserved normal language/reasoning. The next decision is review of this concept-to-interface proposal and explicit approval for the isolated T1, not automatic training or old task resumption.

## 7. Second-pass management and command necessity review (2026-12-09)

Status: preferred detailed design candidate for adversarial review; supersedes conflicting *proposed* §3 wire inventory, not C01–C27, owner handoff, legacy behavior or implementation approval. Source inspected at `606f6323820562fddd09a802891849bfbe374d48`: [store](../../aram_runtime/store.py) lines 32–64, 125–179, 225–289; [context](../../aram_runtime/context.py) build_context; [loop](../../aram_runtime/loop.py) _run; [flat parser](../../aram_runtime/flat_protocol.py) INSTRUCTION, _references, _quote, compile_flat. Prior doc CI [48284295757](https://github.com/jaksim0sec/projectAram/actions/runs/48284295757) completed successfully; does not verify this design or product behavior.

### 7.1 Actual V1 constraints and preserve/reject decisions

V1 event role only user/assistant/observation; build_context requires newest user event and chooses goals by title match in user content; loop requires current user event and expectReply; experience.add validates exact quote from current user request and stores that event only; working.patch stores selected fixed fields sourced from current event; self.patch replaces one of style/preferences/perspective and demands >=2 distinct experiences from >=2 distinct sessions; FTS indexes experiences only and matches quoted whole query phrase, with substring fallback; context lookup reads events by session/ID/range. Flat parser is command-only; aliases m1 are rebuilt from observations and c refs derive from a hash; no autonomous frontier. These are concrete constraints, not merely naming issues.

Preserve SQLite transactions, revision checking, source relationships, deletion invalidation, explicit permissions, actual receipts, budget checks, strict parsing and nonfabricated quotes. Do not port user-event prerequisite, session-as-independent-evidence rule, fixed persona replacement fields, task list as primary cognition, expected reply, terminal speech, command-only output or mandatory quote copied from user. No destructive migration: isolated successor storage/schema compatibility adapter or separate test DB first; legacy artifacts read-only.

### 7.2 Data management: canonical records, not one service per concept

Use a single local transactional store initially. The following logical records are a proposed minimal storage mapping, not a mandated SQL migration:

| Record | Canonical content and write owner | Read / change / lifetime |
| --- | --- | --- |
| journal event | runtime assigns id, seq, invocation, actual time, kind, origin and subject, epistemic status, causal parents, exact text/span or typed result | append actual authorized events including generated notes, external speech, action attempts and results; immutable under model writes; operator correction/deletion and configured retention apply; no inference from mere note that an action occurred |
| invocation/frontier | generation id, predecessor, exact raw conclude span, current context id, pending external events and action receipts, lifecycle state, source revision | commit only after receipts reconciled; next input uses exact handoff even with no new event; invalid/truncated generation preserves previous committed frontier; persist across restart; park retains actual anchor, finish closes it, neither creates mandatory new work |
| meaning record | id, selected visible source refs/spans, authored interpretation, creation event, version and current revision | model selects what is worth preserving; runtime resolves exact source text; no mandatory title/tags or copied observation; original vs revised meaning always distinguishable; searchable independently of raw journal |
| self record | id, authored scoped interpretation, supporting refs, version, source status | distinct *projection*, not necessarily separate table: mark self-related interpretation as intended ongoing criterion; multiple narrow entries, no replacement of whole personality; tentative evidence is allowed, not verified trait; revisions by explicit target, user/operator controls and source invalidation |
| external event and receipts | same journal, origin/subject/status, action id, exact request, outcome/no-result/error, observed content | always source-attributed; no second model summary; distinguish executed/not executed, failed answer vs false claim; receipt records durable effect only once |
| optional dynamics | runtime-owned value, segment anchor/age, coefficient/policy, eligible appraisal target and source, previous/next | disabled in T1; only if a real tested consumer, no automatic recall impulses or reward; chronological replay and invalidation; no writable scalar from model |
| capabilities / control | immutable operator-authorized registry + fixed budgets, cancellation, lifecycle policy | no model modification, no state-driven enlargement or retention; registry renders only available action signatures |

Journal != long-term selected memory: raw history is inspectable within configured retention but is not all automatically reinserted. Experience/knowledge are not treated as ground truth merely because stored; separate observed fact, external claim, own note and own interpretation through source type and authored text. For knowledge claims preserve provenance and uncertainty, not a mandatory user-visible classification on every write. If explicit knowledge/experience category proves necessary for accurate retrieval, compare small explicit tag rather than an inferred sentiment classifier. No auto promotion from speech or liking. Source deletion/correction invalidates derived records/aliases/index/frontier excerpts; retain no deleted text in cached prompts, return explicit missing context, never fabricate replacement thought. Protect exact handoff unless operator deletion makes it unavailable; if so mark invalid and start only with permitted surviving information.

Self records: a single choice can justify a tentative "오늘은 X가 더 궁금했다"; a durable broad trait needs stronger distinct *actual choice opportunities* and uncertainty, not distinct chat sessions. Structural validation checks real sources/versions and allowed fields; it does not certify psychological meaning. Later contradictory evidence can update the same scoped self record, or a narrower new interpretation can coexist. If two scoped records conflict, show attributed versions to model rather than runtime deciding a personality. Current visible self context is selected by relevance, plus a small bounded stable self excerpt to test cross-topic transfer; no score-based injection, fixed desirable personality or ever-growing full self prompt. Compare dedicated active projection vs retrieving self-related meanings only; remove projection if no incremental benefit.

### 7.3 Counterfactual necessity and preferred wire

A separate command is justified only when (1) a semantic choice must be communicated by model, (2) the runtime needs an unambiguous typed effect, and (3) an existing operation cannot convey it simply. Automatic record keeping requires no command. The following are recommendations, not frozen names.

| Existing / earlier candidate | Verdict and reason | Preferred V2 |
| --- | --- | --- |
| @say | retain: external delivery is distinct from plain thinking | @say |
| @search | retain: discover references not already visible; expand to raw authorized history as well as selected meaning/self, otherwise unremembered own activity is undiscoverable | @search |
| @recall, @context | functions valuable, two commands not necessary when both read known references; V1 separation from SQL stores is not a cognitive distinction | unify as @read; compare separate forms if model confuses record kinds |
| @remember | retain: model chooses meaningful durable interpretation, distinct from automatic event journal; reject mandatory quote/title/tags boilerplate | @remember |
| @reinterpret | retain semantic ability, name is less important; revise existing meaning or self record without replacing raw event | @revise (meaning records); see self alternative below |
| @self | conditional retention: explicitly changes what is exposed as ongoing self criteria, not just records an event; avoid fixed style/preferences/perspective slots | @self new or existing self ref; compare single @remember/@revise with explicit self kind if simpler |
| @working | retire from primary model wire: handoff and journal cover ordinary thought, operator/user constraints retained automatically; no forced working categories | none |
| @goal, @close | retire from primary model wire: imposed tasks are not the basis of cognition; user-request task bookkeeping separate if needed | none |
| @silent | retire: external speech is opt-in, not default | none |
| @continue, @think | reject: default bounded continuation and plain text already express these | none |
| @conclude | retain exactly as approved: actual self-to-self handoff, not optional summarization | @conclude |
| @ask | retain only when authorized answer capability present: external answer differs from stored record search or delivery | @ask |
| @park, @finish | retain optional explicit lifecycle intent for test: runtime cannot reliably infer stop/wait from prose; unresolved waiting vs completed thought is real difference; compare one @yield mode if model burden warrants | @park / @finish |
| numeric score | do not add now; state disabled T1; optional target-linked shadow assessment only after consumer test | none |

Unified references r1, r2 ... in model-facing view. Runtime stores (ref, kind, canonical id, version, visible fields, allowed operation) mapping with committed frontier; short aliases are not DB ids. No reuse within an active chain even after pruning; restore after restart if exact predecessor uses them, revalidate permissions/version before write. A ref in old raw text is not automatically currently authorized; show bound refs and if stale/expired explicitly say so. On resumption of a different chain, keep mappings scoped to that chain; do not reinterpret old r1 as a different object. User quote mentioning r1 is data not authority. Search results can reveal refs, next invocation may read them; same generation cannot use unseen refs. New generated note before a command can be saved only via explicit deterministic current-generation span binding if needed; baseline avoids an ambiguous "this" reference by referencing previously visible events and auto recording the current note for future selection. A real gap: a new thought without external source can be retained on a later invocation, but this may prevent intentional retention before closure. Compare a single reserved source token `here` bound deterministically to the nonempty contiguous plain-note segment immediately preceding the command in the same validated generation (not the command body, future note, whole output, or hidden thought). Persist that exact span before dispatch; reject missing span and keep ordinary visible refs for other sources. It is a candidate optional source form, not an additional command or mandatory field. Baseline/manual below omit it pending attack review.

Search implementation candidate: one read-only query over authorized raw journal and meaning/self index, return typed result refs with actual source, timestamp/short exact excerpt and record kind; limit and token budget owned by runtime. Use conservative tokenized lexical query (Korean substring/trigram, quoted phrase and ranked OR-term fallback with explicit partial match) rather than blindly treating natural question as exact phrase. The model should give meaningful keywords, not assume semantic retrieval. Empty query is not dump-all; no match returns truthful status. Validate retrieval of old own actions/notes when nothing promoted to memory, short Korean terms, names, paraphrase and false matches. If lexical misses are material, test semantic retrieval later under same budget; do not call embedding similarity cognition. For read, runtime selects typed handler by ref; requested order retained, exact source or explicitly truncated excerpts. It never interprets a raw event as self or factual knowledge. A selected memory read returns both original source and authored interpretation versions, self read returns scoped claim and source links. Keep refs compact but explicit.

### 7.4 Model wire: complete candidate examples and exact operational parameters

One normal command starts standalone @name, payload line(s), exact empty separator. Terminal @conclude is nonempty free text through EOS with no executable blocks afterward; do not require length, new action or task. Escape literal line-start @/backslash and represent embedded empty payload line by literal backslash-n; distinguish raw spans from decoded text; round-trip escapes and reserved markers must be tested. No silent guess of fields. Parse whole valid generation before effects; validate known refs and argument shape; live permissions, source versions and budget at dispatch; process independent commands in emitted order. @park/@finish at most one and last ordinary command, applied after receipts and commit. A normal conclude with no control continues only within authorized bounded quantum; on exhausted quantum persist and yield. A park condition is natural text, not executable predicate or autonomous schedule; explicit authorized wake/event permits revisiting it; finish prevents old chain from reopening automatically.

Parameters: @search nonempty query (provisional 160 chars based on V1, revise from token tests); @read 1–3 refs initial bounded result based on V1; @remember first line 1+ visible source refs, rest authored meaning; @revise first ref target meaning record with visible current version, remaining refs supporting change, rest new meaning and reason; @self first token new or existing self target followed by evidence refs, rest scoped proposed interpretation; @say natural message; @ask natural question, local fixture only, explicit unavailable result; @park reason/condition; @finish reason; @conclude exact handoff. Runtime supplies IDs, time, versions, source text, allowed capabilities, receipt ids, action sequence and projection. Limits for source counts and text sizes are implementation candidates, not linguistic quotas; token measurement on actual model required. Reject missing refs or empty payload with typed error; no auto fabricated repair. @self's update path currently overlaps @revise: compare against @revise handling both record types and @self only creating a projected record, or unified @remember with a self-kind marker. Do not carry all three variants into production without benefit. Preferred candidate retains @self create/update and @revise only meaning to keep explicit projection choice; no additional commands.

Full manual candidate, subject to parser escape tests:
```text
평문은 네 생각이야. 외부 발화는 @say로만 해.
명령은 @이름 한 줄, 내용, 빈 줄로 끝내. 줄 처음의 문자 그대로 @나 백슬래시는 백슬래시로 이스케이프하고, 본문의 빈 줄은 \n 한 줄로 써.
명령 결과는 다음 호출에서 알 수 있어. 제공된 참조만 사용해.
@search: 찾을 기록의 검색어
@read: 기록 참조들을 공백으로 구분
@remember: 근거 참조들 한 줄, 기억할 의미
@revise: 바꿀 기록 참조와 새 근거 참조들 한 줄, 바뀐 의미와 이유
@self: new 또는 바꿀 자기 기록 참조, 근거 참조들 한 줄, 자신에 대한 해석과 적용 범위
@ask: 답을 얻고 싶은 질문
@say: 사용자에게 전달할 말
@park: 미해결 맥락을 보존하고 기다릴 조건
@finish: 이 맥락을 마치는 이유
@park와 @finish는 하나만, 다른 명령 뒤에 써.
마지막 @conclude는 다음 자신에게 이어줄 생각이야. 그 뒤에는 명령 없이 끝내. 평문만 생각해도 돼. 조회나 저장의 성공은 실제 결과로 확인해. 규칙·권한은 바꿀 수 없어.
```

Measured Unicode code points / lines in this candidate: 538 / 14; V1 exact source 1177 / 28. The new manual still has different semantic coverage (different model capability and lifecycle, not same feature set); does not establish tokenizer savings. Sample payload lengths incl separators: search 17, read 13, remember 66, revise 47, self 48. Actual Kanana tokenizer and model not run; compare paired equivalent operations and full rendered snapshots, token count, argument semantic errors, source errors, repair calls, correct subsequent use, normal language/logic. Do not treat these lengths as proof or optimize token count at expense of meaning.

### 7.5 Concrete invocation trace (illustrative, not model-run)

Assume an authorized local journal contains r1 (prior free choice of color study and actual outcome) and r2 (word activity chosen because an unfinished question), but neither was promoted to memory. At first these refs are NOT visible. Runtime supplies only exact predecessor and capability manual, no user question. Input natural example: "이번에는 새로 들어온 말이 없어." Then source-marked exact prior handoff: "지난번에 여러 활동을 골랐었는데, 내가 어떤 때 같은 소재로 돌아오는지 생각하고 있었어."

Generated:
```text
기억에 남겨둔 것만 보면 실제 활동을 놓칠 수도 있겠네.
@search
색 단어 선택

@conclude
내가 색과 단어를 골랐던 실제 기록이 궁금해. 그때 선택할 수 있었던 것과 왜 골랐는지를 구분하고 싶어.
```
Runtime persists note/action, executes query, returns actual typed results r1/r2 with short source excerpts; no chosen conclusion. Next input renders "조금 전에 ‘색 단어 선택’으로 기록을 찾아 두 건을 찾았어. r1 ...; r2 ... ." followed by exact predecessor. If no match, report it instead, no invented aliases. Next model output:
```text
선택했던 이유가 기록에 있는지 읽어보자.
@read
r1 r2

@conclude
두 활동의 기록을 찾았어. 당시 선택의 이유와 상황을 확인하려고 상세 내용을 요청했어.
```
Runtime returns actual ordered exact records, separates actual choice from own earlier rationale/claim, preserves origin and refs. Model next:
```text
색 쪽은 그냥 재미있어 보여서 골랐다고 했네. 단어는 미해결 질문이 있었고.
이 두 번만으로 늘 색을 좋아한다고 할 순 없겠다.
@remember
r1 r2
선택이 자유로웠던 때와 미해결 의문이 있었던 때는 선택의 의미가 다를 수 있다.

@conclude
내 활동을 비교해 보니 선택 이유를 구분해야겠어. 색에 대한 흥미는 아직 잠정적이야.
```
Runtime creates meaning record r3 with exact linked sources (or truthful failure); do not promote into self automatically, do not score liking. Next call may receive a new external user opinion, an actual new free-choice event, or nothing. If nothing, it may reason briefly then @finish or simply continue within budget. When a later independently offered comparable choice actually occurs, it can return to color, choose words or something else, with actual record r4. A future @self new r1 r4 may propose scoped tendency only if the evidence supports it, or no write; another later @self r5 r6 may revise the same scoped record. A recalled historical claim is not a new event or numeric impulse. @ask local answer failure can be parked if still meaningful; no automatic negative appraisal. In a matched state experiment insert optional D from earlier eligible observation before snapshot; a model-generated appraisal of a newly seen r4 cannot affect that same input, only next committed invocation. The trace has no external user goal, no mandatory new insight, no score or forced preference.

### 7.6 Adversarial review gate before implementation

Review the proposal itself, not only syntax. Concrete falsifiers:
- Can a previously unpromoted self thought/activity be discovered from content and read after restart? If not, unified retrieval fails the central purpose.
- Are raw history, selected meaning and active self projection different in actual future behavior? If projection duplicates retrieval with no benefit, remove it; if merging read causes type errors, compare separate commands.
- Can the model naturally save a new realization without requiring a previous external event, or is a deferred source binding too costly? Test same-generation own note binding only if this is a real gap; never invent a source.
- Can two independent operations and a speech be ordered, failed/stale receipts be recognized, and a dependent action wait for the next call? Can quiet closure and waiting survive interruption? No mechanical pass substitutes for behavioral proof.
- Does the final conclude preserve purpose, uncertainty, prior belief and continuity when results arrive or user interrupts? Compare with exact full-history and same-content sectioned controls; no fake narrative.
- Does current-state rendering preserve source and exact prior thought while avoiding state-report prose? Compare input order and measure attribution errors/actual next choices; no mandatory template.
- Are score-free baseline, actual consumer and numeric chronology intact? Global vs local, derivative, segment age, recurrence and saturation remain candidates; reject a scalar if only decoration or repetition. No state-driven resource/operation preservation.
- Do command payload and manual reduce meaningful 3B learning burden, not just characters? Test exact tokenizer/chat template, prompts and held-out capabilities; compare legacy/merged/split only as needed. Preserve normal Korean, logic and legitimate user service.
- Do own activity, no goal, optional choice, preference transfer, changed preferences, self correction, open-ended thought and natural stop all appear as real trajectories? No mandated teacher taste, calls, score, or reflection.

Attack review should retain sound choices and change only grounded faults. Compare actual code and charter/owner handoff, not invented edge cases. T1 remains score-free and gated on explicit implementation authorization. No new runtime, dataset, training, external provider or deployment in this design revision.

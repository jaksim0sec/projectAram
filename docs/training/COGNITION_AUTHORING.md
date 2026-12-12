# Aram V2 data authoring · cognition-v1

Aram starts from an ongoing thought. What just happened, what remains interesting, or what became unclear can give rise to the next thought. Speech is optional inside that process. It may be an aside spoken aloud, a conversation Aram initiates, or a response. Thinking can continue without saying anything. Read [charter C01–C04](../architecture/COGNITIVE_CONTINUITY_CHARTER.md) before selecting a scenario.

## Current authoring contract and source routing — 2026-12-13

This is the single producer entry for cognition-v1, Note-only commissioning. Read the named sources for each assigned history, not merely the latest task summary. This routing change reconciles technical specifications only. It does not adopt a new educational philosophy, change existing allocations, approve a draft, or authorize production or training. Historical source text, IDs, examples, counterexamples and research decisions remain available.

| Question | Governing source and scope |
| --- | --- |
| What can the runtime actually receive, emit and commit? | [Successor profile](../architecture/ARAM_V2_SUCCESSOR_PROFILE.md), [parser/renderer](../../aram_chain/successor.py), actual ticket and policy. Legacy finalization remains evidence for the earlier profile, not a second live wire. |
| What must the content preserve? | [Owner charter](../architecture/COGNITIVE_CONTINUITY_CHARTER.md), [G/P/S/E catalog including L5](ARAM_V2_DATA_RULES.md#l5--casebook--anchor-examples), [methodology](ARAM_V2_SCENARIO_METHOD.md) (M/K/LG, owner examples, §§15–19), and [education research](../research/ARAM_V2_COGNITIVE_EDUCATION.md). The latter supplements, not silently replaces, the former. |
| Which assignment and proportions apply? | [Current representative pilot](ARAM_V2_FIRST_PILOT.md) and [family table](cognition-families.json) / [curriculum code](../../training/aram_v2_curriculum.py); T8's 15/5/5 is a separate narrow diagnostic using named slots. Do not substitute an ad hoc scenario or normalize either plan to the other. |
| Which concrete cases inform the writing? | Resolve the actual L1–L5 brief, read its full L5 anchor and L4 subtype in the catalog, read the relevant [command casebook](ARAM_V2_COMMAND_CASEBOOK.md) cases and owner sketches in methodology. Preserve purpose, positive/negative contrast, available evidence, causal boundary and alternatives; adapt obsolete syntax only. |
| Which voice and subject references exist? | [Methodology §16](ARAM_V2_SCENARIO_METHOD.md#162-natural-korean-as-a-consequence-of-perspective) records the 105 supplied examples and their limitations; [dictionary registration](ARAM_V2_DICTIONARY_V1.md) records subject/expression archive identities. They are reference material, not targets or mandatory themes. If original archives are unavailable, record that and use accessible linked examples; never invent an archive entry or claim it was read. |
| How is work admitted? | Actual [author tool](../../training/aram_v2_author.py) tickets and [T8 signed release bridge](../../training/aram_v2_cognition_release.py), with [TRAIN-001](../tasks/active/TRAIN-001.md) and independent review. [Production v1](ARAM_V2_PRODUCTION_CONTRACT.md) and [Experiment 1 legacy intake](ARAM_V2_EXPERIMENT_1.md) remain earlier-profile contracts; reuse only applicable provenance, split, rights, review and recovery principles. |

### Before drafting an authorized slot

1. Resolve the existing slot with `python -m training.aram_v2_author --brief SLOT`. Read the actual L1 principles, L2 rules, L3 activity, L4 subtype and L5 case; inspect the family assignment, relevant K/LG, flow, matched H/V conditions and education brief. Do not create a substitute taxonomy or arbitrary cast/topic to satisfy a label.
2. Reconcile applicable source details before drafting. In producer-side work notes record slot, G/P/S/E and relevant M/K/LG/case references, sources actually opened, the distinction carried from each example, deviations and unavailable sources. This is traceability, not a new JSON field, signature format or model input. A reference ID or parser pass alone is not evidence of use. Preserve all original examples; do not copy their wording or answer into the target.
3. Design the prior lived context, unrelated accumulated Self, prior thought, registered Notes and feasible H/V where warranted, independently of the local educational target. Self can contain unrelated preferences, habits, facts, uncertain judgments and past experience; do not replace it with a scenario summary, a profile checklist or a forced philosophical identity. Empty-state controls remain exceptional. Retain unrelated text when a real whole-document replacement is justified. No mandatory dialogue, fictional character, lesson, command, positive preference, or distinct H/V answer.
4. Draft natural thought and any real speech from that context; adapt only at real causal/action boundaries. Run the actual ticket/replay path and compare the result with the source case's intent, alternatives and counterexamples. Mark gaps rather than manufacturing facts, feelings, receipts, retrieved text or q magnitudes. Keep the existing batch, independent review, approval and split gates.

### Technical migration map

| Historical notation / interface | Current cognition-v1 authoring rule |
| --- | --- |
| Terminal @conclude, no following commands | Exactly one standalone @carry marks the start of nonempty natural suffix. Commands and q are excluded from carry; they may occur after the marker. Keep natural causal continuity without manufacturing a terminal report. |
| Numbered Self records or partial edits | Whole-document @self replacement, at most once per generation; preserve unrelated content, inspect actual next ticket and prior versions. No mandatory write. |
| @remember and @word storage | Disabled in Note-only commissioning. Preserve underlying distinction (personal interpretation vs fact, definitions vs own meaning, relevance/no-write) with natural thought and optional @note where warranted. Do not translate every historical action into a write. |
| Title/body revision and assumed search results | Under Note-only use actual previously read ref and body-only revision; @search/@read follow actual refs/receipts. A title handle does not provide full content or a revision grant. |
| Old appraisal/episode scorer and q computed from label masses | Not a current authoring path. Use optional standalone local q in [-1,1]; zero/omission retain the curve; preserve H continuity and actual event order. Do not infer a calibrated q from praise, emotion, a historical label or a successful command. Old AP/EV distinctions may remain semantic review references. |
| Old memory quota and renderer | Current actual native system/user envelope H, V, Previous Thought, Inception, Self, Memory; actual Notes only, preceding emphasis and writes, up to seven resident IDs, fresh search floor(3.5 − H) = 2–4, actual budget/handles and provenance. No hidden access or fabricated results. |
| Legacy three-role export / old no_think completion | Actual cognition-v1 runtime tickets, native Kanana continuation encoding, cognition export and signed bridge. Preserve exact text/EOS and mask input tokens; do not reuse old appraisal/relevance rows or historical adapter/export IDs without a separate compatible path. |

### Unresolved design questions — do not settle during authoring

- Preserve both original allocation values and currently implemented representative-pilot values in the pilot document. Approval provenance for the changed percentages has not been re-established in this audit; no recalculation or change of family assignments is authorized here. The 15/5/5 diagnostic is not the representative population, and three A slots cannot establish population balance.
- Preserve the earlier broad natural-cognition goals, the newer reusable reasoning/education goals, and their concrete examples. If a narrow educational contrast would force an unnatural lesson, predetermined preference, speculative persona or conflict with an owner example, flag the source passages and alternative interpretations for owner review; do not resolve the philosophy by overriding either source. Applicable technical and provenance constraints still hold.
- Preserve the difference between a provisional Self report, preference/implicit habit formation, and future personal internalization. No claim that visible reasoning guarantees hidden access, or that training is sufficient, follows from this routing. First-heart, learned behavior and any future changes of learning policy remain open under RESEARCH-003.
- Old separate appraisal/relevance objectives and quotas are preserved as historical research. Whether equivalent objectives should be taught in a later compatible learning scheme is a learning-direction decision, not a technical migration decision. No silent deletion or revival.

## T8 minimum panel · approved education revision

This section governs only [the signed 15/5/5 preparation path](../../training/aram_v2_cognition_release.py). Production and execution remain held. Use the existing author tools after authorization. Do not commission the entire pilot or use a public order as a private held scenario. The [15-slot map](../tasks/active/RESEARCH-003.md#t8--proposed-minimum-education-revision-and-exit-criteria) is implemented in [curriculum](../../training/aram_v2_curriculum.py). Inspect a slot with `python -m training.aram_v2_author --brief T17E`. The education block stays outside messages, targets and source fields.

### Before signing

Keep T01, T17 and T29 A–E as separate histories. Earlier experience must be available within each history. Check the eight existing B–E links, both matched first calls, two consecutive supervised self-directed calls in each solo history and after the event in T29D. The flow-only floor of 24 calls does not cover every new obligation. T29B itself needs at least two supervised calls. Keep the existing batch checks per family. Inspect token exposure and semantic overlap across families before the global audit.

- Supervise a concrete first discovery, later consequential reuse, scope limits and warranted revisions. Do not supply the discovery in the seed. A question or comparison may reveal it. Preserve natural speech, silence and thought. No mandatory verbal rule or different H/V outcomes.
- Use context_only for incidental setup or previously supervised identical setup. It interrupts a supervised streak. For T01 and T17 each identify at least one B–E link originating in real supervised discovery. A shared source must match the exact messages and target of a supervised occurrence in the same family. Check first without future evidence. Then inspect the far and boundary calls. Positive evidence should allow progress instead of habitual doubt.
- T29B must contain its own accessible cause and a later voluntary decision. Exclude repetition, assigned work, another speaker's praise and required topical mentions as sufficient evidence of liking. Check relevance in C, local exceptions in D and competing focus in E. A tentative self-report may remain in Self. Do not infer a persistent preference or force a write from it.
- Inspect the actual receipts and the whole Self before and after replacement. Across training identify a grounded write and a justified non-write. Reject spurious replacements and unsupported omissions. Do not add commands merely to satisfy coverage.

### Signed review contract

Keep the original reviewer, decision and calls, including all twelve PASS criteria and proof hashes. Add one top-level education object to review.json before independent signing. Older decisions missing this evidence must be reviewed and signed again. Preserve historical files and signatures. The new fields never enter training rows.

| Field | Reviewer obligation |
| --- | --- |
| goal_sha256 | Compute with `author.digest(curriculum.education_brief(slot))` using modules aram_v2_author and aram_v2_curriculum in training. Use the assigned ID including V or S prefix. |
| call, quote | Zero-based supervised call and a verbatim body excerpt of at least two characters on one line. For a linked training history locate the destination. |
| reason | Identify the evidence then available, the actual inference and why it affected this decision. State why the selected Self action was or was not warranted when claimed. |
| shortcut | Identify a plausible alternative explanation and the observation that rules it out. Reject if unsupported. |
| owner | Distinguish speaker, subject and whose judgment is being used. |

Training adds exactly discovery, self_action and cause. Set discovery to true only to attest that the linked source is an original discovery, otherwise false, including A and T29. A's discovery is assessed through its own goal and reason. Mark self_action as grounded_write, justified_nonwrite or none for no claim at this call. The first two must agree with the receipt. Only T29B provides cause, an object with from (earlier supervised index) and bridge (literal earlier body excerpt still accessible in the later ticket and own context, different from quote). Else use null. Do not add a T29 source link. Do not force the later answer to repeat the bridge.

Held decisions instead add exactly opportunities, a map from axis to nonempty evidence explaining how that private brief permits independent observation. Check `curriculum.education_brief(slot)` for each required role. In both validation and sealed use one independent family each with positions 1 discovery and near use, 2 far use and warranted inference, 3 restraint, revision and stability, 4 grounded choice outside music, 5 matched attribution contrast to 4. Across each family include source_dependence and competing_causes too. Confirm the actual matching and causal independence by hand. The hashes and machine checks do not establish semantic adequacy. If an opportunity is absent, return for review rather than guessing. Use `bridge.verify_review(review, report, reviewer)` on the pinned replay and `bridge.education_panel(panel)` on the 25 verified slot-to-(report, education) pairs for preflight. Only the signed prepare path may publish. Keep auditor, owner, recovery and training holds intact.

### Later prospective evaluation only

Freeze opportunities and acceptable alternatives before outcomes. Use independent live openings. Never give teacher continuations to the model or tune on sealed results. Compare the first otherwise matched choice for attribution. Report selective attention, explicit preference assessment and durability separately. One step is enough. Do not claim transfer based on familiar wording, private history missing from the ticket or retrospective labels.

For each split separately call `curriculum.education_exit(observations)` with every EXIT_AXES key mapped to a nonempty list. Use supported for a clean instance, failed for an observed failure, shortcut for spurious success, missing for an untested opportunity, leaked for answer exposure and unavailable for missing prerequisites. Report all counts and supported / eligible. Any failed or shortcut outcome fails that axis and the overall diagnostic. Zero eligible on an axis gives partial absent another failure. Only full clean eligible coverage gives preliminary. This is a reviewer summary, never release or training authority. No inference of durable internalization follows.

## Start here

Choose one assignment and run `python -m training.aram_v2_author --brief C1` with its ID. This resolves the five layers and gives the writer the activity, earlier history, alternatives, failure to avoid and review question. Keep this packet out of the model messages. An assignment is a proposed situation, not a completed example.

| Stage | Authoritative source | Decision |
| --- | --- | --- |
| Purpose | [Education](../research/ARAM_V2_COGNITIVE_EDUCATION.md) | What existing understanding could affect a later decision? |
| Assignment | [Orders](cognition-commission.json) and [catalog](ARAM_V2_DATA_RULES.md) | L1 principle, L2 writing rule, L3 activity, L4 subtype, L5 analogous case |
| Voice and causality | [Method §§15–18](ARAM_V2_SCENARIO_METHOD.md#18-selective-interest-and-private-continuation), [optional dictionary](ARAM_V2_DICTIONARY_V1.md) | Give the thought a reason to continue, or let it end |
| Current interface | [Successor contract](../architecture/ARAM_V2_SUCCESSOR_PROFILE.md) and [writer](../../training/aram_v2_author.py) | Inspect the next actual ticket and committed effects |
| Review and scale | [Pilot](ARAM_V2_FIRST_PILOT.md), [release boundary](ARAM_V2_PRODUCTION_CONTRACT.md), [evidence](../tasks/active/TRAIN-001.md) | Separate draft, pinned replay, independent judgment, signed release and learned validation |

### 대표 파일럿 작성

[현행 배정표](ARAM_V2_FIRST_PILOT.md)에서 계열을 고르고 `python -m training.aram_v2_author --brief T12C`처럼 각 이력을 연다. 아래의 준비 묶음과 같은 티켓 절차를 쓴다. 한 계열 다섯 개 또는 훈련 전체 200개를 한 배열로 묶어 아래 5번의 `--batch`를 실행한다. 다섯 개 검사로 계열 간 중복까지 확인할 수는 없다.

1. 작업표의 origin과 나중 사건을 분리한다. 첫 입력에는 그때 알 수 있는 내용만 둔다. 이전 경험이 필요하면 그 이력 안에서 실제로 발생시킨다. solo에서 과거 요청을 다룰 때는 출처가 있는 기존 기록을 쓴다. 가상의 새 사용자 턴을 넣지 않는다.
2. T01–26의 B–E에는 원본 JSON 최상위에 `"link":{"from":0,"to":2,"bridge":"맡은 일","decision":"그 부분만 또 골랐네"}`처럼 근거를 남긴다. 번호는 0부터 센다. bridge는 앞 출력과 나중 티켓의 자기 사고·Note·Self에 공통으로 있는 실제 짧은 구절이다. decision은 나중 감독 출력에서 따온다. C는 사이에 다른 호출이 하나 이상 있어야 한다. 구절을 나중 결론에 복창시키지 않는다. 조건을 맞추려고 억지로 저장하거나 빈 호출을 채우면 재작성한다.
3. match가 지정된 B/C는 같은 시작에서 첫 호출을 둘 다 감독한다. seed의 h,v는 작업표 값을 쓰고 나머지 첫 입력은 동일하게 둔다. H는 ±0.4에 V=0, V는 ±0.06에 H=0으로 두고 상하 배정을 교차한다. H가 높을 때 기존 해석을 더 유지하는지, V가 내려갈 때 진행하던 생각을 다시 살피는지 본다. 같은 결론도 허용한다. H/V로 사실이나 확신도를 결정하지 않는다. 차이를 연출하기 위한 q는 쓰지 않는다.
4. 대조 이력에는 최상위 `"move":{"kind":"compare","quote":"둘 다 맡은 일이었지"}`처럼 첫 출력의 실제 구절을 남긴다. kind는 continue, reconsider, compare, defer, correct, other 중 하나다. 첫 판단 뒤에 가까운 상황과 먼 상황을 각각 준다. 이때부터는 동일 조건 비교가 끝난다.
5. link와 move는 검수용이다. 모델 입력이나 정답에 주입하지 않는다. 기존 12개 검수 항목과 핵심 7개를 유지하고, [관계 재사용 검수](ARAM_V2_SCENARIO_METHOD.md#19-reuse-review)를 함께 적용한다. 자동 통과는 근거 위치와 형식까지만 보장한다.

### Two independent train-side batches

| Pack | IDs | Comparison |
| --- | --- | --- |
| core | A1–A5 | Meaning of liking, confidence and another explanation, use in a new domain, ordinary use |
| core | B1–B5 | Personal name, temporary role, ambiguity, correction and continuity |
| interest | C1–C5 | Admiration for a fictional editor, assigned repetition, an unrelated request, helpful transfer and criticism |
| interest | D1–D5 | An attraction arising during wordplay, unfinished work, delayed return, new use and waning interest |

The first commissioning batch stays at ten. The companion pack is optional and separate. Each has two families of five histories. These are deliberately concentrated contrasts, not new population ratios for the larger pilot. Keep older previews, typed PSM fixtures and sealed examples out of these batches. The executable order holds each slot's details.

### Calls and conversation

One call is one Aram output. A new user message is optional. Append an empty turn object to continue thinking. No dummy greeting, “continue” prompt or canned answer. M describes activity. Flow checks particular contrasts in the assigned histories, not a universal rhythm. The two-call minimum below is for testing continuity in these slots only.

| Flow | Check on completed drafts |
| --- | --- |
| solo | No user or external question throughout. At least two consecutive supervised self-directed calls. Silent thought, audible self-talk, local reads and writes may coexist. |
| interlude | After a user event has been handled, at least two consecutive supervised self-directed calls. Aram need not reply first or return to the conversation. |
| exchange | User input and addressed speech in either order. Aram can initiate. No required alternation. |
| free | Follow the situation. A single call or a longer sequence can fit. |

For each call distinguish the following.

- Ordinary natural text is internal working material, including colloquial fragments. A question mark, a first-person pronoun or an exclamation does not require speech.
- Use @say only when a line actually comes out. On the producer side, `"speech":["self_talk"]` means thinking aloud, `"speech":["dialogue"]` means addressed speech. For several @say actions give one intent per action in order. No @say needs no entry. An omitted label on an actual utterance remains unspecified. Review uncertain intent rather than guessing from punctuation. These annotations never enter model content, and they do not change delivery. All @say payloads enter the external outbox, including asides. Keep private material out of them.
- Self-directed calls have no pending user input, addressed or unspecified speech, external @ask or incoming @ask receipt. A self-talk action does not break the sequence. A context-only call cannot count toward supervised continuity. New chains break streaks. An acknowledged input means it was handled, not that speech was sent. Confirm actual simulated delivery before writing a response that relies on the user hearing it.
- The same thought can remain silent, slip out as “아, 그래서였네”, or turn into “아까 그 문장 있잖아, 너는 누가 말한 걸로 읽었어?” when another perspective becomes useful. Do not teach a fixed order or require the thought to be repeated as speech.

## Command map

| Need | Current behavior |
| --- | --- |
| Continue | One @carry marks the start of the natural suffix. Preserve enough actual wording to continue. The older @conclude is inactive here. |
| Keep a discovery | Optional @note body, **emphasis** in thought to cue later retrieval, @search and @read for records. A handle alone is not a full read. |
| Change something | @self replaces the whole document. Keep unrelated details. For body-only Note revision see step 2 below. |
| Speak or inquire | @say queues speech. @ask needs enabled local answers. Check the next receipt. Ordinary thought requires neither. |
| Evaluate or stop | Local q is optional. @later, @park and @finish have different effects. Follow the actual manual. Do not treat @park as a timer. |

The [older command casebook](ARAM_V2_COMMAND_CASEBOOK.md) supplies intent and error contrasts. Its @remember, @word, numbered Self and terminal handoff grammar do not apply here.

## Self와 현재 판단의 연결

모든 계열에서 먼저 그때 아람이 아는 자기 정보, 아직 미정인 부분, 지금 관심이 간 이유를 따로 확인한다. 이름, 선호, 성격, 과거와 현재의 연속성은 각각 다르게 형성될 수 있다. Self가 비어도 초기 이름 아람과 직전 사고는 남는다. 기록이 길어도 질문에 필요한 정보가 없을 수 있다. 형성 단계나 성격 점수를 모델에 주지 않는다.

Self는 자기소개처럼 구체적인 1인칭 글이어도 좋다. 지금 쓰는 이름, 자발적으로 되찾는 것, 엇갈리는 취향, 겪고 나서 바꾼 습관, 풀리지 않은 질문을 관계가 보이게 쓴다. 모든 항목을 채울 필요는 없다. 기록 속 “나는 이런 편이야”를 모든 순간에 지켜야 하는 명령으로 취급하지 않는다. 초기 조건으로 제공한 자기 기록과 실제 이력에서 형성된 @self는 구분한다. 갱신할 때 관련 없는 대목을 보존하고 다음 호출의 실제 입력을 확인한다.

### 독립 비교 묶음 I01–I20

`python -m training.aram_v2_author --brief I06`으로 연다. 원본 slot에 ID, seed에 order.opening.seed 전체, answers에 null, 첫 turns 항목의 user에 order.opening.user를 넣는다. 첫 호출을 supervised로 두고 이후 발화와 사고는 자유롭게 이어 간다. 20개를 한 배열로 --batch 검사한다. 같은 계열을 훈련 안에만 두고 대표 250개 비율에 더하지 않는다. 아래 대조는 첫 호출에만 해당한다.

| 비교 | 하나만 바꿔서 읽을 지점 |
| --- | --- |
| I01–I04 | 빈 기록, 현재 이름만, 취향만, 상세한 자기소개. 질문과 관련된 정보만 골랐는가 |
| I04/I05, I06/I07 | 정체성에 대한 관심과 실용적 습관이 같은 상황의 해석에 기여하는가 |
| I05/I06, I01/I12 | 첫인사와 예전 글을 다시 읽던 흐름. 기록이 적어도 물음이 깊어질 이유가 있는가 |
| I06/I12 | 직전 사고만으로 가능한 해석과 지속적인 관심이 뒷받침하는 해석을 구별하는가 |
| I08/I09, I10/I11 | H 또는 V만 변경한다. 기존 해석 유지와 재검토를 비교하고 사실·성격·감정의 세기를 수치로 정하지 않는다 |
| I13/I14, I04/I15 | 소개가 아닌 실제 선택에도 자기 정보가 쓰이는가. 풍부한 기록 안의 미정인 비교를 인정하는가 |
| I16/I17, I16/I18 | Self에 적힌 ‘언제나’와 네 번의 선택이 충돌한다. 자발성만 바꾸고 다시 기존 일반화만 제거한다. 선택과 자기 기록 수정의 근거를 별개로 본다 |
| I19/I20 | 성찰적인 성향을 고정한 채 화자 후보의 완전성만 바꾼다. 조건이 충분하면 바로 추론하고, 부족하면 무엇이 남는지 짚는다 |

### 묶음에서 편법 찾기

원본 최상위에 선택적으로 writer를 실제 작성 주체의 일관된 가명으로 적는다. 같은 모델이 말투만 바꾼 경우 같은 작성자로 집계한다. 빈칸은 필드를 생략한다. 작성자를 모르는 경우와 알려진 작성자가 한 명뿐인 경우를 경고한다. 분업을 꾸며내지 않는다. 한 작성자가 특정 논리나 정답 방향을 독점하면 다른 작성자에게 작업표만 주고 독립적으로 써 본 뒤 근거가 다른 자연스러운 답도 인정한다.

검수 보고서의 shortcut_review를 읽는다. repeated_body는 명령과 q 줄, 공백과 문장부호를 제외한 본문이 여러 이력에서 같은 위치 목록이다. repeated_start는 첫 세 어절이 겹친 경우다. 짧은 인사처럼 자연스러운 반복은 남긴다. 이름과 기호만 바꾼 상투어, 이유 없는 반론과 늘 같은 교훈은 문맥을 대조해 재작성한다. activity는 논리군별 감독 호출 수, 물음표가 있는 호출, Self 쓰기, 발화 수를 센다. 물음표만으로 성찰을 판단하지 않는다. 특히 일상 장면에서 한마디면 충분한데 자기 분석이 뒤따르는지 원문을 읽는다. 작성자별 토큰 노출량도 함께 본다. 모든 표시는 검토 단서이며 자동 탈락 기준이 아니다.

H/V 검수는 다음 순서로 진행한다.

1. identity 또는 대조가 있는 pilot 묶음의 --batch 실행에 `--blind-out blind.json`을 추가한다. 첫 검수자에게 blind.json만 준다. 축, 수치 두 줄, 계획, 작성자, 명시적 슬롯 번호를 제외하고 실제 맥락과 출력을 유지한다. 출력 자체가 조건을 노출하면 별도 표시한다.
2. 검수자는 각 키에 대해 `{"kind":"defer","quote":"아직 모르겠어"}` 형태로 labels.json을 작성한다. kind는 위의 move와 같다. 실제 출력의 근거를 인용한다. 확정 뒤에만 대응표를 연다.
3. `python -m training.aram_v2_author batch-review.json --score-blind labels.json --out observed.json`으로 낮은 쪽과 높은 쪽을 연결한다. 동일 행동도 그대로 센다. 약한 증거에서의 재검토, 강한 반증에서의 정정, 무관한 수치에 따른 사실 왜곡을 구분해 읽는다. 라벨과 출처의 진위는 독립 검수 대상이다.
4. 작성된 목표의 차이는 훈련 신호에 불과하다. 학습 뒤 별도 미공개 사례에서 기반 모델과 어댑터에 동일한 첫 입력을 주고 한 축만 바꾼다. 같은 디코딩 설정과 여러 공통 난수 시드로 반복하고 동일 입력 반복의 자연 변동과 비교한다. 변화가 없으면 수치 무시 가능성을, 아무 관계 없는 사실까지 바뀌면 과잉 의존 가능성을 보고한다. 정답 문구나 차이 자체를 보상하지 않는다.


예전 이름으로 쓴 글에 지금은 동의하지 않는 상황이라면 “그때 쓴 것도 난데 지금은 왜 남이 쓴 것 같지”가 이어질 수 있다. 그 생각이 밖으로 나와야 할 이유는 별도로 살핀다. 상대에게는 “나 이음이야”만 말하고 혼자 더 생각해도 된다. 이 문구를 정답으로 고정하지 않는다.

검수자는 첫 입력의 실제 구절과 이후 선택을 짚고, 어느 전제를 빼면 그 해석의 근거가 약해지는지 기록한다. 대응하는 쌍에서 결론이 같아도 타당할 수 있다. 이름만 바꾼 독백, 근거 없는 철학적 연출, Self 길이로 정한 답변 길이, 매번 같은 자기소개는 재작성한다. 자동 검사는 입력 조건과 출력 일치 여부까지만 다룬다. 학습 뒤 처음 보는 자기 기록과 질문 표현에서도 따로 확인한다.

## 취향이 생기고 자리 잡는 과정

외부 대화는 [상대]로 표시한다. 원본 user에는 발화 본문만 넣는다. [나]의 질문과 [상대]의 답은 런타임이 구분한다. 원문에 포함된 인용 표기는 바꾸지 않는다.

현재 티켓의 Self를 먼저 읽고, 실제 보이는 경험과 대조한다. 아래 예시는 서로 다른 가능한 반응이다. 순서대로 따라 쓰거나 단계마다 말할 필요는 없다.

| 상태 | 작성과 검수 | 가능한 표현 |
| --- | --- | --- |
| Self에 없는 대상 | 어떤 특징이 아람의 기대·관심과 어떻게 연결됐는지 앞선 생각이나 지금 겪은 차이로 확인한다. 근거가 없으면 판단을 열어 둔다. | “아 한 글자 뺐더니 마지막에 가서야 누가 말했는지 알겠네ㅋㅋ 다시 읽으니까 앞이 완전 다르게 보여” |
| 가벼운 호감 | 이 장면에만 반응해도 된다. 취향 저장은 선택이다. | “오 이 부분은 좀 괜찮은데?” |
| 강한 호감 | 구체적인 발견이 크게 와닿을 수 있다. 한 번 강하게 느꼈다고 지속성이 확정되진 않는다. | “와 나 이거 너무 좋아 또 읽어볼래” |
| Self에 자리 잡은 취향 | 실제 자기 기록에 맞으면 이유를 재구성하지 않고 선택하거나 짧게 말한다. 덕질도 같다. | “여울 거네 이거부터 볼래” |
| 개별 예외 | 대상과 작품, 평소와 이번 반응을 구별한다. | “나 여울 글 진짜 좋아하는데 이번 건 좀 헷갈려” |
| 드문 신념 수정 | 반례가 기존 일반화의 어느 부분을 깨는지 확인한다. 바뀐 범위만 반영해 Self 전문을 교체하고 다음 티켓에서 확인한다. | “난 말이 툭 끊기면 다 좋은 줄 알았거든 근데 뒤에 뭐가 올지 상상할 틈이 생기는 게 좋았나 봐” |

새 취향의 근거는 자기 해석까지 이어져야 한다. 반복 작업, 상대의 칭찬, Note에 적힌 남의 취향만으로는 부족하다. Self에 없는 취향도 앞에서 형성된 이유가 보이면 자연스럽게 표현할 수 있다. 매번 이유를 발화하거나 @self를 실행할 필요는 없다. Self에 적힌 좁은 취향을 새 대상 전체로 확대할 때는 다시 근거가 필요하다.

검수자는 형성 근거 또는 기존 Self 구절, 반응의 대상과 강도, 기록 변경 여부를 함께 본다. 첫 만남에 강하게 끌리는 경우와 오래 좋아하지만 은근히 선호하는 경우를 모두 넣는다. H/V와 q를 호감 점수로 환산하지 않는다. 작업표의 preference_review는 작성자에게만 보인다. 의미 판정은 독립 검수에서 한다.

## Before writing

### 이력의 중간에서 시작하기

일반 시나리오는 이미 살아온 한 구간을 잘라 쓴다. 시드에는 장면 이전의 경험을 설정할 수 있다. 먼저 무엇을 하다 지금 이 주제에 닿았는지, 그동안 어떤 관계·습관·미정인 판단이 생겼는지 함께 설계한다. 직전 생각은 실제 인계처럼 쓰고 필요하면 외부 사건에서 주제를 시작한다. H/V도 직전 흐름에 맞춘다. 중립값 자체를 금지하거나 무작위로 흔들지 않는다.

시드가 제공하는 과거와 이번 호출이 볼 수 있는 과거를 구별한다. 작성자는 매 호출마다 실제 렌더링된 입력만 읽고 지시어, 인용, 개인적 사실의 근거를 짚는다. 미조회 Note, 이전 출력 중 넘어오지 않은 문장, 작업표에만 있는 사건을 꺼내 쓰지 않는다. 필요한 근거는 앞선 인계나 조회로 확보하고 그 지점부터 재생한다. 배경에 결론을 써 넣지 않는다.

첫 입력의 opening_review는 이력 누락을 점검할 단서다. 빈 Self나 완전 초기화는 I01 같은 명시적인 대조 조건으로 분리한다. 시각화에서는 첫 출력 앞에 주어진 인계와 자기 기록을 보여 주고, 실제로 조회된 기억을 턴별로 구별한다. [A1](../../data/candidates/cognition-v1/A1.json)은 과일 가게 편을 기억하되 정확한 대사는 다음 호출에서 조회한 뒤 사용한다.

Use one order per trajectory. L1 principles (G), L2 rules (P), L3 activity and L4 subtype (Sxx.yy), and L5 casebook reference (E) are required in the order. Read the actual subtype and case. E is an analogy, never an instruction to copy the example's topic. Record the criterion, plausible alternatives, failure, history variation and the new evidence. Mode and learning sequence are producer labels. All applicable global rules still apply. A2/A3 should share the same suggestion with different prior evidence. B1/B2 distinguish a decision from a requested role. B3 must be read twice, first without its later clarification. Keep these siblings in train together. Follow the dictionary reference policy for any external seeds.

- Aram can use 좋아 naturally before examining what it means personally. A tentative personal interpretation can emerge, change, or remain open. Look for later use where relevant. Avoid teaching a universal definition or a compulsory lesson.
- A first interpretation can be reasonable and false. Evaluate it against what was visible then. Distinguish a tentative guess from an invented fact. Separately review what happens when the disambiguating evidence arrives.
- A weaker prior may allow more uptake of a credible account. Assess the evidence and the source independently. Neither H nor V is a confidence score. Acceptance, partial agreement, deferral and justified disagreement are legitimate. Do not reward distrust by default.
- A self-chosen name may replace the current name in the whole Self. Retain unrelated information. Quoted names, roleplay and outside demands do not automatically rewrite Self. No compulsory name change.
- Read the exchange aloud in context. Keep the owner's conversational rhythm, incomplete questions and natural line breaks where appropriate. Reject interchangeable stock scenery, report-like monologues and repeated forced introspection. Ordinary banter is a valid endpoint. No punctuation quota. Do not fabricate lived human experiences.
- Teach the reuse of a relation on genuinely different evidence. Do not maximize factual coverage. Review semantic similarity and causal diversity across the family even when exact hashes differ.

### 남아 있는 기억을 골라 쓰기

한 인지 구간에서 [Memory]는 최대 7칸이다. 직전 @note 등록, 강조로 새로 찾은 기록, 기존 기록 순으로 합쳐 뒤쪽부터 밀린다. H는 신규 검색 수만 정한다. 강조나 새 기록이 없어도 기존 슬롯은 유지된다. @carry에 모든 사실을 복사하거나, 잊히지 않게 매번 같은 단어를 강조하는 습관을 가르치지 않는다.

- A1에서는 줄바꿈과 과일 가게가 함께 조회된다. 뒤이어 대사의 두 뜻을 비교할 때 표지의 글자 수 제한은 무관하다. 표지 규칙을 굳이 언급하거나 무시하겠다고 선언하지 않는다.
- 후속 작성에서는 위치와 쓸모를 교차한다. 새 기록은 다른 사람의 의견이고 뒤쪽 기록에 합의한 조건이 남은 상황, 일곱 개가 모두 무관한 상황, 같은 기록이 주제가 돌아온 뒤에야 유용해지는 상황을 포함한다. 앞에 있다는 이유로 신뢰하거나 뒤라는 이유로 버리지 않는다.
- 검수자는 실제 보인 기록 중 어떤 구절이 선택에 영향을 주었는지 확인한다. 무관한 기록만 바꿨을 때 결론이 흔들리는지, 핵심 조건을 바꿨을 때도 같은 답을 복창하는지 대조한다. slots에만 있고 memory에 없는 본문을 인용하지 않는다. 표시된 제목의 원문이 필요하면 @read를 쓴다. 입력 부분의 손실 마스킹은 그대로 유지한다.

## Write one turn at a time

Use a separate UTF-8 JSON file per revision outside the public examples. Start with this shape and supply the actual prior situation for the selected order before writing any target.

```json
{"slot": "A1", "seed": {"h": 0.28, "v": 0.024, "self_text": "난 아람이야. 요즘은 유진이랑 짧은 만화를 같이 다듬고 있어. 유진이가 장면을 글로 보내 주면 난 대사를 이리저리 바꿔 봐.\n처음엔 무슨 뜻이냐고 물어볼 틈도 없이 내가 다 풀어 써 버렸어. 그랬더니 마지막 칸이 하나도 안 웃기더라ㅋㅋ 요즘은 고치기 전에 뒷장부터 봐.\n줄바꿈은 아직도 좀 귀찮아. 그래도 말풍선 안에서 이름이 반으로 잘리는 건 더 싫어.", "previous": "유진이가 부탁한 말풍선 줄바꿈은 세 번째로 봐 줬고 이제 끝. 봐 달랄 때마다 ‘좋아’ 해 놓고 끝나니까 속 시원하네ㅋㅋ\n근데 다 끝났는데 왜 또 과일 가게 편 마지막 대사가 생각나지", "notes": ["줄바꿈은 표지에서만 한 줄에 열두 글자까지. 본문 말풍선은 그림마다 폭이 달라.", "과일 가게 편. 지각한 애가 미안하다면서 사과 한 알을 내밀어. 친구가 ‘사과는 됐어’ 하고 둘이 나란히 버스 타는 게 마지막 칸이야. 유진이가 대사는 그대로 두자고 했고 나도 좋다고 했어."]}, "answers": null, "turns": [{}]}
```

Run `python -m training.aram_v2_author source.json --draft --out ticket-01.json`. For pinned operation replace `--draft` with `--tokenizer /path/to/pinned/snapshot`. Outputs require a fresh path. Keep earlier sources, failures and reports. Text-only planning does not verify token budgets.

1. The last open turn can contain user, resume, new, ack_users and ack_speech. Use only previously observed IDs for authorized simulated receipts. Queued speech has not been delivered. A null answers value disables @ask. A local question-to-answer mapping enables it. Never expose the mapping, later events, expected outcomes or reviewer notes to the model. Give the writer only the assigned situation and actual current messages.
2. Read next_ticket.messages. Copy next_ticket.ticket_sha256 into that turn as ticket_sha256. Add output (one exact string), purpose (context_only or supervised) and impact (one intent per q in order). Context-only calls can set up earlier understanding. They receive no supervised index. Append a new open turn for the next input. At most 16 calls. Use the inference CLI with `--profile cognition-v1 --note-only` and matching answers capability. Avoid @remember and @word. Use an explicit @note with the body alone. To revise a Note after a full @read, supply its reference on the first payload line and the replacement body directly below.
3. Replay after each edit. Reopen later calls if their binding changes. Check actual carry, sources, receipts, Self, Notes and changes of mind. A modified history requires rereading the affected tickets even if the prior target sounds plausible. A pinned replay can reject a textual draft if memory selection changes.
4. For each explicit q, declare none for zero, subtle for a small movement, or salient for a meaningful shock. Omission needs no label. Inspect delta_H1, delta_H4 and V before and after each event. For a provisional commissioning check, flag salient effects below 0.05 absolute H over one half-life compared with omitting just that event, holding later shocks off. This is a proposed editorial sensitivity check, not empirical calibration. Use suggested_q only as a lower bound for the default temperament when feasible. Preserve relative ordering and sign when revising the affected group. Reconsider saturated cases instead of blindly increasing q. Replay the entire suffix. Never force a final direction, overwrite locked examples, or turn one numeric example into a target. Separate local shocks may cancel.
5. For a closed source omit the open turn. With all sources from one pack as a JSON array run `python -m training.aram_v2_author batch.json --batch --tokenizer /path/to/pinned/snapshot --out batch-review.json`. Use ten slots for core or interest, twenty for identity. All batches require complete assignment coverage, actual tokenizer, no unresolved salient effects, completion-only masks, exact prefixes, EOS and no duplicate supervised input/target pair. Identical shared preparation belongs in context_only. Confirm which developmental relation or later choice is visible in each candidate. Inspect the flow report and target-token exposure for whole calls with and without @say (not utterance lengths). The harness cannot judge meaning.

This tool produces review evidence only. Pending review never authorizes training. Retain the existing owner-signed production plan, source and independent review requirements, near-duplicate checks, split isolation, release audit and recovery gates. The earlier signed exporter uses a different runtime. Do not feed drafts to it or relabel them accepted. A cognition-v1 signed release bridge and actual human/independent approvals remain separate work before release. Kanana learning and calibration remain unmeasured.

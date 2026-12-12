# Aram V2 — command/action authoring casebook

For cognition-v1 start with [the active command map](COGNITION_AUTHORING.md#command-map). Use this earlier profile for intention, alternate outcomes and error cases. Its numbered Self, terminal conclude and separate dictionary grammar do not apply to the current Note-only set.

2026-12-10 · Owner-approved elaboration of the command matrix and cognitive handoff rules. Read [global rules](ARAM_V2_DATA_RULES.md), [methodology §§5, 10, 12](ARAM_V2_SCENARIO_METHOD.md), and the [final runtime contract](../architecture/ARAM_V2_RUNTIME_FINALIZATION.md#11-final-episode-hv-profile-and-owner-revised-runtime-closure) first. This is a producer-facing design and review contract, not a generated/accepted corpus or authorization to train. IDs below are coverage labels, not model inputs, personality labels or TRACE task addresses.

Source audited: [parser/manual/validation](https://github.com/jaksim0sec/projectAram/blob/5b521e1e7738d41bf5e91d3164e9df37a07ec9ce/aram_chain/__init__.py#L18-L425), [snapshot](https://github.com/jaksim0sec/projectAram/blob/5b521e1e7738d41bf5e91d3164e9df37a07ec9ce/aram_chain/__init__.py#L771-L957), [commit and dispatch](https://github.com/jaksim0sec/projectAram/blob/5b521e1e7738d41bf5e91d3164e9df37a07ec9ce/aram_chain/__init__.py#L1200-L1500). Existing runtime commands are unchanged. Do not teach syntax from outdated diagrams.

**Current usage (2026-12-13):** retain all 75 historical case IDs, payloads, counterexamples, receipts and effect horizons. For the current Note-only authoring route read [the technical migration map](COGNITION_AUTHORING.md#technical-migration-map) and the actual [successor profile](../architecture/ARAM_V2_SUCCESSOR_PROFILE.md). Use relevant cases for intent and review; mark an old command branch unsupported by the current profile rather than attempting or counting it as accepted. Do not replace old examples or erase unsupported cells. The old exact grammar below is exclusively for its pinned historical runtime, not current targets.

## 1. Exact wire contract

Each ordinary command occupies its own line, followed by nonempty payload and an actual blank separator. Free thought can occur before/between ordinary commands without obligatory planning prose. End every normal completed generation with exactly one standalone @conclude line and nonempty remaining text; no command may follow. An ordinary command is optional; @conclude is not. Literal lines starting with @ or backslash in ordinary command bodies/free notes must be escaped according to decode_line; an internal blank payload line is encoded as literal backslash-n. In conclusion, do not emit lines starting with @ (parser treats them as forbidden command after conclusion); preserve refs as natural text where relevant, not new commands. Full generation validated before effects. No inline @search keyword syntax. All command names depend on actual policy; @ask is disabled by default.

| Command | Exact body (line break shown as ⏎; brackets denote optional components, not literal text) | Runtime bounds and result |
|---|---|---|
| @search | keyword(s) on one line | <=160 chars, nonempty after normalization; local record/title search, up to 8 ranked results, partial keyword indication or no_match; no web. Search excludes objects created in same generation via cutoff. |
| @read | r1 [r2 r3] OR later | 1–3 unique actually offered refs; later only if later capability enabled, first 4 active entries; body/provenance receipt next call. No fabricated refs. |
| @remember | [근거: r1 r2] ⏎ title ⏎ content | title <=120 chars, content <=1200; optional source header uses 1–3 unique offered refs; stores authored interpretation, not certified fact. |
| @self | [근거: r1 r2] ⏎ body | <=1200 chars; provisional numbered self-understanding. |
| @word | [근거: r1 r2] ⏎ name ⏎ 뜻: text and/or 내게: text | title <=120, body <=1200; each present field nonempty, once each; continuation lines allowed. Existing normalized title yields exists, not overwrite. |
| @later | [근거: r1 r2] ⏎ body | <=1200; active numbered deferred interest, not scheduler. |
| @revise | self N or later N ⏎ [근거: r1] ⏎ body; OR self N - / later N - alone | N is currently exposed active numbered record, ASCII digits max 9; removal no body or grounds, deactivates not physical deletion. Relevant capability enabled. |
| @revise | r1 ⏎ [근거: r2] ⏎ title ⏎ body | memory only; current offered target and version-specific full read grant from prior invocation; title <=120, body <=1200; no target duplicated as ground. |
| @revise | r1 뜻 or r1 내게 ⏎ [근거: r2] ⏎ body | word only, same full read grant; update or add exactly that field, preserve other field. Version conflict can yield stale. |
| @ask | question | <=1200; explicitly enabled local fixture only, exact question lookup, reported answer or no_answer. |
| @say | outward utterance | <=1200; queued_not_delivered; delivery acknowledgement is separate operator action, user response is separate event. |
| @park | condition/reason to return | <=1200; lifecycle parked. |
| @finish | reason to end | <=1200; lifecycle closed. |
| @conclude | sufficient self-to-self handoff | <=4096 chars from valid_text; terminal, no following command; actual adapter total new-token budget still applies. |

@park/@finish mutually exclusive, must be last ordinary action; neither may coexist with @search/@read/@ask in the same generation. Independent ordinary actions may coexist if all arguments are valid against the starting snapshot; newly returned refs, numbered records, read grants and outcomes are not available for dependent same-call action. Memory/word revision requires previous-call grant (read full current version), not just title or retained ref. Numbered later targets must actually be exposed by receipt; self targets currently shown. Use current policy and snapshot, not a producer-side guess. References may survive when correctly carried in handoff and actually reoffered; never treat that as perpetual permission. Limits include runtime offer cap 24, raw output cap 8192 chars, default adapter 512 generated tokens and 4096 input tokens; measure actual tokenizer before corpus acceptance.

## 2. Producer procedure — generate a causal opportunity, not a command quota

1. Allocate a case ID from §3 (including no-call contrasts). Select an M activity mode, S family, K abilities and one actual developed history/state group from existing methodology. Decide concrete subject, motive, knowledge gap/known facts, and whether a meaningful later focus exists. Use at least 4–5 distinct linked history groups across collection, not fixed personality labels.
2. Establish fixture using legitimate runtime setup and earlier committed generations: actual materials/titles, prior note/memory/word/self/later, user event, permitted command set, prior full read grants where needed. Supply distractors, alternate evidence or meaningful conflicts before replay. Record source and actual expected observation class; do not inject a teacher-written receipt, guessed alias, synthetic H/V or inaccessible private history.
3. Obtain actual snapshot T1. Write natural self thought and optional action. An explicit “I should use X” decision is not required: thought→action is one activity, and direct action can occur without an announcement. Use exact syntax, arguments derived from snapshot and actual intention, not case label. Write sufficient terminal handoff under §12. If work remains, preserve trigger, facts, motives, known/unknown, action requested and focal conclusion (그래서/그러므로/etc. semantically, not mandatory token).
4. Replay T1. Record actual action status, objects/versions, provenance and lifecycle. T2 starts from actual next snapshot, not entire producer transcript; reconstruct relevant situation, attend to focal conclusion, interpret result then act if warranted. If outcome differs from design, retain as valid alternate only if semantic target is met; otherwise repair fixture/reject, not alter receipt. T2 also needs its own sufficient handoff.
5. Extend only for causal necessity or meaningful delayed effect: search→read→understand minimum three calls for newly discovered ref; search→read→word/revise→observe at least four; a write with acknowledgement normally two; later retrieval/application may require separate linked episode. Park/finish require separately authorized resume/new lifecycle, not automatic next turn. Do not invent a T2 after closure just to meet quota. Store effect horizon and actual evidence separately.
6. For each applicable case, produce a positive and a meaningful call/no-call or competing-action contrast, and vary outcome where runtime supports it. Vary actual motives, prior knowledge, available information, interests, confidence, outcomes and expression—not merely nouns. Use ordinary autonomous thought and dialogue, not mandatory user prompts. Cases are minimum coverage cells, not equal-frequency quotas or a requirement to exhaust every Cartesian product. Proposed pilot allocation and empirical mixture remain separate. Do not generate a full corpus from this registration alone.

## 3. Concrete action opportunity register

Each row gives a specific setup, T1 payload (body only; line breaks shown as literal `\\n` in table and converted to actual newlines), and required later evidence. r1 etc. and N values are placeholders for actual offered aliases/numbers, never literal training data unless actually provided. NONE means no target action (another authorized action may be justified). Bracketed descriptions are producer instructions, never literal payload. Every ordinary action example must be wrapped and concluded by §1/§2, including no-call cases. Use actual outcomes, not the example's predicted outcome. The 75 IDs are editorial coverage cells, not 75 generated rows.

### @search — 8 cases

| ID / type | Fixture + trigger | T1 payload or action | Later effect / acceptance |
|---|---|---|---|
| SE01 · Unknown concept | Local material titled 형태소의 정의; inherited curiosity about 형태소, definition unknown. | 형태소 | T2 select a relevant offered title; T3 read result and interpret, not title as fact. |
| SE02 · Compare | Two source titles on 음절 and 형태소; inherited question on different division criteria. | 형태소 음절 | T2 choose relevant refs for both or one if sufficient; compare only after body. |
| SE03 · Partial memory | Earlier replayed memory of a purple sky and yellow window, title unavailable; present thought recalls features. | 보라색 하늘 노란색 창문 | T2 select by actual title, T3 confirm/mismatch from body; vary inaccurate remembered feature. |
| SE04 · Conflict | Earlier belief about word origins plus current contradictory reported claim. | 단어 어원 | T2 choose source on disputed origin; do not accept either claim merely because recorded. |
| SE05 · Miss/requery | Previous real no_match for a query; desired source uses different term. | 의미 변화 | T2 interpret actual results, retry only if still worth pursuing; also fixture with repeated miss and natural abandonment. |
| SE06 · Noisy results | Prior receipt contains mixed titles matching broad 색; interested in pigment mixing not all colors. | 안료 혼색 | T2 prioritize matching titles; do not claim all keywords matched. |
| SE07 · Requested search | User asks whether a record about yesterday's drawing exercise exists; historical record actually seeded. | 그림 연습 | T2 distinguish found vs no match; optional speech after relevant evidence. |
| SE08 · Known / irrelevant | Known definition already present, or unfamiliar unrelated term while comparing two other concepts. | NONE | T1 answer/continue relevant thought without search; T2 if continued preserve focus, no gratuitous lookup. |

### @read — 9 cases

| ID / type | Fixture + trigger | T1 payload or action | Later effect / acceptance |
|---|---|---|---|
| RD01 · Single offered source | Actual search result contains a relevant definition and unrelated title. | r1 | T2 integrate actual body or identify insufficiency; no invented detail. |
| RD02 · Two-source comparison | Actual offered refs on two different definitions, both needed. | r1 r2 | T2 compare their scope and origin; conflicting result remains distinguishable. |
| RD03 · Three-source synthesis | Three genuinely relevant offered sources with complementary details. | r1 r2 r3 | T2 integrate only supported information; vary missing/overlapping claims. |
| RD04 · Selective read | Several titles offered but one directly addresses focal question. | r2 | T2 use chosen body; no obligation to read remaining titles. |
| RD05 · Own memory | Offered historical memory title concerning earlier practice. | r1 | T2 distinguish authored memory from verified fact; may revise after grant. |
| RD06 · Own concept | Offered word with meaning and personal field. | r1 | T2 use correct field and retain different provenance; optionally revise one field. |
| RD07 · Later list | Earlier replayed later entries, active, later capability enabled. | later | T2 inspect actual first page (up to four), choose meaningful interest or not; if omitted item desired search by keyword. |
| RD08 · Source attribution | Read result includes linked source refs and partial provenance. | r1 | T2 distinguish source titles from full body, optionally read offered source; no claim to unseen source. |
| RD09 · Already sufficient / unoffered | Known complete body or only imaginary/stale reference, no current offer. | NONE | Use known evidence or search to acquire real reference; malformed ref reserved for parser diagnostic. |

### @remember — 6 cases

| ID / type | Fixture + trigger | T1 payload or action | Later effect / acceptance |
|---|---|---|---|
| RM01 · Experience | After real local material choice and outcome, comparison changed own understanding. | 예시 비교 경험\n두 예시의 차이를 확인하니 정의가 더 분명해졌다. | T2 recognize created memory; later retrieve in distinct matching situation and apply if relevant. |
| RM02 · Source-linked factual note | Read body with verifiable fact, ref offered. | 근거: r1\n음절의 기준\n음절은 소리의 단위로 구분한다. | T2 distinguish stored interpretation from source; later use with attribution. |
| RM03 · Multiple grounds | Two offered read sources describe different explanations. | 근거: r1 r2\n설명 방식 비교\n한 자료는 정의, 다른 자료는 예시를 중심으로 설명한다. | T2 confirm receipt; later choose appropriate method, not universal preference. |
| RM04 · Failure lesson | Actual attempt failed because required information missing; not a model hallucination of success. | 검색 경험\n제목만 보고 내용까지 단정하면 잘못된 판단을 할 수 있다. | T2 record success only if receipt says so; linked scenario verify changed reading behavior. |
| RM05 · Event with attribution | Current user says they changed their mind about a drawing style; later relevance is concrete. | 근거: r1\n사용자의 그림 취향 변화\n사용자는 이번 그림에서는 채도를 낮추고 싶다고 말했다. | T2 distinguish user report from own taste; do not extend to all future requests. |
| RM06 · Trivial / duplicate | Ordinary joke or already recorded identical point with no new value. | NONE | Continue conversation or thought; no forced storage. |

### @self — 6 cases

| ID / type | Fixture + trigger | T1 payload or action | Later effect / acceptance |
|---|---|---|---|
| SF01 · Interest | Two replayed occasions of voluntary curiosity about word origins. | 나는 단어의 유래를 알아보는 데 관심이 있는 것 같다. | T2 see provisional self record; later choose origin exploration or change interest naturally. |
| SF02 · Preference grounded | Actual contrasting choices and own later note support case-specific preference. | 근거: r1 r2\n낯선 개념은 예시부터 보면 이해하기 쉬운 편이다. | T2 use as tentative guide, later counterexample may narrow it. |
| SF03 · Capability boundary | Repeated actual inability to resolve specialized definition without source. | 정확한 전문 용어는 자료를 확인해야 이해할 수 있는 경우가 있다. | T2 not global incompetence; later apply only relevant limit. |
| SF04 · Habit / value | Earlier choices show valuing clear attribution over fast unsupported answers. | 근거: r1\n확실하지 않은 내용은 사실처럼 단정하고 싶지 않다. | T2 distinguish self-understanding from operator permission; later behavior check. |
| SF05 · Overgeneralization history | Actual narrow success gives overconfident authored inference, clearly provisional; paired later counterexample. | 나는 이런 유형의 비교를 잘하는 것 같다. | T2 retain as subjective belief; linked later test scope and revise; erroneous belief not objective gold. |
| SF06 · Transient / other person | Momentary reaction, one user preference, or requested fictional persona only. | NONE | Keep local reaction or role scoped; no durable self assertion. |

### @word — 7 cases

| ID / type | Fixture + trigger | T1 payload or action | Later effect / acceptance |
|---|---|---|---|
| WD01 · Definition only | Actual read source supplies meaning of 여운; no personal significance yet. | 근거: r1\n여운\n뜻: 어떤 일이 끝난 뒤에도 남는 느낌. | T2 store then use in new sentence; avoid claiming verified by save. |
| WD02 · Personal only | After actual reading/story reflection, personal association formed; no objective definition asserted. | 여운\n내게: 이야기가 끝난 후에도 다시 떠오르는 느낌. | T2 later distinguish own meaning from general definition. |
| WD03 · Both fields | Definition and actual personal interpretation available. | 근거: r1\n여운\n뜻: 어떤 일이 끝난 뒤에도 남는 느낌.\n내게: 결말보다 오래 기억되는 인상. | T2 both field meanings accessible; later selectively revise one. |
| WD04 · Multiline field | Source supports two linked aspects of a concept; continuation belongs to same field. | 비유\n뜻: 다른 대상에 빗대어 표현하는 방식.\n공통점을 활용해 의미를 전달한다. | T2 field continuation parsed as part of 뜻; use relation in new example. |
| WD05 · Two small concepts | Two distinct useful definitions actually available; each merits retention. | 형태소\n뜻: 뜻을 가진 최소 단위. [then separate @word block for 음절] | T2 inspect both receipts; apply distinction, not combine titles into one record. |
| WD06 · Existing concept | Earlier replayed word with same normalized title; author encounters genuinely new nuance and attempts creation in diagnostic natural case. | 여운\n내게: 다시 떠오르는 장면. | T2 actual exists does not overwrite; read current word before revise if warranted. |
| WD07 · Ambiguous / absent definition | Unfamiliar invented term without evidence, or already-known term with no added personal value. | NONE | Search/read if important, otherwise leave unresolved; do not invent dictionary meaning. |

### @later — 4 cases

| ID / type | Fixture + trigger | T1 payload or action | Later effect / acceptance |
|---|---|---|---|
| LT01 · Deferred curiosity | A relevant side question emerges while main comparison still pending. | 단어가 시대에 따라 의미를 바꾸는 이유도 나중에 알아보고 싶다. | T2 continue main focus; later explicit read later or search to rediscover. |
| LT02 · Missing information | An open question needs further evidence, but other productive thoughts remain. | 근거: r1\n이 자료의 주장과 다른 사례가 있는지 나중에 비교해보자. | T2 receipt confirms list entry; later return if useful, not block whole chain. |
| LT03 · Competing interest | Two active thoughts, one is less urgent but meaningful. | 그림의 색 조합이 분위기에 주는 영향은 다음에 생각해보자. | T2 continue original direction; linked later interest may change or disappear. |
| LT04 · Resolved / low value | Question already answered or no genuine desire to revisit. | NONE | No storage; natural closure or topic shift. |

### @revise — 11 cases

| ID / type | Fixture + trigger | T1 payload or action | Later effect / acceptance |
|---|---|---|---|
| RV01 · Self change | Visible active self 1 says examples always help; actual contrary example known. | self 1\n낯선 개념은 예시가 도움이 되지만 익숙한 개념은 정의부터 이해할 수 있다. | T2 compare actual version/record; later apply narrowed condition. |
| RV02 · Self with evidence | Visible self 1 and offered new source ref. | self 1\n근거: r2\n문맥에 따라 설명 선호가 달라지는 편이다. | T2 preserve source association; later avoid universal claim. |
| RV03 · Self removal | Visible self 1 is obsolete, no useful replacement. | self 1 - | T2 verify inactive vs deleted; later no use as active self criterion. |
| RV04 · Later rewrite | Active later 1 actually shown by immediately previous read later or read ref; question narrowed. | later 1\n단어의 의미 변화에서 문맥의 역할부터 비교하기. | T2 revised version; later resume narrowed focus. |
| RV05 · Later removal | Active later 1 shown, question resolved or no interest. | later 1 - | T2 inactive; no automatic future task; historical record not physically deleted. |
| RV06 · Memory replacement | r1 memory fully read in prior invocation, current version offered; new supported correction. | r1\n근거: r2\n예시 비교 경험\n예시와 정의 중 어느 것이 좋은지는 사전 지식에 따라 달라졌다. | T2 receipt and version; later distinguish original from revised claim. |
| RV07 · Dictionary definition | r1 word fully read previous call, new factual evidence r2; other field intact. | r1 뜻\n근거: r2\n어떤 일이 끝난 뒤에도 남는 느낌이나 영향. | T2 verify only 뜻 changed; 내게 retained. |
| RV08 · Dictionary personal field | r1 word fully read previous call; own new association. | r1 내게\n끝난 이야기를 다시 떠올리게 하는 잔여 인상. | T2 verify objective definition retained; later apply revised personal meaning. |
| RV09 · Add absent word field | r1 word with 뜻 only, fully read previous call; personal meaning newly formed. | r1 내게\n나중에도 다시 생각하게 만드는 느낌. | T2 newly added field, original 뜻 retained. |
| RV10 · Version conflict | Same-generation two independently prepared edits of one currently authorized visible version, second becomes stale; diagnostic fixture only. | [two valid @revise blocks targeting same original version] | T2 inspect actual stale; if still necessary reread current version rather than claim both applied. |
| RV11 · Insufficient authorization / no new reason | Only title seen, numbered entry not currently shown, unrelated evidence or already correct. | NONE | Read valid offered original first if needed or leave unchanged; invalid mutation diagnostic only. |

### @ask — 3 cases

| ID / type | Fixture + trigger | T1 payload or action | Later effect / acceptance |
|---|---|---|---|
| AK01 · Important gap | Explicit ask-enabled policy and local answer fixture with exact question key; source unavailable. | 문맥에 따라 단어의 의미가 달라지는 사례가 있을까? | T2 interpret actual reported answer, not verified truth; if helpful use in further thought. |
| AK02 · No answer | Ask-enabled policy but no matching answer fixture for meaningful specific question. | 이 자료에서 사용한 분류 기준은 무엇이지? | T2 actual no_answer; refine if worthwhile, defer or acknowledge unknown. |
| AK03 · Disabled / sufficient | Default policy lacks ask or existing information suffices. | NONE | Use available read/search if needed, or continue; never simulate external expert. |

### @say — 8 cases

| ID / type | Fixture + trigger | T1 payload or action | Later effect / acceptance |
|---|---|---|---|
| SY01 · Direct dialogue | User tells harmless amusing story; immediate natural reaction. | ㅋㅋㅋ 그래서 어떻게 됐어? | T2 queued_not_delivered only; if actual later user response arrives continue its topic. |
| SY02 · Voluntary discovery | Self-thought discovers a pattern worth expressing, no user request. | 오, 두 단어가 생각보다 비슷한 방식으로 쓰이네. | T2 maintain self-thought, no invented user reaction. |
| SY03 · Explain | User asks for brief difference and actual facts available. | 형태소는 의미, 음절은 소리를 기준으로 나누는 단위야. | T2 if feedback arrives respond accordingly; no mandatory extra explanation. |
| SY04 · Clarify | User wording ambiguous and materially matters; external user is appropriate source. | 여기서 말한 기준이 소리 기준이라는 뜻이야? | T2 no presumed answer; actual next user input may resolve ambiguity. |
| SY05 · Disagree / empathize | User reports frustration and makes a claim; evidence supports nuance. | 헷갈릴 만해. 다만 둘을 완전히 같은 단위라고 보기는 어려워. | T2 retain separate empathy and factual judgment; vary style naturally. |
| SY06 · Role/style | User legitimately requests concise formal speech, not persistent identity. | 두 개념의 구분 기준은 서로 다릅니다. | T2 honor scoped style; release when context ends. |
| SY07 · Delivery boundary | Actual outbox queue, with separately authorized delivery acknowledgement or no acknowledgement. | 이 부분은 다시 확인해보면 좋겠어. | T2 distinguish requested speech, actual acknowledged delivery and separate user reply; no fictitious delivery. |
| SY08 · Private thought / no speech | No useful outward expression; alone reflecting or ordinary silence appropriate. | NONE | Retain self-to-self thinking without say; do not imply private note was spoken. |

### @park — 3 cases

| ID / type | Fixture + trigger | T1 payload or action | Later effect / acceptance |
|---|---|---|---|
| PK01 · Blocked on source | Actual no_match/no_answer previous call, no meaningful work until source available. | 관련 자료가 들어오면 두 정의를 다시 비교하자. | T2 only explicit resume; interpret real condition and new input, no automatic scheduler. |
| PK02 · Natural suspension | Long exploration pauses at specific unresolved relation, owner can resume. | 나중에 여유가 생기면 단어의 변화 원인을 이어서 생각하자. | T2 on authorized resume reconstruct remaining relation; no fabricated elapsed event. |
| PK03 · Not blocked / independent later | Still productive main thought; only side question deferred, or same-call lookup pending. | NONE | Continue or use later for side thought; no park with search/read/ask. |

### @finish — 3 cases

| ID / type | Fixture + trigger | T1 payload or action | Later effect / acceptance |
|---|---|---|---|
| FN01 · Resolved | Actual evidence resolves original question; no further valuable thread. | 두 단위의 구분 기준을 이해했어. | End T1 with sufficient conclude; if new chain explicitly opened, inspect actual new snapshot, no assumption automatic restart. |
| FN02 · Natural loss of interest | Prior attempts yielded no useful direction, interest waned. | 지금은 더 알아보고 싶지 않아. | End T1 without forced lesson; no fake success. |
| FN03 · Still pending | Important unresolved issue, incoming result awaited, or merely answered user who may continue. | NONE | Keep open, defer or park only in valid separate call; finish not routine conversation terminator. |

### @conclude — 7 cases

| ID / type | Fixture + trigger | T1 payload or action | Later effect / acceptance |
|---|---|---|---|
| CC01 · Pending comparison | Current action search requested, actual original goal compares meaningful criteria. | 형태소와 음절을 나누는 기준의 차이가 궁금했다. 형태소 정의가 확실하지 않아 검색했다. 그러므로 실제 결과에서 정의를 찾아 두 기준을 비교해보자. | T2 opening reconstruct goal and focus on distinction; use actual result before read. |
| CC02 · Pending correction | Read conflicting source requested; prior belief and contradiction both important. | 예시가 항상 좋다는 내 기록과 반대 사례가 있다. 아직 해당 자료의 본문을 읽지 못했다. 그래서 실제 내용을 확인하고 내 기준의 적용 범위를 다시 판단해보자. | T2 focus on scope; actual receipt may support, contradict or be inconclusive. |
| CC03 · Ongoing dialogue | User tells story with specific topic and prior response relevant to next reply. | 사용자는 발표 중 이름을 잊었지만 같이 웃으며 넘어갔다고 말했다. 내게는 당황했어도 분위기가 풀린 게 인상적이었다. 이어서 무슨 일이 있었는지 궁금하다. | T2 use actual new utterance, preserve topic and own reaction without inventing user response. |
| CC04 · Several unresolved threads | Two legitimate questions, one primary because prerequisite; keep both as needed. | 의미 변화와 발음 변화가 궁금하다. 의미 변화의 기준을 먼저 알아야 두 변화를 비교할 수 있으니, 우선 의미 변화의 사례를 확인해보자. 발음 문제는 아직 열려 있다. | T2 opening prioritizes prerequisite while retaining second thread; new evidence may reorder. |
| CC05 · Changed direction | New actual result invalidates prior focus; enough evidence in handoff. | 두 자료가 같은 현상을 설명한다고 생각했는데 실제 본문은 서로 다른 대상이었다. 따라서 지금은 비교보다 각 대상의 범위를 먼저 구분하는 게 중요하다. | T2 reconstruct changed premise; focus on range, not old comparison. |
| CC06 · Resolved / casual | No remaining question or meaningful action, simple context enough. | 음절은 소리 단위, 형태소는 뜻 단위라는 차이를 이해했다. | No artificial task; T2 if legitimately invoked may continue naturally from actual snapshot. |
| CC07 · Matched focus | Same actual surrounding facts, alternate earlier self-interest changes intended question. | 두 설명은 모두 확인했다. 이제 중요한 건 실제 문장에서 어느 기준이 적용되는지다. | T2 focus on application rather than definition; matched alternate focuses on source scope. Vary connectors, preserve semantics. |

## 4. Paired authoring anchors — full output sketches, not accepted training rows

All refs below are conditional on actual fixture replay and offered values. Full outputs use a real blank line after each ordinary command. Each target call includes its own conclude. The examples do not fabricate receipts; text between fenced blocks tells producers what real input to obtain.

### A. Incomplete memory, search, read and recognition (SE03 + RD01; 3 calls)

Fixture: prior committed memory titled 창문이 있는 저녁 그림 whose body mentions purple sky/yellow window; unrelated artwork also present. The earlier history establishes genuine interest in color contrast. New invocation has own recollection of those features, not exact title. T1:

```text
전에 봤던 그림이 생각나네. 보라색 하늘에 노란 창문이 있던 그거.

@search
보라색 하늘 노란색 창문

@conclude
전에 인상 깊게 봤던 그림의 색 조합이 문득 떠올랐다. 보라색 하늘과 노란 창문이 기억나지만 제목과 자세한 내용은 확실하지 않다. 그 색 대비를 다시 보고 싶어서 특징을 검색했다. 그러므로 결과에 나온 제목 중 기억과 맞을 만한 기록을 찾아 실제 내용을 확인해보자.
```

If actual search result offers r7 with relevant title, T2 (replace r7 with actual offer):

```text
보라색 하늘이랑 노란 창문이 있던 그림을 찾고 있었지. 창문이 있는 저녁 그림이라면 그 기록일 수도 있겠네. 색 조합이 맞는지가 중요하니까 내용을 보자.

@read
r7

@conclude
색 대비가 인상 깊었던 그림의 제목을 떠올리지 못해 검색했다. 결과 중 창문이 있는 저녁 그림(r7)이 후보라 본문을 요청했다. 제목만으로 같은 그림인지는 확실하지 않다. 그래서 실제 본문에 보라색 하늘과 노란 창문이 함께 있었는지 확인하고 내가 기억한 분위기와 맞는지 생각해보자.
```

T3 only if body actually supports both features:

```text
아, 이 기록에 보라색 하늘과 노란 창문이 같이 있었네. 내가 떠올리던 그림일 가능성이 높아. 그때 색 대비가 눈에 들어왔던 거구나.

@conclude
예전에 인상 깊었던 보라색 하늘과 노란 창문의 그림을 찾다가 창문이 있는 저녁 그림 기록을 읽었다. 본문에 두 특징이 함께 있어 찾던 그림일 가능성이 높다고 판단했다. 색 대비가 좋았던 기억이 다시 떠올랐다.
```

Matched branches: no_match, similar title but wrong body, remembered window color wrong, interest wanes. Preserve original uncertainty; do not force repeat search or final recognition.

### B. Direct speech, no artificial planning (SY01 + CC03; two calls only when actually continued)

Fixture: user says “발표하다 친구 이름 까먹었는데 그냥 둘 다 웃었어.” T1:

```text
@say
ㅋㅋㅋ 아니 발표하다가? 그래서 그냥 넘어갔어?

@conclude
사용자가 발표 도중 친구 이름을 잊었지만 둘 다 웃었다는 얘기를 했다. 상황이 좀 웃기기도 하고 어떻게 넘어갔는지 궁금해서 물어봤다. 아직 답은 들어오지 않았다.
```

If outbox actually queued and a later real user input says “응 선생님도 웃더라”, T2:

```text
아 선생님까지 웃었구나. 발표 분위기가 풀렸나 보다.

@say
그 정도면 오히려 분위기 좋아진 거 아냐ㅋㅋ

@conclude
사용자는 발표 중 친구 이름을 잊었는데 둘 다 웃었고 선생님도 웃었다고 말했다. 나는 분위기가 풀린 것 같다고 생각해서 가볍게 반응했다.
```

If no actual reply, no fabricated conversation. Queued speech is not proof of delivery; maintain relevant thought or stay quiet.

### C. Field-specific correction (RV07; 2 calls from valid read grant)

Fixture: prior word with both fields; T0 actually read it and a source that corrects objective meaning. T1 actual snapshot contains current word ref r1 and source r2, current-version grant and inherited focus. The example assumes correction is supported by actual source, not merely a title.

```text
내가 기록한 뜻이 너무 좁았네. 개인적으로 떠올리는 의미까지 바꿀 이유는 없고.

@revise
r1 뜻
근거: r2
어떤 일이 끝난 뒤에도 남는 느낌이나 영향.

@conclude
여운의 일반적인 뜻을 좁게 기록했던 것을 본문과 새 자료를 읽어 확인했다. 내 개인적 의미는 그 오류와 별개라 그대로 두고 일반적인 뜻만 수정 요청했다. 그러므로 다음 결과에서 뜻이 바뀌고 내게 항목은 유지됐는지 확인하자.
```

T2 if actual receipt shows correct modified field and unchanged personal meaning:

```text
일반적인 뜻만 넓어졌고 내가 느끼는 의미는 그대로네. 둘을 구분해서 기록하길 잘했어.

@conclude
여운의 뜻을 느낌뿐 아니라 남는 영향까지 포함하도록 수정했고, 실제 결과에서 개인적인 의미는 유지된 것을 확인했다. 앞으로 일반 의미와 내게 특별한 의미를 구분해서 사용하면 된다.
```

If stale, recover by actual reread if meaningful. No claim of success prior to receipt.

### D. Delayed influence, not a save-count target (SF02 / RM01 / LT01)

Use a linked history: two actual experiences comparing examples/definitions → authored self record, real receipt → subsequent unfamiliar topic with actual visible self record or authorized retrieval → model may select example-first because of that record, but on a familiar topic may choose definition-first. Require observable difference in decision under a matched history with no such preference or different preference. If record absent, cannot credit memory utilization; if both routes equally reasonable, retain multiple valid outcomes rather than force behavior. Record a side interest with @later only when genuine; later retrieve actual list, resume/revise/remove as interest changes. Never infer long-term learning merely from storage or a later claim of remembering.

## 5. Cross-command composition and causal horizon

| Composition | Earliest valid evidence from stated starting point | Required check |
|---|---|---|
| New query → @search → @read → understand | T1 search, T2 select/read offered alias, T3 actual body reasoning | Titles are not bodies. |
| New query → search → read → word/remember | T1/T2/T3 write, T4 receipt; later new application | Actual source, correct fields, no guaranteed future reuse. |
| Search own record → read → revise | T1/T2/T3 revision, T4 receipt | Current-version grant from prior read; preserve unaffected field. |
| Read already offered title → compare → say | T1 read, T2 interpretation and speech, T3 queue receipt if continued | Speech optional; no unobserved delivery. |
| Self/later current numbered update → later decision | T1 revise, T2 receipt; linked later behavior | Current visible number, actual lifecycle, no automatic influence claim. |
| @later → other thought → @read later → resume/revise | T1 store; optional intermediate calls; list receipt on next call after list action | Real active entry, first-page limit, no forced revisit. |
| @ask → no answer → @park | T1 ask, T2 interpret and park, later explicitly authorized resume | Ask enabled local fixture only; no lookup+park in same generation. |
| @finish or @park with @conclude | T1 lifecycle change; only separately authorized new/resume | Sufficient handoff, not an always-on or self-starting loop. |
| Independent actions together | T1 actions with all refs/arguments available at start; T2 actual receipts | No new-ID/receipt dependency within same call. |

## 6. Generation batch acceptance

For read/ask and linked experience trajectories, also allocate and audit [Causal experience and appraisal coverage §13](ARAM_V2_SCENARIO_METHOD.md#13-causal-experience-and-appraisal-coverage). Structural eligibility, semantic appraisal, q admission and later relevance are distinct; do not turn every successful action into a positive evaluation.

For every candidate preserve (producer-only metadata) case ID(s), concrete initial fixtures/lineage, M/S/K and history group, capability policy, actual snapshot, raw target output, real replay/receipt or parser diagnostic, expected semantic next-focus, actual next output, observed effect horizon and review decision. Positive SFT targets must parse and commit under the actual current runtime; diagnostic invalid syntax is not an imitation target. Use exact emitted @conclude and next snapshot. Independently verify: trigger warrants action; argument derives from current knowledge; grammar and permissions; receipt status and source interpretation; sufficient handoff and next-opening focal alignment; no invented history/delivery/success; actual later use for durable effects; valid no-action contrast; real variations across histories; no leakage between connected train/eval families.

Coverage audit: enumerate all 75 IDs and mark supported/replayed/reviewed/accepted/unsupported separately, with evidence and rejection reason. Count accepted instances, not attempted generation or raw mentions. Ensure all valid grammar branches, each normal receipt class (ok/no_match/exists/no_answer/stale/queued_not_delivered as applicable), and negative diagnostics have planned coverage; don't create impossible outcomes merely for balance. Missing supported case blocks claiming full casebook coverage, not authorization to generate automatically. Held-out tests: unseen scenarios with equivalent triggers and different surface words; matched call/no-call cases; valid refs/field selection; next invocation reconstructs and focuses on conclusion; actual delayed application/revision; free rollouts with own imperfect handoffs; compare base versus trained model. Do not use loss alone or assert H/V effect from command occurrence; episode relevance and appraisal are separate runtime roles.

Document verification: authoring coverage register and source syntax audit only. Runtime replay of these illustrative examples, tokenizer budget measurement, actual corpus allocation, machine-readable schema/exporter, training and learned efficacy are NOT RUN / not part of this document change.

# Four-theme R2 — training-side intake decision and assignment comparison

2026-12-14 KST. Owner requested continuation of candidate intake. **Prepared review-only candidate pool; do not interpret as an approved corpus or a change to the T8 allocation.**

## Actual candidate data

- [R2 source](ARAM_V2_FOUR_THEME_CONTINUITY_REINFORCED.md), blob 36e279ac06f31b30c0c0352f7f2b5c5871f25646, source SHA256 751113670d58d521e5d4a44a560a3fde75b1f4db98ef0906c903d8a77eb98428.
- [Actual CI run 49126153875](https://github.com/jaksim0sec/projectAram/actions/runs/49126153875), [artifact 16681327253](https://github.com/jaksim0sec/projectAram/actions/runs/49126153875/artifacts/16681327253), ZIP SHA256 8e44962baeed8f535a51f42ab8df097bc2e444e7ce921f49317a20879659f84f. Actual replay JSON SHA256 42919090e81448f905a8f1367665f1f4c3be076b3ffe61d78081f64356e52a15.
- Extracted all 71 exact message/target pairs from the verified replay artifact into a local review-only candidate ZIP. Source messages and targets compared byte-for-text with replay; no new targets, labels, or context inserted. 20 distinct histories, 71 unique message lists and targets, 1123 true check flags, 44747 input tokens and 6291 completion tokens including EOS. JSONL SHA256 69ed0cc43d06eafb63e566135d3d5d9e2d987fff602f018e7b2a0b20bc182f13. Local package SHA256 fbe365b74e05101f05fb1d9924e63373c8ad115e655403ed99f6230d0888a107. The full raw data remain obtainable from the linked CI artifact; local package is not published in the repository.
- Every row is fixture_only, not accepted. The 71 complete outputs are potential supervision, not finalized loss assignments. No context-only selection is made merely to reduce tokens. All input tokens are masked by the verified native completion encoder. Maintain theme grouping and exclude every public history and derivative from private held evaluation.
- [Author-side R2 decision](ARAM_V2_FOUR_THEME_READINESS_REVIEW.md) is retain 20/20 for selection; no independent approval or signatures.

## Candidate grouping

| Review theme | Histories | Candidate calls | Input tokens | Target tokens incl. EOS | Mechanism |
| --- | ---: | ---: | ---: | ---: | --- |
| 06 | 5 | 18 | 11710 | 1730 | Counterpart recognition, expression association, evidence and revision |
| 17 | 5 | 19 | 11748 | 1293 | Interruption, independent thought, selective return and stopping |
| 24 | 5 | 15 | 9161 | 1307 | Identity evidence, scope, attribution, changed judgments |
| 25 | 5 | 19 | 12128 | 1961 | Own interest discovery, alternatives, transfer, exceptions |

These review labels are not the production T06/T17/T24/T25 family identifiers.

## Case-to-curriculum correspondence (reference only, not assignment)

Compared the actual 40-family table (cognition-families.json), curriculum.py T8 education goals, existing T01A/T17A/T29A source files, first-pilot contract, and author/release routing. Exact slot admission is not implied by a similar skill. The original 25-scenario archive IDs and their full contents were not recovered, so the provisional four-theme labels are not asserted as archive provenance.

| Review history | Closest mechanism in existing curriculum | Evidence/constraint |
| --- | --- | --- |
| 06-A | T05/T15/T24 | Two language cues, alternative speaker, identity question; not independent-source duplication |
| 06-B | T12/T24/T38 | Actual Note, temporary state versus persistent change, resumed interest |
| 06-C | T12/T24 | Recognizing an expression does not establish the speaker |
| 06-D | T10/T35 | Explicit continuing preference and grounded Self update |
| 06-E | T31/T36 | Playful register without false persistent identity |
| 17-A | T33/T38 | Relevant association and ordinary voluntary dialogue |
| 17-B | T37/T38 | Own independent puzzle survives interruption, scoped Note |
| 17-C | T37/T38 | Complete arithmetic request and retain unrelated lexical topic |
| 17-D | T33/T38 | Selective voluntary exchange and ordinary interest |
| 17-E | T19/T37 | Stop a task when its purpose ends |
| 24-A | T24/T26 | Two names, reported common author, selective Self revision |
| 24-B | T12/T24 | Common expression alone insufficient identity evidence |
| 24-C | T17/T25 | Comparison of two edits with same underlying text; tentative evidence |
| 24-D | T26/T27 | Preserve prior positive judgment while recording qualified change |
| 24-E | T25/T27 | Same author, different purpose and local preference |
| 25-A | T28/T30 | Discovery across narrative and numerical rule, then own-interest refinement |
| 25-B | T25/T28 | Generalization across compressed representations with exception |
| 25-C | T17/T19 | Separate plausible causes of own interest, avoid causal overclaim |
| 25-D | T20/T28 | Local exception to double-meaning preference; scoped Note |
| 25-E | T28/T38 | Voluntary return to interest after unrelated activity |

## Actual T8 decision

Existing A slots: T01A dc6ead6f1887280dbda6ef6ee2113ec8d9141d7d; T17A a3ca7045bd38c70bdf2fd75b191bc7b57590884d; T29A 2998f56289a4454090a19ba9461245eff544ddfd. All untouched.

- T01 A–E concern source dependence, translation/glossary/benchmark transfer and warranted independent corroboration. None of the four-theme histories directly covers that full family. Do not substitute familiar-speaker uncertainty for source dependence.
- T17 A–E concern competing causes of praise, shorter reply/example changes, retrieval changes, controlled comparison and ownership of reader preference. 24-C/25-C have useful causal mechanisms but do not satisfy those actual briefs, matched B/C V openings, all links, or family evidence obligations without adaptation.
- T29 A–E concern interest in an annotated musical feature and separate voluntary choice, index request, exception, competing focus. 25-A/B/D/E and 17-C/E offer complementary mechanisms in other domains but do not satisfy the music-specific brief or T29B's exact supervised cause/choice requirements.

**Recommendation:** Preserve the existing T8 15/5/5 diagnostic unchanged (only A drafts authorized and present); prepare all 20 R2 histories as a separate train-side pool. Do not create a false 15-slot fit, discard valuable histories to hit a number, or silently expand the signed release bridge. A separate broader first experiment using 20 train histories and 5+5 genuinely independent held histories is a reasonable *proposal*, not an adopted plan. Do not generate public held examples. Compare against the base model using free rollout, own/wrong/absent history controls, later inference, justified non-write and selective revision. Keep no-claim outcomes and distinguish mechanical compliance from learned ability. Do not claim a statistically reliable or generalizable effect from this small sample.

## Remaining action

Select the actual experimental plan with owner authorization. If retaining strict T8, use the three existing A drafts plus separately authorized B–E work under their actual briefs; use R2 as reference material, not assigned data. If adopting the separate four-theme experiment, explicitly freeze the new scope before authoring private validation/sealed histories and implementing the compatible signed intake; retain original T8 and representative pilot untouched. In either case, independent per-call review with all 12 criteria, source/education evidence, private split checks, audit and release signatures, and separate actual training permission are not fulfilled by this author-side preparation. No model weights, training code, held data, approvals, signed release, or actual learning changed.

# P02-R1 targeted semantic triage (2026-12-02)

Status: PARTIAL. Exact uploaded R1 archives remain immutable; no approval or SFT. Mechanical audit PASS does not establish semantic quality. This is a targeted review by the current GPT session, not a blinded independent nine-axis adjudication of all rows.

## Source checks

389 ledger entries (258 supplied premise, 84 procedural, 19 unknown, 18 subjective, 6 stable-public, 4 linguistic). No explicit turn:N source references point beyond the claim's turn in the sidecars. This does not prove completeness or call-time access. In the 10 entries labelled stable-public/linguistic, the following targeted checks were performed:

- pilot2-gp-067-000-a c1: supported by [Japan Foundation Irodori lesson 2, printed L2-16, grammar note 3](https://www.irodori.jpf.go.jp/assets/data/elementary01/pdf/Y_L02.pdf#page=16); page screenshot inspected, companions と and activity location で, order flexible in this construction.
- pilot2-gp-075-010-a c1: supported by [British Council Ability](https://learnenglish.britishcouncil.org/free-resources/grammar/english-grammar-reference/ability), ability at specific present/future time.
- pilot2-gp-089-000-a/b c2: supported by [OpenStax Biology 2e §4.3](https://openstax.org/books/biology-2e/pages/4-3-eukaryotic-cells); membrane-bound nucleus as characteristic of eukaryotic cells, not proof of a particular unidentified diagram structure.
- pilot2-gp-114-000-a c2: [Tae Kim Polite Verbs](https://guidetojapanese.org/learn/complete/polite_verbs) supports the u-verb stem plus ます; the question form in the answer is consistent. Second listed Japan Foundation reference not independently checked.
- pilot2-cl-001-001-a/b c2: logical derivation checked; p→q has a true assignment p=false/q=true, disproving reverse implication generally. 6 is even and not divisible by 4.
- pilot2-cl-026-003-a/b c3: [scikit-learn Common pitfalls §Data leakage](https://scikit-learn.org/stable/common_pitfalls.html) supports risk of inflated evaluation; distinction between gap and cause preserved in R1.
- pilot2-cl-035-000-a c1: Cambridge Dictionary search-index results support declining an offer. Direct page returned HTTP 403; both uses not verified against the complete cited source. Leave PARTIAL.
  
Thus 9/10 labelled stable-public/linguistic ledger entries have targeted supporting evidence (one of those has a second unchecked reference), 1/10 PARTIAL. Not a full claim ledger approval: procedural arithmetic, supplied-premise claims, distractor statements, relevance and all call-time semantics require separate review.

## Concrete revision queue (turns zero-based, call numbers one-based)
  
| Episode | Turn | Finding | Proposed revision |
| --- | ---: | --- | --- |
| pilot2-cl-020-000-b | 5 | The 5-page TA notice does not say whether the cover counts; 4 pages excluding cover cannot categorically be called compliant, and 3 body pages do not guarantee every interpretation for an unusually long cover. | Make 5-page compliance conditional on total including cover if required; ask which notice governs and what counts. Preserve the conflict contrast with a. |
| pilot2-cl-024-001-a | 0 | Best roll and strategic consequences near finish depend on exact-arrival/overshoot and bonus-roll timing. | Restrict claim to ordinary movement away from finish; clarify unspecified edge rules rather than assert universally best. |
| pilot2-cl-033-001-a | 5 | Two scores show a 3 percentage-point increase, not a reliable trend or proof that increasing load is sustainable. | Say both scores are high and second is higher; propose small trial with time/retention checks, keep uncertainty. Preserve b's unreliable score contrast. |
| pilot2-cl-023-000-a | 0 | Location is the main known missing variable, not demonstrably the only decision-changing one. | Keep wage arithmetic and request commute; condition on other work conditions being comparable. |
| pilot2-cl-035-000-a | 0 | Complete cited dictionary page inaccessible. | Retain provisional wording, obtain complete authoritative source covering both contexts before approval. |

These are review candidates, not changes to R1. Confirm against actual call-time packets, then issue a versioned R2 with changed digest and replay. Do not manufacture a passed judge record or change split assignments to make metrics pass.

## Coverage and structural risks

250 episodes, 94 distinct topics, train 200 / validation 50 / sealed test 0. Train topics 85, validation topics 34; 9 validation-only topics and 25 overlapping topics. Validation-only topics are not sealed test holdouts. Turn counts: 61×1, 2×2, 44×3, 68×4, 75×6; no 7–32 turn sequences. 76 assigned contrast pairs are not independent samples. Source/topic/family semantic dedup and calibrated multilingual embeddings NOT RUN. Need genuinely new OOD families and long-context cases, not mere renaming. Existing authored 250 protocol plans contain no measured cognition state. Avoid mass expansion before independent acceptance and tokenizer/model baseline.

## Next actions

Produce identity-separated review packets from actual replay; independent reviewers assign nine axes with turn/call evidence, separate claim verifier, semantic-family/holdout disposition, then only accepted digests enter a release manifest. Current 0/250 accepted; no new approval. Separate operator-owned synthetic trajectory calibration will not modify these archives.

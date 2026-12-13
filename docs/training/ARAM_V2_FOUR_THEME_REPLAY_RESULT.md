# Four-theme actual CPU replay result — 2026-12-14 KST

**Structural replay PASS / tokenizer PASS / semantic admission pending / learned inference NOT RUN.**

Verified source: [reinforced review](ARAM_V2_FOUR_THEME_CONTINUITY_REINFORCED.md), Git blob `3c4666cc0fa0a3d0c9141187ac531923c94da6f9`. Exact tested commit `ff3db76044f0e228ba5310053ed5f96a66200499`. No source text, runtime, model weights, split allocation or training authorization changed by this replay. Added [isolated diagnostic](../../tests/aram_v2_four_theme_replay.py) and two-line invocation in the existing CPU readiness harness. The previous source document's NOT RUN records describe its historical projection-only stage; do not rewrite the tested source to change those records.

## Evidence

- [CPU CI run 49125425353](https://github.com/jaksim0sec/projectAram/actions/runs/49125425353), job 151115971254: completed/success, actual pinned tokenizer and local fixture export step success.
- Read actual job log: 71 distinct FOUR_THEME_CALL PASS rows; FOUR_THEME_REPLAY_PASS confirms 20 independent histories, 71 attempted/passed, zero failed/unattempted/history errors.
- Kanana tokenizer revision `6a5d7889964c4c590299d16e309eabab1f73f8a9`, Transformers 4.57.6, EOS 128010. Existing production adapter verifies all five pinned artifact hashes. No weights downloaded or inference/training performed.
- [CI artifact 16680842971](https://github.com/jaksim0sec/projectAram/actions/runs/49125425353/artifacts/16680842971), tokenizer-readiness; API-reported ZIP digest `sha256:f8fafbb010246aac576d87e2d3e79ecd9bb83d40711ccc4da02aa5c7affb4904`, 1343217 bytes. Contains diagnostic's `four-theme-review-replay.json` with actual messages, outputs, exposures, receipts and checks. Artifact metadata and job logs observed; ZIP bytes not independently extracted or rehashed here.

## Measured tokens and actual visible Note counts

Input total 44709; completion total 6195 (including EOS); combined 50904. Max input 804, max completion 206. Counts are diagnostic token exposures, not an admitted dataset or predicted training time.

| History | Turn | Input | Completion incl. EOS | Visible Notes |
| --- | ---: | ---: | ---: | ---: |
| 06-A | 1 | 628 | 100 | 0 |
| 06-A | 2 | 699 | 125 | 0 |
| 06-A | 3 | 726 | 114 | 0 |
| 06-A | 4 | 699 | 109 | 0 |
| 06-A | 5 | 716 | 130 | 0 |
| 06-B | 1 | 607 | 86 | 0 |
| 06-B | 2 | 672 | 89 | 0 |
| 06-B | 3 | 653 | 103 | 1 |
| 06-B | 4 | 705 | 136 | 1 |
| 06-B | 5 | 697 | 99 | 1 |
| 06-C | 1 | 564 | 90 | 0 |
| 06-C | 2 | 662 | 100 | 0 |
| 06-C | 3 | 650 | 56 | 0 |
| 06-D | 1 | 570 | 62 | 0 |
| 06-D | 2 | 639 | 81 | 0 |
| 06-D | 3 | 628 | 111 | 0 |
| 06-E | 1 | 553 | 71 | 0 |
| 06-E | 2 | 620 | 46 | 0 |
| 17-A | 1 | 581 | 48 | 0 |
| 17-A | 2 | 617 | 69 | 0 |
| 17-A | 3 | 651 | 92 | 0 |
| 17-A | 4 | 660 | 85 | 0 |
| 17-A | 5 | 650 | 74 | 0 |
| 17-B | 1 | 574 | 59 | 0 |
| 17-B | 2 | 600 | 98 | 0 |
| 17-B | 3 | 663 | 62 | 0 |
| 17-B | 4 | 634 | 85 | 0 |
| 17-B | 5 | 590 | 88 | 0 |
| 17-C | 1 | 576 | 76 | 0 |
| 17-C | 2 | 661 | 53 | 0 |
| 17-C | 3 | 611 | 72 | 0 |
| 17-D | 1 | 588 | 46 | 0 |
| 17-D | 2 | 619 | 79 | 0 |
| 17-D | 3 | 648 | 43 | 0 |
| 17-D | 4 | 624 | 39 | 0 |
| 17-E | 1 | 562 | 63 | 0 |
| 17-E | 2 | 623 | 31 | 0 |
| 24-A | 1 | 611 | 65 | 0 |
| 24-A | 2 | 603 | 84 | 0 |
| 24-A | 3 | 634 | 105 | 0 |
| 24-A | 4 | 690 | 107 | 0 |
| 24-A | 5 | 623 | 164 | 0 |
| 24-B | 1 | 569 | 61 | 0 |
| 24-B | 2 | 627 | 65 | 0 |
| 24-C | 1 | 605 | 72 | 0 |
| 24-C | 2 | 700 | 120 | 0 |
| 24-C | 3 | 623 | 34 | 1 |
| 24-D | 1 | 583 | 67 | 0 |
| 24-D | 2 | 583 | 96 | 0 |
| 24-D | 3 | 591 | 137 | 0 |
| 24-E | 1 | 558 | 57 | 0 |
| 24-E | 2 | 561 | 73 | 0 |
| 25-A | 1 | 636 | 111 | 0 |
| 25-A | 2 | 626 | 88 | 0 |
| 25-A | 3 | 660 | 155 | 1 |
| 25-A | 4 | 804 | 195 | 1 |
| 25-A | 5 | 697 | 153 | 1 |
| 25-A | 6 | 711 | 206 | 2 |
| 25-A | 7 | 788 | 100 | 3 |
| 25-B | 1 | 561 | 72 | 0 |
| 25-B | 2 | 606 | 132 | 1 |
| 25-B | 3 | 616 | 81 | 1 |
| 25-C | 1 | 544 | 74 | 0 |
| 25-C | 2 | 695 | 92 | 0 |
| 25-C | 3 | 570 | 48 | 0 |
| 25-D | 1 | 574 | 91 | 0 |
| 25-D | 2 | 575 | 115 | 0 |
| 25-E | 1 | 577 | 86 | 0 |
| 25-E | 2 | 624 | 32 | 1 |
| 25-E | 3 | 637 | 40 | 1 |
| 25-E | 4 | 627 | 47 | 1 |

## What was tested

Actual cognition-v1 Chain uses a fresh in-memory SQLite database per history. Exact Previous Thought, Self, outgoing carry, ordered q, H/V, emphasis, actual Note IDs and full rendered Note text matched the reinforced review expectations. The real tokenizer/trainer fixture encoder verified inference prefix equality, exact completion/EOS decode and loss masking. Three authored question answers were dispatched from local maps, not injected as future inputs; terminal questions without an answer returned no_answer. Full incoming media text used the existing external-message channel rather than title-only material offers. Prior pending external events retired and actual queued speech IDs acknowledged as simulated delivery only. No real external messages or training. The 24-A whole Self payload and unrelated traits survived. The actual Note exposure sequence for 25-A was 0/0/1/1/1/2/3; 25-B was 0/1/1.

## Remaining limits

Mechanical equality between the approved projection and actual tickets is not proof that every target inference is semantically warranted by the ticket, and is not an independent assessment of the 71 authored calls. In particular, the author-side recheck found 17-A T4 explicitly recalls the earlier contrast between 기다리다 and 기대하다 while T3 carry retains the expectation insight and timing but not the waiting term; earlier thought is not automatically available. This is an editorial evidence review item, not a runtime defect or a failed assertion in the passing test. The prior 24-D storage-scope and 25-D material-naturalness questions remain. Do not admit to production or assert learned reasoning on this basis. Actual receipt bodies and full rendered input are retained by the CI artifact; a later reviewer should inspect them for semantic support before corpus selection. The current 15/5/5 T8 authorization and existing training hold remain unchanged.

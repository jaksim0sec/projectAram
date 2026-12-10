# Aram V2 — Subject and Expression Dictionary v1.0 registration

2026-12-10 · Owner requested registration of the finalized v1.0 generation-reference package. This is dictionary version 1.0 for V2 authoring, not the historical V1 training corpus, a model revision, a replacement of the V2 scenario rules, or permission to produce or train a corpus.

## Artifact identity and availability

- Exact archive: `aram_dictionary_v1.0.zip`, 266107 bytes, SHA-256 `87ca4c8b00164773ab67de47dcf577ce44f33acc2859548fdc36b871453b6ada`.
- **Registration: metadata only.** The actual ZIP is available as the conversation artifact, not as a Git blob. Repository upload remains PARTIAL / pending. The execution environment could not resolve github.com; the connected GitHub write interface accepts text/base64 payloads, not the local archive path. Do not treat this manifest as an available local corpus or silently regenerate the original.
- Intended repository intake location (proposed): `data/references/dictionary-v1.0/`. Preserve the exact archive and check its SHA-256 before unpacking; confirm the internal SHA256SUMS.txt before use. Keep previous versions and review indexes.
- `subject_dictionary.jsonl`: 1950 unique topic seeds, 74 populated taxonomy codes; SHA-256 `f03207cab1e59f352c7cb860519e8906e53b4ebe99215d76c7996241e8dd0d45`.
- `expression_dictionary.jsonl`: 512 unique editor-selected forms, 13 functions; SHA-256 `558ca6f2bba6933cf2f71f4925af8b6ef6fa68e272a923ad0adc2d5210eff612`.
- `generation_contract.json`: SHA-256 `fe037bac76a5100541fa5dc7e912bae8918d3ac7363f55d7d6abf164c15d0f43`.
- `validation.json`: SHA-256 `09aa02641bda9ab630355aab711cf71e579cbb58e00aa8f1749565a66f3b753f`.

## Producer use

Read [V2 data rules](ARAM_V2_DATA_RULES.md), [scenario methodology](ARAM_V2_SCENARIO_METHOD.md), and the governing charter and final runtime contract first. The dictionary is producer-only optional context, not new model-visible fields or mandatory phrases. Establish the situation Aram actually encounters first, as specified in [§15 — Aram-experienced situations and reactions to evaluation](ARAM_V2_SCENARIO_METHOD.md#15-aram-experienced-situations-and-reactions-to-evaluation); select topics and expression functions only as supporting material for that context; do not force surface wording, fixed temperament, repeated reasoning markers or a prescribed conclusion. Prioritize ordinary life, subjective experience and interpersonal activity. Preserve the editorial technical caps (computer/internet 44, architecture 33, science/technology 87); exclude obscure company names and narrow technical subtypes. Preserve source and review flags; a topic seed is not a verified factual assertion.

The separate `aram_style_reference_v0.1.zip` is a nonnormative Korean style reference for the bright-personality group only (28 monologues and 10 dialogues), not a universal cognitive pattern or direct SFT rows. Its original archive is not committed here either.

All dictionary entries remain generation_seed / training_allowed=false. Use only for separately authorized scenario drafting; retain independent review, family-disjoint holdouts, safety, privacy, rights and joint selection gates. No training, runtime/provider changes or new scenario production follow from this registration.

## Lineage and evidence

The archive README records 1258 retained prior candidates, 444 additional Wikidata candidates and 248 additional exact Wikipedia titles. Expressions are an editorial starter set, not a representative extracted corpus. 83 ordinary forms coincide with a supplied emotion lexicon; its original ratings are excluded pending rights confirmation. Raw Wikidata response replay, full semantic audit, and gated NIKL corpus enrichment remain NOT RUN. The prior archive reports source and duplicate checks; this registration directly reopened the ZIP, checked its byte length and SHA-256, and ran unzip integrity successfully. No actual model training or new scenario generation was performed. GitHub archive upload remains PARTIAL, independent semantic quality and repository CI NOT RUN at registration.

## 2026-12-10 — original archive recovery (TRAIN-001/T2)

Recovered exact 266107-byte archive from the owner's Library. Outer SHA-256 matches registration; ZIP CRC and all 15 internal SHA256SUMS entries PASS. Actual subject/expression JSONL byte hashes and row counts match the registration; all 2462 entries explicitly have training_allowed=false. Original bytes are available again in Library; no Git upload, production ingestion, semantic approval or corpus generation performed. See [production readiness audit](ARAM_V2_PRODUCTION_READINESS.md).

Original archive integration: `training/aram_v2_dictionary.py` verifies original bytes and entry IDs; local exact-blob test PASS for registered archive, and source linkage/no model-visible seed leakage fixture PASS in CI 48489594479. Place the original ZIP in references/aram_dictionary_v1.0.zip in an authorized workspace; no archive committed to Git, and no production data created.

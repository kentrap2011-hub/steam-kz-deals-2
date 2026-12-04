# Russian description identity incident — 2026-12-04

## Evidence and scope

User reported Clue/Cluedo (App_2506480) displaying Tomb Raider: Anniversary. The exact wrong description is in the accepted cache and the historical worker submission itself; it is not a frontend mapping error. The source request identifies Clue and its board-game deduction text. The worker echoed correct identifiers and source hashes but substituted content from another request.

- Before: 815 unique cached requests/AppIDs, original cache blob `306bf05d09d2e4f5fb3efff58b359d1f9b0242c9`.
- Reconstructed original queue requests for every one of the 815 records using the seven pinned queue commits recorded in `config/russian_description_translation_rejected_bindings.json`. All 815 source hashes, request identities and echoed source fields were verified; no identity mismatch.
- Prior 100-row submission: `f288cbc16f47f33c2bd7b76f1c5cb37df9550023` (`data/ai_inbox/russian_descriptions/manual-one-shot-2d91a74ce638.json`).
- Next 100-row submission: `ce561d682f5590ab077d40ce3f4fd074cf933263` (`data/ai_inbox/russian_descriptions/manual-one-shot-7f2b1c9d84e5.json`).
- Ingest: `f10ab31eaaa7155ecf5d201e0df93f3304d95248`, accepted 2026-10-07T19:10:13.933742+00:00.
- Positions 0–19 of the latter checkpoint were consistent with their own sources; positions 20–99 all had their best previous-checkpoint normalized word-set match at the **same position** (54 exact text copies and 26 variants; similarity at least 0.49). Clue is index 37, donor App_8000.
- Whole-cache duplicate scan and cross-AppID/different-source-hash word-set Jaccard scan at 0.65: 54 exact duplicate groups; 80 near/exact pairs, 79 involving this incident, only remaining pair outside the incident was TAISHO x ALICE episodes 1/2, legitimate related descriptions. Manual title/source and translation-opening review also performed. This does not constitute a proof of universal bilingual semantic accuracy; subtle or novel unrelated text substitutions cannot be conclusively ruled out by deterministic replay detection.
- At inspection the current visual contained four confirmed wrong summaries (Clue, Ys Origin, Castlevania Mirror of Fate, SteamWorld Dig). Trine summary was already null. The exact list of 80 affected bindings and evidence donor IDs/fingerprints is in the manifest.

## Repair

Removed only the 80 exact rejected entries on the PR branch: 815 -> 735; compared every surviving object against the baseline, zero modifications. Existing ingestion timestamp preserved. No replacement translations invented or manually written by the ordinary developer/operator chat: canonical execution ownership forbids that. The rejected requests are cache misses, not permanent translation diagnostics: the existing GitHub scope producer can prepare them again when in active scope, and direct official Russian text takes precedence. Correct results for the same request are permitted. Current visual/status/queue are not manually modified; after merge the existing build and normal scope refresh/translation cycle must regenerate and publish. Verify fresh live readback and recovery queue separately; no claim that live Pages or 80 replacement translations are complete yet.

## Prevention and validation

- At ingest, check known bad fingerprint and similarity to its documented donor. Reject exact cross-app reuse with different source hashes, including within a single submission, and cohorts of three distinct near-copy targets/donors before any write or inbox consumption. Identical source hashes are exempt; isolated unknown fuzzy similarity alone is not rejection.
- Cache lookup also refuses known revoked text, including known donor replay.
- Both semantic-worker contracts require per-record exact-source meaning verification before serialization and submission. No new recurring tasks or retry machinery.
- Tests cover actual Clue incident, poisoned-cache miss, source queue eligibility, correct fixture recovery, entire ingest atomicity, same-source allowance, within-submission replay, cohort behavior and canonical cache invariant. Existing ownership CI paths extended to the manifest. No changes to ranking, game analysis, UI, prices or schedules.
- Residual limitation: lexical detector cannot prove arbitrary single-result semantic faithfulness. A suspicious result requires review; no auto-rebinding.

No self merge.

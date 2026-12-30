# CHAT 1 — Deep Lite: six calendar months and actual top-100 bundle priority

Task `deep-lite-six-month-top100-queue-20261229-01`; registration #1023 open, exact HEAD `1c4faca3c595b90e993225ada3ed76630df1c5ab`. START scope: read task, CHAT_PROTOCOL, CHAT_CONTEXT, PROJECT_RULES, PROJECT_DECISIONS, PROJECT_ROUTES, director/worker protocols, execution ownership and Deep Lite contracts, merged #1012 and #1014 and #1010/#1014 reports. No duplicate active source task found. Initial main `6cd3ef73e089eca124b1c0546f358982bf7973ed`; refreshed main `09b14da75d7b05a5f3a158b809ef8cbac45e1021` (9 commits ahead, only data changes; source exact blob hashes confirmed). Registration remains pending: no main/shared handoff write, no production or merge. Report resides in source branch pending director acceptance, not falsely claimed written into main.

Last checkpoint UTC: 2026-12-30T03:37Z. Lifecycle: SOURCE_IMPLEMENTED_AWAITING_EXACT_HEAD_CI_AND_DIRECTOR_REVIEW. Next: review exact PR and CI, read actual dry-run log, then consider production after merge and confirmed pause.

## Diagnosis and implementation

Old `deep_lite.py::repeat_required` only checked a distinct proven App sale and semantic profile change; old `build_work` sorted all eligible bundle members ahead of every standalone irrespective of the selected offer ranking. The canonical V3 view is `data/production/visual/current.json#purchase_v3_view` (not any old top-level family projection, alternatives or cached ranking lookup); use `purchase_v3_publication.verified_diagnostic_cards`, available V3-only status, original seal/hash, matching current binding, exact observation hashes, matching member observation, freshness and expiry. Require exact typed multi-game inventory and compatible game title/current member route. Stale/unverified/mismatched sources cannot create top-100 priority. No claim that unknown rank is non-top; scope/rank ambiguity stays explicitly unpromoted. Standalone also in non-top bundle stays in ordinary group. Stable within groups: never analyzed first, prior order otherwise; ambiguous duplicate AppID keeps original identity order, existing reservation writer deduplicates. Existing eligibility and private history reuse remain unchanged.

`config/deep_lite_contract.json#queue_policy` is the canonical live policy; six calendar months in Europe/Samara, month end clamp, leap/year/timezone-aware exact instant; latest definitive accepted result, no timer for first or only-insufficient eligible input; unknown/future dates do not authorize repeat. Existing two conditions remain mandatory, and protected receipts/old score and independent proof are unchanged. Calendar deferral preserves a compatible accepted result without consuming changed-profile new-sale proof; no historical receipt reinterpretation. Updated PROJECT_DECISIONS. No new analyst duties, commercial claims, UI/scoring or schedule changes. The validation workflow change is read-only CI reporting and invariant checking, not production scheduling.

New canonical preview may classify a calendar-deferred ordinary definitive result only with positive new-sale relation, exact accepted-item binding, retained compatibility, and absence from canonical broad work. Existing reviewed prune transaction, pause gate, no pending JSON, exact base/hash checks, immutable retired bytes, original late intake and non-force persistence are retained. No production delivery/prune was performed.

## Pinned actual census and in-flight evidence

| Metric | 6cd3ef7 | 09b14da |
|---|---:|---:|
| Persisted broad work | 419 | 420 |
| First (no state history) | 84 | 84 |
| Only insufficient | 0 | 1 |
| With definitive history younger than six months | 335 | 335 |
| Ready reserved manifests | 18 | 18 |
| Unique ready AppIDs | 542 | 542 |
| First in ready | 84 | 84 |
| Only insufficient in ready | 1 | 1 |
| Ready with definitive younger than six months | 457 | 457 |
| Broad/ready overlap | 419 | 420 |
| Ready absent from broad | 123 | 122 |
| Pending result JSON | 0 | 0 |

Current state blob 47d2869ab17a0e39e94b9a928c1b3a4558fc95f8 (2480 results, 1946 distinct AppIDs, 1945 definitive; earliest definitive Dec 2). Current broad blob 4d910f77719f8f48d95c6e63f183b546b870a816; source 9a8c9c55f7ca75e04f5ff3ee505afce415d82e3d; visual e278c4fa2c8cad2dd9b7f763db0d779d868356c9. The 335 repeat rows are a history census, not independently re-proven eligible/obsolete classification. Within current persisted broad and reserved, one private AppID each; actual V3 top-100 group counts are not inferred from that. The connector cannot return the 8MB single-line sealed visual (Transport closed); direct git clone was not authenticated. Actual canonical recomputation is instrumented in existing exact-head CI: `DEEP_LITE_QUEUE_POLICY_ACTUAL_DRY_RUN` prints exact checkout, clock, source/state/visual blob, before/after counts, three groups and unknowns, ready overlap and pending. No claim yet this ran or that predicted 85 broad rows is exact. This limitation also means complete real original-proof revalidation is pending CI.

Active Page page_ef8e67ffb10081919a9764ed022af51d exact immutable reserved #23, manifest 9f8303ad26982372e296ad8ec4550f271eacfcb01b4f450faa74f639d6e19756, 16/40 saved at first inspection, 33/40 saved at second; all 40 first-time at latest main. Other ready assignments are potentially started, no never-started attestation, no exclusive pause. No Page edit. No current queue cleanup safe now: active analyst is/was progressing; do not interrupt, replace or discard. Preserve all original submissions (including later-arriving exact results). Recheck active status after registration/source accepted and a real delivery pause. Run fresh canonical `python scripts/ingest_deep_lite.py --prune-preview [--never-started MANIFEST ...]`, compare canonical evidence and approved unchanged base/ordered survivor plan; only exact confirmed obsolete rows and safe never-started mixed replacement via `DEEP_LITE_PRUNE_DELIVERY_PAUSED=1 bash scripts/persist_deep_lite.sh --prune-plan /tmp/approved-plan.json`. No application now. Existing assignments not proven never started cannot be reprioritized; new delivery inherits the broad three-group order. If global reorder of previously reserved work still desired, bounded follow-up after affirmative unstarted evidence is needed, not unsafe modification of issued assignments.

## Validation

Local exact source byte checks and Python compilation. 18 focused actual local tests passed: entire DeepLiteWorkPriorityTest, reserved batches, calendar/leap/month-end/timezone, first/insufficient and changed-profile/new-sale exact boundary (incl profile reversion collision), unproved historical hold and original late reserved proof incl archive/receipt. Additional existing exact-head CI and actual real dry run remain mandatory. No source PR self-merge. The delay came from source/data investigation, limited authenticated checkout and read-only provenance checks; the read-only CI census is added so future exact counts do not require manual large-file connector reconstruction.

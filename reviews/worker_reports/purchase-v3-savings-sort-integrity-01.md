# ЧАТ 1 — purchase-v3-savings-sort-integrity-01

Status: needs_fix (implementation and all targeted validations successful; full acceptance blocked by cancelled Progressive PASS 2 core and unmerged registration #927). Exact source/test HEAD 7923a45284ea041c72e204bce90a06a03071ad55: 11/12 CI workflows successful; no test failure reported.

Registration: #927, exact HEAD 7ba8a5cc2d71b85ac6317d5bcf5ab086a7f495a5; source base main@90a7105252c6b0f7d80933f3ae127e9fc4f861b4. Implementation PR #928, tested source HEAD 50e330bd98621c333784013925c1f7239fcf2dc0. That source HEAD is the prior savings verification, not the subsequent owner-authorized taste correction. No shared handoff/registry edits while registration pending.

## Root cause and repair

collector discarded exact Sub original price; producer matched URL/discount/RUB against anchor routes, while inherited anchor KZT baseline survived. No percent inversion. New optional original minor units are retained in the same response, with exact option consensus, no network/collection change; full source binding retained, previous collector bytes accepted only by exact additive byte proof and all other original gates. Historical sealed view not recalculated; browser no longer falls back to inherited V3 old prices. Fresh full projection has source/offer/membership/time/region/frozen FX evidence and a precomputed savings value; original sealed view integrity remains required. Fixed Sub and conditional paid component sums are separate descending groups, stable ties, unknown last. Conditional estimates are not checkout observations.

Title mode additionally used the anchor's title rather than selected offer title. V3 local title ordering now uses displayed offer title, retains incoming order on equal titles, and places missing titles last. Other sorting formulas unchanged. Unknown old price remains an em dash; conditional baseline is not displayed as an observed regular price.

## Actual frozen replay

Base visual generated 2026-12-09T12:00:35.768820+00:00; V3 source 2026-12-09T04:50:02.327793+00:00, observed 04:51:35.608137 UTC. Bound KZ and frozen FX 5.543432 KZT/RUB. 100 rows: 80 fixed and 20 conditional. Before: 0/100 original RUB; inherited original KZT not evidence. After: producer replay 43 exact fixed, 20 conditional estimates, 37 unknown fixed. Unknown fixed baseline not preserved from the anchor. No current prices, offer IDs, V3 ranks, or semantic evidence changed.

| Sort | Before known / unknown | After known / unknown | Conditional offers among known |
|---|---:|---:|---:|
| Canonical | 100 / 0 | 100 / 0 | 20 (not a price estimate metric) |
| Taste | 25 / 75 | 100 / 0 (25 current + 75 previous accepted, frozen input verified) | 20 (personal score, not price) |
| Points per 100 RUB | 100 / 0 | 100 / 0 | 20 |
| Cheapest | 100 / 0 | 100 / 0 | 20 |
| Discount | 100 / 0 | 100 / 0 | 20 (lower bound) |
| Savings | 0 / 100 | 63 / 37 | 20 (separate group) |
| Expiry | 100 / 0 | 100 / 0 | 20 (not price) |
| Title | 100 / 0 | 100 / 0 | 20 (not price) |
| Added newest | 100 / 0 | 100 / 0 | 20 (not price) |
| Added oldest | 100 / 0 | 100 / 0 | 20 (not price) |

Owner correction 2026-12-09: last accepted numerical fit scores must sort on equal terms with current scores until replacement. Frozen producer input was checked: all 75 previous records have provisional_last_accepted, refresh_pending, fit, analyzed_fit and numeric /60 score; all 25 current records have valid current scores. Updated UI only reads these values, keeps provisional labels, preserves current-only acceptance classification and historical fail-closed behavior; no semantic research, state changes or score recalculation. New unit and actual Chromium assertions cover mixed ranking and replacement; both passed on exact source HEAD 7923a45284ea041c72e204bce90a06a03071ad55. Savings unknown because exact same-offer original amount not captured in old source, with no compatible component evidence. Future original minor units are captured from existing response, conflicting values fail closed.

### Examples
* Strayed Lights Sub_773509: exact cached package evidence 3600 KZT -> 649.42 RUB, current 828 KZT -> 149.37 RUB, savings 500.05 RUB.
* Stronghold Collection Sub_4375: 495 KZT -> 89.29 RUB; original and savings unknown, five entitlements, never substitute standalone anchor price. Later store/fixed snapshot 11:52/11:53 UTC is not the bound V3 observation at 04:51 UTC.
* Crypt AND Rift Bundle_49274: paid packages 47831/740746, paid entitlements 247080/2073250, compatible original component sum 4100+5200=9300 KZT -> 1677.66 RUB; current estimate 1087 KZT -> 196.09 RUB, approximate savings 1481.57 RUB versus component sum. Not checkout verification; discount >=88% distinct from public discount 84%.
* Conditional group follows exact fixed group; descending within each group, unknown last, stable ties. Historical old view never repriced or resealed on live data.

## Executable evidence

Initial head 99d7263aee50d2341add7e8fb2b4cee6709a86e1: synthetic browser passed; actual Chromium detected missing-price empty text rather than dash. Fixed without weakening regression. Tested source HEAD 50e330bd98621c333784013925c1f7239fcf2dc0:
* [Browser workflow 48314184515](https://github.com/kentrap2011-hub/steam-kz-deals-2/actions/runs/48314184515) success: synthetic browser job 148339036008 and real Chromium job 148339035347 success. Log V3_ACTUAL_PROJECTED_TEN_SORTS at 320, 393, 1440 widths; all 100 rows on each, actual producer replay and independent expected ordering for every mode, rank badges, labels, navigation. Each log reports 43 verified_fixed, 20 conditional_estimate, 37 unknown. V3_EXACT_AFTER_SKYHILL_BUNDLE_SORT_SEARCH_RELOAD_FAIL_CLOSED_AND_HISTORICAL_OK 393. Existing prior checks retained.
* Package workflow 48314184568: validate job 148339035746 success; shadow-v3 job 148339035219 in progress at report observation. Frozen producer test adds exact examples, unknown and conflicting prices, wrong membership, tamper rejection and exact additive collector compatibility.
* Success: site task registry, site Deep count queue, giveaway identity, Deep site mirror UI, production shortlist validation, backlog dispositions, site deploy isolation, browser. Subsequent exact report-only HEAD d80f194e32a64aaff3894348e1103da9f487163a: 11 of 12 workflows succeeded, Progressive PASS 2 core cancelled; no failing test observed. New taste correction CI results are recorded below.

Container cannot resolve github.com; source inspected through connector. Actual automated GitHub CI/Chromium evidence above is authoritative, not a local execution claim.

No production dispatch, semantic work, new collection phase, schedule, retry loop, state/history modification, ranking formula change, V2 fallback, or self-merge. Existing collection and publication only. No claim live publication. #927 registration not merged at last check.

Next step: director checks registration and exact PR-head validation (including remaining CI), then normal source acceptance if green; publication/readback separately through ordinary route.

## Final exact-source validation after owner taste correction

HEAD `7923a45284ea041c72e204bce90a06a03071ad55`: [browser 48322999144](https://github.com/kentrap2011-hub/steam-kz-deals-2/actions/runs/48322999144) both jobs success (design 148370367024, synthetic 148370367885). Actual Chromium 320/393/1440, all 100 rows each: taste 100/100, savings 63/100 (43 exact + 20 conditional + 37 unknown), eight remaining modes 100/100. Historical/reload/fail-closed regression passed. All other workflows success except [Progressive PASS 2 core 48322998947](https://github.com/kentrap2011-hub/steam-kz-deals-2/actions/runs/48322998947), cancelled during Current staged projection accounting, job 148370367580, no test failure reported; cause not established. Registration #927 remains open. This report-only follow-up does not alter source/test bytes; final merge/publication not performed.

## Director recommendation — separate commercial collection consolidation

Owner requested review and agreed to report it separately, not to expand this PR. Confirmed: current GitHub commercial collection shares raw responses via `purchase_v3_shared_collection.SharedFetch`, with 19 fixed-stage HTTP batches + 40 incremental V3 batches and 5628 cached item reads in the frozen 2026-12-09 cycle. The old `fixed_package_options.json` remains a live V3 dependency (`purchase_v3_publication.attach_view` -> `purchase_offer_model_v3_shadow.replay/build_offers` uses included content and verified standalone acquisition routes), also read by `build_final_visual_payload` for stats/projections/bindings. Reuse/same-cycle branches still call `fixed.main()`. No proof that all 19 batches can be removed; code search did not establish exhaustive consumer graph. Recommended separate bounded RECON/CONTRACT followed by implementation only once all active dependencies are mapped: one GitHub-owned current-cycle commercial producer with exact App/Sub/Bundle identity, original/final prices, discount, membership/content/ownership and bound observation/FX; derive remaining necessary projections from same evidence, migrate live readers/validators before retiring legacy writes, retain historical data/readers. Prove frozen replay parity (eligible scope, selected offers, scores/ranks, price/expiry/stale/fail-closed), no HTTP increase and no new schedules, polling, semantic work or formula change. Ownership and once/day contract unchanged. See [audit comment](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/928#issuecomment-7554339528). No collector consolidation source changes in this PR.

## Owner-authorized CI routing correction (follow-up)

After registration #927 accepted, exact report HEAD c087f042648b643a9fd0a7e9203406eb04ca9289 again had 11 successful workflows and cancelled Progressive PASS 2 core. Retry run 48326362026 job 148419318285 logged full scope and cancellation near the configured 8-minute limit; legacy reanalysis alone consumed ~4m33s. Owner explicitly asked to revise conditions. Existing exact-diff classifier now recognizes purchase collector and exact savings report; mixed visual producer is eligible for narrow purchase routing ONLY if its full byte delta is the single known additive commercial hook, with publication helper changed. Unknown paths, CI/authority/config/data changes and non-PR or unproved diffs still run full. Package/site checks remain on. Existing PASS2 full-only steps are partitioned across three independent lanes (legacy, explainability, accounting), with all previous common steps kept and `validate` final aggregate fail-closed; each lane retains 8-minute timeout, no new production job or schedule. Scope unit tests always run; no previously applicable test removed. This source changes CI itself and therefore MUST run full for its own validation. Extra runner setup overhead exists, no claim of reduced total runtime before CI. Full workflow and final acceptance pending at report write.

# ЧАТ 1 — purchase-v3-expired-offers-filter-01

Status: blocked (exact HEAD CI not yet verified; implementation ready for review).
Base: main b6c6cdd548e1c9c783de9557a0dc75cb81a49f56.
Registration: PR #910, open at START, exact HEAD a521f93f92e8d4610f9fdd3c08a6f05e2ff5555e; task read at immutable HEAD, code from main. No shared handoff edits while registration pending.

## Evidence and implementation
- Confirmed in main: selectCatalogItems rejected the whole catalogue when a single paired offer reached its deadline. Full-build routing and partial retention also treated ordinary expiry as a reason to rebuild/clear the V3 view.
- Preserve full source TTL, paired-card integrity, unique identities, scores, ranks, pricing and binding checks. Validate every pair first, including expired pairs; then filter visible rows by existing known expiry helper. Missing dates retain prior unknown semantics; malformed non-null dates reject V3. A fully expired but structurally valid view selects an empty list, not V2.
- Existing GitHub producer remains owner: no scoring of expired rows in a genuine full build; remove expiry-only invalidation of the already-bound frozen view, preserve malformed-date and source/binding guards. No V2 formula/V3 weight edits.
- Reapply local read-only visibility on return to visible page or persisted pageshow, and catalog sort; open search refreshed on return. No timer, external requests or rank changes. Existing local filters, manual queue and positions retained.
- Cache version for changed scripts bumped.

## Verification
- Added reproducible frozen 100-row fixture at 18:14 UTC on Dec 7: 24 ended at 18:00; 76 retain original ranks 25–100 and exact scores; boundary, one, all, unknown, malformed, corruption, duplicate, stale and no mutation cases.
- Added producer regression for retention/full-build routing with individual/all expiry and malformed date; existing binding and rollback checks retained.
- Extended existing real Chromium mobile regression for return to open site, feed, actual catalog and search, empty catalogue; no new workflow.
- Tests authored, not yet confirmed executed on exact source HEAD. CI and merge/deploy verification remain pending. No production dispatch, self merge, schedules, data writes or unrelated task changes.

## Risks / next step
Exact HEAD CI in existing browser/site/package validation workflows, then director review and normal merge/deploy only after gates. No live verification claimed. Task report and source changes are on one worker branch; CURRENT_TASK/registry/Board untouched per assignment.

## CI follow-up (2026-12-07)
First source HEAD 52b9672d563016565927082ad8955f79e3d92403: four failed workflows. Logs establish two distinct causes: synthetic VM lacks document.addEventListener (three workflow failures plus synthetic-browser job); actual Chromium design test looked up V3 IDs exclusively in the V2 payload.items. Corrected the lifecycle listener to tolerate minimal test DOM, and adapted existing design regression to use one independently selected published catalogue and one shared frozen generation clock for before/after, with published membership/rank/price/date assertions and explicit unknown-date labels. The expiry-specific 18:14 fixture remains separate and unchanged. No workflow changes or self merge. Fresh exact HEAD CI required; report remains blocked pending verification.

Second CI HEAD 12ef346e1e8449a6619793b55341cf9fef86c0f5: browser refresh, Deep site mirror and site deploy isolation passed. Package purchase value and Deep Lite pilot both failed at the same obsolete preview assertion (scripts/render_purchase_v3_ui_preview.cjs:44), expecting V2 when the only V3 offer expired. Updated that assertion to expect an empty list; all integrity/staleness checks retained. Site publication resilience separately exceeded the existing full visual local core time budget (432 seconds vs 420), not a reported data or semantic validation failure; cause of excess runtime not yet isolated. No budget or workflow changes. Exact latest HEAD CI remains required.

## Follow-up — after CI optimization and live scope change (2026-12-08)
PR #913 merged; #911 synchronized at a40ea99b962df7f4c6cf9ab11b9b52ca2c1e21ea. Nine of ten workflows passed, including PASS2 and site resilience (320/420 seconds, run 48008672908). Deep Lite pilot 48008672966 failed solely in the test's fixed two-AppID expectation against mutable current scope. Historical evidence validation for both games passed. AppID 208650 is present in main config/steam_owned_library.json rgOwnedApps and absent from current candidate context and taste queue; the pinned 42b11d990efa7ee0994f3e820b6d6f615893a8f5 snapshot contains both fixture identities. Owner explicitly authorized test correction. Freeze all four matching test inputs at that commit, verify generation and profile pin, retain both real immutable Dossier fixtures, historical TTL, wrong identity/authorization/hash and one/zero-read equivalence assertions. No production queue, ownership, runtime code or workflow changes in this follow-up. Status blocked until exact new HEAD CI; director acceptance still required.

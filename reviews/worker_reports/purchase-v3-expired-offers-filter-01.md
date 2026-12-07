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

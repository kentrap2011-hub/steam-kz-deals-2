# Worker report — purchase-v3-only-retire-v2-ranking-01

Status: needs_fix — partial implementation, draft only, not for acceptance.

## Source and gate
Registration #923 open, exact HEAD 7a829c60705a8b32e4a63158c8bb673057809b37. Base main e7d642883457dbbe6a9ad8129960140945527fcc. Protocol, context, task, routes, decision and relevant ownership/freshness/Deep Lite policies read. GitHub retains producer/control-plane; browser reads projection; no schedule, production dispatch, semantic work, new recurring mechanism or main writes.

## Changes and dependency inventory
- web/progressive-personalization-ui.js: atomic V3 catalogue validator no longer selects legacy items on missing, stale, invalid, disabled or partial status. Shared selection feeds app home/feed/catalog/search/liked/final/wishlist; ten modes even when empty. app.js uses neutral unavailable messages and does not reset saved queue on unavailable data. Existing paid-freshness observer cannot overwrite the selected-snapshot label in production. Cache-bust script versions.
- scripts/purchase_v3_publication.py: explicit unavailable status for failed or non-visible V3; never advertises fallback_v2. Collection function, freshness threshold, calculation formula and data unchanged. Tests updated for these statuses and JS invalid/missing/expired paths.
- Retained legacy producer fields and calculations: build_final_visual_payload.py calls progressive_personalization.apply_progressive_order before V3 projection, uses full refined scope for giveaway_analysis_reuse and caps legacy diagnostic payload; scripts/priority_ranking.py, final_ranking_policy.json, validate_priority_ranking.py, commercial refresh and compatibility readers need a bounded audit before removal. V3 projection takes full family scope and accepted personal evidence; no blind deletion of V2-named schemas. Legacy renderer helpers remain unreachable via the normal V3-only selected items, but full late-script/browser validation pending. Existing collection config is deliberately unchanged because its full hash is bound into observation compatibility; retiring old config modes and canonical_fallback requires a compatible presentation-policy split. No changes to Deep Lite, Dossier, cache, receipts, scores, price history or data files.

## Commercial freshness evidence
- .github/workflows/steam-test.yml cron 10 20 * * * UTC = 00:10 Samara. Run 48004596997 schedule created/started 2026-12-08 06:43:39 UTC, success, ~10h33m after intended previous UTC schedule. Run 48222701173 pre-AI push created/started 2026-12-09 03:40:49 UTC, failure. Task records freshness reasons discovery_source_older_than_allowed and candidate_universe_not_rebuilt_for_current_production_cycle. scripts/discovery_freshness.py verifies max 18h and same Samara cycle; price refresh cannot substitute for discovery. Workflow run list retrieval rejected by connector; cause of missing/delayed dispatch unproven. No source routing defect proven; no change to cron or guards.

## Validation and blockers
- Code Mode JS execution: syntax for changed JS files and direct actual selector tests for healthy V3, legacy payload, five unavailable statuses, stale, malformed, empty sort count passed.
- Container clone unavailable (DNS cannot resolve github.com). Full Python/Chromium, existing CI, actual index late overrides and production fixture replay not yet verified.
- Last-good historical V3 is not implemented. Current safe degraded state is no active paid deals, not old prices. Need exact committed verified snapshot and producer-owned integrity/compatibility path; do not lower freshness or use browser cache as ranking authority. Config/decision/routes supersession and obsolete calculation removal also pending. Existing browser acceptance explicitly expects V2 fallback and old baseline V2 cards: needs replacement with real unavailable case and healthy frozen V3 case, not deletion of tests.
- No production or deployment started, no merge. Pending registration remains unaccepted.

Recommended next step: continue this draft only, establish the verified previous-V3 producer retention path, finish policy/config and regression migration, then validate full exact HEAD CI/browser before director acceptance.

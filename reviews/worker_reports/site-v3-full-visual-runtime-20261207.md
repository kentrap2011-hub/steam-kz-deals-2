# ЧАТ 1 — V3 full visual runtime recovery (2026-12-07)

Source main pin b7ba04f5654870147b09f364135b132fbde20e5a; merged PR #902. Owner explicitly requested repair, no repeat commercial collection. Existing GitHub visual producer/atomic publisher remains owner, no new control-plane responsibility, queue, scheduler or production dispatch.

## Measured failure
Run 47824552544 job 146647523699: 12:52:50 checkout; 12:53:18 full build starts; 12:55:30 VISUAL_FINAL_BUILD=BUILT; 12:56:46 media complete; 12:59:37 SITE_STATUS=BUILT; 13:00:53 SITE_STATUS=VALID_CURRENT and operation cancelled. Full job timeout 8 minutes; final card/giveaway/translation/source validators, review/lookup exports and persist skipped. Commercial and giveaway jobs skipped. Prior canonical visual still contains pre-cutover V3 view without catalog_items. Bound side input complete, commercial source 2026-12-07T01:56:28.183216+00:00 and observation 10:32:38 UTC, subject to unchanged 18-hour source-age gate. Actual V3 projection in cancelled runner not persisted and not proven.

## Repair
- Owner rejected timeout increase: restored original 8 minutes. Status provisional Lite counts use a narrow projection with the same exact current generation, historical receipt and product identity checks, skipping unrelated per-family Dossier/recovery and legacy history diagnostics. Full card computation and independent status validation stay intact. Added synthetic regression, real snapshot parity and local core timing gate (420s; reserves 60s for startup/atomic publication). No repeated collection, scoring or UI change. Timing remains unverified until exact-head CI.
- Local diagnostic logs actual V3 status/source/reason/ranked and catalog counts after build. No new external request, no fallback relaxation.
- Merge of reviewed source triggers existing workflow; do not rerun old commit or pre-AI. Current source freshness/expiry and exact binding are still mandatory, not overridden.

## Acceptance
Exact-head CI, then Director-approved merge and normal existing visual run. Verify `PURCHASE_V3_CATALOG_RESULT` available with nonzero equal counts, final material validation, persisted=true/freshness receipt, Pages deployment, canonical/current public `purchase_v3_view.catalog_items`, V3 default card selection. If input stale or fallback reported, report reason rather than recollect. No self merge or production dispatch.

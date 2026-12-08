# ЧАТ 1 — purchase-v3-ui-single-authority-01

Status: blocked (exact-HEAD CI evidence not yet available at source submission).
Registration: #916, immutable task b83b32a58eab73fd961a53f242b5cbc119d24b53; source main f16f8e515e25fd8e9806e8667b88f892df19a11c.

## Scope / architecture preflight
- GitHub owns published data, score, membership, prices, ranking and control plane. Browser is a read-only consumer; no producer, workflow, runtime ownership, recurring stages, dispatch, scheduling, production/state/registry writes, or self-merge.
- Pending registration permits isolated worker branch only; no shared CURRENT_TASK edits. Existing V3 catalogue selection/expiry gate retained, legacy V2 and Deep Two Stage remain delegated to their existing rendering paths.
- Confirmed by source: index loads package-deal-ui.js and score-details-ui.js after app.js; legacy overrides bypass V3. The late modules now delegate V3 to the original shared app renderer. V3 alternative rows join purchase/content relationships by exact offer ID and use the same published V3 view for rank, score and RUB price where available. Conditional comparison and conditional price remain distinct. No computed entitlement, score, ownership, or recommendation.
- Actual offer title, distinct personal score, catalogue/search/list/home labels, V3 vs ratio/discount, and cache-busting reviewed; no scoring or sorting change.
- Unknown alternative price status/ruble amount remains explicitly unknown unless published. Alternative rows not present in the selected V3 top 100 may have a published range and score but no exact RUB price or rank; these are not inferred.
- Existing browser suite extended with immutable extracted fixture from exact source f16f8e515e25fd8e9806e8667b88f892df19a11c (2026-12-08T08:58:28.907921+00:00), fixed 09:08 UTC, full real index order including both overrides. 100 exact rows for sorting and atomic selection; full relevant SKYHILL, Daedalic, first conditional row plus two exact V2 fallback rows; unrelated UI fields omitted from other cards. Existing expiry mobile test includes late renderer modules.
- Acceptance assertions: old 56.1/100 and recommended badge, corrected 41.8/100 #48, Daedalic 425 KZT / 77 RUB #27 44.5, relationship and provenance, actual bundle, search, interested/final, ratio/total/purchase/cheapest, reload, visibility, genuine stale V2 fallback on Anna's Quest (SKYHILL is not in this V2 catalogue), expiry and empty V3 through existing browser test; Deep compatibility through existing CI. No local browser execution: container cannot resolve github.com; GitHub CI is the available verification route.

## Remaining gate
Exact-head CI and actual browser logs must be inspected before marking complete. No production/deploy performed. Director accepts only on confirmed exact-HEAD checks. Status of checks is recorded in source PR; this report does not claim they ran or passed before source submission.

## First real CI readback — source 4fb6faa28baaa390f0e700fc15f59fe517159844
- Browser workflow [48028989290](https://github.com/kentrap2011-hub/steam-kz-deals-2/actions/runs/48028989290) success: both synthetic-browser and design-browser passed. Job 147348819574 logged V3_EXACT_BEFORE_REPRODUCED 393 and V3_EXACT_AFTER_SKYHILL_BUNDLE_SORT_SEARCH_RELOAD_FALLBACK_OK 393; 320/393/1440 layout and all 12 sort rank badges passed.
- Deep UI static guard test and package UI tests initially failed because their exact old guard, cache-busting version and label were asserted. Preserve the separate original Deep guard; update the exact version and intended V3 label checks, add total and conditional value labels. No guard disabled, no CI/workflow change.
- Final head still requires its own CI readback. The first head's green browser result is evidence of reproduced defect and correction, not a substitute for final-head acceptance.

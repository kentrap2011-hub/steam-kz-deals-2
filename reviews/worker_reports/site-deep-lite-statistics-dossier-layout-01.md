# ЧАТ 1 — site-deep-lite-statistics-dossier-layout-01

Registration: #954, exact HEAD facaff0bb6ad26d3459fa8c80237bbe69e89c5ad (open when verified). Base source: main@734de3deee76376a3aaecdce1fd78bf358c30cb4. Scoped source branch: fix/site-deep-lite-statistics-dossier-layout-01. No shared-main handoff writes while registration pending; no merge or deploy.

## Implementation
- Shared current Dossier progress renderer and spacing; full-width heading, separate total, rounded bar, color/text legend, two side-by-side summary cards, compact secondary fields. Dossier markup and style unchanged.
- Producer proof: scripts/build_site_status.py::build_deep_lite_metrics: completed = fit + not_fit, remaining = total - completed, insufficient is contained in remaining. Fit/not-fit/remaining segments only when coherent; otherwise completed/remaining when coherent; otherwise no colored segments. Zero denominator/missing data have no percentages. All existing displayed counters, optional sale/provisional metrics, last-write and notes preserved; invalid count values are unavailable. No producer, source selection, business calculations, queues, scheduler, runtime publication or production data changed.
- Cache pins for only changed JS/CSS.

## Acceptance and evidence
- Existing progressive-personalization-ui.test.js extended for real-shaped nonzero, fallback, mismatch, zero, unavailable, secondary values, freshness and Dossier invariance.
- Existing site-design-browser.test.js extended in its existing 320/393/1440 px Chromium matrix. Same representative status fixture for before/after, real status metric and Dossier markup comparison, segment proportions and distinct colors, paired cards and overflow, zero/unavailable/inconsistent states; screenshots statistics-lite-fixture and statistics-lite-unavailable in existing design-evidence artifact.
- Exact HEAD CI required; no local full checkout (container DNS cannot reach GitHub), no assertion of browser or CI success until evidence is returned. CI result and exact HEAD recorded on source PR conversation. No self-merge or live deployment claim.

Status: implementation prepared; acceptance pending exact-HEAD CI and registration acceptance.

# CHAT 2 — historical catalogue label cleanup

Task: site-historical-catalog-label-cleanup-20261216-01. Registration #994 (exact registration HEAD be84bd65fe67bdde3ddd5938bc5ea99b333f4943; merged 4039c0b52c0532e1a01b99c06af4997aa02c03f5; task blob bb69cd15cb74e9027fd8d96155d368d3e5891b1d unchanged). Source: branch fix/site-historical-catalog-label-cleanup-20261216-01, base main 564b126ccb2725242913df81b1d22e4301314f26. Scope: owner-authorized presentation only. Status: IMPLEMENTED, BLOCKED_CI until exact source HEAD mandatory CI and browser evidence; Director acceptance and live publication separate.

## START and scope
Read main CHAT_PROTOCOL, CHAT_CONTEXT, relevant PROJECT_ROUTES, DIRECTOR_PROTOCOL §2, existing #991 report/diff, config/execution_ownership_contract and site resilience contract. Before write verified owner registration is merged and exact task is unchanged. No architecture or responsibility change: producer/GitHub owns original commercial observation, ranked and sealed V3, browser is a read-only consumer, interactive worker modifies source in a separate PR only. No recurring stage, queue, retry or production action. No change to parallel CHAT 1. Registration pending when work started; no shared CURRENT_TASK handoff was written while pending; after registration confirmed existing CURRENT_TASK has no active entry for this task, remains unmodified and other handoffs retained. This report is the bounded handoff.

## Implementation and date authority
- Remove stale-only price/discount prefix «Было:» and stale-only repeated stage label «Разбор на дату снимка» via shared render helpers; normal price ranges, approximation/discount syntax, pre-discount price, title, personal gating, rank, numbers, stage visibility and fresh layout unchanged.
- Single existing global source line above paid lists/feed/home replaces the historical message; redundant catalogue sort warning suppressed. Search dialog covers the global header, so it displays one copy above its own historical results only. Existing empty/unavailable status messages preserved; separate offer-specific Steam verification prompt and personal/score detail freshness safeguards retained, not new labels.
- Historical display reads V3 original commercial_observed_at_utc from the already selected verified view; formatting via existing ru-RU + browser timezone. No change to source/freshness calculation, gate, age cutoff or proof. Original observation is 2026-12-14T20:18:24.687472Z, 15 Dec 00:18 Samara, distinct from source mailing 20:16:32.690579Z (00:16) and later verified_at 2026-12-15T10:20:16.928845Z. The actual producer checks observation source binding and observation end in purchase_v3_publication.py; no timestamp substitution. Missing/invalid observation in older producer-authorized presentation renders explicit unknown date rather than claiming verification or browser time. Main V3 data or producer not changed.
- Bump only changed two JS version query strings in index.html to prevent cache skew; no changes to HTML structure, CSS, collection, ranking, semantic, deployment/workflow or settings.

## Evidence (local executed)
Exact immutable Dec15 fixture f109fca29316b424d3e0cf03301fb31cd4b0b85d:data/production/visual/current.json. Recovered via same-repo blob; Git hash-object matched b39b240af95c0900fe59b89913207fdee55770d6 (5,770,623 bytes). Exact original seal verified through original UI parsing and Node crypto. Local Git checkout lacked credentials, so fixture and source copies retrieved by connector and source blob hashes checked. Local test-only adapter read exact hash-checked fixture bytes; canonical repo fixture loader unchanged.
- Existing Node progressive-personalization-ui.test.js PASS, including original fail-closed negatives, freshness and expiry, historical source/status unchanged, exact card objects, normal price/discount/stage and new notice on same sealed data. JS syntax checks passed.
- Independently ran actual before/after render functions for every row using the exact same bytes, clock and source. Deep-equal catalogue rows and exact compact card HTML after removing only approved old markers; fresh card HTML and old/new source label identical.

| Frozen UTC | Before/after count | Old prefixes/badges | New prefixes/badges |
|---|---:|---:|---:|
| 15 Dec 14:16:32.689 |100|0/0|0/0|
| 15 Dec 14:16:32.690 |100|0/0|0/0|
| 15 Dec 14:16:32.691 |100|100/100|0/0|
| 15 Dec 20:16:32.690 |99|99/99|0/0|
| 16 Dec 20:16:32.690 |83|83/83|0/0|
| 23 Dec 18:00:00 |0|0/0|0/0|

Actual compact RoboCop card at 24h:
- Before: «Было: 174 ₽ · Было: −90% · Итоговый балл: 54,2/100 · ⚠ Заканчивается менее чем через 22 ч.» plus repeated «Разбор на дату снимка».
- After: «174 ₽ · −90% · Итоговый балл: 54,2/100 · ⚠ Заканчивается менее чем через 22 ч.»
- Header before: «Устаревший рейтинг от 15 дек., 00:16 · цены исторические, проверьте Steam».
- Header after: «Последнее обновление цен — 15 дек., 00:18. Цены могли измениться. Рейтинг рассчитан по данным снимка.»

## Browser / CI acceptance still pending
Existing site-design-browser.test.js extends #991, retains all existing fixture/score/gating/regression checks and updates affected stale presentation assertions. It exercises both exact source versions on the same original 24h bytes at 320×800, 393×852 and 1440×1000, compares normalized cards/feed/search and exact row IDs/ranks/score/prices/expiry, no repeated notice/card labels, notice bounds and exact observation time; captures before/after catalogue/feed screenshots via existing CI artifact path. Existing 18h/24h/48h/expiry Node cases and fresh/unavailable cases maintained. Local browser attempt could not launch: /usr/bin/chromium wrapper present but /usr/lib/chromium/chromium binary absent; no other executable on environment. No claim of locally observed screenshots, browser viewport fit, mandatory CI or live parity. Real Chromium and all mandatory exact HEAD CI must pass before Director source acceptance. No manual CI dispatch, merge or deploy. Source PR current exact HEAD and check statuses are authoritative in GitHub; report included in source HEAD (self SHA cannot be embedded).

Changed files: web/app.js, web/progressive-personalization-ui.js, web/index.html, web/progressive-personalization-ui.test.js, web/site-design-browser.test.js, this report only. No canonical data changed. 


## Owner-authorized CI correction — 2026-12-17
Owner instructed «Исправь» after the exact-head 8/10 CI report; bounded correction of three historical regressions only, no runtime/visual changes. Both package-value and Deep Lite pilot ran the same three failing Python tests. The original observation and both archive views bind ownership bytes SHA256 a607a6fa68c7096f12bbd8bb16c004fb1ea46eaf4cd910bf1849b7e4b7dbfe60; current ownership was changed independently to 5626c14a67e7dd0af0818daf8fd9642c20622da1ee9a3e810662ad69e2b0278c. The new historical regression context reads the exact original ownership file from the respective immutable prepared commit only. For the commercial projection test, add this file to the already pinned exact input material. For both view tests use the exact immutable ownership bytes scoped to the test. Do not patch the production binding, digest, validator, compatibility, canonical inputs or the clock. Each test additionally runs the genuine changed ownership bytes from 564b126ccb2725242913df81b1d22e4301314f26 and asserts actual fail-closed rejection, with empty rejected view where applicable. Existing negative cases remain. Local Python syntax and actual verified original/new config blob bytes, scoped nested replay and restore passed. This change only touches scripts/test_purchase_v3_publication.py and this report. Full native exact-HEAD CI required. Browser evidence for prior exact HEAD is recorded in PR comment; fresh exact-head checks required.

The live parity audit has its own unchanged 18-hour discovery input check. At repair time main's latest source_mailing_updated_at_utc was 2026-12-16T20:13:56.571399Z, outside the 18h window on 17 Dec 17:xx UTC. If the live audit reports that specific failure, only a new normal nightly source may satisfy it; do not mock clock, weaken guard, skip or dispatch production, and don't repeatedly rerun the expired input. No claim of live parity or production publication until proven. 

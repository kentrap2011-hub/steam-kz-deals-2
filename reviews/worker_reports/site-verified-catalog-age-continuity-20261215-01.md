# CHAT 2 — verified catalogue age continuity

Task: site-verified-catalog-age-continuity-20261215-01. Registration #989, exact task HEAD e5b183147bf323aa0026dd50cdbcbe3d82fb756e. Source branch based on main d388f2e8fb969644c24a64b2ea039ffd4c1791ce. State: IMPLEMENTED, source acceptance requires exact-HEAD CI and Director decision; live publication not claimed.

## Root cause and evidence
The first rejecting gate was validatedPurchaseCatalog in web/progressive-personalization-ui.js: available V3 was rejected solely at now - source stamp > 18h. Producer build and deploy succeeded. Original immutable fixture f109fca29316b424d3e0cf03301fb31cd4b0b85d:data/production/visual/current.json, blob b39b240af95c0900fe59b89913207fdee55770d6, original seal 5f5929ca9cc2d6c6355f01a7f847041956e55d5a66ae2bf94d0bac77d4485fa3. Source 2026-12-14T20:16:32.690579Z; producer verification 2026-12-15T10:20:16.928845Z. All 100 V3 offers have known expiry, none expired at incident 16:57 UTC.

Executed old and new actual JS selection on pinned original response using independent SHA-256 implementation (standard abc test vector verified); canonical view digest exactly matched the producer seal. Counts measured before/after:

| Clock UTC | Old | New | New mode |
|---|---:|---:|---|
| 15 Dec 14:16:32.689 |100|100|current|
| 15 Dec 14:16:32.690 |100|100|current|
| 15 Dec 14:16:32.691 |0|100|historical|
| 15 Dec 16:57 (20:57 Samara)|0|100|historical|
| 15 Dec 20:16:32.690 (24h)|0|99|historical|
| 16 Dec 20:16:32.690 (48h, missed next collection)|0|83|historical|
| 23 Dec 18:00 (last known expiry)|0|0|valid historical empty|

Browser millisecond precision used. Original rank/identity retained; historical flags correct. Exact chronology and negative/browser test additions committed after this positive replay; full CI not represented as executed here.

## Implementation and authority
- Canonical site resilience contract distinguishes producer input freshness from read-only age continuity; purchase V3 config itself unchanged so original binding is not invalidated.
- New age-only route checks the exact existing producer seal over original V3 response bytes, preserving Python number lexemes when sorting JSON keys. SHA-256 integrity verification only, no commercial/semantic scoring or new fetch. Proof bound to exact parsed snapshot and frozen view/status; source equality, commercial digests, bindings shape, ordered original verification timestamps and original 18h verification limit required. Existing producer verification owns compatibility and trusted publication; browser does not invent a seal or replace material/deploy checks. Missing WebCrypto or exact response proof fails closed for this new route.
- Existing current and explicitly producer-authorized stale presentation paths and catalogue structural checks are unchanged. Reuse stale labels and expiry guard; exclude unknown expiry in aged route; explicit historical empty message. No V2 fallback. No producer/config binding, ranking, schedule, collector, workflow, data or ownership change. No direct main write, production dispatch, deploy or self-merge.
- Existing response clone provides original bytes; normal bootstrap acknowledgement remains in use. No new network request. Additional one-time integrity parsing/hashing cost not benchmarked.
- Node regression pins actual Git blob, verifies exact before/at/after counts, original ranks/date/labels, rejects malformed/missing proof, changed identity/digest/binding, wrong/future timestamps, unavailable and incompatible view; synthetic cases exercise unknown/expired offers and fresh replacement. Existing Chromium regression serves exact pinned bytes and checks 100/99/0 cards and historical labels/date.
- Existing producer freshness and deploy material/receipt checks remain unchanged. Mandatory existing CI, including exact Chromium, must pass on final source HEAD; full browser/producer/deploy CI and ordinary live post-merge publication not yet verified by worker.

## Handoff
Director: verify registration, source diff and exact final HEAD CI, accept only within task scope; ordinary post-merge publication evidence required separately. No independent dispatch or next task. CURRENT_TASK not changed while registration pending.

## CI follow-up (15 Dec 2026)
Source PR #991 first HEAD cf793d3704f4b6c271ed06ec9406265da3d91a0a: 7/10 workflows green. Site deploy isolation (49603987853) passed, including the new exact incident Node regression in full-depth checkout. Deep mirror (49603987894) and both jobs of browser Deep feed refresh (49603988125) failed before the new assertions because their shallow checkout did not contain the pinned historical commit. Corrected shared test-only fixture loader in web/purchase-v3-test-fixture.cjs: use local Git material when present, otherwise one bounded fetch of exact immutable commit from the same origin; verify original blob in both cases. Node and Chromium tests share it. No workflow or production fetch change.
Package-value workflow 49603988009 validate job passed, but shadow-v3 job failed in existing live optimized collection audit: collect_in_existing_step returned unavailable / ValueError, not the new browser assertion. No collector, scoring or commercial bindings modified. Causal independence is not established by baseline replay; retain this as a separate unresolved CI failure if it persists. Do not waive it or alter CI scope.
Exact HEAD after test correction c3fc2dd0005c014f6b7a2734abd28b37dd19aca6 had new PR checks queued/running. Any later report-only HEAD still requires exact CI confirmation. Registration #989 still open with unchanged task pin, so no main handoff writes.

## Owner-requested CI correction (16 Dec 2026)

The two failed live audits used mailing blob 7107d78cbce41060a3f1d583e6fd2bd0558e336a with source 2026-12-14T20:16:32.690579Z. The original class-only log cannot identify the first exception. Replaying both CI times (17:35:43 and 19:17:31 UTC on Dec 15) with the actual checked-out manifest, shortlist and mailing reproduces discovery_source_older_than_allowed. Both the discovery guard and the unchanged producer fresh() reject these inputs even with a new observation. The preceding 8c4c4e22 CI had 9/10 workflows green including the incident browser regression.

Updated the PR branch with normal main 0e430355d7a746ebbfa3435f52f90852ca2ba249. Checked the matching Dec 16 cycle (source 2026-12-15T20:14:31.984899Z), mailing blob 9d33e4da97b08a59ca9981b7325e140a2c9c69f9, all four chunk proofs, 527 rows, 500 AppIDs, matching payload and completed observation. The existing real-response test now runs replay's own discovery check before Steam capture, using actual checkout documents and real UTC. Stale input stops with the source, clock and reason. No live clock substitution, input rewriting, skipped audit, production change or workflow edit.

Offline tests cover -1, 0 and +1 microsecond around 18 hours including a just-observed price. Both historical failures stop before HTTP in the new test harness. The new checkout passes preflight. Five focused publication tests passed locally. Full live parity and mandatory checks require the exact PR revision in GitHub Actions.

Operational note for future failures: inspect the checked-out manifest, shortlist and mailing with scripts/discovery_freshness.py first. A rerun pinned to an expired merge cannot refresh the underlying checkout. Use a new merge against aligned ordinary nightly inputs. Keep the 18-hour limit and full audit. Registration #989 pending at update time. No production dispatch or self-merge.

## Browser baseline follow-up

Revision 72949bcfc5d6472dee6d220dc78c8d812ee63401 passed the complete live package-value run 49742160289, with V3_LIVE_AUDIT_REQUIRED=true. Both projections matched on 482 personal families, 100 offers, 1,179 recovered price series and zero production writes. Browser run 49742160436 exposed an obsolete top-level items.length > 1 assumption before Chromium navigation. The real baseline blob 6c7fce5411cea121d6b015914ea17cb14c4d8c2e has zero top-level rows and the same exact 100-card sealed V3 view as the Dec 15 pin. Both verified_diagnostic_cards checks passed locally. The JS selector preserved all actual historical IDs and ranks.

The existing browser test now exercises that baseline independently at its own clock, checking membership, original rank and historical labels, including the empty and unavailable paths. For layout comparisons that require a current multi-card view, both builds receive identical original response bytes from the verified Dec 15 pin if the current baseline cannot supply one. No synthetic mixture. Evidence records the chosen layout source separately. New revision requires its own CI.

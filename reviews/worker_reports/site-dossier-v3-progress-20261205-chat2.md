# ЧАТ 2 — Dossier V3 queue progress on the site (2026-12-05)

Status: SOURCE_IMPLEMENTED; director acceptance pending exact HEAD CI. No self merge.

## Scope
- Read-only site status projection of the existing GitHub-owned `data/production/pre_ai/dossier_v3_manual_work.json`, with manifest blob/snapshot/count checks, existing canonical receipt validation and new source binding.
- Display current accepted writes on the UTC publication day as today; prior accepted writes in the same assignment and fresh V3/compatible legacy evidence as fresh. Submitted/blocked slots are never ready, remain in the remaining total and are shown as an explicitly unclassified striped part of the track. Missing/invalid/unbound projection displays unavailable, not zero. Zero scope is handled without division by zero.
- Current daily projection is the source of the historical fresh aggregate; it does not expose per-record dates for earlier snapshots. No new freshness policy or semantic queue logic.
- Existing status publisher also reacts to a change in the manual-work JSON. No new scheduled job, no changes to any schedule, canonical Dossier producer, intake, TTL, Deep or ranking.
- Mobile-first CSS uses existing card/theme variables; four category rows, proportional bar and two side-by-side totals; last-write timestamp retained. Existing V2 data fields are preserved for consumers, not shown in the active V3 block.

## Verification
- Base: main@ad0ab114623b9958fdc3018b0f5f4d909e2f91b0.
- Real queue at base: 641 = 12 + 260 + 155 + 214; 272 / 641 = 42.4%; 369 / 641 = 57.6%.
- Executed the actual new JS module and HTML renderer on the above data, partial, zero, absent and malformed states. No NaN or undefined; last-write label preserved. app.js parsed successfully.
- Added Python and Node regression cases to existing CI; full Python/Node CI and actual mobile-browser rendering have not been independently executed in this connector-only session. No live deploy before Director acceptance.

## Handoff
Check exact PR HEAD required CI; no separate QA requested. Main production unchanged.

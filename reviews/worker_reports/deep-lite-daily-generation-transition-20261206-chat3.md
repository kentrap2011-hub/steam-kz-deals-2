# ЧАТ 3 — daily generation handoff incident 2026-12-06

Status: implementation prepared for Director PR review; exact-head CI and live publication are separate mandatory gates. No worker merge.

## Confirmed incident

- Failed run: https://github.com/kentrap2011-hub/steam-kz-deals-2/actions/runs/47594711908 ; build job 145908878403; checkout 7bee34ca952cb2b0d315d311b47364cc9b5b093c.
- Discovery and mailing persisted successfully, source cycle `2026-12-06T01:44:43.957887+00:00`, 594 source items, coverage ratio 1, no known discovery gaps.
- At checkout, canonical PASS 2 work generation `520f5c0dee08239e5efa494f77052744c43678e2ba55f444f89cacaefeaea42a`, profile Git blob `1d0a3aac67e798398683b8631dbd0eecae47c71d`, 327 items.
- New taste projection log: `current_profile_blob_sha: 94bdb3636d099d4e7a3ee3076896b3f4c482671d`. PASS 1 called build_state_index -> accepted_current_index -> _current_v3_backfill, before the later PASS 2 rebuild. The generation includes profile content/blob identity; a genuine previous-generation manifest was compared with the new current semantic inputs. This is an ordering defect, not corrupted Dossiers or proof of a defective V3 purchase algorithm.
- Store and V3 collection succeeded locally (592 active Store entries; PURCHASE_V3_COLLECTION=COMPLETE; shared 23 existing + 40 incremental requests; 1028 sale series). The failure happened before both commercial persistence and final atomic commit. Failed run artifacts: none.
- On observed main, canonical Store/fixed-package and visual data remain bound to 2026-12-05; V3 SIDE/SALE files absent. V3 mode is visible, prior visual reports fallback_v2. The 2026-12-06 local enrichment bytes cannot be reconstructed faithfully from aggregate logs.

## Architecture / changes

GitHub remains control plane under config/execution_ownership_contract.json and config/daily_execution_contract.json. DEEP-LITE-V1 requires exact current profile/Dossier evidence, preserves legacy history, and permits no automatic semantic worker. The new read-only projection validates both canonical semantic generation hashes. A valid previous generation yields no current Deep Lite authority (pending). A malformed binding still raises. Current generation continues through the unchanged strict backfill/receipt/Dossier/item checks. Ready family counts only include current work IDs when Lite active. Work creation and result ingest retain their strict checks. No change to semantic analysis, scoring, Dossier, queue order, production state, purchase model, or schedules.

Tests: archived real six-game accepted state, unchanged generation reuse, genuine changed-profile handoff through actual state-index caller, no state/source mutation, corrupt binding rejected, strict work mismatch still raises, refreshed source cannot claim old authority. Existing archive, persistence, progressive ranking and card checks retained; V3 offline publication/shadow/UI regression added to the existing Deep Lite CI. Do not treat test creation as green CI.

## Recovery / Director acceptance

1. Review exact head, CI, and one PR diff. Do not self-merge. Existing main push path for scripts/progressive_personalization.py triggers the existing Pre-AI workflow when merged; no new scheduler/production dispatch introduced.
2. Do not rerun Steam discovery/shortlist or mailing collection. Reuse the already committed 594-item discovery/mailing source above; freshness contract remains mandatory. Do not rerun the old failed Actions attempt (old source or repeated steps).
3. Strictly zero repeated Steam enrichment requests cannot be guaranteed or achieved for this failed run: no artifacts/committed Store or V3 observations for Dec 6 exist. Ordinary Pre-AI replay after merge will repeat the lost Store/fixed-package/V3 enrichment against the already collected universe, not the full discovery. Director must explicitly account for this limitation before merge; if zero network requests is absolute, publication remains blocked until exact current inputs are recovered from an authentic durable source. Never fabricate or repin yesterday's data, disable freshness/identity guards, or perform a separate V3 polling run.
4. After accepted merge, verify fresh Pre-AI payload and current PASS 2/Deep Lite generation, source cycle Dec 6, V3 observation+sale SHA binding and V3 view status (or legitimate V2 fallback with precise reason), durable Dossier/Deep history unchanged except normal concurrent authorized ingest, then successful full visual/Pages deployment and live site readback of source date. Not complete until the actual site reflects Dec 6; PR CI alone does not satisfy this.

No production data or main branch writes performed by this worker. No Scheduled Task or semantic worker run. The temporary shared CURRENT_TASK file is not rewritten on main; this dedicated report carries the handoff within the same proposed PR.

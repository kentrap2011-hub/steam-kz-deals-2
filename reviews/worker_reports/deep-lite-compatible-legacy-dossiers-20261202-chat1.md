# CHAT 1 — Deep Lite / compatible legacy Dossiers

Base main: `6ae1e5b05302bd7473ff17d5d2b8ce51c1f8442d` (2026-12-02 18:40:15 UTC). Scope: source compatibility only; no semantic research, no production or schedule changes, no self-merge.

## Confirmed inventory and cause

- Canonical legacy directory: 586 AppID files. 237 intersect the 656 current Dossier scope AppIDs. 158 are in the manual refresh projection and all have a last-research timestamp; latest 2026-10-16T03:20:16Z. The other 79 already have current-snapshot or fresh V3 acceptance in that projection. The projection has zero fresh_legacy, 16 accepted_current_snapshot, 87 fresh_v3, 395 missing_dossier and 158 refresh_required. Source Progressive work has 86 items and zero old paths.
- At the pinned date, zero current legacy-only games requiring Deep Lite were identified. The 158 are legitimately past the 20-day TTL. No new expiry or semantic research is fabricated. A complete all-store format/current-scope census is printed by the new read-only CI test.
- Deep Lite exact_dossier had an unconditional non-V3 rejection despite its contract explicitly naming accepted current V3 or compatible legacy; the backfill also enumerated only V3. Dossier manual work already had a separate freshness gate. This is corrected by sharing the existing strict validation rather than projecting old data into V3.
- OLD actual samples: Another Crab's Treasure (9 structured observations; core play, controls, progression, variety, difficulty, structure, exploration, story, strengths, weaknesses and technical coverage, multiplayer not material); Batman Arkham Knight (10 structured observations, equivalent coverage). Both include real conflicting/negative evidence and precise source references. Their dates expired on Nov 4 and Nov 5, respectively. Full current strict validator, including current null masks, is the acceptance gate. The original #371 prompt-only clarification is the sole explicitly pinned prior prompt binding allowed; no other semantic contract or schema hash bypass.
- Lean reader/deep/writer gates are OFF in main. Do not equate isolated sandbox material with accepted main Dossiers or enable these gates. Existing Lean gate/receipt verifier remains authoritative.

## Implementation and verification

GitHub remains control-plane owner under execution_ownership_contract and deep_lite_contract sources.dossier. Reuse exactly committed canonical original bytes and binding, enforce original TTL and current full strict quality, prefer accepted V3, use an independently accepted old format where eligible. The old/manual gate and Deep Lite use one validator. Existing profile binding, ID, score, transport, V3 receipt validation, relative ranking, production and scheduling are untouched. Historical regression uses exact acceptance commits 89ef3105... and 68c42bbb... at their actual acceptance times, and separately tests rejection on Dec 2; no altered dates, live submissions or synthetic semantics. Existing CI validates original V3 pilot and new legacy integration.

Status: SOURCE_IMPLEMENTED_AWAITING_EXACT_HEAD_CI_AND_DIRECTOR_MERGE. The original live data have no current eligible legacy-only samples; historical replay cannot be claimed as live eligibility. No independent QA chat requested or required by this task.

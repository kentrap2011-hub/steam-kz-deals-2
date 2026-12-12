# ЧАТ 1 — site-visual-build-recurrent-timeout-20261212-01

**Status: BLOCKED_VALIDATION — partial implementation, NOT ready for Director merge.**
Task registration #961 was open at exact HEAD 4d51626b560a2daae985724bde2b5e3cee5a632d. Source base: a22b2ccdfcfa94b81ba207e6614a4f07b25f5a26. No merge, production dispatch, forced rerun, schedule, timeout, permission, semantic-state, Board or shared handoff changes. GitHub remains sole authority; source-only PR. START: CHAT_PROTOCOL, CHAT_CONTEXT, task at registered pin; PROJECT_ROUTES (publication route), PROJECT_DECISIONS (8-minute decision), relevant pitfalls, daily/execution ownership and site resilience/purchase publication contracts and previous #950/#952/#955 were reviewed. Existing 420 s core and 480 s build budget are unchanged.

## Confirmed incident and critical path (UTC)

[Dec 12 run 48942511210](https://github.com/kentrap2011-hub/steam-kz-deals-2/actions/runs/48942511210/job/150530721883), job 150530721883, immutable checkout 23ae56fd7b28726de5328f9d4610543f33c51b4e. Actual log timestamps:

| Phase | Before: incident | After patch |
|---|---:|---|
| Runner start / checkout / material capture | 06:37:37–06:38:07 (~30 s; checkout ~19 s) | Not measured |
| Full producer | 06:38:07.105–06:42:11.347 (244.242 s) | Not measured |
| Media normalization + grounded-negative replay | 06:42:11.347–06:44:19.532 (128.185 s) | Not measured |
| Defect isolation | 06:44:19.916–06:44:20.269 (<1 s) | Not measured |
| Independent current status build/verification | 06:44:20.269–06:45:48.163 (87.894 s incomplete) | Not measured |
| Final validators / ranking / canonical persistence | Skipped | Not measured |
| Durable receipt | 06:45:48.28, fresh_build=false; canonical_persistence_failed; artifact 16603184236 | Not measured |
| Dispatch / Pages readback | Dispatch skipped; no current-cycle publication proof | Not measured |

Job started 06:37:35, cancelled at 06:45:51 including cleanup. Job log: "The operation was canceled", then orphan Python/Git processes. Consistent with configured 8-minute timeout; no evidence identifying a manual/external cancellation actor. Build timeout-minutes=8; cancel-in-progress=false. Full producer reported 590 progressive items, 603 total, fit=499, incomplete=0, not_analyzed=91; 100 paid cards, V3 available. Media phase: zero aliases seen/refreshed, zero host reversions and zero changed media items; grounded-negative replay applied. No alias-network work evidenced in that phase. Isolation succeeded with 3 local card explanation defects, not a blocking failure.

Previous runs 48852940515 (job 150223197614), 48797857711 (150027887786), 48771875244 (149941617528), 48771574274 (149936995861) likewise stopped at isolation/current status; receipt uploaded, deploy skipped.
Real-core CI 48771574216 (job 149936762666): 425 s > 420 (producer ~188 s, media ~98 s, status ~138 s). CI 48796982011 (job 150024616407): 488 s > 420 (producer ~218 s, media ~113 s, status ~157 s). Both failed the real core budget, not an isolated single-night event.
Comparison: full build jobs 149999180321 (run 48789627494) and 149990533007 (48787136024), Dec 11: material capture 13:12:56 / 12:57:29; producer finished 13:15:53 / 13:00:48 (~177 / 199 s); media finished 13:17:28 / 13:02:28 (~96 / 100 s); push step 13:19:44 / 13:04:46; receipt 13:19:49 / 13:04:51. Both build jobs and dispatch succeeded, but receipts explicitly fresh_build=false, deterministic_refresh_preserved_semantic_history. They are completion/timing controls, NOT fresh-source success proof. Run 48791900263 was no_build_receipt, not successful full build.

## Exact source sizes (GitHub contents directory metadata)

| Path under data/production | Incident 23ae56fd bytes | Base a22b2ccd bytes |
|---|---:|---:|
| pre_ai/taste_steam_review_dossier_work.json | 1530701 | 1530701 |
| pre_ai/progressive_pass2_work.json | 2369929 | 2429218 |
| pre_ai/progressive_pass1_work.json | 179734 | 179734 |
| pre_ai/store_snapshot.json | 350518 | 350518 |
| visual/current.json | 6042197 | 6042197 |

Dossier manifest blob identical 3070e3b0a676d6268f734196c54b58188a0db1f1. PASS2 work incident blob 5781f6154e6d6145dd2bb0b4eebdc93fad2a26a5, base ce693b16996cd528bb332c8e9e12f4b0aa5c4814. Visual blob at both pins c9a62d87c8379df43ff61ff9c0ca2811ae1e5d92: no new canonical visual at base. Last observed site current_status generated Dec11 18:57:38Z, parent 79ce19712cfa4a653766782d614cd11d3f810780. Dossier batch run 48944296048 was active when checked; not interfered with. No new Pages readback established.

## Specific repeat work and bounded implementation

The initial producer builds the full progressive state index; normalize_visual_media_urls invokes grounded_negative_visual and a separate full index replay when Deep Lite is active; current status independently verifies its own exact canonical sources, including narrow Lite provisional projection. #950 removed the third duplicate status recomputation, retaining independent validation; #952 addressed independent status publication; #955 was layout-only. Do not remove independent checks or pass serialized cards as authority.
Within these projections, dossier_v3_canonical already batches Git blob reads and caches raw committed manifest bytes by commit. But _current_manifest decodes and hashes the entire same immutable manifest again for each receipt/assignment; rebound validation can repeat this several times. The inspected manifest is ~1.53 MB. Exact duplicate decoding is redundant by construction, but the percentage of total runtime attributable to it is NOT measured. Other Git history and semantic replay costs are not individually profiled. Do not present this narrow change as sufficient to close the incident.

Changed scripts/dossier_v3_canonical.py: private opt-in decode cache per existing read-only Git session, exact committed raw bytes as key (including identical bytes across commits), at most 4 entries and <=4 MiB per raw input. Default callers, local working files, and nonexact commit expressions decode independently. Internal inspection consumes cached documents read-only and never returns them; no cached accept/reject, local receipt/store/candidate data, eligibility, time/TTL result, current policy or semantic score. Original Git reads, authority checks, per-item assignment, original/rebound receipt checks, scope/head guard and independent projection boundaries remain. Failed decode does not populate cache. 
Changed scripts/test_dossier_v3_canonical.py: regression for identical immutable bytes across distinct commits (one decode instead of two), default caller mutation isolation, working-file changes and new scope lifetime. Existing tests cover exact normal and rebound equality, mutable receipt tamper, TTL expiration, changed HEAD, wrong identity and malformed evidence. Existing CI routes already include both changed source/test paths. No workflow changes.

## Missing mandatory acceptance gates / next exact work

- Connector provides source reads/writes and Actions readback but no shell with repository access. Local git ls-remote failed DNS resolution of github.com; no local checkout or frozen incident Git history available. No cold actual runtime, exact frozen Dec12 comparison, full independent negative matrix, successful persistence or receipt/deploy replay has been executed by this worker. Unit-test code added, not claimed executed. Ordinary PR CI can test current workload; fixed-incident replay still needs an authenticated nonproduction checkout and exact original source pins. No existing validation is bypassed.
- Required before acceptance: exact HEAD green existing CI; run frozen 23ae56fd... with source-only patch in isolated checkout (no writes/deploy to production), profile each repeated Git/provenance/semantic stage, compare with unmodified baseline under same inputs/clock, verify paid list/semantic/optional status equality, quarantine and missing/stale/corrupt binding cases, receipt and safe persistence path. Measure actual core <=420 s and comfortably below 480 s including setup/persistence. Compare current-sized cold run too. If savings insufficient, profile the remaining duplicate replay without weakening independent authority. Director postmerge ordinary publication / Pages readback remains required; no self-merge.
- Last completed mandatory portion: START and real incident/log/source comparison, plus narrow partial source change. Acceptance scope 1 (fine-grained profiling), 2 (complete fix), 3 (full timing/equivalence/CI), 4 (Director acceptance) are NOT complete. Report-only status is not a green result.
- Durable route/pitfall candidate for Director: distinguish a successful workflow conclusion/dispatch from fresh_build=true, and inspect log timestamps of full build vs media semantic replay vs status (isolation itself is subsecond). Store fixed-source replay timings and per-phase measurements rather than repeatedly treating the combined step name as root cause. No shared documentation changes during pending registration.

## Owner-directed revision 2026-12-12
Owner explicitly approved moving prophylactic code regressions out of production, reusing verified immutable projections and making IGDB optional while retaining exact scope/identity guards. Full, scoped daily and status jobs no longer run code-only regression suites; missing tests are covered in existing read-only site CI with expanded relevant paths. Real paid/giveaway fingerprints, receipt, isolation and Pages authority remain. Combined producer/media finalizer reuses the verified in-memory state index. Status writer runs one projection and checks arithmetic, pins and source bindings; external validation remains independent. Removed the earlier redundant material validation step; persistence still validates exact output and candidate. Corrected CI's obsolete globally sorted Dossier reason assertion for bundle priority. Disabled IGDB no longer probes network; optional collection failure warns instead of blocking. Dec12 history already classified 515 missing as unverified, so missing observations do not block; absent/incomplete source snapshot stays protected against mixed generations. Retained final output card/giveaway/translation checks because isolation changes presentation and deploy may receive independent changes. Prior exact-head CI: canonical unit tests passed, live Dossier assertion failed due to obsolete ordering, site core 662s/420s, legacy PASS2 timed out. New exact-head CI, frozen incident and current-size performance not yet verified. No production dispatch or merge. BLOCKED_VALIDATION until proof.

## CI follow-up
At adcac252858480144f08aed77b9157f47354138b, eight checks succeeded, site resilience failed on obsolete literal workflow assertions, purchase shadow failed on the old ordinary-only producer capture (bundle-only inputs now appended), and legacy PASS2 timed out. Updated the commercial regression to require the combined producer and exact persistence guard and CI-only resilience coverage. Updated real-response parity capture/replay to preserve the ordinary/private split, require valid bundle-only suffix and unique identities, and retain full ranking parity. No legacy timeout change or validation bypass. Actual core timing remains unproved.

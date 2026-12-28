# Deep Lite reserved receipt repair — Chat 1

Task `deep-lite-reserved-receipt-fix-20261227-01`; registration #1011 open, exact HEAD `36707657680227237752e8933fea89c4124411fa`; RECON #1010 exact HEAD `1c47dc5b7523aa082f943158e111b1a2291fa7c0`. Implementation base main `41184a456a4d0b67fcddd54cefa4325ba8ddfcda`. Pending registration: source branch only, no shared main handoff writes. START scope: protocols, ownership, original-time receipt authority and existing refresh policy; report/PR only, no merge, prod, schedule, semantic execution or reservation writes. Active PR #1008 modifies site publication and not the four edited Deep files; #1009/#1010/#1011 registration/report only. GitHub retains control plane, no analyst duties, new queue, recurrence or policy.

Last checkpoint UTC: 2026-12-28T04:52:03.581899+00:00. Status `waiting_external` after local proof and both read-only census replays. Next: exact final source HEAD CI; director acceptance only after registration merge and mandatory green checks.

Root cause independently reproduced in isolated worktree P2 `107682434d1d3fe9631b7a5325abcf54bf8f69ae`, with complete git history. All 128 rows from #1010 late-main CSV classification invalid_repeat: canonical receipt matched, original immutable reserved assignment recovered, full `reserved_history_proof` PASS at original issuance; original strict acceptance-time Dossier proof failed 128/128. Shallow checkout initially failed missing original Dossier candidate commit; full history resolved. Original canonical writer was `cef9dfd32a5fb970907dc08674da5b570ba1eab0` at 2026-12-22 14:19:24Z. Normal and sale-inflight proof now reuses the actual original issuance, not acceptance date; in-flight backfill replays original binding; unproved latest definitive history explicitly held, not promoted or newly issued. Transaction-local proof passed only from writer after original reservation proof. Existing canonical result and immutable ready files untouched.

Seven targeted local regressions passed, including original reserved history, wrong clock, missing origin, aged in-flight, proof failure, first time, new sale/profile and private transition. Additional local reservation tests 3/3, legacy sale / scale tests 2/2, existing DeepLiteWorkPriorityTest 7/7. Total 19 targeted tests passed. Direct invocation of the legacy six-game test class on current main failed setup because historical pilot AppID 1222680 is not in the current scope; this invocation is not the fixed historical CI pilot path, and the historical CI test remains required. No source PR acceptance claimed.

## Full isolated replay and projected effect

Executed actual `deep_lite.build_work(at=...)` without writer or semantic calls, using complete Git history and overlay of exact source scripts. No monkeypatch/mocked evidence in real censuses. Original committed broad manifests are the comparison baseline. P2 at 2026-12-27 12:15:00Z (report clock); current main at 2026-12-27 21:03:15Z (commit clock). Both have zero added AppIDs, zero blocked rows in rebuilt work and unchanged immutable reservation files. Original state and work files were read only. The 128 P2 exclusions are exactly the #1010 invalid-repeat set, no other removals. All 128 still occur in current broad work and have the same latest definitive item_id. The 68 additional current exclusions all have a sale-inflight marker, accepted after original Dossier expiry and changed profile; the full matcher successfully retained them. This is projection at the two fixed pins, not a live activation claim.

| Metric | P2 historical | Current pinned main |
|---|---:|---:|
| Before (committed broad work) | 857 | 767 |
| After (corrected read-only build) | 729 | 571 |
| Removed | 128 | 196 |
| Added | 0 | 0 |
| Blocked | 0 | 0 |
| Immutable reserved AppIDs | 894 | 806 |
| Reserved outside corrected broad work | 165 | 235 |
| Newly excluded yet still reserved | 128 | 196 |
| Local full build elapsed seconds | 222.43 | 230.21 |

P2 affected ready sequences (excluded/target): 37 39/40, 38 12/13, 39 17/18, 40 21/21, 41 22/22, 42 17/17. Current adds 43 21/21, 44 27/28, 45 13/13, 46 7/10; still immutable, no disposition authorized. The 196 excluded rows equal 4.9 nominal groups of 40; do not claim these are saved executions until separate owner authorization for existing reservations. No old reservation cancellation/truncation/reorder.

Exact current exclusions (all AppIDs):

1016800, 1016920, 1042490, 1043260, 1071870, 1088790, 1093290, 1099640, 1100260, 1102130, 1105670, 1108590, 1116230, 1119710, 113020, 1135230, 1138660, 1140170, 1154810, 1158940, 1184370, 1186640, 1199030, 1202690, 1207650, 1215270, 1253920, 1273400, 1284190, 1286990, 1293160, 1299690, 1386900, 1404660, 1434950, 1494810, 1570330, 1622910, 1634150, 1654660, 1675830, 1721170, 17330, 17390, 17440, 1755030, 1824220, 1824960, 1866180, 1911360, 1922560, 1932680, 1939560, 1944430, 1996010, 1996390, 204360, 2073250, 208750, 2094750, 2142160, 214510, 215530, 2162020, 217200, 2190290, 2202470, 2204350, 22120, 22180, 2218400, 2243110, 2259310, 2276930, 2321470, 232890, 2336440, 234140, 2342980, 2346840, 2379910, 238010, 238460, 239160, 239200, 241600, 241930, 2420350, 242680, 242700, 243200, 244210, 244710, 247080, 24720, 2473480, 248610, 2506480, 252410, 2532550, 2533600, 256290, 257850, 258970, 259680, 2608270, 2633640, 2637990, 267530, 2683150, 2698780, 2750000, 275100, 282140, 2840210, 285160, 2890830, 289950, 2902540, 290300, 2918310, 291860, 3028310, 3047750, 3048140, 307780, 310510, 3107800, 312520, 313690, 314790, 3228590, 3244220, 327030, 327220, 3298940, 330820, 3316350, 331870, 332200, 332310, 339340, 356190, 357070, 3585310, 363930, 365450, 368390, 373770, 382140, 391720, 391730, 395170, 396900, 398850, 40960, 40970, 418240, 421040, 421050, 426790, 428550, 428660, 431240, 431710, 433340, 433530, 438480, 438640, 439250, 440540, 440650, 460960, 503560, 514900, 526160, 527430, 539330, 539470, 548430, 55150, 552500, 559650, 567130, 571310, 57300, 578620, 580200, 582560, 588650, 601840, 618970, 619820, 622650, 680360, 687800

68 additional AppIDs relative to #1010 P2:

1016800, 1016920, 1042490, 1071870, 1088790, 1093290, 1099640, 1100260, 1102130, 1105670, 1108590, 1116230, 1119710, 1135230, 1154810, 1158940, 1202690, 1207650, 1215270, 1284190, 1494810, 1570330, 1634150, 1675830, 1755030, 1866180, 1939560, 1996010, 1996390, 204360, 2142160, 2190290, 2202470, 2204350, 2259310, 2276930, 2336440, 2342980, 2379910, 238460, 2420350, 242680, 2506480, 2532550, 2533600, 259680, 2608270, 2637990, 2840210, 2902540, 2918310, 3028310, 3047750, 3048140, 3228590, 3244220, 3298940, 3585310, 373770, 398850, 421040, 431710, 439250, 460960, 567130, 582560, 588650, 601840

## Source PR and external validation

Draft PR #1012 created after source checkpoint `c14e7b9cf122bbe1bc450eebe4fb51ea9dc6cc63`. Initial PR CI run IDs: Deep Lite 52226990260, site resilience 52226990368, PASS2 52226990232, backlog 52226990219, registry 52226990259. Final report-only commit changes HEAD, so these preceding-head runs are diagnostic only. Exact final HEAD runs must be checked before approval; record live status in PR metadata and do not trigger duplicate/manual production actions. The task is not yet accepted. Registration #1011 pending, no merge or shared handoff change. No scheduling/scoring/policy/UI modifications. Source scope: three Python implementation files, existing regression file and this report.

## CI correction (2026-12-28)

Exact previous HEAD `ad68ab7314c65b663707fb8d1b390265d06c51bb`: Deep Lite #52227285300 failed in legacy-compatibility and archived pilot (four assertions). Current-history and all four frozen-history partitions passed. Cause of regression: the new unproved-history hold indiscriminately removed independently validated fresh exact matches when the strict historical shape was absent (including the archived pilot and the existing narrow projection test). This is not the reserved-receipt expiry defect. Preserve the existing strict exact-current gate (identity, authorization, exact Dossier, strict TTL); require separate original-issuance proof for historical reuse, and hold unproved historical work when no valid fresh exact match exists. No weakening of historical evidence or refresh policy; no test conditions changed.

Local reruns with corrected code: real fixed-clock legacy scope projection PASS (2 full reads, 1 matched read, 0 absent reads); frozen original pilot 27/27 PASS and all six archived receipts accepted, including all three formerly failing cases; unproved-history / first-time and aged in-flight transaction regressions 2/2 PASS. Previous census evidence is from the preceding source HEAD; exact-head CI remains mandatory. The PR stays draft and unmerged.

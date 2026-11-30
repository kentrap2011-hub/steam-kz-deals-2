# Dossier V3 independent six-game clean-room research — R07

**Status: DONE.** Exactly six independently investigated and persisted games in required order; six distinct 18-field JSON objects and six UTC timing sidecars were committed to a branch created from `main`.

- Task ID: `dossier-v3-cleanroom-six-game-research-07`
- Source of truth: `main`; isolated branch: `sandbox/dossier-v3-cleanroom-six-game-r07-20261130-chat1`
- Draft PR: https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/522
- Applied only the two authorized process changes: purposeful grouped searching within *one game at a time* and provisional drafting under the 18-field headings as evidence appeared, revisiting preliminary conclusions with later sources.
- Official Steam products/DLC, actually opened positive and negative player reviews, several expert reviews and update/patch information were researched. One or more unavailable pages were replaced with accessible alternatives, not reported as successfully opened. No previous results were consulted, and no direct comparison of pilot runs was made.

## Files and order of immediate persistence

| No. | Exact target | Research JSON | Separate sidecar |
|---|---|---|---|
| 1 | Crown Trick (`1000010`) | `reviews/dossier_v3_cleanroom_r07_20261130/App_1000010.json` | `reviews/dossier_v3_cleanroom_r07_20261130/timings/App_1000010.json` |
| 2 | Orcs Must Die! (`102600`) | `reviews/dossier_v3_cleanroom_r07_20261130/App_102600.json` | `reviews/dossier_v3_cleanroom_r07_20261130/timings/App_102600.json` |
| 3 | Sniper Elite 5 (`1029690`) | `reviews/dossier_v3_cleanroom_r07_20261130/App_1029690.json` | `reviews/dossier_v3_cleanroom_r07_20261130/timings/App_1029690.json` |
| 4 | Borderlands 2 (`49520`) | `reviews/dossier_v3_cleanroom_r07_20261130/App_49520.json` | `reviews/dossier_v3_cleanroom_r07_20261130/timings/App_49520.json` |
| 5 | Braid, Anniversary Edition (`499180`) | `reviews/dossier_v3_cleanroom_r07_20261130/App_499180.json` | `reviews/dossier_v3_cleanroom_r07_20261130/timings/App_499180.json` |
| 6 | Bulletstorm: Full Clip Edition (`501590`) | `reviews/dossier_v3_cleanroom_r07_20261130/App_501590.json` | `reviews/dossier_v3_cleanroom_r07_20261130/timings/App_501590.json` |

**Order preserved:** finished 18-field game record → successful GitHub commit SHA → saved that game's real-UTC timing JSON → start next title. No later AppID was examined before the previous pair was stored. Each of the six research JSON files was committed separately; its timing sidecar was created in a following separate commit.

## UTC clock boundaries

- `RUN_START`: `2026-11-30T17:18:38.219Z` (immediately after task reading, before branch creation).
- `RUN_RESEARCH_END`: `2026-11-30T17:27:04.207Z` (after the sixth timing sidecar committed).
- Clock source: Code Mode `functions.exec` JavaScript `new Date().toISOString()` at each genuine phase boundary; `GITHUB_WRITE_START` and `GITHUB_WRITE_END` were collected around the awaited same-call GitHub create-file API operation.
- Timings are elapsed **wall-clock time**, including tool/network latency, not CPU profiles. Display resolution is 0.001 s and is not evidence of 1 ms causal precision.

## Per-game timing in seconds

Interval column order:
`GAME_START→IDENTITY_DONE`, `IDENTITY_DONE→PLAYER_REVIEWS_DONE`, `PLAYER_REVIEWS_DONE→RESEARCH_DONE`, `RESEARCH_DONE→JSON_READY`, `JSON_READY→GITHUB_WRITE_START`, `GITHUB_WRITE_START→GITHUB_WRITE_END`, and `GAME_START→GITHUB_WRITE_END`.

| AppID · game | Identity | Player reviews | Other research | Final 18-field review | JSON ready → write | GitHub write | Full game |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1000010 · Crown Trick | 8.933 | 6.804 | 5.224 | 3.336 | 29.512 | 2.696 | 56.505 |
| 102600 · Orcs Must Die! | 11.195 | 9.887 | 4.671 | 2.089 | 27.840 | 2.228 | 57.910 |
| 1029690 · Sniper Elite 5 | 38.369 | 5.314 | 4.465 | 3.721 | 31.318 | 2.180 | 85.367 |
| 49520 · Borderlands 2 | 13.280 | 8.789 | 14.166 | 2.363 | 37.609 | 2.057 | 78.264 |
| 499180 · Braid, Anniversary Edition | 9.792 | 9.611 | 6.274 | 2.705 | 30.436 | 2.623 | 61.441 |
| 501590 · Bulletstorm: Full Clip Edition | 40.961 | 7.820 | 10.965 | 2.973 | 37.652 | 2.859 | 103.230 |

- Six game `GAME_START→GITHUB_WRITE_END` totals: **442.717 s**.
- `RUN_START→RUN_RESEARCH_END`: **505.988 s** (8.43 min).
- Outside six per-game windows: **63.271 s**, composed of branch/setup before first `GAME_START` (8.213 s), intervals between saves and the following game starts (8.931 + 8.337 + 10.696 + 8.054 + 9.527 = 45.545 s), and sixth sidecar/write acknowledgement through `RUN_RESEARCH_END` (9.513 s). These gaps predominantly contain sidecar saving and chat-progress/bookkeeping; no source research of later games was included.
- Final report and draft-PR overhead are excluded from `RUN_RESEARCH_END`, but will be included in the eventual `RUN_END` comment posted on the PR.

## Substantive cautions and unknowns

- `1000010` Crown Trick: separately installed free Requiem of Elements must not be conflated with base-game entitlement; saving/reinstall implications and scale of reported technical issues have uncertainty.
- `102600` Orcs Must Die!: additional paid missions/equipment are separate DLC; old Windows 11 24H2 troubles were addressed in an identified update.
- `1029690` Sniper Elite 5: multiple paid campaign expansions and player invasions differ from the base campaign; current live multiplayer population and non-Windows compatibility were not established.
- `49520` Borderlands 2: free UVHM access was distinguished from paid level-cap upgrade packages. No official Russian Steam localization was found; network/SHiFT behavior in a particular 2026 session remains uncertain.
- `499180` Braid, Anniversary Edition: 40 new rooms are not 40 wholly new full puzzles; 16 new puzzle pieces are separately reported; Steam's supported language list does not confirm Russian.
- `501590` Bulletstorm: Full Clip Edition: all older DLC is included but the newly separate Duke Nukem Tour add-on isn't guaranteed in the base purchase. Story co-op is not available; Anarchy co-op exists, but live player activity remains uncertain.

## Interpretation for later director-only comparison

The `RESEARCH_DONE→JSON_READY` phase **does not measure all writing** in R07: some synthesis was deliberately done during external reading; and `JSON_READY→GITHUB_WRITE_START` includes the explicit preparation of the connector payload. An apparent reduction in the former interval can merely shift work into other phases. Compare elapsed `RUN_START→RUN_END` and complete per-game `GAME_START→GITHUB_WRITE_END` against independently completed baselines, with sidecar/report overhead identified; do **not** make a speed or quality verdict from one interval alone.

## Boundaries

**Only sandbox research artifacts and this report.** No source code, workflow, automation, production, Deep, Assembly, independent QA, historical pilot comparisons or merges. The PR stays **draft** and unmerged.

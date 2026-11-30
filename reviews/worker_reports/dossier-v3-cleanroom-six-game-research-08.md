# Dossier V3 — R08 six-game independent clean-room research

**Status:** COMPLETE — 6/6 independent results committed separately, one per game, in fixed AppID order.  
**Task:** `dossier-v3-cleanroom-six-game-research-08`  
**Scope:** sandbox-only research; no OLD/Lean/V2/V3 prior outputs or result comparisons were read; no Assembly, Deep, production, QA, schemas, configs or deployment changed.

## Completed game records

| Sequence | Game | AppID | Game JSON commit |
|---:|---|---:|---|
| 1 | Crown Trick | 1000010 | `03f8d4ddc765f0b7e30334b1e7604fd085ce1381` |
| 2 | Orcs Must Die! | 102600 | `6d0fc26cc30a88eb8c2cd9eeb7204f687ebd338e` |
| 3 | Sniper Elite 5 | 1029690 | `dcfeee2887c6834db49dc83ba05357a0861f7588` |
| 4 | Borderlands 2 | 49520 | `5b68061c39f595ad2de7f14afa8a615e51da80fc` |
| 5 | Braid, Anniversary Edition | 499180 | `0a549f415f28c95d404447a3940145530fab7b98` |
| 6 | Bulletstorm: Full Clip Edition | 501590 | `4e7a0347fc7876f48e91f5f3cde3cd458fdec45d` |

Files: `reviews/dossier_v3_cleanroom_r08_20261130/App_<appid>.json` (18 independent fields per record). Consolidated raw clock file: `reviews/dossier_v3_cleanroom_r08_20261130/timings_all_games.json` (commit `4f3f1a88cfd8f93e0ba2cf486f0437c7cdff9946`).

## Real stage times in seconds

Time source: `new Date().toISOString()` invoked inside Code Mode; UTC with millisecond timestamps. All spans include model thinking/drafting and tool latency; they are not CPU benchmarks.

| AppID | Identity | Player reviews | Remaining research | JSON preparation | JSON→GitHub start | GitHub write | Full game |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1000010 | 8.806 | 4.935 | 8.518 | 29.103 | 0.000 | 2.419 | 53.781 |
| 102600 | 8.154 | 18.972 | 44.118 | 32.735 | 0.000 | 2.129 | 106.108 |
| 1029690 | 10.015 | 4.562 | 7.277 | 34.531 | 0.000 | 2.280 | 58.665 |
| 49520 | 15.328 | 9.773 | 13.334 | 38.943 | 0.000 | 2.379 | 79.757 |
| 499180 | 12.366 | 37.797 | 6.359 | 34.087 | 0.000 | 2.198 | 92.807 |
| 501590 | 8.487 | 3.057 | 13.609 | 38.344 | 0.000 | 2.203 | 65.700 |
| **Sum** | **63.156** | **78.095** | **93.215** | **207.743** | **0.000** | **13.608** | **456.818** |

**RUN_START:** `2026-11-30T17:37:14.703Z`  
**RUN_RESEARCH_END:** `2026-11-30T17:45:31.548Z`  
**Full research + saving single timing file:** **496.845 s** (8m 16.845s).  
**Sum of per-game GAME_START→GITHUB_WRITE_END:** **456.818 s**.  
**Non-game setup, gaps and timing-file overhead:** **40.027 s**.  
**JSON preparation share:** 207.743 s / 456.818 s ≈ **45.5%** of timed per-game work; this explicitly includes composing all 18 final fields and writing the real tool-call payload *before* `JSON_READY`.  
**GitHub JSON write:** 13.608 s total across six game commits, ≈ **3.0%** of timed per-game work.

## Research and caveats

Fresh external product pages and licensing information, first-hand positive and negative player reviews/discussions, published editorial reviews, relevant developer/patch notes and public completion-time estimates informed the six individual records. Source pointers for edition-critical claims are recorded inside each game JSON. Areas with uncertainty are distinguished in each game, particularly optional DLC entitlement, date/platform-specific technical reports and online player availability.

This R08 deliberately preserves a sequential research/synthesis/save cycle and uses direct 18-field JSON payload serialization in each individual GitHub create-file call. All `JSON_READY` timestamps are inside those completed calls, before only their awaited GitHub write, with no intermediate scratch JSON or per-game timing sidecar files. Per-game review/research intervals are wall-clock segments, not separate verified CPU measurements or a source-count-based coverage score. In particular very short intervals are a measurement observation, not proof of equivalent depth across runs. **No comparison with any earlier trial was performed.**

Report/PR creation latency occurs after `RUN_RESEARCH_END`; `RUN_END` and that reporting overhead will be recorded in one final PR comment, after PR creation. No PR merge is authorized.

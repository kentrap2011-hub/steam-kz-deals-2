# Dossier V3 — clean-room six-game research R06, per-stage timing

**Status: DONE.** Six exact games independently investigated, each 18-field JSON and per-game UTC timing sidecar durably committed before investigating the next game. Source of truth: `main`; isolated branch: `sandbox/dossier-v3-cleanroom-six-game-r06-20261130-chat1`; [draft PR #521](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/521) (not merged).

## Immutable researched cohort and transport

| # | Steam AppID | Exact target / edition | Research JSON | Clock sidecar |
|---|---|---|---|---|
| 1 | `1000010` | Crown Trick | `App_1000010.json` | `timings/App_1000010.json` |
| 2 | `102600` | Orcs Must Die! (first game) | `App_102600.json` | `timings/App_102600.json` |
| 3 | `1029690` | Sniper Elite 5 (base) | `App_1029690.json` | `timings/App_1029690.json` |
| 4 | `49520` | Borderlands 2 (base) | `App_49520.json` | `timings/App_49520.json` |
| 5 | `499180` | Braid, Anniversary Edition (2024) | `App_499180.json` | `timings/App_499180.json` |
| 6 | `501590` | Bulletstorm: Full Clip Edition (2017) | `App_501590.json` | `timings/App_501590.json` |

Prefix of every result: `reviews/dossier_v3_cleanroom_r06_20261130/`. Timing files are a separate set of six JSON files with raw timestamps and exact GitHub result commit SHAs. The six records were individually committed in cohort order; after each successful JSON write, its timing sidecar was individually committed, and only then did the next game's research start. No old Dossier of any generation, prior pilot report, comparative evidence or prior run was opened.

## Research performed and important limitations

Fresh real external pages were opened for product identity, independent Steam player opinions and material editorial/developer/edition context. Player positives and negatives were treated separately from marketing; retrieved summaries were not substituted for direct player review visits. Examples of research routes: official Steam base and DLC/edition pages, opened Steam Community reviews, accessible GameSpot, PC Gamer and developer articles, and, for the sixth title, a directly opened r/patientgamers discussion. Access-blocked sources were replaced with accessible routes rather than counted as read. Optional source links live inside each 18-field record; no evidence ledger, URL quota, validation or extra research paperwork was created.

Edition and entitlement caveats were recorded without assuming one related feature entitles another. Particular uncertainties: up-to-date incidence of historical technical complaints; current regional online matchmaking populations; optional DLC installation/ownership on a particular user account; specific-device stability. These uncertainties were recorded in the corresponding game JSON rather than promoted to verified current facts. All six game records are designed as neutral inputs for a later independent Deep, not as consumer purchase verdicts.

## True run UTC boundaries

- Clock: actual JavaScript `new Date().toISOString()` evaluated in **Code Mode `functions.exec`**, not a model approximation. Millisecond strings copied exactly from tool results.
- `RUN_START`: **2026-11-30T17:03:44.494Z**, immediately after reading the task and before branch setup.
- `RUN_RESEARCH_END`: **2026-11-30T17:11:21.526Z**, immediately after saving game 6's timing sidecar.
- Research + setup + sidecar persistence: **457.032 seconds (7m 37.032s)**.
- Sum of six measured individual `GAME_START→GITHUB_WRITE_END` spans: **400.458 seconds (6m 40.458s)**.
- Non-game remainder within research phase (branch/setup, timestamp calls, sidecar commits, service calls, conversation progress updates, transitions and tool delays): **56.574 seconds (0m 56.574s)**. First setup before game 1: **5.392s**; the rest, **51.182s**, is inter-game bookkeeping/measurement/interactions, not all attributable exclusively to one category.

## Per-game elapsed wall-clock stages (seconds)

The numerical boundaries are real `Date` output with millisecond strings, and measurements are **wall-clock** elapsed time inclusive of API/network latency, not pure thought/CPU time. Source reading, analysis and writing may overlap by content; categories indicate primary intent rather than strictly separate brain tasks.

| Steam AppID | Identity | Player reviews | Additional research | JSON drafting | JSON-ready → write start | GitHub JSON write | Game total |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1000010 | 6.490 | 8.633 | 8.071 | 26.855 | 0.000 | 2.157 | **52.206** |
| 102600 | 6.262 | 7.708 | 6.156 | 25.201 | 0.000 | 2.096 | **47.423** |
| 1029690 | 6.104 | 33.221 | 6.177 | 31.226 | 0.000 | 2.290 | **79.018** |
| 49520 | 10.675 | 10.334 | 8.965 | 34.245 | 0.000 | 2.697 | **66.916** |
| 499180 | 9.189 | 5.549 | 6.697 | 30.110 | 0.000 | 2.560 | **54.105** |
| 501590 | 44.714 | 9.595 | 10.199 | 33.375 | 0.000 | 2.907 | **100.790** |
| **Six-game sum** | | | | | | | **400.458** |

Definitions: identity = `GAME_START→IDENTITY_DONE`; player reviews = `IDENTITY_DONE→PLAYER_REVIEWS_DONE`; additional = `PLAYER_REVIEWS_DONE→RESEARCH_DONE`; JSON drafting = `RESEARCH_DONE→JSON_READY`; pre-write = `JSON_READY→GITHUB_WRITE_START`; save = `GITHUB_WRITE_START→GITHUB_WRITE_END`; total = `GAME_START→GITHUB_WRITE_END`. All checkpoints exist and occur in the expected order, including start/end of the GitHub JSON create-file action in the same Code Mode call.

## Reporting / draft PR overhead

The report and draft PR are completed **after** `RUN_RESEARCH_END`. The final `RUN_END` clock can truthfully be captured only **after this report has actually been committed** and the draft PR exists; it cannot be prefilled into an uncommitted report without inventing a future clock value. The exact `RUN_END`, full-run elapsed duration, and report/PR overhead are therefore posted as **one final timestamp comment on PR #521** immediately after the final Code Mode clock capture, and are reproduced in the final chat answer. The comment-post latency is explicitly excluded from `RUN_END`.

No source/runtime/workflow changes, Assembly, Deep, production, QA, comparison, merge, or validation were performed. The draft PR is deliberately left open.


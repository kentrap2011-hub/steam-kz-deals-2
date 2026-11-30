# Dossier V3 — решение директора по экспериментам R06, R07, R08

**Repository:** `kentrap2011-hub/steam-kz-deals-2`  
**Source of truth:** `main`  
**Report type:** director-facing experimental decision, report-only  
**Decision date:** 2026-11-30  
**Decision status:** **ACCEPT R06 AS THE BASELINE RESEARCH METHOD; REJECT R07 AND R08 AS SPEED OPTIMIZATIONS**  
**Authority:** explicit user decision in director discussion: «Тогда оставляем р06. Подготовь отчёт для директора», followed by explicit instruction to save the report in GitHub.

## 1. Executive decision

Continue the **R06 research method** for future Dossier V3 research: independently and deeply investigate the current game from fresh product, actual player-positive/player-negative, official and expert sources; synthesize all **18 exact fields** only after research; commit its complete standalone JSON **before** starting the next game.

The tested changes in R07 and R08 **must not be adopted as performance improvements**. Do not start further speculative speed experiments merely because a single timing phase appeared shorter. The experiments are finished pending an explicitly approved new objective.

This is a **method decision, NOT** a merge grant for research PR #521, not production activation, not permission to change OLD/Lean/Deep/workflows, and not a blanket authorization for recurring autonomous research. The experimental PRs remain independent research artifacts.

## 2. Experiment references

| Run | Method | Research PR | Task file in `main` | Worker report in PR |
| --- | --- | --- | --- | --- |
| R06 | Baseline: full game research → 18-field JSON → immediate per-game GitHub write; 6 timing sidecars | [#521](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/521) | `WORKER_TASK_DOSSIER_V3_CLEANROOM_SIX_GAME_RESEARCH_06.md` | `reviews/worker_reports/dossier-v3-cleanroom-six-game-research-06.md` |
| R07 | Grouped queries within each game; provisional drafting while reading, then finalization; 6 timing sidecars | [#522](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/522) | `WORKER_TASK_DOSSIER_V3_CLEANROOM_SIX_GAME_RESEARCH_07.md` | `reviews/worker_reports/dossier-v3-cleanroom-six-game-research-07.md` |
| R08 | Baseline research method, direct JSON payload preparation in GitHub call and single aggregate timing file | [#523](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/523) | `WORKER_TASK_DOSSIER_V3_CLEANROOM_SIX_GAME_RESEARCH_08.md` | `reviews/worker_reports/dossier-v3-cleanroom-six-game-research-08.md` |

The same clean-room six-game sample was used in all three runs, in the same fixed order: `1000010` Crown Trick; `102600` Orcs Must Die!; `1029690` Sniper Elite 5; `49520` Borderlands 2; `499180` Braid, Anniversary Edition; `501590` Bulletstorm: Full Clip Edition. Each run committed six complete game records, with **18 fields per record**. Workers were instructed not to consult prior Dossier output.

## 3. Verified measured wall-clock results

Source: actual Code Mode JavaScript UTC timestamp sidecars / aggregate file and final timestamp comments on each PR. These are elapsed wall-clock durations including model/tool/network latency, **not** CPU or isolated reasoning timings.

| Metric | R06 baseline | R07 | R08 |
| --- | ---: | ---: | ---: |
| Full run `RUN_START → RUN_END` | **491.177 s (8:11.177)** | 544.640 s (9:04.640) | 532.925 s (8:52.925) |
| Full-run change versus R06 | **0** | **+53.463 s (+10.9%)** | **+41.748 s (+8.5%)** |
| Sum of six `GAME_START → GITHUB_WRITE_END` | **400.458 s** | 442.717 s | 456.818 s |
| Game-processing change versus R06 | **0** | **+42.259 s (+10.6%)** | **+56.360 s (+14.1%)** |
| Research JSON count / fields each | 6 / 18 | 6 / 18 | 6 / 18 |
| Total six JSON characters | 67,031 | 71,223 (+6.3%) | 77,239 (+15.2%) |

Per-game elapsed seconds:

| AppID | R06 | R07 | R08 |
| --- | ---: | ---: | ---: |
| `1000010` | 52.206 | 56.505 | 53.781 |
| `102600` | 47.423 | 57.910 | 106.108 |
| `1029690` | 79.018 | 85.367 | 58.665 |
| `49520` | 66.916 | 78.264 | 79.757 |
| `499180` | 54.105 | 61.441 | 92.807 |
| `501590` | 100.790 | 103.230 | 65.700 |

Final recorded run-boundary comments: [R06](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/521#issuecomment-7285877063), [R07](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/522#issuecomment-7286334048), [R08](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/523#issuecomment-7286818272).

## 4. What the timing experiments showed

- **R06:** completing the 18-field JSON after research took approximately 25–34 seconds per game; game JSON GitHub writes took approximately 2–3 seconds each. It had the fastest overall run.
- **R07:** moving field synthesis into the research phase reduced the nominal `RESEARCH_DONE → JSON_READY` span, but the `JSON_READY → GITHUB_WRITE_START` interval became 28–38 seconds per game; the synthesis/tool-payload work largely **moved between stage labels**, rather than vanishing. All six game cycles and the full run were slower than R06.
- **R08:** eliminating five timing-sidecar commits reduced pre-report non-game overhead from R06 **56.574 seconds** to R08 **40.027 seconds** (approximately **16.5 seconds saved**). This did **not** reduce total completion time, because elapsed in-game research and 18-field payload work increased; full run was 41.748 seconds slower than R06.
- No fixed game-time limit or mandatory source count was used. The variance among games means single-stage speed claims should not be treated as proof of method improvements. Direct GitHub JSON write overhead was already small.

## 5. Content quality boundary

Director compared all six output structures and the content of key fields. All three produced 18 filled fields per game and retained meaningful mechanics, positives, negatives, dissenting player views, mode/coop boundaries, edition/DLC caveats and technical/localization uncertainty. R07 and R08 generally produced **longer** records, not demonstrated superior accuracy.

**No clear material loss of research substance was identified in R06** from this comparative reading. However, a full independent external fact audit of every claim in every record was **not** performed. Character counts are not a quality score; therefore do not claim R06 is universally factually superior or that the experiments proved exact equivalence across all facts.

## 6. Implementation boundary / handoff for the director

**Adopt method, not experimental PRs or tooling:**
1. Treat `WORKER_TASK_DOSSIER_V3_CLEANROOM_SIX_GAME_RESEARCH_06.md` as the **reference for substantive research behavior and immediate per-game persistence**, not an instruction to rerun the six-game benchmark or keep six timing-sidecar files forever.
2. Maintain clean-room external research, useful concrete details, genuine positive and negative player reviews, contradictory evidence, exact base-vs-DLC entitlement handling, 18 complete fields and sequential per-game GitHub persistence. No marketing-only shortcuts, premature summaries, batching six completed games before saving, extra QA, Assembly or research proof bureaucracy.
3. Do **not** incorporate R07's grouped-search/provisional-field-drafting experiment or claim R08's direct-payload approach is a measured overall speed improvement.
4. Production integration, automatic scheduling, changes to existing OLD/Lean/Deep, source PR merges and any non-sandbox semantic run are **separate decisions requiring their normal authority and safety gates**. Do not treat this report or the user's choice of research method as authorization to perform those actions.
5. The user considers the **speed optimization experiment series closed**. Next work, if separately authorized, is defining the simplest safe route for operational use of R06's *research method*, without repeating R07/R08 or creating another unrequested benchmark.

## 7. Status and follow-up

**Report status: COMPLETE — final user decision recorded.**  
**Changes made by this report:** one report-only Markdown document in `main`; no game results, product logic, existing task definitions, workflows, canonical research datasets, director registry/Board, PR merges, production or Deep state are changed.  
**Recommended next step:** Director reads this report, acknowledges R06 as the selected research method, and asks for separate approval only if a concrete future implementation or production activation is proposed.

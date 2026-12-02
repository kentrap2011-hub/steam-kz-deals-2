# CHAT 3 — Deep Lite one-pass pilot and permanent activation

**Task:** `deep-lite-one-pass-pilot-permanent-activation-01`  
**Repository:** `kentrap2011-hub/steam-kz-deals-2` (`main` sole source of truth)  
**Source:** `WORKER_TASK_DEEP_LITE_ONE_PASS_PILOT_PERMANENT_ACTIVATION_01.md`  
**Source PR:** [#552](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/552), branch `implement/deep-lite-one-pass-20261201-chat3`  
**Status as authored:** `SOURCE_READY_DIRECTOR_MERGE` **conditional on the current exact-head mandatory CI becoming all-green**. Branch is not `main`, and active/live status cannot be claimed before Director acceptance and actual GitHub/site receipts.

## What was implemented

1. **One-pass semantic result:** `config/deep_lite_worker_prompt.md`, `config/deep_lite_contract.json`. A single read of the accepted Dossier V3 and exact pinned user profile, comparison with a small GitHub-selected set of accepted benchmark ratings, and only four free-text output categories: `positives`, `negatives`, `nuances`, `placement_reason` plus status/relative placement and opaque transport identity. No Stage 1/2, five-factor matrices, confidence percentages, source ledgers or second mandatory semantic pass.
2. **GitHub-owned queue and accepted receipts:** `scripts/deep_lite.py`, `scripts/ingest_deep_lite.py`, `.github/workflows/ingest-deep-lite.yml`. Validate source work semantic identity and Dossier accepted V3 canonical receipts against exact committed bytes/TTL, reject outdated profiles/Dossiers, ingested results independently (bad sibling quarantined; good sibling accepted), idempotent on identical retries, preserve existing V2 history, queue previously unanalyzed first and eligible older completed results afterwards.
3. **Live ranking and site:** `scripts/progressive_personalization.py`, `scripts/priority_ranking.py`, `scripts/build_final_visual_payload.py`, `web/app.js`, `web/progressive-personalization-ui.js`, `.github/workflows/build-daily-visual-payload.yml`. On production activation only accepted current Lite can supply personal Deep authority: fit 0–56 + deterministic wishlist 0/4 + GitHub-owned purchase 0–40. Old Fast/Deep may remain in archives but are not current score sources. All four original short qualitative sections are shown on game cards, with obsolete Fast badge hidden.
4. **Existing automated semantic worker:** permitted reuse of the disabled `Progressive Deep Worker` task (ID `6ab33ffbcfc08191ad491de136efd784`) with mandatory fail-closed read of **`main`** before each run. Its actual enabled state is a separate acceptance gate. The user-disabled **Dossier V3** Scheduled Task `6ab3fff7016881919ac6475022e31b5e` must not be re-enabled by this work.
5. The separate prior proposed Deep two-stage project remains frozen/inactive; no new Stage 1/2 processing or legacy Dossier automation.

## Real, isolated, six-game semantic pilot (not mocks)

Selection: first six normal first-pass games in the exact GitHub prepared manifest before analysis. All six have source AppID/title, accepted canonical Dossier V3 and exact pinned `gaming_taste_live.json` with verified Git blob.

| AppID | Game | Approx. fit /56 | Higher benchmark | Lower benchmark | Concrete comparative conclusion |
|---|---|---:|---|---|---|
| 1222680 | Need for Speed Heat | 42.0 | Mirror's Edge | Prototype | Tunable cars + risky night chases, but repetition and weak story |
| 1328670 | Mass Effect Legendary Edition | 28.0 | Stray | original Mass Effect | ME1 personal 2/5 is a genuine warning; remaster/ME2/ME3 mitigate, not erase, that warning |
| 1222700 | A Way Out | 36.4 | Prototype | Stray | Quick varied cinematic coop, but a second controller/player is mandatory |
| 1153640 | Chorus | 42.0 | Mirror's Edge | Prototype | Skillful drift/teleport combat progression vs repetitive errands |
| 1225580 | Fe | 28.0 | Stray | original Mass Effect | Strong atmospheric exploration, weak direction-finding and repeat mechanics |
| 1262600 | Need for Speed Rivals | 36.4 | Prototype | Stray | Two chase roles and tactical pursuit; 30 FPS PC constraint and unavailable historic online |

**Full text:** `reviews/deep_lite_pilot/20261201/submissions/App_<appid>.json` (four fields each, distinct original assessment). Semantic **elapsed time per game was not instrumented**; do not substitute the GitHub CI runtime for model analysis time. The pilot checks six real submitted texts against current exact Dossier, pinned user benchmark SHA, relative comparison ordering, independence when one sibling has a corrupt digest, no arbitrary fake precision, deduplication and post-cutover semantic/ranking projection.

**Pilot evidence:** `Validate Deep Lite one-pass pilot` GitHub Actions was successful for initial six-game ingest on [run 46717539218](https://github.com/kentrap2011-hub/steam-kz-deals-2/actions/runs/46717539218) and for later six-game plus active-path regressions (e.g. [run 46720124218](https://github.com/kentrap2011-hub/steam-kz-deals-2/actions/runs/46720124218)). Actual sandbox ingest generated a six-item state and zero rejected results (CI artifacts retained). The historical Fast/Deep regression suite is explicitly scoped to the inactive Legacy mode; live Lite suite tests the new mode rather than silently accepting old ranking semantics.

## Mandatory transition gates / live state

- **Branch contract:** `production_active` and `active=true` staged in the source PR; this **does not change current main** until Director merges this exact source PR.
- **Source acceptance:** Director must independently confirm current PR head, all mandatory exact-head CI green, mergeability, actual content scope and user grant; worker must **not self-merge** under `DIRECTOR_PROTOCOL.md`. Task's user grant specifically allows this production transition without another question after those gates.
- **External scheduled semantic worker:** verify the existing Deep worker was repurposed and enabled, but only runs when main is activated; GitHub workflow itself cannot generate semantic judgments.
- **After Director merge:** read actual main flags, persisted Lite work/state, first live accepted Lite receipt, canonical score and resulting visual/site output. Without these receipts, final public status is not `ACTIVE_AND_LIVE_VERIFIED` or `ACTIVE_SITE_PUBLICATION_PENDING`.
- **Rollback:** revert PR #552 through Director if cutover acceptance fails, or gate `config/deep_lite_contract.json` back to `pilot_only,active=false` by reviewed source commit and disable only the Deep scheduler. Do not delete historical Fast/Deep state or change Dossier V3.
- **Other worker isolation:** manual Dossier V3 and user-disabled Dossier scheduler unchanged. CHAT 2-owned Pages degraded publication workflow unchanged; this PR only integrates game-card read model and scheduled visual refresh.

## Handoff for Director

Source PR **#552** is the sole merge target. Its authoritative link and acceptance gates above substitute for repeated manual permission; current mandatory CI and head SHA **must** be checked afresh. After authorized HEAD-bound merge, run/verify exact main GitHub-owned writer and site release, and confirm the existing external Deep semantic task is enabled. If main is not merged, **no live production claim**.

## Activation and CI final worker readback — 2026-12-01

- **Worker source implementation**: the exact tested executable tree at commit `5b3e9e59529f59968f189bc1e5ed2aee9080bb56` has 14/14 GitHub Actions PR workflows completed **successfully** (including `Validate Deep Lite one-pass pilot` run 46721661620, `Validate Progressive PASS 2 core` 46721661558, `Validate site publication resilience` 46721661547, `Steam KZ production shortlist` 46721661484 and browser/site tests). Subsequent report/CURRENT_TASK-only commits do not change executable, semantic, scoring or workflow source; Director must still check exact PR head before merge.
- **Deep Lite external semantic scheduler**: existing task ID `6ab33ffbcfc08191ad491de136efd784` renamed **Deep Lite Worker** and verified via Automations readback **is_enabled=true**. Existing hourly schedule retained (`BYMINUTE=30`). At every invocation it reads `main/config/deep_lite_contract.json` and stops on a missing/inactive contract; as of this report, `main` does **not** contain the accepted active Lite change, hence this task performs no semantic work before the Director's merge. No uncontrolled old Deep work is authorized.
- **Dossier V3 external scheduler**: task ID `6ab3fff7016881919ac6475022e31b5e` verified **is_enabled=false**, unchanged by this Chat. Manual Dossier V3 stays enabled by its separate existing authority and unchanged source.
- **Old Fast/Deep ranking authority**: not yet retired in main; branch code strictly retires it only when Lite contract is active. The frozen two-stage Deep remains inactive. Site/live source readback **not yet available**, because source PR #552 is still unmerged.
- **Final worker handoff status**: **`SOURCE_READY_DIRECTOR_MERGE`**. Director owns exact-head merge and subsequent main/live receipt/site readback; owner already authorized this conditional cutover. No extra QA chat or repeated owner confirmation required by this task.
- **Quality caveat:** qualitative personal rankings are evidence-backed estimates tied to current profile/Dossiers, not direct owner ratings. Pilot tie scores 42.0 and 36.4 are intentional broad intervals, not measured precision. The six-game result is real; per-game semantic elapsed times were not collected and are not represented by CI durations.
- **Why the worker effort was long:** independent Github CI inspected old-stage legacy assumptions and a time-dependent browser fixture, in addition to the six-game pilot. The suite now gates old PASS1/PASS2 archive assertions in explicitly inactive mode while testing active Lite separately, and the accepted V3 backfill is cached within a checkout to avoid repeated receipt scans. Route recorded in `PROJECT_ROUTES.md`.


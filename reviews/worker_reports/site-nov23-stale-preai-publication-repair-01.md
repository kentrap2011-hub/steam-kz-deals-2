# ЧАТ 2 — Site Nov 23 paid catalog: removal of historical grouping comparison

- **Repository:** `kentrap2011-hub/steam-kz-deals-2` / main
- **Source PR:** [#543](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/543), `fix/site-nov23-preai-multigame-family-01`
- **Status:** awaiting updated exact-HEAD PR-only CI; NOT merged/deployed.
- **Scope:** explicit user instruction to REMOVE, not downgrade, historical pre-AI purchase-family comparison. No production, no schedule change, no live Pages deployment.

## Verified original failure

- Paid site `data/production/site/current_status.json` last full generation: 2026-11-23 at 16:22:19Z. Later visual commits were giveaway-only, not fresh paid publications.
- First blocked producer: `Build pre-AI deterministic payload`, step `Build purchase-family graph`, runs [45329095858](https://github.com/kentrap2011-hub/steam-kz-deals-2/actions/runs/45329095858) Nov 24 and [46616630169](https://github.com/kentrap2011-hub/steam-kz-deals-2/actions/runs/46616630169) Dec 1. Error: `Pre-AI family grouping differs from comparable validated control families`. This was a hard comparison of current grouping against `data/cache/offer_family.validation.json`.
- Current Dec 1 successful collector has 760 complete paid rows and matching mailing feed, including `Sub_648168` (Middle-earth: The Shadow Bundle) and `App_356190` (Shadow of War), but not separately discounted `App_241930` (Shadow of Mordor). A Sub containing an undiscounted game must not be assumed to contain only its one discounted base.
- The full ephemeral current Store payload from the failed producer was not persisted; actual next live refresh is not yet demonstrated.

## User-selected fix and current behavior

1. **Removed entirely** `OLD_CONTROL`, `validated_multi_game_package_bases`, `compare_control`, every `compare_control` invocation, `validated_control_comparison` from family graph output, historical control status/identity mismatch guard and corresponding tests. **No background reporting** of previous grouping differences.
2. Current-only resolver: Sub joins a single discounted base only if all its included additional AppIDs, if any, are currently classified as DLC for that same base. Multiple current candidate bases yield independent franchise bundle. If other included AppIDs are not classified in current eligible data, Sub remains independent rather than incorrectly conflating unrelated titles. It is not labelled confirmed multi-base solely from its app count.
3. **Known limitation/tradeoff:** an edition containing a discounted base plus a DLC not itself in the current paid candidate feed remains an independent package pending semantic evaluation, rather than automatically merging with the base. This avoids asserting unseen DLC identity and is an intentional conservative grouping, not a proof of extra full games.
4. `scripts/test_pre_ai_family_current_packages.py`: offline fixtures for multi-game package with one on-sale base, one-app package, currently classified same-base DLC, package contents changing between current inputs without any historical comparison, and source-freshness rejection. PR-only CI also exercises retained feed/source-freshness, visual receipt/material and publication-resilience checks. All old-control-specific assertions removed.
5. The route and rationale are in `PROJECT_ROUTES.md` and `PROJECT_DECISIONS.md`. The current-source checks (source stamp, classification completeness and actual assigned keys) are **not** historical comparisons and remain unchanged.

## Independent other observations

- Nov 27–30 canonical feed QA rejected `manifest_needs_tuning` / `source_needs_tuning`; Dec 1 760-row feed reported `needs_tuning=false`. No QA bypass.
- Dec 1 visual full `build` was skipped despite overall workflow success. Giveaway-only updates do not refresh paid catalogue.
- Separate Pages artifact visibility failure in run 46634330507 is independent of family grouping.

## Acceptance / follow-up

- Required: updated exact-HEAD CI of PR #543, PR stays open for Director review/merge; no worker self-merge.
- Then next separately authorized/permitted full GitHub-owned Steam→feed→pre-AI→paid visual→Pages cycle; verify source-bound current status and live paid date. No live production claims from offline CI.

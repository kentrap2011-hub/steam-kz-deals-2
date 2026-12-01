# ЧАТ 2 — site statistics V3 and Deep current scope correction (2026-12-01)

## Verified incident
- Screenshot at ~21:30 user time shows Dossier 0/685 with no last write, Deep 45/120 and October last write. Main `data/production/site/current_status.json` generated 2026-12-01 17:24:42Z reports Deep 46/708, and `data/production/pre_ai/progressive_pass2_work.json#scope` contains current all-game history counters for 708.
- `web/app.js::renderStatisticsView` deliberately chose old `visual.processing_status` for *all* statistics whenever the visual included Deep-history metadata. An independent, current `web/data/status.json` therefore could not override older top-100-stage counts.
- `progressive_personalization._dossier_processing_metrics` reports legacy Dossier V2 manifest/group progress (0/685); the enabled Dossier V3 canonical store contains 113 accepted receipt/store pairs across two snapshots (13 current, 100 previous at initial check), but old V2 statistics never counted these. Never equate 113 historical accepted objects with 113 current snapshot completions.
- A successful Pages deployment does not itself attest the actual cached live browser contents. Older failures with status omission were a distinct metadata issue and were already resolved by a subsequent successful site status publication.

## Bounded change
- New `scripts/site_v3_statistics.py` projects GitHub-accepted, provenance-checked V3 records using existing `dossier_v3_canonical.inspect_accepted`. Current and historical snapshots are separately validated, and an invalid/unpaired record fails closed. Historical objects are verified as of acceptance time (not falsely represented as current unexpired research).
- `scripts/build_site_status.py` adds independent V3 metrics and accepted store/receipt Git-tree SHA source bindings; copies the GitHub-owned current Deep history scope from PASS 2 work with arithmetic and source validation. Does not mutate V2, V3, Deep semantic input, production rankings or research.
- `web/progressive-personalization-ui.js` adds source selection and V3-specific visible counts. `web/app.js` consumes one coherent latest site status instead of mixing the top-100 visual with the all-game status. `web/index.html` changes the JS cache key.
- Existing `build-site-current-status.yml` receives V3 store/receipt triggers; PR-only `validate-site-publication-resilience.yml` executes new Python and JS tests. GitHub remains sole producer/retry/scheduler authority; no new recurring stage or automation.
- Regressions: active 13/685 versus historical 100, current all-scope Deep 46/708 versus old visual 45/120, missing/forged V3 pair failure, mixed-scope rejection, two-stage visual authority.
 
## Release boundary
- One source PR to main. No self-merge, semantic workers, manual V3 store rewrites, forced production or invented live confirmation.
- Check **exact final source HEAD** GitHub Actions PR CI, then Director acceptance/merge. After merge confirm normal GitHub status build and Pages publication, plus live cache-bypassed content if accessible.
- The initial 13+100 count is an observation, not a promise that the number cannot change before publication.

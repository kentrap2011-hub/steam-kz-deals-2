# Dossier V3 clean-room six-game research — run 03

**Status: DONE.** Six of six fixed games researched from external pages and saved as six new independent 18-field JSON research records. Source branch: `sandbox/dossier-v3-cleanroom-six-game-r03-20261130-chat1`; base: `main`.

**Draft PR:** https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/518

## Records

| AppID | Exact researched product | New file |
| --- | --- | --- |
| 1000010 | Crown Trick | `reviews/dossier_v3_cleanroom_r03_20261130/App_1000010.json` |
| 102600 | Orcs Must Die! | `reviews/dossier_v3_cleanroom_r03_20261130/App_102600.json` |
| 1029690 | Sniper Elite 5 (base game) | `reviews/dossier_v3_cleanroom_r03_20261130/App_1029690.json` |
| 49520 | Borderlands 2 (base game) | `reviews/dossier_v3_cleanroom_r03_20261130/App_49520.json` |
| 499180 | Braid, Anniversary Edition | `reviews/dossier_v3_cleanroom_r03_20261130/App_499180.json` |
| 501590 | Bulletstorm: Full Clip Edition | `reviews/dossier_v3_cleanroom_r03_20261130/App_501590.json` |

## Research provenance / entitlement distinction

This was **real external research**, not a memory-based reconstruction: directly opened each game's official Steam product page (or its accessible same-product URL), actual Steam Community player review pages, and substantive expert reviews; where entitlement was critical, opened primary material including official DLC listings, Rebellion season-pass guidance, and the Steam-hosted Borderlands 2 1.4.0 patch notes (9 April 2013). No earlier Dossier of any version, result comparisons, QA files, worker reports, old PRs/diffs, or historical task samples were consulted.

**Confirmed paid/free boundaries:** Crown Trick's `Requiem of Elements` is separate **free** DLC; Orcs Must Die! base includes Nightmare but has extra **paid** map/equipment DLC; Sniper Elite 5 base includes Axis Invasion, campaign co-op and Survival while season passes add distinct content; Borderlands 2's **UVHM was added by an ordinary free game update**, requiring TVHM completion and level 50, while paid Upgrade Packs expanded the level ceiling and associated higher-level content; Braid Anniversary includes the new commentary/puzzles in the target edition; Bulletstorm Full Clip includes Echoes/Anarchy/Overkill (Overkill unlocks after campaign), while Duke Nukem's character replacement is separate paid DLC/bundle content.

**Uncertainties retained in records:** current 2026 prevalence of historically reported technical issues, live multiplayer population/connectivity where applicable, some precise edition-specific optional feature unlocks, and differences between player/critic estimates of time to finish. Official language claims are limited to what each exact Steam edition lists; no inference of official Russian support from Russian-language reviews.

**Isolation and exclusions:** Six create-only JSON files plus this report on a fresh sandbox branch. No shared state, code, production, scheduled jobs, Assembly, independent QA, historical comparison or merge; PR remains draft.

# Dossier V3 — clean-room six-game research R05

**Status:** DONE  
**Task:** `dossier-v3-cleanroom-six-game-research-05`  
**Worker:** ЧАТ 1 (пятый независимый запуск)  
**Source of truth:** `main`  
**Output branch:** `sandbox/dossier-v3-cleanroom-six-game-r05-20261130-chat1`  
**Draft PR:** https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/520

## Completed records (exact task order)

Each entry contains exactly 18 filled fields and was committed to GitHub *before researching the next assigned game*.

| # | Steam AppID | Assigned title/edition | Committed file | Individual commit |
|---|---|---|---|---|
| 1 | 1000010 | Crown Trick | `reviews/dossier_v3_cleanroom_r05_20261130/App_1000010.json` | `1a19d9f3508e841303e7a6b4ccc2884093dbfc2c` |
| 2 | 102600 | Orcs Must Die! | `reviews/dossier_v3_cleanroom_r05_20261130/App_102600.json` | `9df62b6f632bc6a4db1a89537c311e5071a346f8` |
| 3 | 1029690 | Sniper Elite 5 (base) | `reviews/dossier_v3_cleanroom_r05_20261130/App_1029690.json` | `f68948d382d9742ab167ddc1f0746835149fe718` |
| 4 | 49520 | Borderlands 2 (base) | `reviews/dossier_v3_cleanroom_r05_20261130/App_49520.json` | `d86cc60a75ecf98ccbd8934358b91e349f28f884` |
| 5 | 499180 | Braid, Anniversary Edition | `reviews/dossier_v3_cleanroom_r05_20261130/App_499180.json` | `f6f67539a7e6f31f2cbdd91fefa7c126935f38c7` |
| 6 | 501590 | Bulletstorm: Full Clip Edition | `reviews/dossier_v3_cleanroom_r05_20261130/App_501590.json` | `3e0d1db2ec771ae71e3972dc0bfea449371c8f52` |

## Research provenance / method

Actual external pages **were opened and read** during each game's research, including Steam product pages when age gates allowed; Steam Community player review pages, including substantive positive and negative comments; player discussions; editorial reviews; and developer, platform, publisher or Steam patch/DLC descriptions where relevant. If a Steam product or DLC page was age-gated, accessible SteamDB metadata and other official sources were used rather than claiming the blocked page was read. URLs especially relevant to disputed edition or access claims are inside each record's `optional_source_links` field.

No previous Dossier (OLD, Lean, V2, V3), prior sample results or comparison reports/PRs were read. The full standalone JSON was persisted immediately after research into each individual game. No six-game advance research, no results batch write at the end and no historical comparison.

## Material uncertainties / limitations

- Crown Trick: a distinct free *Requiem of Elements* DLC is not automatically equivalent to the base installation; present-day isolated technical complaints remain unverified.
- Orcs Must Die!: original base game is single-player; separately sold add-on traps/maps are distinguished from base; historic key-binding/compatibility complaints not established as current.
- Sniper Elite 5: paid expansion missions are separate from base game; contemporary matchmaking availability and the current prevalence of older bugs are unconfirmed.
- Borderlands 2: official 2013 patch notes clearly distinguish free UVHM mode from paid level-cap upgrades; some individual player reports about the mode's visibility without DLC contradict this, so current-client configuration remains an explicit unresolved question, not a basis to assume UVHM requires DLC.
- Braid, Anniversary Edition: circa 40 *new rooms* include hubs and demonstrations, not 40 wholly new puzzle levels; the exact count of substantive puzzles differs by counting method; older localization complaints may have been partly addressed by subsequent updates.
- Bulletstorm: Full Clip Edition: the Duke Nukem Tour character swap is separate DLC/possible bundle inclusion, unlike built-in Overkill and remastered old challenge maps; Anarchy lobby activity in late 2026 is not verified.

Only the prescribed isolated sample and this worker report were written; no code, workflows, production, Deep, assembly, extra QA, audit or merge was performed.

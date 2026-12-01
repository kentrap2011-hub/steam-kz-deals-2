# Dossier V3 R06 — manual 20 research quality baseline (2026-12-01)

## What is actually proven

Owner manually launched the one-stage R06 researcher, which created 20 immutable 18-field candidate JSONs in `data/ai_inbox/dossier_v3/` in exact GitHub-issued order, all accompanied by matching accepted receipt in `data/control/dossier_v3/accepted/` and canonical data in `data/cache/dossier_v3/` on main. Snapshot: `3e65cb431e6708ea8112fe4946254e7387bc552063c3bddb47ebad4613dcd96a`.

First new candidate commit: `17188ff33fcef77ddf3863c850e8ffd3b9630d13` at 2026-12-01T05:39:11Z, AppID 1012880 60 Seconds! Reatomized. Twentieth: `5e26d2d46b9f5278a380ccecb54a44ef140bd020` at 2026-12-01T06:00:15Z, AppID 1102130 Florence. Span 21m 04s, nominal ~1m06s between commits. This measures **publication cadence**, not every game's entire independent research time.

## All-20 structural and substantive content review (NOT an independent re-research)

- Exact count: 20/20 real candidates and 20/20 receipts/stores; all 18 required fields present; each has substantive description of gameplay, edition, positives, negatives, technical status, conflicting viewpoints.
- Across 13 substantial prose fields, average ~8,620 characters/game; min ~6,942, max ~10,244, median ~8,601. First five average ~7,299 characters; last five ~9,821. Thus **no measurable end-of-batch shortening**. Length is NOT an objective quality score.
- Each dossier recorded 5–7 external URLs, spread across ~3–7 distinct hosts; there is no hard source-count quota. Source links are not cryptographically linked to individual claims and not all links were opened in this review.
- Four-word phrase overlap between different game narratives was very low (highest Jaccard ~0.004 in 190 pairs); narrative fields are at least 333 characters long. No wholesale text reuse spotted; this does NOT establish factual originality.
- The 20 apps are `1012880,10150,1041920,1042490,1042550,10500,1057090,1067540,10680,1069160,1069740,1070330,1076200,1084640,108800,1088790,1088850,1089980,1097840,1102130`. Nineteen are marked refresh_required, one missing_dossier (Gears 5 AppID 1097840) in the source snapshot; manual worker correctly followed GitHub's current order, despite a separate unresolved issue with its priority.

## Focused independent factual spot checks

Manual 20 submissions did not include live per-source quote/claim proof. Spot checks compare high-risk edition/access/modern-status statements from a deliberately varied subset against primary official public sources:
1. `10500` Total War EMPIRE – Definitive: DLC folded into Definitive release in November 2018, supported by [Steam news](https://steamcommunity.com/app/10500/allnews/).
2. `1069160` SKALD: paid Reinforcement Pack adds a merchant Malachai and concrete content, supported by [Steam add-on](https://store.steampowered.com/app/2902190/).
3. `108800` Crysis 2 Maximum Edition: nine multiplayer maps and extra content supported by [Crytek announcement](https://www.crytek.com/news/be-the-ultimate-weapon-with-the-crysis-2-maximum-edition).
4. `1069740` Seen: Steam still lists Early Access and an over-five-years-old developer update, supported by [Steam store](https://store.steampowered.com/app/1069740/Seen/).
5. `1088790` Rebel Inc: Escalation: 2026 Arcade Mode and May 6 Patch 1.6.2 are corroborated by [Steam store](https://store.steampowered.com/app/1088790/) and [Ndemic official](https://www.ndemiccreations.com/en/news/247-rebel-inc-arcade-mode-update).
6. `1088850` Marvel Guardians: Steam marks Russian interface/full audio/subtitles and Denuvo on [store](https://store.steampowered.com/app/1088850/?l=english).

No clear error found in these selected claims. This is **not proof** that the other thousands of factual statements or every source URL are correct. Evidence for old game and edition year, all quoted criticism and access to each multiplayer mode was not exhaustively audited. A rate of ~one game per minute is unusually brisk and creates a genuine potential reliability risk, even though the published output is substantial.

## Provisional verdict and user-authorized trial

**PROVISIONAL_PASS_FOR_EXPERIMENT, NOT UNCONDITIONAL_QUALITY_PASS.** The first 20 are sufficiently complete and sampled key facts sufficiently credible to try a **single manual experiment up to 40 NEW games**, as the user requested. No permanent numeric cap is authorized or recommended on this evidence alone. Automated ChatGPT Dossier scheduled task is disabled after repeated zero-output runs; manual only.

For the 40-game trial, use the same GitHub-owned exact current scope and `config/dossier_v3_manual_worker_prompt.md`; save one candidate immediately after researching each game. No self-QA, production queue reorder, or invented test logs in 18-field JSON. When complete, review at least 3–4 deliberately diverse dossiers from each group of positions 1–10, 11–20, 21–30, 31–40, including last five, against primary sources and substantive professional/player review evidence. Compare observed edition/DLC errors, current-state claims, factual precision, duplicate boilerplate, source access, contradictions, and technical issues with the 20 baseline. Compare per-game public write timestamps where available. Claim 40 safe only after this review, not on file count or prose volume. If fewer than 40 finish, record actual amount and concrete stop cause; no extrapolated full-batch result.

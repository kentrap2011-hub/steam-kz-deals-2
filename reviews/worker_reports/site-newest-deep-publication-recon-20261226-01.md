# ЧАТ 1 — catalog newest / Deep publication: incident reconstruction, 2026-12-26

Task: `site-newest-deep-publication-recon-20261226-01`. **Final status: NEEDS_OWNER_DECISION.** RECON complete for reported incident, no confirmed implementation defect inside the approved existing policy. No source fix, policy change, live trigger, merge or deployment performed. Director-only acceptance.

## START / scope and architecture preflight

Read main CHAT_PROTOCOL, CHAT_CONTEXT, PROJECT_ROUTES, relevant PROJECT_DECISIONS (VISUAL-001/002, V3-only public purchase authority 2026-12-09), CURRENT_TASK (read-only), daily_execution_contract, execution_ownership_contract, purchase_v3_publication, Deep Lite contract, purchase V3 model policy. Registration #1006 checked OPEN, exact HEAD `e91ba7d5c39bf1c2881be53b1eae92031aa36401`; task read only at that immutable HEAD. Registration remained pending at report branch creation; main handoff and other tasks left untouched per START restriction. Work limited to this repository. Checklist: reconstruct live vs main, timestamps, accepted games including exclusions, ownership/expiry, failing predicate, frozen reproduction, acceptance evidence/limitations; report here. No score, top-100, source freshness, sorting, design, schedule, retry or ownership edits. No production dispatch, semantic execution or fabricated data.

GitHub Actions owns deterministic publication under execution_ownership_contract and daily_execution_contract. Daily contract commercial_refresh specifies at most one nightly commercial collection/day and no intraday external lookup; visualization_consumption specifies progressively updated semantic overlay. The specialized config/purchase_v3_publication.json explicitly sets maximum_collection_age_hours=18, publication_policy=v3_only_verified_last_good_or_unavailable, no polling or V2 fallback. Deep Lite contract explicitly preserves current commercial gates. Changing the 18-hour predicate or permitting a new ranking over historical prices would be a change of commercial freshness/publication policy, not a bug fix under the task. This would require an explicit owner decision and canonical contract before implementation. GitHub would remain the owner; no new recurring stage, queue, retry or semantic work is proposed.

## Incident evidence (UTC; Samara UTC+4)

- Source mailing starts 2026-12-25 20:44:24.263675 UTC (26 Dec 00:44:24 Samara); observations 20:47:24.284112 UTC (00:47:24). Source cutoff **26 Dec 14:44:24.263675 UTC = 18:44:24 Samara**. This follows the exact original mailing source, not a later observation/analysis time.
- [Ingest 51961171123](https://github.com/kentrap2011-hub/steam-kz-deals-2/actions/runs/51961171123): job 160654554490, 40 accepted / 0 rejected / 0 duplicate, persisted 14:34:07 (`3d46ba257`), before cutoff. Latest good subsequent full view commit `b6c65942524b66bbd6fec2d79ec3e1cdd5f3f722` saved 14:40:36; visual blob `6f323cbfb8e889e1f57d5f03a5a6d016ed028509`, semantic snapshot 14:37:54.481380, verified 14:38:29.041355. 100 items, last score 45.1898. Latest catalog additions 14:38:27.808297 UTC (18:38:27 Samara), six tied cards (ranks 47,53,58,59,79,97).
- [Failed ingest 51978792529](https://github.com/kentrap2011-hub/steam-kz-deals-2/actions/runs/51978792529): job 160710232027 failed 16:58:36 in live_build -> deep_lite.build_work -> anchors -> _baseline_anchors -> _read_pinned_profile, HTTP 503 Backend.max_conn reached. This is a separate transient external failure before canonical persistence; not the catalogue cause. No retry behavior changed.
- [Successful ingest 51980967900](https://github.com/kentrap2011-hub/steam-kz-deals-2/actions/runs/51980967900): job 160717097989, two exact batches, 80 acceptances, zero rejected, zero duplicate, persisted main `2082357b6b11200c785f75cd78e8e5ea5cd7da31` at 17:17:38 (push 17:17:41). State blob `9fd05d93568d6d7d8ba511233d790641c4324b93`. All 80 actual state receipts joined by log item_id and checked title/fit/points. No other state commit after 14:38 and before the 22:02 Samara incident. Failed ingest was therefore not a lost-batch explanation.
- [Full visual 51981358841](https://github.com/kentrap2011-hub/steam-kz-deals-2/actions/runs/51981358841): scope job 160718337277 logs `source_integrity_ok=true compatible=false full_progressive_build_required=true reason=deep_lite_material_provenance_mismatch`; full job 160718556749 logs `PURCHASE_V3_CATALOG_RESULT {"catalog_count":100,"ranked_count":100,"reason":"commercial_collection_delayed","source":"2026-12-25T20:44:24.263675+00:00","status":"stale"}`. New visual generated 17:20:27.774399 UTC = 21:20:27 Samara, age 20h36m. Persisted exact snapshot `2338ddee3350fd05a6eaf0fbee49eae75eb50996`, blob `17dc4ad4e06f13f9c1da55346f4055f65261dda2`. New Deep material bound, processing status last write 17:17:04.035661 (21:17); 362 current-family Deep authoritative, 354 fit / 8 not fit, independent unique game status 368 completed / 360 fit / 8 not fit. Legacy top-level items=0 by V3-only fallback handling; public view has 100. Receipt 17925560347 states fresh_build=false, degraded/no_fresh_build, deterministic_refresh_preserved_semantic_history; workflow success != fresh paid ranking.
- [Deploy 51981887044](https://github.com/kentrap2011-hub/steam-kz-deals-2/actions/runs/51981887044) job 160720018784 verified canonical/staged visual SHA-256 `9caedfd6a759a11f5bef00e3c46c15a96548933840b06d0afab8cb5332c21c42`, source visual blob `17dc4ad4e06f13f9c1da55346f4055f65261dda2`. Success, not new ranking.
- **Independent live readback:** opened https://kentrap2011-hub.github.io/steam-kz-deals-2/ in cloud Chromium; UI showed 100 offers, "Последнее обновление цен — 26 дек., 00:47. Цены могли измениться. Рейтинг рассчитан по данным снимка." Chose "Сначала новые": Wolfenstein: The Two Pack (#47), then Afterimage (#53), AfterFusion (#58), Valkyria Chronicles (#59), GOD EATER TRILOGY (#79), RollerCoaster Tycoon Double Pack (#97); all “В списке с 26.12.2026, 18:38:27 GMT+4”. Read live /data/current.json by DOM text (5,178,335 characters, 5,748,151 UTF-8 bytes), parsed 100 rows, exact timestamps/status/seal, computed SHA-256 with standard SHA-256 implementation self-tested using abc; hash **exactly matched** staged/committed SHA above. Browser JSON AX tree initially timed out due size, then bounded DOM read succeeded. Actual browser content/current.json equals canonical incident publication, so no client caching/CDN mismatch as cause.
- Compared old `b6c659425...` vs `2338ddee...`: parsed entire `purchase_v3_view` and `catalog_items` equal **exactly**, unchanged verified_view_sha256 `97ac29e50780dfd11997ffa4e8ae095843d5f714465b08d9d82362ad97a15ad5`. Verified time remains old, not fabricated. New status stale, prices_historical=true. Main at report branch base `5c7e7b20d9ac5e60e09f26f73c58827cb1dc57ae` still had exact incident visual blob with same verified/catalog data.

## Exact predicate and reproduction

`scripts/purchase_v3_publication.py` at frozen incident blob `6d27152f3c3a28574f6ee715ecf75bffdc36072d` (byte-identical to main source read):
- fresh() lines 306–313 requires validated complete doc, exact source and bindings, start <= observation <= now AND now-start <= timedelta(hours=18).
- usable() lines 262–291 additionally checks source/sale digest, schema-specific current collection scope/bindings/manifest and evidence. The 18h condition alone is sufficient to block at 17:20, regardless of other gates; latest prior view verified from same snapshot. collection_delayed() lines 710–720 returns true for valid complete older/aged source. attach_view() lines 997–1006 returns missing_or_stale_collection before model.replay at 1031, so there is **no post-Deep V3 purchase score, rank, top100 selection or per-offer exclusion** calculated in this rebuild. Source was 20h36m old.
- final producer `scripts/build_final_visual_payload.py` lines 1329–1348 invokes attach_view with full rank_inputs, seals only fresh, then on missing_or_stale_collection calls carry_or_recover_view. carry_last_good_view lines 935–971 confirms prior exact view, original timestamp chain, verified<=now, verification-age <=18h, compatible bindings, SHA/structure, then copies old view unchanged and marks commercial_collection_delayed/prices_historical. This was the executed branch (identical whole view and seal). No V2 fallback.
- `web/app.js` init fetches no-store; actual live verified. `web/progressive-personalization-ui.js` validatedPurchaseCatalog 190ff uses only V3 projection, filters expired and historical unknown expiry, never recalculates ranking; added_newest sorts catalog_added_at_utc descending with stable canonical tie and unknown dates last (263,281,352–380). project_v3_catalog 631ff preserves date for existing anchor, assigns now only to newly added anchor. Deep acceptance time is not a catalog addition. This is not a sort bug.
- Existing explicit native test `scripts/test_purchase_v3_publication.py::test_live_audit_and_publication_agree_at_source_deadline` tests microseconds -1,0,+1; test_source_age_and_binding rejects stale and invalid binding; test_verified_last_good_is_exact_and_fail_closed protects historical carry/tampering. These are **intentional contracted behaviors**, not an accidental off-by-one.
- Extracted exact production functions (AST of frozen same-byte source, model.timestamp/canonical_key exact code, stub only matching fixture bindings/mode and no alternate compatibility; no network, no production writes) and ran Python against incident source/observation/last-good/build timestamps plus synthetic sealed one-card fixture. Output:
```
last-good fresh= True delayed= False
deadline-1us fresh= True delayed= False
deadline fresh= True delayed= False
deadline+1us fresh= False delayed= True
after-ingest actual generated clock fresh= False delayed= True
invalid binding / timestamp: fail closed
changed score rejected
removed seal rejected
changed bindings rejected
expired original verification rejected
EXTRACTED_PRODUCTION_PREDICATES PASS: age boundary, exact historical carry, integrity denial
```
This reproduces failing age predicate independently and positive/negative carry/integrity cases; not an actual full native checkout, schema-3 observation replay, full CI, or counterfactual changed-policy ranking. Direct checkout unavailable (mirror HTTPS requires credentials after configuring provided CA); large one-line observation artifact exceeded connector transport. No need to weaken any gate to diagnose. The sealed prior and production log prove that the *actual* view was carried; the raw commercial observation file is not claimed independently validated here. No possible final new ranks asserted.

## All accepted games: incident scope and subsequent frozen observation

In the report-time 22:02 Samara incident, exact state commit 2082357b6 contains two batches:
- Receipt A = 2026-12-26T17:17:03.946716+00:00 (21:17:03 Samara), 40 entries; manifest `1a00604fa40483653cb8a0b94c17a7e5cd4fc6e119b797acdd694888798ab1d8`.
- Receipt B = 2026-12-26T17:17:04.035661+00:00 (21:17:04 Samara), 40 entries; manifest `74a420173a08d287e05e440024c3dba4de22f8060c0838e5cf448862c0531a5e`.
- Frozen source context at 2338ddee, `data/production/pre_ai/progressive_candidate_context.jsonl` blob e0a6fb7aa262aa270ea9ca1b6974fefd479cc2fa: **80/80** exact AppID family candidate join, all fit, both existing strong and moderate deterministic deal alternatives INCLUDE (not proof of eligible V3 purchase-route). 2 have more than one context (use exact App subject where available). All expiry 2027-01-04T18:00:00+00:00 (=22:00 Samara), none expired at incident. Owner snapshot config/steam_owned_library.json dated Dec 5 (blob cc2039396b9485d45c5801c3a093656888d308e6): none of 80 AppIDs in positive owned-App export; omission is **unknown**, never verified unowned. Visible old member ownership all unknown. No game proven excluded for ownership/expiry; V3 exact per-offer commercial eligibility and counterfactual rank not evaluated after freshness gate.
- 16 of 80 already old anchor cards, 7 only visible member, 57 absent entirely from old public top100. All 80 new fit scores not inserted into displayed purchase ranking; absence in old view does not prove a specific below-top100, overlap or blocked-offer reason for new scores. These groups account for every acceptance. Old catalog date remains original; non-anchor has no own catalog date. Table contains historical actual ranks/scores and commercial App prices only (not newly ranked prices). All rows fit, INCLUDE/INCLUDE for pre-AI family, unknown ownership, known common expiry as above.

| AppID | Game (accepted title) | Receipt | Fit /56 | Frozen App price RUB | Old V3 anchor rank / score / offer | Published catalog added UTC | Other visible offer ranks (content member) |
|---|---|---|---:|---:|---|---|---|
| 307780 | Mortal Kombat X | A | 39.46422 | 241 | #44 / 47.216 / Bundle_10410 | 2026-12-25T20:58:24.029637+00:00 | — |
| 241930 | Middle-earth™: Shadow of Mordor™ | A | 39.19028 | 241 | #8 / 50.5422 / Sub_51209 | 2026-12-25T20:58:24.029637+00:00 | — |
| 710920 | Darksiders Genesis | A | 38.88783 | 159 | #30 / 48.1072 / Bundle_44666 | 2026-12-25T20:58:24.029637+00:00 | — |
| 1266700 | Destroy All Humans! 2 - Reprobed | A | 38.42561 | 371 | — | — | — |
| 803330 | Destroy All Humans! | A | 38.33922 | 222 | — | — | — |
| 867210 | Songs of Conquest | A | 38.06510 | 490 | — | — | — |
| 311290 | SpellForce 3 Reforced | A | 37.79863 | 371 | — | — | — |
| 692850 | Bloodstained: Ritual of the Night | A | 37.79831 | 521 | — | — | — |
| 539470 | Police Stories | A | 36.20444 | 140 | — | — | #66 (Bundle_35443, 46.3045) |
| 232890 | Stronghold Crusader 2 | A | 36.02390 | 84 | #11 / 49.6698 / Sub_81764 | 2026-12-25T20:58:24.029637+00:00 | — |
| 610370 | Desperados III | A | 35.86550 | 418 | — | — | — |
| 1150530 | Wizard with a Gun | A | 35.30833 | 230 | — | — | #80 (Bundle_65622, 45.8815) |
| 1466640 | Road 96 🛣️ | A | 35.10069 | 241 | — | — | — |
| 55150 | Warhammer 40,000: Space Marine - Anniversary Edition | A | 34.94990 | 449 | — | — | — |
| 803050 | Per Aspera | A | 34.37500 | 273 | — | — | — |
| 375530 | Football, Tactics & Glory | A | 34.30637 | 172 | — | — | — |
| 829590 | CryoFall | A | 34.05650 | 93 | — | — | — |
| 248610 | Door Kickers | A | 33.97907 | 140 | — | — | — |
| 1944430 | Amnesia: The Bunker | A | 33.83486 | 230 | #82 / 45.8197 / Bundle_41033 | 2026-12-25T20:58:24.029637+00:00 | — |
| 1310410 | Alone in the Dark | A | 33.60137 | 418 | — | — | — |
| 388410 | Darksiders II Deathinitive Edition | A | 33.59936 | 135 | — | — | #30 (Bundle_44666, 48.1072); #95 (Bundle_10464, 45.3069) |
| 214510 | LEGO® The Lord of the Rings™ | A | 33.59808 | 241 | #20 / 48.741 / Bundle_50198 | 2026-12-25T20:58:24.029637+00:00 | — |
| 285160 | LEGO® The Hobbit™ | A | 33.59105 | 241 | — | — | #20 (Bundle_50198, 48.741) |
| 999220 | Amnesia: Rebirth | A | 33.45033 | 273 | — | — | — |
| 1903620 | Killer Frequency | A | 33.43363 | 230 | — | — | — |
| 1304930 | The Outlast Trials | A | 33.40082 | 501 | — | — | — |
| 1043260 | Gladiator Guild Manager | A | 32.87107 | 238 | — | — | — |
| 433530 | Heliborne Collection | A | 32.85913 | 300 | — | — | — |
| 698670 | Scorn | A | 32.41747 | 92 | — | — | — |
| 756800 | Contraband Police | A | 32.27812 | 463 | — | — | — |
| 290300 | Rebel Galaxy | A | 32.27539 | 104 | — | — | — |
| 761830 | Mr. Prepper | A | 31.59570 | 112 | — | — | — |
| 641320 | Cooking Simulator | A | 31.24422 | 251 | — | — | #48 (Bundle_71453, 46.955) |
| 275100 | Shelter 2 | A | 30.86047 | 230 | — | — | — |
| 979120 | Autonauts | A | 30.58586 | 194 | — | — | — |
| 2186680 | Warhammer 40,000: Rogue Trader | A | 30.47686 | 449 | — | — | — |
| 1261040 | Streamer Life Simulator | A | 29.08940 | 93 | — | — | — |
| 2890830 | Streamer Life Simulator 2 | A | 29.05512 | 448 | — | — | — |
| 238010 | Deus Ex: Human Revolution - Director's Cut | A | 27.99863 | 108 | — | — | — |
| 559650 | Witch It | A | 25.88056 | 140 | — | — | — |
| 870780 | CONTROL Ultimate Edition | B | 44.72279 | 178 | #6 / 50.8946 / Bundle_20336 | 2026-12-25T20:58:24.029637+00:00 | — |
| 883710 | Resident Evil 2 | B | 40.46017 | 523 | — | — | — |
| 952060 | Resident Evil 3 | B | 39.62206 | 523 | — | — | — |
| 242700 | Injustice: Gods Among Us Ultimate Edition | B | 39.33368 | 181 | #43 / 47.237 / Bundle_47323 | 2026-12-25T20:58:24.029637+00:00 | — |
| 606280 | Darksiders III | B | 39.19028 | 213 | #95 / 45.3069 / Bundle_10464 | 2026-12-25T20:58:24.029637+00:00 | #30 (Bundle_44666, 48.1072) |
| 327030 | Worms W.M.D | B | 38.23676 | 270 | — | — | — |
| 774361 | Blasphemous | B | 37.79831 | 112 | — | — | #46 (Bundle_25783, 47.0086); #74 (Bundle_33529, 46.0673) |
| 780310 | The Riftbreaker | B | 37.07433 | 341 | #76 / 45.9992 / Sub_235001 | 2026-12-25T20:58:24.029637+00:00 | — |
| 418240 | Shadow Tactics: Blades of the Shogun | B | 36.46409 | 167 | — | — | — |
| 673880 | Warhammer 40,000: Mechanicus | B | 36.20444 | 137 | — | — | #78 (Bundle_20146, 45.9098) |
| 313690 | LEGO® Batman™ 3: Beyond Gotham | B | 36.04727 | 178 | #4 / 52.2914 / Sub_466138 | 2026-12-25T20:58:24.029637+00:00 | #1 (Sub_466140, 53.9026) |
| 552500 | Warhammer: Vermintide 2 | B | 36.02390 | 137 | — | — | — |
| 234140 | Mad Max | B | 35.92966 | 181 | — | — | — |
| 1654660 | En Garde! | B | 35.92874 | 93 | — | — | — |
| 699170 | Fell Seal: Arbiter's Mark | B | 35.92136 | 150 | — | — | — |
| 2478970 | Tomb Raider I-III Remastered Starring Lara Croft | B | 35.91491 | 137 | — | — | — |
| 244450 | Men of War: Assault Squad 2 | B | 35.86550 | 225 | — | — | — |
| 1824220 | Chivalry 2 | B | 35.77353 | 84 | — | — | — |
| 750130 | The Sinking City Remastered | B | 35.43364 | 350 | — | — | — |
| 2525380 | Tomb Raider IV-VI Remastered | B | 35.23278 | 273 | — | — | — |
| 792300 | The Beast Inside | B | 35.09201 | 115 | — | — | — |
| 282140 | SOMA | B | 35.04737 | 273 | — | — | — |
| 1286990 | CONSCRIPT: Director’s Cut | B | 34.98102 | 382 | — | — | — |
| 438490 | GOD EATER 2 Rage Burst | B | 34.95464 | 100 | #79 / 45.8957 / Bundle_34010 | 2026-12-26T14:38:27.808297+00:00 | — |
| 527430 | Warhammer 40,000: Inquisitor - Martyr | B | 34.95239 | 210 | — | — | — |
| 235540 | Warhammer: End Times - Vermintide | B | 34.94990 | 137 | — | — | — |
| 310510 | Deathtrap | B | 34.90960 | 93 | #9 / 50.1794 / Sub_75825 | 2026-12-25T20:58:24.029637+00:00 | — |
| 489630 | Warhammer 40,000: Gladius - Relics of War | B | 34.52132 | 167 | #78 / 45.9098 / Bundle_20146 | 2026-12-25T20:58:24.029637+00:00 | — |
| 780290 | Gloomhaven | B | 34.27169 | 402 | — | — | — |
| 807120 | Iratus: Lord of the Dead | B | 33.87508 | 126 | — | — | — |
| 304430 | INSIDE | B | 33.83486 | 112 | — | — | — |
| 1186640 | Pumpkin Jack | B | 33.59936 | 96 | #24 / 48.4628 / Sub_408200 | 2026-12-25T20:58:24.029637+00:00 | — |
| 1823930 | Wavetale | B | 33.59105 | 118 | #40 / 47.3455 / Bundle_32146 | 2026-12-25T20:58:24.029637+00:00 | — |
| 738520 | Breathedge | B | 32.27283 | 124 | — | — | — |
| 761620 | Beholder 2 | B | 31.70872 | 86 | — | — | — |
| 526160 | The Wild Eight | B | 31.59661 | 124 | — | — | — |
| 666140 | My Time at Portia | B | 31.59479 | 287 | — | — | — |
| 613100 | House Flipper | B | 31.15257 | 115 | — | — | — |
| 1622910 | Still Wakes the Deep | B | 31.03796 | 395 | — | — | — |
| 686810 | Hell Let Loose | B | 29.61645 | 445 | — | — | — |

### Later progress, explicitly outside the original incident

Main moved independently while investigating. Frozen follow-up state `a3c15a16d4895ad820f32b582f309d6e405d91dc` persisted 18:10:46 UTC (=22:10:46 Samara). Ingest report blob be970078261fa80a1bf4ecc96dac31c9f2640be9: 40 more accepted, 0 duplicates/rejected. Receipt C = 2026-12-26T18:10:18.526716+00:00 (22:10:18 Samara) for all 40, manifest `658913e30afa5d75eba1b398750a1f27747d04a5a4ea16cbac183f7533c922b9`. Exact state receipts and same frozen App context all 40 joined, all fit and INCLUDE/INCLUDE, unknown ownership (none positive in owner App export), same expiry. Old view: 4 anchor, 5 member-only, 31 absent. This is additional independently accepted progress; not backdated into the 22:02 incident. At report branch base visual still incident exact blob. No claim that a subsequent runtime cycle completed or that later acceptance can appear without permitted purchase recomputation. Frozen census tracked 120 (80 at incident +40 later); not an unbounded live polling loop.

| AppID | Game (accepted title) | Receipt | Fit /56 | Frozen App price RUB | Old V3 anchor rank / score / offer | Published catalog added UTC | Other visible offer ranks (content member) |
|---|---|---|---:|---:|---|---|---|
| 247080 | Crypt of the NecroDancer | C | 38.51734 | 74 | #18 / 48.8036 / Bundle_90883 | 2026-12-25T20:58:24.029637+00:00 | #7 (Bundle_49274, 50.6831) |
| 241600 | Rogue Legacy | C | 38.39657 | 74 | — | — | #73 (Bundle_102932, 46.0928) |
| 940710 | Colt Canyon | C | 38.33922 | 74 | #50 / 46.8089 / Sub_305467 | 2026-12-25T20:58:24.029637+00:00 | — |
| 332310 | LEGO® Worlds | C | 37.88815 | 70 | — | — | — |
| 2473480 | Tails of Iron 2: Whiskers of Winter | C | 37.79863 | 399 | — | — | — |
| 1344990 | Zefyr: A Thief's Melody | C | 37.47320 | 234 | — | — | — |
| 894020 | Death's Door | C | 37.46822 | 187 | — | — | — |
| 40960 | Stronghold 2: Steam Edition | C | 36.46409 | 89 | — | — | #32 (Sub_4375, 47.836) |
| 64000 | Men of War: Assault Squad | C | 36.11111 | 57 | — | — | — |
| 433340 | Slime Rancher | C | 36.04727 | 81 | — | — | — |
| 396900 | GRIP: Combat Racing | C | 35.91814 | 70 | — | — | — |
| 228380 | Wreckfest | C | 35.82206 | 277 | — | — | — |
| 217200 | Worms Armageddon | C | 35.77353 | 134 | — | — | — |
| 48700 | Mount & Blade: Warband | C | 35.42592 | 283 | — | — | — |
| 1119980 | In Sound Mind | C | 35.17635 | 65 | #52 / 46.7595 / Bundle_50159 | 2026-12-25T20:58:24.029637+00:00 | — |
| 244210 | Assetto Corsa | C | 35.10833 | 234 | — | — | — |
| 658850 | Do Not Feed the Monkeys | C | 35.09201 | 77 | — | — | — |
| 215530 | The Incredible Adventures of Van Helsing | C | 34.94990 | 74 | — | — | #9 (Sub_75825, 50.1794) |
| 1138660 | Black Book | C | 34.27813 | 344 | #69 / 46.2063 / Bundle_33396 | 2026-12-25T20:58:24.029637+00:00 | — |
| 646570 | Slay the Spire | C | 34.27169 | 247 | — | — | — |
| 214730 | Space Rangers HD: A War Apart | C | 34.11973 | 121 | — | — | — |
| 440540 | Ara Fell: Enhanced Edition | C | 33.87508 | 221 | — | — | — |
| 48000 | LIMBO | C | 33.81770 | 56 | — | — | — |
| 1104380 | The Room VR: A Dark Matter | C | 33.76299 | 287 | — | — | — |
| 304240 | Resident Evil | C | 33.70828 | 327 | — | — | — |
| 990630 | The Last Campfire | C | 33.65541 | 74 | — | — | — |
| 1087760 | The Gunk | C | 33.59105 | 59 | — | — | #40 (Bundle_32146, 47.3455) |
| 411300 | ELEX | C | 33.54397 | 265 | — | — | — |
| 339340 | Resident Evil 0 | C | 33.46069 | 327 | — | — | — |
| 239160 | Thief | C | 33.43363 | 162 | — | — | — |
| 674930 | Boyfriend Dungeon | C | 33.40773 | 257 | — | — | — |
| 39510 | Gothic II: Gold Edition | C | 33.39391 | 234 | — | — | — |
| 969990 | SpongeBob SquarePants: Battle for Bikini Bottom - Rehydrated | C | 33.31426 | 277 | — | — | — |
| 514900 | >observer_ | C | 33.24727 | 70 | — | — | — |
| 431240 | Golf With Your Friends | C | 32.98611 | 67 | — | — | — |
| 57300 | Amnesia: The Dark Descent | C | 32.41747 | 187 | — | — | #82 (Bundle_41033, 45.8197) |
| 600090 | The Coma: Recut | C | 32.34191 | 74 | — | — | — |
| 1273400 | Construction Simulator | C | 31.14521 | 345 | — | — | — |
| 363930 | Dead Age | C | 31.10549 | 74 | — | — | — |
| 207610 | The Walking Dead | C | 27.99863 | 74 | — | — | — |

## Conclusion and acceptance

Confirmed cause: the existing 18h maximum source age prevents full V3 ranking during the last part of the one-collection day; exact last-good carry then intentionally freezes catalogue membership, scores and dates even while Deep accepts and site statistics advance. The user observation is real and reproduced, but the code obeys the documented specialized policy and explicit tests. Policy conflict/desirable behavior must be resolved by owner rather than changing ranking, UI, freshness or integrity under a technical-fix-only mandate. **No confirmed technical defect inside approved invariants.**

Recommended bounded next action: owner decides whether **same verified daily commercial snapshot may be used for deterministic semantic-only ranking updates after the 18h fresh-price window**, while keeping price status historical and all exact-source/identity/ownership/known-expiry/top100 checks. Architecture CONTRACT first, then separately approved IMPLEMENT only if safe; distinguish a historical commercial observation from latest semantic score. Never silently enlarge TTL, falsify timestamps, loosen full source checks, run another collector, alter schedule or claim all accepted games must be visible. Alternative: keep present policy and accept evening stale rank until next valid nightly source. No owner decision assumed.

CI: report-only PR; no source policy/production code changes, therefore no exact-source implementation acceptance possible. Local extracted positive/negative checks PASS; report PR HEAD/CI to be checked by worker separately. Actual incident live JSON byte checksum and browser confirmed; future fixed live proof N/A until owner-approved implementation + director merge + normal cycle. Main, runtime, queues, semantic state and prior model experiment untouched. CURRENT_TASK preserved (pending registration). No self merge.

Context note: elapsed investigation primarily frozen state-receipt extraction across bounded ranges, actual snapshot and independently published byte SHA, and joining accepted AppID candidates; avoided large raw output in chat. Durable route candidate: add direct TTL investigation shortcut to PROJECT_ROUTES (publication fresh/collection_delayed -> exact live SHA -> receipt joins) after registration/Director acceptance if useful; no shared-file changes while registration pending. Report provides the route and frozen references now.

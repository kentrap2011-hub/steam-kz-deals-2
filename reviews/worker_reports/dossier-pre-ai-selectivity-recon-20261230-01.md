# Dossier pre-AI selectivity RECON — 2026-12-30/31

**Task:** dossier-pre-ai-selectivity-recon-20261230-01, ЧАТ 1. Registration #1033, immutable task HEAD d603872fde52067e40ffe292e80916b05ee451e1, task blob f32cabe392bfe9727d4e0658c1e1fc518542641b. Owner approved report-only RECON. Registration remained open at both checks (later merge conflict on registration metadata; not rejected or altered). No registration repair or merge performed. Status: **NEEDS_OWNER_DECISION** (needs_user_decision).

## Verified facts / conclusion

**Do not hard-exclude 70–80% of Dossier work on the available evidence.** A deterministic aggressive deferral simulation reaches 73.8%, but temporal replay shows later top-100 bundle members and an anchor missed. Even the conservative rule misses later bundle members. Retain the current baseline under the existing quality/completeness contract; the owner may consider a separate reversible priority/reserve contract and prospective evaluation, not deletion or a lower-depth Dossier. The largest structural source of volume is whole eligible multi-game offer membership, including alternatives: not repeat Dossiers or duplicate AppIDs.

### START / architecture preflight

Read CHAT_PROTOCOL, CHAT_CONTEXT, DIRECTOR_PROTOCOL, exact named task from pending immutable HEAD, relevant PROJECT_ROUTES / PROJECT_DECISIONS (TASTE-004, TASTE-009; bundle-only reuse and ownership routes), PROJECT_RULES and the applicable canonical execution, Dossier and Deep/Deep Lite contracts from main. Scope: freeze live GitHub inputs, count, compare offline policies, temporal replay, report only. No code, rules, queue, scoring, site, schedules, prompts, canonical data, semantic research/dispatch or self merge. No shared CURRENT_TASK edits while registration pending, and task expressly allows only the report PR.
1. GitHub control plane owns deterministic selection, ordering, immutable scope, current/reserved assignment, acceptance and persistence; manual semantic workers are data plane only.
2. Current Dossier contract explicitly selects full current eligible Taste backlog + validated typed bundle members; PASS2 contract requires all-current eventual Deep coverage, not just top-100. No existing authorization for a new deferral/exclusion rule. R06 RESUME remains a 40-item transport boundary, not a quota.
3. No responsibilities should move to ChatGPT, UI or scheduler.
4. Any future reserve/promotion semantics needs owner-reviewed canonical policy and defined completeness meaning, not a second independently managed queue or recurring worker. No IMPLEMENT authorization follows from RECON.

### Frozen census (initial main 90436af09e1588d9214b6bb764134770da54c1b9)

Snapshot fb7023bf7b462d775c58b7425b37f7db18c3ed40b99e40763ca39d575ce0648c, prepared 2026-12-29 20:50:55 UTC / Dec 30 Samara. Manual projection source blob equals manifest blob; RESUME ready binds same snapshot/source. All 4,909 manifest AppIDs and all 2,962 work AppIDs distinct, ready contains first 40 exact work identities, eligible_count=2962. Ready pin 0df717dba7a039b8be3d561d4caf7bfb9599cd7b; do not treat ready as a reservation or infer absence of active external Library plan. Preserve all original historical and active assignments, not just currently visible 40.

| scope | all distinct | pending missing | pending refresh | total pending | excluded from manual work by reuse |
|---|---:|---:|---:|---:|---:|
| Ordinary, no bundle membership |1211|651|4|655|556|
| Ordinary, also member |1295|518|6|524|771|
| Bundle-only private analysis |2403|1781|2|1783|620|
| Total |4909|2950|12|2962|1947|

60.2% of pending is bundle-only; first/missing reason 99.6%, refresh 0.4%. Missing reason is projection's classification, not proof no prior abandoned attempt ever occurred. 1947 reusable: 813 fresh V3, 1113 historical ordinary, 21 historical bundle; no separate fresh-legacy/current-snapshot accepted/submitted/blocked receipt buckets in this projection. 856 review-category evidence entries, 2 category changes and 2 pending AppIDs. Twelve refreshes not necessarily twelve category changes (invalid/stale/projection reason can also produce refresh). Ready known batch metadata 47 terminal batches; 1398 accepted rows, 1 rejected validation, 1 duplicate ticket, 9 excluded current scope; these are transport row statuses, not unique complete lifetime acceptance. 0 exact positively owned AppIDs in entire manifest and pending when intersected with config/steam_owned_library.json (189 recorded apps; snapshot observed Dec 5). Unknown/unlisted ownership is not proof unowned in real world; 37 owned offers already removed by family producer. No additional evidenced owned-game saving.

**Why ~3000:** shortlist funnel raw 73,430 -> paid shortlist 2794 (already screens reviews, discount, price, non-game, obvious extras, obscure-low-signal 15,364). Family producer removes mechanical 56, positively owned 37, inactive 13 -> 2688 assigned items, 2684 families. Payload partition 2605 taste rows, 0 ready without AI, 79 deterministically excluded from AI (58 deal_excludes_even_if_strong, 21 package_member_taste_pending; pending is not a permanent taste rejection). All 2605 queue rows have a qualifying semantic work marker: 2018 taste_cache_key_missing, 587 canonical_profile_blob_changed_for_entry; fit_evidence_state and negative_analysis_status null for all. 2506 direct exact App rows, 21 package mappings with 46 resolved member references, 58 blocked identity rows (package_offer_has_no_authoritative_game_members; separate from 58 deal exclusions), 41 deduplicated references. No standalone story DLC considered. Resolve member AppID once, then add 2403 private-only typed IDs; 3698 bundle member IDs include 1295 ordinary overlaps. Source manifest has 4909 prepared required candidates, whereas manual projection reduces to 2962 via existing accepted history. Legacy manifest's 4909 remaining count is not actual V3 work. PASS2 projection shows 2605 current ordinary coverage target, 2356 waiting Dossier, 249 ready/pending, 0 current-profile authoritative PASS2 completions at that pin; do not confuse this legacy/progressive counter with Deep Lite or private work. Deep Lite work 0 at pin does not mean Dossier done.

Ordinary pending 1179 all exact queue metadata and description; 971 cache missing / 208 profile changed; core counts 0:321, 1:357, 2:367, 3:112, 4:22. All 1179 purchase contexts have review count. Nonexclusive discovery reasons strong_fit 550, strong_niche_fit 461, substantive_content 21, mainstream_quality 459, exceptional_discount 414, very_high_rating 353, recent_fit 69, high_confidence_adjacent 75. Bundle-only metadata is fundamentally weaker (generated analysis-only queue uses empty tags/core=0, no release date, no independent sale); 75 of 1783 missing descriptions, 1708 descriptions present. Do NOT equate absent tags with negative fit. All current private identities have typed current bundle membership; across full member set 3600 distinct offer IDs, 2229 with pending members. Twenty-two pending exact wishlist AppIDs (17 ordinary, 5 private), 14 exact-title rating matches. Wishlist used here only as protective interest signal for postponement, not admission, score or proof of fit.

Actual code: scripts/build_taste_steam_review_dossier_work.py -> scripts/taste_steam_review_dossier_web.py::resolve_dossier_scope_identities / build_daily_work_manifest_web (dedup, per-game package aggregation, story gate; additive private IDs) -> scripts/bundle_member_analysis.py::current_scope/select_members (validated V3 commercial offers, typed eligible games, ownership, including alternatives; no invented App sale) -> scripts/build_dossier_v3_manual_work.py::build_projection (accepted receipt/store, compatible OLD, native review category changes; private historical reuse; orders bundle-priority first, then never-researched, then oldest). scripts/build_dossier_v3_resume_ready.py supplies existing exact <=40 handoff with occupancy. No arbitrary cap. Historical dates and unknown categories do not by themselves trigger a repeat. Current full-manifest completeness policy deliberately supersedes any notion of only researching rank winners.

## Offline policies and current counts (no live change)

Experimental deterministic rules; **defer means not in proposed immediate lane, not remove from universe or declare not fit**. None is a proven safe bound. Use only inputs already available at decision time; same-day winner catalog already published at current decision is a protection feature, not a target label when measuring predictive quality. For temporal replay guard prior published catalog and measure later catalog separately. Prior older catalog is only a positive interest guard of matching AppID/route, never evidence of current rank or missing rank. Production's current verified top100 promotion remains its existing exact authority.

Common protect: exact current ready 40; refresh reason; exact wishlist AppID or purchase context wishlist flag; any exact normalized title in contemporaneous profile stopgame_cards (known rating, positive or negative); any previously published winner anchor, typed non-owned game inventory member, current membership route matching earlier winner offer ID, or exact independent purchase key matching winner; any missing/blank description, ordinary no exact queue/core integer, or private with no mapped route. Unknown rank does not justify hard exclusion; candidate not protected by a prior winner is still reserve-eligible, never negative. Core used for ordinary only; private descriptions are the sole experimental content signal. Use no popularity/review threshold and no blanket genre/tag denial. Broad English keyword groups proxy explicit profile interests (story, movement, skilled combat, variety, exploration, progress, social gameplay) only. Exact guard protected 168 unique pending AppIDs; component counts overlap: ready40, refresh12, wishlist22, rated14, rank route11, unknown75. No title-level semantic research. Contextual profile preferences beyond exact stopgame cards and keyword proxy not exhaustively mapped; this is a limitation, not permission to exclude.

- C conservative: defer only unprotected private with zero matching cue groups.
- B balanced: defer unprotected private with fewer than two groups; ordinary only when core=0 and zero cue groups.
- A aggressive: defer all unprotected private regardless of cue group; ordinary when core<=1 and fewer than two groups.

| Dec 30 policy | deferred (private + ordinary) | immediate | reduction | estimated R06 batches immediate* | pending member routes touched / all pending members deferred |
|---|---:|---:|---:|---:|---:|
| baseline |0|2962|0%|75|0/0|
| C |573 (573+0)|2389|19.3%|60|699/386|
| B |1414 (1285+129)|1548|47.7%|39|1541/974|
| A |2185 (1691+494)|777|73.8%|20|2042/1608|

*ceil(immediate/40), including protected current ready; assumes no new daily entrants/refreshes/blocks and full transport completion. Deferral saves no lifetime batches if everything is eventually promoted. No runtime applied, no estimates of actual wall time/limit usage. Pending bundle route counts count distinct offer IDs affected by at least one postponed current member / all currently pending members postponed, not offer removals or all content inventory unscored. Existing accepted members preserved. Current top-100: all 100 winners Sub/Bundle (64 Sub and 36 Bundle), 10 exact pending inventory/anchor AppIDs across 3 offers, 11 protected by wider route guard. Zero current top-100 pending losses by construction; **not evidence of no future losses**. The aggressive policy avoids charted strong_niche_fit ordinary candidates (461/461 retained, B also 461/461), but cannot establish private niche coverage from sparse metadata. False-negative candidate examples: A postpones Deadlink (1676130, core 1, signal 1), although skill-based action is a relevant profile interest; B postpones SpeedRunners, Thronefall; C even postpones Commandos and Company of Heroes legacy. These are inspection of canonical titles/metadata and heuristic behavior, not new user ratings or research.

### Main advanced during research — Dec 31 recheck

At continuation main 818dcbc7eef641ec68400257282cb31c86ecf10e, snapshot 3145c279546cab94de7076fd9c109fb5a4cdac9c7330feef6090c701817f8ff5. Re-ran exact same criteria on current frozen projection, not the old snapshot. 4906 distinct (2506 ordinary, 2400 private; 3695 bundle members including 1295 ordinary overlap), 2961 pending distinct, 2949 missing/12 refresh, 1945 reusable (809 fresh V3,1115 historical ordinary,21 historical private). Pending private 1781 (1779 missing+2 refresh), ordinary overlap 524 (518+6), ordinary no bundle 656 (652+4); 0 positive owned intersections; same 75 unknown, 22 wishlist, 14 profile rating title matches, 11 top-protected, 40 exact ready first prefix, 168 protected. Source 2605 queue rows, 58 identity blocked, 21 mappings, 41 duplicate references. Current catalog rank 1–100 available, source observation 2026-12-30 20:46 UTC. 10 exact pending top members, all protected by construction. 2227 distinct bundle offer IDs with pending members.

| Dec 31 policy | deferred | immediate | reduction | batches | bundle route any/all-pending deferred |
|---|---:|---:|---:|---:|---:|
| baseline |0|2961|0%|75|0/0|
| C |573|2388|19.4%|60|700/385|
| B |1412 (1283 private +129 ordinary)|1549|47.7%|39|1539/973|
| A |2184 (1689 private +495 ordinary)|777|73.8%|20|2040/1607|

## Temporal replay (real historical snapshots; missingness explicit)

Feature inputs pinned to historical commits, contemporaneous profile and wishlist blobs, only earlier rank as positive guard; *never* use later rank/accepted result/rating to select. All sampled snapshots and rules fitted to no future label; however this is exploratory design informed by current profile and project, not preregistered independent test. Dec 12 profile dated Dec 11, Dec 17 profile dated Dec 12, Dec 27–30 profile dated Dec 26. Current policy keyword choices are project/profile-derived broad themes, not a trained model; temporal cross-version replay is diagnostic, not validation of a policy learned only on past data. December 27 sample named by prepared_for_date (UTC commit Dec 26). Later catalog labels same observation for Dec 28/29, later commercial/profile state for Dec 12/17/27, so outcome variation has confounders. Earlier Dec 11/12/23/27/28 catalog guards available; Dec 12 outcome Dec 17 is stale/historical, NOT current valid rank evidence. Dec 17 future Dec 23 label is available but commercial observation differs and Dec 23 Dossier manifest was still Dec 17; don't treat it as aligned stand-alone current cohort. No historical replay label used to simulate same-day published top membership protection except descriptive Dec 30/31 checks.

| feature day | baseline | C deferred | B deferred | A deferred | baseline / C/B/A batches | later top100 pending members / offers |
|---|---:|---:|---:|---:|---|---:|
| Dec12 |439|137|264|352|11 / 8/5/3|4 / 4 (stale label)|
| Dec17 |48|0|1|4|2 / 2/2/2|2 / 2|
| Dec27 |2967|574|1415|2186|75 / 60/39/20|0 / 0|
| Dec28 |2963|574|1412|2185|75 / 60/39/20|10 / 3|
| Dec29 |2965|575|1417|2194|75 / 60/39/20|10 / 3|

| feature day | C later top members/offers/anchors deferred | B | A |
|---|---|---|---|
| Dec12 (stale)|0/0/0|1/1/1|1/1/1|
| Dec17|0/0/0|0/0/0|0/0/0|
| Dec27|0/0/0|0/0/0|0/0/0|
| Dec28|1/1/0|1/1/0|3/2/0|
| Dec29|3/2/0|4/2/0|8/3/0|

All denominators are distinct pending AppID per snapshot, 100 published winner offers per label; anchor includes exact game family anchor. Offers counted once when any pending typed nonowned inventory game or anchor postponed, not a claim that the offer would disappear or change rank by a specified amount. All impacted later offers are Sub/Bundle. A postpones all pending members on 2 of 3 affected later offers on Dec28 and 2 of 3 on Dec29; C/B do not postpone all current pending members for those days. For Dec12 A/B postpone one entire pending anchor cohort (stale label). Do not pool daily rows as independent games/independent observations; overlap large. Examples: Dec28 Sub_75825 (Van Helsing III, 359900 signal 0; A also Van Helsing II, 272470 signal 2), Sub_466140 (LEGO Movie 2, 881320 signal 2, A). Dec29 same Van Helsing route and Sub_55062: Edna & Harvey: Harvey's New Eyes (219910), Chaos on Deponia (220740), B also Goodbye Deponia (241910), A additionally A New Beginning (105000) and The Whispered World (268540). Narrative/puzzle/coop breadth illustrates why ignoring missing keyword matches or private content is risky. Dec12 QUICKERFLAK (1836120) later anchor Sub_66335, B/A; historical stale label only. Current rank guard later protects these examples, but would not have timely protected them before publication. A Dec17 also defers Mark of the Ninja Remastered and Spyro Reignited Trilogy (short metadata, core 1). No assumption that these titles are definitely liked.

**Accepted Dossiers replay:** compare historical W pending IDs to distinct accepted AppIDs in later ready GitHub terminal outcomes not in feature ready's known accepted IDs. This is GitHub-asserted acceptance via ready projection, not independent per-receipt validation of every row. Dec12 397/439 later accepted across snapshots (80 within exact originally frozen Dossier snapshot), C/B/A defer 134/255/339 of 397, of exact-snapshot 80 defer 6/23/38. Dec17 48/48 later accepted (12 exact-snapshot), C/B/A 0/1/4 of 48, 0/0/0 of 12. Dec27,28,29 no later accepted outcomes for pending AppIDs observed in available ready metadata at initial pin; zero denominator, not zero false negatives. These are evidence coverage labels, NOT user fit labels. Historical acceptance-selected sample is biased by actual baseline order and availability. Later published ranking inventories contain numeric accepted personal score for only 2/397 Dec12 and 2/48 Dec17: KARMA: The Dark World 37.1 retained, QUICKERFLAK 32.8 deferred B/A; Children of Morta 38.3 and SCARLET NEXUS 37.7 retained. 395/397 and 46/48 missing paired numerical label in these diagnostics; not negative examples. Actual score status may include provisional sources; do not assert definitive personal fit or counterfactual ranking. A full historical Deep-result label replay is blocked by oversized full deep_lite_state.json connector response and no verified compact all-history score extract used here. Ranking review is compact published output, not proof of all unranked candidates' scores. Canonical full visual also exceeded connector transport; compact ranking_review exact pinned sources used instead. No unrequested live semantic research.

**User ratings:** ratings.json 124 entries (blob 89f274d36ef413e8862fc42fef10a09f3b867b70, current retrieved). Strict normalized exact title join, no fuzzy edition assumptions; define positive >=4/5 solely for diagnostic. Dec12 and Dec17 pending exact match 0, later Dec27–30 14 matched, 1 positive (A Plague Tale: Innocence 752590, 4); all policies retain it, and all 14 were known profile titles already (guard, leakage if treated as independent recall). Other matched examples DOOM 3 2.5, Half-Life 2 3.5, Portal 3.5, Fallout 4 2, Devil May Cry 5 3.5. Five current ratings were not exact-title present in historical stopgame cards (Monument Valley, The Great Escape, Idol Party, Final Fantasy VII Remake: Episode Intermission, The Last of Us Part II); none matches the historical full manifest under strict join; held-out positive denominator 0 (The Last of Us Part II is positive but outside matching scope). No per-rating time metadata in ratings feed; cannot prove independent time-separated direct ratings labels. Thus false-negative rate on new user-liked games unidentifiable, not 0%. No claim of zero loss. Prior wishlist as separate interest protection is not validation.

### Can we prove a safe top-100 bound?

V3 scorer (scripts/purchase_offer_model_v3_shadow.py::score_offers, actual publication route scripts/purchase_v3_publication.py; weights config/purchase_offer_model_v3_shadow.json) uses anchor 45, other games 12, completeness 8, novelty 5, history 10, rarity 10, comparable savings 5, price 5. Anchor = 45 * personal_score/60; any unknown otherwise eligible game might score 60, giving an upper bound of **45 from anchor alone**, before other nonnegative terms. Current 100th total 44.7954 Dec30 and 44.7906 Dec31. Even 45 alone exceeds both observed cutoffs, and observed cutoffs are not stable proven lower bounds (all 100 current initial rows current_or_provisional_as_bound and provisional_personal_evidence present). Cannot rule out a potential top100 unknown game by metadata or current cutoff. Also a private game can add points, change anchor, alter winner route and comparable savings; route/winner ties and aliases matter. A safe commercial *snapshot* bound needs complete eligible acquisition routes, exact ownership/price/expiry facts, all possible anchors, conservative component ceilings, proven lower bound for at least 100 distinct surviving winners across alternative route grouping (including tie handling); prove monotonic bounds or use global 100 ceiling. Missing/unknown -> no exclusion. A current batch of guaranteed dominated offers may be empty; we have not proven nonzero safe savings. Current 0 owned AppIDs and pre-existing hard gates give no new known permanent exclusions. Any bound valid only for identified snapshot/policy, not long-term fit; retain history. Do not equate lack of current standalone discount with no value in bundles.

## Recommendation, owner decision, future scope

Retain current baseline; 70–80% reduction not justified on evidence. If user specifically accepts **latency tradeoff** (not quality equivalence), next bounded work is CONTRACT/replay design for a reversible reserve inside current GitHub-owned projection, not permanent elimination. Start shadow/read-only; test conservative priority, including known standalone and private candidates with complete metadata and likely high value. Require positive promotion when user preference/explicit title or wishlist, rank becomes relevant, bundle membership/anchor/alternative changed, price or sale episode makes upper bound competitive, metadata was resolved or refreshed, review category change, profile update or reserve age warrants reevaluation. Reserve cannot silently disappear at day turnover; GitHub owns reason/version/first-seen age and dedup, keeps accepted evidence and immutable issued/Library plan exact, current lane completeness and full eligible backlog must remain separate. Starvation countermeasure: age-based promotion/oldest reserve when higher-priority lane drains, expiry-triggered promotion where relevant, no fixed number per day; contract must define finite waiting or explicit tradeoff and avoid circular "needs Dossier to reach top100." No arbitrary cut/cap, no lower Dossier quality or ranking change. Re-run prospective time-separated labels, include explicitly rated held-out positives, accepted outcomes outside top100 with canonical score provenance, exact winner + alternatives including unranked/unknown offers, report confidence intervals and minimum detectable loss with adequate denominators; shadow score bounds need proof and replay. If owner requires absolutely no loss, no hard cut on present evidence. Report exact carryover and promotions, revert to baseline any policy drift. This does not propose enabling a scheduler or adding separate queue authority.

## Reproducibility / evidence

Primary repo kentrap2011-hub/steam-kz-deals-2. All data reads immutable refs; no execution of production scripts. Calculations JavaScript offline in connected code mode; read JSON or newline JSON, use Set/Map keyed exact AppID and offer ID, count intersections, no edits. Compact reproducible policy pseudocode:

    norm(s) = NFKC(s).lower().remove(™®©).collapse_whitespace().trim()
    ordinary = map Q rows where taste_subject_key == "App_"+appid
    purchase = map purchase rows by taste_subject_key
    B = PASS2.analysis_bundle_members; private = set(M.bundle_only_analysis_appids)
    ids = W.ordered_items (unique); issued = R.ordered_items exact ids
    prior_apps = exact game:N anchor ids + inventory app_type=="game" and ownership!="owned"
    prior_offers = prior ranking_review.offer_id
    desc = Qexact.short_description OR B[appid].short_description OR ""
    cue = number of independent groups below matching desc, case-insensitive
    unknown = !desc.trim() OR (!private AND (!Qexact OR !integer(core))) OR (private AND !B.offer_ids.length)
    guard = issued OR refresh_required OR wishlist AppID OR purchase.context_only.wishlist == true
            OR norm(title) in historical profile.stopgame_cards
            OR appid in prior_apps OR any B.offer_ids in prior_offers
            OR purchase.purchase.key in prior_offers OR unknown
    defer_C = !guard AND private AND cue==0
    defer_B = !guard AND (private ? cue<2 : core==0 AND cue==0)
    defer_A = !guard AND (private ? true : core<=1 AND cue<2)
    batch_estimate=ceil((len(ids)-len(deferred))/40)
    label offer affected = union(typed nonowned inventory AppIDs, exact game:N anchor) intersects deferred
    all-pending affected = nonempty label_pending and subset deferred
    route count = grouped B.offer_ids for pending AppIDs; any or all pending grouped IDs deferred
    later accepted = set(all later terminal rows state=="accepted") minus set(feature ready accepted AppIDs)
                     intersect feature pending; exact-snapshot filter by known_batches path snapshot
    rating match = norm(title) equals norm(ratings.games.title); positive >= 4
    no external lookup, no semantic classification or fuzzy joins.

Regex groups (JS /.../i):
1. \b(story|narrative|cinematic|characters?|emotional|mystery|investigat\w*)\b
2. \b(parkour|platform\w*|movement|travers\w*|acrobat\w*|flight|flying|precision)\b
3. \b(combat|action|fight\w*|martial arts|sword\w*|stealth|tactic\w*|challeng\w*|master\w*|skill\w*)\b
4. \b(puzzle\w*|explor\w*|adventure|atmospher\w*|metroidvania|progress\w*|upgrad\w*|variety|racing|rhythm|co-?op|local multiplayer)\b

Exact inputs at initial 90436af... and latest 818dcbc... (Git blob SHAs):
| path | initial | latest recheck |
|---|---|---|
| data/production/pre_ai/taste_steam_review_dossier_work.json |de909fb25c3c9537994e954f14fe214cc510f234|64d9638eda917adb39faf41c49533cd5d4988da0|
| data/production/pre_ai/dossier_v3_manual_work.json |1c6711686a3adf7b8d807343e03b3ab77f5c68fb|f9b5320ac5be7c6e695b8461ea322881de4be313|
| data/production/pre_ai/dossier_v3_resume_ready.json |55144c013870b5d5673d667033d9c9f6f93f137a|475869f3915238d29ffd9a85da8b0a5fb2da50a5|
| data/production/pre_ai/chatgpt_taste_queue.jsonl |fd422cb2049538e618616b9106f14b6397317611|76c06e8b11d45fdd0d7f3a483ddd7f3b24adf2d3|
| data/production/pre_ai/chatgpt_purchase_context.jsonl |218dcda5adb0574a7f07854b305a7702799ac2f8|b22600ba820bab18593975d9cb1c27ef34fe4b26|
| data/production/pre_ai/progressive_pass2_work.json |9a8c9c55f7ca75e04f5ff3ee505afce415d82e3d|5373f186183fe1d3aae939b00d76a6674a42e133|
| data/production/pre_ai/chatgpt_payload.json |e57ea1a0235e9a524d1ffdd8afe990a7436eb622|4cdb4381339f618c07e35c02431c2e2918458bcf|
| data/production/pre_ai/family_graph.json |b07b4b6c8f3705aae3d4d66d8a9b2b09d976013e|4fc44f93b2d9655efc576925a7c96aefb7f50b25|
| data/production/visual/ranking_review.jsonl |1e6d0cbe79c8c03072279f4f061212814b72eb65|85ac8cbe32793fcec0451a5d9cfed7ea78f18369|
| config/steam_owned_library.json |cc2039396b9485d45c5801c3a093656888d308e6|same|

Initial supporting blobs: shortlist/index.json under data/production/shortlist 8553047b76c8f16d3ee6c783f3a485947df6c86c; pre_ai content_metadata 04c72cd33918e890257871a7eabc7fb4dee96e22; deep_lite_work d79ca72dc033fadbfa3cb4feb06605578fc34875; site/current_status 7b57dc79492be157b17383585ac187720f86e149. Canonical Dossier V3 store tree 9aabda4c3b04e989cad4095f4b4806d90da82a41 and receipt tree 127987b7ea127a018ea606b3bd3b77b803be5b4c from site-status bindings. Canonical ownership contract blob 10354f3191b77d466e9a7614aee70493f4816788, Dossier scope fb0af55587799788fd1551d4791b52a673ba3d54, V3 canonical f674eb157a5b39de884746e5ab30c14140be853f, PASS2 f123546768fbf7f37b48db1aedee7f5d914a8989, Deep Lite e76d753ee25b074087e214a8247efbddeb84c5c1.
Source script blobs: manual c278c36a71eef860a5c118dee37b62bf6c8382dd, resume 8b3bdfc21590e408122fa4d0629cf93c03f3da72, work builder a7ef76059e51b829c49526fc2789b4cf8f5df6f7, dossier web 5305b1b989d9f8b065c11701d32540e273a8da95, bundle member ee6841b02be3e5ff11ed01b403a6b93fad83b9fb, purchase V3 scoring ce58a6825ed7f9339f66a7148df2d559a7aa7015, weights 763006bc8b627f69940009438474f3f8b0a76f10.

Historical references, all same repo, paths as above, feature pins include W/M/Q/purchase/P/R/payload; guard/label pins read ranking_review only:
| feature date | feature commit | prior catalog commit | later catalog commit |
|---|---|---|---|
| Dec12 |16cc134913c8eb97f940a1ed5e34b1f8dbc493e9|0a16adb73976ac2b282bcc5704d8c92c4575a077|0fc7a9209b7badcf7ca3bf7adfdd7578502b29e9 (stale)|
| Dec17 |0fc7a9209b7badcf7ca3bf7adfdd7578502b29e9|16cc134913c8eb97f940a1ed5e34b1f8dbc493e9|3c55d428130084e08fbf126270fa417fb622d0b5|
| Dec27 |62ed149fa8b414c31e035d72b75396ca0ceb002e|3c55d428130084e08fbf126270fa417fb622d0b5|41184a456a4d0b67fcddd54cefa4325ba8ddfcda|
| Dec28 |41184a456a4d0b67fcddd54cefa4325ba8ddfcda|62ed149fa8b414c31e035d72b75396ca0ceb002e|1afabaf6ccd5901269a5c5bc60d04afe74177e33|
| Dec29 |8c72fb9d3e06b835f54914c735d934e553ff68c7|41184a456a4d0b67fcddd54cefa4325ba8ddfcda|6cd3ef73e089eca124b1c0546f358982bf7973ed|

Historical W blobs in order c14391b90e6f808e9eba7bc3cd1f5a5cc8de6713, 6962bc1999683317f0bb02e5249c72af2d7580de, a9278f9e778316c79989db81115cb658b08934f3, 24b851a603dc3bcf84644579b11f435cf8832eb0, ce24ad81d7c84bc86da2d0ba0754b9477c702c3e. Later ranking labels c9f5c0347c24b482c8ddb79c313d3fbd63ba5054, 1d6d51e87b3dee002c130f8d93c533e496d0e94d, 769d4f9e853c3b69be6703ea8eb7de18c839a7c8, f3ce1a112bd666478457c6ebfab36e179a707de7, 8604b13969629b11c8397c7aa5ffea870d6720ab. Feature R blobs cfce4685cc497d723ccf3667097624654f5e7396,15023f056bc895da4a7c3866cfd6975cd1b75be2,8fa90a911826749b58ca92fe5abf4733c0e3a77b,507db7f2b6debda82f9228e127ab3d8b6682c594,ebf165910ef0e3ca241a2b7adc95544117f758e0.

Profile/wishlist blobs read from kentrap2011-hub/stopgame-ratings-data, exact payload bindings: Dec12 profile 6115c1462d72b381d1b671511021505f6abfee48, wishlist 689593410214153078d70d1b707438a53e0f88b2; Dec17 22c7f6a7dd1757181a6f1105f78e876712a58cdf, wishlist 8e8ed8135c6594608f2be885c314dbd2a26bad44; Dec27/28/29 profile 937624b7c35627f6d1ed48f199a346a970fbfa4e, wishlist 4d173b9e1ca40f2fec4f4496fc8c948bb569a613; current profile same, wishlist 3aed20fa4b36a07dc6f61c4664b48fee9f49f1fa. Current ratings file blob above. No current external Steam research.

## Changes / Validation / Unresolved / status

Changes: solely this report on independent report branch, no production/source changes, no CI/workflow dispatch, no merge. Reproducible offline data intersections, exact source and snapshot binding, distinct IDs, coverage partition sums and current ready first 40 verified on both current snapshots; historical time/profile joins and counterexamples verified as described. Full real-world no-loss claim not established; new user-rated positives absent; missing complete historical Deep outcomes; ranking labels selection-biased and provisional, not counterfactual replay of actual rank after policy change. No changes proposed to rating or ranking itself. Report only; no runtime test requested. **NEEDS_OWNER_DECISION**. Recommended next step: director reviews report and asks whether to retain baseline (recommended for no quality loss) or approve separately specified shadow-only reversible priority/reserve CONTRACT with explicit latency/quality acceptance criteria. No active changes until owner decision.
Efficiency / reusable lesson: route candidate PROJECT_ROUTES — historical compact data/production/visual/ranking_review.jsonl (pin exact commit; validate snapshot_status, prices_historical, source observation, sequential ranks; use typed content_inventory plus anchor; no visual blob required; not proof of unranked score); direct pinned JSON/JSONL counts inside connector code mode avoid loading raw bulky artifacts into model context.


## Owner follow-up RECON: top-100 / top-150 / top-200 game seeds for bundle research (2026-12-31)

Owner proposed researching bundles only for games in the top150, with 50 positions of headroom to enter top100; requested verification. No implementation authorized. Current main remains exactly 818dcbc7eef641ec68400257282cb31c86ecf10e and source snapshot unchanged. 2961 pending = 1180 ordinary + 1781 private. Consider *all* verified current offer routes (including alternatives) of seed game(s), then retain every pending member sharing any of those routes. Standalone pending always retained; current exact ready 40 and all refreshes always protected (2 private protected by these guards). No second semantic step, no permanent exclusion; all deferred remain reserve candidates. Unknown score/missing metadata is not negative evidence; full prospective implementation needs policy for unranked candidates, user interests and timely reserve promotion.

**Ranking evidence limitation:** current ranking_review has only 100 verified winner offers/anchors. Under current source build_final_visual_payload.py::bundle_only_personal_projection/prepare_personal_projection scoring, full independent per-game personal projection exists in-memory *before* attaching purchase V3, then cap_v3_family_projection retains bounded winner family rows. Published compact ranking_review not the full pre-cap game rank. Direct full Deep Lite state blob d76c295488add9908fcbb14f7371481d4279b23c also returned Transport closed (previous full file attempt failed, stop repeated extraction). Therefore these are measured offline **proxy** scenarios, not a reconstruction of actual independent full 150-item ranking. From current published typed game inventories with numeric accepted_personal_score (including purchase_alternatives/content_alternatives), 171 scored unique games, 159 are current ordinary IDs. No per-App score conflicts within current catalog. Union latest-first across Dec27–31 same-profile catalogs yields 241 distinct scored AppIDs, of which 218 are ordinary in current universe. Old score compatibility/sale conditions not re-proved, sample selection-biased toward offers already visible, no new semantic labels. Scores used for exploratory seed ordering only, not a new final ranking. Order personal_score desc, exact numeric AppID asc tie-break (experimental, not approved tie policy); exclude private-only from additional seeds to avoid circular requirement.

### Pure personal-score seed proxy (ordinary only)

| observed seed sample | requested N | actual N | pending immediate | deferred | current winner offers with pending members missed |
|---|---:|---:|---:|---:|---:|
| current published scores |100|100|1248|1713|2 (9 AppIDs)|
| current published scores |150|150|1315|1646|0|
| current published scores |200|159|1344|1617|0|
| expanded Dec27–31 score sample |100|100|1244|1717|2 (9 AppIDs)|
| expanded Dec27–31 score sample |150|150|1289|1672|2 (9 AppIDs)|
| expanded Dec27–31 score sample |200|200|1369|1592|0|

Only 3 current winner offers have pending typed members (10 distinct pending AppIDs); remaining 97 offers have no Dossier backlog in this snapshot. No misses across the latest 159-score sample for 150 is **not** proof of no future loss; expanding observed score pool changes 150 cutoff from 32.9 to 35.0 and produces two affected offers, Sub_75825 Van Helsing II/III and Sub_55062 seven point-and-click members. This is a material counterexample to treating N alone as safety. Retain all current verified top100 winner routes as positive hard protection, even when their anchor falls outside provisional seed list.

### Recommended pragmatic variant for separate CONTRACT review: current 100 winners' exact game anchors + 50 next available ordinary games, and all current winner routes

This corresponds to user's purpose (protect top100 and allow fifty more games to rise), not an exact independent game top150. Current winner 100 anchors are distinct, all in manifest; 120 additional scored ordinary unique games in expanded sample after excluding anchors. Always include exact winner offer IDs and every current route of seed games; preserve all ordinary and original ready/refresh. Re-run after published catalog/independent personal rank input change; promotion re-evaluates reserve in existing GitHub control plane. Actual future quality unproven.

| target seed count | new offer routes selected (distinct total incl. winners*) | private pending immediate | total pending immediate | postponed | percent | batches (ceil/40) |
|---|---:|---:|---:|---:|---:|---:|
| baseline, all | — |1781|2961|0|0%|75|
| 100 current anchors |262|88|1268|1693|57.2%|32|
| 100 anchors +50 |387|123|1303|1658|56.0%|33|
| 100 anchors +100 |528|190|1370|1591|53.7%|35|

*union of exact winner IDs and mapped current typed multi-game offer IDs, not all necessarily distinct currently eligible multi-game offers (single-game winner IDs may also be in union). No additional Dossier for previously accepted members. Current pending winner member losses 0 for each variant **by explicit guard**, not independent evidence. 150 retains 35 more pending AppIDs than 100, a one-batch increase; 200 adds another 67, two more batches. 1658/1781=93.1% private pending deferred, 56.0% entire queue, not 70–80% because ordinary-only floor is 1180/2961. Expected immediate savings 42 nominal batches, no guaranteed lifetime savings because reserve can be promoted.

### Temporal check of anchor + extra variant

Use only earlier observed winner anchors and earlier scores from same-profile catalogs available prior to feature date, then feature-date bundle membership and pending work; evaluate *later* ranking label. Prior winner offer IDs protected, not later labels. Exact V3 published label status available. Each later label has 100 winners, 3 with pending members in historical W, 10 unique pending member AppIDs. For Dec28 and 29 label is same commercial observation, later publication. For actual daily scheduling, newly published current winner guard would promote its pending members; unavailable future winners cannot be guaranteed to have sufficient score/anchor without Dossier. Zero misses still cannot prove counterfactual rank.

| date | 100 remaining; affected offers/AppIDs | 150 remaining; affected offers/AppIDs | 200 remaining; affected offers/AppIDs |
|---|---|---|---|
| Dec28 |1278; 1/2|1337; 1/2|1345; 1/2 (only 158 seeds available)|
| Dec29 |1282; 3/10|1333; 1/2|1398; 1/2 (196 seeds available)|
| Dec30 |1271; 0/0|1306; 0/0|1371; 0/0|
| Dec31 |1268; 0/0|1303; 0/0|1370; 0/0|

Dec28/29 persistent miss Sub_75825 (Van Helsing II/III 272470/359900); Dec29 top100 also misses LEGO Movie 2 Sub_466140 and point-and-click Sub_55062, both retained by 150. Top200 cannot fix newly unrepresented seed candidates when the score pool lacks them. Dec30/31 labels share many overlapping games and do not provide independent validation. No evidence that postponed offers disappear entirely; they may still be ranked via other accepted members, but full bundle scoring may be underestimated.

### Reproduce

Read W/M/P/R and ranking_review at immutable feature commits; for each ranking row use game:N exact anchor; from winner and purchase_alternatives/content_alternatives inventory, select app_type=="game", ownership!="owned", finite numeric accepted_personal_score. Exact AppID dedup with latest observed score first (do not mix conflicting same-day values; current conflicts=0). Map to M scope, classify ordinary vs private via bundle_only_analysis_appids. For pure N use top N ordinary scored; for anchor N preserve all in-scope preceding/current winner anchors then add top (N-anchor_count) ordinary unique score entries. Union P.analysis_bundle_members[seed].offer_ids (and for anchor variant prior/current winner offer IDs); leave all ordinary, any issued AppID and all refresh_required intact. Retain private if itself a seed or any P member offer_id intersects union. Count remaining/deferred exactly, label affected when any deferred ID appears in label winner typed nonowned inventory or anchor. Compare current rank only descriptively, historical labels independent of selection in time but not independent random sample. No new ranking computation, no inference at scale.
Current feature/source SHAs as in main report plus d31 ready 475869f3915238d29ffd9a85da8b0a5fb2da50a5. Historical feature refs from previous table Dec28/29/30/31 (Dec30 initial 90436af09e1588d9214b6bb764134770da54c1b9, Dec31 latest 818dcbc7eef641ec68400257282cb31c86ecf10e). Earlier score refs Dec27 62ed149fa8b414c31e035d72b75396ca0ceb002e (rank blob 9b6aa62108bdd071b0c6e8c7e59df64f32b1c56e), Dec28 41184a456a4d0b67fcddd54cefa4325ba8ddfcda, Dec29 8c72fb9d3e06b835f54914c735d934e553ff68c7, Dec30/31 above. Later labels Dec28 1afabaf6ccd5901269a5c5bc60d04afe74177e33, Dec29 6cd3ef73e089eca124b1c0546f358982bf7973ed, Dec30/31 feature pins (earlier score inputs strictly preceding). Each snapshot source W/M/P/R exact refs previously listed, no live rebuild.

**Follow-up conclusion:** top150 + explicit current winner protection is a more targeted and plausible tradeoff than crude keyword screening. Recommend separate owner-approved CONTRACT / shadow-only test if owner accepts reserve deferral and potential delay. It may achieve around 56% immediate reduction at frozen snapshot but not guarantee no quality loss. Before implementation GitHub must expose reviewed full-scope independent game ranking (specify price/discount role separate from taste, tie handling, unknown/unrated/unscored games, existing eligible full scope), freeze/pin exact seeds, cover current verified winners and alternative routes, re-evaluate new winners/anchor candidates and unknown/explicit interest, prevent starvation, retain immutable in-flight original assignments, accepted results and reversible reserve. Do not treat 100/150/200 as arbitrary global Dossier cap. No source/queue/rank/site/schedule changes, no merge. Status remains NEEDS_OWNER_DECISION.


## Owner follow-up: ordinary-game preselection (2026-12-31, RECON only)

Owner asks for empirical criteria distinguishing games unlikely to reach top 150, following bundle-only top-150 simulation. No policy implementation. The 1303 previous estimate was a frozen simulation (1180 ordinary + 123 private), not an applied queue change.

**Evidence.** Pin 818dcbc7eef641ec68400257282cb31c86ecf10e; same ordinary exact App scope 2506, 1180 pending. Read complete entries section of data/cache/deep_lite_state.json (blob d76c295488add9908fcbb14f7371481d4279b23c, lines 1–119643, order starts 119644) via 24 contiguous GitHub line-range reads. Parse exact entries JSON, 2565 historical entries (2461 fit, 99 not_fit, 5 insufficient), latest definitive by accepted_at for 2030 unique AppIDs; 1327 exact current ordinary AppID/title intersections (1278 fit, 49 not_fit), two also current pending because historical acceptance is not current authoritative acceptance. Six historical profile semantic keys (901/196/44/80/44/62), not guaranteed compatible. Use numeric fit_points (0–56) and not_fit as lower group, not current final ranking. 150th score 38.23676470588236, inclusive ties 152 high and 1175 lower. Also independently compare 218 distinct ordinary IDs with numeric accepted_personal_score in current/previous published winners/alternatives (Dec27–31 pins above); 150th score 35, inclusive 151 high. This is a sparse selected published sample, not the top 150 site offers or a full independent ranking. No score inferred for unreviewed AppIDs. All data observed historically, selection bias substantial, current price/reviews not necessarily same at historical acceptance.

Current pre-AI features from exact Q/C, core_fit_count, fit_tags, four regex cue groups as above, purchases discount and unrounded RUB price, global review count/positive %, discovery reasons. For descriptive current experiment guard = exact issued/ready, refresh, explicit wishlist (protection only, not a feature or score), normalized exact profile rated title, unknown metadata. 76/1180 protected. The experiment is not a replacement for earlier wider winner-route guard. No use of wishlist to rank/admit. Rule counts below are after guard; high samples include protected in denominator.

| Rule to defer | Current ordinary deferred | Known high fit lost /152 | Known published score high lost /151 |
|---|---:|---:|---:|
| core0 | 314 | 45 | 37 |
| core&lt;=1 | 644 | 81 | 75 |
| cue0 | 422 | 34 | 30 |
| core0+cue0 | 129 | 9 | 9 |
| core&lt;=1+cue&lt;2 | 495 | 54 | 47 |
| discount&lt;60 | 282 | 11 | 5 |
| price>500 | 44 | 19 | 0 |
| reviews&lt;500 | 93 | 1 | 4 |
| positive&lt;80 | 112 | 17 | 12 |
| positive&lt;70 | 7 | 1 | 0 |
| core0+cue0+discount&lt;60 | 28 | 0 | 0 |
| core&lt;=1+cue0+discount&lt;60 | 69 | 0 | 0 |
| core&lt;=1+cue0+reviews&lt;2000+discount&lt;75 | 30 | 0 | 0 |
| core&lt;=1+cue0+discount&lt;75 | 125 | 5 | 2 |
| core&lt;=1+cue0+noStrongFit | 140 | 10 | 10 |
| core&lt;=1+cue0+noStrongFit+discount&lt;60 | 34 | 0 | 0 |
| core&lt;=1+cue0+noStrongFit+discount&lt;75 | 66 | 2 | 2 |
| core0+cue0+reviews&lt;2000 | 2 | 0 | 0 |
| core&lt;=1+cue0+positive&lt;80+discount&lt;75 | 6 | 0 | 0 |
| core&lt;=1+cue0+positive&lt;85+discount&lt;75 | 27 | 1 | 0 |
| core&lt;=1+cue0+price>300+discount&lt;75 | 41 | 3 | 2 |
| noStrongFit+cue0+discount&lt;60 | 36 | 0 | 0 |

Isolated criteria unsafe: in 152 highest fit (before guard) 45 core=0, 86 core<=1, 39 cue=0, 21 direct price >500; 2 below 500 reviews, one below 70% positive. Tags in high vs lower: Action 91/294, Souls-like 12/22, Third Person 24/60, Horror 14/185, Story Rich 20/273, Sci-fi 4/98, JRPG 3/55, Emotional 0/26, Narrative 0/10. Small samples and selected evaluated games forbid excluding even zero-observed tag groups.

**Temporal challenge.** Dec27 features at 62ed149fa8b414c31e035d72b75396ca0ceb002e (UTC cutoff 2026-12-26 21:02), exact current/historical AppID/title, description and fit_tags unchanged, 1321 joined. 771 latest definitive acceptances before cutoff, 550 afterward. Threshold from training only: 150th fit 37.56666666666666; 150 train and 65 test high. Historical core, discount, price, reviews, wishlist read from d27 Q/C; current normalized rated title guard and missing discount used; guard not complete as-of historical prior rank, latest definitive state may omit earlier acceptance, profiles mixed. Thus temporal challenge of frozen features, not independent preregistered or exact historical ranking replay. Rule core<=1, cues=0, discount<60 deferred 15 train (0 high) and 19 test (2 high: The Planet Crafter, Nuclear Throne). Broaden discount<75: 55/4 train, 38/4 test. core=0, cues=0: 87/12 train, 51/4 test. core<=1, cues<2: 342/53 train, 211/24 test. No hard exclusion supported.

**Exploratory transparent multivariate model (not production score).** Fit regularized logistic binary high-fit classifier on 771 train only, labels numeric fit >= train threshold. Features intercept, core/2, cue/2, (discount-70)/20, log10(max(1,global reviews))-3.5, ((positive??80)-85)/10, log10(max(1,price))-2.3, binary fit tags present >=10 times in training. Zero-init weights, 2000 batch gradient updates, learning rate .15, L2 .015 except intercept, no outcome from test used in training. Train cutoff = minimum logit among unprotected train-high, strictly below means reserve. Spec: `{"names":["intercept","core","signal","discount","logReviews","positive","logPrice","Action","RPG","Hack and Slash","Choices Matter","Detective","Exploration","Adventure","Singleplayer","Story Rich","Horror","Sci-fi","Third Person","Fantasy","Mystery","Crime","Open World","Survival Horror","JRPG","Action RPG","Stealth","Action-Adventure","Dark Fantasy","Cyberpunk","Souls-like"],"w":[-2.4494248712513675,0.21852475825653814,0.5362167510961352,0.23015553740005082,0.6507219906659705,-0.001925359692826175,0.5478885518851804,0.7618450974425021,-0.14064626531211938,0.15314810253208092,-0.0584579942011201,-0.009443344570785547,-0.016015649176912134,0.21906064851294546,-0.00020630322621918755,-0.08486015984756193,-0.19848711392996407,-0.2973021787340701,0.3618634060933118,-0.09735765588882582,-0.142283776763466,-0.012024416340696299,0.09092540422436371,-0.03209748980062444,-0.12185251405927419,0.1491542455234771,0.13361227978066878,0.13803366632767772,0.03717459333203897,-0.01596177926965243,0.5698226942709741],"v":-2.705376210873746}`. Candidate ranking is pre-AI priority only; no commercial price increase recommended from positive price correlation. Price can proxy popularity/production scale, not a causal taste indicator. Current comparison:
| rule | ordinary deferred | train high lost /150 | later high lost /65 | current fit high lost /152 | published high lost /151 |
|---|---:|---:|---:|---:|---:|
| train-calibrated cutoff |134|0|0|0|1|
| bottom 20% unprotected |220|3|3|2|4|
| bottom 30% unprotected |331|6|4|6|11|

Calibrated cutoff defers 40 train and 45 test, no high-fit misses, but Among Ashes (published personal 35.1) would be deferred when not protected; not zero errors against both labels. Bottom 20% later high misses Heroes of Might & Magic V, Bionic Bay, SpellForce 3 Soul Harvest; bottom 30% additionally Overlord II. The latter is not acceptable as permanent rejection. Lowest current likely reserve examples: Reversion - The Escape (1st Chapter), The Stalked, WORLD END ECONOMiCA episode.02/.03, BLOOD MALL: RETAPED, Yoko no Hanashi, The Cursed Tape, Masochisia. These are model outputs, not owner ratings or verified negative gameplay judgments.

**Recommendation.** No irreversible filter justified even at low reduction. If owner wants savings, separate shadow contract for low-priority lane with all prior winner/member routes protected, no depth change, no exclusion due to missing evidence, prospective holdout, sampled audit of low-priority items, promotion on discount/profile/catalog changes, and starvation prevention. 134 (11.4% of 1180) would leave 1046 main ordinary immediate; +123 private purely arithmetic 1169 if unchanged (not a joint simulation because new seeds may vary). More ambitious second-stage inexpensive evidence-only screening (not lower-depth replacement for Dossier) needs independent validation on intentionally sampled low-priority games before any actual exclusion; use gameplay mechanics, variety, co-op, pacing, achievement/skill structure and grounded negative signals, not guessed genre fit. No new game evaluations or user ratings generated, no rank/algorithm/queue/site/schedule/depth changes, no merge. Status remains NEEDS_OWNER_DECISION.


## Owner follow-up: mathematical ceiling and growing top-150 cutoff (2026-12-31)

Owner rejected predictive cue/tag screening and requested checking individual score ceilings with dynamic priority. RECON only. Main rechecked unchanged at 818dcbc7eef641ec68400257282cb31c86ecf10e; PR #1034 remains report-only. No new semantic results, algorithm/queue/rank/site/schedule changes.

**Two different objectives.** Top 150 independent games by personal score (seed scope for bundle research) and top 150 commercial V3 offer families are different rankings. Canonical published V3 output only contains 100 winners, not 150. Code `scripts/priority_ranking.py::build_personal_breakdown` uses Deep Lite comparative fit 0–56 + existing wishlist contribution 0/4 (no change to canonical calculation or use of wishlist to select new candidates). Thus unknown personal maximum is 56 (1163 current ordinary pending with context wishlist=false) or 60 (17 with true), conditional on same fixed context. Compare previous observed top150 fit boundary 38.23676 / published personal sample 35: **0/1180** can be ruled out from independent seed selection on these descriptive thresholds. Even if every unknown is processed in best-first order, all remaining unknowns retain maximum 56 or 60 until acceptance or another valid constraint; a threshold below 56 cannot prune a single one. Current actual top-150 boundary is unpublished; it may differ. No tie-safe guarantee at equality; keep ties.

**Actual V3 selection.** Source `scripts/purchase_offer_model_v3_shadow.py` blob ce58a6825ed7f9339f66a7148df2d559a7aa7015, weights 763006bc8b627f69940009438474f3f8b0a76f10. `score_offers` uses max personal 60, anchor 45, slots 8/3/1 up to 12, completeness up to 8, novelty 5, history 10, rarity 10, savings 5, price 5*max(0,1-rub/750). `replay` sorts first by stage_rank, then score, then offer ID; anchor selection, grouping and route selection can shift with additional accepted games. A valid lower bound needs 150 distinct stable surviving families, same/higher stage, stable route winners or bounds over all alternatives, exact tie policy and proven eligible offers. Current 100 distinct published families all current_or_provisional_as_bound, scores 44.7906–52.262, counts >=45:87, >=48:20, >=50:4, >=52:1. Even current 100th score is a descriptive benchmark only; 150th same-stage score would be <=44.7906 only if rank order were all same stage, which is not established by compact review. Do not equate 150th independent fit to commercial threshold or treat existing provisional numbers as certified lower bounds.

**Measured price-and-route ceiling proxy.** From W/M current 1180 ordinary AppIDs; 524 validated multi-game members; 656 outside that scope; exact C contexts for all 1180; all 1180 deal_if_strong INCLUDE, 1145 deal_if_moderate INCLUDE and 35 EXCLUDE. Therefore none has a new unconditional direct gate under maximal fit. Used current price, context wishlist max 56/60, and stored route evidence: fixed_package_options 318 packages (ed9daaa7ed500ec9d9d2b300f2340e098ce87380), purchase_v3_bundle_sale_observations 4903 entries (0cc5070097c5dc29aad9876e22fca41e6096c6af), content_metadata e4c0ea4b39c8d2acbfd006d93a0af9771461bdd9, C b22600ba820bab18593975d9cb1c27ef34fe4b26, store_snapshot 1a179f6722ca68301cd922e65194eaff41ce0879, PASS2 5373f186183fe1d3aae939b00d76a6674a42e133. Exact current V3 observations sidecar is 21,562,566 bytes, full fetch returned Transport closed and line-range L1-L40 out of range (compact file). current visual full file likewise inaccessible; review is cap100. Hence no complete exact offer replay or proof of per-family bounds.

Reproducible *diagnostic*, not strict production ceiling: direct context cap = 45*(56 or 60)/60 + (12 if AppID in manifest bundle_member_priority_appids else 0) +8+5+10+10+5 +5*max(0,1-current_price_rub_unrounded/750). Preserve unknown DLC potential and all other component maxima. For each fixed package complete included content and bundle paid entitlement list, use positive price <=750 RUB and <=4500 KZT, discount >=50, rate 5.529597; count possible games conservatively (unknown treated as game), additional cap 0/8/11/12 for <=1/2/3/4+ possible games, DLC potential 8 if known DLC or unknown metadata, otherwise 0, same remaining maxima and route price. Associate every matching ordinary member with its route cap; retain maximum over direct proxy and observed routes. This treats member as possible anchor at best own score; other members could score differently, and the proxy cannot bound all indirect effects/unknown routes. 640 ordinary pending have at least one stored qualifying fixed/bundle observation; counts overlap multi-game scope and can include single-game+DLC routes. Guard current ready/refresh (50 ordinary distinct); retain missing evidence. Actual safe production action requires full route ledger, stronger proofs, and wider existing assignment/winner guards. No route catalog completeness asserted.

| Hypothetical score cutoff (strict below) | Proxy deferred before guard | After ready/refresh guard |
|---:|---:|---:|
| 44.7906 | 0 | 0 |
| 45 | 0 | 0 |
| 50 | 0 | 0 |
| 55 | 0 | 0 |
| 60 | 0 | 0 |
| 65 | 0 | 0 |
| 70 | 0 | 0 |
| 75 | 0 | 0 |
| 80 | 0 | 0 |
| 85 | 518 | 515 |
| 90 | 535 | 532 |
| 95 | 732 | 717 |
| 100 | 1180 | 1130 |

Proxy cap range 80.0846–99.2766; for multi scope min 92.7562. This loose cap is deliberately conservative; the 80/85/90+ hypothetical thresholds are vastly above today's displayed score range and not a prediction. To challenge conservatism, also test **deliberately restrictive and not safe** direct-only scenario for 656 outside multi-game scope: anchor max + C history tier points + fixed neutral rarity 5 + price component, assume no novelty, no DLC, no savings or competing offers, even if those assumptions are unproven. Current no-multi history counts 586 unverified, 44 well_above_history, 23 record, 3 good_vs_history. Min 48.0335 (Crysis Remastered); at benchmark 44.7906 zero deferred even in this simplified scenario. Other lowest: ANTONBLAST 48.5519, Devil May Cry 5 48.7122.
| Hypothetical score cutoff | Restrictive direct-only scenario deferred /656 |
|---:|---:|
| 44.7906 | 0 |
| 45 | 0 |
| 48 | 0 |
| 50 | 7 |
| 52.262 | 66 |
| 55 | 376 |
| 60 | 640 |
| 65 | 656 |

This is an sensitivity test, not a bound: actual rarity/history/route/novelty can differ, and multi-game effects are excluded. At hypothetical 50, only 7/656, 55 gives 376/656 under unsupported assumptions. Current 100 winners only four >=50; no substantiated evidence future 150th cutoff rises to 55. Best-first ordering may improve early useful results but cannot be replayed as a full no-loss dynamic stop with unknown labels and no current 150-family lower bound. No claim of realized savings. Recommendation: do not use mathematical stop on current evidence. Keep independent-top150 private-bundle proposal separate. A deterministic best-first ordering using score bounds could improve latency, but no supported count reduction; owner requested no quality loss. Existing scope remains unchanged. Status NEEDS_OWNER_DECISION.


## Owner follow-up: primary discovery admission rules (2026-12-31)

Owner requested investigation of the upstream admission funnel after mathematical ceilings failed. Main remains 818dcbc7eef641ec68400257282cb31c86ecf10e; RECON / report-only.

**Inputs and scope.** Read actual `scripts/steam_production.py` (2d7446884277eb9b2cc5ddd484b4c70323835e1b), `scripts/steam_targeted_paid_lanes.py` (ada0ef5584f82182a81e3b7f448486d5f884fc65), canonical mailing_policy (56d4d5ecccdfd015cf83670b3081b49e4b90c767) and prior discovery scope studies. Current shortlist index e991e63dd2caf830f015da7058e81aa930448b20 and all 19 verified optimized mailing chunks from same source observation (index 5c1f6af6a52aac61ab8db3a8113a925c89cba564): 73,484 source rows -> 37,309 base candidates entering lightweight suitability -> 7,583 broad shortlist -> 2,666 admitted base games +130 independent Sub packages =2,796 paid shortlist rows. Early losses include 20,486 discount below 50, 15,395 obscure low-signal; source-side price bound and hard exclusions already operate. Canonical code `refined_reasons` uses eight OR routes after broad reasons, not additive mandatory gates. Independent Sub lane is separate. Exact current manifest ordinary AppIDs 2,506 all matched raw mailing AppID & title; 1,180 pending, matching discovery reasons in C for 2,505/2,506 (Mafia one historical/pipeline context mismatch; use actual mailing for this test). 524 pending ordinary also participate in validated multi-game routes; 656 outside this scope. Actual admission rule removal does not necessarily remove Dossier work: a removed ordinary may become bundle-only. Fixed current accepted history, no new source traversal, no alternate algorithms run in production.

Re-extracted full Deep Lite entries section at immutable current blob d76c295488add9908fcbb14f7371481d4279b23c, 2,565 entries, latest definitive per AppID, 1,327 exact title/current ordinary matches, 152 high personal-fit incl 150th tie (38.23676470588236), mixed profile versions; 218 existing published personal scores from Dec27–31 catalog inventories, 151 high at >=35 incl ties. Same selected/partial historical proxies as earlier; neither is actual full V3 top150. Current ordinary ready/refresh/current winner guard 50 (40 ready, 10 refresh, current winner ordinary pending intersection zero). No wishlist feature. Historic d27 source mailing index be1f5d9aee9620f8fa0920c88f341824f7763cd2 at 62ed149fa8b414c31e035d72b75396ca0ceb002e; all 19 chunks, join exact AppID/title to current definitive labels: 1,323 total, 773 latest acceptances before 2026-12-26 21:02 UTC (150 high at training-only threshold 37.56666666666666), 550 after (65 high). Historical current-state labels and mixed profile versions, selection bias, not independent preregistered sample. Use raw TSV world reviews and Russian fallback (world count always required; Russian count >=min(rule count,500), Russian rounded half-up, global unrounded as stored). All recorded current/historical refined reasons pass their baseline numeric predicates in raw TSV. Restrict changes to recorded reasons, so cannot create new admission; do not infer missing data for rejected candidates.

### Contribution of each route (current ordinary 2,506)
| Route | Total matches | Pending matches | Exclusive ordinary | Exclusive pending | Exclusive historical evaluated | Exclusive high fit |
|---|---:|---:|---:|---:|---:|---:|
| mainstream_quality | 1017 | 458 | 54 | 27 | 27 | 4 |
| strong_fit | 1270 | 549 | 278 | 134 | 144 | 10 |
| strong_niche_fit | 982 | 462 | 445 | 241 | 206 | 3 |
| exceptional_discount | 995 | 415 | 150 | 67 | 83 | 13 |
| very_high_rating | 760 | 352 | 59 | 34 | 25 | 2 |
| recent_fit | 135 | 69 | 36 | 24 | 12 | 1 |
| substantive_content | 30 | 21 | 20 | 14 | 6 | 0 |
| high_confidence_adjacent | 164 | 75 | 0 | 0 | 0 | 0 |

Overlapping counts not additive. `high_confidence_adjacent` is a strict predicate subset of mainstream_quality (10000 global >=88, price<=2500 vs 5000 >=80 price<=4500, both discount>=50 and same Russian fallback); removing the route saves zero under current OR admission. `strong_niche_fit` (>=2 core, >=300 reviews, >=78%, <=2500 KZT, >=50% discount) is largest exclusive source; three current high-fit exclusives Strayed Lights (311 reviews), Gori: Cuddly Carnage (1482), Super Cane Magic ZERO. Published personal proxy has 19 high-score exclusives, e.g. The Knightling, Mindcop, Trinity Fusion, Greak: Memories of Azur, DeathSprint 66; no assumption of owner rating. `substantive_content` broad title regex matches expansion/season pass/story pack or DLC/episode/chapter/campaign, even if actual base-game identity; sole route 20 ordinary, 14 pending, 6 historically evaluated (5 fit below high threshold, 1 not_fit). Current standalone DLC discovery disabled. This route merits narrow policy review but only small workload reduction, with sparse sample.

### Offline tighter admission experiments

For each current/historical App, retain all unchanged recorded reasons; for a modified reason apply stricter numeric predicate (tuple global count, rating %, min discount, max KZT, min core); false removes lane. Reject only when no remaining route. No new positive reasons, no changes to upstream source. Candidate counts before guard unless noted.
| Rule | Ordinary pending removed | After ready/refresh guard | Current high fit lost /152 | Published high personal lost /151 | Later high fit lost /65 (Dec27 feature replay) |
|---|---:|---:|---:|---:|---:|
| remove mainstream_quality | 27 | 27 | 4 | 0 | 2 |
| remove strong_fit | 134 | 124 | 10 | 10 | 6 |
| remove strong_niche_fit | 241 | 224 | 3 | 19 | 5 |
| remove exceptional_discount | 67 | 66 | 13 | 8 | 2 |
| remove very_high_rating | 34 | 34 | 2 | 3 | 1 |
| remove recent_fit | 24 | 23 | 1 | 2 | 1 |
| remove substantive_content | 14 | 12 | 0 | 0 | 0 |
| remove high_confidence_adjacent | 0 | 0 | 0 | 0 | 0 |
| remove generic | 336 | 330 | 50 | 40 | 19 |
| strong_niche_fit 500/78/50/2500/2 | 87 | 82 | 2 | 5 | 1 |
| strong_niche_fit 750/78/50/2500/2 | 150 | 142 | 2 | 10 | 4 |
| strong_niche_fit 1000/78/50/2500/2 | 188 | 175 | 2 | 12 | 4 |
| strong_niche_fit 300/80/50/2500/2 | 27 | 25 | 1 | 2 | 2 |
| strong_niche_fit 300/82/50/2500/2 | 47 | 43 | 1 | 2 | 2 |
| strong_niche_fit 300/85/50/2500/2 | 75 | 70 | 1 | 7 | 3 |
| strong_niche_fit 500/80/50/2500/2 | 99 | 93 | 2 | 6 | 2 |
| strong_niche_fit 750/84/50/2500/2 | 171 | 160 | 2 | 12 | 4 |
| strong_niche_fit 1000/85/50/2500/2 | 200 | 186 | 2 | 14 | 4 |
| strong_fit 2000/78/50/4500/1 | 58 | 53 | 7 | 3 | 1 |
| strong_fit 3000/78/50/4500/1 | 120 | 112 | 10 | 10 | 6 |
| strong_fit 1500/80/50/4500/1 | 9 | 9 | 0 | 1 | 1 |
| strong_fit 1500/82/50/4500/1 | 19 | 19 | 0 | 2 | 1 |
| strong_fit 1500/85/50/4500/1 | 37 | 35 | 1 | 2 | 3 |
| strong_fit 3000/85/50/4500/1 | 128 | 120 | 10 | 10 | 6 |
| strong_fit 1500/78/50/4500/2 | 127 | 119 | 10 | 10 | 6 |
| mainstream_quality 7500/80/50/4500/0 | 12 | 12 | 2 | 0 | 1 |
| mainstream_quality 10000/80/50/4500/0 | 15 | 15 | 3 | 0 | 1 |
| mainstream_quality 5000/85/50/4500/0 | 14 | 14 | 2 | 0 | 2 |
| mainstream_quality 10000/85/50/4500/0 | 23 | 23 | 4 | 0 | 2 |
| mainstream_quality 20000/90/50/4500/0 | 27 | 27 | 4 | 0 | 2 |
| exceptional_discount 3000/75/80/3500/0 | 20 | 20 | 4 | 0 | 1 |
| exceptional_discount 3000/75/85/3500/0 | 47 | 46 | 8 | 1 | 1 |
| exceptional_discount 3000/80/75/3500/0 | 34 | 34 | 6 | 3 | 2 |
| exceptional_discount 5000/80/80/3500/0 | 67 | 66 | 13 | 8 | 2 |
| exceptional_discount 10000/88/85/3500/0 | 67 | 66 | 13 | 8 | 2 |
| very_high_rating 5000/90/50/4000/0 | 34 | 34 | 2 | 3 | 1 |
| very_high_rating 3000/92/50/4000/0 | 8 | 8 | 0 | 1 | 0 |
| very_high_rating 3000/95/50/4000/0 | 25 | 25 | 1 | 3 | 1 |
| recent_fit 1000/78/50/4000/1 | 13 | 13 | 1 | 1 | 1 |
| recent_fit 1500/78/50/4000/1 | 24 | 23 | 1 | 2 | 1 |
| recent_fit 750/82/50/4000/1 | 4 | 4 | 0 | 0 | 0 |
| substantive_content 300/78/50/3000/0 | 8 | 8 | 0 | 0 | 0 |
| substantive_content 100/85/50/3000/0 | 6 | 6 | 0 | 0 | 0 |

Caution: generic quality/commercial routes (mainstream/exceptional/very-high/adjacent) preserve popular off-core action, racing, co-op, fighting; removing all would cut 336 ordinary pending but lose 50 current high fit and 40 published high, examples Titanfall 2, Crypt of the NecroDancer, TEKKEN 7, Rogue Legacy, Dead Cells (later). Raise niche global count 300->500: 87 pending (49 standalone after guard), two current high fit, five published high, one later high. 300->750: 150 pending (89 standalone after guard), two current high fit, ten published high, four later high; examples Strayed Lights, Perennial Order, Trinity Fusion, HunterX. Removing whole niche lane: 241 pending, 91 also bundle, 148 standalone after guard; 3/19/5 high lost. Generic removal 168 standalone after guard vs 336 nominal. No safe large cut.

### Combined exploration and temporal challenge

296 single-coordinate tightening options (including unchanged/removal), greedy search for increased low-label exclusion. Baseline tuples: mainstream [5000,80,50,4500,0], strong [1500,78,50,4500,1], niche [300,78,50,2500,2], exceptional [3000,75,75,3500,0], very-high [3000,90,50,4000,0], recent [750,78,50,4000,1], substantive [100,78,50,3000,0], adjacent [10000,88,50,2500,0]. Substantive’s extra original condition and recent broad requirement stay in recorded reasons. Candidate grids: reviews [100,300,400,500,600,750,1000,1250,1500,1750,2000,2500,3000,4000,5000,7500,10000,15000,20000]; ratings [78,79,80,81,82,83,84,85,86,88,90,92,95]; discount [50,55,60,65,70,75,80,85,90]; KZT ceiling [4500,4000,3500,3000,2500,2000,1500,1000]; core [0,1,2,3,4]; only stricter values than baseline. Up to 16 rounds, select largest strict improvement (first in stable iteration on ties), train-only objective maximizes train rejected count with zero high train losses, second diagnostic maximizes current unprotected pending with zero high on all observed labels (explicit in-sample, do not claim independent validation).
- Train-only parameters `{"strong_fit":[1500,84,50,4500,1],"strong_niche_fit":[300,78,60,2500,2],"mainstream_quality":[5000,85,50,4500,0],"recent_fit":[750,83,50,4000,1],"very_high_rating":[3000,90,50,1500,0],"substantive_content":false,"exceptional_discount":[3000,75,75,3000,0]}`. 67 train deferrals/0 high; 63 test deferrals/8 high (HunterX, SpellForce 3 Soul Harvest, Gestalt: Steam & Cinder, Bionic Bay, HARDCORE MECHA, Ember Knights, Abyssus, Deadzone: Rogue); 171 pending nominal, 166 after guard, 115 standalone after guard, five current fit high and five published high lost.
- All-observed exploratory parameters `{"strong_niche_fit":[300,78,50,2000,2],"substantive_content":false,"strong_fit":[1500,78,50,3000,1],"recent_fit":[750,78,50,3000,1],"mainstream_quality":[5000,82,50,4500,0],"exceptional_discount":[3000,75,75,3000,0],"very_high_rating":[3000,90,50,3500,0]}`. 55 ordinary pending nominal, 51 after guard, 15 also bundle scope, 40 standalone after guard; no known high losses by construction on selected observed labels, 38 historically evaluated removed. This is data-selected, no generalization guarantee. Examples of current unreviewed exclusions Nioh: Complete Edition, WARRIORS: Abyss, Total Chaos, Toukiden 2, Kona II: Brume; no new semantic analysis/owner assessment. Those examples reinforce concern about using tightened price gates for long-term taste scope.
- Narrow simple scenario remove title-only substantive route and recent threshold 78->82: 18 nominal, 16 after guard, 13 standalone after guard, nine evaluated, no observed high misses, too small to certify.

### Global source gates (raw App rows, before admission recomputation)
| Gate | Pending removed | Standalone after guard | Current high fit lost | Published high lost | Later high fit lost |
|---|---:|---:|---:|---:|---:|
| discount≥55 | 269 | 168 | 11 | 5 | 11 |
| discount≥60 | 295 | 181 | 11 | 6 | 11 |
| discount≥65 | 420 | 259 | 25 | 17 | 21 |
| discount≥70 | 497 | 299 | 34 | 28 | 24 |
| discount≥75 | 591 | 351 | 48 | 44 | 33 |
| price≤4000 | 2 | 2 | 0 | 0 | 0 |
| price≤3500 | 10 | 9 | 2 | 0 | 0 |
| price≤3000 | 37 | 28 | 10 | 0 | 6 |
| price≤2500 | 89 | 57 | 32 | 6 | 14 |
| price≤2000 | 170 | 109 | 44 | 13 | 16 |
| reviews≥500 | 99 | 60 | 2 | 5 | 1 |
| reviews≥750 | 163 | 100 | 2 | 10 | 4 |
| reviews≥1000 | 221 | 140 | 3 | 13 | 5 |
| reviews≥1500 | 293 | 180 | 4 | 21 | 6 |
| reviews≥3000 | 504 | 304 | 24 | 44 | 16 |
| reviews≥5000 | 694 | 401 | 48 | 67 | 29 |

With current source KZT and recorded source discount, raising minimum discount 50->60 excludes 295 nominal (181 standalone), loses 11 current high/6 published high/11 later high. Price gate 4500->4000 KZT removes only two nominal/standalone, zero observed high, already existing downstream budget nearly eliminates expensive edge; negligible. Broad 5000 reviews floor removes 694 ordinary/401 standalone, loses 48/67/29 high. Counts differ from earlier C-price diagnostics because this is original discovery source, not later selected purchase context. No source rule change justified for quality-equivalent reduction of hundreds.

**Decision:** no robust large saving from upstream gate tightening. Largest marginal source niche lane is also meaningful recall for niche games; generic lanes essential for off-tag high-fit. Investigate title-based substantive route only if owner wants small reversible change and separately validate sample (not implemented). Could prioritize ordinary discovery lanes to improve latency, but same completeness risk if hard cutoff or if lane never serviced. Preserve prior top150 bundle seed proposal separately, not implemented. Direct eligibility change could also change raw source, later family graph and route eligibility, so standalone-after-guard counts are frozen-scope illustrations, not counterfactual execution. No new semantic results, queue, scoring, Dossier depth, site or schedule changes. Status NEEDS_OWNER_DECISION.


## Owner decision (2026-12-31) — bundle-only selectivity

Owner explicitly chose: «Оставляем только отсеивание игр из наборов».

- Keep the entire otherwise eligible ordinary/base-game Dossier queue. No additional exclusions or deferrals by tags, genres, reviews, price, modeled taste, mathematical score bounds, discovery-lane tightening or automated review interpretation.
- Retain only the previously discussed top-150 base-game seed proposal (top 100 plus 50 reserve positions) for selective analysis of additional games that are present solely through bundles. Ordinary games remain eligible independently of bundle membership. Preserve current verified winner/alternative routes, in-flight assignments and accepted results as previously proposed.
- Frozen Dec31 proxy at main 818dcbc7eef641ec68400257282cb31c86ecf10e: 1180 ordinary unchanged + 123 bundle-only immediate = 1303, compared with 2961 pending (1658 fewer immediate, 56.0%). This is a simulation using 100 current winner anchors plus 50 next scored ordinary candidates, not an actual exhaustive independent top-150 ranking or a production queue change. Earlier replay identified possible future-winner misses; reserve/promotion and tie/unknown handling remain to be defined and validated.
- Owner selection of the research direction is recorded; no authorization inferred to modify production under this report-only RECON. Separate canonical contract/implementation is required for changing queue completeness semantics. The registration #1033 and report #1034 remain unmerged. No algorithm, code, queue, Dossier depth, rating, site or schedule changes, no self merge.

Research direction selected by owner. Further ordinary-game filtering is closed for this task; bundle-only proposal is the sole candidate for subsequent contract/implementation review.


## Implementation authorization and bounded handoff (2026-12-31)

Owner's subsequent direct instruction: «Реализуй». This is explicit approval of the previously selected **bundle-only** change; do not ask for approval of the same scope again. The existing worker task is still READ-ONLY / RECON, not IMPLEMENT; registration #1033 remains pending and the source of truth is main `818dcbc7eef641ec68400257282cb31c86ecf10e`. Per DIRECTOR_PROTOCOL.md, a different implementation task needs a separately registered Task ID and new physical worker conversation. This report does not change the canonical contract or execute the new policy.

### Architecture preflight and required contract change

- Confirmed owner: GitHub control plane (existing daily snapshot, selection, rank/projection, Dossier work and readiness); semantic worker still analyzes only the exact GitHub-issued batch at unchanged depth. No independent selection by ChatGPT or new queue, scheduler, quotas, retry path, or automatic semantic activity.
- Conflict: `config/taste_steam_review_dossier_contract.json` scope.bundle_member_analysis_policy explicitly includes current exact typed eligible game members of validated multi-game Sub/Bundle scope; snapshot_membership_rule preserves immutable same-day membership. Existing canonical Deep/Dossier contracts and completeness checks expect that scope. Filtering only one worker prompt or manual queue projection would silently break completeness. A reviewed canonical scope change is required before executable implementation. Preserve all ordinary eligibility and existing commercial graph/purchase routes.
- Confirmed implementation entry points to inspect: `bundle_member_analysis.py` (current typed member scope and selection), `progressive_personalization.py` (existing personal projection), `build_taste_steam_review_dossier_work.py` (prepared required manifest), `build_dossier_v3_manual_work.py` (manual work projection and receipt/history checks), `build_dossier_v3_resume_ready.py` (issued batch/occupancy guards), and existing Deep Lite projection/consumers. Align the actual authoritative snapshot and its downstream counts/acceptance rather than creating a parallel work list.
- Confirmed missing input: no persisted exhaustive independent top-150 order was demonstrated. Existing top100 winner + next 50 scored ordinary proxy is diagnostic only. Do not silently use top100 public list as the final independent ranking, truncate to a partially scored list or manufacture scores. The new canonical rule must define an exact deterministic independent rank at the pre-bundle stage using the existing canonical rating/ranking implementation, not a second scoring formula; explicitly resolve readiness, stable tie handling, unknown/missing scores and winner/alternative route safeguards. The director should register contract work before implementation if these cannot be safely resolved within the bounded implementation contract.

### Proposed acceptance-ready behavior (contract to be reviewed)

1. Preserve every otherwise eligible ordinary/base-game identity; no additional gate by review count, rating, tags, genre, text, price, or predicted taste. An identity eligible as ordinary remains ordinary even when also present in a bundle. Preserve existing exact type/content/admission checks.
2. First complete ordinary work needed for a reliable independent ranking with the existing Dossier/Deep Lite pipeline. Select top 150 independent eligible game anchors (100 + 50 reserve) with canonical ranking and deterministic ties, not by bundle price/rank alone; verify and preserve current winning/alternative commercial routes according to canonical protection rules. Compute selected extra members from validated current Sub/Bundle routes of these anchors; deduplicate exact App IDs, retain all ordinary App IDs. Keep full validated bundle graph and commercial inputs; only pending semantic work for additional bundle-only identities can be deferred.
3. An out-of-scope bundle-only identity is **deferred**, not rated negative, removed from history, permanently excluded, or marked analyzed. It is eligible again when it qualifies as ordinary, its associated anchor reaches the protected seed range, or an applicable canonical winner/alternative guard requires it. Evaluate membership with the existing approved daily snapshot route; do not mutate a frozen same-day manifest. For incomplete or unavailable rank, proposed safe behavior is to finish ordinary work without permanently excluding private candidates; avoid claiming full selected-scope completion until authoritative rank is available. Exact temporary defer/fallback state and protection semantics require canonical confirmation before implementation. This is a proposed design detail, not an already authorized extra change to ranking or execution.
4. Preserve every accepted result, valid receipt and current issued/in-flight GitHub pin, including a partially completed original batch, without shrinking, reissuing or modifying it. No purges, recovery dispatch or resets. If old scope is already active, apply the new behavior only at the next safe canonical snapshot boundary. Verify archive/cache cleanup never removes a useful result simply because a bundle-only identity is deferred. Do not change Dossier schema/depth, existing rating formula, site or schedule.
5. Tests/QA: A) baseline ordinary ID set equality (including ordinary+bundle overlap); B) top100 and reserve 101-150 anchors include their exact eligible additional members; isolated rank 151+ does not schedule an unprotected bundle-only member; C) shared IDs, winner/alternative routes, promotion and stable tie with missing rank tested; D) exact issued batch and accepted receipt/history remain unchanged; E) manifest, manual work, readiness and Deep completeness agree on selected scope and distinguish deferred from analyzed, including incomplete-rank/snapshot transitions; F) unchanged semantic depth, scoring implementation, site/workflows/schedules, and baseline commercial routes. Compare offline counts and replay earlier known winner-miss examples; report any remaining quality risk, never claim losslessness from this proxy.
6. Evidence to report: exact main/implementation HEADs, old vs new ordinary and bundle-only identity sets/counts (pending, protected, selected, deferred, accepted and issued separately), phase/coverage and actual tests. Dec31 estimate is 1180 ordinary + 123 bundle-only = 1303 vs 2961 pending, 1658 deferred (56.0%), not an acceptance target or guarantee. Historical replay (including Van Helsing route) shows risk; actual count/rank awaits canonical implementation.

**Next actor:** Director, register a separate bounded CONTRACT/IMPLEMENT task for the approved bundle-only policy; no additional ordinary filtering and no repeated approval request for the user's explicit implementation instruction. Existing registration/report are still awaiting director handling. **Status:** RECON complete, research direction and implementation authorization documented; executable implementation blocked in this worker by task/canonical scope, not by lack of user consent. No code, production state, queue, scoring, depth, site, schedule, or canonical contract changed. No self merge.

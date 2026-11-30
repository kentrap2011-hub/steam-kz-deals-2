# WORKER_TASK_DOSSIER_V3_CLEANROOM_SIX_GAME_RESEARCH_03

Repository: `kentrap2011-hub/steam-kz-deals-2`  
Source of truth: `main`  
Task ID: `dossier-v3-cleanroom-six-game-research-03`  
Mode: ONE-TIME / independent clean-room external research / six exact games / sandbox-only create-only files  
Worker assignment: **НОВЫЙ ЧАТ — ЧАТ 1**  
Authorization: user's explicit new request on 2026-11-30 to run the next independent V3 six-game research pilot using updated generic paid-content entitlement rules. This is a new, distinct sandbox experiment; no production authorization.

## 1. Isolation — research MUST NOT see previous answers

**Allowed repository reads:** `CHAT_PROTOCOL.md`, `CHAT_CONTEXT.md`, THIS task, and only the minimal generic ownership contract if an actual architecture question arises. No repo-wide search. The task is completely self-contained.

**Forbidden BEFORE all six records are permanently frozen:** previous Dossier results of ANY version (OLD, Lean, V2, V3), pilots, summaries, comparison tables, reports, PRs/diffs, source audit/evidence records, caches, Deep analyses, `CURRENT_TASK.md`, `PROJECT_DECISIONS.md`, `PROJECT_ROUTES.md` beyond a strictly necessary generic route, **`docs/dossier_v3_research_prompt_proposal.md` and `docs/dossier_v3_spec_proposal.md`**. Those design documents contain examples, history or comparison findings about some of these same games. Never read any earlier research task or prior sample, including earlier versions of this same six-game pilot. The only task document allowed is THIS one.

**No inherited context as evidence:** do not consult previous conversation summaries, personalization/memory, prior conclusions about the six games or old reports. General model knowledge may guide *what to investigate*, but cannot substitute for fresh external reading or be presented as independently researched. Do not copy, merge, correct or paraphrase any other Dossier.

**If an allowed generic file links to forbidden content:** DO NOT follow it; reading the mandatory general START documents is not permission to inspect previous research. Work directly from this self-contained task. Do not use prior output to make a prefilled checklist of game-specific mechanics.

## 2. Actual external investigation (mandatory, no paperwork)

For **each** exact game, actually use external web research and open directly accessible pages. Independently learn from (a) the exact product's authoritative identity/edition description, (b) game-player reviews/discussions representing concrete positive AND negative experiences, and (c) meaningful expert/developer context where helpful. Search different substantive paths when one yields only marketing or repetitions; if a platform blocks reading a page, switch to another genuinely independent accessible route rather than claiming it was opened.

The point is to discover mechanics, control/feel, game loop, progression through hours, late gameplay and difficulty, repetition/grind, real positives and negatives, mode/co-op boundaries, editions/DLC, duration/replayability, languages and technical issues with dates/platform qualifications, and opposing views. Do NOT stop after a surface-level genre summary or a single positive/negative item. Stop when new useful game-specific information stops appearing through reasonably available diverse routes.

**Paid-content / mode-entitlement distinction (mandatory semantic rule).** Before stating that a game mode, gameplay mechanic, character, map, challenge, endgame tier or other capability is available **only after buying paid DLC/edition**, establish this *specific access condition* directly from an authoritative current product description, developer/publisher FAQ, patch notes or other reliable primary material when reasonably accessible. Distinguish: (a) ability to access a feature, (b) paid cap extensions, equipment, levels or enhancements for the same feature, and (c) a free update adding that feature after the original release. A DLC's name, simultaneous mention of a mode and Upgrade Pack, or discussion of high-level DLC play is **not evidence** that access to the core mode itself costs money. If entitlement cannot be directly established, describe it as **not confirmed**, never convert association or naming into a categorical requirement. Apply to all six games without assuming ahead of time which has such a case; do not make a game-specific clue/checklist from earlier research. This changes reasoning about the sources, **not** source logging, quotas, extra validation, or a second stage.

**A search-result snippet is not a read player review.** Editorial reviews are not independent player opinions. A single historical technical complaint is not a verified current widespread bug. Never invent a fact, source visit, date, quotation, mode, language or player consensus. If any important fact cannot be established, state uncertainty in the table.

**No mandatory source counts, mention counts, proof ledger, author/review IDs, visit log, screenshot, audit, assembly or fixed number of links.** Optional relevant URLs inside a finished record are okay, particularly on contested claims. These do not replace the required real visits. If web research tools are unavailable and no real external pages can be opened, stop as `BLOCKED_EXTERNAL` rather than producing tables based on model memory or previous dossiers. If only some facts/pages are unavailable, investigate via accessible alternative sources and mark remaining uncertainty.

## 3. Fixed target cohort — no substitutions

1. `1000010` — `Crown Trick`
2. `102600` — `Orcs Must Die!` (first game)
3. `1029690` — `Sniper Elite 5` (base game)
4. `49520` — `Borderlands 2` (base game)
5. `499180` — `Braid, Anniversary Edition` (not original)
6. `501590` — `Bulletstorm: Full Clip Edition` (not original)

Research in this exact order. The cohort is supplied only for comparison AFTER the independent research has completed. Do not research/reuse a neighbor edition or assume optional DLC content is owned by a base game.

## 4. Exactly 18 neutral fields — full self-contained semantic schema

Return one JSON object per game. `title` and `steam_appid` are exact input strings. Every other text field is independent, readable Russian prose, without artificial length ceilings. Use `null` for unknown years. Fill applicable fields specifically; `не применимо` is permitted when genuinely inapplicable.

| Field | Intended meaning |
| --- | --- |
| `title` | Exact assigned title/edition |
| `steam_appid` | Exact assigned Steam AppID |
| `original_work_year` | Year of original underlying work, or null |
| `target_edition_year` | Year of exact target edition, or null |
| `edition_scope` | What this edition includes/excludes; difference from original, paid DLC, identity caveats |
| `game_concept` | Real genre and central player gameplay loop |
| `gameplay_mechanics_and_feel` | Specific actions, named mechanics, controls, combinations, freedom and practical restrictions |
| `positives` | Independently found strengths, why they work and under what circumstances |
| `negatives` | Independently found weaknesses, why they occur and who/when they affect |
| `progression_and_upgrades` | Character/equipment upgrades, unlocks, builds, long-term progression or absence |
| `difficulty_and_accessibility` | Difficulty over time and by settings, learning and accessibility barriers |
| `game_modes_and_coop` | Solo, local/online co-op, PvP, separate modes; correct limits |
| `structure_and_pacing` | Areas, missions, story vs mechanics, progression of content and tempo |
| `length_variety_replay` | Only grounded estimates with conditions, variety, endgame and replay costs/benefits |
| `technical_and_localization` | Verified language availability, known issues and patch/platform/date caveats |
| `conflicting_views` | Substantive disagreements among players and possible contextual explanation |
| `additional_nuances_and_unknowns` | Important extra information for a future independent Deep and genuine unresolved questions |
| `optional_source_links` | Optional small set of URLs for especially disputed or edition-critical claims; may be empty string |

Research independently of user's taste, personal ratings, wishlist, discounts or prices. Do not compute Deep fit, buyer verdict or score. Preserve both strong and weak points, including specific disagreements; avoid merely persuasive marketing.

## 5. Output / GitHub transport — minimal and isolated

- Create only a **fresh separate branch** from current `main`, e.g. `sandbox/dossier-v3-cleanroom-six-game-r03-20261130-chat1`. Never reuse or read the old V3 PR branch.
- After actual external research, create only `reviews/dossier_v3_cleanroom_r03_20261130/App_<appid>.json` for each completed game. Six distinct, readable JSON objects. Don't precreate placeholders for unresearched games.
- Open one **draft PR** to `main` with these completed results. No merge.
- Create a short report `reviews/worker_reports/dossier-v3-cleanroom-six-game-research-03.md` including DONE/PARTIAL/BLOCKED_EXTERNAL, exact six identities/files, PR link, any material uncertainties, and truthful account of whether external pages were actually opened. **No report that claims research from reviews if pages were not opened.** No fabricated timestamps or speed comparisons.
- If interrupted, preserve only already externally researched and completed items and report precise partial state. Do not fill missing entries by looking at earlier dossiers.
- Do not modify `CURRENT_TASK.md` or any other shared state: this fixed isolated sample must not expose unrelated historical reports or overwrite another worker's handoff.

**Forbidden:** code, schemas, configs, workflow, automation, production, Deep, `data/cache`, `data/ai_inbox`, canonical Dossier storage, new scheduler/retry/queue, any previous research PR and other source PR merges, technical validators, second Assembly, independent QA, historical comparison before six records are frozen.

## 6. Finish

Show a compact factual completion summary with exact PR link, count of genuinely researched games and any BLOCKED/partial reasons. Stop. **Do not begin comparing with OLD or Lean; director/another chat may compare only after this PR has frozen the independent sample.** No extra approvals requested before beginning this explicitly authorized one-time sandbox run.

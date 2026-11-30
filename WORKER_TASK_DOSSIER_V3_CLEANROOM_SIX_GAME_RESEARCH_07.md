# WORKER_TASK_DOSSIER_V3_CLEANROOM_SIX_GAME_RESEARCH_07

Repository: `kentrap2011-hub/steam-kz-deals-2`  
Source of truth: `main`  
Task ID: `dossier-v3-cleanroom-six-game-research-07`  
Mode: ONE-TIME / independent clean-room external research / six exact games / sandbox-only create-only files  
Worker assignment: **НОВЫЙ ЧАТ — ЧАТ 1**  
Authorization: user consent on 2026-11-30 to test two targeted efficiency changes: grouped, purposeful external searching within each single game and drafting provisional field content as evidence arrives; hold scope, sources, 18-field quality and all seven Code Mode clock checkpoints constant with R06. Run only after user launches a NEW worker chat. Sandbox-only; no production authorization.

## 1. Isolation — research MUST NOT see previous answers

**Allowed repository reads:** `CHAT_PROTOCOL.md`, `CHAT_CONTEXT.md`, THIS task, and only the minimal generic ownership contract if an actual architecture question arises. No repo-wide search. The task is completely self-contained.

**Forbidden BEFORE all six records are permanently frozen:** previous Dossier results of ANY version (OLD, Lean, V2, V3), pilots, summaries, comparison tables, reports, PRs/diffs, source audit/evidence records, caches, Deep analyses, `CURRENT_TASK.md`, `PROJECT_DECISIONS.md`, `PROJECT_ROUTES.md` beyond a strictly necessary generic route, **`docs/dossier_v3_research_prompt_proposal.md` and `docs/dossier_v3_spec_proposal.md`**. Those design documents contain examples, history or comparison findings about some of these same games. Never read any earlier research task or prior sample, including earlier versions of this same six-game pilot. The only task document allowed is THIS one.

**No inherited context as evidence:** do not consult previous conversation summaries, personalization/memory, prior conclusions about the six games or old reports. General model knowledge may guide *what to investigate*, but cannot substitute for fresh external reading or be presented as independently researched. Do not copy, merge, correct or paraphrase any other Dossier.

**If an allowed generic file links to forbidden content:** DO NOT follow it; reading the mandatory general START documents is not permission to inspect previous research. Work directly from this self-contained task. Do not use prior output to make a prefilled checklist of game-specific mechanics.

## 1a. Mandatory one-game execution cycle — retain proven immediate persistence

**This task measures elapsed wall-clock time without changing research depth.** Create the isolated empty sandbox branch from `main` first. Then for each AppID in the fixed order below, execute the entire sequence without overlap:

1. **Research current game only.** Open current product and player-review sources and analyze it deeply. Do NOT search, fetch, inspect snippets, pre-read, draft, or collect notes for ANY later assigned game. Do not send a single six-game web-search batch, even for convenience. Reading the fixed list of AppIDs in this task does not authorize pre-research.
2. **Finish current game.** Compose its standalone JSON with exactly 18 fields and complete usable details; do not leave a placeholder for later filling.
3. **Immediately persist current game.** Create its new `App_<appid>.json` on the sandbox branch using GitHub. Obtain a successful GitHub response with the commit SHA. A local draft, an unsent message or a promised commit is not persistence; do not defer any records for a batch write at the end.
4. **Only after successful committed persistence**, proceed to investigate the next AppID. If the GitHub write fails, stop and report that blocker; never research the next game with the previous result only in transient context.

After each successfully persisted game, briefly show `1/6 сохранено: App_1000010.json` or equivalent. Do not create research evidence ledgers, citation/source counts or any extra research files. The ONLY additional artifact is one per-game timing sidecar explicitly authorized in §1b. Git commit SHAs are ordinary write acknowledgments, not an additional audit stage. The GitHub game-result commits must reflect the six-item order (timing sidecar commits may appear immediately after each). The report and draft PR are created **after** all six saved records and their timing sidecars. Do not read past pilot results to check or compare progress.

This sequential cycle is the substantive acceptance condition of this pilot. Six files published at the end after all six web researches **does NOT satisfy** it. This rule must also hold if interrupted or context is exhausted; preserve already committed items and report partial completion without inventing a new retry workflow.

## 1b. Lightweight per-game UTC timestamps — focus of THIS run

**Objective:** measure where wall-clock time goes, per game and stage, **to at least one-second granularity**, while testing ONLY the source-search and incremental-drafting optimizations in §1c. Do not reduce or rush substantive research. Keep the 18-field research JSON unchanged; log timing as a SEPARATE sidecar file, never as new game fields. No timing target, deadline, source-count quota, required article count, forced brevity, fixed writing length or stage-specific research cap. The exact same substantive research standards as §2–§4 apply. Continue the single-game flow from §1a.

**Run-level boundaries:** immediately after reading this task and before sandbox branch creation, capture `RUN_START` with the same real Code Mode clock, and preserve its exact UTC value for the completion report. Immediately after the sixth timing sidecar has been saved, capture `RUN_RESEARCH_END`; this covers setup plus six researched/persisted games but not the final report and PR. After creating both the final report and draft PR, capture `RUN_END` and post **one** short final timing comment on that new PR with these three exact UTC values. This permits later full-run duration calculation and clearly identifies reporting/PR overhead. The post itself necessarily occurs after `RUN_END` and is a small explicit instrumentation cost. On partial runs, mark the last genuinely completed stage instead. No other PR timing comments are needed.

**Real clock, not a model estimate:** at the boundary of each stage, use the provided Code Mode `functions.exec` to execute JavaScript `text({appid:"<current appid>",stage:"<label>",utc:new Date().toISOString()})`. The time must originate from the executed `Date` clock returned by the tool. **Never invent, guess, round by intuition, backfill, or copy a timestamp from the model's text clock.** Timestamp strings use ISO-8601 UTC (with seconds/milliseconds). If the clock is unavailable, state that timing is incomplete and continue quality research, do not fabricate.

Capture the following **seven checkpoints per game** (only one small clock action at each boundary, not one action per web page):
- `GAME_START`: after prior game is fully persisted, immediately before *any* external game research.
- `IDENTITY_DONE`: once the exact game/edition and essential product scope have been checked through real sources.
- `PLAYER_REVIEWS_DONE`: once substantive independently opened player opinions, positive and negative, have been studied.
- `RESEARCH_DONE`: once ALL required game-specific external reading (expert, gameplay, progression, modes, patch/technical/edition follow-ups where useful) is complete. Further research is allowed if needed; record a `RESEARCH_RESUMED` and subsequent `RESEARCH_DONE` instead of hiding that extra time.
- `JSON_READY`: after synthesizing, filling, and substantively reviewing ALL 18 fields, just before the GitHub write.
- `GITHUB_WRITE_START` and `GITHUB_WRITE_END`: capture these **within the SAME GitHub game-JSON create-file tool call**, using the real code clock immediately before calling GitHub and immediately after GitHub confirms the successful write; include the returned commit SHA. Example:
```js
const writeStart = new Date().toISOString();
const saved = await tools.mcp__GitHub__create_file({
  repository_full_name: "kentrap2011-hub/steam-kz-deals-2",
  branch: "<fresh sandbox branch>", path: "<exact per-game JSON path>",
  content: "<fully completed 18-field JSON string>",
  message: "research(r07): independently research and persist App_<appid>"
});
const writeEnd = new Date().toISOString();
text({appid:"<appid>",stage:"GITHUB_SAVE_CONFIRMED",writeStart,writeEnd,commit_sha:saved.result.commit_sha});
```
The sample is a timing/write pattern, **not** prefilled game content. The actual call must carry your independently researched JSON and chosen sandbox branch. If the write fails, capture the failure truthfully and STOP before later games.

**Immediately after each game's successful JSON commit**, create exactly one timing sidecar at `reviews/dossier_v3_cleanroom_r07_20261130/timings/App_<appid>.json` on that same branch. It contains `steam_appid`, a literal `clock_source` identifying the Code Mode `Date` runtime, the seven real timestamp strings **copied unchanged from the corresponding tool results**, `json_commit_sha`, and an optional `notes` field for unusual overlap/follow-up. You may calculate elapsed seconds from ISO UTC boundaries in executed JavaScript; do not approximate mentally. Sidecar creation itself is bookkeeping overhead **excluded from the game's research and game JSON save duration**; the gap before next `GAME_START` naturally shows this timing/report overhead. Do not start the next game's research until its timing sidecar write has succeeded, unless timing service is unavailable (in which case say `TIMING_PARTIAL` and preserve already researched content). Do not alter the game record or repeat web research to improve timings.

**Keep boundaries honest:** these are elapsed *wall-clock intervals* including tool/network latency, not CPU time. In R07, drafting is deliberately partially embedded within research: do not claim that `RESEARCH_DONE→JSON_READY` accounts for ALL synthesis/writing or that shrinking this segment alone proves a faster run. The primary comparison metric is `RUN_START→RUN_END` and per-game `GAME_START→GITHUB_WRITE_END`, with exactly the same seven boundary definitions as R06. Each event must mark a genuine task transition; never split the same information into duplicate fictitious phases. The categories describe the primary purpose of the interval but reading, analysis and thinking can overlap. If the natural source order differs, reflect actual stage order in the sidecar, do not mislabel stage times. Marker tool calls and the extra sidecar save themselves add small measurement overhead; acknowledge this, and NEVER claim strict 1-second causal accuracy merely from second-resolution stamps.

**Final timing summary:** alongside the normal short report, present one compact six-game table containing durations (seconds) for `GAME_START→IDENTITY_DONE`, `IDENTITY_DONE→PLAYER_REVIEWS_DONE`, `PLAYER_REVIEWS_DONE→RESEARCH_DONE` (including any resumed research), `RESEARCH_DONE→JSON_READY`, `JSON_READY→GITHUB_WRITE_START`, `GITHUB_WRITE_START→GITHUB_WRITE_END`, and per-game total `GAME_START→GITHUB_WRITE_END`; distinguish missing/out-of-order marks rather than making up numbers. In the report state `RUN_START` and `RUN_RESEARCH_END`, and the portions not accounted for by six game totals (setup and sidecar/bookkeeping). In the final chat message and final PR timing comment additionally state `RUN_END`, full run duration and the additional reporting/PR overhead, with the post-comment overhead excluded explicitly. Derive seconds from timestamp values; no performance guesses from PR creation time or six final commits alone. Report the timestamp-file paths and the source of the clock. Do not open old Dossier results to compare timings; the director can compare independent completed samples later.

## 1c. R07 efficiency experiment — ONLY two controlled process changes

**A. Purposeful grouped searching WITHIN the current game.** Before researching the current AppID, identify the main coverage needs from the same existing 18-field schema: exact edition/entitlement, gameplay and progression, genuine positive and negative player experience, technical/language/patch and disputed questions. Group several complementary search queries for THIS game's sources into one search call when supported, rather than many avoidable one-by-one search calls; **do not** batch different games. Select diverse, relevant results, then actually open and read the appropriate product, player-review/discussion and editorial/developer/patch pages. A search snippet does not count as a read source. If a candidate returns 403, age gate or another inaccessible result, choose a genuinely accessible independent alternative; retry the same inaccessible URL only if there is specific new reason to believe it will work. Additional queries and pages remain unlimited where facts, opposing opinions, edition entitlements or important gaps demand them. Grouping searches is a latency technique, **not** permission to trust fewer independent sources, skip negative reviews, read only snippets or stop early.

**B. Incremental provisional drafting while reading.** As source evidence appears, organize it directly under the applicable 18-field headings inside the worker's transient working context: concrete mechanics into `gameplay_mechanics_and_feel`, distinct positive and negative player opinions into `positives`/`negatives`/`conflicting_views`, product entitlements into `edition_scope`/`game_modes_and_coop`, and so on. This is **provisional synthesis**, not fixed conclusions: reconcile contradictions, preserve uncertainty and improve/correct drafts when subsequent sources change the evidence. Do not prematurely lock in a source's claims, increase marketing language, copy lengthy quotations, artificially shorten any field, or skip the final full 18-field review. At `RESEARCH_DONE`, all substantive external study is truly complete; from there, finalize and polish the existing provisional content, confirm neutral factual accuracy, ensure coherent 18 fields and create the exact standalone JSON. Keep source URLs in `optional_source_links` when useful. Only then timestamp `JSON_READY` and persist.

**Fixed quality and timing controls:** exactly the same six AppIDs in the same order, independent clean-room external reading, positive and negative firsthand player reports, meaningful editorial/official evidence, precise base-vs-DLC scope, 18 fields without character caps, six individual commits before next game's research, same seven timestamps and separate per-game sidecars. Do not introduce any time limits, source-count quotas, word caps, extra summaries, validators, special coding, new PR-check stages or changes to the report template. Note in the final report that an apparent reduction in the `RESEARCH_DONE→JSON_READY` phase may be relocated work, and that real speed improvement must be shown by overall elapsed run or per-game duration. **Do not read R06 or any earlier research in the worker chat; comparison is director-only after independent completion.**

## 2. Actual external investigation (mandatory, no paperwork)

For **each** exact game, actually use external web research and open directly accessible pages. Independently learn from (a) the exact product's authoritative identity/edition description, (b) game-player reviews/discussions representing concrete positive AND negative experiences, and (c) meaningful expert/developer context where helpful. Search different substantive paths when one yields only marketing or repetitions; if a platform blocks reading a page, switch to another genuinely independent accessible route rather than claiming it was opened.

The point is to discover mechanics, control/feel, game loop, progression through hours, late gameplay and difficulty, repetition/grind, real positives and negatives, mode/co-op boundaries, editions/DLC, duration/replayability, languages and technical issues with dates/platform qualifications, and opposing views. Do NOT stop after a surface-level genre summary or a single positive/negative item. Stop when new useful game-specific information stops appearing through reasonably available diverse routes.

**Content-access and edition accuracy (general rule).** For every game, determine what features, modes, campaigns, upgrades and options actually belong to the exact assigned product. Treat the conditions of access to each important element as a separate factual question: never infer entitlement to one element merely from the name, availability or description of another related item. When access conditions matter, resolve them from authoritative descriptions of the exact product, developer documentation or relevant release/update material when available; otherwise mark uncertainty rather than stating an unsupported restriction. Apply uniformly across the entire cohort without game-specific hints. This is normal substantive research, not a separate verification phase.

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

- Create only a **fresh separate branch** from current `main`, e.g. `sandbox/dossier-v3-cleanroom-six-game-r07-20261130-chat1`. Never reuse or read the old V3 PR branch.
- **For each game, immediately after its own actual external research and BEFORE researching the next**, create only `reviews/dossier_v3_cleanroom_r07_20261130/App_<appid>.json` for each completed game. Six distinct, readable game JSON objects plus six separate timing sidecars as defined in §1b. Don't precreate placeholders for unresearched games.
- Open one **draft PR** to `main` only after all six individual JSON records have been successfully committed, with these completed results. No merge.
- Create a short report `reviews/worker_reports/dossier-v3-cleanroom-six-game-research-07.md` including DONE/PARTIAL/BLOCKED_EXTERNAL, exact six identities/files, PR link, any material uncertainties, truthful account of whether external pages were actually opened, and the timing summary described in §1b. **No report that claims research from reviews if pages were not opened.** No fabricated timestamps or speed comparisons.
- If interrupted, preserve only already externally researched and completed items and report precise partial state. Do not fill missing entries by looking at earlier dossiers.
- Do not modify `CURRENT_TASK.md` or any other shared state: this fixed isolated sample must not expose unrelated historical reports or overwrite another worker's handoff.

**Forbidden:** product code, schemas, configs, workflow, automation, production, Deep, `data/cache`, `data/ai_inbox`, canonical Dossier storage, new scheduler/retry/queue, any previous research PR and other source PR merges, technical validators, second Assembly, independent QA, historical comparison before six records are frozen.

## 6. Finish

Show a compact factual completion summary with exact PR link, count of genuinely researched games and any BLOCKED/partial reasons. Stop. **Do not begin comparing with OLD or Lean; director/another chat may compare only after this PR has frozen the independent sample.** No extra approvals requested before beginning this explicitly authorized one-time sandbox run.

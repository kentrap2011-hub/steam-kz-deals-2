# WORKER_TASK_DOSSIER_V3_CLEANROOM_SIX_GAME_RESEARCH_08

Repository: `kentrap2011-hub/steam-kz-deals-2`  
Source of truth: `main`  
Task ID: `dossier-v3-cleanroom-six-game-research-08`  
Mode: ONE-TIME / independent clean-room external research / six exact games / sandbox-only create-only files  
Worker assignment: **НОВЫЙ ЧАТ — ЧАТ 1**  
Authorization: user request on 2026-11-30 to test an R08 efficiency variant of the established deep clean-room six-game research: preserve research method, quality and 18 fields, but minimize GitHub/timing/report handling. Six game results must still be committed separately and immediately. Sandbox only; worker begins after user launches the new chat.

## 1. Isolation — research MUST NOT see previous answers

**Allowed repository reads:** `CHAT_PROTOCOL.md`, `CHAT_CONTEXT.md`, THIS task, and only the minimal generic ownership contract if an actual architecture question arises. No repo-wide search. The task is completely self-contained.

**Forbidden BEFORE all six records are permanently frozen:** previous Dossier results of ANY version (OLD, Lean, V2, V3), pilots, summaries, comparison tables, reports, PRs/diffs, source audit/evidence records, caches, Deep analyses, `CURRENT_TASK.md`, `PROJECT_DECISIONS.md`, `PROJECT_ROUTES.md` beyond a strictly necessary generic route, **`docs/dossier_v3_research_prompt_proposal.md` and `docs/dossier_v3_spec_proposal.md`**. Those design documents contain examples, history or comparison findings about some of these same games. Never read any earlier research task or prior sample, including earlier versions of this same six-game pilot. The only task document allowed is THIS one.

**No inherited context as evidence:** do not consult previous conversation summaries, personalization/memory, prior conclusions about the six games or old reports. General model knowledge may guide *what to investigate*, but cannot substitute for fresh external reading or be presented as independently researched. Do not copy, merge, correct or paraphrase any other Dossier.

**If an allowed generic file links to forbidden content:** DO NOT follow it; reading the mandatory general START documents is not permission to inspect previous research. Work directly from this self-contained task. Do not use prior output to make a prefilled checklist of game-specific mechanics.

## 1a. Mandatory one-game execution cycle — unchanged research, minimal transport

**Research method and depth are FIXED: the full traditional sequential clean-room research cycle.** Do not reuse the altered search/drafting practices from any later experiment: research the current game fully from independent real external sources FIRST, synthesize all findings into one standalone 18-field record SECOND, persist that record immediately THIRD. No research speed quotas, field-length caps, mandatory source counts, reduced visits, batch cross-game searches, marketing paraphrase or summarization shortcut.

Create one fresh isolated branch from current `main` first, then execute for each fixed AppID (in order):

1. **Research the current game only.** Independently open its Steam product/edition and substantive positive/negative player opinions, plus diverse appropriate official, editorial, developer and patch context. Resolve DLC/entitlement ambiguity carefully. Do not search, browse, pre-read, collect sources or draft ANY later game.
2. **Finish all content.** Think through and compose all 18 complete fields based on this game's actual sources. Reconcile conflicting evidence and record important unknowns; no placeholders.
3. **Immediately commit exactly ONE game file** at `reviews/dossier_v3_cleanroom_r08_20261130/App_<appid>.json` using GitHub, obtaining a successful commit SHA. A local draft or future promise is not a commit. Do not bundle the six game files into one write.
4. Only after confirmed successful commit, tell the user `N/6 сохранено: App_<appid>.json` and begin researching the next game. If write fails, STOP with accurate partial results.

The six game-result commits must be in the given AppID order, and no research of game N+1 may precede the successful commit of game N. **Unlike a timing-heavy pilot, do not create per-game timing sidecar files or commit any measurement file between games.** Keep real time checkpoint values in the current conversation/tool results and aggregate them in ONE timing file after all six games (§1b).

If interrupted, preserve every game already committed, and if feasible write the single aggregated timing file for completed entries only, accurately marking the partial run. Do not create recovery schedulers, placeholders, extra research log files or second passes.

## 1b. Fair, lightweight timing — seven real per-game markers, one consolidated file

**Primary metric: true full-run wall clock** from `RUN_START` to `RUN_END`; secondary metric: each full game `GAME_START` through `GITHUB_WRITE_END`. Preserve the same **seven stage definitions** and one-second-or-better clock resolution as earlier timing studies. IMPORTANT: the model doing work and the latency while constructing a long tool-call payload must be included in the applicable time span; do not make a phase artificially short by clocking "ready" before the content is actually prepared.

- At task-read completion and before sandbox branch creation, record `RUN_START`.
- At the real start of each game's external work, record `GAME_START`.
- After confirming the exact target and edition, record `IDENTITY_DONE`.
- After opening and studying genuine substantive positive and negative player experiences, record `PLAYER_REVIEWS_DONE`.
- After all required current-game external research, record `RESEARCH_DONE`. If research resumes later, explicitly represent and account for that interval. Never pretend that resumed source study occurred before an earlier marker.
- After actually composing, synthesizing and reviewing the full 18-field *GitHub-ready JSON payload*, record `JSON_READY`.
- Around the genuine awaited GitHub save, record `GITHUB_WRITE_START` and `GITHUB_WRITE_END` using a real clock in the SAME Code Mode `functions.exec` call as the `tools.mcp__GitHub__create_file` invocation, and return the actual commit SHA.

**Source of timestamps:** call the real JavaScript clock `new Date().toISOString()` using `functions.exec`; do not infer timestamps from assistant prose, GitHub commit timestamps, tool ordering, elapsed response feels, or fabricated guesses. One small clock action at each meaningful research boundary is sufficient; do not timestamp pages, queries or individual fields. Use ISO 8601 UTC strings and compute durations from them, not from subjective estimates.

**Single-pass create/save pattern (mandatory efficiency variable).** After research is finished and `RESEARCH_DONE` timestamped, prepare the complete 18-field Russian content straight in the final JavaScript `record` object provided as the argument of ONE `functions.exec` tool call. In that SAME call, do:

```js
// record is the actual complete, independently researched 18-field object literal;
// do not copy this example as game content.
const payload = JSON.stringify(record, null, 2);
const jsonReady = new Date().toISOString();  // AFTER payload is really formed
const writeStart = new Date().toISOString();
const saved = await tools.mcp__GitHub__create_file({
  repository_full_name: "kentrap2011-hub/steam-kz-deals-2",
  branch: "sandbox/dossier-v3-cleanroom-six-game-r08-20261130-chat1",
  path: "reviews/dossier_v3_cleanroom_r08_20261130/App_<appid>.json",
  content: payload,
  message: "research(r08): complete independent Dossier App_<appid>"
});
const writeEnd = new Date().toISOString();
text({appid:"<appid>",jsonReady,writeStart,writeEnd,commit_sha:saved.result.commit_sha});
```

All **long-form content drafting and preparing the actual final tool-call payload** occurs after `RESEARCH_DONE` and before `JSON_READY` (which is captured INSIDE the actual saving tool call), preventing false "JSON ready" milestones before a further 30-second tool-payload preparation. You may first develop source understanding and field coverage mentally as usual, but do not switch to incremental per-source field writing as a research optimization. Do not insert intermediate GitHub uploads, second serializations, scratch files, separate local JSON artifacts, extra validators, or optional writing refinements after `JSON_READY`. Verify accuracy/coverage substantively before declaring it ready. The single call must actually carry the final complete JSON for that game. The two write timestamps bracket only the actual awaited GitHub API call. If successful, continue to next game.

**One clock file after six game commits:** `reviews/dossier_v3_cleanroom_r08_20261130/timings_all_games.json`. Include `clock_source`, `RUN_START`, per-game AppID/title, all seven raw timestamp strings, their exact GitHub JSON commit SHAs, and enough information to calculate true elapsed stages. Copy real times unchanged from actual tool results. The ledger may be committed only after all six game JSON files are independently persisted. Record `RUN_RESEARCH_END` immediately after the single timing file has successfully saved; this boundary covers setup, six game researches/writes, and all timing-file persistence. On partial failure include the true available subset, if possible, with no fabricated missing times.

**Reporting overhead:** after `RUN_RESEARCH_END`, create ONE concise final worker report at `reviews/worker_reports/dossier-v3-cleanroom-six-game-research-08.md` and ONE draft PR to `main`. Report completion/partial status, sources genuinely read, caveats, references to six game records and consolidated timing file, one table with the seven checkpoint-derived stage durations per game, sum of per-game durations, `RUN_START`, `RUN_RESEARCH_END`, non-game service overhead, and that direct payload preparation is included in `RESEARCH_DONE→JSON_READY`. No second audit, QA, comparison or verbose reporting.

**Final clock:** AFTER the final report commit AND draft PR creation, record `RUN_END` using actual Code Mode JavaScript Date, then post ONE brief PR comment with exact `RUN_START`, `RUN_RESEARCH_END`, `RUN_END`, full elapsed run seconds and reporting/PR overhead. The comment-post latency itself is explicitly excluded, as in prior measurements. Do not retrospectively make up `RUN_END`. No additional PR comments are necessary.

**Measurement integrity:** Times are wall-clock including model drafting and API/network latency, not direct CPU/mental compute duration. Source review and analytical thinking may overlap. If actual stage order differs from the intended phase sequence, label it truthfully rather than misleadingly. A timing implementation failure must not cause quality shortcuts or retroactively invented timestamps: flag `TIMING_PARTIAL`. No per-game timing GitHub commits, timestamps within the 18-field records, extra logging/telemetry, source-count quotas, deadline, or separate experimental code.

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

## 5. Output / GitHub transport — minimal isolated files

- Create only a **fresh separate branch** from current `main`, exactly `sandbox/dossier-v3-cleanroom-six-game-r08-20261130-chat1`. Never reuse/read any previous V3 PR branch.
- Commit **one completed game JSON at a time** at `reviews/dossier_v3_cleanroom_r08_20261130/App_<appid>.json`, with exactly 18 filled fields and a successful commit acknowledgement *before investigating the next game*.
- After all six are saved, commit exactly ONE aggregate timing JSON `reviews/dossier_v3_cleanroom_r08_20261130/timings_all_games.json`, with clock events from §1b. No timing sidecars or intermediate scratch files.
- Create one concise worker report `reviews/worker_reports/dossier-v3-cleanroom-six-game-research-08.md` and one draft PR to `main`. Record the overall `RUN_END` in one final PR comment once the PR and report really exist. Do not merge.
- If interrupted, preserve only actually researched and GitHub-committed items; truthfully describe PARTIAL or BLOCKED_EXTERNAL and available clock data. Do not reconstruct missing research from earlier dossiers.
- Do not modify `CURRENT_TASK.md`, `DIRECTOR_TASK_BOARD.md`, registry or any other shared state. This is a fixed sandbox research experiment, not a workflow activation.

**Forbidden:** product code, schemas, configs, workflow, automation, production, Deep, `data/cache`, `data/ai_inbox`, canonical Dossier storage, new scheduler/retry/queue, any previous research PR and other source PR merges, technical validators, second Assembly, independent QA, historical comparison before six records are frozen.

## 6. Finish

Show a compact factual completion summary with exact PR link, count of genuinely researched games and any BLOCKED/partial reasons. Stop. **Do not begin comparing with OLD or Lean; director/another chat may compare only after this PR has frozen the independent sample.** No extra approvals requested before beginning this explicitly authorized one-time sandbox run.

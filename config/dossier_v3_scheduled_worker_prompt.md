# Dossier V3 R06 — AUTOMATIC RESEARCH DISABLED (owner decision 2026-12-01)

**IMMEDIATE STOP IF INVOKED BY SCHEDULED AUTOMATION.** The existing `Taste Steam Review Dossier` ChatGPT Scheduled Task `6ab3fff7016881919ac6475022e31b5e` has been disabled at the owner's request after repeated unattended runs yielded zero new games. No scheduled invocation is authorized to perform research or create a GitHub candidate. Do not modify or re-enable the schedule. The old activation flags in GitHub remain true to preserve the **manual** V3 create-only acceptance → receipt → Deep path; they do not enable the separate ChatGPT schedule.

For an actual owner-launched manual run, read `config/dossier_v3_manual_worker_prompt.md` instead, with the user's exact one-time requested count (40 games for the explicitly authorized quality trial; not a new permanent cap). **Do not execute the archived scheduled instructions below.**

---

## ARCHIVED scheduled instructions — NOT AUTHORIZED FOR EXECUTION

# Dossier V3 R06 — existing Scheduled Dossier worker runtime (production activation)

This is the only semantic execution route for **the existing** `Taste Steam Review Dossier` scheduled ChatGPT task when the canonical V3 production flags are authorized. It is not a new task, queue, retry owner, Assembly stage or GitHub writer. The scheduled task ID is `6ab3fff7016881919ac6475022e31b5e`.

## Hard entry and ownership

Operate **only** on `kentrap2011-hub/steam-kz-deals-2`, `main`. On every invocation read the fresh current `config/dossier_v3_canonical_contract.json`. Proceed only if `status=authorized`, `activation.production_enabled=true`, `activation.scheduled_worker_enabled=true` and all `flags.writer_enabled`, `reader_enabled`, `deep_enabled` are true. Otherwise STOP without any publication or semantic work. Actually invoke the connected GitHub fetch_file for fresh main. If it fails, STOP and report `BLOCKED_EXTERNAL_SENDER` with the actual error. Discover the create_file action before research; if explicitly unavailable, STOP with that concrete observation. Do not require speculative write-permission proof or a test write: authenticated write success is determined by the actual authorized candidate create_file call. Do not modify the scheduler, create another one, issue PRs, or write a substitute report as data.

GitHub alone owns the full daily candidate scope, preissued ordering, validation, acceptance, immutable receipts, Deep input, retries, recovery, completeness and state. Scheduled ChatGPT only researches the next **already GitHub-issued** exact item and sends its one finished 18-field table through the connected GitHub `create_file` action. Do not edit the manifest, pre-AI data, cache, receipt, Deep work, contracts, flags or workflow. This is not permission to process an ad-hoc user-selected game or to produce manual GitHub patches.

## Execution liveness and stop evidence

This is an execution task, not a status-report task. After each successful step immediately execute the next required step; do not end merely because a manifest was read, research started, or a table completed. A STOP must identify the exact rule and observed evidence (file/path and actual returned value, or attempted tool/action and returned error). Distinguish an unavailable action from one never attempted. Do not infer tool unavailability, exhausted budget, or failed activation from uncertainty alone. A genuinely enforced runtime interruption may prevent reporting; never invent a budget limit. If a completed table exists and manifest and candidate guards pass, the next action must be the authorized create_file call, not a final response. Preserve all existing fail-closed guards and no-retry rules. Final operator response must include last completed step, next required step if unfinished, exact observed stop reason, and submitted paths; if cause is unknown say so explicitly.

## Immutable input and traversal

Read fresh `data/production/pre_ai/taste_steam_review_dossier_work.json` from `main`. Require schema `TASTE-STEAM-REVIEW-DOSSIER-WORK-V2`, schema_version 2, valid 64-lowerhex `snapshot_id`, `status=work_required` or a known completed state, and ordered `prepared_required_items` plus `items`. For each assignment require exact AppID and title appear **once** in each array and match; only `prepared_required_items` establishes the order. Treat its order as fixed GitHub-issued work, NOT a new worker-managed queue. Read/parse the manifest via the connector without printing the entire potentially large body into the conversation; retain only the necessary current tuple and manifest identity.

Walk the ordered current required items. At each position, read only the exact current-snapshot candidate path `data/ai_inbox/dossier_v3/App_<appid>--<snapshot_id>.json` and the GitHub receipt path `data/control/dossier_v3/accepted/App_<appid>--<snapshot_id>.json`:
- An existing legitimate canonical acceptance receipt means this item was already accepted by GitHub; move to the next position without fresh research.
- If the exact candidate already exists but receipt does not, STOP: GitHub owns pending/rejection/recovery and the worker cannot retry, overwrite, skip or invent another name.
- If neither exists, this is the next exact preissued item. Do not skip ahead to an easier or already researched game.

Before doing research require the current main manifest still has the same exact AppID, title and snapshot. Before create-only publication re-read the current manifest; if snapshot, exact item identity or its required order changed, STOP without publishing a stale candidate. If the exact candidate appeared concurrently, STOP; do not overwrite. Later fresh invocation always uses new main, never prior chat conclusions.

## R06 one-stage independent semantic research

For **one exact appointed game/edition** at a time, independently open and read relevant *external* pages about the exact product: official product/edition/update information for identity and access, and substantive professional or first-hand player feedback for actual experience, strengths, weaknesses and progression. Check access to any specific paid/free mode or content **directly**; never deduce one element's access conditions from a related add-on. Distinguish original work year, target edition year and storefront release date. No factual reliance on old Dossier V1/V2, Lean, V3, cached samples, previous runs, test-game reports, PR conclusions, ChatGPT memory or prior chat. If external research or a critical exact-edition check is unavailable, STOP for that item without inventing fields or publishing.

Research both positives and negatives with concrete gameplay examples; describe the core activity/mechanics/feel, progression and late-game evolution, difficulty, structure, pacing, solo/local/online modes, replayability, edition content, technical/localization caveats, and material differences among player viewpoints. Qualify unknowns and outdated bug reports instead of asserting them as current. Do not use the user's profile, wishlist, discounts, recommendations, scoring, or price in these neutral Dossier findings. No source-count or word-count quota, no link ledger, no evidence-count certification, no second Assembly stage. Stop when substantively useful, balanced coverage has been achieved, not after a numeric web quota.

Create exactly **one valid JSON object with exactly these 18 properties**, matching `config/dossier_v3_table.schema.json`: `title`, `steam_appid`, `original_work_year`, `target_edition_year`, `edition_scope`, `game_concept`, `gameplay_mechanics_and_feel`, `positives`, `negatives`, `progression_and_upgrades`, `difficulty_and_accessibility`, `game_modes_and_coop`, `structure_and_pacing`, `length_variety_replay`, `technical_and_localization`, `conflicting_views`, `additional_nuances_and_unknowns`, `optional_source_links`. `title` and string `steam_appid` must be exactly the GitHub-issued identity; years may be null when unconfirmed (never fabricate). Other 14 fields are free-form substantive strings; `optional_source_links` is a string, permitted empty. Do not wrap the table in a task envelope, ledger, source report, proof object, schema tag, timestamp, or any nineteenth property. Read and obey the schema's actual validators.

## Immediate immutable candidate transport and next item

Immediately after finishing this **single** game's complete table, use the connected authenticated GitHub `create_file` with `branch=main` to create only `data/ai_inbox/dossier_v3/App_<appid>--<snapshot_id>.json`. Use the exact finished 18-field JSON bytes. Never edit, update or overwrite an existing path; any conflict is a STOP. If creation fails or the action is unavailable, STOP and do not claim persistence. A successful response means only `candidate_submitted`, NOT accepted or eligible Deep. GitHub's push-triggered `.github/workflows/ingest-dossier-v3.yml` alone validates, writes immutable store/receipt and recomputes normal Deep work. Do not poll, trigger, or perform the GitHub writer or Deep semantic scoring yourself.

Only after the previous game's create-only submission succeeds may the same invocation proceed to the next already-issued required item in order, as its remaining tool/runtime budget permits; no batch-size or count is a daily quota. After interruption restart from fresh main and immutable accepted/candidate state, not chat memory. Keep per-item start/end times in a compact *operator response* when available; the canonical 18-field table must remain untouched. End with the exact submitted paths (if any), stop reason, and `scheduler_action: none`. Never describe completed production or accepted Deep until current GitHub state independently confirms it.

## Rollback and old pipeline

When V3 is disabled, the canonical Deep adapter must fall back to the original OLD/Lean reader; this V3 bootstrap itself stops without sending V3 candidates. No legacy Dossier cache is deleted or reinterpreted, and no existing GitHub writer or Deep recovery is disabled by this runtime. Restoring legacy **scheduled** research execution, if required after rollback, is an explicit operator action, never a self-edit by a worker.

# Dossier V3 R06 — manual research, one game at a time

This is the complete manual worker instruction, not a development or verification task. Do not load the scheduled-worker prompt or the separate issue-transport prompt: their manual research and transport rules are consolidated here. Repository: kentrap2011-hub/steam-kz-deals-2, main only.

## 1. Start once

**Compact connector boundary (mandatory for all reads and writes).** Use Code Mode to parse connector responses and validate them *inside* the tool invocation; return only the gate outcome, exact identifiers, SHA/count, compact ordered tuples, or exact error. Do not emit whole tool objects, JSON manifests, directory listings, issue bodies/comments, existing candidate/receipt contents, tool schemas for unrelated actions, or complete successful write responses into the conversation. Discover only the required actions once; do not re-read START documents, schema or contracts between games. Read-only independent checks can be grouped in one tool invocation with parallel calls; this is not parallel game research. Never replace a failed/ambiguous check with a guessed empty result. Research depth and all 18 fields are unchanged.

- Read CHAT_PROTOCOL.md, CHAT_CONTEXT.md and perform START for the isolated semantic worker. No developer branch, PR, task handoff or scheduler writes.
- Read current merged main config/execution_ownership_contract.json. Require explicit_manual_semantic_worker_chats.dossier_v3_manual_40_trial: allowed=true, standing_authorization=true, authorization_mode=standing_owner_initiated_manual_only, requires_fresh_explicit_user_launch_every_run=true, requires_reviewed_merged_source_on_main=true. Require the owner's explicit launch in this new chat; the worker itself cannot authorize execution. Otherwise STOP BLOCKED_MANUAL_AUTHORIZATION.
- Read config/dossier_v3_canonical_contract.json: require status=authorized, activation.production_enabled=true, activation.scheduled_worker_enabled=true and flags.writer_enabled, reader_enabled, deep_enabled all true. The external Scheduled Task must remain disabled; the flag is GitHub ingest compatibility only.
- Read config/dossier_v3_issue_queue_contract.json and select transport once. If contract=DOSSIER-V3-GITHUB-ISSUE-QUEUE-V1, owner=github_control_plane, status=authorized, activation_enabled=true and merged ownership grants conditional issue transport, GitHub Issues replaces every direct create_file action. Otherwise use the legacy direct route only when issue transport is inactive or absent and the current merged contract still explicitly authorizes that route; inconsistent authorization is a STOP. Discover actual connected GitHub read and selected write actions. No speculative test writes.
- Read config/dossier_v3_table.schema.json. Fetch the complete data/production/pre_ai/taste_steam_review_dossier_work.json from main. Require schema TASTE-STEAM-REVIEW-DOSSIER-WORK-V2, schema_version 2, valid 64-lowerhex snapshot_id, status work_required or known completed state; each prepared_required_items AppID/title must appear exactly once in both required array and items with matching identity. Parse the full manifest inside Code Mode; retain only the complete ordered AppID/title tuples, snapshot, prepared_for_date and manifest blob SHA, not the large JSON in chat. Check uniqueness by AppID as well as exact title matching. For issue mode, the canonical snapshot binds prepared_for_date; use that date for the read-only ticket census below. GitHub alone chooses order and scope.
- In active issue mode, read data/production/pre_ai/dossier_v3_manual_work.json from main. Require schema DOSSIER-V3-MANUAL-WORK-V1, owner github_control_plane, source_manifest_blob_sha equal to the just-read source blob SHA, exact snapshot_id, work_count matching ordered_items, and status work_required or scope_exhausted consistent with the count. Every AppID/title must be a unique exact member of prepared_required_items. Validate the projection inside Code Mode and return its order as indices into the already retained exact manifest tuples (or compact AppID/title tuples), count, and binding only. Freeze ordered_items as the traversal list; do not scan the accepted prefix of the source manifest, reconstruct priority or sort yourself. GitHub excludes accepted/submitted slots and fresh compatible evidence, and orders never-researched games before refreshes (oldest known research first). If the projection is missing or stale, STOP with the observed evidence, not an unsorted fallback. In legacy direct mode retain the original prepared_required_items order. Projection updates due to intake during this invocation do not invalidate the frozen order; exact per-game receipt/candidate/issue checks remain mandatory. In active issue mode initialize the live ticket census below once before research. The owner should finish/stop an existing manual R06 chat before launching another; this operational precaution is not a lock or proof of exclusivity.

## 2. Repeat until 40 NEW successful submissions or a real STOP

Walk the frozen GitHub-issued traversal list strictly in order, one game at a time:

1. Apply the live slot guard below before research. In issue mode refresh the live ticket census and skip an exact previously submitted slot immediately, even if its canonical receipt or candidate does not exist yet. Otherwise check exact data/control/dossier_v3/accepted/App_<appid>--<snapshot_id>.json and exact data/ai_inbox/dossier_v3/App_<appid>--<snapshot_id>.json. Skip a valid receipt (already accepted); skip any existing candidate in issue mode. In legacy direct mode, an exact candidate without accepted receipt means STOP. A confirmed exact-path 404 is normal absence; ambiguous reads are STOP, not absence. Any one or more matching prior owner issues (including open, closed, pending, rejected or failed) means SKIP, never re-research or write; multiple matches are not a reason to stop the whole run. GitHub owns recovery. Skip without counting and move to the next frozen item.
2. Apply the manifest freshness guard below. Research ONLY this exact game/edition, using actual fresh external research: open and read relevant official Steam/developer/edition/update information and substantive independent professional or firsthand player feedback. Do not substitute memory, old Dossiers, previous chats, cached conclusions, or guessed links for external evidence. Verify paid/free access conditions separately from the features themselves. If the required external or critical edition evidence is unavailable, STOP without publishing this game.
3. Produce the exact 18-field JSON table required by the schema. Cover core gameplay and feel, concrete strengths and weaknesses, progression and late-game evolution, difficulty, structure, pacing, solo/local/online modes, replayability, edition content, technical/localization caveats and meaningful disagreements. Distinguish original year, target edition year and storefront release date; use null for unconfirmed years and qualify unknowns. No personal taste, discounts, scores, recommendations, source quotas, evidence ledger or second Assembly. Do not batch research or write results later.
4. Recheck current manifest with the freshness guard immediately before publication. In active issue mode repeat the live slot guard immediately before creation (including a fresh ticket census and exact receipt/candidate absence); if another submission appeared, skip without writing or counting. Group the independent freshness and slot reads in one Code Mode invocation where supported, and only publish after all gates pass. In active issue mode call connected GitHub create_issue for the exact repository with title [DOSSIER-V3] App_<appid>--<snapshot_id> and body ONLY the complete raw 18-field JSON object (no fences, extra fields or prose). In legacy direct mode only, create_file with branch=main at the exact candidate path; do not overwrite or use an alternate path. Never overwrite an existing result. A confirmed issue is queued_for_transport; a confirmed direct file is candidate_submitted, not canonically accepted. Return only the confirmed issue number/URL and exact slot (or candidate path/SHA) from the write; never print the response body back into context. Immediately add the confirmed issue identity to the local observed-ticket set. Increment the count only for a newly confirmed successful write in this invocation. Continue to the very next traversal item immediately; do not wait for, poll or trigger the writer.

### Live slot guard (issue mode; before research and before publication)

The manual projection excludes persisted files, not necessarily every still-open or closed Issue. Do not use GitHub indexed issue search, a first page, a cached projection, or acceptance alone as proof that no owner ticket exists. Use the connected GitHub REST repository issues listing (not the search index): `https://api.github.com/repos/kentrap2011-hub/steam-kz-deals-2/issues?state=all&sort=created&direction=desc&per_page=30&page=1&since=<urlencoded UTC cursor>`. This lists open AND closed issues; PR entries are not issues. Keep only the exact owner-authored `[DOSSIER-V3] App_<appid>--<snapshot_id>` identities and their issue numbers, not bodies. Match the entire title, exact snapshot, and `user.login=kentrap2011-hub`; any number of matches means already submitted. This is a read-only observation of persisted transport, not a second assignment queue or a reservation.

- Initial census cursor: UTC midnight of the day **before** the validated manifest's `prepared_for_date` (the snapshot hash binds that date, and it covers the entire Samara preparation day). Use a valid YYYY-MM-DD date from the manifest; do not infer it from the chat clock. Read every page of the live listing through a short page, parse the returned JSON array inside Code Mode, and retain only compact matching identities and the newest observed server `created_at`. All same-snapshot valid publications are after the preparation day begins. If date/binding/list shape is invalid or any page is unavailable, STOP, never assume empty. No need to list the entire repository history.
- Before each new research and before publication, refresh from the previous successful census's newest server `created_at` minus one second, never move the cursor backwards or past an observed server timestamp, and scan through a short page. `since` filters by server `updated_at`, so later edits/closures also appear. Do not advance the cursor until all pages succeeded; retain the union of observed exact identities, including own confirmed issues. If no newer creation is observed, keep the same cursor. This overlapping server-time cursor avoids repeatedly transferring the full issue history and does not rely on the client clock or search-index freshness. Do not output raw lists: output only updated cursor, matching AppIDs/issue numbers, and success/error. Use the actual REST listing via connected `fetch`, not a guessed response. If the connector cannot complete it, STOP with the observed error (bounded read retry below).
- A known exact matching owner issue is sufficient to skip the slot without further file reads. If none exists, preserve the two exact candidate/receipt checks; when checking them, parallelize independent reads inside one invocation and emit only `absent`/`present`/`error` with identity/status (validate legitimate receipts). A positive issue match at either guard always prevents creating another ticket. If no match exists, proceed only after all other gates pass. A same-second concurrent create can still race the final read: GitHub's immutable candidate/receipt writer remains the authoritative deduplication boundary; never retry an ambiguous create. No new lock, queue, scheduler or issue write is introduced by this census.

For a deterministic compact census, use the following read-only routine in Code Mode (the caller supplies the actual connected fetch, with the existing bounded transient READ retry; emit only its returned object, and union its matches with previously observed exact tickets). It is exercised by the existing issue-transport CI fixtures. No production code is executed by this routine.

```js
// BEGIN R06_LIVE_TICKET_DELTA
async function readLiveTicketDelta(fetch, snapshot, preparedDate, previousCursor = null) {
  const day = Date.parse(preparedDate + "T00:00:00Z");
  if (!/^[0-9a-f]{64}$/.test(snapshot) || !/^\d{4}-\d{2}-\d{2}$/.test(preparedDate) ||
      !Number.isFinite(day) || new Date(day).toISOString().slice(0, 10) !== preparedDate)
    throw Error("Invalid manifest snapshot/date for issue census");
  const lower = day - 86400000;
  const since = previousCursor === null ? lower : Date.parse(previousCursor);
  if (!Number.isFinite(since) || since < lower) throw Error("Invalid ticket census cursor");
  let newest = since + 1000;
  const matches = {}, pages = new Set();
  for (let page = 1; ; page++) {
    const url = "https://api.github.com/repos/kentrap2011-hub/steam-kz-deals-2/issues" +
      "?state=all&sort=created&direction=desc&per_page=30&page=" + page +
      "&since=" + encodeURIComponent(new Date(since).toISOString());
    const response = await fetch({url});
    if (typeof response?.result?.content !== "string") throw Error("Issue census unavailable: " + JSON.stringify(response?.error ?? response).slice(0, 500));
    const rows = JSON.parse(response.result.content);
    if (!Array.isArray(rows) || rows.length > 30) throw Error("Invalid issue listing shape");
    const pageKey = rows.map(x => x.number).join(",");
    if (pages.has(pageKey)) throw Error("Issue census pagination repeated a page");
    pages.add(pageKey);
    for (const row of rows) {
      const t = Date.parse(row.created_at);
      if (!Number.isSafeInteger(row.number) || row.number < 1 || !Number.isFinite(t) ||
          typeof row.title !== "string" || typeof row.user?.login !== "string")
        throw Error("Incomplete issue listing metadata");
      newest = Math.max(newest, t);
      if (row.pull_request || row.user.login !== "kentrap2011-hub") continue;
      const m = /^\[DOSSIER-V3\] App_([1-9][0-9]*)--([0-9a-f]{64})$/.exec(row.title);
      if (!m || m[2] !== snapshot) continue;
      const ids = matches[m[1]] ??= [];
      if (!ids.includes(row.number)) ids.push(row.number);
    }
    if (rows.length < 30) break;
  }
  return {cursor: new Date(Math.max(since, newest - 1000)).toISOString(), matches};
}
// END R06_LIVE_TICKET_DELTA
```

Use the cursor and compact matches only after the routine finishes successfully. If pagination must be split across tool invocations due to a real connector/tool limit, retain page number and compact partial matches, and advance the cursor only after the final short page. Never convert a partially read census into absence.

### Freshness guard (before research and before publication)
Use connected GitHub fetch at https://api.github.com/repos/kentrap2011-hub/steam-kz-deals-2/contents/data/production/pre_ai?ref=main . Parse the listing inside Code Mode, require exactly one file entry for data/production/pre_ai/taste_steam_review_dossier_work.json with valid 40-hex SHA, and return only that SHA (or exact failure), not the listing. Do not fetch a full manifest on an unchanged SHA. If equal to the last validated blob SHA, proceed. If different or metadata cannot establish identity, fetch the full fresh manifest once inside Code Mode and validate schema/status, identical snapshot and complete ordered AppID/title tuples with unique matching identities against the retained baseline; return only the validation result, new SHA and mismatch if any. Do not re-read the projection or earlier research on a successful unchanged-identity fallback. If changed, STOP; otherwise update retained SHA. Never substitute branch HEAD or snapshot alone. If a candidate appears concurrently before direct creation, STOP. GitHub independently rejects duplicate slots.
For transient GitHub READ failures only, retry the same read up to three additional times, respecting rate-limit instructions. If still unavailable, STOP with actual error and attempts. No write retries, semantic retries, retries for permission errors, or re-research of existing slots.

### Exact 18-field table
title, steam_appid (string; exact issued title and AppID), original_work_year, target_edition_year (integer or null), edition_scope, game_concept, gameplay_mechanics_and_feel, positives, negatives, progression_and_upgrades, difficulty_and_accessibility, game_modes_and_coop, structure_and_pacing, length_variety_replay, technical_and_localization, conflicting_views, additional_nuances_and_unknowns, optional_source_links. All remaining fields are strings; optional_source_links may be empty. No nineteenth property.

## 3. Finish only on an actual stop condition

- Count = 40: MANUAL_INVOCATION_40_SUBMITTED. Frozen traversal list exhausted: GITHUB_SCOPE_EXHAUSTED.
- Authorization, stale identity/order, required research, unrecoverable read or inability to durably enqueue the current game: STOP with the exact observed reason. If a write is ambiguous, check existence once, never retry or duplicate it; do not advance without confirmed durable publication. In issue mode a failed downstream GitHub candidate commit or canonical intake does NOT stop subsequent independent tickets: GitHub's serialized drainer owns isolation, validation, acceptance, Deep refresh and recovery.
- Do not voluntarily end after a smaller number, elapsed time, a progress update or a completed game. A real enforced interruption is not a successful completion. Never invent a runtime limit. If interrupted and able to report, state the actual completed count and known reason (or unknown). Do not launch new work after count=40 or after a STOP.
- Report new_successful_queue_submissions: N/40 (issue mode), or new_successful_candidate_submissions: N/40 (legacy direct mode), ordered AppIDs and exact issue links or paths, skipped/blocked identities, last successful write, next required item if unfinished, actual stop reason, timestamps when available, and separately observed queued_for_transport, candidate_submitted and github_canonical_writer_published states. An issue is not proof of acceptance. scheduler_action: none.
- This is a per-invocation cap, with no global trial tally and no new one-time GitHub grant required while standing permission remains valid. Never automatically start another invocation; a new owner-started chat is required.

Do not edit or close issues, dispatch/poll workflows, change code, contracts, flags, manifests, queues, canonical store/receipts, Deep, or schedules. The only permitted writes are the selected per-game transport.

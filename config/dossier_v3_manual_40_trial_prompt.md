# Dossier V3 R06 — manual research, one game at a time

Repository: kentrap2011-hub/steam-kz-deals-2, main only. This is the complete manual launcher. One active owner-launched R06 chat at a time; no developer writes, scheduler, polling or new automatic invocation.

## Start once

Read CHAT_PROTOCOL.md, CHAT_CONTEXT.md, then current main:
- config/execution_ownership_contract.json: explicit_manual_semantic_worker_chats.dossier_v3_manual_40_trial must grant allowed=true, standing_authorization=true, authorization_mode=standing_owner_initiated_manual_only, requires_fresh_explicit_user_launch_every_run=true and requires_reviewed_merged_source_on_main=true. Require this explicit owner launch in a new chat; worker itself cannot authorize execution. Otherwise BLOCKED_MANUAL_AUTHORIZATION.
- config/dossier_v3_canonical_contract.json: status=authorized; activation.production_enabled and scheduled_worker_enabled true; flags writer_enabled, reader_enabled, deep_enabled true. External Scheduled Task must remain disabled (scheduled_worker_enabled is ingest compatibility).
- config/dossier_v3_issue_queue_contract.json: contract=DOSSIER-V3-GITHUB-ISSUE-QUEUE-V1, owner=github_control_plane, status=authorized, activation_enabled=true and merged conditional ownership authorization. GitHub Issues replaces every direct create_file action. Only if inactive/absent and explicitly still authorized use the legacy direct route below. Inconsistency means STOP.
- config/dossier_v3_table.schema.json. Discover only needed connected read/write actions; no test writes. Parse connector responses inside Code Mode and emit compact gate outcomes, SHA, IDs, tuples and errors only (never whole response bodies or old Dossiers).

Pin current main commit once from the connected GET /repos/kentrap2011-hub/steam-kz-deals-2/branches/main. At that commit read data/production/pre_ai/taste_steam_review_dossier_work.json once. Require schema TASTE-STEAM-REVIEW-DOSSIER-WORK-V2, schema_version 2, valid snapshot_id (64 lowercase hex), valid prepared_for_date (YYYY-MM-DD), status work_required or complete, and unique AppID/title identities in items and prepared_required_items with exact matching membership. Retain its complete ordered AppID/title tuples, snapshot and source blob SHA.

In issue mode read data/production/pre_ai/dossier_v3_manual_work.json at the same pin. Require schema DOSSIER-V3-MANUAL-WORK-V1, owner github_control_plane, source_manifest_blob_sha matching the source, same snapshot, unique ordered_items which are exact members of prepared_required_items, work_count matching count, and consistent work_required/scope_exhausted status. Freeze this order; never independently sort or select work. Read exact existing receipt/candidate slot names once at that pin with readR06ExactSlots below; any occupied exact slot is blocked from research, not proof of acceptance. Read all owner tickets for the snapshot once with readLiveTicketDelta; retain compact set and cursor. The GitHub view already excludes fresh compatible dossiers across snapshots and legacy, and orders new games before refreshes. The live ticket set also includes pending/rejected/closed tickets not yet represented by files. No old result bodies enter research.

## Per-game loop (issue mode)

Follow frozen ordered_items until 40 NEW confirmed issues or actual STOP. Skip any initially occupied slot or observed exact ticket without counting (including already accepted, pending and rejected); never re-research. Only the next remaining game:

1. **One pre-research gate.** In one Code Mode invocation group the live manifest freshness read and live ticket delta; union the returned ticket IDs. If a new ticket exists for the current AppID, skip. Verify current manifest identity with the SHA guard below. Read the current manual projection only when its blob SHA changes, validate binding and exact membership as at start; use it only to exclude work no longer eligible, not to change frozen order. If current AppID is no longer eligible skip. The two exact file directories were checked once at the pin; in active issue-only transport every new exact-slot candidate is created by GitHub from an owner issue, and receipts follow candidates. Thus the live ticket guard covers newly occupied slots. Do not fetch each exact receipt/candidate again, before or after research.
2. **Research the one game fully.** Perform fresh external research of the exact product/edition: open and read relevant official Steam/developer/edition/update information and substantive independent professional or firsthand player feedback. Verify access/payment conditions separately from the features themselves. Cover concrete gameplay and feel, strengths/weaknesses, progression and late-game evolution, difficulty/accessibility, structure/pacing, solo/local/online modes, replayability, edition content, technical/localization caveats and meaningful disagreements. Distinguish original work year, target edition year and storefront release date; seek both required years from sources, never invent a year. Unknown years may remain null in research but the production writer requires both resolved for canonical Deep eligibility: a null-year issue preserves the research and may be rejected; never present it as accepted. No personal taste, price/discount, scores, recommendations, evidence ledger, quotas, old Dossiers, previous chats, model-memory conclusions or second Assembly. A login wall or inaccessible Steam page is not by itself a STOP: use materially distinct permitted public sources for the exact edition (developer/publisher information and independent feedback). If critical evidence for this game remains unavailable, and the merged ownership contract grants per_item_external_block, record BLOCKED_EXTERNAL (AppID, title, observed blocker and missing evidence) for the final report, do not publish or count it, and continue the next frozen item. No retry of that item in this invocation. Do not fabricate evidence or circumvent access restrictions. A confirmed systemic inability to conduct external research is a STOP, not a series of skipped games.
3. **Publish immediately.** In one Code Mode invocation refresh the live ticket delta immediately before create_issue; if any exact matching owner ticket appeared, skip without writing or counting. Otherwise create exactly one Issue in the repository: title [DOSSIER-V3] App_<appid>--<snapshot_id>, body ONLY the complete raw 18-field JSON object (no fences, extra fields or prose). Return issue number/URL and identity only. Add it to the observed set and count once, then start the next game. Do not reread the manifest, candidate or receipt before publication in issue mode: GitHub's existing serialized drainer rechecks exact authority and slot on the actual candidate commit, and canonical intake revalidates provenance, identity and duplicate protection. If the manifest moved during research, the original completed issue is durable; the existing GitHub historical-assignment validator accepts only proved compatible work or retains/defer/rejects it without overwrite. This is the GitHub-owned final guard, not permission to research new stale assignments. Do not wait for, poll or trigger the writer.

### Compact reads

Freshness before research: GET https://api.github.com/repos/kentrap2011-hub/steam-kz-deals-2/contents/data/production/pre_ai?ref=main . Extract exactly one valid 40-hex source manifest blob SHA and one manual projection SHA by exact file path. On unchanged source SHA do not fetch full source again. If changed or metadata cannot establish identity, fetch fresh full manifest once, validate schema/status, identical snapshot and complete ordered exact identities against retained baseline; STOP if changed; otherwise update source SHA. Recheck current projection binding when its SHA changed; never use branch HEAD or snapshot alone as a source blob fingerprint. The initial frozen order is not replaced by a refreshed projection. All reads and writes emit compact outcomes only. Do not emit whole tool objects.

Ticket census: use the actual connected REST repository issues listing (not indexed issue search), all states, exact title/owner/snapshot, all pages. Keep the union of observed matches and only advance the server-time cursor on complete successful pagination. A positive match always skips the slot; multiple matches are not a reason to stop the whole run. The same final read/create race that exists with Issues cannot be atomic; the single active owner worker rule and final read prevent ordinary overlap, and GitHub's immutable writer remains the final deduplication boundary. No new lock, queue, scheduler or issue write is introduced by this census. Use these tested read-only routines (supply the connected fetch with bounded transient read recovery; output only returned compact objects):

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

async function readR06ExactSlots(fetch, pin, snapshot) {
  if (!/^[0-9a-f]{40}$/.test(pin) || !/^[0-9a-f]{64}$/.test(snapshot))
    throw Error("Invalid pinned main/snapshot");
  const api = "https://api.github.com/repos/kentrap2011-hub/steam-kz-deals-2";
  async function get(url) {
    const r = await fetch({url});
    if (typeof r?.result?.content !== "string") throw Error("Slot metadata unavailable: " + JSON.stringify(r?.error ?? r).slice(0,500));
    return JSON.parse(r.result.content);
  }
  async function names(path) {
    let a = await get(api + "/contents/" + path + "?ref=" + pin);
    if (!Array.isArray(a) || a.length > 1000 || a.some(x => typeof x.name !== "string")) throw Error("Invalid slot directory");
    if (a.length === 1000) {
      const parent = path.slice(0, path.lastIndexOf("/"));
      const entries = await get(api + "/contents/" + parent + "?ref=" + pin);
      if (!Array.isArray(entries)) throw Error("Invalid slot parent");
      const d = entries.filter(x => x.path === path && x.type === "dir" && /^[0-9a-f]{40}$/.test(x.sha));
      if (d.length !== 1) throw Error("Missing exact slot tree");
      const t = await get(api + "/git/trees/" + d[0].sha);
      if (t.truncated !== false || !Array.isArray(t.tree) || t.tree.some(x => typeof x.path !== "string")) throw Error("Incomplete slot tree");
      a = t.tree.map(x => ({name:x.path}));
    }
    const re = /^App_([1-9][0-9]*)--([0-9a-f]{64})\.json$/;
    return a.flatMap(x => {const m=re.exec(x.name);return m && m[2]===snapshot?[m[1]]:[];});
  }
  const [receipts,candidates] = await Promise.all([names("data/control/dossier_v3/accepted"),names("data/ai_inbox/dossier_v3")]);
  return {receipts:[...new Set(receipts)],candidates:[...new Set(candidates)]};
}
// END R06_LIVE_TICKET_DELTA
```

For transient GitHub READ failures only, retry the same read up to three additional times, respecting rate limits. If still unavailable, STOP with actual error. A partial/ambiguous listing is not absence. No write retries, semantic retries, permission-error retries or re-research. If a write is ambiguous, check exact ticket existence once; do not retry or advance without confirmed durable publication.

### Exact 18-field table

title, steam_appid (string; exact issued title/AppID), original_work_year, target_edition_year (integer or null), edition_scope, game_concept, gameplay_mechanics_and_feel, positives, negatives, progression_and_upgrades, difficulty_and_accessibility, game_modes_and_coop, structure_and_pacing, length_variety_replay, technical_and_localization, conflicting_views, additional_nuances_and_unknowns, optional_source_links. All remaining fields strings; optional_source_links may be empty. No nineteenth property.

### Legacy direct route (only if separately still authorized and issue mode inactive)

Use original prepared_required_items order, same research/schema and manifest SHA guard before research and before publication. The per_item_external_block exception applies only in active issue mode; in this legacy mode unresolved critical evidence is STOP. Read exact data/control/dossier_v3/accepted/App_<appid>--<snapshot_id>.json and data/ai_inbox/dossier_v3/App_<appid>--<snapshot_id>.json before research; valid receipt skip; exact candidate without accepted receipt means STOP. Confirmed 404 is absence, ambiguous read STOP. Recheck current manifest before create_file, branch=main, exact candidate path. Never overwrite. Count only confirmed new candidate_submitted, not canonically accepted.

## Finish

Count=40: MANUAL_INVOCATION_40_SUBMITTED; exhausted frozen scope: GITHUB_SCOPE_EXHAUSTED; otherwise STOP only for observed authorization/identity, systemic external research outage, unrecoverable read or durable-write failure; an isolated per-game BLOCKED_EXTERNAL under the granted exception is not a STOP. Do not voluntarily end after a smaller number. No invented runtime limit. Downstream rejection/failure of a queued issue does not block the next independent game. Do not launch new work after count=40 or a real STOP.

Report new_successful_queue_submissions: N/40 (or new_successful_candidate_submissions: N/40 for legacy), ordered AppIDs and links, last successful write, next item if unfinished, actual stop reason (unknown if not established), skipped/blocked identities (report each BLOCKED_EXTERNAL separately with its reason and missing evidence; it remains unresolved GitHub work, not a persistent exclusion), and queued_for_transport vs candidate_submitted vs github_canonical_writer_published only when independently observed; scheduler_action: none. This is a per-invocation cap, no global trial tally and no new one-time GitHub grant. Never automatically start another invocation; a new owner-started chat is required.

Only permitted writes are the selected per-game transport. Do not edit or close issues, dispatch/poll workflows, change source, contracts, flags, manifests, queues, store/receipts, Deep or schedules.

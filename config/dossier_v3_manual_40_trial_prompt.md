# Dossier V3 R06 — manual research, one game at a time

Repository: kentrap2011-hub/steam-kz-deals-2, main only. This is the complete manual launcher. One active owner-launched R06 chat at a time; no developer writes, scheduler, polling or new automatic invocation.

## Start once

Read CHAT_PROTOCOL.md, CHAT_CONTEXT.md, then current main:
- config/execution_ownership_contract.json: explicit_manual_semantic_worker_chats.dossier_v3_manual_40_trial must grant allowed=true, standing_authorization=true, authorization_mode=standing_owner_initiated_manual_only, requires_fresh_explicit_user_launch_every_run=true and requires_reviewed_merged_source_on_main=true. Require this explicit owner launch in a new chat; worker itself cannot authorize execution. Otherwise BLOCKED_MANUAL_AUTHORIZATION.
- config/dossier_v3_canonical_contract.json: status=authorized; activation.production_enabled and scheduled_worker_enabled true; flags writer_enabled, reader_enabled, deep_enabled true. External Scheduled Task must remain disabled (scheduled_worker_enabled is ingest compatibility).
- config/dossier_v3_issue_queue_contract.json: contract=DOSSIER-V3-GITHUB-ISSUE-QUEUE-V1, owner=github_control_plane, status=authorized, activation_enabled=true and merged conditional ownership authorization. GitHub Issues replaces every direct create_file action. Only if inactive/absent and explicitly still authorized use the legacy direct route below. Inconsistency means STOP.
- config/dossier_v3_table.schema.json. Discover only needed connected read/write actions; no test writes. Parse connector responses inside Code Mode and emit compact gate outcomes, SHA, IDs, tuples and errors only (never whole response bodies or old Dossiers).

**Mandatory executable START gate (active issue mode).** Execute the exact readR06Start helper below once using connected fetch and fetch_file (load this reviewed main prompt's helper block in Code Mode, not hand-written partial checks). It pins main, reads the complete manifest/projection at that commit, checks EVERY identity and the binding, and checks exact existing receipt/candidate slot names once at that pin with readR06ExactSlots plus the live ticket census. Emit ONLY its compact result. Require gate=PASS and complete returned window/count; no external research or write before PASS. Use the returned snapshot, preparedDate, pin, sourceSha, projectionSha, guardSha, cursor, and orderedItems. The full source documents and ticket bodies stay inside the tool. Use the exact returned order; no independent selection/sort. A window is only a compact view of the same validated frozen projection (64 eligible rows, not a research limit). If it runs out before 40 new writes, call the same helper with the original pin and nextIndex, not a new order. Never interpret a partial/truncated result as PASS.

For example, after the authorization checks above, in one Code Mode invocation fetch this prompt from reviewed main, extract the complete JS between // BEGIN R06_LIVE_TICKET_DELTA and 
const R06_REPO="kentrap2011-hub/steam-kz-deals-2";
const R06_API="https://api.github.com/repos/"+R06_REPO;
const R06_MANIFEST="data/production/pre_ai/taste_steam_review_dossier_work.json";
const R06_PROJECTION="data/production/pre_ai/dossier_v3_manual_work.json";
const R06_GUARD="data/production/pre_ai/dossier_v3_manual_external_eligibility.json";
const R06_SHA=/^[0-9a-f]{40}$/;
const R06_SNAPSHOT=/^[0-9a-f]{64}$/;

function r06Json(response) {
  if(typeof response?.result?.content!=="string") throw Error("Missing complete GitHub response");
  return JSON.parse(response.result.content);
}
async function r06Head(fetch) {
  const sha=r06Json(await fetch({url:R06_API+"/branches/main"}))?.commit?.sha;
  if(!R06_SHA.test(sha||"")) throw Error("Invalid main pin");
  return sha;
}
async function readR06Metadata(fetch,ref="main") {
  const rows=r06Json(await fetch({url:R06_API+"/contents/data/production/pre_ai?ref="+encodeURIComponent(ref)}));
  if(!Array.isArray(rows))throw Error("Invalid pre_ai metadata");
  function entry(path,optional=false) {
    const matches=rows.filter(x=>x.path===path);
    if(!matches.length&&optional)return null;
    if(matches.length!==1||matches[0].type!=="file"||!R06_SHA.test(matches[0].sha||""))throw Error("Invalid metadata: "+path);
    return matches[0].sha;
  }
  return {sourceSha:entry(R06_MANIFEST),projectionSha:entry(R06_PROJECTION),guardSha:entry(R06_GUARD,true)};
}
function validateR06View(manifest,projection,sourceSha) {
  if(!R06_SHA.test(sourceSha||"")||manifest?.schema!=="TASTE-STEAM-REVIEW-DOSSIER-WORK-V2"||
    manifest.schema_version!==2||!["work_required","complete"].includes(manifest.status)||
    !R06_SNAPSHOT.test(manifest.snapshot_id||"")||
    !/^\d{4}-\d{2}-\d{2}$/.test(manifest.prepared_for_date||"")||
    !Number.isFinite(Date.parse(manifest.prepared_for_date+"T00:00:00Z"))||
    new Date(manifest.prepared_for_date+"T00:00:00Z").toISOString().slice(0,10)!==manifest.prepared_for_date)
    throw Error("Invalid source manifest");
  function identities(rows,label) {
    if(!Array.isArray(rows))throw Error("Missing "+label);
    const map=new Map();
    for(const x of rows) {
      if(typeof x?.appid!=="string"||! /^[1-9]\d*$/.test(x.appid)||typeof x.title!=="string"||!x.title.trim()||map.has(x.appid))
        throw Error("Invalid/duplicate "+label+" identity");
      map.set(x.appid,x.title);
    }
    return map;
  }
  const all=identities(manifest.items,"source items");
  const required=identities(manifest.prepared_required_items,"required items");
  for(const [id,title] of required)if(all.get(id)!==title)throw Error("Required identity mismatch "+id);
  if(projection?.schema!=="DOSSIER-V3-MANUAL-WORK-V1"||projection.owner!=="github_control_plane"||
      projection.source_manifest_blob_sha!==sourceSha||projection.snapshot_id!==manifest.snapshot_id||
      projection.source_required_count!==required.size)
    throw Error("Projection source binding mismatch");
  const order=identities(projection.ordered_items,"projection");
  if(projection.work_count!==order.size||projection.status!==(order.size?"work_required":"scope_exhausted"))
    throw Error("Projection count/status mismatch");
  for(const [id,title] of order)if(required.get(id)!==title||all.get(id)!==title)throw Error("Projection identity mismatch "+id);
  return {sourceItems:[...all],requiredItems:[...required],orderedItems:[...order]};
}
async function readR06BoundView(fetch,fetchFile,pin) {
  if(!R06_SHA.test(pin||""))throw Error("Invalid pinned main");
  const get=path=>fetchFile({repository_full_name:R06_REPO,path,ref:pin});
  const [meta,m,q]=await Promise.all([readR06Metadata(fetch,pin),get(R06_MANIFEST),get(R06_PROJECTION)]);
  if(m.result?.sha!==meta.sourceSha||q.result?.sha!==meta.projectionSha)throw Error("Pinned blob mismatch");
  const manifest=r06Json(m),projection=r06Json(q);
  const validated=validateR06View(manifest,projection,meta.sourceSha);
  let guardSha=null;
  if(meta.guardSha!==null) {
    const response=await get(R06_GUARD);
    const guard=r06Json(response);
    if(response.result?.sha===meta.guardSha&&guard?.schema==="DOSSIER-V3-MANUAL-EXTERNAL-ELIGIBILITY-V1"&&
       guard.source_manifest_blob_sha===meta.sourceSha&&guard.snapshot_id===manifest.snapshot_id&&
       R06_SNAPSHOT.test(guard.external_eligibility_sha256||"")&&
       guard.external_eligibility_sha256===projection.external_eligibility_sha256)guardSha=meta.guardSha;
  }
  return {...validated,sourceSha:meta.sourceSha,projectionSha:meta.projectionSha,guardSha,
    snapshot:manifest.snapshot_id,preparedDate:manifest.prepared_for_date};
}
async function readR06Start(fetch,fetchFile,{pin=null,offset=0}={}) {
  pin=pin??await r06Head(fetch);
  const view=await readR06BoundView(fetch,fetchFile,pin);
  if(!Number.isSafeInteger(offset)||offset<0||offset>view.orderedItems.length)throw Error("Invalid frozen window offset");
  const [slots,tickets]=await Promise.all([readR06ExactSlots(fetch,pin,view.snapshot),
      readLiveTicketDelta(fetch,view.snapshot,view.preparedDate)]);
  const occupied=new Set([...slots.receipts,...slots.candidates,...Object.keys(tickets.matches)]);
  const remaining=view.orderedItems.slice(offset).map((tuple,i)=>({tuple,index:offset+i})).filter(x=>!occupied.has(x.tuple[0]));
  const window=remaining.slice(0,64);
  return {gate:"PASS",pin,sourceSha:view.sourceSha,projectionSha:view.projectionSha,guardSha:view.guardSha,
    snapshot:view.snapshot,preparedDate:view.preparedDate,sourceCount:view.requiredItems.length,
    projectionCount:view.orderedItems.length,eligibleCount:remaining.length,windowCount:window.length,
    orderedItems:window.map(x=>x.tuple),nextIndex:remaining.length>window.length?window.at(-1).index+1:null,
    cursor:tickets.cursor,excludedIds:[]};
}
function r06NeedsRefresh(meta,state) {
  return meta.sourceSha!==state.sourceSha||
      (state.guardSha!==null?meta.guardSha!==state.guardSha:
        meta.guardSha!==null||meta.projectionSha!==state.projectionSha);
}
async function readR06Refresh(fetch,fetchFile,originalPin) {
  const pin=await r06Head(fetch);
  const [original,current]=await Promise.all([readR06BoundView(fetch,fetchFile,originalPin),readR06BoundView(fetch,fetchFile,pin)]);
  if(original.snapshot!==current.snapshot||
      JSON.stringify(original.sourceItems)!==JSON.stringify(current.sourceItems)||
      JSON.stringify(original.requiredItems)!==JSON.stringify(current.requiredItems))
    throw Error("Current source snapshot/identity/order changed");
  const eligible=new Set(current.orderedItems.map(x=>x[0]));
  return {gate:"PASS",sourceSha:current.sourceSha,projectionSha:current.projectionSha,guardSha:current.guardSha,
    excludedIds:original.orderedItems.filter(x=>!eligible.has(x[0])).map(x=>x[0])};
}
// END R06_LIVE_TICKET_DELTA, evaluate with Function(block + "\\nreturn readR06Start;")(), and text(await readR06Start(connectedFetch, connectedFetchFile)). The helper takes the actual connector actions, not inferred or cached results. No separate startup manifest/projection read. An error is STOP after the existing bounded transient READ retry; do not start on a partial gate.

## Per-game loop (issue mode)

Follow the frozen validated orderedItems windows until 40 NEW confirmed issues or actual STOP. Skip observed exact tickets (including already accepted, pending and rejected) and newly excluded items without counting; never re-research. Only the next remaining game:

1. **One pre-research gate.** Group live source/eligibility metadata (readR06Metadata) and the live ticket delta in one Code Mode invocation. If the exact source SHA and valid external-eligibility guard SHA are unchanged, proceed without reading the full projection or manifest; ordinary same-snapshot candidate/receipt removals are covered by the pinned startup slot exclusion and live owner ticket guard. On guard or source change, use readR06Refresh once; keep its compact excludedIds for the entire remaining frozen order, update validated SHA state and skip any excluded current AppID. If marker is absent/unusable, fall back to the projection blob SHA; revalidate on its change rather than assuming eligibility. Do not fetch each exact receipt/candidate again, before or after research. If a new ticket exists for the current AppID, skip. Do not refresh solely because own accepted games changed projection SHA. No additional read when both validated source and guard are unchanged.
2. **Research the one game fully.** Perform fresh external research of the exact product/edition: open and read relevant official Steam/developer/edition/update information and substantive independent professional or firsthand player feedback. Verify access/payment conditions separately from the features themselves. Cover concrete gameplay and feel, strengths/weaknesses, progression and late-game evolution, difficulty/accessibility, structure/pacing, solo/local/online modes, replayability, edition content, technical/localization caveats and meaningful disagreements. Distinguish original work year, target edition year and storefront release date; seek both required years from sources, never invent a year. Unknown years may remain null in research but the production writer requires both resolved for canonical Deep eligibility: a null-year issue preserves the research and may be rejected; never present it as accepted. No personal taste, price/discount, scores, recommendations, evidence ledger, quotas, old Dossiers, previous chats, model-memory conclusions or second Assembly. If critical required external evidence is unavailable, STOP without fabricating a result.
3. **Publish immediately.** In one Code Mode invocation refresh the live ticket delta immediately before create_issue; if any exact matching owner ticket appeared, skip without writing or counting. Otherwise create exactly one Issue in the repository: title [DOSSIER-V3] App_<appid>--<snapshot_id>, body ONLY the complete raw 18-field JSON object (no fences, extra fields or prose). Return issue number/URL and identity only. Add it to the observed set and count once, then start the next game. Do not reread the manifest, candidate or receipt before publication in issue mode: GitHub's existing serialized drainer rechecks exact authority and slot on the actual candidate commit, and canonical intake revalidates provenance, identity and duplicate protection. If the manifest moved during research, the original completed issue is durable; the existing GitHub historical-assignment validator accepts only proved compatible work or retains/defer/rejects it without overwrite. This is the GitHub-owned final guard, not permission to research new stale assignments. Do not wait for, poll or trigger the writer.

### Compact reads

Freshness before research: use readR06Metadata to extract exact file SHAs from the connected current pre_ai listing. On unchanged source SHA do not fetch full source again. The GitHub-generated external eligibility marker changes only when evidence from other snapshots/legacy changes the excluded set, or source binding changes; same-snapshot submissions alone leave it unchanged. A missing/unusable marker uses the prior full-projection validation fallback. If significant metadata changes, readR06Refresh pins a fresh main, validates its full binding and exact identities against the original pin and returns only excludedIds and updated SHA state. STOP on changed snapshot/order/identity. Never use branch HEAD or snapshot alone as a source blob fingerprint. The initial frozen order is not replaced by a refreshed projection. All reads and writes emit compact outcomes only. Do not emit whole tool objects.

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

Use original prepared_required_items order, same research/schema and manifest SHA guard before research and before publication. In legacy mode pin and validate the full source manifest directly (the issue-only projection START helper is not used). Read exact data/control/dossier_v3/accepted/App_<appid>--<snapshot_id>.json and data/ai_inbox/dossier_v3/App_<appid>--<snapshot_id>.json before research; valid receipt skip; exact candidate without accepted receipt means STOP. Confirmed 404 is absence, ambiguous read STOP. Recheck current manifest before create_file, branch=main, exact candidate path. Never overwrite. Count only confirmed new candidate_submitted, not canonically accepted.

## Finish

Count=40: MANUAL_INVOCATION_40_SUBMITTED; exhausted frozen scope: GITHUB_SCOPE_EXHAUSTED; otherwise STOP only for observed authorization/identity, required external research, unrecoverable read or durable-write failure. Do not voluntarily end after a smaller number. No invented runtime limit. Downstream rejection/failure of a queued issue does not block the next independent game. Do not launch new work after count=40 or a real STOP.

Report new_successful_queue_submissions: N/40 (or new_successful_candidate_submissions: N/40 for legacy), ordered AppIDs and links, last successful write, next item if unfinished, actual stop reason (unknown if not established), skipped/blocked identities, and queued_for_transport vs candidate_submitted vs github_canonical_writer_published only when independently observed; scheduler_action: none. This is a per-invocation cap, no global trial tally and no new one-time GitHub grant. Never automatically start another invocation; a new owner-started chat is required.

Only permitted writes are the selected per-game transport. Do not edit or close issues, dispatch/poll workflows, change source, contracts, flags, manifests, queues, store/receipts, Deep or schedules.

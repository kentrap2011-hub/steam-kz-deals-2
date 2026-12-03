// Read-only connector helpers for the owner-launched R06 manual worker.
// This source is evaluated in Code Mode with explicit fetch/fetchFile adapters;
// no GitHub write action, network primitive, scheduling or persistent state.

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
  let guardUsable=false;
  if(meta.guardSha!==null) {
    // Metadata is an optimization, not authority. If unavailable/invalid,
    // the complete pinned projection remains the conservative fallback.
    try {
      const response=await get(R06_GUARD);
      const guard=r06Json(response);
      guardUsable=response.result?.sha===meta.guardSha&&guard?.schema==="DOSSIER-V3-MANUAL-EXTERNAL-ELIGIBILITY-V1"&&
       guard.source_manifest_blob_sha===meta.sourceSha&&guard.snapshot_id===manifest.snapshot_id&&
       R06_SNAPSHOT.test(guard.external_eligibility_sha256||"")&&
       guard.external_eligibility_sha256===projection.external_eligibility_sha256;
    } catch { guardUsable=false; }
  }
  return {...validated,sourceSha:meta.sourceSha,projectionSha:meta.projectionSha,guardSha:meta.guardSha,guardUsable,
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
  return {gate:"PASS",pin,sourceSha:view.sourceSha,projectionSha:view.projectionSha,guardSha:view.guardSha,guardUsable:view.guardUsable,
    snapshot:view.snapshot,preparedDate:view.preparedDate,sourceCount:view.requiredItems.length,
    projectionCount:view.orderedItems.length,eligibleCount:remaining.length,windowCount:window.length,
    orderedItems:window.map(x=>x.tuple),nextIndex:remaining.length>window.length?window.at(-1).index+1:null,
    cursor:tickets.cursor,excludedIds:[]};
}
function r06NeedsRefresh(meta,state) {
  return meta.sourceSha!==state.sourceSha||meta.guardSha!==state.guardSha||
      (!state.guardUsable&&meta.projectionSha!==state.projectionSha);
}
async function readR06Refresh(fetch,fetchFile,originalPin) {
  const pin=await r06Head(fetch);
  const [original,current]=await Promise.all([readR06BoundView(fetch,fetchFile,originalPin),readR06BoundView(fetch,fetchFile,pin)]);
  if(original.snapshot!==current.snapshot||
      JSON.stringify(original.sourceItems)!==JSON.stringify(current.sourceItems)||
      JSON.stringify(original.requiredItems)!==JSON.stringify(current.requiredItems))
    throw Error("Current source snapshot/identity/order changed");
  const eligible=new Set(current.orderedItems.map(x=>x[0]));
  return {gate:"PASS",sourceSha:current.sourceSha,projectionSha:current.projectionSha,guardSha:current.guardSha,guardUsable:current.guardUsable,
    excludedIds:original.orderedItems.filter(x=>!eligible.has(x[0])).map(x=>x[0])};
}

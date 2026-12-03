import {test} from 'node:test';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import {drainQueue, finalizeQueue, parseTicket, FIELD_NAMES} from './dossier_v3_issue_queue.mjs';

const SNAP='a'.repeat(64), SH0='1'.repeat(40), SH1='2'.repeat(40);
const INBOX='data/ai_inbox/dossier_v3/';
const RECEIPT='data/control/dossier_v3/accepted/';
function table(appid,title) {
  const t={};for(const k of FIELD_NAMES)t[k]='content for '+k;
  return {...t,title,steam_appid:appid,original_work_year:2020,target_edition_year:2020};
}
function issue(number,appid,title,other={}) {
  return {number,state:'open',title:'[DOSSIER-V3] App_'+appid+'--'+SNAP,
    body:JSON.stringify(table(appid,title)),user:{login:'kentrap2011-hub'},...other};
}
function manifest() {
  const items=Array.from({length:40},(_,index)=>({appid:String(index+1),title:'Game '+(index+1)}));
  return {schema:'TASTE-STEAM-REVIEW-DOSSIER-WORK-V2',schema_version:2,
    snapshot_id:SNAP,items,prepared_required_items:items};
}
function filename(appid){return 'App_'+appid+'--'+SNAP+'.json';}
function path(appid){return INBOX+filename(appid);}
function receipt(appid){return RECEIPT+filename(appid);}
function harness(issues,{failBlobFor=[],failWriteFor=[],raceOnce=false,
  successThenTimeoutFor=[],failComments=false}={}) {
  const files=new Map([
    ['config/dossier_v3_issue_queue_contract.json',JSON.stringify({
      contract:'DOSSIER-V3-GITHUB-ISSUE-QUEUE-V1',owner:'github_control_plane',
      status:'authorized',activation_enabled:true})],
    ['data/production/pre_ai/taste_steam_review_dossier_work.json',JSON.stringify(manifest())]
  ]);
  let main=SH0,counter=0;const blobs=new Map(),trees=new Map(),commits=new Map(),events=[];
  const failTimes=new Map(),successTimes=new Map();
  const sha=()=>String(++counter).padStart(40,'0');
  const octets=()=>{};
  const github={
    paginate:async fn=>issues.filter(x=>x.state==='open'),
    rest:{
      repos:{getContent:async ({path})=>{
        if(!files.has(path))throw Object.assign(Error('Not found'),{status:404});
        return {data:{type:'file',encoding:'base64',
          content:Buffer.from(files.get(path),'utf8').toString('base64')}};
      }},
      issues:{
        listForRepo:()=>{},
        createComment:async ({issue_number,body})=>{
          if(failComments)throw Error('comments temporarily unavailable');
          events.push({op:'comment',issue_number,body});
        },
        update:async ({issue_number,state})=>{
          const x=issues.find(x=>x.number===issue_number);
          x.state=state;events.push({op:'close',issue_number});
        }
      },
      git:{
        getRef:async ()=>({data:{object:{sha:main}}}),
        getCommit:async ()=>({data:{tree:{sha:'4'.repeat(40)}}}),
        createBlob:async ({content})=>{
          const appid=JSON.parse(content).steam_appid;
          if(failBlobFor.includes(appid))throw Error('injected blob failure for '+appid);
          const id=sha();blobs.set(id,content);return {data:{sha:id}};
        },
        createTree:async ({tree})=>{
          const id=sha();trees.set(id,tree);return {data:{sha:id}};
        },
        createCommit:async ({parents,tree})=>{
          const id=sha();commits.set(id,{parents,tree});return {data:{sha:id}};
        },
        updateRef:async ({sha:id})=>{
          const commit=commits.get(id);
          const rows=trees.get(commit.tree);
          const appid=rows[0].path.match(/App_(\d+)--/)[1];
          if(raceOnce){raceOnce=false;main=SH1;throw Object.assign(
            Error('non-fast-forward'),{status:422});}
          if(failWriteFor.includes(appid)) {
            failTimes.set(appid,(failTimes.get(appid)||0)+1);
            throw Error('injected main update failure for '+appid);
          }
          for(const row of rows)files.set(row.path,blobs.get(row.sha));
          main=id;
          if(successThenTimeoutFor.includes(appid) && !successTimes.has(appid)) {
            successTimes.set(appid,1);throw Error('ambiguous timeout after branch moved');
          }
          events.push({op:'commit',appid,sha:id});
          return {data:{}};
        }
      }
    }
  };
  return {issues,github,files,events,failTimes};
}

test('18 field identity gate before transport',()=>{
  assert.equal(parseTicket(issue(1,'11','Game 11'),manifest()).appid,'11');
  assert.throws(()=>parseTicket(issue(1,'11','Other'),manifest()),/Title and AppID/);
  assert.throws(()=>parseTicket(issue(1,'11','Game 11',{body:'{}'}),manifest()),/18 fields/);
  assert.throws(()=>parseTicket(issue(1,'11','Game 11',{user:{login:'other'}}),manifest()),/Unauthorized/);
});
test('bad first ticket does not stop following independent Git commit',async()=>{
  const h=harness([issue(1,'11','Bad'),issue(2,'22','Game 22')]);
  const r=await drainQueue(h.github);
  assert.deepEqual(r.submitted.map(x=>x.appid),['22']);
  assert.equal(r.rejected.length,1);
  assert.equal(h.files.has(path('11')),false);
  assert.equal(h.files.has(path('22')),true);
  assert.equal(h.issues[0].state,'closed');
  assert.equal(h.issues[1].state,'open');
});
test('one Git blob failure leaves its issue open and later succeeds',async()=>{
  const h=harness([issue(1,'11','Game 11'),issue(2,'22','Game 22')],
    {failBlobFor:['11']});
  const r=await drainQueue(h.github);
  assert.equal(r.failed.length,1);
  assert.deepEqual(r.submitted.map(x=>x.appid),['22']);
  assert.equal(h.files.has(path('11')),false);
  assert.equal(h.files.has(path('22')),true);
  assert.equal(h.issues[0].state,'open');
});
test('one permanent main write failure does not block later file',async()=>{
  const h=harness([issue(1,'11','Game 11'),issue(2,'22','Game 22')],
    {failWriteFor:['11']});
  const r=await drainQueue(h.github);
  assert.equal(r.failed.length,1);
  assert.deepEqual(r.submitted.map(x=>x.appid),['22']);
  assert.equal(h.failTimes.get('11'),3);
  assert.equal(h.issues[0].state,'open');
  assert.equal(h.files.has(path('11')),false);
});
test('simultaneous main move causes safe retry against current branch',async()=>{
  const h=harness([issue(1,'11','Game 11')],{raceOnce:true});
  const r=await drainQueue(h.github);
  assert.deepEqual(r.submitted.map(x=>x.appid),['11']);
  assert.equal(h.files.has(path('11')),true);
});
test('ambiguous success is reconciled without a duplicate commit',async()=>{
  const h=harness([issue(1,'11','Game 11')],
    {successThenTimeoutFor:['11']});
  const r=await drainQueue(h.github);
  assert.deepEqual(r.existing.map(x=>x.appid),['11']);
  assert.equal(r.submitted.length,0);
  assert.equal(h.files.has(path('11')),true);
});
test('global Git failure retains all issue payloads, no false ack',async()=>{
  const h=harness([issue(1,'11','Game 11'),issue(2,'22','Game 22')],
    {failWriteFor:['11','22']});
  const r=await drainQueue(h.github);
  assert.equal(r.failed.length,2);
  assert.equal(r.submitted.length,0);
  assert.equal(h.issues.every(x=>x.state==='open'),true);
});
test('candidate collision cannot overwrite; next game still saves',async()=>{
  const h=harness([issue(1,'11','Game 11'),issue(2,'22','Game 22')]);
  h.files.set(path('11'),JSON.stringify({...table('11','Game 11'),negatives:'original bytes'}));
  const r=await drainQueue(h.github);
  assert.equal(r.rejected.length,1);
  assert.deepEqual(r.submitted.map(x=>x.appid),['22']);
  assert.match(h.files.get(path('11')),/original bytes/);
  assert.equal(h.issues[0].state,'closed');
});
test('duplicate path closes only duplicate; other games proceed',async()=>{
  const h=harness([issue(1,'11','Game 11'),issue(2,'11','Game 11'),
    issue(3,'33','Game 33')]);
  const r=await drainQueue(h.github);
  assert.deepEqual(r.submitted.map(x=>x.appid),['11','33']);
  assert.equal(r.rejected.length,1);
  assert.equal(h.issues[1].state,'closed');
});
test('canonical acceptance finalizer closes only receipt-confirmed issues',async()=>{
  const h=harness([issue(1,'11','Game 11'),issue(2,'22','Game 22')]);
  await drainQueue(h.github);
  h.files.set(receipt('11'),JSON.stringify({
    status:'github_canonical_writer_published',appid:'11',snapshot_id:SNAP
  }));
  const r=await finalizeQueue(h.github,{rejected:[]});
  assert.deepEqual(r.accepted,[1]);
  assert.deepEqual(r.pending,[2]);
  assert.equal(h.issues[0].state,'closed');
  assert.equal(h.issues[1].state,'open');
});
test('canonical rejects one item, accepted sibling still closes',async()=>{
  const h=harness([issue(1,'11','Game 11'),issue(2,'22','Game 22')]);
  await drainQueue(h.github);
  h.files.set(receipt('22'),JSON.stringify({
    status:'github_canonical_writer_published',appid:'22',snapshot_id:SNAP
  }));
  const r=await finalizeQueue(h.github,{
    rejected:[{path:path('11'),reason:'invalid canonical table'}]
  });
  assert.equal(r.rejected.length,1);
  assert.deepEqual(r.accepted,[2]);
  assert.equal(h.issues.every(x=>x.state==='closed'),true);
});
test('failed comment cannot block other tickets or lose committed candidate',async()=>{
  const h=harness([issue(1,'11','Bad'),issue(2,'22','Game 22')],
    {failComments:true});
  const r=await drainQueue(h.github);
  assert.equal(r.errors.length,1);
  assert.deepEqual(r.submitted.map(x=>x.appid),['22']);
  assert.equal(h.issues[0].state,'open');
});
test('inactive system never reads queue or creates commits',async()=>{
  const h=harness([issue(1,'11','Game 11')]);
  h.files.set('config/dossier_v3_issue_queue_contract.json',JSON.stringify({
    contract:'DOSSIER-V3-GITHUB-ISSUE-QUEUE-V1',
    owner:'github_control_plane',status:'implemented_inactive',activation_enabled:false}));
  const r=await drainQueue(h.github);
  assert.equal(r.status,'inactive');
  assert.equal(h.events.length,0);
  assert.equal(h.files.has(path('11')),false);
});

test('forty queued games: three independent failures never block remaining 37',async()=>{
  const issues=Array.from({length:40},(_,index)=>{
    const appid=String(index+1);
    return issue(index+1,appid,'Game '+appid);
  });
  const h=harness(issues,{failWriteFor:['1','20','39']});
  const result=await drainQueue(h.github);
  assert.equal(result.failed.length,3);
  assert.equal(result.submitted.length,37);
  assert.equal(h.events.filter(x=>x.op==='commit').length,37);
  assert.deepEqual(result.submitted.map(x=>Number(x.appid)),
    Array.from({length:40},(_,index)=>index+1).filter(x=>![1,20,39].includes(x)));
  assert.equal(h.issues.filter(x=>x.state==='open').length,40);
  assert.equal(h.files.has(path('1')),false);
  assert.equal(h.files.has(path('2')),true);
  assert.equal(h.files.has(path('40')),true);
});

test('compatible historical issue keeps original snapshot path, incompatible sibling remains open',async()=>{
  const old='b'.repeat(64);
  const a=issue(1,'11','Game 11',{title:'[DOSSIER-V3] App_11--'+old});
  const b=issue(2,'22','Game 22',{title:'[DOSSIER-V3] App_22--'+old});
  const h=harness([a,b,issue(3,'33','Game 33')]);
  const seen=[];
  const r=await drainQueue(h.github,{verifyRebind:(item,base)=>{
    seen.push([item.appid,base]);
    return {compatible:item.appid==='11',reason:'V3 incompatible snapshot: missing assignment'};
  }});
  assert.deepEqual(r.submitted.map(x=>x.appid),['11','33']);
  assert.deepEqual(r.deferred.map(x=>x.appid),['22']);
  assert.equal(h.files.has(INBOX+'App_11--'+old+'.json'),true);
  assert.equal(h.files.has(path('11')),false);
  assert.equal(h.issues.every(x=>x.state==='open'),true);
  assert.equal(seen.length,2);
  h.files.set(RECEIPT+'App_11--'+old+'.json',JSON.stringify({
    status:'github_canonical_writer_published',appid:'11',snapshot_id:old
  }));
  const outcome=await finalizeQueue(h.github,{rejected:[]},r.deferred.map(x=>x.issue));
  assert.deepEqual(outcome.accepted,[1]);
  assert.deepEqual(outcome.deferred,[2]);
  assert.deepEqual(outcome.pending,[3]);
});
test('historical authority read failure leaves issue durable, later game commits',async()=>{
  const old='b'.repeat(64);
  const h=harness([issue(1,'11','Game 11',{title:'[DOSSIER-V3] App_11--'+old}),issue(2,'22','Game 22')]);
  const r=await drainQueue(h.github,{verifyRebind:()=>{throw Error('Git history unavailable');}});
  assert.equal(r.failed.length,1);
  assert.deepEqual(r.submitted.map(x=>x.appid),['22']);
  assert.equal(h.issues[0].state,'open');
});
test('canonical incompatible result remains durable after snapshot race',async()=>{
  const h=harness([issue(1,'11','Game 11')]);
  await drainQueue(h.github);
  const r=await finalizeQueue(h.github,{rejected:[{path:path('11'),reason:'V3 incompatible snapshot: game removed'}]});
  assert.deepEqual(r.deferred,[1]);
  assert.equal(h.issues[0].state,'open');
});

test('exact closed recovery grant reopens only unchanged owner ticket with stale outcome',async()=>{
  const old='b'.repeat(64), created_at='2026-12-02T16:20:00Z';
  const a=issue(592,'11','Game 11',{state:'closed',created_at,title:'[DOSSIER-V3] App_11--'+old});
  const b=issue(593,'22','Game 22',{state:'closed',created_at,title:'[DOSSIER-V3] App_22--'+old});
  const c=issue(594,'33','Game 33',{state:'closed',created_at,title:'[DOSSIER-V3] App_33--'+old});
  const h=harness([a,b,c]);
  const entries=[a,b,c].map(x=>({number:x.number,title:x.title,created_at,
    body_sha256:createHash('sha256').update(x.body).digest('hex')}));
  b.body=JSON.stringify({...JSON.parse(b.body),positives:'changed body'});
  h.files.set('config/dossier_v3_snapshot_recovery_20261202.json',JSON.stringify({
    contract:'DOSSIER-V3-EXACT-STALE-ISSUE-RECOVERY-V1',owner:'github_control_plane',
    authorized:true,issues:entries
  }));
  const stale='Dossier V3 transport: rejected_validation. Stale issue snapshot\nThis is not canonical acceptance or a Deep verdict.';
  const api=h.github.rest.issues;
  api.get=async ({issue_number})=>({data:h.issues.find(x=>x.number===issue_number)});
  api.listComments=()=>{};
  h.github.paginate=async (fn,opts)=>fn===api.listComments?
    [{user:{login:'github-actions[bot]'},body:opts.issue_number===594?'Dossier V3 transport: accepted_receipt_exists.':stale}]:
    h.issues.filter(x=>x.state==='open');
  const r=await drainQueue(h.github,{verifyRebind:()=>({compatible:true})});
  assert.deepEqual(r.submitted.map(x=>x.appid),['11']);
  assert.equal(a.state,'open');
  assert.equal(b.state,'closed');
  assert.equal(c.state,'closed');
  assert.equal(r.failed.length,1);
});


// Exercise the exact Code Mode read-only routine in the canonical manual prompt.
const manualPrompt=readFileSync(new URL('../config/dossier_v3_manual_40_trial_prompt.md',import.meta.url),'utf8');
const manualDeltaSource=manualPrompt.split('// BEGIN R06_LIVE_TICKET_DELTA\n')[1]?.split('// END R06_LIVE_TICKET_DELTA')[0];
const manualGateSource=readFileSync(new URL('./dossier_v3_manual_gate.js',import.meta.url),'utf8');
const {readLiveTicketDelta:manualDelta,readR06ExactSlots:manualSlots,readR06Start:manualStart,readR06Refresh:manualRefresh,validateR06View:manualValidate,r06NeedsRefresh:needsRefresh,readR06Metadata:manualMetadata}=Function(manualGateSource+'\nreturn {readLiveTicketDelta,readR06ExactSlots,readR06Start,readR06Refresh,validateR06View,r06NeedsRefresh,readR06Metadata};')();
const fastHelpers=Function(manualDeltaSource+'\nreturn {readLiveTicketDelta,readR06Metadata,r06NeedsRefresh};')();
const prepareDate='2026-12-02';
const serverTime='2026-12-02T18:00:00Z';
function censusRow(n,id,overrides={}) {
  return {...issue(n,id,'Game '+id),created_at:serverTime,updated_at:serverTime,...overrides};
}
function censusFetcher(pages, seen=[]) {
  return async ({url})=>{
    const u=new URL(url);
    assert.equal(u.pathname,'/repos/kentrap2011-hub/steam-kz-deals-2/issues');
    assert.equal(u.searchParams.get('state'),'all');
    assert.equal(u.searchParams.get('sort'),'created');
    assert.equal(u.searchParams.get('direction'),'desc');
    assert.equal(u.searchParams.get('per_page'),'30');
    seen.push(u.searchParams.get('since'));
    const p=Number(u.searchParams.get('page'))-1;
    if(p>=pages.length) throw Error('unexpected extra page');
    if(pages[p] instanceof Error) throw pages[p];
    return {result:{content:JSON.stringify(pages[p])}};
  };
}
test('manual R06 live census reads all pages and treats closed/pending/rejected duplicates as exact submitted slots',async()=>{
  const unrelated=Array.from({length:26},(_,i)=>censusRow(300-i,'99',{title:'unrelated issue'}));
  const seen=[];
  const rawBody='large raw Dossier that must never appear in the model-facing result';
  const page1=[censusRow(310,'7',{state:'closed',body:rawBody}),
    censusRow(309,'7',{state:'open',body:rawBody}),
    censusRow(308,'8',{title:'[DOSSIER-V3] App_8--'+'b'.repeat(64)}),
    censusRow(307,'9',{user:{login:'other'}}),...unrelated];
  const page2=[censusRow(200,'10',{state:'closed'}),censusRow(199,'11',{pull_request:{url:'x'}})];
  const result=await manualDelta(censusFetcher([page1,page2],seen),SNAP,prepareDate);
  assert.deepEqual(result.matches,{'7':[310,309],'10':[200]});
  assert.equal(result.cursor,'2026-12-02T17:59:59.000Z');
  assert.deepEqual(seen,['2026-12-01T00:00:00.000Z','2026-12-01T00:00:00.000Z']);
  assert.ok(!JSON.stringify(result).includes(rawBody));
  // Frozen traversal still supplies order; a positive ticket match is a skip, not a counted write.
  assert.deepEqual(['7','8','9','10','11'].filter(id=>!result.matches[id]),['8','9','11']);
});
test('manual R06 cursor overlaps server second and refresh sees tickets submitted while research ran',async()=>{
  const first=await manualDelta(censusFetcher([[censusRow(101,'1')]]),SNAP,prepareDate);
  const seen=[];
  const next=await manualDelta(censusFetcher([[censusRow(102,'2'),censusRow(101,'1')]],seen),SNAP,prepareDate,first.cursor);
  assert.equal(seen[0],first.cursor);
  assert.deepEqual(next.matches,{'1':[101],'2':[102]});
  assert.equal(next.cursor,first.cursor);
  // If the current game's ticket appeared before publication, it must be skipped.
  assert.ok(next.matches['2'].length>0);
  const empty=await manualDelta(censusFetcher([[]]),SNAP,prepareDate,next.cursor);
  assert.equal(empty.cursor,next.cursor);
  assert.deepEqual(empty.matches,{});
});
test('manual R06 census fails closed on incomplete pagination, malformed payload or invalid binding',async()=>{
  const full=Array.from({length:30},(_,i)=>censusRow(500-i,String(i+1)));
  await assert.rejects(manualDelta(censusFetcher([full,new Error('RemoteProtocolError')]),SNAP,prepareDate),/RemoteProtocolError/);
  await assert.rejects(manualDelta(censusFetcher([full,full]),SNAP,prepareDate),/repeated a page/);
  await assert.rejects(manualDelta(async()=>({result:{content:'{}'}}),SNAP,prepareDate),/listing shape/);
  await assert.rejects(manualDelta(censusFetcher([[{number:42}]]),SNAP,prepareDate),/metadata/);
  await assert.rejects(manualDelta(censusFetcher([[]]),SNAP,'2026-02-31'),/snapshot\/date/);
  await assert.rejects(manualDelta(censusFetcher([[]]),SNAP,prepareDate,'2026-11-30T00:00:00Z'),/cursor/);
});
test('manual R06 launcher uses one pre-research gate and one publish call, preserving GitHub validation',()=>{
  assert.match(manualPrompt,/checks exact existing receipt\/candidate slot names once at that pin/);
  assert.match(manualPrompt,/One pre-research gate/);
  assert.match(manualPrompt,/Do not refresh solely because own accepted games changed projection SHA/);
  assert.match(manualPrompt,/no external research or write before PASS/);
  assert.match(manualPrompt,/scripts\/dossier_v3_manual_gate\.js/);
  assert.match(manualPrompt,/refresh the live ticket delta immediately before create_issue/);
  assert.match(manualPrompt,/Do not fetch each exact receipt\/candidate again, before or after research/);
  assert.match(manualPrompt,/Do not reread the manifest, candidate or receipt before publication in issue mode/);
  assert.match(manualPrompt,/drainer rechecks exact authority and slot on the actual candidate commit/);
  assert.match(manualPrompt,/multiple matches are not a reason to stop the whole run/);
  assert.match(manualPrompt,/Do not emit whole tool objects/);
  assert.match(manualPrompt,/On unchanged source SHA do not fetch full source again/);
  assert.match(manualPrompt,/Fresh external research/i);
  assert.match(manualPrompt,/No nineteenth property/);
  assert.match(manualPrompt,/No write retries/);
  assert.match(manualPrompt,/one active owner-launched R06 chat at a time/i);
  assert.match(manualPrompt,/Legacy direct route/);
  assert.match(manualPrompt,/Recheck current manifest before create_file/);
});

test('manual R06 compact census allows forty new unique submissions after duplicate-heavy prior tickets',async()=>{
  // Synthetic transport-only fixture; no semantic research or live writes.
  const old=Array.from({length:95},(_,i)=>censusRow(900-i,String(i%41+1)));
  const pages=Array.from({length:Math.ceil(old.length/30)},(_,i)=>old.slice(i*30,i*30+30));
  const initial=await manualDelta(censusFetcher(pages),SNAP,prepareDate);
  const known=new Set(Object.keys(initial.matches));
  assert.equal(known.size,41);
  assert.equal(Object.values(initial.matches).flat().length,95);
  const traversal=Array.from({length:100},(_,i)=>String(i+1));
  const written=[];
  for(const id of traversal){
    if(known.has(id))continue;
    // Publication guard discovers an additional prior ticket for item 42.
    const delta=await manualDelta(censusFetcher([id==='42'?[censusRow(901,'42')]:[]]),SNAP,prepareDate,initial.cursor);
    for(const seen of Object.keys(delta.matches))known.add(seen);
    if(known.has(id))continue;
    known.add(id);
    written.push(id);
    if(written.length===40)break;
  }
  assert.equal(written.length,40);
  assert.equal(new Set(written).size,40);
  assert.deepEqual(written,Array.from({length:40},(_,i)=>String(i+43)));
});


const PIN='d'.repeat(40);
const RECEIPT_DIR='data/control/dossier_v3/accepted', CANDIDATE_DIR='data/ai_inbox/dossier_v3';
function slotFetcher(byPath, seen=[]) {
  return async ({url})=>{
    const u=new URL(url);
    const prefix='/repos/kentrap2011-hub/steam-kz-deals-2/';
    assert.ok(u.pathname.startsWith(prefix));
    const key=u.pathname.slice(prefix.length);
    if(key.startsWith('contents/'))assert.equal(u.searchParams.get('ref'),PIN);
    seen.push(key);
    if(!(key in byPath))throw Error('unexpected GET '+key);
    const value=byPath[key];
    if(value instanceof Error)throw value;
    return {result:{content:JSON.stringify(value)}};
  };
}
test('manual R06 pinned startup census blocks legacy direct files and receipts without fetching their contents',async()=>{
  const seen=[];
  const raw='old content must not enter the model';
  const slots=await manualSlots(slotFetcher({
    ['contents/'+RECEIPT_DIR]:[{name:filename('1'),body:raw},{name:'App_9--'+'b'.repeat(64)+'.json'},{name:filename('1')}],
    ['contents/'+CANDIDATE_DIR]:[{name:filename('2')},{name:'README.md'},{name:filename('3'),type:'symlink'}],
  },seen),PIN,SNAP);
  assert.deepEqual(slots,{receipts:['1'],candidates:['2','3']});
  assert.equal(seen.length,2);
  assert.ok(!JSON.stringify(slots).includes(raw));
  // Existing slots plus the live ticket guard must skip even a not-yet-materialized candidate.
  const delta=await manualDelta(censusFetcher([[censusRow(501,'4')]]),SNAP,prepareDate);
  const known=new Set([...slots.receipts,...slots.candidates,...Object.keys(delta.matches)]);
  assert.deepEqual(['1','2','3','4','5','6'].filter(id=>!known.has(id)),['5','6']);
});
test('manual R06 full slot directory uses exact pinned nonrecursive tree and fails closed if truncated',async()=>{
  const tree='a'.repeat(40);
  const big=Array.from({length:1000},(_,i)=>({name:filename(String(i+1))}));
  const routes={
    ['contents/'+RECEIPT_DIR]:big,
    'contents/data/control/dossier_v3':[{path:RECEIPT_DIR,type:'dir',sha:tree}],
    ['git/trees/'+tree]:{truncated:false,tree:[...big.map(x=>({path:x.name})),{path:filename('1001')}]},
    ['contents/'+CANDIDATE_DIR]:[],
  };
  const seen=[];
  const result=await manualSlots(slotFetcher(routes,seen),PIN,SNAP);
  assert.equal(result.receipts.length,1001);
  assert.ok(result.receipts.includes('1001'));
  assert.equal(seen.length,4);
  await assert.rejects(manualSlots(slotFetcher({...routes,['git/trees/'+tree]:{truncated:true,tree:[]}}),PIN,SNAP),/Incomplete slot tree/);
  await assert.rejects(manualSlots(slotFetcher({...routes,['contents/'+RECEIPT_DIR]:{message:'404'}}),PIN,SNAP),/Invalid slot directory/);
  await assert.rejects(manualSlots(slotFetcher({...routes,['contents/'+CANDIDATE_DIR]:new Error('RemoteProtocolError')}),PIN,SNAP),/RemoteProtocolError/);
  await assert.rejects(manualSlots(slotFetcher(routes), 'main', SNAP),/Invalid pinned/);
});


const SOURCE_PATH='data/production/pre_ai/taste_steam_review_dossier_work.json';
const VIEW_PATH='data/production/pre_ai/dossier_v3_manual_work.json';
const GUARD_PATH='data/production/pre_ai/dossier_v3_manual_external_eligibility.json';
const SOURCE_SHA='1'.repeat(40), VIEW_SHA='2'.repeat(40), GUARD_SHA='3'.repeat(40);
function gateFixture(n=100) {
  const rows=Array.from({length:n},(_,i)=>({appid:String(i+1),title:'Game '+(i+1)}));
  const manifest={schema:'TASTE-STEAM-REVIEW-DOSSIER-WORK-V2',schema_version:2,status:'work_required',
    snapshot_id:SNAP,prepared_for_date:prepareDate,items:rows,prepared_required_items:rows};
  const projection={schema:'DOSSIER-V3-MANUAL-WORK-V1',owner:'github_control_plane',
    source_manifest_blob_sha:SOURCE_SHA,snapshot_id:SNAP,source_required_count:n,work_count:n,
    status:'work_required',ordered_items:rows,external_eligibility_sha256:'e'.repeat(64)};
  const guard={schema:'DOSSIER-V3-MANUAL-EXTERNAL-ELIGIBILITY-V1',source_manifest_blob_sha:SOURCE_SHA,
    snapshot_id:SNAP,external_eligibility_sha256:projection.external_eligibility_sha256};
  return {manifest,projection,guard};
}
function gateConnector(f,{pin=PIN,marker=true,tickets=[],receipts=[],candidates=[]}={}) {
  const seen=[];
  const files={[SOURCE_PATH]:[SOURCE_SHA,f.manifest],[VIEW_PATH]:[VIEW_SHA,f.projection],[GUARD_PATH]:[GUARD_SHA,f.guard]};
  const response=(x,sha)=>({result:{content:JSON.stringify(x),...(sha?{sha}:{})}});
  const fetch=async ({url})=>{
    const u=new URL(url), key=u.pathname.split('/repos/kentrap2011-hub/steam-kz-deals-2/')[1];
    seen.push(key);
    if(key==='branches/main')return response({commit:{sha:pin}});
    if(key==='contents/data/production/pre_ai'){
      assert.ok([pin,'main'].includes(u.searchParams.get('ref')));
      return response(Object.entries(files).filter(([p])=>marker||p!==GUARD_PATH).map(([path,[sha]])=>({path,sha,type:'file'})));
    }
    if(key==='contents/'+RECEIPT_DIR)return response(receipts.map(id=>({name:filename(id)})));
    if(key==='contents/'+CANDIDATE_DIR)return response(candidates.map(id=>({name:filename(id)})));
    if(key==='issues')return response(tickets);
    throw Error('unexpected GET '+key);
  };
  const fetchFile=async ({path,ref})=>{
    assert.equal(ref,pin);seen.push(path);
    assert.ok(path in files);
    const [sha,x]=files[path];return response(x,sha);
  };
  return {fetch,fetchFile,seen};
}
test('executable START checks all rows before emitting a compact eligible window',async()=>{
  const f=gateFixture(100);
  const a=gateConnector(f,{tickets:[censusRow(501,'3')],receipts:['1'],candidates:['2']});
  const first=await manualStart(a.fetch,a.fetchFile);
  assert.equal(first.gate,'PASS');
  assert.equal(first.sourceCount,100);
  assert.equal(first.eligibleCount,97);
  assert.equal(first.windowCount,64);
  assert.equal(first.guardUsable,true);
  assert.equal(first.orderedItems[0][0],'4');
  assert.equal(first.orderedItems.at(-1)[0],'67');
  assert.equal(first.nextIndex,67);
  assert.ok(JSON.stringify(first).length<5000);
  assert.equal(a.seen.filter(x=>x===SOURCE_PATH).length,1);
  assert.equal(a.seen.filter(x=>x===VIEW_PATH).length,1);
  const second=await manualStart(a.fetch,a.fetchFile,{pin:PIN,offset:first.nextIndex});
  assert.equal(second.orderedItems[0][0],'68');
  assert.equal(second.nextIndex,null);
  assert.equal(second.windowCount,33);
  // A mismatch beyond the compact output window still fails the whole gate.
  const broken=gateFixture(100);
  broken.projection.ordered_items=broken.projection.ordered_items.map((x,i)=>i===99?{...x,title:'Wrong edition'}:x);
  const bad=gateConnector(broken);
  await assert.rejects(manualStart(bad.fetch,bad.fetchFile),/Projection identity mismatch 100/);
  const duplicate=gateFixture(100);
  duplicate.projection.ordered_items=[...duplicate.projection.ordered_items.slice(0,99),duplicate.projection.ordered_items[0]];
  assert.throws(()=>manualValidate(duplicate.manifest,duplicate.projection,SOURCE_SHA),/duplicate projection/);
});
test('normal own projection churn never triggers a full read with verified external marker',async()=>{
  const f=gateFixture();
  const a=gateConnector(f);
  const state=await manualStart(a.fetch,a.fetchFile);
  const changed={sourceSha:SOURCE_SHA,projectionSha:'4'.repeat(40),guardSha:GUARD_SHA};
  assert.equal(needsRefresh(changed,state),false);
  assert.equal(fastHelpers.r06NeedsRefresh(changed,state),false);
  assert.equal(needsRefresh({...changed,guardSha:'5'.repeat(40)},state),true);
  assert.equal(needsRefresh({...changed,sourceSha:'6'.repeat(40)},state),true);
  assert.equal(needsRefresh({...changed,guardSha:null},state),true);
  const absent=gateConnector(f,{marker:false});
  const fallback=await manualStart(absent.fetch,absent.fetchFile);
  assert.equal(fallback.guardUsable,false);
  assert.equal(needsRefresh({...changed,guardSha:null},fallback),true);
  const invalid=gateFixture();
  invalid.guard.external_eligibility_sha256='f'.repeat(64);
  const bad=gateConnector(invalid);
  const invalidState=await manualStart(bad.fetch,bad.fetchFile);
  assert.equal(invalidState.guardUsable,false);
  assert.equal(needsRefresh(changed,invalidState),true);
  assert.equal(needsRefresh({sourceSha:SOURCE_SHA,projectionSha:VIEW_SHA,guardSha:GUARD_SHA},invalidState),false);
  assert.equal(fastHelpers.readLiveTicketDelta.toString(),manualDelta.toString());
  assert.equal(fastHelpers.readR06Metadata.toString(),manualMetadata.toString());
  assert.equal(fastHelpers.r06NeedsRefresh.toString(),needsRefresh.toString());
});
test('exceptional refresh validates fresh scope and returns only exclusions from original frozen order',async()=>{
  const old=gateFixture(5), cur=gateFixture(5);
  cur.projection.ordered_items=cur.projection.ordered_items.filter(x=>x.appid!=='2');
  cur.projection.work_count=4;
  const newPin='9'.repeat(40),a=gateConnector(old),b=gateConnector(cur,{pin:newPin});
  const fetch=({url})=>new URL(url).searchParams.get('ref')===PIN?a.fetch({url}):b.fetch({url});
  const fetchFile=x=>x.ref===PIN?a.fetchFile(x):b.fetchFile(x);
  assert.deepEqual((await manualRefresh(fetch,fetchFile,PIN)).excludedIds,['2']);
  cur.manifest.snapshot_id='8'.repeat(64);
  cur.projection.snapshot_id=cur.manifest.snapshot_id;
  cur.guard.snapshot_id=cur.manifest.snapshot_id;
  await assert.rejects(manualRefresh(fetch,fetchFile,PIN),/snapshot\/identity\/order changed/);
});

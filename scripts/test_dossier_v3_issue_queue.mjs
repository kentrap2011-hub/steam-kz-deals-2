import {test} from 'node:test';
import assert from 'node:assert/strict';
import {drainQueue,parseTicket,FIELD_NAMES} from './dossier_v3_issue_queue.mjs';
const SNAP='a'.repeat(64), SH0='1'.repeat(40), SH1='2'.repeat(40);
function table(appid,title) {
  const t={};
  for(const key of FIELD_NAMES)t[key]='field '+key;
  return {...t,title,steam_appid:appid,original_work_year:2020,target_edition_year:2020};
}
function issue(number,appid,title,other={}) {
  return {number,title:'[DOSSIER-V3] App_'+appid+'--'+SNAP,
    body:JSON.stringify(table(appid,title)),user:{login:'kentrap2011-hub'},...other};
}
function manifest() {
  const items=[{appid:'11',title:'Game 11'},{appid:'22',title:'Game 22'},{appid:'33',title:'Game 33'}];
  return {schema:'TASTE-STEAM-REVIEW-DOSSIER-WORK-V2',schema_version:2,
    snapshot_id:SNAP,items,prepared_required_items:items};
}
function harness(issues,{failBlobFor=[],raceOnce=false,failDispatch=false,failedMain=false}={}) {
  const files=new Map([
    ['config/dossier_v3_issue_queue_contract.json',JSON.stringify({
      contract:'DOSSIER-V3-GITHUB-ISSUE-QUEUE-V1',owner:'github_control_plane',
      status:'authorized',activation_enabled:true})],
    ['data/production/pre_ai/taste_steam_review_dossier_work.json',JSON.stringify(manifest())]
  ]);
  let main=SH0,seq=0;
  const blobs=new Map(),trees=new Map(),commits=new Map(),events=[];
  const file=path=>files.has(path)
    ? {data:{type:'file',encoding:'base64',content:Buffer.from(files.get(path),'utf8').toString('base64')}}
    : Object.assign(Error('Not found'),{status:404});
  const github={
    paginate:async fn=>issues.filter(x=>x.state!=='closed'),
    rest:{
      repos:{getContent:async ({path})=>{const x=file(path);if(x instanceof Error)throw x;return x;}},
      issues:{
        listForRepo:()=>{},
        createComment:async ({issue_number})=>events.push({op:'comment',issue_number}),
        update:async ({issue_number,state})=>{
          issues.find(x=>x.number===issue_number).state=state;events.push({op:'close',issue_number});}
      },
      git:{
        getRef:async ()=>({data:{object:{sha:main}}}),
        getCommit:async ()=>({data:{tree:{sha:'4'.repeat(40)}}}),
        createBlob:async ({content})=>{
          const parsed=JSON.parse(content);
          if(failBlobFor.includes(parsed.steam_appid))throw Error('injected blob failure');
          const sha=(++seq).toString(16).padStart(40,'0');
          blobs.set(sha,content);return {data:{sha}};
        },
        createTree:async ({tree})=>{
          const sha=(++seq).toString(16).padStart(40,'0');
          trees.set(sha,tree);return {data:{sha}};
        },
        createCommit:async ({tree,parents})=>{
          const sha=(++seq).toString(16).padStart(40,'0');
          commits.set(sha,{tree,parents});return {data:{sha}};
        },
        updateRef:async ({sha})=>{
          if(raceOnce){raceOnce=false;main=SH1;throw Object.assign(Error('non-fast-forward'),{status:422});}
          if(failedMain)throw Error('main write blocked');
          for(const row of trees.get(commits.get(sha).tree))files.set(row.path,blobs.get(row.sha));
          main=sha;return {data:{}};
        }
      },
      actions:{createWorkflowDispatch:async ()=>{
        if(failDispatch)throw Error('dispatch unavailable');events.push({op:'dispatch'});}}
    }
  };
  return {github,issues,files,events};
}
test('exact 18 fields and bound identity',()=>{
  assert.equal(parseTicket(issue(1,'11','Game 11'),manifest()).appid,'11');
  assert.throws(()=>parseTicket(issue(1,'11','Bad'),manifest()),/Title and AppID/);
  assert.throws(()=>parseTicket(issue(1,'11','Game 11',{body:'{}'}),manifest()),/18 fields/);
  assert.throws(()=>parseTicket(issue(1,'11','Game 11',{user:{login:'stranger'}}),manifest()),/Unauthorized/);
});
test('bad first ticket does not stop valid later ticket',async()=>{
  const h=harness([issue(1,'11','Bad'),issue(2,'22','Game 22')]);
  const r=await drainQueue(h.github);
  assert.deepEqual(r.submitted.map(x=>x.appid),['22']);
  assert.equal(r.rejected.length,1);
  assert.equal(h.issues.every(x=>x.state==='closed'),true);
  assert.equal(h.events.filter(x=>x.op==='dispatch').length,1);
});
test('first Git blob failure does not block later candidate',async()=>{
  const h=harness([issue(1,'11','Game 11'),issue(2,'22','Game 22')],{failBlobFor:['11']});
  const r=await drainQueue(h.github);
  assert.deepEqual(r.submitted.map(x=>x.appid),['22']);
  assert.equal(r.failed.length,1);
  assert.equal(h.issues.every(x=>x.state==='closed'),true);
});
test('non-fast-forward CAS reconstructs on current main',async()=>{
  const h=harness([issue(1,'11','Game 11')],{raceOnce:true});
  const r=await drainQueue(h.github);
  assert.equal(r.submitted.length,1);
  assert.equal(r.dispatch,'requested');
});
test('persistent global Git failure preserves pending issues',async()=>{
  const h=harness([issue(1,'11','Game 11'),issue(2,'22','Game 22')],{failedMain:true});
  const r=await drainQueue(h.github);
  assert.equal(r.status,'blocked_main_write');
  assert.equal(r.submitted.length,0);
  assert.equal(h.issues.every(x=>x.state!=='closed'),true);
});
test('failed writer dispatch preserves submitted ticket for recovery',async()=>{
  const h=harness([issue(1,'11','Game 11')],{failDispatch:true});
  const r=await drainQueue(h.github);
  assert.equal(r.submitted.length,1);
  assert.equal(r.dispatch,'failed');
  assert.equal(h.issues[0].state,undefined);
});
test('conflicting candidate remains immutable, later file delivered',async()=>{
  const h=harness([issue(1,'11','Game 11'),issue(2,'22','Game 22')]);
  const path='data/ai_inbox/dossier_v3/App_11--'+SNAP+'.json';
  h.files.set(path,JSON.stringify({...table('11','Game 11'),negatives:'someone else'}));
  const r=await drainQueue(h.github);
  assert.equal(r.rejected.length,1);
  assert.deepEqual(r.submitted.map(x=>x.appid),['22']);
  assert.ok(h.files.get(path).includes('someone else'));
});

test('empty drain re-wakes canonical writer after pending-run coalescing',async()=>{
  const h=harness([]);
  const r=await drainQueue(h.github);
  assert.equal(r.status,'empty');
  assert.equal(r.dispatch,'requested');
  assert.equal(h.events.filter(x=>x.op==='dispatch').length,1);
});

test('all bad issues still wake canonical intake for earlier delivered files',async()=>{
  const h=harness([issue(1,'11','Wrong title')]);
  const r=await drainQueue(h.github);
  assert.equal(r.status,'per_item_failures');
  assert.equal(r.rejected.length,1);
  assert.equal(r.dispatch,'requested');
});

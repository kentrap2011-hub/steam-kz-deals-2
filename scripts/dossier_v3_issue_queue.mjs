/* GitHub-owned Dossier V3 issue transport. Never selects semantic scope.
   Failed items do not block later items. Only GitHub Actions writes main. */
export const FIELD_NAMES = [
  'title','steam_appid','original_work_year','target_edition_year',
  'edition_scope','game_concept','gameplay_mechanics_and_feel','positives',
  'negatives','progression_and_upgrades','difficulty_and_accessibility',
  'game_modes_and_coop','structure_and_pacing','length_variety_replay',
  'technical_and_localization','conflicting_views',
  'additional_nuances_and_unknowns','optional_source_links'
];
const OWNER='kentrap2011-hub', REPO='steam-kz-deals-2';
const CONTRACT='config/dossier_v3_issue_queue_contract.json';
const MANIFEST='data/production/pre_ai/taste_steam_review_dossier_work.json';
const INBOX='data/ai_inbox/dossier_v3/';
const RECEIPT='data/control/dossier_v3/accepted/';
const TITLE=/^\[DOSSIER-V3\] App_([1-9][0-9]*)--([a-f0-9]{64})$/;
const SHA40=/^[a-f0-9]{40}$/;
const SHA64=/^[a-f0-9]{64}$/;
async function get(github,path,ref='main') {
  try {
    const {data}=await github.rest.repos.getContent({owner:OWNER,repo:REPO,path,ref});
    if(!data || Array.isArray(data) || data.type!=='file' ||
       data.encoding!=='base64' || typeof data.content!=='string')
      throw Error('Unsupported or oversized GitHub content');
    return Buffer.from(data.content.replace(/\s/g,''),'base64').toString('utf8');
  } catch(e) {if(e.status===404)return null;throw e;}
}
async function head(github) {
  const {data}=await github.rest.git.getRef({owner:OWNER,repo:REPO,ref:'heads/main'});
  if(!SHA40.test(data.object?.sha||''))throw Error('Missing current main HEAD');
  return data.object.sha;
}
async function currentManifest(github,ref) {
  const raw=await get(github,MANIFEST,ref);
  if(!raw)throw Error('Missing owner manifest');
  const m=JSON.parse(raw);
  if(m.schema!=='TASTE-STEAM-REVIEW-DOSSIER-WORK-V2' || m.schema_version!==2 ||
     !SHA64.test(m.snapshot_id||'') || !Array.isArray(m.items) ||
     !Array.isArray(m.prepared_required_items))throw Error('Invalid owner manifest');
  return m;
}
function once(a,id,title) {
  return a.filter(x=>x && String(x.appid)===id && x.title===title).length===1;
}
export function parseTicket(issue,manifest) {
  if(issue.pull_request || issue.user?.login!==OWNER)throw Error('Unauthorized issue author');
  const match=TITLE.exec(issue.title||'');
  if(!match)throw Error('Invalid issue title');
  const [,appid,snapshot]=match;
  if(snapshot!==manifest.snapshot_id)throw Error('Stale issue snapshot');
  let table;
  try {table=JSON.parse(issue.body||'');} catch {throw Error('Invalid JSON issue body');}
  if(!table || Array.isArray(table) || typeof table!=='object' ||
     Object.keys(table).length!==18 || FIELD_NAMES.some(f=>!Object.hasOwn(table,f)))
    throw Error('Expected exactly 18 fields');
  if(table.steam_appid!==appid || typeof table.title!=='string' || !table.title ||
     !once(manifest.items,appid,table.title) ||
     !once(manifest.prepared_required_items,appid,table.title))
    throw Error('Title and AppID do not match GitHub-issued work');
  for(const name of FIELD_NAMES.filter(x=>x!=='original_work_year'&&x!=='target_edition_year'))
    if(typeof table[name]!=='string')throw Error('Invalid string field '+name);
  for(const name of ['original_work_year','target_edition_year'])
    if(!Number.isInteger(table[name]) || table[name]<1950 || table[name]>2200)
      throw Error('Unresolved year '+name);
  return {issue,appid,snapshot,table,
    path:INBOX+'App_'+appid+'--'+snapshot+'.json',
    content:JSON.stringify(table,null,2)+'\n'};
}
export function relevantTickets(issues) {
  return issues.filter(x=>!x.pull_request && x.user?.login===OWNER &&
     TITLE.test(x.title||'')).sort((a,b)=>a.number-b.number);
}
async function status(github,item,ref) {
  if(await get(github,RECEIPT+item.path.split('/').pop(),ref)!==null)return 'accepted';
  const existing=await get(github,item.path,ref);
  if(existing===null)return 'new';
  return existing===item.content?'existing':'collision';
}
async function finish(github,result,issue,state,detail) {
  try {
    await github.rest.issues.createComment({owner:OWNER,repo:REPO,issue_number:issue.number,
      body:'Dossier V3 transport: '+state+'. '+String(detail||'').slice(0,480)+
      '\nThis is not canonical acceptance or a Deep verdict.'});
    await github.rest.issues.update({owner:OWNER,repo:REPO,issue_number:issue.number,state:'closed'});
  } catch(e) {result.errors.push({issue:issue.number,phase:'record_outcome',error:String(e.message||e)});}
}
async function ensureWriterWake(github,r) {
  // GitHub Actions concurrency has only one pending slot. A newer issue-drain
  // run may replace a waiting ingest run, so EVERY active drain re-wakes intake
  // (even when no open tickets remain). The last drain restores liveness.
  try {
    await github.rest.actions.createWorkflowDispatch({owner:OWNER,repo:REPO,
      workflow_id:'ingest-dossier-v3.yml',ref:'main'});
    r.dispatch='requested';
  } catch(e) {
    r.dispatch='failed';r.errors.push({phase:'dispatch',error:String(e.message||e)});
  }
}
export async function drainQueue(github,{maxCasAttempts=3}={}) {
  const r={submitted:[],already_submitted:[],accepted:[],rejected:[],failed:[],errors:[],dispatch:'none'};
  const raw=await get(github,CONTRACT);
  if(!raw)throw Error('Missing queue policy');
  const policy=JSON.parse(raw);
  if(policy.contract!=='DOSSIER-V3-GITHUB-ISSUE-QUEUE-V1' ||
     policy.owner!=='github_control_plane' || policy.status!=='authorized' ||
     policy.activation_enabled!==true) {r.status='inactive';return r;}
  const issues=await github.paginate(github.rest.issues.listForRepo,
    {owner:OWNER,repo:REPO,state:'open',sort:'created',direction:'asc',per_page:100});
  const tickets=relevantTickets(issues);
  r.total_open=tickets.length;
  if(!tickets.length){await ensureWriterWake(github,r);r.status='empty';return r;}
  const originalHead=await head(github);
  const manifest=await currentManifest(github,originalHead);
  const prepared=[],seen=new Set();
  for(const issue of tickets) {
    let item;
    try {
      item=parseTicket(issue,manifest);
      if(seen.has(item.path))throw Error('Duplicate issue for exact candidate');
      seen.add(item.path);
    } catch(e) {
      r.rejected.push({issue:issue.number,reason:String(e.message||e)});
      await finish(github,r,issue,'rejected_validation',e.message);
      continue;
    }
    try {
      const current=await status(github,item,originalHead);
      if(current==='new') {
        const {data}=await github.rest.git.createBlob({owner:OWNER,repo:REPO,
          content:item.content,encoding:'utf-8'});
        if(!SHA40.test(data.sha||''))throw Error('Missing valid Git blob');
        item.blob=data.sha;
      }
      prepared.push(item);
    } catch(e) {
      r.failed.push({issue:issue.number,reason:String(e.message||e)});
      await finish(github,r,issue,'transport_failed',e.message);
    }
  }
  if(!prepared.length){await ensureWriterWake(github,r);r.status='per_item_failures';return r;}
  const committed=[],existing=[],collisions=[];
  let work=prepared,pushed=false;
  for(let attempt=1;attempt<=maxCasAttempts && work.length;attempt++) {
    const base=await head(github);
    const m=await currentManifest(github,base);
    const fresh=[];
    for(const item of work) {
      try {
        if(item.snapshot!==m.snapshot_id ||
           !once(m.items,item.appid,item.table.title) ||
           !once(m.prepared_required_items,item.appid,item.table.title)) {
          r.rejected.push({issue:item.issue.number,reason:'Stale GitHub work identity'});
          await finish(github,r,item.issue,'rejected_stale','Assignment changed before write');
          continue;
        }
        const current=await status(github,item,base);
        if(current==='collision'){collisions.push(item);continue;}
        if(current==='accepted'||current==='existing'){existing.push({...item,current});continue;}
        if(!item.blob) {
          const generated=await github.rest.git.createBlob({owner:OWNER,repo:REPO,
            content:item.content,encoding:'utf-8'});
          if(!SHA40.test(generated.data.sha||''))throw Error('Missing Git blob after reread');
          item.blob=generated.data.sha;
        }
        fresh.push(item);
      } catch(e) {
        r.failed.push({issue:item.issue.number,reason:String(e.message||e)});
        await finish(github,r,item.issue,'transport_failed',e.message);
      }
    }
    if(!fresh.length){pushed=true;break;}
    try {
      const gitHead=await github.rest.git.getCommit({owner:OWNER,repo:REPO,commit_sha:base});
      const treeSha=gitHead.data.tree?.sha;
      if(!SHA40.test(treeSha||''))throw Error('Missing base tree');
      const tree=await github.rest.git.createTree({owner:OWNER,repo:REPO,
        base_tree:treeSha,tree:fresh.map(x=>({path:x.path,mode:'100644',type:'blob',sha:x.blob}))});
      const commit=await github.rest.git.createCommit({owner:OWNER,repo:REPO,
        parents:[base],tree:tree.data.sha,
        message:'data(v3): enqueue '+fresh.length+' durable issue candidates'});
      await github.rest.git.updateRef({owner:OWNER,repo:REPO,ref:'heads/main',
        sha:commit.data.sha,force:false});
      committed.push(...fresh);r.commit=commit.data.sha;pushed=true;break;
    } catch(e) {
      if(attempt===maxCasAttempts) {
        r.errors.push({phase:'main_cas',attempt,error:String(e.message||e)});break;
      }
      const newHead=await head(github);
      if(newHead===base){r.errors.push({phase:'git_writer',error:String(e.message||e)});break;}
      // Actual non-fast-forward: rebuild against new manifest and candidate slots.
      work=fresh;
    }
  }
  for(const item of collisions) {
    r.rejected.push({issue:item.issue.number,reason:'Candidate slot occupied by different bytes'});
    await finish(github,r,item.issue,'rejected_collision','Never overwrite existing candidate');
  }
  if(!pushed){r.status='blocked_main_write';return r;}
  // GITHUB_TOKEN pushes never trigger ordinary push workflows. Dispatch the
  // existing canonical V3 intake through the explicitly supported exception.
  await ensureWriterWake(github,r);
  for(const item of committed) {
    r.submitted.push({issue:item.issue.number,appid:item.appid,path:item.path});
    if(r.dispatch==='requested')await finish(github,r,item.issue,'candidate_submitted','Commit '+r.commit);
  }
  for(const item of existing) {
    if(item.current==='existing')r.already_submitted.push(item.issue.number);
    else r.accepted.push(item.issue.number);
    if(item.current==='accepted'||r.dispatch==='requested')
      await finish(github,r,item.issue,item.current,'No overwrite; GitHub receipt is authoritative');
  }
  r.status=r.errors.length?'partial_with_errors':'submitted_or_reconciled';
  return r;
}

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
     (x.title||'').startsWith('[DOSSIER-V3]')).sort((a,b)=>a.number-b.number);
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

function recordFailure(result,issue,phase,error) {
  result.failed.push({issue:issue.number,phase,reason:String(error?.message||error).slice(0,320)});
}

/** A single item never owns the fate of later items. Only terminal invalid
 * identity/collision closes its issue; ambiguous GitHub write keeps it open.
 * Return "submitted", "existing", "accepted", "collision", "stale", "failed".
 */
async function persistOne(github,item,{maxCasAttempts=3}={}) {
  for(let attempt=1;attempt<=maxCasAttempts;attempt++) {
    let base,manifest,where;
    try {
      base=await head(github);
      manifest=await currentManifest(github,base);
      if(item.snapshot!==manifest.snapshot_id ||
         !once(manifest.items,item.appid,item.table.title) ||
         !once(manifest.prepared_required_items,item.appid,item.table.title))
        return {state:'stale',reason:'Current GitHub-issued work identity changed'};
      where=await status(github,item,base);
      if(where!=='new')return {state:where};
    } catch(e) {
      // Uncertain reads must not turn into a fatal global error.
      if(attempt===maxCasAttempts)return {state:'failed',reason:String(e.message||e)};
      continue;
    }
    try {
      // Idempotence is provided by exact create-only candidate path, not issue ID.
      const blob=await github.rest.git.createBlob({
        owner:OWNER,repo:REPO,content:item.content,encoding:'utf-8'});
      if(!SHA40.test(blob.data?.sha||''))throw Error('Missing Git blob SHA');
      const parent=await github.rest.git.getCommit({
        owner:OWNER,repo:REPO,commit_sha:base});
      if(!SHA40.test(parent.data.tree?.sha||''))throw Error('Missing Git tree');
      const tree=await github.rest.git.createTree({
        owner:OWNER,repo:REPO,base_tree:parent.data.tree.sha,
        tree:[{path:item.path,mode:'100644',type:'blob',sha:blob.data.sha}]});
      if(!SHA40.test(tree.data?.sha||''))throw Error('Missing new Git tree');
      const commit=await github.rest.git.createCommit({
        owner:OWNER,repo:REPO,
        message:'data(v3): queue independent App '+item.appid,
        parents:[base],tree:tree.data.sha});
      if(!SHA40.test(commit.data?.sha||''))throw Error('Missing new commit SHA');
      // Non-force update is an atomic compare against current branch ancestry.
      await github.rest.git.updateRef({
        owner:OWNER,repo:REPO,ref:'heads/main',sha:commit.data.sha,force:false});
      return {state:'submitted',sha:commit.data.sha};
    } catch(e) {
      // A ref move may have succeeded before a timeout. Next iteration first
      // rereads the exact Git slot and reconciles; never blindly overwrite.
      if(attempt===maxCasAttempts)return {state:'failed',reason:String(e.message||e)};
    }
  }
  return {state:'failed',reason:'Bounded write attempts exhausted'};
}

/** Run from an owner issue event or explicit workflow_dispatch only.
 * Tickets stay open through canonical intake. No ChatGPT schedule is touched.
 */
export async function drainQueue(github,{maxCasAttempts=3}={}) {
  const r={status:'inactive',submitted:[],existing:[],accepted:[],
    rejected:[],failed:[],errors:[],queued:0};
  const policyRaw=await get(github,CONTRACT);
  if(!policyRaw)throw Error('Missing issue transport contract');
  const policy=JSON.parse(policyRaw);
  if(policy.contract!=='DOSSIER-V3-GITHUB-ISSUE-QUEUE-V1' ||
     policy.owner!=='github_control_plane' ||
     policy.status!=='authorized' || policy.activation_enabled!==true)
    return r;
  r.status='active';
  const issues=await github.paginate(github.rest.issues.listForRepo,{
    owner:OWNER,repo:REPO,state:'open',sort:'created',direction:'asc',per_page:100});
  const tickets=relevantTickets(issues);
  r.queued=tickets.length;
  if(!tickets.length)return r;
  // Read fresh at each item. A malformed first issue must not hide a valid next.
  const seen=new Set();
  for(const issue of tickets) {
    let item;
    try {
      const current=await head(github);
      const manifest=await currentManifest(github,current);
      item=parseTicket(issue,manifest);
      if(seen.has(item.path))throw Error('Duplicate open issue for exact candidate path');
      seen.add(item.path);
    } catch(e) {
      if(/Invalid issue title|Invalid JSON issue body|Expected exactly 18 fields|Unauthorized issue author|Invalid string field|Unresolved year|Title and AppID|Duplicate open issue|Stale issue snapshot/.test(String(e.message||e))) {
        r.rejected.push({issue:issue.number,reason:String(e.message||e)});
        await finish(github,r,issue,'rejected_validation',e.message);
      } else {
        recordFailure(r,issue,'preflight',e);
      }
      continue;
    }
    let outcome;
    try {outcome=await persistOne(github,item,{maxCasAttempts});}
    catch(e){outcome={state:'failed',reason:String(e.message||e)};}
    if(outcome.state==='submitted')
      r.submitted.push({issue:issue.number,appid:item.appid,path:item.path,sha:outcome.sha});
    else if(outcome.state==='existing')
      r.existing.push({issue:issue.number,appid:item.appid,path:item.path});
    else if(outcome.state==='accepted')
      r.accepted.push({issue:issue.number,appid:item.appid,path:item.path});
    else if(outcome.state==='collision' || outcome.state==='stale') {
      r.rejected.push({issue:issue.number,reason:outcome.reason||outcome.state});
      await finish(github,r,issue,outcome.state,'Exact slot cannot be overwritten');
    } else recordFailure(r,issue,'main_write',outcome.reason||'Unknown transport error');
    // No failure here stops traversal of the remaining owner-issued items.
  }
  r.status=r.failed.length?'partial_with_pending':'drained';
  return r;
}

/** Execute only after the canonical Python writer has completed and pushed.
 * Close accepted tickets by immutable receipt; leave transient failures open.
 * If writer explicitly rejected a candidate, record its reason and close only
 * that item. Never misrepresent a submitted file as canonical acceptance.
 */
export async function finalizeQueue(github,writer) {
  const result={accepted:[],rejected:[],pending:[],errors:[]};
  const issues=await github.paginate(github.rest.issues.listForRepo,{
    owner:OWNER,repo:REPO,state:'open',sort:'created',direction:'asc',per_page:100});
  const tickets=relevantTickets(issues);
  const receipts=new Set();
  const rejected=new Map();
  for(const item of writer?.rejected||[])if(item.path)rejected.set(item.path,item.reason||'GitHub validation rejected');
  for(const issue of tickets) {
    const match=TITLE.exec(issue.title||'');
    if(!match)continue;
    const filename='App_'+match[1]+'--'+match[2]+'.json';
    const candidatePath=INBOX+filename;
    const receiptPath=RECEIPT+filename;
    try {
      const receipt=await get(github,receiptPath,'main');
      if(receipt!==null) {
        const doc=JSON.parse(receipt);
        if(doc.status!=='github_canonical_writer_published' ||
           doc.appid!==match[1] || doc.snapshot_id!==match[2])
          throw Error('Receipt identity/status mismatch');
        receipts.add(issue.number);
        result.accepted.push(issue.number);
        await finish(github,result,issue,'accepted_receipt_exists',
          'Canonical receipt: '+receiptPath);
      } else if(rejected.has(candidatePath)) {
        const reason=rejected.get(candidatePath);
        result.rejected.push({issue:issue.number,reason});
        await finish(github,result,issue,'rejected_canonical',reason);
      } else {
        result.pending.push(issue.number);
      }
    } catch(e) {
      result.errors.push({issue:issue.number,phase:'finalize',error:String(e.message||e)});
      result.pending.push(issue.number);
    }
  }
  return result;
}

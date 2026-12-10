// Read-only synthetic journal integration with the actual Code Mode bridge.
const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const {directResume:d,buildResumePlan,exportResumePlan}=require("./deep_lite_resume_bridge.js");
const {assembleReady}=require("./deep_lite_resume_pack.cjs");
const clone=x=>JSON.parse(JSON.stringify(x));
const pin="1".repeat(40),nextPin="2".repeat(40),newPin="3".repeat(40);
const h=(s)=>crypto.createHash("sha256").update(s).digest("hex");
const p=h("profile"),manifest=h("manifest");
const anchors=[{anchor_id:"high",fit_points:45,title:"A"},{anchor_id:"low",fit_points:35,title:"B"}];
const item=(i)=>({appid:String(i),item_id:h("item"+i),title:"Игра "+i+" 🎮",
  profile_pin_sha256:p,profile_semantic_sha256:p,dossier_content_sha256:h("dossier"+i),
  dossier_path:"d"+i+".json"});
const makeWork=(items,mid=manifest)=>({contract:"DEEP-LITE-WORK-V1",schema_version:1,active:true,mode:"production_active",
  manual_manifest_id:mid,manual_submission_path:"data/ai_inbox/deep_lite/results/batch_"+mid+".json",
  profile_pin:{contract:"PROGRESSIVE-PROFILE-PIN-V1",pin_sha256:p,profile_identity:{
    repository:"owner/profile",path:"p.json",blob_sha:pin,content_sha256:p,bytes:12}},
  semantic_bindings:{profile_semantic_sha256:p},reference_anchors:anchors,items});
const row=(appid)=>({appid:String(appid),positives:["Ключевой плюс 🎮"],negatives:["Минус"],nuances:[],
  placement_reason:"Персональное сравнение",fit_status:"fit",higher_anchor_id:"high",lower_anchor_id:"low"});
const work=makeWork([item(1),item(2),item(3)]);
const plan=buildResumePlan(work,pin),desc=d.describe(work,pin);
const folder="/Deep-Lite-RESUME/active/"+desc.calibration_key;
const disk=new Map(),history=new Map(),workPins=new Map([[pin,work]]);
let reads=0,checkpointReads=0,workReads=0,writes=0,serial=0;
function store(dir,artifact){
  assert.equal(h(artifact.payload),artifact.sha256);
  assert.equal(Buffer.byteLength(artifact.payload),artifact.bytes);
  const path=dir+"/"+artifact.name;
  assert.ok(!disk.has(path),"no overwrite");
  const file={kind:"file",path,name:artifact.name,file_id:"file_"+(++serial),size_bytes:artifact.bytes,raw:artifact.payload};
  disk.set(path,file);return file;
}
function rawFile(dir,name,raw){
  return store(dir,{name,payload:raw,sha256:h(raw),bytes:Buffer.byteLength(raw)});
}
function saveReady(dir,recipe){
  const read=f=>Buffer.from([...disk.values()].find(z=>z.file_id===f.file_id).raw,"utf8");
  const raw=assembleReady(recipe,read);
  assert.throws(()=>assembleReady(recipe,f=>Buffer.from(read(f).toString("utf8")+"x")),/digest/);
  if(recipe.rows>1)assert.throws(()=>assembleReady({...recipe,files:[...recipe.files].reverse()},read),/digest/);
  return rawFile(dir,recipe.name,raw.toString("utf8"));
}
const list=async q=>{
  const all=[...disk.values()].filter(f=>f.path.startsWith(q.library_path+"/")&&!f.path.slice(q.library_path.length+1).includes("/"));
  // Force pagination and group order independent of checkpoint sequence.
  all.reverse();
  const start=Number(q.cursor||0),end=Math.min(start+2,all.length);
  return {items:all.slice(start,end).map(({raw,...f})=>f),warnings:[],next_cursor:end<all.length?String(end):null};
};
const read=async q=>{
  reads++;assert.ok(q.read.length<=5);
  return {results:q.read.map(x=>{
    const f=[...disk.values()].find(z=>z.file_id===x.ref_id);assert.ok(f);
    if(f.name.includes("checkpoint-"))checkpointReads++;
    const lines=f.raw.slice(0,-1).split("\n"),end=Math.min(lines.length,x.start_line+Math.min(x.max_lines,9)-1);
    return {start_line:x.start_line,end_line:end,total_lines:lines.length,content:lines.slice(x.start_line-1,end)};
  })};
};
const fetchFile=async q=>{
  if(q.path==="data/production/pre_ai/deep_lite_work.json"){
    workReads++;assert.ok(workPins.has(q.ref));return {result:{content:JSON.stringify(workPins.get(q.ref))}};
  }
  if(history.has(q.path))return {result:{content:history.get(q.path)}};
  throw "NOT_FOUND: HTTP 404";
};
const fetch=async q=>{
  const path=decodeURIComponent(q.url.split("&path=")[1].split("&")[0]);
  return {result:{content:history.has(path)?JSON.stringify([{sha:newPin,parents:[{sha:pin}]}]):"[]"}};
};
const create=async q=>{
  writes++;assert.ok(!history.has(q.path));history.set(q.path,q.content);
  return {result:{commit_sha:newPin}};
};
async function add(w,ref,appid,previous_sha,before_key=null,reuse_from=null,target=folder,r=row(appid)){
  const pg=d.page(w,ref,[String(appid)]);
  const artifact=await d.prepare(list,read,fetchFile,{folder:target,desc:pg.descriptor,
    capsule:pg.items[0].capsule,row:r,before_key,previous_sha,reuse_from});
  const f=store(target,artifact);
  const confirmed=await d.confirm(read,{fileId:f.file_id,name:artifact.name,sha256:artifact.sha256,bytes:artifact.bytes});
  assert.equal(confirmed.previous_sha,artifact.sha256);
  return confirmed;
}
async function test(){
  // 306-item plan and Unicode titles: no full-plan transfer, prove first/middle/last.
  const large=makeWork(Array.from({length:306},(_,i)=>item(i+1)));
  const ld=d.describe(large,pin),pg=d.page(large,pin,["1","153","306"]);
  assert.equal(ld.rows,306);assert.ok(JSON.stringify(ld).length<1200);
  assert.ok(!Object.hasOwn(ld,"items"));assert.ok(!Object.hasOwn(pg,"chunk"));
  for(const x of pg.items)assert.equal(d.verifyCapsule(ld,x.capsule).appid,x.work_item.appid);
  const corrupt=clone(pg.items[0].capsule);corrupt.item.title+="x";
  assert.throws(()=>d.verifyCapsule(ld,corrupt),/proof|commitment/);
  const wrong=clone(ld);wrong.anchor_levels.high=44;
  assert.throws(()=>d.verifyCapsule(wrong,pg.items[0].capsule),/descriptor transfer/);
  const badProof=clone(pg.items[2].capsule);badProof.proof.pop();
  assert.throws(()=>d.verifyCapsule(ld,badProof));
  // Save two complete results, then simulate a new process and new main pin.
  const a=await add(work,pin,1,null);
  const dated=[...disk.values()].find(x=>x.file_id===a.file_id);
  assert.match(dated.name,/^\d{4}-\d{2}-\d{2}_\d{2}-\d{2}-\d{2}Z_checkpoint-/);
  // Simulate an existing unprefixed V2 checkpoint alongside new dated files.
  disk.delete(dated.path);dated.name=dated.name.replace(/^.*Z_/,"");dated.path=folder+"/"+dated.name;disk.set(dated.path,dated);
  await assert.rejects(d.seal(list,read,fetchFile,folder,plan),/incomplete/);
  const b=await add(work,pin,2,a.previous_sha,a.input_key);
  await assert.rejects(add(work,pin,1,b.previous_sha),/already completed/);
  await assert.rejects(add(work,pin,3,a.previous_sha),/stale cursor/);
  const repin=clone(work);workPins.set(nextPin,repin);
  const newPlan=buildResumePlan(repin,nextPin);
  workReads=0;
  let j=await d.restore(list,read,fetchFile,folder,newPlan);
  assert.equal(workReads,1,"historical work fetched once per pin");
  let v=d.view(j,newPlan);
  assert.equal(v.restored,2);assert.deepEqual(v.pending_appids,["3"]);
  assert.deepEqual(v.ranked.map(x=>x.row.appid),["2","1"]);
  const selected=await d.readRanked(list,read,folder,v.rank_index.map(x=>x[1]));
  assert.deepEqual(selected.map(x=>x.row.appid),["2","1"]);
  // A damaged checkpoint must never be treated as missing or silently replaced.
  const f=[...disk.values()].find(x=>x.file_id===b.file_id),original=f.raw;
  f.raw=f.raw.replace("Минус","Минyс");
  await assert.rejects(d.restore(list,read,fetchFile,folder,newPlan),/digest|byte count/);
  f.raw=original;
  const c=await add(repin,nextPin,3,b.previous_sha,a.input_key);
  j=await d.restore(list,read,fetchFile,folder,newPlan);v=d.view(j,newPlan);
  assert.deepEqual(v.ranked.map(x=>x.row.appid),["2","3","1"]);
  assert.equal(v.pending_appids.length,0);
  // Migrate old intent-only journals without changing their sealed bytes.
  // Once the full ready file exists, never reread checkpoints to submit.
  const intent=await d.seal(list,read,fetchFile,folder,newPlan);
  assert.ok(intent.bytes<1000);assert.match(intent.name,/^\d{4}-\d{2}-\d{2}_\d{2}-\d{2}-\d{2}Z_intent-/);
  assert.equal(JSON.parse(intent.payload).schema,"DEEP-LITE-RESUME-INTENT-V3");
  // Recover a previously sealed V2 intent byte-for-byte, not as a new selection.
  const legacyIntent=intent.payload.replace("DEEP-LITE-RESUME-INTENT-V3","DEEP-LITE-RESUME-INTENT-V2");
  rawFile(folder,"intent-"+h(legacyIntent)+".json",legacyIntent);
  await assert.rejects(add(repin,nextPin,3,c.previous_sha),/sealed/);
  workReads=0;
  const migration=await d.reconcile(list,read,fetch,fetchFile,create,{folder,pin:nextPin,currentPlan:newPlan,submit:true});
  assert.equal(migration.status,"prepare_ready");assert.equal(writes,0);
  assert.equal(workReads,0,"sealed recovery requires no historical checkpoint plans");
  assert.equal(migration.recipe.sha256,JSON.parse(intent.payload).batch_sha256);
  const oldReady=saveReady(folder,migration.recipe);
  const oldRawReady=oldReady.raw;
  oldReady.raw=oldReady.raw.replace("Минус","Минyс");
  await assert.rejects(d.reconcile(list,read,fetch,fetchFile,create,{folder,pin:nextPin,currentPlan:newPlan,submit:true}),/digest|byte count/);
  oldReady.raw=oldRawReady;
  checkpointReads=0;workReads=0;
  const first=await d.reconcile(list,read,fetch,fetchFile,create,{folder,pin:nextPin,currentPlan:newPlan,submit:true});
  assert.equal(first.status,"submitted_not_accepted");assert.equal(writes,1);
  assert.equal(checkpointReads,0);assert.equal(workReads,0);
  assert.deepEqual(JSON.parse(history.get(newPlan.submission_path)).ranked_games.map(x=>x.appid),["2","3","1"]);
  const second=await d.reconcile(list,read,fetch,fetchFile,create,{folder,pin:nextPin,currentPlan:newPlan,submit:true});
  assert.equal(second.status,"pending");assert.equal(writes,1);assert.equal(checkpointReads,0);
  // Drift: unchanged input keys reuse, changed Dossier/profile does not, anchors
  // change only placement context.
  const changed=clone(work);changed.items[0].dossier_content_sha256=h("changed dossier");
  changed.manual_manifest_id=h("changed manifest");changed.manual_submission_path="data/ai_inbox/deep_lite/results/batch_"+changed.manual_manifest_id+".json";
  const cp=buildResumePlan(changed,newPin);
  assert.notEqual(cp.items[0].input_key,plan.items[0].input_key);
  assert.equal(cp.items[1].input_key,plan.items[1].input_key);
  assert.equal(cp.calibration_key,plan.calibration_key);
  const newAnchors=clone(work);newAnchors.reference_anchors.push({anchor_id:"mid",fit_points:40});
  const ap=buildResumePlan(newAnchors,newPin);
  assert.notEqual(ap.calibration_key,plan.calibration_key);assert.equal(ap.items[0].input_key,plan.items[0].input_key);
  // Archive a completed journal and reuse evidence under changed anchors.
  const archive="/Deep-Lite-RESUME/archive/"+desc.calibration_key+"--"+d.planSha(plan);
  for(const f of [...disk.values()]){disk.delete(f.path);f.path=archive+"/"+f.name;disk.set(f.path,f);}
  const newFolder="/Deep-Lite-RESUME/active/"+ap.calibration_key;
  workPins.set(newPin,newAnchors);
  const adjusted={...row(2),higher_anchor_id:"high",lower_anchor_id:"mid",placement_reason:"Новое соседство"};
  const reused=await add(newAnchors,newPin,2,null,null,archive,newFolder,adjusted);
  assert.ok(reused.file_id);
  await assert.rejects(add(newAnchors,newPin,1,reused.previous_sha,null,archive,newFolder,
    {...row(1),positives:["Изменено"],lower_anchor_id:"mid"}),/archive evidence changed/);
  // Legacy V1 checkpoint can still be recovered directly in JavaScript.
  const legacy=makeWork([item(9)],h("legacy"));
  const oldPin="9".repeat(40);workPins.set(oldPin,legacy);
  const oldPlan=buildResumePlan(legacy,oldPin),oldSha=d.planSha(oldPlan);
  const oldFolder="/Deep-Lite-RESUME/archive/"+oldPlan.calibration_key+"--"+oldSha;
  const oldRaw=exportResumePlan(legacy,oldPin,0,100000).chunk;
  rawFile(oldFolder,"plan-"+oldSha+".json",oldRaw);
  const key=oldPlan.items[0].input_key;
  const oldEvent=JSON.stringify({schema:"DEEP-LITE-RESUME-CHECKPOINT-V1",seq:1,previous_sha:null,
    plan_sha:oldSha,input_key:key,before_key:null,row:row(9)})+"\n";
  rawFile(oldFolder,"checkpoint-1-"+key+"-"+h(oldEvent)+".json",oldEvent);
  const oldJournal=await d.restore(list,read,fetchFile,oldFolder);
  assert.equal(oldJournal.order[0].row.appid,"9");
  // 45 current items, one stale historical checkpoint, 39/40 gate,
  // overrun selection by completion sequence, established ranking, and
  // a new pinned manifest with a smaller final remainder.
  const bp="4".repeat(40),cpin="5".repeat(40),tailPin="6".repeat(40);
  const items=Array.from({length:45},(_,i)=>item(i+100));
  const bw=makeWork([item(999),...items],h("before40"));
  const cw=makeWork(items,h("current40"));
  workPins.set(bp,bw);workPins.set(cpin,cw);
  const batchPlan=buildResumePlan(cw,cpin);
  let cursor=await add(bw,bp,999,null);
  for(let n=100;n<139;n++)cursor=await add(cw,cpin,n,cursor.previous_sha,cursor.input_key);
  let recovered=await d.restore(list,read,fetchFile,folder,batchPlan);
  let progress=d.view(recovered,batchPlan);
  assert.equal(progress.confirmed,40);assert.equal(progress.restored,39);
  assert.equal(progress.batch_ready,false);assert.equal(progress.remaining_to_batch,1);
  await assert.rejects(d.seal(list,read,fetchFile,folder,batchPlan),/incomplete/);
  cursor=await add(cw,cpin,139,cursor.previous_sha,cursor.input_key);
  recovered=await d.restore(list,read,fetchFile,folder,batchPlan);
  progress=d.view(recovered,batchPlan);
  assert.equal(progress.batch_ready,true);assert.equal(progress.restored,40);
  assert.equal(progress.pending_appids.length,5);
  // A journal recovered with an extra completion still sends exactly 40.
  cursor=await add(cw,cpin,140,cursor.previous_sha,cursor.input_key);
  recovered=await d.restore(list,read,fetchFile,folder,batchPlan);
  const partial=d.render(recovered,batchPlan);
  const expected=Array.from({length:40},(_,i)=>String(139-i));
  assert.deepEqual(JSON.parse(partial.payload).ranked_games.map(x=>x.appid),expected);
  const recipe=d.prepareReady(recovered,batchPlan);
  assert.equal(recipe.rows,40);assert.equal(recipe.sha256,partial.sha256);
  const ready40=saveReady(folder,recipe);
  assert.equal(ready40.raw,partial.payload);
  await assert.rejects(add(cw,cpin,141,cursor.previous_sha,cursor.input_key),/sealed/);
  checkpointReads=0;workReads=0;
  const sent40=await d.reconcile(list,read,fetch,fetchFile,create,{folder,pin:cpin,currentPlan:batchPlan,submit:true});
  assert.equal(sent40.status,"submitted_not_accepted");assert.equal(sent40.rows,40);
  assert.deepEqual(JSON.parse(history.get(batchPlan.submission_path)).ranked_games.map(x=>x.appid),expected);
  assert.equal((await d.reconcile(list,read,fetch,fetchFile,create,{folder,pin:cpin,currentPlan:batchPlan,submit:true})).status,"pending");
  assert.equal(writes,2);
  assert.equal(checkpointReads,0,"40-row submission and retry never reread journal");
  assert.equal(workReads,0,"no historical plan reads for ready file");
  // Archive is allowed only after terminal acceptance in the actual worker.
  // Synthetic move here isolates the next cohort and verifies surplus reuse.
  const batchArchive="/Deep-Lite-RESUME/archive/"+batchPlan.calibration_key+"--"+d.planSha(buildResumePlan(bw,bp));
  for(const f of [...disk.values()].filter(x=>x.path.startsWith(folder+"/"))){
    disk.delete(f.path);f.path=batchArchive+"/"+f.name;disk.set(f.path,f);
  }
  const tail=makeWork(items.slice(40),h("tail5"));workPins.set(tailPin,tail);
  const tp=buildResumePlan(tail,tailPin);
  cursor=await add(tail,tailPin,140,null,null,batchArchive);
  await assert.rejects(d.seal(list,read,fetchFile,folder,tp),/incomplete/);
  for(let n=141;n<145;n++)cursor=await add(tail,tailPin,n,cursor.previous_sha,cursor.input_key);
  const tj=await d.restore(list,read,fetchFile,folder,tp);
  assert.equal(d.view(tj,tp).batch_target,5);assert.equal(d.view(tj,tp).batch_ready,true);
  assert.equal(d.render(tj,tp).rows,5);
  const remainder=d.prepareReady(tj,tp);
  assert.equal(remainder.rows,5);
  assert.equal(saveReady(folder,remainder).raw,d.render(tj,tp).payload);
  await testLight();
  console.log("DIRECT RESUME PASS: old intent migration, exact ready bytes, zero checkpoint rereads on submission/retry, exact 40, stale exclusion, surplus reuse, final remainder");
}

async function testLight(){
  // Minimal transport, mixed legacy/new files, non-contiguous sequence, reordered
  // work, no integrity readback and exactly one create-only write.
  const w=makeWork([item(201),item(202),item(203)],h("light"));
  const p=buildResumePlan(w,pin);
  const target="/Deep-Lite-RESUME/active/light-test";
  const l=require("./deep_lite_resume_bridge.js").lightResume;
  // Construct legacy file using actual format, without invoking the full journal
  // helper against another cohort's active folder.
  const legacyItem=p.items[0];
  const oldDoc={schema:"DEEP-LITE-RESUME-CHECKPOINT-V2",seq:1,previous_sha:null,
    plan_sha:d.planSha(p),plan_pin:pin,input_key:legacyItem.input_key,
    item_id:legacyItem.item_id,before_key:null,row:row(201)};
  const stable=x=>Array.isArray(x)?x.map(stable):x&&typeof x==="object"?
    Object.fromEntries(Object.keys(x).sort().map(k=>[k,stable(x[k])])):x;
  const raw=JSON.stringify(stable(oldDoc),null,2)+"\n";
  const f1=rawFile(target,"checkpoint-1-"+legacyItem.input_key+"-"+h(raw)+".json",raw);
  const b=l.prepare(p,{appid:"202",seq:3,row:row(202),before_key:legacyItem.input_key});
  const f2=rawFile(target,b.name,b.payload);
  const count=reads;
  const v=l.progress(p,await l.listFiles(list,target));
  assert.equal(reads,count,"metadata-only start performs zero content reads");
  assert.equal(v.next_seq,4);assert.equal(v.saved_current,2);
  assert.deepEqual(v.pending_appids,["203"]);
  const order=await l.ranking(read,p,v.records);
  assert.deepEqual(order.map(x=>x.key),[p.items[1].input_key,p.items[0].input_key]);
  const c=l.prepare(p,{appid:"203",seq:4,row:row(203),before_key:null});
  const f3=rawFile(target,c.name,c.payload);
  const q=l.progress(p,await l.listFiles(list,target));
  const n=reads;
  const next=l.prepare(p,{appid:"203",seq:5,row:row(203)});
  assert.equal(reads,n,"checkpoint serialization performs zero content reads");
  assert.ok(next.payload.includes('"appid": "203"'));
  const r=await l.submit(list,read,create,{folder:target,plan:p});
  assert.equal(r.status,"submitted_not_accepted");
  assert.equal(r.rows,3);
  assert.deepEqual(JSON.parse(history.get(p.submission_path)).ranked_games.map(x=>x.appid),["202","201","203"]);
  assert.deepEqual((await l.readRows(read,[l.records([f2])[0]])).map(x=>x.row),[row(202)]);
  assert.equal(l.archiveMatches([f1,f2,f3],[p.items[1].input_key])[0].file_id,f2.file_id);
  const newer=buildResumePlan(makeWork([item(204),item(203),item(202),item(201)],h("light-drift")),nextPin);
  const drift=l.progress(newer,await l.listFiles(list,target));
  assert.deepEqual(drift.pending_appids,["204"]);
  const wbefore=writes;
  assert.equal((await l.submit(list,read,create,{folder:target,plan:newer})).status,"incomplete");
  assert.equal(writes,wbefore);

  // Owner-approved closure of a nonempty old-profile cohort, with neither
  // new-profile rebinding nor analysis of the remaining 38 assignments.
  const oldWork=makeWork(Array.from({length:40},(_,i)=>item(301+i)),h("old-partial"));
  oldWork.reference_anchors=anchors.map(a=>({...a,fit_points:a.anchor_id==="high"?53:17}));
  const oldPin="a".repeat(40),oldPlan=buildResumePlan(oldWork,oldPin);
  workPins.set(oldPin,oldWork);
  const oldFolder="/Deep-Lite-RESUME/active/"+oldPlan.calibration_key;
  assert.equal((await l.listFiles(list,oldFolder)).length,0);
  const fresh=clone(oldWork),newHash=h("changed-profile");
  fresh.profile_pin.pin_sha256=newHash;
  fresh.profile_pin.profile_identity.content_sha256=newHash;
  fresh.profile_pin.profile_identity.blob_sha=nextPin;
  fresh.semantic_bindings.profile_semantic_sha256=newHash;
  fresh.manual_manifest_id=h("new-profile-partial");
  fresh.manual_submission_path="data/ai_inbox/deep_lite/results/batch_"+fresh.manual_manifest_id+".json";
  for(const x of fresh.items){
    x.profile_pin_sha256=newHash;x.profile_semantic_sha256=newHash;
    x.item_id=h("new"+x.appid);
  }
  for(const [seq,appid,before_key] of [[1,"301",null],[2,"302",oldPlan.items[0].input_key]]){
    const art=l.prepare(oldPlan,{appid,seq,row:row(appid),before_key});
    rawFile(oldFolder,art.name,art.payload);
  }
  assert.equal(l.records(await l.listFiles(list,oldFolder))[0].plan_pin,oldPin);
  const nWrites=writes,nWork=workReads;
  const result=await l.closeOldProfile(list,read,create,fetchFile,
    async()=>{throw Error("pinned checkpoint must not search history");},
    {folder:oldFolder,currentWork:fresh,currentPin:nextPin,files:await l.listFiles(list,oldFolder)});
  assert.equal(result.status,"submitted_not_accepted");
  assert.equal(result.rows,2);assert.equal(writes,nWrites+1);assert.equal(workReads,nWork+1);
  assert.equal(result.path,oldWork.manual_submission_path);
  const submitted=JSON.parse(history.get(result.path));
  assert.equal(submitted.manifest_id,oldWork.manual_manifest_id);
  assert.deepEqual(submitted.ranked_games,[row(302),row(301)]);
  assert.ok(!history.has(fresh.manual_submission_path));
  // Pre-change unpinned light files: bounded metadata lookup of the exact
  // prior GitHub assignment, never an old result under the new manifest.
  const legacyWork=makeWork(Array.from({length:40},(_,i)=>item(401+i)),h("unpinned-partial"));
  legacyWork.reference_anchors=anchors.map(a=>({...a,fit_points:a.anchor_id==="high"?52:18}));
  const legacyPin="b".repeat(40),legacyPlan=buildResumePlan(legacyWork,legacyPin);
  workPins.set(legacyPin,legacyWork);
  const legacyFolder="/Deep-Lite-RESUME/active/"+legacyPlan.calibration_key;
  // Each test cohort uses an independent synthetic calibration.
  assert.equal((await l.listFiles(list,legacyFolder)).length,0);
  const art=l.prepare(legacyPlan,{appid:"401",seq:1,row:row(401)});
  const legacyFile=rawFile(legacyFolder,art.name.replace("-pin-"+legacyPin,""),art.payload);
  legacyFile.created_at="2026-12-10T00:00:00Z";
  const oldFiles=await l.listFiles(list,legacyFolder);
  const prevWrites=writes,prevReads=reads;
  const blocked=await l.closeOldProfile(list,read,create,fetchFile,async()=>({result:{commits:[]}}),
    {folder:legacyFolder,currentWork:fresh,currentPin:nextPin,files:oldFiles});
  assert.equal(blocked.status,"original_manifest_unproved");
  assert.equal(writes,prevWrites);assert.equal(reads,prevReads);
  let queries=0;
  const legacyResult=await l.closeOldProfile(list,read,create,fetchFile,async q=>{
    queries++;assert.equal(q.topn,32);assert.ok(q.query.includes("committer-date:"));
    return {result:{commits:[{sha:legacyPin,created_at:"2026-12-09T23:00:00Z"}]}};
  },{folder:legacyFolder,currentWork:fresh,currentPin:nextPin,files:oldFiles});
  assert.equal(queries,1);assert.equal(legacyResult.status,"submitted_not_accepted");
  assert.equal(legacyResult.rows,1);assert.equal(legacyResult.path,legacyWork.manual_submission_path);
  // Same-profile anchor-only drift retains ordinary archive behavior.
  const anchorOnly=clone(legacyWork);anchorOnly.reference_anchors[0].fit_points=46;
  const same=await l.closeOldProfile(list,read,create,fetchFile,async()=>({result:{commits:[{sha:legacyPin,created_at:"2026-12-09T23:00:00Z"}]}}),
    {folder:legacyFolder,currentWork:anchorOnly,currentPin:nextPin,files:oldFiles});
  assert.equal(same.status,"same_profile_anchor_drift");
  console.log("OLD PROFILE CLOSEOUT PASS: original pin and bounded legacy recovery, partial rows, unchanged order, fail-closed unresolved and same-profile drift");

  console.log("LIGHT RESUME PASS: metadata-only start, pure write payload, legacy headers, gap recovery, exact rank order and one create-only submission");
}
module.exports=test;
if(require.main===module)test().catch(e=>{console.error(e);process.exitCode=1;});

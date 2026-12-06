// Read-only synthetic journal integration with the actual Code Mode bridge.
const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const {directResume:d,buildResumePlan,exportResumePlan}=require("./deep_lite_resume_bridge.js");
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
let reads=0,workReads=0,writes=0,serial=0;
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
  // Only a small intent is persisted. Rebuild the original batch in Code Mode,
  // send once, then recover the pending state without a second create.
  const intent=await d.seal(list,read,fetchFile,folder,newPlan);
  assert.ok(intent.bytes<1000);store(folder,intent);
  await assert.rejects(add(repin,nextPin,3,c.previous_sha),/sealed/);
  const first=await d.reconcile(list,read,fetch,fetchFile,create,{folder,pin:nextPin,currentPlan:newPlan,submit:true});
  assert.equal(first.status,"submitted_not_accepted");assert.equal(writes,1);
  assert.deepEqual(JSON.parse(history.get(newPlan.submission_path)).ranked_games.map(x=>x.appid),["2","3","1"]);
  const second=await d.reconcile(list,read,fetch,fetchFile,create,{folder,pin:nextPin,currentPlan:newPlan,submit:true});
  assert.equal(second.status,"pending");assert.equal(writes,1);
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
  console.log("DIRECT RESUME PASS: 306 proofs, no plan file, byte corruption, resume, order, archive reuse, V1 compatibility and one-write intent");
}
module.exports=test;
if(require.main===module)test().catch(e=>{console.error(e);process.exitCode=1;});

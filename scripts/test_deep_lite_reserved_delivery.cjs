const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const {selectReservedBatch,nextReservedBatch,recoverReservedSubmission,buildResumePlan,lightResume}=require("./deep_lite_resume_bridge.js");
const h=s=>crypto.createHash("sha256").update(s).digest("hex");
const pin="1".repeat(40),sourcePin="2".repeat(40),a=h("a"),b=h("b"),p=h("profile");
const dir="data/ai_inbox/deep_lite/results/";
const ready=(n,id)=>({name:"ready_"+String(n).padStart(12,"0")+"_"+id+".work",type:"file",path:dir+"ready_"+String(n).padStart(12,"0")+"_"+id+".work"});
const result=id=>({name:"batch_"+id+".json",path:dir+"batch_"+id+".json",type:"file"});
const A=ready(1,a),B=ready(2,b);
const work={contract:"DEEP-LITE-WORK-V1",schema_version:1,active:true,mode:"production_active",
  manual_manifest_id:a,manual_submission_path:result(a).path,
  reserved_batch:{contract:"DEEP-LITE-RESERVED-BATCH-V1",source_pin:sourcePin,target_count:40},
  profile_pin:{contract:"PROGRESSIVE-PROFILE-PIN-V1",pin_sha256:p,profile_identity:{repository:"owner/profile",path:"p.json",blob_sha:pin,content_sha256:p,bytes:12}},
  semantic_bindings:{profile_semantic_sha256:p},
  reference_anchors:[{anchor_id:"high",fit_points:45},{anchor_id:"low",fit_points:35}],
  items:Array.from({length:40},(_,i)=>({appid:String(i+1),item_id:h("item"+i),title:"Game "+i,
      dossier_content_sha256:h("dossier"+i),dossier_path:"d"+i+".json",
      profile_pin_sha256:p,profile_semantic_sha256:p}))};
const plan=buildResumePlan(work,pin);
const saved=plan.items.slice(0,12).map((x,i)=>({name:lightResume.prepare(plan,{appid:x.appid,seq:i+1,row:{fit_status:"not_fit"}}).name,file_id:"page-block-"+i}));
assert.equal(lightResume.progress(plan,saved).remaining_to_batch,28);
assert.equal(lightResume.progress(plan,saved).pending_appids[0],"13");
assert.equal(selectReservedBatch([B,A]).manifest_id,a);
assert.equal(selectReservedBatch([B,A,result(a)]).manifest_id,b);
assert.equal(selectReservedBatch([A,B,result(a),result(b)]),null);
const retired={...A,name:A.name.replace("ready_","retired_"),path:A.path.replace("ready_","retired_")};
const replacement=ready(1,h("replacement"));
assert.equal(selectReservedBatch([retired,replacement,B]).manifest_id,h("replacement"));
assert.equal(selectReservedBatch([retired,replacement,B,result(a)]).manifest_id,b);
assert.equal(selectReservedBatch([retired]),null);
assert.equal(selectReservedBatch([retired,B,result(a)]),null);
assert.equal(selectReservedBatch([B,{name:"rebuffer_hold_"+a+".work",type:"file"}]),null);
(async()=>{
  let entries=[A,B],reads=0;
  const response=x=>({result:{content:JSON.stringify(x)}});
  const fetch=async({url})=>{reads++;return response(url.includes("/git/ref/")?{object:{sha:pin}}:entries)};
  const fetchFile=async q=>{assert.equal(q.path,A.path);assert.equal(q.ref,pin);return response(work)};
  const got=await nextReservedBatch(fetch,fetchFile);
  assert.equal(got.work_path,A.path);assert.equal(got.plan.items.length,40);assert.equal(reads,2);
  assert.deepEqual(await recoverReservedSubmission(fetch,fetchFile,{work_path:A.path,manifest_id:a}),{status:"not_submitted"});
  entries=[retired,replacement,B];
  assert.deepEqual(await recoverReservedSubmission(fetch,fetchFile,{work_path:A.path,manifest_id:a}),{status:"not_submitted"});
  entries=[A,B,result(a)];
  const next=await nextReservedBatch(fetch,async q=>{assert.equal(q.path,B.path);return response({...work,manual_manifest_id:b,manual_submission_path:result(b).path})});
  assert.equal(next.plan.manifest_id,b);
  console.log("RESERVED DELIVERY PASS: same original plan, 12/40 recovered, pending A never redelivered, next B before acceptance");
})().catch(e=>{console.error(e);process.exitCode=1;});

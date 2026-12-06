const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const {buildResumePlan,exportResumePlan,publishResumeBatch,inspectResumeSubmission,batchSha256,utf8Bytes}=require("./deep_lite_resume_bridge.js");
const pin="1".repeat(40), p="2".repeat(64), m="3".repeat(64);
const anchors=[{anchor_id:"high",fit_points:45,title:"A"},{anchor_id:"low",fit_points:35,title:"B"}];
const item={appid:"1",item_id:"4".repeat(64),title:"game",profile_pin_sha256:p,
 profile_semantic_sha256:p,dossier_content_sha256:"5".repeat(64),dossier_path:"d.json",other:{value:"exact"}};
const work={contract:"DEEP-LITE-WORK-V1",schema_version:1,active:true,mode:"production_active",
 manual_manifest_id:m,manual_submission_path:"data/ai_inbox/deep_lite/results/batch_"+m+".json",
 profile_pin:{contract:"PROGRESSIVE-PROFILE-PIN-V1",pin_sha256:p,
 profile_identity:{repository:"owner/profile",path:"p.json",blob_sha:pin,content_sha256:p,bytes:12}},
 semantic_bindings:{profile_semantic_sha256:p},reference_anchors:anchors,items:[item]};
const plan=buildResumePlan(work,pin);
let chunks=[],offset=0,proof;do{proof=exportResumePlan(work,pin,offset,17);chunks.push(proof.chunk);offset=proof.next;}while(offset!==null);
assert.equal(crypto.createHash("sha256").update(chunks.join("")).digest("hex"),proof.sha256);
assert.deepEqual(JSON.parse(chunks.join("")),JSON.parse(JSON.stringify(plan)));
const clone=x=>JSON.parse(JSON.stringify(x));
const repin=clone(work);
repin.profile_pin.pin_sha256="6".repeat(64);repin.items[0].profile_pin_sha256=repin.profile_pin.pin_sha256;
repin.profile_pin.profile_identity.resolved_commit_sha="7".repeat(40);
assert.equal(buildResumePlan(repin,"7".repeat(40)).items[0].input_key,plan.items[0].input_key);
assert.equal(buildResumePlan(repin,pin).calibration_key,plan.calibration_key);
const drift=clone(work);drift.items[0].dossier_content_sha256="8".repeat(64);
assert.notEqual(buildResumePlan(drift,pin).items[0].input_key,plan.items[0].input_key);
const changed=clone(work);changed.profile_pin.profile_identity.content_sha256="9".repeat(64);
assert.notEqual(buildResumePlan(changed,pin).items[0].input_key,plan.items[0].input_key);
const extra=clone(work);extra.reference_anchors.push({anchor_id:"mid",fit_points:40,title:"C"});
assert.equal(buildResumePlan(extra,pin).items[0].input_key,plan.items[0].input_key);
assert.notEqual(buildResumePlan(extra,pin).calibration_key,plan.calibration_key);
const expanded=clone(work);expanded.items[0].reference_anchors=expanded.reference_anchors;delete expanded.reference_anchors;
assert.deepEqual(buildResumePlan(expanded,pin),plan);
const bad=clone(work);bad.items[0].reference_anchors=anchors;assert.throws(()=>buildResumePlan(bad,pin));
assert.equal(batchSha256(utf8Bytes("Привет")),crypto.createHash("sha256").update("Привет").digest("hex"));
async function test(){
 const row={appid:"1",positives:["плюс"],negatives:[],nuances:[],placement_reason:"why",fit_status:"fit",higher_anchor_id:"high",lower_anchor_id:"low"};
 const payload='{"contract":"DEEP-LITE-MANUAL-BATCH-V1","manifest_id":"'+m+'","ranked_games":[\n'+JSON.stringify(row)+'\n]}\n';
 const lines=payload.trimEnd().split("\n");
 const read=async ({read:[q]})=>({results:[{start_line:q.start_line,end_line:q.start_line,total_lines:lines.length,content:[lines[q.start_line-1]]}]});
 let writes=0;
 const create=async q=>{writes++;assert.equal(q.content,payload);assert.equal(q.path,work.manual_submission_path);return {result:{commit_sha:pin}};};
 const args={fileId:"file_exact",manifest_id:m,expectedSha:crypto.createHash("sha256").update(payload).digest("hex"),expectedBytes:Buffer.byteLength(payload),rows:1};
 await assert.rejects(publishResumeBatch(read,create,{...args,expectedSha:"0".repeat(64)}));
 assert.equal(writes,0);
 const result=await publishResumeBatch(read,create,args);assert.equal(writes,1);assert.equal(result.fileReadCalls,3);
 const recover={...args,pin,originalPlan:plan,currentPlan:plan,sent:null};
 const none=async()=>({result:{content:"[]"}});
 const history=async()=>({result:{content:JSON.stringify([{sha:"8".repeat(40),parents:[{sha:"9".repeat(40)}]}])}});
 const present=async()=>({result:{content:payload}});
 const notFound=()=>{throw "NOT_FOUND: Error 404";};
 assert.equal((await inspectResumeSubmission(read,none,present,recover)).status,"not_submitted");
 assert.equal((await inspectResumeSubmission(read,history,present,recover)).status,"pending");
 const accepted={...row,item_id:item.item_id,source_path:work.manual_submission_path,anchor_span:["high","low"]};
 const file=async q=>{
   if(q.path===work.manual_submission_path){
     if(q.ref===pin)return notFound();
     return present();
   }
   return {result:{content:JSON.stringify({contract:"DEEP-LITE-STATE-V1",schema_version:1,entries:{[item.item_id]:accepted}})}};
 };
 assert.equal((await inspectResumeSubmission(read,history,file,recover)).outcomes[0].status,"accepted");
 const noentry=async q=>q.path===work.manual_submission_path?file(q):({result:{content:JSON.stringify({contract:"DEEP-LITE-STATE-V1",schema_version:1,entries:{}})}});
 assert.equal((await inspectResumeSubmission(read,history,noentry,recover)).status,"blocked_unaccepted");
 assert.equal((await inspectResumeSubmission(read,history,noentry,{...recover,currentPlan:null})).outcomes[0].status,"excluded_or_changed");
 await assert.rejects(inspectResumeSubmission(read,none,present,{...recover,sent:{path:work.manual_submission_path,sha256:args.expectedSha,commit:pin}}));
 await assert.rejects(inspectResumeSubmission(read,history,async()=>({result:{content:"wrong"}}),recover));
 assert.equal(writes,1);
 console.log("RESUME bridge: exact plan, profile/Dossier/anchor drift, lossless paged one-write transport and recovery history PASS");
}
test().catch(e=>{console.error(e);process.exitCode=1;});

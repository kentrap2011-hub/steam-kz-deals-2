function utf8Bytes(text) {
  const out=[];
  for(const c of text) {
    const p=c.codePointAt(0);
    if(p>=0xd800&&p<=0xdfff)throw Error("Unpaired surrogate");
    if(p<128)out.push(p);
    else if(p<2048)out.push(192|(p>>6),128|(p&63));
    else if(p<65536)out.push(224|(p>>12),128|((p>>6)&63),128|(p&63));
    else out.push(240|(p>>18),128|((p>>12)&63),128|((p>>6)&63),128|(p&63));
  }
  return Uint8Array.from(out);
}
function batchSha256(bytes) {
  const K=[0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,
    0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,
    0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,
    0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,
    0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,
    0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,
    0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,
    0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2];
  const h=[0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19];
  const n=Math.ceil((bytes.length+9)/64)*64;
  const buf=new Uint8Array(n);buf.set(bytes);buf[bytes.length]=128;
  const v=new DataView(buf.buffer);
  v.setUint32(n-8,Math.floor(bytes.length/0x20000000));
  v.setUint32(n-4,(bytes.length*8)>>>0);
  const w=new Uint32Array(64), rr=(x,b)=>(x>>>b)|(x<<(32-b));
  for(let off=0;off<n;off+=64){
    for(let i=0;i<16;i++)w[i]=v.getUint32(off+4*i);
    for(let i=16;i<64;i++){
      const s0=rr(w[i-15],7)^rr(w[i-15],18)^(w[i-15]>>>3);
      const s1=rr(w[i-2],17)^rr(w[i-2],19)^(w[i-2]>>>10);
      w[i]=(w[i-16]+s0+w[i-7]+s1)>>>0;
    }
    let [a,b,c,d,e,f,g,j]=h;
    for(let i=0;i<64;i++){
      const s1=rr(e,6)^rr(e,11)^rr(e,25);
      const t1=(j+s1+((e&f)^((~e)&g))+K[i]+w[i])>>>0;
      const s0=rr(a,2)^rr(a,13)^rr(a,22);
      const t2=(s0+((a&b)^(a&c)^(b&c)))>>>0;
      j=g;g=f;f=e;e=(d+t1)>>>0;d=c;c=b;b=a;a=(t1+t2)>>>0;
    }
    [a,b,c,d,e,f,g,j].forEach((x,i)=>h[i]=(h[i]+x)>>>0);
  }
  return h.map(x=>x.toString(16).padStart(8,"0")).join("");
}

// Pure projection from the complete pinned GitHub work. Not an assignment authority.
function stable(value) {
  if (Array.isArray(value)) return "["+value.map(stable).join(",")+"]";
  if (value !== null && typeof value === "object")
    return "{"+Object.keys(value).sort().map(k=>JSON.stringify(k)+":"+stable(value[k])).join(",")+"}";
  if (typeof value === "number" && !Number.isFinite(value)) throw Error("non-finite input");
  if (value === undefined) throw Error("undefined input");
  return JSON.stringify(value);
}
const hash = value => batchSha256(utf8Bytes(stable(value)));
const h64 = x => typeof x === "string" && /^[a-f0-9]{64}$/.test(x);
const h40 = x => typeof x === "string" && /^[a-f0-9]{40}$/.test(x);
const REPO = "kentrap2011-hub/steam-kz-deals-2";
function need(ok,msg){if(!ok)throw Error(msg);}
function buildResumePlan(work,pin) {
  need(h40(pin)&&work?.contract==="DEEP-LITE-WORK-V1"&&work.schema_version===1&&
    work.active===true&&work.mode==="production_active"&&Array.isArray(work.items)&&
    h64(work.manual_manifest_id),"invalid pinned canonical work");
  const manifest=work.manual_manifest_id;
  const path="data/ai_inbox/deep_lite/results/batch_"+manifest+".json";
  need(work.manual_submission_path===path,"wrong manual path");
  if(!work.items.length)return null;
  const profile=work.profile_pin, id=profile?.profile_identity;
  const keys=["repository","path","blob_sha","content_sha256","bytes"];
  need(profile?.contract==="PROGRESSIVE-PROFILE-PIN-V1"&&h64(profile.pin_sha256)&&
    id&&keys.every(k=>id[k])&&h40(id.blob_sha)&&h64(id.content_sha256)&&
    Number.isSafeInteger(id.bytes)&&id.bytes>0&&work.semantic_bindings,"invalid profile");
  const profileKey=hash({identity:Object.fromEntries(keys.map(k=>[k,id[k]])),
    semantic_bindings:work.semantic_bindings});
  const compact=Object.hasOwn(work,"reference_anchors");
  const anchors=compact?work.reference_anchors:work.items[0].reference_anchors;
  need(Array.isArray(anchors)&&anchors.length,"no anchors");
  const anchorKey=hash(anchors);
  const levels=Object.create(null);
  for(const a of anchors){
    need(typeof a.anchor_id==="string"&&a.anchor_id&&!(a.anchor_id in levels)&&
      typeof a.fit_points==="number"&&Number.isFinite(a.fit_points)&&
      a.fit_points>=0&&a.fit_points<=56,"bad anchor");
    levels[a.anchor_id]=a.fit_points;
  }
  const seen=new Set(), ids=new Set();
  const items=work.items.map(item=>{
    need(item.profile_pin_sha256===profile.pin_sha256&&
      item.profile_semantic_sha256===work.semantic_bindings.profile_semantic_sha256&&
      h64(item.item_id)&&h64(item.dossier_content_sha256)&&typeof item.appid==="string"&&
      /^[1-9][0-9]*$/.test(item.appid)&&typeof item.title==="string"&&item.title.trim()&&
      typeof item.dossier_path==="string"&&item.dossier_path&&!seen.has(item.appid)&&!ids.has(item.item_id),
      "invalid or duplicate exact work item");
    need(compact?!Object.hasOwn(item,"reference_anchors"):hash(item.reference_anchors)===anchorKey,
      "mixed/different reference anchors");
    seen.add(item.appid); ids.add(item.item_id);
    // Mirrors _same_manual_input: only reference anchors and byte-identical
    // profile repins are ignored. Every other per-game field participates.
    const semantic=Object.fromEntries(Object.entries(item).filter(([k])=>
      k!=="reference_anchors"&&k!=="profile_pin_sha256"));
    return {appid:item.appid,item_id:item.item_id,title:item.title,
      input_key:hash({profile_key:profileKey,item:semantic})};
  });
  return {schema:"DEEP-LITE-RESUME-PLAN-V1",pin,manifest_id:manifest,submission_path:path,
    profile_key:profileKey,calibration_key:hash({profile_key:profileKey,anchors}),
    anchor_levels:levels,items};
}

// Transfer the exact compact plan to the local helper with a whole-file proof.
function exportResumePlan(work,pin,offset=0,size=8000){
  const plan=buildResumePlan(work,pin);
  if(plan===null)return {status:"scope_exhausted"};
  need(Number.isSafeInteger(offset)&&offset>=0&&Number.isSafeInteger(size)&&size>0,"invalid plan page");
  const raw=stable(plan)+"\n", chars=Array.from(raw), bytes=utf8Bytes(raw);
  need(offset<chars.length,"plan page outside exact data");
  const end=Math.min(offset+size,chars.length);
  return {status:"ready",manifest_id:plan.manifest_id,rows:plan.items.length,
    sha256:batchSha256(bytes),bytes:bytes.length,characters:chars.length,offset,
    next:end===chars.length?null:end,chunk:chars.slice(offset,end).join("")};
}

// Exact local-file bridge adapted from the reviewed Dossier R06 transport.
// No worker reserialization, no game limit, one create-only GitHub write.
async function readResumeBatch(read,{fileId,manifest_id,expectedSha,expectedBytes,rows}){
  need(typeof fileId==="string"&&fileId&&h64(manifest_id)&&h64(expectedSha)&&
    Number.isSafeInteger(expectedBytes)&&expectedBytes>0&&Number.isSafeInteger(rows)&&rows>0,
    "invalid exact batch handoff");
  let next=1, pages=0;
  const all=[];
  while(next<=rows+2){
    const r=await read({read:[{ref_id:fileId,mode:"full",start_line:next,max_lines:64,include_images:false}]});
    pages++;
    const x=r?.results?.[0];
    need(x&&x.start_line===next&&Number.isInteger(x.end_line)&&x.end_line>=next&&
      x.end_line<=rows+2&&x.total_lines===rows+2&&Array.isArray(x.content)&&
      x.content.every(y=>typeof y==="string"),"incomplete exact batch file");
    const lines=x.content.join("\n").split("\n").filter(y=>y.length);
    need(lines.length===x.end_line-next+1,"batch line count mismatch");
    all.push(...lines); next=x.end_line+1;
  }
  const payload=all.join("\n")+"\n", bytes=utf8Bytes(payload);
  need(bytes.length===expectedBytes&&batchSha256(bytes)===expectedSha,"batch bytes/SHA mismatch");
  const batch=JSON.parse(payload);
  const fields=["appid","positives","negatives","nuances","placement_reason","fit_status",
    "higher_anchor_id","lower_anchor_id"];
  need(batch.contract==="DEEP-LITE-MANUAL-BATCH-V1"&&batch.manifest_id===manifest_id&&
    Object.keys(batch).length===3&&Array.isArray(batch.ranked_games)&&batch.ranked_games.length===rows&&
    batch.ranked_games.every(x=>x&&Object.keys(x).length===fields.length&&fields.every(k=>Object.hasOwn(x,k))&&
      typeof x.appid==="string"&&/^[1-9][0-9]*$/.test(x.appid))&&
    new Set(batch.ranked_games.map(x=>x.appid)).size===rows,"invalid manual batch");
  return {payload,batch,pages};
}
async function publishResumeBatch(read,createFile,args){
  const {manifest_id,rows,expectedSha}=args;
  const {payload,pages}=await readResumeBatch(read,args);
  const path="data/ai_inbox/deep_lite/results/batch_"+manifest_id+".json";
  const result=await createFile({repository_full_name:REPO,branch:"main",path,content:payload,
    message:"data(deep-lite): submit resumed comparative batch"});
  need(h40(result?.result?.commit_sha),"ambiguous create; reconcile exact committed path, do not retry blindly");
  return {status:"submitted_not_accepted",path,commit:result.result.commit_sha,rows,sha256:expectedSha,
    fileReadCalls:pages,githubWriteCalls:1};
}

// Recovery only, at START of a fresh explicit owner launch. Exact path history
// disambiguates a missing inbox file from a never-submitted one. No writes.
async function inspectResumeSubmission(read,fetch,fetchFile,args){
  const {pin,originalPlan,currentPlan,sent}=args;
  need(h40(pin)&&originalPlan?.manifest_id===args.manifest_id&&
    (currentPlan===null||currentPlan?.pin===pin),"invalid recovery plan binding");
  const {batch}=await readResumeBatch(read,args);
  const path="data/ai_inbox/deep_lite/results/batch_"+args.manifest_id+".json";
  need(originalPlan.submission_path===path&&(!sent||(sent.path===path&&sent.sha256===args.expectedSha&&h40(sent.commit))),
    "invalid recovery sent binding");
  const history=await fetch({url:"https://api.github.com/repos/"+REPO+"/commits?sha="+pin+
    "&path="+encodeURIComponent(path)+"&per_page=1"});
  const commits=JSON.parse(history?.result?.content);
  need(Array.isArray(commits)&&commits.length<=1,"unproved path history");
  if(!commits.length){
    need(!sent,"confirmed sent marker conflicts with committed history");
    return {status:"not_submitted",path};
  }
  need(h40(commits[0].sha),"invalid history commit");
  async function exact(ref){
    const res=await fetchFile({repository_full_name:REPO,path,ref});
    need(typeof res?.result?.content==="string"&&
      batchSha256(utf8Bytes(res.result.content))===args.expectedSha,"committed bytes differ from saved batch");
  }
  try{
    await exact(pin);
    return {status:"pending",path};
  }catch(e){
    // Permission/transport/hash errors are not an absent path.
    if(!/^NOT_FOUND:.*404/.test(String(e)))throw e;
  }
  const parents=commits[0].parents;
  need(Array.isArray(parents)&&h40(parents[0]?.sha),"no exact deletion-parent evidence");
  await exact(parents[0].sha);
  const res=await fetchFile({repository_full_name:REPO,path:"data/cache/deep_lite_state.json",ref:pin});
  const state=JSON.parse(res?.result?.content);
  need(state.contract==="DEEP-LITE-STATE-V1"&&state.schema_version===1&&state.entries&&
    typeof state.entries==="object"&&!Array.isArray(state.entries),"invalid canonical state");
  const original=new Map(originalPlan.items.map(x=>[x.appid,x]));
  const current=new Set((currentPlan?.items||[]).map(x=>x.input_key));
  const outcomes=[];
  for(const row of batch.ranked_games){
    const item=original.get(row.appid);
    need(item&&h64(item.item_id)&&h64(item.input_key),"saved row outside original plan");
    const entry=state.entries[item.item_id];
    let status;
    if(entry){
      need(entry.appid===row.appid&&entry.item_id===item.item_id,"canonical entry identity conflict");
      if(entry.source_path===path){
        need(["positives","negatives","nuances","placement_reason","fit_status"].every(k=>
          stable(entry[k])===stable(row[k]))&&
          stable(entry.anchor_span)===stable(row.fit_status==="fit"?
            [row.higher_anchor_id,row.lower_anchor_id]:null),"accepted row content conflict");
        status="accepted";
      }else status="already_accepted_other_source";
    }else status=current.has(item.input_key)?"unchanged_unaccepted":"excluded_or_changed";
    outcomes.push({appid:row.appid,item_id:item.item_id,status});
  }
  return {status:outcomes.some(x=>x.status==="unchanged_unaccepted")?"blocked_unaccepted":"terminal",
    path,outcomes};
}
if(typeof module!=="undefined")module.exports={buildResumePlan,exportResumePlan,publishResumeBatch,
  inspectResumeSubmission,hash,batchSha256,utf8Bytes};


// Direct RESUME V2: the complete plan never leaves Code Mode. The Library holds
// completed comparison deltas and one immutable ready-to-send batch.
// Old intent-only journals can materialize their already sealed bytes once.
const directResume = (() => {
  const EVENT="DEEP-LITE-RESUME-CHECKPOINT-V2", LEGACY_INTENT="DEEP-LITE-RESUME-INTENT-V2", INTENT="DEEP-LITE-RESUME-INTENT-V3";
  const BATCH_SIZE=40;
  const eventName=/^(?:[0-9]{4}-[0-9]{2}-[0-9]{2}_[0-9]{2}-[0-9]{2}-[0-9]{2}Z_)?checkpoint-([1-9][0-9]*)-([a-f0-9]{64})-([a-f0-9]{64})\.json$/;
  const planName=/^plan-([a-f0-9]{64})\.json$/;
  const intentName=/^(?:[0-9]{4}-[0-9]{2}-[0-9]{2}_[0-9]{2}-[0-9]{2}-[0-9]{2}Z_)?intent-([a-f0-9]{64})\.json$/;
  const batchName=/^batch_([a-f0-9]{64})\.json$/;
  const readyName=/^(?:[0-9]{4}-[0-9]{2}-[0-9]{2}_[0-9]{2}-[0-9]{2}-[0-9]{2}Z_)?ready-([a-f0-9]{40})-([a-f0-9]{64})-([a-f0-9]{64})\.json$/;
  const fields=["appid","positives","negatives","nuances","placement_reason","fit_status","higher_anchor_id","lower_anchor_id"];
  const exactKeys=(x,keys)=>x&&typeof x==="object"&&!Array.isArray(x)&&
    Object.keys(x).length===keys.length&&keys.every(k=>Object.hasOwn(x,k));
  const eq=(a,b)=>stable(a)===stable(b);
  const bytesOf=s=>utf8Bytes(s).length;
  const shaOf=s=>batchSha256(utf8Bytes(s));
  const planSha=p=>shaOf(stable(p)+"\n");
  const pretty=x=>JSON.stringify(JSON.parse(stable(x)),null,2)+"\n";
  const leaf=(index,item)=>hash({index,item});
  const node=(a,b)=>hash([a,b]);
  function tree(items){
    const layers=[items.map((item,index)=>leaf(index,item))];
    while(layers.at(-1).length>1){
      const last=layers.at(-1), next=[];
      for(let i=0;i<last.length;i+=2)next.push(node(last[i],last[i+1]??last[i]));
      layers.push(next);
    }
    return layers;
  }
  function descriptor(plan,layers=tree(plan.items)){
    const core={pin:plan.pin,manifest_id:plan.manifest_id,profile_key:plan.profile_key,
      calibration_key:plan.calibration_key,anchor_levels:plan.anchor_levels,
      plan_sha:planSha(plan),rows:plan.items.length,root:layers.at(-1)[0]};
    return {...core,descriptor_sha:hash(core)};
  }
  function describe(work,pin){
    const plan=buildResumePlan(work,pin);
    return plan===null?null:descriptor(plan);
  }
  function page(work,pin,appids){
    const plan=buildResumePlan(work,pin);
    need(plan&&Array.isArray(appids)&&new Set(appids).size===appids.length,"invalid work page");
    const layers=tree(plan.items), desc=descriptor(plan,layers), byId=new Map(plan.items.map((x,i)=>[x.appid,i]));
    return {descriptor:desc,items:appids.map(appid=>{
      const index=byId.get(appid);
      need(Number.isInteger(index),"requested game outside pinned work");
      let i=index;
      const proof=[];
      for(const layer of layers.slice(0,-1)){proof.push(layer[i^1]??layer[i]);i=Math.floor(i/2);}
      return {capsule:{index,item:plan.items[index],proof},work_item:work.items[index]};
    })};
  }
  function verifyCapsule(desc,capsule){
    need(desc&&h40(desc.pin)&&h64(desc.manifest_id)&&h64(desc.profile_key)&&
      h64(desc.calibration_key)&&h64(desc.plan_sha)&&h64(desc.root)&&
      Number.isSafeInteger(desc.rows)&&desc.rows>0&&capsule&&
      Number.isSafeInteger(capsule.index)&&capsule.index>=0&&capsule.index<desc.rows&&
      exactKeys(capsule.item,["appid","item_id","input_key","title"])&&
      h64(capsule.item.input_key)&&h64(capsule.item.item_id)&&
      /^[1-9][0-9]*$/.test(capsule.item.appid)&&Array.isArray(capsule.proof),"invalid item capsule");
    const {descriptor_sha,...core}=desc;
    need(h64(descriptor_sha)&&hash(core)===descriptor_sha,"descriptor transfer mismatch");
    let i=capsule.index,n=desc.rows,value=leaf(i,capsule.item),p=0;
    while(n>1){
      const sibling=capsule.proof[p++];
      need(h64(sibling)&&(!(i%2===0&&i===n-1)||sibling===value),"invalid item proof");
      value=i%2?node(sibling,value):node(value,sibling);
      i=Math.floor(i/2);n=Math.ceil(n/2);
    }
    need(p===capsule.proof.length&&value===desc.root,"item not in exact plan commitment");
    return capsule.item;
  }
  function interval(row,levels){
    need(exactKeys(row,fields)&&typeof row.appid==="string"&&/^[1-9][0-9]*$/.test(row.appid),"wrong manual row fields");
    need(levels&&Object.keys(levels).length&&Object.values(levels).every(v=>typeof v==="number"&&Number.isFinite(v)&&v>=0&&v<=56),"invalid anchors");
    for(const k of ["positives","negatives","nuances"]){
      need(Array.isArray(row[k])&&row[k].length<=8&&row[k].every(s=>typeof s==="string"&&s.trim()&&Array.from(s).length<=600),"invalid qualitative section");
    }
    need(typeof row.placement_reason==="string"&&row.placement_reason.trim()&&Array.from(row.placement_reason).length<=1200&&
      ["fit","not_fit","insufficient"].includes(row.fit_status),"invalid placement or fit status");
    const high=row.higher_anchor_id,low=row.lower_anchor_id;
    if(row.fit_status!=="fit"){need(high===null&&low===null,"non-fit has fabricated placement");return null;}
    need(row.positives.length>0&&(high!==null||low!==null)&&
      (high===null||typeof high==="string"&&Object.hasOwn(levels,high))&&
      (low===null||typeof low==="string"&&Object.hasOwn(levels,low)),"unknown anchor");
    const hi=high===null?56:levels[high],lo=low===null?0:levels[low];
    need(hi>lo&&!Object.values(levels).some(v=>lo<v&&v<hi),"non-adjacent or reversed anchor levels");
    return [hi,lo];
  }
  function insert(order,event,levels){
    const span=interval(event.row,levels), before=event.before_key;
    if(span===null){need(before===null,"non-fit has ranked neighbor");return [...order,event];}
    const same=order.map((e,i)=>eq(interval(e.row,levels),span)?i:-1).filter(i=>i>=0);
    let at;
    if(before!==null){
      need(h64(before),"bad neighbor key");
      const matches=same.filter(i=>order[i].input_key===before);
      need(matches.length===1,"neighbor must belong to same interval");at=matches[0];
    }else if(same.length)at=same.at(-1)+1;
    else {
      at=order.findIndex(e=>{const s=interval(e.row,levels);return s===null||s[0]<span[0];});
      if(at<0)at=order.length;
    }
    return [...order.slice(0,at),event,...order.slice(at)];
  }
  async function listAll(list,folder,recursive=false){
    let cursor,all=[];
    const seen=new Set(),cursors=new Set();
    do{
      const res=await list({surface:"library",library_path:folder,recursive,limit:100,...(cursor?{cursor}:{})});
      need(Array.isArray(res?.items)&&Array.isArray(res.warnings)&&res.warnings.length===0,"incomplete Library listing");
      for(const item of res.items){
        need(typeof item.path==="string"&&item.path.startsWith(folder+"/")&&!seen.has(item.path),"duplicate/outside Library listing");
        seen.add(item.path);all.push(item);
      }
      need(!res.next_cursor||!cursors.has(res.next_cursor),"repeated Library cursor");
      cursor=res.next_cursor;if(cursor)cursors.add(cursor);
    }while(cursor);
    return all;
  }
  // Files accepts at most five ranges per call. Batch exact pages to avoid
  // a separate remote request for every previously completed game.
  async function readMany(read,ids){
    const states=ids.map(id=>{
      need(typeof id==="string"&&id,"missing exact Library file ID");
      return {id,next:1,total:null,lines:[]};
    });
    async function readGroup(group){
      const res=await read({read:group.map(q=>({ref_id:q.id,mode:"full",start_line:q.next,max_lines:64,include_images:false}))});
      need(Array.isArray(res?.results)&&res.results.length===group.length,"missing exact journal file");
      for(let i=0;i<group.length;i++){
        const q=group[i],x=res.results[i];
        need(x&&x.start_line===q.next&&Number.isSafeInteger(x.end_line)&&x.end_line>=q.next&&
          Number.isSafeInteger(x.total_lines)&&x.total_lines>=x.end_line&&
          (q.total===null||q.total===x.total_lines)&&Array.isArray(x.content)&&x.content.every(y=>typeof y==="string"),"incomplete journal file read");
        q.total=x.total_lines;
        let part=x.content.join("\n").split("\n");
        if(part.at(-1)==="")part.pop();
        need(part.length===x.end_line-q.next+1&&part.every(y=>y.length>0),"journal line count mismatch");
        q.lines.push(...part);q.next=x.end_line+1;
      }
    }
    while(true){
      const pending=states.filter(q=>q.total===null||q.next<=q.total);
      if(!pending.length)break;
      for(let i=0;i<pending.length;i+=20){
        const groups=[];
        for(let j=i;j<Math.min(i+20,pending.length);j+=5)groups.push(pending.slice(j,j+5));
        await Promise.all(groups.map(readGroup));
      }
    }
    return states.map(q=>q.lines.join("\n")+"\n");
  }
  async function readText(read,fileId){return (await readMany(read,[fileId]))[0];}
  function namedFile(doc,prefix){
    const payload=pretty(doc),sha256=shaOf(payload);
    const stamp=new Date().toISOString().slice(0,19).replace("T","_").replace(/:/g,"-")+"Z_";
    return {name:stamp+prefix+sha256+".json",sha256,bytes:bytesOf(payload),payload};
  }
  function fileId(f){need(f&&typeof f.file_id==="string"&&f.file_id,"missing exact file ID");return f.file_id;}
  function classify(items){
    const checkpoints=[],plans=[],intents=[],batches=[],ready=[],sent=[];
    for(const f of items){
      need(f.kind==="file","nested/unknown journal folder");
      const n=f.path.split("/").at(-1);
      need(f.name===undefined||f.name===n,"journal filename/path mismatch");
      const e=eventName.exec(n),p=planName.exec(n),i=intentName.exec(n),b=batchName.exec(n),r=readyName.exec(n);
      const item={...f,name:n};
      if(e)checkpoints.push({...item,seq:Number(e[1]),key:e[2],sha:e[3]});
      else if(p)plans.push({...item,sha:p[1]});
      else if(i)intents.push({...item,sha:i[1]});
      else if(b)batches.push({...item,manifest_id:b[1]});
      else if(r)ready.push({...item,pin:r[1],last_checkpoint_sha:r[2],sha:r[3]});
      else if(n==="sent.json")sent.push(item);
      else throw Error("unknown journal file "+n);
    }
    checkpoints.sort((a,b)=>a.seq-b.seq);
    const keys=new Set();
    for(let i=0;i<checkpoints.length;i++){
      const e=checkpoints[i];
      need(e.seq===i+1&&!keys.has(e.key),"checkpoint fork, gap or duplicate");
      keys.add(e.key);
    }
    need(intents.length+batches.length<=1&&ready.length<=1&&!(ready.length&&batches.length)&&sent.length<=1&&(!sent.length||batches.length),"ambiguous saved submission");
    if(ready.length)need(checkpoints.at(-1)?.sha===ready[0].last_checkpoint_sha,"ready batch chain tip mismatch");
    return {checkpoints,plans,intents,batches,ready,sent};
  }
  function checkedRaw(f,raw){
    if(f.size_bytes!==undefined&&f.size_bytes!==null)
      need(bytesOf(raw)===f.size_bytes,"immutable file byte count mismatch");
    if(f.sha)need(shaOf(raw)===f.sha,"immutable file digest mismatch");
    return {raw,doc:JSON.parse(raw)};
  }
  async function checked(read,f){return checkedRaw(f,await readText(read,fileId(f)));}
  function validateEvent(e,f){
    const v2=e?.schema===EVENT,v1=e?.schema==="DEEP-LITE-RESUME-CHECKPOINT-V1";
    need((v1||v2)&&exactKeys(e,["schema","seq","previous_sha","plan_sha","input_key","before_key","row",
      ...(v2?["plan_pin","item_id"]:[])])&&e.seq===f.seq&&e.input_key===f.key&&h64(e.plan_sha)&&
      (e.previous_sha===null||h64(e.previous_sha))&&(e.before_key===null||h64(e.before_key))&&
      (!v2||h40(e.plan_pin)&&h64(e.item_id)),"checkpoint identity mismatch");
    return e;
  }
  function resolver(fetchFile,currentPlan=null){
    const cache=new Map();
    if(currentPlan)cache.set(currentPlan.pin,currentPlan);
    return async pin=>{
      need(h40(pin),"bad historical plan pin");
      if(!cache.has(pin)){
        const res=await fetchFile({repository_full_name:REPO,path:"data/production/pre_ai/deep_lite_work.json",ref:pin});
        const p=buildResumePlan(JSON.parse(res.result.content),pin);
        need(p,"historical plan is empty");cache.set(pin,p);
      }
      return cache.get(pin);
    };
  }
  async function restore(list,read,fetchFile,folder,currentPlan=null,prelisted=null){
    const files=prelisted??classify(await listAll(list,folder)),resolve=resolver(fetchFile,currentPlan);
    let order=[],previous=null,calibration=null,first_plan_sha=null;
    const plans=new Map(),eventFiles=new Map();
    function register(p,sha){
      if(plans.has(sha)){need(plans.get(sha).pin===p.pin,"plan pin collision");return;}
      need(planSha(p)===sha,"canonical plan digest mismatch");
      need(calibration===null||calibration===p.calibration_key,"mixed calibration journal");
      calibration=p.calibration_key;
      if(first_plan_sha===null)first_plan_sha=sha;
      plans.set(sha,p);
    }
    const all=[...files.plans,...files.checkpoints];
    const rawFiles=await readMany(read,all.map(fileId));
    let offset=0;
    for(const f of files.plans){
      const {doc}=checkedRaw(f,rawFiles[offset++]),p=await resolve(doc.pin);
      need(eq(doc,p),"legacy plan differs from pinned GitHub work");register(p,f.sha);
    }
    for(const f of files.checkpoints){
      const e=validateEvent(checkedRaw(f,rawFiles[offset++]).doc,f);
      if(e.schema===EVENT)register(await resolve(e.plan_pin),e.plan_sha);
      const p=plans.get(e.plan_sha);
      need(p&&e.previous_sha===previous,"missing plan or broken checkpoint chain");
      const item=p.items.find(x=>x.input_key===e.input_key);
      need(item&&item.appid===e.row?.appid&&(e.schema!==EVENT||item.item_id===e.item_id),"checkpoint outside exact pinned plan");
      order=insert(order,e,p.anchor_levels);eventFiles.set(e.input_key,f);previous=f.sha;
    }
    if(calibration!==null){
      const name=folder.split("/").at(-1);
      need(name===calibration||name.startsWith(calibration+"--"),"journal folder calibration mismatch");
    }
    return {folder,files,plans,order,eventFiles,previous,calibration,first_plan_sha};
  }
  function view(journal,plan){
    const active=new Set((plan?.items||[]).map(x=>x.input_key)),done=new Set(journal.order.map(x=>x.input_key));
    const restored=journal.order.filter(e=>active.has(e.input_key)).length;
    const target=Math.min(BATCH_SIZE,active.size);
    return {calibration:journal.calibration,first_plan_sha:journal.first_plan_sha,previous_sha:journal.previous,
      confirmed:journal.order.length,current_count:plan?.items.length??0,
      restored,batch_size:BATCH_SIZE,batch_target:target,batch_ready:target>0&&restored>=target,
      remaining_to_batch:Math.max(0,target-restored),
      pending_appids:(plan?.items||[]).filter(x=>!done.has(x.input_key)).map(x=>x.appid),
      has_submission:journal.files.intents.length+journal.files.batches.length+journal.files.ready.length>0,
      rank_index:journal.order.map(e=>{
        const span=interval(e.row,journal.plans.get(e.plan_sha).anchor_levels);
        return [e.row.appid,fileId(journal.eventFiles.get(e.input_key)),span,active.has(e.input_key)];
      }),
      ranked:journal.order.map(e=>({input_key:e.input_key,row:e.row,active:active.has(e.input_key)}))};
  }
  // The initial restore validates the whole journal once. Later the worker can
  // retrieve only the full comparison rows in the relevant interval by their
  // exact immutable file IDs, without rereading historical GitHub plans.
  async function readRanked(list,read,folder,ids){
    need(Array.isArray(ids)&&new Set(ids).size===ids.length,"duplicate ranked file reference");
    const files=classify(await listAll(list,folder)),byId=new Map(files.checkpoints.map(f=>[fileId(f),f]));
    const selected=ids.map(id=>{const f=byId.get(id);need(f,"ranked file missing from journal");return f;});
    const raws=await readMany(read,ids);
    return selected.map((f,i)=>{
      const e=validateEvent(checkedRaw(f,raws[i]).doc,f);
      return {file_id:ids[i],input_key:e.input_key,row:e.row};
    });
  }
  async function prepare(list,read,fetchFile,{folder,desc,capsule,row,before_key=null,previous_sha=null,reuse_from=null}){
    const item=verifyCapsule(desc,capsule);
    need(folder==="/Deep-Lite-RESUME/active/"+desc.calibration_key,"wrong active folder");
    need(item.appid===row?.appid,"row does not match assigned game");
    const span=interval(row,desc.anchor_levels);
    const files=classify(await listAll(list,folder));
    need(!files.intents.length&&!files.batches.length&&!files.ready.length&&!files.sent.length,"submission already sealed");
    need((files.checkpoints.at(-1)?.sha??null)===previous_sha&&!files.checkpoints.some(x=>x.key===item.input_key),"stale cursor or already completed game");
    if(before_key!==null){
      const f=files.checkpoints.find(x=>x.key===before_key);
      need(f&&span!==null,"unconfirmed ranked neighbor");
      const e=validateEvent((await checked(read,f)).doc,f);
      need(eq(interval(e.row,desc.anchor_levels),span),"neighbor outside same interval");
    }
    const event={schema:EVENT,seq:files.checkpoints.length+1,previous_sha,plan_sha:desc.plan_sha,
      plan_pin:desc.pin,input_key:item.input_key,item_id:item.item_id,before_key,row};
    if(reuse_from!==null){
      need(typeof reuse_from==="string"&&reuse_from.startsWith("/Deep-Lite-RESUME/archive/"),"invalid archive source");
      const old=await restore(list,read,fetchFile,reuse_from),existing=old.order.find(e=>e.input_key===item.input_key);
      need(existing&&["appid","positives","negatives","nuances","fit_status"].every(k=>eq(existing.row[k],row[k])),"archive evidence changed");
      if(old.calibration===desc.calibration_key){
        const current=await restore(list,read,fetchFile,folder);
        need(eq(interval(existing.row,desc.anchor_levels),span),"restored interval changed");
        const next=insert(current.order,event,desc.anchor_levels).map(x=>x.input_key), prior=old.order.map(x=>x.input_key);
        const common=new Set(prior.filter(k=>next.includes(k)));
        need(eq(prior.filter(k=>common.has(k)),next.filter(k=>common.has(k))),"restored relative order changed");
      }
    }
    return namedFile(event,"checkpoint-"+event.seq+"-"+item.input_key+"-");
  }
  async function confirm(read,{fileId:id,name,sha256,bytes}){
    const f=eventName.exec(name);
    need(f&&f[3]===sha256&&Number.isSafeInteger(bytes)&&bytes>0,"invalid checkpoint receipt");
    const raw=await readText(read,id);
    need(bytesOf(raw)===bytes&&shaOf(raw)===sha256,"durable checkpoint bytes mismatch");
    const e=validateEvent(JSON.parse(raw),{seq:Number(f[1]),key:f[2]});
    return {seq:e.seq,input_key:e.input_key,previous_sha:sha256,file_id:id};
  }
  // Select exact current completions in immutable checkpoint sequence, then
  // transmit their existing comparative order. Historical rows never count.
  // V2 intents and legacy full batches must reconstruct their original bytes.
  function render(journal,plan,legacyComplete=false){
    need(plan&&journal.calibration===plan.calibration_key,"wrong batch calibration");
    const active=new Map(plan.items.map(x=>[x.input_key,x])),rows=[],selected_files=[];
    const target=legacyComplete?active.size:Math.min(BATCH_SIZE,active.size);
    const completed=journal.order.filter(e=>active.has(e.input_key)).sort((a,b)=>a.seq-b.seq);
    need(target>0&&completed.length>=target,"incomplete current cohort; keep checkpoints");
    const selected=new Set(completed.slice(0,target).map(e=>e.input_key));
    for(const e of journal.order){
      if(selected.has(e.input_key)){
        need(e.row.appid===active.get(e.input_key).appid,"batch item mismatch");
        interval(e.row,plan.anchor_levels);rows.push(e.row);selected.delete(e.input_key);
        const f=journal.eventFiles.get(e.input_key);need(f,"selected checkpoint missing");
        selected_files.push({file_id:fileId(f),sha256:f.sha});
      }
    }
    need(selected.size===0&&rows.length===target,"incomplete selected batch");
    const payload='{"contract":"DEEP-LITE-MANUAL-BATCH-V1","manifest_id":"'+plan.manifest_id+'","ranked_games":[\n'+
      rows.map(stable).join(",\n")+"\n]}\n";
    return {payload,sha256:shaOf(payload),bytes:bytesOf(payload),rows:rows.length,selected_files};
  }
  function intentDoc(journal,plan,batch,legacyComplete=false){
    return {schema:legacyComplete?LEGACY_INTENT:INTENT,pin:plan.pin,plan_sha:planSha(plan),manifest_id:plan.manifest_id,
      last_checkpoint_sha:journal.previous,batch_sha256:batch.sha256,bytes:batch.bytes,rows:batch.rows};
  }
  async function seal(list,read,fetchFile,folder,plan){
    const j=await restore(list,read,fetchFile,folder,plan);
    need(!j.files.intents.length&&!j.files.batches.length&&!j.files.ready.length&&!j.files.sent.length,"submission already sealed");
    return namedFile(intentDoc(j,plan,render(j,plan)),"intent-");
  }
  // A compact recipe names the verified immutable files in final rank order.
  // Materialize these exact Library files as raw bytes; no model serialization.
  // The local packer can only produce the exact already-computed batch digest.
  function readyRecipe(j,plan,batch){
    need(h64(j.previous)&&batch.selected_files.length===batch.rows,"invalid ready recipe");
    const stamp=new Date().toISOString().slice(0,19).replace("T","_").replace(/:/g,"-")+"Z_";
    return {name:stamp+"ready-"+plan.pin+"-"+j.previous+"-"+batch.sha256+".json",
      manifest_id:plan.manifest_id,sha256:batch.sha256,bytes:batch.bytes,rows:batch.rows,
      files:batch.selected_files};
  }
  function prepareReady(j,plan){
    need(!j.files.intents.length&&!j.files.batches.length&&!j.files.ready.length&&!j.files.sent.length,"submission already sealed");
    return readyRecipe(j,plan,render(j,plan));
  }
  function checkIntent(doc,plan,tip){
    need((doc?.schema===INTENT||doc?.schema===LEGACY_INTENT)&&
      exactKeys(doc,["schema","pin","plan_sha","manifest_id","last_checkpoint_sha","batch_sha256","bytes","rows"])&&
      doc.pin===plan.pin&&doc.plan_sha===planSha(plan)&&doc.manifest_id===plan.manifest_id&&
      doc.last_checkpoint_sha===tip&&h64(doc.batch_sha256)&&Number.isSafeInteger(doc.bytes)&&doc.bytes>0&&
      doc.rows===(doc.schema===LEGACY_INTENT?plan.items.length:Math.min(BATCH_SIZE,plan.items.length))&&doc.rows>0,
      "invalid exact submission intent");
  }
  // Old intent-only journals were already sealed from the fully verified journal.
  // Recover once by proving the immutable chain and exact original batch digest.
  // No repeated historical plan fetches are needed to reproduce sealed bytes.
  async function recoverIntentRecipe(read,fetchFile,folder,files,currentPlan){
    const all=[files.intents[0],...files.checkpoints];
    const raw=await readMany(read,all.map(fileId));
    const {doc}=checkedRaw(all[0],raw[0]);
    const plan=await resolver(fetchFile,currentPlan)(doc.pin);
    need(plan.calibration_key===folder.split("/").at(-1),"intent calibration mismatch");
    const tip=files.checkpoints.at(-1)?.sha;
    checkIntent(doc,plan,tip);
    let order=[],previous=null;
    const eventFiles=new Map();
    for(let i=0;i<files.checkpoints.length;i++){
      const f=files.checkpoints[i],e=validateEvent(checkedRaw(f,raw[i+1]).doc,f);
      need(e.previous_sha===previous,"broken sealed checkpoint chain");
      order=insert(order,e,plan.anchor_levels);eventFiles.set(e.input_key,f);previous=f.sha;
    }
    const j={order,eventFiles,previous,calibration:plan.calibration_key};
    const batch=render(j,plan,doc.schema===LEGACY_INTENT);
    need(eq(doc,intentDoc(j,plan,batch,doc.schema===LEGACY_INTENT)),"sealed batch cannot be reconstructed exactly");
    return readyRecipe(j,plan,batch);
  }
  function payloadRead(payload){
    const lines=payload.slice(0,-1).split("\n");
    return async({read:[q]})=>{
      const end=Math.min(lines.length,q.start_line+q.max_lines-1);
      return {results:[{start_line:q.start_line,end_line:end,total_lines:lines.length,content:lines.slice(q.start_line-1,end)}]};
    };
  }
  // Ready-first recovery: read the complete saved batch, not its checkpoints.
  // History lookup still disambiguates a previously committed/deleted path.
  async function reconcile(list,read,fetch,fetchFile,createFile,{folder,pin,currentPlan,submit=false}){
    const files=classify(await listAll(list,folder));
    let plan,batch,source,sent=null;
    if(files.ready.length){
      source=files.ready[0];
      plan=await resolver(fetchFile,currentPlan)(source.pin);
      need(plan.calibration_key===folder.split("/").at(-1),"ready calibration mismatch");
      const {raw}=await checked(read,source);
      batch={payload:raw,sha256:source.sha,bytes:bytesOf(raw),rows:Math.min(BATCH_SIZE,plan.items.length)};
      if(files.intents.length){
        const {doc}=await checked(read,files.intents[0]);
        checkIntent(doc,plan,source.last_checkpoint_sha);
        need(doc.batch_sha256===batch.sha256&&doc.bytes===batch.bytes,"ready/intent bytes conflict");
        batch.rows=doc.rows;
      }
      const verified=await readResumeBatch(payloadRead(raw),{fileId:fileId(source),manifest_id:plan.manifest_id,
        expectedSha:batch.sha256,expectedBytes:batch.bytes,rows:batch.rows});
      const ids=new Set(plan.items.map(x=>x.appid));
      for(const row of verified.batch.ranked_games){
        need(ids.has(row.appid),"ready row outside original plan");interval(row,plan.anchor_levels);
      }
    }else if(files.intents.length){
      // Never send from a reconstructed in-memory legacy journal again.
      // Return the compact exact recipe for its one-time durable migration.
      return {status:"prepare_ready",recipe:await recoverIntentRecipe(read,fetchFile,folder,files,currentPlan)};
    }else if(files.batches.length){
      // Original V1 full-batch format remains readable.
      const j=await restore(list,read,fetchFile,folder,currentPlan,files);
      source=files.batches[0];
      const plans=[...j.plans.values()].filter(p=>p.manifest_id===source.manifest_id);
      need(plans.length===1,"legacy batch lacks unique exact plan");
      plan=plans[0];batch=render(j,plan,true);
      const raw=await readText(read,fileId(source));
      need(raw===batch.payload,"legacy saved batch differs from recovered order");
      if(files.sent.length){
        sent=(await checked(read,files.sent[0])).doc;
        need(exactKeys(sent,["schema","path","manifest_id","commit","sha256","file_id","rows"])&&sent.schema==="DEEP-LITE-RESUME-SENT-V1"&&sent.manifest_id===plan.manifest_id&&
          sent.path===plan.submission_path&&sent.sha256===batch.sha256&&sent.rows===batch.rows&&
          h40(sent.commit)&&typeof sent.file_id==="string"&&sent.file_id,"invalid legacy sent marker");
      }
    }else return {status:"no_batch"};
    const args={fileId:fileId(source),manifest_id:plan.manifest_id,expectedSha:batch.sha256,
      expectedBytes:batch.bytes,rows:batch.rows,pin,originalPlan:plan,currentPlan,sent};
    const reader=payloadRead(batch.payload);
    const state=await inspectResumeSubmission(reader,fetch,fetchFile,args);
    if(state.status!=="not_submitted"||!submit)return state;
    return await publishResumeBatch(reader,createFile,args);
  }
  return {describe,page,verifyCapsule,interval,insert,listAll,readText,readMany,restore,view,readRanked,prepare,confirm,render,seal,prepareReady,reconcile,planSha};
})();
if(typeof module!=="undefined")module.exports.directResume=directResume;


// Owner-authorized lightweight transport. New filenames carry only the
// metadata necessary for resuming and preserving the analyst's rank order.
// No hash chain, upload readback, historical plan replay or local batch QA.
// Existing V1/V2 checkpoints remain readable; old sealed journals retain
// their legacy recovery path. GitHub is the sole result acceptance authority.
const lightResume = (() => {
  const ROOT="/Deep-Lite-RESUME";
  const oldName=/^(?:\d{4}-\d{2}-\d{2}_\d{2}-\d{2}-\d{2}Z_)?checkpoint-(\d+)-([a-f0-9]{64})-[a-f0-9]{64}\.json$/;
  const newName=/^\d{4}-\d{2}-\d{2}_\d{2}-\d{2}-\d{2}Z_light-(\d+)-([a-f0-9]{64})-(x|\d+)-(x|\d+)-(end|[a-f0-9]{64})(?:-pin-([a-f0-9]{40}))?\.json$/;
  const stamp=()=>new Date().toISOString().slice(0,19).replace("T","_").replace(/:/g,"-")+"Z_";
  async function listFiles(list,folder,recursive=false){
    let cursor, all=[];
    do {
      const r=await list({surface:"library",library_path:folder,recursive,limit:100,...(cursor?{cursor}:{})});
      if(!Array.isArray(r?.items)||r.warnings?.length)throw Error("Library listing unavailable or incomplete");
      all.push(...r.items);cursor=r.next_cursor;
    }while(cursor);
    return all;
  }
  function record(f){
    const name=f.name??f.path?.split("/").at(-1);
    const n=newName.exec(name),o=oldName.exec(name);
    if(!n&&!o)return null;
    const m=n||o;
    return {name,path:f.path,file_id:f.file_id,seq:Number(m[1]),key:m[2],created_at:f.created_at??null,
      ...(n?{hi:n[3]==="x"?null:Number(n[3]),lo:n[4]==="x"?null:Number(n[4]),before_key:n[5]==="end"?null:n[5],...(n[6]?{plan_pin:n[6]}:{})}:{legacy:true})};
  }
  function records(files){return files.map(record).filter(Boolean).sort((a,b)=>a.seq-b.seq||a.name.localeCompare(b.name));}
  function progress(plan,files){
    const saved=records(files),done=new Set(saved.map(x=>x.key));
    const pending=(plan?.items??[]).filter(x=>!done.has(x.input_key));
    const current=(plan?.items.length??0)-pending.length,target=Math.min(40,plan?.items.length??0);
    return {current_count:plan?.items.length??0,saved_current:current,saved_total:saved.length,
      next_seq:(saved.at(-1)?.seq??0)+1,last_file:saved.at(-1)?.name??null,
      batch_target:target,remaining_to_batch:Math.max(0,target-current),
      pending_appids:pending.map(x=>x.appid),records:saved,
      legacy_sealed:files.some(f=>/(?:^|_)(?:ready-|intent-|batch_)/.test(f.name??"")||f.name==="sent.json")};
  }
  function levels(plan){return [...new Set([56,...Object.values(plan.anchor_levels),0])].sort((a,b)=>b-a);}
  function placement(plan,row){
    if(row.fit_status!=="fit")return {hi:null,lo:null};
    const l=levels(plan);
    return {hi:l.indexOf(row.higher_anchor_id===null?56:plan.anchor_levels[row.higher_anchor_id]),
      lo:l.indexOf(row.lower_anchor_id===null?0:plan.anchor_levels[row.lower_anchor_id])};
  }
  // Serialize only. No Library or GitHub tool is called, no readback required.
  function prepare(plan,{appid,seq,row,before_key=null}){
    const item=plan.items.find(x=>x.appid===String(appid));
    if(!item)throw Error("game outside pinned assignment");
    const {hi,lo}=placement(plan,row);
    const name=stamp()+"light-"+seq+"-"+item.input_key+"-"+(hi??"x")+"-"+(lo??"x")+"-"+(before_key??"end")+"-pin-"+plan.pin+".json";
    return {name,payload:JSON.stringify(row,null,2)+"\n",record:{name,seq,key:item.input_key,hi,lo,before_key,plan_pin:plan.pin}};
  }
  // This is retrieval, not validation: read actual bytes needed for semantic
  // comparison or assembly, and parse them once. No hash/size/duplicate QA.
  async function readDocs(read,rs){
    const docs=[];
    for(let i=0;i<rs.length;i+=5){
      const group=rs.slice(i,i+5),states=group.map(r=>({r,next:1,text:[]}));
      let pending=states;
      while(pending.length){
        const result=await read({read:pending.map(s=>({ref_id:s.r.file_id,mode:"full",start_line:s.next,max_lines:1000,include_images:false}))});
        if(!Array.isArray(result?.results)||result.results.length!==pending.length)throw Error("cannot retrieve checkpoint content");
        pending.forEach((s,j)=>{
          const x=result.results[j];s.text.push(x.content.join("\n"));
          const more=x.next_start_line??(x.end_line<x.total_lines?x.end_line+1:null);
          if(more!==null&&more!==undefined&&more<=s.next)throw Error("cannot continue checkpoint retrieval");
          s.next=more??null;
        });
        pending=states.filter(s=>s.next!==null);
      }
      docs.push(...states.map(s=>JSON.parse(s.text.join("\n"))));
    }
    return docs;
  }
  const headerKeys=["before_key","fit_status","higher_anchor_id","lower_anchor_id"];
  function legacyHeader(s){
    const h={};
    for(const k of headerKeys){
      const m=new RegExp('"'+k+'"\\s*:\\s*(null|"(?:[^"\\\\]|\\\\.)*")').exec(s);
      if(!m)return null;
      h[k]=JSON.parse(m[1]);
    }
    return h;
  }
  // Only for old V1/V2 names that do not encode rank placement. Read their
  // short headers on demand, not their analysis text or historical plans.
  async function legacyPlacements(read,plan,rs,known=new Map()){
    const out=new Map(),unread=[];
    for(const r of rs.filter(r=>r.legacy)){
      const d=known.get(r.file_id);
      if(d)out.set(r.file_id,{...placement(plan,d.row),before_key:d.before_key});
      else unread.push(r);
    }
    for(let i=0;i<unread.length;i+=5){
      const states=unread.slice(i,i+5).map(r=>({r,next:1,text:""}));
      let pending=states;
      while(pending.length){
        const result=await read({read:pending.map(s=>({ref_id:s.r.file_id,mode:"full",start_line:s.next,max_lines:14,include_images:false}))});
        if(!Array.isArray(result?.results)||result.results.length!==pending.length)throw Error("cannot retrieve legacy comparison header");
        pending.forEach((s,j)=>{
          const x=result.results[j];s.text+="\n"+x.content.join("\n");
          const h=legacyHeader(s.text);
          if(h){out.set(s.r.file_id,{...placement(plan,h),before_key:h.before_key});s.next=null;}
          else{
            const more=x.next_start_line??(x.end_line<x.total_lines?x.end_line+1:null);
            if(more===null||more===undefined||more<=s.next)throw Error("legacy comparison metadata unavailable");
            s.next=more;
          }
        });
        pending=states.filter(s=>s.next!==null);
      }
    }
    return out;
  }
  function ordered(rs){
    const order=[];
    for(const r of rs){
      if(r.hi===null){order.push(r);continue;}
      const same=x=>x.hi===r.hi&&x.lo===r.lo;
      let at=r.before_key===null?-1:order.findIndex(x=>same(x)&&x.key===r.before_key);
      if(at<0){
        at=order.findIndex(x=>x.hi===null||x.hi>r.hi);
        if(at<0)at=order.length;
      }
      order.splice(at,0,r);
    }
    return order;
  }
  async function ranking(read,plan,rs,known=new Map()){
    const old=await legacyPlacements(read,plan,rs,known);
    return ordered(rs.map(r=>r.legacy?{...r,...old.get(r.file_id)}:r));
  }
  async function readRows(read,rs){
    const docs=await readDocs(read,rs);
    return rs.map((r,i)=>({key:r.key,file_id:r.file_id,row:r.legacy?docs[i].row:docs[i]}));
  }
  function archiveMatches(files,keys){
    const wanted=new Set(keys),out=new Map();
    const date=r=>r.created_at??(/^\d{4}-/.test(r.name)?r.name.slice(0,20).replace("_","T").replace(/T(\d{2})-(\d{2})-(\d{2})Z/,"T$1:$2:$3Z"):"");
    for(const r of records(files).sort((a,b)=>date(a).localeCompare(date(b))||a.name.localeCompare(b.name)))
      if(wanted.has(r.key))out.set(r.key,r);
    return [...out.values()];
  }
  // One assembly of available selected files and one create-only write.
  // Never pre-check GitHub history, checksum files, or poll for acceptance.
  async function assemble(list,read,createFile,{folder,plan,files=null,closeOldProfile=false}){
    files=files??await listFiles(list,folder);
    const saved=records(files),wanted=new Set(plan.items.map(x=>x.input_key));
    const target=closeOldProfile?Math.min(40,new Set(saved.filter(r=>wanted.has(r.key)).map(r=>r.key)).size):Math.min(40,wanted.size);
    const selected=saved.filter(r=>wanted.delete(r.key)).slice(0,target);
    if(!target||selected.length<target)return {status:"incomplete",rows:selected.length,target};
    const docs=await readDocs(read,selected),known=new Map(selected.map((r,i)=>[r.file_id,docs[i]]));
    const ranked=await ranking(read,plan,saved,known);
    const rows=ranked.filter(r=>known.has(r.file_id)).map(r=>r.legacy?known.get(r.file_id).row:known.get(r.file_id));
    const content=JSON.stringify({contract:"DEEP-LITE-MANUAL-BATCH-V1",manifest_id:plan.manifest_id,ranked_games:rows})+"\n";
    const result=await createFile({repository_full_name:REPO,branch:"main",path:plan.submission_path,content,
      message:"data(deep-lite): submit lightweight resumed comparative batch"});
    return {status:result?.result?.commit_sha?"submitted_not_accepted":"submission_unconfirmed",
      path:plan.submission_path,commit:result?.result?.commit_sha??null,rows:rows.length};
  }
  async function submit(list,read,createFile,{folder,plan}){
    return assemble(list,read,createFile,{folder,plan});
  }

  // Exceptional owner-approved closure of an older profile cohort. A
  // filename pin is a retrieval hint, not authorization. Reconstruct the
  // exact GitHub plan, verify calibration and all saved input keys, then
  // send the unchanged rows under its original manifest. GitHub decides
  // sale continuity and acceptance; never rebind to current profile.
  async function closeOldProfile(list,read,createFile,fetchFile,searchCommits,{folder,currentWork,currentPin,files=null}){
    const currentPlan=buildResumePlan(currentWork,currentPin);
    const calibration=folder.split("/").at(-1);
    need(h64(calibration)&&folder===ROOT+"/active/"+calibration,"invalid old active folder");
    files=files??await listFiles(list,folder);
    const old=records(files);
    if(progress(currentPlan,files).legacy_sealed)return {status:"legacy_sealed"};
    if(!old.length)return {status:"empty_old_folder"};
    if(currentPlan?.calibration_key===calibration)return {status:"same_calibration"};
    const keys=new Set(old.map(x=>x.key));
    const pins=[...new Set(old.map(x=>x.plan_pin).filter(h40))];
    // #929 files without a pin are still readable. One bounded exceptional
    // search of writer commits preceding the oldest saved checkpoint; no
    // history scan in ordinary starts and no per-game content read.
    const dated=old.map(r=>r.created_at??r.name.slice(0,20).replace("_","T").replace(/T(\d{2})-(\d{2})-(\d{2})Z/,"T$1:$2:$3Z"))
      .filter(x=>typeof x==="string"&&Number.isFinite(Date.parse(x))).sort();
    const before=dated[0];
    const tried=new Set();
    let sameProfile=false;
    const profileFields=new Set(["profile_blob_sha","profile_content_sha256","profile_semantic_sha256"]);
    const global=w=>Object.fromEntries(Object.entries(w.semantic_bindings??{}).filter(([k])=>!profileFields.has(k)));
    async function candidate(pin){
      if(!h40(pin)||tried.has(pin))return null;
      tried.add(pin);
      const response=await fetchFile({repository_full_name:REPO,path:"data/production/pre_ai/deep_lite_work.json",ref:pin});
      if(!response?.result?.content)return null;
      const work=JSON.parse(response.result.content),plan=buildResumePlan(work,pin);
      if(!plan||plan.calibration_key!==calibration)return null;
      const currentIdentity=currentWork.profile_pin?.profile_identity,oldIdentity=work.profile_pin?.profile_identity;
      if(!currentIdentity||!oldIdentity||currentIdentity.repository!==oldIdentity.repository||currentIdentity.path!==oldIdentity.path)
        return null;
      if(currentIdentity.content_sha256===oldIdentity.content_sha256){
        sameProfile=true;return null;
      }
      if(stable(global(work))!==stable(global(currentWork)))return null;
      const assigned=new Set(plan.items.map(i=>i.input_key));
      if([...keys].some(k=>!assigned.has(k)))return null;
      if(keys.size>40)return null; // do not archive an unsent surplus
      return plan;
    }
    for(const pin of pins){
      const plan=await candidate(pin);
      if(plan)return assemble(list,read,createFile,{folder,plan,files,closeOldProfile:true});
    }
    if(!sameProfile&&before&&typeof searchCommits==="function"){
      const result=await searchCommits({repository_full_name:REPO,
        query:"ingest independent exact-bound one-pass results committer-date:<="+new Date(before).toISOString(),
        topn:32,sort:"committer-date",order:"desc"});
      for(const c of result?.result?.commits??[]){
        const stamp=c.created_at??c.commit?.committer?.date??c.commit?.author?.date;
        if(!stamp||Date.parse(stamp)>Date.parse(before))continue;
        const plan=await candidate(c.sha);
        if(plan)return assemble(list,read,createFile,{folder,plan,files,closeOldProfile:true});
      }
    }
    return {status:sameProfile?"same_profile_anchor_drift":"original_manifest_unproved",
      saved:keys.size,attempted_pins:tried.size};
  }
  return {ROOT,listFiles,records,progress,placement,prepare,ranking,readRows,archiveMatches,submit,closeOldProfile,ordered};
})();
if(typeof module!=="undefined")module.exports.lightResume=lightResume;

// Reserved delivery: deterministic retrieval of already issued GitHub work.
// No AppID selection, reservation, acceptance or semantic validation here.
const RESERVED_REPO="kentrap2011-hub/steam-kz-deals-2";
const RESERVED_INBOX="data/ai_inbox/deep_lite/results";
const READY_NAME=/^ready_(\d{12})_([a-f0-9]{64})\.work$/;
const RETIRED_NAME=/^retired_(\d{12})_([a-f0-9]{64})\.work$/;
const RESULT_NAME=/^batch_([a-f0-9]{64})\.json$/;
function selectReservedBatch(entries){
  need(Array.isArray(entries),"invalid GitHub ready listing");
  const pending=new Set(entries.filter(x=>x.type==="file").map(x=>RESULT_NAME.exec(x.name)?.[1]).filter(Boolean));
  const ready=entries.filter(x=>x.type==="file"&&READY_NAME.test(x.name))
    .sort((a,b)=>a.name.localeCompare(b.name));
  const pendingRetiredSequences=new Set(entries.filter(x=>x.type==="file")
      .map(x=>RETIRED_NAME.exec(x.name)).filter(x=>x&&pending.has(x[2])).map(x=>x[1]));
  // A rebuffer overlap hold protects possibly started new assignments.
  // Pending retired work without a same-sequence successor may overlap
  // any new sequence; do not deliver new work until canonical intake.
  if(entries.some(x=>x.type==="file"&&/^rebuffer_hold_[0-9a-f]{64}\.work$/.test(x.name))
      ||[...pendingRetiredSequences].some(seq=>!ready.some(x=>READY_NAME.exec(x.name)[1]===seq)))return null;
  const next=ready.find(x=>!pending.has(READY_NAME.exec(x.name)[2])
    &&!pendingRetiredSequences.has(READY_NAME.exec(x.name)[1]));
  if(!next)return null;
  need(next.path===RESERVED_INBOX+"/"+next.name,"wrong reserved path");
  return {work_path:next.path,manifest_id:READY_NAME.exec(next.name)[2]};
}
function responseJson(r){need(typeof r?.result?.content==="string","GitHub read unconfirmed");return JSON.parse(r.result.content);}
function absent(e){return /(?:\b404\b|NOT_FOUND)/.test(String(e?.message??e));}
async function reservedListing(fetch){
  const base="https://api.github.com/repos/"+RESERVED_REPO;
  const pin=responseJson(await fetch({url:base+"/git/ref/heads/main"})).object.sha;
  need(h40(pin),"invalid current GitHub pin");
  let entries;
  try{entries=responseJson(await fetch({url:base+"/contents/"+RESERVED_INBOX+"?ref="+pin}));}
  catch(e){if(!absent(e))throw e;entries=[];}
  need(Array.isArray(entries),"invalid ready directory");
  return {pin,entries};
}
async function nextReservedBatch(fetch,fetchFile){
  const {pin,entries}=await reservedListing(fetch);
  const selected=selectReservedBatch(entries);
  if(!selected)return {status:"no_ready_batch"};
  const work=responseJson(await fetchFile({repository_full_name:RESERVED_REPO,path:selected.work_path,ref:pin}));
  need(work.manual_manifest_id===selected.manifest_id&&work.reserved_batch?.contract==="DEEP-LITE-RESERVED-BATCH-V1"
    &&h40(work.reserved_batch.source_pin)&&work.items.length===work.reserved_batch.target_count
    &&work.items.length>0&&work.items.length<=40,"invalid issued reserved assignment");
  const plan=buildResumePlan(work,pin);
  return {status:"ready",pin,work_path:selected.work_path,work,plan};
}
// Narrow interruption recovery only when an already-full restored Page might
// have been sent. Normal successful writes never invoke this function.
async function recoverReservedSubmission(fetch,fetchFile,{work_path,manifest_id}){
  need(h64(manifest_id)&&work_path.startsWith(RESERVED_INBOX+"/")
    &&READY_NAME.exec(work_path.split("/").at(-1))?.[2]===manifest_id,"invalid original ready identity");
  const {pin,entries}=await reservedListing(fetch);
  const path=RESERVED_INBOX+"/batch_"+manifest_id+".json";
  const issued=entries.some(x=>x.type==="file"&&(x.path===work_path||x.path===work_path.replace("/ready_","/retired_")));
  const pending=entries.some(x=>x.type==="file"&&x.path===path);
  if(issued&&!pending)return {status:"not_submitted"};
  const base="https://api.github.com/repos/"+RESERVED_REPO;
  const history=responseJson(await fetch({url:base+"/commits?sha="+pin+"&path="+encodeURIComponent(path)+"&per_page=3"}));
  need(Array.isArray(history),"invalid exact result history");
  for(const entry of history){
    if(!h40(entry.sha))continue;
    try{
      const doc=responseJson(await fetchFile({repository_full_name:RESERVED_REPO,path,ref:entry.sha}));
      if(doc.contract==="DEEP-LITE-MANUAL-BATCH-V1"&&doc.manifest_id===manifest_id)
        return {status:"submitted_not_accepted",path,commit:entry.sha,rows:doc.ranked_games?.length??null};
    }catch(e){if(!absent(e))throw e;}
  }
  return {status:"submission_unconfirmed",path};
}
if(typeof module!=="undefined")Object.assign(module.exports,{selectReservedBatch,nextReservedBatch,recoverReservedSubmission});

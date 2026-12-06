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

// Exact local-file bridge adapted from the reviewed Dossier R06 transport.
// No worker reserialization, no game limit, one create-only GitHub write.
async function publishResumeBatch(read,createFile,{fileId,manifest_id,expectedSha,expectedBytes,rows}){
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
  const path="data/ai_inbox/deep_lite/results/batch_"+manifest_id+".json";
  const result=await createFile({repository_full_name:REPO,branch:"main",path,content:payload,
    message:"data(deep-lite): submit complete resumed comparative batch"});
  need(h40(result?.result?.commit_sha),"ambiguous create; reconcile exact committed path, do not retry blindly");
  return {status:"submitted_not_accepted",path,commit:result.result.commit_sha,rows,sha256:expectedSha,
    fileReadCalls:pages,githubWriteCalls:1};
}
if(typeof module!=="undefined")module.exports={buildResumePlan,publishResumeBatch,hash,batchSha256,utf8Bytes};

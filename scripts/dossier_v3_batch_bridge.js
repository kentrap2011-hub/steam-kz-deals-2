// Trusted reviewed helper for Code Mode. No network except supplied adapters.
const BATCH_REPO = "kentrap2011-hub/steam-kz-deals-2";
const BATCH_TERMINAL = new Set(["accepted","rejected_validation","rejected_collision",
  "rejected_canonical","excluded_current_scope","duplicate_ticket"]);
const BATCH_FIELDS = ["title","steam_appid","original_work_year","target_edition_year",
 "edition_scope","game_concept","gameplay_mechanics_and_feel","positives","negatives",
 "progression_and_upgrades","difficulty_and_accessibility","game_modes_and_coop",
 "structure_and_pacing","length_variety_replay","technical_and_localization","conflicting_views",
 "additional_nuances_and_unknowns","optional_source_links"];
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
async function readR06BatchOccupancy(fetch,fetchFile,pin,snapshot) {
  if(!/^[a-f0-9]{40}$/.test(pin)||!/^[a-f0-9]{64}$/.test(snapshot))throw Error("Invalid batch START pin");
  const prefix="https://api.github.com/repos/"+BATCH_REPO+"/contents/";
  async function dir(path){
    const r=await fetch({url:prefix+path+"?ref="+pin});
    if(typeof r?.result?.content!=="string")throw Error("Batch metadata unavailable");
    const a=JSON.parse(r.result.content);
    if(!Array.isArray(a)||a.length>=1000||a.some(x=>typeof x.name!=="string"||typeof x.path!=="string"))throw Error("Incomplete batch directory listing");
    return a;
  }
  const input="data/ai_inbox/dossier_v3_batches", output="data/control/dossier_v3/batch_outcomes";
  async function snapshotDir(parent,folder){
    const p=await dir(parent);
    const matches=p.filter(x=>x.path===folder);
    if(!matches.length)return [];
    if(matches.length!==1||matches[0].type!=="dir")throw Error("Invalid batch root");
    const children=await dir(folder);
    const s=children.filter(x=>x.path===folder+"/"+snapshot);
    if(!s.length)return [];
    if(s.length!==1||s[0].type!=="dir")throw Error("Invalid snapshot directory");
    return dir(folder+"/"+snapshot);
  }
  const inputs=await snapshotDir("data/ai_inbox",input);
  if(!inputs.length)return {excludedIds:[],batches:0};
  const outputs=await snapshotDir("data/control/dossier_v3",output);
  const excluded=new Set();
  for(const item of inputs) {
    const m=/^([a-f0-9]{40})--([a-f0-9]{64})\.jsonl$/.exec(item.name);
    if(!m||item.type!=="file")throw Error("Invalid prior batch metadata");
    const matches=outputs.filter(x=>x.name===m[1]+"--"+m[2]+".json");
    if(matches.length!==1||matches[0].type!=="file")
      throw Error("BLOCKED_PENDING_BATCH: "+item.path);
    const r=await fetchFile({repository_full_name:BATCH_REPO,path:matches[0].path,ref:pin});
    if(r?.result?.sha!==matches[0].sha||typeof r.result.content!=="string")throw Error("Invalid terminal report blob");
    const x=JSON.parse(r.result.content);
    if(x.schema!=="DOSSIER-V3-BATCH-TERMINAL-V1"||x.batch_path!==item.path||
      x.batch_sha256!==m[2]||x.snapshot_id!==snapshot||!Array.isArray(x.rows)||x.rows.length<1||x.rows.length>40||
      x.rows.some((row,i)=>row.row!==i+1||!BATCH_TERMINAL.has(row.state)))throw Error("Invalid prior batch terminal report");
    for(const row of x.rows)if(row.assigned_appid!==null){
      if(typeof row.assigned_appid!=="string"||! /^[1-9]\d*$/.test(row.assigned_appid))throw Error("Invalid prior batch identity");
      excluded.add(row.assigned_appid);
    }
  }
  return {excludedIds:[...excluded],batches:inputs.length};
}
async function publishLocalBatch(read,createFile,{fileId,pin,snapshot,expectedSha,expectedBytes,completed}) {
  if(typeof fileId!=="string"||!fileId||! /^[a-f0-9]{40}$/.test(pin)||
     ! /^[a-f0-9]{64}$/.test(snapshot)||! /^[a-f0-9]{64}$/.test(expectedSha)||
     !Number.isSafeInteger(expectedBytes)||expectedBytes<1||!Array.isArray(completed)||
     completed.length<1||completed.length>40||new Set(completed.map(x=>x[0])).size!==completed.length)
    throw Error("Invalid exact local batch handoff");
  let next=1,pages=0;
  const rows=[];
  while(next<=completed.length){
    const r=await read({read:[{ref_id:fileId,mode:"full",start_line:next,max_lines:4,include_images:false}]});
    pages++;
    const x=r?.results?.[0];
    if(!x||x.start_line!==next||!Number.isInteger(x.end_line)||x.end_line<next||
       x.end_line>completed.length||x.total_lines!==completed.length||
       !Array.isArray(x.content)||x.content.some(y=>typeof y!=="string"))
      throw Error("Incomplete or changed exact local file page");
    const lines=x.content.join("\n").split("\n").filter(y=>y.length>0);
    if(lines.length!==x.end_line-next+1)throw Error("Local line count mismatch");
    for(const line of lines){
      const o=JSON.parse(line), pair=completed[rows.length];
      if(!o||Array.isArray(o)||Object.keys(o).length!==18||BATCH_FIELDS.some(k=>!Object.hasOwn(o,k))||
         o.steam_appid!==pair[0]||o.title!==pair[1])throw Error("Local exact table/identity mismatch");
      rows.push(line);
    }
    next=x.end_line+1;
  }
  const payload=rows.join("\n")+"\n", bytes=utf8Bytes(payload);
  if(rows.length!==completed.length||bytes.length!==expectedBytes||batchSha256(bytes)!==expectedSha)
    throw Error("Local file SHA256 mismatch; no GitHub write");
  const path="data/ai_inbox/dossier_v3_batches/"+snapshot+"/"+pin+"--"+expectedSha+".jsonl";
  // Exactly one create-only write; no model-mediated reserialization.
  const result=await createFile({repository_full_name:BATCH_REPO,branch:"main",path,content:payload,
    message:"data(v3): submit completed local R06 JSONL batch"});
  if(!/^[a-f0-9]{40}$/.test(result?.result?.commit_sha||""))
    throw Error("Ambiguous batch create; inspect exact GitHub path once, never retry blindly");
  return {status:"batch_submitted_not_canonical_acceptance",path,commit:result.result.commit_sha,
    rows:rows.length,bytes:bytes.length,sha256:expectedSha,fileReadCalls:pages,githubWriteCalls:1};
}

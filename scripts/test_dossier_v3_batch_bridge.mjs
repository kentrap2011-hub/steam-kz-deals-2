import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {createHash} from "node:crypto";
const code=readFileSync(new URL("./dossier_v3_batch_bridge.js",import.meta.url),"utf8");
const {utf8Bytes,batchSha256,publishLocalBatch,readR06BatchOccupancy,BATCH_FIELDS}=new Function(code+
 "\nreturn {utf8Bytes,batchSha256,publishLocalBatch,readR06BatchOccupancy,BATCH_FIELDS};")();
const hash=s=>createHash("sha256").update(s,"utf8").digest("hex");
test("portable SHA256 exact UTF-8 including astral and non-ASCII",()=>{
  for(const s of ["","abc","Игры 🎮\n","а".repeat(200000)])assert.equal(batchSha256(utf8Bytes(s)),hash(s));
});
const rows=[1,2,3].map(n=>JSON.stringify(Object.fromEntries(BATCH_FIELDS.map(k=>[k,k==="steam_appid"?String(n):k==="title"?"Игра "+n:k.endsWith("_year")?2020:"Текст 🎮"]))));
const content=rows.join("\n")+"\n";
const args={fileId:"exact-file",pin:"a".repeat(40),snapshot:"b".repeat(64),expectedSha:hash(content),
 expectedBytes:Buffer.byteLength(content),completed:rows.map(x=>{const o=JSON.parse(x);return[o.steam_appid,o.title]})};
const read=async({read:[r]})=>({results:[{start_line:r.start_line,end_line:Math.min(r.start_line,rows.length),total_lines:rows.length,content:[rows[r.start_line-1]]}]});
test("one write uses exactly original UTF-8 bytes after multi-page read",async()=>{
  let calls=0;
  const out=await publishLocalBatch(read,async p=>{
    calls++;assert.equal(p.content,content);assert.equal(p.branch,"main");assert.ok(p.path.endsWith(args.expectedSha+".jsonl"));
    return {result:{commit_sha:"c".repeat(40)}};
  },args);
  assert.equal(calls,1);assert.equal(out.rows,3);assert.equal(out.fileReadCalls,3);
});
test("bad digest, partial read or wrong identity causes zero writes",async()=>{
  let calls=0;const write=async()=>{calls++;throw Error("unexpected write")};
  await assert.rejects(publishLocalBatch(read,write,{...args,expectedSha:"0".repeat(64)}),/SHA256/);
  await assert.rejects(publishLocalBatch(async()=>({results:[]}),write,args),/Incomplete/);
  await assert.rejects(publishLocalBatch(read,write,{...args,completed:[["8","wrong"],...args.completed.slice(1)]}),/identity/);
  assert.equal(calls,0);
});
test("pending earlier batch fails closed and terminal metadata excludes identities",async()=>{
  const pin=args.pin,s=args.snapshot,base="data/ai_inbox/dossier_v3_batches",out="data/control/dossier_v3/batch_outcomes";
  const name=pin+"--"+args.expectedSha, path=base+"/"+s+"/"+name+".jsonl", report=out+"/"+s+"/"+name+".json";
  const d=(p)=>({path:p,name:p.split("/").at(-1),type:"dir"}), f=(p)=>({path:p,name:p.split("/").at(-1),type:"file",sha:"d".repeat(40)});
  const map={"data/ai_inbox":[d(base)],[base]:[d(base+"/"+s)],[base+"/"+s]:[f(path)],
    "data/control/dossier_v3":[d(out)],[out]:[d(out+"/"+s)],[out+"/"+s]:[]};
  const fetch=async({url})=>({result:{content:JSON.stringify(map[url.split("/contents/")[1].split("?")[0]])}});
  const file=async()=>({result:{sha:"d".repeat(40),content:JSON.stringify({schema:"DOSSIER-V3-BATCH-TERMINAL-V1",
    batch_path:path,batch_sha256:args.expectedSha,snapshot_id:s,rows:[{row:1,assigned_appid:"1",state:"accepted"}]})}});
  await assert.rejects(readR06BatchOccupancy(fetch,file,pin,s),/BLOCKED_PENDING_BATCH/);
  map[out+"/"+s]=[f(report)];
  assert.deepEqual((await readR06BatchOccupancy(fetch,file,pin,s)).excludedIds,["1"]);
});

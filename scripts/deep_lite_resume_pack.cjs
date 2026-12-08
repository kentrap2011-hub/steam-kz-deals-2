// Byte-exact local packaging only; no assignment or semantic logic.
const fs=require("node:fs"),path=require("node:path"),crypto=require("node:crypto");
const hash=b=>crypto.createHash("sha256").update(b).digest("hex");
function need(ok,msg){if(!ok)throw Error(msg);}
function stable(v){
  if(Array.isArray(v))return "["+v.map(stable).join(",")+"]";
  if(v!==null&&typeof v==="object")return "{"+Object.keys(v).sort().map(k=>JSON.stringify(k)+":"+stable(v[k])).join(",")+"}";
  return JSON.stringify(v);
}
function assembleReady(recipe,read){
  need(/^[a-f0-9]{64}$/.test(recipe.manifest_id)&&/^[a-f0-9]{64}$/.test(recipe.sha256)&&
    /^(?:\d{4}-\d{2}-\d{2}_\d{2}-\d{2}-\d{2}Z_)?ready-[a-f0-9]{40}-[a-f0-9]{64}-[a-f0-9]{64}\.json$/.test(recipe.name)&&
    recipe.name.endsWith("-"+recipe.sha256+".json")&&Array.isArray(recipe.files)&&
    recipe.rows===recipe.files.length&&recipe.rows>0&&
    new Set(recipe.files.map(f=>f.sha256)).size===recipe.rows,"invalid recipe");
  const rows=recipe.files.map(f=>{
    need(typeof f.file_id==="string"&&f.file_id&&/^[a-f0-9]{64}$/.test(f.sha256),"invalid checkpoint identity");
    const raw=read(f);
    need(hash(raw)===f.sha256,"checkpoint digest mismatch");
    return JSON.parse(raw.toString("utf8")).row;
  });
  const result=Buffer.from('{"contract":"DEEP-LITE-MANUAL-BATCH-V1","manifest_id":"'+recipe.manifest_id+'","ranked_games":[\n'+rows.map(stable).join(",\n")+"\n]}\n","utf8");
  need(result.length===recipe.bytes&&hash(result)===recipe.sha256,"ready batch digest/bytes mismatch");
  return result;
}
module.exports={assembleReady};
if(require.main===module){
  const [recipePath,inputDir,outputDir]=process.argv.slice(2);
  need(recipePath&&inputDir&&outputDir,"usage: node pack.cjs recipe.json checkpoint-dir output-dir");
  const recipe=JSON.parse(fs.readFileSync(recipePath,"utf8"));
  const names=fs.readdirSync(inputDir);
  const bytes=assembleReady(recipe,f=>{
    const candidates=names.filter(n=>n===f.sha256+".json"||n.endsWith("-"+f.sha256+".json"));
    need(candidates.length>0,"materialize missing checkpoint "+f.file_id);
    for(const n of candidates){
      const raw=fs.readFileSync(path.join(inputDir,n));
      if(hash(raw)===f.sha256)return raw;
    }
    throw Error("checkpoint digest mismatch "+f.file_id);
  });
  const dest=path.join(outputDir,recipe.name);
  try{fs.writeFileSync(dest,bytes,{flag:"wx"});}catch(e){
    if(e.code!=="EEXIST"||!fs.readFileSync(dest).equals(bytes))throw e;
  }
  console.log(JSON.stringify({path:dest,bytes:bytes.length,sha256:hash(bytes)}));
}

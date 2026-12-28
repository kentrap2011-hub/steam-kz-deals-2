'use strict';
// Actual Chromium and actual, identical frozen producer data for before/after.
// No producer, deploy, external price request or repository write is performed.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const os=require('node:os');
const http=require('node:http');
const {spawn,spawnSync}=require('node:child_process');
const root=path.resolve(__dirname,'..'),base=path.resolve(process.argv[2]||'baseline-source'),out=path.resolve(process.argv[3]||'design-evidence');
const chrome=process.env.CHROME_BIN||['google-chrome','chromium','chromium-browser'].find(x=>spawnSync(x,['--version'],{stdio:'ignore'}).status===0);
assert(chrome,'Chromium required');
const {readVerifiedDec15Fixture}=require('./purchase-v3-test-fixture.cjs');
const ageVisual=Buffer.from(readVerifiedDec15Fixture(),'utf8');
const ageView=JSON.parse(ageVisual).purchase_v3_view;
const ageSource=Date.parse(ageView.source_mailing_updated_at_utc);
const ageBoundary=ageSource+30*3600000;
const ageCount=(clock,historical)=>ageView.catalog_items.filter(g=>
  (g.sale_end_utc==null?!historical:Date.parse(g.sale_end_utc)>clock)).length;
const historicalClock=ageBoundary+1;
const historicalCount=ageCount(historicalClock,true);

const actualVisual=fs.readFileSync(path.join(base,'data/production/visual/current.json'));
// Replay the same actual source with the producer, never the browser. No disk/state writes.
const replay=spawnSync('python3',['-c',[
  "import sys,json",
  "sys.path.insert(0,'scripts')",
  "import purchase_v3_publication as p",
  "d=json.load(open('data/production/visual/current.json'))",
  "v=d.get(p.VIEW)",
  "o=p.model.load(p.SIDE)",
  "ok=bool(v and d.get('purchase_v3_status',{}).get('status')=='available' and p.digest(p.SIDE)==v.get('source_observation_sha256') and p.verified_view_structure(v))",
  "if ok:",
  "    p.savings_projection(v,o)",
  "    assert p.verified_view_structure(v)",
  "print(json.dumps(d if ok else None,ensure_ascii=False))"
].join('\n')],{cwd:root,encoding:'utf8',maxBuffer:64*1024*1024});
assert.equal(replay.status,0,replay.stderr);
const savingsPayload=JSON.parse(replay.stdout);
const savingsVisual=Buffer.from(replay.stdout);
if(!savingsPayload)console.log('ACTUAL_SAVINGS_REPLAY_UNAVAILABLE: no matching available observation');
const exactFrozenV3=JSON.parse(fs.readFileSync(path.join(root,'web/test-fixtures/purchase-v3-skyhill-20261208.json')));
 // Test-only producer projection fields on the exact frozen first card; the
 // third alternative deliberately retains old missing-RUB schema, fourth is
 // a synthetic range. Both browser versions receive identical test bytes.
for(const row of [exactFrozenV3.purchase_v3_view.items[0],exactFrozenV3.purchase_v3_view.catalog_items[0].purchase_v3]){
  assert.equal(row.offer_id,'Bundle_49274');
  const alternatives=row.purchase_alternatives;
  assert.equal(alternatives[0].offer_id,'Sub_740746');
  Object.assign(alternatives[0],{price_rub:188.32,price_range_rub:[188.32,188.32]});
  Object.assign(alternatives[1],{price_rub:396.01,price_range_rub:[396.01,396.01]});
  Object.assign(alternatives[3],{price_range_kzt:[1040,2187],price_rub:396.01,price_range_rub:[188.32,396.01]});
}
// Synthetic exact-current projections exercise the contract separately from the
// three genuine historical rows and 97 unknown rows of the frozen source.
for(const [id,score] of [['game:1137300',32],['game:40970',47.5]]){
  const card=exactFrozenV3.purchase_v3_view.catalog_items.find(g=>g.id===id);
  Object.assign(card,{analysis_state:'analyzed_fit',analysis_semantic_source:'deep_lite',deep_lite:{fit_status:'fit',positives:[],negatives:[],nuances:[],placement_reason:'Тестовая сравнительная оценка'},score_breakdown:{personal_score:score,personal_max:60}});
}
const frozenV3=Buffer.from(JSON.stringify(exactFrozenV3));
const strayedFixture=JSON.parse(fs.readFileSync(path.join(root,'web/test-fixtures/purchase-v3-strayed-lights-20261210.json')));
const strayedBefore=Buffer.from(JSON.stringify(strayedFixture.payload));
const strayedProjected=JSON.parse(strayedBefore.toString());
for(const offer of [strayedProjected.purchase_v3_view.items[0],strayedProjected.purchase_v3_view.catalog_items[0].purchase_v3]){
  Object.assign(offer,strayedFixture.explanations[offer.offer_id]);
  for(const alt of offer.purchase_alternatives)Object.assign(alt,strayedFixture.explanations[alt.offer_id]);
}
const strayedAfter=Buffer.from(JSON.stringify(strayedProjected));
const staleV3=Buffer.from(JSON.stringify({...exactFrozenV3,
  generated_at_utc:'2026-12-09T01:00:00Z',
  purchase_v3_status:{status:'stale',prices_historical:true,
    source_mailing_updated_at_utc:exactFrozenV3.purchase_v3_view.source_mailing_updated_at_utc,
    verified_at_utc:'2026-12-08T09:03:50Z',verified_view_sha256:'a'.repeat(64)}}));
const actualPayload=JSON.parse(actualVisual);
// The producer can clear top-level items while retaining a verified historical
// V3 catalogue. Exercise that response separately, with its own original clock.
const ui=require('./progressive-personalization-ui.js');
const actualClock=Date.parse(actualPayload.generated_at_utc);
assert(Number.isFinite(actualClock),'Missing baseline generation timestamp');
const actualRanking=ui.purchaseRankingStatus(actualPayload,actualClock);
if(actualPayload.purchase_v3_status?.status==='stale'){
  assert(actualRanking.available&&actualRanking.stale,'Historical producer baseline was rejected or marked current');
}
const useActualLayout=actualRanking.available&&!actualRanking.stale&&actualRanking.count>1;
// Both layout runs need the same unmodified, current, multi-card V3 response.
const visual=useActualLayout?actualVisual:ageVisual;
const payload=JSON.parse(visual);
// Layout before/after must use the same frozen clock, rather than accidentally
// comparing different commercial catalogues at a live expiry boundary. Expiry
// itself is covered separately by the mobile V3 regression.
const snapshotClock=Date.parse(payload.generated_at_utc);
assert(Number.isFinite(snapshotClock),'Missing frozen generation timestamp');
// The registered V3-only production route intentionally sets canonical_v2_retained=false.
// Derive expectations from the exact published V3 catalogue, not the retired V2 marker.
const v3=payload.purchase_v3_view;
const source=payload.commercial_source_mailing_updated_at_utc||payload.source_mailing_updated_at_utc;
const sourceTime=Date.parse(source);
const v3Published=payload.purchase_v3_status?.status==='available'&&v3?.mode==='optional_purchase_ranking_v3'&&v3.publication_allowed===true&&v3.source_mailing_updated_at_utc===source&&Number.isFinite(sourceTime)&&snapshotClock>=sourceTime&&snapshotClock-sourceTime<=18*3600000&&v3.catalog_items?.length>0;
assert(v3Published,'Layout fixture must carry a valid published V3 catalogue');
const publishedRows=v3.catalog_items;
const publishedById=new Map(publishedRows.map(g=>[g.id,g]));
function publishedCard(id){const card=publishedById.get(id);assert(card,'Rendered card not in selected published catalogue: '+id);return card;}
const activePublishedIds=publishedRows.filter(g=>!(g.sale_end_utc&&Date.parse(g.sale_end_utc)<=snapshotClock)).map(g=>g.id);
const statusFile=path.join(base,'data/production/site/current_status.json');
const status=fs.existsSync(statusFile)?fs.readFileSync(statusFile):null;
// Frozen old status lacks the new field. Derive a test-only projection from
// the same committed queue and receipt inventory, not from the UI under test.
const statusDoc=status?JSON.parse(status):null;
const frozen=statusDoc?.processing_status;
const priorProjection=frozen?.dossier_v3_queue_progress;
function frozenDossierProgress(){
  if(!frozen||frozen.dossier_v3_observability!=='available')return null;
  if(priorProjection)return priorProjection;
  const q=JSON.parse(fs.readFileSync(path.join(base,'data/production/pre_ai/dossier_v3_manual_work.json'),'utf8'));
  const git=(...args)=>{const run=spawnSync('git',['-C',base,...args],{encoding:'utf8'});assert.equal(run.status,0,run.stderr);return run.stdout.trim()};
  const b=statusDoc.source_bindings;
  assert.equal(q.schema,'DOSSIER-V3-MANUAL-WORK-V1');
  assert.equal(q.owner,'github_control_plane');
  assert.equal(q.snapshot_id,frozen.dossier_v3_current_snapshot_id);
  assert.equal(q.source_manifest_blob_sha,b.dossier_work_blob_sha);
  assert.equal(q.source_manifest_blob_sha,git('rev-parse','HEAD:data/production/pre_ai/taste_steam_review_dossier_work.json'));
  assert.equal(b.dossier_v3_receipt_tree_sha,git('rev-parse','HEAD:data/control/dossier_v3/accepted'));
  assert.equal(b.dossier_v3_store_tree_sha,git('rev-parse','HEAD:data/cache/dossier_v3'));
  const c=q.counts;
  assert(Object.values(c).every(n=>Number.isSafeInteger(n)&&n>=0));
  assert.equal(Object.values(c).reduce((a,b)=>a+b,0),q.source_required_count);
  const receipts=path.join(base,'data/control/dossier_v3/accepted');
  const current=fs.readdirSync(receipts).filter(n=>n.endsWith('--'+q.snapshot_id+'.json')).map(n=>JSON.parse(fs.readFileSync(path.join(receipts,n),'utf8')));
  const accepted=c.accepted_current_snapshot||0;
  assert.equal(current.filter(x=>x.status==='github_canonical_writer_published').length,accepted);
  assert.equal(accepted,frozen.dossier_v3_current_accepted_count);
  const utcDay=x=>new Date(x).toISOString().slice(0,10);
  const today=current.filter(x=>x.status==='github_canonical_writer_published'&&utcDay(x.generated_at_utc)===utcDay(statusDoc.generated_at_utc)).length;
  const fresh=(c.fresh_v3||0)+(c.fresh_legacy||0)+accepted-today;
  const refresh=c.refresh_required||0,missing=c.missing_dossier||0;
  const unconfirmed=(c.already_submitted||0)+(c.blocked_receipt||0);
  assert.equal(q.work_count,refresh+missing);
  assert.equal(today+fresh+refresh+missing+unconfirmed,q.source_required_count);
  return {state:unconfirmed?'partial':'available',total:q.source_required_count,today,fresh,refresh,missing,unconfirmed,ready:today+fresh,remaining:refresh+missing+unconfirmed};
}
const dossierExpected=frozenDossierProgress();
// Both browsers get identical test-server bytes. No repository data is changed.
const browserStatus=statusDoc&&dossierExpected?Buffer.from(JSON.stringify({...statusDoc,processing_status:{...frozen,dossier_v3_queue_progress:dossierExpected}})):status;
fs.mkdirSync(out,{recursive:true});
const types={'.html':'text/html; charset=utf-8','.css':'text/css; charset=utf-8','.js':'text/javascript; charset=utf-8','.json':'application/json','.webmanifest':'application/manifest+json','.svg':'image/svg+xml','.png':'image/png','.ico':'image/x-icon'};
const server=http.createServer((req,res)=>{
  const u=new URL(req.url,'http://127.0.0.1'),match=u.pathname.match(/^\/(before|after)(-v3|-current|-stale|-savings|-strayed|-age)?\/(.*)$/);
  const send=(code,type,bytes)=>{res.writeHead(code,{'Content-Type':type,'Cache-Control':'no-store'});res.end(bytes)};
  if(!match)return send(404,'text/plain','not found');
  const [,mode,isFrozen,relative]=match,dir=path.join(mode==='before'?base:root,'web');
  if(relative==='data/current.json')return send(200,'application/json',isFrozen==='-age'?ageVisual:isFrozen==='-strayed'?(mode==='before'?strayedBefore:strayedAfter):isFrozen==='-savings'?savingsVisual:isFrozen==='-v3'?frozenV3:isFrozen==='-stale'?staleV3:isFrozen==='-current'?actualVisual:visual);
  if(relative==='data/status.json'&&browserStatus)return send(200,'application/json',browserStatus);
  const file=path.resolve(dir,relative||'index.html');
  if(!file.startsWith(dir+path.sep)||!fs.existsSync(file)||!fs.statSync(file).isFile())return send(404,'text/plain','not found');
  return send(200,types[path.extname(file)]||'application/octet-stream',fs.readFileSync(file));
});
const wait=ms=>new Promise(r=>setTimeout(r,ms));
async function poll(fn,label,timeout=20000){
  const end=Date.now()+timeout;
  do{try{const val=await fn();if(val)return val}catch{}await wait(150)}while(Date.now()<end);
  throw Error('Timed out: '+label);
}
async function browserRun(mode,w,h,port){
  const profile=fs.mkdtempSync(path.join(os.tmpdir(),'site-design-'));
  const child=spawn(chrome,['--headless=new','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--no-first-run','--disable-background-networking','--remote-debugging-port=0','--user-data-dir='+profile,'about:blank'],{stdio:['ignore','ignore','pipe']});
  let stderr='';child.stderr.on('data',d=>{stderr=(stderr+d).slice(-2000)});
  console.log('Launching Chromium',mode,w);
  let ws;
  try{
    const dev=await poll(()=>{const p=path.join(profile,'DevToolsActivePort');return fs.existsSync(p)&&fs.readFileSync(p,'utf8').trim().split('\n')[0]},'DevTools port',30000).catch(e=>{throw Error(e.message+' '+mode+' '+w+' Chromium stderr: '+stderr)});
    const page=await poll(async()=>{const r=await fetch('http://127.0.0.1:'+dev+'/json/list');return (await r.json()).find(t=>t.type==='page')},'CDP page');
    ws=new WebSocket(page.webSocketDebuggerUrl);
    await new Promise((resolve,reject)=>{ws.addEventListener('open',resolve,{once:true});ws.addEventListener('error',reject,{once:true})});
    let id=0;const pending=new Map();
    ws.addEventListener('message',e=>{const m=JSON.parse(e.data);if(!pending.has(m.id))return;const p=pending.get(m.id);pending.delete(m.id);clearTimeout(p.timer);if(m.error)p.reject(Error(JSON.stringify(m.error)));else p.resolve(m.result)});
    function call(method,params={}){return new Promise((resolve,reject)=>{const n=++id,timer=setTimeout(()=>{pending.delete(n);reject(Error('CDP timeout '+method))},20000);pending.set(n,{resolve,reject,timer});ws.send(JSON.stringify({id:n,method,params}))})}
    async function evaluate(expression){const r=await call('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(r.exceptionDetails)throw Error(r.exceptionDetails.text+' '+(r.exceptionDetails.exception?.description||''));return r.result.value}
    // syncPriorityQueue can reload the document after the first render. Wait
    // for the requested page to paint before inspecting its status or layout.
    async function painted(pathname,ready,label='painted '+pathname){
      await poll(()=>evaluate(`(async()=>{
        const ready=()=>!window.__leavingFixture&&location.pathname===${JSON.stringify(pathname)}&&document.readyState!=='loading'&&
          document.querySelector('.tabs .tab-label')?.clientWidth>0&&(${ready});
        if(!ready())return false;
        await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
        return ready();
      })()`),label+' '+w);
    }
    async function reloadFixture(ready,label){
      const pathname=await evaluate("window.__leavingFixture=true;location.pathname");
      await call('Page.reload');
      await painted(pathname,ready,label);
    }
    async function screenshot(name){const r=await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:false,fromSurface:true});fs.writeFileSync(path.join(out,mode+'-'+w+'-'+name+'.png'),Buffer.from(r.data,'base64'))}
    await call('Page.enable');await call('Runtime.enable');
    await call('Page.addScriptToEvaluateOnNewDocument',{source:"addEventListener('beforeunload',()=>{window.__leavingFixture=true})"});
    await call('Emulation.setDeviceMetricsOverride',{width:w,height:h,deviceScaleFactor:1,mobile:w<600});
    if(w<600)await call('Emulation.setTouchEmulationEnabled',{enabled:true,maxTouchPoints:1});
    await call('Page.addScriptToEvaluateOnNewDocument',{source:'Date.now=()=>'+snapshotClock});
    if(mode==='after'&&!useActualLayout){
      await call('Page.addScriptToEvaluateOnNewDocument',{source:'Date.now=()=>'+actualClock});
      await call('Page.navigate',{url:'http://127.0.0.1:'+port+'/after-current/index.html'});
      if(actualRanking.available){
        const expected=actualPayload.purchase_v3_view.catalog_items.filter(g=>
          Date.parse(g.sale_end_utc)>actualClock||(!actualRanking.stale&&g.sale_end_utc==null));
        await painted('/after-current/index.html',"document.getElementById('freshness')?.textContent.includes("+
          JSON.stringify(actualRanking.stale?'Цены могли измениться':'Скидки: обновлено')+")");
        assert.deepEqual(await evaluate("items.map(g=>[g.id,g.priority_rank,!!g.purchase_snapshot_stale])"),
          expected.map(g=>[g.id,g.priority_rank,actualRanking.stale]));
        if(actualRanking.stale){
          assert.match(await evaluate("document.getElementById('freshness').textContent"),/Цены могли измениться/);
          if(!expected.length)assert(await evaluate("document.getElementById('homeContent').textContent.includes('историческ')"));
        }
        console.log('ACTUAL_BASELINE_V3',w,actualRanking.stale?'historical':'current',expected.length);
      }else{
        await painted('/after-current/index.html',"document.getElementById('homeContent')?.textContent.includes('Рейтинг временно недоступен')",'actual unavailable baseline');
        assert(await evaluate("typeof items!=='undefined'&&items.length===0&&document.getElementById('gameCard').classList.contains('hidden')"));
      }
      await evaluate("document.getElementById('statisticsBtn').click()");
      await poll(()=>evaluate("document.querySelectorAll('.statistics-stage').length>0"),'actual independent statistics');
      await screenshot(actualRanking.available?'actual-v3':'actual-unavailable');
      await evaluate("localStorage.clear()");
      await call('Page.addScriptToEvaluateOnNewDocument',{source:'Date.now=()=>'+snapshotClock});
    }
    await call('Page.navigate',{url:'http://127.0.0.1:'+port+'/'+mode+'/index.html'});
    await painted('/'+mode+'/index.html',"!!document.querySelector('#homeView:not(.hidden) .home-hero')");
    if(mode==='after'){
      const landingLayout=await evaluate("({width:innerWidth,scrollWidth:document.documentElement.scrollWidth,labels:[...document.querySelectorAll('.tabs .tab-label')].map(e=>({label:e.textContent,scroll:e.scrollWidth,client:e.clientWidth,whiteSpace:getComputedStyle(e).whiteSpace})),overflow:[...document.querySelectorAll('body *')].filter(e=>{const r=e.getBoundingClientRect();return r.width&&r.right>innerWidth+1&&getComputedStyle(e).position!=='fixed'&&!e.closest('.home-rail')}).slice(0,10).map(e=>({tag:e.tagName,id:e.id,cls:String(e.className),right:e.getBoundingClientRect().right}))})");
      assert(landingLayout.scrollWidth<=landingLayout.width+1&&landingLayout.labels.every(e=>e.scroll<=e.client+1&&e.whiteSpace==='nowrap'),'Landing navigation overflow/wrap '+JSON.stringify(landingLayout));
      await poll(()=>evaluate("document.querySelector('.home-hero-art img')?.complete"),'landing art',10000).catch(()=>{});
      assert(await evaluate("document.querySelector('.home-hero-art img')?.naturalWidth>0"),'Landing real artwork not loaded');
      await screenshot('home');
      await evaluate("document.querySelector('.tab[data-tab=catalog]').click()");
      await poll(()=>evaluate("!!document.querySelector('#catalogView:not(.hidden) .list-card')"),'catalogue');
      assert(await evaluate("document.documentElement.scrollWidth<=innerWidth+1"),'Catalogue overflow');
      await screenshot('catalog');
      // Catalog sorting must not rewrite the feed queue, cursor, or game records.
      const canonical=await evaluate("[...document.querySelectorAll('#catalogList [data-focus]')].map(e=>e.dataset.focus)");
      assert.deepEqual([...canonical].sort(),[...activePublishedIds].sort(),'Selected published catalogue membership');
      const positionMap=await evaluate("Object.fromEntries([...document.querySelectorAll('#catalogList .list-card')].map(e=>[e.querySelector('[data-focus]').dataset.focus,e.querySelector('.catalog-position').textContent]))");
      const publishedPosition=id=>{const rank=publishedCard(id).priority_rank;return Number.isSafeInteger(rank)&&rank>0?'№'+rank:'—'};
      assert.deepEqual(positionMap,Object.fromEntries(canonical.map(id=>[id,publishedPosition(id)])));
      const badgeMapExpression="Object.fromEntries([...document.querySelectorAll('#catalogList .list-card')].map(e=>[e.querySelector('[data-focus]').dataset.focus,e.querySelector('.catalog-position').textContent]))";
      const visibleBadgeExpression="(()=>{const cards=[...document.querySelectorAll('#catalogList .list-card')];return cards.length>0&&cards.every(e=>{const b=e.querySelector('.catalog-position'),p=e.querySelector('.catalog-poster');if(!b||!p)return false;const r=b.getBoundingClientRect(),q=p.getBoundingClientRect(),s=getComputedStyle(b);return r.width>=30&&r.height>=24&&r.left>=q.left&&r.right<=q.right+1&&r.top>=q.top&&r.bottom<=q.bottom+1&&s.position==='absolute'&&s.visibility==='visible'&&s.display!=='none'&&s.opacity==='1'&&s.backgroundColor==='rgb(245, 247, 250)'&&s.color==='rgb(17, 24, 39)'})})()";
      const allModes=await evaluate("[...document.querySelector('#catalogSort').options].map(o=>o.value)");
      assert.equal(allModes.length,mode==='after'&&v3Published?10:12);
      for(const sortMode of allModes){
        await evaluate("(()=>{const s=document.querySelector('#catalogSort');s.value="+JSON.stringify(sortMode)+";s.dispatchEvent(new Event('change',{bubbles:true}))})()");
        assert.deepEqual(await evaluate(badgeMapExpression),positionMap,'Canonical badge changed in '+sortMode);
        assert(await evaluate(visibleBadgeExpression),'Rank badge not visibly overlaid in '+sortMode);
        assert(await evaluate("document.documentElement.scrollWidth<=innerWidth+1"),'Catalogue overflow in '+sortMode);
      }
      await evaluate("(()=>{const s=document.querySelector('#catalogSort');s.value='canonical';s.dispatchEvent(new Event('change',{bubbles:true}))})()");
      console.log('CATALOG_ALL_SORT_BADGES_OK',w,allModes.length,Object.keys(positionMap).length);
      const queueBefore=await evaluate("JSON.stringify(JSON.parse(localStorage.getItem('steam-deals-visual-state-v1')).queue)");
      const gamesBefore=await evaluate("JSON.stringify(JSON.parse(localStorage.getItem('steam-deals-visual-state-v1')).games)");
      assert.equal(await evaluate("document.querySelector('#catalogSort').value"),'canonical');
      assert(await evaluate("document.querySelector('#catalogSort').getBoundingClientRect().height>=44&&document.querySelector('#catalogSort').getBoundingClientRect().right<=innerWidth+1"),'Catalogue sort target / overflow');
      await evaluate("(()=>{const s=document.querySelector('#catalogSort');s.value='cheapest';s.dispatchEvent(new Event('change',{bubbles:true}))})()");
      const expected=canonical.map((id,index)=>({id,index,price:publishedCard(id).current_price_rub})).sort((a,b)=>(a.price??Infinity)-(b.price??Infinity)||a.index-b.index).map(x=>x.id);
      assert.deepEqual(await evaluate("[...document.querySelectorAll('#catalogList [data-focus]')].map(e=>e.dataset.focus)"),expected);
      assert.equal(await evaluate("JSON.stringify(JSON.parse(localStorage.getItem('steam-deals-visual-state-v1')).queue)"),queueBefore);
      assert.equal(await evaluate("JSON.stringify(JSON.parse(localStorage.getItem('steam-deals-visual-state-v1')).games)"),gamesBefore);
      await evaluate("(()=>{const s=document.querySelector('#catalogSort');s.value='value';s.dispatchEvent(new Event('change',{bubbles:true}))})()");
      assert(await evaluate("!!document.querySelector('#catalogList .catalog-sort-metric')&&document.documentElement.scrollWidth<=innerWidth+1"),'Value display / overflow');
      await screenshot('catalog-value');
      const actualDates=canonical.map(id=>Date.parse(publishedCard(id).catalog_added_at_utc??''));
      const distinctActualDates=new Set(actualDates.filter(Number.isFinite)).size;
      const dateOrders={};
      for(const sortMode of ['added_newest','added_oldest']){
        await evaluate("(()=>{const s=document.querySelector('#catalogSort');s.value="+JSON.stringify(sortMode)+";s.dispatchEvent(new Event('change',{bubbles:true}))})()");
        const dated=canonical.map((id,index)=>({id,index,time:Date.parse(publishedCard(id).catalog_added_at_utc??'')})).sort((a,b)=>{
          if(!Number.isFinite(a.time)||!Number.isFinite(b.time))return !Number.isFinite(a.time)&&!Number.isFinite(b.time)?a.index-b.index:!Number.isFinite(a.time)?1:-1;
          return (sortMode==='added_oldest'?a.time-b.time:b.time-a.time)||a.index-b.index;
        }).map(x=>x.id);
        dateOrders[sortMode]=await evaluate("[...document.querySelectorAll('#catalogList [data-focus]')].map(e=>e.dataset.focus)");
        assert.deepEqual(dateOrders[sortMode],dated);
        const dateLabels=await evaluate("[...document.querySelectorAll('#catalogList .list-card')].map(e=>e.querySelector('.catalog-sort-metric')?.textContent)");
        assert.equal(dateLabels.length,dated.length);
        const browserZone=await evaluate("Intl.DateTimeFormat().resolvedOptions().timeZone");
        const fmt=new Intl.DateTimeFormat('ru-RU',{day:'2-digit',month:'2-digit',year:'numeric',hour:'2-digit',minute:'2-digit',second:'2-digit',hourCycle:'h23',timeZoneName:'shortOffset',timeZone:browserZone});
        assert.deepEqual(dateLabels,dated.map(id=>{const time=Date.parse(publishedCard(id).catalog_added_at_utc??'');return Number.isFinite(time)?'В списке с '+fmt.format(new Date(time)):'Дата добавления неизвестна'}));
        await screenshot('catalog-'+sortMode);
        assert.deepEqual(await evaluate("Object.fromEntries([...document.querySelectorAll('#catalogList .list-card')].map(e=>[e.querySelector('[data-focus]').dataset.focus,e.querySelector('.catalog-position').textContent]))"),positionMap);
        assert(await evaluate("document.documentElement.scrollWidth<=innerWidth+1&&[...document.querySelectorAll('.catalog-position')].every(e=>e.getBoundingClientRect().right<=innerWidth+1)"),'Catalogue position overflow');
      }
      if(distinctActualDates>1)assert.notDeepEqual(dateOrders.added_newest,dateOrders.added_oldest,'Real distinct date orders must differ');
      console.log('CATALOG_ACTUAL_DATES',w,actualDates.length,'known',new Set(actualDates).size,'distinct',
        'newest',dateOrders.added_newest[0],'oldest',dateOrders.added_oldest[0]);
      await evaluate("(()=>{const s=document.querySelector('#catalogSort');s.value='value';s.dispatchEvent(new Event('change',{bubbles:true}))})()");
      await evaluate("document.querySelector('.tab[data-tab=home]').click();document.querySelector('.tab[data-tab=catalog]').click()");
      assert.equal(await evaluate("document.querySelector('#catalogSort').value"),'value');
      await evaluate("(()=>{const s=document.querySelector('#catalogSort');s.value='canonical';s.dispatchEvent(new Event('change',{bubbles:true}))})()");
      assert.deepEqual(await evaluate("[...document.querySelectorAll('#catalogList [data-focus]')].map(e=>e.dataset.focus)"),canonical);
      await evaluate("document.querySelector('#catalogList [data-focus]').click()");
    }else{
      await evaluate("document.querySelector('.tab[data-tab=feed]')?.click()");
    }
    // Observe the complete rendered identity atomically. During asynchronous
    // startup the title can become visible before all price decorators settle.
    // Missing price remains a failure (bounded poll and original assertion).
    const identity=await poll(()=>evaluate("(()=>{if(!document.querySelector('#gameCard:not(.hidden)'))return null;const identity=Object.fromEntries(['title','price','oldPrice','discount','histPrice','position','decision','summary','whyFit','risks','cautions'].map(id=>[id,document.getElementById(id).textContent]));return identity.title.trim()&&identity.price.trim()?identity:null})()"),mode+' real feed title and price '+w);
    assert(identity.title&&identity.price);
    await poll(()=>evaluate("!document.getElementById('shot').getAttribute('src')||document.getElementById('shot').complete"),'gallery load',10000).catch(()=>{});
    const imageLoaded=await evaluate("document.getElementById('shot').naturalWidth>0");
    await wait(350);await screenshot('feed');
    if(mode==='after'){
      const layout=await evaluate("(()=>{const rect=id=>document.getElementById(id).getBoundingClientRect();const vis=id=>!!document.getElementById(id).getClientRects().length;const nav=rect('cardNavigation'),tabs=document.querySelector('.tabs').getBoundingClientRect();return {width:innerWidth,scrollWidth:document.documentElement.scrollWidth,nav:vis('cardNavigation'),prev:document.getElementById('prevGameBtn').disabled,next:document.getElementById('nextGameBtn').disabled,prevH:rect('prevGameBtn').height,nextH:rect('nextGameBtn').height,navBottom:nav.bottom,tabsTop:tabs.top,tabsBottom:tabs.bottom,tabsWidth:tabs.width,tabTargets:[...document.querySelectorAll('.tab:not([hidden])')].filter(e=>e.getClientRects().length).map(e=>({tab:e.dataset.tab,h:e.getBoundingClientRect().height,width:e.clientWidth,scrollWidth:e.scrollWidth,overflow:e.scrollWidth>e.clientWidth+1}))}})()");
      assert.equal(layout.width,w);assert(layout.scrollWidth<=w+1,'Page horizontal overflow '+JSON.stringify(layout));
      assert(layout.nav&&layout.prev&&!layout.next&&layout.prevH>=44&&layout.nextH>=44,'Navigation targets / boundary');
      assert(layout.tabTargets.every(t=>t.h>=44&&!t.overflow),'Tab overflow or short target '+JSON.stringify(layout.tabTargets));
      if(w<600){assert(layout.navBottom<=layout.tabsTop+1,'Bottom controls overlap tabs');assert(layout.tabsBottom<=h+1,'Tabs outside viewport')}
      await evaluate("document.getElementById('nextGameBtn').click()");
      await poll(()=>evaluate("document.getElementById('title').textContent!=="+JSON.stringify(identity.title)),'next game');
      await evaluate("document.getElementById('prevGameBtn').click()");
      await poll(()=>evaluate("document.getElementById('title').textContent==="+JSON.stringify(identity.title)),'previous game');
      assert.equal(await evaluate("document.getElementById('position').textContent"),identity.position);
      await evaluate("document.getElementById('steamBtn').scrollIntoView({block:'center',behavior:'instant'})");
      await wait(300);
      assert(await evaluate("(()=>{const b=document.getElementById('steamBtn').getBoundingClientRect(),n=document.getElementById('cardNavigation').getBoundingClientRect();return b.top>=0&&b.bottom<=innerHeight+1&&(innerWidth>=600||b.bottom<=n.top+1)})()"),'Purchase button obstructed');
      await screenshot('actions');
    }else{
      await evaluate("document.getElementById('steamBtn').scrollIntoView({block:'center',behavior:'instant'})");await wait(300);await screenshot('actions');
    }
    await evaluate("document.getElementById('statisticsBtn').click();window.scrollTo({top:0,behavior:'instant'})");
    await poll(()=>evaluate("!document.getElementById('statisticsView').classList.contains('hidden')&&document.querySelectorAll('.statistics-stage').length>0"),'actual statistics');
    await wait(350);await screenshot('statistics');
    const statistics=await evaluate("document.getElementById('stageStatistics').innerText");
    const otherStatistics=await evaluate("[...document.querySelectorAll('#stageStatistics .statistics-stage:not(.statistics-stage-dossier):not(.statistics-stage-deep_lite)')].map(e=>e.innerText)");
    const dossierWrite=await evaluate("document.querySelector('.statistics-stage-dossier .statistics-last-write')?.innerText??null");
    const dossierMarkup=await evaluate("document.querySelector('.statistics-stage-dossier')?.outerHTML??null");
    const liteMetrics=await evaluate("(()=>{const e=document.querySelector('.statistics-stage-deep_lite');if(!e)return null;return {total:e.querySelector('.dossier-progress-total b,.statistics-scope b').innerText,rows:Object.fromEntries([...e.querySelectorAll('[data-stat-field]')].map(r=>[r.dataset.statField,r.querySelector('b').innerText])),note:e.querySelector('.statistics-note')?.innerText??null,write:e.querySelector('.statistics-last-write')?.innerText??null}})()");
    let newDossier=false;
    if(mode==='after'){
      newDossier=await evaluate("!!document.querySelector('.statistics-stage-dossier.dossier-progress')");
      if(dossierExpected&&['available','partial'].includes(dossierExpected.state)){
        assert(newDossier,'New Dossier progress block missing');
        const d=await evaluate(`(()=>{const e=document.querySelector('.statistics-stage-dossier.dossier-progress'),bar=e.querySelector('.dossier-progress-bar'),br=bar.getBoundingClientRect();return {
          total:e.querySelector('.dossier-progress-total b').innerText,
          rows:[...e.querySelectorAll('.dossier-progress-row')].map(x=>[x.dataset.statField,x.querySelector('b').innerText]),
          segments:[...bar.children].map(x=>({key:x.className,width:x.getBoundingClientRect().width,color:getComputedStyle(x).backgroundColor})),
          barWidth:br.width,
          totals:[...e.querySelectorAll('.dossier-progress-summary>div')].map(x=>[x.querySelector('span').innerText,x.querySelector('b').innerText,x.querySelector('small').innerText]),
          summaryRects:[...e.querySelectorAll('.dossier-progress-summary>div')].map(x=>{const r=x.getBoundingClientRect();return {top:r.top,left:r.left,right:r.right}}),
          overflow:[...e.querySelectorAll('.dossier-progress-row,.dossier-progress-summary>div')].some(x=>x.scrollWidth>x.clientWidth+1)
        }})()`);
        const p=dossierExpected,keys=['today','fresh',
          ...(p.historical_bundle_reuse?['historical_bundle_reuse']:[]),
          ...(p.historical_ordinary_reuse?['historical_ordinary_reuse']:[]),'refresh','missing'];
        const number=n=>n.toLocaleString('ru-RU');
        const percent=n=>(p.total?n/p.total*100:0).toLocaleString('ru-RU',{minimumFractionDigits:1,maximumFractionDigits:1})+'%';
        assert.equal(d.total,number(p.total));
        assert.deepEqual(d.rows,keys.map(k=>[k,number(p[k])]));
        assert.deepEqual(d.totals,[[p.review_category_pending?'Не требуется новый разбор':'Фактически готово',number(p.ready),percent(p.ready)],
          ['Осталось исследовать',number(p.remaining),percent(p.remaining)],
          ...(p.review_category_pending?[['Досье доступны, включая ожидающие обновления',number(p.usable_dossier_count),percent(p.usable_dossier_count)]]:[])]);
        const colors={today:'rgb(54, 132, 87)',fresh:'rgb(146, 203, 160)',
          historical_bundle_reuse:'rgb(91, 156, 155)',historical_ordinary_reuse:'rgb(120, 170, 191)',
          refresh:'rgb(194, 170, 103)',missing:'rgb(114, 123, 137)'};
        const positive=keys.filter(k=>p[k]>0);
        assert(d.barWidth>0);
        assert.deepEqual(d.segments.map(x=>x.key),positive.map(k=>'dossier-tone-'+k));
        d.segments.forEach((x,i)=>{const k=positive[i];assert.equal(x.color,colors[k]);assert(Math.abs(x.width-d.barWidth*p[k]/p.total)<=1,'Dossier segment proportion '+k)});
        assert(!d.overflow,'Dossier block overflow');
        assert.equal(d.summaryRects.length,p.review_category_pending?3:2);
        assert(Math.abs(d.summaryRects[0].top-d.summaryRects[1].top)<=1&&d.summaryRects[0].right<=d.summaryRects[1].left,'Dossier totals must stay side by side');
        console.log('DOSSIER_ACTUAL_QUEUE_PROGRESS_OK',w,p.total,p.ready,p.remaining);
      }else if(dossierExpected&&dossierExpected.state==='unavailable'){
        assert(newDossier&&await evaluate("document.querySelector('.statistics-stage-dossier .dossier-progress-total b').innerText==='—'&&document.querySelectorAll('.statistics-stage-dossier .dossier-progress-bar span').length===0"),'Unavailable Dossier projection must not invent counts');
      }
    }
    if(mode==='after')assert(await evaluate("document.documentElement.scrollWidth<=innerWidth+1&&document.getElementById('cardNavigation').getClientRects().length===0"),'Statistics overflow or feed dock visible');
    // Use identical representative producer fields in both builds, independently
    // of whether the day's real snapshot happens to contain Lite results.
    const liteFixture={deep_lite_active:true,dossier_v3_observability:'available',
      dossier_v3_queue_progress:{state:'available',total:100,today:10,fresh:30,refresh:20,missing:40,unconfirmed:0,ready:40,remaining:60},
      deep_lite_total_current_scope:100,deep_lite_completed_count:40,deep_lite_fit_count:25,
      deep_lite_not_fit_count:15,deep_lite_insufficient_count:7,deep_lite_remaining_count:60,
      deep_lite_ready_count:12,deep_lite_last_intake_rejected_count:2,deep_lite_sale_protected_count:3,
      deep_lite_sale_unknown_count:0,deep_lite_provisional_fit_count:4,deep_lite_provisional_not_fit_count:1,
      deep_lite_last_write_at_utc:'2026-12-11T08:00:00Z',deep_lite_queue_current:true};
    // The baseline consumes offer-level fields; the candidate consumes exact
    // AppID fields. Keep both representations to compare layouts, but make
    // candidate legacy values intentionally different to prove no fallback.
    liteFixture.deep_lite_game_statistics={state:'available',total_current_scope:100,
      accepted_count:47,completed_count:40,fit_count:25,not_fit_count:15,
      insufficient_count:7,remaining_count:60,not_analyzed_count:53,
      ready_count:12,sale_protected_count:3,sale_unknown_count:0,
      provisional_fit_count:4,provisional_not_fit_count:1,
      last_write_at_utc:'2026-12-11T08:00:00Z',queue_current:true,unresolved_offer_count:2};
    if(mode==='after')liteFixture.deep_lite_total_current_scope=103;
    const patchGame=patch=>({...liteFixture,deep_lite_game_statistics:{...liteFixture.deep_lite_game_statistics,...patch}});
    const setStats=async value=>evaluate("siteStatus={processing_status:"+JSON.stringify(value)+"};renderStatisticsView()");
    await evaluate("globalThis.__previousStatisticsStatus=siteStatus");
    await setStats(liteFixture);
    const fixtureDossier=await evaluate("document.querySelector('.statistics-stage-dossier').outerHTML");
    await screenshot('statistics-lite-fixture');
    if(mode==='after'){
      await setStats({...liteFixture,dossier_v3_queue_progress:{state:'available',total:100,today:10,fresh:20,
        historical_bundle_reuse:5,historical_ordinary_reuse:5,refresh:20,missing:40,unconfirmed:0,
        ready:40,remaining:60,review_category_pending:12,usable_dossier_count:52}});
      const category=await evaluate("(()=>{const e=document.querySelector('.statistics-stage-dossier');return {rows:Object.fromEntries([...e.querySelectorAll('[data-stat-field]')].map(x=>[x.dataset.statField,x.querySelector('b').innerText])),totals:[...e.querySelectorAll('.dossier-progress-summary>div b')].map(x=>x.innerText),overflow:[...e.querySelectorAll('.dossier-progress-row,.dossier-progress-summary>div')].some(x=>x.scrollWidth>x.clientWidth+1)}})()");
      assert.deepEqual(category.totals,['40','60','52']);
      assert.equal(category.rows.historical_bundle_reuse,'5');assert.equal(category.rows.historical_ordinary_reuse,'5');
      assert(!category.overflow,'Category-pending Dossier layout overflow');
      await screenshot('statistics-category-pending');
      await setStats(liteFixture);
      const readLite=()=>evaluate(`(()=>{const e=document.querySelector('.statistics-stage-deep_lite'),bar=e.querySelector('.dossier-progress-bar'),br=bar.getBoundingClientRect();
        const cards=[...e.querySelectorAll('.dossier-progress-summary>div')];
        return {total:e.querySelector('.dossier-progress-total b').innerText,
          segments:[...bar.children].map(x=>({key:x.className,width:x.getBoundingClientRect().width,color:getComputedStyle(x).backgroundColor})),
          barWidth:br.width,values:cards.map(x=>[x.querySelector('b').innerText,x.querySelector('small').innerText]),
          fields:Object.fromEntries([...e.querySelectorAll('[data-stat-field]')].map(x=>[x.dataset.statField,x.querySelector('b').innerText])),
          overflow:document.documentElement.scrollWidth>innerWidth+1||[...e.querySelectorAll('.dossier-progress-row,.dossier-progress-summary>div,.deep-lite-progress-detail')].some(x=>x.scrollWidth>x.clientWidth+1),
          paired:cards.length===2&&Math.abs(cards[0].getBoundingClientRect().top-cards[1].getBoundingClientRect().top)<=1,
          write:e.querySelector('.statistics-last-write')?.innerText??null,note:e.querySelector('.statistics-note')?.innerText??null}
      })()`);
      let d=await readLite();
      assert.equal(d.total,'100');assert.deepEqual(d.values,[['40','40,0%'],['60','60,0%']]);
      assert.deepEqual(d.segments.map(x=>x.key),['dossier-tone-deep_lite_fit_count','dossier-tone-deep_lite_not_fit_count','dossier-tone-deep_lite_remaining_count']);
      assert.equal(new Set(d.segments.map(x=>x.color)).size,3);
      d.segments.forEach((x,i)=>assert(Math.abs(x.width-d.barWidth*[.25,.15,.60][i])<=1));
      assert.equal(d.fields.deep_lite_insufficient_count,'7');assert.equal(d.fields.deep_lite_ready_count,'12');
      assert.equal(d.fields.deep_lite_last_intake_rejected_count,'2');assert.equal(d.fields.deep_lite_sale_unknown_count,'0');
      assert(d.write?.includes('Последняя запись:')&&d.note?.includes('подтверждённой скидки'));
      assert(!d.overflow&&d.paired);
      await setStats(patchGame({fit_count:null}));d=await readLite();
      assert.deepEqual(d.segments.map(x=>x.key),['dossier-tone-deep_lite_completed_count','dossier-tone-deep_lite_remaining_count']);
      assert.equal(d.fields.deep_lite_fit_count,'—');assert(!d.overflow);
      await setStats(patchGame({remaining_count:61}));d=await readLite();
      assert.equal(d.segments.length,0);assert.deepEqual(d.values,[['40','—'],['61','—']]);assert(!d.overflow);
      await setStats(patchGame({total_current_scope:0,accepted_count:0,completed_count:0,
        fit_count:0,not_fit_count:0,insufficient_count:0,remaining_count:0,not_analyzed_count:0,
        ready_count:0,sale_protected_count:0,sale_unknown_count:0,provisional_fit_count:0,provisional_not_fit_count:0}));
      d=await readLite();assert.equal(d.total,'0');assert.equal(d.segments.length,0);
      assert.deepEqual(d.values,[['0','—'],['0','—']]);assert(!d.overflow);
      await setStats(patchGame({state:'unavailable',reason:'conflicting_game_acceptance'}));
      d=await readLite();assert.equal(d.total,'—');assert.equal(d.segments.length,0);
      assert.deepEqual(d.values,[['—','—'],['—','—']]);assert.equal(d.write,null);
      await setStats({...liteFixture,deep_lite_game_statistics:null});
      d=await readLite();assert.equal(d.total,'—');assert.equal(d.segments.length,0);
      assert.deepEqual(d.values,[['—','—'],['—','—']]);assert.equal(d.write,null);assert(d.note.includes('недоступна'));assert(!d.overflow);
      await screenshot('statistics-lite-unavailable');
      assert.equal(await evaluate("document.querySelector('.statistics-stage-dossier').outerHTML"),fixtureDossier);
      console.log('DEEP_LITE_STATISTICS_LAYOUT_OK',w);
    }
    await evaluate("siteStatus=globalThis.__previousStatisticsStatus;delete globalThis.__previousStatisticsStatus;renderStatisticsView()");
    await evaluate("document.querySelector('.tab[data-tab=wishlist]').click();window.scrollTo({top:0,behavior:'instant'})");
    await poll(()=>evaluate("!document.getElementById('wishlistView').classList.contains('hidden')"),'wishlist view');
    await wait(350);await screenshot('wishlist');
    if(mode==='after'){
      assert(await evaluate("document.documentElement.scrollWidth<=innerWidth+1"),'Wishlist overflow');
      const openCatalogue="document.querySelector('.tab[data-tab=catalog]').click()";
      const rankExpression="Object.fromEntries([...document.querySelectorAll('#catalogList .list-card')].map(e=>[e.querySelector('[data-focus]').dataset.focus,e.querySelector('.catalog-position').textContent]))";
      const queueExpression="JSON.parse(localStorage.getItem('steam-deals-visual-state-v1')).queue.ids";
      await evaluate(openCatalogue);
      const initialRanks=await evaluate(rankExpression),initialIds=await evaluate(queueExpression);
      const target=initialIds[0];
      assert(initialIds.length>1);
      const openGame="([...document.querySelectorAll('#catalogList [data-focus]')].find(e=>e.dataset.focus==="+JSON.stringify(target)+")).click()";
      await evaluate(openGame);
      await evaluate("document.getElementById('urgencyBtn').click()");
      assert.equal(await evaluate("document.getElementById('urgencyBtn').getAttribute('aria-pressed')"),'true');
      await evaluate(openCatalogue);
      assert.deepEqual(await evaluate(rankExpression),initialRanks,'Urgency changed canonical badge');
      await evaluate(openGame);
      await evaluate("document.getElementById('urgencyBtn').click();document.getElementById('endBtn').click()");
      assert.equal((await evaluate(queueExpression)).at(-1),target,'Manual deferral must move the game in the feed');
      await evaluate(openCatalogue);
      assert.deepEqual(await evaluate(rankExpression),initialRanks,'Manual deferral changed canonical badge');
      await evaluate(openGame);
      await evaluate("document.getElementById('urgencyBtn').click()");
      assert.equal((await evaluate(queueExpression)).at(-1),target,'Urgency must preserve manual deferral');
      await evaluate(openCatalogue);
      assert.deepEqual(await evaluate(rankExpression),initialRanks,'Urgency with deferral changed canonical badge');
      await evaluate(openGame);
      await evaluate("document.getElementById('restoreDeferredBtn').click();document.getElementById('urgencyBtn').click()");
      await evaluate(openCatalogue);
      assert.deepEqual(await evaluate(queueExpression),initialIds,'Restored feed order');
      assert.deepEqual(await evaluate(rankExpression),initialRanks,'Restoring a game changed canonical badge');
    }
    if(w===393){
      // Real navigation loads the production index and every late script in normal order.
      // Exact producer fields extracted from f16f8e515e25fd8e9806e8667b88f892df19a11c.
      await evaluate("localStorage.clear()");
      await call('Page.addScriptToEvaluateOnNewDocument',{source:"Date.now=()=>Date.parse('2026-12-08T09:08:00Z')"});
      await call('Page.navigate',{url:'http://127.0.0.1:'+port+'/'+mode+'-v3/index.html'});
      await painted('/'+mode+'-v3/index.html',"typeof items!=='undefined'&&items.length===100&&!!document.querySelector('#homeView:not(.hidden) .home-hero')",'exact frozen V3 catalogue');
      const scriptOrder=await evaluate("[...document.scripts].filter(s=>s.src).map(s=>new URL(s.src).pathname.split('/').pop())");
      assert(scriptOrder.indexOf('app.js')>=0&&scriptOrder.indexOf('package-deal-ui.js')>scriptOrder.indexOf('app.js')&&scriptOrder.indexOf('score-details-ui.js')>scriptOrder.indexOf('app.js'),'full late-module order');
      await evaluate("document.querySelector('.tab[data-tab=catalog]').click()");
      const sky='game:382140',bundle='game:327220';
      const focus=id=>"document.querySelector('#catalogList [data-focus="+JSON.stringify(id)+"]').click()";
      const field=id=>"document.getElementById("+JSON.stringify(id)+").textContent";
      const priority=()=>evaluate("document.getElementById('priorityWhy').textContent+' '+document.getElementById('priorityFactors').textContent");
      const offers=()=>evaluate(field('offers'));
      const expandOther=async()=>{
        assert(await evaluate("!!document.querySelector('[data-v3-other-options]')"));
        if(await evaluate("document.querySelector('[data-v3-other-options]').getAttribute('aria-expanded')==='false'"))await evaluate("document.querySelector('[data-v3-other-options]').click()");
        assert(await evaluate("!document.querySelector('#v3OtherOffers').hidden&&document.querySelector('[data-v3-other-options]').getAttribute('aria-expanded')==='true'"));
      };
      const checkSky=async()=>{
        await expandOther();
        assert.match(await priority(),/41,8\/100/);
        assert.doesNotMatch(await priority(),/56,1\/100|25\/40/);
        assert.match(await evaluate(field('priorityWhy')),/№48/);
        const row=await evaluate("document.querySelector('[data-v3-alternative=Sub_76471]')?.innerText");
        assert.match(row,/Daedalic - Gigantic Bundle/);assert.doesNotMatch(row,/₸|KZT|тенге/i);assert.match(row,/77\s*₽/);
        assert.match(row,/№27/);assert.match(row,/44,5\/100/);assert.match(row,/Выше в рейтинге/);
        assert.match(row,/Условное сравнение состава/);assert.match(row,/Цена наблюдалась/);
        assert.equal(await evaluate("document.querySelector('[data-v3-alternative=Sub_76471] [data-open-web]').dataset.openWeb"),'https://store.steampowered.com/sub/76471/');
        assert.equal(await evaluate("document.querySelectorAll('[data-v3-alternative=Sub_76471]').length"),1);
        assert.equal(await evaluate("document.querySelectorAll('[data-v3-primary]').length"),1);
        assert.match(await offers(),/Рекомендуемый вариант/);
      };
      if(mode==='before'){
        await evaluate(focus(sky));
        // Record actual old DOM failure on the registered base. Future baselines
        // may already contain the corrected implementation.
        if(!fs.readFileSync(path.join(base,'web/package-deal-ui.js'),'utf8').includes('baseRenderOffers')){
          assert.match(await priority(),/56,1\/100/);
          assert.match(await offers(),/рекомендуемый/);
          assert.equal(await evaluate("document.querySelectorAll('[data-v3-alternative=Sub_76471]').length"),0);
          console.log('V3_EXACT_BEFORE_REPRODUCED',w);
        }
      }else{
        const sort=async mode=>{await evaluate("(()=>{const s=document.querySelector('#catalogSort');s.value="+JSON.stringify(mode)+";s.dispatchEvent(new Event('change',{bubbles:true}))})()");return evaluate("[...document.querySelectorAll('#catalogList [data-focus]')].map(e=>e.dataset.focus)")};
        const labels=await evaluate("[...document.querySelector('#catalogSort').options].map(o=>o.textContent)");
        assert.deepEqual(labels,['По рейтингу','По соответствию моему вкусу','Баллы за 100 ₽','Самые дешёвые','Самая большая скидка','Самая большая экономия','Скоро закончатся','По названию','Сначала новые','Сначала старые']);
        const canonicalOrder=await sort('canonical');
        assert.equal(canonicalOrder.indexOf(sky)+1,48);assert.equal(canonicalOrder.indexOf(bundle)+1,27);
        for(const legacy of ['total','purchase']){
          await evaluate("state.settings.catalog_sort="+JSON.stringify(legacy)+";saveState();renderCatalog()");
          assert.equal(await evaluate("JSON.parse(localStorage.getItem('steam-deals-visual-state-v1')).settings.catalog_sort"),'canonical');
          assert.deepEqual(await evaluate("[...document.querySelectorAll('#catalogList [data-focus]')].map(e=>e.dataset.focus)"),canonicalOrder);
        }
        const tasteOrder=await sort('taste');
        const acceptedTasteIds=['game:40970','game:2073250','game:327220','game:1137300','game:382140'];
        assert.deepEqual(tasteOrder.slice(0,acceptedTasteIds.length),acceptedTasteIds);
        assert.deepEqual(tasteOrder.slice(acceptedTasteIds.length),canonicalOrder.filter(id=>!acceptedTasteIds.includes(id)));
        assert.match(await evaluate("[...document.querySelectorAll('#catalogList .list-card')].find(e=>e.querySelector('[data-focus]').dataset.focus==='game:2073250').querySelector('.catalog-sort-metric').textContent"),/Прежняя оценка: 41,3\/60 · ожидает обновления/);
        assert.match(await evaluate("document.querySelector('#catalogList .catalog-sort-metric').textContent"),/Личная оценка: 47,5\/60/);
        await evaluate(focus('game:40970'));
        assert.equal(await evaluate(field('personalScore')),'Личная оценка: 47,5/60');
        assert.equal(await evaluate("document.querySelectorAll('[data-v3-other-options]').length"),0);
        await evaluate("document.querySelector('.tab[data-tab=catalog]').click()");
        await evaluate(focus('game:310510'));
        assert.equal(await evaluate(field('personalScore')),'Оценка ожидается');
        await evaluate("document.querySelector('.tab[data-tab=catalog]').click()");
        assert.equal((await sort('value'))[0],sky);
        assert.match(await evaluate("document.querySelector('#catalogList .catalog-sort-metric').textContent"),/128,18 балла \/ 100 ₽/);
        assert.match(await evaluate(field('catalogSortHint')),/не процент скидки/);
        assert.equal((await sort('cheapest'))[0],sky);
        assert.equal((await sort('canonical'))[0],'game:2073250');
        await evaluate(focus('game:2073250'));
        assert.equal(await evaluate(field('decision')),'');
        assert(await evaluate("document.getElementById('decision').classList.contains('hidden')"));
        assert.equal(await evaluate(field('personalScore')),'Прежняя оценка: 41,3/60 · ожидает обновления');
        assert(!await evaluate("document.getElementById('personalScore').classList.contains('hidden')"));
        assert.equal(await evaluate("document.querySelector('.v3-rating-summary>div:first-child strong').textContent"),'№1');
        assert.equal(await evaluate("document.querySelector('.v3-rating-summary>div:last-child strong').textContent"),'51,6/100');
        assert.equal(await evaluate("document.querySelectorAll('.v3-feed-position').length"),0);
        assert.match(await evaluate(field('priorityWhy')),/История цены не подтверждена/);
        assert(await evaluate("document.querySelector('#v3ScoreDetails').classList.contains('hidden')"));
        await evaluate("document.querySelector('[data-score-toggle]').click()");
        assert.deepEqual(await evaluate("[...document.querySelectorAll('#v3ScoreDetails progress')].map(p=>p.max)"),[45,12,8,5,10,10,5,5]);
        assert.match(await priority(),/31\/45/);
        assert(await evaluate("[...document.querySelectorAll('#v3ScoreDetails progress')].every(p=>p.getBoundingClientRect().width>0&&p.getBoundingClientRect().height>0&&p.getBoundingClientRect().right<=innerWidth+1)"));
        await evaluate("document.querySelector('[data-score-toggle]').click()");
        assert.match(await evaluate(field('price')),/^≈ 197\s*₽$/);
        assert(await evaluate("document.querySelector('#v3OtherOffers').hidden&&document.querySelector('[data-v3-other-options]').getAttribute('aria-expanded')==='false'"));
        assert.equal(await evaluate("document.querySelector('[data-v3-other-options]').textContent"),'Другие варианты покупки');
        await call('Emulation.setFocusEmulationEnabled',{enabled:true});
        await evaluate("document.querySelector('[data-v3-other-options]').focus()");
        assert(await evaluate("document.activeElement===document.querySelector('[data-v3-other-options]')"),'Disclosure is keyboard focusable');
        await call('Input.dispatchKeyEvent',{type:'rawKeyDown',key:' ',code:'Space',windowsVirtualKeyCode:32,nativeVirtualKeyCode:32});
        await call('Input.dispatchKeyEvent',{type:'keyUp',key:' ',code:'Space',windowsVirtualKeyCode:32,nativeVirtualKeyCode:32});
        await poll(()=>evaluate("!document.querySelector('#v3OtherOffers').hidden"),'Native keyboard disclosure',2000);
        assert.equal(await evaluate("document.querySelector('[data-v3-other-options]').textContent"),'Скрыть другие варианты');
        const firstAlt=await evaluate("document.querySelector('[data-v3-alternative=Sub_740746]').innerText");
        assert.match(firstAlt,/188\s*₽/);
        assert.doesNotMatch(firstAlt,/₸|KZT|тенге/i);
        assert.match(firstAlt,/43,7\/100/);
        assert.match(firstAlt,/Цена наблюдалась/);
        const conditional=await evaluate("document.querySelector('[data-v3-alternative=Bundle_51263]').innerText");
        assert.match(conditional,/≈ 396\s*₽/);
        assert.match(conditional,/Примерная цена/);
        assert(await evaluate("!!document.querySelector('[data-v3-alternative=Bundle_51263] details:not([open])')"));
        await evaluate("document.querySelector('[data-v3-alternative=Bundle_51263] summary').click()");
        assert.match(await evaluate("document.querySelector('[data-v3-alternative=Bundle_51263]').innerText"),/окончательную цену проверьте в корзине Steam/);
        assert.match(await evaluate("document.querySelector('[data-v3-alternative=Bundle_51747]').innerText"),/Цена неизвестна/);
        assert.match(await evaluate("document.querySelector('[data-v3-alternative=Bundle_77733]').innerText"),/≈ 188\s*₽–396\s*₽/);
        assert.doesNotMatch(await offers(),/\bV[23]\b|₸|KZT|тенге/i);
        await evaluate("document.querySelector('[data-v3-other-options]').click()");
        assert(await evaluate("document.querySelector('#v3OtherOffers').hidden"));
        await screenshot('v3-first-rank-compact');
        await evaluate("document.querySelector('.tab[data-tab=catalog]').click()");
        await evaluate(focus(sky));assert(await evaluate("document.querySelector('#v3OtherOffers').hidden"));await checkSky();
        await evaluate("document.querySelector('[data-score-toggle]').click()");
        assert(await evaluate("!document.querySelector('[data-score-details]').classList.contains('hidden')"));
        await screenshot('v3-skyhill-exact');
        await evaluate("document.getElementById('searchBtn').click();document.getElementById('searchInput').value='Daedalic - Gigantic Bundle';document.getElementById('searchInput').dispatchEvent(new Event('input'))");
        assert.match(await evaluate(field('searchResults')),/Daedalic - Gigantic Bundle/);
        assert.doesNotMatch(await evaluate(field('searchResults')),/₸|KZT|тенге/i);
        await evaluate("document.querySelector('#searchResults [data-search-focus="+JSON.stringify(bundle)+"]').click()");
        assert.equal(await evaluate(field('title')),'Daedalic - Gigantic Bundle');
        assert.match(await priority(),/44,5\/100/);
        assert.match(await evaluate(field('priorityWhy')),/№27/);
        assert.match(await offers(),/Основная игра: Anna's Quest/);
        assert.equal(await evaluate("document.querySelector('[data-v3-primary] [data-open-web]').dataset.openWeb"),'https://store.steampowered.com/sub/76471/');
        await expandOther();assert.match(await evaluate("document.querySelector('[data-v3-alternative=Sub_71615]').innerText"),/№48/);
        assert.match(await offers(),/Примерная цена/);
        await evaluate("document.getElementById('likeBtn').click();document.querySelector('.tab[data-tab=liked]').click()");
        assert.match(await evaluate(field('likedList')),/Daedalic - Gigantic Bundle/);
        assert.doesNotMatch(await evaluate(field('likedList')),/₸|KZT|тенге/i);
        await evaluate("document.querySelector('#likedList [data-focus="+JSON.stringify(bundle)+"]').click();document.getElementById('finalBtn').click();document.querySelector('.tab[data-tab=final]').click()");
        assert.match(await evaluate(field('finalList')),/Daedalic - Gigantic Bundle/);
        assert.doesNotMatch(await evaluate(field('finalList')),/₸|KZT|тенге/i);
        await evaluate("document.querySelector('.tab[data-tab=catalog]').click()");await evaluate(focus(sky));await checkSky();
        await reloadFixture("typeof items!=='undefined'&&items.length===100&&!!document.querySelector('#homeView:not(.hidden) .home-hero')",'exact V3 reload');
        await evaluate("document.querySelector('.tab[data-tab=feed]').click()");await checkSky();
        await evaluate("window.dispatchEvent(new PageTransitionEvent('pageshow',{persisted:true}))");await checkSky();
        assert(await evaluate("document.documentElement.scrollWidth<=innerWidth+1"),'V3 mobile overflow');
        // A stale unsealed old V3 payload must never select retained V2 rows.
        await call('Page.addScriptToEvaluateOnNewDocument',{source:"Date.now=()=>Date.parse('2026-12-09T01:00:00Z')"});
        await reloadFixture("typeof items!=='undefined'&&items.length===0&&document.getElementById('homeContent').textContent.includes('Рейтинг временно недоступен')",'stale V3 fail closed');
        await evaluate("document.querySelector('.tab[data-tab=catalog]').click()");
        assert.equal(await evaluate("document.querySelector('#catalogSort').options.length"),10);
        assert.equal(await evaluate("document.querySelectorAll('#catalogList .list-card').length"),0);
        await evaluate("document.querySelector('.tab[data-tab=feed]').click()");
        assert(await evaluate("document.getElementById('gameCard').classList.contains('hidden')"));
        const savedBefore=await evaluate("JSON.stringify(JSON.parse(localStorage.getItem('steam-deals-visual-state-v1')).games)");
        await call('Page.navigate',{url:'http://127.0.0.1:'+port+'/after-stale/index.html'});
        await painted('/after-stale/index.html',"typeof items!=='undefined'&&items.length===90&&items.every(g=>g.purchase_snapshot_stale)&&!!document.querySelector('#homeView:not(.hidden) .home-hero')",'producer-authorized historical V3');
        assert.match(await evaluate(field('freshness')),/Цены могли измениться.*Рейтинг рассчитан по данным снимка/);
        await evaluate("document.querySelector('.tab[data-tab=catalog]').click()");
        assert.equal(await evaluate("document.querySelector('#catalogSort').options.length"),10);
        assert.equal(await evaluate("document.querySelectorAll('#catalogList .list-card').length"),90);
        await evaluate("document.querySelector('#catalogList [data-focus]').click()");
        assert.doesNotMatch(await evaluate(field('price')),/^Было:/);
        assert.doesNotMatch(await evaluate(field('discount')),/^Было:/);
        assert.equal(await evaluate(field('stageIndicators')),'');
        assert.match(await offers(),/историческая цена, проверьте Steam/);
        assert.doesNotMatch(await offers(),/Рекомендуемый вариант|Другие варианты покупки/);
        assert.match(await evaluate(field('personalScore')),/на дату снимка/);
        assert.equal(await evaluate("JSON.stringify(JSON.parse(localStorage.getItem('steam-deals-visual-state-v1')).games)"),savedBefore);
        await reloadFixture("typeof items!=='undefined'&&items.length===90&&items.every(g=>g.purchase_snapshot_stale)",'historical reload');
        console.log('V3_EXACT_AFTER_SKYHILL_BUNDLE_SORT_SEARCH_RELOAD_FAIL_CLOSED_AND_HISTORICAL_OK',w);
        // Actual sealed incident bytes: the approved 30h current window and
        // original offer expiry, followed by unchanged historical presentation.
        const firstClock=Date.parse('2026-12-15T16:57:00Z');
        assert(firstClock>ageSource+18*3600000&&firstClock<ageBoundary);
        await call('Page.addScriptToEvaluateOnNewDocument',{source:'Date.now=()=>'+firstClock});
        await call('Page.navigate',{url:'http://127.0.0.1:'+port+'/after-age/index.html'});
        await painted('/after-age/index.html',"typeof items!=='undefined'&&items.length==="+ageCount(firstClock,false)+"&&items.every(g=>!g.purchase_snapshot_stale)&&!!document.querySelector('#homeView:not(.hidden) .home-hero')",'exact Dec 15 current catalogue after 18h');
        assert.match(await evaluate(field('freshness')),/^Скидки: обновлено /);
        const midClock=ageSource+24*3600000;
        await call('Page.addScriptToEvaluateOnNewDocument',{source:'Date.now=()=>'+midClock});
        await reloadFixture("typeof items!=='undefined'&&items.length==="+ageCount(midClock,false)+"&&items.every(g=>!g.purchase_snapshot_stale)",'exact Dec 15 24h current catalogue');
        await call('Page.addScriptToEvaluateOnNewDocument',{source:'Date.now=()=>'+ageBoundary});
        await reloadFixture("typeof items!=='undefined'&&items.length==="+ageCount(ageBoundary,false)+"&&items.every(g=>!g.purchase_snapshot_stale)",'exact Dec 15 30h current catalogue');
        await call('Page.addScriptToEvaluateOnNewDocument',{source:'Date.now=()=>'+historicalClock});
        await reloadFixture("typeof items!=='undefined'&&items.length==="+historicalCount+"&&items.every(g=>g.purchase_snapshot_stale)",'exact Dec 15 30h+ historical catalogue');
        assert.match(await evaluate(field('freshness')),/Цены могли измениться.*Рейтинг рассчитан по данным снимка/);
        const dateLabel=await evaluate("new Intl.DateTimeFormat('ru-RU',{day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'}).format(new Date("+JSON.stringify(ageView.commercial_observed_at_utc)+"))");
        assert((await evaluate(field('freshness'))).includes(dateLabel));
        await evaluate("document.querySelector('.tab[data-tab=catalog]').click()");
        assert.equal(await evaluate("document.querySelectorAll('#catalogList .list-card').length"),historicalCount);
        await evaluate("document.querySelector('#catalogList [data-focus]').click()");
        assert.doesNotMatch(await evaluate(field('price')),/^Было:/);
        assert.doesNotMatch(await evaluate(field('discount')),/^Было:/);
        assert.equal(await evaluate(field('stageIndicators')),'');
        assert.match(await evaluate(field('personalScore')),/на дату снимка/);
        await call('Page.addScriptToEvaluateOnNewDocument',{source:"Date.now=()=>Date.parse('2026-12-23T18:00:00Z')"});
        await reloadFixture("typeof items!=='undefined'&&items.length===0&&document.getElementById('homeContent').textContent.includes('историческ')",'exact Dec 15 historical empty state');
        console.log('V3_EXACT_DEC15_AGE_CONTINUITY_BROWSER_OK',w);
      }
    }
    if(mode==='after'&&savingsPayload){
      const clock=Date.parse(savingsPayload.generated_at_utc);
      await evaluate("localStorage.clear()");
      await call('Page.addScriptToEvaluateOnNewDocument',{source:'Date.now=()=>'+clock});
      await call('Page.navigate',{url:'http://127.0.0.1:'+port+'/after-savings/index.html'});
      await painted('/after-savings/index.html',"!!document.querySelector('#homeView:not(.hidden) .home-hero')",'producer savings home');
      await evaluate("document.querySelector('.tab[data-tab=catalog]').click()");
      await poll(()=>evaluate("!!document.querySelector('#catalogView:not(.hidden) .list-card')"),'producer savings catalog');
      const rows=savingsPayload.purchase_v3_view.catalog_items.filter(g=>!(g.sale_end_utc&&Date.parse(g.sale_end_utc)<=clock));
      const ids=rows.map(g=>g.id);
      const n=x=>typeof x==='number'&&Number.isFinite(x)&&x>=0?x:null;
      const date=x=>typeof x==='string'&&Number.isFinite(Date.parse(x))?Date.parse(x):null;
      const metrics={
        canonical:g=>g.priority_rank,
        taste:g=>((g.analysis_semantic_source==='deep_lite'&&!g.deep_lite_publication)||(g.analysis_semantic_source==='deep_lite_last_accepted'&&g.deep_lite_publication?.status==='provisional_last_accepted'&&g.deep_lite_publication.refresh_pending===true&&g.deep_lite_publication.fit_status==='fit'))&&g.analysis_state==='analyzed_fit'&&g.deep_lite?.fit_status==='fit'&&g.score_breakdown?.personal_max===60&&n(g.score_breakdown.personal_score)!=null&&g.score_breakdown.personal_score<=60?g.score_breakdown.personal_score:null,
        value:g=>g.current_price_rub>0?g.purchase_v3.score/g.current_price_rub*100:null,
        cheapest:g=>n(g.current_price_rub),discount:g=>n(g.discount_percent),
        savings:g=>n(g.savings_rub),ending:g=>date(g.sale_end_utc),
        title:g=>String(g.purchase_v3.title||g.title||'').trim()||null,
        added_newest:g=>date(g.catalog_added_at_utc),added_oldest:g=>date(g.catalog_added_at_utc)
      };
      const expectedOrder=key=>rows.map((g,i)=>({g,i,v:metrics[key](g)})).sort((a,b)=>{
        if(a.v==null||b.v==null)return a.v==null&&b.v==null?a.i-b.i:a.v==null?1:-1;
        if(key==='title')return a.v.localeCompare(b.v,'ru',{sensitivity:'base'})||a.i-b.i;
        if(key==='savings'){
          const group=x=>x.g.savings_evidence.status==='conditional_estimate'?1:0;
          if(group(a)!==group(b))return group(a)-group(b);
        }
        return (['canonical','cheapest','ending','added_oldest'].includes(key)?a.v-b.v:b.v-a.v)||a.i-b.i;
      }).map(x=>x.g.id);
      const getOrder=()=>evaluate("[...document.querySelectorAll('#catalogList [data-focus]')].map(e=>e.dataset.focus)");
      const modes=await evaluate("[...document.querySelector('#catalogSort').options].map(o=>o.value)");
      assert.deepEqual(modes,Object.keys(metrics));
      const coverage={};
      for(const key of modes){
        await evaluate("(()=>{const s=document.querySelector('#catalogSort');s.value="+JSON.stringify(key)+";s.dispatchEvent(new Event('change',{bubbles:true}))})()");
        assert.deepEqual(await getOrder(),expectedOrder(key),'actual projected order '+w+' '+key);
        assert.deepEqual(await evaluate("Object.fromEntries([...document.querySelectorAll('#catalogList .list-card')].map(e=>[e.querySelector('[data-focus]').dataset.focus,e.querySelector('.catalog-position').textContent]))"),Object.fromEntries(rows.map(g=>[g.id,'№'+g.priority_rank])));
        coverage[key]={known:rows.filter(g=>metrics[key](g)!=null).length,unknown:rows.filter(g=>metrics[key](g)==null).length};
      }
      await evaluate("(()=>{const s=document.querySelector('#catalogSort');s.value='savings';s.dispatchEvent(new Event('change',{bubbles:true}))})()");
      const labels=await evaluate("Object.fromEntries([...document.querySelectorAll('#catalogList .list-card')].map(e=>[e.querySelector('[data-focus]').dataset.focus,e.querySelector('.catalog-sort-metric')?.textContent||'']))");
      for(const g of rows){
        const label=labels[g.id],s=g.savings_evidence.status;
        if(s==='conditional_estimate')assert.match(label,/≈.*компонентов/);
        else if(s==='verified_fixed')assert.match(label,/₽/);
        else assert.match(label,/не подтвержд|несовместима/);
        assert(!/₸|KZT/.test(label));
      }
      assert.equal(new Set(await getOrder()).size,ids.length);
      await evaluate("document.querySelector('.tab[data-tab=home]').click();document.querySelector('.tab[data-tab=catalog]').click()");
      assert.deepEqual(await getOrder(),expectedOrder('savings'));
      console.log('V3_ACTUAL_PROJECTED_TEN_SORTS',w,ids.length,JSON.stringify(coverage),JSON.stringify(rows.reduce((a,g)=>(a[g.savings_evidence.status]=(a[g.savings_evidence.status]||0)+1,a),{})));
    }
    // Real pinned Strayed Lights card, same scores/prices/entitlements in both
    // versions. The producer replay test verifies every projected component.
    await evaluate("localStorage.clear()");
    await call('Page.addScriptToEvaluateOnNewDocument',{source:'Date.now=()=>'+Date.parse(strayedFixture.payload.generated_at_utc)});
    await call('Page.navigate',{url:'http://127.0.0.1:'+port+'/'+mode+'-strayed/index.html'});
    await painted('/'+mode+'-strayed/index.html',"typeof items!=='undefined'&&items.length===1&&!!document.querySelector('#homeView:not(.hidden) .home-hero')",'exact Strayed Lights fixture');
    await evaluate("document.querySelector('.tab[data-tab=catalog]').click()");
    await poll(()=>evaluate("!!document.querySelector('#catalogList [data-focus]')"),'Strayed Lights catalogue');
    await evaluate("document.querySelector('#catalogList [data-focus]').click()");
    const primary='[data-v3-primary=Sub_773509]';
    assert(await evaluate("!!document.querySelector("+JSON.stringify(primary)+")"));
    assert(await evaluate("document.querySelector('#v3OtherOffers').hidden"));
    await evaluate("document.querySelector("+JSON.stringify(primary+' details summary')+").click()");
    const primaryText=await evaluate("document.querySelector("+JSON.stringify(primary)+").innerText");
    if(mode==='before'){
      if(!fs.readFileSync(path.join(base,'web/app.js'),'utf8').includes('function v3InventoryDetails(')){
        assert.match(primaryText,/AppID 2162020/);
        assert.match(await evaluate("document.getElementById('personalScore').textContent"),/актуальна на эту скидку/);
      }
    }else{
      assert.match(primaryText,/Strayed Lights · игра · владение не подтверждено/);
      assert.doesNotMatch(primaryText,/AppID 2162020/);
      assert.equal(await evaluate("document.getElementById('personalScore').textContent"),'Личная оценка: 43,7/60');
      await evaluate("document.querySelector("+JSON.stringify(primary+' .v3-offer-score-details summary')+").click()");
      assert.match(await evaluate("document.querySelector("+JSON.stringify(primary)+").innerText"),/36,8032/);
      await evaluate("document.querySelector('[data-v3-other-options]').click()");
      for(const [id,score,members] of [['Bundle_35531','35,802',2],['Bundle_31038','35,6154',3]]){
        const selector='[data-v3-alternative='+id+']';
        assert(await evaluate("document.querySelector("+JSON.stringify(selector+' .v3-content-details:not([open])')+")!==null"));
        assert(await evaluate("document.querySelector("+JSON.stringify(selector+' .v3-offer-score-details:not([open])')+")!==null"));
        await evaluate("document.querySelector("+JSON.stringify(selector+' .v3-content-details summary')+").click()");
        await evaluate("document.querySelector("+JSON.stringify(selector+' .v3-offer-score-details summary')+").click()");
        const txt=await evaluate("document.querySelector("+JSON.stringify(selector)+").innerText");
        assert.match(txt,/Strayed Lights · игра · владение не подтверждено/);
        assert.match(txt,/Название не подтверждено/);
        assert(txt.includes(score));
        assert.match(txt,/Дополнительные игры: 0\/12/);
        assert.match(txt,/Соответствие дополнительных игр вкусу не подтверждено/);
        assert.match(txt,/Примерная цена/);
        assert.equal(await evaluate("document.querySelectorAll("+JSON.stringify(selector+' [data-v3-member]')+").length"),members);
      }
      assert(await evaluate("document.documentElement.scrollWidth<=innerWidth+1"),'Expanded offer explanation overflows '+w);
      const escaped=await evaluate("(()=>{const n=document.createElement('div');n.innerHTML=v3InventoryDetails({content_inventory:[{appid:'1',title:'<img src=x onerror=alert(1)>',app_type:'game',ownership:'unknown'},{appid:'2',title:'Track & Music',app_type:'music',ownership:'owned'},{appid:'3',title:'Expansion',app_type:'dlc',ownership:'unowned'}]});return {text:n.textContent,images:n.querySelectorAll('img').length}})()");
      assert.equal(escaped.images,0);assert.match(escaped.text,/<img src=x onerror=alert\(1\)>/);
      assert.match(escaped.text,/Track & Music · саундтрек · уже есть/);assert.match(escaped.text,/Expansion · дополнение · не приобретено/);
    }
    await screenshot('strayed-offer-composition-'+mode);
    console.log('V3_STRAYED_BROWSER',mode,w);
    // Presentation comparison against the same original Dec15 response just
    // beyond 30h, when both versions must show identical historical rows.
    await evaluate("localStorage.clear()");
    await call('Page.addScriptToEvaluateOnNewDocument',{source:'Date.now=()=>'+historicalClock});
    const historicalPath='/'+mode+'-age/index.html';
    await call('Page.navigate',{url:'http://127.0.0.1:'+port+historicalPath});
    await painted(historicalPath,"typeof items!=='undefined'&&items.length==="+historicalCount+"&&items.every(g=>g.purchase_snapshot_stale)&&!!document.querySelector('#homeView:not(.hidden) .home-hero')",'exact historical label comparison');
    await evaluate("document.querySelector('.tab[data-tab=catalog]').click()");
    const historical=await evaluate(`(()=>{
      const stamp=document.getElementById('freshness'),cards=[...document.querySelectorAll('#catalogList .list-card')];
      const normalized=cards.map(card=>{const c=card.cloneNode(true);for(const n of c.querySelectorAll('.stage-indicators-mini span'))if(n.textContent==='Разбор на дату снимка')n.remove();
        for(const n of c.querySelectorAll('.list-meta'))n.textContent=n.textContent.replaceAll('Было: ','');
        return {id:c.querySelector('[data-focus]').dataset.focus,title:c.querySelector('.list-title').textContent,meta:c.querySelector('.list-meta').textContent,rank:c.querySelector('.catalog-position').textContent,metric:c.querySelector('.catalog-sort-metric')?.textContent??'',actions:c.querySelector('.list-actions').textContent};
      });
      return {notice:stamp.textContent,noticeFits:stamp.scrollWidth<=stamp.clientWidth+1&&stamp.scrollHeight<=stamp.clientHeight+1,hint:document.getElementById('catalogSortHint').textContent,count:cards.length,
        prefixes:cards.filter(c=>c.querySelector('.list-meta').textContent.includes('Было:')).length,badges:cards.filter(c=>c.querySelector('.stage-indicators-mini').textContent.includes('Разбор на дату снимка')).length,
        normalized,rows:items.map(g=>[g.id,g.priority_rank,g.purchase_v3.score,g.current_price_rub,g.discount_percent,g.sale_end_utc])};
    })()`);
    assert.equal(historical.count,historicalCount);
    await screenshot('historical-catalog-labels');
    await evaluate("document.querySelector('#catalogList [data-focus]').click()");
    historical.feed=await evaluate(`(()=>({price:document.getElementById('price').textContent,discount:document.getElementById('discount').textContent,stage:document.getElementById('stageIndicators').textContent,oldPrice:document.getElementById('oldPrice').textContent,personal:document.getElementById('personalScore').textContent,title:document.getElementById('title').textContent,rank:document.getElementById('priorityWhy').textContent,deadline:document.getElementById('deadline').textContent}))()`);
    await screenshot('historical-feed-labels');
    await evaluate("document.getElementById('searchBtn').click()");
    historical.search=await evaluate(`(()=>({notices:[...document.querySelectorAll('#searchResults > p')].map(e=>e.textContent),results:[...document.querySelectorAll('#searchResults .search-item')].map(e=>e.textContent.replaceAll('Было: ','')),prefixes:[...document.querySelectorAll('#searchResults .search-item')].filter(e=>e.textContent.includes('Было:')).length}))()`);
    if(mode==='after'){
      const observation=JSON.parse(ageVisual).purchase_v3_view.commercial_observed_at_utc;
      const date=await evaluate("new Intl.DateTimeFormat('ru-RU',{day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'}).format(new Date("+JSON.stringify(observation)+"))");
      assert.equal(historical.notice,'Последнее обновление цен — '+date+'. Цены могли измениться. Рейтинг рассчитан по данным снимка.');
      assert(historical.noticeFits,'Historical notice clipped at '+w);
      assert.equal(historical.hint,'');
      assert.equal(historical.prefixes,0);assert.equal(historical.badges,0);
      assert.doesNotMatch(historical.feed.price,/^Было:/);assert.doesNotMatch(historical.feed.discount,/^Было:/);
      assert.equal(historical.feed.stage,'');assert.match(historical.feed.personal,/на дату снимка/);
      assert.deepEqual(historical.search.notices,[historical.notice]);assert.equal(historical.search.prefixes,0);
    }
    console.log('HISTORICAL_CATALOG_LABELS',mode,w,JSON.stringify({notice:historical.notice,count:historical.count,prefixes:historical.prefixes,badges:historical.badges,noticeFits:historical.noticeFits,first:historical.normalized[0],feed:historical.feed,searchNotices:historical.search.notices}));
    console.log(mode,w,'actual title:',identity.title,'gallery image loaded:',imageLoaded);
    return {identity,statistics,otherStatistics,dossierWrite,newDossier,imageLoaded,dossierMarkup,liteMetrics,fixtureDossier,historical};
  }finally{
    // Close the browser through CDP first, then terminate only if needed. Cleanup cannot mask a test result.
    if(ws&&ws.readyState===WebSocket.OPEN){try{ws.send(JSON.stringify({id:999999,method:'Browser.close'}))}catch{}}
    if(child.exitCode===null&&child.signalCode===null)await Promise.race([new Promise(r=>child.once('exit',r)),wait(2000)]);
    if(ws)ws.close();if(child.exitCode===null&&child.signalCode===null){child.kill('SIGTERM');await wait(300)}
    try{fs.rmSync(profile,{recursive:true,force:true,maxRetries:10,retryDelay:200})}catch(error){console.warn('Temporary browser profile cleanup:',error.code)}
  }
}
(async()=>{
  await new Promise(r=>server.listen(0,'127.0.0.1',r));const port=server.address().port;
  const evidence=[];
  try{
    for(const [w,h] of [[320,800],[393,852],[1440,1000]]){
      const before=await browserRun('before',w,h,port),after=await browserRun('after',w,h,port);
      assert.deepEqual(after.historical.rows,before.historical.rows,'Historical data changed '+w);
      assert.deepEqual(after.historical.normalized,before.historical.normalized,'Unrelated historical card text changed '+w);
      assert.deepEqual(after.historical.search.results,before.historical.search.results,'Search data changed '+w);
      const oldFeed={...before.historical.feed,price:before.historical.feed.price.replace(/^Было: /,''),discount:before.historical.feed.discount.replace(/^Было: /,''),stage:before.historical.feed.stage.replace('Разбор на дату снимка','')};
      assert.deepEqual(after.historical.feed,oldFeed,'Unrelated feed fields changed '+w);
      // Only the intended presentation of the same selected offer may differ.
      const published=publishedRows.find(g=>g.purchase_v3?.title===before.identity.title||g.title===before.identity.title);
      const offer=published?.purchase_v3;
      const offerTitle=offer?.title;
      const expectedTitle=offerTitle&&offerTitle.toLocaleLowerCase('ru-RU')!==before.identity.title.toLocaleLowerCase('ru-RU')?offerTitle:before.identity.title;
      const expected={...before.identity,title:expectedTitle};
      if(offer){
        const rub=n=>Math.round(n).toLocaleString('ru-RU')+' ₽';
        const r=offer.price_range_kzt;
        const rr=offer.price_range_rub;
        const known=['public_fixed_observation','conditional_estimate'].includes(offer.price_status);
        let price='Цена неизвестна';
        if(known&&rr&&rr[0]!==rr[1])price=rub(rr[0])+'–'+rub(rr[1]);
        else if(known&&typeof offer.price_rub==='number')price=(r&&r[0]!==r[1]?'до ':'')+rub(offer.price_rub);
        else if(known&&rr&&rr[0]===rr[1])price=rub(rr[0]);
        if(known&&offer.price_status==='conditional_estimate'&&price!=='Цена неизвестна')price='≈ '+price;
        expected.price=price;
        expected.decision='';
        expected.cautions=expected.cautions.replace('Почему на этом месте: ','Место в сравнении личного вкуса: ');
      }
      assert.deepEqual(after.identity,expected,'Unexpected change to published identity '+w);
      assert.deepEqual(after.otherStatistics,before.otherStatistics,'Unrelated statistics changed '+w);
      assert.equal(after.dossierWrite,before.dossierWrite,'Dossier last write changed '+w);
      // This task intentionally changes the unit, not the producer bytes.
      // Independently verify the old offer projection and the exact AppID
      // projection against their respective source fields. An old snapshot
      // must be shown as unavailable, never as a game count.
      if(frozen?.deep_lite_active===true){
        const number=n=>Number.isSafeInteger(n)&&n>=0?n.toLocaleString('ru-RU'):'—';
        const game=frozen.deep_lite_game_statistics;
        const available=game?.state==='available'&&Number.isSafeInteger(game.total_current_scope)&&game.total_current_scope>=0;
        assert(before.liteMetrics&&after.liteMetrics,'Deep Lite stage missing '+w);
        // #971 is already merged in the baseline. Both builds must use
        // exact game fields, not the obsolete offer-family denominator.
        assert.equal(before.liteMetrics.total,number(available?game.total_current_scope:null));
        const required=['completed_count','fit_count','not_fit_count','insufficient_count','remaining_count','ready_count'];
        for(const key of required){
          assert.equal(before.liteMetrics.rows['deep_lite_'+key],number(available?game[key]:null),'Baseline '+key);
          assert.equal(after.liteMetrics.rows['deep_lite_'+key],number(available?game[key]:null),'Exact game '+key);
        }
        assert.equal(after.liteMetrics.total,number(available?game.total_current_scope:null));
        for(const [key,value] of Object.entries(after.liteMetrics.rows)){
          if(key==='deep_lite_last_intake_rejected_count')assert.equal(value,number(frozen[key]));
          else assert.equal(value,number(available?game[key.slice('deep_lite_'.length)]:null),'Exact game row '+key);
        }
        assert.equal(after.liteMetrics.rows.deep_lite_last_intake_rejected_count,number(frozen.deep_lite_last_intake_rejected_count));
        if(available){
          assert.equal(after.liteMetrics.write,'Последняя запись: '+ui.formatLastWriteAt(game.last_write_at_utc));
          assert(after.liteMetrics.note?.includes('Повторные AppID считаются один раз.'));
          for(const key of ['sale_protected_count','sale_unknown_count','provisional_fit_count','provisional_not_fit_count']){
            if(Number.isSafeInteger(game[key]))assert.equal(after.liteMetrics.rows['deep_lite_'+key],number(game[key]));
          }
        }else{
          assert.equal(after.liteMetrics.write,null);
          assert(after.liteMetrics.note?.includes('недоступна'));
        }
      }else assert.deepEqual(after.liteMetrics,before.liteMetrics,'Unexpected Deep Lite stage change '+w);
      // Only the registered daily-cohort label may change. Compare all
      // remaining markup byte for byte, including counts, widths, percentages
      // and last-write metadata; also require the new label explicitly.
      const oldLabel='<span>Общее количество игр</span>';
      const newLabel='<span>Уникальных игр в дневном списке</span>';
      const expectedDossier=markup=>markup?.replace(oldLabel,newLabel)??null;
      assert(after.fixtureDossier.includes(newLabel),'Daily unique-game label missing '+w);
      assert.equal(after.fixtureDossier,expectedDossier(before.fixtureDossier),'Dossier fixture markup changed '+w);
      if(priorProjection){
        assert(after.dossierMarkup.includes(newLabel),'Actual daily unique-game label missing '+w);
        assert.equal(after.dossierMarkup,expectedDossier(before.dossierMarkup),'Actual Dossier markup changed '+w);
      }
      // The authorized Deep Lite layout changes text ordering and adds percentages.
      if(!after.liteMetrics&&(!after.newDossier||priorProjection)){
        const expectedText=after.newDossier?before.statistics.replace('Общее количество игр','Уникальных игр в дневном списке'):before.statistics;
        assert.equal(after.statistics,expectedText,'Statistics values changed '+w);
      }
      evidence.push({viewport:[w,h],title:after.identity.title,identicalProducerFields:true,identicalOtherStatistics:true,deepLiteUnitProjectionValidated:true,dossierProgressValidated:after.newDossier,identicalStatistics:after.statistics===before.statistics,beforeImageLoaded:before.imageLoaded,afterImageLoaded:after.imageLoaded});
    }
    fs.writeFileSync(path.join(out,'verification.json'),JSON.stringify({baselineSource:base,actualPayloadItems:actualPayload.items.length,actualV3:actualRanking,layoutSource:useActualLayout?'baseline':'verified-dec15',actualStatusAvailable:!!status,checks:evidence},null,2));
    console.log('PASS actual Chromium mobile and desktop, same canonical snapshot, navigation, actions, statistics, wishlist');
  }finally{server.close()}
})().catch(e=>{console.error(e);process.exitCode=1});

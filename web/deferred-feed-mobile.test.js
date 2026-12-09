'use strict';
// Real Chromium layout and DOM interaction with the actual site HTML/CSS/app.
// Disposable local HTTP origin, synthetic payload, fresh browser profile per width.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const os=require('node:os');
const path=require('node:path');
const http=require('node:http');
const {spawn,spawnSync}=require('node:child_process');
const root=__dirname;
const {withV3Fixture}=require('./purchase-v3-test-fixture.cjs');
const browser=process.env.CHROME_BIN||['google-chrome','chromium','chromium-browser'].find(cmd=>spawnSync(cmd,['--version'],{stdio:'ignore'}).status===0);
assert(browser,'Chromium/Chrome required for real mobile layout check');

const fixtureSource=String.raw`
(function(){
  const withV3Fixture=${withV3Fixture.toString()};
  Date.now=()=>Date.parse('2026-12-02T12:00:00Z');
  window.makeFixture=(order,source)=>withV3Fixture({
    source_mailing_updated_at_utc:source,items:order.map((id,i)=>({
      id,title:'Игра '+id,analysis_state:'not_analyzed',ranking_stage:'not_analyzed',
      ranking_stage_rank:4,priority_rank:i+1,deterministic_purchase_score:30-i,
      wishlist:id==='A',current_price_rub:100,original_price_rub:200,discount_percent:50,
      deep_history:{status:'current',last_completed_positive_evidence:['Archive must not appear']},
      screenshots:[],offers:[]
    }))
  });
  window.fixture=window.makeFixture(['A','B','C'],'2026-12-02T10:00:00Z');
  window.fetch=async input=>({ok:true,json:async()=>String(input).includes('status.json')?{processing_status:{}}:window.fixture});
  window.confirmed=false;window.confirmations=0;
  window.confirm=message=>{window.confirmations++;if(!message.includes('отложенные игры'))throw Error('wrong confirmation');return window.confirmed};
})();
`;

const checkSource=String.raw`
(async()=>{
  const ok=(value,message)=>{if(!value)throw Error(message)};
  const eq=(actual,expected,message)=>ok(JSON.stringify(actual)===JSON.stringify(expected),message+' got '+JSON.stringify(actual));
  const el=id=>document.getElementById(id);
  const visible=id=>!!el(id).getClientRects().length;
  const ids=()=>state.queue.ids.slice();
  const current=()=>ids()[state.queue.cursor];
  const click=id=>{ok(visible(id),'hidden control '+id);el(id).click()};
  function layout(){
    const shell=document.querySelector('.app-shell').getBoundingClientRect();
    for(const id of ['startBtn','lastBtn','resetDeferredBtn','endBtn','restoreDeferredBtn']){
      if(!visible(id))continue;
      const r=el(id).getBoundingClientRect();
      ok(r.left>=shell.left-1&&r.right<=shell.right+1,'horizontal overflow '+id+' @ '+innerWidth);
      ok(r.height>=44,'short touch target '+id);
      ok(el(id).scrollWidth<=el(id).clientWidth+1,'clipped text '+id);
    }
    for(const selector of ['.position-row','.position-actions','.deferred-controls','.actions']){
      const n=document.querySelector(selector);
      if(n.getClientRects().length)ok(n.scrollWidth<=n.clientWidth+1,'layout overflow '+selector+' @ '+innerWidth);
    }
    ok(!document.getElementById('deepHistoryDetail'),'archive block is present');
    ok(!document.getElementById('gameCard').innerText.includes('Archive must not appear'),'archive text is present');
  }
  try{
    for(let i=0;i<100&&!current();i++)await new Promise(r=>setTimeout(r,20));
    ok(current(),'feed failed to initialize');
    // Landing page is now the default; enter the existing queue explicitly.
    document.querySelector('.tab[data-tab="feed"]').click();
    eq(innerWidth,Number(new URLSearchParams(location.search).get('width')),'real narrow iframe viewport');
    if(!sessionStorage.getItem('deferred-mobile-reload')){
      eq(ids(),['A','B','C'],'initial rank');
      rec('A').status='liked';rec('A').seen=4;rec('B').status='final';saveState();
      layout();click('lastBtn');eq(current(),'C','jump to last');
      eq(ids(),['A','B','C'],'jump did not reorder');ok(!rec('C').manual_end_at,'jump did not defer');
      layout();click('startBtn');click('endBtn');
      eq(ids(),['B','C','A'],'defer A');click('endBtn');
      eq(ids(),['C','A','B'],'defer B');click('lastBtn');
      eq(current(),'B','last deferred card');layout();ok(visible('restoreDeferredBtn'),'restore missing');
      sessionStorage.setItem('deferred-mobile-reload','yes');location.reload();return;
    }
    eq(ids(),['C','A','B'],'real reload retains order');
    eq(current(),'B','real reload retains cursor');
    eq(rec('A').status,'liked','liked survived reload');
    eq(rec('B').status,'final','final survived reload');
    const seenA=rec('A').seen,seenB=rec('B').seen;
    layout();click('restoreDeferredBtn');eq(ids(),['B','C','A'],'individual restore by current rank');
    eq(current(),'B','restored game stays open');layout();
    window.fixture=window.makeFixture(['C','A','B'],'2026-12-02T11:00:00Z');
    await init();eq(ids(),['C','B','A'],'fresh producer rank plus manual override');
    eq(current(),'B','refresh retains current card');click('lastBtn');layout();
    click('resetDeferredBtn');eq(ids(),['C','B','A'],'cancel reset');
    eq(window.confirmations,1,'reset asks for confirmation');
    window.confirmed=true;click('resetDeferredBtn');eq(ids(),['C','A','B'],'confirmed reset restores current rank');
    eq(window.confirmations,2,'second confirmation');
    ok(!visible('resetDeferredBtn'),'empty reset must be hidden');
    ok(!rec('A').manual_end_at&&!rec('B').manual_end_at,'defer flags cleared');
    eq(rec('A').status,'liked','liked retained');eq(rec('B').status,'final','final retained');
    eq(rec('A').seen,seenA,'A view history retained');eq(rec('B').seen,seenB,'B view history retained');
    ok(byId.get('A').wishlist,'wishlist retained');layout();
    // Real site selection with a frozen, fully bound 100-row V3 snapshot.
    let clock=Date.parse('2026-12-07T17:59:00Z');Date.now=()=>clock;
    const source='2026-12-07T10:00:00Z';
    const v3=window.makeFixture(Array.from({length:100},(_,i)=>'V3-'+(i+1)),source);
    const offers=v3.items.map((g,i)=>({offer_id:'Sub_'+(i+1),anchor_family_id:g.id,rank:i+1,score:100-i,price_status:'observed',price_rub:100,price_kzt:500,end_utc:i<24?'2026-12-07T18:00:00Z':'2026-12-08T18:00:00Z',automatic_purchase_authorized:false,store_url:'https://store.steampowered.com/sub/'+(i+1)+'/'}));
    const cards=v3.items.map((g,i)=>({...g,current_price_kzt:500,sale_end_utc:offers[i].end_utc,web_url:offers[i].store_url,purchase_v3:{...offers[i]}}));
    window.fixture={...window.makeFixture(['V2-only'],source),purchase_v3_status:{status:'available'},purchase_v3_view:{mode:'optional_purchase_ranking_v3',publication_allowed:true,canonical_v2_retained:true,source_mailing_updated_at_utc:source,item_count:100,items:offers,catalog_items:cards}};
    await init();eq(ids().length,100,'V3 before expiry');
    click('startBtn');eq(current(),'V3-1','initial V3 card');
    clock=Date.parse('2026-12-07T18:14:00Z');
    window.dispatchEvent(new PageTransitionEvent('pageshow',{persisted:true}));
    eq(ids().length,76,'return to existing feed filters 24 expired V3 offers');
    eq(current(),'V3-25','first surviving V3 card');
    ok(el('decision').classList.contains('hidden')&&el('priorityWhy').querySelector('.v3-rating-summary')?.textContent.includes('Итоговый балл'),'V3 compact card rendered');
    ok(el('priorityWhy').textContent.includes('№25'),'published rank preserved');
    ok(el('position').textContent.includes('1 из 76'),'visible feed position');
    eq(items.map(g=>g.priority_rank),Array.from({length:76},(_,i)=>i+25),'original ranks');
    document.querySelector('.tab[data-tab="catalog"]').click();
    eq(el('catalogCount').textContent,'76 предложений','actual catalog count');
    ok(!el('catalogList').textContent.includes('Игра V3-1 '),'expired catalog card hidden');
    click('searchBtn');el('searchInput').value='Игра V3-24';el('searchInput').dispatchEvent(new Event('input'));
    eq(el('searchResults').querySelectorAll('[data-search-focus]').length,0,'expired search hidden');
    el('searchInput').value='Игра V3-25';el('searchInput').dispatchEvent(new Event('input'));
    eq(el('searchResults').querySelectorAll('[data-search-focus]').length,1,'active V3 search result');
    el('searchDialog').close();
    // All expired while source is still fresh: empty V3, not V2 fallback.
    offers.forEach((o,i)=>{o.end_utc='2026-12-07T18:00:00Z';cards[i].sale_end_utc=o.end_utc;cards[i].purchase_v3.end_utc=o.end_utc});
    await init();eq(ids(),[],'all expired does not switch to V2');
    eq(el('catalogCount').textContent,'0 предложений','safe empty catalogue');
    parent.postMessage({kind:'mobile-result',ok:true},location.origin);
  }catch(error){parent.postMessage({kind:'mobile-result',ok:false,message:String(error.stack||error)},location.origin)}
})();
`;

let fixture=fs.readFileSync(path.join(root,'index.html'),'utf8');
fixture=fixture.replace(/<script\b[^>]*\bsrc="[^"]+"[^>]*><\/script>/g,'')
  .replace(/href="([^"/]+\.css)(?:\?[^"]*)?"/g,'href="/web/$1"')
  .replace('</body>','<script src="/fixture-source.js"></script><script src="/web/progressive-personalization-ui.js"></script><script src="/web/deep-two-stage-ui.js"></script><script src="/web/app.js"></script><script src="/web/package-deal-ui.js"></script><script src="/web/score-details-ui.js"></script><script src="/check-source.js"></script></body>');
const server=http.createServer((req,res)=>{
  const url=new URL(req.url,'http://127.0.0.1');
  function send(type,body){res.writeHead(200,{'Content-Type':type+'; charset=utf-8','Cache-Control':'no-store'});res.end(body)}
  if(url.pathname==='/'){
    const width=Number(url.searchParams.get('width'));
    if(![320,393].includes(width)){res.writeHead(400);return res.end()}
    return send('text/html','<!doctype html><html data-result="PENDING"><body><pre id="result"></pre><script>window.addEventListener("message",e=>{if(e.origin===location.origin&&e.data.kind==="mobile-result"){document.documentElement.dataset.result=e.data.ok?"PASS":"FAIL";document.getElementById("result").textContent=e.data.message||"PASS"}})</script><iframe style="border:0;width:'+width+'px;height:850px" src="/fixture?width='+width+'"></iframe></body></html>');
  }
  if(url.pathname==='/fixture')return send('text/html',fixture);
  if(url.pathname==='/fixture-source.js')return send('text/javascript',fixtureSource);
  if(url.pathname==='/check-source.js')return send('text/javascript',checkSource);
  if(/^\/web\/[\w.-]+\.(css|js)$/.test(url.pathname)){
    const filename=path.join(root,path.basename(url.pathname));
    if(fs.existsSync(filename))return send(filename.endsWith('.css')?'text/css':'text/javascript',fs.readFileSync(filename,'utf8'));
  }
  res.writeHead(404);res.end();
});

async function run(width,port){
  const profile=fs.mkdtempSync(path.join(os.tmpdir(),'deferred-mobile-'));
  try{
    const out=await new Promise((resolve,reject)=>{
      const args=['--headless=new','--no-sandbox','--disable-gpu','--disable-dev-shm-usage','--no-first-run','--no-default-browser-check','--disable-background-networking','--user-data-dir='+profile,'--window-size=1000,900','--virtual-time-budget=10000','--dump-dom','http://127.0.0.1:'+port+'/?width='+width];
      const child=spawn(browser,args,{stdio:['ignore','pipe','pipe']});
      let stdout='',stderr='';
      const timer=setTimeout(()=>{child.kill('SIGKILL');reject(Error('Chrome timeout '+width))},30000);
      child.stdout.on('data',d=>stdout+=d);
      child.stderr.on('data',d=>stderr+=d);
      child.on('error',e=>{clearTimeout(timer);reject(e)});
      child.on('close',code=>{clearTimeout(timer);if(code!==0)reject(Error('Chrome exit '+code+' '+stderr.slice(-1000)));else resolve(stdout)});
    });
    assert.match(out,/data-result="PASS"/,'Mobile '+width+'px failed: '+out.slice(0,2000));
    console.log('PASS actual Chromium '+width+'px: controls, real reload, refreshed rank and reset');
  }finally{fs.rmSync(profile,{recursive:true,force:true})}
}
(async()=>{
  await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
  try{for(const width of [320,393])await run(width,server.address().port)}
  finally{server.close()}
})().catch(error=>{console.error(error);process.exitCode=1});

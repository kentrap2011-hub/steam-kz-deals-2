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
const visual=fs.readFileSync(path.join(base,'data/production/visual/current.json'));
const payload=JSON.parse(visual);assert(payload.items?.length>1,'Expected actual nonempty baseline visual');
const statusFile=path.join(base,'data/production/site/current_status.json');
const status=fs.existsSync(statusFile)?fs.readFileSync(statusFile):null;
fs.mkdirSync(out,{recursive:true});
const types={'.html':'text/html; charset=utf-8','.css':'text/css; charset=utf-8','.js':'text/javascript; charset=utf-8','.json':'application/json','.webmanifest':'application/manifest+json','.svg':'image/svg+xml','.png':'image/png','.ico':'image/x-icon'};
const server=http.createServer((req,res)=>{
  const u=new URL(req.url,'http://127.0.0.1'),match=u.pathname.match(/^\/(before|after)\/(.*)$/);
  const send=(code,type,bytes)=>{res.writeHead(code,{'Content-Type':type,'Cache-Control':'no-store'});res.end(bytes)};
  if(!match)return send(404,'text/plain','not found');
  const [,mode,relative]=match,dir=path.join(mode==='before'?base:root,'web');
  if(relative==='data/current.json')return send(200,'application/json',visual);
  if(relative==='data/status.json'&&status)return send(200,'application/json',status);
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
    async function screenshot(name){const r=await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:false,fromSurface:true});fs.writeFileSync(path.join(out,mode+'-'+w+'-'+name+'.png'),Buffer.from(r.data,'base64'))}
    await call('Page.enable');await call('Runtime.enable');
    await call('Emulation.setDeviceMetricsOverride',{width:w,height:h,deviceScaleFactor:1,mobile:w<600});
    if(w<600)await call('Emulation.setTouchEmulationEnabled',{enabled:true,maxTouchPoints:1});
    await call('Page.navigate',{url:'http://127.0.0.1:'+port+'/'+mode+'/index.html'});
    if(mode==='after'){
      await poll(()=>evaluate("!!document.querySelector('#homeView:not(.hidden) .home-hero')"),'actual landing '+w);
      assert(await evaluate("document.documentElement.scrollWidth<=innerWidth+1&&[...document.querySelectorAll('.tabs .tab-label')].every(e=>e.scrollWidth<=e.clientWidth+1&&getComputedStyle(e).whiteSpace==='nowrap')"),'Landing navigation overflow/wrap');
      await poll(()=>evaluate("document.querySelector('.home-hero-art img')?.complete"),'landing art',10000).catch(()=>{});
      assert(await evaluate("document.querySelector('.home-hero-art img')?.naturalWidth>0"),'Landing real artwork not loaded');
      await screenshot('home');
      await evaluate("document.querySelector('.tab[data-tab=catalog]').click()");
      await poll(()=>evaluate("!!document.querySelector('#catalogView:not(.hidden) .list-card')"),'catalogue');
      assert(await evaluate("document.documentElement.scrollWidth<=innerWidth+1"),'Catalogue overflow');
      // Exercise actual list markup at both short and long titles, with indicators present.
      const indicatorLayout=await evaluate(`(()=>{
        const heads=[...document.querySelectorAll('#catalogList .list-card-head')].filter(e=>e.querySelector('.stage-indicators-mini')?.children.length);
        const first=heads[0];if(!first)return {count:0};
        const title=first.querySelector('.list-title'),old=title.textContent;
        const measure=head=>{const t=head.querySelector('.list-title').getBoundingClientRect(),i=head.querySelector('.stage-indicators-mini').getBoundingClientRect(),h=head.getBoundingClientRect();return Math.abs(i.top-h.top)<=1&&Math.abs(i.right-h.right)<=1&&t.right<=i.left+1&&t.left>=h.left-1};
        const actual=heads.every(measure);
        title.textContent='A Way Out';const short=measure(first);
        title.textContent='Injustice: Gods Among Us Ultimate Edition — Very Long Title';const long=measure(first),wraps=title.getBoundingClientRect().height>parseFloat(getComputedStyle(title).lineHeight);
        title.textContent=old;
        return {count:heads.length,actual,short,long,wraps};
      })()`);
      assert(indicatorLayout.count>0&&indicatorLayout.actual&&indicatorLayout.short&&indicatorLayout.long,'Indicators not pinned top right '+JSON.stringify(indicatorLayout));
      if(w<600)assert(indicatorLayout.wraps,'Long title fixture did not wrap');
      await screenshot('catalog');
      await evaluate("document.querySelector('#catalogList [data-focus]').click()");
    }else{
      // Baseline may now default to the new home view. Wait for data and event binding.
      await poll(()=>evaluate("!!document.getElementById('title')?.textContent"),'baseline feed data '+w);
      await evaluate("document.querySelector('.tab[data-tab=feed]')?.click()");
    }
    await poll(()=>evaluate("!!document.querySelector('#gameCard:not(.hidden)')&&!!document.getElementById('title').textContent"),mode+' real feed '+w);
    const identity=await evaluate("Object.fromEntries(['title','price','oldPrice','discount','histPrice','position','decision','summary','whyFit','risks','cautions'].map(id=>[id,document.getElementById(id).textContent]))");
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
      if(w<600){
        // Native CDP touch gestures, not synthetic DOM clicks: reproduce the exact hint
        // area from the owner's screenshot, then verify photo gestures stay independent.
        async function touchSwipe(selector,direction){
          const rect=await evaluate(`(()=>{const n=document.querySelector('${selector}');n.scrollIntoView({block:'center',behavior:'instant'});const r=n.getBoundingClientRect();return {left:r.left,top:r.top,width:r.width,height:r.height}})()`);
          await wait(350);
          const fresh=await evaluate(`(()=>{const r=document.querySelector('${selector}').getBoundingClientRect();return {left:r.left,top:r.top,width:r.width,height:r.height}})()`);
          const x=fresh.left+fresh.width*(direction<0?.8:.2),end=fresh.left+fresh.width*(direction<0?.2:.8),y=fresh.top+fresh.height/2;
          assert(y>0&&y<h,'Gesture zone must be visible');
          await call('Input.dispatchTouchEvent',{type:'touchStart',touchPoints:[{x,y,id:1}]});
          for(let i=1;i<=5;i++){await call('Input.dispatchTouchEvent',{type:'touchMove',touchPoints:[{x:x+(end-x)*i/5,y,id:1}]});await wait(30)}
          await call('Input.dispatchTouchEvent',{type:'touchEnd',touchPoints:[]});
        }
        await touchSwipe('.swipe-help',-1);
        await poll(()=>evaluate("document.getElementById('title').textContent!=="+JSON.stringify(identity.title)),'hint swipe next');
        await touchSwipe('.swipe-help',1);
        await poll(()=>evaluate("document.getElementById('title').textContent==="+JSON.stringify(identity.title)),'hint swipe previous');
        assert.equal(await evaluate("document.getElementById('position').textContent"),identity.position);
        const shots=await evaluate("shotUrls(currentGame()).length");
        if(shots>1){
          const beforeShot=await evaluate("currentShot");
          await touchSwipe('#gallery',-1);
          await poll(()=>evaluate("currentShot!=="+beforeShot),'gallery swipe photo');
          assert.equal(await evaluate("document.getElementById('title').textContent"),identity.title,'Photo swipe changed game');
        }
      }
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
    if(mode==='after')assert(await evaluate("document.documentElement.scrollWidth<=innerWidth+1&&document.getElementById('cardNavigation').getClientRects().length===0"),'Statistics overflow or feed dock visible');
    await evaluate("document.querySelector('.tab[data-tab=wishlist]').click();window.scrollTo({top:0,behavior:'instant'})");
    await poll(()=>evaluate("!document.getElementById('wishlistView').classList.contains('hidden')"),'wishlist view');
    await wait(350);await screenshot('wishlist');
    if(mode==='after')assert(await evaluate("document.documentElement.scrollWidth<=innerWidth+1"),'Wishlist overflow');
    console.log(mode,w,'actual title:',identity.title,'gallery image loaded:',imageLoaded);
    return {identity,statistics,imageLoaded};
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
      assert.deepEqual(after.identity,before.identity,'Producer fields changed '+w);
      assert.equal(after.statistics,before.statistics,'Statistics values changed '+w);
      evidence.push({viewport:[w,h],title:after.identity.title,identicalProducerFields:true,identicalStatistics:true,beforeImageLoaded:before.imageLoaded,afterImageLoaded:after.imageLoaded});
    }
    fs.writeFileSync(path.join(out,'verification.json'),JSON.stringify({baselineSource:base,actualPayloadItems:payload.items.length,actualStatusAvailable:!!status,checks:evidence},null,2));
    console.log('PASS actual Chromium mobile and desktop, same canonical snapshot, navigation, actions, statistics, wishlist');
  }finally{server.close()}
})().catch(e=>{console.error(e);process.exitCode=1});

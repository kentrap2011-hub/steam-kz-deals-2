const DATA_URL='data/current.json';
const STATUS_URL='data/status.json';
const STORAGE_KEY='steam-deals-visual-state-v1';
const QUEUE_VERSION=7;
let data={items:[],source_mailing_updated_at_utc:null};
let siteStatus=null;
let items=[];
let byId=new Map();
let state=loadState();
let currentTab=document.querySelector?.('.tab[data-tab="home"]')?'home':'feed';
let currentShot=0;
let galleryPointer=null;
let cardPointer=null;
let toastTimer=null;

const $=id=>document.getElementById(id);
const card=$('gameCard');
const gallery=$('gallery');

function defaultState(){return {games:{},settings:{urgency_first:false,catalog_sort:'canonical'},queue:{source:null,signature:null,ids:[],cursor:0,version:QUEUE_VERSION}}}
function loadState(){
  try{
    const saved=JSON.parse(localStorage.getItem(STORAGE_KEY))||defaultState();
    if(!saved.games||typeof saved.games!=='object')saved.games={};
    if(!saved.settings||typeof saved.settings!=='object')saved.settings={};
    if(typeof saved.settings.urgency_first!=='boolean')saved.settings.urgency_first=false;
    if(typeof saved.settings.catalog_sort!=='string')saved.settings.catalog_sort='canonical';
    if(!saved.queue||typeof saved.queue!=='object')saved.queue={source:null,signature:null,ids:[],cursor:0,version:QUEUE_VERSION};
    return saved;
  }catch{return defaultState()}
}
function saveState(){localStorage.setItem(STORAGE_KEY,JSON.stringify(state))}
function rec(id){
  if(!state.games[id]) state.games[id]={status:'queue',seen:0,last_seen:null,first_source:data.source_mailing_updated_at_utc};
  return state.games[id];
}
function isNew(id){const r=rec(id);return r.first_source===data.source_mailing_updated_at_utc&&r.seen===0}
function notify(text){const t=$('toast');t.textContent=text;t.classList.add('show');clearTimeout(toastTimer);toastTimer=setTimeout(()=>t.classList.remove('show'),1500)}
function fmtRub(v){return v==null?'—':`${Math.round(v).toLocaleString('ru-RU')} ₽`}
function gamePrice(g){
  const v=g.purchase_v3;
  if(!v)return fmtRub(g.current_price_rub);
  return v3PurchasePrice(v.price_rub,v.price_range_rub,v.price_range_kzt,v.price_status);
}
function gameTitle(g){
  const title=g.purchase_v3?.title;
  return title&&title.toLocaleLowerCase('ru-RU')!==String(g.title).toLocaleLowerCase('ru-RU')?title:g.title;
}
function v3AnchorLabel(g){return g.purchase_v3&&gameTitle(g)!==g.title?'Основная игра: '+g.title:''}
function v3Number(n){return typeof n==='number'&&Number.isFinite(n)?n.toLocaleString('ru-RU',{maximumFractionDigits:1}):''}
function v3PurchasePrice(rub,rubRange,kztRange,status){
  const known=['public_fixed_observation','conditional_estimate'].includes(status);
  const validRange=r=>Array.isArray(r)&&r.length===2&&r.every(n=>typeof n==='number'&&Number.isFinite(n)&&n>=0)&&r[0]<=r[1];
  let primary='Цена неизвестна';
  if(known&&validRange(rubRange)&&rubRange[0]!==rubRange[1]){
    primary=fmtRub(rubRange[0])+'–'+fmtRub(rubRange[1]);
  }else if(known&&typeof rub==='number'&&Number.isFinite(rub)&&rub>=0){
    primary=(validRange(kztRange)&&kztRange[0]!==kztRange[1]?'до ':'')+fmtRub(rub);
  }else if(known&&validRange(rubRange)){
    primary=fmtRub(rubRange[0]);
  }
  return status==='conditional_estimate'&&primary!=='Цена неизвестна'?'≈ '+primary:primary;
}
function v3PriceStatus(status){
  if(status==='public_fixed_observation')return 'Цена наблюдалась в Steam.';
  if(status==='conditional_estimate')return 'Примерная цена';
  return 'Статус цены не подтверждён.';
}
function v3PriceExplanation(status,price){
  return status==='conditional_estimate'&&price!=='Цена неизвестна'?'<details class="v3-price-explanation"><summary>Примерная цена</summary><p>Рассчитана по доступным данным; окончательную цену проверьте в корзине Steam.</p></details>':'';
}
const V3_RELATIONS={same_incremental_content:'Совпадающее содержимое',alternative_contains_this_content:'Включает содержимое этого предложения',alternative_is_subset:'Включает часть содержимого этого предложения',partial_content_overlap:'Часть содержимого совпадает'};
function publishedV3Offer(offerId){
  // The chosen card already passed the atomic V3 catalogue selection gate.
  // Read only the same published view, never a legacy package or another source.
  return data.purchase_v3_view?.items?.find(x=>x.offer_id===offerId)||null;
}
function gameDiscount(g){return g.discount_percent==null?'—':(g.purchase_v3?.price_status==='conditional_estimate'?'Скидка ≥':'−')+g.discount_percent+'%'}
const V3_FACTORS={anchor:'Основная игра',additional_games:'Дополнительные игры',playable_completeness:'Полноценность содержимого',library_novelty:'Новизна библиотеки',history_position:'Историческая выгодность',rarity:'Редкость скидки',comparable_savings:'Экономия относительно альтернатив',price:'Текущая стоимость'};
const V3_MAXIMA={anchor:45,additional_games:12,playable_completeness:8,library_novelty:5,history_position:10,rarity:10,comparable_savings:5,price:5};
const V3_HISTORY={record:'Исторический минимум',near_record:'Близко к минимуму',good_vs_history:'Хорошая цена по истории',well_above_history:'Дороже прежних цен',previously_free:'Ранее бесплатно',unverified:'История не подтверждена'};
function v3Score(g){return Number(g.purchase_v3.score).toLocaleString('ru-RU',{maximumFractionDigits:1})+'/100'}
function v3OfferLink(id){return /^(Sub|Bundle)_[1-9]\d*$/.test(id)?'https://store.steampowered.com/'+(id.startsWith('Bundle_')?'bundle/':'sub/')+id.split('_')[1]+'/':''}
const V3_CONTENT_TYPES={game:'игра',dlc:'дополнение',music:'саундтрек'};
const V3_SCORE_REASONS={
  additional_game_fit_unknown:'Соответствие дополнительных игр вкусу не подтверждено.',
  dlc_value_unknown:'Игровая ценность дополнений не подтверждена.',
  history_position_unknown:'История цены именно этого предложения не подтверждена.',
  recurrence_unknown:'Недостаточно данных о частоте скидок.',
  novelty_unknown:'Новизна библиотеки не подтверждена.',
  comparable_savings_unknown:'Нет подтверждённых сопоставимых цен.',
  ownership_incomplete:'Владение содержимым не подтверждено полностью.'
};
function v3InventoryDetails(offer){
  if(!Array.isArray(offer?.content_inventory)||!offer.content_inventory.length)return '';
  const rows=offer.content_inventory.map(x=>{
    const name=typeof x.title==='string'&&x.title.trim()?x.title.trim():'Название не подтверждено'+(x.appid?' (AppID '+x.appid+')':'');
    const ownership=x.ownership==='owned'?'уже есть':x.ownership==='unowned'?'не приобретено':'владение не подтверждено';
    return '<li data-v3-member="'+escapeHtml(String(x.appid??''))+'">'+escapeHtml([name,V3_CONTENT_TYPES[x.app_type],ownership].filter(Boolean).join(' · '))+'</li>';
  }).join('');
  return '<details class="v3-content-details"><summary>Состав предложения</summary><ul>'+rows+'</ul></details>';
}
function v3OfferScoreDetails(offer, sameFamily){
  const precise=n=>n.toLocaleString('ru-RU',{maximumFractionDigits:4});
  const entries=Object.entries(V3_MAXIMA);
  if(!entries.every(([key,max])=>typeof offer?.components?.[key]==='number'&&Number.isFinite(offer.components[key])&&offer.components[key]>=0&&offer.components[key]<=max))return '';
  const rows=entries.map(([key,max])=>'<li>'+escapeHtml(V3_FACTORS[key])+': <b>'+escapeHtml(precise(offer.components[key]))+'/'+max+'</b></li>').join('');
  const comparison=sameFamily&&typeof offer.route_comparison_score==='number'&&Number.isFinite(offer.route_comparison_score)?'<p>Балл сравнения вариантов одной игры: '+escapeHtml(precise(offer.route_comparison_score))+'</p>':'';
  const reasons=(offer.uncertainty||[]).filter(key=>Object.hasOwn(V3_SCORE_REASONS,key)).map(key=>'<li>'+escapeHtml(V3_SCORE_REASONS[key])+'</li>').join('');
  return '<details class="v3-offer-score-details"><summary>Из чего складывается балл</summary><ul>'+rows+'</ul>'+comparison+(reasons?'<ul>'+reasons+'</ul>':'')+'</details>';
}
function renderV3Offers(g){
  const v=g.purchase_v3;
  if(g.purchase_snapshot_stale){
    $('offers').innerHTML='<div class="offer" data-v3-primary="'+escapeHtml(v.offer_id)+'"><b>'+escapeHtml(v.title||g.title)+'</b><p>'+escapeHtml(gamePrice(g))+' · историческая цена, проверьте Steam.</p><button class="offer-link" type="button" data-open-web="'+escapeHtml(v3OfferLink(v.offer_id))+'" data-open-steam="">Проверить цену в Steam</button></div>';
    return;
  }
  const alternatives=new Map();
  for(const a of [...(v.purchase_alternatives||[]),...(v.content_alternatives||[])]){
    if(!a||a.offer_id===v.offer_id||!v3OfferLink(a.offer_id))continue;
    alternatives.set(a.offer_id,{...alternatives.get(a.offer_id),...a});
  }
  const rows=[...alternatives.values()].map(a=>{
    const published=publishedV3Offer(a.offer_id);
    const status=published?.price_status??a.price_status;
    const range=published?.price_range_kzt??a.alternative_price_range_kzt??a.price_range_kzt;
    const end=published?.end_utc??a.end_utc;
    const expired=end!=null&&Date.parse(end)<=Date.now();
    const price=v3PurchasePrice(published?.price_rub??a.price_rub,published?.price_range_rub??a.price_range_rub,range,status);
    const rank=published?.rank??a.rank;
    const score=published?.score??a.score;
    const ranked=Number.isInteger(rank)&&rank>0;
    const scored=typeof score==='number'&&Number.isFinite(score);
    const higher=ranked&&rank<v.rank;
    const details=[
      ranked?'Место в рейтинге: №'+rank:'',
      scored?'Итоговый балл: '+v3Number(score)+'/100':'',
      higher&&!expired?'Выше в рейтинге':'',
      V3_RELATIONS[a.relationship]||'',
      a.relationship==='alternative_contains_this_content'&&Array.isArray(a.alternative_only_appids)&&a.alternative_only_appids.length?'Дополнительное содержимое: '+a.alternative_only_appids.length+' (владение и соответствие вкусу не предполагаются)':'',
      a.comparison_status==='conditional'?'Условное сравнение состава; одинаковые права не предполагаются.':''
    ].filter(Boolean);
    const display=published||a;
    const sameFamily=(v.purchase_alternatives||[]).some(x=>x.offer_id===a.offer_id);
    const cost=expired?'Опубликованная скидка закончилась.':price+(status==='conditional_estimate'?'':' · '+v3PriceStatus(status));
    return '<div class="offer" data-v3-alternative="'+escapeHtml(a.offer_id)+'"><div class="offer-title">'+escapeHtml(published?.title||a.title||a.offer_id)+'</div><div class="offer-meta">'+escapeHtml(cost)+'</div>'+(!expired?v3PriceExplanation(status,price):'')+(details.length?'<div class="offer-meta">'+escapeHtml(details.join(' · '))+'</div>':'')+v3InventoryDetails(display)+v3OfferScoreDetails(display,sameFamily)+'<div class="offer-actions"><button class="offer-link" type="button" data-open-web="'+escapeHtml(v3OfferLink(a.offer_id))+'" data-open-steam="">Открыть вариант в Steam</button></div></div>';
  }).join('');
  const anchor=v3AnchorLabel(g);
  $('offers').innerHTML='<div class="offer" data-v3-primary="'+escapeHtml(v.offer_id)+'"><div class="offer-top"><div class="offer-title"><b>'+escapeHtml(v.title||g.title)+'</b> · Рекомендуемый вариант</div><div class="offer-price">'+escapeHtml(gamePrice(g))+'</div></div><div class="offer-meta">'+escapeHtml([v.price_status==='conditional_estimate'?'':v3PriceStatus(v.price_status),anchor].filter(Boolean).join(' · '))+'</div>'+v3PriceExplanation(v.price_status,gamePrice(g))+v3InventoryDetails(v)+v3OfferScoreDetails(v,true)+'<div class="offer-actions"><button class="offer-link" type="button" data-open-web="'+escapeHtml(v3OfferLink(v.offer_id))+'" data-open-steam="">Открыть предложение в Steam</button></div></div>'+(rows?'<div class="purchase-options" data-purchase-options="true"><button class="purchase-toggle" type="button" data-purchase-toggle="true" data-v3-other-options="true" data-collapsed-label="Другие варианты покупки" aria-expanded="false" aria-controls="v3OtherOffers">Другие варианты покупки</button><div class="purchase-more" data-purchase-more="true" id="v3OtherOffers" hidden>'+rows+'</div></div>':'');
}
function fmtDate(value){
  if(!value)return null;
  const d=new Date(value);if(Number.isNaN(d.getTime()))return null;
  return new Intl.DateTimeFormat('ru-RU',{day:'numeric',month:'long',hour:'2-digit',minute:'2-digit'}).format(d);
}
function deadlineText(value){
  if(!value)return 'Срок скидки неизвестен';
  const d=new Date(value);if(Number.isNaN(d.getTime()))return 'Срок скидки неизвестен';
  const ms=d-Date.now();
  if(ms<=0)return '⚠ Скидка закончилась';
  const hours=Math.ceil(ms/3600000);
  if(hours<=24)return `⚠ Заканчивается менее чем через ${hours} ч.`;
  const days=Math.ceil(ms/86400000);
  return `⏱ До ${fmtDate(value)} · осталось ${days} дн.`;
}
function purchaseUnavailable(){return !progressiveUi().purchaseRankingStatus(data).available}
function purchaseEmptyMessage(normal){
  const status=progressiveUi().purchaseRankingStatus(data);
  if(!status.available)return 'Рейтинг временно недоступен.';
  if(status.stale&&status.count===0)return 'В историческом снимке не осталось предложений с известным неистёкшим сроком скидки.';
  return normal;
}
function sourceLabel(){
  const status=progressiveUi().purchaseRankingStatus(data);
  const format=new Intl.DateTimeFormat('ru-RU',{day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'});
  const stamp=status.timestamp?format.format(new Date(status.timestamp)):'';
  if(status.stale){
    // Use the accepted view's commercial observation, not its later verification
    // or the clock that triggered historical display. Do not invent a missing date.
    const observed=Date.parse(data.purchase_v3_view?.commercial_observed_at_utc);
    const verified=Date.parse(data.purchase_v3_status?.verified_at_utc);
    const observedStamp=Number.isFinite(observed)&&Date.parse(status.timestamp)<=observed&&observed<=verified?format.format(observed):'';
    return (observedStamp?'Последнее обновление цен — '+observedStamp+'.':'Дата последнего обновления цен неизвестна.')+' Цены могли измениться. Рейтинг рассчитан по данным снимка.';
  }
  return status.available?(stamp?'Скидки: обновлено '+stamp:'Скидки: дата неизвестна'):'Рейтинг временно недоступен'+(stamp?' · коммерческие данные от '+stamp:'');
}
function urgencyFirstEnabled(){return !!state.settings?.urgency_first}
function progressiveUi(){return window.ProgressivePersonalizationUI}
function payloadItems(nowMs){return progressiveUi().selectCatalogItems(data,nowMs).filter(x=>x&&x.id)}
function syncActiveSaleItems(nowMs=Date.now()){
  items=progressiveUi().filterActiveSaleItems(payloadItems(nowMs),nowMs);
  byId=new Map(items.map(x=>[x.id,x]));
}
function automaticOrderGames(){return progressiveUi().sortItems(items,urgencyFirstEnabled())}
function rankingSignature(){return `urgency:${urgencyFirstEnabled()?1:0}|`+items.map(g=>`${g.id}:${g.ranking_stage??''}:${g.ranking_stage_rank??''}:${g.priority_rank??''}:${g.sale_expiry_urgency_rank??''}:${g.purchase_v3?.score??g.total_score??''}:${g.deterministic_purchase_score??''}`).join('|')}
function canonicalQueueIds(){
  const normal=[],manual=[];
  for(const g of automaticOrderGames()){
    const r=rec(g.id);
    if(r.manual_end_at)manual.push(g.id);else normal.push(g.id);
  }
  manual.sort((a,b)=>(Number(rec(a).manual_end_at)||0)-(Number(rec(b).manual_end_at)||0));
  return [...normal,...manual];
}
function buildQueue(nowMs=Date.now()){
  syncActiveSaleItems(nowMs);
  // An unavailable publication is not a new empty personal queue.
  if(!progressiveUi().purchaseRankingStatus(data,nowMs).available)return;
  const source=data.source_mailing_updated_at_utc||'unknown';
  const signature=rankingSignature();
  const activeIds=new Set(items.map(x=>x.id));
  for(const id of activeIds) rec(id);
  const oldIds=state.queue?.ids||[];
  const oldCursor=Math.max(0,Math.min(Number(state.queue?.cursor)||0,Math.max(0,oldIds.length-1)));
  const ids=canonicalQueueIds();
  const cursor=progressiveUi().cursorForVisibleIds(oldIds,oldCursor,ids);
  state.queue={source,signature,ids,cursor,version:QUEUE_VERSION};saveState();
}
function currentIndex(){return Math.max(0,Math.min(Number(state.queue.cursor)||0,Math.max(0,state.queue.ids.length-1)))}
function currentGame(){return byId.get(state.queue.ids[currentIndex()])}
function queueCount(){return state.queue.ids.filter(id=>byId.has(id)).length}
function queuePosition(id){const i=state.queue.ids.indexOf(id);return i>=0?i+1:null}
function counts(){
  let liked=0,final=0,wishlist=0,newCount=0,repeat=0,unseen=0;
  for(const g of items){const r=rec(g.id);if(r.status==='liked')liked++;if(r.status==='final')final++;if(g.wishlist)wishlist++;if(isNew(g.id))newCount++;if((r.seen||0)>0)repeat++;else unseen++}
  return {liked,final,wishlist,newCount,repeat,unseen};
}
function renderStats(){
  const c=counts();
  $('feedCount').textContent=`(${queueCount()})`;$('wishlistCount').textContent=c.wishlist?`(${c.wishlist})`:'';$('likedCount').textContent=c.liked?`(${c.liked})`:'';$('finalCount').textContent=c.final?`(${c.final})`:'';
  $('freshness').textContent=sourceLabel();
  renderStatisticsView();
  if(currentTab==='statistics')renderSelectionStatistics(c);
}
function renderTabs(){
  document.querySelectorAll('.tab').forEach(b=>b.classList.toggle('active',b.dataset.tab===currentTab));
  $('homeView')?.classList.toggle('hidden',currentTab!=='home');$('catalogView')?.classList.toggle('hidden',currentTab!=='catalog');$('giveawayView')?.classList.toggle('hidden',currentTab!=='giveaway');
  $('feedView').classList.toggle('hidden',currentTab!=='feed');$('wishlistView').classList.toggle('hidden',currentTab!=='wishlist');$('likedView').classList.toggle('hidden',currentTab!=='liked');$('finalView').classList.toggle('hidden',currentTab!=='final');$('statisticsView').classList.toggle('hidden',currentTab!=='statistics');
  $('statisticsBtn').classList.toggle('active',currentTab==='statistics');$('statisticsBtn').setAttribute('aria-pressed',String(currentTab==='statistics'));
}
function deferredCount(){return Object.values(state.games).filter(r=>r?.manual_end_at).length}
function renderQueueControls(g,pos){
  // Presentation controls reuse the existing navigation and seen-state semantics.
  $('cardNavigation')?.classList?.toggle('hidden',!g);
  const prev=$('prevGameBtn'),next=$('nextGameBtn');
  if(prev)prev.disabled=!g||pos<=0;
  if(next)next.disabled=!g||pos>=state.queue.ids.length-1;
  $('startBtn').classList.toggle('hidden',!g||pos===0);
  $('lastBtn').classList.toggle('hidden',!g||pos===state.queue.ids.length-1);
  const count=deferredCount();
  $('resetDeferredBtn').classList.toggle('hidden',count===0);
  $('resetDeferredBtn').textContent='Сбросить все отложенные игры'+(count?' ('+count+')':'');
  const deferred=!!(g&&rec(g.id).manual_end_at);
  $('endBtn').classList.toggle('hidden',deferred);
  $('restoreDeferredBtn').classList.toggle('hidden',!deferred);
  $('deferredInfo').classList.toggle('hidden',!deferred);
  $('deferredControls').classList.toggle('hidden',!count&&!deferred);
}
function renderQueueMode(){
  const btn=$('urgencyBtn');if(!btn)return;
  const on=urgencyFirstEnabled();
  btn.textContent=on?'✓ Срочные':'⏱ Срочные';
  btn.setAttribute('aria-pressed',String(on));
  btn.title=on?'Срочные игры сейчас подняты вверх. Нажми, чтобы вернуться к порядку по баллам.':'Нажми, чтобы поднять игры, скидка на которые заканчивается сегодня или завтра.';
}
function shotUrls(g){const arr=(g.screenshots||[]).filter(Boolean);if(!arr.length&&g.header_image)arr.push(g.header_image);return arr}
function preloadNearby(){
  const i=currentIndex();state.queue.ids.slice(i,Math.min(state.queue.ids.length,i+3)).forEach(id=>{const g=byId.get(id);if(!g)return;shotUrls(g).forEach(u=>{const im=new Image();im.decoding='async';im.src=u})});
}
function setShot(g,index){
  const urls=shotUrls(g);currentShot=urls.length?((index%urls.length)+urls.length)%urls.length:0;
  const url=urls[currentShot];
  if(url){$('shot').src=url;$('shot').alt=`${g.title}: скриншот ${currentShot+1}`;$('galleryBg').style.backgroundImage=`url("${url.replaceAll('"','')}")`}
  else{$('shot').removeAttribute('src');$('shot').alt='Скриншоты пока недоступны';$('galleryBg').style.backgroundImage='none'}
  $('galleryCount').textContent=urls.length?`${currentShot+1} / ${urls.length}`:'нет скриншотов';
  $('dots').innerHTML=urls.map((_,i)=>`<span class="dot ${i===currentShot?'on':''}"></span>`).join('');
}
function textList(el,values,empty){
  const arr=(values||[]).filter(Boolean);el.innerHTML=arr.length?arr.map(x=>`<div>${escapeHtml(x)}</div>`).join('<br>'):`<span class="muted">${escapeHtml(empty)}</span>`;
}
function escapeHtml(s){return String(s??'').replace(/[&<>'"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;',"'":'&#39;','"':'&quot;'}[c]))}
function statisticsValue(value){
  if(value===null||value===undefined||value==='')return '—';
  if(typeof value==='boolean')return value?'Да':'Нет';
  const number=Number(value);
  return Number.isFinite(number)?number.toLocaleString('ru-RU'):String(value);
}
function stageIndicatorsHtml(g){
  if(g.purchase_snapshot_stale)return '';
  return progressiveUi().stageIndicators(g).map(ind=>{
    const stateClass=ind.lit===true?`lit ${escapeHtml(ind.tone)}`:'unlit';
    return `<span class="stage-indicator ${stateClass}" title="${escapeHtml(ind.title)}" aria-label="${escapeHtml(ind.title)}">${escapeHtml(ind.symbol)}</span>`;
  }).join('');
}
function dossierProgressHtml(section){
  const percent=value=>value.toLocaleString('ru-RU',{minimumFractionDigits:1,maximumFractionDigits:1})+'%';
  const legend=section.legendRows??section.rows;
  const rows=legend.map(row=>`<div class="dossier-progress-row" data-stat-field="${escapeHtml(row.key)}"><span class="dossier-progress-dot dossier-tone-${escapeHtml(row.key)}" aria-hidden="true"></span><span>${escapeHtml(row.label)}</span><b>${escapeHtml(statisticsValue(row.value))}</b></div>`).join('');
  const segments=legend.filter(row=>row.percent>0).map(row=>`<span class="dossier-tone-${escapeHtml(row.key)}" style="width:${row.percent}%"></span>`).join('');
  const totals=section.totals.length?section.totals:[{label:'Фактически готово',value:null,percent:null},{label:'Осталось исследовать',value:null,percent:null}];
  return `<section class="statistics-stage statistics-stage-${escapeHtml(section.key)} dossier-progress"><h3>${escapeHtml(section.title)}</h3><div class="dossier-progress-total"><span>${escapeHtml(section.scopeLabel)}</span><b>${escapeHtml(statisticsValue(section.denominator))}</b></div><div class="dossier-progress-bar" aria-hidden="true">${segments}</div><div class="dossier-progress-rows">${rows}</div><div class="dossier-progress-summary">${totals.map(t=>`<div${section.deepLiteProgress?` data-stat-field="${escapeHtml(t.key)}"`:''}><span>${escapeHtml(t.label)}</span><b>${escapeHtml(statisticsValue(t.value))}</b><small>${t.percent===null?'—':escapeHtml(percent(t.percent))}</small></div>`).join('')}</div>${section.deepLiteProgress&&section.detailRows.length?`<div class="deep-lite-progress-details">${section.detailRows.map(row=>`<div class="deep-lite-progress-detail" data-stat-field="${escapeHtml(row.key)}"><span>${escapeHtml(row.label)}</span><b>${escapeHtml(statisticsValue(row.value))}</b></div>`).join('')}</div>`:''}${section.showLastWrite===false?'':`<div class="statistics-last-write">Последняя запись: <b>${escapeHtml(progressiveUi().formatLastWriteAt(section.lastWriteAtUtc))}</b></div>`}${section.note?`<p class="statistics-note">${escapeHtml(section.note)}</p>`:''}</section>`;
}
function renderStatisticsView(){
  const root=$('stageStatistics');if(!root)return;
  // Prefer one coherent GitHub-owned current status for all stage/history
  // statistics. Never mix old top-100 visual history with full-scope counts.
  const visualStatus=data.processing_status||{};
  const status=progressiveUi().selectStatisticsStatus(
    visualStatus,siteStatus,data.deep_two_stage_site_contract,
    (data.items||[]).some(game=>['deep_lite','deep_lite_pending','deep_lite_last_accepted'].includes(game.analysis_semantic_source))
  );
  const sections=progressiveUi().statisticsSections(status);
  root.innerHTML=sections.map(section=>(section.dossierProgress||section.deepLiteProgress)?dossierProgressHtml(section):`<section class="statistics-stage statistics-stage-${escapeHtml(section.key)}"><div class="statistics-stage-head"><h3>${escapeHtml(section.title)}</h3><div class="statistics-scope"><span>${escapeHtml(section.scopeLabel)}</span><b>${escapeHtml(statisticsValue(section.denominator))}</b></div></div>${section.showLastWrite===false?'':`<div class="statistics-last-write">Последняя запись: <b>${escapeHtml(progressiveUi().formatLastWriteAt(section.lastWriteAtUtc))}</b></div>`}<div class="statistics-metrics">${section.rows.map(row=>`<div class="statistics-metric" data-stat-field="${escapeHtml(row.key)}"><span>${escapeHtml(row.label)}</span><b>${escapeHtml(statisticsValue(row.value))}</b></div>`).join('')}</div>${section.lastSuccessAtUtc===undefined?'':`<div class="statistics-last-write">Последний успешный результат: <b>${escapeHtml(progressiveUi().formatLastWriteAt(section.lastSuccessAtUtc))}</b></div>`}${section.note?`<p class="statistics-note">${escapeHtml(section.note)}</p>`:''}</section>`).join('');
}
function renderRisk(g){
  const status=g.risk_status;
  const el=$('riskStatus');
  if(status&&status.label){
    const allowed=status.code==='serious_risk'?'serious':(status.code==='descriptive_risk'?'descriptive':'none');
    el.textContent=status.label;
    el.className=`risk-status ${allowed}`;
  }else{
    el.textContent='';
    el.className='risk-status hidden';
  }
  textList($('risks'),g.risks,'');
  textList($('cautions'),(g.cautions||[]).map(x=>`Нюанс: ${x}`),'');
}
function renderPackageDeal(g){
  const p=g.better_purchase_option;
  if(!p||p.package_price_rub==null)return '';
  const count=Number(p.covered_visible_game_count)||0;
  const perGame=p.package_price_per_visible_game_rub!=null?Number(p.package_price_per_visible_game_rub):(count?Number(p.package_price_rub)/count:null);
  const standalone=p.standalone_total_rub;
  const savings=p.savings_rub;
  const savingsPct=p.savings_percent_vs_standalone;
  const titles=(p.covered_visible_titles||[]).filter(Boolean).map(escapeHtml).join(', ');
  const drivesRank=g.score_breakdown?.purchase_route==='fixed_package'||g.progressive_purchase_breakdown?.purchase_route==='fixed_package';
  const rankNote=drivesRank?'Этот набор сейчас определяет балл выгодности покупки и поднимает игру в рейтинге.':'Набор выгоднее покупки этих игр по отдельности, но текущий балл покупки выше или равен у одиночного варианта.';
  const economics=[
    standalone!=null?`по отдельности ${fmtRub(standalone)}`:null,
    savings!=null?`экономия ${fmtRub(savings)}`:null,
    savingsPct!=null?`${Number(savingsPct).toLocaleString('ru-RU',{maximumFractionDigits:1})}% дешевле`:null,
  ].filter(Boolean).join(' · ');
  return `<div class="offer" data-package-highlight="true" style="border-width:2px"><div class="offer-top"><div class="offer-title"><b>🎁 Выгодный набор Steam</b><br>${escapeHtml(p.package_title||'Набор Steam')}</div><div class="offer-price">${fmtRub(p.package_price_rub)}</div></div><div class="offer-meta"><b>${count} игр${perGame!=null?` · ≈ ${fmtRub(perGame)} за игру`:''}</b></div>${economics?`<div class="offer-meta">${economics}</div>`:''}${titles?`<div class="offer-meta">В наборе из текущего списка: ${titles}</div>`:''}<div class="offer-meta"><b>${escapeHtml(rankNote)}</b></div><div class="offer-actions"><button class="offer-link" type="button" data-open-web="${escapeHtml(p.web_url||'')}" data-open-steam="">Открыть набор в Steam</button></div></div>`;
}
function renderOffers(g){
  if(g.purchase_v3){renderV3Offers(g);return}
  const packageHtml=renderPackageDeal(g);
  const offers=(g.offers||[]).filter(o=>o.current_price_rub!=null&&o.offer_kind!=='fixed_multi_game_package');
  const regularHtml=offers.map((o,i)=>{
    const hist=o.previously_free?'ранее бесплатно':(o.historical_minimum_rub!=null?`ист. минимум ${fmtRub(o.historical_minimum_rub)}`:'история не подтверждена');
    const old=`<span style="text-decoration:line-through">${fmtRub(o.original_price_rub)}</span>`;
    return `<div class="offer"><div class="offer-top"><div class="offer-title">${escapeHtml(o.title||g.title)}${i===0?' · основной':''}</div><div class="offer-price">${fmtRub(o.current_price_rub)}</div></div><div class="offer-meta">${old} · −${o.discount_percent}% · ${hist}</div><div class="offer-actions"><button class="offer-link" type="button" data-open-web="${escapeHtml(o.web_url||'')}" data-open-steam="${escapeHtml(o.steam_url||'')}">Открыть вариант в Steam</button></div></div>`;
  }).join('');
  $('offers').innerHTML=packageHtml+regularHtml||'<div class="muted small">Дополнительных вариантов сейчас нет.</div>';
}
function scoreComponentHtml(row){
  const points=Number(row?.points)||0;
  const sign=points>0?'+':'';
  const label=escapeHtml(row?.label||(row?.id==='savings'?'Экономия по акции':'Критерий'));
  const detail=row?.value?` · ${escapeHtml(row.value)}`:'';
  if(row?.id==='wishlist'){
    const status=points>0?'есть':'нет';
    return `<span class="score-chip"><span>${label}</span><b>${sign}${points.toLocaleString('ru-RU',{maximumFractionDigits:1})} · ${status}</b></span>`;
  }
  const max=row?.max_points!=null?`/${Number(row.max_points).toLocaleString('ru-RU',{maximumFractionDigits:1})}`:'';
  return `<span class="score-chip"><span>${label}${detail}</span><b>${sign}${points.toLocaleString('ru-RU',{maximumFractionDigits:1})}${max}</b></span>`;
}
function scoreGroupHtml(label,points,max,components){
  return `<div class="score-group"><div class="score-group-head"><span>${escapeHtml(label)}</span><b>${Number(points).toLocaleString('ru-RU',{maximumFractionDigits:1})}/${Number(max).toLocaleString('ru-RU',{maximumFractionDigits:0})}</b></div><div class="score-components">${(components||[]).map(scoreComponentHtml).join('')}</div></div>`;
}
function renderPriority(g){
  if(g.purchase_v3){
    const v=g.purchase_v3,local=queuePosition(g.id);
    $('prioritySection').classList.remove('hidden');
    const components=Object.entries(V3_MAXIMA).filter(([id,max])=>typeof v.components?.[id]==='number'&&Number.isFinite(v.components[id])&&v.components[id]>=0&&v.components[id]<=max).map(([id,max])=>({id,label:V3_FACTORS[id],points:v.components[id],max}));
    const strongest=components.filter(c=>c.points>0).sort((a,b)=>b.points-a.points).slice(0,2);
    const explanation=strongest.length?'Наибольший вклад: '+strongest.map(c=>c.label.toLocaleLowerCase('ru-RU')).join(', ')+'.':components.length?'Опубликованные факторы доступны в детализации.':'Детализация факторов не опубликована.';
    const limits=[];
    if(g.purchase_snapshot_stale)limits.push('Исторический рейтинг: цена и личная оценка не подтверждены на сегодня.');
    if(v.anchor_publication_provenance?.refresh_pending||v.provisional_personal_evidence?.length)limits.push('Обновление личной оценки ожидается.');
    if(v.uncertainty?.includes('ownership_incomplete'))limits.push('Владение содержимым не подтверждено полностью.');
    if(v.history_quality==='unverified')limits.push('История цены не подтверждена.');
    if(v.price_status==='conditional_estimate')limits.push('Окончательная цена зависит от корзины Steam.');
    $('priorityWhy').innerHTML='<div class="v3-rating-summary"><div><span>Место в рейтинге</span><strong>№'+escapeHtml(String(v.rank))+'</strong></div><div><span>Итоговый балл</span><strong>'+escapeHtml(v3Score(g))+'</strong></div></div>'+(local&&local!==v.rank?'<p class="v3-feed-position">Место в текущей ленте: №'+escapeHtml(String(local))+' (с учётом настроек и перемещений).</p>':'')+'<p class="v3-rating-note">'+escapeHtml(explanation)+'</p>'+(limits.length?'<ul class="v3-rating-limits">'+limits.map(x=>'<li>'+escapeHtml(x)+'</li>').join('')+'</ul>':'');
    $('priorityFactors').innerHTML=components.length?'<button class="priority-factor v3-factor-toggle" type="button" data-score-toggle aria-expanded="false" aria-controls="v3ScoreDetails" title="Показать детализацию итогового балла">Из чего складывается балл <span aria-hidden="true">⌄</span></button><div class="score-details hidden v3-score-details" id="v3ScoreDetails" data-score-details>'+components.map(c=>'<div class="v3-factor"><div><span>'+escapeHtml(c.label)+'</span><b>'+escapeHtml(v3Number(c.points))+'/'+c.max+'</b></div><progress max="'+c.max+'" value="'+c.points+'" aria-label="'+escapeHtml(c.label)+'"></progress></div>').join('')+'</div>':'';
    return;
  }
  if(window.DeepTwoStageUI?.active(g)){
    $('prioritySection').classList.remove('hidden');
    const local=queuePosition(g.id);
    $('priorityWhy').textContent=local?'Место в текущей ленте: №'+local+'.':'Позиция в текущей ленте пока не определена.';
    $('priorityFactors').innerHTML='<div class="priority-factor"><span>Текущий этап</span><b>'+
      escapeHtml(g.stage2_status==='calibrated'?'Откалиброванная оценка':'Ожидает сравнительной калибровки')+
      '</b></div><div class="priority-factor"><span>Личная / итоговая оценка</span><b>'+
      escapeHtml(window.DeepTwoStageUI.compactScore(g))+'</b></div>';
    return;
  }
  const factors=Array.isArray(g.priority_factors)?g.priority_factors:[];
  const score=g.score_breakdown||null;
  const section=$('prioritySection');
  section.classList.toggle('hidden',!factors.length&&!score);
  if(!factors.length&&!score){$('priorityWhy').textContent='';$('priorityFactors').innerHTML='';return}
  const urgencyMode=urgencyFirstEnabled();
  const vs=g.priority_vs_next||null;
  const rank=Number(g.priority_rank)||null;
  const localRank=queuePosition(g.id);
  const parts=[];
  if(localRank)parts.push(`Позиция в ленте: №${localRank}.`);
  if(rec(g.id).manual_end_at){
    parts.push('Игра отложена и находится в конце ленты.');
  }else if(urgencyMode){
    parts.push('Режим: срочность учитывается только внутри текущего этапа разбора.');
    if(rank&&rank!==localRank)parts.push(`В обычной Deep-first ленте эта игра №${rank}.`);
  }else{
    parts.push('Режим: сначала этап разбора, внутри этапа — итоговый показатель.');
    if(vs&&vs.next_game_title&&vs.explanation)parts.push(`Следующая в обычной ленте — «${vs.next_game_title}». ${vs.explanation}`);
  }
  $('priorityWhy').textContent=parts.join(' ');

  const deciding=!urgencyMode&&vs&&vs.deciding_factor_id;
  const urgencyCode=g.sale_expiry_urgency||'later_or_unknown';
  const urgencyValue={today:'заканчивается сегодня',tomorrow:'заканчивается завтра',later_or_unknown:'обычная срочность'}[urgencyCode]||urgencyCode;
  let html='';
  {
    const urgencyNote=urgencyMode?'влияет только внутри этапа':'не влияет на обычную ленту';
    html+=`<div class="priority-factor"><span>Срочность скидки</span><b>${escapeHtml(urgencyValue)} · ${urgencyNote}</b></div>`;
  }
  if(score){
  html+=`<button class="priority-factor score-total ${!urgencyMode&&deciding==='stage_score_desc'?'deciding':''}" type="button" data-score-toggle aria-expanded="false" title="Показать детализацию итогового балла"><span>Итоговый балл</span><b>${Number(score.total_score).toLocaleString('ru-RU',{maximumFractionDigits:1})}/${Number(score.total_max).toLocaleString('ru-RU',{maximumFractionDigits:0})}</b></button>`;
  let details='';
  if(score.precision?.label)details+=`<div class="muted small score-precision">Точность вкусовой части: ${escapeHtml(score.precision.label)}${score.precision.is_coarse_legacy?' — детализируем по мере обновления старых оценок.':''}</div>`;
  if(score.purchase_route_label)details+=`<div class="muted small">Покупка для рейтинга: <b>${escapeHtml(score.purchase_route_label)}</b>${score.purchase_route==='fixed_package'&&score.package_score_delta_vs_standalone>0?` · +${Number(score.package_score_delta_vs_standalone).toLocaleString('ru-RU',{maximumFractionDigits:1})} балла против покупки игры отдельно`:''}</div>`;
  details+=`<div class="score-groups">${scoreGroupHtml(score.personal_label||'Насколько подходит тебе',score.personal_score,score.personal_max,score.personal_components)}${scoreGroupHtml(score.purchase_label||'Выгодность покупки',score.purchase_score,score.purchase_max,score.purchase_components)}</div>`;
  html+=`<div class="score-details hidden" data-score-details>${details}</div>`;
}else{
    html+=factors.filter(f=>!['sale_expiry_urgency_asc','stage_score_desc'].includes(f.id)).map(f=>`<div class="priority-factor ${f.id===deciding?'deciding':''}"><span>${escapeHtml(f.label||f.id||'Фактор')}</span><b>${escapeHtml(f.value??'—')}</b></div>`).join('');
  }
  $('priorityFactors').innerHTML=html;
}
function renderFeed(){
  const g=currentGame();const pos=currentIndex();
  $('emptyFeed').classList.toggle('hidden',!!g);card.classList.toggle('hidden',!g);$('position').textContent=g?`Позиция в ленте: ${pos+1} из ${queueCount()}`:'';$('seenInfo').textContent=g?(rec(g.id).seen?`Показана раньше: ${rec(g.id).seen}×`:'Первый показ'):'';renderQueueControls(g,pos);
  if(!g){$('emptyFeed').textContent=purchaseEmptyMessage('Активных игр в этой очереди сейчас нет.');$('prioritySection').classList.add('hidden');return}
  currentShot=0;setShot(g,0);preloadNearby();
  const poster=$('detailPoster');if(poster&&document.querySelector?.('#detailPoster')){const art=posterArt(g);poster.classList.toggle('hidden',!art.src);poster.alt=art.src?'Обложка: '+g.title:'';poster.dataset.fallback=art.fallback; if(art.src)poster.src=art.src;else poster.removeAttribute('src');}
  const r=rec(g.id);$('newBadge').classList.toggle('hidden',!isNew(g.id));$('repeatBadge').classList.toggle('hidden',!(r.seen>0));$('repeatBadge').textContent=r.seen?`🔁 Показ №${r.seen+1}`:'';
  const p=g.better_purchase_option;const packageBadge=p&&p.package_price_rub!=null?` · 🎁 ${Number(p.covered_visible_game_count)||0} игр за ${fmtRub(p.package_price_rub)}`:'';
  const twoStage=!g.purchase_v3&&window.DeepTwoStageUI?.active(g)===true;
  const personalized=!twoStage&&g.analysis_state==='analyzed_fit';
  $('stageIndicators').innerHTML=stageIndicatorsHtml(g);
  $('title').textContent=gameTitle(g);$('decision').classList.toggle('hidden',!!g.purchase_v3||(!personalized&&!twoStage));
  $('decision').textContent=g.purchase_v3?'':twoStage?window.DeepTwoStageUI.compactScore(g):(personalized?`${g.decision||''}${packageBadge}`:'');$('price').textContent=gamePrice(g);$('oldPrice').textContent=g.purchase_v3?(g.savings_evidence?.offer_id===g.purchase_v3.offer_id&&g.savings_evidence.status==='verified_fixed'?fmtRub(g.original_price_rub):'—'):fmtRub(g.original_price_rub);$('discount').textContent=gameDiscount(g);
  const scoreBadge=$('personalScore'),score=g.score_breakdown;
  if(scoreBadge){
    const show=!g.purchase_v3&&personalized&&score?.personal_score!=null&&score?.personal_max!=null&&Number.isFinite(Number(score.personal_score))&&Number.isFinite(Number(score.personal_max))&&Number(score.personal_max)>0;
    scoreBadge.classList.toggle('hidden',!show&&!g.purchase_v3);
    scoreBadge.title=(show||g.purchase_v3)&&g.deep_lite_publication?'Предыдущий профиль: '+g.deep_lite_publication.profile_semantic_sha256+' · принято '+g.deep_lite_publication.accepted_at_utc:'';
    scoreBadge.textContent=g.purchase_snapshot_stale?'Личная оценка на дату снимка':g.purchase_v3?progressiveUi().personalScoreLabel(g):show?(g.deep_lite_publication?'Прежний личный балл (ожидает обновления): ':'Личный балл: ')+Number(score.personal_score).toLocaleString('ru-RU',{maximumFractionDigits:1})+'/'+Number(score.personal_max).toLocaleString('ru-RU',{maximumFractionDigits:0}):'';
  }
  $('histPrice').textContent=g.purchase_v3?(V3_HISTORY[g.purchase_v3.history_quality]||'История не подтверждена'):g.previously_free?'Ранее была бесплатной':`Ист. минимум: ${g.historical_minimum_rub==null?'нет данных':fmtRub(g.historical_minimum_rub)}`;
  $('deadline').textContent=(g.purchase_snapshot_stale?'По снимку: ':'')+deadlineText(g.sale_end_utc);$('summary').textContent=g.summary||'Краткое описание пока недоступно.';
  const gp=(g.gameplay_points||[]).filter(Boolean);$('gameplaySection').classList.toggle('hidden',!gp.length);$('gameplay').innerHTML=gp.map(x=>`<li>${escapeHtml(x)}</li>`).join('');
  $('deepTwoStageDetail').classList.toggle('hidden',!twoStage);
  $('deepTwoStageDetail').innerHTML=twoStage?window.DeepTwoStageUI.detailHtml(g):'';
  $('personalizationSection').classList.toggle('hidden',!personalized);
  if(personalized){
    textList($('whyFit'),g.why_fit,'Персональная причина пока не подготовлена.');
    renderRisk(g);
    if(['deep_lite','deep_lite_last_accepted'].includes(g.analysis_semantic_source)&&g.deep_lite&&g.deep_lite.fit_status==='fit'){
      // Exact accepted one-pass analysis: four qualitative blocks only,
      // fully escaped by textList; no source ledger or factor-grid display.
      const lite=g.deep_lite;
      textList($('whyFit'),(lite.positives||[]).map(x=>'Плюс: '+x),'');
      textList($('risks'),(lite.negatives||[]).map(x=>'Минус: '+x),'');
      textList($('cautions'),[
        ...(lite.nuances||[]).map(x=>'Особенность: '+x),
        (g.purchase_v3?'Место в сравнении личного вкуса: ':'Почему на этом месте: ')+String(lite.placement_reason||''),
      ],'');
    }
    if(!g.purchase_v3)renderPriority(g);
  }
  else if(twoStage){renderPriority(g);$('riskStatus').classList.add('hidden');$('whyFit').textContent='';$('risks').textContent='';$('cautions').textContent=''}
  else{$('prioritySection').classList.add('hidden');$('riskStatus').classList.add('hidden');$('whyFit').textContent='';$('risks').textContent='';$('cautions').textContent=''}
  if(g.purchase_v3)renderPriority(g);
  $('fit').classList.toggle('hidden',!personalized);
  $('fit').textContent=personalized?`${g.purchase_snapshot_stale?'По прошлому снимку. ':''}Соответствие вкусу: ${g.fit==='strong'?'сильное':'умеренное'}`:'';
  $('wishlist').classList.toggle('hidden',!g.wishlist);renderOffers(g);
  $('likeBtn').textContent=r.status==='liked'?'♡ Уже интересно':'♡ Интересно';
  $('finalBtn').textContent=r.status==='final'?'🏆 Уже в финале':'🏆 В финал';
}
function listPositionText(g){
  const q=queuePosition(g.id),p=Number(g.priority_rank)||null;
  if(g.purchase_v3&&p)return q&&q!==p?'№'+q+' в ленте · место в рейтинге №'+p:'Место в рейтинге №'+p;
  if(q&&p&&q!==p)return `№${q} в ленте · каноническая позиция №${p}`;
  if(q)return `№${q} в ленте`;
  if(p)return `каноническая позиция №${p}`;
  return 'Позиция неизвестна';
}
function miniCard(g,status,catalogMode='canonical',canonicalPosition=null){
  const art=posterArt(g);const img=art.src;
  const place=status==='wishlist'?`★ В желаемом · ${listPositionText(g)} · `:'';
  const score=g.purchase_v3?' · Итоговый балл: '+escapeHtml(v3Score(g)):window.DeepTwoStageUI?.active(g)?' · '+escapeHtml(window.DeepTwoStageUI.compactScore(g)):(g.total_score!=null?` · ${Number(g.total_score).toLocaleString('ru-RU',{maximumFractionDigits:1})}/100`:'');
  const metric=status==='catalog'?progressiveUi().catalogMetricLabel(g,catalogMode):'';
  const p=g.better_purchase_option;const packageText=!g.purchase_v3&&p&&p.package_price_rub!=null?` · 🎁 ${Number(p.covered_visible_game_count)||0} игр за ${fmtRub(p.package_price_rub)}`:'';
  const poster=`<img src="${escapeHtml(img)}" data-fallback="${escapeHtml(art.fallback)}" alt="" loading="lazy" decoding="async">`;
  const rankedPoster=status==='catalog'?`<div class="catalog-poster">${poster}<span class="catalog-position" aria-label="${g.purchase_v3?'Место в рейтинге':'Место в канонической сортировке'}: ${canonicalPosition??'неизвестно'}" title="${g.purchase_v3?'Место в рейтинге':'Место в канонической сортировке'}">${canonicalPosition==null?'—':'№'+canonicalPosition}</span></div>`:poster;
  return `<div class="list-card">${rankedPoster}<div><div class="list-card-head"><div class="list-title">${escapeHtml(gameTitle(g))}</div><div class="stage-indicators stage-indicators-mini" aria-label="Этапы персонального разбора">${stageIndicatorsHtml(g)}</div></div><div class="list-meta">${place}${escapeHtml(gamePrice(g))} · ${escapeHtml(gameDiscount(g))}${score}${g.deep_lite_publication?(g.purchase_v3?' · Прежний личный разбор':' · Прежняя оценка, ожидает обновления'):''}${v3AnchorLabel(g)?' · '+escapeHtml(v3AnchorLabel(g)):''}${packageText} · ${escapeHtml(deadlineText(g.sale_end_utc))}</div>${metric?`<div class="catalog-sort-metric">${escapeHtml(metric)}</div>`:''}<div class="list-actions">${status==='liked'?`<button class="small-btn" data-to-final="${escapeHtml(g.id)}" type="button">🏆 В финал</button>`:''}<button class="small-btn" data-focus="${escapeHtml(g.id)}" type="button">Показать в ленте</button></div></div></div>`;
}
function renderLists(){
  const wishlist=items.filter(g=>g.wishlist),liked=items.filter(g=>rec(g.id).status==='liked'),finals=items.filter(g=>rec(g.id).status==='final');
  $('wishlistList').innerHTML=wishlist.length?wishlist.map(g=>miniCard(g,'wishlist')).join(''):'<div class="empty">'+purchaseEmptyMessage('В текущем списке нет игр из вишлиста.')+'</div>';
  $('likedList').innerHTML=liked.length?liked.map(g=>miniCard(g,'liked')).join(''):'<div class="empty">'+purchaseEmptyMessage('Пока пусто.')+'</div>';
  $('finalList').innerHTML=finals.length?finals.map(g=>miniCard(g,'final')).join(''):'<div class="empty">'+purchaseEmptyMessage('Пока пусто.')+'</div>';
}
// The landing page and catalogue are alternative views of the existing published queue.
function heroArt(g){return g?.header_image||shotUrls(g||{})[0]||''}
function posterArt(g){
  const fallback=heroArt(g);
  const match=[g?.header_image,...shotUrls(g||{})].map(s=>String(s||'').match(/^https:\/\/[^/]*steamstatic\.com\/.*?\/apps\/(\d+)\//i)).find(Boolean);
  return {src:match?'https://cdn.cloudflare.steamstatic.com/steam/apps/'+match[1]+'/library_600x900.jpg':fallback,fallback};
}
function artHtml(g,vertical=false){
  const art=vertical?posterArt(g):{src:heroArt(g),fallback:shotUrls(g)[0]||''};
  return art.src?'<img class="catalog-art" src="'+escapeHtml(art.src)+'" data-fallback="'+escapeHtml(art.fallback)+'" alt="'+escapeHtml(g.title)+'" loading="lazy" decoding="async">':'<span class="art-unavailable">Изображение недоступно</span>';
}
function displayScore(g){
  if(g.purchase_v3)return 'Итоговый балл: '+v3Score(g);
  const s=g.score_breakdown;
  if(window.DeepTwoStageUI?.active(g))return window.DeepTwoStageUI.compactScore(g);
  if(g.analysis_state==='analyzed_fit'&&s?.personal_score!=null&&s?.personal_max!=null&&Number.isFinite(Number(s.personal_score))&&Number(s.personal_max)>0)return Number(s.personal_score).toLocaleString('ru-RU',{maximumFractionDigits:1})+'/'+Number(s.personal_max).toLocaleString('ru-RU',{maximumFractionDigits:0})+(g.deep_lite_publication?' · прежняя':'');
  return g.total_score!=null&&Number.isFinite(Number(g.total_score))?Number(g.total_score).toLocaleString('ru-RU',{maximumFractionDigits:1})+'/100':'';
}
function homeTile(g){
  const score=displayScore(g);
  return '<button class="home-tile" type="button" data-focus="'+escapeHtml(g.id)+'"><span class="poster-wrap">'+artHtml(g,true)+'</span><span class="home-tile-title">'+escapeHtml(gameTitle(g))+'</span><span class="home-tile-meta"><b>'+escapeHtml(gamePrice(g))+'</b><span class="deal-green">'+escapeHtml(gameDiscount(g))+'</span></span>'+(score?'<span class="home-tile-score" title="Опубликованная оценка">'+escapeHtml(score)+'</span>':'')+'</button>';
}
function renderHome(){
  const root=$('homeContent');if(!root)return;
  const ordered=state.queue.ids.map(id=>byId.get(id)).filter(Boolean);
  const hero=ordered[0];
  if(!hero){root.innerHTML='<div class="empty">'+purchaseEmptyMessage('Активных игр сейчас нет.')+'</div>';return}
  const c=counts(),total=items.length;
  const resume=currentGame();
  const shelf=(name,rows,tab)=>rows.length?'<section class="home-shelf"><div class="home-shelf-heading"><h2>'+name+'</h2><button class="text-link" type="button" data-ui-tab="'+tab+'">Все ›</button></div><div class="home-rail">'+rows.slice(0,8).map(homeTile).join('')+'</div></section>':'';
  const score=displayScore(hero);
  root.innerHTML='<section class="home-hero"><button class="home-hero-art" type="button" data-focus="'+escapeHtml(hero.id)+'" aria-label="Подробнее: '+escapeHtml(hero.title)+'">'+artHtml(hero)+'</button><div class="home-hero-copy"><span class="home-eyebrow">ПЕРВАЯ ИГРА В ЛЕНТЕ</span><h2>'+escapeHtml(gameTitle(hero))+'</h2><div class="home-hero-meta">'+(score?'<strong class="deal-green">'+escapeHtml(score)+'</strong>':'')+'<span>'+escapeHtml(gamePrice(hero))+' · '+escapeHtml(gameDiscount(hero))+'</span></div><p>'+escapeHtml(hero.summary||'')+'</p><button class="btn primary" type="button" data-focus="'+escapeHtml(hero.id)+'">Подробнее · '+escapeHtml(gamePrice(hero))+'</button></div></section>'+
  '<section class="resume-row"><div><h2>Продолжить подбор</h2><p class="muted small">Просмотрено '+c.repeat+' из '+total+(resume?' · '+escapeHtml(resume.title):'')+'</p><div class="view-progress" aria-label="Просмотрено '+c.repeat+' из '+total+'"><span style="width:'+Math.min(100,total?c.repeat/total*100:0)+'%"></span></div></div><button class="small-btn" type="button" data-ui-tab="feed">Продолжить →</button></section>'+
  shelf('Лучшее для тебя',ordered.slice(0,8),'catalog')+
  shelf('Вишлист',ordered.filter(g=>g.wishlist),'wishlist')+
  shelf('Интересно',ordered.filter(g=>rec(g.id).status==='liked'),'liked')+
  shelf('В финале',ordered.filter(g=>rec(g.id).status==='final'),'final')+
  '<button class="btn catalog-all" type="button" data-ui-tab="catalog">Все скидки · '+ordered.length+'</button>';
}
function renderCatalog(){
  const ui=progressiveUi();
  const canonical=state.queue.ids.map(id=>byId.get(id)).filter(Boolean);
  const mode=ui.catalogSortMode(state.settings.catalog_sort,canonical);
  if(state.settings.catalog_sort!==mode){state.settings.catalog_sort=mode;saveState();}
  const ordered=ui.sortCatalog(canonical,mode);
  const select=$('catalogSort');if(select){
    const choices=ui.catalogSortOptions(canonical);
    select.innerHTML=choices.map(([value,label])=>'<option value="'+escapeHtml(value)+'">'+escapeHtml(label)+'</option>').join('');
    select.value=mode;select.disabled=!ordered.length;
  }
  if($('catalogSortHint'))$('catalogSortHint').textContent=ui.catalogSortHint(canonical,mode);
  $('catalogCount').textContent=ordered.length+' предложений';
  $('catalogList').innerHTML=ordered.length?ordered.map(g=>miniCard(g,'catalog',mode,ui.catalogCanonicalPosition(g))).join(''):'<div class="empty">'+purchaseEmptyMessage('Активных предложений нет.')+'</div>';
}
function renderSelectionStatistics(c){
  const root=$('selectionStatistics');if(!root)return;
  const total=items.length;
  root.innerHTML='<section class="selection-overview"><h3>Текущая подборка</h3><div class="selection-big">'+c.repeat+' <span>/ '+total+'</span></div><div class="muted small">Игры с историей просмотра</div><div class="view-progress"><span style="width:'+Math.min(100,total?c.repeat/total*100:0)+'%"></span></div><div class="selection-rows">'+[['Интересно',c.liked],['В финале',c.final],['Вишлист',c.wishlist],['Новые',c.newCount],['Без просмотров',c.unseen]].map(([label,value])=>'<div><span>'+label+'</span><b>'+value+'</b></div>').join('')+'</div></section><h3 class="statistics-subtitle">Этапы персонального разбора</h3>';
}
function render(){buildQueue();renderTabs();renderStats();renderQueueMode();renderFeed();renderLists();if(currentTab==='home')renderHome();if(currentTab==='catalog')renderCatalog();saveState()}
function markSeen(g){if(!g)return;const r=rec(g.id);r.seen=(r.seen||0)+1;r.last_seen=new Date().toISOString()}
function navigate(delta){
  const g=currentGame();if(!g)return;const old=currentIndex();const next=Math.max(0,Math.min(state.queue.ids.length-1,old+delta));if(next===old)return;
  markSeen(g);state.queue.cursor=next;saveState();render();window.scrollTo({top:0,behavior:'smooth'});
}
function markCurrent(kind){
  const g=currentGame();if(!g)return;const r=rec(g.id);
  if(kind==='liked'){r.status='liked';notify(`${g.title} → интересно ♡`)}
  if(kind==='final'){r.status='final';notify(`${g.title} → финал 🏆`)}
  saveState();render();
}
function sendCurrentToEnd(){
  buildQueue();
  const g=currentGame();if(!g)return;const i=currentIndex();const r=rec(g.id);if(r.manual_end_at)return;
  r.manual_end_at=Date.now();
  // Ensure FIFO even when multiple actions have the same timestamp or clock moves backwards.
  r.manual_end_at=Object.values(state.games).reduce((latest,x)=>x!==r&&x?.manual_end_at?Math.max(latest,(Number(x.manual_end_at)||0)+1):latest,r.manual_end_at);
  state.queue.ids.splice(i,1);state.queue.ids.push(g.id);state.queue.cursor=Math.min(i,state.queue.ids.length-1);
  markSeen(g);saveState();notify(`${g.title} → игра отложена`);render();window.scrollTo({top:0,behavior:'smooth'});
}
function restoreCurrentDeferred(){
  buildQueue();
  const g=currentGame();if(!g||!rec(g.id).manual_end_at)return;
  delete rec(g.id).manual_end_at;
  // Rebuild using latest published rank (or the explicitly selected urgency view).
  // Keep the restored game open at its new position.
  render();notify(`${g.title} → возвращена в обычную очередь`);
  window.scrollTo({top:0,behavior:'smooth'});
}
function resetAllDeferred(){
  const count=deferredCount();if(!count)return;
  if(!window.confirm('Вернуть все отложенные игры в обычную очередь? Вишлист, интересное, финал и история просмотров сохранятся.'))return;
  for(const r of Object.values(state.games))if(r?.manual_end_at)delete r.manual_end_at;
  render();notify('Все отложенные игры возвращены в обычную очередь');
}
function goToLast(){
  buildQueue();
  if(!items.length||!state.queue.ids.length||currentIndex()===state.queue.ids.length-1)return;
  state.queue.cursor=state.queue.ids.length-1;currentTab='feed';
  saveState();render();window.scrollTo({top:0,behavior:'smooth'});
}
function toggleUrgencyFirst(){
  state.settings.urgency_first=!urgencyFirstEnabled();
  saveState();
  render();
  notify(urgencyFirstEnabled()?'Срочность включена внутри каждого уровня разбора':'Срочность отключена — порядок внутри уровней по баллам');
}
function focusGame(id){
  const idx=state.queue.ids.indexOf(id);if(idx<0||!byId.has(id))return;state.queue.cursor=idx;currentTab='feed';$('searchDialog').open&&$('searchDialog').close();render();window.scrollTo({top:0,behavior:'smooth'});
}
function goToStart(){
  if(!items.length||!state.queue.ids.length||currentIndex()===0)return;state.queue.cursor=0;currentTab='feed';saveState();render();window.scrollTo({top:0,behavior:'smooth'});
}
function openSteam(steamUrl,webUrl){
  if(!webUrl&&!steamUrl)return;
  if(!steamUrl){location.href=webUrl;return}
  let hidden=false;const onVis=()=>{if(document.hidden)hidden=true};document.addEventListener('visibilitychange',onVis,{once:true});location.href=steamUrl;
  setTimeout(()=>{if(!hidden&&webUrl)location.href=webUrl},900);
}
function searchRender(){
  buildQueue();
  const q=$('searchInput').value.trim().toLocaleLowerCase('ru-RU');
  const results=q?items.filter(g=>[g.title,gameTitle(g)].some(title=>title.toLocaleLowerCase('ru-RU').includes(q))).slice(0,50):items.slice(0,30);
  $('searchResults').innerHTML=results.length?(results.some(g=>g.purchase_snapshot_stale)?'<p class="muted small">'+escapeHtml(sourceLabel())+'</p>':'')+results.map(g=>{const p=g.better_purchase_option;const pkg=!g.purchase_v3&&p&&p.package_price_rub!=null?` · 🎁 ${Number(p.covered_visible_game_count)||0} игр за ${fmtRub(p.package_price_rub)}`:'';return `<button class="search-item" type="button" data-search-focus="${escapeHtml(g.id)}"><b>${escapeHtml(gameTitle(g))}</b><span>${escapeHtml(gamePrice(g))} · ${escapeHtml(gameDiscount(g))}${pkg} · ${escapeHtml(g.purchase_v3?'Итоговый балл: '+v3Score(g):g.decision||'')}${v3AnchorLabel(g)?' · '+escapeHtml(v3AnchorLabel(g)):''}</span></button>`}).join(''):'<div class="empty">'+purchaseEmptyMessage('В текущем активном списке такой игры нет.')+'</div>';
}

async function init(){
  const statusPromise=fetch(STATUS_URL,{cache:'no-store'})
    .then(res=>res.ok?res.json():null)
    .catch(()=>null);
  try{
    const res=await fetch(DATA_URL,{cache:'no-store'});if(!res.ok)throw new Error('data');
    // Preserve the bootstrap's json() render acknowledgement. The clone is the
    // same already-fetched response, including the existing local-cache route.
    // Finish the exact seal check before acknowledging delivery to bootstrap.
    let verifiedPayload=null;
    try{
      if(typeof res.clone==='function')verifiedPayload=await progressiveUi().parseVerifiedPurchasePayload(await res.clone().text());
    }catch{}
    const loadedPayload=await res.json();
    data=verifiedPayload??loadedPayload;
    siteStatus=await statusPromise;
    // The deploy staging layer may omit a broken optional giveaway presentation.
    // Source data/current.json stays byte-identical to its signed canonical input.
    if(window.SITE_GIVEAWAY_ENABLED===false){
      const tab=document.querySelector('.tab[data-tab="giveaway"]');
      if(tab){tab.hidden=true;tab.disabled=true;tab.style.display='none';}
      if(window.GiveawayUI)window.GiveawayUI.render(null,$('giveawayBlock'));
    }else if(window.GiveawayUI)window.GiveawayUI.render(data.giveaways,$('giveawayBlock'));
    render();
  }
  catch{
    siteStatus=await statusPromise;
    renderStatisticsView();
    if(window.GiveawayUI)window.GiveawayUI.render(null,$('giveawayBlock'));
    $('emptyFeed').classList.remove('hidden');$('emptyFeed').textContent='Не удалось загрузить текущий список игр.';if(currentTab==='home')$('homeContent').textContent='Не удалось загрузить текущий список игр.';if(currentTab==='catalog')$('catalogList').textContent='Не удалось загрузить текущий список игр.';$('gameCard').classList.add('hidden');$('cardNavigation')?.classList?.add('hidden');
  }
}

// Reapply published expiry visibility when returning to an already open page.
// No timer, external request or ranking calculation is introduced.
function refreshPublishedVisibility(){
  if(!data.source_mailing_updated_at_utc)return;
  render();
  if($('searchDialog')?.open)searchRender();
}
document.addEventListener?.('visibilitychange',()=>{if(document.visibilityState==='visible')refreshPublishedVisibility()});
window.addEventListener?.('pageshow',event=>{if(event.persisted)refreshPublishedVisibility()});
$('catalogSort')?.addEventListener?.('change',()=>{state.settings.catalog_sort=progressiveUi().catalogSortMode($('catalogSort').value,items);saveState();if(currentTab==='catalog'){buildQueue();renderCatalog();}});
$('prevGameBtn')?.addEventListener?.('click',()=>navigate(-1));
$('nextGameBtn')?.addEventListener?.('click',()=>navigate(1));
document.querySelectorAll('.tab').forEach(b=>b.addEventListener('click',()=>{currentTab=b.dataset.tab;render();window.scrollTo({top:0,behavior:'auto'})}));
document.addEventListener('error',e=>{
  const image=e.target;if(!image?.dataset?.fallback)return;
  const fallback=image.dataset.fallback;delete image.dataset.fallback;if(image.getAttribute('src')!==fallback)image.src=fallback;
},true);
$('statisticsBtn').addEventListener('click',()=>{currentTab='statistics';render();window.scrollTo({top:0,behavior:'smooth'})});
$('statisticsBackBtn').addEventListener('click',()=>{currentTab=document.querySelector?.('.tab[data-tab="home"]')?'home':'feed';render();window.scrollTo({top:0,behavior:'smooth'})});
$('likeBtn').addEventListener('click',()=>markCurrent('liked'));$('finalBtn').addEventListener('click',()=>markCurrent('final'));$('endBtn').addEventListener('click',sendCurrentToEnd);$('startBtn').addEventListener('click',goToStart);$('lastBtn').addEventListener('click',goToLast);$('restoreDeferredBtn').addEventListener('click',restoreCurrentDeferred);$('resetDeferredBtn').addEventListener('click',resetAllDeferred);$('urgencyBtn').addEventListener('click',toggleUrgencyFirst);
$('steamBtn').addEventListener('click',()=>{const g=currentGame();if(g)openSteam(g.steam_url,g.web_url)});
$('searchBtn').addEventListener('click',()=>{$('searchDialog').showModal();$('searchInput').value='';searchRender();setTimeout(()=>$('searchInput').focus(),50)});$('searchInput').addEventListener('input',searchRender);

document.addEventListener('click',e=>{
  const uiTab=e.target.closest('[data-ui-tab]');if(uiTab){const b=[...document.querySelectorAll('.tab')].find(x=>x.dataset.tab===uiTab.dataset.uiTab);if(b)b.click();return}
  const scoreToggle=e.target.closest('[data-score-toggle]');
  if(scoreToggle){
    const details=scoreToggle.parentElement?.querySelector('[data-score-details]');
    if(details){const expanded=scoreToggle.getAttribute('aria-expanded')==='true';scoreToggle.setAttribute('aria-expanded',String(!expanded));scoreToggle.title=expanded?'Показать детализацию итогового балла':'Свернуть детализацию итогового балла';details.classList.toggle('hidden',expanded)}
    return;
  }
  const o=e.target.closest('[data-open-web]');if(o){openSteam(o.dataset.openSteam||null,o.dataset.openWeb||null);return}
  const f=e.target.closest('[data-focus]');if(f){focusGame(f.dataset.focus);return}
  const sf=e.target.closest('[data-search-focus]');if(sf){focusGame(sf.dataset.searchFocus);return}
  const tf=e.target.closest('[data-to-final]');if(tf){rec(tf.dataset.toFinal).status='final';render();return}
});

gallery.addEventListener('pointerdown',e=>{galleryPointer={id:e.pointerId,x:e.clientX,y:e.clientY}});
gallery.addEventListener('pointerup',e=>{if(!galleryPointer||galleryPointer.id!==e.pointerId)return;const dx=e.clientX-galleryPointer.x,dy=e.clientY-galleryPointer.y;galleryPointer=null;if(Math.abs(dx)>45&&Math.abs(dx)>Math.abs(dy)*1.2){const g=currentGame();if(g)setShot(g,currentShot+(dx<0?1:-1))}});gallery.addEventListener('pointercancel',()=>galleryPointer=null);

card.addEventListener('pointerdown',e=>{if(e.target.closest('.gallery,button,a,input'))return;cardPointer={id:e.pointerId,x:e.clientX,y:e.clientY,dx:0,drag:false}});
card.addEventListener('pointermove',e=>{if(!cardPointer||cardPointer.id!==e.pointerId)return;const dx=e.clientX-cardPointer.x,dy=e.clientY-cardPointer.y;cardPointer.dx=dx;if(!cardPointer.drag&&Math.abs(dx)>10&&Math.abs(dx)>Math.abs(dy)*1.25){cardPointer.drag=true;card.classList.add('dragging')}if(cardPointer.drag){const lim=Math.max(-90,Math.min(90,dx));card.style.transform=`translateX(${lim}px)`;card.style.opacity=String(1-Math.min(.18,Math.abs(lim)/500))}});
function endCard(e){if(!cardPointer||cardPointer.id!==e.pointerId)return;const {dx,drag}=cardPointer;cardPointer=null;card.classList.remove('dragging');card.style.transform='';card.style.opacity='';if(drag&&Math.abs(dx)>70)navigate(dx<0?1:-1)}
card.addEventListener('pointerup',endCard);card.addEventListener('pointercancel',()=>{cardPointer=null;card.classList.remove('dragging');card.style.transform='';card.style.opacity='' });

init();
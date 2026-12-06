/* Read-only V3 presentation. No network, score calculation, sorting or state writes. */
(function(root){
  'use strict';
  const labels={
    anchor:'Основная игра',additional_games:'Дополнительные игры',playable_completeness:'Полноценность содержимого',
    library_novelty:'Новизна для библиотеки',history_position:'Историческая выгодность',rarity:'Редкость скидки',
    comparable_savings:'Экономия относительно альтернатив',price:'Текущая стоимость'
  };
  const max={anchor:45,additional_games:12,playable_completeness:8,library_novelty:5,history_position:10,rarity:10,comparable_savings:5,price:5};
  const relation={same_incremental_content:'Совпадающее содержимое',alternative_contains_this_content:'Альтернатива содержит этот набор',alternative_is_subset:'Альтернатива содержит часть этого набора',partial_content_overlap:'Часть содержимого совпадает'};
  const quality={record:'Исторический минимум',near_record:'Близко к минимуму',good_vs_history:'Хорошая цена по истории',well_above_history:'Дороже прежних цен',previously_free:'Ранее бесплатно',unverified:'История не подтверждена'};
  function e(s){return String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
  function num(v){return typeof v==='number'&&Number.isFinite(v)?v.toLocaleString('ru-RU',{maximumFractionDigits:2}):'—';}
  function url(id){
    if(typeof id!=='string'||!/^(Sub|Bundle)_[1-9]\d*$/.test(id))return '';
    const [kind,pid]=id.split('_');
    return 'https://store.steampowered.com/'+(kind==='Sub'?'sub':'bundle')+'/'+pid+'/';
  }
  function range(a){
    return Array.isArray(a)&&a.length===2&&a.every(v=>typeof v==='number'&&Number.isFinite(v)&&v>0)&&a[0]<=a[1]
      ? (a[0]===a[1]?num(a[0]):num(a[0])+'–'+num(a[1]))+' ₸':'—';
  }
  function rarityText(r){
    if(!r)return 'Нет данных о редкости';
    if(r.status==='neutral_insufficient_history')return 'Нейтральная оценка: нет сопоставимой истории';
    if(r.status==='partial_observed_history')return 'Частичная история: '+num(r.observed_days)+' из '+num(r.window_days)+' дней наблюдения';
    if(r.status==='complete_observed_window')return 'Полное окно наблюдений: '+num(r.observed_days)+' дней';
    return 'Статус истории неизвестен';
  }
  function cardHtml(c){
    const link=url(c.offer_id);
    if(!link||!Number.isInteger(c.rank)||c.rank<1||c.automatic_purchase_authorized!==false)throw Error('invalid preview card');
    const conditional=c.price_status==='conditional_estimate';
    const components=Object.keys(labels).map(k=>'<div class="v3-factor"><span>'+e(labels[k])+'</span><b>'+num(c.components?.[k])+' / '+max[k]+'</b></div>').join('');
    const known=c.content_inventory||[];
    const inventory=known.map(x=>'<li>'+e(x.title||('AppID '+x.appid))+' <span class="v3-muted">'+e(x.ownership==='owned'?'уже есть':x.ownership==='unowned'?'не приобретено':'владение не подтверждено')+'</span></li>').join('');
    const alternatives=(c.content_alternatives||[]).map(x=>{
      const target=url(x.offer_id);
      if(!target)throw Error('invalid alternative identity');
      return '<li><a href="'+target+'" target="_blank" rel="noopener noreferrer">'+e(x.title||x.offer_id)+'</a> · '+range(x.alternative_price_range_kzt)+' · '+e(relation[x.relationship]||'Пересечение')+(x.visible?' · №'+e(x.rank):' · вне топ-100')+(x.comparison_status==='conditional'?' · условное сравнение':'')+'</li>';
    }).join('');
    const historical=(c.historical_personal_ratings||[]).map(x=>
      '<li>'+e(x.title||('AppID '+x.appid))+(x.anchor?' · основная игра':'')+
      ' · '+e(x.accepted_at_utc?.slice(0,10))+' · профиль '+e(x.profile_semantic_sha256?.slice(0,12))+'</li>'
    ).join('');
    const nearby=(c.purchase_alternatives||[]).map(x=>{
      const target=url(x.offer_id);
      if(!target)throw Error('invalid purchase alternative');
      return '<li><a href="'+target+'" target="_blank" rel="noopener noreferrer">'+e(x.title||x.offer_id)+'</a> · '+range(x.price_range_kzt)+(x.price_status==='conditional_estimate'?' · расчётная цена':'')+'</li>';
    }).join('');
    return '<article class="v3-card" id="offer-'+e(c.offer_id)+'"><header class="v3-head"><div><div class="v3-muted">№'+c.rank+' · '+(conditional?'Набор Steam':'Фиксированное предложение')+'</div><h2>'+e(c.title||c.offer_id)+'</h2></div><b class="v3-score">'+num(c.score)+' / 100</b></header>'+
      '<div class="v3-price">'+(conditional?'≈ ':'')+num(c.price_rub)+' ₽ <span class="v3-muted">'+range(c.price_range_kzt)+'</span></div>'+
      '<p class="v3-muted">'+(conditional?'Расчётная персональная цена, не подтверждена в корзине Steam.':'Цена наблюдалась в Steam KZ.')+'</p>'+
      '<p>'+e(quality[c.history_quality]||'История не подтверждена')+' · '+e(rarityText(c.rarity_estimate))+'</p>'+
      '<a class="v3-store" href="'+link+'" target="_blank" rel="noopener noreferrer">Открыть предложение в Steam</a>'+
      (historical?'<details><summary>Предварительный балл · прежняя персональная оценка</summary><p class="v3-muted">Использована последняя завершённая оценка. Повторный анализ ещё не завершён.</p><ul>'+historical+'</ul></details>':'')+
      '<details><summary>Из чего складывается балл</summary>'+components+
      (c.library_novelty_evidence?.absence_from_snapshot_is_not_verified?'<p class="v3-muted">Новизна рассчитана условно по снимку библиотеки.</p>':'')+'</details>'+
      '<details><summary>Состав ('+known.length+')</summary><ul>'+inventory+'</ul></details>'+
      (alternatives?'<details><summary>Пересекающиеся предложения</summary><ul>'+alternatives+'</ul></details>':'')+
      (nearby?'<details><summary>Другие способы покупки</summary><ul>'+nearby+'</ul></details>':'')+
      '</article>';
  }
  function previewHtml(doc){
    if(doc?.mode!=='inactive_purchase_ranking_preview'||doc.publication_allowed!==false||
       doc.external_lookup_allowed_in_ui!==false||doc.ranking_calculation_allowed_in_ui!==false||
       !Array.isArray(doc.items)||doc.item_count!==doc.items.length||doc.items.length>100||
       doc.items.some((x,i)=>x.rank!==i+1)||new Set(doc.items.map(x=>x.offer_id)).size!==doc.items.length)
      throw Error('unbound or invalid preview');
    return '<main class="v3-list"><h1>Новый рейтинг покупок</h1><p class="v3-muted">Тестовый снимок · '+e(doc.commercial_observed_at_utc)+' · '+doc.item_count+' предложений. Действующая лента и сохранённая очередь не изменены.</p>'+doc.items.map(cardHtml).join('')+'</main>';
  }
  function mount(payload,doc=document,now=Date.now()){
    const button=doc.getElementById('purchaseV3Open');
    const dialog=doc.getElementById('purchaseV3Dialog');
    const body=doc.getElementById('purchaseV3Content');
    if(!button||!dialog||!body)return false;
    button.hidden=true;button.onclick=null;body.textContent='';
    if(dialog.open)dialog.close();
    try{
      const view=payload?.purchase_v3_view;
      const source=payload?.commercial_source_mailing_updated_at_utc||payload?.source_mailing_updated_at_utc;
      const stamp=Date.parse(view?.source_mailing_updated_at_utc);
      if(payload?.purchase_v3_status?.status!=='available'||view?.mode!=='optional_purchase_ranking_v3'||
        view.publication_allowed!==true||view.canonical_v2_retained!==true||view.source_mailing_updated_at_utc!==source||
        !Number.isFinite(stamp)||stamp>now||now-stamp>18*3600000||
        !view.items?.length||view.items.some(c=>c.end_utc&&(!Number.isFinite(Date.parse(c.end_utc))||Date.parse(c.end_utc)<=now)))return false;
      const html=previewHtml({...view,mode:'inactive_purchase_ranking_preview',publication_allowed:false});
      body.innerHTML=html.replace('Тестовый снимок ·','Рейтинг покупок V3 ·');
      button.onclick=()=>{
        // Recheck local expiry only. Never fetch or recompute prices in browser.
        if(Date.now()-stamp>18*3600000||view.items.some(c=>c.end_utc&&Date.parse(c.end_utc)<=Date.now())){
          button.hidden=true;return;
        }
        dialog.showModal();
      };
      button.hidden=false;
      return true;
    }catch{button.hidden=true;body.textContent='';return false;}
  }
  const api={cardHtml,previewHtml,rarityText,mount};
  if(typeof module==='object'&&module.exports)module.exports=api;
  else root.PurchaseV3UI=api;
})(typeof window==='undefined'?globalThis:window);

(function(root,factory){
  const api=factory();
  if(typeof module==='object'&&module.exports)module.exports=api;
  if(root)root.ProgressivePersonalizationUI=api;
})(typeof window!=='undefined'?window:globalThis,function(){
  const TIERS={analyzed_fit:1,analysis_incomplete:2,not_analyzed:3};
  const RANKING_STAGES={deep_fit:1,fast_fit:2,analysis_incomplete:3,not_analyzed:4};

  function tierOf(game){
    const explicit=Number(game&&game.analysis_tier);
    if(Number.isFinite(explicit)&&explicit>0)return explicit;
    return TIERS[game&&game.analysis_state]||99;
  }
  function rankingStageOf(game){
    const stage=String(game&&game.ranking_stage||'');
    return Object.prototype.hasOwnProperty.call(RANKING_STAGES,stage)?stage:null;
  }
  function rankingStageRank(game){
    const explicit=Number(game&&game.ranking_stage_rank);
    return Number.isFinite(explicit)&&explicit>0?explicit:99;
  }
  function urgencyOf(game){
    const value=Number(game&&game.sale_expiry_urgency_rank);
    return Number.isFinite(value)?value:2;
  }
  function stageScore(game){
    const stage=rankingStageOf(game);
    const value=Number(stage==='deep_fit'||stage==='fast_fit'
      ?game&&game.total_score
      :game&&game.deterministic_purchase_score);
    return Number.isFinite(value)?value:-Infinity;
  }
  function canonicalRank(game){
    const value=Number(game&&game.priority_rank);
    return Number.isFinite(value)&&value>0?value:Infinity;
  }
  function titleOf(game){return String(game&&game.title||'')}
  function idOf(game){return String(game&&game.id||'')}
  function deterministicTie(a,b){
    const title=titleOf(a).localeCompare(titleOf(b),'ru',{sensitivity:'base'});
    return title||idOf(a).localeCompare(idOf(b),'ru',{sensitivity:'base'});
  }
  function compareGames(a,b,urgencyFirst=false){
    if(!urgencyFirst){
      const canonicalDiff=canonicalRank(a)-canonicalRank(b);
      if(Number.isFinite(canonicalDiff)&&canonicalDiff)return canonicalDiff;
    }
    const stageDiff=rankingStageRank(a)-rankingStageRank(b);
    if(stageDiff)return stageDiff;
    if(urgencyFirst){
      const urgencyDiff=urgencyOf(a)-urgencyOf(b);
      if(urgencyDiff)return urgencyDiff;
    }
    if(a?.purchase_v3&&b?.purchase_v3)return canonicalRank(a)-canonicalRank(b);
    const scoreDiff=stageScore(b)-stageScore(a);
    if(scoreDiff)return scoreDiff;
    return deterministicTie(a,b);
  }
  function sortItems(items,urgencyFirst=false){
    return [...(items||[])].sort((a,b)=>compareGames(a,b,urgencyFirst));
  }

  // A producer seal is a digest of Python's sorted compact JSON. Preserve number
  // lexemes (e.g. 1.0 versus 1) from the exact response instead of hashing the
  // lossy JavaScript reserialization. Only the V3 view is canonicalized.
  const verifiedAvailableViews=new WeakMap();
  function canonicalPurchaseView(raw){
    const tokens=/"(?:\\[\s\S]|[^"\\])*"|[{}\[\],:]|[^{}\[\],:\s]+/g;
    const take=()=>tokens.exec(raw)?.[0];
    const expect=token=>{if(take()!==token)throw new Error('invalid view JSON')};
    function keyOrder(a,b){
      const x=Array.from(a),y=Array.from(b);
      for(let i=0;i<Math.min(x.length,y.length);i++){
        const d=x[i].codePointAt(0)-y[i].codePointAt(0);if(d)return d;
      }
      return x.length-y.length;
    }
    function keyOf(token){
      if(!token||token[0]!=='"')throw new Error('invalid view key');
      return JSON.parse(token);
    }
    function skip(first){
      if(first===undefined)throw new Error('missing view value');
      if(first!=='{'&&first!=='[')return;
      let depth=1;
      while(depth){
        const t=take();if(t===undefined)throw new Error('truncated view');
        if(t==='{'||t==='[')depth++;
        else if(t==='}'||t===']')depth--;
      }
    }
    function canonical(first){
      if(first===undefined)throw new Error('missing view value');
      if(first==='{'){
        const members=[],seen=new Set();
        let k=take();
        if(k==='}')return '{}';
        while(true){
          const key=keyOf(k);
          if(seen.has(key))throw new Error('duplicate view key');
          seen.add(key);expect(':');
          members.push([key,k+':'+canonical(take())]);
          const end=take();if(end==='}')break;
          if(end!==',')throw new Error('invalid view object');
          k=take();
        }
        members.sort((a,b)=>keyOrder(a[0],b[0]));
        return '{'+members.map(x=>x[1]).join(',')+'}';
      }
      if(first==='['){
        const rows=[];let t=take();
        if(t===']')return '[]';
        while(true){
          rows.push(canonical(t));
          const end=take();if(end===']')break;
          if(end!==',')throw new Error('invalid view array');
          t=take();
        }
        return '['+rows.join(',')+']';
      }
      return first;
    }
    expect('{');
    const seen=new Set();let result=null,k=take();
    if(k==='}')return null;
    while(true){
      const key=keyOf(k);
      if(seen.has(key))throw new Error('duplicate payload key');
      seen.add(key);expect(':');
      const first=take();
      if(key==='purchase_v3_view')result=canonical(first);
      else skip(first);
      const end=take();if(end==='}')break;
      if(end!==',')throw new Error('invalid payload object');
      k=take();
    }
    return result;
  }
  async function sha256View(text){
    const bytes=await globalThis.crypto.subtle.digest('SHA-256',new TextEncoder().encode(text));
    return Array.from(new Uint8Array(bytes),b=>b.toString(16).padStart(2,'0')).join('');
  }
  // One read-only verification of the already fetched response; no lookup or
  // ranking work. A browser without an exact proof must not extend availability.
  async function parseVerifiedPurchasePayload(raw,digest=sha256View){
    const payload=JSON.parse(raw);
    const status=payload?.purchase_v3_status,v=payload?.purchase_v3_view;
    if((status?.status!=='available'&&!(status?.status==='stale'&&v?.historical_commercial_snapshot))||!v||!(/^[0-9a-f]{64}$/.test(status.verified_view_sha256||'')))return payload;
    try{
      const canonical=canonicalPurchaseView(raw);
      if(canonical!==null&&await digest(canonical)===status.verified_view_sha256){
        // This is the exact read-only parsed snapshot, not an alternate view.
        const freeze=value=>{
          if(value&&typeof value==='object'&&!Object.isFrozen(value)){
            for(const child of Object.values(value))freeze(child);
            Object.freeze(value);
          }
        };
        freeze(v);freeze(status);
        verifiedAvailableViews.set(payload,{view:v,status});
      }
    }catch{
      // Missing crypto, malformed material or digest mismatch: no extension.
    }
    return payload;
  }
  function sealTime(value){
    const m=typeof value==='string'&&value.match(/^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})(?:\.\d{1,6})?(?:Z|[+-](?:[01]\d|2[0-3]):[0-5]\d)$/);
    if(!m)return NaN;
    const [,ys,ms,ds,hs,mins,ss]=m;
    const y=+ys,month=+ms,day=+ds;
    const days=[31,(y%4===0&&(y%100!==0||y%400===0))?29:28,31,30,31,30,31,31,30,31,30,31];
    if(month<1||month>12||day<1||day>days[month-1]||+hs>23||+mins>59||+ss>59)return NaN;
    return Date.parse(value);
  }
  function sealedAvailableView(payload,now,stamp){
    const v=payload.purchase_v3_view,status=payload.purchase_v3_status;
    const proof=verifiedAvailableViews.get(payload);
    const verified=sealTime(status.verified_at_utc);
    const observed=sealTime(v.commercial_observed_at_utc);
    const semantic=sealTime(v.semantic_snapshot_at_utc);
    return proof?.view===v&&proof.status===status&&status.prices_historical!==true&&
      stamp===sealTime(v.source_mailing_updated_at_utc)&&
      status.source_mailing_updated_at_utc===v.source_mailing_updated_at_utc&&
      [stamp,observed,semantic,verified,now].every(Number.isFinite)&&
      stamp<=observed&&observed<=semantic&&semantic<=verified&&verified<=now&&
      verified-stamp<=18*3600000&&
      ['source_observation_sha256','source_sale_sha256'].every(k=>/^[0-9a-f]{64}$/.test(v[k]||''))&&
      v.bindings&&typeof v.bindings==='object'&&!Array.isArray(v.bindings)&&
      Object.keys(v.bindings).length>0&&Object.values(v.bindings).every(x=>typeof x==='string'&&/^[0-9a-f]{64}$/.test(x));
  }

  function sealedHistoricalSemanticView(payload,now,stamp){
    const v=payload.purchase_v3_view,status=payload.purchase_v3_status;
    const proof=verifiedAvailableViews.get(payload);
    const marker=v.historical_commercial_snapshot;
    const completed=sealTime(marker?.validated_at_utc);
    const observed=sealTime(v.commercial_observed_at_utc);
    const semantic=sealTime(v.semantic_snapshot_at_utc);
    const verified=sealTime(status.verified_at_utc);
    return proof?.view===v&&proof.status===status&&
      marker?.contract==='V3-HISTORICAL-COMMERCIAL-SEMANTIC-V1'&&Object.keys(marker).length===2&&
      stamp===sealTime(v.source_mailing_updated_at_utc)&&
      [stamp,observed,completed,semantic,verified,now].every(Number.isFinite)&&
      stamp<=observed&&observed<=completed&&completed<=semantic&&semantic<=verified&&verified<=now&&
      completed-stamp<=18*3600000&&semantic-stamp>18*3600000&&verified-stamp<=24*3600000&&
      ['source_observation_sha256','source_sale_sha256'].every(k=>/^[0-9a-f]{64}$/.test(v[k]||''))&&
      v.bindings&&typeof v.bindings==='object'&&!Array.isArray(v.bindings)&&
      Object.keys(v.bindings).length>0&&Object.values(v.bindings).every(x=>typeof x==='string'&&/^[0-9a-f]{64}$/.test(x))&&
      Array.isArray(v.items)&&v.items.every(row=>sealTime(row?.end_utc)>verified);
  }

  // Validate exactly one producer-published catalogue atomically, then hide known expired rows.
  function validatedPurchaseCatalog(payload,now=Date.now()){
    const v=payload?.purchase_v3_view;
    const source=payload?.commercial_source_mailing_updated_at_utc||payload?.source_mailing_updated_at_utc;
    const stamp=Date.parse(v?.source_mailing_updated_at_utc);
    const status=payload?.purchase_v3_status;
    const stale=status?.status==='stale';
    const verified=Date.parse(status?.verified_at_utc);
    const producerHistorical=stale&&status.prices_historical===true&&
      status.source_mailing_updated_at_utc===v?.source_mailing_updated_at_utc&&
      /^[0-9a-f]{64}$/.test(status.verified_view_sha256||'')&&
      Number.isFinite(verified)&&stamp<=verified&&verified<=now&&
      (Object.hasOwn(v||{},'historical_commercial_snapshot')?sealedHistoricalSemanticView(payload,now,stamp):verified-stamp<=18*3600000);
    const aged=now-stamp>18*3600000;
    const agedAvailable=status?.status==='available'&&aged&&v?.source_mailing_updated_at_utc===source&&
      sealedAvailableView(payload,now,stamp);
    const historical=producerHistorical||agedAvailable;
    if((status?.status!=='available'&&!producerHistorical)||
       (status?.status==='available'&&Object.hasOwn(v||{},'historical_commercial_snapshot'))||v?.mode!=='optional_purchase_ranking_v3'||
       v.publication_allowed!==true||
       !(v.canonical_v2_retained===true||(v.canonical_v2_retained===false&&v.ranking_authority==='PURCHASE-V3-ONLY-V1'))||
       (!producerHistorical&&(v.source_mailing_updated_at_utc!==source||(aged&&!agedAvailable)))||
       !Number.isFinite(stamp)||!Number.isFinite(now)||stamp>now||
       !Array.isArray(v.items)||!Array.isArray(v.catalog_items)||!v.items.length||v.items.length>100||
       v.item_count!==v.items.length||v.catalog_items.length!==v.items.length)return null;
    const ids=new Set(),offers=new Set();
    for(let i=0;i<v.items.length;i++){
      const offer=v.items[i],card=v.catalog_items[i],bound=card?.purchase_v3;
      if(!offer||!card||!bound||!card.id||ids.has(card.id)||offers.has(offer.offer_id)||
         !/^(Sub|Bundle)_[1-9]\d*$/.test(offer.offer_id)||offer.rank!==i+1||
         card.priority_rank!==offer.rank||String(card.id)!==String(offer.anchor_family_id)||
         bound.offer_id!==offer.offer_id||bound.rank!==offer.rank||bound.score!==offer.score||
         bound.price_status!==offer.price_status||bound.end_utc!==offer.end_utc||
         !Number.isFinite(offer.score)||offer.score<0||offer.score>100||
         offer.automatic_purchase_authorized!==false||!Number.isFinite(offer.price_rub)||offer.price_rub<=0||
         card.current_price_rub!==offer.price_rub||card.current_price_kzt!==offer.price_kzt||
         card.sale_end_utc!==offer.end_utc||card.web_url!==offer.store_url||
         offer.store_url!=='https://store.steampowered.com/'+(offer.offer_id.startsWith('Bundle_')?'bundle/':'sub/')+offer.offer_id.split('_')[1]+'/'||
         (offer.end_utc!=null&&(typeof offer.end_utc!=='string'||!Number.isFinite(Date.parse(offer.end_utc)))))return null;
      ids.add(card.id);offers.add(offer.offer_id);
    }
    // Even an empty valid V3 catalogue must not switch to unrelated V2 offers.
    const active=v.catalog_items.filter(card=>!hasKnownExpiredSale(card,now)&&
      (!historical||saleEndTimeMs(card.sale_end_utc)!=null));
    return historical?active.map(card=>({...card,purchase_snapshot_stale:true})):active;
  }

  // No public paid-list fallback, including old payloads and corrupt V3 views.
  function selectCatalogItems(payload,now=Date.now()){
    return validatedPurchaseCatalog(payload,now)??[];
  }
  function purchaseRankingStatus(payload,now=Date.now()){
    const rows=validatedPurchaseCatalog(payload,now);
    const stamp=payload?.purchase_v3_view?.source_mailing_updated_at_utc;
    const lastSource=payload?.commercial_source_mailing_updated_at_utc||payload?.source_mailing_updated_at_utc;
    const source=rows!==null?stamp:lastSource;
    const timestamp=typeof source==='string'&&Number.isFinite(Date.parse(source))&&Date.parse(source)<=now?source:null;
    return {available:rows!==null, stale:rows!==null&&(payload?.purchase_v3_status?.status==='stale'||now-Date.parse(stamp)>18*3600000), timestamp, count:rows?.length??0};
  }

  // Catalogue-only presentation order. Never mutate the published rank or feed queue.
  const CATALOG_SORTS={
    canonical:{label:'Каноническая',hint:'Текущий порядок ленты, включая её настройки и отложенные игры.'},
    taste:{label:'Лучшее для твоего вкуса',hint:'Опубликованный личный балл, без балла покупки.'},
    value:{label:'Лучший балл за цену',hint:'Итоговые баллы за 100 ₽ текущей цены игры.'},
    total:{label:'Лучший итоговый балл',hint:'Опубликованный итоговый балл из 100.'},
    cheapest:{label:'Самые дешёвые',hint:'По текущей цене игры, от меньшей к большей.'},
    discount:{label:'Самая большая скидка',hint:'По размеру скидки в процентах.'},
    savings:{label:'Самая большая экономия',hint:'По разнице между прежней и текущей ценой в рублях.'},
    purchase:{label:'Выгодность покупки',hint:'Опубликованный балл выгодности покупки, включая наборы, если они учтены в рейтинге.'},
    ending:{label:'Скоро закончатся',hint:'По ближайшему известному сроку окончания скидки.'},
    title:{label:'По названию',hint:'В алфавитном порядке.'},
    added_newest:{label:'Сначала новые',hint:'По дате добавления в каталог, не по дате обновления. Неизвестные даты — в конце.'},
    added_oldest:{label:'Сначала старые',hint:'По дате добавления в каталог, от более ранних. Неизвестные даты — в конце.'}
  };
  const V3_SORT_LABELS={canonical:'По рейтингу',taste:'По соответствию моему вкусу',value:'Баллы за 100 ₽'};
  function catalogSortOptions(rows){
    const v3=Array.isArray(rows)&&(rows.length===0||rows.some(g=>g.purchase_v3));
    return Object.entries(CATALOG_SORTS).filter(([id])=>!v3||!['total','purchase'].includes(id)).map(([id,x])=>[id,v3?(V3_SORT_LABELS[id]||x.label):x.label]);
  }
  function catalogSortMode(value,rows){
    if(Array.isArray(rows)&&(rows.length===0||rows.some(g=>g.purchase_v3))&&['total','purchase'].includes(value))return 'canonical';
    return Object.prototype.hasOwnProperty.call(CATALOG_SORTS,value)?value:'canonical';
  }
  // The producer rank is independent of every local queue/view override.
  function catalogCanonicalPosition(game){
    const rank=game?.priority_rank;
    return Number.isSafeInteger(rank)&&rank>0?rank:null;
  }
  function catalogAddedTime(game){
    const value=game?.catalog_added_at_utc;
    if(typeof value!=='string'||!/^\d{4}-\d{2}-\d{2}T.*(?:Z|[+-]\d{2}:\d{2})$/.test(value))return null;
    return saleEndTimeMs(value);
  }
  function catalogNumber(value){return typeof value==='number'&&Number.isFinite(value)&&value>=0?value:null}
  // The producer sets deep_lite only after the exact current work/profile/Dossier
  // acceptance gate. Never promote last-accepted evidence or infer a new score.
  function currentPersonalScore(game){
    if(game?.purchase_snapshot_stale||game?.analysis_semantic_source!=='deep_lite'||game.deep_lite_publication||game.analysis_state!=='analyzed_fit'||game.deep_lite?.fit_status!=='fit')return null;
    const b=game.score_breakdown,p=catalogNumber(b?.personal_score);
    return b?.personal_max===60&&p!=null&&p<=60?p:null;
  }
  // Only accepted producer evidence, including the last accepted fit score
  // during refresh. Its provisional status remains visible and is never promoted.
  function lastAcceptedPersonalScore(game){
    const pub=game?.deep_lite_publication,b=game?.score_breakdown,p=catalogNumber(b?.personal_score);
    if(game?.purchase_snapshot_stale||game?.analysis_semantic_source!=='deep_lite_last_accepted'||pub?.status!=='provisional_last_accepted'||pub.refresh_pending!==true||pub.fit_status!=='fit'||game.analysis_state!=='analyzed_fit'||game.deep_lite?.fit_status!=='fit')return null;
    return b?.personal_max===60&&p!=null&&p<=60?p:null;
  }
  // Display the historical score already published by the producer.
  function personalScoreLabel(game){
    if(game?.purchase_snapshot_stale)return 'Личная оценка на дату снимка';
    const current=currentPersonalScore(game);
    if(current!=null){
      return 'Личная оценка: '+current.toLocaleString('ru-RU',{maximumFractionDigits:2})+'/60';
    }
    if(game?.analysis_semantic_source==='deep_lite_last_accepted'&&game.deep_lite_publication?.refresh_pending===true){
      const b=game.score_breakdown,p=catalogNumber(b?.personal_score);
      const old=b?.personal_max===60&&p!=null&&p<=60?' '+p.toLocaleString('ru-RU',{maximumFractionDigits:2})+'/60':'';
      return 'Прежняя оценка:'+old+' · ожидает обновления';
    }
    return 'Оценка ожидается';
  }
  function catalogScores(game){
    if(game?.purchase_v3){
      const score=catalogNumber(game.purchase_v3.score);
      // Historical catalogue ordering uses only the accepted score in the frozen snapshot.
      const tasteGame=game.purchase_snapshot_stale?{...game,purchase_snapshot_stale:false}:game;
      return {taste:currentPersonalScore(tasteGame)??lastAcceptedPersonalScore(tasteGame),total:score,purchase:score};
    }
    if(game?.deep_two_stage_site_contract==='DEEP-TWO-STAGE-SITE-PROJECTION-V1'){
      const ready=game.stage2_status==='calibrated'&&catalogNumber(game.stage2_calibrated_deep_fit_score_0_56)!=null&&catalogNumber(game.personal_quality_score_0_60)!=null&&catalogNumber(game.total_score_0_100)!=null;
      return ready?{taste:catalogNumber(game.personal_quality_score_0_60),total:catalogNumber(game.total_score_0_100),purchase:catalogNumber(game.purchase_score_0_40)}:{taste:null,total:null,purchase:null};
    }
    const b=game?.score_breakdown;
    const fit=game?.analysis_state==='analyzed_fit';
    const p=fit&&!game.deep_lite_publication&&game.analysis_semantic_source!=='deep_lite_last_accepted'?catalogNumber(b?.personal_score??game?.personal_score):null;
    const max=catalogNumber(b?.personal_max)??60;
    const total=fit?catalogNumber(b?.total_score??game?.total_score):null;
    const purchase=catalogNumber(b?.purchase_score??game?.purchase_score);
    return {taste:p!=null&&max>0?p/max*60:null,total,purchase};
  }
  function catalogMetric(game,mode){
    const price=catalogNumber(game?.current_price_rub);
    const scores=catalogScores(game);
    switch(mode){
      case 'taste':return scores.taste;
      case 'value':return price>0&&scores.total!=null?scores.total/price*100:null;
      case 'total':return scores.total;
      case 'purchase':return scores.purchase;
      case 'cheapest':return price;
      case 'discount':return catalogNumber(game?.discount_percent);
      case 'savings':{
        if(game?.purchase_v3){
          const e=game.savings_evidence;
          return e?.offer_id===game.purchase_v3.offer_id&&['verified_fixed','conditional_estimate'].includes(e.status)?catalogNumber(game.savings_rub):null;
        }
        const old=catalogNumber(game?.original_price_rub);
        return price!=null&&old!=null&&old>=price?old-price:null;
      }
      case 'ending':return saleEndTimeMs(game?.sale_end_utc);
      case 'added_newest':case 'added_oldest':return catalogAddedTime(game);
      default:return null;
    }
  }
  function sortCatalog(canonicalItems,requestedMode){
    const rows=[...(canonicalItems||[])],mode=catalogSortMode(requestedMode,rows);
    if(mode==='canonical')return rows;
    if(mode==='title'){
      if(!rows.some(g=>g.purchase_v3))return rows.sort((a,b)=>deterministicTie(a,b));
      const title=g=>String(g.purchase_v3?.title||g.title||'').trim();
      return rows.map((game,index)=>({game,index,title:title(game)})).sort((a,b)=>{
        if(!a.title||!b.title)return a.title? -1:b.title?1:a.index-b.index;
        return a.title.localeCompare(b.title,'ru',{sensitivity:'base'})||a.index-b.index;
      }).map(x=>x.game);
    }
    const ascending=mode==='cheapest'||mode==='ending'||mode==='added_oldest';
    return rows.map((game,index)=>({game,index,value:catalogMetric(game,mode)})).sort((a,b)=>{
      if(a.value==null||b.value==null)return a.value==null&&b.value==null?a.index-b.index:a.value==null?1:-1;
      // A conditional component sum is not an observed fixed-offer discount.
      if(mode==='savings'&&a.game.purchase_v3&&b.game.purchase_v3){
        const group=x=>x.game.savings_evidence?.status==='conditional_estimate'?1:0;
        if(group(a)!==group(b))return group(a)-group(b);
      }
      return (ascending?a.value-b.value:b.value-a.value)||a.index-b.index;
    }).map(x=>x.game);
  }
  function catalogSortHint(rows,requestedMode){
    const mode=catalogSortMode(requestedMode,rows),hint=CATALOG_SORTS[mode].hint;
    // The shared source notice above every catalogue already explains historical prices/rank.
    if(rows.some(g=>g.purchase_snapshot_stale))return mode==='taste'?'По личным оценкам на дату снимка; предложения без подтверждённой оценки — в конце.':'';
    if(rows.some(g=>g.purchase_v3)){
      if(mode==='canonical')return 'Порядок текущей ленты с учётом ручных перемещений и настроек; номер на карточке — место в опубликованном рейтинге.';
      if(mode==='value')return 'Итоговые баллы за 100 ₽ текущей цены предложения; для расчётной цены показатель приблизительный. Это не процент скидки и не место в общем рейтинге.';
      if(mode==='taste')return 'Последняя принятая личная оценка основной игры из 60: актуальная или прежняя до обновления. Оценки равноправны, предложения без оценки — в конце. Это не рейтинг покупки.';
      if(mode==='title')return 'По названию выбранного предложения; одинаковые названия сохраняют порядок ленты.';
      if(mode==='savings')return 'Сначала точная экономия по выбранному предложению, затем условная экономия к сумме исходных цен оплачиваемых компонентов, затем неизвестная. Внутри каждой группы — по убыванию.';
    }
    if(mode!=='added_newest'&&mode!=='added_oldest')return hint;
    if(!rows.length)return hint;
    const known=rows.filter(game=>catalogAddedTime(game)!=null).length;
    if(!known)return 'Даты добавления ещё не опубликованы. До обновления данных сохраняется канонический порядок.';
    return hint+(known<rows.length?' Даты известны для '+known+' из '+rows.length+'.':'');
  }
  function catalogMetricLabel(game,requestedMode){
    const mode=catalogSortMode(requestedMode);
    if(['canonical','title','ending','cheapest','discount'].includes(mode))return '';
    const n=catalogMetric(game,mode);
    if(mode==='taste'&&game.purchase_snapshot_stale&&game.purchase_v3)return n==null?'Личная оценка на дату снимка отсутствует':'Личная оценка на дату снимка: '+n.toLocaleString('ru-RU',{maximumFractionDigits:2})+'/60';
    if(mode==='taste'&&(game.purchase_v3||(n==null&&game.deep_lite_publication)))return personalScoreLabel(game);
    if(n==null&&mode==='savings'&&game.purchase_v3){
      const reason=game.savings_evidence?.reason;
      const reasons={fixed_offer_identity_mismatch:'Не подтверждено совпадение предложения',conditional_paid_scope_unverified:'Не подтверждён состав оплачиваемых компонентов',conditional_original_components_unverified:'Нет подтверждённых исходных цен компонентов',baseline_below_current:'Исходная цена несовместима с текущей',offer_price_or_membership_unverified:'Не подтверждена цена или состав'};
      return reasons[reason]||'Исходная цена выбранного предложения не подтверждена';
    }
    if(n==null)return mode==='added_newest'||mode==='added_oldest'?'Дата добавления неизвестна':'Нет данных для сортировки';
    if(mode==='added_newest'||mode==='added_oldest')return 'В списке с '+new Intl.DateTimeFormat('ru-RU',{day:'2-digit',month:'2-digit',year:'numeric',hour:'2-digit',minute:'2-digit',second:'2-digit',hourCycle:'h23',timeZoneName:'shortOffset'}).format(n);
    const fmt=n.toLocaleString('ru-RU',{maximumFractionDigits:2});
    if(mode==='taste')return (game.purchase_v3?'Личная оценка: ':'Личный балл: ')+fmt+'/60';
    if(mode==='value')return (game.purchase_v3?.price_status==='conditional_estimate'?'≈ ':'')+fmt+(game.purchase_v3?' балла / 100 ₽':' балла / 100 ₽');
    if(mode==='total')return (game.purchase_v3?'Итог: ':'Итог: ')+fmt+'/100';
    if(mode==='purchase')return (game.purchase_v3?'Покупка: ':'Покупка: ')+fmt+(game.purchase_v3?'/100':'/40');
    if(mode==='savings'){
      const prefix=game.purchase_snapshot_stale?'На дату снимка: ':'';
      return prefix+(game.savings_evidence?.status==='conditional_estimate'?'Экономия ≈ '+fmt+' ₽ к сумме исходных цен компонентов':'Экономия: '+fmt+' ₽');
    }
    return '';
  }

  function saleEndTimeMs(value){
    if(value===null||value===undefined)return null;
    if(typeof value==='string'&&!value.trim())return null;
    const ms=new Date(value).getTime();
    return Number.isFinite(ms)?ms:null;
  }
  function hasKnownExpiredSale(game,nowMs=Date.now()){
    const endMs=saleEndTimeMs(game&&game.sale_end_utc);
    const now=Number(nowMs);
    if(endMs===null||!Number.isFinite(now))return false;
    return endMs<=now;
  }
  function filterActiveSaleItems(items,nowMs=Date.now()){
    return [...(items||[])].filter(game=>!hasKnownExpiredSale(game,nowMs));
  }
  function cursorForVisibleIds(oldIds,oldCursor,visibleIds){
    const old=[...(oldIds||[])];
    const visible=[...(visibleIds||[])];
    const cursor=Math.max(0,Math.min(Number(oldCursor)||0,Math.max(0,old.length-1)));
    const currentId=old[cursor]||null;
    const found=currentId?visible.indexOf(currentId):-1;
    return found>=0?found:Math.min(cursor,Math.max(0,visible.length-1));
  }

  function fastIndicator(game){
    const state=game&&game.fast_stage_state;
    const outcome=game&&game.fast_stage_outcome;
    if(state==='completed'&&outcome==='fit')return {key:'fast',symbol:'⚡',label:'Быстрый разбор',tone:'positive',lit:true,title:'Быстрый разбор: завершён — подходит'};
    if(state==='completed'&&outcome==='not_fit')return {key:'fast',symbol:'⚡',label:'Быстрый разбор',tone:'negative',lit:true,title:'Быстрый разбор: завершён — не подходит'};
    if(state==='completed')return {key:'fast',symbol:'⚡',label:'Быстрый разбор',tone:'unknown',lit:false,title:'Быстрый разбор: завершён, но итог не опубликован'};
    if(state==='incomplete')return {key:'fast',symbol:'⚡',label:'Быстрый разбор',tone:'warning',lit:false,title:'Быстрый разбор: не удалось сделать вывод'};
    if(state==='error')return {key:'fast',symbol:'⚡',label:'Быстрый разбор',tone:'error',lit:false,title:'Быстрый разбор: ошибка'};
    if(state==='not_started')return {key:'fast',symbol:'⚡',label:'Быстрый разбор',tone:'idle',lit:false,title:'Быстрый разбор: ещё не начат'};
    return {key:'fast',symbol:'⚡',label:'Быстрый разбор',tone:'unknown',lit:false,title:'Быстрый разбор: состояние не опубликовано'};
  }

  function dossierIndicator(game){
    const state=game&&game.dossier_stage_state;
    if(state==='accepted')return {key:'dossier',symbol:'▤',label:'Подготовка досье',tone:'ready',lit:true,title:'Подготовка досье: готово'};
    if(state==='failed_or_recovery')return {key:'dossier',symbol:'▤',label:'Подготовка досье',tone:'warning',lit:false,title:'Подготовка досье: требует восстановления'};
    if(state==='not_ready')return {key:'dossier',symbol:'▤',label:'Подготовка досье',tone:'idle',lit:false,title:'Подготовка досье: ожидает подготовки'};
    return {key:'dossier',symbol:'▤',label:'Подготовка досье',tone:'unknown',lit:false,title:'Подготовка досье: состояние не опубликовано'};
  }

  function deepIndicator(game){
    if(game?.deep_lite_publication)return {key:'deep',symbol:'◆',label:'Глубокий разбор',tone:'ready',lit:false,title:'Прежняя принятая оценка; новый разбор ожидается'};
    const state=game&&game.deep_stage_state;
    const outcome=game&&game.deep_stage_outcome;
    const recovery=game&&game.deep_recovery_state;
    if(state==='completed'&&outcome==='fit')return {key:'deep',symbol:'◆',label:'Глубокий разбор',tone:'positive',lit:true,title:'Глубокий разбор: завершён — подходит'};
    if(state==='completed'&&outcome==='not_fit')return {key:'deep',symbol:'◆',label:'Глубокий разбор',tone:'negative',lit:true,title:'Глубокий разбор: завершён — не подходит'};
    if(state==='completed')return {key:'deep',symbol:'◆',label:'Глубокий разбор',tone:'unknown',lit:false,title:'Глубокий разбор: завершён, но итог не опубликован'};
    if(state==='waiting_for_dossier')return {key:'deep',symbol:'◆',label:'Глубокий разбор',tone:'idle',lit:false,title:'Глубокий разбор: ждёт досье'};
    if(state==='eligible_or_pending')return {key:'deep',symbol:'◆',label:'Глубокий разбор',tone:'ready',lit:false,title:'Глубокий разбор: готов к разбору или ожидает выполнения'};
    if(state==='incomplete_or_recovery'){
      const recoveryTitles={
        recovery_owned:'требует восстановления',
        recovery_eligible:'восстановление доступно',
        recovery_pending:'восстановление ожидает выполнения',
        none:'не удалось завершить',
      };
      return {key:'deep',symbol:'◆',label:'Глубокий разбор',tone:'warning',lit:false,title:`Глубокий разбор: ${recoveryTitles[recovery]||'не удалось завершить / требуется восстановление'}`};
    }
    if(state==='not_started')return {key:'deep',symbol:'◆',label:'Глубокий разбор',tone:'idle',lit:false,title:'Глубокий разбор: ещё не начат'};
    return {key:'deep',symbol:'◆',label:'Глубокий разбор',tone:'unknown',lit:false,title:'Глубокий разбор: состояние не опубликовано'};
  }

  const TWO_STAGE_CONTRACT='DEEP-TWO-STAGE-SITE-PROJECTION-V1';
  function twoStageIndicator(key,symbol,label,state,completeStates,negativeStates,descriptions){
    const completed=completeStates.includes(state);
    const negative=negativeStates.includes(state);
    return {key,symbol,label,lit:completed,tone:completed?(negative?'negative':'positive'):'idle',
      title:label+': '+(descriptions[state]||'состояние не опубликовано')};
  }
  function stageIndicators(game){
    if(game&&game.deep_two_stage_site_contract===TWO_STAGE_CONTRACT){
      return [
        twoStageIndicator('dossier','▤','Досье',game.dossier_status,['ready'],[],
          {ready:'готово',pending:'ожидает',failed_or_recovery:'требуется восстановление',not_required:'не требуется'}),
        twoStageIndicator('deep_stage1','Ⅰ','Deep Stage 1 — Анализ игры',game.stage1_status,
          ['completed_fit','completed_not_fit'],['completed_not_fit'],
          {not_ready:'ещё не готов',pending:'ожидает анализа',completed_fit:'подходит',
           completed_not_fit:'не подходит',diagnostic_incomplete:'требуется диагностика'}),
        twoStageIndicator('deep_stage2','Ⅱ','Deep Stage 2 — Сравнительная калибровка',game.stage2_status,
          ['calibrated'],[],
          {not_eligible:'не требуется',awaiting_calibration:'ожидает калибровки',
           calibrated:'готово',diagnostic_incomplete:'требуется диагностика'}),
      ];
    }
    if(game&&['deep_lite','deep_lite_pending','deep_lite_last_accepted'].includes(game.analysis_semantic_source)){
      return [dossierIndicator(game),deepIndicator(game)];
    }
    return [fastIndicator(game),dossierIndicator(game),deepIndicator(game)];
  }
  function twoStageStatisticsSections(status){
    const dossier=status.dossier||{};
    const first=status.deep_stage1||{};
    const second=status.deep_stage2||{};
    const datum=(source,key)=>field(source,key);
    const rows=(source,pairs)=>pairs.map(([label,key])=>({
      label,key,value:datum(source,key),
    }));
    const sections=[
      {
        key:'dossier',title:'Досье',scopeLabel:'Игр для подготовки досье',
        denominator:datum(dossier,'total_eligible'),
        lastWriteAtUtc:dossier.last_attempt_at_utc??null,
        lastSuccessAtUtc:dossier.last_successful_result_at_utc??null,
        rows:rows(dossier,[['Готово','completed'],['Ожидает','pending'],
          ['Требует восстановления','diagnostic_incomplete']]),
      },
      {
        key:'deep_stage1',title:'Deep Stage 1 — Анализ игры',
        scopeLabel:'Игр для анализа',denominator:datum(first,'total_eligible'),
        lastWriteAtUtc:first.last_attempt_at_utc??null,
        lastSuccessAtUtc:first.last_successful_result_at_utc??null,
        rows:rows(first,[['Завершено','completed'],['Подходит','completed_fit'],
          ['Не подходит','completed_not_fit'],['Ожидает','pending'],
          ['Требует диагностики','diagnostic_incomplete'],
          ['Прогресс, %','progress_percent']]),
      },
      {
        key:'deep_stage2',title:'Deep Stage 2 — Сравнительная калибровка',
        scopeLabel:'Игр после Stage 1',denominator:datum(second,'stage1_fit_eligible'),
        lastWriteAtUtc:second.last_attempt_at_utc??null,
        lastSuccessAtUtc:second.last_successful_calibration_at_utc??null,
        rows:rows(second,[['Откалибровано','calibrated'],
          ['Ожидает калибровки','awaiting_calibration'],
          ['Требует диагностики','diagnostic_incomplete'],
          ['Прогресс, %','progress_percent']]),
      },
    ];
    // Keep independent translation and publication diagnostics; Fast/legacy Deep
    // are not current two-stage semantic stages.
    const auxiliary=statisticsSections({...status,deep_two_stage_site_contract:null}).slice(3);
    return sections.concat(auxiliary);
  }

  function field(status,key){
    if(!status||!Object.prototype.hasOwnProperty.call(status,key))return null;
    const value=status[key];
    if(value===null||typeof value==='boolean')return value;
    const number=Number(value);
    return Number.isFinite(number)?number:value;
  }
  function formatLastWriteAt(value){
    if(value===null||value===undefined||value==='')return 'ещё не было записей';
    const date=new Date(value);
    if(Number.isNaN(date.getTime()))return 'ещё не было записей';
    return date.toLocaleString('ru-RU',{dateStyle:'short',timeStyle:'short'});
  }
  function profileVersionDate(value){
    if(!value||typeof value!=='string')return 'Дата версии профиля неизвестна';
    const date=new Date(value);
    if(Number.isNaN(date.getTime()))return 'Дата версии профиля неизвестна';
    return date.toLocaleString('ru-RU',{timeZone:'UTC',dateStyle:'short',timeStyle:'short'})+' UTC';
  }
  function deepHistoryStatisticsSection(status){
    if(status.deep_completed_history_contract!=='PROGRESSIVE-DEEP-COMPLETED-HISTORY-V1')return [];
    const current=status.deep_current_profile_content_version_id;
    const dates=profileVersionDate(status.deep_current_profile_version_at_utc);
    const versions=status.deep_profile_version_unique_game_counts||{};
    const versionRows=Object.entries(versions).sort(([a],[b])=>a.localeCompare(b)).map(([name,value],i)=>{
      const isCurrent=name===current;
      const known=/^[a-f0-9]{64}$/.test(name);
      return {
        key:'deep_profile_version_'+i,
        label:isCurrent?'Текущая версия · '+name.slice(0,10):
          known?'Прошлая версия · '+name.slice(0,10):
          'Историческая версия · привязка профиля не подтверждена ('+(i+1)+')',
        value:field(versions,name),
      };
    });
    const rows=[
      ['Всего игр в текущей области','deep_current_version_target'],
      ['Актуальный успешный Deep','deep_current_version_completed_count'],
      ['Есть только устаревший успешный Deep','deep_historical_only_not_current_compatible_count'],
      ['Никогда не было успешного Deep','deep_never_completed_count'],
      ['Осталось до актуального Deep','deep_current_version_remaining_count'],
    ].map(([label,key])=>({label,key,value:field(status,key)}));
    rows.push({label:'Дата изменения текущего профиля',key:'deep_current_profile_version_at_utc',
      value:dates});
    return [{
      key:'deep_history',title:'История глубоких разборов',
      scopeLabel:'Игр в текущем Deep-охвате',
      denominator:field(status,'deep_current_version_target'),
      showLastWrite:false,lastWriteAtUtc:null,
      rows:rows.concat(versionRows),
      note:'Устаревший разбор можно прочитать в карточке, но он не заменяет актуальный и не участвует в баллах или рейтинге. '+
        'Каждая версия учитывает уникальные игры; одна игра может быть в нескольких версиях, поэтому суммировать строки версий нельзя. '+
        'Историческая версия без подтверждённого содержания профиля не считается текущей. Даты берутся только из проверенной Git-истории; без подтверждения показывается «Дата версии профиля неизвестна».',
    }];
  }
  function quarantineCategoryLabel(key){
    const labels={
      card_explanation:'Текст персонального объяснения',
      description:'Описание игры',
      grounded_negative:'Отображение персональных рисков',
      card_binding:'Карточка с неподтверждённой привязкой',
      giveaway_offer:'Предложение бесплатной раздачи',
    };
    return labels[String(key||'')]||'Другая локальная проблема';
  }
  function quarantineRows(status){
    const counts=(status&&status.site_quarantine_category_counts)||{};
    return Object.entries(counts)
      .filter(([,value])=>Number(value)>0)
      .sort(([a],[b])=>String(a).localeCompare(String(b),'ru'))
      .map(([key,value])=>({
        label:quarantineCategoryLabel(key),
        key:`site_quarantine_category_${key}`,
        value:Number(value),
      }));
  }
  function selectStatisticsStatus(visualStatus, siteDocument, visualContract, visualLiteActive=false){
    visualStatus=visualStatus||{};
    const current=(siteDocument&&siteDocument.processing_status)||null;
    // A validated active Lite status supersedes the older two-stage model.
    if(current&&current.deep_lite_active===true)return current;
    // Only the visual owns the two-stage cutover and its card projections.
    if(visualContract===TWO_STAGE_CONTRACT ||
       visualStatus.deep_two_stage_site_contract===TWO_STAGE_CONTRACT){
      return visualStatus;
    }
    // Deep Lite supersedes the archived Fast/Deep counters. If the optional
    // current status was omitted, never present old counters as Lite results.
    if(visualStatus.deep_lite_active===true||visualLiteActive){
      if(visualStatus.deep_lite_active===true)return visualStatus;
      return {...(current||visualStatus),deep_lite_active:true};
    }
    // The independently validated current-status projection has the whole
    // GitHub-owned Deep work scope, unlike a historic top-100 visual payload.
    // Do not mix its stage counters with old visual history counters.
    if(current &&
       current.deep_completed_history_contract==='PROGRESSIVE-DEEP-COMPLETED-HISTORY-V1' &&
       Number.isInteger(current.deep_total_current_coverage_target) &&
       current.deep_total_current_coverage_target===current.deep_current_version_target &&
       Number.isInteger(current.deep_current_version_completed_count)){
      return current;
    }
    return visualStatus;
  }
  function dossierV3Section(status){
    const p=status.dossier_v3_queue_progress;
    const keys=['total','today','fresh','refresh','missing','unconfirmed','ready','remaining'];
    const valid=p&&['available','partial'].includes(p.state)&&
      keys.every(k=>Number.isSafeInteger(p[k])&&p[k]>=0)&&
      (p.historical_bundle_reuse===undefined||(Number.isSafeInteger(p.historical_bundle_reuse)&&p.historical_bundle_reuse>=0))&&
      (p.historical_ordinary_reuse===undefined||(Number.isSafeInteger(p.historical_ordinary_reuse)&&p.historical_ordinary_reuse>=0))&&
      p.today+p.fresh+(p.historical_bundle_reuse??0)+(p.historical_ordinary_reuse??0)===p.ready&&p.ready+p.remaining===p.total&&
      p.refresh+p.missing+p.unconfirmed===p.remaining&&
      (p.review_category_pending===undefined||(Number.isSafeInteger(p.review_category_pending)&&
        p.review_category_pending>=0&&p.review_category_pending<=p.refresh+p.unconfirmed&&
        p.usable_dossier_count===p.ready+p.review_category_pending&&p.usable_dossier_count<=p.total))&&
      (p.state==='partial')===(p.unconfirmed>0);
    const rows=[
      ['Исследованы сегодня','today'],
      ['Актуальные досье прошлых дней','fresh'],
      ...(p?.historical_bundle_reuse?[['Сохранённые досье игр из наборов','historical_bundle_reuse']]:[]),
      ...(p?.historical_ordinary_reuse?[['Сохранённые досье обычных игр','historical_ordinary_reuse']]:[]),
      ['Требуют актуализации','refresh'],
      ['Требуют первого исследования','missing'],
    ].map(([label,key])=>({label,key,value:valid?p[key]:null,
      percent:valid&&p.total>0?p[key]/p.total*100:0}));
    return {
      key:'dossier',title:'Подготовка досье V3',scopeLabel:'Уникальных игр в дневном списке',
      denominator:valid?p.total:null,rows,
      lastWriteAtUtc:status.dossier_v3_last_current_accept_at_utc??status.dossier_v3_last_any_accept_at_utc??null,
      showLastWrite:status.dossier_v3_observability==='available',
      dossierProgress:true,
      totals:valid?[
        {label:p.review_category_pending?'Не требуется новый разбор':'Фактически готово',value:p.ready,percent:p.total?p.ready/p.total*100:0},
        {label:'Осталось исследовать',value:p.remaining,percent:p.total?p.remaining/p.total*100:0},
        ...(p.review_category_pending?[{label:'Досье доступны, включая ожидающие обновления',value:p.usable_dossier_count,percent:p.total?p.usable_dossier_count/p.total*100:0}]:[]),
      ]:[],
      note:!valid?'Актуальная подтверждённая статистика ещё не опубликована.':
        p.unconfirmed?'Ожидают подтверждения или проверки: '+p.unconfirmed+'. В готовые не включены.':
        p.total===0?'В текущей области нет игр.':null,
    };
  }
  // Display only: the producer defines completed = fit + not_fit;
  // insufficient is already included in remaining, never an extra segment.
  function deepLiteProgress(section){
    const count=value=>Number.isSafeInteger(value)&&value>=0;
    const total=section.denominator;
    const rows=section.rows;
    const byKey=key=>rows.find(row=>row.key==='deep_lite_'+key+'_count');
    const completed=byKey('completed'),remaining=byKey('remaining');
    const fit=byKey('fit'),notFit=byKey('not_fit');
    const coherent=count(total)&&count(completed.value)&&count(remaining.value)&&
      completed.value+remaining.value===total;
    const outcomes=coherent&&count(fit.value)&&count(notFit.value)&&
      fit.value+notFit.value===completed.value;
    const percent=value=>coherent&&total>0&&count(value)?value/total*100:null;
    const legend=outcomes?[fit,notFit,remaining]:coherent?[completed,remaining]:[];
    const displayed=new Set([completed.key,remaining.key,...legend.map(row=>row.key)]);
    return {...section,deepLiteProgress:true,
      legendRows:legend.map(row=>({...row,percent:percent(row.value)})),
      totals:[completed,remaining].map(row=>({...row,percent:percent(row.value)})),
      detailRows:rows.filter(row=>!displayed.has(row.key)),
    };
  }
  function statisticsSections(status){
    status=status||{};
    if(status.deep_lite_active===true){
      const sections=statisticsSections({...status,deep_lite_active:false,deep_two_stage_site_contract:null});
      const game=status.deep_lite_game_statistics||{};
      const value=key=>key==='deep_lite_last_intake_rejected_count'?status[key]:
        game.state==='available'?game[key.slice('deep_lite_'.length)]:null;
      const liteCount=key=>Number.isSafeInteger(value(key))&&value(key)>=0?value(key):null;
      const available=liteCount('deep_lite_total_current_scope')!==null;
      const lite={
        key:'deep_lite',
        title:'Deep Lite — персональный разбор',
        showLastWrite:available,
        lastWriteAtUtc:available?(game.last_write_at_utc??null):null,
        scopeLabel:'Уникальных игр в актуальной области разбора',
        denominator:liteCount('deep_lite_total_current_scope'),
        rows:[
          ['Окончательно разобрано','deep_lite_completed_count'],
          ...(Number.isInteger(liteCount('deep_lite_sale_protected_count'))?[['Актуальны на текущую скидку при смене профиля','deep_lite_sale_protected_count']]:[]),
          ...(Number.isInteger(liteCount('deep_lite_retained_history_count'))?[['Использованы сохранённые разборы без повторного анализа','deep_lite_retained_history_count']]:[]),
          ...(Number.isInteger(liteCount('deep_lite_sale_unknown_count'))?[['Ожидают подтверждения периода скидки','deep_lite_sale_unknown_count']]:[]),
          ...(Number.isInteger(liteCount('deep_lite_provisional_fit_count'))?[['С прежней положительной оценкой','deep_lite_provisional_fit_count'],['С прежним отрицательным вердиктом','deep_lite_provisional_not_fit_count']]:[]),
          ['Подходит','deep_lite_fit_count'],
          ['Не подходит','deep_lite_not_fit_count'],
          ['Недостаточно данных','deep_lite_insufficient_count'],
          ['Осталось до окончательного разбора','deep_lite_remaining_count'],
          ['Готово к ручному разбору','deep_lite_ready_count'],
          ['Отклонённых записей в последнем приёме','deep_lite_last_intake_rejected_count'],
        ].map(([label,key])=>({label,key,value:liteCount(key)})),
        note:!available?'Подтверждённая статистика по уникальным играм недоступна; счётчики предложений не подставляются.'
          :[
            Number.isInteger(liteCount('deep_lite_retained_history_count'))?'Сохранённые разборы сохраняют исходный профиль, досье и оценку; повторный анализ назначается только по утверждённым правилам.':Number.isInteger(liteCount('deep_lite_sale_protected_count'))?'Учитываются принятые результаты с действующим досье: по текущему профилю или защищённые на период подтверждённой скидки.':'Учитываются только принятые результаты, совместимые с текущими досье и профилем.',
            'Dossier V3 фиксирует дневной список, Deep Lite учитывает текущую область предложений. Повторные AppID считаются один раз.',
            game.unresolved_offer_count?'Предложений без подтверждённых игровых AppID: '+game.unresolved_offer_count+'. В число игр не входят.':'',
            game.queue_current===false?'Подготовленная очередь ещё не соответствует текущему снимку; её размер не подтверждён.':'',
            status.deep_lite_last_intake_stale_batch===true?'Последний пакет отклонён как устаревший или некорректный. Его оценки не попали в ленту.':'',
          ].filter(Boolean).join(' '),
      };
      const currentDossier=dossierV3Section(status);
      return [currentDossier,deepLiteProgress(lite),
        ...sections.filter(section=>['translation','publication','offers'].includes(section.key))];
    }
    if(status.deep_two_stage_site_contract===TWO_STAGE_CONTRACT){
      return twoStageStatisticsSections(status);
    }
    return [
      {
        key:'fast',
        title:'Быстрый разбор',
        lastWriteAtUtc:status.fast_last_write_at_utc??null,
        scopeLabel:'Всего игр для быстрого разбора',
        denominatorKey:'fast_total_current_scope',
        denominator:field(status,'fast_total_current_scope'),
        rows:[
          ['Обработано','fast_attempted_count'],
          ['Завершено: подходит','fast_completed_fit_count'],
          ['Завершено: не подходит','fast_completed_not_fit_count'],
          ['Не удалось сделать вывод','fast_incomplete_count'],
          ['Ошибки','fast_error_count'],
          ['Не требовался: есть готовый глубокий разбор','fast_skipped_due_to_authoritative_deep_count'],
          ['Осталось','fast_remaining_count'],
        ].map(([label,key])=>({label,key,value:field(status,key)})),
        note:'«Обработано» — быстрый разбор запускался для этого числа игр. Это сумма завершённых «подходит» и «не подходит», случаев «не удалось сделать вывод» и ошибок. «Не удалось сделать вывод» означает, что надёжных данных для итога не хватило; «Ошибка» — технический или некорректный результат.',
      },
      status.dossier_v3_observability==='available'?dossierV3Section(status):{
        key:'dossier',title:'Подготовка досье (V2)',
        lastWriteAtUtc:status.dossier_last_write_at_utc??null,
        scopeLabel:'Всего игр для подготовки досье',
        denominatorKey:'dossier_total_current_scope',
        denominator:field(status,'dossier_total_current_scope'),
        rows:[
          ['Готово','dossier_accepted_count'],
          ['Ожидает','dossier_pending_count'],
          ['Требует восстановления','dossier_failed_or_recovery_count'],
        ].map(([label,key])=>({label,key,value:field(status,key)})),
        note:'Здесь показаны показатели старого механизма V2; они не описывают принятые результаты Dossier V3.',
      },
      {
        key:'deep',
        title:'Глубокий разбор',
        lastWriteAtUtc:status.deep_last_write_at_utc??null,
        scopeLabel:'Всего игр для глубокого разбора',
        denominatorKey:'deep_total_current_coverage_target',
        denominator:field(status,'deep_total_current_coverage_target'),
        rows:[
          ['Окончательно разобрано','deep_authoritative_completed_count'],
          ['Завершено: подходит','deep_completed_fit_count'],
          ['Завершено: не подходит','deep_completed_not_fit_count'],
          ['Не удалось завершить / требуется восстановление','deep_incomplete_or_recovery_count'],
          ['Ждёт досье','deep_waiting_for_dossier_count'],
          ['Готово к разбору / ожидает','deep_ready_or_pending_count'],
          ['Осталось до окончательного разбора','deep_remaining_until_all_authoritative_count'],
        ].map(([label,key])=>({label,key,value:field(status,key)})),
        note:'«Окончательно разобрано» — глубокий разбор завершён с итогом «подходит» или «не подходит».',
      },
      ...deepHistoryStatisticsSection(status),
      {
        key:'translation',
        title:'Переводы описаний',
        showLastWrite:false,
        lastWriteAtUtc:null,
        scopeLabel:'Игр без перевода:',
        denominatorKey:'untranslated_game_count',
        denominator:field(status,'untranslated_game_count'),
        rows:[
          {
            label:'На диагностике перевода',
            key:'translation_diagnostic_count',
            value:field(status,'translation_diagnostic_count'),
          },
          {
            label:'Последний успешный перевод',
            key:'last_successful_translation_at_utc',
            value:formatLastWriteAt(status.last_successful_translation_at_utc??null),
          },
          {
            label:'Последняя попытка перевода',
            key:'last_translation_attempt_at_utc',
            value:formatLastWriteAt(status.last_translation_attempt_at_utc??null),
          },
        ],
        note:'Игры на диагностике перевода не возвращаются автоматически в обычную очередь перевода. Игры без перевода остаются видимыми и учитываются отдельно; отсутствие перевода не останавливает публикацию.',
      },
      {
        key:'publication',
        title:'Диагностика публикации',
        lastWriteAtUtc:status.site_status_generated_at_utc??null,
        scopeLabel:'Ожидает исправления или диагностики',
        denominatorKey:'site_quarantine_pending_count',
        denominator:field(status,'site_quarantine_pending_count'),
        rows:quarantineRows(status),
        note:'Локальная проблема одной карточки или текста изолируется и не должна останавливать обновление остальных актуальных данных сайта.',
      },
      ...(Number.isInteger(status.visible_paid_offer_count) ? [{
        key:'offers',
        title:'Отбор скидок Steam',
        lastWriteAtUtc:null,
        scopeLabel:'Опубликовано предложений из лучших 100',
        denominatorKey:'visible_paid_offer_count',
        denominator:field(status,'visible_paid_offer_count'),
        rows:[
          ['Подходящие предложения до ограничения','ranked_internal_paid_offer_count'],
          ['Не вошли в видимую сотню','hidden_below_visible_line_count'],
          ['Проверено строк Steam','paid_source_rows_seen'],
          ['Не прошли минимальную скидку 50%','paid_source_removed_discount_below_50'],
          ['Отсеяны по слабому сигналу','paid_source_removed_obscure_low_signal'],
          ['Осталось после первичных фильтров','paid_source_unique_eligible_after_partition_dedupe'],
          ['Подходящие базовые игры','paid_source_eligible_suitable_base_games'],
          ['Связанных DLC проверено','paid_source_dlc_identified_from_admitted_bases'],
          ['DLC соответствуют цене и скидке','paid_source_dlc_admitted_after_price_discount'],
          ['Скидочных наборов найдено','paid_source_bundle_offers_surviving_cheap_gate'],
          ['Содержимое наборов подтверждено','paid_source_bundle_contents_resolved'],
          ['Семейств предложений сформировано','paid_source_family_resolved_offers'],
        ].filter(([,key])=>Number.isInteger(status[key]))
          .map(([label,key])=>({label,key,value:field(status,key)})),
        note:'Ограничение до 100 применяется только к показу после итоговой сортировки. Остальные подходящие игры остаются в области глубокого разбора.',
      }] : []),
    ];
  }

  return {CATALOG_SORTS,catalogSortOptions,currentPersonalScore,personalScoreLabel,catalogSortMode,catalogCanonicalPosition,catalogMetric,sortCatalog,catalogSortHint,catalogMetricLabel,tierOf,rankingStageOf,rankingStageRank,urgencyOf,stageScore,compareGames,parseVerifiedPurchasePayload,selectCatalogItems,purchaseRankingStatus,sortItems,saleEndTimeMs,hasKnownExpiredSale,filterActiveSaleItems,cursorForVisibleIds,stageIndicators,formatLastWriteAt,quarantineRows,selectStatisticsStatus,statisticsSections};
});

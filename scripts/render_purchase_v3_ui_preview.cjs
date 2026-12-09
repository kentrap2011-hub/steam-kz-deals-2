/* Build a standalone offline preview from the validated producer artifact. */
const fs=require('node:fs');
const path=require('node:path');
const assert=require('node:assert/strict');
const ui=require('../web/purchase-v3-ui.js');
const root=path.resolve(__dirname,'..');
function render(doc){
  const css='*{box-sizing:border-box}body{margin:0;background:#11161e;color:#e5e9ef;font:15px/1.5 system-ui,sans-serif}.v3-list{max-width:760px;margin:auto;padding:16px}.v3-card{background:#1b2430;border:1px solid #354454;border-radius:12px;padding:18px;margin:12px 0}.v3-head{display:flex;justify-content:space-between;align-items:flex-start;gap:12px}h1{font-size:24px}h2{font-size:19px;margin:4px 0;overflow-wrap:anywhere}.v3-muted{color:#aab8c9;font-size:13px}.v3-price{font-size:23px;font-weight:650;margin-top:12px}.v3-price span{margin-left:8px}.v3-score{white-space:nowrap;color:#c3dfed}.v3-store{display:inline-block;background:#31465a;color:#fff;padding:9px 14px;border-radius:6px;text-decoration:none}a{color:#add7f6}details{border-top:1px solid #354454;margin-top:12px;padding-top:10px}summary{cursor:pointer;font-weight:600}.v3-factor{display:flex;justify-content:space-between;gap:12px;padding:6px 0}.v3-factor b{white-space:nowrap}li{margin:5px 0;overflow-wrap:anywhere}p{margin:8px 0}';
  return '<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; base-uri \'none\'; form-action \'none\'"><title>Новый рейтинг покупок — тестовый снимок</title><style>'+css+'</style></head><body>'+ui.previewHtml(doc)+'</body></html>';
}
function test(){
  const item={offer_id:'Bundle_20',rank:1,title:'<script>alert(1)</script>',price_status:'conditional_estimate',
    price_range_kzt:[90,91],price_rub:16.5,score:55,automatic_purchase_authorized:false,
    rarity_estimate:{status:'neutral_insufficient_history'},components:{rarity:5},
    content_inventory:[{title:'<img onerror=alert(1)>',ownership:'owned'}],
    content_alternatives:[{offer_id:'Sub_10',title:'Alternative',relationship:'partial_content_overlap',alternative_price_range_kzt:[100,100],visible:false,comparison_status:'conditional'}],
    purchase_alternatives:[{offer_id:'Sub_11',title:'Edition',price_range_kzt:[110,110]}]};
  const doc={mode:'inactive_purchase_ranking_preview',publication_allowed:false,
    external_lookup_allowed_in_ui:false,ranking_calculation_allowed_in_ui:false,item_count:1,items:[item]};
  const html=render(doc);
  assert.ok(html.includes('https://store.steampowered.com/bundle/20/'));
  assert.ok(html.includes('https://store.steampowered.com/sub/11/'));
  assert.ok(html.includes('90–91 ₸'));
  assert.ok(html.includes('Расчётная персональная цена'));
  assert.ok(html.includes('Нейтральная оценка'));
  assert.ok(html.includes('уже есть'));
  assert.ok(html.includes('&lt;script&gt;'));
  assert.ok(!html.includes('<script>')&&!html.includes('<img onerror='));
  assert.throws(()=>render({...doc,publication_allowed:true}));
  assert.throws(()=>render({...doc,items:[{...item,offer_id:'javascript:alert(1)'}]}));
  assert.throws(()=>render({...doc,items:[{...item,rank:2}]}));
  assert.throws(()=>render({...doc,item_count:2,items:[item,{...item,rank:2}]}));
  const source='2026-12-05T00:00:00Z';
  const now=Date.parse('2026-12-05T01:00:00Z');
  const catalog=require('../web/progressive-personalization-ui.js');
  const offer={...item,anchor_family_id:'game:20',store_url:'https://store.steampowered.com/bundle/20/',price_kzt:91,end_utc:'2026-12-05T05:00:00Z'};
  const card={id:'game:20',priority_rank:1,purchase_v3:offer,current_price_rub:offer.price_rub,current_price_kzt:91,sale_end_utc:offer.end_utc,web_url:offer.store_url};
  const v2=[{id:'game:10',priority_rank:1}];
  const payload={items:v2,source_mailing_updated_at_utc:source,purchase_v3_status:{status:'available'},
    purchase_v3_view:{...doc,items:[offer],catalog_items:[card],mode:'optional_purchase_ranking_v3',publication_allowed:true,
      canonical_v2_retained:true,source_mailing_updated_at_utc:source}};
  assert.deepEqual(catalog.selectCatalogItems(payload,now),[card]);
  assert.deepEqual(catalog.selectCatalogItems(payload,now+19*3600000),[]);
  assert.deepEqual(catalog.selectCatalogItems(payload,Date.parse(offer.end_utc)),[],'Valid V3 with every offer expired must stay empty, not fall back to V2');
  assert.deepEqual(catalog.selectCatalogItems({...payload,source_mailing_updated_at_utc:'other'},now),[]);
  assert.deepEqual(catalog.selectCatalogItems({...payload,purchase_v3_status:{status:'fallback_v2'}},now),[]);
  assert.deepEqual(catalog.selectCatalogItems({...payload,purchase_v3_view:{...payload.purchase_v3_view,catalog_items:[]}},now),[]);
  assert.deepEqual(catalog.selectCatalogItems({...payload,purchase_v3_view:{...payload.purchase_v3_view,catalog_items:[{...card,priority_rank:2}]}},now),[]);
  assert.deepEqual(catalog.selectCatalogItems(payload,now),[card]);
  assert.equal(catalog.catalogCanonicalPosition(card),1);
  assert.equal(catalog.catalogMetricLabel(card,'purchase'),'Покупка: 55/100');
  assert.equal(catalog.catalogMetricLabel(card,'total'),'Итог: 55/100');
  assert.match(catalog.catalogMetricLabel(card,'value'),/^≈ .* балла \/ 100 ₽$/);
  console.log('V3 UI preview tests passed');
}
if(require.main===module){
  test();
  const [input,output]=process.argv.slice(2);
  if(input||output){
    if(!input||!output)throw Error('input and output required');
    const dest=path.resolve(output);
    if(dest===root||dest.startsWith(root+path.sep))throw Error('preview output outside repository only');
    const doc=JSON.parse(fs.readFileSync(input,'utf8'));
    const html=render(doc);
    fs.writeFileSync(dest,html,{flag:'wx'});
    console.log('V3_UI_PREVIEW',JSON.stringify({cards:doc.item_count,bytes:Buffer.byteLength(html),publication_allowed:false}));
  }
}
module.exports={render,test};

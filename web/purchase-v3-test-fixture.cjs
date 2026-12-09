// Test-only adapter: synthetic queue rows are not production scoring evidence.
function withV3Fixture(payload,clock=Date.now()){
  const source=payload.source_mailing_updated_at_utc;
  const rows=[...payload.items].sort((a,b)=>a.priority_rank-b.priority_rank);
  // A valid empty visible catalogue can arise from complete expiry.
  if(!rows.length)rows.push({id:'synthetic-expired',priority_rank:1,sale_end_utc:new Date(clock-1).toISOString()});
  const offers=rows.map((g,i)=>({offer_id:'Sub_'+(i+1),anchor_family_id:g.id,rank:i+1,
    title:g.title||g.id,score:g.total_score??g.deterministic_purchase_score??0,
    price_status:'public_fixed_observation',price_rub:g.current_price_rub??100,price_kzt:500,
    end_utc:g.sale_end_utc??null,automatic_purchase_authorized:false,
    store_url:'https://store.steampowered.com/sub/'+(i+1)+'/'}));
  const cards=rows.map((g,i)=>({...g,priority_rank:i+1,current_price_rub:offers[i].price_rub,
    current_price_kzt:offers[i].price_kzt,sale_end_utc:offers[i].end_utc,web_url:offers[i].store_url,
    purchase_v3:{...offers[i]}}));
  return {...payload,purchase_v3_status:{status:'available',source_mailing_updated_at_utc:source},
    purchase_v3_view:{mode:'optional_purchase_ranking_v3',publication_allowed:true,canonical_v2_retained:true,
      source_mailing_updated_at_utc:source,item_count:offers.length,items:offers,catalog_items:cards}};
}
module.exports={withV3Fixture};

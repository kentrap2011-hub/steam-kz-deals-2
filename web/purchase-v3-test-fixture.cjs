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
// CI may check out only the PR merge commit. Resolve the one immutable
// incident snapshot in the same repository without changing workflows or
// relying on moving main. Full-depth/offline checkouts need no fetch.
function readVerifiedDec15Fixture(){
  const {execFileSync}=require('node:child_process');
  const assert=require('node:assert/strict');
  const cwd=require('node:path').resolve(__dirname,'..');
  const commit='f109fca29316b424d3e0cf03301fb31cd4b0b85d';
  const pin=commit+':data/production/visual/current.json';
  const run=args=>execFileSync('git',args,{cwd,encoding:'utf8',maxBuffer:16*1024*1024,timeout:60000,stdio:['ignore','pipe','pipe']});
  try{run(['cat-file','-e',pin])}catch{
    // Test-only bounded retrieval; the producer, deploy and browser never call this.
    run(['fetch','--no-tags','--no-recurse-submodules','--depth=1','origin',commit]);
  }
  assert.equal(run(['rev-parse','--verify',pin]).trim(),'b39b240af95c0900fe59b89913207fdee55770d6');
  return run(['show',pin]);
}
module.exports={withV3Fixture,readVerifiedDec15Fixture};

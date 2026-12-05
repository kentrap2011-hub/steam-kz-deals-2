"""Opt-in integration adapter: reuse one existing collector's public requests.

No account identifiers are transmitted. No extra regular-price polling.
The default V2 producer and production output paths are unchanged.
"""
import json
from collections import Counter
from pathlib import Path
import build_fixed_package_purchase_options as store
import collect_purchase_offer_v3_shadow as discovery
import purchase_offer_model_v3_shadow as model
import purchase_ownership_evidence_v3 as ownership


class SharedFetch:
    """Cache by exact StoreBrowse item type/ID, including confirmed omissions.

    Only successful HTTP responses populate cache; failures propagate.
    Ambiguous duplicate or wrong-identity rows are not reusable.
    """
    kinds={'appid':0,'packageid':1,'bundleid':2}
    def __init__(self,fetch):
        self.fetch=fetch
        self.cache={}
        self.requests=Counter()
        self.ids=Counter()
        self.reused=0
        self.phase='existing_fixed_collection'

    def prefetch(self, requests):
        """Pack only missing identities into full batches; preserve cached omissions."""
        missing=[]
        seen=set()
        for row in requests:
            key=next(iter(row.items()))
            if key not in self.cache and key not in seen:
                missing.append(row)
                seen.add(key)
        for start in range(0,len(missing),store.BATCH_SIZE):
            self(missing[start:start+store.BATCH_SIZE])

    def __call__(self,batch):
        keys=[]
        for row in batch:
            if len(row)!=1:
                raise ValueError('one exact item identity required')
            kind,pid=next(iter(row.items()))
            if kind not in self.kinds or type(pid) is not int or pid<=0:
                raise ValueError('invalid StoreBrowse identity')
            keys.append((kind,pid))
        if len(set(keys))!=len(keys):
            raise ValueError('duplicate requested identity')
        missing=[k for k in keys if k not in self.cache]
        self.reused+=len(keys)-len(missing)
        if missing:
            self.requests[self.phase]+=1
            self.ids[self.phase]+=len(missing)
            response=self.fetch([{k:v} for k,v in missing])
            reverse={v:k for k,v in self.kinds.items()}
            rows={}
            for item in response:
                key=(reverse.get(item.get('item_type',0)),item.get('id'))
                if key not in missing or key in rows:
                    raise ValueError('ambiguous StoreBrowse response identity')
                rows[key]=item
            self.cache.update({k:rows.get(k) for k in missing})
        return [self.cache[k] for k in keys if self.cache[k] is not None]


def compact_sale_snapshot(public,personal,owner_doc,source):
    """Daily observations for the same payable bundle series; no normal-price rows."""
    owner=ownership.shadow_ownership(owner_doc)
    as_of=model.timestamp(personal.get('observed_at_utc'))
    offers,_,_=model.combined_current_offers(public,personal,{},as_of,owner)
    entries={}
    for offer in offers.values():
        if not offer.get('conditional_bundle_price') or offer['discount_percent']<=0:
            continue
        key=model.rarity_archive_key(offer)
        entries[key]={'offer_id':offer['id'],'entitlement_ids':offer['entitlement_ids'],
            'paid_entitlement_ids':offer['paid_entitlement_ids'],'paid_package_ids':offer['paid_package_ids'],
            'account_binding':offer['account_binding'],'price_basis':'conditional_estimate_upper_kzt',
            'final_kzt':offer['final_kzt'],'discount_percent':offer['discount_percent'],
            'discount_end_utc':offer.get('end_utc')}
    return {'schema_version':1,'status':'complete','classification_complete':True,
            'country_code':'KZ','source_mailing_updated_at_utc':source,
            'observed_at_utc':as_of.isoformat(),'ownership_observed_date':owner['observed_date'],
            'entries':entries,'absence_is_unknown':True,'price_status':'conditional_estimate'}


def extend_existing_collection(appids, package_ids, cache, out_dir, source, *, optimized_only=False):
    """Called after the original fixed collector has completed its own fetches."""
    out_dir=Path(out_dir).resolve()
    root=Path(__file__).resolve().parents[1]
    if out_dir.is_relative_to(root):
        raise ValueError('shadow outputs must remain outside repository')
    if not source or not model.timestamp(source):
        raise ValueError('missing source binding')
    owner_doc=model.load(root/'config/steam_owned_library.json')
    cache.phase='incremental_bundle_collection'
    public=discovery.collect(appids,fetch=cache,direct_keys=['Sub_'+str(x) for x in package_ids])
    cap=model.load(root/'config/mailing_policy.json')['visible_paid_publication']['maximum_current_paid_price_kzt']
    if optimized_only:
        personal=ownership.repository_bundle_diagnostic(owner_doc,public,cache,budget_cap_kzt=cap)
        return write_collection_outputs(public,personal,owner_doc,source,cache,out_dir,
            {'mode':'actual_optimized_collection','budget_cap_kzt':cap,
             'pruned_bundles':personal['early_budget_pruned_count'],
             'pruned_observations_not_retained_in_future_optimized_mode':True})
    # Full audit collects the baseline once. Re-run the optimized selection
    # against those exact same bytes, counting simulated misses without HTTP.
    initial_cache=dict(cache.cache)
    before_requests=cache.requests.copy()
    before_ids=cache.ids.copy()
    personal=ownership.repository_bundle_diagnostic(owner_doc,public,cache)
    def offline_fetch(batch):
        keys=[next(iter(row.items())) for row in batch]
        if any(key not in cache.cache for key in keys):
            raise ValueError('counterfactual tried unobserved request')
        return [cache.cache[k] for k in keys if cache.cache[k] is not None]
    simulated=SharedFetch(offline_fetch)
    simulated.cache.update(initial_cache)
    simulated.phase=cache.phase
    optimized=ownership.repository_bundle_diagnostic(owner_doc,public,simulated,budget_cap_kzt=cap)
    full_by_id={r['id']:r for r in personal['rows']}
    opt_by_id={r['id']:r for r in optimized['rows']}
    if set(full_by_id)!=set(opt_by_id):
        raise ValueError('optimization changed candidate accounting')
    excluded=[]
    for key,row in opt_by_id.items():
        original=full_by_id[key]
        if row['conditional_estimate']['status']=='provably_over_budget_no_owned_component':
            estimate=original['conditional_estimate']
            if estimate['status']=='estimated_not_checkout_verified' and max(estimate['estimates_kzt'])<=cap:
                raise ValueError('optimization lost within-budget offer '+key)
            excluded.append(key)
        elif row!=original:
            raise ValueError('optimization altered retained bundle evidence '+key)
    savings={'mode':'same_response_counterfactual_no_extra_network',
             'budget_cap_kzt':cap,'pruned_bundles':len(excluded),
             'full_component_stage_http_batches':cache.requests[cache.phase]-before_requests[cache.phase],
             'optimized_component_stage_http_batches':simulated.requests[cache.phase],
             'full_component_stage_unique_ids':cache.ids[cache.phase]-before_ids[cache.phase],
             'optimized_component_stage_unique_ids':simulated.ids[cache.phase],
             'lost_within_budget_offers':0,'retained_evidence_exact_match':True,
             'pruned_observations_not_retained_in_future_optimized_mode':True}
    # Use the same comparison clock; do not make a synthetic second live quote.
    optimized['observed_at_utc']=personal['observed_at_utc']
    with (out_dir/'purchase-model-v3-optimized-personal-bundles.json').open('x',encoding='utf-8') as fp:
        json.dump(optimized,fp,ensure_ascii=False,separators=(',',':'))
    return write_collection_outputs(public,personal,owner_doc,source,cache,out_dir,savings)


def write_collection_outputs(public,personal,owner_doc,source,cache,out_dir,savings):
    sales=compact_sale_snapshot(public,personal,owner_doc,source)
    metrics={'source_mailing_updated_at_utc':source,'requests_by_phase':dict(cache.requests),
             'unique_requested_ids_by_phase':dict(cache.ids),'reused_item_reads':cache.reused,
             'sale_bundle_series':len(sales['entries']),'optimization_audit':savings,'regular_price_polling_added':False,
             'production_publication_allowed':False}
    for name,value in [('public-bundles',public),('personal-bundles',personal),
                       ('bundle-sale-observations',sales),('collection-metrics',metrics)]:
        path=out_dir/('purchase-model-v3-'+name+'.json')
        with path.open('x',encoding='utf-8') as fp:
            json.dump(value,fp,ensure_ascii=False,separators=(',',':'))
    print('BUDGET_OPTIMIZATION_AUDIT',json.dumps(savings))
    print('SHARED_COLLECTION',json.dumps(metrics))
    return metrics

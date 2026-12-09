"""Explicit read-only Steam KZ purchase-offer evidence discovery.

Not a scheduled job and not wired to active production. Never labels an
anonymous StoreBrowse quote as an account-specific payable price.
"""
import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path
import build_fixed_package_purchase_options as store_api
import purchase_offer_model_v3_shadow as model


def options(item):
    rows = item.get('purchase_options') or []
    best = item.get('best_purchase_option')
    if isinstance(best, dict):
        rows = [*rows, best]
    return [x for x in rows if isinstance(x,dict)]


def discover(app_items):
    sources = {}
    for item in app_items:
        if item.get('item_type',0) != 0 or not item.get('id'):
            raise ValueError('invalid app item identity')
        for opt in options(item):
            for field,prefix in [('packageid','Sub_'),('bundleid','Bundle_')]:
                value = opt.get(field)
                if str(value).isdigit() and int(value)>0:
                    key = prefix+str(value)
                    sources.setdefault(key,set()).add(str(item['id']))
    return sources


def normalize(item, key, observed):
    is_bundle = key.startswith('Bundle_')
    field = 'bundleid' if is_bundle else 'packageid'
    pid = int(key.split('_')[1])
    if item.get('item_type') != (2 if is_bundle else 1) or item.get('id') != pid:
        raise ValueError('wrong offer identity: '+key)
    exact = [o for o in options(item) if str(o.get(field)) == str(pid)]
    prices = {store_api.final_kzt(x) for x in exact}
    if not exact or len(prices)!=1 or None in prices or next(iter(prices))<=0:
        return {'id':key,'status':'exact_public_price_unverified'}
    opt = exact[0]
    originals = [o.get('original_price_in_cents') for o in exact]
    members = store_api.all_included_appids(item)
    # StoreBrowse can expose nested included packages; preserve their IDs and
    # flag incomplete coverage unless the underlying entitlement rows exist.
    nested = (item.get('included_items') or {}).get('included_packages') or []
    nested_ids = []
    unresolved_nested = False
    for package in nested:
        if not isinstance(package,dict):
            unresolved_nested = True
            continue
        sub = package.get('id') or package.get('packageid')
        if sub:
            nested_ids.append(str(sub))
        package_members = store_api.all_included_appids(package)
        if not package_members:
            unresolved_nested = True
        members = sorted(set(members)|set(package_members))
    end_values = [int(x.get('discount_end_date') or 0) for x in opt.get('active_discounts') or []
                  if int(x.get('discount_end_date') or 0)>0]
    return {'id':key,'title':item.get('name') or opt.get('purchase_option_name'),
            'status':'public_observation_only','source':'IStoreBrowseService/GetItems KZ anonymous',
            'observed_at_utc':observed.isoformat(),'public_final_kzt':next(iter(prices)),
            **({'public_original_price_in_cents': originals[0] if all(type(v) is int and v == originals[0] and v / 100 >= next(iter(prices)) for v in originals) else None} if not is_bundle else {}),
            'discount_percent':opt.get('discount_pct'),'entitlement_ids':[str(x) for x in members],
            'nested_package_ids':nested_ids,'membership_requires_review':not members or unresolved_nested,
            'end_utc':datetime.fromtimestamp(min(end_values),tz=timezone.utc).isoformat() if end_values else None,
            'pricing_mode':('must_purchase_together' if opt.get('must_purchase_as_set') is True else
                            'complete_the_set' if opt.get('must_purchase_as_set') is False else 'unknown') if is_bundle else 'fixed_sub',
            'bundle_discount_pct':opt.get('bundle_discount_pct') if is_bundle else None,
            'purchase_option_fields':sorted(opt.keys()) if is_bundle else [],
            'account_quote_verified':False,
            'requires_account_quote':is_bundle,
            'eligible_for_frozen_replay':False}


def collect(appids, fetch=store_api.fetch_raw_batch, direct_keys=()):
    app_items = []
    for start in range(0,len(appids),store_api.BATCH_SIZE):
        batch = appids[start:start+store_api.BATCH_SIZE]
        items = fetch([{'appid':x} for x in batch])
        if {int(x.get('id') or 0) for x in items if x.get('item_type',0)==0} != set(batch):
            raise ValueError('incomplete app discovery batch')
        app_items.extend(items)
    sources = discover(app_items)
    for key in direct_keys:
        if model.canonical_key(key):
            sources.setdefault(key,set())
    keys = sorted(sources)
    rows,missing = [],[]
    observed = datetime.now(timezone.utc)
    for start in range(0,len(keys),store_api.BATCH_SIZE):
        batch=keys[start:start+store_api.BATCH_SIZE]
        requests=[{('bundleid' if k.startswith('Bundle_') else 'packageid'):int(k.split('_')[1])} for k in batch]
        items=fetch(requests)
        returned={}
        for item in items:
            kind=item.get('item_type')
            if kind not in {1,2} or not item.get('id'):
                continue
            key=('Bundle_' if kind==2 else 'Sub_')+str(item['id'])
            if key in batch:
                if key in returned:
                    raise ValueError('duplicate offer item '+key)
                returned[key]=item
        for key in batch:
            if key not in returned:
                missing.append(key)
            else:
                r=normalize(returned[key],key,observed)
                r['source_appids']=sorted(sources[key],key=int)
                rows.append(r)
    return {'schema_version':1,'country_code':'KZ','status':'public_discovery_only',
            'observed_at_utc':observed.isoformat(),'source_app_count':len(appids),
            'discovered_offer_count':len(keys),'missing_offer_ids':missing,'public_offer_observations':rows,
            'dynamic_account_quotes':0,'not_frozen_replay_evidence':True}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',required=True)
    parser.add_argument('--appids',help='optional comma-separated bounded diagnostic; omit for current source scope')
    args=parser.parse_args()
    out=Path(args.output).resolve()
    root=Path.cwd().resolve()
    if out.is_relative_to(root/'data') or out.is_relative_to(root/'web'):
        raise SystemExit('diagnostic output must not overwrite production')
    if args.appids:
        appids=sorted(set(int(x) for x in args.appids.split(',')))
        direct=[]
    else:
        snapshot=model.load('data/production/pre_ai/store_snapshot.json')
        appids=sorted({int(k[4:]) for k in snapshot['entries'] if k.startswith('App_') and k[4:].isdigit()})
        direct=[k for k in snapshot['entries'] if model.canonical_key(k)]
    report=collect(appids,direct_keys=direct)
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k!='public_offer_observations'},ensure_ascii=False))
    bundles=[r for r in report['public_offer_observations'] if r['id'].startswith('Bundle_')]
    print('PUBLIC_BUNDLE_COUNTS',json.dumps({'bundle_count':len(bundles),'with_price':sum(r.get('status')=='public_observation_only' for r in bundles),
        'with_known_pricing_mode':sum(r.get('pricing_mode') in {'must_purchase_together','complete_the_set'} for r in bundles),
        'exact_membership_without_review':sum(r.get('membership_requires_review') is False for r in bundles)},ensure_ascii=False))
    print('TRINE_PUBLIC_BUNDLES',json.dumps([r for r in bundles if r['id'] in {'Bundle_12292','Bundle_12293','Bundle_12294'}],ensure_ascii=False))


if __name__=='__main__':
    main()

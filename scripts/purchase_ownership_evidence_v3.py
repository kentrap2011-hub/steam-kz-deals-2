"""Public Steam library availability probe and local owner manifest validator.

Never requests passwords, cookies or API keys. Only aggregate availability
is written by CI; no public library list or account credential is printed.
A user may supply an explicit owner-confirmed entitlement manifest locally.
"""
import argparse
import json
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from datetime import datetime, timezone
import purchase_offer_model_v3_shadow as model


def parse_public_library(raw):
    try:
        root=ET.fromstring(raw)
    except ET.ParseError:
        return {'status':'not_public_xml_or_unavailable','game_count':None}
    if root.tag!='gamesList' or root.find('error') is not None:
        return {'status':'not_public_xml_or_unavailable','game_count':None}
    games=root.find('games')
    if games is None:
        return {'status':'not_public_xml_or_unavailable','game_count':None}
    rows=games.findall('game')
    appids=[x.findtext('appID') for x in rows]
    if any(not a or not a.isdigit() or int(a)<=0 for a in appids):
        return {'status':'malformed_public_library','game_count':None}
    return {'status':'public_game_list_available','game_count':len(set(appids)),
            'not_complete_entitlement_ledger':True}


def public_probe(profile):
    url=profile['sources']['steam']['profile'].rstrip('/')+'/games/?tab=all&xml=1'
    if not url.startswith('https://steamcommunity.com/'):
        raise ValueError('invalid canonical Steam community profile URL')
    req=urllib.request.Request(url,headers={'User-Agent':'steam-kz-deals/1.0','Accept':'application/xml,text/html'})
    try:
        with urllib.request.urlopen(req,timeout=20) as r:
            return parse_public_library(r.read(4_000_000))
    except Exception as exc:
        return {'status':'public_library_request_failed','error_type':type(exc).__name__,'game_count':None}


def owner_manifest(doc):
    """Only explicit owner-confirmed facts; a games view is not proof of DLC coverage."""
    if (doc.get('source')!='owner_confirmed_entitlement_export' or not doc.get('account_binding')
            or not model.timestamp(doc.get('observed_at_utc'))):
        raise ValueError('missing owner-confirmed source, account binding or observation time')
    raw=doc.get('owned_appids')
    if not isinstance(raw,list) or len(model.ids(raw))!=len(set(map(str,raw))):
        raise ValueError('invalid app ids')
    complete=doc.get('base_games_complete') is True and doc.get('dlc_complete') is True
    return {'source':doc['source'],'account_binding':doc['account_binding'],
            'observed_at_utc':doc['observed_at_utc'],'owned_appids':sorted(model.ids(raw),key=int),
            'complete':complete,'base_games_complete':doc.get('base_games_complete') is True,
            'dlc_complete':doc.get('dlc_complete') is True}



def import_store_userdata(doc, *, complete=False):
    """Minimize owner export in memory. Do not copy wishlist, profile or credentials."""
    def read_ids(key, allow_zero=False):
        rows = doc.get(key)
        if not isinstance(rows, list) or not rows:
            raise ValueError('missing ownership array: '+key)
        if any(type(x) is not int or x < (0 if allow_zero else 1) for x in rows):
            raise ValueError('invalid ownership array: '+key)
        if len(set(rows)) != len(rows):
            raise ValueError('duplicate ownership ids')
        return frozenset(x for x in rows if x)
    return {'apps':read_ids('rgOwnedApps'), 'packages':read_ids('rgOwnedPackages',True),
            'complete':complete is True}


def package_state(row, owned):
    members = row['appids']
    if row['packageid'] in owned['packages'] or members <= owned['apps']:
        return 'owned'
    if not owned['complete']:
        return 'unknown'
    if members & owned['apps']:
        return 'partial_package_unknown'
    return 'unowned'


def estimate_bundle(bundle, owned):
    """Conservative KZ whole-tenge estimate, never an authenticated quote.

    Exact purchased package rows, not cheapest stand-alone app offers.
    Fully owned means no personal purchase, never zero-price giveaway.
    Unknown ownership or a partially owned multi-app package stays blocked.
    """
    result = {'id':bundle.get('id'), 'account_quote_verified':False,
              'eligible_for_frozen_replay':False, 'personal_price_kzt':None}
    def finish(status, **kw):
        return dict(result, status=status, **kw)
    if (bundle.get('country_code') != 'KZ' or bundle.get('contents_complete') is not True
            or bundle.get('pricing_mode') not in ('complete_the_set','must_purchase_together')):
        return finish('unverified_bundle')
    packages = bundle.get('packages')
    if not isinstance(packages,list) or not packages:
        return finish('unverified_package_membership')
    seen=set()
    rows=[]
    for p in packages:
        pid=p.get('packageid')
        ids=p.get('appids')
        if (type(pid) is not int or pid<=0 or pid in seen or not isinstance(ids,list)
                or not ids or any(type(a) is not int or a<=0 for a in ids)
                or len(set(ids))!=len(ids)):
            return finish('unverified_package_membership')
        seen.add(pid)
        rows.append(dict(p,appids=frozenset(ids)))
    states=[package_state(p,owned) for p in rows]
    if all(s=='owned' for s in states):
        return finish('fully_owned_exclude')
    if bundle['pricing_mode']=='must_purchase_together' and any(
            s=='owned' or p['appids'] & owned['apps'] for p,s in zip(rows,states)):
        return finish('must_purchase_together_owned_exclude')
    if any(s not in ('owned','unowned') for s in states):
        return finish('ownership_or_partial_package_unknown')
    pct=bundle.get('bundle_discount_pct')
    if type(pct) is not int or not 0<=pct<100:
        return finish('unverified_bundle_discount')
    if any(type(p.get('final_price_in_cents')) is not int or p['final_price_in_cents']<=0 for p in rows):
        return finish('unverified_package_price')
    public=bundle.get('public_final_in_cents')
    if type(public) is not int or public<=0:
        return finish('unverified_public_total')
    # Candidate rounding rules. Validate against anonymous full basket first.
    # The observed 631/842 KZT case is consistent with aggregate truncation,
    # but does not prove a universal rule. Keep every compatible hypothesis.
    def amounts(ps):
        vals=[p['final_price_in_cents']*(100-pct) for p in ps]
        return {'aggregate_floor_kzt':sum(vals)//10000,
                'per_package_floor_kzt':sum(v//10000 for v in vals),
                'aggregate_half_up_kzt':(sum(vals)+5000)//10000,
                'per_package_half_up_kzt':sum((v+5000)//10000 for v in vals)}
    if public%100:
        return finish('unverified_currency_precision')
    full=amounts(rows)
    compatible=[k for k,v in full.items() if v==public//100]
    if not compatible:
        return finish('public_total_mismatch')
    missing=[p for p,s in zip(rows,states) if s=='unowned']
    candidates=amounts(missing)
    possible=sorted(set(candidates[k] for k in compatible))
    if possible[0]<=0:
        return finish('minimum_price_unverified')
    # Use only the cost of the missing packages. The original component price
    # must be verified to award the full effective discount; otherwise the
    # current undiscounted-bundle subtotal supplies only a conservative bound.
    baseline=sum(max(p['final_price_in_cents'],p.get('original_price_in_cents') or 0)
                 for p in missing)
    original_known=all(type(p.get('original_price_in_cents')) is int
                       and p['original_price_in_cents']>=p['final_price_in_cents'] for p in missing)
    return finish('estimated_not_checkout_verified', estimates_kzt=possible,
                  paid_entitlement_ids=sorted(set().union(*(p['appids'] for p in missing))),
                  paid_package_ids=sorted(p['packageid'] for p in missing),
                  personal_discount_lower_bound=max(0,(baseline-possible[-1]*100)*100//baseline),
                  original_component_prices_verified=original_known,
                  estimate_kzt=possible[0] if len(possible)==1 else None,
                  rounding_candidates=compatible, missing_package_count=len(missing),
                  regional_checkout_verified=False)


def observe_bundle(item, key, fetch):
    """Fetch only public package facts, never transmit owner IDs to Steam."""
    from collect_purchase_offer_v3_shadow import options
    from build_fixed_package_purchase_options import all_included_appids
    pid=int(key.split('_')[1])
    out={'id':key,'country_code':'KZ','contents_complete':False}
    if item.get('item_type')!=2 or item.get('id')!=pid:
        return out
    opts=[o for o in options(item) if str(o.get('bundleid'))==str(pid)]
    fields=('final_price_in_cents','bundle_discount_pct','must_purchase_as_set')
    if not opts or any(tuple(o.get(k) for k in fields)!=tuple(opts[0].get(k) for k in fields) for o in opts):
        return out
    opt=opts[0]
    mode=opt.get('must_purchase_as_set')
    out.update(pricing_mode=('must_purchase_together' if mode is True else
                            'complete_the_set' if mode is False else 'unknown'),
               bundle_discount_pct=opt.get('bundle_discount_pct'))
    def integer(v):
        return int(v) if type(v) is int or (isinstance(v,str) and v.isdigit()) else None
    out['public_final_in_cents']=integer(opt.get('final_price_in_cents'))
    ends=[integer(d.get('discount_end_date')) for d in opt.get('active_discounts') or []]
    ends=[e for e in ends if e and e>0]
    out['end_utc']=datetime.fromtimestamp(min(ends),tz=timezone.utc).isoformat() if ends else None
    out['title']=item.get('name') or opt.get('purchase_option_name')
    nested=(item.get('included_items') or {}).get('included_packages') or []
    if not nested or any(not isinstance(p,dict) for p in nested):
        return out
    pids=[integer(p.get('id') or p.get('packageid')) for p in nested]
    if any(not x or x<=0 for x in pids) or len(set(pids))!=len(pids):
        return out
    explicit=item.get('included_packageids')
    if explicit is not None and set(map(integer,explicit))!=set(pids):
        return out
    # Nested membership alone cannot establish completeness without a matching
    # independently exposed bundle-wide app union.
    top={int(a) for a in item.get('included_appids') or [] if str(a).isdigit()}
    if not top:
        return out
    returned={}
    from build_fixed_package_purchase_options import BATCH_SIZE
    for start in range(0,len(pids),BATCH_SIZE):
        for p in fetch([{'packageid':x} for x in pids[start:start+BATCH_SIZE]]):
            sub=p.get('id')
            if p.get('item_type')!=1 or sub not in pids or sub in returned:
                return out
            returned[sub]=p
    if set(returned)!=set(pids):
        return out
    packages=[]
    union=set()
    for nested_row,pid in zip(nested,pids):
        p=returned[pid]
        members=set(all_included_appids(p))
        if not members or set(all_included_appids(nested_row)) - members:
            return out
        prices={integer(o.get('final_price_in_cents')) for o in options(p)
                if str(o.get('packageid'))==str(pid)}
        if len(prices)!=1 or None in prices:
            return out
        union |= members
        originals={integer(o.get('original_price_in_cents')) for o in options(p)
                   if str(o.get('packageid'))==str(pid)}
        original=next(iter(originals)) if len(originals)==1 else None
        current=next(iter(prices))
        packages.append({'packageid':pid,'appids':sorted(members),
                         'final_price_in_cents':current,
                         'original_price_in_cents':original if original is not None and original>=current else None})
    if union!=top:
        return out
    out.update(contents_complete=True,packages=packages)
    return out


def private_estimate(export_path, discovery_path, output_path, complete=False):
    """Explicit local diagnostic. No production writes, uploads or account secrets."""
    import os
    from build_fixed_package_purchase_options import fetch_raw_batch, BATCH_SIZE
    root=Path(__file__).resolve().parents[1]
    source=Path(export_path).resolve()
    output=Path(output_path).resolve()
    if source.is_relative_to(root) or output.is_relative_to(root):
        raise SystemExit('personal input and output must be outside repository')
    owned=import_store_userdata(json.loads(source.read_text(encoding='utf-8')),complete=complete)
    discovery=json.loads(Path(discovery_path).read_text(encoding='utf-8'))
    if discovery.get('country_code')!='KZ':
        raise SystemExit('KZ discovery required')
    keys=sorted({x['id'] for x in discovery.get('public_offer_observations',[])
                 if isinstance(x.get('id'),str) and x['id'].startswith('Bundle_')
                 and x['id'][7:].isdigit() and int(x['id'][7:])>0})
    rows=[]
    for start in range(0,len(keys),BATCH_SIZE):
        batch=keys[start:start+BATCH_SIZE]
        items=fetch_raw_batch([{'bundleid':int(k[7:])} for k in batch])
        for key in batch:
            matches=[x for x in items if x.get('item_type')==2 and x.get('id')==int(key[7:])]
            evidence=(observe_bundle(matches[0],key,fetch_raw_batch) if len(matches)==1
                      else {'id':key})
            rows.append(estimate_bundle(evidence,owned))
    report={'observed_at_utc':datetime.now(timezone.utc).isoformat(),
            'status':'private_current_estimates_only','not_frozen_replay_evidence':True,
            'rows':rows}
    # Refuse overwrite, use private permissions, never print personalised rows.
    fd=os.open(output,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'w',encoding='utf-8') as fp:
        json.dump(report,fp,ensure_ascii=False,indent=2)
    print('PRIVATE_ESTIMATE_COMPLETE')



def repository_snapshot(doc):
    """Owner-approved public snapshot: exactly two arrays and observation date."""
    from datetime import date
    if set(doc) != {'observed_date','rgOwnedApps','rgOwnedPackages'}:
        raise ValueError('unexpected public snapshot fields')
    if not isinstance(doc['observed_date'],str) or date.fromisoformat(doc['observed_date']).isoformat()!=doc['observed_date']:
        raise ValueError('invalid observation date')
    owned=import_store_userdata(doc)
    if 0 in doc['rgOwnedPackages']:
        raise ValueError('sentinel package 0 is not an entitlement')
    return owned


def shadow_ownership(doc):
    """Positive evidence only; an export does not certify every DLC or license."""
    owned=repository_snapshot(doc)
    return {'source':'owner_supplied_store_userdata_snapshot',
            'observed_date':doc['observed_date'],'account_binding':'project_owner',
            'owned_appids':sorted(owned['apps']), 'owned_packageids':sorted(owned['packages']),
            'complete':False}



def provably_over_budget_bundle(item, owned, cap_kzt):
    """Early exclusion relative to the existing conditional estimate contract.

    If a later full observation succeeded, its independently verified package
    union would have to equal the explicit top-level app union. When neither
    that union nor the complete nested package ID list intersects the owner
    snapshot, the estimate equals the public total (all packages payable).
    Otherwise do not prune. This is not authenticated ownership or checkout.
    """
    from collect_purchase_offer_v3_shadow import options
    from build_fixed_package_purchase_options import all_included_appids
    if not isinstance(item,dict) or item.get('item_type')!=2 or type(item.get('id')) is not int:
        return False
    bid=item['id']
    def positive(v):
        return int(v) if (type(v) is int or isinstance(v,str) and v.isdigit()) and int(v)>0 else None
    opts=[o for o in options(item) if str(o.get('bundleid'))==str(bid)]
    fields=('final_price_in_cents','bundle_discount_pct','must_purchase_as_set')
    if not opts or any(tuple(o.get(k) for k in fields)!=tuple(opts[0].get(k) for k in fields) for o in opts):
        return False
    opt=opts[0]
    public=positive(opt.get('final_price_in_cents'))
    if (public is None or public%100 or public<=cap_kzt*100
            or type(opt.get('must_purchase_as_set')) is not bool):
        return False
    top_raw=item.get('included_appids')
    nested=(item.get('included_items') or {}).get('included_packages')
    if not isinstance(top_raw,list) or not top_raw or not isinstance(nested,list) or not nested:
        return False
    top={positive(x) for x in top_raw}
    if None in top or top & owned['apps'] or any(not isinstance(p,dict) for p in nested):
        return False
    pids=[positive(p.get('id') or p.get('packageid')) for p in nested]
    if None in pids or len(set(pids))!=len(pids) or set(pids)&owned['packages']:
        return False
    explicit=item.get('included_packageids')
    if explicit is not None and (not isinstance(explicit,list) or {positive(x) for x in explicit}!=set(pids)):
        return False
    # Extra conservatism: independently exposed nested app membership must
    # cover exactly the top union. Unknown or contradictory contents stay.
    union=set()
    for p in nested:
        members=set(all_included_appids(p))
        if not members:
            return False
        union |= members
    return union==top


def repository_bundle_diagnostic(doc, discovery, fetch, *, budget_cap_kzt=None):
    """Current public prices + approved ownership, separate from historical replay.

    One batched fetch per unique public package, no owner IDs sent to Steam.
    Missing IDs are conditional assumptions, not certified account absence.
    """
    from collections import Counter
    from build_fixed_package_purchase_options import BATCH_SIZE
    if discovery.get('country_code')!='KZ':
        raise ValueError('KZ discovery required')
    owned=repository_snapshot(doc)
    scenario={**owned,'complete':True}
    keys=sorted({x['id'] for x in discovery.get('public_offer_observations',[])
                 if isinstance(x.get('id'),str) and x['id'].startswith('Bundle_')
                 and x['id'][7:].isdigit() and int(x['id'][7:])>0})
    bundle_ids=[int(k[7:]) for k in keys]
    items={}
    duplicate_bundles=set()
    pids=set()
    for start in range(0,len(bundle_ids),BATCH_SIZE):
        batch=bundle_ids[start:start+BATCH_SIZE]
        for item in fetch([{'bundleid':x} for x in batch]):
            bid=item.get('id')
            if item.get('item_type')!=2 or bid not in batch:
                continue
            if bid in items:
                duplicate_bundles.add(bid)
            items[bid]=item
    pruned={bid for bid,item in items.items() if bid not in duplicate_bundles
            and budget_cap_kzt is not None and provably_over_budget_bundle(item,owned,budget_cap_kzt)}
    for bid,item in items.items():
        if bid in pruned:
            continue
        for p in (item.get('included_items') or {}).get('included_packages') or []:
            if isinstance(p,dict):
                raw=p.get('id') or p.get('packageid')
                if str(raw).isdigit() and int(raw)>0:
                    pids.add(int(raw))
    packages={}
    duplicate_packages=set()
    pids=sorted(pids)
    if hasattr(fetch,'prefetch'):
        fetch.prefetch([{'packageid':pid} for pid in pids])
    for start in range(0,len(pids),BATCH_SIZE):
        batch=pids[start:start+BATCH_SIZE]
        for p in fetch([{'packageid':x} for x in batch]):
            pid=p.get('id')
            if p.get('item_type')!=1 or pid not in batch:
                continue
            if pid in packages:
                duplicate_packages.add(pid)
            packages[pid]=p
    def cached_fetch(batch):
        return [packages[x['packageid']] for x in batch
                if x['packageid'] in packages and x['packageid'] not in duplicate_packages]
    rows=[]
    for key,bid in zip(keys,bundle_ids):
        if bid in pruned:
            rows.append({'id':key,'positive_evidence_status':'not_evaluated_over_budget',
                'conditional_estimate':{'id':key,'status':'provably_over_budget_no_owned_component',
                    'account_quote_verified':False,'personal_price_kzt':None,'eligible_for_frozen_replay':False},
                'public_package_evidence':{'id':key,'contents_complete':False},
                'early_gate':{'budget_cap_kzt':budget_cap_kzt,'basis':'public_total_and_disjoint_exact_membership'}})
            continue
        evidence=(observe_bundle(items[bid],key,cached_fetch)
                  if bid in items and bid not in duplicate_bundles else {'id':key})
        confirmed=estimate_bundle(evidence,owned)
        conditional=estimate_bundle(evidence,scenario)
        rows.append({'id':key,'positive_evidence_status':confirmed['status'],
                     'conditional_estimate':conditional,'public_package_evidence':evidence})
    counts=Counter(r['conditional_estimate']['status'] for r in rows)
    return {'status':'current_conditional_ownership_scenario_only',
            'country_code':'KZ','ownership_observed_date':doc['observed_date'],
            'observed_at_utc':datetime.now(timezone.utc).isoformat(),
            'assumption':'absence from owner export treated as unowned for scenario only',
            'not_frozen_replay_evidence':True,'bundle_count':len(keys),
            'public_package_count':len(pids),'early_budget_pruned_count':len(pruned),'counts':dict(counts),'rows':rows}



def main():
    parser=argparse.ArgumentParser()
    modes=parser.add_mutually_exclusive_group(required=True)
    modes.add_argument('--public-probe',action='store_true')
    modes.add_argument('--private-estimate',action='store_true')
    modes.add_argument('--public-bundle-probe',action='store_true')
    modes.add_argument('--repository-estimate',action='store_true')
    parser.add_argument('--bundle-ids',default='12292,12293,12294')
    parser.add_argument('--owner-export')
    parser.add_argument('--public-discovery')
    parser.add_argument('--confirm-complete-export',action='store_true')
    parser.add_argument('--output',required=True)
    args=parser.parse_args()
    if args.repository_estimate:
        if not args.owner_export or not args.public_discovery:
            parser.error('repository estimate requires approved snapshot and public discovery')
        from build_fixed_package_purchase_options import fetch_raw_batch
        root=Path(__file__).resolve().parents[1]
        source=Path(args.owner_export).resolve()
        output=Path(args.output).resolve()
        if source != root/'config/steam_owned_library.json':
            raise SystemExit('repository mode accepts only approved minimized snapshot')
        if output.is_relative_to(root):
            raise SystemExit('diagnostic output must be outside repository')
        report=repository_bundle_diagnostic(model.load(source),model.load(args.public_discovery),fetch_raw_batch)
        with output.open('x',encoding='utf-8') as fp:
            json.dump(report,fp,ensure_ascii=False,indent=2)
        print('REPOSITORY_BUNDLE_ESTIMATES',json.dumps({k:v for k,v in report.items() if k!='rows'}))
        print('CONTROL_BUNDLE_ESTIMATES',json.dumps([r for r in report['rows']
            if r['id'] in ('Bundle_12292','Bundle_12293','Bundle_12294')]))
        return
    if args.public_bundle_probe:
        # Bounded anonymous diagnostics; no ownership input is ever used.
        from build_fixed_package_purchase_options import fetch_raw_batch
        ids=[int(x) for x in args.bundle_ids.split(',')]
        if not ids or len(ids)>10 or any(x<=0 for x in ids) or len(set(ids))!=len(ids):
            parser.error('provide 1-10 unique positive bundle ids')
        out=Path(args.output).resolve()
        root=Path(__file__).resolve().parents[1]
        if out.is_relative_to(root/'data') or out.is_relative_to(root/'web'):
            raise SystemExit('diagnostic output cannot overwrite production')
        items=fetch_raw_batch([{'bundleid':x} for x in ids])
        results=[]
        for pid in ids:
            key='Bundle_'+str(pid)
            matches=[x for x in items if x.get('item_type')==2 and x.get('id')==pid]
            evidence=(observe_bundle(matches[0],key,fetch_raw_batch) if len(matches)==1
                      else {'id':key,'contents_complete':False})
            results.append(evidence)
        result={'country_code':'KZ','observed_at_utc':datetime.now(timezone.utc).isoformat(),
                'status':'public_package_evidence_only','rows':results}
        out.parent.mkdir(parents=True,exist_ok=True)
        out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        print('PUBLIC_PACKAGE_EVIDENCE',json.dumps(result,ensure_ascii=False))
        return
    if args.private_estimate:
        if not args.owner_export or not args.public_discovery:
            parser.error('private estimate requires owner export and public discovery')
        private_estimate(args.owner_export,args.public_discovery,args.output,args.confirm_complete_export)
        return
    # Fetch the already canonically pinned profile without account secrets.
    import refine_visual_ranking as refiner
    profile,error=refiner.fetch_bound_profile(model.load('data/production/pre_ai/chatgpt_payload.json'))
    result=public_probe(profile) if profile else {'status':'bound_profile_unavailable','error_type':error,'game_count':None}
    result['observed_at_utc']=datetime.now(timezone.utc).isoformat()
    out=Path(args.output).resolve()
    root=Path.cwd().resolve()
    if out.is_relative_to(root/'data') or out.is_relative_to(root/'web'):
        raise SystemExit('ownership probe cannot overwrite production')
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,ensure_ascii=False)+'\n',encoding='utf-8')
    print('OWNERSHIP_PROBE',json.dumps(result,ensure_ascii=False))


if __name__=='__main__':
    main()

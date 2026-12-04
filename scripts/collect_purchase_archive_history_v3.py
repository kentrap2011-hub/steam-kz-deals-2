"""Recover exact *observed* offer prices from existing Git history.

The source is sale-oriented. Missing rows/days are unknown, never regular
prices. Do not call a period minimum a lifetime SteamDB minimum.
Read-only; never schedules or publishes data.
"""
import argparse
import json
import subprocess
from collections import defaultdict
from datetime import timedelta
from pathlib import Path
import purchase_offer_model_v3_shadow as model

PATH='data/production/pre_ai/fixed_package_options.json'


def git(*args):
    return subprocess.check_output(['git',*args],text=True)


def snapshot_prices(doc):
    values={}
    conflicts=set()
    def add(key, apps, price):
        key=(key,tuple(sorted(model.ids(apps),key=int)))
        if not key[1] or not model.number(price) or price<=0:
            return
        if key in values and values[key]!=price:
            conflicts.add(key)
        values[key]=price
    for key,p in doc.get('packages',{}).items():
        members=model.ids(p.get('all_included_appids'))
        rows=p.get('included_content') or []
        if (key=='Sub_'+str(p.get('packageid')) and p.get('fixed_price_semantics') is True
                and p.get('included_content_complete_for_all_included_appids') is True
                and members==model.ids([r.get('appid') for r in rows])):
            add(key,members,p.get('final_kzt'))
        for r in rows:
            if r.get('valuation_status')=='verified_single_app_purchase_route' and r.get('standalone_purchase_packageid'):
                add('Sub_'+str(r['standalone_purchase_packageid']),[r['appid']],r.get('current_standalone_kzt'))
    return {k:v for k,v in values.items() if k not in conflicts}


def collect(as_of, days=180):
    # First-parent main history; retain actual observed timestamps and immutable
    # commit provenance. No data invented for absent snapshots.
    since=(as_of-timedelta(days=days+3)).date().isoformat()
    commits=git('log','--first-parent','--format=%H','--since='+since,'HEAD','--',PATH).splitlines()
    seen=set()
    observations=defaultdict(dict)
    snapshot_count=0
    for sha in commits:
        try:
            doc=json.loads(git('show',sha+':'+PATH))
        except (subprocess.CalledProcessError,ValueError):
            continue
        observed=model.timestamp(doc.get('observed_at_utc'))
        if (not observed or observed>=as_of or observed.date()<as_of.date()-timedelta(days=days)
                or doc.get('status')!='complete' or not doc.get('classification_complete')):
            continue
        marker=(doc.get('source_mailing_updated_at_utc'),observed.isoformat())
        if marker in seen:
            continue
        seen.add(marker)
        snapshot_count+=1
        for (key,members),price in snapshot_prices(doc).items():
            slot=observations[(key,members)]
            day=observed.date().isoformat()
            if day not in slot or slot[day]['observed_at_utc']<observed.isoformat():
                slot[day]={'date':day,'final_kzt':price,'observed_at_utc':observed.isoformat(),'source_commit':sha}
    entries={}
    for (key,members),by_day in observations.items():
        rows=sorted(by_day.values(),key=lambda x:x['date'])
        binding=key+':'+','.join(members)
        entries[binding]={'offer_id':key,'entitlement_ids':list(members),'country_code':'KZ',
            'source':'GitHub exact fixed-package daily observations','daily_prices':rows,
            'daily_coverage_complete':False,'observed_period_min_kzt':min(r['final_kzt'] for r in rows),
            'observation_days':len(rows)}
    return {'as_of':as_of.isoformat(),'requested_lookback_days':days,'snapshot_count':snapshot_count,
            'entries':entries,'absence_is_unknown':True,'lifetime_minimum_not_asserted':True}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',required=True)
    args=parser.parse_args()
    as_of=model.timestamp(model.load('data/production/visual/current.json')['generated_at_utc'])
    result=collect(as_of)
    out=Path(args.output).resolve()
    root=Path.cwd().resolve()
    if out.is_relative_to(root/'data') or out.is_relative_to(root/'web'):
        raise SystemExit('archive diagnostic cannot overwrite production')
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
    counts=[x['observation_days'] for x in result['entries'].values()]
    print('ARCHIVE_HISTORY',json.dumps({'snapshots':result['snapshot_count'],'offer_entitlement_series':len(counts),
        'max_observed_days':max(counts,default=0),'at_least_90_observed_days':sum(x>=90 for x in counts)}))


if __name__=='__main__':
    main()

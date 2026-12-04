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


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--public-probe',action='store_true')
    parser.add_argument('--output',required=True)
    args=parser.parse_args()
    if not args.public_probe:
        raise SystemExit('only explicit public availability probe supported on CLI')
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

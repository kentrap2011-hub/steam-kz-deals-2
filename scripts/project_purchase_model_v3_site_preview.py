"""Read-only publication preview for the inactive purchase model.

The result is a separate CI artifact, never a canonical visual payload.
No network, no second ranking, no modification of existing cards.
"""
import argparse
import hashlib
import json
from pathlib import Path
import purchase_offer_model_v3_shadow as model


def published_alternative_price(target, rate):
    """Reuse exact scored offer price and the frozen producer FX; no lookup."""
    result = {'price_status': target.get('price_status'), 'end_utc': target.get('end_utc')}
    interval = target.get('price_range_kzt')
    rub = target.get('price_rub')
    if (result['price_status'] in ('public_fixed_observation', 'conditional_estimate')
            and model.number(rate) and rate > 0
            and isinstance(interval, list) and len(interval) == 2
            and all(model.number(v) for v in interval)
            and 0 < interval[0] <= interval[1]
            and model.number(rub) and rub == round(interval[1] / rate, 2)):
        result.update(price_rub=rub, price_range_rub=[round(interval[0] / rate, 2), rub])
    return result


def project(report, policy, mailing):
    if policy.get('activation_enabled') is not False:
        raise ValueError('preview only')
    scenario=report.get('joint_current_scenario') or {}
    if (scenario.get('activation_ready') is not False
            or scenario.get('commercial_scenario')!='current_live_conditional'
            or scenario.get('not_frozen_replay_evidence') is not True
            or report.get('published_scope_exact') is not True
            or not model.timestamp(scenario.get('as_of'))
            or not model.timestamp(scenario.get('semantic_snapshot_at_utc'))):
        raise ValueError('missing complete bound shadow comparison')
    rows=scenario.get('offers') or []
    by_id={r['offer_id']:r for r in rows}
    if len(by_id)!=len(rows):
        raise ValueError('duplicate offer identity')
    top=scenario.get('new_conditional_top100') or []
    maximum=mailing['visible_paid_publication']['maximum_current_paid_offers']
    if maximum!=100 or len(top)>maximum or len(top)!=len(set(top)):
        raise ValueError('invalid visible ranking scope')
    cards=[]
    rate=scenario.get('fx_rate_from_frozen_payload')
    for rank,key in enumerate(top,1):
        row=by_id[key]
        interval=row.get('price_range_kzt')
        price=row.get('price_kzt')
        if (row.get('new_rank')!=rank or row.get('blocked') or not row.get('entitlements_complete')
                or not model.canonical_key(key) or not model.number(row.get('score'))
                or not 0<=row['score']<=100 or not isinstance(interval,list) or len(interval)!=2
                or any(not model.number(v) for v in interval)
                or not 0<interval[0]<=interval[1]==price
                or price>mailing['visible_paid_publication']['maximum_current_paid_price_kzt']
                or not model.number(row.get('price_rub'))
                or not 0<row['price_rub']<=mailing['deal_selection']['strong_absolute_ceiling_rub']
                or not row.get('anchor_family_id')):
            raise ValueError('invalid preview card '+key)
        if key.startswith('Bundle_') and row.get('price_status')!='conditional_estimate':
            raise ValueError('dynamic preview must preserve estimate status')
        components=row.get('components') or {}
        if set(components)!=set(policy['weights']) or any(
                not model.number(v) or not 0<=v<=policy['weights'][k]+.0001 for k,v in components.items()
                ) or abs(sum(components.values())-row['score'])>.001:
            raise ValueError('component score mismatch')
        rarity=row.get('rarity_estimate') or {}
        if (rarity.get('status') not in ('neutral_insufficient_history','partial_observed_history','complete_observed_window')
                or not model.number(rarity.get('coverage_fraction')) or not 0<=rarity['coverage_fraction']<=1
                or not model.number(rarity.get('points')) or abs(rarity['points']-components['rarity'])>.0001):
            raise ValueError('missing or inconsistent adaptive rarity evidence')
        links=[]
        for link in row.get('content_alternatives') or []:
            target=by_id.get(link.get('offer_id'))
            if not target or target is row or target.get('new_rank')!=link.get('rank'):
                raise ValueError('invalid alternative identity')
            left=model.ids(row.get('new_or_ownership_unknown_appids'))
            right=model.ids(target.get('new_or_ownership_unknown_appids'))
            if not left&right or model.ids(link.get('shared_appids'))!=left&right:
                raise ValueError('invalid shared content')
            if key not in target.get('overlapping_offer_ids',[]):
                raise ValueError('asymmetric alternative')
            links.append({**link,'title':target.get('title'),'visible':target['offer_id'] in top,
                          **published_alternative_price(target,rate)})
        purchase_alternatives=[]
        for alternative_id in row.get('close_alternative_ids') or []:
            target=by_id.get(alternative_id)
            if (not target or target is row or target.get('blocked') or target.get('anchor_family_id')!=row['anchor_family_id']
                    or not model.canonical_key(alternative_id)):
                raise ValueError('invalid same-family purchase alternative')
            purchase_alternatives.append({'offer_id':alternative_id,'title':target.get('title'),
                'price_range_kzt':target.get('price_range_kzt'),'price_status':target.get('price_status'),
                'score':target.get('score'),'entitlements_complete':target.get('entitlements_complete'),
                **published_alternative_price(target,rate)})
        cards.append({'offer_id':key,'rank':rank,'title':row.get('title'),
                      'anchor_family_id':row['anchor_family_id'],
                      'store_url':'https://store.steampowered.com/'+('bundle/' if key.startswith('Bundle_') else 'sub/')+key.split('_')[1]+'/',
                      'price_kzt':price,'price_rub':row['price_rub'],'price_range_kzt':interval,
                      'price_status':row.get('price_status'),'end_utc':row.get('end_utc'),'score':row['score'],'components':components,
                      **{k:v for k,v in published_alternative_price(row,rate).items() if k=='price_range_rub'},
                      'uncertainty':row.get('uncertainty',[]),'content_inventory':row.get('content_inventory',[]),
                      'library_novelty_evidence':row.get('library_novelty_evidence'),
                      'history_quality':row.get('history_quality'),'rarity':row.get('rarity'),
                      'rarity_estimate':rarity,
                      'observed_sale_recurrence':row.get('observed_sale_recurrence'),
                      'content_alternatives':links,'purchase_alternatives':purchase_alternatives,'close_alternative_ids':row.get('close_alternative_ids',[]),
                      'close_global_offer_ids':row.get('close_global_offer_ids',[]),
                      'automatic_purchase_authorized':False})
    if len({c['anchor_family_id'] for c in cards})!=len(cards):
        raise ValueError('duplicate winning family')
    return {'schema_version':1,'mode':'inactive_purchase_ranking_preview',
            'publication_allowed':False,'external_lookup_allowed_in_ui':False,
            'ranking_calculation_allowed_in_ui':False,
            'commercial_observed_at_utc':scenario['as_of'],
            'semantic_snapshot_at_utc':scenario['semantic_snapshot_at_utc'],
            'fx_rate_from_frozen_payload':scenario.get('fx_rate_from_frozen_payload'),
            'source_mailing_updated_at_utc':scenario.get('source_mailing_updated_at_utc'),
            'counts':scenario.get('counts'),'item_count':len(cards),'items':cards,
            'limitations':scenario.get('limitations',[])}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--report',required=True)
    parser.add_argument('--output',required=True)
    args=parser.parse_args()
    root=Path(__file__).resolve().parents[1]
    out=Path(args.output).resolve()
    if out.is_relative_to(root):
        raise SystemExit('preview output must be outside repository')
    raw=Path(args.report).read_bytes()
    result=project(json.loads(raw),model.load(model.CONFIG),model.load('config/mailing_policy.json'))
    result['source_report_sha256']=hashlib.sha256(raw).hexdigest()
    with out.open('x',encoding='utf-8') as fp:
        json.dump(result,fp,ensure_ascii=False,separators=(',',':'))
    print('SITE_PREVIEW',json.dumps({'items':result['item_count'],
        'dynamic':sum(r['offer_id'].startswith('Bundle_') for r in result['items']),
        'bytes':out.stat().st_size,'publication_allowed':False}))


if __name__=='__main__':
    main()

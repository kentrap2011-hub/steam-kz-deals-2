"""Read-only real full-scope historical publication on existing commercial bytes.

No new Steam collection; freeze time to the already committed complete observation.
Never claim exact reproduction of the older pre-policy published catalogue.
"""
import json
import copy
import types
import os
import tempfile
import argparse
from contextlib import ExitStack
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

import build_final_visual_payload as producer
import purchase_v3_publication as pub
import purchase_offer_model_v3_shadow as model
import progressive_personalization as progressive
import deep_lite


def frozen_partition():
    # Immutable diagnostic fixture, not a moving current production count.
    pin='ab3f34dabed52321f807893df75759c0b2d1fd19'
    def frozen(name):
        return pub.git_bytes('show',pin+':data/production/pre_ai/'+name)
    payload=json.loads(frozen('chatgpt_payload.json'))
    families=json.loads(frozen('family_graph.json'))['families']
    candidates=[json.loads(line) for line in frozen('progressive_candidate_context.jsonl').splitlines()]
    source={row['family_id'] for row in families}
    included={row['family_id'] for row in candidates}
    excluded_primary=set(payload['deterministically_excluded_primary_keys'])
    excluded={row['family_id'] for row in families if row['primary_key'] in excluded_primary}
    assert (len(source),len(included),len(excluded))==(541,521,20)
    assert len(source)==len(families) and len(included)==len(candidates)
    assert not included & excluded and included | excluded==source
    bridge=payload['fixed_package_bridge_evidence']
    assert bridge=={'status':'complete','source_aligned':True,'stable_positive_family_count':153,
                    'reconsiderable_candidate_count':0,'strict_savings_candidate_count':0,'bridge_family_ids':[]}
    from collect_commercial_snapshot_v3 import canonical_digest
    dispositions={fid:'included' if fid in included else 'excluded' for fid in sorted(source)}
    print('V3_FROZEN_PARTITION',pin,len(source),len(included),len(excluded),canonical_digest(dispositions),json.dumps(bridge))
    for name in ('family_graph.json','progressive_candidate_context.jsonl','chatgpt_payload.json',
                 'fixed_package_options.json','store_snapshot.json','content_metadata.json','fx_snapshot.json'):
        # Diagnostic fixture is historical; only report actual byte identity.
        if (pub.PRE/name).read_bytes()==frozen(name):
            print('V3_FROZEN_MATERIAL_MATCH',name)


def compare_legacy_replay(ready, inputs, archive, previous, clock):
    # Compare both publication versions on the exact same captured personal
    # scope and archive evidence, without another full visual or Steam run.
    source=pub.git_bytes('show','3720a694c85424e0a2a9a8419e09274014dc50e8:scripts/purchase_v3_publication.py')
    assert pub.blob_of_bytes(source)=='5085f08c3dea57cfd8737a8c49bbb67bb979af6c'
    old=types.ModuleType('frozen_pre_consolidation_publication')
    old.__file__=pub.__file__
    exec(compile(source,old.__file__,'exec'),old.__dict__)
    items,payload,rank_clock=inputs
    baseline={'items':copy.deepcopy(ready['items'])}
    with patch('collect_purchase_archive_history_v3.collect',return_value=copy.deepcopy(archive)):
        old.attach_view(baseline,items,payload,rank_clock)
    assert baseline.get('purchase_v3_status',{}).get('status')=='available',baseline.get('purchase_v3_status')
    producer.annotate_v3_provisional(baseline,baseline['items'])
    producer.project_v3_catalog(baseline,baseline['items'],previous,clock)
    old.project_selected_offer_savings(baseline)
    baseline[pub.VIEW].update(canonical_v2_retained=False,ranking_authority=pub.RANKING_AUTHORITY)
    old.seal_verified_view(baseline,clock)
    assert baseline.get('purchase_v3_status',{}).get('status')=='available',baseline.get('purchase_v3_status')
    assert baseline[pub.VIEW]==ready[pub.VIEW], 'exact frozen V3 offers/cards/score/alternatives/FX/savings parity'
    assert baseline['purchase_v3_status']==ready['purchase_v3_status']
    assert len(ready[pub.VIEW]['items'])==100
    from collect_commercial_snapshot_v3 import canonical_digest
    print('V3_FROZEN_FULL_VIEW_PARITY',len(items),len(ready[pub.VIEW]['items']),
          canonical_digest(ready[pub.VIEW]['items']),canonical_digest(ready[pub.VIEW]['catalog_items']))


def assert_full_rank_scope(ordinary, private, actual, view):
    """Preserve the exact ordinary + accepted bundle-only V3 input partition."""
    ordinary_ids=[str(row['id']) for row in ordinary]
    private_ids=[str(row['id']) for row in private]
    actual_ids=[str(row['id']) for row in actual]
    assert len(set(ordinary_ids))==len(ordinary_ids)
    assert len(set(private_ids))==len(private_ids)
    assert not set(ordinary_ids) & set(private_ids)
    assert actual_ids==ordinary_ids+private_ids, 'rank input partition/order mismatch'
    assert view.get('full_family_count')==len(actual_ids), (
        'V3 full scope count mismatch',len(ordinary_ids),len(private_ids),
        len(actual_ids),view.get('full_family_count'))
    actual_by_id={str(row['id']):row for row in actual}
    private_by_id={str(row['id']):row for row in private}
    for row in ordinary:
        assert row.get('bundle_only_analysis') is not True
    for row in private:
        fid=str(row['id'])
        assert row.get('bundle_only_analysis') is True
        assert row.get('base_appids')==[fid.removeprefix('game:')] and fid.startswith('game:')
        assert row.get('bundle_member_offer_ids'),fid
        assert actual_by_id[fid]==row,fid
    assert len(view['items'])==len(view['catalog_items'])==view['item_count']
    for offer,card in zip(view['items'],view['catalog_items']):
        fid=str(offer['anchor_family_id'])
        assert fid in actual_by_id and str(card['id'])==fid
        if fid in private_by_id:
            private_row=private_by_id[fid]
            assert offer['offer_id'] in private_row['bundle_member_offer_ids'],fid
            assert private_row.get('personal_score')==card.get('personal_score'),fid
            assert card.get('bundle_only_analysis') is True,fid
def test_rank_scope_partition_regression():
    ordinary=[{'id':'game:1'}]
    private=[{'id':'game:2','base_appids':['2'],'bundle_only_analysis':True,
              'bundle_member_offer_ids':['Bundle_12'],'personal_score':40}]
    actual=ordinary+private
    view={'full_family_count':2,'item_count':1,
          'items':[{'anchor_family_id':'game:2','offer_id':'Bundle_12'}],
          'catalog_items':[dict(private[0])]}
    assert_full_rank_scope(ordinary,private,actual,view)
    bad_count=dict(view,full_family_count=1)
    bad_route=dict(view,items=[dict(view['items'][0],offer_id='Sub_99')])
    bad_anchor=dict(view,items=[dict(view['items'][0],anchor_family_id='game:99')])
    cases=[(actual,bad_count),(ordinary,view),(actual+private,view),
           (private+ordinary,view),(actual,bad_route),(actual,bad_anchor)]
    for inputs,winner_view in cases:
        try:
            assert_full_rank_scope(ordinary,private,inputs,winner_view)
        except AssertionError:
            continue
        raise AssertionError('invalid rank partition/route accepted')


def main(*, require_provisional=False):
    test_rank_scope_partition_regression()
    frozen_partition()
    current=model.load(pub.SIDE)
    payload=model.load(pub.PRE/'chatgpt_payload.json')
    clock=model.timestamp((current.get('projection_manifest') or {}).get('completed_at_utc') or current['observed_at_utc'])
    assert pub.usable(current,payload['source_mailing_updated_at_utc'],clock), "stored commercial binding invalid"
    assert pub.digest(pub.SALE)==current['sale_sha256']
    if current.get('schema_version')==3:
        # Real full-scope ranking at 24h: after old cutoff, inside new window.
        clock=model.timestamp(payload['source_mailing_updated_at_utc'])+timedelta(hours=24)
        assert pub.usable(current,payload['source_mailing_updated_at_utc'],clock)
        assert not pub.usable(current,payload['source_mailing_updated_at_utc'],clock+timedelta(hours=6,microseconds=1))
    before_state=deep_lite.sha256(deep_lite.state())
    before_prices=pub.digest(pub.SIDE),pub.digest(pub.SALE)
    class FrozenDateTime(datetime):
        @classmethod
        def now(cls,tz=None):
            return clock.astimezone(tz) if tz else clock.replace(tzinfo=None)
    # Compare independent acceptance and the producer at the SAME frozen clock.
    # A live six-calendar-month policy can legitimately retain all prior
    # assessments as current, rather than provisional. The pinned pre-calendar
    # scenario separately requires the old historical route end to end.
    with patch.object(deep_lite,'datetime',FrozenDateTime), patch.object(progressive,'datetime',FrozenDateTime):
        states=progressive.build_state_index()
    old_fit={k for k,s in states.items() if (s.get('last_accepted_publication') or {}).get('fit_status')=='fit'}
    current_fit={k for k,s in states.items() if s.get('deep_authoritative_completed')
                 and s.get('analysis_semantic_source')=='deep_lite'
                 and (s.get('deep_lite') or {}).get('fit_status')=='fit'}
    assert old_fit or current_fit, 'expected real verified positive evaluations'
    assert not old_fit & current_fit
    require_provisional = require_provisional or current.get('schema_version') in (1,2)
    if require_provisional:
        assert old_fit, 'frozen pre-calendar scenario requires historical positive evaluations'
    print('V3_VERIFIED_POSITIVE_SCOPE',len(current_fit),'current',len(old_fit),'provisional')
    class Captured(Exception):
        pass
    captured=[]
    attach_inputs=[]
    archived_inputs=[]
    private_inputs=[]
    original_attach=pub.attach_view
    original_private=producer.bundle_only_personal_projection
    def capture_attach(ready,items,payload,now):
        attach_inputs.append((copy.deepcopy(items),copy.deepcopy(payload),now))
        return original_attach(ready,items,payload,now)
    def capture_private(*args,**kwargs):
        result=original_private(*args,**kwargs)
        private_inputs.append(copy.deepcopy(result))
        return result
    def capture(ready,*,full_ranked_scope):
        assert full_ranked_scope
        captured.append(ready)
        raise Captured()
    old_visual=json.loads(producer.OUT.read_text())
    with tempfile.TemporaryDirectory(prefix='lite-publication-offline-') as td, ExitStack() as stack:
        path=Path(td)/'current.json'
        path.write_text(json.dumps(old_visual))
        stack.enter_context(patch.object(producer,'OUT',path))
        stack.enter_context(patch.object(producer.base_builder.visual_builder,'OUT',path))
        stack.enter_context(patch.object(producer,'cap_visible_paid_offers',capture))
        stack.enter_context(patch.dict(os.environ,{'FORCE_VISUAL_BUILD':'1'}))
        # Media and direct profile reads are not required to validate this
        # producer-owned historical ordinal and commercial ranking transaction.
        stack.enter_context(patch.object(producer.base_builder.visual_builder,'storebrowse_media',return_value={}))
        stack.enter_context(patch.object(producer.base_builder.visual_builder,'practical_facts',return_value={}))
        stack.enter_context(patch.object(producer.refiner,'fetch_bound_profile',return_value=(None,None)))
        stack.enter_context(patch.object(pub,'collect_in_existing_step',side_effect=AssertionError('unexpected collection')))
        stack.enter_context(patch.object(pub,'attach_view',side_effect=capture_attach))
        stack.enter_context(patch.object(producer,'bundle_only_personal_projection',side_effect=capture_private))
        if current.get('schema_version') in (1,2):
            import collect_purchase_archive_history_v3 as archive_module
            original_archive=archive_module.collect
            def capture_archive(*args,**kwargs):
                result=original_archive(*args,**kwargs)
                archived_inputs.append(copy.deepcopy(result))
                return result
            stack.enter_context(patch.object(archive_module,'collect',side_effect=capture_archive))
        stack.enter_context(patch.object(producer.priority_ranking,'build_purchase_breakdown',side_effect=AssertionError('live V2 purchase scoring forbidden')))
        import urllib.request
        import requests
        stack.enter_context(patch.object(urllib.request,'urlopen',side_effect=AssertionError('unexpected HTTP')))
        stack.enter_context(patch.object(requests.sessions.Session,'request',side_effect=AssertionError('unexpected HTTP')))
        for module in (producer,producer.base_builder,producer.base_builder.visual_builder,
                       deep_lite,progressive,producer.priority_ranking,producer.commercial_refresh):
            if hasattr(module,'datetime'):
                stack.enter_context(patch.object(module,'datetime',FrozenDateTime))
        try:
            producer.main()
        except Captured:
            pass
        if current.get('schema_version') in (1,2):
            assert len(captured)==len(attach_inputs)==len(archived_inputs)==1
            compare_legacy_replay(captured[0],attach_inputs[0],archived_inputs[0],old_visual,clock)
            # Private runner-local handoff to the pre-existing isolated
            # commercial audit; never upload personal inputs as an artifact.
            runner=os.environ.get('RUNNER_TEMP')
            if runner and os.environ.get('GITHUB_ACTIONS')=='true':
                target=Path(runner)/'v3-frozen-personal-input.json'
                target.write_text(json.dumps({'items':attach_inputs[0][0],
                    'payload':attach_inputs[0][1],'archive':archived_inputs[0],
                    'previous':old_visual},ensure_ascii=False,separators=(',',':')),encoding='utf-8')
    assert len(captured)==len(attach_inputs)==len(private_inputs)==1,'expected one full producer and exact V3 input capture'
    ready=captured[0]
    items=ready['items']
    by_id={r['id']:r for r in items}
    prior=[r for r in items if r.get('deep_lite_publication')]
    assert {r['id'] for r in prior}==old_fit.intersection(by_id), 'provisional card partition mismatch'
    if require_provisional:
        assert prior, 'frozen historical positive cards did not reach producer'
    current_rows=[r for r in items if r['id'] in current_fit]
    for row in current_rows:
        strict=states[row['id']]
        assert row['analysis_semantic_source']=='deep_lite',row['id']
        assert row.get('deep_lite_publication') is None,row['id']
        assert row['deep_lite']==strict['deep_lite'],row['id']
        assert row['deep_lite_fit_points']==strict['deep_lite_fit_points'],row['id']
    assert len(by_id)==len(items)
    # Presentation is validated by the final site publication workflow.
    # This pre-cap replay checks ranking and accepted-evidence identity only.
    for row in prior:
        assert progressive.publication_card_matches(row,states[row['id']]),row['id']
        assert row['deep_lite_fit_points']==states[row['id']]['last_accepted_publication']['fit_points']
    view=ready.get('purchase_v3_view') or {}
    assert ready.get('purchase_v3_status',{}).get('status')=='available',ready.get('purchase_v3_status')
    assert_full_rank_scope(items,private_inputs[0],attach_inputs[0][0],view)
    print('V3_FULL_SCOPE_PARTITION',len(items),'ordinary',len(private_inputs[0]),
          'bundle-only',len(attach_inputs[0][0]),'rank inputs')
    assert view.get('source_observation_sha256')==before_prices[0]
    assert view.get('source_sale_sha256')==before_prices[1]
    assert view.get('items')
    assert view.get('bindings')==pub.bindings()
    assert view.get('canonical_v2_retained') is False
    assert view.get('ranking_authority')==pub.RANKING_AUTHORITY
    assert all(not any(k in r for k in ('total_score','purchase_score','deterministic_purchase_score','priority_rank')) for r in items)
    assert pub.verified_diagnostic_cards(ready)==view['catalog_items']
    assert len(items)>100, 'must use full scope, not visible slice'
    if pub.git_blob(pub.SIDE)==pub.LEGACY_SIDE_BLOB:
        offers={r['offer_id']:r for r in view['items']}
        shadow=offers.get('Sub_648168')
        # Exact alternatives are projected by the current model, not V2.
        if shadow:
            assert shadow['price_kzt']==2330
        print('LEGACY_SHADOW_ROUTES',[(r['offer_id'],r.get('price_kzt')) for r in view['items']
                                      if r['offer_id'] in {'Sub_156440','Sub_281112','Sub_648168'}])
    if current.get('schema_version')==3:
        assert view['commercial_freshness_contract']==pub.FRESHNESS_CONTRACT
        assert all(not model.timestamp(r.get('end_utc')) or model.timestamp(r['end_utc'])>clock for r in view['items'])
    by_id={r['id']:r for r in attach_inputs[0][0]}
    anchors=[r for r in view['items'] if r.get('anchor_publication_provenance')]
    expected_anchors=[r for r in view['items'] if by_id[r['anchor_family_id']].get('deep_lite_publication')]
    assert anchors==expected_anchors,'historical anchor provenance partition mismatch'
    if require_provisional:
        assert anchors,'frozen historical anchor did not reach V3'
    elif not anchors:
        current_anchors=[r for r in view['items'] if r['anchor_family_id'] in current_fit]
        assert current_anchors,'no verified current ordinary positive anchor reached V3'
        for offer in current_anchors:
            row=by_id[offer['anchor_family_id']]
            assert row['deep_lite']==states[row['id']]['deep_lite'],row['id']
    for offer in anchors:
        row=by_id[offer['anchor_family_id']]
        assert offer['anchor_publication_provenance']==row['deep_lite_publication']
    assert deep_lite.sha256(deep_lite.state())==before_state
    assert (pub.digest(pub.SIDE),pub.digest(pub.SALE))==before_prices
    print('LAST_ACCEPTED_V3_FULL_SCOPE_OK',len(items),'families',len(prior),'provisional',len(view['items']),'offers',len(anchors),'historical anchors; no collection')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--require-provisional',action='store_true')
    main(require_provisional=parser.parse_args().require_provisional)

"""Read-only real full-scope historical publication on existing commercial bytes.

No new Steam collection; freeze time to the already committed complete observation.
Never claim exact reproduction of the older pre-policy published catalogue.
"""
import json
import os
import tempfile
from contextlib import ExitStack
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

import build_final_visual_payload as producer
import purchase_v3_publication as pub
import purchase_offer_model_v3_shadow as model
import progressive_personalization as progressive
import deep_lite


def main():
    current=model.load(pub.SIDE)
    payload=model.load(pub.PRE/'chatgpt_payload.json')
    clock=model.timestamp((current.get('projection_manifest') or {}).get('completed_at_utc') or current['observed_at_utc'])
    assert pub.usable(current,payload['source_mailing_updated_at_utc'],clock), "stored commercial binding invalid"
    assert pub.digest(pub.SALE)==current['sale_sha256']
    before_state=deep_lite.sha256(deep_lite.state())
    before_prices=pub.digest(pub.SIDE),pub.digest(pub.SALE)
    states=progressive.build_state_index()
    old_fit={k for k,s in states.items() if (s.get('last_accepted_publication') or {}).get('fit_status')=='fit'}
    assert old_fit, 'expected real historical positive evaluations'
    class FrozenDateTime(datetime):
        @classmethod
        def now(cls,tz=None):
            return clock.astimezone(tz) if tz else clock.replace(tzinfo=None)
    class Captured(Exception):
        pass
    captured=[]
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
        stack.enter_context(patch.object(producer.priority_ranking,'build_purchase_breakdown',side_effect=AssertionError('live V2 purchase scoring forbidden')))
        import urllib.request
        import requests
        stack.enter_context(patch.object(urllib.request,'urlopen',side_effect=AssertionError('unexpected HTTP')))
        stack.enter_context(patch.object(requests.sessions.Session,'request',side_effect=AssertionError('unexpected HTTP')))
        for module in (producer,producer.base_builder,producer.base_builder.visual_builder,
                       progressive,producer.priority_ranking,producer.commercial_refresh):
            if hasattr(module,'datetime'):
                stack.enter_context(patch.object(module,'datetime',FrozenDateTime))
        try:
            producer.main()
        except Captured:
            pass
    assert len(captured)==1,'full producer did not reach pre-cap capture'
    ready=captured[0]
    items=ready['items']
    by_id={r['id']:r for r in items}
    prior=[r for r in items if r.get('deep_lite_publication')]
    assert prior
    assert len(by_id)==len(items)
    # Presentation is validated by the final site publication workflow.
    # This pre-cap replay checks ranking and accepted-evidence identity only.
    for row in prior:
        assert progressive.publication_card_matches(row,states[row['id']]),row['id']
        assert row['deep_lite_fit_points']==states[row['id']]['last_accepted_publication']['fit_points']
    view=ready.get('purchase_v3_view') or {}
    assert ready.get('purchase_v3_status',{}).get('status')=='available',ready.get('purchase_v3_status')
    assert view.get('full_family_count')==len(items)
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
    anchors=[r for r in view['items'] if r.get('anchor_publication_provenance')]
    assert anchors,'historical anchor did not reach V3'
    for offer in anchors:
        row=by_id[offer['anchor_family_id']]
        assert offer['anchor_publication_provenance']==row['deep_lite_publication']
    assert deep_lite.sha256(deep_lite.state())==before_state
    assert (pub.digest(pub.SIDE),pub.digest(pub.SALE))==before_prices
    print('LAST_ACCEPTED_V3_FULL_SCOPE_OK',len(items),'families',len(prior),'provisional',len(view['items']),'offers',len(anchors),'historical anchors; no collection')


if __name__=='__main__':
    main()

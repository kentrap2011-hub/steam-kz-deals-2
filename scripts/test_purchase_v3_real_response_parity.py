"""Real-response parity for the existing isolated shadow audit.

Called only inside its already authorized CI step. Record its existing public
Steam responses once, then run both collection paths entirely offline. No
additional live requests, production writes, or change to the audit trigger.
"""
import base64
import copy
import gzip
import hashlib
import json
import tempfile
import time
import urllib.request
from collections import Counter
from contextlib import ExitStack, contextmanager
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

import build_pre_ai_store_snapshot as store
import build_fixed_package_purchase_options as fixed
import build_pre_ai_fx_snapshot as fx
import collect_commercial_snapshot_v3 as consolidated
import collect_purchase_offer_v3_shadow as discovery
import purchase_ownership_evidence_v3 as ownership
import purchase_v3_publication as pub
from discovery_freshness import require_fresh_discovery

STEAM_PATH='/IStoreBrowseService/GetItems/v1/'
KINDS={0:'appid',1:'packageid',2:'bundleid'}


def request_keys(req):
    url=urlparse(req.full_url)
    if (url.scheme,url.netloc,url.path)!=('https','api.steampowered.com',STEAM_PATH):
        raise AssertionError('unexpected network in Steam capture/replay')
    payload=json.loads(parse_qs(url.query)['input_json'][0])
    assert set(payload)=={'ids','context','data_request'}
    assert payload['context']==consolidated.REQUEST['context']
    assert payload['data_request']==consolidated.REQUEST['data_request']
    keys=[next(iter(row.items())) for row in payload['ids']]
    assert all(len(row)==1 for row in payload['ids'])
    assert len(keys)==len(set(keys))
    return keys


class Capture:
    def __init__(self, audit_clock=None):
        # Replay calls store.main() with the same discovery chain. Check it
        # before live requests, while a stale checkout still has a precise
        # diagnosis instead of the collector's generic optional fallback.
        require_fresh_discovery(
            pub.model.load(store.MANIFEST),
            pub.model.load(store.SHORTLIST_INDEX),
            pub.model.load(store.MAILING_INDEX),
            audit_clock if audit_clock is not None else datetime.now(timezone.utc),
        )
        self.open=urllib.request.urlopen
        self.batches=[]
        self.rows={}
        self.network_seconds=0.0
        self.capture_started_at_utc=datetime.now(timezone.utc).isoformat()
        self.capture_completed_at_utc=None

    def __call__(self,req,*args,**kwargs):
        keys=request_keys(req)
        started=time.perf_counter()
        with self.open(req,*args,**kwargs) as response:
            raw=response.read()
        self.network_seconds+=time.perf_counter()-started
        self.capture_completed_at_utc=datetime.now(timezone.utc).isoformat()
        returned=(json.loads(raw).get('response') or {}).get('store_items') or []
        found={}
        for row in returned:
            key=(KINDS.get(row.get('item_type',0)),row.get('id'))
            if key not in keys or key in found:
                raise ValueError('conflicting or non-exact real Steam response')
            found[key]=row
        for key in keys:
            value=found.get(key)
            if key in self.rows and self.rows[key]!=value:
                raise ValueError('changed real response for same typed identity')
            self.rows[key]=value
        self.batches.append({'ids':[dict([key]) for key in keys],
                             'response_sha256':hashlib.sha256(raw).hexdigest(),
                             'response_base64':base64.b64encode(raw).decode('ascii')})
        return BytesIO(raw)

    def save(self,path,scope,clock):
        with gzip.open(path,'wt',encoding='utf-8') as fp:
            json.dump({'scope':scope,'clock':clock.isoformat(),
                       'clock_semantics':'isolated_simulation_not_historical_price_evidence',
                       'capture_started_at_utc':self.capture_started_at_utc,
                       'capture_completed_at_utc':self.capture_completed_at_utc,
                       'request':consolidated.REQUEST,'batches':self.batches},
                      fp,ensure_ascii=False,separators=(',',':'))


@contextmanager
def isolated_collection_clock(clock):
    """Align the isolated live capture with both subsequent frozen replays."""
    class Frozen(datetime):
        @classmethod
        def now(cls,tz=None):
            return clock.astimezone(tz) if tz else clock.replace(tzinfo=None)

    with ExitStack() as stack:
        for module in (consolidated,pub,store,fixed,fx,discovery,ownership):
            stack.enter_context(patch.object(module,'datetime',Frozen))
        yield


def comparable_view(value):
    # The source sidecar bytes differ by design (schema 2 vs 3). Validate
    # their actual binding first, then omit only that provenance hash.
    if isinstance(value,dict):
        return {k:comparable_view(v) for k,v in value.items() if k!='source_observation_sha256'}
    if isinstance(value,list):
        return [comparable_view(v) for v in value]
    return value


def freeze_personal_input(source, clock):
    """Build the actual complete pre-cap personal input once, at replay time.

    The legacy optional historical audit ran only for some PRs and wrote its
    handoff only for schemas 1/2. Neither condition is authority for this
    schema-3 comparison. Capture directly at the existing producer boundary,
    before commercial scoring, using only private temporary visual output.
    No extra collection, profile/media request or production write.
    """
    import os
    import requests
    import deep_lite
    import build_final_visual_payload as producer
    import collect_purchase_archive_history_v3 as archive
    import progressive_personalization as progressive

    visual_path=producer.OUT
    previous=pub.model.load(visual_path)
    visual_digest=pub.digest(visual_path)
    state_digest=deep_lite.sha256(deep_lite.state())
    canonical_payload=pub.model.load(pub.PRE/'chatgpt_payload.json')
    assert canonical_payload['source_mailing_updated_at_utc']==source, 'personal/commercial source mismatch'

    class FrozenDateTime(datetime):
        @classmethod
        def now(cls,tz=None):
            return clock.astimezone(tz) if tz else clock.replace(tzinfo=None)

    class Captured(Exception):
        pass

    captured=[]
    def capture(ready,items,payload,now):
        assert now==clock and payload==canonical_payload
        assert ready['source_mailing_updated_at_utc']==source
        ordinary = ready['items']
        assert items[:len(ordinary)] == ordinary, 'ordinary pre-cap projection differs'
        assert not any(row.get('bundle_only_analysis') for row in ordinary)
        private = items[len(ordinary):]
        assert all(row.get('bundle_only_analysis') is True
                   and row.get('bundle_member_offer_ids') and not row.get('offers')
                   and len(row.get('base_appids') or []) == 1
                   and row['id'] == 'game:' + row['base_appids'][0]
                   and 'current_price_rub' not in row
                   for row in private), 'invalid private bundle-only input'
        ids=[row['id'] for row in items]
        assert len(ids)==len(set(ids)) and len(ids)>100, 'expected full pre-cap scope'
        captured.append({'items':copy.deepcopy(items),'ordinary_count':len(ordinary),
                         'payload':copy.deepcopy(payload),'previous':previous})
        raise Captured()

    with tempfile.TemporaryDirectory(prefix='v3-personal-replay-') as td, ExitStack() as stack:
        output=Path(td)/'current.json'
        output.write_text(json.dumps(previous),encoding='utf-8')
        stack.enter_context(patch.object(producer,'OUT',output))
        stack.enter_context(patch.object(producer.base_builder.visual_builder,'OUT',output))
        stack.enter_context(patch.dict(os.environ,{'FORCE_VISUAL_BUILD':'1',
            'GIVEAWAY_VISUAL_REFRESH_ONLY':'0','COMMERCIAL_VISUAL_REFRESH_ONLY':'0'}))
        stack.enter_context(patch.object(pub,'attach_view',side_effect=capture))
        stack.enter_context(patch.object(pub,'collect_in_existing_step',side_effect=AssertionError('unexpected collection')))
        stack.enter_context(patch.object(producer.base_builder.visual_builder,'storebrowse_media',return_value={}))
        stack.enter_context(patch.object(producer.base_builder.visual_builder,'practical_facts',return_value={}))
        stack.enter_context(patch.object(producer.refiner,'fetch_bound_profile',return_value=(None,None)))
        # Profile content-change dates are diagnostic fields, not scoring
        # inputs. Use the actual fail-closed provenance implementation with
        # an offline source error: unknown remains None, never a fake date.
        dates=progressive.progressive_profile_content_dates
        dates._attested_date.cache_clear()
        stack.callback(dates._attested_date.cache_clear)
        stack.enter_context(patch.object(dates,'_get',side_effect=OSError('offline profile date provenance')))

        stack.enter_context(patch.object(producer.priority_ranking,'build_purchase_breakdown',
                                         side_effect=AssertionError('legacy purchase scoring forbidden')))
        stack.enter_context(patch.object(urllib.request,'urlopen',side_effect=AssertionError('unexpected personal input HTTP')))
        stack.enter_context(patch.object(requests.sessions.Session,'request',side_effect=AssertionError('unexpected personal input HTTP')))
        for module in (producer,producer.base_builder,producer.base_builder.visual_builder,
                       progressive,producer.priority_ranking,producer.commercial_refresh,deep_lite):
            if hasattr(module,'datetime'):
                stack.enter_context(patch.object(module,'datetime',FrozenDateTime))
        try:
            producer.main()
        except Captured:
            pass
    assert len(captured)==1, 'full producer did not reach personal projection boundary'
    assert pub.digest(visual_path)==visual_digest
    assert deep_lite.sha256(deep_lite.state())==state_digest
    result=captured[0]
    result['source']=source
    result['clock']=clock.isoformat()
    result['archive']=archive.collect(clock)
    assert result['archive']['as_of']==clock.isoformat()
    print('V3_FROZEN_PERSONAL_INPUT_READY',len(result['items']),source,clock.isoformat(),flush=True)
    return result


def compare_full_view(results,clock,*,frozen_inputs=None):
    import build_final_visual_payload as producer
    import build_pre_ai_chatgpt_payload as consumer
    import commercial_reconsideration_bridge as bridge
    import apply_fixed_package_purchase_options as package_options
    source=results['old']['doc']['scope']['source']
    assert source==results['new']['doc']['scope']['source']
    inputs=freeze_personal_input(source,clock) if frozen_inputs is None else frozen_inputs
    # The independent worker must use the exact same source and audit clock.
    # Its result is private process-local IPC, never a workflow artifact.
    assert inputs['source']==source and inputs['clock']==clock.isoformat()
    assert inputs['payload']['source_mailing_updated_at_utc']==source
    assert inputs['archive']['as_of']==clock.isoformat()
    family=pub.model.load(consumer.FAMILIES)
    taste=pub.model.load(consumer.TASTE)
    deals=pub.model.load(consumer.DEALS)
    effective=consumer.effective_taste_entries()
    equivalence=package_options.load_purchase_equivalence()
    views={}
    bridges={}
    previews={}
    scenarios={}
    import project_purchase_model_v3_site_preview as preview
    original_project=preview.project
    for kind in ('old','new'):
        row=results[kind]
        paths=row['paths']
        payload=copy.deepcopy(inputs['payload'])
        frozen_fx=pub.model.load(paths['fx'])['fx']
        payload['fx_binding']={k:frozen_fx[k] for k in ('kzt_per_rub','provider_updated_at_utc')}
        bridges[kind]=bridge.build_package_bridge_index(
            package_artifact=pub.model.load(paths['fixed']),family_graph=family,
            store_entries=pub.model.load(paths['store'])['entries'],
            taste_projection_entries=taste['entries'],effective_taste_entries=effective,
            deal_entries=deals['entries'],kzt_per_rub=frozen_fx['kzt_per_rub'],
            purchase_equivalence=equivalence,source_stamp=row['doc']['scope']['source'])
        items=copy.deepcopy(inputs['items'])
        ready={'items':items[:inputs['ordinary_count']]}
        with ExitStack() as isolated:
            for module,values in ((pub,{'SIDE':row['side'],'SALE':row['sale'],'PRE':paths['store'].parent}),
                                  (store,{'STORE_OUT':paths['store'],'METADATA_OUT':paths['content']}),
                                  (fixed,{'OUT':paths['fixed']}),(fx,{'OUT':paths['fx']})):
                for key,value in values.items():
                    isolated.enter_context(patch.object(module,key,value))
            isolated.enter_context(patch('collect_purchase_archive_history_v3.collect',
                                         return_value=copy.deepcopy(inputs['archive'])))
            projected=[]
            def capture_preview(*args,**kwargs):
                result=original_project(*args,**kwargs)
                projected.append(copy.deepcopy(result))
                scenarios[kind]=copy.deepcopy(args[0]['joint_current_scenario'])
                return result
            with patch.object(preview,'project',side_effect=capture_preview):
                pub.attach_view(ready,items,payload,clock)
            assert len(projected)==1, 'expected exactly one validated current-scope preview'
            previews[kind]=projected[0]
            assert ready.get('purchase_v3_status',{}).get('status')=='available',(kind,ready.get('purchase_v3_status'))
            producer.annotate_v3_provisional(ready,items)
            producer.project_v3_catalog(ready,items,inputs['previous'],clock)
            pub.project_selected_offer_savings(ready)
            view=ready[pub.VIEW]
            view.update(canonical_v2_retained=False,ranking_authority=pub.RANKING_AUTHORITY)
            pub.seal_verified_view(ready,clock)
            assert ready['purchase_v3_status']['status']=='available'
            assert view['source_observation_sha256']==pub.digest(row['side'])
            assert view['source_sale_sha256']==pub.digest(row['sale'])
            assert pub.verified_diagnostic_cards(ready)==view['catalog_items']
            assert view['full_family_count']==len(items)>100
            views[kind]=view
    assert bridges['old']==bridges['new'],'real response bridge differs'
    assert comparable_view(views['old'])==comparable_view(views['new']),'real response V3 ranking/cards differ'
    assert len(views['new']['items'])==100,'expected full 100 offers on comparable source'
    # The strict projector already validated every offer and alternative on
    # the exact same full producer input. Do not compare this current scope
    # with a rolling historical published catalogue from another cycle.
    assert previews['old']==previews['new'], 'read-only preview differs on identical input'
    validated=previews['new']
    assert validated['mode']=='inactive_purchase_ranking_preview'
    assert validated['publication_allowed'] is False
    assert validated['external_lookup_allowed_in_ui'] is False
    assert validated['ranking_calculation_allowed_in_ui'] is False
    assert validated['item_count']==len(validated['items'])==100
    assert validated['source_mailing_updated_at_utc']==source
    assert pub.model.timestamp(validated['commercial_observed_at_utc'])==clock
    assert pub.model.timestamp(validated['semantic_snapshot_at_utc'])==clock
    print('V3_REAL_RESPONSE_FULL_VIEW_PARITY',json.dumps({
        'frozen_personal_family_count':len(inputs['items']),'selected_offer_count':len(views['new']['items']),
        'bridge_stats':bridges['new'][1],
        'offers_sha256':consolidated.canonical_digest(views['new']['items']),
        'cards_excluding_schema_specific_observation_sha256':consolidated.canonical_digest(comparable_view(views['new']['catalog_items'])),
        'same_frozen_semantic_and_archive_inputs':True,'scoring_or_ui_network_requests':0
    },sort_keys=True),flush=True)
    assert scenarios['old']==scenarios['new'], 'joint scenario differs on identical input'
    return validated, scenarios['new']


def replay(capture,actual,out,*,wall_clock,frozen_inputs=None):
    clock=pub.model.timestamp(actual['observed_at_utc'])
    scope=pub.collection_scope()
    assert actual['scope']==scope and clock is not None
    capture.save(out/'purchase-model-v3-real-response-fixture.json.gz',scope,clock)
    frozen_fx=pub.model.load(fx.OUT)['fx']
    fx_url=pub.model.load(fx.CONTRACT)['fx']['source_url']
    # Preserve the already committed exact provider rate/timestamp. This is
    # not a newly captured raw FX reply; the actual Steam rows are unchanged.
    fx_reply=json.dumps({'result':'success','base_code':'RUB',
        'rates':{'KZT':frozen_fx['kzt_per_rub']},
        'time_last_update_unix':int(pub.model.timestamp(frozen_fx['provider_updated_at_utc']).timestamp())}).encode()
    calls=[]
    def offline(req,*args,**kwargs):
        if req.full_url==fx_url:
            calls.append(('fx',1))
            return BytesIO(fx_reply)
        keys=request_keys(req)
        missing=[key for key in keys if key not in capture.rows]
        if missing:
            raise AssertionError('replay requests uncaptured exact identity '+str(missing[:5]))
        calls.append(('steam',len(keys)))
        # Regroup real exact typed rows in request order. Preserve actual
        # omissions; do not synthesize row fields, aliases, or default prices.
        rows=[capture.rows[key] for key in keys if capture.rows[key] is not None]
        return BytesIO(json.dumps({'response':{'store_items':rows}},
                                  ensure_ascii=False,separators=(',',':')).encode())

    class Frozen(datetime):
        @classmethod
        def now(cls,tz=None):
            return clock.astimezone(tz) if tz else clock.replace(tzinfo=None)

    history=(pub.PRE/'history_snapshot.json').read_bytes()
    source=scope['source']
    path_io=[0.0]
    def measured_method(method):
        original=getattr(Path,method)
        def timed(path,*args,**kwargs):
            started=time.perf_counter()
            try:
                return original(path,*args,**kwargs)
            finally:
                path_io[0]+=time.perf_counter()-started
        return timed

    before_paths=[pub.SIDE,pub.SALE,*consolidated.projection_paths().values()]
    before={path:pub.digest(path) for path in before_paths}
    results={}
    with tempfile.TemporaryDirectory(prefix='v3-real-response-replay-') as td, ExitStack() as stack:
        root=Path(td)
        for module in (consolidated,pub,store,fixed,fx,discovery,ownership):
            stack.enter_context(patch.object(module,'datetime',Frozen))
        stack.enter_context(patch.object(pub,'mode',return_value='visible'))
        stack.enter_context(patch.object(urllib.request,'urlopen',side_effect=offline))
        import requests
        stack.enter_context(patch.object(requests.sessions.Session,'request',side_effect=AssertionError('unexpected HTTP')))
        for method in ('read_bytes','read_text','write_bytes','write_text'):
            stack.enter_context(patch.object(Path,method,measured_method(method)))
        for kind in ('old','new'):
            directory=root/kind
            directory.mkdir()
            (directory/'history_snapshot.json').write_bytes(history)
            paths={k:directory/p.name for k,p in consolidated.projection_paths().items()}
            side=directory/'side.json'
            sale=directory/'sale.json'
            with ExitStack() as isolated:
                for module,values in ((pub,{'SIDE':side,'SALE':sale,'PRE':directory}),
                    (store,{'OUT_DIR':directory,'STORE_OUT':paths['store'],'METADATA_OUT':paths['content']}),
                    (fixed,{'OUT':paths['fixed']}),(fx,{'OUT':paths['fx']})):
                    for key,value in values.items():
                        isolated.enter_context(patch.object(module,key,value))
                calls.clear()
                path_io[0]=0
                started=time.perf_counter()
                if kind=='old':
                    store.main()
                    pub.collect_in_existing_step()
                    fx.main(store_path=paths['store'])
                else:
                    consolidated.main()
                wall=time.perf_counter()-started
                io=path_io[0]
                doc=pub.model.load(side)
                assert doc['status']=='complete',(kind,doc.get('reason'))
                assert pub.usable(doc,source,clock),(kind,'invalid replay evidence')
                results[kind]={'doc':doc,'paths':paths,'side':side,'sale':sale,
                    'wall_seconds':wall,'path_io_seconds':io,
                    'calls':dict(Counter(k for k,n in calls)),
                    'projection_bytes':sum(p.stat().st_size for p in paths.values()),
                    'side_bytes':side.stat().st_size}
                if kind=='new':
                    saved={path:path.read_bytes() for path in (side,sale,*paths.values())}
                    calls.clear()
                    path_io[0]=0
                    started=time.perf_counter()
                    consolidated.main()
                    results['reuse']={'wall_seconds':time.perf_counter()-started,
                                      'path_io_seconds':path_io[0],'calls':dict(Counter(k for k,n in calls))}
                    assert not calls,'same-cycle replay made a commercial request'
                    assert saved=={path:path.read_bytes() for path in saved}
        old,new=results['old'],results['new']
        for key in old['paths']:
            left=pub.model.load(old['paths'][key])
            right=pub.model.load(new['paths'][key])
            for doc in (left,right):
                for field in ('elapsed_seconds','elapsed_seconds_shared_pass'):
                    doc.pop(field,None)
            assert left==right,'real response projection mismatch: '+key
        for field in ('public','personal'):
            assert old['doc'][field]==new['doc'][field],'real V3 mismatch: '+field
        assert old['sale'].read_bytes()==new['sale'].read_bytes(),'exact sale bytes mismatch'
        assert old['doc']['metrics']['optimization_audit']==new['doc']['metrics']['optimization_audit']
        old_phases=old['doc']['metrics']['requests_by_phase']
        new_phases=new['doc']['metrics']['requests_by_phase']
        old_store=pub.model.load(old['paths']['store'])['request_count']
        assert old['calls']['steam']==old_store+sum(old_phases.values())
        assert new['calls']['steam']==sum(new_phases.values())
        assert new['calls']['steam']<=old['calls']['steam']
        assert new_phases['store_content_collection']==old_store
        assert sum(v for k,v in new_phases.items() if k!='store_content_collection')<=sum(old_phases.values())
        assert old['calls']['fx']==new['calls']['fx']==1
        assert len(capture.batches)==sum(actual['metrics']['requests_by_phase'].values())
        # The reference audit for the same discovery universe was 6+59.
        if old_store==6 and sum(old_phases.values())==59:
            assert new['calls']['steam']<=65
            assert sum(v for k,v in new_phases.items() if k!='store_content_collection')<=59
        with patch.object(urllib.request,'urlopen',side_effect=AssertionError('unexpected scoring HTTP')):
            validated_preview, joint_scenario=compare_full_view(results,clock,frozen_inputs=frozen_inputs)
        assert not calls
        print('V3_REAL_RESPONSE_PARITY',json.dumps({
            'source':source,'clock':clock.isoformat(),'real_capture_batches':len(capture.batches),
            'real_capture_http_seconds':capture.network_seconds,
            'exact_typed_identities':len(capture.rows),'confirmed_omissions':sum(v is None for v in capture.rows.values()),
            'old_store_batches':old_store,'old_fixed_v3_batches':sum(old_phases.values()),
            'new_requests_by_phase':new_phases,
            'old_cache_reads':old['doc']['metrics']['reused_item_reads'],
            'new_cache_reads':new['doc']['metrics']['reused_item_reads'],
            'measurements':{k:{f:v for f,v in x.items() if f in ('wall_seconds','path_io_seconds','calls','projection_bytes','side_bytes')} for k,x in results.items()},
            'fx_origin':'committed_rate_and_provider_timestamp_not_raw_reply',
            'identical_projections':True,'identical_public_personal_sale':True,'zero_same_cycle_requests':True
        },sort_keys=True),flush=True)
        assert before=={path:pub.digest(path) for path in before_paths},'production inputs changed'
        # Emit only after all real-response, scope, seal, ranking and byte
        # parity assertions have passed. Never publish or reuse an old preview.
        target=(out/'purchase-model-v3-site-preview.json').resolve()
        assert not target.is_relative_to(pub.ROOT.resolve())
        with target.open('x',encoding='utf-8') as fp:
            json.dump(validated_preview,fp,ensure_ascii=False,separators=(',',':'))
        # The strict projector used the exact current-scope scenario, not the
        # older visual's membership or timestamp. Bind a separate audit-only
        # handoff to both replayed commercial inputs and actual capture.
        from test_purchase_v3_audit_clock import audit_digest
        for field in ('public','personal'):
            assert actual[field]==new['doc'][field], 'actual/replayed commercial input differs: '+field
        payload=pub.model.load(pub.PRE/'chatgpt_payload.json')
        owner=pub.model.load(pub.OWNER)
        artifact={'clock':clock.isoformat(),'wall_clock':wall_clock.isoformat(),
            'capture_started_at_utc':capture.capture_started_at_utc,
            'capture_completed_at_utc':capture.capture_completed_at_utc,
            'clock_semantics':'isolated_simulation_not_historical_price_evidence',
            'publication_allowed':False,'source':source,'scenario':joint_scenario}
        for key,value in (('scope',scope),('public',actual['public']),('personal',actual['personal']),
                          ('payload',payload),('owner',owner),('scenario',joint_scenario),
                          ('preview',validated_preview)):
            artifact[key+'_sha256']=audit_digest(value)
        target_joint=out/'purchase-model-v3-isolated-joint.json'
        assert not target_joint.resolve().is_relative_to(pub.ROOT.resolve())
        with target_joint.open('x',encoding='utf-8') as fp:
            json.dump(artifact,fp,ensure_ascii=False,separators=(',',':'))
        print('V3_CURRENT_SCOPE_PREVIEW',json.dumps({'source':source,
            'clock':clock.isoformat(),'cards':validated_preview['item_count'],
            'sha256':pub.digest(target),'publication_allowed':False},sort_keys=True),flush=True)

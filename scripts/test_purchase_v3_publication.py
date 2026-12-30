"""Offline integration regression: no requests and no writes to real repository."""
import hashlib
import unittest
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path
from datetime import datetime, timezone, timedelta
import json
from copy import deepcopy
from contextlib import contextmanager
import purchase_v3_publication as p
import build_fixed_package_purchase_options as fixed
import purchase_offer_model_v3_shadow as m


# Historical evidence is bound to the exact ownership input, not today's
# expanding Steam library. Replay only this input from its own immutable
# prepared commit; keep the real current validator and every other binding.
# This later genuine ownership revision must still fail closed.
OWNER_PATH='config/steam_owned_library.json'
CHANGED_OWNER_PIN='564b126ccb2725242913df81b1d22e4301314f26'


@contextmanager
def pinned_material(ref, relative):
    path=(p.ROOT/relative).resolve()
    material=p.git_bytes('show',ref+':'+relative)
    old_bytes,old_text=Path.read_bytes,Path.read_text

    def read_bytes(target):
        return material if target.resolve()==path else old_bytes(target)

    def read_text(target,encoding=None,errors=None,**kwargs):
        if target.resolve()==path:
            return material.decode(encoding or 'utf-8',errors or 'strict')
        return old_text(target,encoding=encoding,errors=errors,**kwargs)

    with patch.object(Path,'read_bytes',read_bytes),patch.object(Path,'read_text',read_text):
        yield


def pinned_ownership(ref):
    return pinned_material(ref, OWNER_PATH)


class PublicationTest(unittest.TestCase):
    def setUp(self):
        self.now=datetime.now(timezone.utc)
        self.source=(self.now-timedelta(minutes=10)).isoformat()

    def test_v3_personal_projection_independent_of_legacy_purchase_score(self):
        import priority_ranking as rank
        import progressive_personalization as progressive
        rows=[
            {'id':'game:1','title':'Current','base_appids':['1'],'family_type':'base_game',
             'analysis_state':'analyzed_fit','ranking_stage':'deep_fit','fit':'strong',
             'analysis_semantic_source':'deep_lite','deep_lite_fit_points':42.125,
             'wishlist':True,'current_price_rub':100},
            {'id':'game:2','title':'Prior','base_appids':['2'],'family_type':'base_game',
             'analysis_state':'analyzed_fit','ranking_stage':'deep_fit','fit':'moderate',
             'analysis_semantic_source':'deep_lite_last_accepted','deep_lite_fit_points':35,
             'deep_lite_publication':{'refresh_pending':True},'current_price_rub':500},
            {'id':'game:3','title':'Pending','base_appids':['3'],'family_type':'base_game',
             'analysis_state':'not_analyzed','ranking_stage':'not_analyzed','current_price_rub':20},
        ]
        with patch.object(rank,'build_purchase_breakdown',side_effect=AssertionError('legacy scorer invoked')):
            projected=progressive.prepare_personal_projection(deepcopy(rows),self.now)
            accepted=m.accepted_game_index(projected)
            self.assertEqual(set(accepted),{'1','2'})
            self.assertEqual(accepted['1']['personal_score'],46.1)
            self.assertEqual(accepted['2']['personal_score'],35)
            self.assertTrue(accepted['2']['deep_lite_publication']['refresh_pending'])
            self.assertTrue(all('total_score' not in x and 'priority_rank' not in x for x in projected))
        legacy,_=progressive.apply_legacy_purchase_order(deepcopy(projected),self.now)
        legacy_index=m.accepted_game_index(legacy)
        self.assertEqual({k:v['personal_score'] for k,v in accepted.items()},
                         {k:v['personal_score'] for k,v in legacy_index.items()})
        self.assertEqual({k:v['ranking_stage_rank'] for k,v in accepted.items()},
                         {k:v['ranking_stage_rank'] for k,v in legacy_index.items()})
        self.assertEqual([x['priority_rank'] for x in legacy],[1,2,3])
        # Exact old personal calculation compared against original Git code on
        # both accepted and pending paths; no external fetch or rescoring.
        historical=p.git_bytes('show',p.ARCHIVE_ORIGIN['prepared_commit']+':scripts/priority_ranking.py')
        old={}
        exec(compile(historical,'historical_priority_ranking.py','exec'),old)
        policy=rank.load_final_policy()
        for row in rows[:2]:
            self.assertEqual(rank.build_score_breakdown(row,policy),old['build_score_breakdown'](row,policy))

    def test_live_projection_and_diagnostics_do_not_use_v2(self):
        import build_final_visual_payload as final
        import build_ranking_lookup as lookup
        import priority_ranking as rank
        offer={'offer_id':'Sub_1','anchor_family_id':'game:1','rank':1,'score':77,
               'price_rub':100,'price_kzt':500,'automatic_purchase_authorized':False,
               'store_url':'https://store.steampowered.com/sub/1/',
               'end_utc':(self.now+timedelta(days=2)).isoformat()}
        family={'id':'game:1','title':'Game','personal_score':42,
                'score_breakdown':{'personal_score':42,'personal_max':60,'purchase_score':31,'total_score':73},
                'priority_rank':99,'purchase_score':31,'total_score':73}
        card={**family,'priority_rank':1,'purchase_v3':offer,'current_price_rub':100,
              'current_price_kzt':500,'sale_end_utc':offer['end_utc'],'web_url':offer['store_url']}
        view={'mode':'optional_purchase_ranking_v3','publication_allowed':True,
              'canonical_v2_retained':False,'ranking_authority':p.RANKING_AUTHORITY,
              'source_mailing_updated_at_utc':self.source,
              'commercial_observed_at_utc':self.now.isoformat(),
              'semantic_snapshot_at_utc':self.now.isoformat(),
              'source_observation_sha256':'a'*64,'source_sale_sha256':'b'*64,
              'bindings':{'x':'y'},'item_count':1,'items':[offer],'catalog_items':[card]}
        snapshot={'items':[family,{'id':'legacy-only','priority_rank':1,'purchase_score':40}],
                  p.VIEW:view,'purchase_ranking_authority':p.RANKING_AUTHORITY,
                  'purchase_v3_status':{'status':'available','source_mailing_updated_at_utc':self.source}}
        with patch.object(p,'bindings',return_value={'x':'y'}),patch.object(final,'bound_paid_source_funnel',return_value=None):
            p.seal_verified_view(snapshot,self.now)
            with patch.object(rank,'build_purchase_breakdown',side_effect=AssertionError('old purchase scoring')):
                final.cap_visible_paid_offers(snapshot,full_ranked_scope=True)
            self.assertEqual([x['id'] for x in snapshot['items']],['game:1'])
            self.assertEqual(snapshot['items'][0]['priority_rank'],1)
            self.assertNotIn('purchase_score',snapshot['items'][0])
            self.assertNotIn('purchase_score',snapshot['items'][0]['score_breakdown'])
            self.assertEqual(snapshot['items'][0]['personal_score'],42)
            self.assertEqual(snapshot['processing_status']['ranked_internal_paid_offer_count'],2)
            self.assertEqual(snapshot['processing_status']['visible_paid_offer_count'],1)
            row=lookup.v3_compact_row(p.verified_diagnostic_cards(snapshot)[0],snapshot['purchase_v3_status'])
            self.assertEqual(row['total_score'],77)
            self.assertNotIn('purchase_score',row)
            self.assertFalse(row['prices_historical'])
            import isolate_site_publication_defects as isolation
            old_offer=deepcopy(snapshot[p.VIEW]['items'])
            old_verified=snapshot['purchase_v3_status']['verified_at_utc']
            snapshot['items'][0]['summary']='Проверенное описание'
            snapshot['items'][0]['publication_presentation_state']={'explanations':'quarantined'}
            self.assertTrue(isolation.finalize_v3_presentation(snapshot))
            self.assertEqual(p.verified_diagnostic_cards(snapshot)[0]['summary'],'Проверенное описание')
            self.assertEqual(snapshot[p.VIEW]['items'],old_offer)
            self.assertEqual(snapshot['purchase_v3_status']['verified_at_utc'],old_verified)
            self.assertEqual(p.verified_diagnostic_cards(snapshot)[0]['publication_presentation_state']['explanations'],'quarantined')
            previous=deepcopy(snapshot)
            snapshot['purchase_v3_status'].update(status='stale',prices_historical=True)
            self.assertFalse(isolation.finalize_v3_presentation(snapshot))
            final.cap_visible_paid_offers(snapshot,full_ranked_scope=False)
            self.assertEqual(snapshot['items'],[])
            self.assertEqual(snapshot['processing_status']['visible_paid_offer_count'],0)
            row=lookup.v3_compact_row(p.verified_diagnostic_cards(snapshot)[0],snapshot['purchase_v3_status'])
            self.assertTrue(row['prices_historical'])
            self.assertEqual(row['personal_score_status'],'historical')
            self.assertEqual(row['rank'],1)
            previous[p.VIEW]['items'][0]['score']=99
            self.assertEqual(p.verified_diagnostic_cards(previous),[])
            self.assertEqual(p.verified_diagnostic_cards({'items':[family]}),[])

    def test_source_age_and_binding(self):
        doc={'status':'complete','source_mailing_updated_at_utc':self.source,
             'observed_at_utc':self.now.isoformat(),'bindings':{'x':'y'}}
        self.assertTrue(p.fresh(doc,self.source,self.now,{'x':'y'}))
        self.assertFalse(p.fresh(doc,self.source,self.now,{'x':'z'}))
        self.assertFalse(p.fresh(doc,'other',self.now,{'x':'y'}))
        start=m.timestamp(self.source)
        for hours in (18, 19, 30):
            self.assertTrue(p.fresh(doc,self.source,start+timedelta(hours=hours),{'x':'y'}))
        self.assertFalse(p.fresh(doc,self.source,start+timedelta(hours=30,microseconds=1),{'x':'y'}))
        self.assertFalse(p.fresh(doc,self.source,start-timedelta(seconds=1),{'x':'y'}))
        self.assertFalse(p.fresh(dict(doc,observed_at_utc=None),self.source,self.now,{'x':'y'}))
        self.assertFalse(p.fresh([],self.source,self.now,{'x':'y'}))

    def test_new_collection_requires_current_cycle_but_publication_lasts_30h(self):
        import test_purchase_v3_real_response_parity as parity
        # The Dec 15 audit observed new prices against yesterday's mailing.
        # A new observation must never extend the original source deadline.
        source='2026-12-14T20:16:32.690579+00:00'
        deadline=datetime.fromisoformat('2026-12-15T19:59:59.999999+00:00')
        chain={
            parity.store.MANIFEST:dict(updated_at_utc=source,complete=True,shortlist_items=1),
            parity.store.SHORTLIST_INDEX:dict(source_updated_at_utc=source,source_complete=True,item_count=1),
            parity.store.MAILING_INDEX:dict(source_updated_at_utc=source,source_complete=True,
                                            manifest_complete=True,item_count=1,source_item_count=1),
        }
        with patch.object(m,'load',side_effect=chain.__getitem__), patch.object(parity,'datetime') as clock:
            for offset in (-1,0,1):
                with self.subTest(microseconds_from_deadline=offset):
                    now=deadline+timedelta(microseconds=offset)
                    clock.now.return_value=now
                    doc=dict(status='complete',source_mailing_updated_at_utc=source,
                             observed_at_utc=now.isoformat(),bindings={'x':'y'})
                    self.assertTrue(p.fresh(doc,source,now,{'x':'y'}))
                    if offset<=0:
                        self.assertEqual(parity.Capture().batches,[])
                    else:
                        with self.assertRaisesRegex(RuntimeError,'candidate_universe_not_rebuilt_for_current_production_cycle'):
                            parity.Capture()

    def test_disabled_and_collect_only_leave_v2_unchanged(self):
        for mode in ('disabled','collect'):
            ready={'items':[{'id':'game:1'}],'giveaways':[1],p.VIEW:{},'purchase_v3_status':{}}
            with patch.object(p,'mode',return_value=mode):
                p.attach_view(ready,ready['items'],{},self.now)
            self.assertEqual(ready,{'items':[{'id':'game:1'}],'giveaways':[1], 'purchase_v3_status':{'status':'unavailable','reason':'publication_mode_not_visible'}})

    def test_missing_source_and_rollback(self):
        ready={'items':[{'id':'game:1'}],p.VIEW:{'old':True}}
        with TemporaryDirectory() as td, patch.object(p,'SIDE',Path(td)/'missing.json'), patch.object(p,'mode',return_value='visible'):
            p.attach_view(ready,ready['items'],{'source_mailing_updated_at_utc':self.source},self.now)
            self.assertNotIn(p.VIEW,ready)
            self.assertEqual(ready['purchase_v3_status']['status'],'unavailable')
            self.assertEqual(ready['items'],[{'id':'game:1'}])
        with patch.object(p,'mode',return_value='disabled'):
            p.retain_or_clear_view(ready,self.now)
            self.assertEqual(ready['purchase_v3_status']['status'],'unavailable')

    def test_verified_last_good_is_exact_and_fail_closed(self):
        stamp=self.source
        verified=self.now
        offer={'offer_id':'Sub_1','anchor_family_id':'game:1','rank':1,'score':75,
               'price_rub':100,'price_kzt':500,'automatic_purchase_authorized':False,
               'store_url':'https://store.steampowered.com/sub/1/',
               'end_utc':(verified+timedelta(days=2)).isoformat()}
        card={'id':'game:1','priority_rank':1,'purchase_v3':deepcopy(offer),
              'current_price_rub':100,'current_price_kzt':500,'sale_end_utc':offer['end_utc'],
              'web_url':offer['store_url']}
        view={'mode':'optional_purchase_ranking_v3','publication_allowed':True,
              'canonical_v2_retained':True,'source_mailing_updated_at_utc':stamp,
              'commercial_observed_at_utc':verified.isoformat(),
              'semantic_snapshot_at_utc':verified.isoformat(),'bindings':{'x':'y'},
              'source_observation_sha256':'a'*64,'source_sale_sha256':'b'*64,
              'item_count':1,'items':[offer],'catalog_items':[card]}
        previous={p.VIEW:view,'purchase_v3_status':{'status':'available','source_mailing_updated_at_utc':stamp}}
        with patch.object(p,'mode',return_value='visible'),patch.object(p,'bindings',return_value={'x':'y'}):
            p.seal_verified_view(previous,verified)
            self.assertEqual(previous['purchase_v3_status']['status'],'available')
            self.assertEqual(previous['purchase_v3_status']['verified_view_sha256'],p.view_sha256(view))
            ready={'items':[{'id':'legacy'}]}
            later=verified+timedelta(hours=31)
            self.assertTrue(p.carry_last_good_view(ready,previous,later))
            self.assertEqual(ready[p.VIEW],view)
            self.assertEqual(ready['purchase_v3_status']['status'],'stale')
            self.assertTrue(ready['purchase_v3_status']['prices_historical'])
            self.assertEqual(ready['purchase_v3_status']['verified_at_utc'],verified.isoformat())
            self.assertTrue(p.carry_last_good_view({},ready,later))
            broken=deepcopy(previous)
            broken[p.VIEW]['items'][0]['score']=99
            self.assertFalse(p.carry_last_good_view({},broken,later))
            unsealed=deepcopy(previous)
            del unsealed['purchase_v3_status']['verified_view_sha256']
            self.assertFalse(p.carry_last_good_view({},unsealed,later))
            self.assertFalse(p.carry_last_good_view({},previous,verified-timedelta(seconds=1)))
            with patch.object(p,'bindings',return_value={'x':'changed'}):
                self.assertFalse(p.carry_last_good_view({},previous,later))
            self.assertTrue(p.collection_delayed(None,stamp,later))
            self.assertTrue(p.collection_delayed({'status':'complete','source_mailing_updated_at_utc':stamp,
                'observed_at_utc':verified.isoformat()},stamp,later))
            self.assertFalse(p.collection_delayed({'status':'complete','source_mailing_updated_at_utc':'bad'},stamp,later))

    def test_registered_archive_recovery_uses_exact_real_git_source(self):
        # This test runs in the existing full-depth package CI checkout.
        import subprocess
        base='e7d642883457dbbe6a9ad8129960140945527fcc'
        previous=json.loads(p.git_bytes('show',base+':'+p.ARCHIVE_VISUAL))
        original_git=p.git_bytes
        def exact_base(*args):
            if args==('show','HEAD:'+p.ARCHIVE_VISUAL):
                return original_git('show',base+':'+p.ARCHIVE_VISUAL)
            return original_git(*args)
        # Reproduce the exact original pre-cutover state without modifying a file.
        now=m.timestamp('2026-12-09T03:44:00Z')
        with patch.object(p,'git_bytes',side_effect=exact_base),patch.object(p,'mode',return_value='visible'), \
             pinned_ownership(p.ARCHIVE_ORIGIN['prepared_commit']), \
             pinned_material(p.ARCHIVE_ORIGIN['prepared_commit'], 'config/mailing_policy.json'):
            ready={}
            self.assertTrue(p.recover_registered_legacy_view(ready,previous,now))
            self.assertEqual(ready['purchase_v3_status']['status'],'stale')
            self.assertEqual(ready['purchase_v3_status']['archive_origin'],p.ARCHIVE_ORIGIN)
            historical=json.loads(original_git('show',p.ARCHIVE_ORIGIN['commit']+':'+p.ARCHIVE_VISUAL))
            self.assertEqual(ready[p.VIEW],historical[p.VIEW])
            self.assertEqual(ready[p.VIEW]['item_count'],100)
            self.assertEqual(ready['purchase_v3_status']['verified_view_sha256'],p.view_sha256(historical[p.VIEW]))
            self.assertTrue(p.carry_last_good_view({},ready,now+timedelta(minutes=1)))
            with patch.object(p,'ARCHIVE_FALLBACK_BLOB','0'*40):
                self.assertFalse(p.recover_registered_legacy_view({},previous,now))
            self.assertFalse(p.recover_registered_legacy_view({},dict(previous,generated_at_utc='changed'),now))
            self.assertEqual(p.digest(p.OWNER),historical[p.VIEW]['bindings'][OWNER_PATH])
            with pinned_ownership(CHANGED_OWNER_PIN):
                self.assertNotEqual(p.digest(p.OWNER),historical[p.VIEW]['bindings'][OWNER_PATH])
                rejected={}
                self.assertFalse(p.recover_registered_legacy_view(rejected,previous,now))
                self.assertEqual(rejected,{})
                self.assertFalse(p.carry_last_good_view({},ready,now+timedelta(minutes=1)))

    def test_offer_explanations_frozen_strayed_lights(self):
        # Same immutable KZ commercial evidence and accepted anchor as the sealed
        # 10 Dec publication. Git archive is pinned as well, not today's history.
        from project_purchase_model_v3_site_preview import project
        from purchase_ownership_evidence_v3 import shadow_ownership
        import collect_purchase_archive_history_v3 as archive
        pin='3e495ed776b71fd0deaaa9c92fa6305bca65d56e'
        def frozen(path):
            return json.loads(p.git_bytes('show',pin+':'+path))
        pre='data/production/pre_ai/'
        visual=frozen('data/production/visual/current.json')
        view=visual[p.VIEW]
        anchor=next(c for c in view['catalog_items'] if c['id']=='game:2162020')
        expected=anchor['purchase_v3']
        clock=m.timestamp(view['commercial_observed_at_utc'])
        obs=frozen(pre+'purchase_v3_current_observations.json')
        metadata=frozen(pre+'content_metadata.json')
        fixed=frozen(pre+'fixed_package_options.json')
        store=frozen(pre+'store_snapshot.json')
        policy=frozen('config/purchase_offer_model_v3_shadow.json')
        mailing=frozen('config/mailing_policy.json')
        old_model=p.git_bytes('show',pin+':scripts/purchase_offer_model_v3_shadow.py')
        self.assertTrue(p.bundle_scope_model_compatible(
            hashlib.sha256(old_model).hexdigest(),p.digest(p.ROOT/p.BUNDLE_SCOPE_MODEL_PATH)))
        self.assertEqual(frozen('config/purchase_v3_content_evidence.json'),m.load(p.CONTENT_EVIDENCE))
        original_git=archive.git
        def exact_git(*args):
            return original_git(*(pin if arg=='HEAD' else arg for arg in args))
        with patch.object(archive,'git',side_effect=exact_git):
            history_archive=archive.collect(clock)['entries']
        extra=p.scoring_evidence(shadow_ownership(frozen('config/steam_owned_library.json')),history_archive)
        # Exact accepted anchor; other three member IDs have no accepted score
        # for these routes. All commercial inputs remain present for comparators.
        scenario=m.replay([anchor],store,fixed,metadata,frozen(pre+'history_snapshot.json'),extra,
                          clock,view['fx_rate_from_frozen_payload'],policy,mailing,
                          current_inputs=(obs['public'],obs['personal']))
        # No private assessment: full numerical output is identical to the
        # exact historical scorer, not just the three displayed route totals.
        historical={}
        exec(compile(old_model,'frozen_purchase_model.py','exec'),historical)
        self.assertEqual(scenario,historical['replay'](
            [anchor],store,fixed,metadata,frozen(pre+'history_snapshot.json'),extra,
            clock,view['fx_rate_from_frozen_payload'],policy,mailing,
            current_inputs=(obs['public'],obs['personal'])))
        from bundle_member_analysis import select_members, typed_games
        current_offers,_,_=m.combined_current_offers(obs['public'],obs['personal'],{},clock,
            shadow_ownership(frozen('config/steam_owned_library.json')))
        typed=typed_games(metadata,fixed)
        members=select_members(current_offers,typed,
            shadow_ownership(frozen('config/steam_owned_library.json')),
            mailing['visible_paid_publication'],clock)
        self.assertIn('202750',members)
        self.assertIn('Bundle_20336',members['202750']['offer_ids'])
        self.assertNotIn('866140',typed)
        self.assertNotIn('866140',members)
        self.assertEqual(typed['2162020']['title'],'Strayed Lights')
        self.assertEqual(set(current_offers['Bundle_35531']['entitlement_ids']),{'2162020','866140'})
        print('BUNDLE_MEMBER_FROZEN_SCOPE',len(members),'Arise exact type unresolved')
        scenario.update(semantic_snapshot_at_utc=view['semantic_snapshot_at_utc'],
                        fx_rate_from_frozen_payload=view['fx_rate_from_frozen_payload'],
                        not_frozen_replay_evidence=True)
        report={'joint_current_scenario':scenario,'published_scope_exact':True}
        output=project(report,policy,mailing,metadata=metadata,fixed=fixed,store=store)
        card=next(x for x in output['items'] if x['offer_id']=='Sub_773509')
        old=project(report,policy,mailing)['items'][0]
        self.assertEqual(card['offer_id'],expected['offer_id'])
        self.assertEqual(card['rank'],expected['rank'])
        self.assertEqual(card['score'],expected['score'])
        self.assertEqual(card['components'],expected['components'])
        self.assertEqual(card['content_inventory'][0]['title'],'Strayed Lights')
        self.assertEqual(card['content_inventory'][0]['ownership'],'unknown')
        self.assertEqual(card['content_inventory'][0]['accepted_personal_score'],43.7)
        self.assertEqual(old['content_inventory'][0]['title'],None)
        expected_alts={a['offer_id']:a for a in expected['purchase_alternatives']}
        actual_alts={a['offer_id']:a for a in card['purchase_alternatives']}
        self.assertEqual(set(actual_alts),set(expected_alts))
        members={'Sub_773509':{'2162020'},'Bundle_35531':{'866140','2162020'},
                 'Bundle_31038':{'2162020','2347160','2347510'}}
        browser_fixture=m.load(p.ROOT/'web/test-fixtures/purchase-v3-strayed-lights-20261210.json')
        self.assertEqual(browser_fixture['source_commit'],pin)
        for row in [card,*actual_alts.values()]:
            frozen_explanation=browser_fixture['explanations'][row['offer_id']]
            for field in ('components','route_comparison_score','content_inventory'):
                self.assertEqual(row[field],frozen_explanation[field])
            self.assertEqual({str(x['appid']) for x in row['content_inventory']},members[row['offer_id']])
            self.assertAlmostEqual(sum(row['components'].values()),row['score'],places=3)
            self.assertIn('route_comparison_score',row)
            self.assertTrue(all(x['ownership']=='unknown' for x in row['content_inventory']))
            if row is not card:
                original=expected_alts[row['offer_id']]
                for key in ('score','price_status','price_rub','price_range_kzt','end_utc','entitlements_complete'):
                    self.assertEqual(row[key],original[key])
            print('V3_STRAYED_EXACT',json.dumps({k:row.get(k) for k in
                ('offer_id','score','components','route_comparison_score','content_inventory','uncertainty')},ensure_ascii=False))
        self.assertTrue(all(card['route_comparison_score']>x['route_comparison_score'] for x in actual_alts.values()))

    def test_member_type_collection_exact_missing_only_and_fail_closed(self):
        from purchase_v3_shared_collection import SharedFetch, collect_member_metadata, validate_member_metadata
        from bundle_member_analysis import typed_games, select_members
        from unittest.mock import Mock
        from purchase_ownership_evidence_v3 import shadow_ownership
        owner_doc=m.load(p.OWNER)
        owner=shadow_ownership(owner_doc)
        policy=m.load(p.ROOT/'config/mailing_policy.json')['visible_paid_publication']
        public={'country_code':'KZ','status':'public_discovery_only',
                'observed_at_utc':self.now.isoformat(),
                'public_offer_observations':[{'id':'Sub_99999991','title':'Set',
                    'status':'public_observation_only','pricing_mode':'fixed_sub',
                    'membership_requires_review':False,'public_final_kzt':100,
                    'discount_percent':90,'entitlement_ids':['99999901','99999902','99999903','99999904','99999905','99999906'],
                    'observed_at_utc':self.now.isoformat()}],
                'missing_offer_ids':[]}
        personal={'country_code':'KZ','status':'current_conditional_ownership_scenario_only',
                  'ownership_observed_date':owner['observed_date'],
                  'observed_at_utc':self.now.isoformat(),'rows':[]}
        responses=[{'id':99999902,'name':'Bundle game','type':0,'basic_info':{'short_description':'Game description'}},
                   {'id':99999903,'name':'Soundtrack','type':11},
                   {'id':99999904,'name':'DLC','type':4},
                   {'id':99999905,'name':'Unavailable','success':2}]
        fetch=Mock(return_value=responses)
        cache=SharedFetch(fetch)
        cache.cache[('appid',99999901)]={'id':99999901,'name':'Cached game'}
        result=collect_member_metadata(public,personal,owner_doc,cache,policy)
        fetch.assert_called_once_with([{'appid':i} for i in range(99999902,99999907)])
        self.assertEqual(set(result),{'99999901','99999902','99999903','99999904'})
        personal['analysis_member_metadata']=result
        validate_member_metadata(public,personal,owner_doc,policy)
        self.assertEqual(set(typed_games({}, {}, result)),{'99999901','99999902'})
        offers,_,_=m.combined_current_offers(public,personal,{},self.now,owner)
        members=select_members(offers,typed_games({}, {}, result),owner,policy,self.now)
        self.assertEqual(set(members),{'99999901','99999902'})
        # The exact prior omission is cached; no second lookup in this cycle.
        self.assertEqual(collect_member_metadata(public,personal,owner_doc,cache,policy),result)
        self.assertEqual(fetch.call_count,1)
        self.assertEqual(cache.requests['analysis_member_metadata'],1)
        wrong=deepcopy(personal)
        wrong['analysis_member_metadata']['99999907']=dict(result['99999902'],appid='99999907')
        with self.assertRaises(ValueError):
            validate_member_metadata(public,wrong,owner_doc,policy)
        conflict={'entries':{'App_99999902':{'key':'App_99999902','steam_id':'99999902',
            'entity_kind':'app','metadata_source':'IStoreBrowseService/GetItems','store_name':'Bundle game','app_type':'dlc'}}}
        self.assertNotIn('99999902',typed_games(conflict,{},result))
        # Optional lookup failure does not alter current offers or guess types.
        unavailable=SharedFetch(Mock(side_effect=OSError('offline')))
        self.assertEqual(collect_member_metadata(public,personal,owner_doc,unavailable,policy),{})
        self.assertEqual(m.combined_current_offers(public,personal,{},self.now,owner)[0],offers)

    def test_exact_member_display_identity_and_conflicts(self):
        from project_purchase_model_v3_site_preview import exact_member_names,display_inventory
        meta={'entries':{
            'App_1':{'key':'App_1','entity_kind':'app','steam_id':'1','store_name':'Game <safe>','app_type':'game'},
            'App_2':{'key':'App_2','entity_kind':'app','steam_id':'2','store_name':'Sound & Music','app_type':'music'},
            'App_3':{'key':'App_3','entity_kind':'app','steam_id':'3','store_name':'DLC','app_type':'dlc'},
            'App_4':{'key':'App_4','entity_kind':'package','steam_id':'4','store_name':'Not an app'},
            'Sub_5':{'key':'Sub_5','entity_kind':'app','steam_id':'5','store_name':'Wrong typed key'},
            'App_6':{'key':'App_6','entity_kind':'app','steam_id':'7','store_name':'Wrong exact ID'}}}
        fixed={'packages':{'Sub_11':{'packageid':11,'fixed_price_semantics':True,
               'included_content_complete_for_all_included_appids':True,'all_included_appids':['3','8'],
               'included_content':[{'appid':'3','title':'Conflicting DLC','source':'IStoreBrowseService/GetItems','app_type':'dlc'},
                                   {'appid':'8','title':'Expansion','source':'IStoreBrowseService/GetItems','app_type':'dlc'}]}}}
        store={'entries':{'App_9':{'key':'App_9','appid':'9','title':'Exact store game'}}}
        row={'content_inventory':[{'appid':str(i),'app_type':{1:'game',2:'music',3:'dlc',8:'dlc'}.get(i,'unknown'),
                                  'title':None,'ownership':'unknown','accepted_personal_score':None} for i in range(1,10)]}
        original=deepcopy(row)
        names=exact_member_names(meta,fixed,store)
        out=display_inventory(row,names)
        self.assertEqual([x['title'] for x in out],
                         ['Game <safe>','Sound & Music',None,None,None,None,None,'Expansion','Exact store game'])
        self.assertEqual(row,original)
        self.assertTrue(all(x['ownership']=='unknown' for x in out))
        self.assertEqual([x['appid'] for x in out],[x['appid'] for x in row['content_inventory']])
        conflict={'content_inventory':[{'appid':'1','app_type':'dlc','title':'Game <safe>','ownership':'owned'}]}
        self.assertIsNone(display_inventory(conflict,names)[0]['title'])

    def test_display_only_predecessor_carries_exact_sealed_view(self):
        # Actual immutable pre-change view, including its original seal.
        pin=p.DISPLAY_PREDECESSOR
        previous=json.loads(p.git_bytes('show',pin+':'+p.ARCHIVE_VISUAL))
        view=previous[p.VIEW]
        verified=m.timestamp(previous['purchase_v3_status']['verified_at_utc'])
        with patch.object(p,'mode',return_value='visible'),pinned_ownership(pin), \
             pinned_material(pin, 'config/mailing_policy.json'):
            self.assertEqual(p.digest(p.OWNER),view['bindings'][OWNER_PATH])
            self.assertTrue(p.display_compatible_bindings(view['bindings'],p.bindings()))
            ready={}
            self.assertTrue(p.carry_last_good_view(ready,previous,verified+timedelta(days=1)))
            self.assertEqual(ready[p.VIEW],view)
            self.assertEqual(ready['purchase_v3_status']['verified_view_sha256'],previous['purchase_v3_status']['verified_view_sha256'])
            self.assertTrue(p.carry_last_good_view({},ready,verified+timedelta(days=2)))
            wrong=dict(p.bindings())
            wrong['scripts/purchase_offer_model_v3_shadow.py']='changed'
            self.assertFalse(p.display_compatible_bindings(view['bindings'],wrong))
            broken=deepcopy(previous)
            broken[p.VIEW]['items'][0]['content_inventory'][0]['title']='tampered'
            self.assertFalse(p.carry_last_good_view({},broken,verified+timedelta(days=1)))
            with pinned_ownership(CHANGED_OWNER_PIN):
                self.assertNotEqual(p.digest(p.OWNER),view['bindings'][OWNER_PATH])
                self.assertFalse(p.display_compatible_bindings(view['bindings'],p.bindings()))
                rejected={}
                self.assertFalse(p.carry_last_good_view(rejected,previous,verified+timedelta(days=1)))
                self.assertEqual(rejected,{})

    def test_private_projection_has_no_price_until_exact_bundle_card(self):
        import build_final_visual_payload as final
        import deep_lite
        import bundle_member_analysis as members
        from validate_card_explanations import validate_item
        clock=self.now.isoformat()
        end=(self.now+timedelta(days=2)).isoformat()
        member={'appid':'3','title':'Example Game','offer_ids':['Bundle_20'],
                'offer_observations':{'Bundle_20':{'observed_at_utc':clock,'end_utc':end}}}
        source={'analysis_bundle_only_appids':['3'],'analysis_bundle_members':{'3':member},
                'analysis_bundle_observed_at_utc':clock}
        entry={'appid':'3','title':'Example Game','fit_status':'fit','fit_points':45,
               'positives':['Исследование и сюжет.'],'negatives':['Повторение задач.'],
               'nuances':[],'placement_reason':'Сравнение с играми владельца.',
               'item_id':'a'*64,'dossier_content_sha256':'b'*64,'accepted_at_utc':clock}
        item={'family_id':'game:3','taste_subject_key':'App_3','appid':'3',
              'taste_fingerprint':'c'*64,'candidate_context_sha256':'d'*64,
              'semantic_generation_id':'e'*64,'dossier_content_sha256':'b'*64,
              'item_id':'a'*64}
        payload={'wishlist_binding':{'blob_sha':'f'*40,'is_context_only_not_taste_proof':True,
                  'bundle_member_context':{'observed_at_utc':clock,'checked_appids':['3'],
                                           'wishlist_appids':['3']}}}
        with patch.object(deep_lite,'load',return_value=source), \
             patch.object(deep_lite,'contract',return_value={'active':True}), \
             patch.object(deep_lite,'accepted_current_index',return_value={'work':(entry,item)}), \
             patch.object(members,'current_scope',return_value=({'3':member},clock)):
            private=final.bundle_only_personal_projection([],payload,self.now)
            self.assertEqual(len(private),1)
            row=private[0]
            self.assertEqual(row['personal_score'],49)
            self.assertTrue(row['bundle_only_analysis'])
            self.assertEqual(row['bundle_member_offer_ids'],['Bundle_20'])
            self.assertNotIn('current_price_rub',row)
            self.assertNotIn('web_url',row)
            self.assertEqual(validate_item(row),[])
            self.assertEqual(final.bundle_only_personal_projection(
                [{'id':'game:3','base_appids':['3']}],payload,self.now),[])
            # A package title/entitlement cannot shadow exact App evidence.
            package = {'id':'package:Sub_20','family_type':'package','base_appids':['3','4']}
            self.assertEqual(final.bundle_only_personal_projection(
                [package],payload,self.now),private)
            self.assertNotIn('current_price_rub',private[0])
            self.assertEqual(final.bundle_only_personal_projection([],payload,
                self.now+timedelta(days=3)),[])
        offer={'offer_id':'Bundle_20','anchor_family_id':'game:3','rank':1,'score':70,
               'price_rub':100,'price_kzt':500,'automatic_purchase_authorized':False,
               'store_url':'https://store.steampowered.com/bundle/20/','end_utc':end,
               'content_inventory':[{'appid':'2','app_type':'game','accepted_personal_score':40},
                                    {'appid':'3','app_type':'game','accepted_personal_score':49}]}
        card={**row,'priority_rank':1,'purchase_v3':offer,'current_price_rub':100,
              'current_price_kzt':500,'sale_end_utc':end,'web_url':offer['store_url']}
        view={'mode':'optional_purchase_ranking_v3','publication_allowed':True,
              'canonical_v2_retained':False,'ranking_authority':p.RANKING_AUTHORITY,
              'source_mailing_updated_at_utc':self.source,
              'commercial_observed_at_utc':clock,'semantic_snapshot_at_utc':clock,
              'source_observation_sha256':'a'*64,'source_sale_sha256':'b'*64,
              'bindings':{'x':'y'},'item_count':1,'items':[offer],'catalog_items':[card]}
        snapshot={'items':[],p.VIEW:view,'purchase_ranking_authority':p.RANKING_AUTHORITY,
                  'purchase_v3_status':{'status':'available','source_mailing_updated_at_utc':self.source}}
        with patch.object(p,'bindings',return_value={'x':'y'}),patch.object(final,'bound_paid_source_funnel',return_value=None):
            p.seal_verified_view(snapshot,self.now)
            final.cap_visible_paid_offers(snapshot,full_ranked_scope=True)
        self.assertEqual(snapshot['items'][0]['web_url'],offer['store_url'])
        self.assertEqual(snapshot['items'][0]['purchase_v3']['offer_id'],'Bundle_20')
        self.assertEqual(snapshot['processing_status']['visible_paid_offer_count'],1)

    def test_bundle_scope_predecessor_compatibility_exact_model_only(self):
        old = dict(p.bindings())
        for path in (p.BUNDLE_SCOPE_MODEL_PATH,'scripts/purchase_v3_publication.py'):
            old[path] = hashlib.sha256(p.git_bytes('show',p.BUNDLE_SCOPE_PREDECESSOR+':'+path)).hexdigest()
        # The predecessor had the 18h publication config, not the current
        # 30h one. Reconstruct the exact old normalized config independently.
        cfg_path='config/purchase_v3_publication.json'
        old_cfg=json.loads(p.git_bytes('show',p.BUNDLE_SCOPE_PREDECESSOR+':'+cfg_path))
        old_cfg.pop('mode',None)
        self.assertEqual(old_cfg['maximum_collection_age_hours'],18)
        old[cfg_path]=hashlib.sha256(json.dumps(old_cfg,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        self.assertTrue(p.bundle_scope_predecessor_compatible(old,p.bindings()))
        self.assertFalse(p.bundle_scope_predecessor_compatible(
            dict(old,**{cfg_path:p.bindings()[cfg_path]}),p.bindings()))
        self.assertFalse(p.bundle_scope_predecessor_compatible(
            dict(old, **{p.BUNDLE_SCOPE_MODEL_PATH:'0'*64}),p.bindings()))
        self.assertFalse(p.bundle_scope_predecessor_compatible(
            old,dict(p.bindings(), **{p.BUNDLE_SCOPE_MODEL_PATH:'0'*64})))

    def test_collection_success_reuse_and_optional_failure(self):
        with TemporaryDirectory() as td:
            root=Path(td)
            index=root/'index.json';p.write(index,{'source_updated_at_utc':self.source})
            sale=root/'sale.json';side=root/'side.json';out=root/'fixed.json'
            def fake_fixed(*,shadow_dir=None,optimized_only=False):
                if shadow_dir is None:
                    p.write(out,{'v2':True})
                    return
                self.assertTrue(optimized_only)
                p.write(shadow_dir/'fixed_package_options.json',{'v2':True})
                p.write(shadow_dir/'purchase-model-v3-public-bundles.json',{})
                p.write(shadow_dir/'purchase-model-v3-personal-bundles.json',{'observed_at_utc':self.now.isoformat()})
                p.write(shadow_dir/'purchase-model-v3-collection-metrics.json',
                        {'source_mailing_updated_at_utc':self.source,'optimization_audit':{'mode':'actual_optimized_collection'}})
            with patch.object(p,'mode',return_value='collect'),patch.object(p,'SIDE',side),patch.object(p,'SALE',sale),patch.object(fixed,'MAILING_INDEX',index),patch.object(fixed,'OUT',out),patch.object(p,'collection_bindings',return_value={'x':'y'}),patch.object(p,'collection_scope',return_value={'source':self.source}),patch.object(p,'validate_evidence'),patch.object(fixed,'main',side_effect=fake_fixed) as run,patch('purchase_v3_shared_collection.compact_sale_snapshot',return_value={'entries':{}}):
                p.collect_in_existing_step()
                self.assertEqual(m.load(out),{'v2':True})
                self.assertEqual(m.load(side)['status'],'complete')
                self.assertEqual(m.load(side)['sale_sha256'],p.digest(sale))
                p.collect_in_existing_step()
                self.assertEqual(run.call_args.kwargs,{})
                before=sale.read_bytes()
                p.write(side,{'status':'unavailable'})
                with patch('purchase_v3_shared_collection.compact_sale_snapshot',side_effect=ValueError('bad')):
                    p.collect_in_existing_step()
                self.assertEqual(m.load(side)['status'],'unavailable')
                self.assertEqual(sale.read_bytes(),before)
                self.assertEqual(m.load(out),{'v2':True})

    def test_same_cycle_installation_and_changed_binding_do_not_refetch_v3(self):
        with TemporaryDirectory() as td:
            root=Path(td)
            index=root/'index.json'
            out=root/'fixed.json'
            side=root/'side.json'
            p.write(index,{'source_updated_at_utc':self.source})
            p.write(out,{'source_mailing_updated_at_utc':self.source})
            with patch.object(p,'mode',return_value='visible'),patch.object(p,'SIDE',side),patch.object(p,'SALE',root/'sale.json'),patch.object(fixed,'MAILING_INDEX',index),patch.object(fixed,'OUT',out),patch.object(p,'collection_bindings',return_value={'new':'binding'}),patch.object(p,'collection_scope',return_value={'source':self.source}),patch.object(p,'validate_evidence'),patch.object(fixed,'main') as run:
                p.collect_in_existing_step()
                run.assert_called_once_with()
                self.assertFalse(side.exists())
                p.write(side,{'status':'unavailable','source_mailing_updated_at_utc':self.source})
                out.unlink()
                run.reset_mock()
                p.collect_in_existing_step()
                run.assert_called_once_with()

    def test_visibility_mode_does_not_change_collection_binding(self):
        with TemporaryDirectory() as td:
            config=Path(td)/'config.json'
            current=m.load(p.CONFIG)
            current['mode']='collect'
            p.write(config,current)
            with patch.object(p,'CONFIG',config):
                before=p.bindings()
                current['mode']='visible'
                p.write(config,current)
                self.assertEqual(p.bindings(),before)

    def test_full_scope_route_and_rollback(self):
        with TemporaryDirectory() as td:
            root=Path(td)
            side=root/'side.json'
            sale=root/'sale.json'
            p.write(sale,{'entries':{}})
            bind={'x':'y'}
            payload={'source_mailing_updated_at_utc':self.source}
            p.write(side,{'status':'complete','schema_version':2,'scope':{'source':self.source},'source_mailing_updated_at_utc':self.source,
                'observed_at_utc':self.now.isoformat(),'bindings':bind,'sale_sha256':p.digest(sale)})
            view={'source_mailing_updated_at_utc':self.source,'bindings':bind,
                'source_observation_sha256':p.digest(side),'source_sale_sha256':p.digest(sale)}
            visual={p.VIEW:view,'purchase_v3_status':{'status':'available'}}
            with patch.object(p,'mode',return_value='visible'),patch.object(p,'SIDE',side),patch.object(p,'SALE',sale),patch.object(p,'bindings',return_value=bind),patch.object(p,'collection_bindings',return_value=bind),patch.object(p,'collection_scope',return_value={'source':self.source}),patch.object(p,'validate_evidence'):
                self.assertTrue(p.requires_full_build(payload,{},self.now))
                self.assertFalse(p.requires_full_build(payload,visual,self.now))
                # Frozen catalogue survives expiry; full build still excludes expired
                # offers whenever genuinely new inputs require recalculation.
                view['items']=[{'end_utc':(self.now-timedelta(minutes=14)).isoformat()},
                               {'end_utc':(self.now+timedelta(hours=1)).isoformat()}]
                visual['source_mailing_updated_at_utc']=self.source
                self.assertFalse(p.requires_full_build(payload,visual,self.now))
                p.retain_or_clear_view(visual,self.now)
                self.assertIs(visual[p.VIEW],view)
                view['items'][1]['end_utc']=self.now.isoformat()
                self.assertFalse(p.requires_full_build(payload,visual,self.now))
                p.retain_or_clear_view(visual,self.now)
                self.assertIs(visual[p.VIEW],view)
                view['items'][0]['end_utc']='bad-date'
                self.assertTrue(p.requires_full_build(payload,visual,self.now))
                p.retain_or_clear_view(visual,self.now)
                self.assertNotIn(p.VIEW,visual)
                visual[p.VIEW]=view
                visual['purchase_v3_status']={'status':'available'}
                view.pop('items')
                self.assertTrue(p.requires_full_build(payload,{},self.now+timedelta(hours=19)))
                self.assertFalse(p.requires_full_build(payload,{},self.now+timedelta(hours=31)))
                self.assertFalse(p.requires_full_build({'source_mailing_updated_at_utc':'other'},{},self.now))
                p.write(sale,{'entries':{'changed':True}})
                self.assertFalse(p.requires_full_build(payload,{},self.now))
            with patch.object(p,'mode',return_value='disabled'):
                self.assertTrue(p.requires_full_build(payload,visual,self.now))
                self.assertFalse(p.requires_full_build(payload,{},self.now))


    def test_primary_catalog_projection_preserves_v2_and_personal(self):
        import build_final_visual_payload as visual
        from copy import deepcopy
        game = {'id':'game:20','priority_rank':151,'title':'Anchor','score_breakdown':{'personal_score':42},
                'header_image':'image','offers':[]}
        offer = {'offer_id':'Bundle_20','anchor_family_id':'game:20','rank':1,'score':55,
                 'price_status':'conditional_estimate','price_rub':100,'price_kzt':500,
                 'end_utc':(self.now+timedelta(days=2)).isoformat(),
                 'store_url':'https://store.steampowered.com/bundle/20/'}
        v2 = [{'id':'game:10','priority_rank':1}]
        ready = {'items':v2, p.VIEW:{'items':[offer],'item_count':1,'source_observation_sha256':'proof'}}
        before = deepcopy(game)
        previous = {'items':[],p.VIEW:{'catalog_items':[{'id':'game:20','catalog_added_at_utc':self.source}]}}
        observations = {'public':{'public_offer_observations':[]},'personal':{'rows':[
            {'id':'Bundle_20','conditional_estimate':{'personal_discount_lower_bound':75}}]}}
        with patch.object(p.model,'load',return_value=observations),patch.object(p,'digest',return_value='proof'):
            visual.project_v3_catalog(ready,[game],previous,self.now)
            card = ready[p.VIEW]['catalog_items'][0]
            self.assertEqual(card['priority_rank'],1)
            self.assertEqual(card['score_breakdown'],game['score_breakdown'])
            self.assertEqual(card['header_image'],'image')
            self.assertEqual(card['catalog_added_at_utc'],self.source)
            self.assertEqual(card['current_price_rub'],100)
            self.assertEqual(card['discount_percent'],75)
            self.assertIsNone(card['original_price_rub'])
            self.assertEqual(ready['items'],v2)
            self.assertEqual(game,before)
            visual.project_v3_catalog(ready,[],previous,self.now)
            self.assertNotIn(p.VIEW,ready)
            self.assertEqual(ready['purchase_v3_status']['status'],'unavailable')
            self.assertEqual(ready['items'],v2)

    def test_live_and_shadow_share_real_edition_evidence(self):
        from project_purchase_model_v3_site_preview import project
        original=m.load(p.ROOT/'reviews/purchase_model_shadow_evidence_20261204.json')['content_evidence']
        extra=p.scoring_evidence({}, {})
        for aid,row in original.items():
            self.assertEqual(extra['content_evidence'][aid],row)
        members=['356190','533110','561630','561631','561650','784070']
        game={'id':'game:356190','base_appids':['356190'],'family_type':'base_game',
              'analysis_state':'analyzed_fit','fit':'strong','personal_score':42.1,'ranking_stage_rank':1}
        content={aid:{'appid':aid,'title':aid,'app_type':'game' if aid=='356190' else 'dlc',
                 'parent_appid':None if aid=='356190' else '356190'} for aid in members}
        content['241930']={'appid':'241930','title':'Mordor','app_type':'game'}
        content['318550']={'appid':'318550','title':'GOTY','app_type':'dlc','parent_appid':'241930'}
        content['716270']={'appid':'716270','title':'Pass','app_type':'dlc','parent_appid':'356190'}
        second=dict(game,id='game:241930',base_appids=['241930'],personal_score=41.9)
        items=[game,second]
        specs=[('Sub_156440',1330,['356190']),('Sub_281112',1660,members),
               ('Sub_648168',2330,['241930','318550','356190','716270'])]
        clock=self.now
        public={'country_code':'KZ','status':'public_discovery_only',
                'observed_at_utc':clock.isoformat(),'public_offer_observations':[
                    {'id':key,'title':key,'status':'public_observation_only','pricing_mode':'fixed_sub',
                     'membership_requires_review':False,'entitlement_ids':ids,'public_final_kzt':price,
                     'discount_percent':90,'end_utc':(clock+timedelta(days=1)).isoformat()}
                     for key,price,ids in specs]}
        owner={'source':'fixture','account_binding':'test','observed_date':clock.date().isoformat(),
               'complete':False,'owned_appids':[]}
        personal={'country_code':'KZ','status':'current_conditional_ownership_scenario_only',
                  'ownership_observed_date':owner['observed_date'],'observed_at_utc':clock.isoformat(),'rows':[]}
        store={'discovery_source_updated_at_utc':self.source,'entries':{}}
        metadata={'source_updated_at_utc':self.source,'entries':{}}
        fixed_doc={'source_mailing_updated_at_utc':self.source,'packages':{
            key:{'packageid':int(key[4:]),'fixed_price_semantics':True,'final_kzt':price,
                 'discount_percent':90,'all_included_appids':ids,
                 'included_content':[content[aid] for aid in ids],
                 'included_content_complete_for_all_included_appids':True}
            for key,price,ids in specs}}
        policy=m.load(m.CONFIG);mailing=m.load(p.ROOT/'config/mailing_policy.json')
        history={}
        def replay(e):
            return m.replay(items,store,fixed_doc,metadata,history,e,clock,5.5,policy,mailing,
                            current_inputs=(public,personal))
        broken=replay({'ownership':owner,'archive_price_observations':{}})
        corrected=replay(p.scoring_evidence(owner,{}))
        old={r['offer_id']:r for r in broken['offers']}
        new={r['offer_id']:r for r in corrected['offers']}
        self.assertEqual(old['Sub_281112']['components']['playable_completeness'],0)
        self.assertEqual(new['Sub_156440']['components']['playable_completeness'],0)
        self.assertEqual(new['Sub_281112']['components']['playable_completeness'],8)
        self.assertEqual(new['Sub_648168']['components']['playable_completeness'],8)
        self.assertGreater(new['Sub_281112']['route_comparison_score'],new['Sub_156440']['route_comparison_score'])
        self.assertEqual(corrected['new_conditional_top100'][0],'Sub_648168')
        self.assertIn('Sub_281112',new['Sub_648168']['close_alternative_ids'])
        self.assertIn('Sub_156440',new['Sub_648168']['close_alternative_ids'])
        corrected.update(semantic_snapshot_at_utc=clock.isoformat(),fx_rate_from_frozen_payload=5.5,
                         not_frozen_replay_evidence=True)
        expected=project({'joint_current_scenario':corrected,'published_scope_exact':True},policy,mailing)
        with TemporaryDirectory() as td:
            root=Path(td);side=root/'side.json';sale=root/'sale.json';owner_path=root/'owner.json'
            p.write(owner_path,{})
            p.write(sale,{'entries':{}})
            bindings={'x':'y'}
            p.write(side,{'status':'complete','schema_version':2,'scope':{'source':self.source},'source_mailing_updated_at_utc':self.source,
                'observed_at_utc':clock.isoformat(),'bindings':bindings,
                'sale_sha256':p.digest(sale),'public':public,'personal':personal})
            for name,doc in [('store_snapshot.json',store),('fixed_package_options.json',fixed_doc),
                             ('content_metadata.json',metadata),('history_snapshot.json',history)]:
                p.write(root/name,doc)
            ready={'items':items}
            payload={'source_mailing_updated_at_utc':self.source,'fx_binding':{'kzt_per_rub':5.5}}
            with patch.object(p,'mode',return_value='visible'),patch.object(p,'PRE',root),patch.object(p,'SIDE',side),patch.object(p,'SALE',sale),patch.object(p,'OWNER',owner_path),patch.object(p,'bindings',return_value=bindings),patch.object(p,'collection_bindings',return_value=bindings),patch.object(p,'collection_scope',return_value={'source':self.source}),patch.object(p,'validate_evidence'),patch('purchase_ownership_evidence_v3.shadow_ownership',return_value=owner),patch('collect_purchase_archive_history_v3.collect',return_value={'entries':{}}):
                p.attach_view(ready,items,payload,clock)
            self.assertEqual(ready['purchase_v3_status']['status'],'available')
            self.assertEqual(ready[p.VIEW]['items'],expected['items'])
            self.assertEqual(ready[p.VIEW]['counts'],expected['counts'])

    def test_registry_rejects_bad_parent_and_cycles(self):
        with TemporaryDirectory() as td:
            path=Path(td)/'bad.json'
            doc=m.load(p.CONTENT_EVIDENCE)
            doc['content_evidence']['716270']['covers_appids']=['318550']
            p.write(path,doc)
            with patch.object(p,'CONTENT_EVIDENCE',path):
                with self.assertRaises(ValueError):
                    p.scoring_evidence({}, {})
            doc=m.load(p.CONTENT_EVIDENCE)
            doc['content_evidence']['533110']['covers_appids']=['716270']
            p.write(path,doc)
            with patch.object(p,'CONTENT_EVIDENCE',path):
                with self.assertRaises(ValueError):
                    p.scoring_evidence({}, {})

    def test_exact_scope_uses_full_index_after_rolling_refresh(self):
        from replay_purchase_offer_model_v3_shadow import full_scope_matches
        rows=[{'id':f'game:{i}'} for i in range(1,542)]
        visible={'visible_paid_publication':{'ranked_internal_count':100,
                  'full_ranked_scope_at_build':False},
                 'items':rows[:100],'giveaway_analysis_source':{'cards':rows}}
        self.assertTrue(full_scope_matches(visible,rows,full_scope_rebuilt=True))
        self.assertTrue(full_scope_matches(visible,rows[::-1],full_scope_rebuilt=True))
        self.assertFalse(full_scope_matches(visible,rows[:100],full_scope_rebuilt=True))
        self.assertFalse(full_scope_matches(visible,rows[:-1],full_scope_rebuilt=True))
        self.assertFalse(full_scope_matches(visible,rows[:-1]+[{'id':'game:9999'}],full_scope_rebuilt=True))
        self.assertFalse(full_scope_matches(visible,rows+[rows[0]],full_scope_rebuilt=True))
        self.assertFalse(full_scope_matches(visible,rows,full_scope_rebuilt=False))
        self.assertFalse(full_scope_matches({},[],full_scope_rebuilt=True))
        duplicate=dict(visible,giveaway_analysis_source={'cards':rows+[rows[0]]})
        self.assertFalse(full_scope_matches(duplicate,rows,full_scope_rebuilt=True))


    def test_collection_fingerprint_excludes_scoring_only_changes(self):
        source=(p.ROOT/'scripts/purchase_offer_model_v3_shadow.py').read_text()
        baseline=p.collection_model_fingerprint(source)
        # A change inside the scorer body is not a collection change.
        changed=source.replace("    scores = score_offers(", "    # scorer-only revision\n    scores = score_offers(",1)
        self.assertNotEqual(changed,source)
        self.assertEqual(p.collection_model_fingerprint(changed),baseline)
        changed=source.replace("def number(x):","def number(x):\n    # collection helper revision",1)
        self.assertNotEqual(p.collection_model_fingerprint(changed),baseline)

    def test_ownership_policy_transition_exact_commercial_only(self):
        path = 'config/mailing_policy.json'
        old, new = p.COMMERCIAL_POLICY_PREDECESSOR
        self.assertEqual(p.digest(p.ROOT / path), p.QA_30H_NEW_POLICY)
        doc = {'bindings': {path: old, OWNER_PATH: 'old-owner'},
               'personal': {'analysis_member_metadata': {}}}
        expected = {path: new, OWNER_PATH: 'new-owner'}
        self.assertEqual(p.member_metadata_compatible_bindings(doc, expected),
                         {path: old, OWNER_PATH: 'new-owner'})
        self.assertEqual(p.member_metadata_compatible_bindings(doc, {path: 'other'}),
                         {path: 'other'})
        doc['bindings'][path] = 'unknown'
        self.assertEqual(p.member_metadata_compatible_bindings(doc, expected), expected)

    def test_qa_30h_transition_exact_bound_material_and_sealed_view(self):
        pin = p.QA_30H_PREDECESSOR
        previous = json.loads(p.git_bytes('show', pin + ':' + p.ARCHIVE_VISUAL))
        view = previous[p.VIEW]
        expected = p.bindings()
        self.assertTrue(p.qa_30h_predecessor_compatible(view['bindings'], expected))
        self.assertFalse(p.qa_30h_predecessor_compatible(
            {**view['bindings'], 'config/mailing_policy.json': '0'*64}, expected))
        self.assertFalse(p.qa_30h_predecessor_compatible(
            {**view['bindings'], OWNER_PATH: '0'*64}, expected))
        for old in (p.QA_30H_OLD_POLICY, p.COMMERCIAL_POLICY_PREDECESSOR[0]):
            doc = {'bindings': {'config/mailing_policy.json': old}}
            self.assertEqual(p.member_metadata_compatible_bindings(doc,
                {'config/mailing_policy.json': p.QA_30H_NEW_POLICY}), doc['bindings'])
        verified = m.timestamp(previous['purchase_v3_status']['verified_at_utc'])
        with patch.object(p, 'mode', return_value='visible'):
            ready = {}
            self.assertTrue(p.carry_last_good_view(ready, previous, verified + timedelta(minutes=1)))
            self.assertEqual(ready[p.VIEW], view)
            self.assertEqual(ready['purchase_v3_status']['verified_view_sha256'],
                             previous['purchase_v3_status']['verified_view_sha256'])
            # A partial refresh cannot rebuild/reseal, but must carry the exact
            # verified predecessor instead of clearing its public list.
            partial = deepcopy(previous)
            with patch.object(p, 'usable', return_value=True):
                p.retain_or_clear_view(partial, verified + timedelta(minutes=1))
            self.assertEqual(partial[p.VIEW], view)
            self.assertEqual(partial['purchase_v3_status']['status'], 'stale')
            broken = deepcopy(previous)
            broken[p.VIEW]['items'][0]['title'] += ' modified'
            self.assertFalse(p.carry_last_good_view({}, broken, verified + timedelta(minutes=1)))

    def test_pre_ai_rebuild_uses_existing_bound_materials_only(self):
        import collect_commercial_snapshot_v3 as c
        from datetime import datetime
        source='2026-12-27T20:44:33.134220+00:00'
        prior={'status':'complete','source_mailing_updated_at_utc':source}
        chain={
            c.store.MANIFEST:dict(updated_at_utc=source,complete=True,shortlist_items=1),
            c.store.SHORTLIST_INDEX:dict(source_updated_at_utc=source,source_complete=True,item_count=1),
            c.store.MAILING_INDEX:dict(source_updated_at_utc=source,source_complete=True,
                                      manifest_complete=True,item_count=1,source_item_count=1),
            p.SIDE:prior,
        }
        from unittest.mock import patch
        import os
        for age,existing,non_daily,allowed in (
            (20.55,True,False,True),(25,True,True,True),(30,True,True,True),
            (30.001,True,True,False),(25,True,False,False),(25,False,True,False)):
            with self.subTest(age=age,existing=existing,non_daily=non_daily), \
                 patch.object(p,'collection_scope',return_value={'source':source}), \
                 patch.object(c,'projection_paths',return_value={}), \
                 patch.object(c,'consolidated_bindings',return_value={}), \
                 patch.object(c,'same_source',return_value=existing), \
                 patch.object(m,'load',side_effect=chain.__getitem__), \
                 patch.object(c,'datetime') as wall, \
                 patch.object(c,'validate_bound_projection') as validate, \
                 patch.object(p,'usable',return_value=True), \
                 patch.object(c.tempfile,'TemporaryDirectory',side_effect=AssertionError('unexpected collection')), \
                 patch.dict(os.environ,{'PRE_AI_ALLOW_BOUND_PRIOR_CYCLE_REUSE':str(non_daily).lower()}):
                wall.now.return_value=datetime.fromisoformat(source)+timedelta(hours=age)
                if allowed:
                    c.main()
                    validate.assert_called_once()
                    self.assertTrue(validate.call_args.kwargs['require_reusable'])
                else:
                    with self.assertRaises(RuntimeError):
                        c.main()
                    validate.assert_not_called()

    def test_preparation_transition_requires_exact_paired_collector_and_discovery(self):
        discovery='scripts/discovery_freshness.py'
        collector='scripts/collect_commercial_snapshot_v3.py'
        old_d,new_d=p.PREPARATION_DISCOVERY_PAIR
        old_c,new_c=p.PREPARATION_COLLECTOR_PAIR
        self.assertEqual(p.digest(p.ROOT/discovery),new_d)
        self.assertEqual(p.digest(p.ROOT/collector),new_c)
        expected={discovery:new_d,collector:new_c,'other':'current'}
        for old in (old_c,p.FRESHNESS_COLLECTOR_PAIR[0]):
            prior={discovery:old_d,collector:old,'other':'current'}
            doc={'bindings':prior,'personal':{'analysis_member_metadata':{}}}
            self.assertEqual(p.member_metadata_compatible_bindings(doc,expected),prior)
        for prior in ({discovery:old_d,collector:new_c,'other':'current'},
                      {discovery:new_d,collector:old_c,'other':'current'},
                      {discovery:'tampered',collector:old_c,'other':'current'}):
            self.assertEqual(p.member_metadata_compatible_bindings({'bindings':prior},expected),expected)

    def test_preparation_preserves_exact_previous_30h_seal_identity(self):
        path='scripts/purchase_v3_publication.py'
        expected=p.bindings()
        prior={**expected,path:p.PREPARATION_PUBLICATION_SHA256}
        self.assertTrue(p.freshness_predecessor_compatible(prior,expected))
        self.assertFalse(p.freshness_predecessor_compatible({**prior,path:'tampered'},expected))
        self.assertFalse(p.freshness_predecessor_compatible(
            {**prior,'config/purchase_v3_publication.json':'tampered'},expected))

    def test_actual_stored_observations_and_new_schema_fail_closed(self):
        # Pin ALL commercial inputs to the same already accepted Git commit.
        # The live checkout can contain a newer Mailing before Pre-AI commits.
        # Preserve original bytes, paths, digests and observation clock; execute
        # the current validation code, without rewriting the index or patching
        # collection_scope/usable to pretend that mismatched data is valid.
        pin='3e495ed776b71fd0deaaa9c92fa6305bca65d56e'
        import collect_commercial_snapshot_v3 as consolidated
        import urllib.request
        from contextlib import ExitStack
        index_path='data/production/mailing/index.json'
        index=json.loads(p.git_bytes('show',pin+':'+index_path))
        paths=[OWNER_PATH,index_path, *(row['path'] for row in
            index['integrity_attestation']['mailing_chunks']),
            'data/production/pre_ai/purchase_v3_current_observations.json',
            'data/production/pre_ai/purchase_v3_bundle_sale_observations.json',
            'data/production/pre_ai/store_snapshot.json',
            'data/production/pre_ai/content_metadata.json',
            'data/production/pre_ai/fixed_package_options.json',
            'data/production/pre_ai/fx_snapshot.json']
        exact={(p.ROOT/path).resolve():p.git_bytes('show',pin+':'+path) for path in paths}
        old_bytes,old_text=Path.read_bytes,Path.read_text

        def read_bytes(path):
            key=path.resolve()
            return exact[key] if key in exact else old_bytes(path)

        def read_text(path, encoding=None, errors=None, **kwargs):
            key=path.resolve()
            if key in exact:
                return exact[key].decode(encoding or 'utf-8',errors or 'strict')
            return old_text(path,encoding=encoding,errors=errors,**kwargs)

        with ExitStack() as stack:
            stack.enter_context(patch.object(Path,'read_bytes',read_bytes))
            stack.enter_context(patch.object(Path,'read_text',read_text))
            stack.enter_context(patch.object(urllib.request,'urlopen',
                side_effect=AssertionError('historical validation must not use HTTP')))
            current=m.load(p.SIDE)
            self.assertEqual(current['schema_version'],3)
            self.assertEqual(p.collection_scope()['source'],index['source_updated_at_utc'])
            self.assertEqual(current['source_mailing_updated_at_utc'],index['source_updated_at_utc'])
            clock=m.timestamp(current['projection_manifest']['completed_at_utc'])
            self.assertEqual(p.digest(p.OWNER),current['bindings'][OWNER_PATH])
            consolidated.validate_bound_projection(current,p.collection_scope(),clock)
            self._assert_actual_stored_observations_and_new_schema_fail_closed()
            # Same original evidence and observation clock, genuinely changed
            # ownership bytes: do not certify a mismatched projection.
            with pinned_ownership(CHANGED_OWNER_PIN):
                self.assertNotEqual(p.digest(p.OWNER),current['bindings'][OWNER_PATH])
                with self.assertRaisesRegex(ValueError,'commercial manifest/material mismatch'):
                    consolidated.validate_bound_projection(current,p.collection_scope(),clock)
                self.assertFalse(p.usable(current,current['source_mailing_updated_at_utc'],clock))

    def _assert_actual_stored_observations_and_new_schema_fail_closed(self):
        current=m.load(p.SIDE)
        clock=m.timestamp((current.get('projection_manifest') or {}).get('completed_at_utc') or current['observed_at_utc'])
        source=current['source_mailing_updated_at_utc']
        scope=p.collection_scope()
        expected=p.collection_bindings()
        self.assertTrue(p.usable(current,source,clock))
        payload={'source_mailing_updated_at_utc':source}
        if current['schema_version']==3:
            # The consolidated source binds the exact frozen FX snapshot.
            # Exercise the real routing gate with its actual inputs, and
            # retain negative cases for missing or different FX evidence.
            import build_pre_ai_fx_snapshot as fx
            frozen=m.load(fx.OUT)['fx']
            self.assertEqual(frozen['kzt_per_rub'],current['projection_manifest']['fx_rate'])
            self.assertFalse(p.requires_full_build(payload,{},clock))
            payload['fx_binding']={k:frozen[k] for k in
                ('kzt_per_rub','provider_updated_at_utc')}
            wrong=deepcopy(payload)
            wrong['fx_binding']['kzt_per_rub']+=1
            self.assertFalse(p.requires_full_build(wrong,{},clock))
            wrong=deepcopy(payload)
            wrong['fx_binding']['provider_updated_at_utc']='2000-01-01T00:00:00+00:00'
            self.assertFalse(p.requires_full_build(wrong,{},clock))
        self.assertTrue(p.requires_full_build(payload,{},clock))
        self.assertFalse(p.usable(current,'different',clock))
        start=m.timestamp(source)
        self.assertTrue(p.usable(current,source,start+timedelta(hours=24)))
        self.assertTrue(p.usable(current,source,start+timedelta(hours=30)))
        self.assertFalse(p.usable(current,source,start+timedelta(hours=30,microseconds=1)))
        if current['schema_version']==3:
            from collect_commercial_snapshot_v3 import consolidated_bindings
            rebound=deepcopy(current)
            rebound['bindings']=consolidated_bindings()
            self.assertTrue(p.usable(rebound,source,start+timedelta(hours=24)))
            rebound['bindings']['scripts/collect_commercial_snapshot_v3.py']='0'*64
            self.assertFalse(p.usable(rebound,source,start+timedelta(hours=24)))
        if current['schema_version']==1:
            self.assertEqual(p.git_blob(p.SIDE),p.LEGACY_SIDE_BLOB)
            self.assertEqual(expected['model_collection_sha256'],p.LEGACY_MODEL_COLLECTION)
        with patch.object(p,'collection_bindings',return_value={**expected,'config/steam_owned_library.json':'changed'}):
            self.assertFalse(p.usable(current,source,clock))
        with patch.object(p,'collection_bindings',return_value={**expected,'model_collection_sha256':'changed'}):
            self.assertFalse(p.usable(current,source,clock))
        with patch.object(p,'collection_scope',return_value={**scope,'index_blob':'changed','appids':scope['appids'][:-1]}):
            self.assertFalse(p.usable(current,source,clock))
        with TemporaryDirectory() as td:
            side=Path(td)/'side.json'
            sale=Path(td)/'sale.json'
            sale.write_bytes(p.SALE.read_bytes())
            with patch.object(p,'SIDE',side),patch.object(p,'SALE',sale):
                doc=deepcopy(current)
                doc.pop('projection_manifest',None)  # explicit historical compatibility fixture
                doc.update(schema_version=2,scope=scope,bindings=expected)
                p.write(side,doc)
                self.assertTrue(p.usable(doc,source,clock))
                view={'source_mailing_updated_at_utc':source,'source_observation_sha256':p.digest(side),
                      'source_sale_sha256':p.digest(sale),'bindings':p.bindings()}
                visual={p.VIEW:view,'purchase_v3_status':{'status':'available'}}
                self.assertFalse(p.requires_full_build({'source_mailing_updated_at_utc':source},visual,clock))
                with patch.object(p,'bindings',return_value={'new_scoring_revision':True}):
                    self.assertTrue(p.usable(doc,source,clock))
                    self.assertTrue(p.requires_full_build({'source_mailing_updated_at_utc':source},visual,clock))
                    with patch.object(fixed,'main') as collect,patch.object(p,'datetime') as dt:
                        dt.now.return_value=clock
                        p.collect_in_existing_step()
                        collect.assert_called_once_with() # normal V2 only, no V3 shadow collection
                    p.retain_or_clear_view(visual,clock)
                    self.assertNotIn(p.VIEW,visual)
                broken=deepcopy(doc)
                broken['personal']['rows'].pop()
                self.assertFalse(p.usable(broken,source,clock))
                broken=deepcopy(doc)
                broken['public']['public_offer_observations'].pop()
                self.assertFalse(p.usable(broken,source,clock))
                broken=deepcopy(doc)
                broken['scope']={**scope,'index_blob':'different'}
                self.assertFalse(p.usable(broken,source,clock))
                sale.write_bytes(sale.read_bytes()+b' ')
                self.assertFalse(p.usable(doc,source,clock))
                self.assertFalse(p.requires_full_build({'source_mailing_updated_at_utc':source},{},clock))


    def test_selected_offer_savings_frozen_snapshot(self):
        # Real immutable source, read only. Never fetch Steam or modify snapshot.
        import subprocess
        pin='90a7105252c6b0f7d80933f3ae127e9fc4f861b4'
        def frozen(path):
            return json.loads(subprocess.check_output(['git','show',pin+':'+path],cwd=p.ROOT))
        visual=frozen('data/production/visual/current.json')
        obs=frozen('data/production/pre_ai/purchase_v3_current_observations.json')
        view=deepcopy(visual[p.VIEW])
        original=deepcopy(view)
        p.savings_projection(view,obs)
        self.assertEqual(len(view['catalog_items']),100)
        self.assertEqual(view['items'],original['items'])
        self.assertTrue(p.verified_view_structure(view))
        from collections import Counter
        counts=Counter(c['savings_evidence']['status'] for c in view['catalog_items'])
        print('V3_FROZEN_SAVINGS_COVERAGE',dict(counts))
        self.assertEqual(sum(counts.values()),100)
        self.assertEqual(dict(counts),{'verified_fixed':43,'conditional_estimate':20,'unknown':37})
        self.assertEqual(sum(c.get('original_price_rub') is not None for c in original['catalog_items']),0)
        cards={c['purchase_v3']['offer_id']:c for c in view['catalog_items']}
        a=cards['Sub_773509']
        self.assertEqual(a['original_price_kzt'],3600)
        self.assertEqual(a['savings_evidence']['status'],'verified_fixed')
        self.assertEqual(a['savings_rub'],round(round(3600/view['fx_rate_from_frozen_payload'],2)-a['current_price_rub'],2))
        b=cards['Sub_4375']
        self.assertIsNone(b['original_price_kzt'])
        self.assertIsNone(b['savings_rub'])
        c=cards['Bundle_49274']
        self.assertEqual(c['original_price_kzt'],9300)
        self.assertEqual(c['savings_evidence']['status'],'conditional_estimate')
        self.assertFalse(c['savings_evidence']['account_quote_verified'])
        self.assertEqual(c['savings_evidence']['paid_package_ids'],['47831','740746'])
        bad=deepcopy(view)
        bad['catalog_items'][0]['savings_rub']=99999
        self.assertFalse(p.verified_view_structure(bad))
        # Future direct exact-price field is used; anchor's unrelated price is not.
        row=next(x for x in obs['public']['public_offer_observations'] if x['id']=='Sub_4375')
        row['public_original_price_in_cents']=330000  # synthetic response, not historical fact
        p.savings_projection(view,obs)
        self.assertEqual(b['original_price_kzt'],3300)
        self.assertEqual(b['savings_evidence']['source'],'public_offer_observations')
        row['public_original_price_in_cents']=None
        p.savings_projection(view,obs)
        self.assertIsNone(b['original_price_rub'])
        row['public_original_price_in_cents']=330000
        row['entitlement_ids']=['40970']
        p.savings_projection(view,obs)
        self.assertIsNone(b['savings_rub'])

    def test_collector_original_price_additive_exact_only(self):
        import collect_purchase_offer_v3_shadow as c
        from datetime import datetime, timezone
        item={'id':1,'item_type':1,'included_appids':[2],
              'purchase_options':[{'packageid':1,'final_price_in_cents':5000,'original_price_in_cents':20000,'discount_pct':75}]}
        first=c.normalize(item,'Sub_1',datetime.now(timezone.utc))
        self.assertEqual(first['public_original_price_in_cents'],20000)
        item['purchase_options'].append(dict(item['purchase_options'][0],original_price_in_cents=21000))
        self.assertIsNone(c.normalize(item,'Sub_1',datetime.now(timezone.utc))['public_original_price_in_cents'])
        self.assertEqual(p.previous_savings_collector_digest(),p.SAVINGS_PREVIOUS_COLLECTOR_SHA256)

    def test_consolidated_exact_store_seed_keeps_alias_and_omission_separate(self):
        import collect_commercial_snapshot_v3 as c
        from unittest.mock import Mock
        raw={'item_type':0,'id':11,'purchase_options':[]}
        alias={'item_type':0,'id':99,'purchase_options':[{'packageid':22}]}
        exact_sub={'item_type':1,'id':22,'included_appids':[11]}
        fetch=Mock(side_effect=lambda batch:
            [exact_sub] if batch==[{'packageid':22}] else [])
        cache=c.CommercialFetch(fetch)
        cache.seed_validated_store_batch([('App_11',{'appid':11}),('Sub_22',{'packageid':22})],[raw,alias])
        self.assertEqual(cache([{'appid':11}]),[raw])
        fetch.assert_not_called()
        self.assertEqual(cache([{'packageid':22}]),[exact_sub])
        fetch.assert_called_once_with([{'packageid':22}])
        self.assertFalse(cache.store_inputs['Sub_22']['shared'])
        self.assertEqual(cache([{'bundleid':22}]),[])
        self.assertEqual(cache([{'bundleid':22}]),[])
        self.assertEqual(fetch.call_count,2)
        self.assertIsNone(cache.fact_manifest()['Bundle_22'])
        self.assertNotEqual(cache.fact_manifest()['Sub_22'],cache.store_inputs['Sub_22']['response_sha256'])

    def test_consolidated_fresh_and_same_cycle_offline(self):
        import collect_commercial_snapshot_v3 as c
        import build_pre_ai_store_snapshot as store
        import build_pre_ai_fx_snapshot as fx
        import collect_purchase_offer_v3_shadow as discovery
        import purchase_ownership_evidence_v3 as ownership
        from contextlib import ExitStack
        import urllib.request
        from urllib.parse import urlparse, parse_qs
        from io import BytesIO
        import time
        clock=datetime(2026,12,9,8,0,tzinfo=timezone.utc)
        source=(clock-timedelta(minutes=10)).isoformat()
        end=int((clock+timedelta(hours=1)).timestamp())
        class Frozen(datetime):
            @classmethod
            def now(cls,tz=None):
                return clock.astimezone(tz) if tz else clock.replace(tzinfo=None)
        def option(pid,price):
            return {'packageid':pid,'final_price_in_cents':price,'original_price_in_cents':price*2,
                    'discount_pct':50,'active_discounts':[{'discount_end_date':end}]}
        app1={'item_type':0,'id':11,'name':'A','purchase_options':[option(21,10000),option(30,15000)]}
        app2={'item_type':0,'id':12,'name':'B','purchase_options':[option(22,10000),option(30,15000)]}
        rows={('appid',11):app1,('appid',12):app2,
              ('packageid',21):{'item_type':1,'id':21,'included_appids':[11],'purchase_options':[option(21,10000)]},
              ('packageid',22):{'item_type':1,'id':22,'included_appids':[12],'purchase_options':[option(22,10000)]},
              ('packageid',30):{'item_type':1,'id':30,'included_appids':[11,12],'purchase_options':[option(30,15000)]}}
        with TemporaryDirectory() as td, ExitStack() as stack:
            root=Path(td)
            index=root/'index.json'; chunk=root/'chunk001.tsv'
            chunk.write_text('App_11\t11\t50\t100\tA\nApp_12\t12\t50\t100\tB\nSub_30\t\t50\t150\tAB\n')
            p.write(index,{'source_updated_at_utc':source,'source_complete':True,'manifest_complete':True,
                'columns':['key','appid','discount_percent','final_kzt','title'],'chunk_count':1,
                'chunk_pattern':str(root/'chunkNNN.tsv'),'item_count':3,'source_item_count':3,
                'integrity_attestation':{'mailing_chunks':[{'path':str(chunk),'sha256':p.digest(chunk)}]}})
            manifest=root/'manifest.json'; shortlist=root/'shortlist.json'
            p.write(manifest,{'updated_at_utc':source,'complete':True,'shortlist_items':3})
            p.write(shortlist,{'source_updated_at_utc':source,'source_complete':True,'item_count':3})
            for module in (c,p,store,fixed,fx,discovery,ownership):
                stack.enter_context(patch.object(module,'datetime',Frozen))
            for module, values in ((p,{'SIDE':root/'side.json','SALE':root/'sale.json'}),
                (store,{'MAILING_INDEX':index,'MANIFEST':manifest,'SHORTLIST_INDEX':shortlist,
                        'OLD_METADATA':root/'missing','OUT_DIR':root,'STORE_OUT':root/'store.json',
                        'METADATA_OUT':root/'content.json'}),
                (fixed,{'MAILING_INDEX':index,'OUT':root/'fixed.json'}),(fx,{'OUT':root/'fx.json'})):
                for key,value in values.items():
                    stack.enter_context(patch.object(module,key,value))
            stack.enter_context(patch.object(p,'mode',return_value='visible'))
            http=[]
            measured_io=[0.0]
            def timed_file_method(method):
                original=getattr(Path,method)
                def measured(path,*args,**kwargs):
                    started=time.perf_counter()
                    try:
                        return original(path,*args,**kwargs)
                    finally:
                        measured_io[0]+=time.perf_counter()-started
                return measured
            for method in ('read_bytes','read_text','write_bytes','write_text'):
                stack.enter_context(patch.object(Path,method,timed_file_method(method)))
            def respond(req,timeout):
                url=req.full_url
                if 'GetItems' in url:
                    payload=json.loads(parse_qs(urlparse(url).query)['input_json'][0])
                    self.assertEqual(payload['context'],c.REQUEST['context'])
                    self.assertEqual(payload['data_request'],c.REQUEST['data_request'])
                    keys=[next(iter(x.items())) for x in payload['ids']]
                    http.append(('steam',keys))
                    return BytesIO(json.dumps({'response':{'store_items':[rows[k] for k in keys]}}).encode())
                http.append(('fx',url))
                return BytesIO(json.dumps({'result':'success','base_code':'RUB','rates':{'KZT':5},
                    'time_last_update_unix':int(clock.timestamp())}).encode())
            stack.enter_context(patch.object(urllib.request,'urlopen',side_effect=respond))
            # Existing isolated collector is the old baseline, on exactly the
            # same raw responses and frozen clock. No live Steam or FX calls.
            old=root/'old'; old.mkdir()
            old_paths={k:old/v.name for k,v in c.projection_paths().items()}
            with ExitStack() as previous:
                previous.enter_context(patch.object(store,'OUT_DIR',old))
                previous.enter_context(patch.object(store,'STORE_OUT',old_paths['store']))
                previous.enter_context(patch.object(store,'METADATA_OUT',old_paths['content']))
                previous.enter_context(patch.object(fixed,'OUT',old_paths['fixed']))
                previous.enter_context(patch.object(fx,'OUT',old_paths['fx']))
                previous.enter_context(patch.object(p,'SIDE',old/'side.json'))
                previous.enter_context(patch.object(p,'SALE',old/'sale.json'))
                measured_io[0]=0.0
                started=time.monotonic()
                store.main()
                p.collect_in_existing_step()
                fx.main(store_path=old_paths['store'])
                old_wall=time.monotonic()-started
                old_io=measured_io[0]
            old_http=deepcopy(http); http.clear()
            measured_io[0]=0.0
            started=time.monotonic()
            c.main()
            fresh_wall=time.monotonic()-started
            fresh_io=measured_io[0]
            initial=deepcopy(http)
            self.assertEqual(len([v for kind,v in old_http if kind=='steam']),3)
            self.assertEqual(len([v for kind,v in http if kind=='steam']),2)
            self.assertEqual(len([v for kind,v in http if kind=='fx']),1)
            doc=m.load(p.SIDE); old_doc=m.load(old/'side.json')
            self.assertEqual(doc['status'],'complete')
            self.assertEqual(doc['schema_version'],3)
            self.assertTrue(p.usable(doc,source,clock))
            self.assertEqual(set(m.load(fixed.OUT)['packages']),{'Sub_30'})
            self.assertEqual(m.load(fx.OUT)['fx']['kzt_per_rub'],5)
            fx_payload={'source_mailing_updated_at_utc':source,'fx_binding':{
                k:m.load(fx.OUT)['fx'][k] for k in ('kzt_per_rub','provider_updated_at_utc')}}
            self.assertTrue(c.bound_payload_fx_matches(doc,fx_payload))
            self.assertTrue(p.requires_full_build(fx_payload,{},clock))
            for key,value in (('kzt_per_rub',6),('provider_updated_at_utc','different')):
                bad=deepcopy(fx_payload)
                bad['fx_binding'][key]=value
                self.assertFalse(c.bound_payload_fx_matches(doc,bad))
                self.assertFalse(p.requires_full_build(bad,{},clock))
                ready={}
                p.attach_view(ready,[],bad,clock)
                self.assertEqual(ready['purchase_v3_status']['reason'],'v3_fx_binding_mismatch')
            for key,path in c.projection_paths().items():
                before=m.load(old_paths[key]); after=m.load(path)
                for obj in (before,after):
                    for field in ('elapsed_seconds','elapsed_seconds_shared_pass'):
                        obj.pop(field,None)
                self.assertEqual(before,after,key)
            self.assertEqual(old_doc['public'],doc['public'])
            self.assertEqual(old_doc['personal'],doc['personal'])
            self.assertEqual((old/'sale.json').read_bytes(),p.SALE.read_bytes())
            all_paths=[p.SIDE,p.SALE,*c.projection_paths().values()]
            before={path:path.read_bytes() for path in all_paths}
            measured_io[0]=0.0
            started=time.monotonic()
            c.main()
            reuse_wall=time.monotonic()-started
            reuse_io=measured_io[0]
            self.assertEqual(http,initial)
            self.assertEqual({path:path.read_bytes() for path in all_paths},before)
            print('V3_CONSOLIDATED_STUB_PARITY',json.dumps({
                'old_steam_http':3,'new_steam_http':2,'reuse_steam_http':0,
                'old_fx_http':1,'new_fx_http':1,'reuse_fx_http':0,
                'old_wall_seconds':old_wall,'new_wall_seconds':fresh_wall,'reuse_wall_seconds':reuse_wall,
                'old_path_io_seconds':old_io,'new_path_io_seconds':fresh_io,'reuse_path_io_seconds':reuse_io,
                'old_cache_reads':old_doc['metrics']['reused_item_reads'],
                'new_cache_reads':doc['metrics']['reused_item_reads'],
                'old_projection_bytes':sum(x.stat().st_size for x in old_paths.values()),
                'new_projection_bytes':sum(x.stat().st_size for x in c.projection_paths().values()),
                'old_side_bytes':(old/'side.json').stat().st_size,'new_side_bytes':p.SIDE.stat().st_size}))
            # Exact byte, FX, request and owner changes fail closed without HTTP.
            for path in (fixed.OUT,fx.OUT,store.METADATA_OUT,p.SALE):
                path.write_bytes(before[path]+b' ')
                self.assertFalse(p.usable(doc,source,clock))
                with self.assertRaises(SystemExit):
                    c.main()
                self.assertEqual(http,initial)
                path.write_bytes(before[path])
            for mutate in (
                lambda d: d['public']['public_offer_observations'][0].update(public_final_kzt=999999),
                lambda d: d['projection_manifest']['facts'].pop('App_11'),
                lambda d: d['scope'].update(index_blob='changed'),
                lambda d: d['projection_manifest'].update(earliest_known_expiry_epoch=end+1),
                lambda d: d.update(schema_version=2,bindings=p.collection_bindings()),
            ):
                damaged=deepcopy(doc)
                mutate(damaged)
                p.write(p.SIDE,damaged)
                self.assertFalse(p.usable(damaged,source,clock))
                with self.assertRaises(SystemExit):
                    c.main()
                self.assertEqual(http,initial)
                p.SIDE.write_bytes(before[p.SIDE])
            with patch.object(c,'REQUEST',{**c.REQUEST,'context':{**c.REQUEST['context'],'country_code':'US'}}):
                self.assertFalse(p.usable(doc,source,clock))
                with self.assertRaises(SystemExit):
                    c.main()
            with patch.object(p,'collection_bindings',return_value={'changed_owner':'yes'}):
                with self.assertRaises(SystemExit):
                    c.main()
            clock=clock+timedelta(hours=2)
            with self.assertRaises(SystemExit):
                c.main()
            clock=clock-timedelta(hours=2)
            raw=chunk.read_bytes()
            chunk.write_bytes(raw+b'\n')
            with self.assertRaises(ValueError):
                c.main()
            chunk.write_bytes(raw)
            p.SIDE.unlink()
            with self.assertRaises(SystemExit):
                c.main()
            self.assertEqual(http,initial)


if __name__=='__main__':
    unittest.main()

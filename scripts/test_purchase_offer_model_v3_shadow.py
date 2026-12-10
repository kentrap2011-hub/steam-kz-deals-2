import unittest
from datetime import datetime, timezone, timedelta
import purchase_offer_model_v3_shadow as m
import collect_purchase_offer_v3_shadow as collector
import collect_purchase_archive_history_v3 as archive
import purchase_ownership_evidence_v3 as ownership


class ModelTest(unittest.TestCase):
    def setUp(self):
        self.p = m.load(m.CONFIG)
        self.mailing = m.load('config/mailing_policy.json')
        self.now = datetime(2026,12,4,tzinfo=timezone.utc)

    def test_published_alternative_prices_use_frozen_fx(self):
        from project_purchase_model_v3_site_preview import published_alternative_price
        rate = 5.522532
        row = dict(price_status='public_fixed_observation', price_range_kzt=[1040,1040],
                   price_rub=round(1040/rate,2), end_utc='2026-12-17T18:00:00Z')
        out = published_alternative_price(row,rate)
        self.assertEqual(out['price_rub'],188.32)
        self.assertEqual(out['price_range_rub'],[188.32,188.32])
        self.assertEqual(out['end_utc'],row['end_utc'])
        row.update(price_status='conditional_estimate',price_range_kzt=[1040,2187],
                   price_rub=round(2187/rate,2))
        out = published_alternative_price(row,rate)
        self.assertEqual(out['price_range_rub'],[188.32,396.01])
        self.assertEqual(out['price_status'],'conditional_estimate')
        for bad in (None,0,rate*2):
            self.assertNotIn('price_rub',published_alternative_price(row,bad))
        self.assertNotIn('price_rub',published_alternative_price(dict(row,price_status='unknown'),rate))

    def test_budget(self):
        o={'final_kzt':3300,'discount_percent':90}
        self.assertEqual(m.budget_reason(o,'moderate','record',600,self.mailing),'moderate_budget')
        self.assertEqual(m.budget_reason(o,'strong','unverified',700,self.mailing),'exceptional_budget_evidence_missing')
        self.assertIsNone(m.budget_reason(o,'strong','record',700,self.mailing))
        self.assertEqual(m.budget_reason(o,'strong','record',750.01,self.mailing),'absolute_budget')

    def test_exact_history_and_rarity(self):
        o={'id':'Bundle_10','entitlement_ids':['1','2'],'contents_complete':True,'final_kzt':100}
        h={'offer_id':'Bundle_10','country_code':'KZ','entitlement_ids':['1','2'],
           'source':'fixture','historical_min_kzt':100,'daily_coverage_complete':True,
           'daily_prices':[{'date':(self.now.date()-timedelta(days=i)).isoformat(),'final_kzt':100 if i==1 else 200} for i in range(1,91)]}
        self.assertEqual(m.history_position(h,o),'record')
        self.assertAlmostEqual(m.rarity_points(h,o,self.now,self.p)['points'],10*89/90*(1-1/3))
        h['daily_prices'].pop(20)
        self.assertIsNone(m.rarity_points(h,o,self.now,self.p))
        h['entitlement_ids']=['1']
        self.assertEqual(m.history_position(h,o),'unverified')

    def test_real_identity(self):
        pre=m.ROOT/'data/production/pre_ai'
        store=m.load(pre/'store_snapshot.json')
        fixed=m.load(pre/'fixed_package_options.json')
        metadata=m.load(pre/'content_metadata.json')
        # This is deliberately tied to the historical frozen replay input, not a
        # future catalogue assertion. Skip if nightly inputs have since advanced.
        if fixed.get('source_mailing_updated_at_utc')!='2026-12-03T20:37:28.232844+00:00':
            self.skipTest('frozen real fixture has advanced')
        offers,_,aliases,_=m.build_offers(store,fixed,metadata,{},self.now)
        self.assertEqual(aliases['App_313690'],'Sub_466138')
        self.assertEqual(offers['Sub_466138']['final_kzt'],990)
        self.assertEqual(set(offers['Sub_466138']['entitlement_ids']),{'313690','829110'})
        self.assertEqual(offers['Sub_47491']['final_kzt'],2074)

    def test_dynamic_quote_fail_closed(self):
        store={'entries':{}}
        fixed={'source_mailing_updated_at_utc':'source','packages':{}}
        d={'id':'Bundle_10','price_verified':True,'contents_complete':True,
           'pricing_mode':'complete_the_set','source':'fixture','final_kzt':100,'discount_percent':80,
           'entitlement_ids':['1','2']}
        extra={'country_code':'KZ','source_mailing_updated_at_utc':'source','dynamic_offers':[d]}
        self.assertNotIn('Bundle_10',m.build_offers(store,fixed,{},extra,self.now)[0])
        d.update(account_binding='account',account_quote_verified=True,paid_entitlement_ids=['2'])
        extra['ownership']={'account_binding':'account','source':'fixture','complete':True,'owned_appids':['1']}
        self.assertIn('Bundle_10',m.build_offers(store,fixed,{},extra,self.now)[0])

    def test_owner_no_double_count(self):
        items=[{'id':'game:1','base_appids':['1'],'family_type':'base_game','analysis_state':'analyzed_fit',
                'fit':'strong','personal_score':50,'ranking_stage_rank':1},
               {'id':'game:2','base_appids':['2'],'family_type':'base_game','analysis_state':'analyzed_fit',
                'fit':'moderate','personal_score':40,'ranking_stage_rank':1}]
        o={'Sub_1':{'id':'Sub_1','final_kzt':100,'discount_percent':90,'contents_complete':True,
                    'entitlement_ids':['1','1','2']}}
        content={'1':{'app_type':'game'},'2':{'app_type':'game'}}
        e={'ownership':{'owned_appids':['1'],'source':'fixture','account_binding':'a','complete':True}}
        r=m.score_offers(items,o,content,{},e,{},self.now,5,self.p,self.mailing)[0]
        self.assertEqual(r['anchor_family_id'],'game:2')
        self.assertEqual(r['components']['additional_games'],0)
        self.assertEqual(r['owned_appids'],['1'])

    def test_public_bundle_discovery_not_personalized(self):
        def fetch(batch):
            if 'appid' in batch[0]:
                return [{'id':1,'item_type':0,'purchase_options':[{'packageid':10},{'bundleid':20}]}]
            return [{'id':10,'item_type':1,'included_appids':[1],'purchase_options':[{'packageid':10,'final_price_in_cents':10000}]},
                    {'id':20,'item_type':2,'included_appids':[1,2],'purchase_options':[{'bundleid':20,'final_price_in_cents':15000}]}]
        out=collector.collect([1],fetch)
        self.assertEqual(out['discovered_offer_count'],2)
        bundle=next(x for x in out['public_offer_observations'] if x['id']=='Bundle_20')
        self.assertEqual(bundle['public_final_kzt'],150)
        self.assertFalse(bundle['account_quote_verified'])
        self.assertFalse(bundle['eligible_for_frozen_replay'])

    def test_public_library_and_owner_manifest(self):
        self.assertEqual(ownership.parse_public_library(b'<html>private</html>')['status'],'not_public_xml_or_unavailable')
        self.assertEqual(ownership.parse_public_library(b'<gamesList><games><game><appID>12</appID></game></games></gamesList>')['game_count'],1)
        manifest={'source':'owner_confirmed_entitlement_export','account_binding':'local','observed_at_utc':'2026-12-04T17:00:00Z','owned_appids':['12'],'base_games_complete':True,'dlc_complete':False}
        self.assertFalse(ownership.owner_manifest(manifest)['complete'])

    def test_archive_observations_are_exact_entitlements(self):
        fixture={'packages':{'Sub_1':{'packageid':1,'fixed_price_semantics':True,
            'all_included_appids':['2'],'included_content_complete_for_all_included_appids':True,
            'final_kzt':50,'included_content':[{'appid':'2','standalone_purchase_packageid':1,
            'valuation_status':'verified_single_app_purchase_route','current_standalone_kzt':50}]}}}
        self.assertEqual(archive.snapshot_prices(fixture),{('Sub_1',('2',)):50})

    def test_unknown_not_faked(self):
        p=self.p
        self.assertEqual(sum(p['weights'].values()),100)
        self.assertFalse(p['activation_enabled'])
        self.assertIsNone(m.rarity_points(None,{},self.now,p))



class PrivateBundleTest(unittest.TestCase):
    def make(self,prices,pct,public,mode='complete_the_set'):
        return {'id':'Bundle_999999','country_code':'KZ','contents_complete':True,
                'pricing_mode':mode,'bundle_discount_pct':pct,
                'public_final_in_cents':public*100,
                'packages':[{'packageid':900+i,'appids':[100+i],
                             'final_price_in_cents':p*100} for i,p in enumerate(prices)]}

    def owner(self, apps, packages=(0,), complete=True):
        return ownership.import_store_userdata(
            {'rgOwnedApps':list(apps),'rgOwnedPackages':list(packages),
             'rgWishlist':[999]},complete=complete)

    def test_owner_export_minimization(self):
        o=self.owner([100],[0,900])
        self.assertEqual(o,{'apps':frozenset({100}),'packages':frozenset({900}),'complete':True})
        with self.assertRaises(ValueError):
            self.owner([100,100])
        with self.assertRaises(ValueError):
            self.owner([True])
        self.assertFalse(ownership.import_store_userdata(
            {'rgOwnedApps':[100],'rgOwnedPackages':[0]})['complete'])

    def test_missing_one_game(self):
        b=self.make([240,265,320,760,7600],20,7348)
        o=self.owner([100,101,102,103])
        result=ownership.estimate_bundle(b,o)
        self.assertEqual(result['estimate_kzt'],6080)
        self.assertEqual(result['missing_package_count'],1)
        self.assertFalse(result['account_quote_verified'])
        self.assertFalse(result['eligible_for_frozen_replay'])

    def test_rounding_control(self):
        # Anonymous full basket arithmetic control, no owner identifiers.
        b=self.make([250,277,315],25,631)
        result=ownership.estimate_bundle(b,self.owner([999]))
        self.assertEqual(result['estimates_kzt'],[631])
        self.assertEqual(result['rounding_candidates'],['aggregate_floor_kzt'])

    def test_all_owned_and_gift_exclusion(self):
        b=self.make([760,265,320,265,240],20,1480)
        result=ownership.estimate_bundle(b,self.owner([100,101,102,103,104],complete=False))
        self.assertEqual(result['status'],'fully_owned_exclude')
        self.assertIsNone(result['personal_price_kzt'])

    def test_package_id_and_partial_entitlements(self):
        b=self.make([250,350],20,480)
        b['packages'][0]['appids']=[100,500]
        self.assertEqual(ownership.estimate_bundle(b,self.owner([100]))['status'],
                         'ownership_or_partial_package_unknown')
        result=ownership.estimate_bundle(b,self.owner([100],[0,900]))
        self.assertEqual(result['estimate_kzt'],280)

    def test_missing_evidence(self):
        b=self.make([250,350],20,480)
        self.assertEqual(ownership.estimate_bundle(b,self.owner([100],complete=False))['status'],
                         'ownership_or_partial_package_unknown')
        b['public_final_in_cents']=12300
        self.assertEqual(ownership.estimate_bundle(b,self.owner([100]))['status'],'public_total_mismatch')
        b['pricing_mode']='must_purchase_together'
        self.assertEqual(ownership.estimate_bundle(b,self.owner([100]))['status'],
                         'must_purchase_together_owned_exclude')

    def test_public_package_transport(self):
        item={'id':20,'item_type':2,'included_appids':[100,101],
              'included_items':{'included_packages':[{'id':900},{'id':901}]},
              'purchase_options':[{'bundleid':20,'must_purchase_as_set':False,
                                   'bundle_discount_pct':20,'final_price_in_cents':'48000'}]}
        def fetch(batch):
            self.assertEqual(batch,[{'packageid':900},{'packageid':901}])
            return [{'id':900,'item_type':1,'included_appids':[100],
                     'purchase_options':[{'packageid':900,'final_price_in_cents':'25000'}]},
                    {'id':901,'item_type':1,'included_appids':[101],
                     'purchase_options':[{'packageid':901,'final_price_in_cents':'35000'}]}]
        b=ownership.observe_bundle(item,'Bundle_20',fetch)
        self.assertTrue(b['contents_complete'])
        self.assertEqual(ownership.estimate_bundle(b,self.owner([100]))['estimate_kzt'],280)
        item['included_appids'].append(102)
        self.assertFalse(ownership.observe_bundle(item,'Bundle_20',fetch)['contents_complete'])



    def test_repository_snapshot_minimized_and_positive_only(self):
        doc={'observed_date':'2026-12-05','rgOwnedApps':[100],'rgOwnedPackages':[900]}
        result=ownership.shadow_ownership(doc)
        self.assertEqual(result['owned_appids'],[100])
        self.assertEqual(result['owned_packageids'],[900])
        self.assertFalse(result['complete'])
        with self.assertRaises(ValueError):
            ownership.repository_snapshot(dict(doc,rgWishlist=[200]))
        with self.assertRaises(ValueError):
            ownership.repository_snapshot(dict(doc,rgOwnedPackages=[0,900]))

    def test_repository_bundle_scenario_is_not_quote(self):
        doc={'observed_date':'2026-12-05','rgOwnedApps':[100],'rgOwnedPackages':[900]}
        discovery={'country_code':'KZ','public_offer_observations':[{'id':'Bundle_20'},{'id':'Bundle_21'}]}
        def fetch(batch):
            if 'bundleid' in batch[0]:
                return [{'id':x['bundleid'],'item_type':2,'included_appids':[100,101],
                         'included_items':{'included_packages':[{'id':900},{'id':901}]},
                         'purchase_options':[{'bundleid':x['bundleid'],'must_purchase_as_set':False,
                             'bundle_discount_pct':20,'final_price_in_cents':'48000'}]}
                        for x in batch]
            self.assertEqual(batch,[{'packageid':900},{'packageid':901}])
            return [{'id':900,'item_type':1,'included_appids':[100],
                     'purchase_options':[{'packageid':900,'final_price_in_cents':'25000'}]},
                    {'id':901,'item_type':1,'included_appids':[101],
                     'purchase_options':[{'packageid':901,'final_price_in_cents':'35000'}]}]
        out=ownership.repository_bundle_diagnostic(doc,discovery,fetch)
        self.assertTrue(out['not_frozen_replay_evidence'])
        self.assertEqual(out['bundle_count'],2)
        self.assertEqual(out['public_package_count'],2)
        for row in out['rows']:
            self.assertEqual(row['positive_evidence_status'],'ownership_or_partial_package_unknown')
            self.assertEqual(row['conditional_estimate']['estimate_kzt'],280)
            self.assertFalse(row['conditional_estimate']['account_quote_verified'])

    def test_owned_fixed_package_excluded(self):
        policy=m.load(m.CONFIG)
        mailing=m.load('config/mailing_policy.json')
        now=datetime(2026,12,5,tzinfo=timezone.utc)
        offers={'Sub_900':{'id':'Sub_900','final_kzt':100,'discount_percent':90,
                 'entitlement_ids':['100'],'contents_complete':False}}
        e={'ownership':{'owned_appids':[],'owned_packageids':[900],
                        'source':'fixture','complete':False}}
        row=m.score_offers([],offers,{}, {},e,{},now,5,policy,mailing)[0]
        self.assertEqual(row['blocked'],'already_owned_package')



class SparseHistoryTest(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,5,tzinfo=timezone.utc)
        self.policy=m.load(m.CONFIG)
        self.offer={'id':'Sub_10','entitlement_ids':['1'],'contents_complete':True,
                    'final_kzt':200,'discount_percent':80}
        self.entry={'offer_id':'Sub_10','country_code':'KZ','source':'test archive',
                    'entitlement_ids':['1'],'daily_prices':[
                        {'date':'2026-12-01','observed_at_utc':'2026-12-01T12:00:00Z',
                         'final_kzt':100,'source_commit':'fixture'},
                        {'date':'2026-12-03','observed_at_utc':'2026-12-03T12:00:00Z',
                         'final_kzt':300,'source_commit':'fixture'}]}

    def test_sparse_bounds_and_no_rarity(self):
        ev=m.archive_evidence(self.entry,self.offer,self.now,self.policy)
        self.assertEqual(ev['window_unknown_days'],88)
        self.assertEqual(ev['daily_observation_frequency_bounds'],[1/90,89/90])
        self.assertEqual(ev['historical_position_best_possible'],'well_above_history')
        self.assertTrue(ev['sample_minimum_is_not_lifetime_minimum'])
        self.assertIsNone(m.rarity_points(self.entry,self.offer,self.now,self.policy))

    def test_archive_binding_and_future_observation(self):
        self.assertIsNone(m.archive_evidence(dict(self.entry,country_code='US'),self.offer,self.now,self.policy))
        self.assertIsNone(m.archive_evidence(dict(self.entry,entitlement_ids=['2']),self.offer,self.now,self.policy))
        self.assertIsNone(m.archive_evidence(self.entry,dict(self.offer,account_binding='x'),self.now,self.policy))
        self.entry['daily_prices'][0]['observed_at_utc']='2026-12-06T12:00:00Z'
        self.assertIsNone(m.archive_evidence(self.entry,self.offer,self.now,self.policy))

    def test_sparse_history_never_upgrades_and_can_disprove_record(self):
        mailing=m.load('config/mailing_policy.json')
        extra={'archive_price_observations':{'Sub_10:1':self.entry}}
        row=m.score_offers([],{'Sub_10':self.offer},{},{},extra,{},self.now,5,self.policy,mailing)[0]
        self.assertEqual(row['components']['history_position'],0)
        self.assertTrue(row['history_bound_applied'])
        self.assertIn('history_position_unknown',row['uncertainty'])
        self.assertIsNone(row['rarity'])
        # A lower current price does not prove a record from sparse history.
        row=m.score_offers([],{'Sub_10':dict(self.offer,final_kzt=50)},{},{},extra,{},self.now,5,self.policy,mailing)[0]
        self.assertEqual(row['history_quality'],'unverified')
        self.assertEqual(row['components']['history_position'],4)
        self.assertFalse(row['history_bound_applied'])



class ObservedSaleEpisodeTest(unittest.TestCase):
    def row(self,day,price=100,pct=80,end=None):
        return {'observed_at_utc':f'2026-11-{day:02d}T12:00:00+00:00',
                'final_kzt':price,'discount_percent':pct,'discount_end_utc':end,
                'source_commit':'fixture'}

    def test_fourteen_days_is_one_sale(self):
        rows=[self.row(i,end='2026-11-15T18:00:00Z') for i in range(1,15)]
        groups=archive.sale_episodes(rows)
        self.assertEqual(len(groups),1)
        self.assertEqual(len(groups[0]['segments']),1)
        self.assertEqual(len(groups[0]['segments'][0]['observed_dates']),14)

    def test_expiry_or_observed_no_sale_separates_groups(self):
        rows=[self.row(1,end='2026-11-03T18:00:00Z'),self.row(4),
              self.row(5,pct=0),self.row(6)]
        self.assertEqual(len(archive.sale_episodes(rows)),3)

    def test_missing_days_and_price_changes_are_not_new_sales(self):
        rows=[self.row(1),self.row(4,price=90),self.row(5,price=90)]
        groups=archive.sale_episodes(rows)
        self.assertEqual(len(groups),1)
        self.assertTrue(groups[0]['gap_or_end_change_uncertain'])
        self.assertEqual(len(groups[0]['segments']),2)

    def test_recurrence_observed_not_exact_rarity(self):
        groups=archive.sale_episodes([self.row(1,price=100),self.row(2,price=90),
            self.row(3,pct=0),self.row(4,price=200)])
        entry={'offer_id':'Sub_10','country_code':'KZ','source':'fixture',
               'entitlement_ids':['1'],'sale_episodes':groups}
        offer={'id':'Sub_10','entitlement_ids':['1'],'contents_complete':True,'final_kzt':100}
        now=datetime(2026,12,5,tzinfo=timezone.utc)
        policy=m.load(m.CONFIG)
        result=m.observed_sale_recurrence(entry,offer,now,policy)
        self.assertEqual(result['observed_sale_groups'],2)
        self.assertEqual(result['observed_equal_or_lower_sale_groups'],1)
        self.assertEqual(result['observed_equal_or_lower_discount_days'],2)
        self.assertEqual(result['last_equal_or_lower_observed_date'],'2026-11-02')
        self.assertTrue(result['missing_days_are_unknown'])
        self.assertIsNone(m.observed_sale_recurrence(entry,dict(offer,entitlement_ids=['2']),now,policy))
        self.assertIsNone(m.rarity_points(entry,offer,now,policy))



class JointCurrentRankingTest(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,5,12,10,tzinfo=timezone.utc)
        self.owner={'source':'fixture','observed_date':'2026-12-05','account_binding':'owner',
                    'owned_appids':[1],'complete':False}
        self.discovery={'country_code':'KZ','status':'public_discovery_only',
            'observed_at_utc':'2026-12-05T12:00:00+00:00','public_offer_observations':[
                {'id':'Sub_10','status':'public_observation_only','pricing_mode':'fixed_sub',
                 'membership_requires_review':False,'entitlement_ids':['2'],'public_final_kzt':100,
                 'discount_percent':80,'title':'Base'},
                {'id':'Bundle_20','title':'Bundle'}]}
        self.bundles={'country_code':'KZ','status':'current_conditional_ownership_scenario_only',
            'ownership_observed_date':'2026-12-05','observed_at_utc':self.now.isoformat(),
            'rows':[{'id':'Bundle_20','conditional_estimate':{'id':'Bundle_20',
                'status':'estimated_not_checkout_verified','account_quote_verified':False,
                'estimates_kzt':[90,91],'paid_entitlement_ids':[2],
                'personal_discount_lower_bound':75},
                'public_package_evidence':{'id':'Bundle_20','country_code':'KZ',
                'contents_complete':True,'pricing_mode':'complete_the_set',
                'packages':[{'appids':[1]},{'appids':[2]}]}}]}

    def test_joint_uses_upper_price_and_paid_entitlements(self):
        offers,content,rejected=m.combined_current_offers(self.discovery,self.bundles,
            {'2':{'app_type':'game','current_standalone_kzt':999}},self.now,self.owner)
        self.assertEqual(set(offers),{'Sub_10','Bundle_20'})
        self.assertEqual(offers['Bundle_20']['final_kzt'],91)
        self.assertEqual(content['2']['current_standalone_kzt'],100)
        self.assertFalse(offers['Bundle_20']['account_quote_verified'])
        items=[{'id':'game:2','family_type':'base_game','base_appids':['2'],
                'analysis_state':'analyzed_fit','personal_score':40,'fit':'strong','ranking_stage_rank':1}]
        result=m.score_offers(items,offers,content,{}, {'ownership':self.owner},{},self.now,5,
            m.load(m.CONFIG),m.load('config/mailing_policy.json'))
        bundle=next(x for x in result if x['offer_id']=='Bundle_20')
        self.assertEqual(bundle['anchor_family_id'],'game:2')
        self.assertEqual(bundle['price_range_kzt'],[90,91])
        self.assertEqual(bundle['new_or_ownership_unknown_appids'],['2'])
        self.assertIn('estimated_bundle_price_not_checkout_verified',bundle['uncertainty'])
        self.assertEqual(bundle['history_quality'],'unverified')
        self.assertIsNone(bundle['rarity'])

    def test_private_accepted_member_scores_only_exact_current_multi_game_route(self):
        ordinary = {'id':'game:2','family_type':'base_game','base_appids':['2'],
                    'analysis_state':'analyzed_fit','personal_score':40,'fit':'moderate','ranking_stage_rank':1}
        private = {**ordinary, 'id':'game:3','base_appids':['3'],'personal_score':50,
                   'fit':'strong','bundle_only_analysis':True,'bundle_member_offer_ids':['Bundle_20']}
        def offer(key, members, price):
            return {'id':key,'entitlement_ids':members,'contents_complete':True,
                    'final_kzt':price,'discount_percent':80,'source':'fixture'}
        offers = {key: offer(key, members, price) for key,members,price in [
            ('Sub_10',['2'],100), ('Sub_11',['3'],100), ('Bundle_20',['2','3'],150),
            ('Bundle_21',['2','3'],160)]}
        content = {aid:{'app_type':'game'} for aid in ('2','3')}
        args=(offers,content,{}, {'ownership':self.owner},{},self.now,5,
              m.load(m.CONFIG),m.load('config/mailing_policy.json'))
        baseline = {x['offer_id']:x for x in m.score_offers([ordinary],*args,current_scenario=True)}
        scored = {x['offer_id']:x for x in m.score_offers([ordinary,private],*args,current_scenario=True)}
        self.assertEqual(scored['Sub_10'],baseline['Sub_10'])
        self.assertEqual(scored['Sub_11'],baseline['Sub_11'])
        self.assertEqual(scored['Bundle_21'],baseline['Bundle_21'])
        self.assertIsNone(scored['Sub_11']['score'])
        self.assertEqual(scored['Bundle_20']['anchor_family_id'],'game:3')
        self.assertGreater(scored['Bundle_20']['components']['additional_games'],0)
        self.assertEqual(scored['Bundle_20']['price_kzt'],baseline['Bundle_20']['price_kzt'])
        self.assertEqual(scored['Bundle_20']['content_inventory'][1]['accepted_personal_score'],50)
        # Ordinary independently eligible evidence retains the existing route.
        independent = {k:v for k,v in private.items() if k not in ('bundle_only_analysis','bundle_member_offer_ids')}
        direct = {x['offer_id']:x for x in m.score_offers([ordinary,independent],*args,current_scenario=True)}
        self.assertEqual(direct['Sub_11']['anchor_family_id'],'game:3')
        self.assertEqual(direct['Bundle_20'],scored['Bundle_20'])

    def test_joint_rejects_stale_or_incomplete_scope(self):
        with self.assertRaises(ValueError):
            m.combined_current_offers(dict(self.discovery,observed_at_utc='2026-12-04T12:00:00Z'),
                self.bundles,{},self.now,self.owner)
        with self.assertRaises(ValueError):
            m.combined_current_offers(self.discovery,dict(self.bundles,rows=[]),{},self.now,self.owner)

    def test_owned_or_expired_bundle_not_ranked(self):
        row=self.bundles['rows'][0]
        row['public_package_evidence']['end_utc']='2026-12-05T12:05:00Z'
        offers,_,rejected=m.combined_current_offers(self.discovery,self.bundles,{},self.now,self.owner)
        self.assertNotIn('Bundle_20',offers)
        self.assertEqual(rejected[0]['reason'],'expired_at_current_comparison')
        row['conditional_estimate']['status']='fully_owned_exclude'
        offers,_,rejected=m.combined_current_offers(self.discovery,self.bundles,{},self.now,self.owner)
        self.assertNotIn('Bundle_20',offers)
        self.assertEqual(rejected[0]['reason'],'fully_owned_exclude')



class NoveltyAndOverlapTest(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,5,tzinfo=timezone.utc)
        self.policy=m.load(m.CONFIG)
        self.accepted={'1':{},'2':{}}
        self.owner={'source':'owner_supplied_store_userdata_snapshot','account_binding':'owner',
                    'observed_date':'2026-12-05','complete':False}

    def test_conditional_novelty_ignores_filler_and_excludes_owned(self):
        offer={'id':'Sub_10','entitlement_ids':['1','2','3','3','4'],'contents_complete':True}
        ev=m.library_novelty_for_offer(offer,self.accepted,{'1'},self.owner,self.now,self.policy,current_scenario=True)
        self.assertEqual(ev['points'],2.5)
        self.assertEqual(ev['points_lower_bound'],0)
        self.assertTrue(ev['absence_from_snapshot_is_not_verified'])
        self.assertEqual(ev['relevant_game_ids'],['1','2'])
        self.assertIsNone(m.library_novelty_for_offer(offer,self.accepted,{'1'},self.owner,self.now,self.policy))
        self.assertIsNone(m.library_novelty_for_offer(offer,self.accepted,{'1'},self.owner,
            self.now+timedelta(days=1),self.policy,current_scenario=True))

    def test_complete_the_set_only_payable_games(self):
        offer={'id':'Bundle_20','entitlement_ids':['1','2','3'],'contents_complete':True,
               'conditional_bundle_price':True,'paid_entitlement_ids':['2','3']}
        ev=m.library_novelty_for_offer(offer,self.accepted,{'1'},self.owner,self.now,self.policy,current_scenario=True)
        self.assertEqual(ev['points'],5)
        self.assertEqual(ev['relevant_game_ids'],['2'])
        self.assertIsNone(m.library_novelty_for_offer(dict(offer,contents_complete=False),
            self.accepted,{'1'},self.owner,self.now,self.policy,current_scenario=True))

    def test_overlap_links_not_transitive_and_ignore_unknown_membership(self):
        def row(i,apps,complete=True,conditional=False):
            return {'offer_id':'Sub_'+str(i),'new_rank':i,'price_kzt':100+i,
                    'new_or_ownership_unknown_appids':apps,'entitlements_complete':complete,
                    'price_status':'conditional_estimate' if conditional else 'public_fixed_observation',
                    'uncertainty':[]}
        rows=[row(1,['1']),row(2,['1','2'],conditional=True),row(3,['2','3']),
              row(4,['1','2'],complete=False),row(5,['1'])]
        self.assertEqual(m.link_overlapping_offers(rows),4)
        self.assertEqual(rows[0]['overlapping_offer_ids'],['Sub_2','Sub_5'])
        self.assertEqual(rows[0]['content_alternatives'][0]['relationship'],'alternative_contains_this_content')
        self.assertEqual(rows[0]['content_alternatives'][0]['comparison_status'],'conditional')
        self.assertEqual(rows[0]['content_alternatives'][1]['relationship'],'same_incremental_content')
        self.assertEqual(rows[1]['content_alternatives'][1]['relationship'],'partial_content_overlap')
        self.assertEqual(rows[3]['content_alternatives'],[])

    def test_novelty_score_is_conditional_and_owned_package_cross_route(self):
        items=[{'id':'game:'+a,'family_type':'base_game','base_appids':[a],
                'analysis_state':'analyzed_fit','personal_score':40,'fit':'strong','ranking_stage_rank':1}
               for a in ('1','2')]
        offers={'Sub_10':{'id':'Sub_10','final_kzt':100,'discount_percent':80,
                         'entitlement_ids':['1'],'contents_complete':True},
                'Sub_11':{'id':'Sub_11','final_kzt':100,'discount_percent':80,
                         'entitlement_ids':['1','2'],'contents_complete':True}}
        owner=dict(self.owner,owned_appids=[],owned_packageids=[10])
        rows=m.score_offers(items,offers,{}, {},{'ownership':owner},{},self.now,5,self.policy,
                            m.load('config/mailing_policy.json'),current_scenario=True)
        self.assertEqual(rows[0]['blocked'],'already_owned_package')
        self.assertEqual(rows[1]['owned_appids'],['1'])
        self.assertEqual(rows[1]['anchor_family_id'],'game:2')
        self.assertEqual(rows[1]['components']['library_novelty'],2.5)
        self.assertIn('novelty_conditional_on_owner_snapshot',rows[1]['uncertainty'])



class AdaptiveRarityTest(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,5,tzinfo=timezone.utc)
        self.policy=m.load(m.CONFIG)
        self.offer={'id':'Sub_10','entitlement_ids':['2'],'contents_complete':True,'final_kzt':100}

    def entry(self,prices):
        return {'offer_id':'Sub_10','country_code':'KZ','source':'fixture','entitlement_ids':['2'],
                'daily_prices':[{'date':(self.now.date()-timedelta(days=i+1)).isoformat(),
                   'observed_at_utc':(self.now-timedelta(days=i+1)).isoformat(),
                   'final_kzt':p,'source_commit':'fixture'} for i,p in enumerate(prices)]}

    def test_neutral_without_usable_observations(self):
        for entry in (None,self.entry([]),dict(self.entry([100]),entitlement_ids=['3'])):
            result=m.adaptive_rarity(self.offer,self.now,self.policy,archive=entry)
            self.assertEqual(result['points'],5)
            self.assertEqual(result['coverage_fraction'],0)
            self.assertEqual(result['status'],'neutral_insufficient_history')

    def test_partial_coverage_moves_both_ways_not_using_missing_dates(self):
        low=m.adaptive_rarity(self.offer,self.now,self.policy,archive=self.entry([100]*30))
        high=m.adaptive_rarity(self.offer,self.now,self.policy,archive=self.entry([200]*30))
        self.assertAlmostEqual(low['points'],5-5/3)
        self.assertAlmostEqual(high['points'],5+5/3)
        self.assertAlmostEqual(low['coverage_fraction'],1/3)
        self.assertTrue(high['missing_days_are_unknown'])
        self.assertEqual(low['status'],'partial_observed_history')

    def test_full_coverage_auto_transition(self):
        entry=self.entry([100]+[200]*89)
        result=m.adaptive_rarity(self.offer,self.now,self.policy,archive=entry)
        self.assertEqual(result['status'],'complete_observed_window')
        self.assertEqual(result['coverage_fraction'],1)
        self.assertAlmostEqual(result['points'],10*89/90*(1-1/3))

    def test_observed_repetition_and_intervals(self):
        from datetime import date
        entry=self.entry([100,200,100,200,200,100,200,200,200,200])
        def group(i):
            d=self.now-timedelta(days=i)
            return {'first_observed_utc':d.isoformat(),'last_observed_utc':d.isoformat(),
                'segments':[{'final_kzt':100,'discount_percent':80,'first_source_commit':'fixture',
                             'observed_dates':[d.date().isoformat()]}]}
        entry['sale_episodes']=[group(6),group(3),group(1)]
        result=m.adaptive_rarity(self.offer,self.now,self.policy,archive=entry)
        self.assertEqual(result['observed_equal_or_lower_episodes'],3)
        self.assertEqual(result['observed_group_intervals_days'],[3,2])
        self.assertEqual(result['observed_only_raw_points'],0)

    def test_dynamic_history_exact_payable_subset_and_basis(self):
        offer=dict(self.offer,id='Bundle_20',entitlement_ids=['1','2'],account_binding='owner',
                   conditional_bundle_price=True,paid_entitlement_ids=['2'],paid_package_ids=['10'])
        entry=dict(self.entry([200]*30),offer_id='Bundle_20',entitlement_ids=['1','2'],
                   account_binding='owner',paid_entitlement_ids=['2'],paid_package_ids=['10'],
                   price_basis='conditional_estimate_upper_kzt')
        self.assertGreater(m.adaptive_rarity(offer,self.now,self.policy,archive=entry)['points'],5)
        for invalid in (dict(entry,paid_entitlement_ids=['1']),dict(entry,paid_package_ids=['11']),
                        dict(entry,price_basis='verified_account_quote_kzt'),dict(entry,account_binding=None)):
            self.assertEqual(m.adaptive_rarity(offer,self.now,self.policy,archive=invalid)['points'],5)
        self.assertNotEqual(m.rarity_archive_key(offer),m.rarity_archive_key(dict(offer,paid_package_ids=['11'])))

    def test_neutral_points_applied_to_score(self):
        items=[{'id':'game:2','family_type':'base_game','base_appids':['2'],
                'analysis_state':'analyzed_fit','personal_score':40,'fit':'strong','ranking_stage_rank':1}]
        offer=dict(self.offer,discount_percent=80)
        row=m.score_offers(items,{'Sub_10':offer},{}, {},{}, {},self.now,5,self.policy,
                          m.load('config/mailing_policy.json'))[0]
        self.assertEqual(row['components']['rarity'],5)
        self.assertIsNone(row['rarity'])
        self.assertIn('recurrence_unknown',row['uncertainty'])



class SharedCollectionIntegrationTest(unittest.TestCase):
    def test_exact_cache_reuses_ids_and_omissions(self):
        from purchase_v3_shared_collection import SharedFetch
        calls=[]
        def fetch(batch):
            calls.append(batch)
            kinds={'appid':0,'packageid':1,'bundleid':2}
            return [{'id':v,'item_type':kinds[k]} for r in batch for k,v in r.items() if v!=99]
        cache=SharedFetch(fetch)
        cache([{'appid':1},{'packageid':10},{'packageid':99}])
        cache.phase='incremental_bundle_collection'
        rows=cache([{'packageid':10},{'packageid':99},{'bundleid':20}])
        self.assertEqual(calls[-1],[{'bundleid':20}])
        self.assertEqual(rows,[{'id':10,'item_type':1},{'id':20,'item_type':2}])
        self.assertEqual(cache.reused,2)
        self.assertEqual(cache.ids['incremental_bundle_collection'],1)
        self.assertEqual(cache.requests['existing_fixed_collection'],1)

    def test_dynamic_snapshot_exact_price_basis_and_future_rejection(self):
        now=datetime(2026,12,5,tzinfo=timezone.utc)
        offer={'id':'Bundle_20','entitlement_ids':['1','2'],'paid_entitlement_ids':['2'],
               'paid_package_ids':['10'],'account_binding':'project_owner','conditional_bundle_price':True}
        key=m.rarity_archive_key(offer)
        entry={'offer_id':'Bundle_20','entitlement_ids':['1','2'],'paid_entitlement_ids':['2'],
               'paid_package_ids':['10'],'account_binding':'project_owner',
               'price_basis':'conditional_estimate_upper_kzt','final_kzt':100,'discount_percent':80}
        doc={'status':'complete','classification_complete':True,'country_code':'KZ',
             'price_status':'conditional_estimate','absence_is_unknown':True,
             'source_mailing_updated_at_utc':'2026-12-03T00:00:00Z',
             'observed_at_utc':'2026-12-04T00:00:00Z','entries':{key:entry}}
        rows=archive.dynamic_sale_rows(doc,now,180,'fixture')
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0][0],key)
        self.assertEqual(rows[0][2]['final_kzt'],100)
        self.assertEqual(archive.dynamic_sale_rows(dict(doc,observed_at_utc=now.isoformat()),now,180,'fixture'),[])
        self.assertEqual(archive.dynamic_sale_rows(dict(doc,entries={key:dict(entry,paid_package_ids=['11'])}),now,180,'fixture'),[])
        self.assertEqual(archive.dynamic_sale_rows(dict(doc,entries={key:dict(entry,discount_percent=0)}),now,180,'fixture'),[])

    def test_shadow_output_cannot_target_repository(self):
        import build_fixed_package_purchase_options as fixed
        with self.assertRaises(ValueError):
            fixed.main(shadow_dir=m.ROOT.resolve()/'data')



class BudgetOptimizationTest(unittest.TestCase):
    def item(self):
        return {'id':20,'item_type':2,'included_appids':[1,2],
                'included_items':{'included_packages':[{'id':10,'included_appids':[1]},
                                                      {'id':11,'included_appids':[2]}]},
                'purchase_options':[{'bundleid':20,'final_price_in_cents':500000,
                    'bundle_discount_pct':20,'must_purchase_as_set':False}]}

    def owned(self,apps=(),packages=()):
        return {'apps':frozenset(apps),'packages':frozenset(packages),'complete':False}

    def test_expensive_disjoint_exact_bundle(self):
        self.assertTrue(ownership.provably_over_budget_bundle(self.item(),self.owned(),4500))
        self.assertFalse(ownership.provably_over_budget_bundle(self.item(),self.owned(),5000))
        self.assertFalse(ownership.provably_over_budget_bundle(self.item(),self.owned(apps=[2]),4500))
        self.assertFalse(ownership.provably_over_budget_bundle(self.item(),self.owned(packages=[11]),4500))

    def test_incomplete_or_conflicting_membership_never_pruned(self):
        item=self.item()
        item['included_appids']=[1]
        self.assertFalse(ownership.provably_over_budget_bundle(item,self.owned(),4500))
        item=self.item()
        item['included_items']['included_packages'][1].pop('included_appids')
        self.assertFalse(ownership.provably_over_budget_bundle(item,self.owned(),4500))
        item=self.item()
        item['included_packageids']=[10,99]
        self.assertFalse(ownership.provably_over_budget_bundle(item,self.owned(),4500))
        item=self.item()
        item['best_purchase_option']=dict(item['purchase_options'][0],final_price_in_cents=400000)
        self.assertFalse(ownership.provably_over_budget_bundle(item,self.owned(),4500))

    def test_packed_cache_fetch_only_missing_ids(self):
        from purchase_v3_shared_collection import SharedFetch
        calls=[]
        def fetch(batch):
            calls.append(batch)
            return [{'id':r['packageid'],'item_type':1} for r in batch]
        cache=SharedFetch(fetch)
        cache.prefetch([{'packageid':i} for i in range(1,151)])
        self.assertEqual(list(map(len,calls)),[100,50])
        cache.prefetch([{'packageid':i} for i in range(51,251)])
        self.assertEqual(list(map(len,calls)),[100,50,100])
        self.assertEqual(len(cache([{'packageid':1},{'packageid':250}])),2)
        self.assertEqual(len(calls),3)


if __name__=='__main__':
    unittest.main()

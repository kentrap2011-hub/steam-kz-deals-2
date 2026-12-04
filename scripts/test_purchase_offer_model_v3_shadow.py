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


if __name__=='__main__':
    unittest.main()

"""Offline integration regression: no requests and no writes to real repository."""
import unittest
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path
from datetime import datetime, timezone, timedelta
import json
import purchase_v3_publication as p
import build_fixed_package_purchase_options as fixed
import purchase_offer_model_v3_shadow as m


class PublicationTest(unittest.TestCase):
    def setUp(self):
        self.now=datetime.now(timezone.utc)
        self.source=(self.now-timedelta(minutes=10)).isoformat()

    def test_source_age_and_binding(self):
        doc={'status':'complete','source_mailing_updated_at_utc':self.source,
             'observed_at_utc':self.now.isoformat(),'bindings':{'x':'y'}}
        self.assertTrue(p.fresh(doc,self.source,self.now,{'x':'y'}))
        self.assertFalse(p.fresh(doc,self.source,self.now,{'x':'z'}))
        self.assertFalse(p.fresh(doc,'other',self.now,{'x':'y'}))
        self.assertFalse(p.fresh(doc,self.source,self.now+timedelta(hours=19),{'x':'y'}))
        self.assertFalse(p.fresh([],self.source,self.now,{'x':'y'}))

    def test_disabled_and_collect_only_leave_v2_unchanged(self):
        for mode in ('disabled','collect'):
            ready={'items':[{'id':'game:1'}],'giveaways':[1],p.VIEW:{},'purchase_v3_status':{}}
            with patch.object(p,'mode',return_value=mode):
                p.attach_view(ready,ready['items'],{},self.now)
            self.assertEqual(ready,{'items':[{'id':'game:1'}],'giveaways':[1]})

    def test_missing_source_and_rollback(self):
        ready={'items':[{'id':'game:1'}],p.VIEW:{'old':True}}
        with TemporaryDirectory() as td, patch.object(p,'SIDE',Path(td)/'missing.json'), patch.object(p,'mode',return_value='visible'):
            p.attach_view(ready,ready['items'],{'source_mailing_updated_at_utc':self.source},self.now)
            self.assertNotIn(p.VIEW,ready)
            self.assertEqual(ready['purchase_v3_status']['status'],'fallback_v2')
            self.assertEqual(ready['items'],[{'id':'game:1'}])
        with patch.object(p,'mode',return_value='disabled'):
            p.retain_or_clear_view(ready,self.now)
            self.assertNotIn('purchase_v3_status',ready)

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
            with patch.object(p,'mode',return_value='collect'),patch.object(p,'SIDE',side),patch.object(p,'SALE',sale),patch.object(fixed,'MAILING_INDEX',index),patch.object(fixed,'OUT',out),patch.object(p,'bindings',return_value={'x':'y'}),patch.object(fixed,'main',side_effect=fake_fixed) as run,patch('purchase_v3_shared_collection.compact_sale_snapshot',return_value={'entries':{}}):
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
            with patch.object(p,'mode',return_value='visible'),patch.object(p,'SIDE',side),patch.object(p,'SALE',root/'sale.json'),patch.object(fixed,'MAILING_INDEX',index),patch.object(fixed,'OUT',out),patch.object(p,'bindings',return_value={'new':'binding'}),patch.object(fixed,'main') as run:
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
            p.write(side,{'status':'complete','source_mailing_updated_at_utc':self.source,
                'observed_at_utc':self.now.isoformat(),'bindings':bind,'sale_sha256':p.digest(sale)})
            view={'source_mailing_updated_at_utc':self.source,'bindings':bind,
                'source_observation_sha256':p.digest(side),'source_sale_sha256':p.digest(sale)}
            visual={p.VIEW:view,'purchase_v3_status':{'status':'available'}}
            with patch.object(p,'mode',return_value='visible'),patch.object(p,'SIDE',side),patch.object(p,'SALE',sale),patch.object(p,'bindings',return_value=bind):
                self.assertTrue(p.requires_full_build(payload,{},self.now))
                self.assertFalse(p.requires_full_build(payload,visual,self.now))
                self.assertFalse(p.requires_full_build(payload,{},self.now+timedelta(hours=19)))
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
            self.assertEqual(ready['purchase_v3_status']['status'],'fallback_v2')
            self.assertEqual(ready['items'],v2)


if __name__=='__main__':
    unittest.main()

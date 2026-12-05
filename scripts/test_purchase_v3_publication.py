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

if __name__=='__main__':
    unittest.main()

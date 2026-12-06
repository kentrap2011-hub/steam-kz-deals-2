"""Historical ratings remain provisional V3 inputs, never current Deep authority."""
import copy
import json
import subprocess
import unittest
from datetime import datetime, timezone
from unittest.mock import patch

import build_final_visual_payload as producer
import deep_lite
import purchase_offer_model_v3_shadow as model
import purchase_v3_publication as publication
from purchase_ownership_evidence_v3 import shadow_ownership


def entry(aid, version, status='fit', points=40, day=5):
    e = dict(appid=str(aid), work_id='work-' + str(version),
             profile_semantic_sha256=str(version)*64, dossier_content_sha256='d'*64,
             authorization_id='auth', fit_status=status, fit_points=points,
             accepted_at_utc=f'2026-12-{day:02d}T00:00:00Z')
    e['item_id'] = deep_lite.item_id(e)
    return e


def pending(aid, **extra):
    return dict(id='game:' + str(aid), family_type='base_game',
                base_appids=[str(aid)], analysis_state='not_analyzed',
                analysis_semantic_source='deep_lite_pending',
                ranking_stage_rank=4, **extra)


def state(*entries):
    return {'entries': {e['item_id']: e for e in entries}}


class HistoricalPurchaseTest(unittest.TestCase):
    def test_latest_completed_current_precedence_and_no_mutation(self):
        items = [pending(1, wishlist=True), pending(2), pending(3),
                 {**pending(4), 'analysis_state': 'analyzed_fit',
                  'analysis_semantic_source': 'deep_lite',
                  'personal_score': 17, 'ranking_stage_rank': 1},
                 {**pending(5), 'analysis_state': 'analyzed_not_fit'},
                 {**pending(6), 'family_type': 'package_without_candidate_base'},
                 pending(7), pending(8)]
        invalid = entry(8, 1)
        invalid['item_id'] = 'bad'
        accepted = state(entry(1, 1, points=46, day=4), entry(1, 2, points=48),
                         entry(1, 3, status='insufficient', points=None, day=6),
                         entry(2, 1, day=4), entry(2, 2, status='not_fit', points=None),
                         entry(4, 1), entry(5, 1), entry(6, 1),
                         entry(7, 1, points=30), entry(7, 2, points=50), invalid)
        before = copy.deepcopy((items, accepted))
        projected, evidence = producer.historical_purchase_inputs(items, accepted)
        self.assertEqual(set(evidence), {'1'})
        self.assertEqual(projected[0]['personal_score'], 52)
        self.assertEqual(projected[0]['fit'], 'strong')
        self.assertEqual(projected[0]['ranking_stage_rank'], 4)
        self.assertEqual(projected[1:], items[1:])
        self.assertEqual(evidence['1']['profile_semantic_sha256'], '2'*64)
        self.assertEqual((items, accepted), before)
        self.assertEqual(set(model.accepted_game_index(projected)), {'1', '4'})
        self.assertEqual(set(model.accepted_game_index(items)), {'4'})

    def test_v3_view_provenance_only(self):
        items = [pending(1), {**pending(2), 'analysis_state': 'analyzed_fit',
                             'analysis_semantic_source': 'deep_lite',
                             'personal_score': 35, 'ranking_stage_rank': 1}]
        ready = {'items': items}
        before = copy.deepcopy(items)
        now = datetime.now(timezone.utc)
        def attach(doc, projected, payload, clock):
            self.assertEqual(model.accepted_game_index(projected)['1']['personal_score'], 40)
            self.assertEqual(model.accepted_game_index(projected)['2']['personal_score'], 35)
            doc[publication.VIEW] = {'items': [
                {'anchor_family_id': 'game:2', 'content_inventory': [
                    {'appid': '1', 'title': 'Historical', 'accepted_personal_score': 40},
                    {'appid': '2', 'title': 'Current', 'accepted_personal_score': 35}]},
                {'anchor_family_id': 'game:1', 'content_inventory': [
                    {'appid': '1', 'accepted_personal_score': 40}]}]}
        with patch.object(deep_lite, 'contract', return_value={'active': True}), \
             patch.object(deep_lite, 'state', return_value=state(entry(1, 1), entry(2, 1))), \
             patch.object(publication, 'mode', return_value='visible'), \
             patch.object(publication, 'attach_view', side_effect=attach):
            producer.attach_purchase_view_with_history(ready, items, {}, now)
        self.assertEqual(ready['items'], before)
        view = ready[publication.VIEW]
        self.assertEqual(view['historical_personal_rating_offer_count'], 2)
        self.assertFalse(view['items'][0]['historical_personal_ratings'][0]['anchor'])
        self.assertTrue(view['items'][1]['historical_personal_ratings'][0]['anchor'])
        self.assertEqual(len(view['items'][0]['historical_personal_ratings']), 1)

    def test_real_december_6_incident_replay(self):
        # Exact historical production evidence, not synthetic offers and not
        # mutable latest inputs. The archived visible 100 is a bounded regression,
        # not a claim that the original top-100 is the full canonical scope.
        pin = 'ac994448de1ff9c2ffa91c099c27941ded5ef826'
        def read(path):
            return json.loads(subprocess.check_output(['git', 'show', pin+':'+path], text=True))
        pre = 'data/production/pre_ai/'
        visual = read('data/production/visual/current.json')
        saved = read('data/cache/deep_lite_state.json')
        observations = read(pre+'purchase_v3_current_observations.json')
        payload = read(pre+'chatgpt_payload.json')
        self.assertEqual(visual['purchase_v3_status']['reason'], 'no_eligible_v3_offers')
        self.assertEqual(len(saved['entries']), 432)
        self.assertFalse(model.accepted_game_index(visual['items']))
        projected, evidence = producer.historical_purchase_inputs(visual['items'], saved)
        self.assertTrue(evidence, 'real pending games must retain exact accepted scores')
        clock = model.timestamp(observations['observed_at_utc'])
        arguments = (read(pre+'store_snapshot.json'), read(pre+'fixed_package_options.json'),
                     read(pre+'content_metadata.json'), read(pre+'history_snapshot.json'),
                     {'ownership': shadow_ownership(read('config/steam_owned_library.json'))},
                     clock, payload['fx_binding']['kzt_per_rub'],
                     read('config/purchase_offer_model_v3_shadow.json'), read('config/mailing_policy.json'))
        current = (observations['public'], observations['personal'])
        original = model.replay(visual['items'], *arguments, current_inputs=current)
        restored = model.replay(projected, *arguments, current_inputs=current)
        self.assertEqual(original['counts']['winners'], 0)
        self.assertGreater(restored['counts']['winners'], 0)
        print('DECEMBER_6_REAL_REPLAY', len(evidence), 'historical base games,',
              restored['counts']['winners'], 'eligible winning families in bounded archived scope')
        self.assertFalse(model.accepted_game_index(visual['items']))


if __name__ == '__main__':
    unittest.main()

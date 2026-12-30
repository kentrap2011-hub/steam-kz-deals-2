#!/usr/bin/env python3
import copy
import json
import tempfile
import unittest
from pathlib import Path

import isolate_site_publication_defects as isolation
import site_publication_resilience as resilience
import validate_card_explanations


def deep_binding():
    return {
        'semantic_source': 'progressive_pass2',
        'semantic_generation_id': 'gen-1',
        'profile_pin_sha256': 'profile-1',
        'work_id': 'work-1',
        'family_id': 'game:1003590',
        'taste_subject_key': 'appid:1003590',
        'appid': '1003590',
        'taste_fingerprint': 'taste-1',
        'candidate_context_sha256': 'context-1',
        'dossier_content_sha256': 'dossier-1',
        'authorization_id': 'auth-1',
        'accepted_at_utc': '2026-10-07T10:00:00+00:00',
        'work_authority_commit': 'authority-1',
    }


def tetris_card(commercial_reason=True):
    binding = deep_binding()
    text = (
        'Высокий рейтинг и score делают эту игру особенно сильной рекомендацией.'
        if commercial_reason else
        'Ритмичная пространственная головоломка опирается на точность и непрерывное освоение механик.'
    )
    return {
        'id': 'game:1003590',
        'title': 'Tetris® Effect: Connected',
        'analysis_state': 'analyzed_fit',
        'analysis_semantic_source': 'progressive_pass2',
        'analysis_semantic_generation_id': 'gen-1',
        'analysis_resolution_pass': 'pass2',
        'effective_analysis_source': 'deep',
        'fit': 'strong',
        'total_score': 77.25,
        'score_breakdown': {'taste': 50},
        'why_fit': [text],
        'why_fit_status': {'has_described_fit': True, 'grounding': 'grounded'},
        'why_fit_provenance': [{
            'source': 'deep_score_finding',
            'finding_id': 'finding-1',
            'factor_impacts': [{'factor': 'flow', 'effect': 'supports'}],
            'evidence_refs': [{'ref': 'candidate:1'}],
            'profile_evidence_refs': [{'ref': 'profile:1'}],
            'semantic_binding': binding,
        }],
        'score_explainability_status': 'linked_v1',
        'negative_assessment_status': 'completed_no_relevant_negative',
        'summary': 'Динамичная головоломка объединяет музыку, визуальные эффекты и знакомую механику в цельное ритмичное прохождение.',
        'description_status': 'ready_ru',
    }


class SitePublicationResilienceTests(unittest.TestCase):
    def test_tetris_local_failure_is_quarantined_without_semantic_mutation(self):
        with tempfile.TemporaryDirectory() as tmp:
            quarantine = Path(tmp) / 'quarantine.json'
            missing_giveaway = Path(tmp) / 'missing-giveaway.json'
            visual = {
                'generated_at_utc': '2026-10-07T10:05:00+00:00',
                'production_contract': {},
                'items': [tetris_card(True)],
            }
            before = copy.deepcopy(visual['items'][0])
            isolated, qdoc, _changed = isolation.isolate_document(
                visual,
                quarantine_path=quarantine,
                observed_at_utc='2026-10-07T10:05:00+00:00',
                giveaway_snapshot_path=missing_giveaway,
            )
            card = isolated['items'][0]
            self.assertEqual(card['total_score'], before['total_score'])
            self.assertEqual(card['score_breakdown'], before['score_breakdown'])
            self.assertEqual(card['analysis_semantic_generation_id'], before['analysis_semantic_generation_id'])
            self.assertNotIn('why_fit', card)
            self.assertEqual(card['publication_presentation_state']['explanations'], 'quarantined')
            self.assertEqual(validate_card_explanations.validate_item(card), [])
            active = resilience.active_summary(qdoc)
            self.assertEqual(active['pending_count'], 1)
            self.assertEqual(active['category_counts'], {'card_explanation': 1})
            entry = next(row for row in qdoc['entries'] if row['status'] == 'pending')
            self.assertIn('positive_commercial_or_ranking_language', entry['reason_codes'])

    def test_duplicate_observation_coalesces_and_disappeared_defect_resolves(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'quarantine.json'
            defect = {
                'category': 'card_explanation',
                'object_type': 'paid_game',
                'object_id': 'game:1',
                'field': 'player_facing_explanations',
                'reason_codes': ['bad_positive'],
            }
            first, _ = resilience.reconcile_quarantine(
                [defect, {**defect, 'reason_codes': ['bad_positive', 'bad_provenance']}],
                observed_at_utc='2026-10-07T10:00:00+00:00',
                path=path,
            )
            self.assertEqual(len(first['entries']), 1)
            self.assertEqual(first['entries'][0]['reason_codes'], ['bad_positive', 'bad_provenance'])
            second, _ = resilience.reconcile_quarantine(
                [defect],
                observed_at_utc='2026-10-07T10:10:00+00:00',
                path=path,
            )
            self.assertEqual(len(second['entries']), 1)
            self.assertEqual(second['entries'][0]['status'], 'pending')
            resolved, _ = resilience.reconcile_quarantine(
                [],
                observed_at_utc='2026-10-07T10:20:00+00:00',
                path=path,
            )
            self.assertEqual(resolved['entries'][0]['status'], 'resolved')
            self.assertEqual(resilience.active_summary(resolved)['pending_count'], 0)

    def test_invalid_description_is_hidden_not_promoted(self):
        with tempfile.TemporaryDirectory() as tmp:
            quarantine = Path(tmp) / 'quarantine.json'
            card = tetris_card(False)
            card['summary'] = 'This is definitely not a Russian description for the published card.'
            card['description_status'] = 'ready_ru'
            visual = {'production_contract': {}, 'items': [card]}
            isolated, qdoc, _changed = isolation.isolate_document(
                visual,
                quarantine_path=quarantine,
                observed_at_utc='2026-10-07T10:30:00+00:00',
                giveaway_snapshot_path=Path(tmp) / 'missing.json',
            )
            card = isolated['items'][0]
            self.assertNotIn('summary', card)
            self.assertEqual(card['description_status'], 'publication_quarantined')
            self.assertEqual(resilience.active_summary(qdoc)['category_counts'], {'description': 1})

    def test_status_workflow_has_independent_pages_wakeup(self):
        deploy = Path('.github/workflows/deploy-visual.yml').read_text(encoding='utf-8')
        self.assertIn('- "Build site current status"', deploy)
        # Visual publication now uses a verified direct dispatch, not an
        # unsupported fourth workflow_run hop. Status stays independent.
        self.assertNotIn('- "Build daily visual payload"', deploy)
        self.assertIn('inputs.visual_producer_run_id', deploy)
        self.assertIn('scripts/visual_deploy_dispatch.py', deploy)
        self.assertIn("TRIGGER_WORKFLOW: ${{ github.event.workflow_run.name }}", deploy)
        self.assertIn("Build site current status", deploy)
        self.assertIn("VISUAL_DEPLOY_SCOPE=status_only trigger=site_current_status", deploy)

    def test_missing_stable_visual_identity_is_global_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            visual = {'production_contract': {}, 'items': [{'title': 'No identity'}]}
            with self.assertRaises(RuntimeError):
                isolation.isolate_document(
                    visual,
                    quarantine_path=Path(tmp) / 'q.json',
                    observed_at_utc='2026-10-07T10:40:00+00:00',
                    giveaway_snapshot_path=Path(tmp) / 'missing.json',
                )


class DeepLiteSiteStatsTests(unittest.TestCase):
    def test_exact_current_lite_counts_and_stale_queue(self):
        from unittest.mock import patch
        import build_site_status as status
        source = {'contract': 'PROGRESSIVE-PASS2-WORK-V1',
                  'scope': {'deep_total_current_coverage_target': 5}}
        entries = {
            'a': {'fit_status': 'fit', 'accepted_at_utc': '2026-12-02T10:00:00Z'},
            'b': {'fit_status': 'not_fit', 'accepted_at_utc': '2026-12-02T10:01:00Z'},
            'c': {'fit_status': 'insufficient', 'accepted_at_utc': '2026-12-02T10:02:00Z'},
            'old': {'fit_status': 'fit'},
        }
        accepted = {k: (entries[k], {'family_id': k}) for k in ('a', 'b', 'c')}
        with patch.object(status.deep_lite, 'contract', return_value={'active': True}), \
             patch.object(status.deep_lite, 'state', return_value={'entries': entries}), \
             patch.object(status.deep_lite, 'accepted_current_index', return_value=accepted), \
             patch.object(status.deep_lite, 'load', side_effect=[
                 {'contract': status.deep_lite.WORK_CONTRACT, 'active': True,
                  'source_work_sha256': 'obsolete', 'items': [{'family_id': 'old'}]},
                 {'rejected': [{'reason': 'invalid or stale manual batch'}]}]):
            result = status.build_deep_lite_metrics(source)
        self.assertEqual(result['deep_lite_completed_count'], 2)
        self.assertEqual(result['deep_lite_accepted_count'], 3)
        self.assertEqual(result['deep_lite_remaining_count'], 3)
        self.assertIsNone(result['deep_lite_ready_count'])
        self.assertTrue(result['deep_lite_last_intake_stale_batch'])

    def test_empty_state_current_queue_is_not_legacy_completion(self):
        from unittest.mock import patch
        import build_site_status as status
        source = {'contract': 'PROGRESSIVE-PASS2-WORK-V1',
                  'scope': {'deep_total_current_coverage_target': 4,
                            'deep_authoritative_completed_count': 3}}
        work = {'contract': status.deep_lite.WORK_CONTRACT, 'active': True,
                'source_work_sha256': status.deep_lite.sha256(source),
                'eligible_backfill_sha256': status.deep_lite.sha256([]),
                'items': [{'family_id': 'a'}]}
        with patch.object(status.deep_lite, 'contract', return_value={'active': True}), \
             patch.object(status.deep_lite, 'state', return_value={'entries': {}}), \
             patch.object(status.deep_lite, '_current_v3_backfill', return_value=[]), \
             patch.object(status.deep_lite, 'load', side_effect=[work, {}]):
            result = status.build_deep_lite_metrics(source)
        self.assertEqual(result['deep_lite_completed_count'], 0)
        self.assertEqual(result['deep_lite_ready_count'], 1)
        self.assertTrue(result['deep_lite_queue_current'])
        self.assertIsNone(result['deep_lite_last_write_at_utc'])


class LitePublicationProjectionTests(unittest.TestCase):
    def test_status_projection_skips_unrelated_diagnostics_and_preserves_identity(self):
        from unittest.mock import patch
        import progressive_personalization as progressive
        rows = [
            {'family_id': 'game:1', 'family_type': 'base_game', 'taste_subject_key': 'App_1',
             'semantic_condition': {'base_appids': ['1']}},
            {'family_id': 'game:2', 'family_type': 'base_game', 'taste_subject_key': 'App_2',
             'semantic_condition': {'base_appids': ['2']}},
            {'family_id': 'game:3', 'family_type': 'base_game', 'taste_subject_key': 'App_3',
             'semantic_condition': {'base_appids': ['3']}},
            {'family_id': 'game:4', 'family_type': 'bundle', 'taste_subject_key': 'App_4',
             'semantic_condition': {'base_appids': ['4']}},
        ]
        bindings = {r['family_id']: {'appid': str(i), 'work_id': str(i)}
                    for i, r in enumerate(rows, 1)}
        queue = {r['family_id']: {'title': 'Game ' + str(i)} for i, r in enumerate(rows, 1)}
        history = {str(i): {'appid': str(i), 'title': 'Game ' + str(i), 'fit_status': 'fit'}
                   for i in range(1, 5)}
        history['3']['title'] = 'Different title'
        with patch.object(progressive, 'load_contract'), \
             patch.object(progressive.progressive_pass1, 'load_jsonl', return_value=[]), \
             patch.object(progressive.progressive_pass1, 'current_bindings',
                          return_value=({'semantic_generation_id': 'current'}, bindings, queue)), \
             patch.object(progressive.progressive_pass2, 'load_json', return_value={}), \
             patch.object(progressive.progressive_pass2, '_semantic_input', side_effect=lambda row: row), \
             patch.object(progressive.deep_lite, 'contract',
                          return_value={'active': True, 'publication_authority': {'enabled': True}}), \
             patch.object(progressive.deep_lite, 'accepted_current_index',
                          return_value={'2': ({'fit_status': 'not_fit'}, {})}), \
             patch.object(progressive.deep_lite_last_accepted, 'accepted_publication_index',
                          return_value=history), \
             patch.object(progressive, 'canonical_taste_entries', side_effect=AssertionError('unrelated cache')), \
             patch.object(progressive.progressive_pass2, 'current_dossier_binding',
                          side_effect=AssertionError('unrelated Dossier diagnostics')), \
             patch.object(progressive.progressive_pass2, 'load_state',
                          side_effect=AssertionError('unrelated legacy state')):
            result = progressive.build_lite_publication_index(rows, {})
            with self.assertRaisesRegex(ValueError, 'duplicate progressive family_id'):
                progressive.build_lite_publication_index(rows + rows[:1], {})
        self.assertEqual(result['game:1']['last_accepted_publication'], history['1'])
        self.assertIsNone(result['game:2']['last_accepted_publication'])
        self.assertIsNone(result['game:3']['last_accepted_publication'])
        self.assertIsNone(result['game:4']['last_accepted_publication'])


class DeepLiteCardPublicationTests(unittest.TestCase):
    def test_exact_lite_binding_and_explanation_are_not_v2(self):
        import grounded_negative_visual as negative
        from validate_card_explanations import validate_item
        item_id, dossier = 'a' * 64, 'b' * 64
        entry = {'semantic_source': 'deep_lite', 'verdict': 'INCLUDE',
                 'deep_lite_item_id': item_id, 'dossier_content_sha256': dossier,
                 'semantic_generation_id': 'current', 'deep_lite_fit_points': 45.0,
                 'deep_lite_positives': ['Динамичная смена задач.'],
                 'deep_lite_negatives': ['Однообразие отдельных эпизодов.'],
                 'deep_lite_nuances': [], 'deep_lite_placement_reason': 'Сопоставление.'}
        provenance = {'source': 'deep_lite_exact_accepted_one_pass',
                      'item_id': item_id, 'dossier_content_sha256': dossier}
        game = {'id': 'game:1', 'title': 'fixture',
                'analysis_semantic_source': 'deep_lite', 'analysis_semantic_generation_id': 'current',
                'analysis_state': 'analyzed_fit', 'analysis_resolution_pass': 'pass2',
                'pass2_attempted': True, 'deep_stage_state': 'completed', 'deep_stage_outcome': 'fit',
                'effective_analysis_source': 'deep', 'deep_lite_fit_points': 45.0,
                'deep_lite': {'item_id': item_id, 'dossier_content_sha256': dossier, 'fit_status': 'fit',
                              'fit_points': 45.0, 'positives': entry['deep_lite_positives'],
                              'negatives': entry['deep_lite_negatives'], 'nuances': [],
                              'placement_reason': 'Сопоставление.'},
                'why_fit': entry['deep_lite_positives'],
                'why_fit_status': {'has_described_fit': True, 'grounding': 'grounded'},
                'why_fit_provenance': [provenance],
                'cautions': entry['deep_lite_negatives'], 'caution_provenance': [provenance]}
        self.assertTrue(negative.has_current_personalized_binding(game, {}, entry))
        self.assertEqual(validate_item(game), [])
        self.assertFalse(negative.has_current_personalized_binding(game, {'status': 'cache_hit'}, {}))
        tampered = copy.deepcopy(game)
        tampered['deep_lite']['dossier_content_sha256'] = 'c' * 64
        self.assertFalse(negative.has_current_personalized_binding(tampered, {}, entry))
        self.assertTrue(validate_item(tampered))
        tampered = copy.deepcopy(game)
        tampered['why_fit'] = ['Другой текст.']
        self.assertTrue(validate_item(tampered))



class VerifiedSiteStatusWriteTests(unittest.TestCase):
    def test_exact_readback_and_source_drift_fail_closed(self):
        import json
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        import build_site_status_verified as verified
        doc = {
            'source_bindings': {'source': 'bound'},
            'source_snapshot_parent_commit_sha': 'a' * 40,
            'generated_at_utc': '2026-12-11T04:12:05+00:00',
            'processing_status': {'deep_authoritative_completed_count': 0},
        }
        raw = (json.dumps(doc, ensure_ascii=False, indent=2) + '\n').encode('utf-8')
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'status.json'
            out.write_bytes(raw)
            with patch.object(verified.status, 'OUT', out), \
                 patch.object(verified.status, 'write_current', return_value=doc) as writer, \
                 patch.object(verified.status, 'source_bindings', return_value=doc['source_bindings']) as bindings, \
                 patch.object(verified.subprocess, 'check_output', return_value='a' * 40 + '\n') as head:
                self.assertEqual(verified.write_verified_current(), doc)
                writer.assert_called_once_with()
                bindings.assert_called_once_with()
                out.write_bytes(raw + b' ')
                with self.assertRaisesRegex(RuntimeError, 'persisted bytes'):
                    verified.write_verified_current()
                out.write_bytes(raw)
                bindings.return_value = {'source': 'changed'}
                with self.assertRaisesRegex(RuntimeError, 'source binding changed'):
                    verified.write_verified_current()
                bindings.return_value = doc['source_bindings']
                head.return_value = 'b' * 40 + '\n'
                with self.assertRaisesRegex(RuntimeError, 'checkout changed'):
                    verified.write_verified_current()
                out.unlink()
                with self.assertRaises(FileNotFoundError):
                    verified.write_verified_current()

class SingleProjectionTests(unittest.TestCase):
    def test_combined_media_reuses_producer_index(self):
        from unittest.mock import patch
        import build_final_visual_payload as producer
        import normalize_visual_media_urls as media
        marker = {'verified': object()}
        private = [{'id': 'game:3'}]
        with patch.object(producer, 'main', return_value=(marker, private)), patch.object(media, 'main') as finalizer:
            media.build_and_finalize()
            finalizer.assert_called_once_with(state_index=marker, private_projection=private)

    def test_private_bundle_binding_is_exact_and_never_standalone(self):
        from grounded_negative_visual import private_bundle_binding_matches
        expected = {'id': 'game:3', 'family_type': 'base_game', 'base_appids': ['3'],
                    'bundle_only_analysis': True, 'bundle_member_offer_ids': ['Bundle_20'],
                    'personal_score': 49, 'deep_lite': {'item_id': 'accepted'}}
        offer = {'offer_id': 'Bundle_20', 'anchor_family_id': 'game:3',
                 'content_inventory': [{'appid': '2', 'app_type': 'game'},
                                       {'appid': '3', 'app_type': 'game', 'accepted_personal_score': 49}]}
        sealed = dict(expected, purchase_v3=offer)
        self.assertTrue(private_bundle_binding_matches(copy.deepcopy(sealed), expected, sealed))
        self.assertFalse(private_bundle_binding_matches(sealed, None, sealed))
        bad = copy.deepcopy(sealed)
        bad['deep_lite']['item_id'] = 'wrong'
        self.assertFalse(private_bundle_binding_matches(bad, expected, sealed))
        bad = copy.deepcopy(sealed)
        bad['purchase_v3']['offer_id'] = 'App_3'
        self.assertFalse(private_bundle_binding_matches(bad, expected, bad))
        bad = copy.deepcopy(sealed)
        bad['purchase_v3']['content_inventory'] = bad['purchase_v3']['content_inventory'][1:]
        self.assertFalse(private_bundle_binding_matches(bad, expected, bad))

    def test_v3_capped_bundle_anchor_preserves_full_scope_and_offer_counts(self):
        from unittest.mock import patch
        import grounded_negative_visual as negative
        import purchase_v3_publication as pub
        import progressive_personalization as progressive
        ordinary = [{'id': f'game:{i}', 'analysis_state': 'not_analyzed',
                     'priority_rank': i} for i in range(1, 100)]
        private = {'id': 'game:100', 'family_type': 'base_game',
                   'base_appids': ['100'], 'bundle_only_analysis': True,
                   'bundle_member_offer_ids': ['Bundle_20'], 'personal_score': 49,
                   'deep_lite': {'item_id': 'accepted'}, 'analysis_state': 'analyzed_fit'}
        card = dict(private, priority_rank=100, purchase_v3={
            'offer_id': 'Bundle_20', 'anchor_family_id': 'game:100',
            'content_inventory': [{'appid': '101', 'app_type': 'game'},
                                  {'appid': '100', 'app_type': 'game',
                                   'accepted_personal_score': 49}]})
        cards = ordinary + [card]
        counts = {'normal_visible_count': 590, 'total_current_candidates': 603,
                  'ranked_internal_paid_offer_count': 591, 'visible_paid_offer_count': 100,
                  'hidden_below_visible_line_count': 491}
        doc = {'items': copy.deepcopy(cards), 'processing_status': copy.deepcopy(counts),
               'purchase_ranking_authority': pub.RANKING_AUTHORITY,
               'purchase_v3_status': {'status': 'available'},
               'visible_paid_publication': {'visible_count': 100,
                                            'internal_family_projection_count': 100}}
        with patch.object(pub, 'verified_diagnostic_cards', return_value=cards), \
             patch.object(progressive, 'validate_processing_status') as validate, \
             patch.object(progressive, 'stamp_processing_status', side_effect=AssertionError('post-cap restamp')), \
             patch.object(progressive, 'apply_progressive_order', side_effect=AssertionError('legacy rerank')):
            stats = negative.apply_to_document(doc, contexts={}, taste_entries={},
                projections={}, state_index={}, private_projection=[private])
            self.assertEqual(stats['visible_item_count'], 100)
            self.assertEqual(doc['processing_status'], counts)
            self.assertEqual(doc['items'][-1]['purchase_v3']['offer_id'], 'Bundle_20')
            validate.assert_called_once_with(counts)
            # A corrupted private anchor must never survive by adjusting counts.
            doc['items'][-1]['deep_lite']['item_id'] = 'wrong'
            stats = negative.apply_to_document(doc, contexts={}, taste_entries={},
                projections={}, state_index={}, private_projection=[private])
            self.assertEqual(stats['isolated_binding_count'], 1)
            self.assertEqual(doc['purchase_v3_status']['status'], 'unavailable')
            self.assertEqual(doc['items'], [])
            self.assertEqual(doc['processing_status']['visible_paid_offer_count'], 0)
            self.assertEqual(doc['processing_status']['normal_visible_count'], 590)

    def test_lite_arithmetic_rejects_bad_counts(self):
        from unittest.mock import patch
        import build_site_status as status
        row = dict(deep_lite_active=True, deep_lite_total_current_scope=5,
                   deep_lite_accepted_count=3, deep_lite_completed_count=2,
                   deep_lite_fit_count=1, deep_lite_not_fit_count=1,
                   deep_lite_insufficient_count=1, deep_lite_remaining_count=3,
                   deep_lite_not_analyzed_count=2, deep_lite_queue_current=True,
                   deep_lite_ready_count=2)
        with patch.object(status.deep_lite, 'contract', return_value={'active': True}):
            status.validate_lite_arithmetic(row)
            row['deep_lite_completed_count'] = 3
            with self.assertRaisesRegex(RuntimeError, 'arithmetic mismatch'):
                status.validate_lite_arithmetic(row)


class UniqueGameStatisticsTests(unittest.TestCase):
    def test_frozen_real_identity_census(self):
        import json
        import subprocess
        from datetime import datetime
        from build_site_status import _unique_game_scope
        from bundle_member_analysis import live_members
        base = '16cc134913c8eb97f940a1ed5e34b1f8dbc493e9'
        def read(path):
            return subprocess.check_output(['git', 'show', base + ':' + path], text=True)
        prefix = 'data/production/pre_ai/'
        queue = [json.loads(line) for line in read(prefix + 'chatgpt_taste_queue.jsonl').splitlines() if line]
        work = json.loads(read(prefix + 'progressive_pass2_work.json'))
        dossier = json.loads(read(prefix + 'taste_steam_review_dossier_work.json'))
        live = live_members(work['analysis_bundle_members'], datetime.fromisoformat('2026-12-12T21:17:56+00:00'))
        scope, direct, unresolved, excluded = _unique_game_scope(
            {row['family_id']: row for row in queue}, live)
        self.assertEqual((len(scope), len(direct), len(live), unresolved, excluded),
                         (1149, 596, 824, 12, 0))
        daily = set(dossier['ordered_appids'])
        self.assertEqual(len(daily), 1175)
        self.assertFalse(scope - daily)
        self.assertEqual(daily - scope, set('2500 11200 40950 40980 223470 401680 425210 707030 824270 1057180 1136160 1200230 1295220 1329540 1359980 1394960 1506620 1689190 2479290 2688780 2731330 2881660 3017330 3126530 3163790 5034850'.split()))
        # Same actual frozen producer observation, later read clock. All
        # 1516 routes have the same timestamp; the current 30h freshness
        # policy, not a new exclusion, removes private work at this point.
        observations = [route['observed_at_utc'] for member in work['analysis_bundle_members'].values()
                        for route in member['offer_observations'].values()]
        self.assertEqual(len(observations), 1516)
        self.assertEqual(set(observations), {'2026-12-12T10:37:05.194067+00:00'})
        stale_live = live_members(work['analysis_bundle_members'], datetime.fromisoformat('2026-12-13T16:37:05.194068+00:00'))
        self.assertEqual(stale_live, {})
        self.assertEqual(_unique_game_scope({r['family_id']: r for r in queue}, stale_live)[0],
                         scope - (set(live) - {t[0] for t in direct.values()}))
        self.assertEqual(len(_unique_game_scope({r['family_id']: r for r in queue}, stale_live)[0]), 596)

        # Always replay the exact source parent recorded by the historical
        # status. The PR checkout may contain generated or refreshed files,
        # or a different history head. Never skip the numerator regression
        # on that account. Overlay only the candidate status projection;
        # everything else (including original receipt history) stays pinned.
        import os
        import shutil
        import build_site_status as status
        frozen_status = json.loads(read('data/production/site/current_status.json'))
        expected = frozen_status['source_bindings']
        pin = frozen_status['source_snapshot_parent_commit_sha']
        self.assertEqual(pin, '8f10a420b158d4d3ed066440a7f8fbaebf88950e')
        program = r'''
import json
import subprocess
import sys
from datetime import datetime
import build_site_status as status

expected = json.load(sys.stdin)
before = status.source_bindings()
keys = [k for k in expected if k.startswith(('deep_lite_', 'dossier_v3_', 'progressive_pass2_'))]
differences = {k: (expected[k], before.get(k)) for k in keys if before.get(k) != expected[k]}
assert not differences, ('frozen input binding mismatch', differences)
subprocess.run(['git', 'diff', '--exit-code', 'HEAD', '--', 'data'], check=True)
work = status.load_json(status.progressive_pass2.WORK)
metrics = status.build_deep_lite_metrics(work, at=datetime.fromisoformat('2026-12-12T21:17:56+00:00'))
status.validate_lite_arithmetic(metrics)
game = metrics['deep_lite_game_statistics']
assert game['state'] == 'available', game
assert game['total_current_scope'] == 1149, game
assert game['unresolved_offer_count'] == 12, game
legacy_keys = ('total_current_scope', 'fit_count', 'not_fit_count', 'completed_count', 'remaining_count')
legacy = tuple(metrics['deep_lite_'+k] for k in legacy_keys)
assert legacy == (1166, 693, 22, 715, 451), (legacy, game)
assert before == status.source_bindings(), 'projection changed source bindings'
subprocess.run(['git', 'diff', '--exit-code', 'HEAD', '--', 'data'], check=True)
print('FROZEN_UNIQUE_GAME_STATISTICS=' + json.dumps(game, sort_keys=True), flush=True)
'''
        with tempfile.TemporaryDirectory() as tmp:
            checkout = Path(tmp) / 'frozen'
            subprocess.run(['git', 'worktree', 'add', '--detach', str(checkout), pin], check=True)
            try:
                shutil.copyfile(Path(status.__file__), checkout / 'scripts/build_site_status.py')
                # Overlay the new reader's dependency, but retain the frozen
                # historical policy and all original source/data bindings.
                shutil.copyfile(Path(status.deep_lite.__file__), checkout / 'scripts/deep_lite.py')
                subprocess.run(['python', '-c', program], cwd=checkout, input=json.dumps(expected),
                               text=True, check=True, env={**os.environ, 'PYTHONPATH': 'scripts'})
            finally:
                subprocess.run(['git', 'worktree', 'remove', '--force', str(checkout)], check=True)


if __name__ == '__main__':
    unittest.main()

"""Boundary and evidence-preservation checks for current freshness."""
import unittest
from datetime import datetime, timedelta, timezone

from bundle_member_analysis import live_members, continuous_bundle_relevance
from dossier_review_category import observations, HISTORICAL_MAX_AGE, CategoryHistory
from unittest.mock import patch
import json


class FreshnessBoundary(unittest.TestCase):
    def test_bundle_routes(self):
        start = datetime(2026, 12, 28, 20, 48, tzinfo=timezone.utc)
        row = {'3170': {'offer_observations': {'Sub_39993': {
            'observed_at_utc': start.isoformat(),
            'end_utc': (start + timedelta(days=2)).isoformat()}}}}
        for age in (timedelta(hours=18, seconds=1), timedelta(hours=30)):
            self.assertIn('3170', live_members(row, start + age))
        self.assertNotIn('3170', live_members(row, start + timedelta(hours=30, microseconds=1)))
        row['3170']['offer_observations']['Sub_39993']['end_utc'] = (start + timedelta(hours=20)).isoformat()
        self.assertNotIn('3170', live_members(row, start + timedelta(hours=20)))
        self.assertNotIn('3170', live_members(row, start - timedelta(seconds=1)))

    def test_continuity_keeps_expiry_and_30h_bound(self):
        start = datetime(2026, 12, 28, 1, tzinfo=timezone.utc)
        def snapshot(at, end):
            return {'3170': {'offer_observations': {'Sub_39993': {
                'observed_at_utc': at.isoformat(), 'end_utc': end.isoformat()}}}}
        old = snapshot(start, start + timedelta(days=3))
        current_time = start + timedelta(hours=25)
        current = snapshot(current_time, start + timedelta(days=3))
        accepted = start + timedelta(hours=19)
        self.assertIsNotNone(continuous_bundle_relevance('3170', accepted, current,
                             [(start, old)], current_time + timedelta(hours=1)))
        late = snapshot(start + timedelta(hours=32), start + timedelta(days=3))
        self.assertIsNone(continuous_bundle_relevance('3170', start + timedelta(hours=31),
                          late, [(start, old)], start + timedelta(hours=33)))

    def test_review_current_and_historical(self):
        start = datetime(2026, 12, 28, 20, 48, tzinfo=timezone.utc)
        stamp = start.isoformat()
        row = {'source_updated_at_utc': stamp, 'native_review_observations': {'3170': {
            'appid': '3170', 'source': 'storebrowse_summary_filtered', 'review_score': 8,
            'review_count': 500, 'observed_at_utc': stamp}}}
        for age in (timedelta(hours=18, seconds=1), timedelta(hours=30)):
            self.assertIn('3170', observations(row, at=start + age, commit='fixture'))
        self.assertFalse(observations(row, at=start + timedelta(hours=30, microseconds=1), commit='fixture'))
        self.assertFalse(observations(row, at=start - timedelta(seconds=1), commit='fixture'))
        self.assertFalse(observations(row, at=start + timedelta(hours=19), commit='fixture', max_age=HISTORICAL_MAX_AGE))

    def test_policy_blob_transition_is_exact(self):
        import subprocess
        from pathlib import Path
        from policy_binding_compatibility import (policy_binding_matches,
            OLD_QA_POLICY_BLOB, NEW_QA_POLICY_BLOB)
        old = subprocess.check_output(['git', 'cat-file', 'blob', OLD_QA_POLICY_BLOB])
        new = Path('config/mailing_policy.json').read_bytes()
        self.assertEqual(old.replace(b'"maximum_snapshot_age_hours": 18',
                                     b'"maximum_snapshot_age_hours": 30'), new)
        self.assertEqual(subprocess.check_output(['git', 'hash-object', '--stdin'], input=new).decode().strip(), NEW_QA_POLICY_BLOB)
        self.assertTrue(policy_binding_matches(OLD_QA_POLICY_BLOB, NEW_QA_POLICY_BLOB))
        self.assertTrue(policy_binding_matches(NEW_QA_POLICY_BLOB, NEW_QA_POLICY_BLOB))
        self.assertFalse(policy_binding_matches(NEW_QA_POLICY_BLOB, OLD_QA_POLICY_BLOB))
        self.assertFalse(policy_binding_matches('0' * 40, NEW_QA_POLICY_BLOB))
        self.assertFalse(policy_binding_matches(None, NEW_QA_POLICY_BLOB))

    def test_assignment_uses_issuance_policy_not_current_policy(self):
        start = datetime(2026, 12, 28, 20, 48, tzinfo=timezone.utc)
        seen = start.isoformat()
        index = {'source_updated_at_utc': seen, 'native_review_observations': {'3170': {
            'appid': '3170', 'source': 'storebrowse_summary_filtered', 'review_score': 8,
            'review_count': 500, 'observed_at_utc': seen}}}
        authority = 'a' * 40
        history = object.__new__(CategoryHistory)
        history.head = authority
        history.root = '.'
        history.conflicts = set()
        receipt = {'original_issuance': {'pin': authority,
                    'issued_at_utc': (start + timedelta(hours=19)).isoformat()},
                   'snapshot_id': 'snap'}
        def fake_git(*args):
            target = args[-1]
            if target.endswith('taste_steam_review_dossier_work.json'):
                value = {'snapshot_id': 'snap'}
            elif target.endswith('index.json'):
                value = index
            elif target.endswith('dossier_v3_canonical_contract.json'):
                value = {'source_authority': {'review_category_evidence':
                         {'maximum_observation_age_hours': issuance_hours}}}
            else:
                raise AssertionError(args)
            return json.dumps(value).encode()
        history.git = fake_git
        with patch('dossier_review_category.subprocess.run') as run:
            run.return_value.returncode = 0
            issuance_hours = 18
            self.assertIsNone(history.original('3170', receipt, start + timedelta(hours=20)))
            issuance_hours = 30
            self.assertEqual(history.original('3170', receipt, start + timedelta(hours=20))['review_score'], 8)
            issuance_hours = 99
            self.assertIsNone(history.original('3170', receipt, start + timedelta(hours=20)))


if __name__ == '__main__':
    unittest.main()

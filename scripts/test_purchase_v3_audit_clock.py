"""Test-only clock for real-response V3 parity on an immutable discovery scope.

Prices are captured at wall time; the historical source-relative clock is used
only in the isolated comparison and must never be treated as price history.
"""
from datetime import datetime, time, timedelta, timezone
import unittest
import hashlib
import json
from purchase_offer_model_v3_shadow import timestamp

from discovery_freshness import (
    MAX_DISCOVERY_AGE_HOURS, PRODUCTION_CYCLE_TZ, assess_discovery_freshness,
    require_fresh_discovery,
)


def choose_audit_clock(manifest, shortlist, mailing, wall_clock):
    if wall_clock.tzinfo is None:
        raise ValueError('audit wall clock must be timezone-aware')
    source = datetime.fromisoformat(mailing['source_updated_at_utc'])
    if source.tzinfo is None:
        raise ValueError('discovery source must be timezone-aware')
    next_day = source.astimezone(PRODUCTION_CYCLE_TZ).date() + timedelta(days=1)
    cycle_end = datetime.combine(next_day, time.min, tzinfo=PRODUCTION_CYCLE_TZ)
    deadline = min(source + timedelta(hours=MAX_DISCOVERY_AGE_HOURS),
                   cycle_end - timedelta(microseconds=1))
    clock = min(wall_clock, deadline).astimezone(timezone.utc)
    # Only elapsed time may be corrected for this isolated audit. Incomplete,
    # mismatched or future discovery evidence must still fail closed.
    require_fresh_discovery(manifest, shortlist, mailing, clock)
    if clock < wall_clock:
        if assess_discovery_freshness(manifest, shortlist, mailing, wall_clock)['fresh']:
            raise AssertionError('unexpected clock adjustment for fresh input')
    return clock


def audit_digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(',', ':')).encode('utf-8')).hexdigest()


def validate_isolated_joint(artifact, *, documents, scope, public, personal,
                            payload, owner, preview, frozen_clock):
    """Validate CI-only parity evidence; never authorize a historical replay."""
    clock = timestamp(artifact.get('clock'))
    wall = timestamp(artifact.get('wall_clock'))
    start = timestamp(artifact.get('capture_started_at_utc'))
    end = timestamp(artifact.get('capture_completed_at_utc'))
    if (artifact.get('clock_semantics') != 'isolated_simulation_not_historical_price_evidence'
            or artifact.get('publication_allowed') is not False
            or not all((clock, wall, start, end))
            or not clock <= wall <= start <= end
            or frozen_clock > start
            or choose_audit_clock(*documents, wall) != clock):
        raise ValueError('invalid isolated joint clock')
    source = scope['source']
    if (artifact.get('scope_sha256') != audit_digest(scope)
            or source != documents[2]['source_updated_at_utc']
            or source != payload['source_mailing_updated_at_utc']
            or artifact.get('source') != source
            or any(timestamp(d.get('observed_at_utc')) != clock for d in (public, personal))
            or any(artifact.get(k + '_sha256') != audit_digest(v)
                   for k, v in (('public', public), ('personal', personal),
                                ('payload', payload), ('owner', owner), ('preview', preview)))):
        raise ValueError('invalid isolated joint input binding')
    scenario = artifact.get('scenario')
    if (not isinstance(scenario, dict)
            or artifact.get('scenario_sha256') != audit_digest(scenario)
            or scenario.get('source_mailing_updated_at_utc') != source
            or timestamp(scenario.get('as_of')) != clock
            or timestamp(scenario.get('semantic_snapshot_at_utc')) != clock
            or scenario.get('commercial_scenario') != 'current_live_conditional'
            or scenario.get('activation_ready') is not False
            or scenario.get('not_frozen_replay_evidence') is not True
            or scenario.get('fx_rate_from_frozen_payload') != payload['fx_binding']['kzt_per_rub']
            or preview.get('mode') != 'inactive_purchase_ranking_preview'
            or preview.get('publication_allowed') is not False
            or preview.get('source_mailing_updated_at_utc') != source
            or timestamp(preview.get('commercial_observed_at_utc')) != clock
            or timestamp(preview.get('semantic_snapshot_at_utc')) != clock
            or preview.get('item_count') != 100
            or len(preview.get('items', [])) != 100
            or len(scenario.get('new_conditional_top100', [])) != 100
            or scenario.get('old_full_scope_count', 0) <= 100):
        raise ValueError('invalid isolated joint scenario')
    return scenario


class AuditClockTest(unittest.TestCase):
    def documents(self, source):
        stamp = source.isoformat()
        return (
            {'updated_at_utc': stamp, 'complete': True, 'shortlist_items': 100},
            {'source_updated_at_utc': stamp, 'source_complete': True, 'item_count': 100},
            {'source_updated_at_utc': stamp, 'source_complete': True,
             'manifest_complete': True, 'item_count': 100, 'source_item_count': 100},
        )

    def test_exact_failing_source_after_18_hours(self):
        source = datetime.fromisoformat('2026-12-14T20:16:32.690579+00:00')
        wall = datetime.fromisoformat('2026-12-15T19:29:17.373666+00:00')
        docs = self.documents(source)
        clock = choose_audit_clock(*docs, wall)
        self.assertEqual(clock, source + timedelta(hours=18))
        self.assertTrue(require_fresh_discovery(*docs, clock)['fresh'])
        with self.assertRaises(RuntimeError):
            require_fresh_discovery(*docs, wall)

    def test_joint_clock_before_frozen_visual_is_separate_evidence(self):
        source = datetime.fromisoformat('2026-12-23T20:45:01.284042+00:00')
        frozen = datetime.fromisoformat('2026-12-24T17:56:37.857686+00:00')
        wall = datetime.fromisoformat('2026-12-24T18:40:00+00:00')
        docs = self.documents(source)
        clock = choose_audit_clock(*docs, wall)
        self.assertLess(clock, frozen)
        stamp = clock.isoformat()
        scope = {'source': source.isoformat(), 'appids': ['1']}
        payload = {'source_mailing_updated_at_utc': scope['source'],
                   'fx_binding': {'kzt_per_rub': 6}}
        public = {'observed_at_utc': stamp}
        personal = {'observed_at_utc': stamp}
        owner = {'owned': ['2']}
        preview = {'mode': 'inactive_purchase_ranking_preview', 'publication_allowed': False,
                   'source_mailing_updated_at_utc': scope['source'], 'commercial_observed_at_utc': stamp,
                   'semantic_snapshot_at_utc': stamp, 'item_count': 100, 'items': list(range(100))}
        scenario = {'source_mailing_updated_at_utc': scope['source'], 'as_of': stamp,
                    'semantic_snapshot_at_utc': stamp, 'commercial_scenario': 'current_live_conditional',
                    'activation_ready': False, 'not_frozen_replay_evidence': True,
                    'fx_rate_from_frozen_payload': 6, 'old_full_scope_count': 101,
                    'new_conditional_top100': list(range(100))}
        artifact = {'clock': stamp, 'wall_clock': wall.isoformat(),
                    'capture_started_at_utc': wall.isoformat(),
                    'capture_completed_at_utc': (wall + timedelta(minutes=5)).isoformat(),
                    'clock_semantics': 'isolated_simulation_not_historical_price_evidence',
                    'publication_allowed': False, 'source': scope['source'], 'scenario': scenario}
        for k, v in (('scope', scope), ('payload', payload), ('public', public),
                     ('personal', personal), ('owner', owner), ('scenario', scenario), ('preview', preview)):
            artifact[k + '_sha256'] = audit_digest(v)
        kwargs = dict(documents=docs, scope=scope, public=public, personal=personal,
                      payload=payload, owner=owner, preview=preview, frozen_clock=frozen)
        self.assertEqual(validate_isolated_joint(artifact, **kwargs), scenario)
        for key, bad in (('clock', wall.isoformat()), ('publication_allowed', True),
                         ('source', 'other'), ('scope_sha256', 'wrong'), ('scenario_sha256', 'wrong'),
                         ('capture_completed_at_utc', stamp), ('clock_semantics', 'historical')):
            with self.subTest(key=key), self.assertRaises((ValueError, RuntimeError)):
                validate_isolated_joint({**artifact, key: bad}, **kwargs)
        for key, bad in (('public', {'observed_at_utc': wall.isoformat()}),
                         ('owner', {}), ('preview', {})):
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate_isolated_joint(artifact, **{**kwargs, key: bad})
        with self.assertRaises(RuntimeError):
            require_fresh_discovery(*docs, wall)

    def test_fresh_wall_clock_is_preserved(self):
        source = datetime(2026, 12, 14, 20, tzinfo=timezone.utc)
        wall = source + timedelta(minutes=5)
        self.assertEqual(choose_audit_clock(*self.documents(source), wall), wall)

    def test_earlier_same_cycle_limit(self):
        source = datetime(2026, 12, 15, 17, tzinfo=timezone.utc)
        wall = source + timedelta(hours=10)
        docs = self.documents(source)
        clock = choose_audit_clock(*docs, wall)
        self.assertEqual(clock, datetime(2026, 12, 15, 19, 59, 59, 999999,
                                         tzinfo=timezone.utc))
        self.assertTrue(require_fresh_discovery(*docs, clock)['fresh'])
        with self.assertRaises(RuntimeError):
            require_fresh_discovery(*docs, wall)

    def test_invalid_inputs_still_fail(self):
        source = datetime(2026, 12, 14, 20, tzinfo=timezone.utc)
        wall = source + timedelta(days=2)
        docs = self.documents(source)
        docs[0]['complete'] = False
        with self.assertRaises(RuntimeError):
            choose_audit_clock(*docs, wall)
        docs = self.documents(source)
        docs[1]['source_updated_at_utc'] = wall.isoformat()
        with self.assertRaises(RuntimeError):
            choose_audit_clock(*docs, wall)
        docs = self.documents(source)
        docs[2]['source_item_count'] = 99
        with self.assertRaises(RuntimeError):
            choose_audit_clock(*docs, wall)
        with self.assertRaises(RuntimeError):
            choose_audit_clock(*self.documents(source), source - timedelta(seconds=1))


if __name__ == '__main__':
    unittest.main()

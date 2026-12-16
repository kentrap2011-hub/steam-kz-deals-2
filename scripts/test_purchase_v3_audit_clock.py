"""Test-only clock for real-response V3 parity on an immutable discovery scope.

Prices are captured at wall time; the historical source-relative clock is used
only in the isolated comparison and must never be treated as price history.
"""
from datetime import datetime, time, timedelta, timezone
import unittest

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

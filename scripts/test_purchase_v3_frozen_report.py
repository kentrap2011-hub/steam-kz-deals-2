"""Regression tests for the CI-only frozen report handoff."""
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from replay_purchase_offer_model_v3_shadow import frozen_report_binding, load_frozen_report


class FrozenReportTests(unittest.TestCase):
    def test_exact_binding_and_rejection(self):
        with tempfile.TemporaryDirectory() as td:
            top = Path(td)
            root = top / 'repo'
            root.mkdir()
            args = SimpleNamespace(
                evidence=root / 'evidence.json', archive_history=top / 'archive.json',
                owner_snapshot=root / 'owner.json', frozen_report=top / 'historical.json')
            for path in (args.evidence, args.archive_history, args.owner_snapshot):
                path.write_text('{}')
            clock = datetime(2026, 12, 28, tzinfo=timezone.utc)
            output = top / 'final.json'
            with patch('replay_purchase_offer_model_v3_shadow.subprocess.check_output',
                       return_value='exact-checkout\n'):
                report = {'as_of': clock.isoformat(), 'full_scope_rebuilt': True,
                          'old_full_scope_count': 123, 'current_ownership_scenario': {},
                          'published_scope_exact': False,
                          '_ci_frozen_report_binding': frozen_report_binding(args, clock)}
                def put(value):
                    args.frozen_report.write_text(json.dumps(value))
                put(report)
                self.assertEqual(load_frozen_report(args, root, output, clock),
                                 {k:v for k,v in report.items() if k != '_ci_frozen_report_binding'})
                for changed in (
                    {'full_scope_rebuilt': False}, {'old_full_scope_count': 0},
                    {'isolated_joint_scenario': {}}, {'later_public_corroboration': {}},
                    {'_ci_frozen_report_binding': None}):
                    put({**report, **changed})
                    with self.assertRaises(SystemExit):
                        load_frozen_report(args, root, output, clock)
                put(report)
                with self.assertRaises(SystemExit):
                    load_frozen_report(args, root, output, clock + timedelta(seconds=1))
                for path in (args.evidence, args.archive_history, args.owner_snapshot):
                    path.write_text('{"changed":true}')
                    with self.assertRaises(SystemExit):
                        load_frozen_report(args, root, output, clock)
                    path.write_text('{}')
                with patch('replay_purchase_offer_model_v3_shadow.subprocess.check_output',
                           return_value='other-checkout\n'), self.assertRaises(SystemExit):
                    load_frozen_report(args, root, output, clock)
                with self.assertRaises(SystemExit):
                    load_frozen_report(args, root, args.frozen_report, clock)
                args.frozen_report = root / 'not-runner-local.json'
                put(report)
                with self.assertRaises(SystemExit):
                    load_frozen_report(args, root, output, clock)


if __name__ == '__main__':
    unittest.main()

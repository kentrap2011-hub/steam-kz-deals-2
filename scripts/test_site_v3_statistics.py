#!/usr/bin/env python3
"""Narrow regression for accepted V3 counts and current snapshot isolation."""
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

import site_v3_statistics as stats


CURRENT = "a" * 64
OLD = "b" * 64
DATE = "2026-12-01T12:50:00+00:00"


def manifest():
    items = [{"appid": str(n), "title": f"Game {n}"} for n in range(1, 6)]
    return {
        "snapshot_id": CURRENT,
        "eligible_scope_count": 5,
        "items": items,
        "prepared_required_items": items,
    }


def save(root, appid, snapshot, when=DATE):
    name = f"App_{appid}--{snapshot}.json"
    doc = {"appid": appid, "generated_at_utc": when, "title": f"Game {appid}"}
    for path in (stats.v3.STORE, stats.v3.RECEIPTS):
        dest = root / path / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps(doc), encoding="utf-8")


class V3CurrentStatsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.enabled = patch.object(stats.v3, "enabled", return_value=True)
        self.manifest = patch.object(stats.v3, "_current_manifest", return_value=(manifest(), "hash"))
        self.verified = patch.object(
            stats.v3, "inspect_accepted",
            side_effect=lambda record, **kwargs: {
                "receipt": {"generated_at_utc": record["doc"]["generated_at_utc"]}
            },
        )
        for p in (self.enabled, self.manifest, self.verified):
            p.start()
            self.addCleanup(p.stop)

    def test_only_exact_current_snapshot_counts_as_current(self):
        save(self.root, "1", CURRENT)
        save(self.root, "2", CURRENT)
        save(self.root, "3", OLD)
        result = stats.build(self.root, now=datetime(2026, 12, 1, 13, tzinfo=timezone.utc))
        self.assertEqual(result["dossier_v3_current_snapshot_id"], CURRENT)
        self.assertEqual(result["dossier_v3_current_total"], 5)
        self.assertEqual(result["dossier_v3_current_accepted_count"], 2)
        self.assertEqual(result["dossier_v3_current_pending_count"], 3)
        self.assertEqual(result["dossier_v3_other_snapshots_accepted_count"], 1)
        self.assertEqual(result["dossier_v3_all_snapshots_accepted_count"], 3)
        self.assertEqual(result["dossier_v3_last_current_accept_at_utc"], DATE)

    def test_missing_receipt_fails_closed(self):
        save(self.root, "1", CURRENT)
        (self.root / stats.v3.RECEIPTS / f"App_1--{CURRENT}.json").unlink()
        with self.assertRaisesRegex(ValueError, "inventory"):
            stats.build(self.root)

    def test_unissued_current_appid_fails_closed(self):
        save(self.root, "9", CURRENT)
        with self.assertRaisesRegex(ValueError, "unissued"):
            stats.build(self.root)

    def test_rejected_git_provenance_never_counts(self):
        save(self.root, "1", CURRENT)
        with patch.object(stats.v3, "inspect_accepted", side_effect=ValueError("bad provenance")):
            with self.assertRaisesRegex(ValueError, "provenance"):
                stats.build(self.root)

    def test_disabled_does_not_invent_zero_results(self):
        with patch.object(stats.v3, "enabled", return_value=False):
            self.assertEqual(stats.build(self.root), {"dossier_v3_observability": "disabled"})


if __name__ == "__main__":
    unittest.main()

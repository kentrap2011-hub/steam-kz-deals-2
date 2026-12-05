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


class ManualProgressTests(unittest.TestCase):
    def projection(self, counts):
        rows = [{"appid": str(n), "reason": reason}
                for reason in ("refresh_required", "missing_dossier")
                for n in range(sum(counts.get(k, 0) for k in ("refresh_required", "missing_dossier")
                                   if k < reason),
                               sum(counts.get(k, 0) for k in ("refresh_required", "missing_dossier")
                                   if k <= reason))]
        return {"schema": "DOSSIER-V3-MANUAL-WORK-V1", "owner": "github_control_plane",
                "snapshot_id": CURRENT, "source_manifest_blob_sha": "blob",
                "source_required_count": sum(counts.values()), "counts": counts,
                "status": "work_required" if rows else "scope_exhausted",
                "work_count": len(rows), "ordered_items": rows}

    def summarize(self, queue, accepted=0, today=0):
        return stats.manual_progress(queue, snapshot=CURRENT, manifest_blob="blob",
                                     required_count=queue["source_required_count"],
                                     accepted_count=accepted, accepted_today=today)

    def test_owner_example(self):
        q = self.projection({"accepted_current_snapshot": 12, "fresh_v3": 260,
                             "refresh_required": 155, "missing_dossier": 214})
        self.assertEqual(self.summarize(q, 12, 12), {
            "state": "available", "total": 641, "today": 12, "fresh": 260,
            "refresh": 155, "missing": 214, "unconfirmed": 0,
            "ready": 272, "remaining": 369})

    def test_pending_and_legacy_and_previous_day(self):
        q = self.projection({"accepted_current_snapshot": 3, "fresh_legacy": 2,
                             "fresh_v3": 4, "already_submitted": 1, "blocked_receipt": 2})
        self.assertEqual(self.summarize(q, 3, 1), {
            "state": "partial", "total": 12, "today": 1, "fresh": 8,
            "refresh": 0, "missing": 0, "unconfirmed": 3,
            "ready": 9, "remaining": 3})

    def test_zero_and_unavailable(self):
        q = self.projection({})
        self.assertEqual(self.summarize(q)["total"], 0)
        self.assertEqual(self.summarize(q)["ready"], 0)
        q["source_manifest_blob_sha"] = "stale"
        self.assertEqual(self.summarize(q), {"state": "unavailable"})

    def test_invalid_or_unconfirmed_never_invented(self):
        q = self.projection({"accepted_current_snapshot": 1, "missing_dossier": 1})
        self.assertEqual(self.summarize(q), {"state": "unavailable"})
        q["ordered_items"] = []
        self.assertEqual(self.summarize(q, 1, 1), {"state": "unavailable"})
        q = self.projection({"unknown": 1})
        self.assertEqual(self.summarize(q), {"state": "unavailable"})


if __name__ == "__main__":
    unittest.main()

"""Offline regression for a verified multi-game Sub with only one discounted base."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import build_pre_ai_family_graph as graph


class MultiGamePackageControlTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.control_path = Path(self.temp.name) / "control.json"
        self.control = {
            "status": "complete",
            "complete_coverage": True,
            "families": [
                {
                    "family_id": "bundle:Sub_648168",
                    "family_type": "franchise_bundle",
                    "primary_key": "Sub_648168",
                    "all_member_keys": ["Sub_648168"],
                    "included_base_appids": ["241930", "356190"],
                },
                {
                    "family_id": "game:356190",
                    "family_type": "base_game",
                    "primary_key": "App_356190",
                    "all_member_keys": ["App_356190"],
                },
            ],
        }
        self.control_path.write_text(json.dumps(self.control), encoding="utf-8")
        self.patch = patch.object(graph, "OLD_CONTROL", self.control_path)
        self.patch.start()
        self.addCleanup(self.patch.stop)
        self.feed = {
            "App_356190": {"appid": "356190", "title": "Middle-earth: Shadow of War"},
            "Sub_648168": {"appid": "356190", "title": "Middle-earth: The Shadow Bundle"},
        }
        self.store = {
            key: {
                "final_kzt": 1000,
                "discount_percent": 75,
                "discount_end_utc": None,
                "discount_end_europe_berlin": None,
            }
            for key in self.feed
        }
        self.meta = {key: {"store_name": row["title"]} for key, row in self.feed.items()}
        self.rules = {
            "App_356190": {"mechanical_kind": "game", "mechanical_action": "keep_for_ai"},
            "Sub_648168": {
                "mechanical_kind": "package",
                "mechanical_action": "keep_for_ai_then_resolve_condition",
                "package_appids": ["241930", "356190"],
                "representative_appid": "356190",
            },
        }
        self.contract = {
            "edition_suffixes": ["definitive edition"],
            "primary_variant_selection": {"small_increment_ratio": 0.25},
        }

    def resolve(self):
        return graph.resolve(set(self.feed), self.feed, self.store, self.meta,
                             self.rules, self.contract)

    def test_multi_game_bundle_independent_when_one_base_on_sale(self):
        # Both games are independently verified by the old validated family
        # control and both still appear in the CURRENT package membership.
        # Only App_356190 is a current discounted standalone game.
        rows = self.resolve()
        self.assertEqual(len(rows), 2)
        mapping = {row["family_id"]: row for row in rows}
        self.assertEqual(mapping["bundle:Sub_648168"]["all_member_keys"], ["Sub_648168"])
        self.assertEqual(mapping["game:356190"]["all_member_keys"], ["App_356190"])
        self.assertEqual(mapping["bundle:Sub_648168"]["primary_key"], "Sub_648168")
        proof = mapping["bundle:Sub_648168"]["relationship_evidence"]
        self.assertTrue(any("validated_multi_game_members_current_package_confirmed" in p
                            for p in proof))
        comparison = graph.compare_control(
            self.feed, self.store, self.meta, self.rules, self.contract
        )
        self.assertEqual(comparison["grouping_mismatch_count"], 0)
        self.assertEqual(comparison["comparable_complete_family_count"], 2)

    def test_single_base_plus_dlc_still_attaches_to_base(self):
        # A true one-base purchase package does not become an unrelated bundle.
        self.rules["Sub_648168"]["package_appids"] = ["356190", "999001"]
        self.control_path.unlink()
        rows = self.resolve()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["all_member_keys"], ["App_356190", "Sub_648168"])

    def test_missing_current_package_member_fails_closed(self):
        # Never rely only on historical control when current Store membership
        # contradicts it. Do not paper over a possible content change.
        self.rules["Sub_648168"]["package_appids"] = ["356190"]
        with self.assertRaisesRegex(SystemExit, "members changed in current Store data"):
            self.resolve()

    def test_incomplete_control_fails_closed(self):
        self.control["complete_coverage"] = False
        self.control_path.write_text(json.dumps(self.control), encoding="utf-8")
        with self.assertRaisesRegex(SystemExit, "control is incomplete"):
            self.resolve()

    def test_stale_source_never_writes_graph(self):
        root = Path(self.temp.name)
        sources = {
            "mailing.json": {"source_updated_at_utc": "2026-12-01T00:00:00+00:00"},
            "store.json": {
                "status": "complete",
                "discovery_source_updated_at_utc": "2026-11-23T00:00:00+00:00",
            },
            "metadata.json": {
                "status": "complete",
                "source_updated_at_utc": "2026-12-01T00:00:00+00:00",
            },
            "rules.json": {
                "status": "complete",
                "source_updated_at_utc": "2026-12-01T00:00:00+00:00",
            },
            "contract.json": self.contract,
        }
        for name, value in sources.items():
            (root / name).write_text(json.dumps(value), encoding="utf-8")
        target = root / "not-published.json"
        with patch.multiple(
            graph,
            MAILING=root / "mailing.json",
            STORE=root / "store.json",
            META=root / "metadata.json",
            RULES=root / "rules.json",
            CONTRACT=root / "contract.json",
            OUT=target,
        ):
            with self.assertRaisesRegex(SystemExit, "store stale versus current mailing source"):
                graph.main()
        self.assertFalse(target.exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)

"""Current-Store package grouping regression: no comparison to a historical control."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import build_pre_ai_family_graph as graph


class CurrentPackageGroupingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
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

    def test_multi_game_package_is_independent_when_only_one_game_has_discount(self):
        rows = self.resolve()
        groups = {row["family_id"]: row for row in rows}
        self.assertEqual(len(groups), 2)
        self.assertEqual(groups["package:Sub_648168"]["all_member_keys"], ["Sub_648168"])
        self.assertEqual(groups["game:356190"]["all_member_keys"], ["App_356190"])

    def test_current_single_game_package_attaches(self):
        self.rules["Sub_648168"]["package_appids"] = ["356190"]
        rows = self.resolve()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["all_member_keys"], ["App_356190", "Sub_648168"])

    def test_proven_current_same_base_dlc_can_attach(self):
        self.feed["App_999001"] = {"appid": "999001", "title": "Shadow of War DLC"}
        self.store["App_999001"] = dict(self.store["App_356190"])
        self.meta["App_999001"] = {"store_name": "Shadow of War DLC"}
        self.rules["App_999001"] = {
            "mechanical_kind": "dlc",
            "mechanical_action": "keep_for_ai_then_resolve_condition",
            "base_appid": "356190",
        }
        self.rules["Sub_648168"]["package_appids"] = ["356190", "999001"]
        rows = self.resolve()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["all_member_keys"],
                         ["App_356190", "App_999001", "Sub_648168"])

    def test_package_changes_are_handled_from_current_data(self):
        self.assertEqual(len(self.resolve()), 2)
        self.rules["Sub_648168"]["package_appids"] = ["356190"]
        self.assertEqual(len(self.resolve()), 1)
        self.assertFalse(hasattr(graph, "OLD_CONTROL"))
        self.assertFalse(hasattr(graph, "compare_control"))

    def test_ownership_positive_exact_identity_before_family_resolution(self):
        owner = graph.repository_snapshot(json.loads(
            graph.OWNERSHIP.read_text(encoding="utf-8")))
        # The real approved snapshot contains both owner-confirmed controls.
        self.assertTrue({1426210, 690640} <= owner["apps"])
        for appid in (1426210, 690640):
            key = f"App_{appid}"
            self.feed[key] = {"appid": str(appid), "title": key}
            self.store[key] = dict(self.store["App_356190"])
            self.meta[key] = {"entity_kind": "app", "app_type": "game",
                              "steam_id": str(appid), "store_name": key}
            self.rules[key] = {"mechanical_kind": "game", "mechanical_action": "keep_for_ai"}
        self.assertNotIn(356190, owner["apps"])
        # A mixed/unknown package with an owned representative survives unless
        # its own exact SubID is in the positive ownership evidence.
        self.feed["Sub_648168"]["appid"] = "1426210"
        self.meta["Sub_648168"].update(entity_kind="sub", steam_id="648168")
        self.rules["Sub_648168"].update(package_appids=["1426210", "356190"],
                                        representative_appid="1426210")
        excluded = graph.owned_offer_keys(set(self.feed), self.feed, self.meta,
                                           self.rules, owner)
        self.assertEqual(excluded, {"App_1426210", "App_690640"})
        families = graph.resolve(set(self.feed) - excluded, self.feed, self.store,
                                 self.meta, self.rules, self.contract)
        self.assertEqual({key for fam in families for key in fam["all_member_keys"]},
                         {"App_356190", "Sub_648168"})
        self.assertFalse(excluded & {fam["taste_subject_key"] for fam in families})
        self.assertIn("Sub_648168", graph.owned_offer_keys(
            set(self.feed), self.feed, self.meta, self.rules,
            {"apps": owner["apps"], "packages": {648168}}))
        self.meta["App_1426210"]["steam_id"] = "690640"
        self.assertNotIn("App_1426210", graph.owned_offer_keys(
            set(self.feed), self.feed, self.meta, self.rules, owner))

    def test_committed_snapshot_rebuild_removes_exact_owned_offers(self):
        target = Path(self.temp.name) / "family.json"
        with patch.object(graph, "OUT", target):
            graph.main()
        doc = json.loads(target.read_text(encoding="utf-8"))
        self.assertTrue(doc["complete_coverage_of_nonexcluded_candidates"])
        self.assertFalse(doc["ownership_evidence"]["coverage_complete"])
        excluded = set(doc["owned_offer_excluded_keys"])
        self.assertEqual(len(excluded), doc["owned_offer_excluded_count"])
        self.assertEqual(doc["source_item_count"], doc["family_candidate_item_count"]
                         + doc["excluded_before_family_total_count"])
        self.assertFalse(excluded & {key for family in doc["families"]
                                      for key in family["all_member_keys"]})
        self.assertFalse(excluded & {family["taste_subject_key"] for family in doc["families"]})
        rules = graph.load(graph.RULES)["rules"]
        active = graph.load(graph.STORE)["entries"]
        owned = graph.repository_snapshot(graph.load(graph.OWNERSHIP))
        for appid in owned["apps"]:
            key = f"App_{appid}"
            if key in active and rules[key]["mechanical_kind"] == "game":
                self.assertIn(key, excluded)

    def test_invalid_ownership_does_not_publish_family_graph(self):
        target = Path(self.temp.name) / "not-published.json"
        with patch.object(graph, "OUT", target), patch.object(Path, "read_bytes", return_value=b"{}"):
            with self.assertRaisesRegex(SystemExit, "Invalid or missing approved Steam ownership snapshot"):
                graph.main()
        self.assertFalse(target.exists())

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

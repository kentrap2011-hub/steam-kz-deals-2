"""Real exact-receipt six-game Deep Lite pilot + adverse transport regressions."""
import copy
import json
import unittest
from pathlib import Path

import deep_lite

ROOT = Path(__file__).resolve().parents[1]
PILOT = ROOT / "reviews/deep_lite_pilot/20261201/submissions"
IDS = ("1222680", "1328670", "1222700", "1153640", "1225580", "1262600")


class DeepLiteTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.work = deep_lite.build_work()
        cls.by_appid = {item["appid"]: item for item in cls.work["items"]}
        cls.results = [
            (str(PILOT / ("App_" + a + ".json")),
             json.loads((PILOT / ("App_" + a + ".json")).read_text(encoding="utf-8")))
            for a in IDS
        ]
        cls.pilot_work = dict(cls.work)
        cls.pilot_work["items"] = [cls.by_appid[a] for a in IDS]

    def empty_state(self):
        return {"contract": deep_lite.STATE_CONTRACT, "schema_version": 1, "entries": {}, "order": []}

    def test_exact_pilot_has_six_real_semantic_outputs(self):
        self.assertEqual(len(set(IDS)), 6)
        self.assertEqual(len(self.pilot_work["items"]), 6)
        self.assertFalse(self.work["active"])
        state, report = deep_lite.ingest_results(
            self.pilot_work, self.results, starting_state=self.empty_state()
        )
        self.assertEqual(len(report["accepted"]), 6, report)
        self.assertEqual(report["rejected"], [])
        self.assertEqual(len(state["order"]), 6)
        for appid in IDS:
            doc = next(d for _, d in self.results if d["appid"] == appid)
            entry = state["entries"][self.by_appid[appid]["item_id"]]
            self.assertTrue(doc["placement_reason"].strip())
            self.assertTrue(entry["positives"])
            self.assertIsNotNone(entry["fit_points"])
            self.assertEqual(len([s for s in ("positives", "negatives", "nuances") if s in doc]), 3)
            self.assertFalse(any(k in doc for k in ("taste_factors", "score_findings", "source_ledger", "stage2")))

    def test_bad_item_does_not_block_independent_sibling(self):
        corrupted = copy.deepcopy(self.results[0][1])
        corrupted["dossier_content_sha256"] = "0" * 64
        docs = [(self.results[0][0], corrupted), self.results[1]]
        state, report = deep_lite.ingest_results(self.pilot_work, docs, starting_state=self.empty_state())
        self.assertEqual(len(report["accepted"]), 1, report)
        self.assertEqual(len(report["rejected"]), 1, report)
        self.assertIn(self.by_appid[IDS[1]]["item_id"], state["entries"])
        self.assertNotIn(self.by_appid[IDS[0]]["item_id"], state["entries"])

    def test_unknown_and_reversed_anchor_fail(self):
        doc = copy.deepcopy(self.results[0][1])
        item = self.by_appid[IDS[0]]
        for hi, lo in (
            ("rating:nonexistent", "rating:prototype"),
            ("rating:mass-effect-original", "rating:mirror"),
            (None, None),
        ):
            doc["relative_placement"] = {"higher_anchor_id": hi, "lower_anchor_id": lo}
            with self.assertRaises(ValueError):
                deep_lite.validate_result(doc, item)

    def test_no_fake_non_fit_score_and_version_preservation(self):
        doc = copy.deepcopy(self.results[0][1])
        item = self.by_appid[IDS[0]]
        doc["fit_status"] = "not_fit"
        with self.assertRaises(ValueError):
            deep_lite.validate_result(doc, item)
        doc["relative_placement"] = {"higher_anchor_id": None, "lower_anchor_id": None}
        self.assertIsNone(deep_lite.validate_result(doc, item)["fit_points"])
        state1, report1 = deep_lite.ingest_results(self.pilot_work, self.results, starting_state=self.empty_state())
        state2, report2 = deep_lite.ingest_results(self.pilot_work, self.results, starting_state=state1)
        self.assertEqual(len(report2["duplicate"]), 6)
        self.assertEqual(len(state2["entries"]), 6)
        self.assertEqual(len(report2["accepted"]), 0)

    def test_no_fake_precision_and_relative_order(self):
        state, report = deep_lite.ingest_results(self.pilot_work, self.results, starting_state=self.empty_state())
        self.assertFalse(report["rejected"])
        scores = {v["appid"]: v["fit_points"] for v in state["entries"].values()}
        self.assertGreater(scores["1222680"], scores["1262600"])  # Heat above Rivals
        self.assertGreater(scores["1153640"], scores["1225580"])  # Chorus above Fe
        self.assertGreater(scores["1222700"], scores["1328670"])  # coop breadth above RPG burden
        self.assertTrue(all(0 <= score <= 56 for score in scores.values()))

    def test_live_disabled_and_legacy_untouched(self):
        self.assertFalse(deep_lite.contract()["active"])
        self.assertEqual(deep_lite.contract()["status"], "pilot_only")
        self.assertEqual(deep_lite.STATE_CONTRACT, "DEEP-LITE-STATE-V1")
        self.assertFalse((ROOT / "data/cache/deep_lite_state.json").exists())
        self.assertIn("dossier_v3", self.by_appid[IDS[0]]["dossier_path"])


if __name__ == "__main__":
    unittest.main(verbosity=2)

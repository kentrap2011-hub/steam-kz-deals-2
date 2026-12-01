"""Real exact-receipt six-game Deep Lite pilot + adverse transport regressions."""
import copy
import json
import unittest
from pathlib import Path
from unittest.mock import patch

import deep_lite

ROOT = Path(__file__).resolve().parents[1]
PILOT = ROOT / "reviews/deep_lite_pilot/20261201/submissions"
IDS = ("1222680", "1328670", "1222700", "1153640", "1225580", "1262600")


class DeepLiteTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.work = deep_lite.build_work(current_state={
            "contract": deep_lite.STATE_CONTRACT, "schema_version": 1,
            "entries": {}, "order": [],
        })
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
        self.assertEqual(self.work['active'], deep_lite.contract()['active'])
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

    def test_live_flags_and_legacy_untouched(self):
        cfg = deep_lite.contract()
        self.assertEqual(cfg["active"], cfg["status"] == "production_active")
        self.assertEqual(deep_lite.STATE_CONTRACT, "DEEP-LITE-STATE-V1")
        self.assertIn("dossier_v3", self.by_appid[IDS[0]]["dossier_path"])
        self.assertEqual(
            len(self.work["items"]) >= 6, True
        )

    def test_lite_authority_and_site_score_in_a_disposable_activated_view(self):
        from progressive_personalization import build_state_index, ranking_stage_from_state
        import priority_ranking

        accepted, report = deep_lite.ingest_results(
            self.pilot_work, self.results, starting_state=self.empty_state()
        )
        self.assertEqual(len(report["accepted"]), 6)
        cfg = dict(deep_lite.contract(), active=True, status="production_active")
        with patch.object(deep_lite, "contract", return_value=cfg), patch.object(
            deep_lite, "state", return_value=accepted
        ):
            index = deep_lite.accepted_current_index(
                source_work=deep_lite.load(deep_lite.SOURCE_WORK), current_state=accepted
            )
            self.assertEqual(len(index), 6)
            state_index = build_state_index()
            for appid in IDS:
                item = self.by_appid[appid]
                state = state_index[item["family_id"]]
                self.assertEqual(state["analysis_semantic_source"], "deep_lite")
                self.assertEqual(state["deep_stage_state"], "completed")
                self.assertEqual(ranking_stage_from_state(state), "deep_fit")
                self.assertEqual(state["deep_lite"]["item_id"], item["item_id"])
            # After cutover no old Fast/Deep fit is allowed to masquerade as
            # current Lite authority on the next unprocessed game.
            pending = next(item for item in self.work["items"] if item["appid"] not in IDS)
            pending_state = state_index[pending["family_id"]]
            self.assertEqual(pending_state["analysis_state"], "not_analyzed")
            self.assertEqual(pending_state["analysis_semantic_source"], "deep_lite_pending")
            self.assertNotEqual(pending_state["effective_analysis_source"], "fast")
            taste_rows = deep_lite.current_fit_semantic_entries()
            self.assertEqual(len(taste_rows), 6)
            sample = self.by_appid[IDS[0]]
            score = state_index[sample["family_id"]]["deep_lite_fit_points"]
            test_game = {
                "analysis_semantic_source": "deep_lite",
                "deep_lite_fit_points": score,
                "wishlist": True,
            }
            breakdown = priority_ranking.build_score_breakdown(
                test_game, priority_ranking.load_final_policy()
            )
            self.assertEqual(breakdown["personal_score"], score + 4)
            self.assertEqual(
                [c["id"] for c in breakdown["personal_components"]],
                ["taste", "wishlist"],
            )

    def test_stale_dossier_cannot_reenter_canonical_site(self):
        accepted, report = deep_lite.ingest_results(
            self.pilot_work, self.results, starting_state=self.empty_state()
        )
        altered = copy.deepcopy(deep_lite.load(deep_lite.SOURCE_WORK))
        original = next(row for row in altered["items"] if row["appid"] == IDS[0])
        original["dossier_content_sha256"] = "0" * 64
        cfg = dict(deep_lite.contract(), active=True, status="production_active")
        with patch.object(deep_lite, "contract", return_value=cfg):
            current = deep_lite.accepted_current_index(altered, accepted)
        self.assertNotIn(original["work_id"], current)
        self.assertEqual(len(current), 5)


if __name__ == "__main__":
    unittest.main(verbosity=2)

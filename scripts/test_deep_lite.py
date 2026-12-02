"""Real exact-receipt six-game Deep Lite pilot + adverse transport regressions."""
import copy
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import deep_lite
import ingest_deep_lite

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
        cls.pilot_work = ingest_deep_lite.archived_pilot_work()
        cls.by_appid = {item["appid"]: item for item in cls.pilot_work["items"]}
        cls.results = [
            (str(PILOT / ("App_" + a + ".json")),
             json.loads((PILOT / ("App_" + a + ".json")).read_text(encoding="utf-8")))
            for a in IDS
        ]
        # Exercise the live site projection with independently bound, synthetic
        # transport fixtures. Archived real judgments remain strictly historical.
        upstream = {i["work_id"] for i in deep_lite.load(deep_lite.SOURCE_WORK)["items"]
                    if i.get("work_mode") == "normal_first_pass"}
        current = [i for i in cls.work["items"] if i["work_id"] in upstream][:6]
        if len(current) != 6:
            raise ValueError("live site integration fixture needs six exact eligible games")
        cls.current_work = {**cls.work, "items": current}
        cls.current_results = []
        for item in current:
            anchor = item["reference_anchors"][0]["anchor_id"]
            cls.current_results.append(("synthetic-live-projection:" + item["appid"], {
                "contract": deep_lite.CONTRACT, "schema_version": 1,
                **{k: item[k] for k in deep_lite.IDENTITY_FIELDS},
                "positives": ["Synthetic projection test"], "negatives": [],
                "nuances": [], "placement_reason": "Synthetic exact-bound transport fixture",
                "fit_status": "fit",
                "relative_placement": {"higher_anchor_id": anchor, "lower_anchor_id": None},
            }))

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

    def manual_fixture(self):
        work = copy.deepcopy(self.pilot_work)
        work["manual_manifest_id"] = "example"
        anchors = [
            {"anchor_id": "high", "fit_points": 45.0},
            {"anchor_id": "low", "fit_points": 35.0},
            {"anchor_id": "bottom", "fit_points": 20.0},
        ]
        rows = []
        # Synthetic semantic text only; test order deliberately differs from AppID order.
        for item in work["items"]:
            item["reference_anchors"] = anchors
            rows.append({"appid": item["appid"], "positives": ["positive"],
                         "negatives": [], "nuances": [], "placement_reason": "comparison",
                         "fit_status": "fit", "higher_anchor_id": "high", "lower_anchor_id": "low"})
        return work, {"contract": "DEEP-LITE-MANUAL-BATCH-V1", "manifest_id": "example",
                      "ranked_games": rows}

    def test_manual_rank_preserves_all_same_interval_positions(self):
        work, batch = self.manual_fixture()
        state, report = deep_lite.ingest_manual_batch(
            work, "batch_example.json", batch, starting_state=self.empty_state()
        )
        self.assertEqual(len(report["accepted"]), 6)
        self.assertFalse(report["rejected"])
        self.assertEqual([state["entries"][k]["appid"] for k in state["order"]],
                         [r["appid"] for r in batch["ranked_games"]])
        points = [state["entries"][k]["fit_points"] for k in state["order"]]
        self.assertTrue(all(a > b for a, b in zip(points, points[1:])))

    def test_manual_invalid_sibling_and_stale_manifest(self):
        work, batch = self.manual_fixture()
        batch["ranked_games"][1]["lower_anchor_id"] = "bottom"
        state, report = deep_lite.ingest_manual_batch(
            work, "batch_example.json", batch, starting_state=self.empty_state()
        )
        self.assertEqual(len(report["accepted"]), 5)
        self.assertEqual(len(report["rejected"]), 1)
        expected = [r["appid"] for i, r in enumerate(batch["ranked_games"]) if i != 1]
        self.assertEqual([state["entries"][k]["appid"] for k in state["order"]], expected)
        batch["manifest_id"] = "stale"
        state, report = deep_lite.ingest_manual_batch(
            work, "batch_example.json", batch, starting_state=self.empty_state()
        )
        self.assertFalse(state["entries"])
        self.assertTrue(report["rejected"])

    def historical_manual_fixture(self):
        old, batch = self.manual_fixture()
        pin = {"repository": "owner/profile", "path": "gaming_taste_live.json",
               "blob_sha": "blob", "content_sha256": "content", "bytes": 42}
        old["profile_pin"] = {"pin_sha256": "old-pin", "profile_identity": pin}
        for item in old["items"]:
            item["profile_pin_sha256"] = "old-pin"
        current = copy.deepcopy(old)
        current["profile_pin"]["pin_sha256"] = "new-pin"
        current["profile_pin"]["profile_identity"]["resolved_commit_sha"] = "other-commit"
        for item in current["items"]:
            item["profile_pin_sha256"] = "new-pin"
        return old, current, batch

    def test_inflight_queue_drift_preserves_unchanged_rows_and_original_order(self):
        old, current, batch = self.historical_manual_fixture()
        baseline, _ = deep_lite.ingest_manual_batch(
            old, "batch_example.json", batch, starting_state=self.empty_state())
        # Changed Dossier, disappeared game and a new unrelated game.
        current["items"][1]["dossier_content_sha256"] = "changed"
        current["items"].pop(2)
        new = copy.deepcopy(current["items"][0])
        new.update(appid="99999", item_id="new-item")
        current["items"].append(new)
        # New accepted anchors must not rewrite the original comparative order.
        for item in current["items"]:
            item["reference_anchors"] = [{"anchor_id": "unseen", "fit_points": 40}]
        state, report = deep_lite.ingest_manual_batch(
            old, "batch_example.json", batch, starting_state=self.empty_state(),
            current_work=current)
        self.assertEqual(len(report["accepted"]), 4, report)
        self.assertEqual(len(report["rejected"]), 2, report)
        for id_, entry in state["entries"].items():
            self.assertEqual(entry["fit_points"], baseline["entries"][id_]["fit_points"])
            self.assertEqual(entry["profile_pin_sha256"], "new-pin")
            self.assertEqual(entry["source_profile_pin_sha256"], "old-pin")
            self.assertEqual(entry["source_manifest_id"], "example")
        self.assertNotIn("new-item", state["entries"])
        self.assertEqual(state["order"], [k for k in baseline["order"] if k in state["entries"]])

    def test_inflight_changed_profile_bytes_or_semantic_context_fail_closed(self):
        old, current, batch = self.historical_manual_fixture()
        current["profile_pin"]["profile_identity"]["content_sha256"] = "changed"
        state, report = deep_lite.ingest_manual_batch(
            old, "batch_example.json", batch, starting_state=self.empty_state(),
            current_work=current)
        self.assertFalse(state["entries"])
        self.assertEqual(len(report["rejected"]), 6)
        old, current, batch = self.historical_manual_fixture()
        current["items"][0]["semantic_input"]["title"] = "changed title"
        state, report = deep_lite.ingest_manual_batch(
            old, "batch_example.json", batch, starting_state=self.empty_state(),
            current_work=current)
        self.assertEqual(len(report["accepted"]), 5)
        self.assertEqual(len(report["rejected"]), 1)

    def test_historical_manifest_requires_real_prior_committed_work(self):
        old, current, batch = self.historical_manual_fixture()
        old.update(contract=deep_lite.WORK_CONTRACT, schema_version=1,
                   mode="production_active", active=True)
        old.pop("manual_manifest_id", None)
        old.pop("manual_submission_path", None)
        manifest = deep_lite.sha256(old)
        rel = "data/ai_inbox/deep_lite/results/batch_" + manifest + ".json"
        old.update(manual_manifest_id=manifest, manual_submission_path=rel)
        batch["manifest_id"] = manifest
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            work_path = root / "data/production/pre_ai/deep_lite_work.json"
            def git(*args):
                subprocess.run(["git", "-C", td, *args], check=True,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            git("init")
            git("config", "user.name", "test")
            git("config", "user.email", "test@example.invalid")
            deep_lite.dump(work_path, old)
            git("add", ".")
            git("commit", "-m", "prepare original manifest")
            deep_lite.dump(work_path, current)
            git("add", ".")
            git("commit", "-m", "refresh queue while analysis runs")
            deep_lite.dump(root / rel, batch)
            git("add", ".")
            git("commit", "-m", "submit original analysis")
            with patch.object(ingest_deep_lite, "ROOT", root), patch.object(deep_lite, "WORK", work_path):
                self.assertEqual(ingest_deep_lite.committed_manual_work(rel, batch), old)
                forged = {**batch, "manifest_id": "0" * 64}
                self.assertIsNone(ingest_deep_lite.committed_manual_work(rel, forged))
                changed = copy.deepcopy(batch)
                changed["ranked_games"][0]["placement_reason"] = "changed after creation"
                self.assertIsNone(ingest_deep_lite.committed_manual_work(rel, changed))

    def test_profile_refresh_uses_current_ratings(self):
        profile = {"profile_identity": {"content_sha256": "new-version-test"}}
        with patch.object(deep_lite, "_read_pinned_profile", return_value={"stopgame_cards": [
            {"title": "Prototype", "rating": 4.5},
            {"title": "New rated game", "rating": 3},
        ]}):
            anchors = deep_lite._baseline_anchors(deep_lite.contract(), profile)
        self.assertEqual({a["title"]: a["fit_points"] for a in anchors},
                         {"Prototype": 50.4, "New rated game": 33.6})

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
            self.current_work, self.current_results, starting_state=self.empty_state()
        )
        self.assertEqual(len(report["accepted"]), 6, report)
        cfg = dict(deep_lite.contract(), active=True, status="production_active")
        with patch.object(deep_lite, "contract", return_value=cfg), patch.object(
            deep_lite, "state", return_value=accepted
        ):
            index = deep_lite.accepted_current_index(
                source_work=deep_lite.load(deep_lite.SOURCE_WORK), current_state=accepted
            )
            self.assertEqual(len(index), 6)
            state_index = build_state_index()
            for item in self.current_work["items"]:
                state = state_index[item["family_id"]]
                self.assertEqual(state["analysis_semantic_source"], "deep_lite")
                self.assertEqual(state["deep_stage_state"], "completed")
                self.assertEqual(ranking_stage_from_state(state), "deep_fit")
                self.assertEqual(state["deep_lite"]["item_id"], item["item_id"])
            # After cutover no old Fast/Deep fit is allowed to masquerade as
            # current Lite authority on the next unprocessed game.
            tested_ids = {item["appid"] for item in self.current_work["items"]}
            pending = next(item for item in self.work["items"] if item["appid"] not in tested_ids)
            pending_state = state_index[pending["family_id"]]
            self.assertEqual(pending_state["analysis_state"], "not_analyzed")
            self.assertEqual(pending_state["analysis_semantic_source"], "deep_lite_pending")
            self.assertNotEqual(pending_state["effective_analysis_source"], "fast")
            taste_rows = deep_lite.current_fit_semantic_entries()
            self.assertEqual(len(taste_rows), 6)
            sample = self.current_work["items"][0]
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
            self.current_work, self.current_results, starting_state=self.empty_state()
        )
        self.assertEqual(len(report["accepted"]), 6, report)
        altered = copy.deepcopy(deep_lite.load(deep_lite.SOURCE_WORK))
        original = next(row for row in altered["items"]
                        if row["work_id"] == self.current_work["items"][0]["work_id"])
        original["dossier_content_sha256"] = "0" * 64
        cfg = dict(deep_lite.contract(), active=True, status="production_active")
        with patch.object(deep_lite, "contract", return_value=cfg):
            current = deep_lite.accepted_current_index(altered, accepted)
        self.assertNotIn(original["work_id"], current)
        self.assertEqual(len(current), 5)


if __name__ == "__main__":
    unittest.main(verbosity=2)

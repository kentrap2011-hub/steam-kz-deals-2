from datetime import datetime, timezone
import copy
import unittest

import bundle_work_selectivity as gate
import priority_ranking

NOW = datetime(2026, 12, 31, tzinfo=timezone.utc)


class BundleWorkSelectivityTest(unittest.TestCase):
    def setUp(self):
        self.ordinary = [str(n) for n in range(1, 154)]
        self.private = ["1001", "1002", "1003", "1004", "1005", "1006"]
        self.manifest = {
            "ordered_appids": self.ordinary + self.private,
            "items": [{"appid": a, "title": "Game " + a} for a in self.ordinary + self.private],
            "bundle_only_analysis_appids": self.private,
        }
        self.candidates = {a: {"title": "Game " + a, "wishlist": False} for a in self.ordinary}
        self.verified = {
            a: {"appid": a, "title": "Game " + a, "accepted_at_utc": NOW.isoformat(),
                "fit_status": "fit", "fit_points": 56 - int(a) / 4, "item_id": "proof-" + a}
            for a in self.ordinary}
        self.members = {a: {"offer_ids": [f"Sub_{key}"]} for a, key in
                        (("1", 1), ("100", 2), ("150", 3), ("151", 4),
                         ("153", 5), ("1001", 1), ("1002", 2), ("1003", 3),
                         ("1004", 4), ("1005", 5), ("1006", 6))}
        self.policy = priority_ranking.load_final_policy()

    def score(self, card):
        return priority_ranking.build_personal_breakdown(card, self.policy)["personal_score"]

    def choose(self, **kw):
        return gate.select(self.manifest, self.members, self.candidates,
                           self.verified, score=self.score, now=NOW, **kw)

    def test_rank_boundary_winner_alternative_prior_and_ordinary(self):
        metadata = self.choose(winner_routes={"Sub_5"}, prior_protected={"1006"})
        self.assertEqual(metadata["rank_status"], "complete_observed")
        self.assertEqual(len(metadata["ranked_seed_appids"]), 150)
        self.assertIn("150", metadata["ranked_seed_appids"])
        self.assertNotIn("151", metadata["ranked_seed_appids"])
        self.assertEqual(set(metadata["selected_private_appids"]),
                         {"1001", "1002", "1003", "1005", "1006"})
        manifest = {**self.manifest, gate.FIELD: metadata}
        self.assertEqual(gate.deferred_private(manifest, set(self.ordinary + self.private)), {"1004"})

    def test_ties_and_promotion(self):
        self.verified["151"]["fit_points"] = self.verified["150"]["fit_points"]
        self.assertIn("1004", self.choose()["selected_private_appids"])
        self.verified["153"]["fit_points"] = 56
        self.assertIn("1005", self.choose()["selected_private_appids"])

    def test_unknown_and_missing_score_never_made_negative(self):
        del self.verified["150"]
        self.verified["151"]["title"] = "Different edition"
        self.assertEqual(self.choose()["rank_status"], "provisional")
        self.assertNotIn("150", self.choose()["ranked_seed_appids"])
        # Insufficient known fit scores plus unknowns cannot fill the reserve.
        for aid in ("1", "2"):
            del self.verified[aid]
        self.assertEqual(self.choose()["rank_status"], "unavailable_preserve_full_scope")
        self.verified.clear()
        m = self.choose()
        self.assertEqual(m["rank_status"], "unavailable_preserve_full_scope")
        self.assertEqual(set(m["selected_private_appids"]), set(self.private))
        self.assertFalse(gate.deferred_private({**self.manifest, gate.FIELD: m}, {"1001", "987"}))

    def test_prior_sealed_alternatives_and_invalid_metadata(self):
        seeds, routes = gate.verified_winner_guards([{"purchase_v3": {
            "anchor_family_id": "game:153", "offer_id": "Sub_5",
            "purchase_alternatives": [{"offer_id": "Bundle_999"}],
            "content_alternatives": [{"offer_id": "Sub_6"}]}}])
        self.assertEqual(seeds, {"153"})
        self.assertEqual(routes, {"Sub_5", "Sub_6", "Bundle_999"})
        m = self.choose(winner_seeds=seeds, winner_routes=routes)
        self.assertIn("1005", m["selected_private_appids"])
        self.assertIn("1006", m["selected_private_appids"])
        corrupt = copy.deepcopy(m)
        corrupt["selected_private_appids"].append("1")
        with self.assertRaises(ValueError):
            gate.selection_from_manifest({**self.manifest, gate.FIELD: corrupt})

    def test_top150_gate_filters_only_new_private_deep_work(self):
        import deep_lite
        import sys
        from unittest.mock import patch
        from bundle_work_selectivity import FIELD, select
        now = deep_lite.utc("2026-12-31T12:00:00Z")
        ordinary, private = ["1", "2"], ["3", "4", "5"]
        manifest = {"snapshot_id": "s", "ordered_appids": ordinary + private,
                    "bundle_only_analysis_appids": private}
        members = {"1": {"offer_ids": ["Sub_1"]}, "3": {"offer_ids": ["Sub_1"]},
                   "4": {"offer_ids": ["Sub_2"]}, "5": {"offer_ids": ["Sub_3"]}}
        manifest[FIELD] = select(manifest, members, {"1": {"title": "G1", "wishlist": False}},
            {"1": {"appid": "1", "title": "G1", "fit_status": "fit", "fit_points": 50,
                   "item_id": "proof", "accepted_at_utc": now.isoformat()}},
            score=lambda card: card["deep_lite_fit_points"], now=now)
        def row(a):
            return {"appid": a, "work_id": a, "item_id": a, "family_id": "game:" + a,
                    "taste_subject_key": "App_" + a,
                    "semantic_input": {"semantic_condition": {"base_appids": [a]}},
                    "work_mode": "normal_first_pass", "profile_pin_sha256": "pin",
                    "profile_semantic_sha256": "profile"}
        items = [row(a) for a in ["3", "4", "1", "5", "2"]]
        source = {"contract": "PROGRESSIVE-PASS2-WORK-V1", "pass2_active": True,
                  "implemented": True, "profile_pin": {"contract": "PROGRESSIVE-PROFILE-PIN-V1",
                      "pin_sha256": "pin", "profile_identity": {"blob_sha": "a", "content_sha256": "b"}},
                  "semantic_bindings": {"profile_semantic_sha256": "profile"}, "items": items}
        state = {"entries": {}}
        accepted = {"5": ({"item_id": "5"}, row("5"))}
        with patch.object(deep_lite, "contract", return_value={"active": True, "status": "production_active"}), \
             patch.object(deep_lite, "load", return_value=manifest), \
             patch.object(deep_lite, "_current_v3_backfill", return_value=[]), \
             patch.object(deep_lite, "private_scope_appids", return_value=set(private)), \
             patch.object(deep_lite, "_accepted_matches", return_value=accepted) as matches, \
             patch.object(deep_lite, "anchors", return_value=[{"anchor_id": "a"}]), \
             patch.object(deep_lite, "item_id", side_effect=lambda src: src["item_id"]), \
             patch.object(deep_lite, "current_work_dossier", return_value=False), \
             patch.object(deep_lite, "_lite_item", side_effect=lambda src, baseline: src):
            work = deep_lite.build_work(source, state, at=now)
            # Old pinned fixtures do not carry the new helper or policy.
            with patch.object(deep_lite, "load", return_value={}), \
                 patch.dict(sys.modules, {"bundle_work_selectivity": None}):
                historical = deep_lite.build_work(source, state, at=now)
        self.assertEqual([x["appid"] for x in work["items"]], ["1", "2", "3"])
        self.assertEqual(work[FIELD]["deferred_pending_count"], 1)
        self.assertEqual({i["appid"] for i in matches.call_args.args[1]}, set(ordinary + private))
        self.assertEqual(source["items"], items)
        self.assertEqual([x["appid"] for x in historical["items"]], ["3", "4", "1", "2"])
        self.assertNotIn(FIELD, historical)

    def test_only_exact_independent_contexts(self):
        c = {"family_type": "base_game", "family_id": "game:1", "taste_subject_key": "App_1",
             "semantic_condition": {"base_appids": ["1"]}, "context_only": {"wishlist": True}}
        rows = [c, {**c, "family_id": "package:Sub_1"},
                {**c, "family_id": "game:1001", "taste_subject_key": "App_1001",
                 "semantic_condition": {"base_appids": ["1001"]}}]
        self.assertEqual(gate.independent_contexts(self.manifest, rows),
                         {"1": {"title": "Game 1", "wishlist": True}})


if __name__ == "__main__":
    unittest.main()

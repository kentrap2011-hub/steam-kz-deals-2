#!/usr/bin/env python3
"""Offline tests of the manual priority view; no production writes."""
from datetime import datetime, timedelta, timezone
import os
import subprocess
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from test_bundle_work_selectivity import BundleWorkSelectivityTest  # existing CI suite

from build_dossier_v3_manual_work import (
    ROOT, MANIFEST, STORE, RECEIPTS, INBOX, LEGACY, DOC_SCHEMA,
    RECEIPT_SCHEMA, blob_sha, build_projection, table_sha256, eligibility_guard,
)

NOW = datetime(2026, 12, 2, tzinfo=timezone.utc)
CURRENT = "a" * 64
OLD = "b" * 64
OLDER = "c" * 64


class PriorityProjectionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        contract = "config/taste_steam_review_dossier_contract.json"
        self.write(Path(contract), json.loads((ROOT / contract).read_text()))
        self.rows = []

    def write(self, relative, doc):
        p = self.root / relative
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(doc), encoding="utf-8")

    def add(self, appid, previous=False):
        self.rows.append({"appid": str(appid), "title": f"Game {appid}",
                          "reason": "refresh_required" if previous else "missing_dossier",
                          "state": "invalid" if previous else "missing"})

    def manifest(self):
        self.write(MANIFEST, {"schema": "TASTE-STEAM-REVIEW-DOSSIER-WORK-V2",
                              "schema_version": 2, "status": "work_required",
                              "ttl_days": 20, "snapshot_id": CURRENT,
                              "items": self.rows, "prepared_required_items": self.rows})

    def accept(self, appid, snapshot, day, expires, *, title=None):
        appid = str(appid)
        title = title or f"Game {appid}"
        name = f"App_{appid}--{snapshot}.json"
        doc = {"schema": DOC_SCHEMA, "appid": appid, "title": title,
               "generated_at_utc": day, "expires_at_utc": expires}
        self.write(STORE / name, doc)
        self.write(RECEIPTS / name, {
            "schema": RECEIPT_SCHEMA, "status": "github_canonical_writer_published",
            "appid": appid, "title": title, "snapshot_id": snapshot,
            "generated_at_utc": day, "expires_at_utc": expires,
            "canonical_sha256": table_sha256(doc),
        })

    def old(self, appid, day, expires="2026-10-25T00:00:00+00:00"):
        self.write(LEGACY / f"App_{appid}.json", {"generated_at_utc": day,
                                                "expires_at_utc": expires})

    def project(self):
        return build_projection(self.root, now=NOW)

    def test_priority_excludes_current_acceptance_and_fresh_previous_snapshot(self):
        for appid, previous in [(1, True), (2, False), (3, True), (4, False),
                                (5, False), (6, False), (7, False), (8, True),
                                (9, False), (10, False), (11, False)]:
            self.add(appid, previous)
        self.manifest()
        raw = (self.root / MANIFEST).read_bytes()
        self.old(1, "2026-10-01T00:00:00+00:00")
        self.old(3, "2026-09-01T00:00:00+00:00")
        self.accept(4, CURRENT, "2026-12-01T00:00:00+00:00", "2026-12-21T00:00:00+00:00")
        self.accept(5, OLD, "2026-11-25T00:00:00+00:00", "2026-12-15T00:00:00+00:00")
        self.accept(6, OLD, "2026-08-01T00:00:00+00:00", "2026-08-21T00:00:00+00:00")
        self.write(INBOX / f"App_7--{CURRENT}.json", {})
        self.write(RECEIPTS / f"App_10--{CURRENT}.json", {})
        self.accept(11, OLD, "2026-11-25T00:00:00+00:00", "2026-12-15T00:00:00+00:00",
                    title="Different edition")
        p = self.project()
        self.assertEqual([x["appid"] for x in p["ordered_items"]],
                         ["2", "9", "6", "3", "1", "11", "8"])
        self.assertEqual(p["counts"], {"accepted_current_snapshot": 1,
                         "fresh_v3": 1, "already_submitted": 1, "blocked_receipt": 1,
                         "missing_dossier": 2, "refresh_required": 5})
        self.assertEqual(p["work_count"], 7)
        self.assertEqual(sum(p["counts"].values()), p["source_required_count"])
        self.assertEqual(p["source_manifest_blob_sha"], blob_sha(raw))
        self.assertEqual((self.root / MANIFEST).read_bytes(), raw)

    def test_missing_bundle_game_enters_existing_manifest_without_changing_taste_source(self):
        from taste_steam_review_dossier import canonical_sha256
        from taste_steam_review_dossier_daily import load_contract
        from taste_steam_review_dossier_web import build_daily_work_manifest_web
        contract = load_contract(self.root / "config/taste_steam_review_dossier_contract.json")
        queue = [
            {"appid": "1", "key": "App_1", "title": "Game 1",
             "work_required": ["evaluate_taste_fit"]},
            {"appid": "2", "key": "App_2", "title": "Game 2",
             "work_required": ["evaluate_taste_fit"]},
        ]
        members = {appid: {"appid": appid, "title": "Game " + appid}
                   for appid in ("2", "3")}
        base = build_daily_work_manifest_web(queue, contract, self.root / LEGACY, now=NOW)
        expanded = build_daily_work_manifest_web(queue, contract, self.root / LEGACY, now=NOW,
                                                bundle_members=members)
        self.assertEqual(expanded["source_queue_sha256"], canonical_sha256(queue))
        self.assertEqual(base["source_queue_sha256"], expanded["source_queue_sha256"])
        self.assertEqual(expanded["ordered_appids"], ["1", "2", "3"])
        self.assertEqual(expanded["bundle_only_analysis_appids"], ["3"])
        self.assertEqual(expanded["bundle_member_priority_appids"], ["2", "3"])
        self.assertEqual([x["appid"] for x in expanded["prepared_required_items"]], ["1", "2", "3"])
        self.write(MANIFEST, expanded)
        self.assertEqual([x["appid"] for x in self.project()["ordered_items"]], ["2", "3", "1"])

    def test_fresh_ordinary_legacy_remains_candidate_not_automatic_refresh(self):
        from taste_steam_review_dossier_daily import load_contract
        from taste_steam_review_dossier_web import build_daily_work_manifest_web
        contract = load_contract(self.root / "config/taste_steam_review_dossier_contract.json")
        queue = [{"appid": "1", "key": "App_1", "title": "Game 1",
                  "work_required": ["evaluate_taste_fit"]}]
        members = {"2": {"appid": "2", "title": "Game 2"}}
        evidence = {"generated_at_utc": "2026-11-25T00:00:00Z",
                    "expires_at_utc": "2026-12-15T00:00:00Z"}
        with patch("taste_steam_review_dossier_web.load_dossier_if_present", return_value=evidence), \
             patch("taste_steam_review_dossier_web.dossier_state_strict", return_value="fresh"):
            legacy = build_daily_work_manifest_web(queue, contract, self.root / LEGACY,
                                                   now=NOW, bundle_members=members)
            active = build_daily_work_manifest_web(queue, contract, self.root / LEGACY,
                                                   now=NOW, bundle_members=members,
                                                   v3_category_candidates=True)
        self.assertEqual(legacy["prepared_required_items"], [])
        self.assertEqual([x["appid"] for x in active["prepared_required_items"]], ["1"])
        self.assertEqual(active["items"][0]["state"], "fresh")
        self.assertEqual(active["bundle_only_analysis_appids"], ["2"])

    def test_one_time_expansion_preserves_original_required_assignments_and_priority(self):
        import copy
        from build_taste_steam_review_dossier_work import (
            build_authorized_bundle_expansion, _rebind_snapshot_and_plan,
        )
        from taste_steam_review_dossier_daily import load_contract
        from taste_steam_review_dossier_web import build_daily_work_manifest_web
        from dossier_v3_canonical import _same_assignment
        contract = load_contract(self.root / "config/taste_steam_review_dossier_contract.json")
        queue = [
            {"appid": appid, "key": "App_" + appid, "title": "Game " + appid,
             "work_required": ["evaluate_taste_fit"]}
            for appid in ("1", "2")
        ]
        members = {appid: {"appid": appid, "title": "Game " + appid}
                   for appid in ("2", "3", "4")}
        base = _rebind_snapshot_and_plan(
            build_daily_work_manifest_web(queue, contract, self.root / LEGACY, now=NOW),
            contract)
        old = copy.deepcopy(base)
        expanded = build_authorized_bundle_expansion(
            base, contract, queue, self.root / LEGACY, family_graph=None,
            bundle_members=members, now=NOW)
        self.assertEqual(base, old)
        self.assertNotEqual(base["snapshot_id"], expanded["snapshot_id"])
        self.assertEqual(expanded["ordered_appids"], ["1", "2", "3", "4"])
        self.assertEqual(expanded["bundle_only_analysis_appids"], ["3", "4"])
        for row in old["prepared_required_items"]:
            _same_assignment(old, expanded, row["appid"], row["title"])
        self.write(MANIFEST, expanded)
        self.accept(4, OLD, "2026-11-25T00:00:00+00:00", "2026-12-15T00:00:00+00:00")
        self.assertEqual([x["appid"] for x in self.project()["ordered_items"]],
                         ["2", "3", "1"])
        with self.assertRaisesRegex(ValueError, "original Taste source"):
            build_authorized_bundle_expansion(
                base, contract, queue[:1], self.root / LEGACY, family_graph=None,
                bundle_members=members, now=NOW)
        with self.assertRaisesRegex(ValueError, "exact additive bundle scope"):
            build_authorized_bundle_expansion(
                base, contract, queue, self.root / LEGACY, family_graph=None,
                bundle_members={"2": members["2"]}, now=NOW)

    def test_one_time_expansion_real_frozen_december_11_scope(self):
        from build_taste_steam_review_dossier_work import (
            build_authorized_bundle_expansion, _read_jsonl,
        )
        from taste_steam_review_dossier_daily import load_contract
        from bundle_member_analysis import current_scope, live_members
        contract = load_contract(ROOT / "config/taste_steam_review_dossier_contract.json")
        grant = contract["scope"]["one_time_bundle_scope_expansion_20261211"]
        raw = (ROOT / MANIFEST).read_bytes()
        deep_path = ROOT / "data/production/pre_ai/progressive_pass2_work.json"
        if (blob_sha(raw) != grant["original_manifest_blob_sha"]
                or blob_sha(deep_path.read_bytes()) != "13ae39b8eee9628bea4cc4b5faf47c4d0a9c49cd"):
            self.skipTest("exact original December 11 source no longer checked out")
        original = json.loads(raw)
        deep = json.loads(deep_path.read_bytes())
        now = datetime.fromisoformat("2026-12-11T06:36:27+00:00")
        members, clock = current_scope(now)
        self.assertEqual(clock, deep["analysis_bundle_observed_at_utc"])
        members = live_members(members, now)
        private = set(deep["analysis_bundle_only_appids"]) & set(members)
        self.assertEqual(len(private), 576)
        candidate = build_authorized_bundle_expansion(
            original, contract,
            _read_jsonl(ROOT / contract["paths"]["taste_queue"]),
            Path(contract["paths"]["dossier_store_dir"]),
            family_graph=json.loads((ROOT / "data/production/pre_ai/family_graph.json").read_text()),
            bundle_members=members, now=now)
        # Absolute store paths change row path serialization; use the actual
        # producer's relative path below if needed.
        self.assertTrue(private <= set(candidate["ordered_appids"]))
        self.assertTrue(private <= set(candidate["bundle_member_priority_appids"]))
        self.assertEqual((ROOT / MANIFEST).read_bytes(), raw)

    def test_one_time_expansion_is_bound_to_exact_snapshot_blob_and_date(self):
        from datetime import timedelta
        from build_taste_steam_review_dossier_work import apply_authorized_bundle_expansion
        from taste_steam_review_dossier_daily import load_contract
        contract = load_contract(self.root / "config/taste_steam_review_dossier_contract.json")
        self.add(1)
        self.manifest()
        path = self.root / MANIFEST
        grant = {
            "owner": "github_control_plane",
            "prepared_for_date": "2026-12-02",
            "original_snapshot_id": CURRENT,
            "original_manifest_blob_sha": "0" * 40,
        }
        contract["scope"]["one_time_bundle_scope_expansion_20261211"] = grant
        kwargs = dict(queue_path=self.root / "unused", store_dir=self.root / LEGACY,
                      output_path=path, family_graph_path=None)
        before = path.read_bytes()
        with patch("bundle_member_analysis.current_scope") as scope:
            self.assertIsNone(apply_authorized_bundle_expansion(
                contract, now=NOW + timedelta(days=1), **kwargs))
            with self.assertRaisesRegex(ValueError, "original manifest bytes changed"):
                apply_authorized_bundle_expansion(contract, now=NOW, **kwargs)
            grant["original_snapshot_id"] = OLD
            self.assertIsNone(apply_authorized_bundle_expansion(contract, now=NOW, **kwargs))
            scope.assert_not_called()
        self.assertEqual(path.read_bytes(), before)

    def test_bundle_priority_preserves_reuse_and_order_inside_each_group(self):
        for appid, previous in [(1, False), (2, True), (3, False), (4, False)]:
            self.add(appid, previous)
        self.manifest()
        path = self.root / MANIFEST
        manifest = json.loads(path.read_text())
        manifest["bundle_member_priority_appids"] = ["2", "3", "4"]
        self.write(MANIFEST, manifest)
        self.accept(4, OLD, "2026-11-25T00:00:00+00:00", "2026-12-15T00:00:00+00:00")
        self.assertEqual([x["appid"] for x in self.project()["ordered_items"]], ["3", "2", "1"])

    def test_top150_marker_is_frozen_at_daily_boundary(self):
        from build_taste_steam_review_dossier_work import build_or_preserve_daily_work
        from bundle_work_selectivity import FIELD, select
        from taste_steam_review_dossier_daily import load_contract
        contract = load_contract(self.root / "config/taste_steam_review_dossier_contract.json")
        queue = self.root / "queue.jsonl"
        queue.write_text(json.dumps({"appid": "1", "key": "App_1", "title": "Game 1",
                          "work_required": ["evaluate_taste_fit"]}) + "\n")
        members = {"2": {"appid": "2", "title": "Game 2", "offer_ids": ["Sub_1"]}}
        def metadata(manifest, members, root, now):
            return select(manifest, members, {}, {}, score=lambda card: 0, now=now)
        out = self.root / MANIFEST
        args = dict(contract=contract, queue_path=str(queue), store_dir=self.root / LEGACY,
                    output_path=out, include_current_bundle_members=True, v3_category_candidates=True)
        with patch("bundle_member_analysis.current_members", return_value=members), \
             patch("bundle_work_selectivity.prepare", side_effect=metadata) as prepare:
            first, transition = build_or_preserve_daily_work(now=NOW, **args)
            self.assertEqual(transition["mode"], "built_new_daily_snapshot")
            self.assertIn(FIELD, first)
            self.write(MANIFEST, first)
            later, transition = build_or_preserve_daily_work(now=NOW + timedelta(hours=1), **args)
            self.assertEqual(transition["mode"], "preserved_same_day_snapshot")
            self.assertEqual(first, later)
            self.assertEqual(prepare.call_count, 1)
        from build_taste_steam_review_dossier_work import _snapshot_identity
        different = {**first, FIELD: {**first[FIELD], "rank_input_sha256": "2" * 64}}
        self.assertNotEqual(_snapshot_identity(different, contract), first["snapshot_id"])

    def test_top150_defers_only_new_private_preserves_original_scope(self):
        from bundle_work_selectivity import FIELD, select, deferred_private
        from site_v3_statistics import manual_progress
        for aid in range(1, 7):
            self.add(aid)
        self.manifest()
        manifest = json.loads((self.root / MANIFEST).read_text())
        manifest.update(ordered_appids=[str(a) for a in range(1, 7)],
                        bundle_member_priority_appids=["1", "3", "4", "5", "6"],
                        bundle_only_analysis_appids=["3", "4", "5", "6"])
        members = {a: {"offer_ids": [key]} for a, key in
                   (("1", "Sub_10"), ("3", "Sub_10"), ("4", "Sub_20"),
                    ("5", "Sub_30"), ("6", "Sub_40"))}
        verified = {"1": {"appid": "1", "title": "Game 1", "fit_status": "fit",
                          "fit_points": 50, "item_id": "verified",
                          "accepted_at_utc": NOW.isoformat()},
                    "2": {"appid": "2", "title": "Game 2", "fit_status": "not_fit",
                          "item_id": "verified-2", "accepted_at_utc": NOW.isoformat()}}
        manifest[FIELD] = select(manifest, members,
            {"1": {"title": "Game 1", "wishlist": False},
             "2": {"title": "Game 2", "wishlist": False}},
            verified, score=lambda card: card["deep_lite_fit_points"], now=NOW)
        self.write(MANIFEST, manifest)
        self.accept(5, CURRENT, "2026-12-01T00:00:00+00:00", "2026-12-21T00:00:00+00:00")
        self.write(INBOX / f"App_6--{CURRENT}.json", {})
        before = (self.root / MANIFEST).read_bytes()
        projection = self.project()
        self.assertEqual([row["appid"] for row in projection["ordered_items"]], ["1", "2", "3"])
        self.assertEqual(projection["counts"]["deferred_bundle_only"], 1)
        self.assertEqual(projection["counts"]["accepted_current_snapshot"], 1)
        self.assertEqual(projection["counts"]["already_submitted"], 1)
        self.assertEqual(projection["source_required_count"], 6)
        self.assertEqual((self.root / MANIFEST).read_bytes(), before)
        self.assertEqual(deferred_private(manifest, {"1", "3", "4", "7"}), {"4", "7"})
        stats = manual_progress(projection, snapshot=CURRENT,
            manifest_blob=projection["source_manifest_blob_sha"],
            required_count=6, accepted_count=1, accepted_today=1)
        self.assertEqual((stats["total"], stats["remaining"], stats["deferred_bundle_only"]), (5, 4, 1))

    def test_private_expired_history_is_not_fresh_or_reassigned(self):
        for appid in (1, 2, 3, 4, 5):
            self.add(appid, True)
        self.manifest()
        manifest = json.loads((self.root / MANIFEST).read_text())
        manifest["bundle_member_priority_appids"] = ["1", "2", "3", "4", "5"]
        manifest["bundle_only_analysis_appids"] = ["1", "3", "4", "5"]
        self.write(MANIFEST, manifest)
        self.accept(1, OLD, "2026-10-01T00:00:00+00:00", "2026-10-21T00:00:00+00:00")
        self.accept(2, OLD, "2026-10-01T00:00:00+00:00", "2026-10-21T00:00:00+00:00")
        self.accept(3, OLD, "2026-10-01T00:00:00+00:00", "2026-10-21T00:00:00+00:00")
        self.old(4, "2026-10-01T00:00:00+00:00")
        self.old(5, "2026-10-01T00:00:00+00:00")
        with patch("build_dossier_v3_manual_work.inspect_accepted",
                   side_effect=[{"verified": True}, {"verified": True}, ValueError("unproved receipt")]) as v3, \
             patch("build_dossier_v3_manual_work.inspect_accepted_legacy",
                   side_effect=[{"verified": True}, ValueError("invalid legacy")]) as legacy:
            p = self.project()
        self.assertEqual(p["counts"]["historical_bundle_reuse"], 2)
        self.assertEqual(p["counts"]["historical_ordinary_reuse"], 1)
        self.assertEqual(set(x["appid"] for x in p["ordered_items"]), {"3", "5"})
        self.assertEqual(p["work_count"], 2)
        self.assertEqual(v3.call_count, 3)
        self.assertEqual(legacy.call_count, 2)
        self.assertEqual(v3.call_args_list[0].kwargs["now"], datetime(2026, 10, 1, tzinfo=timezone.utc))
        self.assertEqual(legacy.call_args_list[0].kwargs["now"], datetime(2026, 10, 1, tzinfo=timezone.utc))
        from site_v3_statistics import manual_progress
        status = manual_progress(p, snapshot=CURRENT, manifest_blob=p["source_manifest_blob_sha"],
                                 required_count=5, accepted_count=0, accepted_today=0)
        self.assertEqual((status["fresh"], status["historical_bundle_reuse"],
                          status["ready"], status["remaining"]), (0, 2, 3, 2))
        self.assertEqual(status["historical_ordinary_reuse"], 1)

    def test_ordinary_aged_valid_evidence_unknown_category_is_not_reassigned(self):
        for appid in (1, 2, 3, 4):
            self.add(appid, previous=appid != 4)
        self.manifest()
        for appid, age in ((1, 20), (2, 100), (3, 365)):
            generated = NOW - timedelta(days=age)
            self.accept(appid, OLD, generated.isoformat(),
                        (generated + timedelta(days=20)).isoformat())
        with patch("build_dossier_v3_manual_work.inspect_accepted",
                   return_value={"verified": True}) as verify:
            result = self.project()
        self.assertEqual(verify.call_count, 3)
        self.assertEqual(result["counts"]["historical_ordinary_reuse"], 3)
        self.assertEqual([x["appid"] for x in result["ordered_items"]], ["4"])
        self.assertEqual(result["counts"]["missing_dossier"], 1)
        self.assertEqual(result["source_required_count"], 4)

    def test_latest_date_not_first_research_controls_refresh_order(self):
        self.add(1)
        self.add(2)
        self.manifest()
        self.accept(1, OLD, "2026-07-01T00:00:00+00:00", "2026-07-21T00:00:00+00:00")
        self.accept(1, OLDER, "2026-10-01T00:00:00+00:00", "2026-10-21T00:00:00+00:00")
        self.old(2, "2026-09-01T00:00:00+00:00")
        self.assertEqual([x["appid"] for x in self.project()["ordered_items"]], ["2", "1"])

    def test_current_acceptance_removes_item_without_rewriting_snapshot(self):
        self.add(1)
        self.add(2)
        self.manifest()
        before = self.project()
        self.accept(1, CURRENT, "2026-12-01T00:00:00+00:00", "2026-12-21T00:00:00+00:00")
        after = self.project()
        self.assertEqual(before["snapshot_id"], after["snapshot_id"])
        self.assertEqual(before["source_manifest_blob_sha"], after["source_manifest_blob_sha"])
        self.assertEqual([r["appid"] for r in after["ordered_items"]], ["2"])
        self.accept(2, CURRENT, "2026-12-01T00:00:00+00:00", "2026-12-21T00:00:00+00:00")
        self.assertEqual(self.project()["status"], "scope_exhausted")

    def test_validated_fresh_legacy_is_not_researched(self):
        self.add(1, True)
        self.add(2, True)
        self.manifest()
        for appid in (1, 2):
            self.old(appid, "2026-11-25T00:00:00+00:00", "2026-12-15T00:00:00+00:00")
        with patch("build_dossier_v3_manual_work.inspect_accepted_legacy",
                   side_effect=[{"verified": True}, ValueError("invalid legacy"), ValueError("invalid legacy")]):
            p = self.project()
        self.assertEqual(p["counts"]["fresh_legacy"], 1)
        self.assertEqual([x["appid"] for x in p["ordered_items"]], ["2"])

    def test_corrupt_other_snapshot_does_not_hide_work_as_fresh(self):
        self.add(1)
        self.manifest()
        self.accept(1, OLD, "2026-11-25T00:00:00+00:00", "2026-12-15T00:00:00+00:00")
        self.write(RECEIPTS / f"App_1--{OLDER}.json", {})
        self.assertEqual(self.project()["ordered_items"][0]["reason"], "refresh_required")

    def test_duplicate_source_assignment_rejected(self):
        self.add(1)
        self.add(1)
        self.manifest()
        with self.assertRaises(ValueError):
            self.project()


    def test_external_eligibility_guard_ignores_own_slot_churn(self):
        for appid in (1, 2, 3, 4):
            self.add(appid)
        self.manifest()
        initial = self.project()
        marker = eligibility_guard(initial)
        self.write(INBOX / f"App_1--{CURRENT}.json", {})
        pending = self.project()
        self.assertEqual(eligibility_guard(pending), marker)
        self.accept(1, CURRENT, "2026-12-01T00:00:00+00:00", "2026-12-21T00:00:00+00:00")
        accepted = self.project()
        self.assertEqual(eligibility_guard(accepted), marker)
        self.assertEqual([x["appid"] for x in accepted["ordered_items"]], ["2", "3", "4"])
        # Fresh other-snapshot evidence is an actual eligibility change.
        self.accept(2, OLD, "2026-11-25T00:00:00+00:00", "2026-12-15T00:00:00+00:00")
        external = self.project()
        self.assertNotEqual(eligibility_guard(external), marker)
        self.assertEqual([x["appid"] for x in external["ordered_items"]], ["3", "4"])
        # The external marker stays the same through further own publications.
        self.accept(3, CURRENT, "2026-12-01T00:00:00+00:00", "2026-12-21T00:00:00+00:00")
        self.assertEqual(eligibility_guard(self.project()), eligibility_guard(external))

    def test_external_guard_tracks_validated_fresh_legacy_and_binding(self):
        self.add(1, True)
        self.add(2)
        self.manifest()
        before = self.project()
        self.old(1, "2026-11-25T00:00:00+00:00", "2026-12-15T00:00:00+00:00")
        with patch("build_dossier_v3_manual_work.inspect_accepted_legacy", return_value={"verified": True}):
            fresh = self.project()
            self.assertNotEqual(eligibility_guard(fresh), eligibility_guard(before))
            self.assertEqual([x["appid"] for x in fresh["ordered_items"]], ["2"])
            self.accept(1, CURRENT, "2026-12-01T00:00:00+00:00", "2026-12-21T00:00:00+00:00")
            self.assertEqual(eligibility_guard(self.project()), eligibility_guard(fresh))
        self.assertEqual(eligibility_guard(fresh)["source_manifest_blob_sha"], fresh["source_manifest_blob_sha"])
        self.assertEqual(eligibility_guard(fresh)["snapshot_id"], CURRENT)


class NativeReviewCategoryProjection(unittest.TestCase):
    setUp = PriorityProjectionTests.setUp
    write = PriorityProjectionTests.write
    add = PriorityProjectionTests.add
    manifest = PriorityProjectionTests.manifest
    old = PriorityProjectionTests.old
    project = PriorityProjectionTests.project
    def test_original_category_source_reuse_preserves_receipt_specific_checks(self):
        from dossier_review_category import CategoryHistory, INDEX, MANIFEST
        from collections import Counter
        import subprocess
        calls = Counter()
        head = 'a' * 40
        snapshot = 'example'
        stamp = NOW - timedelta(hours=20)
        index = {"source_updated_at_utc": stamp.isoformat(),
                 "native_review_observations": {str(i): {"appid": str(i),
                     "source": "storebrowse_summary_filtered", "review_score": 8,
                     "review_count": 500, "observed_at_utc": stamp.isoformat()}
                     for i in (1, 2)}}
        def git(*args):
            calls[args[-1]] += 1
            if args[0] == 'show':
                docs = {str(INDEX): index, str(MANIFEST): {"snapshot_id": snapshot},
                        'config/dossier_v3_canonical_contract.json': {"source_authority": {
                            "review_category_evidence": {"maximum_observation_age_hours": 18}}}}
                return json.dumps(docs[args[-1].split(':', 1)[1]]).encode()
            raise AssertionError(args)
        # No current index in this fixture: exercise only original source lookup.
        history = CategoryHistory(self.root / 'absent', NOW)
        history.head = head
        history.git = git
        receipt = {"snapshot_id": snapshot, "original_issuance": {"pin": head,
                     "issued_at_utc": (stamp + timedelta(hours=17)).isoformat()}}
        with patch('dossier_review_category.subprocess.run') as ancestor:
            ancestor.return_value.returncode = 0
            row = history.original('1', receipt, NOW)
            self.assertEqual(row['review_score'], 8)
            row['review_score'] = 1  # caller cannot mutate shared source
            self.assertEqual(history.original('1', receipt, NOW)['review_score'], 8)
            self.assertEqual(history.original('2', receipt, NOW)['review_score'], 8)
            self.assertIsNone(history.original('2', {**receipt, 'snapshot_id': 'wrong'}, NOW))
            self.assertIsNone(history.original('2', receipt, stamp))
            late = {**receipt, 'original_issuance': {**receipt['original_issuance'],
                     'issued_at_utc': (stamp + timedelta(hours=19)).isoformat()}}
            self.assertIsNone(history.original('2', late, NOW))
            history.conflicts.add(('2', stamp.isoformat()))
            self.assertIsNone(history.original('2', receipt, NOW))
            self.assertEqual(ancestor.call_count, 1)
            self.assertEqual(sum(calls.values()), 3)
            # Different source HEAD must not reuse prior ancestry.
            history.head = 'b' * 40
            ancestor.return_value.returncode = 1
            self.assertIsNone(history.original('1', receipt, NOW))
            self.assertEqual(ancestor.call_count, 2)

    def test_native_category_history(self):
        from dossier_review_category import CategoryHistory, INDEX
        self.add(1, True)
        self.add(2, True)
        self.add(3)
        self.manifest()
        manifest = json.loads((self.root / MANIFEST).read_text())
        manifest.update(bundle_member_priority_appids=["2"], bundle_only_analysis_appids=["2"])
        self.write(MANIFEST, manifest)
        self.old(1, "2025-10-01T00:00:00+00:00", "2025-10-21T00:00:00+00:00")
        self.old(2, "2025-10-01T00:00:00+00:00", "2025-10-21T00:00:00+00:00")
        def git(*args):
            return subprocess.check_output(["git", "-C", str(self.root), *args],
                                           stderr=subprocess.DEVNULL)
        git("init", "-q")
        git("config", "user.email", "fixture@example.invalid")
        git("config", "user.name", "Offline fixture")
        def observe(when, scores):
            stamp = when.isoformat()
            self.write(INDEX, {"source_updated_at_utc": stamp,
                "native_review_observations": {str(aid): {"appid": str(aid),
                    "source": "storebrowse_summary_filtered", "review_score": score,
                    "review_count": 5000, "observed_at_utc": stamp}
                    for aid, score in scores.items()}})
            git("add", ".")
            git("commit", "-qm", "Offline source fixture")
        first = NOW - timedelta(days=100)
        observe(first, {1: 8, 2: 8})
        observe(NOW, {1: 8, 2: 9})
        with patch("build_dossier_v3_manual_work.inspect_accepted_legacy", return_value={"verified": True}):
            same = self.project()
            self.assertEqual({i["appid"] for i in same["ordered_items"]}, {"3"})
            self.assertEqual(same["review_category_evidence"]["1"]["baseline"]["kind"],
                             "first_monitoring_observation")
            self.assertEqual(same["review_category_evidence"]["1"]["baseline"]["observed_at_utc"],
                             first.isoformat())
            self.assertNotIn("2", same["review_category_evidence"])
            later = NOW + timedelta(hours=1)
            observe(later, {1: 9, 2: 5})
            changed = build_projection(self.root, now=later)
            self.assertEqual(changed["review_category_pending_appids"], ["1"])
            self.assertEqual({i["appid"] for i in changed["ordered_items"]}, {"1", "3"})
            self.assertEqual(changed["review_category_evidence"]["1"]["baseline"]["review_score"], 8)
            from site_v3_statistics import manual_progress
            status = manual_progress(changed, snapshot=CURRENT,
                manifest_blob=changed["source_manifest_blob_sha"], required_count=3,
                accepted_count=0, accepted_today=0)
            self.assertEqual(status["usable_dossier_count"], 2)
            self.assertEqual(status["review_category_pending"], 1)
            self.assertEqual(status["remaining"], 2)
            # Unknown or stale is never a trigger; returning to baseline drops
            # only unissued work. The original observation remains unchanged.
            self.assertNotIn("1", {i["appid"] for i in build_projection(
                self.root, now=later + timedelta(hours=31))["ordered_items"]})
            later += timedelta(hours=1)
            observe(later, {1: 5, 2: 5})
            self.assertEqual(build_projection(self.root, now=later)["review_category_pending_appids"], ["1"])
            later += timedelta(hours=1)
            observe(later, {1: 8, 2: 5})
            self.assertNotIn("1", {i["appid"] for i in build_projection(
                self.root, now=later)["ordered_items"]})
            # A second incompatible value at an identical native observation
            # clock is unknown, not a confirmed transition.
            observe(later, {1: 9, 2: 5})
            self.assertNotIn("1", CategoryHistory(self.root, later).current)


class FrozenReviewCategoryRecon(unittest.TestCase):
    @unittest.skipUnless(os.environ.get("GITHUB_HEAD_REF") ==
                         "implement/dossier-review-category-refresh-policy-01" or
                         (os.environ.get("GITHUB_HEAD_REF") ==
                          "fix/site-visual-history-scaling-regression-20261215-01" and
                          os.environ.get("DOSSIER_HISTORY_ACCEPTANCE") == "1"),
                         "task-scoped read-only census")
    def test_frozen_original_legacy_acceptance_and_age_only_projection(self):
        # The source snapshot is immutable and independent of the runner clock.
        # Only GitHub's existing PR CI reads the exact fixture; no Steam calls.
        pin = "d42118470a95efe5dc6efdbaffe269d34af1557b"
        prompt_pin = "5a296a98b256ea32ea1e0eb6e7d05b64ebefffc3"
        for commit in (pin, prompt_pin):
            if subprocess.run(["git", "-C", str(ROOT), "cat-file", "-e", commit + "^{commit}"],
                              capture_output=True).returncode:
                subprocess.run(["git", "-C", str(ROOT), "fetch", "--no-tags",
                                "--depth=1", "origin", commit], check=True)
        from build_dossier_v3_manual_work import legacy_history
        from taste_steam_review_dossier_daily import load_contract
        with tempfile.TemporaryDirectory() as td:
            fixture = Path(td) / "fixture"
            subprocess.run(["git", "-C", str(ROOT), "worktree", "add",
                            "--detach", str(fixture), pin], check=True)
            try:
                now = datetime.fromisoformat("2026-12-14T06:06:47.553077+00:00")
                original = json.loads((fixture / "data/production/pre_ai/dossier_v3_manual_work.json").read_text())
                manifest = json.loads((fixture / MANIFEST).read_text())
                ready = json.loads((fixture / "data/production/pre_ai/dossier_v3_resume_ready.json").read_text())
                self.assertEqual(original["work_count"], 265)
                self.assertEqual(original["source_required_count"], 1138)
                self.assertEqual(original["counts"]["missing_dossier"], 249)
                refresh = [x for x in original["ordered_items"] if x["reason"] == "refresh_required"]
                self.assertEqual(len(refresh), 16)
                self.assertFalse(set(x["appid"] for x in refresh) &
                                 set(x["appid"] for x in ready["ordered_items"]))
                contract = load_contract(fixture / "config/taste_steam_review_dossier_contract.json")
                genuine, invalid = [], []
                for item in refresh:
                    exists, date, valid = legacy_history(fixture, item["appid"], item["title"],
                        now=now, ttl=manifest["ttl_days"], contract=contract, allow_historical=True)
                    self.assertTrue(exists)
                    self.assertIsNotNone(date)
                    (genuine if valid else invalid).append(item["appid"])
                self.assertTrue({"1053710", "1015940"} <= set(invalid))
                result = build_projection(fixture, now=now)
                before_ids = {x["appid"] for x in original["ordered_items"]}
                after_ids = {x["appid"] for x in result["ordered_items"]}
                print("FROZEN_REVIEW_CATEGORY_AGE_ONLY_CENSUS", json.dumps({
                    "pin": pin, "before": original["work_count"], "after": result["work_count"],
                    "strict_valid_aged": genuine, "strict_invalid": invalid,
                    "removed": sorted(before_ids - after_ids), "added": sorted(after_ids - before_ids),
                    "counts": result["counts"], "native_category_proved": 0,
                }, sort_keys=True))
                self.assertFalse(set(genuine) & after_ids)
                self.assertTrue(set(invalid) <= after_ids)
                self.assertEqual(len(after_ids), result["work_count"])
                self.assertEqual(sum(result["counts"].values()), 1138)
                self.assertEqual(subprocess.check_output(
                    ["git", "-C", str(fixture), "status", "--porcelain"]), b"")
            finally:
                subprocess.run(["git", "-C", str(ROOT), "worktree", "remove",
                                "--force", str(fixture)], check=True)


    @unittest.skipUnless(os.environ.get("GITHUB_HEAD_REF") ==
                         "implement/dossier-review-category-refresh-policy-01" or
                         (os.environ.get("GITHUB_HEAD_REF") ==
                          "fix/site-visual-history-scaling-regression-20261215-01" and
                          os.environ.get("DOSSIER_HISTORY_ACCEPTANCE") == "1"),
                         "task-scoped read-only census")
    def test_latest_prechange_scope_reconciliation(self):
        pin = "f0558e9e431ec18ab5a3feaed19b35fe4490ba9e"
        for commit in (pin, "5a296a98b256ea32ea1e0eb6e7d05b64ebefffc3"):
            if subprocess.run(["git", "-C", str(ROOT), "cat-file", "-e", commit + "^{commit}"],
                              capture_output=True).returncode:
                subprocess.run(["git", "-C", str(ROOT), "fetch", "--no-tags",
                                "--depth=1", "origin", commit], check=True)
        with tempfile.TemporaryDirectory() as td:
            fixture = Path(td) / "fixture"
            subprocess.run(["git", "-C", str(ROOT), "worktree", "add",
                            "--detach", str(fixture), pin], check=True)
            try:
                now = datetime.fromisoformat("2026-12-14T07:22:07.765624+00:00")
                original = json.loads((fixture / "data/production/pre_ai/dossier_v3_manual_work.json").read_text())
                ready = json.loads((fixture / "data/production/pre_ai/dossier_v3_resume_ready.json").read_text())
                self.assertEqual(original["source_required_count"], 1106)
                self.assertEqual(original["work_count"], 259)
                self.assertEqual(original["counts"]["missing_dossier"], 242)
                refresh = {x["appid"] for x in original["ordered_items"] if x["reason"] == "refresh_required"}
                self.assertEqual(len(refresh), 17)
                self.assertFalse(refresh & {x["appid"] for x in ready["ordered_items"]})
                result = build_projection(fixture, now=now)
                before_ids = {x["appid"] for x in original["ordered_items"]}
                after_ids = {x["appid"] for x in result["ordered_items"]}
                removed = before_ids - after_ids
                known_valid = {"1041720","1058450","1061090","1084160","1089090","1149620","1227890","1282100",
                               "1372110","1378040","1435790","15100","201870","361420"}
                self.assertTrue(known_valid <= removed <= refresh)
                self.assertTrue({"1053710", "1015940"} <= after_ids)
                self.assertFalse(after_ids - before_ids)
                self.assertEqual(sum(result["counts"].values()), 1106)
                self.assertEqual(result["work_count"], len(after_ids))
                self.assertEqual(result["work_count"], 244)
                print("LATEST_PRECHANGE_REVIEW_CATEGORY_CENSUS", json.dumps({
                    "pin": pin, "before": len(before_ids), "after": len(after_ids),
                    "removed": sorted(removed), "retained_refresh": sorted(refresh & after_ids),
                    "ready_overlap": [], "counts": result["counts"], "native_category_proved": 0,
                }, sort_keys=True))
                self.assertEqual(subprocess.check_output(
                    ["git", "-C", str(fixture), "status", "--porcelain"]), b"")
            finally:
                subprocess.run(["git", "-C", str(ROOT), "worktree", "remove",
                                "--force", str(fixture)], check=True)


if __name__ == "__main__":
    unittest.main()

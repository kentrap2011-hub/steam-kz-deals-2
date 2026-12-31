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


class DeepLiteWorkPriorityTest(unittest.TestCase):
    def test_verified_top100_winners_not_alternatives_and_stable_groups(self):
        import purchase_v3_publication as pub
        policy = {"contract": "DEEP-LITE-QUEUE-POLICY-V1",
                  "ordinary_repeat_minimum_calendar_months": 6, "calendar_timezone": "Europe/Samara",
                  "group_order": ["top100_bundle", "standalone", "other_bundle"], "top100_limit": 100}
        cfg = {"queue_policy": policy}
        stamp = "2026-12-29T10:00:00+00:00"
        end = "2027-01-03T00:00:00+00:00"
        now = deep_lite.utc("2026-12-29T11:00:00Z")
        def member(a, key):
            return {"appid": a, "title": "Game "+a, "offer_ids": [key],
                    "offer_observations": {key: {"observed_at_utc": stamp, "end_utc": end}}}
        def inventory(a):
            return {"appid": a, "title": "Game "+a, "app_type": "game", "ownership": "unowned"}
        def offer(rank, ids):
            key = "Sub_"+str(rank)
            url = "https://store.steampowered.com/sub/"+str(rank)+"/"
            return {"offer_id": key, "rank": rank, "anchor_family_id": "game:"+str(9000+rank),
                    "score": 40, "price_rub": 100, "price_kzt": 500, "end_utc": end,
                    "store_url": url, "automatic_purchase_authorized": False,
                    "content_inventory": [inventory(a) for a in ids],
                    "purchase_alternatives": [{"offer_id": "Sub_101",
                                                "content_inventory": [inventory("8"), inventory("9")]}]}
        def card(row):
            return {"id": row["anchor_family_id"], "priority_rank": row["rank"], "purchase_v3": row,
                    "current_price_rub": row["price_rub"], "current_price_kzt": row["price_kzt"],
                    "sale_end_utc": row["end_utc"], "web_url": row["store_url"]}
        offers = [offer(n, [str(9000+n)]) for n in range(1,99)] + [
            offer(99, ["1","2"]), offer(100, ["3","4"])]
        view = {"mode": "optional_purchase_ranking_v3", "publication_allowed": True,
                "canonical_v2_retained": False, "ranking_authority": pub.RANKING_AUTHORITY,
                "source_mailing_updated_at_utc": stamp, "commercial_observed_at_utc": stamp,
                "semantic_snapshot_at_utc": stamp, "source_observation_sha256": "a"*64,
                "source_sale_sha256": "a"*64, "bindings": {}, "items": offers,
                "catalog_items": list(map(card, offers)), "item_count": 100}
        status = {"status": "available", "source_mailing_updated_at_utc": stamp,
                  "verified_at_utc": stamp, "verified_view_sha256": pub.view_sha256(view)}
        visual = {"purchase_ranking_authority": pub.RANKING_AUTHORITY, pub.VIEW: view,
                  "purchase_v3_status": status}
        source = {"analysis_bundle_observed_at_utc": stamp, "analysis_bundle_only_appids": ["1","3","8"],
                  "analysis_bundle_members": {a: member(a, k) for a,k in
                    [("1","Sub_99"),("2","Sub_99"),("3","Sub_100"),("4","Sub_100"),
                     ("8","Sub_101"),("9","Sub_101"),("9001","Sub_1")]}}
        def game(a, variant=""):
            return {"appid": a, "title": "Game "+a, "item_id": a+variant,
                    "family_id": "game:"+a, "taste_subject_key": "App_"+a,
                    "semantic_input": {"semantic_condition": {"base_appids": [a]}}}
        original = [game(a) for a in ["8","2","5","3","1","9","4","6","9001"]]
        state = {"entries": {"old": {"appid": "2"}, "old2": {"appid": "5"}}}
        with patch.object(deep_lite, "load", return_value=visual), \
             patch.object(pub, "mode", return_value="visible"), \
             patch.object(pub, "bindings", return_value={}), \
             patch.object(pub, "digest", return_value="a"*64):
            items = copy.deepcopy(original)
            evidence = deep_lite.queue_priority(source, items, state, now, cfg)
            self.assertEqual(evidence["ranking_status"], "verified")
            self.assertEqual([x["appid"] for x in items], ["3","1","4","2","9","6","9001","5","8"])
            self.assertEqual(evidence["items"]["3"]["top100_offers"], {"Sub_100":100})
            self.assertEqual(evidence["items"]["9"]["group"], "standalone")
            self.assertEqual(evidence["items"]["8"]["group"], "other_bundle")
            self.assertEqual(evidence["items"]["9001"]["group"], "standalone")
            # An ambiguous AppID cannot be promoted/rebind the issued identity.
            duplicates = [game("2","original"), game("2","other"), game("6")]
            ev = deep_lite.queue_priority(source, duplicates, state, now, cfg)
            self.assertEqual([x["item_id"] for x in duplicates], ["6","2original","2other"])
            self.assertEqual(ev["items"]["2original"]["classification"], "ambiguous_appid")
            status["status"] = "stale"
            unknown = copy.deepcopy(original)
            ev = deep_lite.queue_priority(source, unknown, state, now, cfg)
            self.assertEqual(ev["ranking_status"], "unknown")
            self.assertFalse(any(x["group"] == "top100_bundle" for x in ev["items"].values()))
            self.assertEqual(ev["items"]["3"]["classification"], "unknown_rank_or_scope")
            status["status"] = "available"
            status["verified_view_sha256"] = "0"*64
            self.assertEqual(deep_lite.current_top100_bundle_members(source,now,policy), (None,{}))
            status["verified_view_sha256"] = pub.view_sha256(view)
            different = {**source, "analysis_bundle_observed_at_utc": "2026-12-29T09:00:00Z"}
            self.assertEqual(deep_lite.current_top100_bundle_members(different,now,policy), (None,{}))
            # A genuine ranking change is evaluated anew, not memoized.
            offers[-1]["content_inventory"] = [inventory("8"), inventory("9")]
            source["analysis_bundle_members"]["8"] = member("8","Sub_100")
            source["analysis_bundle_members"]["9"] = member("9","Sub_100")
            status["verified_view_sha256"] = pub.view_sha256(view)
            self.assertIn("8", deep_lite.current_top100_bundle_members(source,now,policy)[1])
            self.assertNotIn("3", deep_lite.current_top100_bundle_members(source,now,policy)[1])

    def test_top150_gate_filters_only_new_private_deep_work(self):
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
        self.assertEqual([x["appid"] for x in work["items"]], ["1", "2", "3"])
        self.assertEqual(work[FIELD]["deferred_pending_count"], 1)
        self.assertEqual({i["appid"] for i in matches.call_args.args[1]}, set(ordinary + private))
        self.assertEqual(source["items"], items)

    def test_retired_scope_cannot_authorize_ordinary_or_still_live_assignment(self):
        old = {"bundle_analysis_scope": {"contract": "BUNDLE-MEMBER-ANALYSIS-SCOPE-V1",
            "observed_at_utc": "2026-12-10T08:00:00Z", "appids": ["3"], "private_appids": []}}
        current = {"bundle_analysis_scope": {**old["bundle_analysis_scope"],
                   "observed_at_utc": "2026-12-11T08:00:00Z", "appids": []}}
        self.assertFalse(deep_lite._retired_bundle_assignment(old, current, {"appid": "3"}, "a"*40))
        old["bundle_analysis_scope"]["private_appids"] = ["3"]
        current["bundle_analysis_scope"]["appids"] = ["3"]
        self.assertFalse(deep_lite._retired_bundle_assignment(old, current, {"appid": "3"}, "a"*40))

    def test_bundle_relevance_requires_positive_continuity_and_expiry(self):
        from datetime import datetime, timezone
        from bundle_member_analysis import continuous_bundle_relevance
        def stamp(day, hour=8):
            return datetime(2026, 12, day, hour, tzinfo=timezone.utc)
        def snapshot(day, end, route):
            return {"3": {"title": "Game 3", "offer_ids": [route],
                "offer_observations": {route: {"observed_at_utc": stamp(day).isoformat(),
                    "end_utc": stamp(end).isoformat()}}}}
        old = snapshot(8, 10, "Bundle_1")
        current = snapshot(9, 12, "Sub_2")
        now = stamp(9, 10)
        self.assertIsNotNone(continuous_bundle_relevance("3", stamp(8, 10), current,
            [(stamp(8), old)], now))
        self.assertIsNone(continuous_bundle_relevance("3", stamp(8, 10), current,
            [], now))
        self.assertIsNone(continuous_bundle_relevance("3", stamp(8, 10), current,
            [(stamp(8), snapshot(8, 9, "Bundle_1"))], now))
        self.assertIsNone(continuous_bundle_relevance("3", stamp(8, 10), current,
            [(stamp(8), old)], stamp(12)))

    def test_bundle_relevance_expired_alternative_does_not_break_live_route(self):
        from datetime import datetime, timezone
        from bundle_member_analysis import continuous_bundle_relevance
        def stamp(day, hour=8):
            return datetime(2026, 12, day, hour, tzinfo=timezone.utc)
        def snapshot(day, ends):
            return {"3": {"title": "Game 3", "offer_ids": sorted(ends),
                "offer_observations": {key: {"observed_at_utc": stamp(day).isoformat(),
                    "end_utc": end.isoformat() if end is not None else None}
                    for key, end in ends.items()}}}
        old = snapshot(8, {"Bundle_1": stamp(12)})
        current = snapshot(9, {"Bundle_1": stamp(12), "Sub_2": stamp(9, 9)})
        now = stamp(9, 10)
        archive = [(stamp(8), old), (stamp(9), current)]
        proof = continuous_bundle_relevance("3", stamp(8, 10), current, archive, now)
        self.assertIsNotNone(proof)
        self.assertEqual(proof["current_offer_ids"], ["Bundle_1"])
        self.assertEqual(proof["contract"], "BUNDLE-MEMBER-RELEVANCE-V1")
        self.assertIsNone(continuous_bundle_relevance("3", stamp(8, 10), current,
            archive, stamp(12)))
        # A conflicting immutable same-stamp observation must still fail closed.
        conflict = snapshot(9, {"Bundle_1": stamp(11), "Sub_2": stamp(9, 9)})
        self.assertIsNone(continuous_bundle_relevance("3", stamp(8, 10), current,
            [(stamp(8), old), (stamp(9), conflict)], now))
        unknown = snapshot(9, {"Bundle_1": None, "Sub_2": stamp(9, 9)})
        self.assertIsNone(continuous_bundle_relevance("3", stamp(8, 10), unknown,
            [(stamp(8), old), (stamp(9), unknown)], now))
        self.assertIsNone(continuous_bundle_relevance("3", stamp(8, 10), current,
            [(stamp(9), current)], now))

    def test_bundle_history_overlapping_windows_reuse_exact_committed_observations(self):
        import os
        from datetime import datetime, timezone
        import bundle_member_analysis as bundle
        import dossier_v3_canonical as canonical

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            def git(*args, env=None):
                return subprocess.check_output(
                    ["git", "-C", str(root), *args], text=True, env=env).strip()
            git("init", "-q")
            git("config", "user.name", "Fixture")
            git("config", "user.email", "steam-kz-bot@users.noreply.github.com")
            path = root / "data/production/pre_ai/progressive_pass2_work.json"
            path.parent.mkdir(parents=True)
            expected = []
            for day in (8, 9, 10):
                stamp = datetime(2026, 12, day, 8, tzinfo=timezone.utc)
                members = {"3": {"title": "Game 3", "offer_ids": ["Bundle_1"],
                    "offer_observations": {"Bundle_1": {
                        "observed_at_utc": stamp.isoformat(),
                        "end_utc": "2026-12-15T08:00:00+00:00"}}}}
                path.write_text(json.dumps({
                    "analysis_bundle_observed_at_utc": stamp.isoformat(),
                    "analysis_bundle_members": members}), encoding="utf-8")
                git("add", ".")
                env = {**os.environ, "GIT_AUTHOR_DATE": stamp.isoformat(),
                       "GIT_COMMITTER_DATE": stamp.isoformat()}
                git("commit", "-qm", "Refresh atomic pre-AI payload", env=env)
                expected.insert(0, (stamp, members))
            head = git("rev-parse", "HEAD")
            # Working-tree bytes are not an observation.
            path.write_text("{}", encoding="utf-8")
            bundle._committed_relevance_observation.cache_clear()
            bundle._committed_relevance_history.cache_clear()
            bundle.committed_relevance_history.cache_clear()
            self.addCleanup(bundle._committed_relevance_observation.cache_clear)
            self.addCleanup(bundle._committed_relevance_history.cache_clear)
            self.addCleanup(bundle.committed_relevance_history.cache_clear)
            with patch.object(canonical, "_git_bytes", wraps=canonical._git_bytes) as read:
                long = bundle.committed_relevance_history(str(root), head, "2026-12-08T00:00:00+00:00")
                short = bundle.committed_relevance_history(str(root), head, "2026-12-09T00:00:00+00:00")
                self.assertEqual(long, tuple(expected))
                self.assertEqual(short, tuple(expected[:2]))
                self.assertEqual(read.call_count, 3)
                with self.assertRaises(ValueError):
                    bundle._committed_relevance_observation(str(root), "HEAD")
            now = datetime(2026, 12, 10, 10, tzinfo=timezone.utc)
            accepted = datetime(2026, 12, 9, 10, tzinfo=timezone.utc)
            current = expected[0][1]
            self.assertEqual(bundle.continuous_bundle_relevance("3", accepted, current, long, now),
                             bundle.continuous_bundle_relevance("3", accepted, current, short, now))
            self.assertIsNotNone(bundle.continuous_bundle_relevance("3", accepted, current, short, now))

    def test_bundle_relevance_no_live_known_end_rejects_before_history(self):
        from datetime import datetime, timezone, timedelta
        from unittest.mock import patch
        from bundle_member_analysis import current_relevance_proof
        now = datetime(2026, 12, 12, 16, 36, tzinfo=timezone.utc)
        seen = now - timedelta(hours=6)
        accepted = now - timedelta(days=2)
        def scope(end, observed=seen):
            return {"analysis_bundle_members": {"3": {
                "offer_ids": ["Bundle_1"],
                "offer_observations": {"Bundle_1": {
                    "observed_at_utc": observed.isoformat(),
                    "end_utc": end.isoformat() if end is not None else None}}}}}
        with patch("bundle_member_analysis.committed_relevance_history",
                   side_effect=AssertionError("impossible current proof must not read history")):
            for source in ({}, scope(now), scope(None),
                           scope(now + timedelta(days=1), now - timedelta(hours=31))):
                self.assertIsNone(current_relevance_proof("3", accepted.isoformat(), source, now,
                                                         head="a"*40))
        # A viable current route still requires and consumes historical evidence.
        with patch("bundle_member_analysis.committed_relevance_history", return_value=()) as archive:
            self.assertIsNone(current_relevance_proof("3", accepted.isoformat(),
                scope(now + timedelta(days=1)), now, head="a"*40))
            archive.assert_called_once()

    def test_typed_bundle_members_include_alternatives_and_exclude_extras(self):
        from datetime import datetime, timezone
        from bundle_member_analysis import select_members, typed_games
        now = datetime(2026, 12, 10, tzinfo=timezone.utc)
        metadata = {"entries": {}}
        for appid, kind in [("1", "game"), ("2", "game"), ("3", "game"), ("4", "game"), ("5", "dlc"), ("6", "unknown")]:
            key = "App_" + appid
            metadata["entries"][key] = {"key": key, "entity_kind": "app", "steam_id": appid,
                "app_type": kind, "store_name": "Title " + appid, "metadata_source": "IStoreBrowseService/GetItems"}
        games = typed_games(metadata, {})
        def offer(key, members, **extra):
            return {"id": key, "entitlement_ids": members, "contents_complete": True,
                    "discount_percent": 70, "final_kzt": 1000, **extra}
        offers = {
            "Bundle_1": offer("Bundle_1", ["1", "2", "5", "6"]),
            "Bundle_2": offer("Bundle_2", ["2", "3", "4"]),
            "Bundle_3": offer("Bundle_3", ["1", "4"], end_utc="2026-12-09T00:00:00Z"),
            "Sub_4": offer("Sub_4", ["1", "5", "6"]),
            "Sub_5": offer("Sub_5", ["1", "3"], discount_percent=0),
        }
        result = select_members(offers, games, {"source": "fixture", "owned_appids": ["4"]},
            {"maximum_current_paid_price_kzt": 4500, "minimum_current_discount_percent": 50}, now)
        self.assertEqual(set(result), {"1", "2", "3"})
        self.assertEqual(result["2"]["offer_ids"], ["Bundle_1", "Bundle_2"])

    def test_never_analyzed_first_across_primary_and_backfill(self):
        def row(appid):
            return {
                "appid": appid, "work_id": "work-" + appid,
                "profile_pin_sha256": "new-pin", "profile_semantic_sha256": "new-profile",
                "dossier_path": "dossier-" + appid, "dossier_content_sha256": "new-dossier",
                "authorization_id": "auth-" + appid,
                "semantic_input": {"title": "Game " + appid},
                "family_id": "family-" + appid, "taste_subject_key": "subject-" + appid,
                "taste_fingerprint": "fingerprint-" + appid,
                "candidate_context_sha256": "context-" + appid,
                "semantic_generation_id": "generation", "work_mode": "normal_first_pass",
            }

        primary = [row(a) for a in ("10", "20", "30", "40", "50")]
        backfill = [row(a) for a in ("60", "70", "80")]
        source = {
            "contract": "PROGRESSIVE-PASS2-WORK-V1", "implemented": True,
            "pass2_active": True, "items": primary,
            "profile_pin": {"contract": "PROGRESSIVE-PROFILE-PIN-V1",
                            "pin_sha256": "new-pin",
                            "profile_identity": {"blob_sha": "blob", "content_sha256": "content"}},
            "semantic_bindings": {"profile_semantic_sha256": "new-profile"},
        }
        # Historical accepted results are independent of current input identity.
        # Include multiple versions, non-fit results, and one exact completed item.
        state = {"entries": {
            "old-10": {"appid": "10", "profile_semantic_sha256": "old-profile"},
            "older-10": {"appid": "10", "dossier_content_sha256": "old-dossier"},
            "old-30": {"appid": "30", "fit_status": "not_fit", "fit_points": None},
            "old-60": {"appid": 60},
            deep_lite.item_id(primary[-1]): {
                **{k: primary[-1][k] for k in deep_lite.IDENTITY_FIELDS if k != "item_id"},
                "item_id": deep_lite.item_id(primary[-1]),
                "title": "Game 50", "fit_status": "fit", "fit_points": 40,
            },
        }, "order": []}
        before = copy.deepcopy(state)
        with patch.object(deep_lite, "contract", return_value={"active": True, "status": "production_active"}), \
             patch.object(deep_lite, "anchors", return_value=[{"anchor_id": "a", "fit_points": 40}]), \
             patch.object(deep_lite, "_current_v3_backfill", return_value=backfill), \
             patch.object(deep_lite, "exact_dossier", side_effect=lambda item, at=None: (
                 None if item["appid"] != "80" else (_ for _ in ()).throw(ValueError("blocked")))):
            work = deep_lite.build_work(source, state)
            repeated = deep_lite.build_work(source, state)
            bundle_work = deep_lite.build_work({**source, "analysis_bundle_members": {
                "10": {"appid": "10", "title": "Game 10"},
                "70": {"appid": "70", "title": "Game 70"},
                "50": {"appid": "50", "title": "Game 50"},
            }}, state)
        self.assertEqual([r["appid"] for r in bundle_work["items"]], ["70", "10", "20", "40", "30", "60"])
        self.assertEqual([r["appid"] for r in work["items"]], ["20", "40", "70", "10", "30", "60"])
        self.assertEqual(work["blocked"], [{"appid": "80", "reason": "blocked"}])
        self.assertEqual(state, before)
        self.assertEqual(work, repeated)
        for item in work["items"]:
            original = next(r for r in primary + backfill if r["appid"] == item["appid"])
            self.assertEqual(item["item_id"], deep_lite.item_id(original))
        self.assertEqual(deep_lite.expand_work(deep_lite.compact_work(work)), work)
        material = {k: v for k, v in work.items()
                    if k not in ("manual_manifest_id", "manual_submission_path")}
        self.assertEqual(deep_lite.sha256(material), work["manual_manifest_id"])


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

    def test_manual_partial_batch_accepts_only_submitted_rows(self):
        # The existing GitHub intake accepts an exact subset of a pinned
        # assignment. RESUME controls the 40-result transport threshold;
        # do not mark omitted eligible rows as completed or change scoring.
        work, batch = self.manual_fixture()
        batch["ranked_games"] = batch["ranked_games"][:4]
        state, report = deep_lite.ingest_manual_batch(
            work, "batch_example.json", batch, starting_state=self.empty_state()
        )
        self.assertEqual(len(report["accepted"]), 4)
        self.assertFalse(report["rejected"])
        self.assertEqual(set(state["entries"]), {r["item_id"] for r in work["items"][:4]})
        self.assertTrue(all(r["item_id"] not in state["entries"] for r in work["items"][4:]))
        self.assertEqual([state["entries"][k]["appid"] for k in state["order"]],
                         [r["appid"] for r in batch["ranked_games"]])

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
            deep_lite.dump_work(work_path, old)
            git("add", ".")
            git("commit", "-m", "lossless serialization migration with identical manifest ID")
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

    def test_retired_private_reservation_accepts_exact_original_batch(self):
        import deep_lite_reserved_batches as reserved
        import dossier_v3_canonical as canonical
        old, batch = self.manual_fixture()
        old["items"] = old["items"][:1]
        batch["ranked_games"] = batch["ranked_games"][:1]
        appid = old["items"][0]["appid"]
        old["bundle_analysis_scope"] = {"contract": "BUNDLE-MEMBER-ANALYSIS-SCOPE-V1",
            "observed_at_utc": "2026-12-10T08:00:00Z", "appids": [appid], "private_appids": [appid]}
        old.update(mode="production_active", active=True)
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            def git(*args):
                return subprocess.check_output(["git", "-C", td, *args], stderr=subprocess.DEVNULL).decode().strip()
            git("init")
            git("config", "user.name", "test")
            git("config", "user.email", reserved.WRITER_EMAIL)
            git("commit", "--allow-empty", "-m", "Original source")
            pin = git("rev-parse", "HEAD")
            inbox = root / reserved.INBOX_PATH
            issued = reserved.issue_ready_batches(old, pin, inbox)
            self.assertEqual(len(issued), 1)
            path = next(inbox.glob("ready_*.work"))
            issued_bytes = path.read_bytes()
            original = deep_lite.expand_work(deep_lite.load(path))
            git("add", ".")
            git("commit", "-m", reserved.WRITER_MESSAGE)
            origin = git("rev-parse", "HEAD")
            current = {**old, "items": [], "bundle_analysis_scope": {
                **old["bundle_analysis_scope"], "observed_at_utc": "2026-12-11T08:00:00Z",
                "appids": [], "private_appids": []}}
            self.assertEqual(reserved.issue_ready_batches(current, origin, inbox), [])
            self.assertEqual(path.read_bytes(), issued_bytes)
            batch["manifest_id"] = issued[0]
            rel = original["manual_submission_path"]
            deep_lite.dump(root / rel, batch)
            git("add", ".")
            git("commit", "-m", "Submit original batch")
            with patch.object(ingest_deep_lite, "ROOT", root):
                self.assertEqual(ingest_deep_lite.committed_manual_work(rel, batch, with_origin=True),
                                 (original, origin))
            real_read = canonical._git_bytes
            def read(repo, rev, filename):
                return real_read(root if filename == reserved.reservation_path(original) else repo, rev, filename)
            with patch.object(canonical, "_git_bytes", side_effect=read):
                baseline, _ = deep_lite.ingest_manual_batch(original, rel, batch, starting_state=self.empty_state())
                saved, report = deep_lite.ingest_manual_batch(original, rel, batch,
                    starting_state=self.empty_state(), current_work=current, retired_origin=origin)
                self.assertEqual(len(report["accepted"]), 1, report)
                entry = next(iter(saved["entries"].values()))
                base = next(iter(baseline["entries"].values()))
                self.assertEqual(entry["fit_points"], base["fit_points"])
                self.assertEqual(entry["result_sha256"], base["result_sha256"])
                self.assertEqual(entry["bundle_historical_acceptance"]["original_work_commit"], origin)
                self.assertFalse(current["items"])
                self.assertEqual(path.read_bytes(), issued_bytes)
                rejected, report = deep_lite.ingest_manual_batch(original, rel, batch,
                    starting_state=self.empty_state(), current_work=current, retired_origin=None)
                self.assertFalse(rejected["entries"])
                self.assertEqual(len(report["rejected"]), 1)

    def test_compact_only_historical_manifest(self):
        old, _, batch = self.historical_manual_fixture()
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
            deep_lite.dump_work(work_path, old)
            git("add", ".")
            git("commit", "-m", "prepare compact assignment")
            deep_lite.dump(root / rel, batch)
            git("add", ".")
            git("commit", "-m", "submit exact compact assignment")
            with patch.object(ingest_deep_lite, "ROOT", root), patch.object(deep_lite, "WORK", work_path):
                self.assertEqual(ingest_deep_lite.committed_manual_work(rel, batch), old)

    def test_shared_anchors_roundtrip_and_semantics(self):
        old, batch = self.manual_fixture()
        compact = deep_lite.compact_work(old)
        self.assertEqual(compact["reference_anchors"], old["items"][0]["reference_anchors"])
        self.assertTrue(all("reference_anchors" not in row for row in compact["items"]))
        self.assertEqual(deep_lite.expand_work(compact), old)
        self.assertEqual(deep_lite.expand_work(old), old)
        self.assertEqual(deep_lite.sha256(deep_lite.expand_work(compact)), deep_lite.sha256(old))
        self.assertEqual(compact["manual_manifest_id"], old["manual_manifest_id"])
        self.assertLess(len(json.dumps(compact)), len(json.dumps(old)))
        before = deep_lite.ingest_manual_batch(old, "batch_example.json", batch,
                     starting_state=self.empty_state(), accepted_at="2026-12-01T00:00:00Z")
        after = deep_lite.ingest_manual_batch(deep_lite.expand_work(compact), "batch_example.json", batch,
                     starting_state=self.empty_state(), accepted_at="2026-12-01T00:00:00Z")
        self.assertEqual(before, after)
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "work.json"
            deep_lite.dump_work(p, old)
            self.assertEqual(deep_lite.load(p), compact)
            self.assertEqual(deep_lite.expand_work(deep_lite.load(p)), old)

    def test_compaction_fails_closed_and_empty_queue_is_unchanged(self):
        old, _ = self.manual_fixture()
        empty = {**old, "items": []}
        self.assertEqual(deep_lite.compact_work(empty), empty)
        compact = deep_lite.compact_work(old)
        mixed = copy.deepcopy(compact)
        mixed["items"][0]["reference_anchors"] = compact["reference_anchors"]
        with self.assertRaises(ValueError):
            deep_lite.expand_work(mixed)
        with self.assertRaises(ValueError):
            deep_lite.expand_work({**compact, "reference_anchors": []})
        unequal = copy.deepcopy(old)
        unequal["items"][0]["reference_anchors"] = list(reversed(unequal["items"][0]["reference_anchors"]))
        with self.assertRaises(ValueError):
            deep_lite.compact_work(unequal)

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
            selected = set(IDS[:2])
            narrowed = deep_lite.accepted_current_index(
                source_work=deep_lite.load(deep_lite.SOURCE_WORK), current_state=accepted,
                _only_appids=selected)
            self.assertEqual(narrowed, {k: v for k,v in index.items()
                                        if str(v[1]["appid"]) in selected})
            self.assertEqual(deep_lite.accepted_current_index(
                source_work=deep_lite.load(deep_lite.SOURCE_WORK), current_state=accepted,
                _only_appids=set()), {})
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
            # Real accepted Lite rows have no required archived V2 revision.
            # Exercise the actual full-scope visual producer partition, not just
            # individual cards (the post-#606 production failure).
            from progressive_personalization import build_processing_status, validate_processing_status
            status = build_processing_status(state_index, None)
            validate_processing_status(status)
            self.assertEqual(status["deep_authoritative_completed_count"], 6)
            self.assertEqual(status["deep_current_version_completed_count"], 6)
            self.assertEqual(status["deep_total_current_coverage_target"],
                             status["deep_current_version_completed_count"]
                             + status["deep_historical_only_not_current_compatible_count"]
                             + status["deep_never_completed_count"])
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

    def test_generation_handoff_is_pending_read_only_but_strict_for_work(self):
        import progressive_pass1

        accepted, report = deep_lite.ingest_results(
            self.pilot_work, self.results, starting_state=self.empty_state()
        )
        self.assertEqual(len(report["accepted"]), 6)
        before_state = copy.deepcopy(accepted)
        source = deep_lite.load(deep_lite.SOURCE_WORK)
        before_source = copy.deepcopy(source)
        generation = progressive_pass1.semantic_generation()
        self.assertEqual(source["semantic_generation_id"], generation["semantic_generation_id"])
        next_projection = copy.deepcopy(progressive_pass1.load_json(progressive_pass1.TASTE_PROJECTION))
        next_projection["current_profile"].update(
            blob_sha="e" * 40, content_sha256="e" * 64,
            resolved_commit_sha="f" * 40,
        )
        next_generation = progressive_pass1.semantic_generation(next_projection)
        cfg = dict(deep_lite.contract(), active=True, status="production_active")
        with patch.object(deep_lite, "contract", return_value=cfg):
            # Same semantic generation (including commercial-only refresh) still
            # reads every exact accepted result.
            self.assertEqual(len(deep_lite.accepted_current_index(
                source, accepted, current_generation=generation,
            )), 6)
            # New projection arrives before canonical PASS 2 work: the read path
            # must neither backfill stale authority nor mutate historical results.
            with patch.object(deep_lite, "_current_v3_backfill") as backfill:
                self.assertEqual(deep_lite.accepted_current_index(
                    source, accepted, current_generation=next_generation,
                ), {})
                backfill.assert_not_called()
            self.assertEqual(accepted, before_state)
            self.assertEqual(source, before_source)
            # Exercise the actual state-index caller that failed in the daily
            # PASS 1 build, using the new profile and the previous PASS 2 work.
            from progressive_personalization import build_state_index
            import progressive_profile_content_dates
            family = self.by_appid[IDS[0]]["family_id"]
            sample = next(row for row in progressive_pass1.load_jsonl(
                progressive_pass1.PROGRESSIVE_CONTEXT
            ) if row["family_id"] == family)
            with patch.object(deep_lite, "state", return_value=accepted), patch.object(
                progressive_profile_content_dates, "profile_version_date", return_value=None,
            ):
                indexed = build_state_index([sample], next_projection, {})
            self.assertEqual(indexed[family]["analysis_semantic_source"], "deep_lite_pending")
            self.assertEqual(indexed[family]["analysis_state"], "not_analyzed")
            self.assertEqual(indexed[family]["effective_analysis_source"], "none")
            self.assertEqual(accepted, before_state)
            # A corrupt generation is NOT the expected handoff.
            corrupt = copy.deepcopy(source)
            corrupt["semantic_generation_id"] = "0" * 64
            with self.assertRaisesRegex(ValueError, "invalid semantic generation binding"):
                deep_lite.accepted_current_index(
                    corrupt, accepted, current_generation=next_generation,
                )
            # Work construction retains the original strict mismatch guard.
            # Isolate the cache so a prior matching-generation test cannot
            # accidentally bypass the real current-bindings comparison.
            with patch.object(deep_lite, "_BACKFILL_CACHE", {}), patch.object(
                progressive_pass1, "current_bindings",
                return_value=(next_generation, {}, {}),
            ):
                with self.assertRaisesRegex(ValueError, "differs from canonical work"):
                    deep_lite._current_v3_backfill(source, set(), None)
            # Subsequent canonical work for the new generation cannot inherit
            # old-generation accepted scores even when the archived state exists.
            refreshed = copy.deepcopy(source)
            refreshed["semantic_generation_id"] = next_generation["semantic_generation_id"]
            refreshed["semantic_bindings"] = next_generation["bindings"]
            refreshed["items"] = []
            with patch.object(deep_lite, "_current_v3_backfill", return_value=[]):
                self.assertEqual(deep_lite.accepted_current_index(
                    refreshed, accepted, current_generation=next_generation,
                ), {})
            self.assertEqual(accepted, before_state)
            # The earlier snapshot remains independently readable and unchanged.
            self.assertEqual(len(deep_lite.accepted_current_index(
                source, accepted, current_generation=generation,
            )), 6)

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

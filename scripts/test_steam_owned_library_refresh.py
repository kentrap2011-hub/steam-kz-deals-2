#!/usr/bin/env python3
"""Offline Steam API ingestion regression; no network, secret, or production writes."""
import hashlib
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

import refresh_steam_owned_library as refresh
import purchase_ownership_evidence_v3 as evidence
import purchase_offer_model_v3_shadow as model

SOURCE = "2026-12-15T20:00:00+00:00"
NEXT_SOURCE = "2026-12-16T20:00:00+00:00"
NOW = datetime(2026, 12, 15, 20, 1, tzinfo=timezone.utc)
NEXT_NOW = datetime(2026, 12, 16, 20, 1, tzinfo=timezone.utc)
ACCOUNT = hashlib.sha256(b"fixture account").hexdigest()
OLD = {"observed_date": "2026-12-05", "rgOwnedApps": [35700, 35720, 35725, 319910, 690640],
       "rgOwnedPackages": [900]}


class RefreshTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.owner = Path(self.temp.name) / "owner.json"
        self.provenance = Path(self.temp.name) / "provenance.json"
        self.owner.write_bytes(refresh.encode(OLD))

    def run_refresh(self, fetch, source=SOURCE, now=NOW, key="fixture-not-a-secret"):
        return refresh.refresh(source, key, owner_path=self.owner, provenance_path=self.provenance,
                               fetch=fetch, clock=lambda: now)

    def test_append_and_preserve_packages_date_and_missing_apps(self):
        status = self.run_refresh(lambda key: (ACCOUNT, {35700, 1282100}))
        self.assertEqual(status, "updated")
        doc = json.loads(self.owner.read_bytes())
        self.assertEqual(set(doc["rgOwnedApps"]), set(OLD["rgOwnedApps"]) | {1282100})
        self.assertEqual(doc["rgOwnedPackages"], OLD["rgOwnedPackages"])
        self.assertEqual(doc["observed_date"], OLD["observed_date"])
        record = json.loads(self.provenance.read_bytes())
        self.assertEqual(record["api_added_appids"], [1282100])
        self.assertEqual(record["effective_snapshot_sha256"], refresh.digest(self.owner.read_bytes()))
        self.assertEqual(record["last_success_at_utc"], NOW.isoformat())
        self.assertFalse(record["coverage_complete"])
        self.assertFalse(evidence.shadow_ownership(doc)["complete"])
        # API no longer returns Remnant in this synthetic later response:
        # append-only owner policy retains all previously known positives.
        self.assertEqual(self.run_refresh(lambda key: (ACCOUNT, {35700, 101}),
                                         NEXT_SOURCE, NEXT_NOW), "updated")
        doc = json.loads(self.owner.read_bytes())
        self.assertEqual(set(doc["rgOwnedApps"]), set(OLD["rgOwnedApps"]) | {1282100, 101})
        self.assertEqual(json.loads(self.provenance.read_bytes())["api_added_appids"], [101, 1282100])

    def test_failure_empty_wrong_account_and_same_source_do_not_mutate(self):
        original = self.owner.read_bytes()
        def unavailable(key):
            raise refresh.Unavailable("library_unavailable")
        self.assertEqual(self.run_refresh(unavailable), "library_unavailable_preserved")
        self.assertEqual(self.run_refresh(lambda key: (ACCOUNT, set())), "invalid_input_or_api_preserved")
        self.assertEqual(self.run_refresh(lambda key: (ACCOUNT, {1282100})), "no_known_owner_overlap_preserved")
        self.assertEqual(self.run_refresh(lambda key: self.fail("called with no key"), key=""), "secret_missing_preserved")
        self.assertEqual(self.owner.read_bytes(), original)
        self.assertFalse(self.provenance.exists())
        self.run_refresh(lambda key: (ACCOUNT, {35700, 1282100}))
        before = self.owner.read_bytes(), self.provenance.read_bytes()
        self.assertEqual(self.run_refresh(lambda key: self.fail("same-source network request")),
                         "source_already_observed_preserved")
        self.assertEqual(self.run_refresh(lambda key: ("f"*64, {35700, 101}), NEXT_SOURCE, NEXT_NOW),
                         "account_changed_preserved")
        self.assertEqual(self.run_refresh(unavailable, NEXT_SOURCE, NEXT_NOW), "library_unavailable_preserved")
        self.assertEqual((self.owner.read_bytes(), self.provenance.read_bytes()), before)

    def test_no_addition_keeps_exact_owner_bytes_and_updates_observation(self):
        original = self.owner.read_bytes()
        self.assertEqual(self.run_refresh(lambda key: (ACCOUNT, {35700})), "observed_no_additions")
        self.assertEqual(self.owner.read_bytes(), original)
        p = json.loads(self.provenance.read_bytes())
        self.assertEqual(p["api_added_appids"], [])
        self.assertEqual(p["last_response_count"], 1)

    def test_invalid_prior_provenance_never_resets_owner(self):
        self.run_refresh(lambda key: (ACCOUNT, {35700, 1282100}))
        p = json.loads(self.provenance.read_bytes())
        p["effective_snapshot_sha256"] = "0"*64
        self.provenance.write_bytes(refresh.encode(p))
        before = self.owner.read_bytes(), self.provenance.read_bytes()
        self.assertEqual(self.run_refresh(lambda key: self.fail("unbound source"),
                                         NEXT_SOURCE, NEXT_NOW), "invalid_input_or_api_preserved")
        self.assertEqual((self.owner.read_bytes(), self.provenance.read_bytes()), before)

    def test_exact_api_response_validation_and_no_free_play_flag(self):
        def request(path, params, phase):
            if phase == "identity":
                self.assertEqual(params, {"vanityurl": "KentRAP"})
                return {"success": 1, "steamid": "76561198000000000"}
            self.assertEqual(path, "IPlayerService/GetOwnedGames/v1/")
            payload = json.loads(params["input_json"])
            self.assertEqual(payload, {"steamid": "76561198000000000",
                                      "include_appinfo": False, "include_played_free_games": False})
            return {"game_count": 2, "games": [{"appid": 35700}, {"appid": 1282100}]}
        _, ids = refresh.fetch_games("fixture", request=request)
        self.assertEqual(ids, {35700, 1282100})
        for invalid in ({}, {"game_count": 0, "games": []},
                        {"game_count": 2, "games": [{"appid": 35700}]},
                        {"game_count": 2, "games": [{"appid": 35700}, {"appid": 35700}]},
                        {"game_count": 1, "games": [{"appid": True}]}):
            def bad(path, params, phase):
                return request(path, params, phase) if phase == "identity" else invalid
            with self.assertRaises(refresh.Unavailable):
                refresh.fetch_games("fixture", request=bad)

    def test_canonical_score_excludes_new_owned_exact_app_and_keeps_mixed_control(self):
        self.run_refresh(lambda key: (ACCOUNT, {35700, 1282100}))
        ownership = evidence.shadow_ownership(json.loads(self.owner.read_bytes()))
        # Incident's exact base AppID and SubID; other content is a synthetic
        # eligible fixture, not a claim about the real owner's other purchases.
        items = [{"id": "game:"+str(a), "base_appids": [str(a)], "family_type": "base_game",
                  "analysis_state": "analyzed_fit", "fit": "strong", "personal_score": 50,
                  "ranking_stage_rank": 1} for a in (1282100, 999999)]
        def offer(pid, members):
            return {"id": pid, "final_kzt": 100, "discount_percent": 90,
                    "contents_complete": True, "entitlement_ids": [str(a) for a in members]}
        offers = {"Sub_855020": offer("Sub_855020", [1282100]),
                  "Sub_123": offer("Sub_123", [999999]),
                  "Sub_124": offer("Sub_124", [1282100, 999999]),
                  "Sub_900": offer("Sub_900", [999999])}
        content = {str(a): {"app_type": "game"} for a in (1282100, 999999)}
        # For this fixture use a distinct package entitlement, so the existing
        # owned-package expansion does not turn the eligible control into owned.
        offers["Sub_900"] = offer("Sub_900", [35700])
        rows = {r["offer_id"]: r for r in model.score_offers(
            items, offers, content, {}, {"ownership": ownership}, {}, NOW, 5,
            model.load(model.CONFIG), model.load("config/mailing_policy.json"))}
        self.assertEqual(rows["Sub_855020"]["blocked"], "already_owned")
        self.assertIsNone(rows["Sub_123"]["blocked"])
        self.assertIsNone(rows["Sub_124"]["blocked"])
        self.assertEqual(rows["Sub_124"]["anchor_family_id"], "game:999999")
        self.assertEqual(rows["Sub_900"]["blocked"], "already_owned_package")
        self.assertIn("ownership_incomplete", rows["Sub_123"]["uncertainty"])

    def test_workflow_same_commercial_source_gate_and_persistence(self):
        import collect_commercial_snapshot_v3 as commercial
        import purchase_v3_publication as pub
        import discovery_freshness
        with (patch.object(pub, "collection_scope", return_value={"source": SOURCE}),
              patch.object(pub.model, "load", return_value={}),
              patch.object(discovery_freshness, "require_fresh_discovery"),
              patch.object(commercial, "same_source", return_value=True),
              patch.object(refresh, "refresh", side_effect=AssertionError("same source acquisition"))):
            refresh.main()
        root = refresh.ROOT
        wf = (root / ".github/workflows/build-pre-ai-store-snapshot.yml").read_text()
        self.assertLess(wf.index("python scripts/refresh_steam_owned_library.py"),
                        wf.index("python scripts/collect_commercial_snapshot_v3.py"))
        self.assertEqual(wf.count("secrets.STEAM_API_KEY"), 1)
        self.assertNotIn("pull_request:", wf)
        self.assertIn("if: github.ref == 'refs/heads/main'", wf)
        persistence = (root / "scripts/persist_pre_ai_commercial.sh").read_text()
        self.assertIn("for path in config/steam_owned_library.json data/production/pre_ai/steam_owned_api_refresh.json; do", persistence)


if __name__ == "__main__":
    unittest.main()

#!/usr/bin/env python3
"""Read-only pinned incident regression in a disposable detached CI worktree.

Never execute this test against a live main checkout. No production dispatch,
network collection or Git push. All fixture data is committed incident data.
"""
import copy
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

import dossier_v3_canonical as canonical
import dossier_v3_batch_transport as batch
from build_dossier_v3_manual_work import build_projection, blob_sha, OUTPUT
from build_taste_steam_review_dossier_work import (
    _read_jsonl, apply_authorized_bundle_expansion,
    build_authorized_bundle_expansion, frozen_expansion_inputs,
)
from bundle_member_analysis import current_scope, live_members
from taste_steam_review_dossier import atomic_write_json, canonical_sha256
from taste_steam_review_dossier_daily import load_contract

INCIDENT = "08c7cad7c718fb33e391a427eb51fae42d60e693"
NOW = datetime.fromisoformat("2026-12-11T12:57:02+00:00")
ROOT = Path(__file__).resolve().parents[1]
MANIFEST = canonical.MANIFEST
QUEUE = Path("data/production/pre_ai/chatgpt_taste_queue.jsonl")
FAMILY = Path("data/production/pre_ai/family_graph.json")
LEGACY = Path("data/cache/taste_steam_review_dossiers")
READY = Path("data/production/pre_ai/dossier_v3_resume_ready.json")
CONTRACT = Path("config/taste_steam_review_dossier_contract.json")


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args], text=True).strip()


class ChangedTasteIncident(unittest.TestCase):
    def test_exact_changed_source_accepted_records_and_old_plan(self):
        # Hard failure rather than skip if the immutable regression fixture
        # was not obtained, or if this is not the detached test worktree.
        self.assertEqual(Path.cwd(), ROOT)
        self.assertEqual(git("rev-parse", "HEAD"), INCIDENT)
        self.assertNotEqual(subprocess.run(
            ["git", "-C", str(ROOT), "symbolic-ref", "-q", "HEAD"],
            capture_output=True).returncode, 0)
        self.assertNotEqual(git("rev-parse", "--git-dir"),
                            git("rev-parse", "--git-common-dir"))
        raw = MANIFEST.read_bytes()
        original = json.loads(raw)
        contract = load_contract(CONTRACT)
        grant = contract["scope"]["one_time_bundle_scope_expansion_20261211"]
        self.assertEqual(blob_sha(raw), grant["original_manifest_blob_sha"])
        self.assertEqual(blob_sha(QUEUE.read_bytes()), "ce626c7c49e3bb52c176ae48a7646737f6c13dc5")
        self.assertEqual(blob_sha(FAMILY.read_bytes()), "f60f1c99f0b2ee66d13059ee3e1c27b04c148bc9")
        live_queue, live_graph = QUEUE.read_bytes(), FAMILY.read_bytes()
        frozen, family = frozen_expansion_inputs(
            original, grant, queue_path=QUEUE, family_graph_path=FAMILY)
        self.assertEqual(len(frozen), 637)
        self.assertEqual(len(_read_jsonl(QUEUE)), 635)
        self.assertEqual(canonical_sha256(frozen), original["source_queue_sha256"])
        self.assertNotEqual(canonical_sha256(_read_jsonl(QUEUE)), original["source_queue_sha256"])
        self.assertEqual(len(family["families"]), 649)
        self.assertEqual(len(json.loads(live_graph)["families"]), 647)
        for key in ("original_taste_queue_blob_sha", "original_family_graph_blob_sha"):
            with self.assertRaisesRegex(ValueError, "original input blob mismatch"):
                frozen_expansion_inputs(original, {**grant, key: "0" * 40},
                                        queue_path=QUEUE, family_graph_path=FAMILY)
        with self.assertRaisesRegex(ValueError, "original input path mismatch"):
            frozen_expansion_inputs(original, grant, queue_path=QUEUE, family_graph_path=None)
        with self.assertRaisesRegex(ValueError, "original committed inputs unavailable"):
            frozen_expansion_inputs(original, {**grant, "original_input_commit": "0" * 40},
                                    queue_path=QUEUE, family_graph_path=FAMILY)

        members, stamp = current_scope(NOW)
        self.assertEqual(stamp, "2026-12-11T10:16:42.107531+00:00")
        members = live_members(members, NOW)
        old_ids = set(original["ordered_appids"])
        self.assertEqual(len(old_ids), 608)
        self.assertEqual(len(members), 872)
        self.assertEqual(len(old_ids & set(members)), 283)
        extra = set(members) - old_ids
        self.assertEqual(len(extra), 589)
        with self.assertRaisesRegex(ValueError, "original Taste source"):
            build_authorized_bundle_expansion(
                original, contract, _read_jsonl(QUEUE), LEGACY,
                family_graph=family, bundle_members=members, now=NOW)
        conflict = next(iter(old_ids & set(members)))
        bad = {**members, conflict: {**members[conflict], "title": "Wrong edition"}}
        with self.assertRaisesRegex(ValueError, "bundle member identity mismatch"):
            build_authorized_bundle_expansion(original, contract, frozen, LEGACY,
                family_graph=family, bundle_members=bad, now=NOW)
        kwargs = dict(queue_path=QUEUE, store_dir=LEGACY,
                      output_path=MANIFEST, family_graph_path=FAMILY)
        with patch("bundle_member_analysis.current_scope", return_value=({}, None)):
            with self.assertRaisesRegex(ValueError, "lacks validated current bundle evidence"):
                apply_authorized_bundle_expansion(contract, now=NOW, **kwargs)
        # Real scope must not be reconstructed from the old frozen queue:
        # stale or expired independently supplied bundle evidence opens no work.
        chosen = next(iter(extra))
        for observation in (
                {"observed_at_utc": (NOW - timedelta(hours=19)).isoformat(), "end_utc": None},
                {"observed_at_utc": NOW.isoformat(), "end_utc": NOW.isoformat()}):
            invalid = {chosen: {**members[chosen], "offer_observations": {"Sub_1": observation}}}
            self.assertEqual(live_members(invalid, NOW), {})
            with patch("bundle_member_analysis.current_scope", return_value=(invalid, stamp)):
                with self.assertRaisesRegex(ValueError, "exact additive bundle scope"):
                    apply_authorized_bundle_expansion(contract, now=NOW, **kwargs)
        self.assertIsNone(apply_authorized_bundle_expansion(
            contract, now=NOW + timedelta(days=1), **kwargs))
        self.assertEqual(MANIFEST.read_bytes(), raw)

        before = build_projection(ROOT, now=NOW)
        self.assertEqual(before["counts"], {"accepted_current_snapshot": 40,
                         "fresh_v3": 474, "missing_dossier": 81, "historical_ordinary_reuse": 13})
        old_pending = {x["appid"] for x in before["ordered_items"]}
        old_plan = json.loads(READY.read_bytes())
        self.assertEqual(old_plan["snapshot"], original["snapshot_id"])
        self.assertEqual(old_plan["assignment_count"], 40)
        issued, order = batch.view(ROOT, old_plan["pin"])
        self.assertEqual(issued["snapshot_id"], original["snapshot_id"])
        for row in old_plan["ordered_items"]:
            self.assertEqual(order[row["appid"]], row["title"])
            self.assertIn(row["appid"], old_pending)

        accepted = {}
        for receipt_path in sorted((ROOT / canonical.RECEIPTS).glob(
                "App_*--" + original["snapshot_id"] + ".json")):
            store_path = ROOT / canonical.STORE / receipt_path.name
            store_raw = store_path.read_bytes()
            doc = json.loads(store_raw)
            record = {"doc": doc, "path": str(canonical.STORE / receipt_path.name),
                      "content_sha256": hashlib.sha256(store_raw).hexdigest()}
            proof = canonical.inspect_accepted(record, repo_root=ROOT, now=NOW)
            accepted[doc["appid"]] = (record, proof, receipt_path.read_bytes())
        self.assertEqual(len(accepted), 40)

        # Execute actual producer, with original immutable inputs and real
        # incident commercial evidence; no mocked projection/acceptance.
        candidate = apply_authorized_bundle_expansion(contract, now=NOW, **kwargs)
        self.assertIsNotNone(candidate)
        self.assertEqual(len(candidate["ordered_appids"]), 1197)
        self.assertEqual(set(candidate["ordered_appids"]), old_ids | extra)
        self.assertEqual(set(candidate["bundle_only_analysis_appids"]), extra)
        self.assertEqual(set(candidate["bundle_member_priority_appids"]), set(members))
        self.assertEqual(candidate["source_queue_sha256"], original["source_queue_sha256"])
        for row in original["prepared_required_items"]:
            canonical._same_assignment(original, candidate, row["appid"], row["title"])
        self.assertEqual(QUEUE.read_bytes(), live_queue)
        self.assertEqual(FAMILY.read_bytes(), live_graph)
        self.assertNotEqual(candidate["snapshot_id"], original["snapshot_id"])
        expanded_raw = MANIFEST.read_bytes()
        self.assertIsNone(apply_authorized_bundle_expansion(contract, now=NOW, **kwargs))
        self.assertEqual(MANIFEST.read_bytes(), expanded_raw)

        after = build_projection(ROOT, now=NOW)
        pending = [row["appid"] for row in after["ordered_items"]]
        self.assertEqual(len(pending), len(set(pending)))
        self.assertEqual(set(pending) & old_ids, old_pending)
        self.assertFalse(set(accepted) & set(pending))
        self.assertEqual(sum(after["counts"].values()), after["source_required_count"])
        priority = set(members)
        self.assertEqual([x not in priority for x in pending],
                         sorted(x not in priority for x in pending))
        # Test-only local commits reproduce the immutable current view for the
        # existing canonical historical assignment and RESUME readers.
        atomic_write_json(OUTPUT, after)
        git("add", "--", str(MANIFEST), str(OUTPUT))
        git("-c", "user.name=CI fixture", "-c", "user.email=ci@example.invalid",
            "commit", "--no-verify", "-m", "test fixture: expanded incident manifest and view")
        expanded_commit = git("rev-parse", "HEAD")
        new_manifest, new_order = batch.view(ROOT, expanded_commit)
        self.assertEqual(new_manifest["snapshot_id"], candidate["snapshot_id"])
        for row in old_plan["ordered_items"]:
            appid, title = row["appid"], row["title"]
            self.assertEqual(new_order[appid], title)
            proof = canonical.historical_assignment(
                ROOT, current_commit=expanded_commit, prior_commit=INCIDENT,
                snapshot=old_plan["snapshot"], appid=appid, title=title, when=NOW)
            self.assertEqual(proof[0]["snapshot_id"], original["snapshot_id"])
        row = old_plan["ordered_items"][0]
        with self.assertRaisesRegex(ValueError, "original assignment expired"):
            canonical.historical_assignment(ROOT, current_commit=expanded_commit,
                prior_commit=INCIDENT, snapshot=old_plan["snapshot"], appid=row["appid"],
                title=row["title"], when=NOW + timedelta(days=21))
        for appid, (record, old_proof, old_receipt) in accepted.items():
            proof = canonical.inspect_accepted(record, repo_root=ROOT, now=NOW)
            self.assertEqual(proof, old_proof)
            self.assertEqual((ROOT / canonical.RECEIPTS / Path(record["path"]).name).read_bytes(),
                             old_receipt)
        print("PINNED_SOURCE_DRIFT_REGRESSION_EXECUTED", json.dumps({
            "original_scope": len(old_ids), "current_bundle_members": len(members),
            "added": len(extra), "expanded_scope": len(candidate["ordered_appids"]),
            "original_accepted": len(accepted), "original_work": len(old_pending),
            "expanded_work": len(pending), "expanded_counts": after["counts"],
            "old_resume_plan_compatible": len(old_plan["ordered_items"]),
            "old_scope_unchanged": True, "live_inputs_unchanged": True,
        }, sort_keys=True))


if __name__ == "__main__":
    unittest.main(verbosity=2)

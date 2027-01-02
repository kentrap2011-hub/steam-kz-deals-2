#!/usr/bin/env python3
"""Real temp-Git source/receipt + actual Deep negative-normalizer V3 regressions."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import dossier_v3_canonical as v3
import progressive_pass2 as deep

UTC = timezone.utc
NOW = datetime.now(UTC) - timedelta(days=2)  # real Deep clock is within TTL
APPID = "413150"
TITLE = "Example Adventure: Remastered"
SNAPSHOT = "a" * 64
LIVE_POLICY = v3._policy()  # Production contract checked outside isolated Git fixtures.


def git(root, *args):
    return subprocess.run(
        ["git", "-C", str(root), *args],
        capture_output=True, check=True, text=True,
    ).stdout.strip()


def write_json(root, relative, doc):
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


class CanonicalV3Tests(unittest.TestCase):
    def setUp(self):
        # Fixture tests exercise the offline safety path with an explicitly
        # inactive cloned policy, even when the real main policy is authorized.
        fixture_policy = json.loads(json.dumps(LIVE_POLICY))
        fixture_policy['status'] = 'implemented_inactive'
        fixture_policy['flags'] = {'writer_enabled': False, 'reader_enabled': False, 'deep_enabled': False}
        fixture_policy['activation']['production_enabled'] = False
        fixture_policy['activation']['scheduled_worker_enabled'] = False
        self.policy_patch = patch.object(v3, '_policy', return_value=fixture_policy)
        self.policy_patch.start()
        self.addCleanup(self.policy_patch.stop)
        self.temp = tempfile.TemporaryDirectory(prefix="v3-real-git-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        git(self.root, "init", "-q")
        git(self.root, "config", "user.email", "fixture@example.com")
        git(self.root, "config", "user.name", "Fixture")
        (self.root / v3.OFFLINE_MARKER).write_text(v3.OFFLINE_MARKER_TEXT, encoding="utf-8")
        schema = json.loads(v3.SCHEMA_PATH.read_text(encoding="utf-8"))
        self.table = {k: "" for k in schema["required"]}
        self.table.update({
            "title": TITLE, "steam_appid": APPID, "original_work_year": 2019,
            "target_edition_year": 2024, "edition_scope": "Переиздание 2024 года.",
            "game_concept": "Сюжетное приключение.",
            "gameplay_mechanics_and_feel": "Головоломки и исследование.",
            "positives": "Атмосфера.\nНелинейные задачи.",
            "negatives": "Повторяемость столкновений.\nНекоторым мешает затянутость. " + ("Спорная деталь. " * 120),
            "progression_and_upgrades": "Прокачка не подтверждена.",
            "difficulty_and_accessibility": "Разный темп обучения.",
            "game_modes_and_coop": "Сетевой режим не установлен.",
            "structure_and_pacing": "Медленное вступление.",
            "length_variety_replay": "Есть несколько путей.",
            "technical_and_localization": "Нет достоверных текущих багов.",
            "conflicting_views": "Одним нравится темп.\nДругие считают игру медленной.",
            "additional_nuances_and_unknowns": "Особенности издания требуют уточнения.",
            "optional_source_links": "",
        })
        self.manifest = {
            "schema": "TASTE-STEAM-REVIEW-DOSSIER-WORK-V2",
            "schema_version": 2, "snapshot_id": SNAPSHOT, "ttl_days": 20,
            "items": [{"appid": APPID, "title": TITLE, "state": "missing"}],
            "prepared_required_items": [{"appid": APPID, "title": TITLE}],
        }
        write_json(self.root, v3.MANIFEST, self.manifest)
        git(self.root, "add", ".")
        git(self.root, "commit", "-qm", "GitHub-issued exact assignment")
        self.candidate_relative = v3.candidate_path(APPID, SNAPSHOT)
        write_json(self.root, self.candidate_relative, self.table)
        git(self.root, "add", ".")
        git(self.root, "commit", "-qm", "One create-only worker table")

    def committed_record(self):
        path = self.root / v3.STORE / Path(self.candidate_relative).name
        raw = path.read_bytes()
        return {
            "path": (v3.STORE / Path(self.candidate_relative).name).as_posix(),
            "doc": json.loads(raw),
            "content_sha256": hashlib.sha256(raw).hexdigest(),
        }

    def ingest_commit(self):
        result = v3.ingest_one(self.root, self.candidate_relative,
                               offline_fixture=True, now=NOW)
        self.assertFalse(result["canonical_deep_ready"])
        git(self.root, "add", ".")
        git(self.root, "commit", "-qm", "GitHub canonical store and receipt")
        return result

    def inspect(self):
        return v3.inspect_accepted(
            self.committed_record(), repo_root=self.root,
            offline_fixture=True, now=NOW + timedelta(days=1),
            expected_appid=APPID, expected_title=TITLE, stage="deep",
        )

    def _assert_scoped_git_equivalence(self):
        # The same frozen clock, committed checkout and records. Count actual
        # Git subprocess launches, not merely Python helper invocations.
        with patch.object(v3.subprocess, "Popen", wraps=v3.subprocess.Popen) as launched:
            baseline = [self.inspect(), self.inspect()]
            before = launched.call_count
        with patch.object(v3.subprocess, "Popen", wraps=v3.subprocess.Popen) as launched:
            with v3._read_only_git_scope():
                optimized = [self.inspect(), self.inspect()]
            after = launched.call_count
            self.assertTrue(any("--batch-command" in call.args[0] for call in launched.call_args_list))
        self.assertEqual(optimized, baseline)
        self.assertLess(after, before)
        print("V3_GIT_BATCH_EQUIVALENCE_OK", "before", before, "after", after)

    def test_private_bundle_dossier_to_lite_acceptance_and_expiry(self):
        # Actual temporary Git Dossier writer/receipt + the existing Deep Lite
        # backfill and scorer. Only input file locations and anchors are fixtures.
        import copy
        import deep_lite as lite
        import progressive_pass1 as p1
        clock = NOW + timedelta(days=1)
        projection = {
            "current_profile": {
                "repository": p1.CANONICAL_PROFILE_REPOSITORY,
                "path": p1.CANONICAL_PROFILE_PATH,
                "resolved_commit_sha": "a"*40, "blob_sha": "b"*40,
                "content_sha256": "c"*64, "bytes": 100,
            },
            "current_binding": {"taste_model_version": "taste-v3",
                "taste_semantics_sha256": "d"*64,
                "candidate_context_contract_blob_sha": "e"*40},
        }
        gen = p1.semantic_generation(projection)
        stamp = clock.isoformat()
        end = (clock + timedelta(hours=5)).isoformat()
        member = {"appid": APPID, "title": TITLE, "offer_ids": ["Bundle_20"],
                  "offer_observations": {"Bundle_20": {"observed_at_utc": stamp, "end_utc": end}}}
        source = {"contract": "PROGRESSIVE-PASS2-WORK-V1", "implemented": True,
                  "pass2_active": True, "items": [], "profile_pin": gen["profile_pin"],
                  "semantic_bindings": gen["bindings"],
                  "semantic_generation_id": gen["semantic_generation_id"],
                  "analysis_bundle_members": {APPID: member},
                  "analysis_bundle_only_appids": [APPID],
                  "analysis_bundle_observed_at_utc": stamp}
        empty = {"contract": lite.STATE_CONTRACT, "schema_version": 1, "entries": {}, "order": []}
        anchor = {"anchor_id": "reference", "title": "Reference",
                  "source": "historical_owner_rating", "fit_points": 40}
        original_inspect = v3.inspect_accepted
        def offline_inspect(record, **kwargs):
            return original_inspect(record, **{**kwargs, "offline_fixture": True})
        def load_dossier(appid):
            self.assertEqual(appid, APPID)
            return self.committed_record()
        with patch.object(lite, "ROOT", self.root), \
             patch.object(lite, "_BACKFILL_CACHE", {}), \
             patch.object(p1, "load_jsonl", return_value=[]), \
             patch.object(deep, "load_json", return_value=projection), \
             patch.object(deep, "load_state", return_value={"entries": {}}), \
             patch.object(deep, "canonical_dossier_loader", side_effect=load_dossier), \
             patch.object(v3, "inspect_accepted", side_effect=offline_inspect), \
             patch.object(lite, "_baseline_anchors", return_value=[anchor]):
            self.assertEqual(lite.build_work(source, empty, clock)["items"], [])
            self.ingest_commit()
            work = lite.build_work(source, empty, clock)
            self.assertEqual([x["appid"] for x in work["items"]], [APPID])
            self.assertEqual(work["bundle_analysis_scope"]["private_appids"], [APPID])
            self.assertEqual(source["items"], [])
            original = work["items"][0]
            self.assertEqual(original["family_id"], "game:"+APPID)
            self.assertEqual(original["dossier_content_sha256"], self.committed_record()["content_sha256"])
            # Re-prove exact canonical authorization from a compact Lite item.
            self.assertEqual(lite.exact_dossier(original, at=clock, original_lite=True)["appid"], APPID)
            with self.assertRaisesRegex(ValueError, "original Lite Dossier authorization"):
                lite.exact_dossier({**original, "authorization_id": "0"*64}, at=clock, original_lite=True)
            batch = {"contract": "DEEP-LITE-MANUAL-BATCH-V1",
                     "manifest_id": work["manual_manifest_id"],
                     "ranked_games": [{"appid": APPID, "positives": ["Positive"],
                         "negatives": ["Negative"], "nuances": [], "placement_reason": "Comparison",
                         "fit_status": "fit", "higher_anchor_id": None, "lower_anchor_id": "reference"}]}
            accepted, report = lite.ingest_manual_batch(work, work["manual_submission_path"], batch,
                starting_state=copy.deepcopy(empty), accepted_at=stamp)
            self.assertEqual(len(report["accepted"]), 1, report)
            self.assertEqual(accepted["entries"][original["item_id"]]["fit_points"], 48)
            preserved = copy.deepcopy(accepted)
            self.assertEqual(lite.build_work(source, accepted, clock)["items"], [])
            matches = lite.accepted_current_index(source, accepted, clock, current_generation=gen)
            self.assertEqual([entry["appid"] for entry, _ in matches.values()], [APPID])
            expired = clock + timedelta(hours=5)
            self.assertEqual(lite.build_work(source, accepted, expired)["items"], [])
            self.assertEqual(lite.accepted_current_index(source, accepted, expired, current_generation=gen), {})
            self.assertEqual(accepted, preserved)

    def test_immutable_manifest_decode_reused_by_exact_bytes_only(self):
        first = git(self.root, "rev-parse", "HEAD")
        git(self.root, "commit", "--allow-empty", "-qm", "Same manifest bytes")
        second = git(self.root, "rev-parse", "HEAD")
        expected = v3._current_manifest(self.root, source_commit=first)
        with patch.object(v3, "_decode_manifest", wraps=v3._decode_manifest) as decode:
            with v3._read_only_git_scope():
                self.assertEqual(v3._current_manifest(
                    self.root, source_commit=first, _reuse_immutable=True), expected)
                self.assertEqual(v3._current_manifest(
                    self.root, source_commit=second, _reuse_immutable=True), expected)
                self.assertEqual(decode.call_count, 1)
                self.assertEqual(len(v3._read_session(self.root).large_objects), 1)
                # Default/public calls cannot modify the shared private input.
                public, _ = v3._current_manifest(self.root, source_commit=second)
                public["items"].clear()
                self.assertEqual(v3._current_manifest(
                    self.root, source_commit=second, _reuse_immutable=True), expected)
                self.assertEqual(decode.call_count, 2)
                # Mutable checkout bytes must be decoded on every read.
                for ttl in (21, 22):
                    write_json(self.root, v3.MANIFEST,
                               {**self.manifest, "ttl_days": ttl})
                    self.assertEqual(v3._current_manifest(self.root)[0]["ttl_days"], ttl)
                self.assertEqual(decode.call_count, 4)
            with v3._read_only_git_scope():
                self.assertEqual(v3._current_manifest(
                    self.root, source_commit=second, _reuse_immutable=True), expected)
                self.assertEqual(decode.call_count, 5)

    def test_large_immutable_manifest_reuse_and_budget_eviction(self):
        # Real Git blobs above the old 4 MiB cutoff, distinct exact pins and
        # identical aliases. Exercise budget eviction without timing assertions.
        revisions = []
        expected = []
        for tag in ("a", "b", "c"):
            doc = {**self.manifest, "padding": tag * (5 * 1024 * 1024)}
            write_json(self.root, v3.MANIFEST, doc)
            git(self.root, "add", ".")
            git(self.root, "commit", "-qm", "Large manifest " + tag)
            rev = git(self.root, "rev-parse", "HEAD")
            revisions.append(rev)
            expected.append(v3._current_manifest(self.root, source_commit=rev))
            if tag == "a":
                git(self.root, "commit", "--allow-empty", "-qm", "Identical large manifest")
                alias = git(self.root, "rev-parse", "HEAD")
        with patch.object(v3, "_LARGE_OBJECT_BUDGET", 12 * 1024 * 1024), \
             patch.object(v3, "_DECODED_MANIFEST_BUDGET", 12 * 1024 * 1024), \
             patch.object(v3, "_decode_manifest", wraps=v3._decode_manifest) as decode:
            with v3._read_only_git_scope():
                for rev in (revisions[0], alias, revisions[0], alias):
                    self.assertEqual(v3._current_manifest(
                        self.root, source_commit=rev, _reuse_immutable=True), expected[0])
                self.assertEqual(decode.call_count, 1)
                session = v3._read_session(self.root)
                self.assertEqual(len(session.large_objects), 1)
                self.assertEqual(len(session.large_object_refs), 2)
                for index in (1, 2):
                    self.assertEqual(v3._current_manifest(
                        self.root, source_commit=revisions[index], _reuse_immutable=True),
                        expected[index])
                self.assertEqual(decode.call_count, 3)
                self.assertLessEqual(session.large_object_bytes, v3._LARGE_OBJECT_BUDGET)
                self.assertLessEqual(session.decoded_manifest_bytes, v3._DECODED_MANIFEST_BUDGET)
                self.assertEqual(len(session.large_objects), 2)
                self.assertEqual(len(session.decoded_manifests), 2)
                # First alias survived, but its blob was evicted. Resolve it
                # anew; never return stale data from another revision.
                self.assertEqual(v3._current_manifest(
                    self.root, source_commit=alias, _reuse_immutable=True), expected[0])
                self.assertEqual(decode.call_count, 4)
                public, _ = v3._current_manifest(self.root, source_commit=alias)
                public["items"].clear()
                self.assertEqual(v3._current_manifest(
                    self.root, source_commit=alias, _reuse_immutable=True), expected[0])
                self.assertEqual(decode.call_count, 5)
            with v3._read_only_git_scope():
                self.assertEqual(v3._current_manifest(
                    self.root, source_commit=alias, _reuse_immutable=True), expected[0])
                self.assertEqual(decode.call_count, 6)
        # Oversized inputs remain usable after fresh exact reads, and never
        # bypass the configured memory budget or poison the next lookup.
        with patch.object(v3, "_LARGE_OBJECT_BUDGET", 1024), \
             patch.object(v3, "_DECODED_MANIFEST_BUDGET", 1024):
            with v3._read_only_git_scope():
                self.assertEqual(v3._current_manifest(
                    self.root, source_commit=alias, _reuse_immutable=True), expected[0])
                self.assertEqual(v3._current_manifest(
                    self.root, source_commit=revisions[2], _reuse_immutable=True), expected[2])
                session = v3._read_session(self.root)
                self.assertEqual(session.large_object_bytes, 0)
                self.assertEqual(session.decoded_manifest_bytes, 0)

    def test_large_deep_state_blob_uses_exact_git_identity(self):
        state = Path("data/cache/deep_lite_state.json")
        raw = b'{"padding":"' + b'a' * (9 * 1024 * 1024) + b'"}'
        path = self.root / state
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        git(self.root, "add", ".")
        git(self.root, "commit", "-qm", "Large state")
        first = git(self.root, "rev-parse", "HEAD")
        git(self.root, "commit", "--allow-empty", "-qm", "Same state")
        second = git(self.root, "rev-parse", "HEAD")
        changed = raw.replace(b"aaaa", b"baaa", 1)
        path.write_bytes(changed)
        git(self.root, "add", ".")
        git(self.root, "commit", "-qm", "Changed state")
        third = git(self.root, "rev-parse", "HEAD")
        with v3._read_only_git_scope():
            original = v3._git_bytes(self.root, first, state)
            self.assertEqual(original, raw)
            self.assertIs(v3._git_bytes(self.root, second, state), original)
            self.assertEqual(v3._git_bytes(self.root, third, state), changed)
            self.assertEqual(len(v3._read_session(self.root).large_objects), 2)

    def test_archived_count_reuses_only_exact_unchanged_writer_pair(self):
        import site_v3_statistics as stats
        self.ingest_commit()
        record = self.committed_record()
        # Real temporary Git writer commit has fixture author; explicitly bind
        # that identity only in this test, then compare the census witness.
        with patch.object(stats, "WRITER_EMAIL", "fixture@example.com"), \
             patch.object(stats, "WRITER_SUBJECT", git(self.root, "log", "-1", "--format=%s")):
            introductions = stats._writer_introductions(self.root)
        with v3._read_only_git_scope():
            reused = stats._archived_writer_receipt(record, self.root, introductions,
                expected_appid=APPID, now=NOW+timedelta(seconds=1))
            self.assertEqual(reused["receipt"], self.inspect()["receipt"])
            self.assertIsNone(stats._archived_writer_receipt(record, self.root, {},
                expected_appid=APPID, now=NOW+timedelta(seconds=1)))
            with self.assertRaisesRegex(ValueError, "expired"):
                stats._archived_writer_receipt(record, self.root, introductions,
                    expected_appid=APPID, now=NOW+timedelta(days=21))
            receipt_path = self.root / v3.RECEIPTS / Path(record["path"]).name
            before = receipt_path.read_bytes()
            receipt_path.write_bytes(before+b" ")
            try:
                with self.assertRaisesRegex(ValueError, "not exactly Git-committed"):
                    stats._archived_writer_receipt(record, self.root, introductions,
                        expected_appid=APPID, now=NOW+timedelta(seconds=1))
            finally:
                receipt_path.write_bytes(before)
        # Committed edits to the archived pair cannot reuse writer authority,
        # even if they preserve JSON semantics. The full reader is required.
        receipt_path.write_bytes(before+b" ")
        git(self.root, "add", ".")
        git(self.root, "commit", "-qm", "Later receipt rewrite")
        with v3._read_only_git_scope():
            self.assertIsNone(stats._archived_writer_receipt(record, self.root,
                introductions, expected_appid=APPID, now=NOW+timedelta(seconds=1)))

    def test_scoped_git_reads_match_exact_normal_acceptance(self):
        self.ingest_commit()
        self._assert_scoped_git_equivalence()

    def test_scoped_git_reads_match_exact_rebound_acceptance(self):
        self.install_history_fixture()
        self.rollover()
        self.commit_inflight_candidate()
        self.ingest_commit()
        self._assert_scoped_git_equivalence()

    def test_scoped_first_parent_reads_reuse_only_immutable_blob_bytes(self):
        self.ingest_commit()
        head = git(self.root, "rev-parse", "HEAD").strip()
        parent = git(self.root, "rev-parse", "HEAD^").strip()
        path = self.candidate_relative
        expected = v3._git_bytes(self.root, parent, path)
        with v3._read_only_git_scope():
            session = v3._read_session(self.root)
            with patch.object(v3, "_git", wraps=v3._git) as calls:
                self.assertEqual(v3._git_bytes(self.root, head + "^", path), expected)
                self.assertEqual(v3._git_bytes(self.root, head + "^", path), expected)
                self.assertEqual(v3._git_bytes(self.root, parent, path), expected)
                self.assertEqual(calls.call_count, 0)
            self.assertEqual(session.blobs[(head + "^", str(path))], expected)
            self.assertEqual(session.blobs[(parent, str(path))], expected)
            # Mutable working-tree changes do not become committed authority.
            working = self.root / path
            original = working.read_bytes()
            try:
                working.write_bytes(original + b" ")
                self.assertEqual(v3._git_bytes(self.root, head + "^", path), expected)
            finally:
                working.write_bytes(original)
            with self.assertRaises(ValueError):
                v3._git_bytes(self.root, head + "^", "missing.json")
            self.assertEqual(v3._git_bytes(self.root, head + "^", path), expected)
        with v3._read_only_git_scope():
            self.assertFalse(v3._read_session(self.root).blobs)

    def test_scoped_first_parent_path_history_matches_each_exact_start(self):
        # Distinct start pins within one manifest era, change and restore
        # the same snapshot token, and merge an off-spine history. A suffix
        # must preserve the original pickaxe/path result even across merges.
        manifest = self.root / v3.MANIFEST
        original = manifest.read_bytes()
        first = git(self.root, "rev-parse", "HEAD")
        git(self.root, "commit", "--allow-empty", "-qm", "unrelated history")
        second = git(self.root, "rev-parse", "HEAD")
        main = git(self.root, "branch", "--show-current")
        git(self.root, "checkout", "-qb", "side-history")
        manifest.write_bytes(original.replace(SNAPSHOT.encode(), b"b" * 64))
        git(self.root, "add", str(v3.MANIFEST))
        git(self.root, "commit", "-qm", "snapshot on side branch")
        side = git(self.root, "rev-parse", "HEAD")
        git(self.root, "checkout", "-q", main)
        git(self.root, "merge", "--no-ff", "-qm", "merge manifest change", side)
        merged = git(self.root, "rev-parse", "HEAD")
        manifest.write_bytes(original)
        git(self.root, "add", str(v3.MANIFEST))
        git(self.root, "commit", "-qm", "restore original snapshot token")
        restored = git(self.root, "rev-parse", "HEAD")
        git(self.root, "commit", "--allow-empty", "-qm", "later unrelated")
        last = git(self.root, "rev-parse", "HEAD")
        pins = (first, second, side, merged, restored, last)
        queries = ((v3.MANIFEST, SNAPSHOT), (v3.MANIFEST, None),
                   (self.candidate_relative, None), ("missing.json", None))
        def direct(pin, path, token):
            args = ["log", "--first-parent", "--format=%H"]
            if token is not None:
                args.extend(["-S", token])
            return git(self.root, *args, pin, "--", str(path)).splitlines()
        expected = {(pin, str(path), token): direct(pin, path, token)
                    for pin in pins for path, token in queries}
        with v3._read_only_git_scope():
            with patch.object(v3, "_git", wraps=v3._git) as calls:
                actual = {(pin, str(path), token): v3._first_parent_path_history(
                    self.root, pin, path, snapshot=token)
                          for pin in pins for path, token in queries}
            self.assertEqual(actual, expected)
            self.assertNotIn(side, v3._read_session(self.root).first_parent_positions)
            # Four queries from HEAD and four independent off-spine fallbacks,
            # rather than replaying four full path traversals for each pin.
            logs = [call for call in calls.call_args_list if call.args[1] == "log"]
            self.assertEqual(len(logs), 8)
            self.assertEqual(sum(last in call.args for call in logs), 4)
            # Same proved chain can answer existing ancestry checks without
            # spawning merge-base. Compare all directions, including off-spine.
            expected_ancestry = {(older, newer): subprocess.run(
                ["git", "-C", str(self.root), "merge-base", "--is-ancestor", older, newer],
                capture_output=True).returncode == 0
                for older in pins for newer in pins}
            with patch.object(v3.subprocess, "run", wraps=v3.subprocess.run) as called:
                actual_ancestry = {(older, newer): v3._is_ancestor(self.root, older, newer)
                    for older in pins for newer in pins}
                self.assertEqual(actual_ancestry, expected_ancestry)
                self.assertEqual(called.call_count, len(pins)**2 - (len(pins)-1)**2)
            # A bounded Git pickaxe must be the exact newest prefix even
            # across merge/revert history. Off-spine bounds are not shortcuts.
            positions = v3._read_session(self.root).first_parent_positions
            for prior in pins:
                for hint in pins:
                    bounded = v3._bounded_snapshot_history(self.root, prior, SNAPSHOT, hint)
                    if bounded is not None:
                        self.assertEqual(bounded, [sha for sha in direct(prior, v3.MANIFEST, SNAPSHOT)
                                                  if positions[sha] <= positions[hint]])

    def test_indexed_create_only_origin_matches_direct_git_and_falls_back(self):
        def commit(label):
            git(self.root, "add", "-A")
            git(self.root, "commit", "-qm", label)
            return git(self.root, "rev-parse", "HEAD")
        candidate = v3.INBOX / ("App_999999--" + "b"*64 + ".json")
        batch = Path("data/ai_inbox/dossier_v3_batches") / ("b"*64) / ("c"*40 + "--" + "d"*64 + ".jsonl")
        before = git(self.root, "rev-parse", "HEAD")
        write_json(self.root, candidate, {"first": 1})
        write_json(self.root, batch, {"first": 2})
        first = commit("two new paths")
        (self.root / candidate).unlink()
        absent = commit("delete candidate")
        write_json(self.root, candidate, {"second": 1})
        recreated = commit("recreate candidate")
        git(self.root, "commit", "--allow-empty", "-qm", "unchanged")
        head = git(self.root, "rev-parse", "HEAD")
        pins = (before, first, absent, recreated, head)
        with v3._read_only_git_scope():
            session = v3._read_session(self.root)
            for pin in pins:
                for path in (candidate, batch):
                    direct = git(self.root, "log", "--first-parent", "--diff-filter=A",
                                 "-1", "--format=%H", pin, "--", str(path))
                    self.assertEqual(v3._candidate_origin(self.root, pin, path), direct)
                    self.assertEqual(v3._first_parent_path_history(self.root, pin, path),
                        git(self.root, "log", "--first-parent", "--format=%H", pin,
                            "--", str(path)).splitlines())
            self.assertIsNone(v3._indexed_create_only_origin(self.root, head, candidate, session))
            self.assertEqual(v3._indexed_create_only_origin(self.root, head, batch, session), first)
            self.assertIsNone(v3._indexed_create_only_origin(self.root, before, batch, session))

    def test_scoped_git_reads_do_not_cache_mutable_authority_or_ttl(self):
        self.ingest_commit()
        receipt_path = self.root / v3.RECEIPTS / Path(self.candidate_relative).name
        original = receipt_path.read_bytes()
        with v3._read_only_git_scope():
            accepted = self.inspect()
            # A missing immutable blob must fail and must not break subsequent
            # valid batch queries.
            with self.assertRaises(ValueError):
                v3._git_bytes(self.root, "HEAD", "missing.json")
            tampered = json.loads(original)
            tampered["candidate_sha256"] = "0" * 64
            receipt_path.write_text(json.dumps(tampered), encoding="utf-8")
            try:
                with self.assertRaisesRegex(ValueError, "not exactly Git-committed"):
                    self.inspect()
            finally:
                receipt_path.write_bytes(original)
            with self.assertRaisesRegex(ValueError, "expired"):
                v3.inspect_accepted(
                    self.committed_record(), repo_root=self.root,
                    offline_fixture=True, now=NOW + timedelta(days=21),
                    expected_appid=APPID, expected_title=TITLE, stage="deep",
                )
            self.assertEqual(self.inspect(), accepted)

    def test_scoped_git_reads_reject_changed_head_even_with_same_blobs(self):
        self.ingest_commit()
        with self.assertRaisesRegex(ValueError, "HEAD changed"):
            with v3._read_only_git_scope():
                self.inspect()
                git(self.root, "commit", "--allow-empty", "-qm", "Concurrent head movement")
                self.inspect()
        # The next independent projection opens a fresh reader for the new
        # HEAD rather than carrying a cached snapshot across invocations.
        with v3._read_only_git_scope():
            self.assertEqual(self.inspect()["doc"]["appid"], APPID)

    def test_exact_github_intake_and_lossless_deep_negative_refs(self):
        self.table["negatives"] += "\n" + ("Существенный нюанс. " * 120)
        write_json(self.root, self.candidate_relative, self.table)
        git(self.root, "add", ".")
        git(self.root, "commit", "-qm", "worker edited before initial acceptance")
        # A committed edit after create-only is deliberately rejected.
        with self.assertRaisesRegex(ValueError, "edited after initial publication"):
            v3.ingest_one(self.root, self.candidate_relative,
                          offline_fixture=True, now=NOW)

    def test_successful_ingest_deep_eligibility_and_negative_assessment(self):
        self.ingest_commit()
        accepted = self.inspect()
        doc = accepted["doc"]
        self.assertEqual(doc["source_table"], self.table)
        self.assertEqual(doc["game_identity"]["release_year"], 2019)
        self.assertEqual(doc["game_identity"]["target_edition_year"], 2024)
        self.assertEqual(len(doc["observations"]), 14)
        self.assertEqual(len(doc["conflicts"]), 2)
        self.assertEqual(len([o for o in doc["observations"] if o["sentiment"] == "negative"]), 2)
        binding = {"appid": APPID}
        semantic = {"title": TITLE, "release_year": 2025}  # Storefront year != original.
        record = self.committed_record()
        ok, reason = deep.dossier_is_eligible(
            binding=binding, semantic_input=semantic, dossier_record=record,
            current_binding=accepted["binding"],
            v3_offline_fixture=True, v3_repo_root=self.root,
            now=NOW + timedelta(days=1),
        )
        self.assertEqual((ok, reason), (True, "eligible"))
        # Same immutable Git fixture and clock: deriving the exact binding and
        # gating eligibility require one provenance verification, not two.
        fixed = NOW + timedelta(days=1)
        with patch.object(v3, "inspect_accepted", wraps=v3.inspect_accepted) as inspect:
            derived, why = deep._resolve_v3_dossier_binding(
                binding=binding, semantic_input=semantic, dossier_record=record,
                v3_offline_fixture=True, v3_repo_root=self.root, now=fixed,
            )
            self.assertEqual((derived, why), (accepted["binding"], "eligible"))
            self.assertEqual(inspect.call_count, 1)
        for candidate, sem, clock in (
            (record, {"title": "Original edition"}, fixed),
            (record, semantic, NOW + timedelta(days=400)),
            ({**record, "content_sha256": "0" * 64}, semantic, fixed),
        ):
            derived, why = deep._resolve_v3_dossier_binding(
                binding=binding, semantic_input=sem, dossier_record=candidate,
                v3_offline_fixture=True, v3_repo_root=self.root, now=clock,
            )
            old_gate = deep.dossier_is_eligible(
                binding=binding, semantic_input=sem, dossier_record=candidate,
                current_binding=accepted["binding"], v3_offline_fixture=True,
                v3_repo_root=self.root, now=clock,
            )
            self.assertIsNone(derived)
            self.assertEqual(old_gate, (False, why))
        refs = deep.dossier_negative_candidate_refs(doc)
        self.assertEqual(len(refs), 4)  # two negatives + two conflicts
        work = {
            "appid": APPID,
            "semantic_input": semantic,
            "dossier_path": record["path"],
            "dossier_content_sha256": record["content_sha256"],
            "dossier_compatibility_binding": accepted["binding"],
            "_dossier_record": record,
            "_v3_offline_fixture_root": self.root,
        }
        result = deep.normalize_negative_assessment({
            "status": "completed", "evaluated_candidate_refs": refs,
            "findings": [{"disposition": "caution", "risk_code": None,
                          "text_ru": "Возможна повторяемость.",
                          "evidence_refs": refs[:1]}],
        }, work)
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["evaluated_candidate_refs"], refs)
        with self.assertRaisesRegex(ValueError, "every negative/mixed"):
            deep.normalize_negative_assessment({
                "status": "completed", "evaluated_candidate_refs": refs[:-1],
                "findings": [],
            }, work)
        wrong, why = deep.dossier_is_eligible(
            binding=binding, semantic_input={"title": "Original edition"},
            dossier_record=record, current_binding=accepted["binding"],
            v3_offline_fixture=True, v3_repo_root=self.root,
            now=NOW + timedelta(days=1),
        )
        self.assertFalse(wrong)
        self.assertEqual(why, "dossier_wrong_work_title")
        wrong, why = deep.dossier_is_eligible(
            binding=binding, semantic_input=semantic, dossier_record=record,
            current_binding={"contract": "forged"},
            v3_offline_fixture=True, v3_repo_root=self.root,
            now=NOW + timedelta(days=1),
        )
        self.assertFalse(wrong)
        self.assertEqual(why, "dossier_compatibility_binding_mismatch")

    def test_display_stage_uses_one_exact_v3_proof_at_fixed_clock(self):
        self.ingest_commit()
        record = self.committed_record()
        fixed = NOW + timedelta(days=1)
        binding = {"appid": APPID}
        semantic = {"title": TITLE, "release_year": 2025}
        failed_group = {
            "submission_group_plan": {"groups": [{"sequence": 1, "appids": [APPID]}]},
            "group_progress": {"groups": [{"sequence": 1, "state": "failed_or_invalid_pending_recovery"}]},
        }
        original = v3.inspect_accepted

        def inspect_fixture(candidate, **kwargs):
            return original(candidate, **{**kwargs, "repo_root": self.root, "offline_fixture": True})

        # Compare actual stage with the original two-step eligibility rule on
        # the same Git checkout and clock, not a mocked successful receipt.
        for candidate, sem, clock, group in (
            (record, semantic, fixed, {}),
            (record, {"title": "Wrong edition", "release_year": 2025}, fixed, {}),
            (record, semantic, NOW + timedelta(days=400), failed_group),
            ({**record, "content_sha256": "0" * 64}, semantic, fixed, {}),
        ):
            with self.subTest(candidate=candidate["content_sha256"], sem=sem, clock=clock):
                legacy_binding = {}
                try:
                    legacy_binding = inspect_fixture(
                        candidate, now=clock, expected_appid=APPID,
                        expected_title=sem["title"], stage="deep",
                    )["binding"]
                except (ValueError, OSError, TypeError, KeyError):
                    pass
                with patch.object(v3, "inspect_accepted", side_effect=inspect_fixture):
                    prior_eligible, _ = deep.dossier_is_eligible(
                        binding=binding, semantic_input=sem, dossier_record=candidate,
                        current_binding=legacy_binding, now=clock,
                    )
                expected = "accepted" if prior_eligible else (
                    "failed_or_recovery" if group else "not_ready")
                with patch.object(v3, "inspect_accepted", side_effect=inspect_fixture) as inspect:
                    actual = deep.dossier_stage_state(
                        binding=binding, semantic_input=sem, current_binding={},
                        dossier_record=candidate, dossier_work_doc=group, now=clock,
                    )
                    self.assertEqual(actual, expected)
                    self.assertLessEqual(inspect.call_count, 1)
                    if prior_eligible:
                        self.assertEqual(inspect.call_count, 1)
                        self.assertEqual(actual, "accepted")
        print("V3_DISPLAY_STAGE_FIXED_CLOCK_EQUIVALENCE_OK")

    def test_candidate_github_issuer_work_scope_required(self):
        self.manifest["prepared_required_items"] = []
        write_json(self.root, v3.MANIFEST, self.manifest)
        git(self.root, "add", ".")
        git(self.root, "commit", "-qm", "owner revoked assignment after submission")
        with self.assertRaises(ValueError):
            v3.ingest_one(self.root, self.candidate_relative,
                          offline_fixture=True, now=NOW)

    def test_wrong_game_and_edition_rejected(self):
        for field, wrong in (("steam_appid", "413151"), ("title", "Example Adventure")):
            with self.subTest(field=field):
                self.table[field] = wrong
                write_json(self.root, self.candidate_relative, self.table)
                with self.assertRaises(ValueError):
                    v3.ingest_one(self.root, self.candidate_relative,
                                  offline_fixture=True, now=NOW)
                self.table[field] = APPID if field == "steam_appid" else TITLE

    def test_no_overwrite_replay(self):
        self.ingest_commit()
        with self.assertRaises(FileExistsError):
            v3.ingest_one(self.root, self.candidate_relative,
                          offline_fixture=True, now=NOW)
        self.assertEqual(len(v3.ingest_pending(
            self.root, offline_fixture=True)["already_accepted"]), 1)

    def test_refresh_new_snapshot_is_append_only(self):
        self.ingest_commit()
        first_path = self.candidate_relative
        first = self.inspect()
        self.assertEqual(first["doc"]["source_table"]["negatives"], self.table["negatives"])
        new_snapshot = "b" * 64
        self.manifest["snapshot_id"] = new_snapshot
        write_json(self.root, v3.MANIFEST, self.manifest)
        git(self.root, "add", ".")
        git(self.root, "commit", "-qm", "GitHub authorized refreshed snapshot")
        self.candidate_relative = v3.candidate_path(APPID, new_snapshot)
        self.table["negatives"] = "Новые осторожные замечания о балансе."
        write_json(self.root, self.candidate_relative, self.table)
        git(self.root, "add", ".")
        git(self.root, "commit", "-qm", "New one-pass research for fresh snapshot")
        v3.ingest_one(self.root, self.candidate_relative, offline_fixture=True,
                      now=NOW + timedelta(days=2))
        git(self.root, "add", ".")
        git(self.root, "commit", "-qm", "Separate immutable refresh acceptance")
        new = v3.inspect_accepted(
            self.committed_record(), repo_root=self.root,
            offline_fixture=True, now=NOW + timedelta(days=3),
            expected_appid=APPID, expected_title=TITLE, stage="deep",
        )
        self.assertEqual(new["doc"]["source_table"]["negatives"], self.table["negatives"])
        first_record_path = self.root / v3.STORE / Path(first_path).name
        self.assertTrue(first_record_path.is_file())
        self.assertNotEqual(first["binding"], new["binding"])
        self.assertTrue((self.root / v3.RECEIPTS / Path(first_path).name).is_file())

    def install_history_fixture(self, bundle_only=False):
        # Rebuild actual committed history, including a complete production-like
        # semantic manifest, before the original create-only submission.
        git(self.root, "reset", "--hard", "HEAD^")
        self.manifest.update({
            "prepared_at_utc": (datetime.now(UTC) - timedelta(days=3)).isoformat(),
            "identity_policy_revision": "identity-v1",
            "story_dlc_scope_policy_revision": "story-v1",
            "web_evidence_contract_binding": {"worker_schema_sha256": "1" * 64},
            "preparation_mode": "daily_fixed_full_backlog",
            "scope_source": "daily_fixed_snapshot_of_full_current_canonical_taste_queue",
            "source_queue_path": "data/production/pre_ai/chatgpt_taste_queue.jsonl",
            "package_member_mappings": [],
            "story_dlc_scope": {"classifications": []},
        })
        write_json(self.root, v3.MANIFEST, self.manifest)
        git(self.root, "add", ".")
        git(self.root, "commit", "-qm", "Complete GitHub historical assignment")
        # Use a distinct snapshot ID introduced in this complete commit, rather
        # than relying on a sparse fixture sharing an older ID.
        self.manifest["snapshot_id"] = "c" * 64
        if bundle_only:
            self.manifest["bundle_member_priority_appids"] = [APPID]
            self.manifest["bundle_only_analysis_appids"] = [APPID]
        write_json(self.root, v3.MANIFEST, self.manifest)
        git(self.root, "add", ".")
        git(self.root, "commit", "-qm", "Issue original complete snapshot")
        self.candidate_relative = v3.candidate_path(APPID, "c" * 64)

    def rollover(self, change=None):
        current = json.loads(json.dumps(self.manifest))
        current["snapshot_id"] = "d" * 64
        current["items"].insert(0, {"appid": "999", "title": "Unrelated"})
        current["prepared_required_items"].insert(0, {"appid": "999", "title": "Unrelated"})
        if change:
            change(current)
        write_json(self.root, v3.MANIFEST, current)
        git(self.root, "add", ".")
        git(self.root, "commit", "-qm", "GitHub refreshes queue")

    def commit_inflight_candidate(self):
        write_json(self.root, self.candidate_relative, self.table)
        git(self.root, "add", ".")
        git(self.root, "commit", "-qm", "GitHub transports original exact table")

    def test_historical_issue_arriving_after_rollover(self):
        self.install_history_fixture()
        self.rollover()
        self.commit_inflight_candidate()
        self.ingest_commit()
        accepted = self.inspect()
        self.assertEqual(accepted["doc"]["source_table"], self.table)
        self.assertEqual(accepted["receipt"]["snapshot_id"], "c" * 64)
        self.assertEqual(accepted["receipt"]["acceptance_snapshot_id"], "d" * 64)
        self.assertNotEqual(accepted["receipt"]["manifest_authority_commit"],
                            accepted["receipt"]["source_commit"])

    def test_retired_bundle_only_original_assignment_saved_without_current_scope(self):
        self.install_history_fixture(bundle_only=True)
        def retire(manifest):
            manifest["items"] = [r for r in manifest["items"] if r["appid"] != APPID]
            manifest["prepared_required_items"] = [r for r in manifest["prepared_required_items"] if r["appid"] != APPID]
            manifest["bundle_member_priority_appids"] = []
            manifest["bundle_only_analysis_appids"] = []
        self.rollover(retire)
        self.commit_inflight_candidate()
        self.ingest_commit()
        accepted = self.inspect()
        self.assertEqual(accepted["doc"]["source_table"], self.table)
        self.assertEqual(accepted["receipt"]["snapshot_id"], "c" * 64)
        self.assertEqual(accepted["receipt"]["acceptance_snapshot_id"], "d" * 64)
        current = json.loads((self.root / v3.MANIFEST).read_text())
        self.assertNotIn(APPID, [r["appid"] for r in current["items"]])

    def test_rollover_after_candidate_commit_before_writer(self):
        self.install_history_fixture()
        self.commit_inflight_candidate()
        self.rollover()
        self.ingest_commit()
        self.assertEqual(self.inspect()["doc"]["source_table"], self.table)

    def test_historical_changed_required_or_policy_is_not_accepted(self):
        for change in (
            lambda m: m["prepared_required_items"].pop(),
            lambda m: m["items"][-1].update(title="Different edition"),
            lambda m: m["prepared_required_items"][-1].update(reason="different"),
            lambda m: m.update(web_evidence_contract_binding={"worker_schema_sha256": "2" * 64}),
            lambda m: m.update(package_member_mappings=[{"member_appids": [APPID], "edition": "new"}]),
            lambda m: m.update(story_dlc_scope={"classifications": [{"appid": APPID}]}),
        ):
            with self.subTest(change=change):
                # Each changed manifest is committed independently against the
                # same real original snapshot and candidate history.
                if not hasattr(self, "_original_base"):
                    self.install_history_fixture()
                    self.commit_inflight_candidate()
                    self._original_base = git(self.root, "rev-parse", "HEAD")
                else:
                    git(self.root, "reset", "--hard", self._original_base)
                self.rollover(change)
                with self.assertRaisesRegex(ValueError, "incompatible snapshot"):
                    v3.ingest_one(self.root, self.candidate_relative,
                                  offline_fixture=True, now=NOW)

    def test_historical_current_candidate_cannot_be_superseded(self):
        self.install_history_fixture()
        self.commit_inflight_candidate()
        self.rollover()
        write_json(self.root, v3.candidate_path(APPID, "d" * 64), self.table)
        git(self.root, "add", ".")
        git(self.root, "commit", "-qm", "Current candidate")
        with self.assertRaisesRegex(ValueError, "current slot already exists"):
            v3.ingest_one(self.root, self.candidate_relative, offline_fixture=True, now=NOW)

    def test_historical_receipt_authority_tamper_fails_closed(self):
        self.install_history_fixture()
        self.rollover()
        self.commit_inflight_candidate()
        self.ingest_commit()
        path = v3.RECEIPTS / Path(self.candidate_relative).name
        receipt = json.loads((self.root / path).read_text())
        receipt["acceptance_manifest_sha256"] = "0" * 64
        write_json(self.root, path, receipt)
        git(self.root, "add", ".")
        git(self.root, "commit", "-qm", "Tampered receipt")
        with self.assertRaisesRegex(ValueError, "rebound receipt authority mismatch"):
            self.inspect()

    def test_false_authority_from_same_commit_rejected(self):
        # Recreate a one-commit manifest+candidate with no older owner assignment.
        with tempfile.TemporaryDirectory(prefix="v3-bad-origin-") as dirname:
            other = Path(dirname).resolve()
            git(other, "init", "-q")
            git(other, "config", "user.email", "fixture@example.com")
            git(other, "config", "user.name", "Fixture")
            (other / v3.OFFLINE_MARKER).write_text(v3.OFFLINE_MARKER_TEXT, encoding="utf-8")
            write_json(other, v3.MANIFEST, self.manifest)
            write_json(other, self.candidate_relative, self.table)
            git(other, "add", ".")
            git(other, "commit", "-qm", "worker self-issued assignment and table")
            with self.assertRaisesRegex(ValueError, "cannot issue own manifest"):
                v3.ingest_one(other, self.candidate_relative,
                              offline_fixture=True, now=NOW)

    def test_uncommitted_candidate_rejected(self):
        self.table["negatives"] = "Текст подменён после публикации."
        write_json(self.root, self.candidate_relative, self.table)
        with self.assertRaisesRegex(ValueError, "not committed"):
            v3.ingest_one(self.root, self.candidate_relative,
                          offline_fixture=True, now=NOW)

    def test_receipt_or_store_tamper_fails_closed(self):
        self.ingest_commit()
        receipt_path = self.root / v3.RECEIPTS / Path(self.candidate_relative).name
        receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
        receipt["candidate_sha256"] = "0" * 64
        write_json(self.root, v3.RECEIPTS / Path(self.candidate_relative).name, receipt)
        with self.assertRaisesRegex(ValueError, "not exactly Git-committed"):
            self.inspect()
        git(self.root, "checkout", "--", str(v3.RECEIPTS / Path(self.candidate_relative).name))
        doc_path = self.root / v3.STORE / Path(self.candidate_relative).name
        doc = json.loads(doc_path.read_text(encoding="utf-8"))
        doc["observations"] = []
        write_json(self.root, v3.STORE / Path(self.candidate_relative).name, doc)
        with self.assertRaises(ValueError):
            self.inspect()

    def test_expired_evidence_not_deep_ready(self):
        self.ingest_commit()
        with self.assertRaisesRegex(ValueError, "expired"):
            v3.inspect_accepted(
                self.committed_record(), repo_root=self.root,
                offline_fixture=True, now=NOW + timedelta(days=21),
                stage="deep",
            )

    def test_owner_activation_requires_existing_scheduled_worker(self):
        # The real active contract must never authorize the writer or Deep
        # when its existing-scheduler fence or another feature flag is OFF.
        active = json.loads(json.dumps(LIVE_POLICY))
        if active['status'] != 'authorized':
            for stage in ('writer', 'reader', 'deep'):
                self.assertFalse(v3.enabled(stage))
            return
        with patch.object(v3, '_policy', return_value=active):
            self.assertTrue(v3.enabled('writer'))
            self.assertTrue(v3.enabled('reader'))
            self.assertTrue(v3.enabled('deep'))
            active['activation']['scheduled_worker_enabled'] = False
            self.assertFalse(v3.enabled('deep'))
            active['activation']['scheduled_worker_enabled'] = True
            active['flags']['reader_enabled'] = False
            self.assertFalse(v3.enabled('writer'))

    def test_disabled_policy_does_not_promote_live(self):
        self.assertFalse(v3.enabled("writer"))
        self.assertFalse(v3.enabled("reader"))
        self.assertFalse(v3.enabled("deep"))
        self.ingest_commit()
        with self.assertRaisesRegex(ValueError, "not authorized"):
            v3.inspect_accepted(self.committed_record(), repo_root=self.root)
        with self.assertRaisesRegex(ValueError, "not authorized"):
            v3.ingest_one(self.root, self.candidate_relative)

    def test_snapshot_mismatch_and_absent_year_rejected(self):
        with self.assertRaisesRegex(ValueError, "stale/wrong snapshot"):
            v3.ingest_one(self.root, v3.INBOX / ("App_" + APPID + "--" + "b"*64 + ".json"),
                          offline_fixture=True, now=NOW)
        self.table["original_work_year"] = None
        write_json(self.root, self.candidate_relative, self.table)
        with self.assertRaises(ValueError):
            v3.ingest_one(self.root, self.candidate_relative,
                          offline_fixture=True, now=NOW)

    def test_real_v3_workflow_shell_syntax_and_shared_lock(self):
        import textwrap
        workflow = (v3.ROOT / ".github/workflows/ingest-dossier-v3.yml").read_text(
            encoding="utf-8"
        )
        self.assertIn("group: taste-steam-review-dossier-canonical-writer", workflow)
        self.assertIn("data/ai_inbox/dossier_v3/*.json", workflow)
        name = "      - name: Ingest V3 candidates and recompute Deep without exposing partial commits"
        self.assertIn(name, workflow)
        tail = workflow.split(name, 1)[1]
        self.assertIn("        run: |", tail)
        # Extract the YAML literal block, not all subsequent workflow steps.
        # The next step is a separate Deep Lite refresh after the V3 push.
        body = tail.split("        run: |", 1)[1].splitlines()
        script_lines = []
        for line in body:
            if line.strip() and not line.startswith("          "):
                break
            script_lines.append(line)
        self.assertIn("git push origin HEAD:refs/heads/main", "\n".join(script_lines))
        script = textwrap.dedent("\n".join(script_lines)) + "\n"
        refresh = "      - name: Refresh Deep Lite after canonical V3 publication"
        self.assertIn(refresh, tail)
        self.assertLess(tail.index("git push origin HEAD:refs/heads/main"), tail.index(refresh))
        refresh_step = tail.split(refresh, 1)[1]
        self.assertIn("if: steps.gate.outputs.activated == 'true'", refresh_step)
        self.assertIn("run: bash scripts/persist_deep_lite.sh", refresh_step)
        result = subprocess.run(
            ["bash", "-n"], input=script, text=True,
            capture_output=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_branch_root_and_symlink_escape_rejected(self):
        with self.assertRaises(ValueError):
            v3.require("deep", repo_root=v3.ROOT, offline_fixture=True)
        outside = self.root.parent / (self.root.name + ".json")
        outside.write_text("{}", encoding="utf-8")
        self.addCleanup(outside.unlink, missing_ok=True)
        local = self.root / self.candidate_relative
        local.unlink()
        local.symlink_to(outside)
        with self.assertRaises(ValueError):
            v3.ingest_one(self.root, self.candidate_relative,
                          offline_fixture=True, now=NOW)


if __name__ == "__main__":
    unittest.main()

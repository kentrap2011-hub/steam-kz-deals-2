"""Read-only real OLD reuse regression. Historical time is actual acceptance time, never live."""
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import deep_lite
import progressive_pass1
import progressive_pass2
from build_dossier_v3_manual_work import legacy_history, LEGACY, MANIFEST
from taste_steam_review_dossier_daily import load_contract
from taste_steam_review_dossier_strict import inspect_accepted_legacy

ROOT = Path(__file__).resolve().parents[1]
REAL = {
    "1887840": "89ef3105d5a63cb45ce8c32c04c6c6be7f7d7cba",
    "208650": "68c42bbbad8a5bee2273d57b771f9f4725f8c1fd",
}
FROZEN_SCOPE_COMMIT = "42b11d990efa7ee0994f3e820b6d6f615893a8f5"
CONTRACT = load_contract(ROOT / "config/taste_steam_review_dossier_contract.json")


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args])


def record(appid):
    path = LEGACY / f"App_{appid}.json"
    raw = (ROOT / path).read_bytes()
    return {"path": path.as_posix(), "doc": json.loads(raw),
            "content_sha256": hashlib.sha256(raw).hexdigest()}


class LegacyCompatibilityTests(unittest.TestCase):
    def test_real_accepted_legacy_at_original_time_and_live_expiration(self):
        for appid, commit in REAL.items():
            with self.subTest(appid=appid):
                rec = record(appid)
                doc = rec["doc"]
                as_of = datetime.fromisoformat(git("show", "-s", "--format=%cI", commit).decode().strip())
                self.assertEqual(git("show", commit + ":" + rec["path"]),
                                 (ROOT / rec["path"]).read_bytes())
                binding = inspect_accepted_legacy(rec, repo_root=ROOT, now=as_of,
                    expected_appid=appid, expected_title=doc["title"])
                self.assertEqual(binding, doc["web_evidence_contract_binding"])
                item = {"appid": appid, "dossier_path": rec["path"],
                        "dossier_content_sha256": rec["content_sha256"],
                        "dossier_compatibility_binding": binding,
                        "semantic_input": {"title": doc["title"]}}
                self.assertEqual(deep_lite.exact_dossier(item, at=as_of), doc)
                self.assertTrue(legacy_history(ROOT, appid, doc["title"], now=as_of,
                                               ttl=20, contract=CONTRACT)[2])
                current = datetime(2026, 12, 2, tzinfo=timezone.utc)
                self.assertFalse(legacy_history(ROOT, appid, doc["title"], now=current,
                                                ttl=20, contract=CONTRACT)[2])
                with self.assertRaises(ValueError):
                    deep_lite.exact_dossier(item, at=current)
                for key, bad in (("dossier_content_sha256", "0" * 64),
                                 ("dossier_compatibility_binding", {}),
                                 ("semantic_input", {"title": "wrong edition"})):
                    with self.assertRaises(ValueError):
                        deep_lite.exact_dossier({**item, key: bad}, at=as_of)
                print("REAL_LEGACY_HISTORICAL_PASS", appid, doc["title"], as_of.isoformat())

    def test_frozen_scope_backfill_reads_original_documents_without_research(self):
        # Both genuine OLD fixtures were in this committed purchase scope.
        # Today's queue is intentionally mutable (e.g. ownership or sale expiry).
        # Freeze the matching source, context, projection and queue together;
        # do not require a purchased game to remain eligible in live production.
        def frozen(path):
            return git("show", FROZEN_SCOPE_COMMIT + ":" + Path(path).resolve().relative_to(ROOT).as_posix())

        source = json.loads(frozen(deep_lite.SOURCE_WORK))
        context = [json.loads(line) for line in frozen(progressive_pass1.PROGRESSIVE_CONTEXT).splitlines() if line.strip()]
        projection = json.loads(frozen(progressive_pass1.TASTE_PROJECTION))
        queue = [json.loads(line) for line in frozen(progressive_pass1.TASTE_QUEUE).splitlines() if line.strip()]
        generation, bindings, rows = progressive_pass1.current_bindings(context, projection, queue)
        self.assertEqual(source["semantic_generation_id"], generation["semantic_generation_id"])
        self.assertEqual(source["profile_pin"], generation["profile_pin"])
        selected = {family: binding for family, binding in bindings.items()
                    if str(binding.get("appid")) in REAL}
        self.assertEqual({str(row["appid"]) for row in selected.values()}, set(REAL))
        # Real frozen work identities and original unchanged evidence;
        # the historical clock tests reuse before TTL expiry, not a live verdict.
        as_of = datetime.fromisoformat(git("show", "-s", "--format=%cI", REAL["208650"]).decode().strip())
        with patch.object(progressive_pass1, "current_bindings",
                          return_value=(generation, selected, {k: rows[k] for k in selected})):
            work = deep_lite.build_work({**source, "items": []},
                    current_state={"entries": {}, "order": []}, at=as_of)
        self.assertEqual({row["appid"] for row in work["items"]}, set(REAL))
        for item in work["items"]:
            self.assertEqual(item["dossier_path"], record(item["appid"])["path"])
            self.assertEqual(item["dossier_content_sha256"], record(item["appid"])["content_sha256"])
        # Paired fixed-clock proof using the same real immutable Git evidence:
        # only an exact already-accepted work ID can survive publication.
        source = {**source, "items": []}
        with patch.object(progressive_pass1, "current_bindings",
                          return_value=(generation, selected, {k: rows[k] for k in selected})), \
             patch.object(deep_lite, "_BACKFILL_CACHE", {}), \
             patch.object(progressive_pass2, "canonical_dossier_loader",
                          wraps=progressive_pass2.canonical_dossier_loader) as load_dossier:
            full = deep_lite._current_v3_backfill(source, set(), as_of)
            self.assertEqual(len(full), 2)
            self.assertEqual(load_dossier.call_count, 2)
            chosen = full[0]
            key = deep_lite.item_id(chosen)
            accepted = {"entries": {key: {
                **{field: chosen[field] for field in deep_lite.IDENTITY_FIELDS if field != "item_id"},
                "item_id": key, "fit_status": "fit",
                "title": chosen["semantic_input"]["title"],
            }}}
            load_dossier.reset_mock()
            # Exact same output as the old full projection filtered by accepted
            # identity, with only one evidence read instead of two.
            self.assertEqual(deep_lite.accepted_current_index(
                source, accepted, as_of, current_generation=generation,
            ), {chosen["work_id"]: (accepted["entries"][key], chosen)})
            self.assertEqual(load_dossier.call_count, 1)
            load_dossier.reset_mock()
            absent = {"entries": {"old": {"work_id": "obsolete-work-id", "fit_status": "fit"}}}
            self.assertEqual(deep_lite.accepted_current_index(
                source, absent, as_of, current_generation=generation,
            ), {})
            self.assertEqual(load_dossier.call_count, 0)
            # Narrowing never bypasses the existing exact binding or TTL gate.
            for field in ("authorization_id", "dossier_content_sha256", "profile_pin_sha256"):
                bad = {"entries": {key: {**accepted["entries"][key], field: "wrong"}}}
                self.assertEqual(deep_lite.accepted_current_index(
                    source, bad, as_of, current_generation=generation,
                ), {})
            expired = datetime(2026, 12, 2, tzinfo=timezone.utc)
            self.assertEqual(deep_lite.accepted_current_index(
                source, accepted, expired, current_generation=generation,
            ), {})
            # Narrow reads do not populate or overwrite the full work cache.
            self.assertEqual(deep_lite._current_v3_backfill(source, set(), as_of), full)
            self.assertEqual(len(deep_lite._BACKFILL_CACHE), 1)
        print("REAL_LEGACY_BACKFILL_PASS", sorted(REAL))
        print("PUBLICATION_FIXED_CLOCK_SCOPE_EQUIVALENCE_OK full_reads=2 matched_reads=1 absent_reads=0")

    def test_uncommitted_copy_is_not_accepted_evidence(self):
        appid = "208650"
        rec = record(appid)
        as_of = datetime.fromisoformat(git("show", "-s", "--format=%cI", REAL[appid]).decode().strip())
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            disk = root / rec["path"]
            disk.parent.mkdir(parents=True)
            disk.write_bytes((ROOT / rec["path"]).read_bytes())
            with self.assertRaisesRegex(ValueError, "not exact committed canonical evidence"):
                inspect_accepted_legacy(rec, repo_root=root, now=as_of,
                    expected_appid=appid, expected_title=rec["doc"]["title"], contract=CONTRACT)

    def test_current_canonical_legacy_census(self):
        now = datetime.now(timezone.utc)
        manifest = deep_lite.load(ROOT / MANIFEST)
        scope = {row["appid"]: row["title"] for row in manifest["items"]}
        stats = Counter()
        for path in (ROOT / LEGACY).glob("App_*.json"):
            appid = path.stem.removeprefix("App_")
            stats["all_files"] += 1
            doc = json.loads(path.read_bytes())
            stats["format:" + str(doc.get("schema"))] += 1
            expiry = datetime.fromisoformat(doc["expires_at_utc"].replace("Z", "+00:00"))
            stats["all_expired" if expiry <= now else "all_unexpired"] += 1
            if appid not in scope:
                continue
            stats["in_scope"] += 1
            try:
                fresh = legacy_history(ROOT, appid, scope[appid], now=now,
                        ttl=manifest["ttl_days"], contract=CONTRACT)[2]
            except (ValueError, TypeError, KeyError):
                fresh = False
            if fresh:
                stats["in_scope_compatible_current"] += 1
            else:
                stats["in_scope_stale_or_incompatible"] += 1
        print("LEGACY_CENSUS", json.dumps(dict(stats), sort_keys=True))
        self.assertEqual(stats["in_scope"], stats["in_scope_compatible_current"]
                         + stats["in_scope_stale_or_incompatible"])


if __name__ == "__main__":
    unittest.main(verbosity=2)

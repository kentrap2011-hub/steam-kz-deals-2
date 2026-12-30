"""Offline tests for the owner-approved one-shot #1023 operator wrapper."""
import copy
import hashlib
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import deep_lite_prune_once_20261230 as ops


class GuardTest(unittest.TestCase):
    def setUp(self):
        self.approved = json.loads(ops.APPROVED.read_text())
        self.base = "a" * 40
        self.fresh = copy.deepcopy(self.approved)
        self.fresh["base"] = self.base

    def test_exact_fresh_snapshot(self):
        self.assertEqual(len(ops.validate(self.approved, self.fresh, self.base)), 18)

    def test_drift_rejected(self):
        cases = [
            lambda p: p.update(base="b"*40),
            lambda p: p.update(pending=True),
            lambda p: p.update(never_started=["fake"]),
            lambda p: p.update(work_manifest_id="changed"),
            lambda p: p["batches"][0].update(action="retire"),
            lambda p: p["batches"][1].update(action="replace"),
            lambda p: p["batches"][7].update(file_sha256="changed"),
            lambda p: p["batches"][7]["confirmed"][0].update(accepted_item_id="changed"),
            lambda p: p["batches"].pop(),
        ]
        for change in cases:
            with self.subTest(change=change):
                fresh = copy.deepcopy(self.fresh)
                change(fresh)
                with self.assertRaises(ValueError):
                    ops.validate(self.approved, fresh, self.base)

    def test_scope_guard_independent_of_reviewed_fixture(self):
        for changed in ("active", "extra", "missing"):
            with self.subTest(changed=changed):
                p = copy.deepcopy(self.fresh)
                if changed == "active":
                    p["batches"][0]["action"] = "retire"
                elif changed == "extra":
                    p["batches"][1]["action"] = "replace"
                else:
                    p["batches"][7]["action"] = "keep"
                with self.assertRaises(ValueError):
                    ops.validate(p, p, self.base)

    def test_readback_real_disposable_git(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            def git(*args):
                return subprocess.check_output(["git", "-C", tmp, *args], stderr=subprocess.DEVNULL).decode().strip()
            def put(path, data):
                dest = root / path
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(data)
            git("init")
            git("config", "user.name", "steam-kz-bot")
            git("config", "user.email", "steam-kz-bot@users.noreply.github.com")
            p = copy.deepcopy(self.approved)
            for row in p["batches"]:
                raw = row["path"].encode()
                put(f"{ops.INBOX}/{row['path']}", raw)
                row["file_sha256"] = hashlib.sha256(raw).hexdigest()
            put(f"{ops.INBOX}/retired_test.work", b"prior retired")
            put(ops.STATE, b"state")
            put(ops.REPORT, b"report")
            put(ops.WORK, json.dumps({"manual_manifest_id":p["work_manifest_id"],
                                      "items":[{}]*85}).encode())
            git("add", ".")
            git("commit", "-m", "base")
            base = git("rev-parse","HEAD")
            p["base"] = base
            for row in p["batches"]:
                if row["action"] == "retire":
                    src = root / ops.INBOX / row["path"]
                    src.rename(src.with_name(src.name.replace("ready_", "retired_", 1)))
            git("add", "-A")
            git("commit", "-m", "data(deep-lite): ingest independent exact-bound one-pass results")
            tip = git("rev-parse", "HEAD")
            with patch.object(ops, "ROOT", root):
                ops.verify_readback(p, p, base, tip)
                put(ops.STATE, b"tampered")
                git("add", ".")
                git("commit", "-m", "unexpected state change")
                with self.assertRaises(ValueError):
                    ops.verify_readback(p, p, base, git("rev-parse","HEAD"))


if __name__ == "__main__":
    unittest.main()

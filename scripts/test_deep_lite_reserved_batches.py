"""Offline regression: exact reservations, immutable drift, terminal release and Git proof."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

import deep_lite
import deep_lite_reserved_batches as r


def work(ids, profile):
    items = [{"appid": str(n), "item_id": deep_lite.sha256([n, profile]),
              "reference_anchors": [{"anchor_id": profile, "fit_points": 40}]}
             for n in ids]
    material = {"contract": deep_lite.WORK_CONTRACT, "schema_version": 1,
                "active": True, "mode": "production_active",
                "profile_pin": {"profile": profile}, "semantic_bindings": {"profile": profile},
                "items": items, "blocked": []}
    mid = deep_lite.sha256(material)
    return {**material, "manual_manifest_id": mid,
            "manual_submission_path": f"{r.INBOX_PATH}/batch_{mid}.json"}


class Reservations(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.inbox = self.root / r.INBOX_PATH

    def ready(self):
        return sorted(self.inbox.glob("ready_*.work"))

    def apps(self, path):
        return [i["appid"] for i in deep_lite.load(path)["items"]]

    def test_immutable_scope_drift_pending_and_release(self):
        self.assertEqual(len(r.issue_ready_batches(work(range(1, 97), "old"), "1"*40, self.inbox)), 3)
        a, b, c = self.ready()
        self.assertEqual([len(self.apps(p)) for p in (a,b,c)], [40,40,16])
        self.assertEqual(self.apps(a), list(map(str, range(1,41))))
        original = a.read_bytes()
        # A session saved 12; GitHub sees profile/queue drift but not Page rows.
        # Original assignment must remain byte-identical.
        r.issue_ready_batches(work(range(1,101), "new"), "2"*40, self.inbox)
        self.assertEqual(a.read_bytes(), original)
        all_ids = [n for p in self.ready() for n in self.apps(p)]
        self.assertEqual(len(all_ids), len(set(all_ids)))
        self.assertEqual(len(all_ids), 100)
        pending = self.inbox / ("batch_"+deep_lite.load(a)["manual_manifest_id"]+".json")
        pending.write_text("{}")
        self.assertEqual(r.issue_ready_batches(work(range(1,105),"new"),"3"*40,self.inbox), [])
        self.assertEqual(a.read_bytes(), original)
        self.assertFalse(set(self.apps(a)) & set(self.apps(b)))
        # Only terminal intake releases A; accepted siblings absent from current work.
        pending.unlink()
        r.release_processed(self.inbox,pending)
        self.assertFalse(a.exists())
        self.assertEqual(len(r.issue_ready_batches(work([1,2,101,102,103,104],"new"),"4"*40,self.inbox)),1)
        self.assertEqual(self.apps(self.ready()[-1]),["1","2","101","102","103","104"])
        self.assertEqual(len({n for p in self.ready() for n in self.apps(p)}),
                         sum(len(self.apps(p)) for p in self.ready()))

    def test_legacy_pending_not_bypassed(self):
        self.inbox.mkdir(parents=True)
        (self.inbox/("batch_"+"a"*64+".json")).write_text("{}")
        self.assertEqual(r.issue_ready_batches(work(range(1,42),"old"),"1"*40,self.inbox), [])
        self.assertEqual(self.ready(), [])

    def test_git_origin_and_complete_scope(self):
        def git(*args):
            return subprocess.check_output(["git","-C",str(self.root),*args],text=True).strip()
        git("init","-b","main")
        git("config","user.name","steam-kz-bot")
        git("config","user.email",r.WRITER_EMAIL)
        git("commit","--allow-empty","-m","source")
        base=git("rev-parse","HEAD")
        r.issue_ready_batches(work(range(1,41),"old"),base,self.inbox)
        path=self.ready()[0]
        ready=deep_lite.expand_work(deep_lite.load(path))
        git("add",".")
        git("commit","-m",r.WRITER_MESSAGE)
        issued=git("rev-parse","HEAD")
        submission=self.root/ready["manual_submission_path"]
        partial={"contract":"DEEP-LITE-MANUAL-BATCH-V1","manifest_id":ready["manual_manifest_id"],"ranked_games":[]}
        submission.write_text(json.dumps(partial))
        git("add",".")
        git("commit","-m","submit")
        origin=git("rev-parse","HEAD")
        self.assertEqual(r.committed_reserved_work(git,origin,ready["manual_manifest_id"],
                                                   ready["manual_submission_path"]),(ready,issued))
        _, report=deep_lite.ingest_manual_batch(ready,ready["manual_submission_path"],partial,
                      starting_state={"entries":{},"order":[]})
        self.assertEqual(report["rejected"][0]["reason"],"incomplete immutable reserved batch")
        # A same-commit fabricated ready file cannot authorize transport.
        self.assertIsNone(r.committed_reserved_work(git,issued,ready["manual_manifest_id"],
                                                    ready["manual_submission_path"]))


if __name__=="__main__":
    unittest.main(verbosity=2)

"""Offline RESUME journal and canonical ordinal acceptance regression."""
import copy
import json
import tempfile
import unittest
from pathlib import Path

import deep_lite
import deep_lite_resume as resume


def plan(ids=(1, 2, 3, 4), manifest="a", changed=()):
    return {"schema": resume.PLAN, "pin": "f"*40, "manifest_id": manifest*64,
            "submission_path": "data/ai_inbox/deep_lite/results/batch_"+manifest*64+".json",
            "profile_key": "e"*64, "calibration_key": "d"*64,
            "anchor_levels": {"high": 45, "low": 35, "bottom": 20},
            "items": [{"appid": str(i), "item_id": f"{i:064x}",
                       "input_key": f"{i+100+(1000 if i in changed else 0):064x}",
                       "title": f"game {i}"} for i in ids]}


def row(i, high="high", low="low", status="fit"):
    return {"appid": str(i), "positives": ["concrete positive "+str(i)], "negatives": ["risk"],
            "nuances": ["detail"], "placement_reason": "personal comparison", "fit_status": status,
            "higher_anchor_id": high, "lower_anchor_id": low}


class ResumeTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        self.p = plan()
        self.sha = resume.add_plan(self.folder, self.p)["sha256"]

    def key(self, i):
        return self.p["items"][i-1]["input_key"]

    def test_interruption_recovery_order_and_canonical_ingest(self):
        resume.append(self.folder, self.sha, row(1))
        resume.append(self.folder, self.sha, row(2, "low", "bottom"))
        with self.assertRaises(ValueError):
            resume.batch(self.folder, self.sha)
        # New invocation: only confirmed files exist; no in-memory state.
        restored = resume.view(self.folder, self.sha)
        self.assertEqual([x["appid"] for x in restored["pending"]], ["3", "4"])
        with self.assertRaises(ValueError):
            resume.append(self.folder, self.sha, row(1))
        resume.append(self.folder, self.sha, row(3), self.key(1))
        resume.append(self.folder, self.sha, row(4))
        out = resume.batch(self.folder, self.sha)
        batch = json.loads(Path(out["path"]).read_text())
        self.assertEqual([x["appid"] for x in batch["ranked_games"]], ["3","1","4","2"])
        self.assertEqual(len(list(self.folder.glob("checkpoint-*.json"))), 4)
        self.assertEqual(sum(len(json.loads(x.read_text())["row"]) for x in self.folder.glob("checkpoint-*.json")), 32)
        anchors = [{"anchor_id": k, "fit_points": v} for k,v in self.p["anchor_levels"].items()]
        work = {"contract": deep_lite.WORK_CONTRACT, "manual_manifest_id": self.p["manifest_id"],
                "items": [{**{k: item["item_id"] for k in deep_lite.IDENTITY_FIELDS},
                           "appid": item["appid"], "title": item["title"], "reference_anchors": anchors}
                          for item in self.p["items"]]}
        empty = {"contract": deep_lite.STATE_CONTRACT, "schema_version": 1, "entries": {}, "order": []}
        state, report = deep_lite.ingest_manual_batch(work, out["submission_path"], batch, starting_state=empty)
        self.assertFalse(report["rejected"], report)
        self.assertEqual([state["entries"][k]["appid"] for k in state["order"]], ["3","1","4","2"])
        self.assertEqual(len(report["accepted"]), 4)
        # Same order/qualitative rows yields exact same canonical ordinal scores.
        direct = {"contract": batch["contract"], "manifest_id": batch["manifest_id"],
                  "ranked_games": [row(3), row(1), row(4), row(2,"low","bottom")]}
        state2, _ = deep_lite.ingest_manual_batch(work, out["submission_path"], direct,
            starting_state={"contract": deep_lite.STATE_CONTRACT, "schema_version": 1, "entries": {}, "order": []})
        self.assertEqual({k:v["fit_points"] for k,v in state["entries"].items()},
                         {k:v["fit_points"] for k,v in state2["entries"].items()})
        before = copy.deepcopy(state["entries"])
        state, report = deep_lite.ingest_manual_batch(work, out["submission_path"], batch, starting_state=state)
        self.assertEqual(state["entries"], before)
        self.assertEqual(len(report["duplicate"]), 4)

    def test_queue_drift_and_changed_input(self):
        resume.append(self.folder, self.sha, row(1))
        resume.append(self.folder, self.sha, row(2))
        p2 = plan((2, 3, 5), "b", changed=(2,))
        sha2 = resume.add_plan(self.folder, p2)["sha256"]
        self.assertEqual([x["appid"] for x in resume.view(self.folder, sha2)["pending"]], ["2","3","5"])
        p3 = plan((5, 1, 2), "c")
        sha3 = resume.add_plan(self.folder, p3)["sha256"]
        v = resume.view(self.folder, sha3)
        self.assertEqual([x["appid"] for x in v["pending"]], ["5"])
        resume.append(self.folder, sha3, row(5), self.key(2))
        self.assertEqual([x["appid"] for x in json.loads(Path(resume.batch(self.folder, sha3)["path"]).read_text())["ranked_games"]],
                         ["1","5","2"])

    def test_calibration_change_preserves_evidence(self):
        resume.append(self.folder, self.sha, row(1))
        other = self.folder/"new"
        p2 = plan((1,), "b")
        p2["calibration_key"] = "c"*64
        p2["anchor_levels"]["new"] = 40
        with self.assertRaises(ValueError):
            resume.add_plan(self.folder, p2)
        sha2 = resume.add_plan(other, p2)["sha256"]
        newrow = row(1,"high","new")
        newrow["placement_reason"] = "recalibrated comparison only"
        changed = copy.deepcopy(newrow)
        changed["positives"] = ["different"]
        with self.assertRaises(ValueError):
            resume.append(other, sha2, changed, reuse_from=self.folder)
        resume.append(other, sha2, newrow, reuse_from=self.folder)
        self.assertEqual(resume.view(other, sha2)["ranked"][0]["row"]["positives"], row(1)["positives"])
        self.assertEqual(resume.view(self.folder, self.sha)["ranked"][0]["row"], row(1))

    def test_plan_repin_is_idempotent_and_saved_batch_is_verified(self):
        repin = copy.deepcopy(self.p)
        repin["pin"] = "9"*40
        result = resume.add_plan(self.folder, repin)
        self.assertEqual(result["sha256"], self.sha)
        self.assertFalse(result["created"])
        self.assertEqual(len(list(self.folder.glob("plan-*.json"))), 1)
        for i in range(1,5):
            resume.append(self.folder,self.sha,row(i))
        result = resume.batch(self.folder,self.sha)
        recovered = resume.inspect_submission(self.folder)
        self.assertEqual(recovered["batch"]["sha256"], result["sha256"])
        self.assertIsNone(recovered["sent"])
        marker = {"schema":"DEEP-LITE-RESUME-SENT-V1","path":result["submission_path"],
                  "manifest_id":result["manifest_id"],"commit":"a"*40,"sha256":result["sha256"],
                  "file_id":"file_exact","rows":4}
        (self.folder/"sent.json").write_bytes(resume.encode(marker))
        self.assertEqual(resume.inspect_submission(self.folder)["sent"],marker)
        Path(result["path"]).write_bytes(b"{}")
        with self.assertRaises(ValueError):
            resume.inspect_submission(self.folder)

    def test_same_calibration_archive_reuse_preserves_pairwise_order(self):
        resume.append(self.folder,self.sha,row(1))
        resume.append(self.folder,self.sha,row(2),self.key(1))
        other = self.folder/"new"
        p2 = plan((1,2),"b")
        sha2 = resume.add_plan(other,p2)["sha256"]
        resume.append(other,sha2,row(1),reuse_from=self.folder)
        with self.assertRaises(ValueError):
            resume.append(other,sha2,row(2),reuse_from=self.folder)
        resume.append(other,sha2,row(2),self.key(1),reuse_from=self.folder)
        self.assertEqual([x["row"]["appid"] for x in resume.view(other,sha2)["ranked"]],["2","1"])

    def test_bad_neighbor_and_tamper_fail_closed(self):
        resume.append(self.folder, self.sha, row(1))
        with self.assertRaises(ValueError):
            resume.append(self.folder, self.sha, row(2,"low","bottom"), self.key(1))
        with self.assertRaises(ValueError):
            resume.append(self.folder, self.sha, row(2,"high","bottom"))
        self.assertEqual(len(list(self.folder.glob("checkpoint-*.json"))), 1)
        file = next(self.folder.glob("checkpoint-*.json"))
        file.write_bytes(file.read_bytes()+b" ")
        with self.assertRaises(ValueError):
            resume.view(self.folder, self.sha)

    def test_missing_checkpoint_and_fork_fail_closed(self):
        first = resume.append(self.folder, self.sha, row(1))
        resume.append(self.folder, self.sha, row(2))
        Path(first["path"]).unlink()
        with self.assertRaises(ValueError):
            resume.view(self.folder, self.sha)

    def test_non_fit_and_multiple_intervals(self):
        resume.append(self.folder, self.sha, row(1,None,None,"not_fit"))
        resume.append(self.folder, self.sha, row(2,"low","bottom"))
        resume.append(self.folder, self.sha, row(3))
        resume.append(self.folder, self.sha, row(4,None,"high"))
        self.assertEqual([x["row"]["appid"] for x in resume.view(self.folder,self.sha)["ranked"]],
                         ["4","3","2","1"])


if __name__ == "__main__":
    unittest.main()

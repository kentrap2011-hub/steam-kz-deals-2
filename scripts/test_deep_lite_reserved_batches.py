"""Offline regression: exact reservations, immutable drift, terminal release and Git proof."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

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

    def test_two_packet_buffer_immutable_drift_pending_and_fresh_refill(self):
        self.assertEqual(r.ready_batch_limit(), 2)
        self.assertEqual(len(r.issue_ready_batches(work(range(1, 543), "old"), "1"*40, self.inbox)), 2)
        a, b = self.ready()
        self.assertEqual([len(self.apps(p)) for p in (a,b)], [40,40])
        self.assertEqual(self.apps(a), list(map(str, range(1,41))))
        self.assertEqual(self.apps(b), list(map(str, range(41,81))))
        originals = {p: p.read_bytes() for p in (a,b)}
        # New priority games arrive and old unreserved work leaves. No new
        # reserve while both slots are occupied; neither issued input changes.
        current = [1000,1001] + list(range(41, 100))
        self.assertEqual(r.issue_ready_batches(work(current, "new"), "2"*40, self.inbox), [])
        self.assertEqual({p: p.read_bytes() for p in self.ready()}, originals)
        pending = self.inbox / ("batch_"+deep_lite.load(a)["manual_manifest_id"]+".json")
        pending.write_text("{}")
        self.assertEqual(r.issue_ready_batches(work(current,"new"),"3"*40,self.inbox), [])
        self.assertEqual(a.read_bytes(), originals[a])
        # Delivery may already have selected B; A's terminal intake frees
        # only one slot. New C follows the latest actual broad order.
        pending.unlink()
        r.release_processed(self.inbox,pending)
        self.assertFalse(a.exists())
        self.assertEqual(len(r.issue_ready_batches(work(current,"new"),"4"*40,self.inbox)),1)
        self.assertEqual(b.read_bytes(), originals[b])
        self.assertEqual(self.apps(self.ready()[-1]),["1000","1001"]+list(map(str,range(81,100))))
        self.assertEqual(len({n for p in self.ready() for n in self.apps(p)}),
                         sum(len(self.apps(p)) for p in self.ready()))

    def test_legacy_overfull_buffer_grandfathered_until_terminal_release(self):
        with patch.object(r, "ready_batch_limit", return_value=None):
            self.assertEqual(len(r.issue_ready_batches(work(range(1, 97), "old"), "1"*40, self.inbox)), 3)
        a,b,c = self.ready()
        original = {p:p.read_bytes() for p in self.ready()}
        self.assertEqual(r.issue_ready_batches(work(range(100,300),"new"),"2"*40,self.inbox), [])
        self.assertEqual({p:p.read_bytes() for p in self.ready()},original)
        for p in (a,b):
            r.release_processed(self.inbox,deep_lite.load(p)["manual_submission_path"])
            issued = r.issue_ready_batches(work(range(100,300),"new"),"3"*40,self.inbox)
            self.assertEqual(len(issued), 0 if p==a else 1)
        self.assertEqual(c.read_bytes(),original[c])
        self.assertEqual(len(self.ready()),2)
        self.assertEqual(self.apps(self.ready()[-1]),list(map(str,range(100,140))))

    def test_small_scope_and_config_fail_closed(self):
        self.assertEqual(r.issue_ready_batches(work([], "old"), "1"*40, self.inbox), [])
        self.assertEqual(len(r.issue_ready_batches(work(range(1,46), "old"), "2"*40, self.inbox)),2)
        a,b=self.ready()
        self.assertEqual([len(self.apps(p)) for p in (a,b)],[40,5])
        self.assertEqual(r.issue_ready_batches(work(range(1,100), "new"), "3"*40,self.inbox), [])
        for value in (True, 0, 3, "2", None):
            with patch.object(deep_lite,"contract",return_value={
                "manual_execution":{"resume":{"reserved_batch_policy":{"max_ready_batches":value}}}}):
                with self.assertRaises(ValueError):
                    r.ready_batch_limit()
        with patch.object(deep_lite,"contract",return_value={}):
            self.assertIsNone(r.ready_batch_limit())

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

    def test_prune_mixed_and_unknown_with_exact_late_transport(self):
        def git(*args):
            return subprocess.check_output(["git", "-C", str(self.root), *args], text=True,
                                           stderr=subprocess.DEVNULL).strip()
        git("init", "-b", "main")
        git("config", "user.name", "steam-kz-bot")
        git("config", "user.email", r.WRITER_EMAIL)
        git("commit", "--allow-empty", "-m", "source")
        with patch.object(r, "ready_batch_limit", return_value=None):
            r.issue_ready_batches(work(range(1, 84), "old"), git("rev-parse","HEAD"), self.inbox)
        git("add", ".")
        git("commit", "-m", r.WRITER_MESSAGE)
        a,b,c = self.ready()
        original = a.read_bytes()
        old = deep_lite.expand_work(deep_lite.load(a))
        origin = git("rev-parse", "HEAD")
        # A entirely confirmed; B mixed; C contains unknown current absence.
        def match(app, relation="same"):
            return ({"fit_status":"fit","item_id":deep_lite.sha256(app)},
                    {"appid":str(app),"current_compatibility":{
                        "sale_episode":{"relation":relation},"assessment_profile_status":"retained_ordinary_history"}})
        matches = {str(n):match(n) for n in range(1,79)}
        matches["81"] = match(81)
        matches["82"] = match(82,"unknown")
        current = work([79,80,83],"new")
        plan = r.prune_preview(current,matches,self.inbox,origin)
        self.assertEqual([x["action"] for x in plan["batches"]],["retire","keep","keep"])
        plan = r.prune_preview(current,matches,self.inbox,origin,
                               [deep_lite.load(b)["manual_manifest_id"],deep_lite.load(c)["manual_manifest_id"]])
        self.assertEqual([x["action"] for x in plan["batches"]],["retire","replace","keep"])
        # Pending or changed base fails before any write.
        pending=self.inbox/("batch_"+old["manual_manifest_id"]+".json")
        pending.write_text("{}")
        with self.assertRaises(ValueError):
            r.apply_prune(plan,current,matches,self.inbox,origin,git=git)
        pending.unlink()
        with self.assertRaises(ValueError):
            r.apply_prune(plan,current,matches,self.inbox,"a"*40,git=git)
        self.assertEqual(a.read_bytes(),original)
        self.assertEqual(r.apply_prune(plan,current,matches,self.inbox,origin,git=git),78)
        self.assertEqual([self.apps(p) for p in self.ready()],[["79","80"],["81","82","83"]])
        archives=sorted(self.inbox.glob("retired_*.work"))
        self.assertEqual(archives[0].read_bytes(),original)
        with self.assertRaises(ValueError):
            r.apply_prune(plan,current,matches,self.inbox,origin,git=git)
        git("add",".")
        git("commit","-m",r.WRITER_MESSAGE)
        retired_commit=git("rev-parse","HEAD")
        pending.write_text("{}")
        git("add",".")
        git("commit","-m","late original submission")
        late=git("rev-parse","HEAD")
        self.assertEqual(r.committed_reserved_work(git,late,old["manual_manifest_id"],
                                                   old["manual_submission_path"]),(old,origin))
        # A forged archive copy or edited archive does not authorize submission.
        git("reset","--hard",retired_commit)
        archives[0].write_bytes(original.replace(b'"active": true', b'"active": false'))
        git("add",".")
        git("commit","-m","tamper")
        pending.write_text("{}")
        git("add",".")
        git("commit","-m","late original submission")
        self.assertIsNone(r.committed_reserved_work(git,git("rev-parse","HEAD"),
                                                   old["manual_manifest_id"],old["manual_submission_path"]))

    def test_operator_rebuffer_protected_original_and_cross_sequence_late_hold(self):
        def git(*args):
            return subprocess.check_output(["git","-C",str(self.root),*args],text=True,
                                           stderr=subprocess.DEVNULL).strip()
        git("init","-b","main")
        git("config","user.name","steam-kz-bot")
        git("config","user.email",r.WRITER_EMAIL)
        git("commit","--allow-empty","-m","source")
        with patch.object(r,"ready_batch_limit",return_value=None):
            r.issue_ready_batches(work(range(1,97),"old"),git("rev-parse","HEAD"),self.inbox)
        git("add",".")
        git("commit","-m",r.WRITER_MESSAGE)
        base=git("rev-parse","HEAD")
        a,b,c=self.ready()
        original={p:p.read_bytes() for p in (a,b,c)}
        active=deep_lite.load(a)["manual_manifest_id"]
        old=deep_lite.expand_work(deep_lite.load(b))
        known=[deep_lite.load(p)["manual_manifest_id"] for p in (b,c)]
        current=work(range(1,86),"new")
        with self.assertRaises(ValueError):
            r.prune_preview(current,{},self.inbox,base,known[:1],rebuffer_keep=active)
        pending=self.inbox/Path(old["manual_submission_path"]).name
        pending.write_text("{}")
        with self.assertRaises(ValueError):
            r.prune_preview(current,{},self.inbox,base,known,rebuffer_keep=active)
        pending.unlink()
        plan=r.prune_preview(current,{},self.inbox,base,known,rebuffer_keep=active)
        self.assertEqual([x["action"] for x in plan["batches"]],["keep","retire_unstarted","retire_unstarted"])
        self.assertEqual(r.apply_prune(plan,current,{},self.inbox,base,git=git),56)
        self.assertEqual(a.read_bytes(),original[a])
        for p in (b,c):
            self.assertFalse(p.exists())
            self.assertEqual(p.with_name(p.name.replace("ready_","retired_")).read_bytes(),original[p])
        self.assertEqual(len(r.issue_ready_batches(current,base,self.inbox)),1)
        fresh=self.ready()[-1]
        self.assertEqual(self.apps(fresh),list(map(str,range(41,81))))
        self.assertEqual(deep_lite.load(fresh)["reserved_batch"]["sequence"],4)
        git("add",".")
        git("commit","-m",r.WRITER_MESSAGE)
        pending.write_text("{}")
        git("add",".")
        git("commit","-m","unexpected late original submission")
        late=git("rev-parse","HEAD")
        self.assertEqual(r.committed_reserved_work(git,late,old["manual_manifest_id"],
                                                   old["manual_submission_path"]),(old,base))
        fresh_result=self.inbox/Path(deep_lite.load(fresh)["manual_submission_path"]).name
        fresh_result.write_text("{}")
        self.assertLess(r.submission_order(self.inbox).index(fresh_result),
                        r.submission_order(self.inbox).index(pending))
        fresh_result.unlink()
        pending.unlink()
        r.release_processed(self.inbox,pending,["41"])
        self.assertTrue(fresh.exists())
        self.assertTrue(a.exists())
        self.assertEqual(len(list(self.inbox.glob("rebuffer_hold_*.work"))),1)
        self.assertEqual(r.issue_ready_batches(current,base,self.inbox),[])
        r.release_processed(self.inbox,fresh_result)
        self.assertEqual(list(self.inbox.glob("rebuffer_hold_*.work")),[])
        self.assertTrue(a.exists())

    def test_calendar_deferred_prune_preview_requires_exact_proof_and_absence(self):
        r.issue_ready_batches(work([1,2,3], "old"), "1"*40, self.inbox)
        current = work([3], "new")
        matches = {}
        for app in ("1","2","3"):
            accepted_id = deep_lite.sha256(app)
            proof = {"sale_episode": {"relation":"new"}, "repeat_deferred_by_calendar": True,
                     "assessment_profile_status":"retained_ordinary_history",
                     "accepted_item_id":accepted_id if app!="2" else "0"*64}
            matches[app] = ({"fit_status":"fit","item_id":accepted_id},
                            {"appid":app,"current_compatibility":proof})
        original = self.ready()[0].read_bytes()
        plan = r.prune_preview(current,matches,self.inbox,"1"*40)
        self.assertEqual(plan["batches"][0]["confirmed"],
                         [{"appid":"1","accepted_item_id":deep_lite.sha256("1")}])
        self.assertEqual(plan["batches"][0]["action"],"keep")
        self.assertEqual(self.ready()[0].read_bytes(),original)

    def test_late_old_and_replacement_pending_order_and_terminal_release(self):
        self.inbox.mkdir(parents=True)
        old="0"*64
        new="f"*64
        a=self.inbox/f"retired_000000000001_{old}.work"
        a.write_text("{}")
        old_result=self.inbox/f"batch_{old}.json"
        new_result=self.inbox/f"batch_{new}.json"
        old_result.write_text("{}")
        new_result.write_text("{}")
        replacement=self.inbox/f"ready_000000000001_{new}.work"
        replacement.write_text("{}")
        self.assertEqual(r.submission_order(self.inbox),[new_result,old_result])
        # New terminal intake happens normally; old terminal releases its own archive.
        r.release_processed(self.inbox,new_result)
        r.release_processed(self.inbox,old_result,["1"])
        self.assertFalse(a.exists())
        self.assertFalse(replacement.exists())

    def test_owner_one_off_exact_snapshot_guard(self):
        import copy
        import deep_lite_rebuffer_once_20261230 as ops
        approved = ops.approved_rows()
        base = "a"*40
        rows = copy.deepcopy(approved)
        for row in rows:
            row["action"] = "keep" if row["manifest"] == ops.ACTIVE else "retire_unstarted"
        plan = {"contract":"DEEP-LITE-RESERVED-PRUNE-V1", "base":base,
                "pending":False, "rebuffer_keep":ops.ACTIVE,
                "never_started":[row["manifest"] for row in rows if row["manifest"] != ops.ACTIVE],
                "batches":rows}
        self.assertEqual(len(ops.validate(plan,base,approved)),18)
        for mutate in (lambda p:p["never_started"].pop(),
                       lambda p:p["batches"][1].update(file_sha256="0"*64),
                       lambda p:p.update(pending=True),
                       lambda p:p["batches"][1].update(action="replace")):
            bad = copy.deepcopy(plan)
            mutate(bad)
            with self.assertRaises(ValueError):
                ops.validate(bad,base,approved)
        with self.assertRaises(ValueError):
            ops.validate(plan,"b"*40,approved)


if __name__=="__main__":
    unittest.main(verbosity=2)

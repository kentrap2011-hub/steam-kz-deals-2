import json
from datetime import datetime, timezone
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import dossier_v3_batch_transport as batch
import dossier_v3_canonical as canonical


def table(appid, title=None, year=2020):
    keys = json.loads(canonical.SCHEMA_PATH.read_text())["required"]
    result = {k: "Достоверный тестовый текст 🎮" for k in keys}
    result.update(title=title or "Game " + appid, steam_appid=appid,
                  original_work_year=year, target_edition_year=2021)
    return result


def line(appid, **kwargs):
    return json.dumps(table(appid, **kwargs), ensure_ascii=False)


class PureTests(unittest.TestCase):
    def test_digest_and_row_limit(self):
        raw = (line("1") + "\n").encode()
        self.assertEqual(len(batch.checked_rows(raw, batch.digest(raw))), 1)
        with self.assertRaises(ValueError):
            batch.checked_rows(raw, "0" * 64)
        with self.assertRaises(ValueError):
            batch.checked_rows(raw * 41, batch.digest(raw * 41))

    def test_invalid_siblings_and_unresolved_year(self):
        rows = list(batch.select_rows([line("1"), "{", line("2", year=None), line("3")],
                                     {"1": "Game 1", "2": "Game 2", "3": "Game 3"}, set()))
        self.assertIsNotNone(rows[0][1])
        self.assertEqual(rows[1][0]["state"], "rejected_validation")
        self.assertEqual(rows[2][0]["state"], "rejected_validation")
        self.assertIsNotNone(rows[3][1])

    def test_scope_and_order_and_exclusion(self):
        order = {str(n): "Game " + str(n) for n in range(1, 45)}
        rows = list(batch.select_rows([line("2"), line("1"), line("3", title="Wrong"),
                                      line("2"), line("4"), line("44")], order, {"1"}))
        self.assertEqual([x[1] is not None for x in rows], [True,False,False,False,True,False])

    def test_duplicate_keys(self):
        with self.assertRaises(ValueError):
            batch.strict_json('{"a":1,"a":2}')


class GitFixture(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.git("init", "-b", "main")
        self.git("config", "user.name", "Fixture")
        self.git("config", "user.email", "fixture@example.invalid")
        self.snap = "a" * 64
        items = [{"appid":str(n),"title":"Game "+str(n)} for n in range(1,4)]
        self.manifest = {"schema":"TASTE-STEAM-REVIEW-DOSSIER-WORK-V2","schema_version":2,
                         "status":"work_required","snapshot_id":self.snap,"ttl_days":30,
                         "prepared_for_date":"2026-12-03","prepared_at_utc":"2026-12-03T00:00:00Z",
                         "items":items,"prepared_required_items":items}
        self.put(canonical.MANIFEST, self.manifest)
        self.git("add", "--", str(canonical.MANIFEST))
        self.git("commit", "-m", "manifest")
        source_sha=self.git("rev-parse","HEAD:"+str(canonical.MANIFEST))
        self.put(batch.PROJECTION, {"schema":"DOSSIER-V3-MANUAL-WORK-V1","owner":"github_control_plane",
                                   "snapshot_id":self.snap,"source_manifest_blob_sha":source_sha,
                                   "source_required_count":3,"work_count":3,"status":"work_required",
                                   "ordered_items":items})
        self.git("add","--",str(batch.PROJECTION)); self.git("commit","-m","projection")
        self.pin=self.git("rev-parse","HEAD")
        raw=("\n".join([line("1"),line("2",year=None),line("3")])+"\n").encode()
        self.path=batch.BATCH_DIR+"/"+self.snap+"/"+self.pin+"--"+batch.digest(raw)+".jsonl"
        p=self.root/self.path; p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
        self.git("add","--",self.path); self.git("commit","-m","batch")
        self.origin=self.git("rev-parse","HEAD")
        self.when=datetime(2026,12,3,12,tzinfo=timezone.utc)

    def git(self,*args):
        return batch.git_text(self.root,*args)

    def put(self,path,obj):
        p=self.root/path;p.parent.mkdir(parents=True,exist_ok=True)
        p.write_text(json.dumps(obj,ensure_ascii=False)+"\n",encoding="utf-8")

    def stage(self):
        with patch.object(batch,"authorized",return_value=True), \
             patch.object(batch,"event_path",return_value=(self.path,self.origin,self.pin,self.when)), \
             patch.object(batch,"issue_ids",return_value=(set(),set())):
            return batch.stage(self.root)

    def test_independent_candidate_commits_then_existing_canonical_writer(self):
        plan=self.stage()
        self.assertEqual([x["state"] for x in plan["rows"]],["staged","rejected_validation","staged"])
        commits=self.git("rev-list","--reverse",self.origin+"..HEAD").splitlines()
        self.assertEqual(len(commits),2)
        for sha,appid in zip(commits,["1","3"]):
            self.assertEqual(self.git("diff","--name-status",sha+"^",sha),
                             "A\t"+str(canonical.INBOX/"App_".__add__(appid+"--"+self.snap+".json")))
        pending=batch.finalize(self.root,plan,{"rejected":[]})
        self.assertTrue(pending["pending"])
        self.assertFalse((self.root/batch.outcome_path(self.path)).exists())
        # Only the policy gate is mocked. Use the actual existing canonical
        # validator, individual immutable store/receipt writer in this temp Git repo.
        with patch.object(canonical,"require",return_value={}):
            result=canonical.ingest_pending(self.root)
        self.assertEqual(len(result["accepted"]),2)
        self.assertEqual(result["rejected"],[])
        self.git("add","--",str(canonical.STORE),str(canonical.RECEIPTS))
        self.git("commit","-m","canonical")
        final=batch.finalize(self.root,plan,result)
        self.assertEqual([x["state"] for x in final["rows"]],["accepted","rejected_validation","accepted"])
        self.assertTrue((self.root/batch.outcome_path(self.path)).exists())
        self.assertEqual(batch.previous_occupancy(self.root,self.git("rev-parse","HEAD"),
                        self.git("rev-parse","HEAD"),self.snap),{"1","2","3"})
        self.assertTrue(self.stage()["already_terminal"])

    def test_original_ready_survives_projection_removal_and_canonical_writer(self):
        # Rebuild the fixture with a real Ready commit between the START
        # projection and the authenticated batch publication.
        raw = (self.root / self.path).read_bytes()
        self.git("reset", "--hard", self.pin)
        # The fixture's original manifest is fixed. Use its actual original
        # clock and a publication timestamp inside that original interval.
        self.when = datetime(2026, 12, 14, 23, 59, tzinfo=timezone.utc)
        self.put(batch.READY, {"schema":"DOSSIER-V3-RESUME-READY-V1",
             "owner":"github_control_plane","mode":"explicit_owner_test_only",
             "status":"ready","pin":self.pin,"snapshot":self.snap,
             "source_manifest_blob_sha":self.git("rev-parse","HEAD:"+str(canonical.MANIFEST)),
             "generated_at_utc":"2026-12-03T01:00:00Z",
             "eligible_count":3,"assignment_count":3,"ordered_items":self.manifest["items"]})
        self.git("add","--",str(batch.READY))
        self.git("commit","--date=2026-12-03T01:00:00Z","-m","original Ready")
        parent=self.git("rev-parse","HEAD")
        p=self.root/self.path;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
        self.git("add","--",self.path);self.git("commit","-m","batch")
        self.origin=self.git("rev-parse","HEAD")
        proj=json.loads((self.root/batch.PROJECTION).read_text())
        proj["ordered_items"]=[self.manifest["items"][2]]
        proj["work_count"]=1
        self.put(batch.PROJECTION,proj)
        self.git("add","--",str(batch.PROJECTION));self.git("commit","-m","new projection")
        # Commit timestamps of the fixture must not depend on runner clock.
        # Set the publication cutoff after both original Ready commit and
        # generation, as the real authenticated batch event would provide.
        self.when = max(self.when, canonical._valid_time(self.git("show","-s","--format=%cI",parent)))
        with patch.object(batch,"authorized",return_value=True), \
             patch.object(batch,"event_path",return_value=(self.path,self.origin,parent,self.when)), \
             patch.object(batch,"issue_ids",return_value=(set(),set())):
            plan=batch.stage(self.root)
        self.assertEqual([x["state"] for x in plan["rows"]],["staged","rejected_validation","staged"])
        with patch.object(canonical,"require",return_value={}):
            result=canonical.ingest_pending(self.root)
        self.assertEqual(len(result["accepted"]),2)
        self.assertFalse(result["rejected"])

    def test_unissued_removed_row_is_not_replayed(self):
        proj=json.loads((self.root/batch.PROJECTION).read_text())
        proj["ordered_items"]=[self.manifest["items"][2]]
        proj["work_count"]=1
        self.put(batch.PROJECTION,proj)
        self.git("add","--",str(batch.PROJECTION));self.git("commit","-m","new projection")
        plan=self.stage()
        self.assertEqual([x["state"] for x in plan["rows"]],["excluded_current_scope","rejected_validation","staged"])

    def test_immutable_origin_and_pending_guard(self):
        self.assertEqual(batch.immutable_origin(self.root,self.origin,self.path),(self.origin,self.pin))
        with self.assertRaisesRegex(ValueError,"Earlier batch"):
            batch.previous_occupancy(self.root,self.origin,self.origin,self.snap)
        p=self.root/self.path;p.write_bytes(p.read_bytes()+b"\n")
        self.git("add","--",self.path);self.git("commit","-m","tamper")
        with self.assertRaisesRegex(ValueError,"immutable"):
            batch.immutable_origin(self.root,self.git("rev-parse","HEAD"),self.path)

    def test_transport_recovery_does_not_duplicate_commits(self):
        p=self.stage()
        head=self.git("rev-parse","HEAD")
        replay=self.stage()
        self.assertEqual([x["state"] for x in replay["rows"]],["existing","rejected_validation","existing"])
        self.assertEqual(self.git("rev-parse","HEAD"),head)
        self.assertEqual(p["batch_sha256"],replay["batch_sha256"])


if __name__=="__main__":
    unittest.main()

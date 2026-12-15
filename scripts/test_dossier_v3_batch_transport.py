import json
import os
import subprocess
from datetime import datetime, timedelta, timezone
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
        self.when=datetime.now(timezone.utc)
        self.raw=raw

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

    def commit_at(self, message, at, *, bot=True):
        env={**os.environ,"GIT_AUTHOR_DATE":at.isoformat(),"GIT_COMMITTER_DATE":at.isoformat()}
        name, email = (("github-actions[bot]",canonical.WRITER_EMAIL) if bot
                       else ("Fixture owner","fixture-owner@example.invalid"))
        subprocess.check_output(["git","-C",str(self.root),"-c","user.name="+name,
            "-c","user.email="+email,"commit","-qm",message],env=env)
        return self.git("rev-parse","HEAD")

    def projection(self, manifest, rows):
        self.put(batch.PROJECTION,{"schema":"DOSSIER-V3-MANUAL-WORK-V1",
            "owner":"github_control_plane","snapshot_id":manifest["snapshot_id"],
            "source_manifest_blob_sha":self.git("hash-object",str(self.root/canonical.MANIFEST)),
            "source_required_count":len(manifest["prepared_required_items"]),
            "work_count":len(rows),"status":"work_required" if rows else "scope_exhausted",
            "ordered_items":rows})

    def original_plan(self, at, *, ready=True):
        self.git("reset","--hard",self.pin)
        self.manifest["prepared_at_utc"]=(at-timedelta(hours=1)).isoformat()
        self.manifest["prepared_for_date"]=(at-timedelta(hours=1)).date().isoformat()
        self.put(canonical.MANIFEST,self.manifest)
        self.projection(self.manifest,self.manifest["items"])
        self.git("add","--",str(canonical.MANIFEST),str(batch.PROJECTION))
        self.pin=self.commit_at("original manifest and projection",at)
        if ready:
            self.put(batch.READY,{"schema":"DOSSIER-V3-RESUME-READY-V1",
                "owner":"github_control_plane","mode":"explicit_owner_test_only","status":"ready",
                "pin":self.pin,"snapshot":self.snap,"source_manifest_blob_sha":self.git(
                    "rev-parse",self.pin+":"+str(canonical.MANIFEST)),
                "generated_at_utc":(at+timedelta(minutes=1)).isoformat(),
                "eligible_count":len(self.manifest["items"]),
                "assignment_count":len(self.manifest["items"]),"ordered_items":self.manifest["items"]})
            self.git("add","--",str(batch.READY))
            self.commit_at("data(v3): publish GitHub-validated RESUME assignment",at+timedelta(minutes=2))
        self.path=batch.BATCH_DIR+"/"+self.snap+"/"+self.pin+"--"+batch.digest(self.raw)+".jsonl"

    def new_scope(self, at, rows):
        new={**self.manifest,"snapshot_id":"b"*64,"prepared_at_utc":at.isoformat(),
             "prepared_for_date":at.date().isoformat(),"items":rows,"prepared_required_items":rows}
        self.put(canonical.MANIFEST,new)
        self.projection(new,rows)
        # Activate only the new source policy in the disposable Git fixture.
        self.put(Path("config/dossier_v3_canonical_contract.json"),{"source_authority":{
            "review_category_evidence":{"source_field":"IStoreBrowseService.GetItems.reviews.summary_filtered.review_score"}}})
        self.git("add",".")
        self.commit_at("new daily snapshot and category policy",at)
        return new

    def publish_original(self, at):
        parent=self.git("rev-parse","HEAD")
        p=self.root/self.path;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(self.raw)
        self.git("add","--",self.path)
        self.origin=self.commit_at("owner batch",at,bot=False)
        self.when=at
        self.git("config","user.name","github-actions[bot]")
        self.git("config","user.email",canonical.WRITER_EMAIL)
        with patch.object(batch,"authorized",return_value=True), \
             patch.object(batch,"event_path",return_value=(self.path,self.origin,parent,self.when)), \
             patch.object(batch,"issue_ids",return_value=(set(),set())):
            return batch.stage(self.root)

    def test_original_ready_survives_projection_removal_and_canonical_writer(self):
        # Both transport and old semantic TTL have elapsed by publication.
        now=datetime.now(timezone.utc).replace(microsecond=0)
        start=now-timedelta(days=40)
        self.original_plan(start)
        newer=self.new_scope(start+timedelta(days=1),[self.manifest["items"][0]])
        current=Path(canonical.candidate_path("1",newer["snapshot_id"]))
        self.put(current,table("1"))
        self.git("add","--",str(current))
        self.commit_at("newer current exact candidate",start+timedelta(days=1,minutes=1))
        with patch.object(canonical,"require",return_value={}):
            canonical.ingest_one(self.root,current,now=start+timedelta(days=1,minutes=2))
        self.git("add","--",str(canonical.STORE),str(canonical.RECEIPTS))
        self.commit_at("data(v3): accept exact committed one-table candidates",start+timedelta(days=1,minutes=3))
        new_receipt=self.root/canonical.RECEIPTS/current.name
        new_store=self.root/canonical.STORE/current.name
        saved=(new_receipt.read_bytes(),new_store.read_bytes())
        self.projection(newer,[])
        self.git("add","--",str(batch.PROJECTION))
        self.commit_at("current work now exhausted",start+timedelta(days=1,minutes=4))
        plan=self.publish_original(now-timedelta(minutes=1))
        self.assertEqual([x["state"] for x in plan["rows"]],["staged","rejected_validation","staged"])
        with patch.object(canonical,"require",return_value={}):
            result=canonical.ingest_pending(self.root)
        self.assertEqual(len(result["accepted"]),2)
        self.assertFalse(result["rejected"])
        self.git("add","--",str(canonical.STORE),str(canonical.RECEIPTS))
        self.git("commit","-m","data(v3): accept exact committed one-table candidates")
        archive=canonical.STORE / ("App_1--"+self.snap+".json")
        other=canonical.STORE / ("App_3--"+self.snap+".json")
        with patch.object(canonical,"require",return_value={}):
            historical=canonical.inspect_accepted(canonical._record_from_path(self.root,archive),
                repo_root=self.root,stage="reader")
            accepted=canonical.inspect_accepted(canonical._record_from_path(self.root,other),
                repo_root=self.root,stage="deep")
            self.assertEqual(historical["receipt"]["original_issuance"]["kind"],"ready_batch")
            self.assertEqual(accepted["receipt"]["original_issuance"]["kind"],"ready_batch")
            # Real Git regression for the Dec15 repeated-proof hotspot. Two
            # distinct original candidate commits share one immutable batch.
            def args(record):
                receipt=record["receipt"]
                return dict(candidate_commit=receipt["candidate_origin_commit"],
                    candidate_path=Path(receipt["candidate_path"]),
                    table=record["doc"]["source_table"], snapshot=receipt["snapshot_id"],
                    source_commit=receipt["source_commit"])
            first, second=args(historical),args(accepted)
            with patch.object(canonical,"_replay_original_issuance",wraps=canonical._replay_original_issuance) as replay, \
                 patch.object(batch,"original_ready_issuance",wraps=batch.original_ready_issuance) as ready, \
                 patch.object(batch,"checked_rows",wraps=batch.checked_rows) as rows:
                with canonical._read_only_git_scope():
                    proof=canonical.original_issuance(self.root,**first)
                    self.assertEqual(proof,historical["receipt"]["original_issuance"])
                    proof["pin"]="mutated caller copy"
                    self.assertEqual(canonical.original_issuance(self.root,**first),
                                     historical["receipt"]["original_issuance"])
                    self.assertEqual(canonical.original_issuance(self.root,**second),
                                     accepted["receipt"]["original_issuance"])
                    self.assertEqual(canonical.original_issuance(self.root,**second),
                                     accepted["receipt"]["original_issuance"])
                    self.assertEqual((replay.call_count,ready.call_count,rows.call_count),(2,1,1))
                    # Same candidate commits but different exact table bytes
                    # must not inherit the cached positive proof.
                    bad={**second,"table":{**second["table"],"positives":"changed evidence"}}
                    self.assertIsNone(canonical.original_issuance(self.root,**bad))
                    self.assertIsNone(canonical.original_issuance(self.root,**bad))
                    self.assertEqual((replay.call_count,ready.call_count,rows.call_count),(4,1,1))
                with canonical._read_only_git_scope():
                    self.assertEqual(canonical.original_issuance(self.root,**second),
                                     accepted["receipt"]["original_issuance"])
                self.assertEqual((replay.call_count,ready.call_count,rows.call_count),(5,2,2))
            self.assertEqual(historical["receipt"]["superseded_by"]["receipt_path"],
                             (canonical.RECEIPTS/current.name).as_posix())
            self.assertTrue(canonical.is_superseded_history(self.root,archive))
            self.assertFalse(canonical.is_superseded_history(self.root,other))
            with self.assertRaisesRegex(ValueError,"superseded archival"):
                canonical.inspect_accepted(canonical._record_from_path(self.root,archive),
                    repo_root=self.root,stage="deep")
        self.assertEqual((new_receipt.read_bytes(),new_store.read_bytes()),saved)
        final=batch.finalize(self.root,plan,result)
        self.assertEqual([x["state"] for x in final["rows"]],["accepted","rejected_validation","accepted"])

    def test_unissued_removed_row_is_not_replayed(self):
        now=datetime.now(timezone.utc).replace(microsecond=0)
        self.original_plan(now-timedelta(hours=2),ready=False)
        # The batch is created only AFTER the projection withdrew App 1.
        self.projection(self.manifest,[self.manifest["items"][2]])
        self.git("add","--",str(batch.PROJECTION))
        self.commit_at("withdraw unissued work",now-timedelta(hours=1))
        plan=self.publish_original(now-timedelta(minutes=1))
        self.assertEqual([x["state"] for x in plan["rows"]],["excluded_current_scope","rejected_validation","staged"])

    def test_original_committed_candidate_and_owner_issue_survive_late_writer(self):
        now=datetime.now(timezone.utc).replace(microsecond=0)
        start=now-timedelta(days=40)
        self.original_plan(start,ready=False)
        direct=Path(canonical.candidate_path("1",self.snap))
        self.put(direct,table("1"))
        self.git("add","--",str(direct))
        self.commit_at("owner direct exact original",start+timedelta(minutes=3),bot=False)
        issued=start+timedelta(minutes=5)
        self.new_scope(start+timedelta(days=1),[])
        issue=Path(canonical.candidate_path("3",self.snap))
        self.put(issue,table("3"))
        self.git("add","--",str(issue))
        self.commit_at("data(v3): queue independent App 3\n\nDossier-V3-issue: 42 "+issued.isoformat(),
                       now-timedelta(minutes=2))
        unissued=Path(canonical.candidate_path("2",self.snap))
        self.put(unissued,table("2"))
        self.git("add","--",str(unissued))
        self.commit_at("data(v3): queue independent App 2\n\nDossier-V3-issue: 43 "+
                       (start+timedelta(days=2)).isoformat(),now-timedelta(minutes=1))
        with patch.object(canonical,"require",return_value={}):
            result=canonical.ingest_pending(self.root)
        self.assertEqual({x["appid"] for x in result["accepted"]},{"1","3"})
        self.assertEqual(len(result["rejected"]),1)
        self.assertIn("no durable original issued work",result["rejected"][0]["reason"])
        self.assertTrue((self.root/unissued).exists())
        self.git("add","--",str(canonical.STORE),str(canonical.RECEIPTS))
        self.git("commit","-m","data(v3): accept exact committed one-table candidates")
        with patch.object(canonical,"require",return_value={}):
            for path,kind in ((direct,"committed_original_candidate"),(issue,"owner_issue")):
                rec=canonical.inspect_accepted(canonical._record_from_path(self.root,canonical.STORE/path.name),
                    repo_root=self.root,stage="reader")
                self.assertEqual(rec["receipt"]["original_issuance"]["kind"],kind)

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



def run_history_scaling(out, *, production_scale=False):
    """One-off Dec15 proof/census diagnostic, not another recurring unit suite.

    Actual canonical writer and committed Ready/JSONL evidence in a disposable
    full-history Git repository. Small mode uses eight unrelated accepted
    games per unit and two relevant games. Production-sized mode targets
    1520 unrelated accepted games per unit (38 valid batches of 40), matching
    the incident archive magnitude of 1513, with 40 fixed relevant games.
    The eight-minute rehearsal job is unchanged. Stop generation early if its
    300-second resource budget is reached, measure the exact last boundary
    and explicitly report incomplete targets, never extrapolate a 10x pass.
    The current measurement worktree is detached from the growing archive.
    This measures actual Dossier proof/census/category paths, not full-site
    capacity. Only the existing fixture's owner/event gates are mocked;
    every writer, provenance and category algorithm remains real.
    """
    import hashlib
    import resource
    import time
    from collections import Counter
    import dossier_review_category as category
    import site_v3_statistics as statistics

    fixture = GitFixture("test_transport_recovery_does_not_duplicate_commits")
    fixture.setUp()
    try:
        base = datetime.now(timezone.utc).replace(microsecond=0) - timedelta(hours=2)
        fixed_ids = tuple(str(i) for i in range(1, 41)) if production_scale else ("1", "3")
        fixed_rows = [{"appid": aid, "title": "Game " + aid} for aid in fixed_ids]
        scope_count = len(fixed_ids)
        batch_size = 40 if production_scale else 8
        batches_per_unit = 38 if production_scale else 1
        targets = {batches_per_unit * multiplier: multiplier for multiplier in (1, 2, 5, 10)}
        start_generation = time.monotonic()
        generation_deadline = start_generation + 300
        completed_targets = []
        last_batch_seconds = 0.0
        stop_reason = "completed"
        if production_scale:
            fixture.manifest["items"] = fixed_rows
            fixture.manifest["prepared_required_items"] = fixed_rows
            fixture.raw = ("\n".join(line(aid) for aid in fixed_ids) + "\n").encode()
        fixture.original_plan(base)
        template = dict(fixture.manifest)
        fixed_snapshot = fixture.snap

        def accept_batch(publish, appids):
            stage_clock = publish + timedelta(seconds=1)
            with patch.dict(os.environ, {"GIT_AUTHOR_DATE": stage_clock.isoformat(),
                                          "GIT_COMMITTER_DATE": stage_clock.isoformat()}):
                plan = fixture.publish_original(publish)
            assert [r["assigned_appid"] for r in plan["rows"] if r["state"] == "staged"] == list(appids), plan
            with patch.object(canonical, "require", return_value={}):
                for aid in appids:
                    canonical.ingest_one(fixture.root, Path(canonical.candidate_path(aid, fixture.snap)),
                                         now=publish + timedelta(seconds=2))
            fixture.git("add", "--", str(canonical.STORE), str(canonical.RECEIPTS))
            fixture.commit_at("data(v3): accept exact committed one-table candidates",
                              publish + timedelta(seconds=3))

        accept_batch(base + timedelta(minutes=3), fixed_ids)
        fixed_paths = [canonical.STORE / Path(canonical.candidate_path(aid, fixed_snapshot)).name
                       for aid in fixed_ids]
        monitor = base + timedelta(minutes=5)
        measure_clock = base + timedelta(minutes=90 if production_scale else 60)
        current_stamp = measure_clock - timedelta(minutes=1)
        current_snapshot = hashlib.sha256(b"synthetic-fixed-current-scope").hexdigest()
        current_manifest = {**template, "snapshot_id": current_snapshot, "items": fixed_rows,
                            "prepared_required_items": fixed_rows, "eligible_scope_count": scope_count,
                            "prepared_at_utc": current_stamp.isoformat(),
                            "prepared_for_date": current_stamp.date().isoformat()}
        baseline_digest = None
        results = []
        out.mkdir(parents=True, exist_ok=True)

        def observation(aid, stamp):
            return {"appid": aid, "source": category.SOURCE, "review_score": 5,
                    "review_count": 100, "observed_at_utc": stamp.isoformat()}

        def write_at(root, path, doc):
            target = root / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(json.dumps(doc, ensure_ascii=False) + "\n", encoding="utf-8")

        def measure(fn):
            git_count = Counter()
            json_count = Counter()
            original_popen = subprocess.Popen.__init__
            original_loads = json.loads
            def count_popen(self, *args, **kwargs):
                cmd = args[0] if args else kwargs.get("args")
                if isinstance(cmd, (list, tuple)) and cmd and str(cmd[0]) == "git":
                    git_count["processes"] += 1
                return original_popen(self, *args, **kwargs)
            def count_loads(value, *args, **kwargs):
                json_count["calls"] += 1
                if isinstance(value, bytes):
                    json_count["bytes"] += len(value)
                elif isinstance(value, str):
                    json_count["characters"] += len(value)
                return original_loads(value, *args, **kwargs)
            with patch.object(subprocess.Popen, "__init__", count_popen), \
                 patch.object(json, "loads", count_loads), \
                 patch.object(canonical, "_replay_original_issuance", wraps=canonical._replay_original_issuance) as replay, \
                 patch.object(batch, "original_ready_issuance", wraps=batch.original_ready_issuance) as ready:
                started = time.perf_counter()
                value = fn()
                elapsed = time.perf_counter() - started
                return value, {"seconds": round(elapsed, 6), "git_processes": git_count["processes"],
                               "json_loads": json_count["calls"], "json_bytes": json_count["bytes"],
                               "json_characters": json_count["characters"],
                               "issuance_replays": replay.call_count, "ready_replays": ready.call_count,
                               "rss_highwater_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}

        for unit in range(1, max(targets) + 1):
            batch_start = time.monotonic()
            stamp = (base + timedelta(minutes=6, seconds=8 * unit) if production_scale
                     else base + timedelta(minutes=6 + 3 * unit))
            appids = [str(100000 + (unit - 1) * batch_size + n)
                      for n in range(1, batch_size + 1)]
            rows = [{"appid": aid, "title": "Game " + aid} for aid in appids]
            fixture.snap = hashlib.sha256(f"synthetic-archive-{unit}".encode()).hexdigest()
            fixture.manifest = {**template, "snapshot_id": fixture.snap, "items": rows,
                                "prepared_required_items": rows, "eligible_scope_count": len(rows),
                                "prepared_at_utc": stamp.isoformat(),
                                "prepared_for_date": stamp.date().isoformat()}
            fixture.put(canonical.MANIFEST, fixture.manifest)
            fixture.projection(fixture.manifest, rows)
            # Unique real-format observations across each historical source;
            # fixed games share a consistent first monitoring observation.
            fixture.put(category.INDEX, {"source_updated_at_utc": stamp.isoformat(),
                "item_count": len(rows) + scope_count, category.FIELD: {
                    **{aid: observation(aid, stamp) for aid in appids},
                    **{aid: observation(aid, monitor) for aid in fixed_ids}}})
            fixture.git("add", "--", str(canonical.MANIFEST), str(batch.PROJECTION), str(category.INDEX))
            fixture.pin = fixture.commit_at("synthetic archive manifest and native observations", stamp)
            fixture.put(batch.READY, {"schema": "DOSSIER-V3-RESUME-READY-V1", "owner": "github_control_plane",
                "mode": "explicit_owner_test_only", "status": "ready", "pin": fixture.pin,
                "snapshot": fixture.snap, "source_manifest_blob_sha": fixture.git(
                    "rev-parse", fixture.pin + ":" + str(canonical.MANIFEST)),
                "generated_at_utc": (stamp + timedelta(seconds=1)).isoformat(),
                "eligible_count": len(rows), "assignment_count": len(rows), "ordered_items": rows})
            fixture.git("add", "--", str(batch.READY))
            fixture.commit_at("data(v3): publish GitHub-validated RESUME assignment", stamp + timedelta(seconds=2))
            fixture.raw = ("\n".join(line(aid) for aid in appids) + "\n").encode()
            fixture.path = batch.BATCH_DIR + "/" + fixture.snap + "/" + fixture.pin + "--" + batch.digest(fixture.raw) + ".jsonl"
            accept_batch(stamp + timedelta(seconds=3), appids)

            last_batch_seconds = time.monotonic() - batch_start
            stop = (production_scale and unit < max(targets) and
                    time.monotonic() + max(5, 2 * last_batch_seconds) >= generation_deadline)
            if stop:
                stop_reason = "generation_resource_budget"
            if unit not in targets and not stop:
                continue
            if unit in targets:
                completed_targets.append(targets[unit])
            archive_head = fixture.git("rev-parse", "HEAD")
            for native in (False, True):
                with tempfile.TemporaryDirectory(prefix="v3-history-measure-") as directory:
                    work = Path(directory) / "work"
                    fixture.git("worktree", "add", "--detach", str(work), archive_head)
                    try:
                        write_at(work, canonical.MANIFEST, current_manifest)
                        manifest_blob = batch.git_text(work, "hash-object", str(work / canonical.MANIFEST))
                        write_at(work, batch.PROJECTION, {"schema": "DOSSIER-V3-MANUAL-WORK-V1",
                            "owner": "github_control_plane", "snapshot_id": current_snapshot,
                            "source_manifest_blob_sha": manifest_blob, "source_required_count": scope_count,
                            "counts": {"historical_ordinary_reuse": scope_count}, "work_count": 0,
                            "status": "scope_exhausted", "ordered_items": []})
                        index = {"source_updated_at_utc": current_stamp.isoformat(), "item_count": scope_count}
                        if native:
                            index[category.FIELD] = {aid: observation(aid, current_stamp) for aid in fixed_ids}
                        write_at(work, category.INDEX, index)
                        batch.git(work, "add", "--", str(canonical.MANIFEST), str(batch.PROJECTION), str(category.INDEX))
                        with patch.dict(os.environ, {"GIT_AUTHOR_DATE": current_stamp.isoformat(),
                                                      "GIT_COMMITTER_DATE": current_stamp.isoformat()}):
                            batch.git(work, "commit", "-qm", "synthetic fixed current scope")
                        head = batch.git_text(work, "rev-parse", "HEAD")
                        def fixed_proofs():
                            with canonical._read_only_git_scope():
                                proofs = [canonical.inspect_accepted(canonical._record_from_path(work, path),
                                    repo_root=work, now=measure_clock, stage="reader")
                                    for path in fixed_paths]
                                repeat = [canonical.inspect_accepted(canonical._record_from_path(work, path),
                                    repo_root=work, now=measure_clock, stage="reader")
                                    for path in fixed_paths]
                                assert proofs == repeat
                                return proofs
                        with patch.object(canonical, "require", return_value={}), \
                             patch.object(canonical, "enabled", return_value=True):
                            proofs, proof_metrics = measure(fixed_proofs)
                            census, census_metrics = measure(lambda: statistics.build(
                                work, now=measure_clock, reuse_archived_writer_receipts=True))
                        digest = canonical.table_sha256(proofs)
                        if baseline_digest is None:
                            baseline_digest = digest
                        assert digest == baseline_digest, "unrelated archive changed fixed accepted proofs"
                        assert proof_metrics["issuance_replays"] == scope_count and proof_metrics["ready_replays"] == 1, proof_metrics
                        assert census["dossier_v3_current_total"] == scope_count
                        assert census["dossier_v3_current_accepted_count"] == 0
                        assert census["dossier_v3_other_snapshots_accepted_count"] == scope_count + batch_size * unit
                        assert census["dossier_v3_queue_progress"]["ready"] == scope_count
                        def categories():
                            history = category.CategoryHistory(work, measure_clock)
                            return [history.evidence(aid, category.utc(proof["doc"]["generated_at_utc"]),
                                    receipt=proof["receipt"]) for aid, proof in zip(fixed_ids, proofs)]
                        evidence, category_metrics = measure(categories)
                        if native:
                            assert all(e and not e["changed"] and
                                       e["baseline"]["kind"] == "first_monitoring_observation" for e in evidence), evidence
                        else:
                            assert evidence == [None] * scope_count, evidence
                        result = {"archive_multiplier": unit / batches_per_unit,
                            "target_reached": targets.get(unit), "production_sized_fixture": production_scale,
                            "unrelated_accepted": batch_size * unit,
                            "fixed_relevant_accepted": scope_count, "current_scope": scope_count, "native_current": native,
                            "first_parent_depth": int(batch.git_text(work, "rev-list", "--first-parent", "--count", head)),
                            "proof_digest": digest, "fixed_proofs": proof_metrics,
                            "full_archive_census": census_metrics, "category_history": category_metrics,
                            "category_known_count": sum(e is not None for e in evidence),
                            "historical_accepted": census["dossier_v3_other_snapshots_accepted_count"]}
                        print("VISUAL_HISTORY_SCALING_RESULT", json.dumps(result, sort_keys=True), flush=True)
                        results.append(result)
                        (out / "scaling.json").write_text(json.dumps(results, indent=2, sort_keys=True), encoding="utf-8")
                    finally:
                        fixture.git("worktree", "remove", "--force", str(work))
            if stop:
                break
        assert results and len(results) % 2 == 0
        if not production_scale:
            assert len(results) == 8 and completed_targets == [1, 2, 5, 10]
        boundary = {"production_sized_fixture": production_scale,
                    "archive_unit_records": batch_size * batches_per_unit,
                    "target_multipliers": [1, 2, 5, 10],
                    "completed_targets": completed_targets,
                    "measured_unrelated_records": results[-1]["unrelated_accepted"],
                    "measured_multiplier": results[-1]["archive_multiplier"],
                    "fixed_relevant_accepted": scope_count,
                    "stop_reason": stop_reason,
                    "generation_and_measurement_seconds": round(time.monotonic()-start_generation, 3),
                    "all_targets_completed": completed_targets == [1, 2, 5, 10]}
        (out / "scaling-boundary.json").write_text(json.dumps(boundary, indent=2, sort_keys=True), encoding="utf-8")
        print("VISUAL_HISTORY_SCALING_BOUNDARY", json.dumps(boundary, sort_keys=True), flush=True)
    finally:
        fixture.doCleanups()


if __name__=="__main__":
    unittest.main()

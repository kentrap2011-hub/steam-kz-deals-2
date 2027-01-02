#!/usr/bin/env python3
"""Narrow regression for accepted V3 counts and current snapshot isolation."""
import hashlib
import json
import subprocess
import os
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

import site_v3_statistics as stats


CURRENT = "a" * 64
OLD = "b" * 64
DATE = "2026-12-01T12:50:00+00:00"


def manifest():
    items = [{"appid": str(n), "title": f"Game {n}"} for n in range(1, 6)]
    return {
        "snapshot_id": CURRENT,
        "eligible_scope_count": 5,
        "items": items,
        "prepared_required_items": items,
    }


def save(root, appid, snapshot, when=DATE):
    name = f"App_{appid}--{snapshot}.json"
    doc = {"appid": appid, "generated_at_utc": when, "title": f"Game {appid}",
           "expires_at_utc": (datetime.fromisoformat(when) + timedelta(days=20)).isoformat()}
    for path in (stats.v3.STORE, stats.v3.RECEIPTS):
        dest = root / path / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps(doc), encoding="utf-8")


class V3CurrentStatsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.enabled = patch.object(stats.v3, "enabled", return_value=True)
        self.manifest = patch.object(stats.v3, "_current_manifest", return_value=(manifest(), "hash"))
        self.verified = patch.object(
            stats.v3, "inspect_accepted",
            side_effect=lambda record, **kwargs: {
                "receipt": {"generated_at_utc": record["doc"]["generated_at_utc"]}
            },
        )
        for p in (self.enabled, self.manifest, self.verified):
            p.start()
            self.addCleanup(p.stop)

    def test_only_exact_current_snapshot_counts_as_current(self):
        save(self.root, "1", CURRENT)
        save(self.root, "2", CURRENT)
        save(self.root, "3", OLD)
        result = stats.build(self.root, now=datetime(2026, 12, 1, 13, tzinfo=timezone.utc))
        self.assertEqual(result["dossier_v3_current_snapshot_id"], CURRENT)
        self.assertEqual(result["dossier_v3_current_total"], 5)
        self.assertEqual(result["dossier_v3_current_accepted_count"], 2)
        self.assertEqual(result["dossier_v3_current_pending_count"], 3)
        self.assertEqual(result["dossier_v3_other_snapshots_accepted_count"], 1)
        self.assertEqual(result["dossier_v3_all_snapshots_accepted_count"], 3)
        self.assertEqual(result["dossier_v3_last_current_accept_at_utc"], DATE)
        self.assertEqual(result["dossier_v3_today_accepted_count"], 3)
        self.assertEqual(result["dossier_v3_current_snapshot_today_accepted_count"], 2)

    def test_rollover_duplicate_and_utc_boundary(self):
        save(self.root, "1", OLD, "2026-12-01T00:00:00+00:00")
        save(self.root, "1", CURRENT, "2026-12-01T02:00:00+00:00")
        save(self.root, "2", OLD, "2026-11-30T23:59:59+00:00")
        save(self.root, "3", OLD, "2026-12-01T00:01:00+00:00")
        save(self.root, "9", OLD, "2026-12-01T12:00:00+00:00")
        # A submitted candidate is not an accepted canonical pair.
        slot = self.root / stats.v3.INBOX / f"App_4--{CURRENT}.json"
        slot.parent.mkdir(parents=True)
        slot.write_text("{}")
        result = stats.build(self.root, now=datetime(2026, 12, 1, 13, tzinfo=timezone.utc))
        self.assertEqual(result["dossier_v3_today_accepted_count"], 3)
        self.assertEqual(result["dossier_v3_current_snapshot_today_accepted_count"], 1)
        self.assertEqual(result["dossier_v3_current_accepted_count"], 1)
        self.assertEqual(result["dossier_v3_other_snapshots_accepted_count"], 4)
        rolled = stats.build(self.root, now=datetime(2026, 12, 2, 0, tzinfo=timezone.utc))
        self.assertEqual(rolled["dossier_v3_today_accepted_count"], 0)

    def write_queue(self, counts, rows, **extra):
        raw = json.dumps(manifest()).encode()
        work = self.root / stats.v3.MANIFEST
        work.parent.mkdir(parents=True, exist_ok=True)
        work.write_bytes(raw)
        blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        queue = {"schema": "DOSSIER-V3-MANUAL-WORK-V1", "owner": "github_control_plane",
                 "snapshot_id": CURRENT, "source_manifest_blob_sha": blob,
                 "source_required_count": 5, "counts": counts, "ordered_items": rows,
                 "status": "work_required" if rows else "scope_exhausted",
                 "work_count": len(rows), **extra}
        (self.root / stats.MANUAL_WORK).write_text(json.dumps(queue))

    def test_same_day_prior_reuse_moves_bucket_not_ready_total(self):
        save(self.root, "1", CURRENT)
        save(self.root, "1", OLD)
        save(self.root, "2", OLD)
        save(self.root, "3", OLD, "2026-11-30T23:59:59+00:00")
        save(self.root, "9", OLD)
        save(self.root, "4", OLD)  # category change: research accepted today, but not ready now
        self.write_queue({"accepted_current_snapshot":1,"fresh_v3":2,
                          "refresh_required":1,"missing_dossier":1},
                         [{"appid":"4","reason":"refresh_required"},
                          {"appid":"5","reason":"missing_dossier"}],
                         review_category_pending_appids=["4"],
                         review_category_evidence={"4":{"changed":True}})
        result = stats.build(self.root, now=datetime(2026, 12, 1, 13, tzinfo=timezone.utc))
        self.assertEqual(result["dossier_v3_today_accepted_count"], 4)
        self.assertEqual(result["dossier_v3_current_snapshot_today_accepted_count"], 1)
        p = result["dossier_v3_queue_progress"]
        self.assertEqual((p["today"],p["same_day_reuse"],p["fresh"],p["ready"],p["remaining"]),
                         (2,1,1,3,2))
        self.assertEqual(p["today"]+p["fresh"]+p["remaining"],p["total"])

    def test_stale_reuse_census_is_not_a_valid_partition(self):
        save(self.root, "1", OLD)
        self.write_queue({"fresh_v3":2,"missing_dossier":3},
                         [{"appid":str(n),"reason":"missing_dossier"} for n in (3,4,5)])
        result = stats.build(self.root, now=datetime(2026, 12, 1, 13, tzinfo=timezone.utc))
        self.assertEqual(result["dossier_v3_today_accepted_count"], 1)
        self.assertEqual(result["dossier_v3_queue_progress"], {"state":"unavailable"})

    def test_expiry_after_queue_clock_reconciles_only_exact_census(self):
        save(self.root, "1", OLD, "2026-11-11T12:00:00+00:00")
        save(self.root, "2", OLD)
        self.write_queue({"fresh_v3":2,"missing_dossier":3},
                         [{"appid":str(n),"reason":"missing_dossier"} for n in (3,4,5)])
        now = datetime(2026, 12, 1, 13, tzinfo=timezone.utc)
        projection_at = datetime(2026, 12, 1, 11, tzinfo=timezone.utc)
        # Second receipt must already exist at the projection clock.
        save(self.root, "2", OLD, "2026-12-01T10:00:00+00:00")
        self.assertEqual(stats.build(self.root, now=now)["dossier_v3_queue_progress"],
                         {"state":"unavailable"})
        with patch.object(stats, "_committed_projection_clock", return_value=projection_at):
            p = stats.build(self.root, now=now)["dossier_v3_queue_progress"]
            self.assertEqual((p["state"],p["today"],p["fresh"],p["ready"],p["remaining"]),
                             ("available",1,1,2,3))
            self.assertEqual(stats.build(self.root, now=now)["dossier_v3_queue_progress"], p)
            p = stats.build(self.root, now=now+timedelta(days=1))["dossier_v3_queue_progress"]
            self.assertEqual((p["today"],p["fresh"],p["ready"],p["remaining"]), (0,2,2,3))
            # Later acceptance cannot be retrospectively placed in this census.
            save(self.root, "2", OLD, "2026-12-01T12:00:00+00:00")
            self.assertEqual(stats.build(self.root, now=now)["dossier_v3_queue_progress"],
                             {"state":"unavailable"})
            # A count contradiction must still fail with a trusted clock.
            self.write_queue({"fresh_v3":3,"missing_dossier":2},
                             [{"appid":str(n),"reason":"missing_dossier"} for n in (4,5)])
            self.assertEqual(stats.build(self.root, now=now)["dossier_v3_queue_progress"],
                             {"state":"unavailable"})

    def test_missing_receipt_fails_closed(self):
        save(self.root, "1", CURRENT)
        (self.root / stats.v3.RECEIPTS / f"App_1--{CURRENT}.json").unlink()
        with self.assertRaisesRegex(ValueError, "inventory"):
            stats.build(self.root)

    def test_unissued_current_appid_fails_closed(self):
        save(self.root, "9", CURRENT)
        with self.assertRaisesRegex(ValueError, "unissued"):
            stats.build(self.root)

    def test_rejected_git_provenance_never_counts(self):
        save(self.root, "1", CURRENT)
        with patch.object(stats.v3, "inspect_accepted", side_effect=ValueError("bad provenance")):
            with self.assertRaisesRegex(ValueError, "provenance"):
                stats.build(self.root)

    def test_disabled_does_not_invent_zero_results(self):
        with patch.object(stats.v3, "enabled", return_value=False):
            self.assertEqual(stats.build(self.root), {"dossier_v3_observability": "disabled"})


class ManualProgressTests(unittest.TestCase):
    def projection(self, counts):
        rows = [{"appid": str(n), "reason": reason}
                for reason in ("refresh_required", "missing_dossier")
                for n in range(sum(counts.get(k, 0) for k in ("refresh_required", "missing_dossier")
                                   if k < reason),
                               sum(counts.get(k, 0) for k in ("refresh_required", "missing_dossier")
                                   if k <= reason))]
        return {"schema": "DOSSIER-V3-MANUAL-WORK-V1", "owner": "github_control_plane",
                "snapshot_id": CURRENT, "source_manifest_blob_sha": "blob",
                "source_required_count": sum(counts.values()), "counts": counts,
                "status": "work_required" if rows else "scope_exhausted",
                "work_count": len(rows), "ordered_items": rows}

    def summarize(self, queue, accepted=0, today=0):
        return stats.manual_progress(queue, snapshot=CURRENT, manifest_blob="blob",
                                     required_count=queue["source_required_count"],
                                     accepted_count=accepted, accepted_today=today)

    def test_owner_example(self):
        q = self.projection({"accepted_current_snapshot": 12, "fresh_v3": 260,
                             "refresh_required": 155, "missing_dossier": 214})
        self.assertEqual(self.summarize(q, 12, 12), {
            "state": "available", "total": 641, "today": 12, "fresh": 260,
            "refresh": 155, "missing": 214, "unconfirmed": 0,
            "ready": 272, "remaining": 369})

    def test_pending_and_legacy_and_previous_day(self):
        q = self.projection({"accepted_current_snapshot": 3, "fresh_legacy": 2,
                             "fresh_v3": 4, "already_submitted": 1, "blocked_receipt": 2})
        self.assertEqual(self.summarize(q, 3, 1), {
            "state": "partial", "total": 12, "today": 1, "fresh": 8,
            "refresh": 0, "missing": 0, "unconfirmed": 3,
            "ready": 9, "remaining": 3})

    def test_prior_snapshot_reuse_does_not_inflate_ready(self):
        q = self.projection({"fresh_v3":699, "historical_bundle_reuse":72,
                             "historical_ordinary_reuse":1213,
                             "refresh_required":12,"missing_dossier":1237,
                             "deferred_bundle_only":1671})
        q["bundle_work_selectivity"] = {"contract":"BUNDLE-PRIVATE-TOP150-WORK-V1",
                                         "deferred_pending_count":1671}
        p = stats.manual_progress(q,snapshot=CURRENT,manifest_blob="blob",
                                  required_count=4904,accepted_count=0,accepted_today=0,
                                  same_day_reuse=40)
        self.assertEqual((p["total"],p["today"],p["fresh"],p["ready"],p["remaining"]),
                         (3233,40,659,1984,1249))
        self.assertEqual(p["refresh"]+p["missing"]+p["unconfirmed"],p["remaining"])

    def test_zero_and_unavailable(self):
        q = self.projection({})
        self.assertEqual(self.summarize(q)["total"], 0)
        self.assertEqual(self.summarize(q)["ready"], 0)
        q["source_manifest_blob_sha"] = "stale"
        self.assertEqual(self.summarize(q), {"state": "unavailable"})

    def test_invalid_or_unconfirmed_never_invented(self):
        q = self.projection({"accepted_current_snapshot": 1, "missing_dossier": 1})
        self.assertEqual(self.summarize(q), {"state": "unavailable"})
        q["ordered_items"] = []
        self.assertEqual(self.summarize(q, 1, 1), {"state": "unavailable"})
        q = self.projection({"unknown": 1})
        self.assertEqual(self.summarize(q), {"state": "unavailable"})


class ProjectionClockTests(unittest.TestCase):
    def test_exact_git_binding_and_first_parent_clock(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            env = dict(os.environ, GIT_AUTHOR_DATE="2027-01-01T11:18:15+00:00",
                       GIT_COMMITTER_DATE="2027-01-01T11:18:15+00:00")
            def git(*args):
                return subprocess.check_output(["git","-C",str(root),*args],env=env)
            git("init","-q")
            git("config","user.name","Test")
            git("config","user.email","test@example.invalid")
            for path, raw in ((stats.MANUAL_WORK,b"queue"),(stats.v3.MANIFEST,b"manifest")):
                dest = root/path
                dest.parent.mkdir(parents=True,exist_ok=True)
                dest.write_bytes(raw)
            git("add",".")
            git("commit","-qm","projection")
            env.update(GIT_AUTHOR_DATE="2027-01-01T18:00:00+00:00",
                       GIT_COMMITTER_DATE="2027-01-01T18:00:00+00:00")
            git("commit","--allow-empty","-qm","later status")
            now=datetime.fromisoformat("2027-01-01T18:37:30+00:00")
            clock=datetime.fromisoformat("2027-01-01T11:18:15+00:00")
            self.assertEqual(stats._committed_projection_clock(root,b"queue",b"manifest",now),clock)
            self.assertIsNone(stats._committed_projection_clock(root,b"other",b"manifest",now))
            self.assertIsNone(stats._committed_projection_clock(root,b"queue",b"manifest",clock-timedelta(seconds=1)))
            (root/stats.v3.MANIFEST).write_bytes(b"new snapshot")
            git("add",".")
            git("commit","-qm","changed source")
            self.assertIsNone(stats._committed_projection_clock(root,b"queue",b"new snapshot",now))


class FrozenJan1AcceptanceTests(unittest.TestCase):
    def test_exact_forty_receipts_and_current_queue(self):
        """Real immutable incident, no production or semantic replay."""
        root = Path(__file__).resolve().parents[1]
        commit = "6624b5d7cf7c40dcb87ccca62ab0bb9023e6319c"
        post = "99522f0efb9aa54134395bcda98289139a03563e"
        def git(*args):
            return subprocess.check_output(["git", "-C", str(root), *args])
        if not (root / ".git").exists() and not os.getenv("CI"):
            self.skipTest("local source-only checkout has no frozen Git objects")
        delta = git("diff-tree", "--no-commit-id", "--name-status", "-r", commit).decode().splitlines()
        paths = [line.split("\t", 1)[1] for line in delta if line.startswith("A\t")]
        self.assertEqual(len(delta), len(paths))
        receipts = sorted(p for p in paths if p.startswith(str(stats.v3.RECEIPTS)+"/"))
        stores = sorted(p for p in paths if p.startswith(str(stats.v3.STORE)+"/"))
        self.assertEqual((len(receipts), len(stores)), (40,40))
        self.assertEqual({Path(p).name for p in receipts}, {Path(p).name for p in stores})
        manifest_raw = git("show", f"{post}:{stats.v3.MANIFEST}")
        source = json.loads(manifest_raw)
        queue = json.loads(git("show", f"{post}:{stats.MANUAL_WORK}"))
        blob = hashlib.sha1(b"blob "+str(len(manifest_raw)).encode()+b"\0"+manifest_raw).hexdigest()
        self.assertEqual(queue["source_manifest_blob_sha"],blob)
        issued = {item["appid"]:item["title"] for item in source["prepared_required_items"]}
        now = datetime.fromisoformat("2027-01-01T11:19:00+00:00")
        current_snapshot = source["snapshot_id"]
        accepted = set()
        history = {}
        # The canonical reader verifies actual Git provenance; exact frozen
        # bytes must still be the immutable accepted pair in this checkout.
        with stats.v3._read_only_git_scope():
            for path in receipts:
                receipt = json.loads(git("show", f"{commit}:{path}"))
                store = stats.v3.STORE / Path(path).name
                raw = git("show", f"{commit}:{store}")
                self.assertEqual(raw, (root/store).read_bytes())
                self.assertEqual(git("show", f"{commit}:{path}"), (root/path).read_bytes())
                doc = json.loads(raw)
                verified = stats.v3.inspect_accepted(
                    {"path":str(store),"doc":doc,"content_sha256":hashlib.sha256(raw).hexdigest()},
                    repo_root=root, now=stats._utc(receipt["generated_at_utc"]),
                    stage="reader", expected_appid=receipt["appid"])
                self.assertEqual(verified["receipt"],receipt)
                self.assertEqual(receipt["acceptance_snapshot_id"],current_snapshot)
                self.assertNotEqual(receipt["snapshot_id"],current_snapshot)
                self.assertEqual(issued[receipt["appid"]],receipt["title"])
                accepted_at = stats._utc(receipt["generated_at_utc"])
                self.assertTrue(accepted_at.date()==now.date() and accepted_at<=now)
                accepted.add(receipt["appid"])
                history[receipt["appid"]] = [(accepted_at,stats._utc(doc["expires_at_utc"]),
                                                receipt["title"],receipt["snapshot_id"])]
        self.assertEqual(len(accepted),40)
        self.assertFalse(accepted & {r["appid"] for r in queue["ordered_items"]})
        self.assertFalse(accepted & set(queue.get("review_category_pending_appids",[])))
        # Isolate the exact forty historical reuse records from unrelated
        # census entries, then check the full frozen queue arithmetic.
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(stats._same_day_fresh_reuse(
                Path(folder), {**queue,"counts":{"fresh_v3":40}},
                snapshot=current_snapshot,issued={aid:issued[aid] for aid in accepted},
                history=history,seen_current=set(),now=now),40)
        p = stats.manual_progress(queue,snapshot=current_snapshot,manifest_blob=blob,
                                  required_count=len(issued),accepted_count=0,accepted_today=0,
                                  same_day_reuse=40)
        self.assertEqual((p["total"],p["today"],p["fresh"],p["ready"],p["remaining"]),
                         (3233,40,659,1984,1249))

    def test_full_frozen_status_census_after_expiry(self):
        """Replay the actual 1801-pair status build, not a forty-row subset."""
        root = Path(__file__).resolve().parents[1]
        if not (root / ".git").exists() and not os.getenv("CI"):
            self.skipTest("local source-only checkout has no frozen Git objects")
        commit = "21cdd987c8c7cea62e816c8b6c293ecb8936a200"
        now = datetime.fromisoformat("2027-01-01T18:37:30+00:00")
        with tempfile.TemporaryDirectory() as folder:
            frozen = Path(folder) / "frozen"
            def git(*args):
                return subprocess.check_output(["git","-C",str(root),*args])
            git("worktree","add","--detach",str(frozen),commit)
            try:
                raw = (frozen / stats.v3.MANIFEST).read_bytes()
                queue_raw = (frozen / stats.MANUAL_WORK).read_bytes()
                queue = json.loads(queue_raw)
                self.assertEqual(queue["counts"]["fresh_v3"], 699)
                self.assertEqual(git("rev-parse",f"{commit}:{stats.v3.STORE}").decode().strip(),
                                 "44605dced173a92084dbaec23d0271f7fde4397d")
                self.assertEqual(git("rev-parse",f"{commit}:{stats.v3.RECEIPTS}").decode().strip(),
                                 "9b8c82cab58f9084c8c72a6e9ee632373740bb43")
                self.assertEqual(stats._committed_projection_clock(frozen,queue_raw,raw,now),
                                 datetime.fromisoformat("2027-01-01T11:18:15+00:00"))
                self.assertIsNone(stats._committed_projection_clock(frozen,queue_raw+b" ",raw,now))
                calls = []
                real = stats._same_day_fresh_reuse
                def observe(*args, **kwargs):
                    result = real(*args, **kwargs)
                    calls.append((args,kwargs,result))
                    return result
                with patch.object(stats,"_same_day_fresh_reuse",side_effect=observe):
                    result = stats.build(frozen,now=now,reuse_archived_writer_receipts=True)
                self.assertEqual(result["dossier_v3_all_snapshots_accepted_count"],1801)
                self.assertEqual(result["dossier_v3_today_accepted_count"],40)
                self.assertEqual(result["dossier_v3_current_snapshot_today_accepted_count"],0)
                self.assertEqual([x[2] for x in calls],[None,40])
                p = result["dossier_v3_queue_progress"]
                self.assertEqual((p["state"],p["total"],p["today"],p["fresh"],p["ready"],p["remaining"]),
                                 ("available",3233,40,659,1984,1249))
                args, kwargs, _ = calls[-1]
                replay = dict(kwargs)
                self.assertEqual(real(*args,**replay),40)
                replay["now"] = datetime(2027,1,2,0,tzinfo=timezone.utc)
                self.assertEqual(real(*args,**replay),0)
                print("FULL_FROZEN_DOSSIER_CENSUS_OK", result["dossier_v3_all_snapshots_accepted_count"],
                      "scope",p["total"],"today",p["today"],"fresh",p["fresh"],
                      "ready",p["ready"],"remaining",p["remaining"])
            finally:
                git("worktree","remove","--force",str(frozen))

    def test_existing_status_wakeup_chain(self):
        root = Path(__file__).resolve().parents[1] / ".github/workflows"
        status = (root/"build-site-current-status.yml").read_text()
        for filename in ("ingest-dossier-v3-issue-queue.yml","ingest-dossier-v3-batch.yml"):
            writer=(root/filename).read_text()
            name=writer.splitlines()[0].removeprefix("name: ")
            self.assertIn(f'      - "{name}"',status)
            self.assertLess(writer.index("Canonical GitHub V3 acceptance"),
                            writer.index("Refresh current V3 manual work view"))
        self.assertIn("github.event.workflow_run.conclusion == 'success'",status)
        self.assertIn("github.event.workflow_run.head_branch == 'main'",status)
        deploy=(root/"deploy-visual.yml").read_text()
        self.assertIn('      - "Build site current status"',deploy)
        self.assertIn("VISUAL_DEPLOY_SCOPE=status_only trigger=site_current_status",deploy)


if __name__ == "__main__":
    unittest.main()

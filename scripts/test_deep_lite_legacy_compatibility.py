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
                # Full strict validation at the exact original committed pin
                # is independent of the current mutable cache file.
                from taste_steam_review_dossier_strict import historical_legacy_blob
                self.assertEqual(historical_legacy_blob(ROOT, commit, rec["path"]),
                                 git("show", commit + ":" + rec["path"]))
                self.assertEqual(inspect_accepted_legacy(
                    rec, repo_root=ROOT, now=as_of, expected_appid=appid,
                    expected_title=doc["title"], historical_ref=commit), binding)
                with self.assertRaises(ValueError):
                    inspect_accepted_legacy({**rec, "content_sha256": "0"*64},
                        repo_root=ROOT, now=as_of, expected_appid=appid,
                        expected_title=doc["title"], historical_ref=commit)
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
            # Narrowing never bypasses exact binding or the ORIGINAL receipt
            # gate. This intentionally incomplete synthetic accepted row has
            # no original accepted result/authorization; the new aged Dossier
            # rule must not grant it historical publication authority.
            for field in ("authorization_id", "dossier_content_sha256", "profile_pin_sha256"):
                bad = {"entries": {key: {**accepted["entries"][key], field: "wrong"}}}
                self.assertEqual(deep_lite.accepted_current_index(
                    source, bad, as_of, current_generation=generation,
                ), {})
            expired = datetime(2026, 12, 2, tzinfo=timezone.utc)
            self.assertEqual(deep_lite.accepted_current_index(
                source, accepted, expired, current_generation=generation,
            ), {})
            # Same genuine OLD Dossier remains eligible for NEW exact-game
            # work, despite the unproved synthetic result being excluded.
            aged = deep_lite._current_v3_backfill(source, set(), expired,
                       publication_work_ids={chosen["work_id"]})
            self.assertEqual(len(aged), 1)
            self.assertTrue(aged[0]["historical_dossier_evidence"])
            self.assertEqual(aged[0]["dossier_content_sha256"], chosen["dossier_content_sha256"])
            self.assertTrue(deep_lite.current_work_dossier(aged[0], expired, deep_lite.contract()))
            # Narrow reads do not populate or overwrite the full work cache.
            self.assertEqual(deep_lite._current_v3_backfill(source, set(), as_of), full)
            self.assertEqual(len(deep_lite._BACKFILL_CACHE), 1)
        print("REAL_LEGACY_BACKFILL_PASS", sorted(REAL))
        print("PUBLICATION_FIXED_CLOCK_SCOPE_EQUIVALENCE_OK full_reads=2 matched_reads=1 absent_reads=0")


    def test_typed_offer_representative_does_not_hide_exact_member(self):
        from bundle_member_analysis import member_bound_appids, analysis_only_queue_rows
        members = {str(i): {"appid":str(i), "title":"Game "+str(i)} for i in range(1,8)}
        def binding(family, subject, appid, title):
            return (family, {"appid":appid, "taste_subject_key":subject, "work_id":"w-"+family},
                    {"title":title})
        rows = [binding("package:Sub_10","Sub_10","1","Pack One"),
                binding("bundle:Bundle_11","Bundle_11","2","Pack Two"),
                binding("game:2","App_2","2","Wrong App Edition"),
                binding("package:Sub_12","Sub_12","3","Game 3"),
                binding("package:Sub_13","Sub_13","4","Pack Four"),
                binding("game:5","App_5","5","Game 5"),
                binding("unknown:6","Unknown_6","6","Other")]
        bindings = {f:b for f,b,q in rows}
        queue = {f:q for f,b,q in rows}
        bound = member_bound_appids(members, bindings, queue, {"w-package:Sub_13"})
        self.assertEqual(bound, {"2","3","4","5","6"})
        private = analysis_only_queue_rows(members, bound)
        self.assertEqual([r["appid"] for r in private], ["1","7"])
        self.assertEqual(private[0]["taste_subject_key"], "App_1")
        self.assertEqual(private[0]["family_id"], "game:1")
        self.assertEqual(private[0]["title"], "Game 1")
        self.assertEqual(private[0]["bundle_members"], [])

    def test_frozen_dec12_member_handoff_and_reservations(self):
        # Actual incident data, actual receipts and Git ancestry. Freeze the
        # original 32-game reserve, not a reconstruction from synthetic rows.
        import shutil
        pin = "01c0b2cd91ad082b90203f0aa6598c56814036df"
        with tempfile.TemporaryDirectory() as temp:
            checkout = Path(temp) / "incident"
            subprocess.run(["git","-C",str(ROOT),"worktree","add","--detach",str(checkout),pin],
                           check=True, stdout=subprocess.DEVNULL)
            try:
                for name in ("deep_lite.py","bundle_member_analysis.py"):
                    shutil.copyfile(ROOT/"scripts"/name, checkout/"scripts"/name)
                program = r'''
import json
from datetime import datetime, timezone
from pathlib import Path
import tempfile
import shutil
from unittest.mock import patch
import deep_lite
import progressive_pass1 as p1
import progressive_pass2 as p2
from bundle_member_analysis import member_bound_appids, analysis_only_queue_rows, live_members
from deep_lite_reserved_batches import issue_ready_batches
at = datetime.fromisoformat("2026-12-12T07:03:52+00:00")
source = deep_lite.load(deep_lite.SOURCE_WORK)
old = deep_lite.expand_work(deep_lite.load(deep_lite.WORK))
six = {"2500","3170","4520","7520","9800","23455"}
waiting = {"46290","200960","205610","221830","229890","394160"}
expired = {"11250","11260"}
context = p1.load_jsonl(p1.PROGRESSIVE_CONTEXT)
projection = p2.load_json(p1.TASTE_PROJECTION)
queue = p1.load_jsonl(p1.TASTE_QUEUE)
_, bindings, rows = p1.current_bindings(context,projection,queue)
members = live_members(source["analysis_bundle_members"],at)
known = {r["work_id"] for r in source["items"] if r["work_mode"] == "normal_first_pass"}
private = analysis_only_queue_rows(members,member_bound_appids(members,bindings,rows,known))
old_private = set(source["analysis_bundle_only_appids"])
new_private = {r["appid"] for r in private}
assert new_private - old_private == six | waiting, (new_private-old_private)
assert old_private <= new_private
ordinary = {str(b["appid"]) for b in bindings.values()}
assert new_private & ordinary == six | waiting
assert not expired & (ordinary | set(members))
# Receipt presence and exact frozen accepted-40 set, including historical-only
# expired members. The actual producer performs receipt/provenance checks.
snap = "89aa38f3f22e0f0080f58029e893b4b53da3d2fe8c48b2932ba181d1f7cb46d4"
receipts = {p.name.split("--")[0][4:] for p in Path("data/control/dossier_v3/accepted").glob("App_*--"+snap+".json")}
before_ids = {r["appid"] for r in old["items"]}
assert len(before_ids) == 32
# The exact snapshot may also contain earlier receipts; check the 40 added
# by the real acceptance commit rather than counting a shared snapshot.
import subprocess
changed = subprocess.check_output(["git","diff-tree","--no-commit-id","--name-only","-r",
    "cd0bd1b673f0b2874a3b9de92ad1f149a4540e37"],text=True).splitlines()
batch = {Path(p).name.split("--")[0][4:] for p in changed if p.startswith("data/control/dossier_v3/accepted/App_")}
assert batch == before_ids | six | expired and len(batch)==40
assert batch <= receipts
for a in six:
    rec=p2.canonical_dossier_loader(a)
    assert rec["doc"]["title"]==members[a]["title"]
    assert rec["doc"]["appid"]==a
# Reuse the already pinned historical user rating anchors only. All current
# accepted Lite matching and Dossier validation remain the real source code.
source["analysis_bundle_only_appids"]=[r["appid"] for r in private]
source["analysis_bundle_offer_alias_appids"]=sorted(new_private & ordinary)
ratings=[r for r in old["items"][0]["reference_anchors"] if r["source"]=="historical_owner_rating"]
# The historical helper at this pin predates the explicit-midnight Git
# archive repair. Git approxidate otherwise fills date-only --since from
# the *runner's* time of day. Reproduce the original producer's UTC clock
# for legacy date-only arguments, without changing history, matching, or
# any exact reservation assertion. Current explicit timestamps are untouched.
import re
real_check_output = subprocess.check_output
def frozen_git_clock(args, *pos, **kwargs):
    if isinstance(args, (list, tuple)) and args and args[0] == "git":
        args = [arg + at.strftime("T%H:%M:%S+00:00")
                if isinstance(arg, str) and re.fullmatch(r"--since=\d{4}-\d{2}-\d{2}", arg)
                else arg for arg in args]
    return real_check_output(args, *pos, **kwargs)
with patch.object(subprocess,"check_output",side_effect=frozen_git_clock), \
        patch.object(deep_lite,"_baseline_anchors",return_value=ratings):
    work=deep_lite.build_work(source,deep_lite.state(),at=at)
after_ids={r["appid"] for r in work["items"]}
assert len(work["items"])==len(after_ids)
assert after_ids-before_ids==six, (after_ids-before_ids,before_ids-after_ids)
assert before_ids<=after_ids
assert work["blocked"]==old["blocked"]
retained = [r for r in work["items"] if r["appid"] in before_ids]
old_by_app = {r["appid"]: r for r in old["items"]}
differences = {r["appid"]: sorted(k for k in set(r)|set(old_by_app[r["appid"]])
              if r.get(k) != old_by_app[r["appid"]].get(k)) for r in retained}
differences = {a: keys for a, keys in differences.items() if keys}
assert retained==old["items"], {"changed_fields": differences,
    "old_order": [r["appid"] for r in old["items"]],
    "new_order": [r["appid"] for r in retained]}
for r in work["items"]:
    if r["appid"] in six:
        assert r["family_id"]=="game:"+r["appid"]
        assert r["taste_subject_key"]=="App_"+r["appid"]
        assert r["title"]==members[r["appid"]]["title"]
        assert not r["semantic_input"]["bundle_members"]
assert six <= set(work["bundle_analysis_scope"]["private_appids"])
assert not waiting & after_ids
assert not expired & after_ids
ready=Path("data/ai_inbox/deep_lite/results/ready_000000000001_1bbce35e1e3254883bdf6cf5d869d2923c75b747f1756b5127fba37a41128307.work")
with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)/ready.name
    shutil.copyfile(ready,path)
    raw=path.read_bytes()
    issued=issue_ready_batches(work,"01c0b2cd91ad082b90203f0aa6598c56814036df",Path(tmp))
    assert path.read_bytes()==raw
    files=list(Path(tmp).glob("ready_*.work"))
    assert len(files)==2
    new=next(p for p in files if p!=path)
    assert {r["appid"] for r in deep_lite.load(new)["items"]}==six
print("DEC12_FROZEN_BUNDLE_HANDOFF",json.dumps({"accepted":len(batch),"ready_before":len(before_ids),"ready_after":len(after_ids),"recovered":sorted(six),"waiting_dossier":sorted(waiting),"expired":sorted(expired),"blocked":work["blocked"],"private_before":len(old_private),"private_after":len(new_private),"retained_reservation":len(before_ids),"new_reservation":len(six)},sort_keys=True),flush=True)
'''
                subprocess.run(["python","-c",program],cwd=checkout,check=True,
                               env={**__import__("os").environ,"PYTHONPATH":"scripts"})
            finally:
                subprocess.run(["git","-C",str(ROOT),"worktree","remove","--force",str(checkout)],
                               check=True,stdout=subprocess.DEVNULL)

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

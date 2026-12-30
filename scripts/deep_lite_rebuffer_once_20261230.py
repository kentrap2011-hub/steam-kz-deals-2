"""Bounded owner-attested migration of exactly the pre-buffer reservations."""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

import deep_lite
import deep_lite_reserved_batches as reserved

ROOT = Path(__file__).resolve().parents[1]
APPROVED = ROOT / "reviews/worker_reports/deep-lite-six-month-top100-queue-20261229-01-approved-prune.json"
ACTIVE = "9f8303ad26982372e296ad8ec4550f271eacfcb01b4f450faa74f639d6e19756"
WORK = "data/production/pre_ai/deep_lite_work.json"
STATE = "data/cache/deep_lite_state.json"
REPORT = "data/cache/deep_lite_ingest_report.json"


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args])


def approved_rows():
    return json.loads(APPROVED.read_text())["batches"]


def identities(rows):
    return {r["manifest"]: (r["path"],r["file_sha256"]) for r in rows}


def validate(plan, base, approved):
    require(re.fullmatch(r"[a-f0-9]{40}",base) and plan["base"] == base,
            "exact main changed")
    require(plan["contract"] == "DEEP-LITE-RESERVED-PRUNE-V1"
            and plan["pending"] is False and plan["rebuffer_keep"] == ACTIVE,
            "not an approved rebuffer")
    rows = plan["batches"]
    require(len(rows) == len(approved) == 18 and identities(rows) == identities(approved)
            and len(identities(rows)) == 18, "original ready snapshot drift")
    require(set(plan["never_started"]) == set(identities(rows)) - {ACTIVE},
            "incomplete owner nonstart attestation")
    for row in rows:
        require(row["action"] == ("keep" if row["manifest"] == ACTIVE else "retire_unstarted"),
                "unexpected rebuffer action")
    require(sum(len(r["confirmed"])+len(r["survivors"]) for r in rows if r["manifest"] != ACTIVE)==502,
            "unexpected original scope")
    return rows


def names(ref):
    return set(git("ls-tree","-r","--name-only",ref,"--",reserved.INBOX_PATH).decode().splitlines())


def digest(ref,path):
    return hashlib.sha256(git("show",f"{ref}:{path}")).hexdigest()


def readback(plan,base,tip):
    rows = validate(plan,base,approved_rows())
    git("merge-base","--is-ancestor",base,tip)
    commits=git("rev-list","--first-parent","--reverse",f"{base}..{tip}").decode().splitlines()
    require(bool(commits),"no canonical transaction")
    commit=commits[0]
    require(git("rev-parse",commit+"^").decode().strip()==base,"writer base drift")
    require(git("show","-s","--format=%ae%n%s",commit).decode().splitlines()==
            [reserved.WRITER_EMAIL,reserved.WRITER_MESSAGE],"not canonical writer")
    before=names(base)
    want=set(before)
    for row in rows:
        src=f"{reserved.INBOX_PATH}/{row['path']}"
        require(digest(base,src)==row["file_sha256"],"original bytes mismatch")
        if row["manifest"]!=ACTIVE:
            dst=src.replace("/ready_","/retired_",1)
            require(dst not in before,"archive collision")
            want.remove(src)
            want.add(dst)
            require(digest(commit,dst)==digest(tip,dst)==row["file_sha256"],"archived bytes mismatch")
    for path in before.intersection(want):
        require(digest(base,path)==digest(commit,path)==digest(tip,path),"preserved bytes changed")
    work=deep_lite.expand_work(json.loads(git("show",f"{commit}:{WORK}")))
    require(work["manual_manifest_id"]==plan["work_manifest_id"],"canonical broad mismatch")
    original=[r for r in rows if r["manifest"]==ACTIVE][0]
    old=deep_lite.expand_work(json.loads(git("show",f"{base}:{reserved.INBOX_PATH}/{original['path']}")))
    protected={str(x["appid"]) for x in old["items"]}
    expected=[]
    for item in work["items"]:
        app=str(item["appid"])
        if app not in protected:
            expected.append(item)
            protected.add(app)
        if len(expected)==40:
            break
    new=names(commit)-want
    require(len(new)==bool(expected),"unexpected new ready count")
    for path in new:
        doc=deep_lite.expand_work(json.loads(git("show",f"{commit}:{path}")))
        require(reserved.reservation_path(doc)==path and doc["reserved_batch"]["source_pin"]==base
                and doc["items"]==expected,"new spare is not current canonical order")
        material={k:v for k,v in doc.items() if k not in ("manual_manifest_id","manual_submission_path")}
        require(deep_lite.sha256(material)==doc["manual_manifest_id"],"new manifest digest")
        require(digest(commit,path)==digest(tip,path),"spare drift before readback")
    require(names(commit)==names(tip)==want|new,"inbox drift before readback")
    for path in (STATE,REPORT):
        require(digest(base,path)==digest(tip,path),"accepted state/report unexpectedly changed")
    print("DEEP_LITE_REBUFFER_READBACK_OK",json.dumps({
        "base":base,"commit":commit,"tip":tip,"retired_packages":17,"old_reservations_archived":502,
        "ready_packages":1+len(new),"ready_rows":len(old["items"])+len(expected),
        "broad_rows":len(work["items"]),"ranking":work.get("queue_policy"),"active_unchanged":ACTIVE,
        "pending":0},sort_keys=True))


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("mode",choices=["manifests","validate","readback"])
    parser.add_argument("plan",nargs="?",type=Path)
    parser.add_argument("base",nargs="?")
    parser.add_argument("--tip")
    a=parser.parse_args()
    if a.mode=="manifests":
        for row in approved_rows():
            if row["manifest"]!=ACTIVE:
                print(row["manifest"])
    elif a.mode=="validate":
        validate(json.loads(a.plan.read_text()),a.base,approved_rows())
        require(git("rev-parse","HEAD").decode().strip()==a.base,"checkout drift")
        print("DEEP_LITE_REBUFFER_AUTHORIZED",a.base)
    else:
        readback(json.loads(a.plan.read_text()),a.base,a.tip)


if __name__=="__main__":
    main()

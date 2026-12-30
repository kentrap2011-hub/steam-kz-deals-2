"""One-use operator bounds for #1023; canonical writer remains sole mutation."""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APPROVED = ROOT / "reviews/worker_reports/deep-lite-six-month-top100-queue-20261229-01-approved-prune.json"
INBOX = "data/ai_inbox/deep_lite/results"
WORK = "data/production/pre_ai/deep_lite_work.json"
STATE = "data/cache/deep_lite_state.json"
REPORT = "data/cache/deep_lite_ingest_report.json"
EXPECTED = {30: 40, 33: 1, 34: 1, 39: 18, 44: 28}
ACTIVE = "9f8303ad26982372e296ad8ec4550f271eacfcb01b4f450faa74f639d6e19756"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args])


def seq(row):
    m = re.fullmatch(r"ready_(\d{12})_([0-9a-f]{64})\.work", row["path"])
    require(m is not None and m[2] == row["manifest"], "invalid ready identity")
    return int(m[1])


def validate(approved, fresh, base):
    require(re.fullmatch(r"[0-9a-f]{40}", base) is not None and fresh["base"] == base,
            "fresh preview is not exact checkout")
    require(approved["contract"] == fresh["contract"] == "DEEP-LITE-RESERVED-PRUNE-V1",
            "contract mismatch")
    require(fresh["pending"] is False and fresh["never_started"] == [],
            "pending result or unapproved never-started claim")
    # Compare every original file digest, each original accepted-item proof,
    # ordered survivors, action and the recomputed work manifest. Only the
    # exact main commit is allowed to change from the reviewed diagnostic.
    require({k: v for k, v in fresh.items() if k != "base"} ==
            {k: v for k, v in approved.items() if k != "base"},
            "snapshot or proof changed; obtain a new reviewed plan")
    rows = fresh["batches"]
    require(len(rows) == 18 and len({seq(r) for r in rows}) == 18,
            "unexpected ready population")
    active = [r for r in rows if r["manifest"] == ACTIVE]
    require(len(active) == 1 and active[0]["action"] == "keep"
            and not active[0]["confirmed"] and len(active[0]["survivors"]) == 40,
            "active batch must stay unchanged")
    actions = {}
    for row in rows:
        require(row["action"] in {"keep", "retire"}, "mixed replacement prohibited")
        if row["action"] == "retire":
            require(not row["survivors"], "retirement has residual work")
            actions[seq(row)] = len(row["confirmed"])
    require(actions == EXPECTED, "only the five approved packages may be retired")
    require(sum(actions.values()) == 88, "unexpected retirement count")
    return rows


def tree_names(ref):
    return set(git("ls-tree", "-r", "--name-only", ref, "--", INBOX).decode().splitlines())


def digest(ref, path):
    return hashlib.sha256(git("show", f"{ref}:{path}")).hexdigest()


def verify_readback(approved, fresh, base, tip):
    rows = validate(approved, fresh, base)
    git("merge-base", "--is-ancestor", base, tip)
    commits = git("rev-list", "--first-parent", "--reverse", f"{base}..{tip}").decode().splitlines()
    require(bool(commits), "canonical writer did not persist a transaction")
    commit = commits[0]
    require(git("rev-parse", commit + "^").decode().strip() == base,
            "first transaction did not use approved base")
    ident = git("show", "-s", "--format=%ae%n%s", commit).decode().splitlines()
    require(ident == ["steam-kz-bot@users.noreply.github.com",
                      "data(deep-lite): ingest independent exact-bound one-pass results"],
            "canonical writer identity mismatch")
    old_names = tree_names(base)
    want = set(old_names)
    expected_changes = set()
    for row in rows:
        src = f"{INBOX}/{row['path']}"
        require(digest(base, src) == row["file_sha256"], "base ready bytes drift")
        if row["action"] == "retire":
            dst = src.replace("/ready_", "/retired_", 1)
            require(dst not in old_names, "retired destination already exists")
            want.remove(src)
            want.add(dst)
            expected_changes.update((src, dst))
            require(digest(commit, dst) == digest(tip, dst) == row["file_sha256"],
                    "retired original bytes differ")
        else:
            require(digest(commit, src) == digest(tip, src) == row["file_sha256"],
                    "retained ready bytes differ")
    require(tree_names(commit) == tree_names(tip) == want,
            "unexpected inbox change before readback")
    for path in old_names.intersection(want):
        require(digest(base, path) == digest(commit, path) == digest(tip, path),
                "other inbox bytes changed")
    changed = set(git("diff", "--no-renames", "--name-only", base, commit).decode().splitlines())
    require(expected_changes <= changed <= expected_changes | {WORK},
            "canonical transaction changed unexpected paths")
    for path in (STATE, REPORT):
        require(digest(base, path) == digest(tip, path), "accepted state/report changed")
    work = json.loads(git("show", f"{tip}:{WORK}"))
    require(work["manual_manifest_id"] == fresh["work_manifest_id"], "broad manifest drift")
    print("DEEP_LITE_PRUNE_READBACK_OK", json.dumps({
        "base": base, "commit": commit, "tip": tip, "removed": 88,
        "retired_packages": 5, "retained_packages": 13, "retained_rows": 454,
        "active_unchanged": ACTIVE, "broad_rows": len(work["items"]),
        "pending": 0, "accepted_state_unchanged": True}, sort_keys=True))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["validate", "readback"])
    parser.add_argument("plan", type=Path)
    parser.add_argument("base")
    parser.add_argument("--tip")
    args = parser.parse_args()
    approved = json.loads(APPROVED.read_text())
    fresh = json.loads(args.plan.read_text())
    if args.mode == "validate":
        validate(approved, fresh, args.base)
        require(git("rev-parse", "HEAD").decode().strip() == args.base,
                "checkout changed")
        print("DEEP_LITE_PRUNE_AUTHORIZED_88", args.base)
    else:
        require(args.tip is not None, "missing readback tip")
        verify_readback(approved, fresh, args.base, args.tip)


if __name__ == "__main__":
    main()

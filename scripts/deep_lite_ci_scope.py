"""CI routing limited to Deep Lite; do not trigger unrelated common-scope consumers."""
import os
import json
import re
import subprocess
import sys
from pathlib import Path
from ci_validation_scope import RESUME_OWNERSHIP, only_json_fields_changed
import ci_validation_scope as shared

# Owner decision 2026-12-10: one relevant CI suite per responsibility.
# A common ownership file must not trigger old Dossier/translation suites
# when its ONLY semantic delta is the Deep Lite owner subtree.
LITE_CI_SOURCE = frozenset({
    "config/deep_lite_contract.json",
    "config/deep_lite_worker_prompt.md",
    "config/deep_lite_resume_worker_prompt.md",
    "config/deep_lite_resume_legacy_worker_prompt.md",
    "scripts/deep_lite.py",
    "scripts/ingest_deep_lite.py",
    "scripts/deep_lite_last_accepted.py",
    "scripts/deep_lite_reserved_batches.py",
    "scripts/deep_lite_resume_bridge.js",
    "scripts/deep_lite_resume.py",
    "scripts/deep_lite_resume_pack.cjs",
    "scripts/persist_deep_lite.sh",
})
LITE_CI_COMPANIONS = frozenset({
    RESUME_OWNERSHIP, "CHAT_PROTOCOL.md", "PROJECT_DECISIONS.md", "PROJECT_ROUTES.md",
    "docs/deep_lite_minimum_checks.md",
    "scripts/deep_lite_ci_scope.py", "scripts/test_deep_lite_ci_scope.py",
    "scripts/test_deep_lite.py", "scripts/test_deep_lite_last_accepted.py",
    "scripts/test_deep_lite_resume.py", "scripts/test_deep_lite_resume_bridge.cjs",
    "scripts/test_deep_lite_resume_direct.cjs", "scripts/test_deep_lite_persistence.py",
    "scripts/test_deep_lite_reserved_batches.py", "scripts/test_deep_lite_reserved_delivery.cjs",
    "scripts/test_deep_lite_legacy_compatibility.py", "scripts/test_deep_lite_archived_replay.py",
    "reviews/worker_reports/deep-lite-resume-fixed-reserved-batches-01.md",
    "reviews/worker_reports/deep-lite-six-month-top100-queue-20261229-01.md",
    ".github/workflows/validate-backlog-disposition.yml",
    ".github/workflows/validate-site-tasks-page.yml",
    ".github/workflows/validate-execution-ownership.yml",
    ".github/workflows/validate-dossier-v3-batch.yml",
    ".github/workflows/validate-dossier-v3-issue-queue.yml",
    ".github/workflows/validate-dossier-old6-control.yml",
    ".github/workflows/validate-dossier-v3-canonical.yml",
    ".github/workflows/validate-progressive-pass2-core.yml",
    ".github/workflows/validate-deep-lite.yml",
    ".github/workflows/validate-site-publication-resilience.yml",
})


def lite_ci_candidate(paths, ownership_versions=None):
    changed = frozenset(paths)
    if not changed & LITE_CI_SOURCE or not changed <= LITE_CI_SOURCE | LITE_CI_COMPANIONS:
        return False
    if RESUME_OWNERSHIP in changed:
        if ownership_versions is None:
            return False
        return only_json_fields_changed(
            *ownership_versions, ("explicit_manual_semantic_worker_chats",),
            {"deep_lite_one_shot"})
    return True


def lite_ci_diff():
    """Exact event-head or GitHub merge checkout. No title/branch exceptions.

    On head-only tests compare the unique merge base; on merge tests compare
    its exact first parent, proving any event-base advancement is ancestral.
    Missing/ambiguous evidence deliberately keeps all tests.
    """
    if os.environ.get("GITHUB_EVENT_NAME") != "pull_request":
        return None
    pr = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())["pull_request"]
    base, head = pr["base"]["sha"], pr["head"]["sha"]
    if not all(re.fullmatch(r"[a-f0-9]{40}", s) for s in (base, head)):
        return None
    parents = subprocess.check_output(
        ["git", "rev-list", "--parents", "-n", "1", "HEAD"], text=True).split()
    if parents[0] == head:
        bases = subprocess.check_output(
            ["git", "merge-base", "--all", base, head], text=True).split()
        if len(bases) != 1:
            return None
        before = bases[0]
    elif len(parents) == 3 and parents[2] == head:
        before = parents[1]
        if before != base and subprocess.run(
            ["git", "merge-base", "--is-ancestor", base, before], check=False
        ).returncode != 0:
            return None
    else:
        return None
    after = parents[0]
    raw = subprocess.check_output(
        ["git", "diff", "--name-only", "--no-renames", "-z", before, after])
    paths = raw.decode("utf-8").rstrip("\0").split("\0") if raw else []
    return before, after, paths


def lite_ci_scope():
    try:
        diff = lite_ci_diff()
        if diff is None:
            return False
        before, after, paths = diff
        ownership = None
        if RESUME_OWNERSHIP in paths:
            ownership = tuple(subprocess.check_output(
                ["git", "show", f"{rev}:{RESUME_OWNERSHIP}"], text=True
            ) for rev in (before, after))
        return lite_ci_candidate(paths, ownership)
    except (OSError, ValueError, TypeError, KeyError, IndexError, subprocess.SubprocessError):
        return False


def main():
    lite_only = lite_ci_scope()
    print(f"CI_DEEP_LITE_ONLY={lite_only}")
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as out:
        out.write(f"deep_lite_only={str(lite_only).lower()}\n")
        if sys.argv[1:] == ["--deep-lite-only"]:
            return
        if lite_only:
            out.write("full_pass2=false\nfull_site=true\nfull_notes_v2=true\n")
    if not lite_only:
        shared.main()


if __name__ == "__main__":
    main()

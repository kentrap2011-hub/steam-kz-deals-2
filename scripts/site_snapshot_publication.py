#!/usr/bin/env python3
"""Replay only validated owned outputs on latest main, retaining source proof."""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

VISUAL = "data/production/visual/current.json"
STATUS = "data/production/site/current_status.json"
VISUAL_OUTPUTS = {
    VISUAL, STATUS, "data/cache/duration_estimates.json",
    "data/production/visual/ranking_review.jsonl",
    "data/production/site/publication_quarantine.json",
}
LOOKUP_PREFIX = "data/production/visual/ranking_lookup/"
SNAPSHOT_KEY = "publication_snapshot_commit_sha"
STATUS_PARENT_KEY = "source_snapshot_parent_commit_sha"


class PublicationConflict(RuntimeError):
    pass


class Superseded(PublicationConflict):
    pass


def git(repo, *args):
    return subprocess.check_output(["git", *args], cwd=repo, text=True).strip()


def call(repo, *args):
    subprocess.check_call(["git", *args], cwd=repo)


def ancestor(repo, earlier, later):
    return subprocess.run(["git", "merge-base", "--is-ancestor", earlier, later],
                          cwd=repo).returncode == 0


def changed(repo, first, second):
    return set(filter(None, git(repo, "diff", "--name-only", "--no-renames", "-z",
                                first, second).split("\0")))


def object_at(repo, ref, path):
    return git(repo, "ls-tree", ref, "--", path)


def parent_of(repo, ref):
    parents = git(repo, "rev-list", "--parents", "-n", "1", ref).split()
    if len(parents) != 2:
        raise PublicationConflict("prepared snapshot must have exactly one parent")
    return parents[1]


def prepare(repo, candidate, remote, scope):
    """CAS against published outputs; upstream source changes are not conflicts."""
    base = parent_of(repo, candidate)
    if not ancestor(repo, base, remote):
        raise PublicationConflict("prepared snapshot not based on remote history")
    outputs = changed(repo, base, candidate)
    allowed = {STATUS} if scope == "status" else {VISUAL} if scope == "scoped" else VISUAL_OUTPUTS
    if not outputs or any(p not in allowed and not (
        scope == "visual" and p.startswith(LOOKUP_PREFIX)) for p in outputs):
        raise PublicationConflict("prepared commit contains unexpected output paths")
    primary = STATUS if scope == "status" else VISUAL
    remote_changes = changed(repo, base, remote)
    # Detect even a changed-then-restored publication.
    primary_base = git(repo, "log", "-1", "--format=%H", base, "--", primary)
    primary_remote = git(repo, "log", "-1", "--format=%H", remote, "--", primary)
    if ancestor(repo, candidate, remote):
        if object_at(repo, candidate, primary) != object_at(repo, remote, primary):
            raise Superseded("newer publication already won")
        call(repo, "reset", "--hard", remote)
        return
    if primary in remote_changes or primary_base != primary_remote:
        raise Superseded("published artifact changed since prepared snapshot")
    selected = set(outputs)
    if scope == "visual" and STATUS in remote_changes:
        selected.discard(STATUS)
        print("PUBLICATION_STATUS=preserve_concurrent_status")
    for path in selected & remote_changes:
        if object_at(repo, candidate, path) != object_at(repo, remote, path):
            raise PublicationConflict("concurrent write to owned auxiliary output: " + path)
    if remote == base:
        call(repo, "reset", "--hard", candidate)
        return
    # Retain exact prepared tree as a reachable second parent, but start
    # from remote's tree. Never restore source data or force-push.
    call(repo, "reset", "--hard", remote)
    call(repo, "merge", "--no-ff", "--no-commit", "-s", "ours", candidate)
    try:
        for path in sorted(selected):
            if object_at(repo, candidate, path) != object_at(repo, remote, path):
                call(repo, "restore", "--source", candidate, "--staged", "--worktree", "--", path)
        call(repo, "diff", "--cached", "--check")
        call(repo, "commit", "-m", "Publish validated " + scope + " snapshot")
    except Exception:
        call(repo, "merge", "--abort")
        raise
    if not ancestor(repo, remote, "HEAD") or not ancestor(repo, candidate, "HEAD"):
        raise PublicationConflict("publication lost a parent")
    if changed(repo, remote, "HEAD") - selected:
        raise PublicationConflict("publication modified a non-output path")
    for path in selected:
        if object_at(repo, candidate, path) != object_at(repo, "HEAD", path):
            raise PublicationConflict("publication output differs from validated snapshot: " + path)


def snapshot_ref(repo, intent):
    """Legacy receipts stay strict; new receipts prove the reachable build tree."""
    snapshot = intent.get(SNAPSHOT_KEY)
    if snapshot is None:
        return "HEAD"
    if not isinstance(snapshot, str) or not re.fullmatch(r"[0-9a-f]{40}", snapshot):
        raise PublicationConflict("invalid snapshot commit identity")
    captured = intent.get("captured_checkout_commit_sha")
    if not ancestor(repo, snapshot, "HEAD"):
        raise PublicationConflict("snapshot is not reachable from published main")
    if snapshot != captured and parent_of(repo, snapshot) != captured:
        raise PublicationConflict("snapshot is not a child of captured source")
    if object_at(repo, snapshot, VISUAL) != object_at(repo, "HEAD", VISUAL):
        raise PublicationConflict("snapshot visual has been superseded")
    if git(repo, "hash-object", VISUAL) != git(repo, "rev-parse", f"HEAD:{VISUAL}"):
        raise PublicationConflict("working visual bytes differ from canonical publication")
    return snapshot


def bind_intent(repo, path, candidate):
    intent = json.loads(path.read_text(encoding="utf-8"))
    intent[SNAPSHOT_KEY] = candidate
    snapshot_ref(repo, intent)
    path.write_text(json.dumps(intent, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                    encoding="utf-8")


def validate_published_status(repo):
    """Run the unchanged status validator against exact original Git inputs."""
    document = json.loads((repo / STATUS).read_text(encoding="utf-8"))
    parent = document.get(STATUS_PARENT_KEY)
    if not isinstance(parent, str) or not re.fullmatch(r"[0-9a-f]{40}", parent):
        raise PublicationConflict("status lacks a valid frozen source parent")
    commit = git(repo, "log", "-1", "--format=%H", "--", STATUS)
    if not ancestor(repo, commit, "HEAD") or parent_of(repo, commit) != parent:
        raise PublicationConflict("status source snapshot is not reachable or not exact")
    blob = git(repo, "rev-parse", f"{commit}:{STATUS}")
    if blob != git(repo, "rev-parse", f"HEAD:{STATUS}") or blob != git(repo, "hash-object", STATUS):
        raise PublicationConflict("status bytes do not match canonical snapshot")
    with tempfile.TemporaryDirectory(prefix="site-status-proof-") as directory:
        worktree = Path(directory) / "snapshot"
        call(repo, "worktree", "add", "--detach", str(worktree), commit)
        try:
            subprocess.check_call([sys.executable, "scripts/build_site_status.py",
                                   "--validate-current", STATUS], cwd=worktree)
        finally:
            call(repo, "worktree", "remove", "--force", str(worktree))
    print("SITE_STATUS=VALID_PUBLISHED_SNAPSHOT")


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("--candidate", required=True)
    p.add_argument("--remote", required=True)
    p.add_argument("--scope", choices=("visual", "scoped", "status"), required=True)
    p = sub.add_parser("bind-intent")
    p.add_argument("--intent", required=True, type=Path)
    p.add_argument("--candidate", required=True)
    sub.add_parser("validate-published-status")
    args = parser.parse_args()
    try:
        if args.command == "prepare":
            prepare(Path.cwd(), args.candidate, args.remote, args.scope)
        elif args.command == "bind-intent":
            bind_intent(Path.cwd(), args.intent, args.candidate)
        else:
            validate_published_status(Path.cwd())
    except Superseded as exc:
        print("PUBLICATION_SUPERSEDED=" + str(exc), file=sys.stderr)
        raise SystemExit(42)
    except (PublicationConflict, subprocess.CalledProcessError, ValueError, OSError) as exc:
        print("PUBLICATION_INTEGRITY_FAILURE=" + str(exc), file=sys.stderr)
        raise SystemExit(1)


if __name__ == "__main__":
    main()

"""Exact Git-backed wakeup witness for the existing Deep Lite canonical writer.

The witness is part of the final atomic pre-AI push, not an inbox, queue or
mutable checkpoint. A later workflow completion event cannot authorize a
refresh for a merely commercial, unpushed or partially prepared snapshot.
"""
import os
import re
import subprocess
import sys

READY = "data/production/pre_ai/dossier_v3_resume_ready.json"
SUBJECT = "data(v3): publish GitHub-validated RESUME assignment"
NOOP = "data(pre-ai): confirm canonical Deep Lite wakeup"
AUTHOR = "steam-kz-bot@users.noreply.github.com"
PREFIX = "Pre-AI-Deep-Lite-Wakeup: "


def git(*args):
    return subprocess.check_output(["git", *args], text=True)


def marker(run_id, attempt):
    if not all(re.fullmatch(r"[1-9][0-9]*", v or "") for v in (run_id, attempt)):
        raise ValueError("invalid exact pre-AI run/attempt identity")
    return PREFIX + run_id + "/" + attempt


def record(run_id, attempt):
    witness = marker(run_id, attempt)
    staged = git("diff", "--cached", "--name-only", "-z").rstrip("\0")
    if staged not in ("", READY):
        raise ValueError("unexpected staged path in final pre-AI publication")
    git("diff", "--cached", "--check")
    # Usually the existing generated RESUME ready commit changes. Even an
    # already-current/no-op publication must carry its exact durable witness.
    print(git("commit", "--allow-empty", "-m", SUBJECT if staged else NOOP,
              "-m", witness), end="")


def published(run_id, attempt, source_head):
    witness = marker(run_id, attempt)
    if not re.fullmatch(r"[a-f0-9]{40}", source_head or ""):
        raise ValueError("invalid exact upstream head")
    if subprocess.run(["git", "merge-base", "--is-ancestor", source_head, "HEAD"],
                      check=False).returncode:
        raise ValueError("upstream head is not an ancestor of current main")
    matches = git("log", "--first-parent", "--fixed-strings", "--grep=" + witness,
                  "--format=%H", source_head + "..HEAD").splitlines()
    for commit in matches:
        author, subject, body = git("show", "-s", "--format=%ae%n%s%n%B", commit).split("\n", 2)
        if author == AUTHOR and subject in (SUBJECT, NOOP) and witness in body.splitlines():
            return True
    return False


def main():
    if sys.argv[1:] == ["record"]:
        record(os.environ.get("GITHUB_RUN_ID"), os.environ.get("GITHUB_RUN_ATTEMPT"))
    elif sys.argv[1:] == ["published"]:
        found = published(os.environ.get("UPSTREAM_RUN_ID"),
                          os.environ.get("UPSTREAM_RUN_ATTEMPT"),
                          os.environ.get("UPSTREAM_HEAD_SHA"))
        value = "published=" + str(found).lower()
        print(value)
        if os.environ.get("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as out:
                out.write(value + "\n")
    else:
        raise SystemExit("usage: pre_ai_deep_lite_handoff.py record|published")


if __name__ == "__main__":
    main()

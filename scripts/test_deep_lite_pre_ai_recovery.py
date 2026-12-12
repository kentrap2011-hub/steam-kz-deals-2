"""Isolated replay of Dec 12 exact historical Git inputs and visual-only race.

No production remote is writable: all pushes are to a disposable local bare
repository sharing only the read-only object store of this CI checkout.
"""
import hashlib
import json
import os
from pathlib import Path
import shlex
import signal
import subprocess
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
BASE = "8ac57121de393298c4886dbe611b84c7e64d1d27"
VISUAL = "f05fd0c0edd6cbbfa4d7b04cae1b9850fe5ca3f9"
RECOVERED = "4ce2488a53c7d63f89e80d7ed91dd68d485bc120"
WORK = "data/production/pre_ai/deep_lite_work.json"
INBOX = "data/ai_inbox/deep_lite/results"
EXPECTED = {"2500","3170","4520","7520","9800","23455","46290",
            "200960","205610","221830","229890","394160"}


def git(cwd, *args):
    return subprocess.check_output(["git", "-C", str(cwd), *args], text=True).strip()


def manifest(doc):
    material = {k: v for k, v in doc.items()
                if k not in ("manual_manifest_id", "manual_submission_path", "reference_anchors")}
    if "reference_anchors" in doc:
        material["items"] = [{**item, "reference_anchors": doc["reference_anchors"]}
                             for item in doc["items"]]
    return hashlib.sha256(json.dumps(material, ensure_ascii=False, sort_keys=True,
                                    separators=(",", ":")).encode("utf-8")).hexdigest()


def ids(doc):
    return {str(item["appid"]) for item in doc["items"]}


def run():
    subprocess.run(["git", "-C", str(ROOT), "merge-base", "--is-ancestor", BASE, VISUAL], check=True)
    assert git(ROOT, "diff", "--name-only", BASE, VISUAL).splitlines() == [
        "data/production/visual/current.json"]
    original = json.loads(git(ROOT, "show", RECOVERED + ":" + WORK))
    assert ids(original) == EXPECTED
    with tempfile.TemporaryDirectory(prefix="deep-lite-frozen-") as tmp:
        tmp = Path(tmp)
        origin, first, recovery = tmp / "origin.git", tmp / "first", tmp / "recovery"
        git(ROOT, "clone", "--shared", "--bare", str(ROOT), str(origin))
        git(origin, "update-ref", "refs/heads/main", BASE)
        git(origin, "symbolic-ref", "HEAD", "refs/heads/main")
        git(tmp, "clone", "--shared", str(origin), str(first))
        # Freeze the incident's observation time, not the canonical input bytes.
        clock = tmp / "clock"
        clock.mkdir()
        (clock / "sitecustomize.py").write_text(
            "import os, datetime as d\n"
            "_real = d.datetime\n"
            "class Frozen(_real):\n"
            "    @classmethod\n"
            "    def now(cls, tz=None):\n"
            "        v = _real.fromisoformat(os.environ['LITE_FROZEN_UTC'])\n"
            "        return v.astimezone(tz) if tz else v.replace(tzinfo=None)\n"
            "    @classmethod\n"
            "    def utcnow(cls):\n"
            "        return cls.now(d.timezone.utc).replace(tzinfo=None)\n"
            "d.datetime = Frozen\n", encoding="utf-8")
        env = dict(os.environ, PYTHONPATH=str(clock), TMPDIR=str(tmp),
                   LITE_FROZEN_UTC="2026-12-12T14:57:12+00:00")
        hook = first / ".git/hooks/pre-push"
        hook.write_text(
            "#!/bin/sh\nset -eu\n"
            # A linked worktree's hook inherits GIT_DIR; clear local Git variables.
            "unset $(git rev-parse --local-env-vars)\n"
            f"git -C {shlex.quote(str(origin))} update-ref refs/heads/main {VISUAL} {BASE}\n"
            f'test "$(git -C {shlex.quote(str(origin))} rev-parse main)" = {VISUAL}\n'
            "echo FROZEN_VISUAL_COMMIT_ADVANCED >&2\n",
            encoding="utf-8")
        hook.chmod(0o755)
        git(first, "config", "core.hooksPath", str(hook.parent))
        # Kill the original job at the observed retry boundary after its real
        # first candidate and exact non-fast-forward visual-only race.
        start = time.monotonic()
        p = subprocess.Popen(["bash", "scripts/persist_deep_lite.sh"], cwd=first,
                             env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             text=True, start_new_session=True)
        cancelled = False
        lines = []
        try:
            for line in p.stdout:
                print(line, end="", flush=True)
                lines.append(line)
                if "main advanced; rebuilding Deep Lite" in line:
                    os.killpg(p.pid, signal.SIGTERM)
                    cancelled = True
                    break
            rc = p.wait(timeout=30)
        finally:
            if p.poll() is None:
                os.killpg(p.pid, signal.SIGKILL)
                p.wait()
        assert cancelled and rc != 0
        assert any("FROZEN_VISUAL_COMMIT_ADVANCED" in line for line in lines), lines[-20:]
        assert any('"prepared": 12' in line for line in lines), lines[-20:]
        assert git(origin, "rev-parse", "main") == VISUAL
        print("FROZEN_CANCELLED_FIRST_ATTEMPT_SECONDS", round(time.monotonic() - start, 2), flush=True)
        # A new runner, no old worktree/candidate, same existing writer and
        # fresh current main. This models the independent completion wakeup.
        start = time.monotonic()
        git(tmp, "clone", "--shared", str(origin), str(recovery))
        env["LITE_FROZEN_UTC"] = "2026-12-12T16:36:20+00:00"
        subprocess.run(["bash", "scripts/persist_deep_lite.sh"], cwd=recovery,
                       env=env, check=True, timeout=600)
        elapsed = time.monotonic() - start
        after = git(origin, "rev-parse", "main")
        assert git(origin, "rev-parse", after + "^1") == VISUAL
        changed = git(origin, "diff", "--name-only", VISUAL, after).splitlines()
        ready = [path for path in changed if path.startswith(INBOX + "/ready_") and path.endswith(".work")]
        assert len(ready) == 1 and set(changed) == {WORK, ready[0]}, changed
        doc = json.loads(git(origin, "show", after + ":" + WORK))
        reservation = json.loads(git(origin, "show", after + ":" + ready[0]))
        assert ids(doc) == ids(reservation) == EXPECTED
        assert reservation["reserved_batch"]["source_pin"] == VISUAL
        assert reservation["reserved_batch"]["target_count"] == 12
        assert manifest(reservation) == reservation["manual_manifest_id"]
        assert manifest(doc) == doc["manual_manifest_id"]
        assert git(origin, "rev-parse", VISUAL + ":data/production/visual/current.json") == git(
            origin, "rev-parse", after + ":data/production/visual/current.json")
        print("FROZEN_RECOVERY_COLD_SECONDS", round(elapsed, 2),
              "EXISTING_WRITER_BUDGET_SECONDS", 720, "PREPARED", len(doc["items"]),
              "BLOCKED", len(doc["blocked"]), "RESERVED", len(reservation["items"]), flush=True)
        assert elapsed < 600, "insufficient existing writer runtime headroom"


if __name__ == "__main__":
    run()

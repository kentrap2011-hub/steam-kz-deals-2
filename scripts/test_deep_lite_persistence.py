"""Disposable Git regression for Deep Lite's actual non-force writer.

The fixture implements only deterministic input/output transport. Existing
test_deep_lite.py separately exercises the real semantic acceptance rules.
"""
import json
import os
from pathlib import Path
import subprocess
import shutil
import sys
import tempfile
import unittest

WRITER = Path(__file__).with_name("persist_deep_lite.sh").resolve()
HANDOFF = Path(__file__).with_name("pre_ai_deep_lite_handoff.py").resolve()
FIXTURE = '''import json, sys
from pathlib import Path

def read(name, default):
    p = Path(name)
    return json.loads(p.read_text()) if p.exists() else default

def write(name, value):
    p = Path(name)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(value, sort_keys=True) + "\\n")

source = read("source.json", [])
state = read("data/cache/deep_lite_state.json", [])
work = "data/production/pre_ai/deep_lite_work.json"
if sys.argv[1] == "--live-build":
    write(work, [n for n in source if n not in state])
else:
    accepted, duplicate = [], []
    for path in sorted(Path("data/ai_inbox/deep_lite/results").glob("*.json")):
        n = json.loads(path.read_text())
        if n in state:
            duplicate.append(n)
        elif n in source:
            state.append(n)
            accepted.append(n)
        else:
            raise ValueError("unexpected fixture input")
        path.unlink()
    write("data/cache/deep_lite_state.json", state)
    write(work, [n for n in source if n not in state])
    write("data/cache/deep_lite_ingest_report.json", {"accepted": accepted, "duplicate": duplicate})
'''


class PersistenceTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.origin = self.root / "origin.git"
        self.worker = self.root / "worker"
        self.other = self.root / "other"
        self.run_cmd(self.root, "git", "init", "--bare", "--initial-branch=main", str(self.origin))
        self.run_cmd(self.root, "git", "clone", str(self.origin), str(self.worker))
        self.identity(self.worker)
        self.put(self.worker, "config/deep_lite_contract.json",
                 json.dumps({"contract": "DEEP-LITE-V1", "status": "production_active", "active": True}))
        self.put(self.worker, "source.json", "[1,2,9]")
        self.put(self.worker, "scripts/ingest_deep_lite.py", FIXTURE)
        self.put(self.worker, "data/cache/deep_lite_state.json", "[]")
        self.put(self.worker, "data/ai_inbox/deep_lite/results/batch.json", "1")
        self.git(self.worker, "add", ".")
        self.git(self.worker, "commit", "-m", "initial")
        self.git(self.worker, "push", "origin", "HEAD:main")
        self.run_cmd(self.root, "git", "clone", str(self.origin), str(self.other))
        self.identity(self.other)
        self.counter = self.root / "attempts"
        self.counter.write_text("0")

    def run_cmd(self, cwd, *args, check=True, env=None):
        p = subprocess.run(args, cwd=cwd, text=True, stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, env=env)
        if check and p.returncode:
            self.fail(f"{args} failed: {p.stdout}")
        return p

    def git(self, cwd, *args):
        return self.run_cmd(cwd, "git", *args).stdout.strip()

    def identity(self, cwd):
        self.git(cwd, "config", "user.name", "fixture")
        self.git(cwd, "config", "user.email", "fixture@example.invalid")

    def put(self, cwd, path, value):
        file = cwd / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(value)

    def hook(self, *, every=False, duplicate=False, reject=False):
        # pre-push executes after Git selected the remote base and before sending.
        # The competing clone moves real main during this window.
        script = self.worker / ".git/hooks/pre-push"
        script.write_text(
            "#!/usr/bin/env python3\n"
            "import json, os, subprocess\nfrom pathlib import Path\n"
            f"count = Path({str(self.counter)!r})\n"
            f"other = Path({str(self.other)!r})\n"
            "n = int(count.read_text()) + 1\ncount.write_text(str(n))\n"
            f"if {reject!r}: raise SystemExit(1)\n"
            f"if n == 1 or {every!r}:\n"
            "    env = dict(os.environ)\n"
            "    for key in ('GIT_DIR','GIT_WORK_TREE','GIT_INDEX_FILE','GIT_PREFIX','GIT_COMMON_DIR'):\n"
            "        env.pop(key, None)\n"
            "    def git(*args): subprocess.run(['git', *args], cwd=other, env=env, check=True)\n"
            "    git('pull', '--ff-only')\n"
            "    (other / 'source.json').write_text(json.dumps([1,2,9,10+n]))\n"
            f"    (other / 'data/cache/deep_lite_state.json').write_text(json.dumps([9,1] if {duplicate!r} else [9]))\n"
            "    git('add', '.')\n    git('commit', '-m', 'concurrent canonical update')\n"
            "    git('push', 'origin', 'HEAD:main')\n"
        )
        script.chmod(0o755)

    def invoke(self, *args, check=True, env=None):
        return self.run_cmd(self.worker, "bash", str(WRITER), *args, check=check, env=env)

    def remote(self, path):
        return json.loads(self.git(self.origin, "show", f"main:{path}"))

    def test_recomputes_after_real_non_fast_forward(self):
        self.hook()
        result = self.invoke()
        self.assertIn("main advanced; rebuilding", result.stdout)
        self.assertEqual(self.counter.read_text(), "2")
        self.assertEqual(self.remote("data/cache/deep_lite_state.json"), [9, 1])
        self.assertEqual(self.remote("data/production/pre_ai/deep_lite_work.json"), [2, 11])
        self.assertEqual(self.remote("data/cache/deep_lite_ingest_report.json"),
                         {"accepted": [1], "duplicate": []})
        before = self.git(self.origin, "rev-parse", "main")
        self.invoke()  # No new work, no extra commit or report overwrite.
        self.assertEqual(self.git(self.origin, "rev-parse", "main"), before)
        self.assertEqual(self.counter.read_text(), "2")
        self.assertEqual(self.git(self.worker, "status", "--porcelain"), "")

    def test_concurrent_acceptance_is_not_duplicated(self):
        self.hook(duplicate=True)
        self.invoke()
        self.assertEqual(self.remote("data/cache/deep_lite_state.json"), [9, 1])
        self.assertEqual(self.remote("data/cache/deep_lite_ingest_report.json"),
                         {"accepted": [], "duplicate": [1]})

    def test_three_conflicts_stop_without_losing_pending_result(self):
        self.hook(every=True)
        result = self.invoke(check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("failed after 3 attempts", result.stdout)
        self.assertEqual(self.counter.read_text(), "3")
        self.assertEqual(self.remote("data/cache/deep_lite_state.json"), [9])
        self.assertEqual(self.remote("data/ai_inbox/deep_lite/results/batch.json"), 1)
        self.assertEqual(self.remote("source.json"), [1,2,9,13])

    def test_reviewed_prune_requires_pause_and_stops_on_concurrent_main(self):
        plan = self.root / "plan.json"
        plan.write_text("{}")
        self.hook()
        env = dict(os.environ)
        env.pop("DEEP_LITE_PRUNE_DELIVERY_PAUSED", None)
        denied = self.invoke("--prune-plan", str(plan), check=False, env=env)
        self.assertNotEqual(denied.returncode, 0)
        self.assertIn("operator must pause", denied.stdout)
        self.assertEqual(self.counter.read_text(), "0")
        env["DEEP_LITE_PRUNE_DELIVERY_PAUSED"] = "1"
        conflict = self.invoke("--prune-plan", str(plan), check=False, env=env)
        self.assertNotEqual(conflict.returncode, 0)
        self.assertIn("obtain fresh reviewed plan", conflict.stdout)
        self.assertEqual(self.counter.read_text(), "1")
        self.assertEqual(self.remote("data/ai_inbox/deep_lite/results/batch.json"), 1)
        self.assertEqual(self.remote("data/cache/deep_lite_state.json"), [9])
        self.assertEqual(self.git(self.worker, "status", "--porcelain"), "")

    def test_non_conflict_push_failure_is_not_retried(self):
        self.hook(reject=True)
        result = self.invoke(check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("without a concurrent main update", result.stdout)
        self.assertEqual(self.counter.read_text(), "1")
        self.assertEqual(self.remote("data/ai_inbox/deep_lite/results/batch.json"), 1)

    def test_published_witness_survives_cancel_and_duplicate_completion(self):
        base = self.git(self.worker, "rev-parse", "HEAD")
        self.git(self.worker, "config", "user.email", "steam-kz-bot@users.noreply.github.com")
        env = dict(os.environ, GITHUB_RUN_ID="12345", GITHUB_RUN_ATTEMPT="2",
                   UPSTREAM_RUN_ID="12345", UPSTREAM_RUN_ATTEMPT="2", UPSTREAM_HEAD_SHA=base)
        env.pop("GITHUB_OUTPUT", None)
        self.put(self.worker, "source.json", "[1,2,9,12]")
        self.git(self.worker, "add", "source.json")
        self.git(self.worker, "commit", "-m", "atomic input")
        self.run_cmd(self.worker, sys.executable, str(HANDOFF), "record", env=env)
        # A local witness is not durable delivery: verify from a separate clone.
        self.assertIn("published=false", self.run_cmd(
            self.other, sys.executable, str(HANDOFF), "published", env=env).stdout)
        self.git(self.worker, "push", "origin", "HEAD:main")
        self.git(self.other, "pull", "--ff-only")
        self.assertIn("published=true", self.run_cmd(
            self.other, sys.executable, str(HANDOFF), "published", env=env).stdout)
        wrong = dict(env, UPSTREAM_RUN_ATTEMPT="1")
        self.assertIn("published=false", self.run_cmd(
            self.other, sys.executable, str(HANDOFF), "published", env=wrong).stdout)
        # No inline refresh: independent completion route runs existing writer.
        self.run_cmd(self.other, "bash", str(WRITER))
        self.assertEqual(self.remote("data/production/pre_ai/deep_lite_work.json"), [2,9,12])
        self.assertEqual(self.remote("data/cache/deep_lite_state.json"), [1])
        before = self.git(self.origin, "rev-parse", "main")
        self.run_cmd(self.other, "bash", str(WRITER))
        self.assertEqual(self.git(self.origin, "rev-parse", "main"), before)

    def test_transport_error_after_server_acceptance_does_not_repeat(self):
        real_git = shutil.which("git")
        wrapper = self.root / "git"
        wrapper.write_text(
            "#!/usr/bin/env python3\n"
            "import subprocess, sys\n"
            f"p = subprocess.run([{real_git!r}, *sys.argv[1:]])\n"
            "if p.returncode == 0 and sys.argv[-3:] == ['push','origin','HEAD:refs/heads/main']:\n"
            "    raise SystemExit(1)\n"
            "raise SystemExit(p.returncode)\n"
        )
        wrapper.chmod(0o755)
        result = self.invoke(env=dict(os.environ, PATH=str(self.root) + os.pathsep + os.environ["PATH"]))
        self.assertIn("transaction confirmed on remote", result.stdout)
        self.assertEqual(self.remote("data/cache/deep_lite_state.json"), [1])
        self.assertEqual(self.remote("data/cache/deep_lite_ingest_report.json"),
                         {"accepted": [1], "duplicate": []})


if __name__ == "__main__":
    unittest.main(verbosity=2)

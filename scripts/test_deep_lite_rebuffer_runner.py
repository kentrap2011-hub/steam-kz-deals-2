"""Real Git integration of the one-off orchestration (stubbed semantic writer).
No production data, credentials, or network beyond a temporary local bare Git.
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

RUNNER = Path(__file__).with_name("run_deep_lite_rebuffer_once_20261230.sh")
INBOX = "data/ai_inbox/deep_lite/results/ready.work"
STUB_PREVIEW = """import json, os, subprocess
from pathlib import Path
def git(*a):
    return subprocess.check_output(["git", *a], text=True).strip()
base=git("rev-parse","HEAD")
with open(Path(os.environ["RUNNER_TEMP"])/"preview","a") as f: f.write(base+"\\n")
flag=Path(os.environ["RUNNER_TEMP"])/"preview-advanced"
if os.environ.get("TEST_MODE")=="preview_drift" and not flag.exists():
    flag.touch()
    peer=Path(os.environ["PEER"])
    with (peer/"site.txt").open("a") as f: f.write("preview race")
    git("-C",str(peer),"add",".")
    git("-C",str(peer),"commit","-m","parallel preview")
    git("-C",str(peer),"push","origin","main")
print(json.dumps({"base":base}))
"""
STUB_GUARD = """import json, os, sys, subprocess
from pathlib import Path
mode=sys.argv[1]
if mode=="manifests":
    print("old")
else:
    plan=json.loads(Path(sys.argv[2]).read_text())
    assert plan["base"]==sys.argv[3]
    assert subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()==plan["base"] or mode=="readback"
    if mode=="readback":
        assert sys.argv[4]=="--tip"
        assert subprocess.check_output(["git","show",sys.argv[5]+":data/ai_inbox/deep_lite/results/ready.work"],text=True)=="migrated"
        print("READBACK_OK")
        if os.environ.get("TEST_MODE")=="readback_fail": raise SystemExit(1)
"""
STUB_WRITER = """#!/usr/bin/env bash
set -euo pipefail
test "$1" = --prune-plan
test "$(python -c 'import json,sys; print(json.load(open(sys.argv[1]))["base"])' "$2")" = "$(git rev-parse HEAD)"
echo writer >> "$RUNNER_TEMP/writes"
if [[ ! -e "$RUNNER_TEMP/advanced" ]]; then
  touch "$RUNNER_TEMP/advanced"
  case "$TEST_MODE" in
    drift|protected|transient)
      git -C "$PEER" pull --ff-only origin main
      if [[ "$TEST_MODE" == drift ]]; then
        echo unrelated >> "$PEER/site.txt"
      else
        echo other > "$PEER/data/ai_inbox/deep_lite/results/ready.work"
      fi
      git -C "$PEER" add .
      git -C "$PEER" commit -m parallel
      if [[ "$TEST_MODE" == transient ]]; then
        printf original > "$PEER/data/ai_inbox/deep_lite/results/ready.work"
        git -C "$PEER" add .
        git -C "$PEER" commit -m revert
      fi
      git -C "$PEER" push origin main
      exit 1
      ;;
    failure) exit 1 ;;
  esac
fi
printf migrated > data/ai_inbox/deep_lite/results/ready.work
git add .
git commit -m migration
git push origin HEAD:main
if [[ "$TEST_MODE" == ambiguous ]]; then exit 1; fi
"""

def git(path, *args):
    return subprocess.check_output(["git", "-C", str(path), *args], stderr=subprocess.STDOUT, text=True).strip()


class RebufferRunner(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.origin, self.repo, self.peer, self.scratch = (root / x for x in ("origin", "repo", "peer", "scratch"))
        self.origin.mkdir()
        self.repo.mkdir()
        self.scratch.mkdir()
        git(self.origin, "init", "--bare", "--initial-branch=main")
        git(self.repo, "init", "--initial-branch=main")
        self.config(self.repo)
        (self.repo/"scripts").mkdir()
        shutil.copyfile(RUNNER, self.repo/"scripts"/RUNNER.name)
        (self.repo/"scripts/ingest_deep_lite.py").write_text(STUB_PREVIEW)
        (self.repo/"scripts/deep_lite_rebuffer_once_20261230.py").write_text(STUB_GUARD)
        (self.repo/"scripts/persist_deep_lite.sh").write_text(STUB_WRITER)
        path=self.repo/INBOX
        path.parent.mkdir(parents=True)
        path.write_text("original")
        (self.repo/"site.txt").write_text("initial")
        git(self.repo,"add",".")
        git(self.repo,"commit","-m","reviewed event")
        self.event=git(self.repo,"rev-parse","HEAD")
        git(self.repo,"remote","add","origin",str(self.origin))
        git(self.repo,"push","-u","origin","main")
        git(root,"clone",str(self.origin),str(self.peer))
        self.config(self.peer)
        git(self.repo,"checkout","--detach",self.event)

    def config(self, path):
        git(path,"config","user.name","test")
        git(path,"config","user.email","test@example.invalid")

    def advance(self, path="site.txt"):
        with (self.peer/path).open("a") as f: f.write(" advance")
        git(self.peer,"add",".")
        git(self.peer,"commit","-m","advance before job starts")
        git(self.peer,"push","origin","main")
        return git(self.peer,"rev-parse","HEAD")

    def execute(self, mode="normal"):
        env={**os.environ,"GITHUB_SHA":self.event,"RUNNER_TEMP":str(self.scratch),
             "DEEP_LITE_PRUNE_DELIVERY_PAUSED":"1","TEST_MODE":mode,"PEER":str(self.peer)}
        return subprocess.run(["bash","scripts/"+RUNNER.name],cwd=self.repo,env=env,
                              capture_output=True,text=True)

    def count(self, name):
        p=self.scratch/name
        return len(p.read_text().splitlines()) if p.exists() else 0

    def test_event_stale_uses_fresh_main(self):
        current=self.advance()
        r=self.execute()
        self.assertEqual(r.returncode,0,r.stderr+r.stdout)
        self.assertEqual((self.scratch/"preview").read_text().strip(),current)
        self.assertEqual(self.count("writes"),1)
        self.assertIn("READBACK_OK",r.stdout)

    def test_preview_race_never_passes_stale_plan_to_writer(self):
        r=self.execute("preview_drift")
        self.assertEqual(r.returncode,0,r.stderr+r.stdout)
        self.assertEqual(self.count("preview"),2)
        self.assertEqual(self.count("writes"),1)
        self.assertIn("READBACK_OK",r.stdout)

    def test_unrelated_writer_race_regenerates_exact_plan(self):
        r=self.execute("drift")
        self.assertEqual(r.returncode,0,r.stderr+r.stdout)
        pins=(self.scratch/"preview").read_text().splitlines()
        self.assertEqual(len(set(pins)),2)
        self.assertEqual(self.count("writes"),2)
        self.assertIn("READBACK_OK",r.stdout)

    def test_protected_write_prevents_retry(self):
        r=self.execute("protected")
        self.assertNotEqual(r.returncode,0,r.stdout)
        self.assertEqual(self.count("writes"),1)

    def test_transient_protected_write_prevents_retry(self):
        r=self.execute("transient")
        self.assertNotEqual(r.returncode,0,r.stdout)
        self.assertEqual(self.count("writes"),1)

    def test_no_drift_failure_not_retried(self):
        r=self.execute("failure")
        self.assertNotEqual(r.returncode,0)
        self.assertEqual(self.count("writes"),1)

    def test_ambiguous_success_not_retried(self):
        r=self.execute("ambiguous")
        self.assertNotEqual(r.returncode,0)
        self.assertEqual(self.count("writes"),1)
        self.assertEqual(git(self.origin,"show","main:"+INBOX),"migrated")

    def test_readback_failure_not_retried(self):
        r=self.execute("readback_fail")
        self.assertNotEqual(r.returncode,0)
        self.assertEqual(self.count("writes"),1)

    def test_changed_reviewed_code_fails_closed(self):
        self.advance("scripts/ingest_deep_lite.py")
        r=self.execute()
        self.assertNotEqual(r.returncode,0)
        self.assertEqual(self.count("preview"),0)
        self.assertEqual(self.count("writes"),0)


if __name__=="__main__":
    unittest.main(verbosity=2)

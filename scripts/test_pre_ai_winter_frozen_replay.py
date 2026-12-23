#!/usr/bin/env python3
"""PR-only frozen replay of the actual winter post-commercial pre-AI stages."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import pstats
import subprocess
import sys
import tempfile
import time

from test_full_visual_build_rehearsal import CLOCK, FROZEN_CLOCK, local_environment

PIN = "eca227f288ddf57dea78decff720bb06a8106c99"
STAMP = "2026-12-21T20:51:14+00:00"
SOURCES = ("scripts/build_dossier_v3_manual_work.py", "scripts/build_progressive_pass2_work.py")
STAGES = (
    ("prepare", "build_taste_steam_review_dossier_work.py"),
    ("reconcile", "ingest_taste_steam_review_dossier_inbox.py", "--reconcile-nonfatal"),
    ("group_validation", "taste_steam_review_dossier_parallel_validation.py"),
    ("manual", "build_dossier_v3_manual_work.py"),
    ("pass2", "build_progressive_pass2_work.py"),
)
OUTPUTS = (
    "taste_steam_review_dossier_work.json",
    "dossier_v3_manual_work.json",
    "dossier_v3_manual_external_eligibility.json",
    "progressive_pass2_work.json",
)

def git(root, *args, env):
    return subprocess.check_output(["git", *args], cwd=root, env=env, text=True).strip()

def run(mode, out):
    out.mkdir(parents=True, exist_ok=True)
    checkout = Path.cwd()
    env = local_environment()
    for key in ("GITHUB_TOKEN", "GH_TOKEN", "GITHUB_EVENT_PATH"):
        env.pop(key, None)
    env.update(PYTHONHASHSEED="0", GIT_AUTHOR_DATE=STAMP, GIT_COMMITTER_DATE=STAMP)
    tested = git(checkout, "rev-parse", "HEAD", env=env)
    with tempfile.TemporaryDirectory(prefix="pre-ai-winter-frozen-") as directory:
        root = Path(directory)
        work = root / "work"
        clock = root / "clock"
        clock.mkdir()
        (clock / "sitecustomize.py").write_text(FROZEN_CLOCK.replace(CLOCK, STAMP), encoding="utf-8")
        env["PYTHONPATH"] = str(clock)
        subprocess.run(["git", "worktree", "add", "--detach", str(work), PIN],
                       cwd=checkout, env=env, check=True)
        try:
            assert git(work, "rev-parse", "HEAD", env=env) == PIN
            assert git(work, "rev-parse", "--is-shallow-repository", env=env) == "false"
            tree = git(work, "rev-parse", "HEAD:data", env=env)
            if mode.startswith("scoped"):
                subprocess.run(["git", "restore", "--source", tested, "--", *SOURCES],
                               cwd=work, env=env, check=True)
            result = {"mode": mode, "tested": tested, "source": PIN, "data_tree": tree,
                      "clock": STAMP, "timings": {}, "profiles": {}, "outputs": {}}
            for stage, script, *args in STAGES:
                command = [sys.executable]
                prof = out / (stage + ".prof")
                if mode.endswith("profile") and stage in ("manual", "pass2"):
                    command += ["-m", "cProfile", "-o", str(prof)]
                command += ["scripts/" + script, *args]
                print("WINTER_REPLAY_STAGE", mode, stage, flush=True)
                start = time.monotonic()
                subprocess.run(command, cwd=work, env=env, check=True)
                result["timings"][stage] = round(time.monotonic() - start, 3)
                print("WINTER_REPLAY_SECONDS", stage, result["timings"][stage], flush=True)
                if prof.exists():
                    stats = pstats.Stats(str(prof))
                    top = sorted(stats.stats.items(), key=lambda p:p[1][3], reverse=True)
                    result["profiles"][stage] = [
                        {"function": f"{Path(k[0]).name}:{k[1]}:{k[2]}",
                         "calls": v[1], "self": round(v[2], 3), "cumulative": round(v[3], 3)}
                        for k,v in top[:80]]
                    print("WINTER_REPLAY_PROFILE", stage, json.dumps(result["profiles"][stage]), flush=True)
                (out / "result.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
            assert git(work, "rev-parse", "HEAD", env=env) == PIN
            folder = work / "data/production/pre_ai"
            for name in OUTPUTS:
                raw = (folder / name).read_bytes()
                result["outputs"][name] = hashlib.sha256(raw).hexdigest()
            manifest = json.loads((folder / OUTPUTS[0]).read_bytes())
            projection = json.loads((folder / OUTPUTS[1]).read_bytes())
            pass2 = json.loads((folder / OUTPUTS[3]).read_bytes())
            result.update(required=projection["source_required_count"],
                          source_queue=manifest["source_queue_sha256"], snapshot=manifest["snapshot_id"],
                          manual_counts=projection["counts"], pass2_scope=pass2["scope"])
            assert result["required"] == 4954, result["required"]
            assert result["source_queue"] == "599acbdcbca5ae36b6acbf64a5291e27bf337174cf95379dd28c916c913bed0b"
            (out / "result.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
            print("WINTER_REPLAY_COMPLETE", json.dumps(result, sort_keys=True), flush=True)
        finally:
            subprocess.run(["git", "worktree", "remove", "--force", str(work)],
                           cwd=checkout, env=env, check=True)

def compare(folder):
    results = {mode: json.loads((folder / ("winter-" + mode) / "result.json").read_bytes())
               for mode in ("baseline", "scoped", "baseline-profile", "scoped-profile")}
    baseline = results["baseline"]
    for mode, value in results.items():
        for key in ("tested", "source", "data_tree", "clock", "outputs", "required",
                    "source_queue", "snapshot", "manual_counts", "pass2_scope"):
            assert value[key] == baseline[key], (mode, key)
    before = sum(baseline["timings"][s] for s in ("manual", "pass2"))
    after = sum(results["scoped"]["timings"][s] for s in ("manual", "pass2"))
    print("WINTER_REPLAY_PARITY", json.dumps({"before":before,"after":after,
           "saved":before-after,"digests":baseline["outputs"]}), flush=True)
    assert after < before, "candidate did not accelerate frozen projections"

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("baseline","scoped","baseline-profile","scoped-profile","compare"))
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    if args.mode == "compare":
        compare(args.out.resolve())
    else:
        run(args.mode, args.out.resolve())

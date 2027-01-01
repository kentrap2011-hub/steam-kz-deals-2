#!/usr/bin/env python3
"""Read-only pinned incident rehearsal; candidate/baseline differ by one source edit."""
import ast
from datetime import datetime, timedelta, timezone
from functools import lru_cache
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
from test_pre_ai_winter_frozen_replay import INPUTS, STAGES, OUTPUTS

BASE = "548b3154d4b5ed628691f11792db877292e72b1b"
PATH = "scripts/bundle_member_analysis.py"
CASES = {**{("winter-" + k): (v[0], v[1], "pre-ai") for k, v in INPUTS.items()},
         "jan1": (BASE, "2026-12-31T20:53:13+00:00", "pre-ai"),
         "postmerge-visual": ("0916a9a4151ebe984cff8ccadaf3d4eefc7c98c4",
                              "2026-12-31T16:02:54+00:00", "visual"),
         "pre1035-visual": ("cb048ee258205ae5d6965bf4ee8e3b015719e834",
                            "2026-12-31T16:02:54+00:00", "visual")}
BEFORE = "    result = {}\n    for appid, member in members.items():\n        evidence = member.get(\"offer_observations\") or {}\n        current = {}\n        for key, row in evidence.items():\n            stamp = model.timestamp(row.get(\"observed_at_utc\"))\n            end = model.timestamp(row.get(\"end_utc\"))\n            if (model.canonical_key(key) and stamp and stamp <= now\n                    and now - stamp <= timedelta(hours=30)\n                    and (not row.get(\"end_utc\") or (end and end > now))):\n                current[key] = row"
AFTER = "    # A collection repeats the very same offer observation for many AppIDs.\n    # Cache only the pure predicate, within this call and its exact clock.\n    # Every row is still visited; no member or historical proof is skipped.\n    maximum_age = timedelta(hours=30)\n\n    @lru_cache(maxsize=8192)\n    def eligible(key, observed, expires):\n        stamp = model.timestamp(observed)\n        end = model.timestamp(expires)\n        return (model.canonical_key(key) and stamp and stamp <= now\n                and now - stamp <= maximum_age\n                and (not expires or (end and end > now)))\n\n    result = {}\n    for appid, member in members.items():\n        evidence = member.get(\"offer_observations\") or {}\n        current = {}\n        for key, row in evidence.items():\n            observed = row.get(\"observed_at_utc\")\n            expires = row.get(\"end_utc\")\n            # Do not cache unexpected types, including unhashable malformed\n            # input: run the same predicate and preserve its failure mode.\n            check = (eligible if type(key) is str\n                     and (type(observed) is str or observed is None)\n                     and (type(expires) is str or expires is None)\n                     else eligible.__wrapped__)\n            if check(key, observed, expires):\n                current[key] = row"

def git(root, env, *args):
    return subprocess.check_output(["git", *args], cwd=root, env=env, text=True).strip()

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def verify_live_members_fixture(old_source, new_source):
    import purchase_offer_model_v3_shadow as model

    def reader(source):
        node = next(n for n in ast.parse(source).body
                    if isinstance(n, ast.FunctionDef) and n.name == "live_members")
        env = dict(model=model, timedelta=timedelta, lru_cache=lru_cache)
        exec(compile(ast.Module(body=[node], type_ignores=[]), "<live_members>", "exec"), env)
        return env["live_members"]

    old, new = reader(old_source), reader(new_source)
    now = datetime(2027, 1, 1, tzinfo=timezone.utc)
    rows = [{"observed_at_utc": (now - timedelta(hours=i)).isoformat(),
             "end_utc": (now + timedelta(hours=j)).isoformat()}
            for i in (0, 10, 17, 18, 19, 29, 30, 31, -1) for j in (-1, 0, 1, 10)]
    rows += [{"observed_at_utc": "bad", "end_utc": None}]
    rows += [{"observed_at_utc": now.isoformat(), "end_utc": end}
             for end in (None, [], {}, True, 0, "bad")]
    members = {str(i): {"offer_observations": {
        "Sub_" + str(k): rows[(i+k) % len(rows)] for k in range(1, 11)}}
        for i in range(100)}
    for at in (now, now + timedelta(hours=1), now + timedelta(hours=31)):
        assert old(members, at) == new(members, at)
    # Preserve the original failure behavior rather than normalize bad facts.
    for bad in ({"1": {"offer_observations": {"Sub_1": None}}},
                {"1": {"offer_observations": {"Sub_²": rows[0]}}}):
        errors = []
        for fn in (old, new):
            try:
                fn(bad, now)
            except Exception as exc:
                errors.append((type(exc), str(exc)))
        assert len(errors) == 2 and errors[0] == errors[1], errors

def run(case, mode, out):
    pin, stamp, kind = CASES[case]
    checkout = Path.cwd()
    out.mkdir(parents=True, exist_ok=True)
    env = local_environment()
    for key in ("GITHUB_TOKEN", "GH_TOKEN", "GITHUB_EVENT_PATH"):
        env.pop(key, None)
    env.update(PYTHONHASHSEED="0", GIT_AUTHOR_DATE=stamp, GIT_COMMITTER_DATE=stamp,
               FORCE_VISUAL_BUILD="1")
    tested = git(checkout, env, "rev-parse", "HEAD")
    source = subprocess.check_output(["git", "show", BASE + ":" + PATH],
                                     cwd=checkout, env=env, text=True)
    projection = "scripts/progressive_personalization.py"
    assert (checkout / projection).read_bytes() == subprocess.check_output(
        ["git", "show", BASE + ":" + projection], cwd=checkout, env=env), "bound projection must remain exact"
    assert source.count(BEFORE) == 1
    candidate_source = (checkout / PATH).read_text()
    assert candidate_source == source.replace(BEFORE, AFTER), "unexpected candidate source delta"
    verify_live_members_fixture(source, candidate_source)
    with tempfile.TemporaryDirectory(prefix="jan1-frozen-") as directory:
        root = Path(directory)
        work = root / "work"
        clock = root / "clock"
        clock.mkdir()
        (clock / "sitecustomize.py").write_text(FROZEN_CLOCK.replace(CLOCK, stamp))
        env["PYTHONPATH"] = str(clock)
        subprocess.run(["git", "worktree", "add", "--detach", str(work), pin],
                       cwd=checkout, env=env, check=True)
        try:
            assert git(work, env, "rev-parse", "HEAD") == pin
            assert git(work, env, "rev-parse", "--is-shallow-repository") == "false"
            path = work / PATH
            original = path.read_text()
            # The winter pins predate the 30h policy; apply only the exact
            # performance edit, retaining each historical 18h freshness gate.
            winter = case.startswith("winter-")
            old_block = BEFORE.replace("hours=30", "hours=18") if winter else BEFORE
            new_block = AFTER.replace("hours=30", "hours=18") if winter else AFTER
            assert original.count(old_block) == 1, (case, "unexpected historical source")
            patched = original.replace(old_block, new_block)
            verify_live_members_fixture(original, patched)
            if mode == "candidate":
                path.write_text(patched)
            result = {"case": case, "mode": mode, "tested": tested, "pin": pin,
                      "clock": stamp, "tree": git(work, env, "rev-parse", "HEAD:data"),
                      "timing": {}, "outputs": {}}
            def stage(name, script, *args):
                cmd = [sys.executable]
                if mode == "profile":
                    cmd += ["-m", "cProfile", "-o", str(out / (name + ".prof"))]
                start = time.monotonic()
                subprocess.run([*cmd, "scripts/" + script, *args], cwd=work, env=env, check=True)
                result["timing"][name] = time.monotonic() - start
                print("JAN1_STAGE", case, mode, name, result["timing"][name], flush=True)
                if mode == "profile":
                    stats = pstats.Stats(str(out / (name + ".prof")))
                    top = sorted(stats.stats.items(), key=lambda p:p[1][3], reverse=True)
                    print("JAN1_PROFILE", name, json.dumps([
                        [Path(k[0]).name, k[1], k[2], v[1], v[2], v[3]] for k,v in top[:60]]), flush=True)
            if kind == "pre-ai":
                stage("pass1", "build_progressive_pass1_work.py")
                for name, script, *args in STAGES:
                    stage(name, script, *args)
                folder = work / "data/production/pre_ai"
                for name in ("progressive_pass1_work.json", *OUTPUTS):
                    result["outputs"][name] = digest(folder / name)
                manifest = json.loads((folder / OUTPUTS[0]).read_bytes())
                manual = json.loads((folder / OUTPUTS[1]).read_bytes())
                result["scope"] = {"required": manifest["prepared_required_count"],
                    "queue": manifest["source_queue_sha256"], "snapshot": manifest["snapshot_id"],
                    "work": manual["work_count"], "counts": manual["counts"],
                    "selectivity": manual.get("bundle_work_selectivity")}
                if case == "jan1":
                    assert result["scope"]["required"] == 4904
                    assert result["scope"]["queue"] == "c3f3ab502d4096cc6fe8b0a1f902fa64be76c41166bb2ba1b118f6dcc3bcd819"
                    assert result["scope"]["work"] == 1290, result["scope"]
                    assert result["scope"]["selectivity"]["deferred_pending_count"] == 1670
            else:
                stage("visual", "normalize_visual_media_urls.py", "--build-first")
                stage("isolate", "isolate_site_publication_defects.py", "data/production/visual/current.json")
                stage("status", "build_site_status_verified.py")
                stage("cards", "validate_card_explanations.py", "data/production/visual/current.json", "30")
                stage("giveaway", "validate_giveaway_visual_payload.py", "data/production/visual/current.json")
                stage("ru", "validate_russian_descriptions.py", "data/production/visual/current.json", "--allow-untranslated")
                stage("review", "build_ranking_review.py")
                stage("lookup", "build_ranking_lookup.py")
                for name in ("visual/current.json", "site/current_status.json", "visual/ranking_review.jsonl",
                             "site/publication_quarantine.json"):
                    result["outputs"][name] = digest(work / "data/production" / name)
                for file in sorted((work / "data/production/visual/ranking_lookup").rglob("*")):
                    if file.is_file():
                        result["outputs"][str(file.relative_to(work))] = digest(file)
            assert git(work, env, "rev-parse", "HEAD") == pin
            (out / "result.json").write_text(json.dumps(result, indent=2))
            print("JAN1_REPLAY_RESULT", json.dumps(result, sort_keys=True), flush=True)
        finally:
            subprocess.run(["git", "worktree", "remove", "--force", str(work)],
                           cwd=checkout, env=env, check=True)

def compare(folder):
    baselines = {}
    for case in CASES:
        baseline, candidate = [json.loads((folder / (case + "-" + mode) / "result.json").read_text())
                               for mode in ("baseline", "candidate")]
        baselines[case] = baseline
        for key in ("case", "tested", "pin", "clock", "tree", "outputs"):
            assert baseline[key] == candidate[key], (case, key)
        assert baseline.get("scope") == candidate.get("scope"), (case, "scope")
        print("JAN1_EXACT_PARITY", case, json.dumps({"baseline": baseline["timing"],
             "candidate": candidate["timing"], "digests": candidate["outputs"]}), flush=True)
        if case == "jan1":
            assert candidate["timing"]["pass1"] < baseline["timing"]["pass1"], "no measured PASS1 gain"
        if case == "postmerge-visual":
            assert sum(candidate["timing"].values()) <= 420, "visual core still exceeds unchanged budget"

    before, after = baselines["pre1035-visual"], baselines["postmerge-visual"]
    assert before["tree"] == after["tree"], "PR1035 comparison input data changed"
    print("PR1035_VISUAL_SAME_DATA_TIMING", json.dumps({"before": before["timing"], "after": after["timing"]}), flush=True)

if __name__ == "__main__":
    if sys.argv[1] == "compare":
        compare(Path(sys.argv[2]))
    else:
        run(sys.argv[1], sys.argv[2], Path(sys.argv[3]).resolve())

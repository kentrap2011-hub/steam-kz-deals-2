#!/usr/bin/env python3
"""Paired read-only incident replay; no live collection, push or dispatch."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time

from test_full_visual_build_rehearsal import CLOCK, FROZEN_CLOCK, local_environment
from test_pre_ai_winter_frozen_replay import STAGES, OUTPUTS

CASES = {
    "nightly": ("9ca2bfd033eef8f6bea52e08c57ddd1f370ec38b", "2027-01-01T20:52:50+00:00", "pre"),
    "manual": ("870fa8669756ea33d403b2f6848cc7b3c6e0c1a2", "2027-01-01T10:41:26+00:00", "pre"),
    "visual": ("e12791b478d498539f42ee0cde73a1cbc8cae0ba", "2027-01-01T18:43:45+00:00", "visual"),
}
PATCH = ("scripts/dossier_review_category.py", "scripts/taste_steam_review_dossier_strict.py",
         "scripts/dossier_v3_canonical.py", "scripts/deep_lite_last_accepted.py")
VISUAL = "data/production/visual/current.json"
VISUAL_STAGES = (
    ("visual", "normalize_visual_media_urls.py", "--build-first"),
    ("isolate", "isolate_site_publication_defects.py", VISUAL),
    ("status", "build_site_status_verified.py"),
    ("cards", "validate_card_explanations.py", VISUAL, "30"),
    ("giveaway", "validate_giveaway_visual_payload.py", VISUAL),
    ("ru", "validate_russian_descriptions.py", VISUAL, "--allow-untranslated"),
    ("review", "build_ranking_review.py"),
    ("lookup", "build_ranking_lookup.py"),
)


def run(case, out):
    checkout = Path.cwd().resolve()
    pin, stamp, kind = CASES[case]
    env = local_environment()
    for key in ("GH_TOKEN", "GITHUB_TOKEN", "GITHUB_EVENT_PATH"):
        env.pop(key, None)
    env.update(PYTHONHASHSEED="0", FORCE_VISUAL_BUILD="1")
    def git(work, *args):
        return subprocess.check_output(["git", *args], cwd=work, env=env)
    assert git(checkout, "rev-parse", "--is-shallow-repository").strip() == b"false"
    tested = git(checkout, "rev-parse", "HEAD").decode().strip()
    out.mkdir(parents=True, exist_ok=True)
    results = {}
    with tempfile.TemporaryDirectory(prefix="recurring-pre-ai-") as temp:
        temp = Path(temp)
        clock = temp / "clock"
        clock.mkdir()
        (clock / "sitecustomize.py").write_text(FROZEN_CLOCK.replace(CLOCK, stamp))
        env["PYTHONPATH"] = str(clock)
        for mode in ("baseline", "candidate"):
            work = temp / mode
            subprocess.run(["git", "worktree", "add", "--detach", str(work), pin],
                           cwd=checkout, env=env, check=True)
            try:
                if mode == "candidate":
                    for path in PATCH:
                        # Candidate source is exact committed HEAD. Require the
                        # baseline code on both immutable inputs to match main.
                        assert (work / path).read_bytes() == git(checkout, "show", CASES['nightly'][0] + ':' + path)
                        (work / path).write_bytes(git(checkout, "show", tested + ':' + path))
                times = {}
                stages = (("pass1", "build_progressive_pass1_work.py"), *STAGES) if kind == "pre" else VISUAL_STAGES
                for name, script, *args in stages:
                    start = time.monotonic()
                    subprocess.run([sys.executable, "scripts/" + script, *args], cwd=work, env=env, check=True)
                    times[name] = time.monotonic() - start
                    print("RECURRING_STAGE", case, mode, name, times[name], flush=True)
                names = git(work, "ls-files", "-m", "-d", "-o", "--exclude-standard", "-z", "--", "data").split(b"\0")
                required = (["data/production/pre_ai/" + p for p in ("progressive_pass1_work.json", *OUTPUTS)]
                            if kind == "pre" else [VISUAL, "data/production/site/current_status.json",
                                "data/production/site/publication_quarantine.json", "data/production/visual/ranking_review.jsonl"])
                assert all((work / p).is_file() for p in required)
                paths = sorted(set(required) | {p.decode() for p in names if p})
                digests = {p: hashlib.sha256((work / p).read_bytes()).hexdigest()
                           if (work / p).is_file() else None for p in paths}
                results[mode] = {"case": case, "mode": mode, "pin": pin, "tested": tested,
                                 "clock": stamp, "seconds": times, "outputs": digests}
                (out / (case + '-' + mode + '.json')).write_text(json.dumps(results[mode], indent=2))
            finally:
                subprocess.run(["git", "worktree", "remove", "--force", str(work)],
                               cwd=checkout, env=env, check=True)
        assert results['baseline']['outputs'] == results['candidate']['outputs'], "changed production bytes"
        before, after = (sum(results[m]['seconds'].values()) for m in ('baseline', 'candidate'))
        print("RECURRING_PARITY", json.dumps({"case": case, "pin": pin, "tested": tested,
            "files": len(results['baseline']['outputs']), "before": before, "after": after,
            "visual_core_margin": 420 - after if kind == 'visual' else None}), flush=True)
        if kind == "visual":
            assert after < 420, "candidate exceeded unchanged visual core budget"


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('case', choices=CASES)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    run(args.case, args.out.resolve())

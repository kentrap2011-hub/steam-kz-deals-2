#!/usr/bin/env python3
"""Read-only pinned incident rehearsal of the exact scoped performance edits."""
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

CONTINUITY_PAIRS = [["def continuous_bundle_relevance(appid, accepted_at, current, archive, now):","def continuous_bundle_relevance(appid, accepted_at, current, archive, now):\n    return _continuous_bundle_relevance(appid, accepted_at, current, archive, now)\n\n\ndef _continuous_bundle_relevance(appid, accepted_at, current, archive, now, *, _live_member=None):"],["    current = live_members(current, now).get(appid)","    current = (live_members(current, now).get(appid) if _live_member is None\n               else _live_member(appid, now))"],["def current_relevance_proof(appid, accepted_at, source, now, *, head=None):\n    \"\"\"Reconstruct positive continuity from prior canonical work snapshots.\"\"\"","def current_relevance_proof(appid, accepted_at, source, now, *, head=None):\n    \"\"\"Reconstruct positive continuity from prior canonical work snapshots.\"\"\"\n    return _current_relevance_proof(appid, accepted_at, source, now, head=head)\n\n\ndef current_relevance_reader(source):\n    \"\"\"One read-only selection over an independent canonical member snapshot.\n\n    Parse every offer observation once. Only pure, clock-independent facts\n    are shared; each App still proves current liveness at its actual clock,\n    historical observation continuity, and immutable Git provenance.\n    Noncanonical inputs retain the original independent full-reader path.\n    \"\"\"\n    from copy import deepcopy\n    members = source.get(\"analysis_bundle_members\") or {}\n    if type(members) is not dict:\n        return lambda appid, accepted_at, now: current_relevance_proof(appid, accepted_at, source, now)\n    parsed = {}\n    try:\n        for member_id, member in members.items():\n            if type(member_id) is not str or type(member) is not dict:\n                raise TypeError(\"noncanonical member\")\n            rows = member.get(\"offer_observations\") or {}\n            if type(rows) is not dict:\n                raise TypeError(\"noncanonical observations\")\n            facts = []\n            for key, row in rows.items():\n                if type(key) is not str or type(row) is not dict:\n                    raise TypeError(\"noncanonical observation\")\n                observed, expires = row.get(\"observed_at_utc\"), row.get(\"end_utc\")\n                if ((observed is not None and type(observed) is not str)\n                        or (expires is not None and type(expires) is not str)):\n                    raise TypeError(\"noncanonical timestamp\")\n                stamp, end = model.timestamp(observed), model.timestamp(expires)\n                facts.append((key, model.canonical_key(key), stamp, end, expires))\n            parsed[member_id] = tuple(facts)\n        # The selection never modifies source, and the independent copy\n        # prevents mutable aliases from changing an already parsed snapshot.\n        snapshot = deepcopy(members)\n    except (ValueError, KeyError, TypeError, OSError):\n        return lambda appid, accepted_at, now: current_relevance_proof(appid, accepted_at, source, now)\n\n    maximum_age = timedelta(hours=30)\n    def live_member(appid, now):\n        if not isinstance(now, datetime) or now.tzinfo is not timezone.utc:\n            return live_members(snapshot, now).get(appid)\n        member = snapshot.get(appid)\n        if member is None:\n            return None\n        current = {}\n        for key, valid, stamp, end, expires in parsed.get(appid, ()):\n            if (valid and stamp and stamp <= now and now - stamp <= maximum_age\n                    and (not expires or (end and end > now))):\n                current[key] = member[\"offer_observations\"][key]\n        if not current:\n            return None\n        return {**member, \"offer_ids\": sorted(current), \"offer_observations\": current}\n\n    def read(appid, accepted_at, now):\n        return _current_relevance_proof(appid, accepted_at,\n            {\"analysis_bundle_members\": snapshot}, now, _live_member=live_member)\n    return read\n\n\ndef _current_relevance_proof(appid, accepted_at, source, now, *, head=None, _live_member=None):"],["        return continuous_bundle_relevance(appid, accepted, source[\"analysis_bundle_members\"], history, now)","        if _live_member is None:\n            return continuous_bundle_relevance(appid, accepted, source[\"analysis_bundle_members\"], history, now)\n        return _continuous_bundle_relevance(appid, accepted, source[\"analysis_bundle_members\"], history, now,\n                                            _live_member=_live_member)"]]
DEEP_PATH = "scripts/deep_lite.py"
# Independently verified git blob identities of the exact pinned source and
# the exact source patch, not a mutable or ignored output field.
VISUAL_HELPER_BLOBS = {
    "pre1035-visual": ("04ab9018643950ec39346d3bd5b82d8bb6ccc812",
                       "40a0df488522c95467b051bcdf645ee8f789f71e"),
    "postmerge-visual": ("22e7a4c1bffd7b4e22b7ac5241204c88825f0e10",
                          "0823557db6c0ab94642d4bfd4fdebab43ecfdcd8"),
}
VISUAL_OUTPUT = "visual/current.json"
VISUAL_HELPER_KEY = "deep_lite_helper_blob_sha"
DEEP_PAIRS = [["    history = None\n    history_loaded = False\n    out = {}\n    for item in items:","    history = None\n    history_loaded = False\n    bundle_reader = None\n    out = {}\n    for item in items:"],["                    from bundle_member_analysis import current_relevance_proof\n                    bundle_proof = current_relevance_proof(prior[\"appid\"], prior[\"accepted_at_utc\"],\n                                                          source, at or datetime.now(timezone.utc))","                    if bundle_reader is None:\n                        from bundle_member_analysis import current_relevance_reader\n                        bundle_reader = current_relevance_reader(source)\n                    bundle_proof = bundle_reader(prior[\"appid\"], prior[\"accepted_at_utc\"],\n                                                 at or datetime.now(timezone.utc))"]]

def patch_exact(source, pairs, *, winter=False):
    for old, new in pairs:
        if winter:
            old = old.replace("hours=30", "hours=18")
            new = new.replace("hours=30", "hours=18")
        assert source.count(old) == 1, ("unexpected exact replay source", old[:100])
        source = source.replace(old, new)
    return source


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

def verify_continuity_fixture(old_source, new_source):
    from types import SimpleNamespace
    import purchase_offer_model_v3_shadow as model

    now = datetime(2027, 1, 1, 8, tzinfo=timezone.utc)
    accepted = datetime(2026, 12, 31, 9, tzinfo=timezone.utc)
    yesterday = datetime(2026, 12, 31, tzinfo=timezone.utc)
    today = datetime(2027, 1, 1, tzinfo=timezone.utc)
    end = datetime(2027, 1, 2, tzinfo=timezone.utc)
    def member(stamp, until=end):
        return {"title": "game", "offer_observations": {"Bundle_1": {
            "observed_at_utc": stamp.isoformat(),
            "end_utc": until.isoformat() if until else None}}}
    archive = [(yesterday, {"1": member(yesterday), "2": member(yesterday)})]
    def namespace(source):
        names = {"live_members", "continuous_bundle_relevance", "_continuous_bundle_relevance",
                 "current_relevance_proof", "_current_relevance_proof", "current_relevance_reader"}
        nodes = [n for n in ast.parse(source).body
                 if isinstance(n, ast.FunctionDef) and n.name in names]
        fake_git = SimpleNamespace(check_output=lambda *a, **k: "a"*40,
                                   CalledProcessError=subprocess.CalledProcessError)
        env = dict(model=model, timedelta=timedelta, datetime=datetime, timezone=timezone,
                   lru_cache=lru_cache, Path=Path, __file__=__file__, subprocess=fake_git,
                   committed_relevance_history=lambda *a: archive)
        exec(compile(ast.Module(body=nodes, type_ignores=[]), "<relevance>", "exec"), env)
        return env
    old, new = namespace(old_source), namespace(new_source)
    good = {"1": member(today), "2": member(today)}
    for members in (good, {**good, "2": member(today, None)},
                    {**good, "9": {"offer_observations": {"Sub_²": {
                        "observed_at_utc": today.isoformat(), "end_utc": end.isoformat()}}}},
                    {**good, "9": {"offer_observations": {"Sub_3": None}}}):
        source = {"analysis_bundle_members": members}
        reader = new["current_relevance_reader"](source)
        def outcome(fn):
            try:
                return ("result", fn())
            except Exception as exc:
                return ("error", type(exc), str(exc))
        for at in (now, today + timedelta(hours=18), today + timedelta(hours=30), end):
            for appid in ("1", "2", "missing"):
                a = outcome(lambda: old["current_relevance_proof"](appid, accepted.isoformat(), source, at))
                b = outcome(lambda: reader(appid, accepted.isoformat(), at))
                assert a == b, (appid, at, a, b)
                if members is good and appid == "1" and at == now:
                    assert a[0] == "result" and a[1] is not None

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
    assert candidate_source == patch_exact(source, [(BEFORE, AFTER), *CONTINUITY_PAIRS]), "unexpected candidate source delta"
    deep_source = subprocess.check_output(["git", "show", BASE + ":" + DEEP_PATH],
                                          cwd=checkout, env=env, text=True)
    assert (checkout / DEEP_PATH).read_text() == patch_exact(deep_source, DEEP_PAIRS)
    verify_live_members_fixture(source, candidate_source)
    verify_continuity_fixture(source, candidate_source)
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
            patched = patch_exact(original, [(BEFORE, AFTER), *CONTINUITY_PAIRS], winter=winter)
            deep_path = work / DEEP_PATH
            deep_patched = patch_exact(deep_path.read_text(), DEEP_PAIRS)
            verify_live_members_fixture(original, patched)
            verify_continuity_fixture(original, patched)
            if mode in ("candidate", "profile-candidate"):
                path.write_text(patched)
                deep_path.write_text(deep_patched)
            result = {"case": case, "mode": mode, "tested": tested, "pin": pin,
                      "clock": stamp, "tree": git(work, env, "rev-parse", "HEAD:data"),
                      "timing": {}, "outputs": {}}
            def stage(name, script, *args):
                cmd = [sys.executable]
                if mode in ("profile", "profile-candidate"):
                    cmd += ["-m", "cProfile", "-o", str(out / (name + ".prof"))]
                start = time.monotonic()
                subprocess.run([*cmd, "scripts/" + script, *args], cwd=work, env=env, check=True)
                result["timing"][name] = time.monotonic() - start
                print("JAN1_STAGE", case, mode, name, result["timing"][name], flush=True)
                if mode in ("profile", "profile-candidate"):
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
                # Prove the recorded lineage against the exact Git blob of
                # the working-tree helper, itself pinned to the reviewed edit.
                expected_blob = VISUAL_HELPER_BLOBS[case][int(mode in ("candidate", "profile-candidate"))]
                actual_blob = git(work, env, "hash-object", DEEP_PATH)
                raw_visual = (work / "data/production" / VISUAL_OUTPUT).read_bytes()
                recorded_blob = json.loads(raw_visual)["production_contract"][VISUAL_HELPER_KEY]
                assert actual_blob == recorded_blob == expected_blob, (case, mode, "helper provenance")
                result["visual_helper_blob_sha"] = actual_blob
                # Exact payload retained only inside the paired runner, never uploaded.
                if mode in ("baseline", "candidate", "baseline-repeat"):
                    (out / "visual-inspect.json").write_bytes(raw_visual)
                for file in sorted((work / "data/production/visual/ranking_lookup").rglob("*")):
                    if file.is_file():
                        result["outputs"][str(file.relative_to(work))] = digest(file)
            assert git(work, env, "rev-parse", "HEAD") == pin
            (out / "result.json").write_text(json.dumps(result, indent=2))
            print("JAN1_REPLAY_RESULT", json.dumps(result, sort_keys=True), flush=True)
        finally:
            subprocess.run(["git", "worktree", "remove", "--force", str(work)],
                           cwd=checkout, env=env, check=True)

def expected_visual_bytes(case, baseline_raw):
    """Transform exactly the one required source-lineage field, never content."""
    old, new = VISUAL_HELPER_BLOBS[case]
    assert json.loads(baseline_raw)["production_contract"][VISUAL_HELPER_KEY] == old
    def token(blob):
        return (json.dumps(VISUAL_HELPER_KEY) + ":" + json.dumps(blob)).encode()
    assert baseline_raw.count(token(old)) == 1, (case, "expected exactly one bound lineage token")
    expected = baseline_raw.replace(token(old), token(new), 1)
    assert json.loads(expected)["production_contract"][VISUAL_HELPER_KEY] == new
    return expected


def diagnose_visual(folder):
    """Report differences, not content; exact byte parity remains mandatory."""
    def inspect(a_path, b_path):
        a_raw, b_raw = a_path.read_bytes(), b_path.read_bytes()
        a, b = json.loads(a_raw), json.loads(b_raw)
        def canon(value):
            return json.dumps(value, ensure_ascii=False, sort_keys=True,
                              separators=(",", ":"), allow_nan=False)
        def sha(value):
            return hashlib.sha256(canon(value).encode()).hexdigest()
        changes = []
        def record(path, kind, a, b):
            if len(changes) < 80:
                changes.append({"path": path, "kind": kind,
                                "left_type": type(a).__name__, "right_type": type(b).__name__,
                                "left_sha256": sha(a), "right_sha256": sha(b)})
        def walk(a, b, path):
            if len(changes) >= 80:
                return
            if type(a) is not type(b):
                record(path, "type", a, b)
            elif isinstance(a, dict):
                if list(a) != list(b):
                    record(path, "object-key-order-or-membership", list(a), list(b))
                for k in sorted(a.keys() | b.keys()):
                    child = path + [k]
                    if k not in a:
                        record(child, "added", None, b[k])
                    elif k not in b:
                        record(child, "removed", a[k], None)
                    else:
                        walk(a[k], b[k], child)
            elif isinstance(a, list):
                if len(a) != len(b):
                    record(path, "list-length", len(a), len(b))
                for i, (x, y) in enumerate(zip(a, b)):
                    walk(x, y, path + [i])
            elif canon(a) != canon(b):
                record(path, "value", a, b)
        walk(a, b, [])
        first = next((i for i, (x, y) in enumerate(zip(a_raw, b_raw)) if x != y),
                     min(len(a_raw), len(b_raw))) if a_raw != b_raw else None
        return {"exact_bytes_equal": a_raw == b_raw,
                "canonical_json_equal": sha(a) == sha(b),
                "left_raw_sha256": hashlib.sha256(a_raw).hexdigest(),
                "right_raw_sha256": hashlib.sha256(b_raw).hexdigest(),
                "first_differing_byte": first, "differences": changes,
                "difference_limit_reached": len(changes) >= 80}
    baseline = folder / "jan1-baseline" / "visual-inspect.json"
    candidate = folder / "jan1-candidate" / "visual-inspect.json"
    repeat = folder / "jan1-baseline-repeat" / "visual-inspect.json"
    report = {"baseline_vs_candidate": inspect(baseline, candidate)}
    baseline_result = json.loads((baseline.parent / "result.json").read_bytes())
    candidate_result = json.loads((candidate.parent / "result.json").read_bytes())
    case = baseline_result["case"]
    assert candidate_result["case"] == case and case in VISUAL_HELPER_BLOBS
    old, new = VISUAL_HELPER_BLOBS[case]
    assert baseline_result["visual_helper_blob_sha"] == old
    assert candidate_result["visual_helper_blob_sha"] == new
    assert report["baseline_vs_candidate"]["left_raw_sha256"] == baseline_result["outputs"][VISUAL_OUTPUT]
    assert report["baseline_vs_candidate"]["right_raw_sha256"] == candidate_result["outputs"][VISUAL_OUTPUT]
    expected = expected_visual_bytes(case, baseline.read_bytes())
    report["exact_expected_visual"] = {
        "baseline_helper_blob_sha": old, "candidate_helper_blob_sha": new,
        "expected_candidate_sha256": hashlib.sha256(expected).hexdigest(),
        "candidate_equals_exact_expected_bytes": expected == candidate.read_bytes(),
    }
    if repeat.is_file():
        report["baseline_vs_baseline_repeat"] = inspect(baseline, repeat)
        report["baseline_repeat_vs_candidate"] = inspect(repeat, candidate)
    (folder / "jan1-candidate" / "visual-diagnostic.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2))
    print("JAN1_VISUAL_DIAGNOSTIC", json.dumps(report, ensure_ascii=False), flush=True)

def compare(folder):
    baselines = {}
    failures = []
    for case in CASES:
        baseline, candidate = [json.loads((folder / (case + "-" + mode) / "result.json").read_text())
                               for mode in ("baseline", "candidate")]
        baselines[case] = baseline
        for key in ("case", "tested", "pin", "clock", "tree"):
            if baseline[key] != candidate[key]:
                failures.append((case, key))
        expected_outputs = dict(baseline["outputs"])
        if case in VISUAL_HELPER_BLOBS:
            old, new = VISUAL_HELPER_BLOBS[case]
            diagnostic = json.loads((folder / (case + "-candidate") / "visual-diagnostic.json").read_text())
            lineage = diagnostic["exact_expected_visual"]
            raw = diagnostic["baseline_vs_candidate"]
            if not (baseline["visual_helper_blob_sha"] == lineage["baseline_helper_blob_sha"] == old
                    and candidate["visual_helper_blob_sha"] == lineage["candidate_helper_blob_sha"] == new
                    and raw["left_raw_sha256"] == baseline["outputs"][VISUAL_OUTPUT]
                    and raw["right_raw_sha256"] == candidate["outputs"][VISUAL_OUTPUT]
                    and lineage["candidate_equals_exact_expected_bytes"] is True
                    and diagnostic["baseline_vs_baseline_repeat"]["exact_bytes_equal"] is True
                    and diagnostic["baseline_vs_baseline_repeat"]["left_raw_sha256"] == baseline["outputs"][VISUAL_OUTPUT]
                    and diagnostic["baseline_vs_baseline_repeat"]["right_raw_sha256"] == baseline["outputs"][VISUAL_OUTPUT]):
                failures.append((case, "exact visual lineage transition or repeat"))
            expected_outputs[VISUAL_OUTPUT] = lineage["expected_candidate_sha256"]
        if expected_outputs != candidate["outputs"]:
            failures.append((case, "outputs"))
        if baseline.get("scope") != candidate.get("scope"):
            failures.append((case, "scope"))
        print("JAN1_COMPARISON", case, json.dumps({"exact_parity": not any(f[0] == case for f in failures),
             "baseline": baseline["timing"],
             "candidate": candidate["timing"], "digests": candidate["outputs"]}), flush=True)
        if case == "jan1":
            if not candidate["timing"]["pass1"] < baseline["timing"]["pass1"]:
                failures.append((case, "no measured PASS1 gain"))
        if case == "postmerge-visual":
            if sum(candidate["timing"].values()) > 420:
                failures.append((case, "visual core still exceeds unchanged budget"))

    before, after = baselines["pre1035-visual"], baselines["postmerge-visual"]
    if before["tree"] != after["tree"]:
        failures.append(("PR1035", "comparison input data changed"))
    print("PR1035_VISUAL_SAME_DATA_TIMING", json.dumps({"before": before["timing"], "after": after["timing"]}), flush=True)
    assert not failures, failures

if __name__ == "__main__":
    if sys.argv[1] == "compare":
        compare(Path(sys.argv[2]))
    elif sys.argv[1] == "diagnose":
        diagnose_visual(Path(sys.argv[2]).resolve())
    else:
        run(sys.argv[1], sys.argv[2], Path(sys.argv[3]).resolve())

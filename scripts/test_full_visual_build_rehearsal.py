#!/usr/bin/env python3
"""Task-scoped PR proof: run the real full-build shell blocks against LOCAL Git.

The remote is a disposable bare repository sharing only object storage with the
runner checkout. No production push, dispatch, Pages publication or credentials.
Frozen runs use the exact incident Git inputs and clock, with mutable optional
HTTP reads disabled identically; immutable pinned GitHub reads remain available.
Current runs use actual clock and ordinary read-only network behavior.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time

INCIDENT = "23ae56fd7b28726de5328f9d4610543f33c51b4e"
CLOCK = "2026-12-12T06:42:11+00:00"
WORKFLOW = ".github/workflows/build-daily-visual-payload.yml"
VISUAL = "data/production/visual/current.json"
STATUS = "data/production/site/current_status.json"
QUARANTINE = "data/production/site/publication_quarantine.json"
RUNTIME = (
    "scripts/build_final_visual_payload.py", "scripts/build_site_status.py",
    "scripts/build_site_status_verified.py", "scripts/deep_lite.py",
    "scripts/dossier_v3_canonical.py", "scripts/grounded_negative_visual.py",
    "scripts/normalize_visual_media_urls.py", "scripts/site_v3_statistics.py",
    "scripts/deep_lite_last_accepted.py", "scripts/bundle_member_analysis.py",
    WORKFLOW,
)
RECEIPT = Path("/tmp/visual-freshness-receipt.json")

# Dec15 incident: three immutable real input trees, same fixed clock.
# Diagnostic baseline modes use the existing isolated baseline job allowance,
# NOT the production budget or the optimized acceptance gate.
HISTORY_COMMON_CLOCK = "2026-12-14T20:30:24+00:00"
HISTORY_PINS = {
    "success": "709f2059835ed4fa599dd1ca59ad60d9ef3f35c3",
    "early": "776b5bedf616e825fa00423b352e3dfdf400e443",
    "incident": "eacab81682bc4c812e5a5795ca6ca5a92abeb327",
}
HISTORY_CASES = {
    f"history-{name}-{sample}": (pin, HISTORY_COMMON_CLOCK, sample == "profile")
    for name, pin in HISTORY_PINS.items() for sample in ("a", "b", "profile")
}
HISTORY_CASES["history-success-original"] = (
    HISTORY_PINS["success"], "2026-12-14T15:49:46+00:00", False)
HISTORY_CASES["history-early-original"] = (
    HISTORY_PINS["early"], "2026-12-14T18:50:33+00:00", False)

# Baselines already measured at exact diagnostic HEAD e701ef00 in
# run 49460790996. Do not spend every subsequent CI run recomputing them.
# Full comparison contains every offer/card, giveaway, status and quarantine,
# not a selected-field projection; original receipt/material checks stay live.
HISTORY_BASELINE_SHA256 = {
    "success": "f8cb5d1c4eef7db940abde1e49d544ae1143c788db69fe44ae6c279af7305977",
    "early": "f681f448f0bb6ea294329ce6f8bdf007da11f806ae58c1487de8e3d5e89343ef",
    "incident": "6c002a4d9b31efa5506478de2b8bbc65f7da154958a10d54dbdd7056fbd255ef",
}
HISTORY_OPTIMIZED = {
    f"history-opt-{name}-{sample}": name
    for name, samples in (("success", ("a",)), ("early", ("a",)),
                          ("incident", ("a", "b", "profile")))
    for sample in samples
}
for mode, name in HISTORY_OPTIMIZED.items():
    HISTORY_CASES[mode] = (HISTORY_PINS[name], HISTORY_COMMON_CLOCK, mode.endswith("-profile"))
HISTORY_RUNTIME = (
    "scripts/dossier_v3_canonical.py",
    "scripts/dossier_v3_batch_transport.py",
)
# #982 was a genuine policy change as well as a performance change. Compare
# both sides at the SAME immutable data tree and historical clock; the
# before/after policy delta is diagnostic, not an optimization-parity waiver.
POLICY_MERGE = "3b848e22e4c0fb78fefb96cc173ee4bfc552785a"
POLICY_CLOCK = "2026-12-14T15:49:46+00:00"
POLICY_CASES = {}
for version, pin in (("pre982", POLICY_MERGE + "^1"),
                     ("post982", POLICY_MERGE), ("current", POLICY_MERGE)):
    for sample in ("a", "b", "profile"):
        mode = f"history-policy-{version}-{sample}"
        POLICY_CASES[mode] = version
        HISTORY_CASES[mode] = (pin, POLICY_CLOCK, sample == "profile")

# Separate instrumented cold sample: no verdict/authority or validation
# changes. Its timings must never be mixed with uninstrumented samples.
HISTORY_PROFILE = r'''
import atexit
import cProfile
import json
import os
import pstats
import resource
import subprocess
import sys
from collections import Counter
from pathlib import Path

stage = Path(sys.argv[0]).name
if stage in {"normalize_visual_media_urls.py", "build_final_visual_payload.py",
             "build_site_status_verified.py", "build_site_status.py",
             "isolate_site_publication_defects.py"}:
    counters = Counter()
    git_commands = Counter()
    original_init = subprocess.Popen.__init__
    original_output = subprocess.check_output
    original_loads = json.loads
    git_verbs = {"show", "log", "cat-file", "rev-parse", "merge-base",
                 "ls-tree", "diff", "status", "hash-object", "rev-list"}

    def git_command(args):
        if not isinstance(args, (list, tuple)) or not args:
            return None
        if not isinstance(args[0], (str, bytes, os.PathLike)):
            return None
        if os.path.basename(os.fsdecode(args[0])) != "git":
            return None
        return next((str(x) for x in args[1:] if str(x) in git_verbs), "other")

    def count_popen(self, *args, **kwargs):
        verb = git_command(args[0] if args else kwargs.get("args"))
        if verb:
            git_commands[verb] += 1
        return original_init(self, *args, **kwargs)

    def count_output(*args, **kwargs):
        value = original_output(*args, **kwargs)
        if git_command(args[0] if args else kwargs.get("args")):
            counters["git_check_output_bytes" if isinstance(value, bytes)
                     else "git_check_output_chars"] += len(value)
        return value

    def count_loads(value, *args, **kwargs):
        counters["json_loads"] += 1
        if isinstance(value, (bytes, bytearray)):
            counters["json_input_bytes"] += len(value)
        elif isinstance(value, str):
            counters["json_input_chars"] += len(value)
        return original_loads(value, *args, **kwargs)

    subprocess.Popen.__init__ = count_popen
    subprocess.check_output = count_output
    json.loads = count_loads
    profile = cProfile.Profile()
    profile.enable()

    def save_history_profile():
        profile.disable()
        subprocess.Popen.__init__ = original_init
        subprocess.check_output = original_output
        json.loads = original_loads
        stats = pstats.Stats(profile)
        rows = [
            {"file": Path(filename).name, "line": line, "function": name,
             "primitive_calls": cc, "calls": nc, "self_seconds": tt,
             "cumulative_seconds": ct}
            for (filename, line, name), (cc, nc, tt, ct, callers) in stats.stats.items()
            if "/scripts/" in filename or filename.startswith("scripts/")
        ]
        rows.sort(key=lambda row: row["cumulative_seconds"], reverse=True)
        result = {
            "stage": stage, "pid": os.getpid(),
            "git_processes_by_command": dict(git_commands),
            "counts": dict(counters),
            "maxrss_self_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            "maxrss_children_kib": resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
            "profile_total_calls": stats.total_calls,
            "project_functions": rows,
        }
        directory = Path(os.environ["VISUAL_HISTORY_PROFILE_DIR"])
        path = directory / f"profile-{stage}-{os.getpid()}.json"
        path.write_text(json.dumps(result, sort_keys=True), encoding="utf-8")
        print("VISUAL_HISTORY_PROFILE", json.dumps({
            **result, "project_functions": rows[:20]
        }, sort_keys=True), flush=True)

    atexit.register(save_history_profile)
'''
FROZEN_CLOCK = r'''
import datetime as dt
import urllib.request
from urllib.error import URLError
from urllib.parse import urlsplit
import re

real_datetime = dt.datetime
clock = real_datetime.fromisoformat("2026-12-12T06:42:11+00:00")
class ClockMeta(type):
    def __instancecheck__(cls, obj):
        return isinstance(obj, real_datetime)
class FrozenDateTime(real_datetime, metaclass=ClockMeta):
    @classmethod
    def now(cls, tz=None):
        value = clock.astimezone(tz) if tz is not None else clock.replace(tzinfo=None)
        return cls.fromisoformat(value.isoformat())
    @classmethod
    def utcnow(cls):
        return cls.fromisoformat(clock.replace(tzinfo=None).isoformat())
dt.datetime = FrozenDateTime

real_urlopen = urllib.request.urlopen
def fixed_inputs(request, *args, **kwargs):
    url = request.full_url if hasattr(request, "full_url") else str(request)
    parsed = urlsplit(url)
    # Pinned profile blob/commit reads are immutable. Mutable Steam media and
    # other optional network inputs are absent in BOTH frozen comparisons.
    method = request.get_method() if hasattr(request, "get_method") else "GET"
    immutable = (
        parsed.scheme == "https" and
        (
            (parsed.netloc == "raw.githubusercontent.com" and
             re.match(r"^/kentrap2011-hub/stopgame-ratings-data/[0-9a-f]{40}/", parsed.path))
            or
            (parsed.netloc == "api.github.com" and
             parsed.path.startswith("/repos/kentrap2011-hub/stopgame-ratings-data/") and
             re.search(r"[0-9a-f]{40}", parsed.path + "?" + parsed.query))
        )
    )
    if method == "GET" and immutable:
        return real_urlopen(request, *args, **kwargs)
    raise URLError("frozen rehearsal: mutable optional HTTP unavailable")
urllib.request.urlopen = fixed_inputs
'''

def git(repo, *args, env=None):
    return subprocess.check_output(["git", *args], cwd=repo, text=True, env=env).strip()

def command(repo, *args, env=None):
    subprocess.run(args, cwd=repo, env=env, check=True)

def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))

def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
                    encoding="utf-8")

def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
        separators=(",", ":"), allow_nan=False).encode()).hexdigest()

def production_steps(workflow):
    """Read the exact existing final job run blocks; fail on unknown structure."""
    body = workflow.split("\n  build:\n", 1)[1]
    chunks = re.split(r"(?m)^      - name: ", body)[1:]
    steps = []
    for chunk in chunks:
        lines = chunk.splitlines()
        name = lines[0]
        if "        run: |" not in lines:
            assert name in {"Checkout current main", "Setup Python", "Upload visual freshness receipt"}, name
            continue
        index = lines.index("        run: |")
        assert all(not line or line.startswith("          ") for line in lines[index+1:]), name
        identifiers = [line.strip().split(": ", 1)[1] for line in lines[1:index]
                       if line.startswith("        id: ")]
        conditions = [line.strip()[4:] for line in lines[1:index]
                      if line.startswith("        if: ")]
        assert len(identifiers) <= 1 and len(conditions) <= 1, name
        steps.append((name, identifiers[0] if identifiers else None,
                      conditions[0] if conditions else None,
                      "\n".join(line[10:] for line in lines[index+1:]) + "\n"))
    assert steps[-1][0] == "Create durable visual freshness receipt"
    return steps

def should_run(name, condition, outputs):
    if condition is None or condition == "always()":
        return True
    if name == "Refresh missing or stale IGDB duration cache":
        assert condition == ">"
        assert outputs["duration_connectivity"]["status"] == "missing_credentials"
        return False
    if condition == "steps.history.outputs.ready == 'true'":
        return outputs["history"]["ready"] == "true"
    if condition == "steps.build.outputs.built == 'true'":
        return outputs["build"]["built"] == "true"
    if condition == "steps.build.outputs.built == 'true' || steps.duration.outputs.cache_changed == 'true'":
        return outputs["build"]["built"] == "true" or outputs.get("duration", {}).get("cache_changed") == "true"
    raise AssertionError(("unknown production condition", name, condition))

def local_environment():
    env = os.environ.copy()
    # Prevent any external Git transport or global push URL substitution.
    for key in list(env):
        if key.startswith(("GIT_CONFIG_KEY_", "GIT_CONFIG_VALUE_")) or key in {
            "GIT_CONFIG_COUNT", "GIT_CONFIG_PARAMETERS", "GIT_DIR", "GIT_WORK_TREE",
            "IGDB_CLIENT_ID", "IGDB_CLIENT_SECRET", "GIVEAWAY_VISUAL_REFRESH_ONLY",
            "COMMERCIAL_VISUAL_REFRESH_ONLY", "FORCE_VISUAL_BUILD", "PYTHONPATH",
        }:
            env.pop(key, None)
    env.update(GIT_ALLOW_PROTOCOL="file", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_CONFIG_SYSTEM=os.devnull, GIT_TERMINAL_PROMPT="0")
    return env

def run(mode, out):
    started = time.monotonic()
    checkout = Path.cwd().resolve()
    checkout_sha = git(checkout, "rev-parse", "HEAD")
    history_case = HISTORY_CASES.get(mode)
    frozen = mode.startswith("incident-") or history_case is not None
    history_optimized = mode in HISTORY_OPTIMIZED
    policy_case = POLICY_CASES.get(mode)
    policy_optimized = policy_case == "current"
    baseline = mode == "incident-baseline" or (history_case is not None and not (history_optimized or policy_optimized))
    source = history_case[0] if history_case else INCIDENT if frozen else checkout_sha
    source = git(checkout, "rev-parse", source)
    clock = history_case[1] if history_case else CLOCK
    instrumented = bool(history_case and history_case[2])
    env = local_environment()
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="visual-rehearsal-") as directory:
        root = Path(directory)
        remote = root / "remote.git"
        work = root / "work"
        command(checkout, "git", "clone", "--bare", "--shared", str(checkout), str(remote), env=env)
        git(remote, "update-ref", "refs/heads/main", source, env=env)
        git(remote, "symbolic-ref", "HEAD", "refs/heads/main", env=env)
        command(root, "git", "clone", "--shared", str(remote), str(work), env=env)
        assert git(work, "remote", "get-url", "--push", "origin", env=env) == str(remote)
        git(work, "config", "user.name", "isolated-rehearsal", env=env)
        git(work, "config", "user.email", "rehearsal@example.invalid", env=env)
        if frozen:
            env.update(GIT_AUTHOR_DATE=clock, GIT_COMMITTER_DATE=clock)
            clock_dir = root / "clock"
            clock_dir.mkdir()
            customization = FROZEN_CLOCK.replace(CLOCK, clock)
            if instrumented:
                customization += "\n" + HISTORY_PROFILE
                env["VISUAL_HISTORY_PROFILE_DIR"] = str(out)
            (clock_dir / "sitecustomize.py").write_text(customization, encoding="utf-8")
            env["PYTHONPATH"] = str(clock_dir)
        if frozen and not baseline:
            # Only the actual changed producer files, not newer main data or
            # historical semantic receipts, are overlaid on the incident.
            runtime = (("scripts", "config", "web", WORKFLOW) if policy_optimized
                       else HISTORY_RUNTIME if history_optimized else RUNTIME)
            git(work, "restore", "--source=" + checkout_sha, "--", *runtime, env=env)
            git(work, "add", "--", *runtime, env=env)
            git(work, "commit", "-m", "Isolated incident source optimization overlay", env=env)
            git(work, "push", "origin", "HEAD:main", env=env)
        prepared = git(work, "rev-parse", "HEAD", env=env)
        assert git(work, "rev-parse", "HEAD:data", env=env) == git(work, "rev-parse", source+":data", env=env)
        input_trees = {p: git(work, "rev-parse", "HEAD:"+p, env=env) for p in ("data", "config")}
        if policy_case:
            pre = git(work, "rev-parse", POLICY_MERGE+"^1:data", env=env)
            post = git(work, "rev-parse", POLICY_MERGE+":data", env=env)
            assert pre == post == input_trees["data"], "policy comparison data drift"
            print("VISUAL_POLICY_COMMON_INPUT", json.dumps({
                "version": policy_case, "source": source, "clock": clock,
                "data_tree": pre, "runtime": {p: git(work, "rev-parse", "HEAD:"+p, env=env)
                                            for p in ("scripts", "config", "web", WORKFLOW)}
            }, sort_keys=True), flush=True)
        if history_case:
            refs = {"success": HISTORY_PINS["success"], "early": HISTORY_PINS["early"],
                    "incident": HISTORY_PINS["incident"],
                    "pre982": "3b848e22e4c0fb78fefb96cc173ee4bfc552785a^1",
                    "post982": "3b848e22e4c0fb78fefb96cc173ee4bfc552785a",
                    "current": "2e5d35ccfec25a0a4c4be8551794409d12cbf420"}
            trees = {name: {p: git(work, "rev-parse", ref+":"+p, env=env)
                            for p in ("scripts", "config", "data")}
                     for name, ref in refs.items()}
            index = read_json(work/"data/production/shortlist/index.json")
            print("VISUAL_HISTORY_FIXED_INPUT", json.dumps({
                "mode": mode, "checkout": checkout_sha, "source": source,
                "clock": clock, "instrumented": instrumented, "trees": trees,
                "source_index_blob": git(work, "rev-parse", "HEAD:data/production/shortlist/index.json", env=env),
                "source_index_rows": index.get("item_count"),
                "native_observations": len(index.get("native_review_observations") or {}),
                "commit_depth": int(git(work, "rev-list", "--first-parent", "--count", source, env=env)),
            }, sort_keys=True), flush=True)
        # Never reuse stale temp outputs, even within a developer's local run.
        for p in (RECEIPT, Path("/tmp/visual-freshness-intent.json"),
                  Path("/tmp/full-visual-material-state.json"), Path("/tmp/history-ready")):
            p.unlink(missing_ok=True)
        outputs = {}
        timings = {}
        core_start = None
        shell_start = time.monotonic()
        for name, identifier, condition, shell in production_steps((work/WORKFLOW).read_text()):
            if not should_run(name, condition, outputs):
                print("REHEARSAL_SKIPPED", name, flush=True)
                continue
            if name == "Build and refresh canonical visual payload once":
                core_start = time.monotonic()
            output = root / "step-output"
            output.write_text("", encoding="utf-8")
            step_env = dict(env, GITHUB_OUTPUT=str(output),
                WORKFLOW_RUN_ID=os.environ.get("GITHUB_RUN_ID", "1"),
                WORKFLOW_RUN_ATTEMPT=os.environ.get("GITHUB_RUN_ATTEMPT", "1"),
                EVENT_NAME="pull_request", WORKFLOW_HEAD_SHA=checkout_sha,
                UPSTREAM_RUN_ID="", UPSTREAM_HEAD_SHA="",
                BUILD_REPORTED=outputs.get("build", {}).get("built", ""),
                PERSISTED=outputs.get("persist", {}).get("persisted", ""),
                HISTORY_READY=outputs.get("history", {}).get("ready", ""),
                PERSIST_REASON=outputs.get("persist", {}).get("reason", ""),
                DURATION_PRODUCTION_ENABLED=outputs.get("duration_connectivity", {}).get("production_enabled", ""),
                DURATION_CONNECTIVITY_STATUS=outputs.get("duration_connectivity", {}).get("status", ""))
            stamp = time.monotonic()
            print("REHEARSAL_STEP", mode, name, flush=True)
            command(work, "bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", shell, env=step_env)
            timings[name] = round(time.monotonic()-stamp, 3)
            print("REHEARSAL_STEP_SECONDS", name, timings[name], flush=True)
            if identifier:
                outputs[identifier] = dict(line.split("=", 1) for line in output.read_text().splitlines() if "=" in line)
        elapsed = time.monotonic()-shell_start
        assert core_start is not None
        assert outputs["history"]["ready"] == outputs["build"]["built"] == outputs["persist"]["persisted"] == "true", outputs
        receipt = read_json(RECEIPT)
        # A full *catalogue build* is not necessarily a fully fresh semantic
        # analysis. The canonical receipt contract deliberately distinguishes
        # these. Accept only the explicit, exact-bound deterministic refresh
        # when full freshness is not warranted; never allow a generic degraded
        # receipt, material drift, failed persistence or missing snapshot.
        assert receipt["freshness_scope"] == "full_visual", receipt
        fresh = receipt["fresh_build"] is True
        if fresh:
            assert receipt["outcome"] == "fresh_build" and receipt["full_visual_freshness"] is True
            witnessed_visual = receipt["produced_visual"]
        else:
            assert receipt["fresh_build"] is False
            assert receipt["outcome"] == "degraded/no_fresh_build"
            assert receipt["reason"] == "deterministic_refresh_preserved_semantic_history", receipt
            assert receipt["full_visual_freshness"] is False and receipt["produced_visual"] is None
            witnessed_visual = receipt["observed_visual"]
        assert isinstance(witnessed_visual, dict) and witnessed_visual.get("blob_sha")
        intent = receipt["intended_source_cycle"]
        assert intent.get("publication_snapshot_commit_sha") and intent.get("full_visual_material")
        local_tip = git(work, "rev-parse", "HEAD", env=env)
        assert git(remote, "rev-parse", "refs/heads/main", env=env) == local_tip
        assert git(work, "rev-parse", "HEAD:"+VISUAL, env=env) == git(work, "hash-object", VISUAL, env=env)
        assert git(work, "rev-parse", "HEAD:"+STATUS, env=env) == git(work, "hash-object", STATUS, env=env)
        # Exact staged local remote readback, not a claim of actual Pages publish.
        staged = root / "staged.json"
        staged.write_bytes(subprocess.check_output(["git", "show", "refs/heads/main:"+VISUAL], cwd=remote, env=env))
        verification = subprocess.check_output(
            ["python", "scripts/visual_freshness_receipt.py", "verify-receipt",
             "--receipt", str(RECEIPT), "--expected-run-id", str(receipt["workflow_run"]["id"]),
             "--staged-path", str(staged)], cwd=work, env=env, text=True)
        print(verification, flush=True)
        if fresh:
            assert "VISUAL_FRESHNESS=fresh scope=full_visual" in verification
        else:
            assert "VISUAL_FRESHNESS=degraded/no_fresh_build" in verification
            assert "material_binding=exact" in verification, verification
        assert witnessed_visual["blob_sha"] == git(work, "rev-parse", "HEAD:"+VISUAL, env=env)
        assert witnessed_visual["commit_sha"] == git(work, "log", "-1", "--format=%H", "--", VISUAL, env=env)
        visual = read_json(staged)
        status = read_json(work/STATUS)
        assert visual["purchase_v3_status"]["status"] == "available", visual["purchase_v3_status"]
        view = visual["purchase_v3_view"]
        assert len(view["catalog_items"]) == len(view["items"]) == len(visual["items"]) == 100
        assert not status["processing_status"].get("site_quarantine_category_counts", {}).get("card_binding")
        # Record whole authoritative paid and optional objects; no score or
        # semantic fields are dropped for the frozen parity comparison.
        comparison = {"offers": view["items"], "cards": view["catalog_items"],
                      "giveaways": visual["giveaways"], "site_processing": status["processing_status"],
                      "site_quarantine": status["publication_quarantine"],
                      "site_source_bindings": status["source_bindings"]}
        write_json(out/"comparison.json", comparison)
        write_json(out/"receipt.json", receipt)
        result = {"mode": mode, "checkout": checkout_sha, "input": source, "prepared": prepared,
                  "input_trees": input_trees, "clock": clock if frozen else None,
                  "mutable_http": "disabled" if frozen else "ordinary_read_only",
                  "shell_seconds": round(elapsed, 3),
                  "script_seconds": round(time.monotonic()-started, 3),
                  "steps": timings, "comparison_sha256": digest(comparison),
                  "persisted_commit": local_tip, "fresh_build": fresh,
                  "receipt_outcome": receipt["outcome"], "receipt_reason": receipt.get("reason"),
                  "exact_material_verified": True}
        if policy_case:
            result["policy_version"] = policy_case
            result["runtime_trees"] = {p: git(work, "rev-parse", prepared+":"+p, env=env)
                                       for p in ("scripts", "config", "web", WORKFLOW)}
        if history_case:
            import resource
            result["instrumented"] = instrumented
            result["maxrss_children_kib"] = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
            if instrumented:
                result["profile_files"] = sorted(p.name for p in out.glob("profile-*.json"))
                assert result["profile_files"], "No targeted Python process profile captured"
        write_json(out/"result.json", result)
        print("FULL_VISUAL_REHEARSAL_RESULT", json.dumps(result, sort_keys=True), flush=True)
        if history_optimized:
            expected = HISTORY_BASELINE_SHA256[HISTORY_OPTIMIZED[mode]]
            actual = result["comparison_sha256"]
            print("VISUAL_HISTORY_EXACT_PARITY", mode, actual, expected, flush=True)
            assert actual == expected, ("unapproved same-source output delta", mode, actual, expected)
        if not baseline and not instrumented:
            assert elapsed <= 420, ("no margin for full eight-minute job", elapsed)

def compare_lite_cards(before, after):
    """Exact card equality, except a proved obsolete V2 risk banner removal.

    Lite points consist only of the ordinal and wishlist. The old post-cap
    V2 rerank recreated an unsupported banner even after the Lite cleanup.
    Do not normalize risk fields globally or allow changes to accepted text,
    actual practical facts, ranks, prices, evidence or score components.
    """
    assert len(before) == len(after), "card count changed"
    removed = {}
    mismatches = []
    for old, new in zip(before, after):
        if old == new:
            continue
        banner = old.get("risk_status")
        breakdown = old.get("score_breakdown") or {}
        rank = old.get("practical_or_personal_risk_rank")
        if rank == 2:
            code, label = "serious_risk", "Серьёзный риск — влияет на рейтинг"
        elif rank == 0:
            code, label = "no_confirmed_risk", "Подтверждённых персональных рисков не найдено"
        else:
            code, label = None, None
        expected = {
            "code": code, "label": label, "affects_early_priority": False,
            "affects_score": rank == 2, "serious_rank": rank,
            "risk_level": old.get("risk_level") or ("unknown" if rank == 2 else "low"),
            "has_described_risk": False, "grounded_taste_negative_witness": False,
            "score_penalty": 0,
        }
        if (old.get("analysis_semantic_source") in {"deep_lite", "deep_lite_last_accepted"}
                and old.get("analysis_state") == "analyzed_fit"
                and rank in (0, 2)
                and (rank != 2 or old.get("risk_level") == "high")
                and not old.get("risks") and not old.get("risk_codes") and not old.get("risk_provenance")
                and (breakdown.get("precision") or {}).get("code") == "deep_lite_ordinal"
                and [part["id"] for part in breakdown.get("personal_components", [])] == ["taste", "wishlist"]
                and banner == expected and "risk_status" not in new
                and {k: v for k, v in old.items() if k != "risk_status"} == new):
            removed[code] = removed.get(code, 0) + 1
        else:
            mismatches.append({"id_before": old.get("id"), "id_after": new.get("id"),
                               "fields": sorted(k for k in old.keys() | new.keys()
                                                if k not in old or k not in new or old[k] != new[k])})
    print("FROZEN_LITE_CARD_DELTA", json.dumps({"obsolete_banners_removed": removed,
        "unapproved_card_differences": mismatches}, ensure_ascii=False), flush=True)
    return not mismatches


def test_card_comparator():
    import copy
    old = {"id": "game:1", "analysis_semantic_source": "deep_lite",
           "analysis_state": "analyzed_fit", "risk_level": "high",
           "practical_or_personal_risk_rank": 2, "cautions": ["Exact accepted negative"],
           "score_breakdown": {"precision": {"code": "deep_lite_ordinal"},
                               "personal_components": [{"id": "taste", "points": 44},
                                                       {"id": "wishlist", "points": 4}]},
           "risk_status": {"code": "serious_risk", "label": "Серьёзный риск — влияет на рейтинг",
                           "affects_early_priority": False, "affects_score": True,
                           "serious_rank": 2, "risk_level": "high", "has_described_risk": False,
                           "grounded_taste_negative_witness": False, "score_penalty": 0}}
    new = {k: copy.deepcopy(v) for k, v in old.items() if k != "risk_status"}
    assert compare_lite_cards([old], [new])
    assert not compare_lite_cards([old], [{**new, "cautions": ["changed"]}])
    changed = copy.deepcopy(new)
    changed["score_breakdown"]["personal_components"][0]["points"] += 1
    assert not compare_lite_cards([old], [changed])
    for key, value in (("grounded_taste_negative_witness", True), ("score_penalty", 2),
                       ("has_described_risk", True)):
        bound = copy.deepcopy(old)
        bound["risk_status"][key] = value
        assert not compare_lite_cards([bound], [new])
    bound = {**old, "analysis_semantic_source": "progressive_pass2"}
    assert not compare_lite_cards([bound], [{**new, "analysis_semantic_source": "progressive_pass2"}])
    assert not compare_lite_cards([old], [{**new, "risk_status": {}}])


def compare(root):
    test_card_comparator()
    results = {m: read_json(root/m/"result.json") for m in
               ("incident-baseline", "incident-optimized", "current-a", "current-b")}
    a, b = results["incident-baseline"], results["incident-optimized"]
    assert a["input"] == b["input"] == INCIDENT
    assert a["input_trees"] == b["input_trees"] and a["clock"] == b["clock"] == CLOCK
    before = read_json(root/"incident-baseline"/"comparison.json")
    after = read_json(root/"incident-optimized"/"comparison.json")
    assert before.keys() == after.keys()
    mismatches = [k for k in before if k != "cards" and before[k] != after[k]]
    if not compare_lite_cards(before["cards"], after["cards"]):
        mismatches.append("cards")
    print("FROZEN_INCIDENT_PARITY", json.dumps({"source": INCIDENT, "mismatches": mismatches,
        "baseline_seconds": a["shell_seconds"], "optimized_seconds": b["shell_seconds"]}), flush=True)
    assert not mismatches, ("frozen paid/semantic/optional parity mismatch", mismatches)
    x, y = results["current-a"], results["current-b"]
    assert x["input"] == y["input"] and x["input_trees"] == y["input_trees"]
    assert all(v["exact_material_verified"] for v in results.values())
    assert a["fresh_build"] == b["fresh_build"] and a["receipt_outcome"] == b["receipt_outcome"]
    assert a["receipt_reason"] == b["receipt_reason"]
    print("FULL_VISUAL_REHEARSAL_PROOF_OK", json.dumps(results, sort_keys=True), flush=True)

def run_refresh_policy_frozen():
    """Exact real nonempty visual proof for refresh policy PR, no live publication.

    Keep the already committed commercial/semantic source and original receipts
    at their real historical clock. Overlay the exact tested source tree only.
    Execute the existing read-only visual CI shell block, not a second producer.
    """
    import textwrap
    checkout = Path.cwd().resolve()
    tested = git(checkout, "rev-parse", "HEAD")
    pin = "3197cff4a8fd27e6061e4f25fe1cd5206e34ec88"
    clock = "2026-12-13T13:16:00+00:00"
    env = local_environment()
    validation = checkout / ".github/workflows/validate-site-publication-resilience.yml"
    block = validation.read_text(encoding="utf-8").split(
        "      - name: Verify real accepted-Lite visual build (read-only)\n", 1)[1]
    body = block.split("        run: |\n", 1)[1].split(
        "\n  # One-task-only acceptance proof.", 1)[0]
    shell = textwrap.dedent(body)
    assert "FULL_VISUAL_LOCAL_CORE_SECONDS" in shell
    assert "CURRENT_ACCEPTED_LITE_VISUAL_OK" in shell
    # Preserve the frozen clock in the existing inline Python invocations too.
    shell = shell.replace("PYTHONPATH=scripts python", 'PYTHONPATH="$PYTHONPATH" python')
    with tempfile.TemporaryDirectory(prefix="refresh-policy-frozen-") as directory:
        root = Path(directory)
        work = root / "work"
        clock_dir = root / "clock"
        clock_dir.mkdir()
        (clock_dir / "sitecustomize.py").write_text(
            FROZEN_CLOCK.replace(CLOCK, clock), encoding="utf-8")
        env.update(PYTHONPATH=str(clock_dir) + os.pathsep + "scripts",
                   FORCE_VISUAL_BUILD="1", GIT_AUTHOR_DATE=clock,
                   GIT_COMMITTER_DATE=clock)
        command(checkout, "git", "worktree", "add", "--detach", str(work), pin, env=env)
        try:
            # All code/config/web from the exact tested checkout. No data,
            # historical receipts, work assignments or prices are replaced.
            git(work, "restore", "--source=" + tested, "--staged", "--worktree",
                "--", "scripts", "config", "web", env=env)
            git(work, "-c", "user.name=Isolated visual fixture", "-c",
                "user.email=fixture@example.invalid", "commit", "-m",
                "fixture: exact tested source over frozen commercial inputs", env=env)
            for path in ("scripts", "config", "web"):
                assert git(work, "rev-parse", "HEAD:" + path, env=env) == git(
                    checkout, "rev-parse", tested + ":" + path, env=env), path
            assert git(work, "rev-parse", "HEAD:data", env=env) == git(
                checkout, "rev-parse", pin + ":data", env=env)
            before = read_json(work / VISUAL)
            assert before["purchase_v3_status"]["status"] == "available"
            assert len(before["items"]) == 100
            print("REFRESH_POLICY_FROZEN_VISUAL_INPUT", tested, pin, clock, flush=True)
            command(work, "bash", "--noprofile", "--norc", "-eo", "pipefail",
                    "-c", shell, env=env)
            after = read_json(work / VISUAL)
            status = read_json(work / STATUS)
            assert after["purchase_v3_status"]["status"] == "available", after["purchase_v3_status"]
            view = after["purchase_v3_view"]
            assert len(after["items"]) == len(view["catalog_items"]) == len(view["items"]) == 100
            assert any(row.get("analysis_semantic_source") == "deep_lite"
                       for row in view["catalog_items"])
            assert not status["processing_status"].get("site_quarantine_category_counts", {}).get("card_binding")
            # The test only writes disposable build outputs; original accepted
            # analysis, assignments, snapshots and commercial inputs stay exact.
            changed = git(work, "diff", "--name-only", "HEAD", "--", "data", env=env).splitlines()
            assert all(p.startswith(("data/production/visual/", "data/production/site/"))
                       for p in changed), ("unexpected source mutation", changed)
            print("REFRESH_POLICY_FROZEN_NONEMPTY_VISUAL_OK", json.dumps({
                "tested": tested, "source": pin, "clock": clock, "cards": len(after["items"]),
                "ranking_state": "available", "changed_local_outputs": changed},
                sort_keys=True), flush=True)
        finally:
            command(checkout, "git", "worktree", "remove", "--force", str(work), env=env)



def run_history_regressions(mode):
    """Reuse the original pinned negative/positive tests, with full Git history."""
    root = Path.cwd().resolve()
    env = local_environment()
    if mode == "history-976":
        command(root, "python", "scripts/test_deep_lite_last_accepted.py", "-v",
                "SaleEpisode.test_frozen_bundle_refresh_policy_original_receipts",
                "SaleEpisode.test_frozen_refresh_policy_census", env=env)
    elif mode == "history-982":
        env["DOSSIER_HISTORY_ACCEPTANCE"] = "1"
        command(root, "python", "scripts/test_dossier_v3_manual_work.py", "-v",
                "FrozenReviewCategoryRecon.test_frozen_original_legacy_acceptance_and_age_only_projection",
                "FrozenReviewCategoryRecon.test_latest_prechange_scope_reconciliation", env=env)
    else:
        raise AssertionError(mode)


def run_history_native_ablation(out):
    """Counterfactual category-only comparison, never a new commercial source.

    Real frozen Dec15 input with all 332 original observations versus the same
    data with only that field absent, in a disposable local committed tree.
    No full producer or material/receipt guard is bypassed: this intentionally
    measures the manual Dossier projection component, not a publishable source.
    """
    checkout = Path.cwd().resolve()
    tested = git(checkout, "rev-parse", "HEAD")
    pin = HISTORY_PINS["incident"]
    index_path = "data/production/shortlist/index.json"
    out.mkdir(parents=True, exist_ok=True)
    env = local_environment()
    clock = HISTORY_COMMON_CLOCK
    results = {}
    worker = '''
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
import resource
import subprocess
import sys
import time
from unittest.mock import patch
from collections import Counter
import dossier_review_category as category
from build_dossier_v3_manual_work import ROOT, build_projection

def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":")).encode()).hexdigest()

git_count, json_count = Counter(), Counter()
original_popen, original_loads = subprocess.Popen.__init__, json.loads
original_init = category.CategoryHistory.__init__
native_info = {}
def count_popen(self, *args, **kwargs):
    cmd = args[0] if args else kwargs.get("args")
    if isinstance(cmd, (list, tuple)) and cmd and str(cmd[0]) == "git":
        git_count["processes"] += 1
    return original_popen(self, *args, **kwargs)
def count_loads(value, *args, **kwargs):
    json_count["calls"] += 1
    if isinstance(value, bytes):
        json_count["bytes"] += len(value)
    elif isinstance(value, str):
        json_count["characters"] += len(value)
    return original_loads(value, *args, **kwargs)
def count_history(self, *args, **kwargs):
    stamp = time.perf_counter()
    original_init(self, *args, **kwargs)
    native_info.update(seconds=time.perf_counter()-stamp, current=len(self.current),
                       historical_appids=len(self.history),
                       observations=sum(len(v) for v in self.history.values()),
                       conflicts=len(self.conflicts))
with patch.object(subprocess.Popen, "__init__", count_popen), \\
     patch.object(json, "loads", count_loads), \\
     patch.object(category.CategoryHistory, "__init__", count_history):
    start = time.perf_counter()
    projection = build_projection(ROOT, now=datetime.now(timezone.utc))
    elapsed = time.perf_counter()-start
evidence = projection.get("review_category_evidence") or {}
result = {"seconds": elapsed, "git_processes": dict(git_count),
          "json_input": dict(json_count), "rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
          "source_manifest_blob_sha": projection["source_manifest_blob_sha"],
          "source_required_count": projection["source_required_count"],
          "counts": projection["counts"], "work_count": projection["work_count"],
          "known": len(evidence), "baseline_kinds": dict(Counter(
              e["baseline"]["kind"] for e in evidence.values())),
          "changed_appids": sorted(a for a, e in evidence.items() if e["changed"]),
          "pending": projection.get("review_category_pending_appids", []),
          "history": native_info, "ordered_digest": digest(projection["ordered_items"]),
          "pending_appids": sorted(x["appid"] for x in projection["ordered_items"])}
Path(sys.argv[1]).write_text(json.dumps(result, sort_keys=True), encoding="utf-8")
print("VISUAL_NATIVE_ABLATION_RESULT", json.dumps(result, sort_keys=True), flush=True)
'''
    with tempfile.TemporaryDirectory(prefix="native-history-ablation-") as td:
        root = Path(td)
        clock_dir = root / "clock"
        clock_dir.mkdir()
        (clock_dir / "sitecustomize.py").write_text(
            FROZEN_CLOCK.replace(CLOCK, clock), encoding="utf-8")
        script = root / "history-native-ablation.py"
        script.write_text(worker, encoding="utf-8")
        for native in (True, False):
            label = "native" if native else "zero-field"
            work = root / label
            command(checkout, "git", "worktree", "add", "--detach", str(work), pin, env=env)
            try:
                git(work, "restore", "--source=" + tested, "--", *HISTORY_RUNTIME, env=env)
                assert git(work, "rev-parse", "HEAD:data", env=env) == git(
                    checkout, "rev-parse", pin+":data", env=env)
                original = read_json(work / index_path)
                assert len(original["native_review_observations"]) == 332
                if not native:
                    without = dict(original)
                    del without["native_review_observations"]
                    write_json(work / index_path, without)
                    git(work, "add", "--", index_path, env=env)
                    git(work, "-c", "user.name=Isolated category fixture", "-c",
                        "user.email=fixture@example.invalid", "commit", "-m",
                        "fixture: counterfactual absent native review observations",
                        env=dict(env, GIT_AUTHOR_DATE=clock, GIT_COMMITTER_DATE=clock))
                    assert git(work, "diff", "--name-only", pin, "HEAD", "--", "data", env=env) == index_path
                    assert read_json(work / index_path) == without
                output = out / (label + ".json")
                command(work, "python", str(script), str(output),
                        env=dict(env, PYTHONPATH=str(clock_dir)+os.pathsep+str(work/"scripts")))
                results[label] = read_json(output)
            finally:
                command(checkout, "git", "worktree", "remove", "--force", str(work), env=env)
    a, b = results["native"], results["zero-field"]
    assert a["source_manifest_blob_sha"] == b["source_manifest_blob_sha"]
    assert a["source_required_count"] == b["source_required_count"]
    assert b["known"] == 0 and b["changed_appids"] == [] and b["history"] == {}
    result = {"source": pin, "clock": clock, "tested": tested, "original_native_rows": 332,
              "counterfactual_only": True, "native": a, "zero_field": b,
              "new_pending": sorted(set(a["pending_appids"])-set(b["pending_appids"])),
              "removed_pending": sorted(set(b["pending_appids"])-set(a["pending_appids"]))}
    write_json(out/"ablation.json", result)
    print("VISUAL_NATIVE_ABLATION_COMPLETE", json.dumps({
        k:v for k,v in result.items() if k not in {"native", "zero_field"}}, sort_keys=True), flush=True)


def compare_policy_history(root):
    """Aggregate the same-input comparison; same-version frozen runs must agree."""
    results = {}
    for version in ("pre982", "post982", "current"):
        samples = []
        for sample in ("a", "b", "profile"):
            mode = f"history-policy-{version}-{sample}"
            directory = root / ("visual-rehearsal-" + mode)
            row = read_json(directory/"result.json")
            assert row["policy_version"] == version and row["clock"] == POLICY_CLOCK
            assert row["exact_material_verified"]
            comparison = read_json(directory/"comparison.json")
            assert digest(comparison) == row["comparison_sha256"]
            samples.append(row)
        assert len({r["comparison_sha256"] for r in samples}) == 1, (version, "nondeterministic same-version replay")
        assert len({digest(r["runtime_trees"]) for r in samples}) == 1
        results[version] = samples
    assert len({row["input_trees"]["data"] for samples in results.values() for row in samples}) == 1
    comparisons = {v: read_json(root/("visual-rehearsal-history-policy-"+v+"-a")/"comparison.json")
                   for v in results}
    def delta(a, b):
        fields = [k for k in sorted(a.keys() | b.keys()) if a.get(k) != b.get(k)]
        return {"changed_sections": fields,
                "card_count": [len(a["cards"]), len(b["cards"])],
                "offer_count": [len(a["offers"]), len(b["offers"])],
                "status_changed_fields": sorted(k for k in
                    a["site_processing"].keys() | b["site_processing"].keys()
                    if a["site_processing"].get(k) != b["site_processing"].get(k))}
    report = {"clock": POLICY_CLOCK, "data_tree": results["pre982"][0]["input_trees"]["data"],
              "samples": {v: [{"mode": r["mode"], "seconds": r["shell_seconds"],
                               "rss_kib": r.get("maxrss_children_kib"),
                               "sha256": r["comparison_sha256"], "steps": r["steps"]}
                              for r in samples] for v,samples in results.items()},
              "pre_to_post_policy_delta": delta(comparisons["pre982"], comparisons["post982"]),
              "post_to_current_delta": delta(comparisons["post982"], comparisons["current"])}
    print("VISUAL_POLICY_HISTORY_COMPARISON", json.dumps(report, sort_keys=True), flush=True)
    # #982 changed policy, so pre/post need not have identical output. The
    # current producer optimization is not allowed to introduce a new delta
    # on the same compatible zero-field source.
    assert not report["post_to_current_delta"]["changed_sections"], report["post_to_current_delta"]



if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("incident-baseline", "incident-optimized", "current-a", "current-b",
        "history-scaling", "history-scaling-production", "history-976", "history-982",
        "history-native-ablation", *HISTORY_CASES))
    parser.add_argument("--out", type=Path)
    parser.add_argument("--compare", type=Path)
    parser.add_argument("--compare-policy-history", type=Path)
    parser.add_argument("--refresh-policy-frozen", action="store_true")
    args = parser.parse_args()
    if args.refresh_policy_frozen:
        run_refresh_policy_frozen()
    elif args.compare:
        compare(args.compare.resolve())
    elif args.compare_policy_history:
        compare_policy_history(args.compare_policy_history.resolve())
    elif args.mode in {"history-976", "history-982"}:
        run_history_regressions(args.mode)
    elif args.mode == "history-native-ablation":
        assert args.out
        run_history_native_ablation(args.out.resolve())
    elif args.mode in {"history-scaling", "history-scaling-production"}:
        assert args.out
        from test_dossier_v3_batch_transport import run_history_scaling
        run_history_scaling(args.out.resolve(), production_scale=args.mode.endswith("-production"))
    else:
        assert args.mode and args.out
        run(args.mode, args.out.resolve())

"""CLI for source-only Deep Lite pilot and gated live canonical ingest."""
import argparse
from datetime import datetime, timezone
import json
import re
import subprocess
from pathlib import Path

import deep_lite
import deep_lite_reserved_batches as reserved

ROOT = Path(__file__).resolve().parents[1]
PILOT_DIR = ROOT / "reviews/deep_lite_pilot/20261201"
PILOT_SUBMISSIONS = PILOT_DIR / "submissions"


def read_submissions(paths):
    for p in paths:
        try:
            yield str(p.relative_to(ROOT)), json.loads(p.read_text(encoding="utf-8"))
        except (ValueError, OSError) as exc:
            yield str(p), {"_transport_error": str(exc)}


def pilot():
    config = deep_lite.contract()
    manifest = deep_lite.build_work(
        current_state={
            "contract": deep_lite.STATE_CONTRACT, "schema_version": 1,
            "entries": {}, "order": [],
        },
    )
    selected = (config.get("pilot") or {}).get("appids") or []
    if len(set(selected)) < 6:
        raise ValueError("pilot requires six distinct declared games")
    current = {row["appid"]: row for row in manifest["items"]}
    missing = [appid for appid in selected if appid not in current]
    if missing:
        raise ValueError("pilot has no valid current accepted Deep work: " + repr(missing))
    pilot_work = dict(manifest)
    pilot_work["items"] = [current[appid] for appid in selected]
    # Pilot input is recorded in feature branch, isolated from live queue and canonical state.
    deep_lite.dump(PILOT_DIR / "work.json", pilot_work)
    paths = [PILOT_SUBMISSIONS / ("App_" + a + ".json") for a in selected]
    for path in paths:
        if not path.is_file():
            raise ValueError("real semantic pilot result absent: " + str(path))
    state, report = deep_lite.ingest_results(
        pilot_work, read_submissions(paths), starting_state={
            "contract": deep_lite.STATE_CONTRACT, "schema_version": 1,
            "entries": {}, "order": []
        },
    )
    deep_lite.dump(PILOT_DIR / "accepted_state.json", state)
    deep_lite.dump(PILOT_DIR / "ingest_report.json", report)
    if len(report["accepted"]) != len(selected) or report["rejected"] or report["duplicate"]:
        raise ValueError("pilot did not canonically validate all six isolated semantic results")
    if len(state["order"]) != len(selected):
        raise ValueError("pilot rank coverage invalid")
    return report


def live_build(prune_plan=None):
    if not deep_lite.contract()["active"]:
        raise ValueError("production Deep Lite is not activated")
    if prune_plan is not None:
        pin = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True).strip()
        if prune_plan.get("base") != pin or any(deep_lite.INBOX.glob("*.json")):
            raise ValueError("reserved prune base drift or pending submission")
    at = datetime.now(timezone.utc)
    work = deep_lite.build_work(at=at) if prune_plan is not None else deep_lite.build_work()
    deep_lite.dump_work(deep_lite.WORK, work)
    if reserved.enabled():
        if prune_plan is not None:
            matches = deep_lite.accepted_current_index(at=at, _only_appids=reserved.ready_appids(deep_lite.INBOX))
            reserved.apply_prune(prune_plan, work, matches, deep_lite.INBOX, pin,
                git=lambda *args: subprocess.check_output(["git", "-C", str(ROOT), *args], text=True))
        reserved.refresh(work)
    elif prune_plan is not None:
        raise ValueError("reserved delivery inactive")
    return {"prepared": len(work["items"]), "blocked": len(work["blocked"])}


def committed_manual_work(path, doc, *, with_origin=False):
    """Recover only a self-hashed GitHub work snapshot committed before submission.

    Never trust a worker-supplied snapshot or edit a stale manifest ID. Production
    checkout has full main history, including on fresh-main retry worktrees.
    """
    if not isinstance(doc, dict):
        return None
    manifest = doc.get("manifest_id")
    if not isinstance(manifest, str) or not re.fullmatch(r"[0-9a-f]{64}", manifest):
        return None
    expected_path = "data/ai_inbox/deep_lite/results/batch_" + manifest + ".json"
    if path != expected_path:
        return None

    def git(*args):
        return subprocess.check_output(["git", "-C", str(ROOT), *args], text=True)

    origin = git("log", "--first-parent", "--diff-filter=A", "-1", "--format=%H",
                 "HEAD", "--", path).strip()
    if not origin:
        return None
    # The submitted bytes must be the create-only committed payload.
    if json.loads(git("show", origin + ":" + path)) != doc:
        return None
    proved = reserved.committed_reserved_work(git, origin, manifest, expected_path)
    if proved is not None:
        return proved if with_origin else proved[0]
    work_path = str(deep_lite.WORK.relative_to(ROOT))
    # Pickaxe selects changes introducing/removing this exact ID, rather than
    # reading every large historical queue. Only first-parent main history
    # preceding the submission is eligible; a same-commit forged work is not.
    commits = git("log", "--first-parent", "--format=%H", "-S", manifest,
                  origin + "^", "--", work_path).splitlines()
    for commit in commits:
        try:
            candidate = json.loads(git("show", commit + ":" + work_path))
        except (subprocess.CalledProcessError, ValueError):
            continue
        if not isinstance(candidate, dict) or candidate.get("manual_manifest_id") != manifest:
            continue
        if (candidate.get("contract") != deep_lite.WORK_CONTRACT
                or candidate.get("schema_version") != 1
                or candidate.get("active") is not True
                or candidate.get("mode") != "production_active"
                or candidate.get("manual_submission_path") != expected_path):
            continue
        try:
            candidate = deep_lite.expand_work(candidate)
        except (ValueError, KeyError, TypeError):
            continue
        material = {k: v for k, v in candidate.items()
                    if k not in ("manual_manifest_id", "manual_submission_path")}
        if deep_lite.sha256(material) == manifest:
            return (candidate, commit) if with_origin else candidate
    return None


def live_ingest():
    if not deep_lite.contract()["active"]:
        raise ValueError("production Deep Lite is not activated")
    work = deep_lite.expand_work(deep_lite.load(deep_lite.WORK))
    if work.get("contract") != deep_lite.WORK_CONTRACT or not work.get("active"):
        raise ValueError("live Deep Lite work has no active canonical binding")
    # The working queue itself must be current. Older submitted manifests are
    # resolved from committed history below, never treated as current authority.
    recomputed = deep_lite.build_work()
    if (
        work.get("source_work_sha256") != recomputed.get("source_work_sha256")
        or work.get("eligible_backfill_sha256") != recomputed.get("eligible_backfill_sha256")
        or work.get("sale_observation_sha256") != recomputed.get("sale_observation_sha256")
    ):
        raise ValueError("Deep Lite live work is stale relative to current canonical Deep source or V3 backfill")
    current_ids = {row["item_id"] for row in recomputed["items"]}
    if {row["item_id"] for row in work.get("items") or []} != current_ids:
        raise ValueError("Deep Lite live work no longer matches accepted state")

    paths = reserved.submission_order(deep_lite.INBOX)
    new_state = deep_lite.state()
    report = {"accepted": [], "rejected": [], "duplicate": [], "pilot_seeded": []}
    clean_batches = set()
    accepted_by_path = {}
    verified_inflight = {}
    sale_sources = None
    for path, doc in read_submissions(paths):
        if isinstance(doc, dict) and doc.get("manifest_id") == recomputed.get("manual_manifest_id"):
            new_state, result = deep_lite.ingest_manual_batch(recomputed, path, doc, starting_state=new_state)
        else:
            original_proof = committed_manual_work(path, doc, with_origin=True)
            if original_proof is None:
                result = {"accepted": [], "duplicate": [], "rejected": [
                    {"file": path, "reason": "invalid or unproved historical manual batch"}]}
            else:
                original, origin_commit = original_proof
                sale_origin = None
                if ((deep_lite.contract().get("sale_episode_policy") or {}).get("contract") == "DEEP-LITE-SALE-EPISODE-V1"
                        and original.get("semantic_bindings") != recomputed.get("semantic_bindings")):
                    from datetime import datetime, timezone
                    from deep_lite_last_accepted import sale_episode_context
                    if sale_sources is None:
                        source = deep_lite.load(deep_lite.SOURCE_WORK)
                        primary = [i for i in source.get("items") or [] if i.get("work_mode") == "normal_first_pass"]
                        extra = deep_lite._current_v3_backfill(source, {i["work_id"] for i in primary}, None)
                        sale_sources = {i["work_id"]: i for i in primary + extra}
                    issued = deep_lite.utc(subprocess.check_output(
                        ["git", "-C", str(ROOT), "show", "-s", "--format=%cI", origin_commit], text=True).strip())
                    sale_origin = {"commit": origin_commit, "issued_at": issued,
                                   "source_items": sale_sources, "source": source,
                                   "context": sale_episode_context(datetime.now(timezone.utc), issued)}
                new_state, result = deep_lite.ingest_manual_batch(
                    original, path, doc, starting_state=new_state, current_work=recomputed,
                    sale_origin=sale_origin, retired_origin=origin_commit)
                for accepted in result["accepted"]:
                    entry = new_state["entries"][accepted["item_id"]]
                    proof = (entry.get("sale_inflight_acceptance") or entry.get("bundle_inflight_acceptance")
                             or entry.get("reserved_history_acceptance"))
                    if proof:
                        verified_inflight[entry["item_id"]] = proof
                    if original.get("reserved_batch") and entry["fit_status"] in {"fit", "not_fit"}:
                        # This is transaction-local evidence, never a new state marker.
                        from deep_lite_last_accepted import reserved_history_proof
                        item = next(i for i in original["items"] if i["appid"] == entry["appid"])
                        issuance = reserved_history_proof(original, item, origin_commit, path,
                                                          entry["accepted_at_utc"])
                        if issuance is not None:
                            verified_inflight[entry["item_id"]] = {
                                "receipt_marker": proof, "reserved_issuance": issuance,
                                "accepted_entry": entry.copy()}

        accepted_by_path[path] = [row["appid"] for row in result["accepted"]]
        for key in ("accepted", "rejected", "duplicate"):
            report[key].extend(result[key])
        if not result["rejected"] and result["accepted"]:
            clean_batches.add(Path(path).name)
    # Archived developer pilot outputs are never promoted to production.
    if report["accepted"]:
        deep_lite.dump(deep_lite.STATE, new_state)
        deep_lite.dump_work(deep_lite.WORK, deep_lite.build_work(current_state=new_state, verified_inflight=verified_inflight))

    # A bad row does not roll back good siblings. Preserve rejected batch bytes.
    import hashlib
    quarantined = ROOT / "data/quarantine/deep_lite/results"
    for path in paths:
        if path.name in clean_batches:
            path.unlink()
            continue
        raw = path.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        quarantined.mkdir(parents=True, exist_ok=True)
        dest = quarantined / (path.stem + "--" + digest[:20] + ".json")
        if dest.exists() and dest.read_bytes() != raw:
            raise ValueError("Deep Lite quarantine collision")
        if not dest.exists():
            dest.write_bytes(raw)
        path.unlink()
    deep_lite.dump(ROOT / "data/cache/deep_lite_ingest_report.json", report)
    if reserved.enabled():
        for path in paths:
            reserved.release_processed(deep_lite.INBOX, path,
                accepted_by_path.get(str(path.relative_to(ROOT)), ()))
        reserved.refresh(deep_lite.expand_work(deep_lite.load(deep_lite.WORK)))
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pilot", action="store_true")
    parser.add_argument("--live-build", action="store_true")
    parser.add_argument("--live-ingest", action="store_true")
    parser.add_argument("--prune-preview", action="store_true")
    parser.add_argument("--never-started", action="append", default=[])
    parser.add_argument("--rebuffer-keep", help="exact protected ready manifest for owner-attested one-off rebuffer")
    parser.add_argument("--prune-plan", type=Path)
    args = parser.parse_args()
    modes = sum([args.pilot, args.live_build, args.live_ingest, args.prune_preview])
    if modes != 1:
        parser.error("select exactly one mode")
    if args.prune_plan and not args.live_build:
        parser.error("--prune-plan requires --live-build")
    if (args.never_started or args.rebuffer_keep) and not args.prune_preview:
        parser.error("--never-started/--rebuffer-keep require --prune-preview")
    if args.prune_preview:
        pin = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True).strip()
        at = datetime.now(timezone.utc)
        outcome = reserved.prune_preview(deep_lite.build_work(at=at),
            deep_lite.accepted_current_index(at=at, _only_appids=reserved.ready_appids(deep_lite.INBOX)),
            deep_lite.INBOX, pin, args.never_started, rebuffer_keep=args.rebuffer_keep)
    else:
        outcome = pilot() if args.pilot else live_build(deep_lite.load(args.prune_plan) if args.prune_plan else None) if args.live_build else live_ingest()
    print(json.dumps(outcome, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()

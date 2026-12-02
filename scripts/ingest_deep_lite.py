"""CLI for source-only Deep Lite pilot and gated live canonical ingest."""
import argparse
import json
import re
import subprocess
from pathlib import Path

import deep_lite

ROOT = Path(__file__).resolve().parents[1]
PILOT_DIR = ROOT / "reviews/deep_lite_pilot/20261201"
PILOT_SUBMISSIONS = PILOT_DIR / "submissions"
# Immutable GitHub-prepared work retaining the exact original six pilot bindings.
# This is a read-only replay fixture, not current work or production authority.
PILOT_WORK_REVISION = "64840255ca40960de7143543b703d9411ba69d26"


def read_submissions(paths):
    for p in paths:
        try:
            yield str(p.relative_to(ROOT)), json.loads(p.read_text(encoding="utf-8"))
        except (ValueError, OSError) as exc:
            yield str(p), {"_transport_error": str(exc)}


def archived_pilot_work():
    """Replay the real archived pilot against its immutable input and original receipts.

    Never reinterpret archived evaluations using today's profile pin or Dossier.
    The live producer and its exact-current checks are exercised separately.
    """
    config = deep_lite.contract()
    selected = (config.get("pilot") or {}).get("appids") or []
    if len(selected) != 6 or len(set(selected)) != 6:
        raise ValueError("pilot requires six distinct declared games")

    def git(*args):
        return subprocess.check_output(["git", "-C", str(ROOT), *args], text=True)

    def committed(path):
        return json.loads(git("show", PILOT_WORK_REVISION + ":" + str(path.relative_to(ROOT))))

    manifest = committed(deep_lite.WORK)
    source = committed(deep_lite.SOURCE_WORK)
    material = {k: v for k, v in manifest.items()
                if k not in ("manual_manifest_id", "manual_submission_path")}
    if (manifest.get("contract") != deep_lite.WORK_CONTRACT
            or deep_lite.sha256(material) != manifest.get("manual_manifest_id")
            or manifest.get("profile_pin") != source.get("profile_pin")
            or manifest.get("semantic_bindings") != source.get("semantic_bindings")
            or manifest.get("source_work_sha256") != deep_lite.sha256(source)):
        raise ValueError("archived pilot work provenance mismatch")
    at = deep_lite.utc(git("show", "-s", "--format=%cI", PILOT_WORK_REVISION).strip())
    by_appid = {item["appid"]: item for item in manifest["items"]}
    upstream = {item["work_id"]: item for item in source["items"]
                if item.get("work_mode") == "normal_first_pass"}
    rows = []
    for appid in selected:
        item = by_appid[appid]
        original = upstream[item["work_id"]]
        if (item["item_id"] != deep_lite.item_id(original)
                or any(item[k] != original[k] for k in deep_lite.IDENTITY_FIELDS if k != "item_id")
                or item["semantic_input"] != original["semantic_input"]):
            raise ValueError("archived pilot game binding mismatch: " + appid)
        deep_lite.exact_dossier(original, at=at)
        rows.append(item)
    return {**manifest, "items": rows}


def pilot():
    pilot_work = archived_pilot_work()
    selected = [item["appid"] for item in pilot_work["items"]]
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


def live_build():
    if not deep_lite.contract()["active"]:
        raise ValueError("production Deep Lite is not activated")
    work = deep_lite.build_work()
    deep_lite.dump(deep_lite.WORK, work)
    return {"prepared": len(work["items"]), "blocked": len(work["blocked"])}


def committed_manual_work(path, doc):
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
        material = {k: v for k, v in candidate.items()
                    if k not in ("manual_manifest_id", "manual_submission_path")}
        if deep_lite.sha256(material) == manifest:
            return candidate
    return None


def live_ingest():
    if not deep_lite.contract()["active"]:
        raise ValueError("production Deep Lite is not activated")
    work = deep_lite.load(deep_lite.WORK)
    if work.get("contract") != deep_lite.WORK_CONTRACT or not work.get("active"):
        raise ValueError("live Deep Lite work has no active canonical binding")
    # The working queue itself must be current. Older submitted manifests are
    # resolved from committed history below, never treated as current authority.
    recomputed = deep_lite.build_work()
    if (
        work.get("source_work_sha256") != recomputed.get("source_work_sha256")
        or work.get("eligible_backfill_sha256") != recomputed.get("eligible_backfill_sha256")
    ):
        raise ValueError("Deep Lite live work is stale relative to current canonical Deep source or V3 backfill")
    current_ids = {row["item_id"] for row in recomputed["items"]}
    if {row["item_id"] for row in work.get("items") or []} != current_ids:
        raise ValueError("Deep Lite live work no longer matches accepted state")

    paths = sorted(deep_lite.INBOX.glob("*.json"))
    new_state = deep_lite.state()
    report = {"accepted": [], "rejected": [], "duplicate": [], "pilot_seeded": []}
    clean_batches = set()
    for path, doc in read_submissions(paths):
        if isinstance(doc, dict) and doc.get("manifest_id") == recomputed.get("manual_manifest_id"):
            new_state, result = deep_lite.ingest_manual_batch(recomputed, path, doc, starting_state=new_state)
        else:
            original = committed_manual_work(path, doc)
            if original is None:
                result = {"accepted": [], "duplicate": [], "rejected": [
                    {"file": path, "reason": "invalid or unproved historical manual batch"}]}
            else:
                new_state, result = deep_lite.ingest_manual_batch(
                    original, path, doc, starting_state=new_state, current_work=recomputed)
        for key in ("accepted", "rejected", "duplicate"):
            report[key].extend(result[key])
        if not result["rejected"] and result["accepted"]:
            clean_batches.add(Path(path).name)
    # Archived developer pilot outputs are never promoted to production.
    if report["accepted"]:
        deep_lite.dump(deep_lite.STATE, new_state)
        deep_lite.dump(deep_lite.WORK, deep_lite.build_work(current_state=new_state))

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
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pilot", action="store_true")
    parser.add_argument("--live-build", action="store_true")
    parser.add_argument("--live-ingest", action="store_true")
    args = parser.parse_args()
    modes = sum([args.pilot, args.live_build, args.live_ingest])
    if modes != 1:
        parser.error("select exactly one mode")
    outcome = pilot() if args.pilot else live_build() if args.live_build else live_ingest()
    print(json.dumps(outcome, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()

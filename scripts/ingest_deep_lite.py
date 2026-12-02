"""CLI for source-only Deep Lite pilot and gated live canonical ingest."""
import argparse
import json
from pathlib import Path

import deep_lite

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


def live_build():
    if not deep_lite.contract()["active"]:
        raise ValueError("production Deep Lite is not activated")
    work = deep_lite.build_work()
    deep_lite.dump(deep_lite.WORK, work)
    return {"prepared": len(work["items"]), "blocked": len(work["blocked"])}


def live_ingest():
    if not deep_lite.contract()["active"]:
        raise ValueError("production Deep Lite is not activated")
    work = deep_lite.load(deep_lite.WORK)
    if work.get("contract") != deep_lite.WORK_CONTRACT or not work.get("active"):
        raise ValueError("live Deep Lite work has no active canonical binding")
    # Never accept an earlier frozen work snapshot after GitHub has changed the
    # canonical Deep scope or one of its exact Dossier/profile bindings.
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
        new_state, result = deep_lite.ingest_manual_batch(work, path, doc, starting_state=new_state)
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

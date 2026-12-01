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
    manifest = deep_lite.build_work()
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
    results = list(read_submissions(sorted(deep_lite.INBOX.glob("*.json"))))
    new_state, report = deep_lite.ingest_results(work, results)
    if report["accepted"]:
        deep_lite.dump(deep_lite.STATE, new_state)
    # Rejections are recorded but cannot invalidate independent accepted siblings.
    receipt = ROOT / "data/cache/deep_lite_ingest_report.json"
    deep_lite.dump(receipt, report)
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

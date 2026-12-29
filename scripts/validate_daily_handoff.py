import argparse
import hashlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
CONTRACT = ROOT / "config/daily_execution_contract.json"
PAYLOAD = ROOT / "data/production/pre_ai/chatgpt_payload.json"
READY_JSON = ROOT / "data/production/daily_ready/latest.json"
READY_MD = ROOT / "data/production/daily_ready/latest.md"
PROGRESSIVE_CONTRACT = ROOT / "config/progressive_personalization_contract.json"
STORE = ROOT / "data/production/pre_ai/store_snapshot.json"
FAMILY = ROOT / "data/production/pre_ai/family_graph.json"
MAILING = ROOT / "data/production/mailing/index.json"
TASTE_QUEUE = ROOT / "data/production/pre_ai/chatgpt_taste_queue.jsonl"
PURCHASE_CONTEXT = ROOT / "data/production/pre_ai/chatgpt_purchase_context.jsonl"
PROGRESSIVE_CONTEXT = ROOT / "data/production/pre_ai/progressive_candidate_context.jsonl"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def parse_utc(value, field):
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except Exception as exc:
        raise SystemExit(f"{field} is not valid ISO-8601: {exc}")
    if dt.tzinfo is None:
        raise SystemExit(f"{field} must be timezone-aware")
    return dt.astimezone(timezone.utc)


def validate_input(now):
    contract = load(CONTRACT)
    payload = load(PAYLOAD)
    if payload.get("status") != "complete":
        raise SystemExit("pre-AI payload status is not complete")
    source = validate_source_age(contract, payload, now)
    return contract, payload, source


def validate_source_age(contract, payload, now):
    freshness = contract["night_input_freshness"]
    field = freshness["source_timestamp_field"]
    value = payload.get(field)
    if not value:
        raise SystemExit(f"pre-AI payload missing {field}")
    source = parse_utc(value, field)
    age_hours = (now - source).total_seconds() / 3600
    if age_hours < -0.25:
        raise SystemExit(f"pre-AI source timestamp is unexpectedly in the future: {age_hours:.2f}h")
    if age_hours > float(freshness["maximum_age_hours_at_preparation"]):
        raise SystemExit(f"pre-AI payload is stale: {age_hours:.2f}h")
    if payload.get("ai_queue_count", 0) < 0:
        raise SystemExit("ai_queue_count cannot be negative")
    return source


def validate_manifest_shape(contract, manifest):
    spec = contract["daily_ready_manifest"]
    missing = [field for field in spec["required_fields"] if field not in manifest]
    if missing:
        raise SystemExit(f"daily_ready manifest missing required fields: {', '.join(missing)}")
    if manifest.get("schema_version") != spec["schema_version_value"]:
        raise SystemExit("daily_ready manifest schema_version mismatch")
    if manifest.get("status") != spec["status_complete_value"]:
        raise SystemExit("daily_ready manifest status is not complete")
    digest = manifest.get("ready_text_sha256")
    if not isinstance(digest, str) or len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
        raise SystemExit("daily_ready ready_text_sha256 is not lowercase SHA-256 hex")


def validate_ready(now):
    contract, payload, source = validate_input(now)
    if not READY_JSON.exists() or not READY_MD.exists():
        raise SystemExit("daily_ready latest.json/latest.md are not both present")
    manifest = load(READY_JSON)
    validate_manifest_shape(contract, manifest)
    expected_source = payload[contract["night_input_freshness"]["source_timestamp_field"]]
    if manifest.get("source_mailing_updated_at_utc") != expected_source:
        raise SystemExit("daily_ready is bound to a different commercial snapshot")
    tz = ZoneInfo(contract["timezone"])
    expected_date = now.astimezone(tz).date().isoformat()
    if manifest.get("intended_delivery_local_date") != expected_date:
        raise SystemExit(
            f"daily_ready delivery date mismatch: expected {expected_date}, "
            f"got {manifest.get('intended_delivery_local_date')}"
        )
    prepared = parse_utc(manifest.get("prepared_at_utc", ""), "prepared_at_utc")
    if prepared < source:
        raise SystemExit("daily_ready was prepared before its source snapshot")
    if prepared > now + timedelta(minutes=15):
        raise SystemExit("prepared_at_utc is unexpectedly in the future")
    text = READY_MD.read_bytes()
    if not text.strip():
        raise SystemExit("daily_ready latest.md is empty")
    digest = hashlib.sha256(text).hexdigest()
    if manifest.get("ready_text_sha256") != digest:
        raise SystemExit("daily_ready text hash mismatch")
    return manifest



def nonnegative_count(doc, key):
    value = doc.get(key)
    if type(value) is not int or value < 0:
        raise SystemExit(f"invalid count: {key}")
    return value


def line_count(path):
    with path.open(encoding="utf-8") as handle:
        return sum(1 for line in handle if line.strip())


def validate_progressive_input(contract, now):
    """Check committed deterministic readiness, not closure of legacy Taste."""
    payload = load(PAYLOAD)
    source = validate_source_age(contract, payload, now)
    if payload.get("status") not in {"complete", "degraded"}:
        raise SystemExit("unrecognized progressive payload status")
    if payload.get("complete_family_partition") is not True:
        raise SystemExit("production family partition is not complete")
    total, ready, excluded, queued, purchase, progressive = (
        nonnegative_count(payload, key) for key in (
            "source_family_count", "ready_without_ai_count",
            "deterministically_excluded_without_ai_count", "ai_queue_count",
            "purchase_context_line_count", "progressive_candidate_count"))
    if ready + excluded + queued != total:
        raise SystemExit("production partition arithmetic mismatch")
    if (queued, purchase, progressive) != tuple(
            line_count(path) for path in (TASTE_QUEUE, PURCHASE_CONTEXT, PROGRESSIVE_CONTEXT)):
        raise SystemExit("production queue/context count mismatch")
    if progressive <= 0 and total - excluded > 0:
        raise SystemExit("missing progressive candidate projection")
    semantic = payload.get("semantic_completeness") or {}
    expected_status = "degraded" if queued else "complete"
    if (payload["status"] != expected_status or semantic.get("status") != expected_status
            or semantic.get("scope_partition_complete") is not True
            or semantic.get("sufficiently_complete_for_publication") is not (queued == 0)
            or semantic.get("unresolved_semantic_count") != queued
            or semantic.get("resolved_semantic_count") != ready
            or semantic.get("source_family_count") != total
            or semantic.get("total_relevant_semantic_scope") != queued + ready
            or semantic.get("unresolved_scope_source_mailing_updated_at_utc") != (
                payload[contract["night_input_freshness"]["source_timestamp_field"]] if queued else None)):
        raise SystemExit("semantic completeness metadata mismatch")

    # The same source identity and deterministic partition required by the
    # active visual producer. Do not claim a new collection or semantic closure.
    stamp = payload[contract["night_input_freshness"]["source_timestamp_field"]]
    store, family, mailing = load(STORE), load(FAMILY), load(MAILING)
    if (store.get("status") != "complete" or family.get("status") != "complete"
            or store.get("discovery_source_updated_at_utc") != stamp
            or family.get("source_updated_at_utc") != stamp
            or mailing.get("source_updated_at_utc") != stamp
            or mailing.get("manifest_updated_at_utc") != stamp):
        raise SystemExit("production source identity mismatch")
    if (store.get("classification_complete") is not True
            or family.get("complete_coverage_of_nonexcluded_candidates") is not True
            or mailing.get("source_complete") is not True
            or family.get("family_count") != total):
        raise SystemExit("incomplete deterministic source coverage")
    source_count = nonnegative_count(mailing, "item_count")
    if any(v != source_count for v in (
            mailing.get("source_item_count"), store.get("source_item_count"),
            store.get("classified_source_candidate_count"), family.get("source_item_count"))):
        raise SystemExit("deterministic source count mismatch")
    return contract, payload, source


def validate_committed_handoff(now):
    """Route by explicit contracts/artifacts, never by a failed input check."""
    contract = load(CONTRACT)
    if READY_JSON.exists() or READY_MD.exists():
        validate_ready(now)
        return "legacy_ready"
    morning = contract.get("morning_delivery") or {}
    legacy = contract.get("daily_ready_manifest") or {}
    if (morning.get("enabled") is False and morning.get("deprecated") is True
            and legacy.get("deprecated") is True
            and legacy.get("not_part_of_current_user_delivery") is True):
        pub = load(PROGRESSIVE_CONTRACT).get("publication") or {}
        if (pub.get("semantic_queue_may_be_nonzero") is True
                and pub.get("zero_semantic_results_is_publishable") is True
                and pub.get("current_deterministic_catalogue_required") is True
                and pub.get("hard_global_source_integrity_still_fail_closed") is True
                and pub.get("hard_business_source_identity_rules_unchanged") is True):
            validate_progressive_input(contract, now)
            return "progressive_deterministic"
    # Unknown or legacy policy stays strict; no fallback from a failing check.
    validate_input(now)
    return "legacy_input"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["input", "ready", "committed"])
    parser.add_argument("--now-utc")
    args = parser.parse_args()
    now = parse_utc(args.now_utc, "--now-utc") if args.now_utc else datetime.now(timezone.utc)
    if args.mode == "input":
        validate_input(now)
        print("Daily handoff input is valid")
    elif args.mode == "ready":
        validate_ready(now)
        print("Daily ready handoff is valid")
    else:
        route = validate_committed_handoff(now)
        print(f"Committed daily handoff valid: {route}")


if __name__ == "__main__":
    main()

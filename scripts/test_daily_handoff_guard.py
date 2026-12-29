import hashlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

import validate_daily_handoff as guard


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")


def expect_fail(fn, text):
    try:
        fn()
    except SystemExit as exc:
        if text not in str(exc):
            raise AssertionError(f"Expected {text!r}, got {exc!r}")
    else:
        raise AssertionError(f"Expected failure containing {text!r}")


def main():
    with TemporaryDirectory() as td:
        root = Path(td)
        guard.CONTRACT = root / "contract.json"
        guard.PAYLOAD = root / "payload.json"
        guard.READY_JSON = root / "latest.json"
        guard.READY_MD = root / "latest.md"

        write_json(guard.CONTRACT, {
            "timezone": "Europe/Samara",
            "night_input_freshness": {
                "source_timestamp_field": "source_mailing_updated_at_utc",
                "maximum_age_hours_at_preparation": 18,
            },
            "daily_ready_manifest": {
                "required_fields": [
                    "schema_version",
                    "status",
                    "source_mailing_updated_at_utc",
                    "intended_delivery_local_date",
                    "prepared_at_utc",
                    "ready_text_sha256",
                ],
                "schema_version_value": 1,
                "status_complete_value": "complete",
            },
        })
        write_json(guard.PAYLOAD, {
            "status": "complete",
            "source_mailing_updated_at_utc": "2026-08-29T00:30:00+00:00",
            "ai_queue_count": 0,
        })
        now = datetime(2026, 8, 29, 1, 0, tzinfo=timezone.utc)
        guard.validate_input(now)

        stale = json.loads(guard.PAYLOAD.read_text(encoding="utf-8"))
        stale["source_mailing_updated_at_utc"] = "2026-08-28T00:00:00+00:00"
        write_json(guard.PAYLOAD, stale)
        expect_fail(lambda: guard.validate_input(now), "stale")

        stale["source_mailing_updated_at_utc"] = "2026-08-29T00:30:00+00:00"
        write_json(guard.PAYLOAD, stale)
        text = "ready mailing\n"
        guard.READY_MD.write_text(text, encoding="utf-8")
        valid_manifest = {
            "schema_version": 1,
            "status": "complete",
            "source_mailing_updated_at_utc": "2026-08-29T00:30:00+00:00",
            "intended_delivery_local_date": "2026-08-29",
            "prepared_at_utc": "2026-08-29T00:50:00+00:00",
            "ready_text_sha256": hashlib.sha256(text.encode()).hexdigest(),
        }
        write_json(guard.READY_JSON, valid_manifest)
        guard.validate_ready(now)

        missing_schema = dict(valid_manifest)
        missing_schema.pop("schema_version")
        write_json(guard.READY_JSON, missing_schema)
        expect_fail(lambda: guard.validate_ready(now), "missing required fields")

        wrong_hash = dict(valid_manifest)
        wrong_hash["ready_text_sha256"] = "0" * 64
        write_json(guard.READY_JSON, wrong_hash)
        expect_fail(lambda: guard.validate_ready(now), "text hash mismatch")

        wrong_source = dict(valid_manifest)
        wrong_source["source_mailing_updated_at_utc"] = "2026-08-28T00:30:00+00:00"
        write_json(guard.READY_JSON, wrong_source)
        expect_fail(lambda: guard.validate_ready(now), "different commercial snapshot")


        # Explicitly keep legacy input/ready checks strict even though current
        # site publication may have unresolved semantic work.
        guard.READY_JSON.unlink()
        guard.READY_MD.unlink()
        contract = json.loads(guard.CONTRACT.read_text())
        contract["night_input_freshness"]["maximum_age_hours_at_preparation"] = 30
        contract["morning_delivery"] = {"enabled": False, "deprecated": True}
        contract["daily_ready_manifest"].update(
            deprecated=True, not_part_of_current_user_delivery=True)
        write_json(guard.CONTRACT, contract)
        guard.PROGRESSIVE_CONTRACT = root / "progressive.json"
        guard.STORE = root / "store.json"
        guard.FAMILY = root / "family.json"
        guard.MAILING = root / "mailing.json"
        guard.TASTE_QUEUE = root / "taste.jsonl"
        guard.PURCHASE_CONTEXT = root / "purchase.jsonl"
        guard.PROGRESSIVE_CONTEXT = root / "progressive.jsonl"
        publication = dict(semantic_queue_may_be_nonzero=True,
            zero_semantic_results_is_publishable=True,
            current_deterministic_catalogue_required=True,
            hard_global_source_integrity_still_fail_closed=True,
            hard_business_source_identity_rules_unchanged=True)
        write_json(guard.PROGRESSIVE_CONTRACT, {"publication": publication})
        stamp = "2026-08-29T00:30:00+00:00"
        payload = dict(status="degraded", source_mailing_updated_at_utc=stamp,
            complete_family_partition=True, source_family_count=3,
            ready_without_ai_count=0, deterministically_excluded_without_ai_count=1,
            ai_queue_count=2, purchase_context_line_count=2, progressive_candidate_count=2,
            semantic_completeness=dict(status="degraded", scope_partition_complete=True,
                sufficiently_complete_for_publication=False, unresolved_semantic_count=2,
                resolved_semantic_count=0, source_family_count=3,
                total_relevant_semantic_scope=2, unresolved_scope_source_mailing_updated_at_utc=stamp))
        store = dict(status="complete", discovery_source_updated_at_utc=stamp,
                     classification_complete=True, source_item_count=3,
                     classified_source_candidate_count=3)
        family = dict(status="complete", source_updated_at_utc=stamp,
                      complete_coverage_of_nonexcluded_candidates=True,
                      family_count=3, source_item_count=3)
        mailing = dict(source_updated_at_utc=stamp, manifest_updated_at_utc=stamp,
                       source_complete=True, item_count=3, source_item_count=3)
        write_json(guard.PAYLOAD, payload)
        write_json(guard.STORE, store)
        write_json(guard.FAMILY, family)
        write_json(guard.MAILING, mailing)
        for path in (guard.TASTE_QUEUE, guard.PURCHASE_CONTEXT, guard.PROGRESSIVE_CONTEXT):
            path.write_text("{}\x0a{}\x0a")
        assert guard.validate_committed_handoff(now) == "progressive_deterministic"
        expect_fail(lambda: guard.validate_input(now), "not complete")
        deadline = guard.parse_utc(stamp, "source") + timedelta(hours=30)
        assert guard.validate_committed_handoff(deadline) == "progressive_deterministic"
        expect_fail(lambda: guard.validate_committed_handoff(deadline + timedelta(microseconds=1)), "stale")
        # No timing-based exception: the same open semantic queue can only
        # pass AFTER deterministic materials are fully source-aligned.
        for path, original, changes, message in (
            (guard.PAYLOAD, payload, {"complete_family_partition": False}, "partition"),
            (guard.PAYLOAD, payload, {"source_family_count": 4}, "arithmetic"),
            (guard.PAYLOAD, payload, {"status": "complete"}, "semantic completeness"),
            (guard.PAYLOAD, payload, {"status": "pending"}, "unrecognized"),
            (guard.PAYLOAD, payload, {"source_mailing_updated_at_utc": ""}, "missing"),
            (guard.STORE, store, {"status": "partial"}, "identity"),
            (guard.STORE, store, {"classification_complete": False}, "coverage"),
            (guard.FAMILY, family, {"source_updated_at_utc": "wrong"}, "identity"),
            (guard.MAILING, mailing, {"item_count": 4}, "count mismatch"),
        ):
            write_json(path, {**original, **changes})
            expect_fail(lambda: guard.validate_committed_handoff(now), message)
            write_json(path, original)
        guard.TASTE_QUEUE.write_text("{}\x0a")
        expect_fail(lambda: guard.validate_committed_handoff(now), "queue/context")
        guard.TASTE_QUEUE.write_text("{}\x0a{}\x0a")
        # Legacy artifact, even a lone file, must not be bypassed.
        write_json(guard.READY_JSON, valid_manifest)
        expect_fail(lambda: guard.validate_committed_handoff(now), "not complete")
        # Explicit legacy path still checks both artifacts/source/hash.
        write_json(guard.PAYLOAD, {**payload, "status": "complete", "ai_queue_count": 0})
        expect_fail(lambda: guard.validate_committed_handoff(now), "not both present")
        guard.READY_MD.write_text(text)
        assert guard.validate_committed_handoff(now) == "legacy_ready"
        guard.READY_JSON.unlink()
        guard.READY_MD.unlink()
        write_json(guard.PAYLOAD, payload)
        write_json(guard.PROGRESSIVE_CONTRACT, {"publication": {**publication,
            "hard_global_source_integrity_still_fail_closed": False}})
        expect_fail(lambda: guard.validate_committed_handoff(now), "not complete")
        write_json(guard.PROGRESSIVE_CONTRACT, {"publication": publication})
        assert guard.validate_committed_handoff(now) == "progressive_deterministic"

    print("Daily handoff guard regression tests passed")


if __name__ == "__main__":
    main()

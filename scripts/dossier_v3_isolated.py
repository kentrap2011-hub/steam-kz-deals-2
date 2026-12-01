#!/usr/bin/env python3
"""Offline-only Dossier V3 one-pass table intake and Deep-facing preview.

NEVER canonical acceptance, live producer, Deep eligibility or GitHub issuer.
A separate GitHub-controlled transport/identity authority is required before
this experimental implementation could become operational. No network calls.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = ROOT / "config/dossier_v3_table.schema.json"
CONTRACT_PATH = ROOT / "config/dossier_v3_isolated_contract.json"
MARKER = ".dossier_v3_isolated_fixture"
MARKER_VALUE = "DOSSIER_V3_OFFLINE_ISOLATED_FIXTURE_ONLY\n"
ASSIGNMENT_SCHEMA = "DOSSIER-V3-FIXTURE-ASSIGNMENT-V1"
RECEIPT_SCHEMA = "DOSSIER-V3-ISOLATED-RECEIPT-V1"
PREVIEW_SCHEMA = "DOSSIER-V3-DEEP-SANDBOX-PREVIEW-V1"
APPID_RE = re.compile(r"[1-9][0-9]*\Z")
UNKNOWN_EXACT = {"", "не применимо", "не установлено", "неизвестно", "нет данных", "n/a", "unknown"}
YEAR_KEYS = ("original_work_year", "target_edition_year")
IDENTITY_KEYS = ("title", "steam_appid") + YEAR_KEYS
OBSERVATION_FIELDS = (
    "game_concept", "gameplay_mechanics_and_feel", "positives", "negatives",
    "progression_and_upgrades", "difficulty_and_accessibility",
    "game_modes_and_coop", "structure_and_pacing", "length_variety_replay",
    "technical_and_localization", "additional_nuances_and_unknowns",
    "edition_scope",
)


def _json_read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _serialized(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def sha256(value):
    return hashlib.sha256(_serialized(value).encode("utf-8")).hexdigest()


def _is_year(value):
    return value is None or (
        type(value) is int and 1950 <= value <= 2200
    )


def validate_table(doc, *, assignment=None):
    """Check exact table shape and frozen identity, never claim semantic quality."""
    schema = _json_read(SCHEMA_PATH)
    if not isinstance(doc, dict):
        raise ValueError("V3 table must be a JSON object")
    required = set(schema["required"])
    if set(doc) != required:
        raise ValueError(
            "V3 table key mismatch: missing=" + repr(sorted(required - set(doc)))
            + " extra=" + repr(sorted(set(doc) - required))
        )
    if not isinstance(doc["title"], str) or not doc["title"].strip():
        raise ValueError("V3 title must be a non-empty string")
    if not isinstance(doc["steam_appid"], str) or not APPID_RE.fullmatch(doc["steam_appid"]):
        raise ValueError("V3 steam_appid must be a positive numeric string")
    for field in YEAR_KEYS:
        if not _is_year(doc[field]):
            raise ValueError(field + " must be a year 1950..2200 or null")
    for field in required - set(IDENTITY_KEYS):
        if not isinstance(doc[field], str):
            raise ValueError(field + " must be free-form text (empty permitted)")
    if assignment is not None:
        if doc["steam_appid"] != assignment["appid"] or doc["title"] != assignment["title"]:
            raise ValueError("V3 exact assigned AppID/title/edition mismatch")
        if assignment["identity_verified"] is not True:
            raise ValueError("V3 fixture identity is not verified for preview")
        # A non-null original work year is required to emulate a safe future
        # Deep identity gate. A different storefront year is NOT compared.
        if doc["original_work_year"] is None or doc["target_edition_year"] is None:
            raise ValueError("V3 unresolved original or target edition year")
        for field in YEAR_KEYS:
            if assignment[field] is not None and doc[field] != assignment[field]:
                raise ValueError("V3 known assigned original/edition year mismatch: " + field)
    return doc


def validate_assignment(document):
    """Fixture manifest, NOT an authenticated GitHub production grant."""
    if not isinstance(document, dict) or set(document) != {"schema", "items"}:
        raise ValueError("invalid fixture assignment document")
    if document["schema"] != ASSIGNMENT_SCHEMA:
        raise ValueError("wrong fixture assignment schema")
    items = document["items"]
    if not isinstance(items, list) or not items:
        raise ValueError("fixture requires assigned items")
    by_appid = {}
    keys = {"appid", "title", *YEAR_KEYS, "identity_verified"}
    for item in items:
        if not isinstance(item, dict) or set(item) != keys:
            raise ValueError("invalid assigned item keys")
        appid = item["appid"]
        if not isinstance(appid, str) or not APPID_RE.fullmatch(appid):
            raise ValueError("invalid assigned AppID")
        if not isinstance(item["title"], str) or not item["title"].strip():
            raise ValueError("invalid assigned title")
        if not all(_is_year(item[k]) for k in YEAR_KEYS):
            raise ValueError("invalid assigned years")
        if type(item["identity_verified"]) is not bool:
            raise ValueError("identity_verified must be boolean")
        if appid in by_appid:
            raise ValueError("duplicate AppID in fixture assignment")
        by_appid[appid] = item
    return by_appid


def _fixture(root):
    path = Path(root).resolve()
    # Writes are *never* permitted in the repository checkout (main or branch).
    if path == ROOT or ROOT in path.parents or path in ROOT.parents:
        raise ValueError("fixture root may not overlap the repository")
    if not path.is_dir() or not (path / MARKER).is_file():
        raise ValueError("explicit isolated fixture marker is required")
    if (path / MARKER).read_text(encoding="utf-8") != MARKER_VALUE:
        raise ValueError("invalid isolated fixture marker")
    contract = _json_read(CONTRACT_PATH)
    if (
        contract["status"] != "implemented_inactive_sandbox_fixture_only"
        or contract["activation"]["production_enabled"] is not False
        or contract["activation"]["normal_deep_eligible"] is not False
    ):
        raise ValueError("V3 isolation contract is not in inert fixture mode")
    return path


def _path(root, relative):
    path = root / relative
    if not path.resolve().is_relative_to(root):
        raise ValueError("fixture path escapes isolated root")
    return path


def _load_candidate(root, appid):
    if not isinstance(appid, str) or not APPID_RE.fullmatch(appid):
        raise ValueError("invalid AppID argument")
    assignments = _json_read(_path(root, "assignment.json"))
    by_appid = validate_assignment(assignments)
    if appid not in by_appid:
        raise ValueError("AppID not assigned in this fixture")
    doc = _json_read(_path(root, "incoming/App_" + appid + ".json"))
    validate_table(doc, assignment=by_appid[appid])
    return assignments, doc


def _exclusive_link_json(path, value):
    """Only add a file if absent; staging uses a temporary file in same folder."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() or path.is_symlink():
        raise FileExistsError("create-only target already exists: " + str(path))
    fd, tempname = tempfile.mkstemp(prefix=".v3-", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.link(tempname, path)  # Atomic no-overwrite creation on local filesystem.
    finally:
        Path(tempname).unlink(missing_ok=True)


def ingest_fixture(fixture_root, appid):
    """One exact game, isolated create-only artifact + receipt; not Git acceptance."""
    root = _fixture(fixture_root)
    assignments, doc = _load_candidate(root, appid)
    accepted = _path(root, "accepted/App_" + appid + ".json")
    receipt_path = _path(root, "receipts/App_" + appid + ".json")
    if accepted.exists() or accepted.is_symlink() or receipt_path.exists() or receipt_path.is_symlink():
        raise FileExistsError("V3 create-only slot is already occupied")
    digest = sha256(doc)
    receipt = {
        "schema": RECEIPT_SCHEMA,
        "status": "isolated_fixture_only_not_canonical_Deep_ready",
        "appid": appid,
        "title": doc["title"],
        "table_content_sha256": digest,
        "assignment_sha256": sha256(assignments),
        "accepted_path": "accepted/App_" + appid + ".json",
        "recorded_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    added = False
    try:
        _exclusive_link_json(accepted, doc)
        added = True
        _exclusive_link_json(receipt_path, receipt)
    except Exception:
        if added:
            accepted.unlink(missing_ok=True)
        raise
    return receipt


def verified_fixture_record(fixture_root, appid):
    """Fail closed on missing/corrupt exact digest, identity, assignment or receipt."""
    root = _fixture(fixture_root)
    assignments, candidate = _load_candidate(root, appid)
    by_appid = validate_assignment(assignments)
    receipt_path = _path(root, "receipts/App_" + appid + ".json")
    accepted_path = _path(root, "accepted/App_" + appid + ".json")
    receipt = _json_read(receipt_path)
    doc = _json_read(accepted_path)
    validate_table(doc, assignment=by_appid[appid])
    expected_keys = {
        "schema", "status", "appid", "title", "table_content_sha256",
        "assignment_sha256", "accepted_path", "recorded_at_utc",
    }
    if (
        not isinstance(receipt, dict) or set(receipt) != expected_keys
        or receipt.get("schema") != RECEIPT_SCHEMA
        or receipt.get("status") != "isolated_fixture_only_not_canonical_Deep_ready"
        or receipt.get("appid") != appid
        or receipt.get("title") != doc["title"]
        or receipt.get("accepted_path") != "accepted/App_" + appid + ".json"
        or receipt.get("assignment_sha256") != sha256(assignments)
        or receipt.get("table_content_sha256") != sha256(doc)
        or sha256(candidate) != sha256(doc)  # Candidate cannot change after ingest.
    ):
        raise ValueError("V3 isolated receipt/assignment/digest mismatch")
    return doc, receipt


def deep_preview(fixture_root, appid):
    """Lossless, non-authoritative projection. Existing Deep cannot ingest this."""
    doc, receipt = verified_fixture_record(fixture_root, appid)
    observations = []
    for field in OBSERVATION_FIELDS:
        value = doc[field]
        if not value.strip() or value.strip().casefold() in UNKNOWN_EXACT:
            continue
        sentiment = "positive" if field == "positives" else (
            "negative" if field == "negatives" else "neutral"
        )
        observations.append({
            "source_field": field,
            "statement": value,  # NEVER summarize or cut semantically dense text.
            "sentiment": sentiment,
            "support_status": "researcher_supplied_not_independently_verified",
        })
    conflicts = []
    value = doc["conflicting_views"]
    if value.strip() and value.strip().casefold() not in UNKNOWN_EXACT:
        conflicts.append({
            "source_field": "conflicting_views", "statement": value,
            "support_status": "researcher_supplied_not_independently_verified",
        })
    negatives = [
        {"kind": "observation", "index": i}
        for i, row in enumerate(observations)
        if row["sentiment"] in {"negative", "mixed"}
    ]
    negatives.extend(
        {"kind": "conflict", "index": i} for i in range(len(conflicts))
    )
    return {
        "schema": PREVIEW_SCHEMA,
        "preview_only": True,
        "normal_deep_eligible": False,
        "appid": doc["steam_appid"],
        "title": doc["title"],
        "original_work_year": doc["original_work_year"],
        "target_edition_year": doc["target_edition_year"],
        "source_table_sha256": sha256(doc),
        "source_fixture_receipt_sha256": sha256(receipt),
        "raw_table": doc,  # Every field survives, incl. uncertainties and URLs.
        "observations": observations,
        "conflicts": conflicts,
        "negative_candidate_refs": negatives,
        "dossier_compatibility_binding": {
            "contract": PREVIEW_SCHEMA, "sandbox_only": True,
            "table_sha256": sha256(doc),
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("validate", "ingest", "preview"))
    parser.add_argument("--fixture-root", required=True)
    parser.add_argument("--appid", required=True)
    args = parser.parse_args()
    root = _fixture(args.fixture_root)
    if args.operation == "validate":
        _, doc = _load_candidate(root, args.appid)
        result = {"valid": True, "table_sha256": sha256(doc), "canonical_deep_ready": False}
    elif args.operation == "ingest":
        result = ingest_fixture(root, args.appid)
    else:
        result = deep_preview(root, args.appid)
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

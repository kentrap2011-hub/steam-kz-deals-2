#!/usr/bin/env python3
"""GitHub-owned read-only projection of the fixed Dossier assignment snapshot.

The projection is not a second assignment authority. Keep the original manifest,
candidate identity, receipt history and intake unchanged.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

from dossier_v3_canonical import (
    ROOT, MANIFEST, STORE, RECEIPTS, INBOX, SNAPSHOT, APPID, CANDIDATE,
    DOC_SCHEMA, RECEIPT_SCHEMA, _valid_time, enabled, table_sha256,
)
from taste_steam_review_dossier import atomic_write_json
from taste_steam_review_dossier_daily import load_contract
from dossier_lean_canonical_dual import versioned_dossier_state
from taste_steam_review_dossier_strict import dossier_state_strict

OUTPUT = Path("data/production/pre_ai/dossier_v3_manual_work.json")
LEGACY = Path("data/cache/taste_steam_review_dossiers")
SCHEMA = "DOSSIER-V3-MANUAL-WORK-V1"


def read(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"missing/unsafe Dossier file: {path.name}")
    return json.loads(path.read_text(encoding="utf-8"))


def blob_sha(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def assignment(manifest):
    if (manifest.get("schema") != "TASTE-STEAM-REVIEW-DOSSIER-WORK-V2"
            or manifest.get("schema_version") != 2
            or manifest.get("status") not in {"work_required", "complete"}
            or type(manifest.get("ttl_days")) is not int
            or not 1 <= manifest["ttl_days"] <= 365
            or not SNAPSHOT.fullmatch(str(manifest.get("snapshot_id", "")))
            or not isinstance(manifest.get("items"), list)
            or not isinstance(manifest.get("prepared_required_items"), list)):
        raise ValueError("invalid source Dossier manifest")
    by_id = {}
    for item in manifest["items"]:
        appid, title = item["appid"], item["title"]
        if not APPID.fullmatch(str(appid)) or not isinstance(appid, str) or not isinstance(title, str) or not title or appid in by_id:
            raise ValueError("invalid/duplicate source identity")
        by_id[appid] = item
    seen = set()
    for item in manifest["prepared_required_items"]:
        appid, title = item["appid"], item["title"]
        if appid in seen or appid not in by_id or by_id[appid]["title"] != title:
            raise ValueError("required assignment identity mismatch")
        seen.add(appid)
    return by_id


def accepted_history(root):
    """Use only canonical GitHub receipt/store pairs, not submitted JSON."""
    history = defaultdict(list)
    blocked = set()
    for path in sorted((root / RECEIPTS).glob("*.json")):
        match = CANDIDATE.fullmatch(path.name)
        if not match:
            continue
        appid, snapshot = match.groups()
        blocked.add((appid, snapshot))  # immutable slot, even if a receipt is damaged
        try:
            receipt = read(path)
            doc = read(root / STORE / path.name)
            generated = _valid_time(doc.get("generated_at_utc"))
            expires = _valid_time(doc.get("expires_at_utc"))
            if (receipt.get("schema") != RECEIPT_SCHEMA
                    or receipt.get("status") != "github_canonical_writer_published"
                    or doc.get("schema") != DOC_SCHEMA
                    or receipt.get("appid") != appid or doc.get("appid") != appid
                    or receipt.get("snapshot_id") != snapshot
                    or receipt.get("title") != doc.get("title")
                    or receipt.get("generated_at_utc") != doc.get("generated_at_utc")
                    or receipt.get("expires_at_utc") != doc.get("expires_at_utc")
                    or receipt.get("canonical_sha256") != table_sha256(doc)
                    or generated is None or expires is None or generated >= expires):
                raise ValueError("invalid receipt/store binding")
            history[appid].append((generated, expires, doc["title"], snapshot))
        except (ValueError, KeyError, TypeError, OSError, AttributeError):
            history[appid].append((None, None, None, snapshot))
    return history, blocked


def legacy_history(root, appid, title, *, now, ttl, contract):
    path = root / LEGACY / f"App_{appid}.json"
    if not path.exists() and not path.is_symlink():
        return False, None, False
    try:
        doc = read(path)
        date = _valid_time(doc.get("generated_at_utc"))
    except (ValueError, TypeError, OSError, AttributeError):
        return True, None, False
    # Match the existing legacy manifest builder's compatibility/TTL policy.
    expires = _valid_time(doc.get("expires_at_utc"))
    if date is None or date > now or expires is None or expires <= now:
        return True, date, False
    try:
        if doc.get("schema") == "DOSSIER-NOTES-V2-LEAN-FINAL-V1":
            state, _ = versioned_dossier_state(
                doc, contract, store_dir=root / LEGACY, appid=appid,
                now=now, expected_title=title, expected_ttl_days=ttl,
            )
        else:
            state = dossier_state_strict(
                doc, contract, now=now, expected_appid=appid,
                expected_title=title, expected_ttl_days=ttl,
            )
        return True, date, state == "fresh"
    except (ValueError, KeyError, TypeError, OSError, AttributeError):
        return True, date, False


def build_projection(root, *, now=None):
    root = Path(root)
    now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    raw = (root / MANIFEST).read_bytes()
    manifest = json.loads(raw)
    by_id = assignment(manifest)
    snapshot = manifest["snapshot_id"]
    history, blocked = accepted_history(root)
    legacy_contract = load_contract(root / "config/taste_steam_review_dossier_contract.json")
    counts = Counter()
    ordered = []
    for index, row in enumerate(manifest["prepared_required_items"]):
        appid, title = row["appid"], row["title"]
        records = history.get(appid, [])
        # A current-snapshot receipt is immutable; never assign this slot again.
        if (appid, snapshot) in blocked:
            valid_slot = any(r[0] is not None and r[0] <= now and r[2] == title and r[3] == snapshot for r in records)
            counts["accepted_current_snapshot" if valid_slot else "blocked_receipt"] += 1
            continue
        slot = root / INBOX / f"App_{appid}--{snapshot}.json"
        if slot.exists() or slot.is_symlink():
            counts["already_submitted"] += 1
            continue
        dated = [r for r in records if r[0] is not None and r[0] <= now]
        latest = max(dated, key=lambda r: (r[0], r[3]), default=None)
        if latest and len(dated) == len(records) and latest[2] == title and latest[1] > now:
            counts["fresh_v3"] += 1
            continue
        # Also recognize OLD/Lean history and newly accepted compatible legacy
        # evidence, without treating an invalid legacy record as fresh.
        old_exists, old_date, old_fresh = legacy_history(
            root, appid, title, now=now, ttl=manifest["ttl_days"], contract=legacy_contract)
        if old_fresh:
            counts["fresh_legacy"] += 1
            continue
        previous = bool(records or old_exists or row.get("reason") == "refresh_required"
                        or by_id[appid].get("state") in {"stale", "invalid", "invalid_future"})
        dates = [r[0] for r in dated]
        if old_date is not None and old_date <= now:
            dates.append(old_date)
        last = max(dates, default=None)
        reason = "refresh_required" if previous else "missing_dossier"
        counts[reason] += 1
        # All never-researched games first, then oldest known last research.
        # Unknown dates are last among refreshes, never treated as new.
        key = (int(previous), int(previous and last is None),
               last or datetime.min.replace(tzinfo=timezone.utc), index)
        ordered.append((key, {"appid": appid, "title": title, "reason": reason,
                              "last_researched_at_utc": last.isoformat() if last else None}))
    rows = [r for _, r in sorted(ordered, key=lambda pair: pair[0])]
    return {"schema": SCHEMA, "owner": "github_control_plane",
            "source_manifest_blob_sha": blob_sha(raw), "snapshot_id": snapshot,
            "status": "work_required" if rows else "scope_exhausted",
            "source_required_count": len(manifest["prepared_required_items"]),
            "work_count": len(rows), "counts": dict(sorted(counts.items())),
            "ordered_items": rows}


def main():
    if not enabled("writer"):
        print("V3 inactive: manual work projection not refreshed")
        return
    projection = build_projection(ROOT)
    atomic_write_json(ROOT / OUTPUT, projection)
    print(json.dumps({k: v for k, v in projection.items() if k != "ordered_items"},
                     ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()

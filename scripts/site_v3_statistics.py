#!/usr/bin/env python3
"""Read-only, provenance-checked V3 statistics for the existing site-status job.

The current GitHub-issued Dossier manifest defines the denominator. Previous
snapshots are historical research, never current-snapshot completions.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path

import dossier_v3_canonical as v3


def _utc(value):
    parsed = v3._valid_time(value)
    if parsed is None:
        raise ValueError("V3 statistics require a valid UTC timestamp")
    return parsed


MANUAL_WORK = Path("data/production/pre_ai/dossier_v3_manual_work.json")
MANUAL_COUNT_KEYS = {
    "accepted_current_snapshot", "fresh_v3", "fresh_legacy",
    "refresh_required", "missing_dossier", "already_submitted", "blocked_receipt",
}


def manual_progress(queue, *, snapshot, manifest_blob, required_count,
                    accepted_count, accepted_today):
    """Display-only partition of the GitHub-owned work projection.

    Sparse known count keys mean zero. Unknown/unbound/malformed input is not
    evidence of zero work. Submitted and blocked slots are never ready.
    """
    unavailable = {"state": "unavailable"}
    if not isinstance(queue, dict):
        return unavailable
    counts = queue.get("counts")
    if (queue.get("schema") != "DOSSIER-V3-MANUAL-WORK-V1"
            or queue.get("owner") != "github_control_plane"
            or queue.get("snapshot_id") != snapshot
            or queue.get("source_manifest_blob_sha") != manifest_blob
            or type(queue.get("source_required_count")) is not int
            or queue["source_required_count"] != required_count
            or not isinstance(counts, dict)
            or not set(counts) <= MANUAL_COUNT_KEYS
            or any(type(n) is not int or n < 0 for n in counts.values())
            or sum(counts.values()) != required_count
            or counts.get("accepted_current_snapshot", 0) != accepted_count
            or type(accepted_today) is not int
            or not 0 <= accepted_today <= accepted_count):
        return unavailable
    refresh = counts.get("refresh_required", 0)
    missing = counts.get("missing_dossier", 0)
    pending = counts.get("already_submitted", 0) + counts.get("blocked_receipt", 0)
    rows = queue.get("ordered_items")
    if (type(queue.get("work_count")) is not int
            or queue["work_count"] != refresh + missing
            or queue.get("status") != ("work_required" if refresh + missing else "scope_exhausted")
            or not isinstance(rows, list) or len(rows) != refresh + missing
            or any(not isinstance(row, dict) or not isinstance(row.get("appid"), str)
                   or row.get("reason") not in {"refresh_required", "missing_dossier"} for row in rows)
            or len({row["appid"] for row in rows}) != len(rows)
            or sum(row["reason"] == "refresh_required" for row in rows) != refresh):
        return unavailable
    fresh = (counts.get("fresh_v3", 0) + counts.get("fresh_legacy", 0)
             + accepted_count - accepted_today)
    ready = accepted_today + fresh
    return {
        "state": "partial" if pending else "available",
        "total": required_count,
        "today": accepted_today,
        "fresh": fresh,
        "refresh": refresh,
        "missing": missing,
        "unconfirmed": pending,
        "ready": ready,
        "remaining": required_count - ready,
    }


def read_manual_progress(root, *, snapshot, required_count, accepted_count, accepted_today):
    try:
        raw = (root / v3.MANIFEST).read_bytes()
        manifest_blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        path = root / MANUAL_WORK
        if path.is_symlink():
            return {"state": "unavailable"}
        queue = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"state": "unavailable"}
    return manual_progress(queue, snapshot=snapshot, manifest_blob=manifest_blob,
                           required_count=required_count, accepted_count=accepted_count,
                           accepted_today=accepted_today)


@v3.read_only_git_snapshot
def build(repo_root=v3.ROOT, *, now=None):
    root = Path(repo_root).resolve()
    if not v3.enabled("reader"):
        return {"dossier_v3_observability": "disabled"}

    manifest, _ = v3._current_manifest(root)
    snapshot = manifest["snapshot_id"]
    issued = {
        str(item["appid"]): item["title"]
        for item in manifest["prepared_required_items"]
    }
    if len(issued) != len(manifest["prepared_required_items"]):
        raise ValueError("V3 manifest has duplicate required AppIDs")
    total = int(manifest.get("eligible_scope_count", len(manifest["items"])))
    if total < len(issued):
        raise ValueError("V3 required work exceeds eligible scope")

    store_dir = root / v3.STORE
    receipt_dir = root / v3.RECEIPTS
    stored = {p.name: p for p in store_dir.glob("*.json")} if store_dir.is_dir() else {}
    receipts = {p.name: p for p in receipt_dir.glob("*.json")} if receipt_dir.is_dir() else {}
    if set(stored) != set(receipts):
        raise ValueError("V3 store/receipt inventory does not match")

    current_count = historical_count = accepted_today = 0
    current_last_write = None
    latest_accepted = None
    seen_current = set()
    now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    for name in sorted(stored):
        match = v3.CANDIDATE.fullmatch(name)
        if not match:
            raise ValueError("V3 accepted file name is not canonical")
        appid, record_snapshot = match.groups()
        raw = stored[name].read_bytes()
        doc = json.loads(raw.decode("utf-8"))
        generated = _utc(doc.get("generated_at_utc"))
        # Historical accepted work may have expired. Verify it at publication
        # time for historical accounting, never as current active evidence.
        check_at = now if record_snapshot == snapshot else generated + timedelta(seconds=1)
        validated = v3.inspect_accepted(
            {
                "path": str(v3.STORE / name),
                "doc": doc,
                "content_sha256": hashlib.sha256(raw).hexdigest(),
            },
            repo_root=root, now=check_at, stage="reader",
            expected_appid=appid,
            expected_title=issued.get(appid) if record_snapshot == snapshot else None,
        )
        accepted_at = validated["receipt"]["generated_at_utc"]
        if latest_accepted is None or accepted_at > latest_accepted:
            latest_accepted = accepted_at
        if record_snapshot == snapshot:
            if appid not in issued or appid in seen_current:
                raise ValueError("V3 accepted AppID is unissued or duplicated for current snapshot")
            seen_current.add(appid)
            current_count += 1
            if _utc(accepted_at).date() == now.date():
                accepted_today += 1
            if current_last_write is None or accepted_at > current_last_write:
                current_last_write = accepted_at
        else:
            historical_count += 1

    # Legacy V2 progress is intentionally NOT rewritten by this projection.
    # It remains available for V2 fallback and the independent Deep pipeline.
    return {
        "dossier_v3_observability": "available",
        "dossier_v3_queue_progress": read_manual_progress(
            root, snapshot=snapshot, required_count=len(issued),
            accepted_count=current_count, accepted_today=accepted_today),
        "dossier_v3_current_snapshot_id": snapshot,
        "dossier_v3_current_total": total,
        "dossier_v3_current_accepted_count": current_count,
        "dossier_v3_current_pending_count": total - current_count,
        "dossier_v3_other_snapshots_accepted_count": historical_count,
        "dossier_v3_all_snapshots_accepted_count": current_count + historical_count,
        "dossier_v3_last_current_accept_at_utc": current_last_write,
        "dossier_v3_last_any_accept_at_utc": latest_accepted,
    }

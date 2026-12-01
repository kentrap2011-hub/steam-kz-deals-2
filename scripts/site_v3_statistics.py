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

    current_count = historical_count = 0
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
            if current_last_write is None or accepted_at > current_last_write:
                current_last_write = accepted_at
        else:
            historical_count += 1

    # Legacy V2 progress is intentionally NOT rewritten by this projection.
    # It remains available for V2 fallback and the independent Deep pipeline.
    return {
        "dossier_v3_observability": "available",
        "dossier_v3_current_snapshot_id": snapshot,
        "dossier_v3_current_total": total,
        "dossier_v3_current_accepted_count": current_count,
        "dossier_v3_current_pending_count": total - current_count,
        "dossier_v3_other_snapshots_accepted_count": historical_count,
        "dossier_v3_all_snapshots_accepted_count": current_count + historical_count,
        "dossier_v3_last_current_accept_at_utc": current_last_write,
        "dossier_v3_last_any_accept_at_utc": latest_accepted,
    }

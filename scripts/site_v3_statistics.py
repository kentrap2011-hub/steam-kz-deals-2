#!/usr/bin/env python3
"""Read-only, provenance-checked V3 statistics for the existing site-status job.

The current GitHub-issued Dossier manifest defines the denominator. Previous
snapshots are historical research, never current-snapshot completions.
"""
from __future__ import annotations

from collections import defaultdict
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
    "accepted_current_snapshot", "fresh_v3", "fresh_legacy", "historical_bundle_reuse",
    "historical_ordinary_reuse",
    "refresh_required", "missing_dossier", "already_submitted", "blocked_receipt",
    "deferred_bundle_only",
}


def manual_progress(queue, *, snapshot, manifest_blob, required_count,
                    accepted_count, accepted_today, same_day_reuse=0):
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
            or not 0 <= accepted_today <= accepted_count
            or type(same_day_reuse) is not int
            or not 0 <= same_day_reuse <= counts.get("fresh_v3", 0)):
        return unavailable
    deferred = counts.get("deferred_bundle_only", 0)
    selection = queue.get("bundle_work_selectivity")
    if deferred and (not isinstance(selection, dict)
                     or selection.get("contract") != "BUNDLE-PRIVATE-TOP150-WORK-V1"
                     or selection.get("deferred_pending_count") != deferred):
        return unavailable
    selected_required = required_count - deferred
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
    # A same-day prior-snapshot result may be reused by the current queue.
    # Move it from fresh to today, never add it again to ready.
    current_ready_today = accepted_today + same_day_reuse
    fresh = (counts.get("fresh_v3", 0) + counts.get("fresh_legacy", 0)
             + accepted_count - current_ready_today)
    historical = counts.get("historical_bundle_reuse", 0)
    ordinary_history = counts.get("historical_ordinary_reuse", 0)
    ready = current_ready_today + fresh + historical + ordinary_history
    category_pending = queue.get("review_category_pending_appids", [])
    evidence = queue.get("review_category_evidence", {})
    refresh_ids = {row["appid"] for row in rows if row["reason"] == "refresh_required"}
    if (not isinstance(category_pending, list) or not isinstance(evidence, dict)
            or any(not isinstance(aid, str) or not aid.isdigit() for aid in category_pending)
            or len(set(category_pending)) != len(category_pending)
            or len(set(category_pending) - refresh_ids) > counts.get("already_submitted", 0)
            or any(not isinstance(evidence.get(aid), dict)
                   or evidence[aid].get("changed") is not True for aid in category_pending)
            or ready + len(category_pending) > selected_required):
        return unavailable
    return {
        "state": "partial" if pending else "available",
        "total": selected_required,
        **({"deferred_bundle_only": deferred, "full_required_scope_count": required_count}
           if deferred else {}),
        "today": current_ready_today,
        **({"same_day_reuse": same_day_reuse} if same_day_reuse else {}),
        "fresh": fresh,
        **({"historical_bundle_reuse": historical} if historical else {}),
        **({"historical_ordinary_reuse": ordinary_history} if ordinary_history else {}),
        **({"review_category_pending": len(category_pending),
            "usable_dossier_count": ready + len(category_pending)} if category_pending else {}),
        "refresh": refresh,
        "missing": missing,
        "unconfirmed": pending,
        "ready": ready,
        "remaining": selected_required - ready,
    }


def _same_day_fresh_reuse(root, queue, *, snapshot, issued, history, seen_current, now,
                          projection_at=None):
    """Classify only the already verified prior-snapshot fresh_v3 queue bucket.

    No new assignment or eligibility: use the same latest-record, occupied-slot
    and category-change conditions as build_dossier_v3_manual_work. Reject a
    stale/contradictory queue census rather than subtracting an assumed overlap.
    """
    # Freshness belongs to the persisted queue census, whereas Today uses
    # the status build's UTC date. Only a proven queue commit may supply an
    # earlier clock; the default retains the original strict live census.
    fresh_at = projection_at or now
    if fresh_at > now:
        return None
    category_pending = set(queue.get("review_category_pending_appids", []))
    fresh = set()
    today = set()
    for appid, title in issued.items():
        if appid in seen_current or appid in category_pending:
            continue
        slot = root / v3.INBOX / f"App_{appid}--{snapshot}.json"
        if slot.exists() or slot.is_symlink():
            continue
        prior = history.get(appid, [])
        dated = [record for record in prior if record[0] <= now]
        latest = max(dated, key=lambda record: (record[0], record[3]), default=None)
        if (latest and len(dated) == len(prior)
                and latest[2] == title and latest[1] > fresh_at):
            if latest[0] > fresh_at:
                return None  # later acceptance cannot attest an earlier queue
            fresh.add(appid)
            if latest[0].date() == now.date():
                today.add(appid)
    pending = {row["appid"] for row in queue["ordered_items"]}
    if fresh & pending or len(fresh) != queue["counts"].get("fresh_v3", 0):
        return None
    return len(today)


def _committed_projection_clock(root, queue_raw, manifest_raw, now):
    """Bound a frozen census to the exact first-parent queue publication.

    The legacy projection has no producer clock. Its immutable commit time
    is a conservative upper bound: if expiry between generation and commit
    prevents an exact census match, remain unavailable. Do not infer a clock
    from the status timestamp or choose one just to make counts match.
    """
    try:
        if (v3._git_bytes(root, "HEAD", MANUAL_WORK) != queue_raw
                or v3._git_bytes(root, "HEAD", v3.MANIFEST) != manifest_raw):
            return None
        origin, stamp = v3._git(
            root, "log", "--first-parent", "-1", "--format=%H%x00%cI",
            "HEAD", "--", str(MANUAL_WORK)).decode().strip().split("\x00")
        if (v3._git_bytes(root, origin, MANUAL_WORK) != queue_raw
                or v3._git_bytes(root, origin, v3.MANIFEST) != manifest_raw):
            return None
        clock = _utc(stamp)
        return clock if clock <= now else None
    except (ValueError, OSError):
        return None


def read_manual_progress(root, *, snapshot, required_count, accepted_count, accepted_today,
                         same_day_reuse=0, issued=None, history=None, seen_current=None, now=None):
    try:
        raw = (root / v3.MANIFEST).read_bytes()
        manifest_blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        path = root / MANUAL_WORK
        if path.is_symlink():
            return {"state": "unavailable"}
        queue_raw = path.read_bytes()
        queue = json.loads(queue_raw.decode("utf-8"))
    except (OSError, ValueError):
        return {"state": "unavailable"}
    base = manual_progress(queue, snapshot=snapshot, manifest_blob=manifest_blob,
                           required_count=required_count, accepted_count=accepted_count,
                           accepted_today=accepted_today, same_day_reuse=same_day_reuse)
    if base["state"] == "unavailable" or history is None:
        return base
    same_day_reuse = _same_day_fresh_reuse(
        root, queue, snapshot=snapshot, issued=issued, history=history,
        seen_current=seen_current, now=now)
    if same_day_reuse is None:
        # Expiry alone can change the live fresh_v3 count after the queue
        # was persisted. Reconcile against its exact committed census, not
        # by relaxing count equality or counting today's global receipts.
        projection_at = _committed_projection_clock(root, queue_raw, raw, now)
        if projection_at is None:
            return {"state": "unavailable"}
        same_day_reuse = _same_day_fresh_reuse(
            root, queue, snapshot=snapshot, issued=issued, history=history,
            seen_current=seen_current, now=now, projection_at=projection_at)
        if same_day_reuse is None:
            return {"state": "unavailable"}
    return manual_progress(queue, snapshot=snapshot, manifest_blob=manifest_blob,
                           required_count=required_count, accepted_count=accepted_count,
                           accepted_today=accepted_today, same_day_reuse=same_day_reuse)


WRITER_EMAIL = "41898282+github-actions[bot]@users.noreply.github.com"
WRITER_SUBJECT = "data(v3): accept exact committed one-table candidates"


def _writer_introductions(root):
    """One first-parent add-only inventory scan; use only paired writer additions.

    Ambiguous, noncanonical or unavailable introductions use the independent
    full reader below. This is archival count evidence, not Deep eligibility.
    """
    try:
        raw = v3._git(root, "log", "--first-parent", "--diff-filter=A", "--no-renames",
                      "--format=%x1e%H%x1f%ae%x1f%s", "--name-only", "HEAD", "--",
                      str(v3.STORE), str(v3.RECEIPTS)).decode("utf-8")
    except (ValueError, OSError):
        return {}  # No shortcut if the exact introduction census is unavailable.
    introduced = {}
    for chunk in raw.split("\x1e"):
        lines = chunk.splitlines()
        if not lines:
            continue
        header = lines[0].split("\x1f", 2)
        if len(header) != 3:
            continue
        sha, email, subject = header
        for path in lines[1:]:
            path = path.strip()
            if not (path.startswith(str(v3.STORE) + "/") or
                    path.startswith(str(v3.RECEIPTS) + "/")):
                continue
            # Reintroduced paths are not append-only and cannot use this route.
            if path in introduced:
                introduced[path] = None
            else:
                introduced[path] = (sha if email == WRITER_EMAIL and subject == WRITER_SUBJECT else None)
    return introduced


def _archived_writer_receipt(record, root, introductions, *, expected_appid, now):
    """Recount an unchanged, already accepted archival pair; never grant Deep authority."""
    path = Path(record["path"])
    receipt_path = v3.RECEIPTS / path.name
    origin = introductions.get(path.as_posix())
    if not origin or introductions.get(receipt_path.as_posix()) != origin:
        return None
    doc, appid, snapshot, store, receipt_path, raw, raw_receipt, receipt = (
        v3._committed_record_pair(record, root, expected_appid))
    if (raw != v3._git_bytes(root, origin, store)
            or raw_receipt != v3._git_bytes(root, origin, receipt_path)):
        return None  # changed after writer: run full provenance, not a count shortcut
    generated = _utc(doc.get("generated_at_utc"))
    expires = _utc(doc.get("expires_at_utc"))
    ttl = receipt.get("ttl_days")
    if (type(ttl) is not int or not 1 <= ttl <= 365
            or generated > now or expires <= now or expires - generated != timedelta(days=ttl)):
        raise ValueError("V3 archival writer evidence expired or invalid")
    return {"receipt": receipt}


@v3.read_only_git_snapshot
def build(repo_root=v3.ROOT, *, now=None, reuse_archived_writer_receipts=False):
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
    today_appids = set()
    reusable_history = defaultdict(list)
    now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    introductions = (_writer_introductions(root) if reuse_archived_writer_receipts else {})
    reused_archived = 0
    # Group immutable manifest snapshots so a long historical census does not
    # constantly evict the same manifest from the scoped reader.
    for name in sorted(stored, key=lambda n: (n.rsplit("--", 1)[-1], n)):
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
        record = {"path": str(v3.STORE / name), "doc": doc,
                  "content_sha256": hashlib.sha256(raw).hexdigest()}
        validated = None
        if record_snapshot != snapshot and introductions:
            validated = _archived_writer_receipt(
                record, root, introductions, expected_appid=appid, now=check_at)
            if validated is not None:
                reused_archived += 1
        if validated is None:
            validated = v3.inspect_accepted(
                record, repo_root=root, now=check_at, stage="reader",
                expected_appid=appid,
                expected_title=issued.get(appid) if record_snapshot == snapshot else None,
            )
        receipt = validated["receipt"]
        accepted_at = receipt["generated_at_utc"]
        accepted_time = _utc(accepted_at)
        # Preserve the existing UTC calendar day, independent of manifest
        # rollover and original issuance. Deduplicate research by AppID.
        if accepted_time <= now and accepted_time.date() == now.date():
            today_appids.add(appid)
        if latest_accepted is None or accepted_at > latest_accepted:
            latest_accepted = accepted_at
        if record_snapshot == snapshot:
            if appid not in issued or appid in seen_current:
                raise ValueError("V3 accepted AppID is unissued or duplicated for current snapshot")
            seen_current.add(appid)
            current_count += 1
            if accepted_time <= now and accepted_time.date() == now.date():
                accepted_today += 1
            if current_last_write is None or accepted_at > current_last_write:
                current_last_write = accepted_at
        else:
            historical_count += 1
            if "superseded_by" not in receipt:
                reusable_history[appid].append(
                    (accepted_time, _utc(doc.get("expires_at_utc")), doc["title"], record_snapshot))

    print(f"V3_STATISTICS_ARCHIVE_REUSED={reused_archived} full_verified={len(stored)-reused_archived}")
    # Legacy V2 progress is intentionally NOT rewritten by this projection.
    # It remains available for V2 fallback and the independent Deep pipeline.
    return {
        "dossier_v3_observability": "available",
        "dossier_v3_queue_progress": read_manual_progress(
            root, snapshot=snapshot, required_count=len(issued),
            accepted_count=current_count, accepted_today=accepted_today,
            issued=issued, history=reusable_history, seen_current=seen_current, now=now),
        "dossier_v3_today_accepted_count": len(today_appids),
        "dossier_v3_current_snapshot_today_accepted_count": accepted_today,
        "dossier_v3_current_snapshot_id": snapshot,
        "dossier_v3_current_total": total,
        "dossier_v3_current_accepted_count": current_count,
        "dossier_v3_current_pending_count": total - current_count,
        "dossier_v3_other_snapshots_accepted_count": historical_count,
        "dossier_v3_all_snapshots_accepted_count": current_count + historical_count,
        "dossier_v3_last_current_accept_at_utc": current_last_write,
        "dossier_v3_last_any_accept_at_utc": latest_accepted,
    }

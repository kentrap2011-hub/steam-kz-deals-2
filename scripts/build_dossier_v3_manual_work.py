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
    DOC_SCHEMA, RECEIPT_SCHEMA, _valid_time, enabled, table_sha256, inspect_accepted, read_only_git_snapshot,
)
from taste_steam_review_dossier import atomic_write_json
from taste_steam_review_dossier_daily import load_contract
from taste_steam_review_dossier_strict import inspect_accepted_legacy

OUTPUT = Path("data/production/pre_ai/dossier_v3_manual_work.json")
GUARD = Path("data/production/pre_ai/dossier_v3_manual_external_eligibility.json")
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
            if "superseded_by" in receipt:
                from dossier_v3_canonical import is_superseded_history
                if not is_superseded_history(root, STORE / path.name):
                    raise ValueError("unproved archival receipt")
                continue
            history[appid].append((generated, expires, doc["title"], snapshot))
        except (ValueError, KeyError, TypeError, OSError, AttributeError):
            history[appid].append((None, None, None, snapshot))
    return history, blocked


def legacy_history(root, appid, title, *, now, ttl, contract, allow_historical=False):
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
    if date is None or date > now or expires is None or expires <= date:
        return True, date, False
    if expires <= now and not allow_historical:
        return True, date, False
    # Verify original evidence, not a fictional fresh expiry. All identity,
    # exact committed bytes, schema and quality checks still apply.
    checked_at = date if expires <= now else now
    try:
        inspect_accepted_legacy(
            {"path": (LEGACY / f"App_{appid}.json").as_posix(), "doc": doc,
             "content_sha256": hashlib.sha256(path.read_bytes()).hexdigest()},
            repo_root=root, now=checked_at, expected_appid=appid, expected_title=title,
            expected_ttl_days=ttl, contract=contract,
        )
        return True, date, True
    except (ValueError, KeyError, TypeError, OSError, AttributeError):
        return True, date, False


def verified_historical_v3(root, appid, title, latest, *, now):
    """Reuse only a fully verified immutable record at its original timestamp."""
    if latest is None or latest[0] is None or latest[0] > now or latest[2] != title:
        return False
    path = STORE / f"App_{appid}--{latest[3]}.json"
    try:
        raw = (root / path).read_bytes()
        doc = read(root / path)
        inspect_accepted({"path": path.as_posix(), "doc": doc,
                          "content_sha256": hashlib.sha256(raw).hexdigest()},
                         repo_root=root, now=latest[0], expected_appid=appid,
                         expected_title=title, stage="reader")
        return True
    except (ValueError, KeyError, TypeError, OSError, AttributeError):
        return False


@read_only_git_snapshot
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
    priority = set(manifest.get("bundle_member_priority_appids") or [])
    # The daily manifest is the existing fixed scope authority. Priority
    # alone is not private scope: ordinary overlaps retain ordinary policy.
    private = set(manifest.get("bundle_only_analysis_appids") or []) & set(by_id)
    selectivity, deferred = None, set()
    if "bundle_work_selectivity" in manifest:
        from bundle_work_selectivity import selection_from_manifest, deferred_private
        selectivity = selection_from_manifest(manifest)
        deferred = deferred_private(manifest, private)

    external_excluded = []
    # Frozen pre-policy worktrees have no native observation field, and do
    # not need the new reader. A present field always requires that reader.
    categories = None
    try:
        index = read(root / "data/production/shortlist/index.json")
    except (ValueError, OSError, TypeError):
        index = {}
    if isinstance(index, dict) and index.get("native_review_observations"):
        from dossier_review_category import CategoryHistory
        categories = CategoryHistory(root, now)
    category_evidence = {}
    category_pending = []
    for index, row in enumerate(manifest["prepared_required_items"]):
        appid, title = row["appid"], row["title"]
        records = history.get(appid, [])
        # The compact guard tracks independently reusable evidence. Own
        # current-snapshot writes must not invalidate a frozen manual run.
        # Evaluate this even for occupied current slots so their removal from
        # ordered_items cannot change the guard.
        prior = [r for r in records if r[3] != snapshot]
        dated = [r for r in prior if r[0] is not None and r[0] <= now]
        latest = max(dated, key=lambda r: (r[0], r[3]), default=None)
        fresh_v3 = bool(latest and len(dated) == len(prior)
                        and latest[2] == title and latest[1] > now)
        historical_v3 = bool(not fresh_v3 and latest
                             and len(dated) == len(prior)
                             and sum(r[0] == latest[0] for r in dated) == 1
                             and verified_historical_v3(root, appid, title, latest, now=now))
        old_exists, old_date, old_fresh = (False, None, False)
        historical_legacy = False
        if not fresh_v3 and not historical_v3:
            old_exists, old_date, old_fresh = legacy_history(
                root, appid, title, now=now, ttl=manifest["ttl_days"], contract=legacy_contract)
            if old_exists and not old_fresh:
                _, _, historical_legacy = legacy_history(
                    root, appid, title, now=now, ttl=manifest["ttl_days"],
                    contract=legacy_contract, allow_historical=True)
        # Re-evaluate only positively observed ordinary categories. For V3 a
        # refresh decision needs the full original receipt proof even if the
        # previous result is still inside the old 20-day interval.
        usable = fresh_v3 or old_fresh or historical_v3 or historical_legacy
        changed = False
        if usable and categories is not None and appid not in private and appid in categories.current:
            evidence = None
            if (fresh_v3 or historical_v3):
                if historical_v3 or verified_historical_v3(root, appid, title, latest, now=now):
                    try:
                        receipt = read(root / RECEIPTS / f"App_{appid}--{latest[3]}.json")
                        evidence = categories.evidence(appid, latest[0], receipt=receipt)
                    except (ValueError, KeyError, TypeError, OSError):
                        pass
            elif old_fresh or historical_legacy:
                evidence = categories.evidence(appid, old_date)
            if evidence:
                category_evidence[appid] = evidence
                changed = evidence["changed"]
        if usable and not changed:
            external_excluded.append(appid)
        # Exact slots remain authoritative and retain the original count policy.
        if (appid, snapshot) in blocked:
            valid_slot = any(r[0] is not None and r[0] <= now and r[2] == title and r[3] == snapshot for r in records)
            counts["accepted_current_snapshot" if valid_slot else "blocked_receipt"] += 1
            continue
        slot = root / INBOX / f"App_{appid}--{snapshot}.json"
        if slot.exists() or slot.is_symlink():
            counts["already_submitted"] += 1
            if changed:
                category_pending.append(appid)
            continue
        if changed:
            category_pending.append(appid)
        if fresh_v3 and not changed:
            counts["fresh_v3"] += 1
            continue
        if old_fresh and not changed:
            counts["fresh_legacy"] += 1
            continue
        if (historical_v3 or historical_legacy) and not changed:
            # Aged genuine evidence remains usable on same/unknown category.
            # A confirmed transition opens research without expiring evidence.
            counts["historical_bundle_reuse" if appid in private
                   else "historical_ordinary_reuse"] += 1
            continue
        previous = bool(changed or records or old_exists or row.get("reason") == "refresh_required"
                        or by_id[appid].get("state") in {"stale", "invalid", "invalid_future"})
        dates = [r[0] for r in dated]
        if old_date is not None and old_date <= now:
            dates.append(old_date)
        last = max(dates, default=None)
        reason = "refresh_required" if previous else "missing_dossier"
        if appid in deferred:
            # Deferred is not accepted, rejected, or a terminal receipt.
            counts["deferred_bundle_only"] += 1
            continue
        counts[reason] += 1
        # All never-researched games first, then oldest known last research.
        # Unknown dates are last among refreshes, never treated as new.
        key = (bool(selectivity and appid in private), appid not in priority,
               int(previous), int(previous and last is None),
               last or datetime.min.replace(tzinfo=timezone.utc), index)
        ordered.append((key, {"appid": appid, "title": title, "reason": reason,
                              "last_researched_at_utc": last.isoformat() if last else None}))
    rows = [r for _, r in sorted(ordered, key=lambda pair: pair[0])]
    return {"schema": SCHEMA, "owner": "github_control_plane",
            "refresh_policy": "DOSSIER-NATIVE-REVIEW-CATEGORY-V1",
            "source_manifest_blob_sha": blob_sha(raw), "snapshot_id": snapshot,
            "status": "work_required" if rows else "scope_exhausted",
            "source_required_count": len(manifest["prepared_required_items"]),
            "work_count": len(rows), "counts": dict(sorted(counts.items())),
            **({"bundle_work_selectivity": {
                "contract": selectivity["contract"], "rank_status": selectivity["rank_status"],
                "deferred_pending_count": counts["deferred_bundle_only"],
                "ordinary_pending_count": sum(row["appid"] not in private for row in rows),
                "selected_bundle_pending_count": sum(row["appid"] in private for row in rows),
            }} if selectivity else {}),
            "external_eligibility_sha256": hashlib.sha256(
                json.dumps(external_excluded, separators=(",", ":")).encode("utf-8")).hexdigest(),
            **({"review_category_evidence": category_evidence} if category_evidence else {}),
            **({"review_category_pending_appids": sorted(category_pending, key=int)}
               if category_pending else {}),
            "ordered_items": rows}


def eligibility_guard(projection):
    """Stable metadata, not another queue or assignment authority."""
    return {"schema": "DOSSIER-V3-MANUAL-EXTERNAL-ELIGIBILITY-V1",
            "source_manifest_blob_sha": projection["source_manifest_blob_sha"],
            "snapshot_id": projection["snapshot_id"],
            "external_eligibility_sha256": projection["external_eligibility_sha256"]}


def main():
    if not enabled("writer"):
        print("V3 inactive: manual work projection not refreshed")
        return
    projection = build_projection(ROOT)
    atomic_write_json(ROOT / OUTPUT, projection)
    atomic_write_json(ROOT / GUARD, eligibility_guard(projection))
    print(json.dumps({k: v for k, v in projection.items() if k not in {"ordered_items", "review_category_evidence"}},
                     ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()

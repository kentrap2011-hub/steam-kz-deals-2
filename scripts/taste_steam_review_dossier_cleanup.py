#!/usr/bin/env python3
import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from taste_steam_review_dossier import canonical_sha256
from taste_steam_review_dossier_daily import canonical_dossier_scope_rows, load_contract
from taste_steam_review_dossier_strict import dossier_state_strict

CLEANUP_SCHEMA = "TASTE-STEAM-REVIEW-DOSSIER-CLEANUP-V1"
_CANONICAL_NAME = re.compile(r"^App_(\d+)\.json$")


def cleanup_dossier_store(queue_rows, contract, store_dir, *, now=None):
    """Retain historical accepted evidence independently of current scope and TTL."""
    scope_rows = canonical_dossier_scope_rows(queue_rows, contract)
    cleanup = contract.get("cleanup") or {}
    if cleanup.get("owner") != "github_control_plane":
        raise ValueError("Dossier cleanup ownership contract is missing or invalid")
    if cleanup.get("delete_rule") not in {"stale_and_not_in_current_dossier_scope", "preserve_expired_history"}:
        raise ValueError("Dossier cleanup delete rule is missing or unsupported")

    now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    store = Path(store_dir)
    store.mkdir(parents=True, exist_ok=True)
    scope_appids = {row["appid"] for row in scope_rows}

    deleted, refresh_required, preserved_fresh, preserved_invalid, ignored = [], [], [], [], []
    preserved_stale_out_of_scope = []
    for path in sorted(store.glob("App_*.json"), key=lambda p: p.name):
        match = _CANONICAL_NAME.fullmatch(path.name)
        if not match:
            ignored.append({"path": path.as_posix(), "reason": "noncanonical_filename"})
            continue
        appid = match.group(1)
        try:
            dossier = json.loads(path.read_text(encoding="utf-8"))
            state = dossier_state_strict(dossier, contract, now=now, expected_appid=appid)
        except Exception as exc:
            preserved_invalid.append({"appid": appid, "path": path.as_posix(), "state": "invalid", "reason": str(exc), "in_current_scope": appid in scope_appids})
            continue
        if state == "stale" and appid not in scope_appids:
            if cleanup["delete_rule"] == "preserve_expired_history":
                preserved_stale_out_of_scope.append({"appid": appid, "path": path.as_posix(),
                    "state": "stale", "action": "preserved_historical_out_of_scope"})
            else:
                # Replay of a frozen older policy only; current canonical
                # contract explicitly disables stale-history deletion.
                path.unlink()
                deleted.append({"appid": appid, "path": path.as_posix(), "state": "stale", "action": "deleted_out_of_scope"})
        elif state == "stale":
            refresh_required.append({"appid": appid, "path": path.as_posix(), "state": "stale", "action": "refresh_required"})
        elif state == "fresh":
            preserved_fresh.append({"appid": appid, "path": path.as_posix(), "state": "fresh", "in_current_scope": appid in scope_appids, "action": "preserved_until_ttl_expiry"})
        else:
            preserved_invalid.append({"appid": appid, "path": path.as_posix(), "state": state, "in_current_scope": appid in scope_appids, "action": "preserved_fail_closed"})

    return {
        "schema": CLEANUP_SCHEMA, "schema_version": 1, "status": "complete", "owner": "github_control_plane",
        "evaluated_at_utc": now.replace(microsecond=0).isoformat(),
        "scope_source": contract["scope"]["source"], "source_queue_sha256": canonical_sha256(queue_rows),
        "source_row_count": len(queue_rows), "unique_appid_count": len(scope_rows),
        "current_scope_appids": [row["appid"] for row in scope_rows],
        "deleted_stale_out_of_scope": deleted, "preserved_refresh_required": refresh_required,
        "preserved_fresh": preserved_fresh, "preserved_invalid": preserved_invalid, "ignored": ignored,
        **({"preserved_stale_out_of_scope": preserved_stale_out_of_scope}
           if cleanup["delete_rule"] == "preserve_expired_history" else {}),
    }


def _read_jsonl(path):
    rows = []
    for n, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSONL at {path}:{n}: {exc}") from exc
    return rows


def main():
    parser = argparse.ArgumentParser(description="Classify legacy Dossiers under the canonical retention policy")
    parser.add_argument("--contract", default="config/taste_steam_review_dossier_contract.json")
    parser.add_argument("--queue", default="data/production/pre_ai/chatgpt_taste_queue.jsonl")
    parser.add_argument("--store-dir", default="data/cache/taste_steam_review_dossiers")
    args = parser.parse_args()
    contract = load_contract(args.contract)
    result = cleanup_dossier_store(_read_jsonl(args.queue), contract, args.store_dir)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

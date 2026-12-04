#!/usr/bin/env python3
"""Build a self-contained, GitHub-owned R06 RESUME handoff from the existing view.

Runs in the existing serialized GitHub writer, after the projection is committed.
No new assignment authority, research, scheduler, or canonical writes.
"""
from datetime import datetime, timezone
from pathlib import Path
import subprocess
import json

import dossier_v3_batch_transport as batch
import dossier_v3_canonical as canonical
from taste_steam_review_dossier import atomic_write_json

READY = Path("data/production/pre_ai/dossier_v3_resume_ready.json")
SCHEMA = "DOSSIER-V3-RESUME-READY-V1"
PROMPT = Path("config/dossier_v3_resume_worker_prompt.md")
RESEARCH = Path("config/dossier_v3_batch_worker_prompt.md")
BRIDGE = Path("scripts/dossier_v3_batch_bridge.js")


def instructions(root):
    # Keep R06 research text identical to the reviewed batch route, not a second
    # hand-maintained abbreviated copy.
    source = (root / RESEARCH).read_text(encoding="utf-8")
    research = source.split("## Sequential R06 semantic work\n", 1)[1].split(
        "\nFor each assigned item:", 1)[0].strip()
    if "Exact 18-field table, unchanged:" not in research:
        raise ValueError("Missing canonical research instructions")
    return {"worker_prompt": (root / PROMPT).read_text(encoding="utf-8"),
            "research_prompt": research,
            "bridge_source": (root / BRIDGE).read_text(encoding="utf-8")}


def authority(root):
    o = batch.strict_json((root / "config/execution_ownership_contract.json").read_bytes())
    m = o["explicit_manual_semantic_worker_chats"]["dossier_v3_manual_40_trial"]
    r = m.get("conditional_persistent_resume", {})
    p = batch.strict_json((root / "config/dossier_v3_batch_transport_contract.json").read_bytes())
    c = batch.strict_json((root / "config/dossier_v3_canonical_contract.json").read_bytes())
    b = c["transport"]["local_batch_transport"]
    return (m.get("allowed") is True and m.get("standing_authorization") is True
            and m.get("requires_fresh_explicit_user_launch_every_run") is True
            and r.get("allowed") is True
            and r.get("requires_reviewed_merged_source_on_main") is True
            and r.get("requires_fresh_explicit_user_launch_every_run") is True
            and r.get("launch_mode") == "explicit_owner_test_only"
            and r.get("ready_path") == str(READY)
            and r.get("canonical_launcher_prompt") == str(PROMPT)
            and r.get("max_new_assigned_items") == 40
            and m.get("conditional_local_batch_transport", {}).get("contract") == str(batch.POLICY)
            and p.get("status") == b.get("status") == "authorized"
            and p.get("activation_enabled") is b.get("activation_enabled") is True
            and p["worker"].get("launch_mode") == b.get("launch_mode") == "explicit_owner_test_only"
            and c.get("status") == "authorized"
            and all(c["flags"].get(k) is True for k in ("writer_enabled", "reader_enabled", "deep_enabled"))
            and c["activation"].get("production_enabled") is True
            and c["activation"].get("scheduled_worker_enabled") is True
            and c["activation"].get("external_schedule_must_remain_disabled_for_manual_only_policy") is True)


def batch_index(root, pin):
    """Metadata only; use the existing exact immutable terminal validator."""
    known, occupied = {}, {}
    for path in batch.tree_names(root, pin, batch.BATCH_DIR):
        snapshot, _, sha = batch.binding(path)
        outcome = batch.outcome_path(path)
        if not batch.file_exists(root, pin, outcome):
            known[path] = {"state": "pending", "sha256": sha}
            continue
        ids = batch.previous_occupancy(root, pin, pin, snapshot, only=path)
        doc = batch.strict_json(batch.at(root, pin, outcome))
        known[path] = {"state": "terminal", "sha256": sha,
                       "rows": [{"appid": r["assigned_appid"], "state": r["state"]}
                                for r in doc["rows"]]}
        occupied.setdefault(snapshot, set()).update(ids)
    return known, occupied


def build_ready(root, *, now=None):
    root = Path(root)
    now = now or datetime.now(timezone.utc)
    pin = batch.git_text(root, "rev-parse", "HEAD")
    result = {"schema": SCHEMA, "owner": "github_control_plane",
              "mode": "explicit_owner_test_only", "pin": pin,
              "generated_at_utc": now.isoformat(), "status": "blocked",
              "ordered_items": [], "known_batches": {}}
    try:
        if not authority(root):
            result["reason"] = "resume_authority_inactive"
            return result
        manifest, order = batch.view(root, pin)
        snapshot = manifest["snapshot_id"]
        result.update(snapshot=snapshot, source_manifest_blob_sha=batch.git_text(
            root, "rev-parse", pin + ":" + str(canonical.MANIFEST)))
        known, occupied = batch_index(root, pin)
        result["known_batches"] = known
        result.update(instructions(root))
        # Unfinished current-snapshot transport must finish under existing
        # GitHub ownership before issuing fresh work.
        if any(batch.binding(p)[0] == snapshot and v["state"] == "pending"
               for p, v in known.items()):
            result["reason"] = "pending_batch"
            return result
        _, tickets = batch.issue_ids(snapshot, manifest["prepared_for_date"], now)
        exclusions = batch.slot_ids(root, pin, snapshot) | occupied.get(snapshot, set()) | tickets
        remaining = [{"appid": appid, "title": title}
                     for appid, title in order.items() if appid not in exclusions]
        result.update(status="ready" if remaining else "scope_exhausted",
                      eligible_count=len(remaining), ordered_items=remaining[:40],
                      assignment_count=min(40, len(remaining)))
        return result
    except (ValueError, KeyError, TypeError, OSError, AttributeError,
            IndexError, subprocess.SubprocessError) as exc:
        # A failed census or source binding MUST replace the old ready file
        # with a blocked document, not leave a stale launch authorization.
        result.update(status="blocked", ordered_items=[],
                      reason="ready_generation_failed:" + type(exc).__name__)
        return result


def main():
    root = batch.ROOT
    doc = build_ready(root)
    atomic_write_json(root / READY, doc)
    print(json.dumps({k: doc.get(k) for k in ("status", "reason", "pin", "snapshot",
                                               "eligible_count", "assignment_count")},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()

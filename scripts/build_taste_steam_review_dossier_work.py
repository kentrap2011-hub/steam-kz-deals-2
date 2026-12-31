#!/usr/bin/env python3
import argparse
import hashlib
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from taste_steam_review_dossier import atomic_write_json, canonical_sha256, dossier_path
from taste_steam_review_dossier_daily import (
    build_submission_group_plan,
    ensure_submission_group_plan,
    load_contract,
    progress_fields,
    validate_manifest,
)
from taste_steam_review_dossier_group_progress import ensure_group_progress
from taste_steam_review_dossier_recovery import (
    load_recovery_contract,
    quarantine_stale_snapshot_inbox,
)
from taste_steam_review_dossier_strict import current_worker_contract_binding
from taste_steam_review_dossier_web import (
    _PACKAGE_IDENTITY_POLICY_REVISION,
    _STORY_DLC_SCOPE_POLICY_REVISION,
    build_daily_work_manifest_web,
    ensure_web_evidence_binding,
)
from taste_steam_review_dossier_worker_projection import write_worker_projection

_SAMARA = ZoneInfo("Europe/Samara")


def _read_jsonl(path):
    return _parse_jsonl(Path(path).read_text(encoding="utf-8"), path)


def _parse_jsonl(text, path):
    rows = []
    for n, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSONL at {path}:{n}: {exc}") from exc
    return rows


def _ordered_unique_numeric(values):
    out = []
    seen = set()
    for value in values if isinstance(values, list) else []:
        appid = str(value or "")
        if not appid.isdigit() or appid in seen:
            continue
        seen.add(appid)
        out.append(appid)
    return out


def _snapshot_identity(manifest, contract):
    """Bind snapshot identity to semantic evidence contract and canonical group boundary."""
    return canonical_sha256({
        "prepared_for_date": manifest["prepared_for_date"],
        "source_queue_sha256": manifest["source_queue_sha256"],
        "eligible_scope_sha256": manifest["eligible_scope_sha256"],
        "identity_blocked_sha256": manifest["identity_blocked_sha256"],
        "package_member_mapping_sha256": manifest["package_member_mapping_sha256"],
        "story_dlc_scope_policy_revision": manifest["story_dlc_scope_policy_revision"],
        "story_dlc_scope_sha256": manifest["story_dlc_scope_sha256"],
        "prepared_required_sha256": manifest["prepared_required_sha256"],
        "ttl_days": manifest["ttl_days"],
        "web_evidence_contract_binding": current_worker_contract_binding(),
        "canonical_group_size": int(contract["checkpointing"]["checkpoint_size"]),
        **({key: manifest[key] for key in ("bundle_member_priority_appids", "bundle_only_analysis_appids")}
           if "bundle_member_priority_appids" in manifest else {}),
        **({"bundle_work_selectivity": manifest["bundle_work_selectivity"]}
           if "bundle_work_selectivity" in manifest else {}),
    })


def _rebind_snapshot_and_plan(manifest, contract):
    """Create the immutable snapshot/group binding after all package mappings are known."""
    checkpoint_size = int(contract["checkpointing"]["checkpoint_size"])
    manifest["web_evidence_contract_binding"] = current_worker_contract_binding()
    manifest["checkpoint_size"] = checkpoint_size
    snapshot_id = _snapshot_identity(manifest, contract)
    manifest["snapshot_id"] = snapshot_id
    manifest["submission_group_plan"] = build_submission_group_plan(
        snapshot_id=snapshot_id,
        prepared_required_sha256=manifest["prepared_required_sha256"],
        prepared_required_items=manifest["prepared_required_items"],
        checkpoint_size=checkpoint_size,
        scope_source=manifest["scope_source"],
        source_queue_sha256=manifest["source_queue_sha256"],
    )
    manifest.update(progress_fields(
        snapshot_id,
        manifest["prepared_required_items"],
        list(manifest["prepared_required_items"]),
        checkpoint_size,
    ))
    manifest.pop("group_progress", None)
    manifest = ensure_group_progress(manifest, contract)
    validate_manifest(manifest, contract)
    return manifest


def bind_package_member_mappings(manifest, contract, family_graph):
    """Bind commercial package identity without reintroducing package semantic work."""
    if not isinstance(family_graph, dict) or not isinstance(family_graph.get("families"), list):
        raise ValueError("canonical family graph is missing or malformed")
    if int(manifest.get("completed_required_count") or 0) != 0:
        raise ValueError("package identity binding may only be applied to a freshly prepared snapshot")

    scope_appids = set(str(appid) for appid in manifest.get("ordered_appids") or [])
    title_by_appid = {}
    for family in family_graph["families"]:
        if not isinstance(family, dict) or family.get("family_type") != "base_game":
            continue
        appids = _ordered_unique_numeric(family.get("base_appids"))
        if len(appids) != 1:
            continue
        title = str(family.get("primary_title") or "").strip()
        if title:
            title_by_appid[appids[0]] = title

    mappings = []
    for family in family_graph["families"]:
        if not isinstance(family, dict) or family.get("family_type") != "franchise_bundle":
            continue
        member_appids = _ordered_unique_numeric(family.get("base_appids"))
        if not member_appids or not scope_appids.intersection(member_appids):
            continue
        package_key = str(family.get("taste_subject_key") or "")
        package_title = str(family.get("primary_title") or "").strip()
        family_id = str(family.get("family_id") or "")
        if not package_key.startswith("Sub_") or not package_title or not family_id:
            raise ValueError("canonical franchise bundle identity is incomplete")

        members = []
        for appid in member_appids:
            title = title_by_appid.get(appid)
            if not title:
                raise ValueError(f"canonical package member title unresolved for {package_key} appid {appid}")
            members.append({
                "appid": appid,
                "title": title,
                "dossier_key": f"App_{appid}",
                "dossier_path": dossier_path(contract["paths"]["dossier_store_dir"], appid).as_posix(),
            })

        mappings.append({
            "offer_identity": {
                "key": package_key,
                "family_id": family_id,
                "title": package_title,
                "source_row_appid": None,
            },
            "member_count": len(members),
            "member_appids": member_appids,
            "members": members,
            "aggregation_semantics": "per_game_dossier_reuse_by_appid",
        })

    manifest["package_member_mapping_count"] = len(mappings)
    manifest["package_member_mapping_sha256"] = canonical_sha256(mappings)
    manifest["package_member_mappings"] = mappings
    return _rebind_snapshot_and_plan(manifest, contract)


def build_or_preserve_daily_work(
    *,
    contract,
    queue_path,
    store_dir,
    output_path,
    family_graph_path=None,
    ttl_days=None,
    now=None,
    include_current_bundle_members=False,
    v3_category_candidates=False,
):
    """Preserve only a same-day snapshot whose identity and evidence/group binding are still compatible."""
    now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    prepared_for_date = now.astimezone(_SAMARA).date().isoformat()
    output_path = Path(output_path)
    expected_binding = current_worker_contract_binding()
    expected_group_size = int(contract["checkpointing"]["checkpoint_size"])

    if output_path.exists():
        existing = json.loads(output_path.read_text(encoding="utf-8"))
        existing_date = str(existing.get("prepared_for_date") or "")
        if existing_date > prepared_for_date:
            raise ValueError(
                f"existing dossier snapshot date {existing_date} is ahead of current Samara date {prepared_for_date}"
            )
        compatible_same_day = (
            existing_date == prepared_for_date
            and existing.get("identity_policy_revision") == _PACKAGE_IDENTITY_POLICY_REVISION
            and existing.get("story_dlc_scope_policy_revision") == _STORY_DLC_SCOPE_POLICY_REVISION
            and existing.get("web_evidence_contract_binding") == expected_binding
            and existing.get("checkpoint_size") == expected_group_size
        )
        if compatible_same_day:
            validate_manifest(existing, contract)
            if ttl_days is not None and int(existing["ttl_days"]) != int(ttl_days):
                raise ValueError("cannot change TTL inside an already-prepared fixed daily dossier snapshot")
            had_group_plan = existing.get("submission_group_plan") is not None
            manifest = ensure_submission_group_plan(existing, contract)
            had_binding = manifest.get("web_evidence_contract_binding") is not None
            manifest = ensure_web_evidence_binding(manifest)
            return manifest, {
                "mode": "preserved_same_day_snapshot",
                "group_plan_added": not had_group_plan,
                "web_evidence_binding_added": not had_binding,
            }

    queue_rows = _read_jsonl(queue_path)
    bundle_members = None
    if include_current_bundle_members:
        from bundle_member_analysis import current_members
        bundle_members = current_members(now)
    manifest = build_daily_work_manifest_web(
        queue_rows,
        contract,
        store_dir,
        now=now,
        ttl_days=ttl_days,
        source_queue_path=queue_path,
        bundle_members=bundle_members,
        v3_category_candidates=v3_category_candidates,
    )
    if include_current_bundle_members and v3_category_candidates:
        policy = contract["scope"].get("bundle_work_selectivity")
        if policy is not None:
            from bundle_work_selectivity import CONTRACT, FIELD, prepare
            if policy.get("contract") != CONTRACT or policy.get("owner") != "github_control_plane":
                raise ValueError("unrecognized bundle work selectivity policy")
            manifest[FIELD] = prepare(manifest, bundle_members, Path(__file__).resolve().parents[1], now)
    if family_graph_path is not None:
        family_graph = json.loads(Path(family_graph_path).read_text(encoding="utf-8"))
        manifest = bind_package_member_mappings(manifest, contract, family_graph)
    else:
        manifest = _rebind_snapshot_and_plan(manifest, contract)
    return manifest, {
        "mode": "built_new_daily_snapshot",
        "group_plan_added": True,
        "web_evidence_binding_added": True,
    }


def apply_snapshot_rollover_inbox_cleanup(manifest, transition, contract, recovery_contract=None):
    """Quarantine only old-snapshot inbox artifacts after an actual daily rollover or contract rebuild."""
    if transition.get("mode") != "built_new_daily_snapshot":
        return {"moved": [], "preserved_unrecognized": []}
    recovery_contract = recovery_contract or load_recovery_contract()
    return quarantine_stale_snapshot_inbox(
        contract["paths"]["submission_inbox_dir"],
        manifest["snapshot_id"],
        recovery_contract["invalid_expected_artifact_recovery"]["quarantine_dir"],
    )


def build_authorized_bundle_expansion(existing, contract, queue_rows, store_dir, *,
                                      family_graph, bundle_members, now):
    """One additive migration; every old V3 assignment remains identical.

    This is not a new daily preparation policy. The caller must first prove
    the exact one-time owner grant and canonical source bytes.
    """
    from dossier_v3_canonical import _same_assignment

    validate_manifest(existing, contract)
    if (existing.get("completed_required_count") != 0
            or any(row.get("state") != "pending"
                   for row in existing["group_progress"]["groups"])):
        raise ValueError("one-time expansion cannot reset legacy group progress")
    if canonical_sha256(queue_rows) != existing["source_queue_sha256"]:
        raise ValueError("one-time expansion cannot replace the original Taste source")
    if "bundle_member_priority_appids" in existing or "bundle_only_analysis_appids" in existing:
        raise ValueError("one-time expansion must begin from the unmarked original scope")

    old_titles = {row["appid"]: row["title"] for row in existing["items"]}
    for appid, member in bundle_members.items():
        if (not isinstance(appid, str) or not re.fullmatch(r"[1-9][0-9]*", appid)
                or not isinstance(member, dict) or member.get("appid") != appid
                or not isinstance(member.get("title"), str) or not member["title"].strip()
                or (appid in old_titles and old_titles[appid] != member["title"])):
            raise ValueError("one-time expansion bundle member identity mismatch")

    candidate = build_daily_work_manifest_web(
        queue_rows, contract, store_dir, now=now,
        ttl_days=existing["ttl_days"], source_queue_path=existing["source_queue_path"],
        bundle_members=bundle_members,
    )
    candidate = (bind_package_member_mappings(candidate, contract, family_graph)
                 if family_graph is not None else _rebind_snapshot_and_plan(candidate, contract))
    if candidate["prepared_for_date"] != existing["prepared_for_date"]:
        raise ValueError("one-time expansion may not roll over the daily date")

    old_ids = set(existing["ordered_appids"])
    new_ids = set(candidate["ordered_appids"])
    extra = set(bundle_members) - old_ids
    if (len(old_ids) != len(existing["ordered_appids"])
            or len(new_ids) != len(candidate["ordered_appids"])
            or not extra or new_ids != old_ids | extra
            or set(candidate["bundle_only_analysis_appids"]) != extra
            or set(candidate["bundle_member_priority_appids"]) != set(bundle_members)):
        raise ValueError("one-time expansion is not the exact additive bundle scope")

    # Preserve the original per-game rows, including their required-work
    # status; exact V3 historical intake already validates the original pin.
    for field in ("items", "prepared_required_items"):
        if [row for row in candidate[field] if row["appid"] in old_ids] != existing[field]:
            raise ValueError("one-time expansion would change existing " + field)
    for field in ("source_queue_sha256", "identity_blocked_items", "package_member_mappings",
                  "story_dlc_scope", "web_evidence_contract_binding", "ttl_days"):
        if candidate[field] != existing[field]:
            raise ValueError("one-time expansion would change " + field)
    for row in existing["prepared_required_items"]:
        _same_assignment(existing, candidate, row["appid"], row["title"])
    validate_manifest(candidate, contract)
    return candidate


def _git_blob_sha(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\x00" + raw).hexdigest()


def frozen_expansion_inputs(existing, grant, *, queue_path, family_graph_path):
    """Read only the exact committed inputs of the granted original snapshot.

    The live Taste queue is NOT the authority for this one-time transition.
    Current bundle relevance is independently verified by the caller.
    """
    root = Path(__file__).resolve().parents[1]
    pin = grant.get("original_input_commit")
    if not isinstance(pin, str) or not re.fullmatch(r"[a-f0-9]{40}", pin):
        raise ValueError("one-time expansion missing original input commit")
    if (Path(queue_path).as_posix() != existing["source_queue_path"]
            or family_graph_path is None
            or Path(family_graph_path).as_posix() != "data/production/pre_ai/family_graph.json"):
        raise ValueError("one-time expansion original input path mismatch")
    def git(*args):
        return subprocess.check_output(["git", "-C", str(root), *args])
    try:
        # Never accept a worktree file, a floating ref, or an unrelated commit.
        git("merge-base", "--is-ancestor", pin, "HEAD")
        if pin not in git("rev-list", "--first-parent", "HEAD").decode().splitlines():
            raise ValueError("one-time expansion original input is not first-parent authority")
        for path, sha in (
                ("data/production/pre_ai/taste_steam_review_dossier_work.json",
                 grant["original_manifest_blob_sha"]),
                (existing["source_queue_path"], grant["original_taste_queue_blob_sha"]),
                (Path(family_graph_path).as_posix(), grant["original_family_graph_blob_sha"])):
            if not isinstance(sha, str) or not re.fullmatch(r"[a-f0-9]{40}", sha):
                raise ValueError("one-time expansion original input blob binding missing")
            raw = git("show", pin + ":" + path)
            if _git_blob_sha(raw) != sha:
                raise ValueError("one-time expansion original input blob mismatch: " + path)
            if path == existing["source_queue_path"]:
                queue = _parse_jsonl(raw.decode("utf-8"), pin + ":" + path)
            elif path == Path(family_graph_path).as_posix():
                family_graph = json.loads(raw)
        if canonical_sha256(queue) != existing["source_queue_sha256"]:
            raise ValueError("one-time expansion cannot replace the original Taste source")
    except (OSError, subprocess.CalledProcessError, KeyError) as exc:
        raise ValueError("one-time expansion original committed inputs unavailable") from exc
    return queue, family_graph


def apply_authorized_bundle_expansion(contract, *, queue_path, store_dir,
                                      output_path, family_graph_path, now=None):
    """Called only within the existing serialized GitHub Dossier writer."""
    now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    grant = contract["scope"].get("one_time_bundle_scope_expansion_20261211")
    if not grant or now.astimezone(_SAMARA).date().isoformat() != grant["prepared_for_date"]:
        return None
    if grant.get("owner") != "github_control_plane":
        raise ValueError("invalid one-time expansion authority")
    output_path = Path(output_path)
    raw = output_path.read_bytes()
    existing = json.loads(raw)
    if existing["snapshot_id"] != grant["original_snapshot_id"]:
        # Normal daily rollover or successful one-time expansion: no work.
        return None
    blob = _git_blob_sha(raw)
    if blob != grant["original_manifest_blob_sha"]:
        raise ValueError("one-time expansion original manifest bytes changed")

    # Do not quarantine or discard any legacy submissions. If legacy work
    # exists outside its historical run-start markers, defer the migration.
    legacy_inbox = Path(contract["paths"]["submission_inbox_dir"])
    if legacy_inbox.exists() and any(
        item.is_file() and item.name != ".gitkeep"
        and "run_starts" not in item.relative_to(legacy_inbox).parts
        for item in legacy_inbox.rglob("*")
    ):
        raise ValueError("one-time expansion blocked by legacy inbox work")

    from bundle_member_analysis import current_scope, live_members
    members, observed = current_scope(now)
    if observed is None:
        raise ValueError("one-time expansion lacks validated current bundle evidence")
    members = live_members(members, now)
    queue_rows, family_graph = frozen_expansion_inputs(
        existing, grant, queue_path=queue_path, family_graph_path=family_graph_path)
    candidate = build_authorized_bundle_expansion(
        existing, contract, queue_rows, store_dir,
        family_graph=family_graph, bundle_members=members, now=now,
    )
    # Normal projection writer; no inbox cleanup and no semantic state changes.
    # Both the new projection and manifest are committed by the caller before
    # the usual manual/RESUME projection, then published in one FF push.
    write_worker_projection(candidate, contract)
    atomic_write_json(output_path, candidate)
    return candidate


def main():
    parser = argparse.ArgumentParser(description="Build or preserve one complete fixed daily web-evidence dossier backlog snapshot")
    parser.add_argument("--contract", default="config/taste_steam_review_dossier_contract.json")
    parser.add_argument("--queue", default="data/production/pre_ai/chatgpt_taste_queue.jsonl")
    parser.add_argument("--family-graph", default="data/production/pre_ai/family_graph.json")
    parser.add_argument("--store-dir", default="data/cache/taste_steam_review_dossiers")
    parser.add_argument("--output", default="data/production/pre_ai/taste_steam_review_dossier_work.json")
    parser.add_argument("--ttl-days", type=int)
    parser.add_argument("--apply-authorized-bundle-expansion", action="store_true")
    args = parser.parse_args()

    contract = load_contract(args.contract)
    if args.apply_authorized_bundle_expansion:
        candidate = apply_authorized_bundle_expansion(
            contract, queue_path=args.queue, store_dir=args.store_dir,
            output_path=args.output, family_graph_path=args.family_graph,
        )
        print(json.dumps({"mode": "expanded_authorized_bundle_scope" if candidate else "not_applicable",
                          "snapshot_id": candidate["snapshot_id"] if candidate else None,
                          "scope_count": candidate["eligible_scope_count"] if candidate else None,
                          "bundle_only_count": len(candidate["bundle_only_analysis_appids"]) if candidate else None}))
        return
    from dossier_v3_canonical import enabled as v3_enabled
    manifest, transition = build_or_preserve_daily_work(
        contract=contract,
        queue_path=args.queue,
        family_graph_path=args.family_graph,
        store_dir=args.store_dir,
        output_path=args.output,
        ttl_days=args.ttl_days,
        include_current_bundle_members=True,
        v3_category_candidates=v3_enabled("writer"),
    )
    stale_cleanup = apply_snapshot_rollover_inbox_cleanup(manifest, transition, contract)
    atomic_write_json(args.output, manifest)
    projection = write_worker_projection(manifest, contract)
    print(json.dumps({
        "mode": transition["mode"],
        "group_plan_added": transition["group_plan_added"],
        "web_evidence_binding_added": transition["web_evidence_binding_added"],
        "web_evidence_contract_binding": manifest["web_evidence_contract_binding"],
        "status": manifest["status"],
        "snapshot_id": manifest["snapshot_id"],
        "prepared_for_date": manifest["prepared_for_date"],
        "source_queue_sha256": manifest["source_queue_sha256"],
        "source_row_count": manifest["source_row_count"],
        "eligible_scope_count": manifest["eligible_scope_count"],
        "prepared_required_count": manifest["prepared_required_count"],
        "completed_required_count": manifest["completed_required_count"],
        "current_checkpoint_count": manifest["current_checkpoint_count"],
        "remaining_required_count": manifest["remaining_required_count"],
        "full_backlog_complete": manifest["full_backlog_complete"],
        "normal_first_pass_complete": manifest["group_progress"]["normal_first_pass_complete"],
        "accepted_group_count": manifest["group_progress"]["accepted_group_count"],
        "failed_group_count": manifest["group_progress"]["failed_group_count"],
        "pending_group_count": manifest["group_progress"]["pending_group_count"],
        "package_member_mapping_count": manifest["package_member_mapping_count"],
        "story_dlc_considered_count": manifest["story_dlc_scope"]["considered_count"],
        "story_dlc_story_eligible_count": manifest["story_dlc_scope"]["story_eligible_count"],
        "story_dlc_non_story_excluded_count": manifest["story_dlc_scope"]["non_story_excluded_count"],
        "story_dlc_ambiguous_excluded_count": manifest["story_dlc_scope"]["ambiguous_excluded_count"],
        "worker_index_path": projection["index_path"],
        "worker_descriptor_count": projection["descriptor_count"],
        "worker_next_pending_sequence": projection["index"]["next_pending_sequence"],
        "stale_inbox_quarantined_count": len(stale_cleanup["moved"]),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""V2 web-evidence helpers layered on the unchanged GitHub dossier control plane."""
import copy
import re
from datetime import datetime, timezone

from taste_package_member_aggregation import (
    PACKAGE_AI_CONDITION,
    ordered_unique_numeric,
)
from taste_steam_review_dossier import (
    SEMANTIC_INPUT_SCHEMA,
    atomic_write_json,
    canonical_sha256,
    dossier_path,
    load_dossier_if_present,
    parse_utc,
    resolve_ttl_days,
    utc_iso,
    validate_pin,
)
from taste_steam_review_dossier_daily import (
    WORK_SCHEMA,
    build_submission_group_plan,
    progress_fields,
    validate_manifest,
)
from taste_steam_review_dossier_group_progress import (
    ACCEPTED,
    ensure_group_progress,
    set_group_state,
)
from taste_steam_review_dossier_strict import (
    current_worker_contract_binding,
    dossier_state_strict,
    validate_dossiers_against_expected_items,
)

_PACKAGE_IDENTITY_POLICY_REVISION = "package-member-dossier-aggregation-v1"

_STORY_DLC_SCOPE_POLICY_REVISION = "story-dlc-positive-evidence-v1"

_STORY_DLC_POSITIVE_SIGNALS = (
    ("story_campaign", r"\b(?:all[- ]new|new|additional|standalone|separate|full)\s+(?:story(?:-driven)?\s+)?campaign\b"),
    ("story_expansion", r"\b(?:story|narrative)\s+expansion\b"),
    ("story_chapter_or_episode", r"\b(?:all[- ]new|new|additional|standalone|separate)\s+(?:story\s+)?(?:chapter|episode)\b"),
    ("story_questline", r"\b(?:all[- ]new|new|additional|standalone|separate)\s+(?:story\s+)?(?:questline|quest line|quests?)\b"),
    ("storyline", r"\b(?:all[- ]new|new|additional|standalone|separate)\s+(?:storyline|story line)\b"),
    ("playable_adventure", r"\b(?:all[- ]new|new|additional|standalone|separate)\s+(?:playable\s+)?adventure\b"),
)

_STORY_DLC_NON_STORY_SIGNALS = (
    ("digital_deluxe", r"\bdigital deluxe(?: edition)?\b|\bdeluxe (?:edition )?(?:upgrade|content|pack)\b"),
    ("soundtrack", r"\bsoundtrack\b|\bost\b"),
    ("artbook", r"\bart ?book\b"),
    ("cosmetic", r"\bcosmetics?\b|\bskins?\b"),
    ("weapon_item_equipment_pack", r"\b(?:weapon|item|equipment|currency|resource)\s+packs?\b"),
    ("bonus_songs", r"\bbonus songs?\b|\bmusic packs?\b"),
    ("digital_extras", r"\bwallpapers?\b|\bavatars?\b|\bcharacter sheets?\b"),
    ("supporter_founder_pack", r"\b(?:supporter|founder)\s+packs?\b"),
)

_STORY_DLC_CONTAINER_SIGNALS = (
    ("season_pass_container", r"\bseason pass\b"),
    ("expansion_pass_container", r"\bexpansion pass\b"),
    ("dlc_collection_container", r"\bdlc collection\b"),
)


def _story_signal_matches(text, signals):
    return [
        name for name, pattern in signals
        if re.search(pattern, text or "", flags=re.IGNORECASE)
    ]


def _is_addon_semantic_row(row):
    family_id = str(row.get("family_id") or "")
    condition = row.get("semantic_condition") if isinstance(row.get("semantic_condition"), dict) else {}
    ai_condition = str(condition.get("ai_condition") or "")
    return family_id.startswith("addon:") or ai_condition.startswith("addon_")


def classify_story_dlc_scope(row):
    """Classify one canonical add-on row before dossier identity projection.

    Positive inclusion is grounded only in canonical Steam product-description
    metadata already carried by the Taste queue. Missing or inconclusive story
    evidence fails closed.
    """
    if not _is_addon_semantic_row(row):
        return None
    appid = str(row.get("appid") or "")
    title = str(row.get("title") or "").strip()
    description = str(row.get("short_description") or "").strip()
    title_and_description = " ".join(x for x in (title, description) if x)
    evidence_source = (
        "canonical_taste_queue.short_description_from_steam_product_metadata"
        if description else "canonical_taste_queue.no_positive_story_product_metadata"
    )

    container = _story_signal_matches(title_and_description, _STORY_DLC_CONTAINER_SIGNALS)
    if container:
        return {
            "appid": appid,
            "title": title,
            "classification": "non_story_dlc_excluded",
            "eligible": False,
            "reason": "container_entitlement_is_not_independent_story_identity",
            "evidence_source": evidence_source,
            "matched_signals": container,
        }

    positive = _story_signal_matches(description, _STORY_DLC_POSITIVE_SIGNALS)
    if positive:
        return {
            "appid": appid,
            "title": title,
            "classification": "story_dlc_eligible",
            "eligible": True,
            "reason": "positive_substantial_playable_story_content_confirmed",
            "evidence_source": evidence_source,
            "matched_signals": positive,
        }

    non_story = _story_signal_matches(description, _STORY_DLC_NON_STORY_SIGNALS)
    if non_story:
        return {
            "appid": appid,
            "title": title,
            "classification": "non_story_dlc_excluded",
            "eligible": False,
            "reason": "product_metadata_confirms_bonus_or_non_story_addon_content",
            "evidence_source": evidence_source,
            "matched_signals": non_story,
        }

    return {
        "appid": appid,
        "title": title,
        "classification": "story_content_unproven_excluded",
        "eligible": False,
        "reason": "positive_story_content_not_proven",
        "evidence_source": evidence_source,
        "matched_signals": [],
    }



def ensure_web_evidence_binding(manifest):
    """Add/validate semantic worker version metadata without changing snapshot/group identity."""
    out = copy.deepcopy(manifest)
    expected = current_worker_contract_binding()
    existing = out.get("web_evidence_contract_binding")
    if existing is not None and existing != expected:
        raise ValueError("existing daily dossier snapshot has incompatible web-evidence binding")
    out["web_evidence_contract_binding"] = expected
    return out


def _offer_identity(row, key, source_row_appid):
    """Keep the commercial/store subject separate from per-game dossier targets."""
    return {
        "key": key,
        "family_id": row.get("family_id"),
        "title": str(row.get("title") or ""),
        "source_row_appid": source_row_appid,
    }


def _member_titles_by_appid(bundle_members):
    out = {}
    for member in bundle_members if isinstance(bundle_members, list) else []:
        if not isinstance(member, dict):
            continue
        appid = str(member.get("appid") or "")
        title = str(member.get("name") or "").strip()
        if not appid.isdigit() or not title:
            continue
        titles = out.setdefault(appid, [])
        if title not in titles:
            titles.append(title)
    return out


def _resolve_queue_row_dossier_identities(row, index):
    """Resolve one eligible queue row to exact game dossier identities.

    A package offer is not itself a dossier identity. Its authoritative
    semantic_condition.base_appids are expanded to member games, while
    arbitrary bundle members (for example costume DLC) are ignored.
    """
    source_row_appid = str(row.get("appid") or "")
    key = row.get("taste_subject_key") if "taste_subject_key" in row else row.get("key")
    if not source_row_appid.isdigit() or not isinstance(key, str) or not key:
        raise ValueError(f"canonical Taste queue row {index} lacks appid/taste subject identity")

    condition = row.get("semantic_condition") if isinstance(row.get("semantic_condition"), dict) else {}
    is_package_offer = key.startswith("Sub_") or condition.get("ai_condition") == PACKAGE_AI_CONDITION
    if not is_package_offer:
        return {
            "status": "resolved",
            "rows": [{
                "key": key,
                "appid": source_row_appid,
                "title": str(row.get("title") or ""),
                "taste_fingerprint": row.get("taste_fingerprint"),
                "candidate_context_sha256": row.get("candidate_context_sha256"),
                "work_required": list(row["work_required"]),
                "source_kind": "direct",
            }],
            "package_mapping": None,
        }

    offer = _offer_identity(row, key, source_row_appid)
    base_appids = ordered_unique_numeric(condition.get("base_appids"))
    if not base_appids:
        return {
            "status": "blocked",
            "blocked": {
                "key": key,
                "reason": "package_offer_has_no_authoritative_game_members",
                "offer_identity": offer,
                "candidate_game_appids": [],
            },
        }

    member_titles = _member_titles_by_appid(row.get("bundle_members"))
    targets = []
    unresolved = []
    mapping_members = []
    for appid in base_appids:
        titles = member_titles.get(appid) or []
        if len(titles) != 1:
            unresolved.append({"appid": appid, "candidate_titles": titles})
            continue
        title = titles[0]
        targets.append({
            "key": f"App_{appid}",
            "appid": appid,
            "title": title,
            "taste_fingerprint": row.get("taste_fingerprint"),
            "candidate_context_sha256": row.get("candidate_context_sha256"),
            "work_required": list(row["work_required"]),
            "source_kind": "package_member",
            "offer_identity": offer,
            "package_member_title": title,
        })
        mapping_members.append({
            "appid": appid,
            "title": title,
            "dossier_key": f"App_{appid}",
            "dossier_path": None,
        })

    if unresolved:
        return {
            "status": "blocked",
            "blocked": {
                "key": key,
                "reason": "authoritative_package_member_title_unresolved",
                "offer_identity": offer,
                "candidate_game_appids": base_appids,
                "unresolved_members": unresolved,
            },
        }

    return {
        "status": "resolved",
        "rows": targets,
        "package_mapping": {
            "offer_identity": offer,
            "member_count": len(mapping_members),
            "member_appids": list(base_appids),
            "members": mapping_members,
            "aggregation_semantics": "per_game_dossier_reuse_by_appid",
        },
    }


def _merge_offer_identity(target, offer):
    if not isinstance(offer, dict):
        return
    offers = target.setdefault("offer_identities", [])
    identity_key = (offer.get("key"), offer.get("family_id"), offer.get("title"), offer.get("source_row_appid"))
    for existing in offers:
        existing_key = (
            existing.get("key"), existing.get("family_id"), existing.get("title"), existing.get("source_row_appid")
        )
        if existing_key == identity_key:
            return
    offers.append(copy.deepcopy(offer))


def resolve_dossier_scope_identities(queue_rows, contract):
    """Expand packages to member games and dedupe globally to one dossier node per appid."""
    if not isinstance(queue_rows, list):
        raise ValueError("canonical Taste queue rows must be a list")
    markers = set(contract["scope"]["taste_semantic_work_required_any"])
    rows_by_appid = {}
    order = []
    blocked = []
    package_mappings = []
    story_dlc_classifications = []
    eligible_row_count = 0
    deduplicated_row_count = 0

    for index, row in enumerate(queue_rows):
        if not isinstance(row, dict):
            raise ValueError(f"canonical Taste queue row {index} is malformed")
        work = row.get("work_required")
        if not isinstance(work, list):
            raise ValueError(f"canonical Taste queue row {index} has no canonical work_required")
        if not any(item in markers for item in work):
            continue
        eligible_row_count += 1
        story_dlc = classify_story_dlc_scope(row)
        if story_dlc is not None:
            story_dlc_classifications.append(story_dlc)
            if not story_dlc["eligible"]:
                continue
        resolved = _resolve_queue_row_dossier_identities(row, index)
        if resolved["status"] == "blocked":
            blocked.append(resolved["blocked"])
            continue
        if resolved.get("package_mapping") is not None:
            package_mappings.append(resolved["package_mapping"])

        for target in resolved["rows"]:
            appid = target["appid"]
            existing = rows_by_appid.get(appid)
            if existing is None:
                canonical = copy.deepcopy(target)
                canonical["dossier_identity_resolution"] = (
                    "authoritative_package_base_appid_member"
                    if target.get("source_kind") == "package_member"
                    else "direct_queue_game_identity"
                )
                canonical["offer_identities"] = []
                _merge_offer_identity(canonical, target.get("offer_identity"))
                rows_by_appid[appid] = canonical
                order.append(appid)
                continue

            deduplicated_row_count += 1
            _merge_offer_identity(existing, target.get("offer_identity"))
            if target.get("source_kind") == "direct":
                existing.update({
                    "key": target["key"],
                    "title": target["title"],
                    "taste_fingerprint": target.get("taste_fingerprint"),
                    "candidate_context_sha256": target.get("candidate_context_sha256"),
                    "work_required": list(target["work_required"]),
                    "source_kind": "direct",
                    "dossier_identity_resolution": (
                        "direct_appid_reused_by_package_member"
                        if existing.get("offer_identities")
                        else "direct_queue_game_identity"
                    ),
                })

    rows = []
    for appid in order:
        row = rows_by_appid[appid]
        if row.get("source_kind") == "package_member" and row.get("offer_identities"):
            row["dossier_identity_resolution"] = "package_member_appid_dossier_node"
        row.pop("offer_identity", None)
        row.pop("package_member_title", None)
        row.pop("source_kind", None)
        rows.append(row)

    for mapping in package_mappings:
        for member in mapping["members"]:
            member["dossier_path"] = dossier_path(contract["paths"]["dossier_store_dir"], member["appid"]).as_posix()

    story_dlc_scope = {
        "policy_revision": _STORY_DLC_SCOPE_POLICY_REVISION,
        "considered_count": len(story_dlc_classifications),
        "story_eligible_count": sum(x["classification"] == "story_dlc_eligible" for x in story_dlc_classifications),
        "non_story_excluded_count": sum(x["classification"] == "non_story_dlc_excluded" for x in story_dlc_classifications),
        "ambiguous_excluded_count": sum(x["classification"] == "story_content_unproven_excluded" for x in story_dlc_classifications),
        "classifications": story_dlc_classifications,
    }
    return {
        "rows": rows,
        "identity_blocked_items": blocked,
        "package_member_mappings": package_mappings,
        "story_dlc_scope": story_dlc_scope,
        "eligible_row_count": eligible_row_count,
        "deduplicated_row_count": deduplicated_row_count,
    }


def build_daily_work_manifest_web(queue_rows, contract, store_dir, *, now=None, ttl_days=None, source_queue_path=None, bundle_members=None, v3_category_candidates=False):
    """Prepare a fixed daily snapshot while treating legacy/non-V2 cache entries as invalid."""
    from zoneinfo import ZoneInfo
    now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    ttl = resolve_ttl_days(contract, ttl_days)
    checkpoint_size = int(contract["checkpointing"]["checkpoint_size"])
    source_queue_sha = canonical_sha256(queue_rows)
    resolution = resolve_dossier_scope_identities(queue_rows, contract)
    scope_rows = resolution["rows"]
    # Preserve the Taste source hash and ordinary per-game identity. Added
    # identities are independent exact games, not invented commercial rows.
    bundle_only = []
    if bundle_members is not None:
        existing = {row["appid"] for row in scope_rows}
        for appid, member in sorted(bundle_members.items(), key=lambda pair: int(pair[0])):
            if appid not in existing:
                scope_rows.append({"key": "App_" + appid, "appid": appid, "title": member["title"]})
                bundle_only.append(appid)
    priority = sorted(set(bundle_members or {}) & {row["appid"] for row in scope_rows}, key=int)
    identity_blocked_items = resolution["identity_blocked_items"]
    package_member_mappings = resolution["package_member_mappings"]
    story_dlc_scope = resolution["story_dlc_scope"]
    story_dlc_scope_sha = canonical_sha256(story_dlc_scope)
    eligible_row_count = resolution["eligible_row_count"]
    items = []
    required = []
    for row in scope_rows:
        appid = row["appid"]
        existing = load_dossier_if_present(store_dir, appid)
        try:
            if isinstance(existing, dict) and existing.get("schema") == "DOSSIER-NOTES-V2-LEAN-FINAL-V1":
                from dossier_lean_canonical_dual import versioned_dossier_state
                state, _ = versioned_dossier_state(
                    existing, contract, store_dir=store_dir, appid=appid,
                    now=now, expected_title=row["title"], expected_ttl_days=ttl,
                )
            else:
                state = dossier_state_strict(
                    existing, contract, now=now, expected_appid=appid,
                    expected_title=row["title"], expected_ttl_days=ttl,
                )
        except ValueError:
            state = "invalid"
        item = {
            "key": row["key"], "appid": appid, "title": row["title"],
            "dossier_path": dossier_path(store_dir, appid).as_posix(), "state": state,
        }
        if existing and state == "fresh":
            item.update({
                "generated_at_utc": existing["generated_at_utc"],
                "expires_at_utc": existing["expires_at_utc"],
                "dossier_sha256": canonical_sha256(existing),
            })
        else:
            reason = "refresh_required" if state in {"stale", "invalid", "invalid_future"} else "missing_dossier"
            item["reason"] = reason
            required.append({
                "key": row["key"], "appid": appid, "title": row["title"],
                "dossier_path": item["dossier_path"], "reason": reason,
            })
        # V3's existing manual projection is the final eligibility authority.
        # A fresh ordinary legacy result must remain in the fixed *candidate*
        # scope so an independently observed category change can open work
        # without waiting for its old TTL. This is not a new research assignment.
        if v3_category_candidates and state == "fresh" and appid not in bundle_only:
            required.append({"key": row["key"], "appid": appid, "title": row["title"],
                             "dossier_path": item["dossier_path"], "reason": "refresh_required"})
        items.append(item)

    prepared_date = now.astimezone(ZoneInfo("Europe/Samara")).date().isoformat()
    eligible_binding = [{"key": r["key"], "appid": r["appid"]} for r in scope_rows]
    eligible_sha = canonical_sha256(eligible_binding)
    identity_blocked_sha = canonical_sha256(identity_blocked_items)
    package_mapping_sha = canonical_sha256(package_member_mappings)
    required_sha = canonical_sha256(required)
    snapshot_id = canonical_sha256({
        "prepared_for_date": prepared_date,
        "source_queue_sha256": source_queue_sha,
        "eligible_scope_sha256": eligible_sha,
        "identity_blocked_sha256": identity_blocked_sha,
        "package_member_mapping_sha256": package_mapping_sha,
        "story_dlc_scope_policy_revision": _STORY_DLC_SCOPE_POLICY_REVISION,
        "story_dlc_scope_sha256": story_dlc_scope_sha,
        "prepared_required_sha256": required_sha,
        "ttl_days": ttl,
        **({"bundle_member_priority_appids": priority, "bundle_only_analysis_appids": bundle_only}
           if bundle_members is not None else {}),
    })
    source_path = source_queue_path or contract["paths"]["taste_queue"]
    group_plan = build_submission_group_plan(
        snapshot_id=snapshot_id,
        prepared_required_sha256=required_sha,
        prepared_required_items=required,
        checkpoint_size=checkpoint_size,
        scope_source=contract["scope"]["source"],
        source_queue_sha256=source_queue_sha,
    )
    manifest = {
        "schema": WORK_SCHEMA,
        "schema_version": 2,
        "preparation_mode": "daily_fixed_full_backlog",
        "snapshot_id": snapshot_id,
        "prepared_at_utc": utc_iso(now),
        "prepared_for_date": prepared_date,
        "ttl_days": ttl,
        "scope_source": contract["scope"]["source"],
        "source_queue_path": source_path,
        "source_queue_sha256": source_queue_sha,
        "source_row_count": len(queue_rows),
        "eligible_row_count": eligible_row_count,
        "excluded_row_count": len(queue_rows) - eligible_row_count,
        "unique_appid_count": len(scope_rows),
        "deduplicated_row_count": resolution["deduplicated_row_count"],
        "identity_policy_revision": _PACKAGE_IDENTITY_POLICY_REVISION,
        "identity_blocked_count": len(identity_blocked_items),
        "identity_blocked_sha256": identity_blocked_sha,
        "identity_blocked_items": identity_blocked_items,
        "package_member_mapping_count": len(package_member_mappings),
        "package_member_mapping_sha256": package_mapping_sha,
        "package_member_mappings": package_member_mappings,
        "story_dlc_scope_policy_revision": _STORY_DLC_SCOPE_POLICY_REVISION,
        "story_dlc_scope_sha256": story_dlc_scope_sha,
        "story_dlc_scope": story_dlc_scope,
        "eligible_scope_count": len(scope_rows),
        "eligible_scope_sha256": eligible_sha,
        "ordered_appids": [r["appid"] for r in scope_rows],
        "items": items,
        "prepared_required_items": required,
        "prepared_required_count": len(required),
        "prepared_required_sha256": required_sha,
        "checkpoint_size": checkpoint_size,
        "checkpoint_semantics": "internal_durability_boundary_not_scope_quota",
        "sampling_policy": contract["sampling"],
        "web_evidence_contract_binding": current_worker_contract_binding(),
        "submission_group_plan": group_plan,
        **({"bundle_member_priority_appids": priority, "bundle_only_analysis_appids": bundle_only}
           if bundle_members is not None else {}),
    }
    manifest.update(progress_fields(snapshot_id, required, list(required), checkpoint_size))
    manifest = ensure_group_progress(manifest, contract)
    validate_manifest(manifest, contract)
    return manifest


def persist_submission_and_advance_snapshot_strict(submission, manifest, contract, store_dir, *, manifest_output_path=None):
    if not isinstance(submission, dict) or submission.get("schema") != "TASTE-STEAM-REVIEW-DOSSIER-SUBMISSION-V1" or submission.get("schema_version") != 1:
        raise ValueError("unsupported dossier submission schema")
    current = validate_manifest(manifest, contract)
    if manifest["status"] != "work_required" or not current:
        raise ValueError("no dossier checkpoint work is currently prepared")
    for field in ("snapshot_id", "scope_sha256", "scope_source", "source_queue_sha256"):
        if submission.get(field) != manifest.get(field):
            raise ValueError(f"dossier submission {field} mismatch")
    docs = validate_dossiers_against_expected_items(
        submission.get("dossiers"), current, contract, expected_ttl_days=manifest["ttl_days"]
    )
    persisted = []
    for doc in docs:
        path = dossier_path(store_dir, str(doc["appid"]))
        atomic_write_json(path, doc)
        persisted.append({"appid": str(doc["appid"]), "path": path.as_posix(), "dossier_sha256": canonical_sha256(doc)})

    next_manifest = copy.deepcopy(manifest)
    remaining = list(manifest["remaining_required_items"])
    if remaining[:len(current)] != list(current):
        raise ValueError("current checkpoint is not the canonical prefix of remaining daily snapshot scope")
    next_remaining = remaining[len(current):]
    checkpoint_size = int(contract["checkpointing"]["checkpoint_size"])
    if next_manifest.get("submission_group_plan") is not None:
        completed_before = int(manifest["completed_required_count"])
        sequence = completed_before // checkpoint_size + 1
        next_manifest = set_group_state(next_manifest, contract, sequence, ACCEPTED)
    next_manifest.update(progress_fields(
        manifest["snapshot_id"], manifest["prepared_required_items"], next_remaining,
        checkpoint_size,
    ))
    next_manifest = ensure_web_evidence_binding(next_manifest)
    validate_manifest(next_manifest, contract)
    if manifest_output_path is not None:
        atomic_write_json(manifest_output_path, next_manifest)
    return persisted, next_manifest


def build_semantic_input_strict(pin, contract, store_dir, *, now=None, lean_offline_fixture=False):
    """Keep Taste Semantic Producer input shape unchanged while requiring fresh V2 dossiers."""
    validate_pin(pin)
    now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    rows = []
    missing = []
    for row in pin["ordered_rows"]:
        appid = str(row["appid"])
        doc = load_dossier_if_present(store_dir, appid)
        try:
            from dossier_lean_canonical_dual import versioned_dossier_state
            state, lean_binding = versioned_dossier_state(
                doc, contract, store_dir=store_dir, appid=appid, now=now,
                offline_fixture=lean_offline_fixture,
            )
        except ValueError as exc:
            missing.append({"key": row["key"], "appid": appid, "state": "invalid", "error": str(exc)})
            continue
        if state != "fresh":
            missing.append({"key": row["key"], "appid": appid, "state": state})
            continue
        semantic_row = {
            "key": row["key"],
            "appid": appid,
            "taste_fingerprint": row.get("taste_fingerprint"),
            "candidate_context_sha256": row.get("candidate_context_sha256"),
            "work_required": list(row.get("work_required") or []),
            "dossier": doc,
            "dossier_binding": {
                "dossier_sha256": canonical_sha256(doc),
                "generated_at_utc": doc["generated_at_utc"],
                "expires_at_utc": doc["expires_at_utc"],
            },
        }
        if lean_binding is not None:
            semantic_row["dossier_binding"]["dossier_format"] = doc["schema"]
            semantic_row["dossier_binding"]["quality_binding"] = lean_binding
        rows.append(semantic_row)
    if missing:
        raise ValueError("Taste semantic input held: missing/stale/invalid web-evidence dossier(s): " + __import__("json").dumps(missing, ensure_ascii=False))
    out = {
        "schema": SEMANTIC_INPUT_SCHEMA,
        "schema_version": 1,
        "status": "ready_for_taste_semantic_producer",
        "prepared_at_utc": utc_iso(now),
        "pin": {
            "schema": pin["schema"],
            "ordered_work_unit_sha256": pin["ordered_work_unit_sha256"],
            "producer_id": pin.get("producer_id"),
            "producer_generation": pin.get("producer_generation"),
            "profile_identity": pin.get("profile_identity"),
            "bindings": pin.get("bindings"),
        },
        "rows": rows,
    }
    out["semantic_input_sha256"] = canonical_sha256({"pin": out["pin"], "rows": rows})
    return out
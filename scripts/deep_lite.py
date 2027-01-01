"""GitHub-owned Deep Lite queue, exact-bound one-pass ingest and ordinal fit.

This module is inert until config/deep_lite_contract.json is activated.
No model/API call, Steam lookup, taste approximation or autonomous scheduling occurs here.
"""
from __future__ import annotations

import calendar
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from dossier_v3_canonical import read_only_git_snapshot

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config/deep_lite_contract.json"
SOURCE_WORK = ROOT / "data/production/pre_ai/progressive_pass2_work.json"
WORK = ROOT / "data/production/pre_ai/deep_lite_work.json"
STATE = ROOT / "data/cache/deep_lite_state.json"
INBOX = ROOT / "data/ai_inbox/deep_lite/results"

CONTRACT = "DEEP-LITE-RESULT-V1"
STATE_CONTRACT = "DEEP-LITE-STATE-V1"
WORK_CONTRACT = "DEEP-LITE-WORK-V1"
# Source and V3 receipts are immutable within one GitHub checkout invocation;
# avoid repeating dozens of Git provenance checks for the same site refresh.
_BACKFILL_CACHE = {}
_PROFILE_ANCHOR_CACHE = {}
IDENTITY_FIELDS = (
    "item_id", "appid", "work_id", "profile_pin_sha256",
    "profile_semantic_sha256", "dossier_path", "dossier_content_sha256",
    "authorization_id",
)
SECTIONS = ("positives", "negatives", "nuances")


def load(path):
    path = Path(path)
    if not path.is_file():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def dump(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def sha256(value):
    return hashlib.sha256(
        json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def compact_work(work):
    """Lossless disk representation of the canonical expanded V1 assignment.

    The manifest ID is still the SHA256 of the original expanded material.
    Never coalesce differing lists or modify an anchor, item, order or identity.
    """
    if work.get("contract") != WORK_CONTRACT or work.get("schema_version") != 1:
        raise ValueError("unrecognized Deep Lite work")
    if "reference_anchors" in work:
        raise ValueError("expected expanded work, not mixed or compact work")
    items = work["items"]
    if not isinstance(items, list):
        raise ValueError("invalid Deep Lite items")
    if not items:
        return work
    shared = items[0]["reference_anchors"]
    if not isinstance(shared, list) or not shared:
        raise ValueError("missing Deep Lite reference anchors")
    if any(item.get("reference_anchors") != shared for item in items):
        raise ValueError("cannot compact different Deep Lite reference anchors")
    return {**work, "reference_anchors": shared,
            "items": [{k: v for k, v in item.items() if k != "reference_anchors"}
                      for item in items]}


def expand_work(work):
    """Read both legacy expanded and compact V1 files without changing binding."""
    if not isinstance(work, dict) or work.get("contract") != WORK_CONTRACT or work.get("schema_version") != 1:
        raise ValueError("unrecognized Deep Lite work")
    if not isinstance(work.get("items"), list):
        raise ValueError("invalid Deep Lite items")
    if "reference_anchors" not in work:
        return work
    shared = work["reference_anchors"]
    if not isinstance(shared, list) or not shared or not work["items"]:
        raise ValueError("invalid shared Deep Lite anchors")
    if any(not isinstance(item, dict) or "reference_anchors" in item for item in work["items"]):
        raise ValueError("mixed or invalid compact Deep Lite items")
    expanded = {k: v for k, v in work.items() if k != "reference_anchors"}
    expanded["items"] = [{**item, "reference_anchors": shared} for item in work["items"]]
    return expanded


def dump_work(path, work):
    compact = compact_work(work)
    if expand_work(compact) != work:
        raise ValueError("Deep Lite work round-trip mismatch")
    dump(path, compact)


def contract():
    value = load(CONFIG)
    if value.get("contract") != "DEEP-LITE-V1" or value.get("schema_version") != 1:
        raise ValueError("Deep Lite canonical contract missing or malformed")
    if value.get("status") not in ("pilot_only", "production_active"):
        raise ValueError("Deep Lite status not authorized")
    if bool(value.get("active")) != (value["status"] == "production_active"):
        raise ValueError("Deep Lite status/active contradiction")
    return value


def state():
    value = load(STATE)
    if not value:
        return {"contract": STATE_CONTRACT, "schema_version": 1, "entries": {}, "order": []}
    if value.get("contract") != STATE_CONTRACT or not isinstance(value.get("entries"), dict):
        raise ValueError("Deep Lite state corrupt")
    return value


def utc(value):
    parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("UTC timestamp must include timezone")
    return parsed.astimezone(timezone.utc)


def dossier_validation_time(doc, at, *, historical=False):
    """Check original validity without pretending an aged Dossier is fresh."""
    at = at or datetime.now(timezone.utc)
    generated = utc(doc.get("generated_at_utc"))
    expires = utc(doc.get("expires_at_utc"))
    if generated > at or expires <= generated:
        raise ValueError("Dossier invalid original validity interval")
    if expires <= at:
        if not historical:
            raise ValueError("Dossier expired at acceptance boundary")
        return generated
    return at


def historical_dossier_authorized(work, item):
    """Replay the exact originally issued authorization, not today's policy.

    Old manifests retain their original private-only meaning. New ordinary
    exact-game work may carry its own explicit policy marker, bound to the
    same immutable item and Dossier bytes.
    """
    marker = (work.get("historical_dossier_bindings") or {}).get(item.get("item_id"))
    scope = work.get("bundle_analysis_scope") or {}
    if marker != {k: item[k] for k in ("appid", "dossier_path", "dossier_content_sha256")}:
        return False
    if (scope.get("contract") == "BUNDLE-MEMBER-ANALYSIS-SCOPE-V1"
            and item.get("appid") in scope.get("private_appids", [])
            and item.get("appid") in scope.get("appids", [])):
        return True
    if work.get("dossier_history_policy") != "DOSSIER-NATIVE-REVIEW-CATEGORY-V1":
        return False
    from deep_lite_last_accepted import exact_game_item
    return exact_game_item(item)


def exact_dossier(item, at=None, *, original_lite=False, historical=False):
    """Use the accepted version in exact GitHub work, never a raw inbox candidate."""
    at = at or datetime.now(timezone.utc)
    path = ROOT / item.get("dossier_path", "")
    if not path.is_file() or ROOT not in path.resolve().parents:
        raise ValueError("bound Dossier path absent or outside repository")
    doc = load(path)
    if not isinstance(doc, dict) or str(doc.get("appid")) != str(item.get("appid")):
        raise ValueError("Dossier appid mismatch")
    if doc.get("title") != (item.get("semantic_input") or {}).get("title"):
        raise ValueError("Dossier work-title/edition mismatch")
    if hashlib.sha256(path.read_bytes()).hexdigest() != item.get("dossier_content_sha256"):
        raise ValueError("Dossier exact content mismatch")
    at = dossier_validation_time(doc, at, historical=historical)
    if doc.get("schema") == "DOSSIER-V3-CANONICAL-V1":
        from dossier_v3_canonical import inspect_accepted
        rec = {"path": item["dossier_path"], "content_sha256": item["dossier_content_sha256"], "doc": doc}
        accepted = inspect_accepted(
            rec, repo_root=ROOT, now=at, expected_appid=item["appid"],
            expected_title=(item.get("semantic_input") or {}).get("title"), stage="deep"
        )
        accepted_binding = accepted["binding"]
    else:
        from taste_steam_review_dossier_strict import inspect_accepted_legacy
        accepted_binding = inspect_accepted_legacy(
            {"path": item["dossier_path"], "content_sha256": item["dossier_content_sha256"], "doc": doc},
            repo_root=ROOT, now=at, expected_appid=item["appid"],
            expected_title=(item.get("semantic_input") or {}).get("title"),
        )
    if original_lite:
        # Compact immutable Lite work intentionally omits the expanded Dossier
        # binding. Re-derive it from the real canonical receipt, and prove the
        # original authorization without modifying the issued item.
        import progressive_pass2
        expected = progressive_pass2.authorization_id(
            item, item["dossier_content_sha256"], accepted_binding,
            work_mode="normal_first_pass",
            score_evidence_contract_value=progressive_pass2.SCORE_EVIDENCE_CONTRACT)
        if expected != item["authorization_id"]:
            raise ValueError("original Lite Dossier authorization mismatch")
    elif accepted_binding != item.get("dossier_compatibility_binding"):
        raise ValueError("Dossier receipt/Deep compatibility binding mismatch")
    return doc


def item_id(source):
    material = {
        "contract": CONTRACT, "work_id": source["work_id"],
        "appid": source["appid"],
        "profile_semantic_sha256": source["profile_semantic_sha256"],
        "dossier_content_sha256": source["dossier_content_sha256"],
        "authorization_id": source["authorization_id"],
    }
    # Returning to an old profile can reproduce an already accepted exact
    # ID. Only the canonical repeat decision may issue this separate identity.
    if "refresh_after_item_id" in source:
        import re
        prior = source["refresh_after_item_id"]
        if not isinstance(prior, str) or not re.fullmatch(r"[a-f0-9]{64}", prior):
            raise ValueError("invalid repeat predecessor")
        material["refresh_after_item_id"] = prior
    return sha256(material)


def _read_pinned_profile(profile):
    from urllib.request import urlopen
    from progressive_pass1 import profile_pin_from_projection, verify_profile_content
    pin = profile_pin_from_projection({"current_profile": profile["profile_identity"]})
    if any(profile.get(key) != value for key, value in pin.items()):
        raise ValueError("Deep Lite profile pin mismatch")
    with urlopen(pin["immutable_raw_url"], timeout=25) as response:
        raw = response.read(pin["profile_identity"]["bytes"] + 1)
    return verify_profile_content(pin, raw)


def _baseline_anchors(cfg, profile):
    content_sha = (profile.get("profile_identity") or {}).get("content_sha256")
    if content_sha == cfg.get("initial_anchor_profile_content_sha256"):
        selected = cfg.get("initial_owner_ratings") or []
    else:
        # Only the system refreshes ratings from the new exact verified profile.
        # Keep a compact representative per rating level; never block merely
        # because the profile content SHA changed.
        if content_sha not in _PROFILE_ANCHOR_CACHE:
            doc = _read_pinned_profile(profile)
            cards = doc.get("stopgame_cards") or []
            preferred = {a["title"].casefold(): a["anchor_id"] for a in cfg.get("initial_owner_ratings") or []}
            levels = {}
            for card in cards:
                title, rating = card.get("title"), card.get("rating")
                if not isinstance(title, str) or type(rating) not in (int, float) or not 1 <= rating <= 5:
                    continue
                key = title.casefold()
                row = {"anchor_id": preferred.get(key, "rating:" + sha256(key)[:20]),
                       "title": title, "rating": rating}
                previous = levels.get(rating)
                if previous is None or (key not in preferred, key) < (
                    previous["title"].casefold() not in preferred, previous["title"].casefold()
                ):
                    levels[rating] = row
            _PROFILE_ANCHOR_CACHE[content_sha] = list(levels.values())
        selected = _PROFILE_ANCHOR_CACHE[content_sha]
    rows = []
    for anchor in selected:
        rating = anchor["rating"]
        if type(rating) not in (int, float) or not 1 <= rating <= 5:
            raise ValueError("baseline user rating invalid")
        rows.append({
            "anchor_id": anchor["anchor_id"], "title": anchor["title"],
            "source": "historical_owner_rating", "fit_points": round(56 * rating / 5, 1),
        })
    return rows


def anchors(cfg, profile, current_state):
    # The caller supplies only the shared reconciled current selection.
    out = list(_baseline_anchors(cfg, profile))
    for entry in current_state.get("entries", {}).values():
        if entry.get("fit_status") == "fit" and (entry.get("profile_semantic_sha256") == (
            (profile.get("semantic_bindings") or {}).get("profile_semantic_sha256")
        ) or entry.get("item_id") in current_state.get("sale_protected_item_ids", set())):
            out.append({
                "anchor_id": "lite:" + entry["item_id"], "title": entry["title"],
                "source": "accepted_lite", "fit_points": entry["fit_points"],
            })
    out.sort(key=lambda x: (-x["fit_points"], x["anchor_id"]))
    ids = [row["anchor_id"] for row in out]
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate comparison anchors")
    return out


@read_only_git_snapshot
def _current_v3_backfill(source, known_work_ids, at, *, publication_work_ids=None, publication_appids=()):
    """Eligible accepted Dossiers omitted by the old V2 completion/migration source.

    Prefer the existing current V3 selection; independently accepted, current
    OLD/Lean is also usable. Never promote a rejected V3 or a Lean preview.
    Never mutate archived V2 state; preserve its existing priority ordering.
    Publication may restrict candidates to work IDs already present in accepted
    state: make_work_item preserves binding["work_id"], and a different work ID
    cannot pass accepted_current_index. Work preparation always uses full scope.
    """
    import progressive_pass1
    import progressive_pass2
    from taste_steam_review_dossier_strict import inspect_accepted_legacy

    cfg = contract()
    allow_history = refresh_policy_enabled(cfg)
    cache_key = (sha256(source), tuple(sorted(known_work_ids)), str(at or "current"), allow_history)
    if publication_work_ids is None and cache_key in _BACKFILL_CACHE:
        return list(_BACKFILL_CACHE[cache_key])

    v3_store = ROOT / "data/cache/dossier_v3"
    legacy_store = ROOT / "data/cache/taste_steam_review_dossiers"
    accepted_appids = {
        path.name.split("--", 1)[0].removeprefix("App_")
        for path in v3_store.glob("App_*--*.json")
    } | {path.stem.removeprefix("App_") for path in legacy_store.glob("App_*.json")}
    if not accepted_appids:
        return []
    context = progressive_pass1.load_jsonl(progressive_pass1.PROGRESSIVE_CONTEXT)
    projection = progressive_pass2.load_json(progressive_pass1.TASTE_PROJECTION)
    queue = progressive_pass1.load_jsonl(progressive_pass1.TASTE_QUEUE)
    generation, bindings, queue_by_family = progressive_pass1.current_bindings(
        context, projection, queue
    )
    if generation.get("semantic_generation_id") != source.get("semantic_generation_id"):
        raise ValueError("Deep Lite current-generation backfill differs from canonical work")
    # A package's representative AppID must not hide an exact game member.
    # Preserve ordinary eligible work, exact App bindings and existing proof.
    private_rows = []
    private_families = set()
    ordinary_eligible_appids = {str(b["appid"]) for b in bindings.values()
                               if b["work_id"] in known_work_ids}
    if source.get("analysis_bundle_members"):
        from bundle_member_analysis import analysis_only_queue_rows, live_members, member_bound_appids
        current_members = live_members(source["analysis_bundle_members"], at or datetime.now(timezone.utc))
        private_rows = analysis_only_queue_rows(
            current_members, member_bound_appids(current_members, bindings, queue_by_family, known_work_ids),
        )
    if private_rows:
        _, private_bindings, private_queue = progressive_pass1.current_bindings(
            private_rows, projection, private_rows
        )
        private_families = set(private_bindings)
        bindings.update(private_bindings)
        queue_by_family.update(private_queue)
    last_deep = progressive_pass2.load_state().get("entries") or {}
    extra = []
    for family_id, binding in bindings.items():
        appid = str(binding.get("appid") or "")
        if appid not in accepted_appids or binding.get("work_id") in known_work_ids:
            continue
        if family_id in private_families and appid in ordinary_eligible_appids:
            continue
        if (publication_work_ids is not None and binding.get("work_id") not in publication_work_ids
                and appid not in publication_appids):
            continue
        queue_row = queue_by_family.get(family_id)
        if not isinstance(queue_row, dict):
            continue
        dossier_record = progressive_pass2.canonical_dossier_loader(appid)
        semantic_input = progressive_pass2._semantic_input(queue_row)
        title = semantic_input.get("title")
        item = None
        # Lazily read the independent OLD/Lean fallback only when the
        # selected candidate fails. Never select an older V3 snapshot.
        def candidates():
            yield dossier_record
            legacy_path = legacy_store / f"App_{appid}.json"
            try:
                if legacy_path.is_file() and not legacy_path.is_symlink():
                    raw = legacy_path.read_bytes()
                    legacy_record = {"path": legacy_path.relative_to(ROOT).as_posix(),
                                     "content_sha256": hashlib.sha256(raw).hexdigest(),
                                     "doc": json.loads(raw.decode("utf-8"))}
                    if legacy_record != dossier_record:
                        yield legacy_record
            except (ValueError, TypeError, OSError):
                pass
        for record in candidates():
            if not isinstance(record, dict) or not isinstance(record.get("doc"), dict):
                continue
            try:
                as_of = at or datetime.now(timezone.utc)
                historical = (allow_history and family_id == "game:" + appid
                              and binding.get("taste_subject_key") == "App_" + appid
                              and (semantic_input.get("semantic_condition") or {}).get("base_appids") == [appid]
                              and utc(record["doc"].get("expires_at_utc")) <= as_of)
                checked_at = dossier_validation_time(record["doc"], as_of, historical=historical)
                if record["doc"].get("schema") == "DOSSIER-V3-CANONICAL-V1":
                    compatible, _ = progressive_pass2._resolve_v3_dossier_binding(
                        binding=binding, semantic_input=semantic_input,
                        dossier_record=record, now=checked_at, v3_repo_root=ROOT,
                    )
                    eligible = compatible is not None
                else:
                    compatible = inspect_accepted_legacy(
                        record, repo_root=ROOT, now=checked_at, expected_appid=appid,
                        expected_title=title,
                    )
                    eligible, _ = progressive_pass2.dossier_is_eligible(
                        binding=binding, semantic_input=semantic_input,
                        dossier_record=record, current_binding=compatible, now=checked_at,
                    )
                if eligible:
                    item = progressive_pass2.make_work_item(
                        binding, queue_row, record, compatible,
                        work_mode="normal_first_pass"
                    )
                    if historical:
                        item["historical_dossier_evidence"] = True
                    break
            except (ValueError, KeyError, TypeError, OSError):
                continue
        if item is None:
            continue
        if family_id not in private_families:
            ordinary_eligible_appids.add(appid)
        prior = last_deep.get(family_id) or {}
        attempted = bool(prior.get("normal_first_pass_attempted"))
        accepted_at = str(prior.get("accepted_at_utc") or "")
        extra.append((1 if attempted else 0, accepted_at, appid, item))
    extra.sort(key=lambda t: (t[0], t[1], t[2]))
    result = [row[3] for row in extra]
    # A publication subset must never become the authoritative full work cache.
    # Re-check all relevant mutable files/TTL on each narrowed publication read.
    if publication_work_ids is None:
        _BACKFILL_CACHE[cache_key] = tuple(result)
    return list(result)


def _lite_item(src, baseline=None):
    id_ = item_id(src)
    row = {
        **{name: src[name] for name in (
            "appid", "work_id", "profile_pin_sha256", "profile_semantic_sha256",
            "dossier_path", "dossier_content_sha256", "authorization_id"
        )},
        "item_id": id_, "title": src["semantic_input"]["title"],
        "semantic_input": src["semantic_input"],
        "family_id": src["family_id"],
        "taste_subject_key": src["taste_subject_key"],
        "taste_fingerprint": src["taste_fingerprint"],
        "candidate_context_sha256": src["candidate_context_sha256"],
        "semantic_generation_id": src["semantic_generation_id"],
        "submission_path": f"data/ai_inbox/deep_lite/results/{id_}.json",
    }
    if "refresh_after_item_id" in src:
        row["refresh_after_item_id"] = src["refresh_after_item_id"]
    if baseline is not None:
        row["reference_anchors"] = baseline
    return row


def _legacy_accepted_matches(source, items, current_state, at, cfg, *, holds=None, verified_inflight=None, sale_projection=None):
    """Single read-only selection for queue exclusion, anchors and publication.

    Exact current acceptance retains its existing authority (including new
    in-memory ingest rows). Historical repins require independent immutable
    acceptance and original input proof. Missing proof never becomes current.
    """
    from deep_lite_last_accepted import (compatible_current_evidence, current_reuse_context,
        latest_definitive, sale_episode_context, classify_sale_episode, prior_episode_anchor,
        bind_current_episode, exact_game_item)

    entries = current_state.get("entries") or {}
    profile = source.get("profile_pin") or {}
    semantic = (source.get("semantic_bindings") or {}).get("profile_semantic_sha256")
    reuse_enabled = (cfg.get("publication_authority") or {}).get("current_assessment") == (
        "exact_or_proven_accepted_semantic_equivalence_v1")
    sale_enabled = reuse_enabled and (cfg.get("sale_episode_policy") or {}).get("contract") == "DEEP-LITE-SALE-EPISODE-V1"
    latest = latest_definitive(current_state) if sale_enabled else {}
    sale_context = sale_projection[0] if sale_projection is not None else None
    sale_loaded = sale_projection is not None
    sale_relations = sale_projection[1] if sale_projection is not None else {}
    def sale_inputs():
        nonlocal sale_context, sale_loaded
        if not sale_loaded:
            earliest = min((utc(e["accepted_at_utc"]) for e in latest.values()), default=None)
            sale_context = sale_episode_context(at or datetime.now(timezone.utc), earliest)
            sale_loaded = True
        return sale_context
    history = None
    history_loaded = False
    bundle_reader = None
    out = {}
    for item in items:
        if item.get("work_mode") != "normal_first_pass":
            continue
        if (item.get("profile_pin_sha256") != profile.get("pin_sha256")
                or item.get("profile_semantic_sha256") != semantic):
            continue
        # Aged evidence needs the historical result's original receipt and
        # assignment proof in _accepted_matches, not just an exact current ID.
        # Backfill already established this expiry; do not re-read it solely
        # to fail the strict legacy clock. Fresh primary inputs still validate.
        if item.get("historical_dossier_evidence") is True:
            continue
        key = item_id(item)
        entry = entries.get(key)
        lite_item = _lite_item(item)
        prior = latest.get(item.get("appid"))
        if sale_enabled and prior and prior.get("profile_semantic_sha256") != semantic:
            # Do not let an older exact-profile result override a later
            # definitive same-sale assessment. Require original receipt proof.
            if (prior.get("title") == lite_item["title"]
                    and prior.get("dossier_path") == item.get("dossier_path")
                    and prior.get("dossier_content_sha256") == item.get("dossier_content_sha256")):
                # Read-only publication cannot promote a different-profile
                # result unless continuity is already provable. When there
                # is no exact result to fall back to, no amount of original
                # semantic evidence can change a new/unknown sale verdict.
                # Work preparation (holds) and exact-profile fallback keep
                # the original provenance checks and disposition.
                inputs = sale_inputs()
                episode = sale_relations.get(prior["item_id"])
                if episode is None:
                    episode = classify_sale_episode(prior["appid"], prior_episode_anchor(prior, inputs), inputs)
                bundle_proof = None
                if episode["relation"] == "unknown" and prior["appid"] in (source.get("analysis_bundle_members") or {}):
                    if bundle_reader is None:
                        from bundle_member_analysis import current_relevance_reader
                        bundle_reader = current_relevance_reader(source)
                    bundle_proof = bundle_reader(prior["appid"], prior["accepted_at_utc"],
                                                 at or datetime.now(timezone.utc))
                if holds is None and entry is None and episode["relation"] != "same" and not bundle_proof:
                    continue
                if not history_loaded:
                    history = current_reuse_context()
                    history_loaded = True
                try:
                    exact_dossier(item, at=at)
                except (ValueError, KeyError, TypeError, OSError):
                    continue
                # A freshly validated in-flight receipt is not yet in committed
                # state. Only the canonical writer supplies this transaction-local proof.
                transient = (verified_inflight or {}).get(prior["item_id"])
                if transient and transient.get("reserved_issuance"):
                    transient = transient.get("receipt_marker")
                if (transient and transient.get("accepted_against_item_id") == lite_item["item_id"]
                        and transient in (prior.get("sale_inflight_acceptance"), prior.get("bundle_inflight_acceptance"))):
                    proof = {"contract": "DEEP-LITE-SALE-EPISODE-V1",
                             "accepted_item_id": prior["item_id"],
                             "original_manifest_id": prior["source_manifest_id"],
                             "accepted_profile_pin_sha256": prior["profile_pin_sha256"],
                             "current_profile_pin_sha256": item["profile_pin_sha256"],
                             "profile_semantic_sha256": prior["profile_semantic_sha256"],
                             "current_work_id": item["work_id"],
                             "current_authorization_id": item["authorization_id"],
                             "dossier_content_sha256": item["dossier_content_sha256"]}
                else:
                    proof = compatible_current_evidence(prior, lite_item, source, history, sale_source=item)
                if proof is not None:
                    binding = bind_current_episode(prior, inputs, episode)
                    if episode["relation"] == "same" and binding:
                        proof = {**proof, "sale_episode": episode, "assessment_profile_status": "current_for_sale",
                                 "current_profile_semantic_sha256": semantic,
                                 "sale_episode_id": binding["episode_id"]}
                        work_id = item["work_id"]
                        pair = (prior, {**item, "current_compatibility": proof, "sale_episode_binding": binding})
                        if work_id in out and out[work_id] != pair:
                            raise ValueError("ambiguous current Deep Lite work")
                        out[work_id] = pair
                        continue
                    if bundle_proof:
                        # Keep original semantic result and separate relevance
                        # proof; never write a synthetic App sale episode.
                        proof = {**proof, "contract": "BUNDLE-MEMBER-RELEVANCE-V1",
                                 "bundle_relevance": bundle_proof,
                                 "assessment_profile_status": "current_for_sale",
                                 "current_profile_semantic_sha256": semantic}
                        out[item["work_id"]] = (prior, {**item, "current_compatibility": proof})
                        continue
                    if episode["relation"] == "unknown":
                        if holds is not None:
                            holds[item["work_id"]] = episode
                        continue
                    # A confirmed next sale may use a compatible exact result
                    # for the current profile, otherwise issue new work.
        if not isinstance(entry, dict) or entry.get("fit_status") not in {"fit", "not_fit", "insufficient"}:
            continue
        lite_item = _lite_item(item)
        if (any(entry.get(k) != lite_item.get(k) for k in IDENTITY_FIELDS
                if k != "profile_pin_sha256")
                or entry.get("title") != lite_item["title"]):
            continue
        repin = entry.get("profile_pin_sha256") != item.get("profile_pin_sha256")
        if repin and (not reuse_enabled or entry["fit_status"] == "insufficient"):
            continue
        try:
            exact_dossier(item, at=at)
        except (ValueError, KeyError, TypeError, OSError):
            continue
        if repin:
            if not history_loaded:
                history = current_reuse_context()
                history_loaded = True
            evidence = compatible_current_evidence(entry, lite_item, source, history,
                sale_source=item if (entry.get("sale_inflight_acceptance") or entry.get("bundle_inflight_acceptance")) else None)
            if evidence is None:
                continue
            item = {**item, "current_compatibility": evidence}
        if (sale_enabled and entry["fit_status"] in {"fit", "not_fit"}
                and exact_game_item(lite_item)):
            binding = bind_current_episode(entry, sale_inputs(), exact_profile=True)
            if binding:
                item = {**item, "sale_episode_binding": binding}
        work_id = item["work_id"]
        if work_id in out and out[work_id] != (entry, item):
            raise ValueError("ambiguous current Deep Lite work")
        out[work_id] = (entry, item)
    return out


def refresh_policy_enabled(cfg):
    return (cfg.get("refresh_policy") or {}).get("contract") == "DEEP-LITE-REFRESH-POLICY-V1"


def private_scope_appids(source, items, now):
    from bundle_member_analysis import live_members
    live = live_members(source.get("analysis_bundle_members") or {}, now)
    private = set(source.get("analysis_bundle_only_appids") or []) & set(live)
    aliases = set(source.get("analysis_bundle_offer_alias_appids") or [])
    private -= {str(row["appid"]) for row in items if str(row["appid"]) in aliases
                and row["taste_subject_key"] != "App_" + str(row["appid"])}
    return private


def current_work_dossier(item, at, cfg):
    """New current exact-game work may reuse genuine aged evidence.
    Only the original expiry gate changes; the full identity/receipt/binding
    checks still execute. Old issued work continues through its own validator.
    """
    from deep_lite_last_accepted import exact_game_item
    historical = (refresh_policy_enabled(cfg)
                  and item.get("historical_dossier_evidence") is True
                  and exact_game_item(item))
    if historical:
        exact_dossier(item, at=at, historical=True)
        return True
    try:
        exact_dossier(item, at=at)
        return False
    except ValueError as exc:
        if (str(exc) != "Dossier expired at acceptance boundary"
                or not refresh_policy_enabled(cfg)
                or not exact_game_item(item)):
            raise
    exact_dossier(item, at=at, historical=True)
    return True


def queue_policy(cfg):
    """The one live queue policy; absent only on historical contracts."""
    policy = cfg.get("queue_policy")
    if policy is None:
        return None
    if (policy.get("contract") != "DEEP-LITE-QUEUE-POLICY-V1"
            or policy.get("ordinary_repeat_minimum_calendar_months") != 6
            or policy.get("calendar_timezone") != "Europe/Samara"
            or policy.get("group_order") != ["top100_bundle", "standalone", "other_bundle"]
            or policy.get("top100_limit") != 100):
        raise ValueError("unrecognized Deep Lite queue policy")
    return policy


def repeat_interval_elapsed(accepted_at, at, policy):
    """Calendar anniversary in the owner's civil timezone, then compare instants."""
    try:
        if accepted_at is None or at is None:
            return False
        accepted = utc(accepted_at)
        now = utc(at)
        if accepted > now:
            return False
        zone = ZoneInfo(policy["calendar_timezone"])
        local = accepted.astimezone(zone)
        year, month0 = divmod(local.year * 12 + local.month - 1
                              + policy["ordinary_repeat_minimum_calendar_months"], 12)
        month = month0 + 1
        anniversary = local.replace(year=year, month=month,
                                    day=min(local.day, calendar.monthrange(year, month)[1]))
        return now >= anniversary.astimezone(timezone.utc)
    except (ValueError, KeyError, TypeError, OverflowError):
        return False


def repeat_required(*, private, profile_changed, relation, accepted_at=None, at=None, policy=None):
    """Unknown sale is not new; a new live repeat also needs the calendar interval.

    Absent policy is the original historical contract, not today's production setting.
    """
    return (not private and profile_changed and relation == "new"
            and (policy is None or repeat_interval_elapsed(accepted_at, at, policy)))


def current_top100_bundle_members(source, now, policy):
    """Only sealed, available, current V3 winner offers may promote an exact game.

    The current scope and ranking must refer to the same commercial observation.
    An old or unverified view is unknown, not proof of rank or absence.
    """
    import purchase_v3_publication as pub
    try:
        visual = load(ROOT / "data/production/visual/current.json")
        view = visual.get(pub.VIEW) or {}
        status = visual.get("purchase_v3_status") or {}
        start = utc(view["source_mailing_updated_at_utc"])
        observed = utc(view["commercial_observed_at_utc"])
        semantic = utc(view["semantic_snapshot_at_utc"])
        verified = utc(status["verified_at_utc"])
        if (pub.mode() != "visible" or status.get("status") != "available"
                or status.get("prices_historical") is True
                or visual.get("purchase_ranking_authority") != pub.RANKING_AUTHORITY
                or view.get("ranking_authority") != pub.RANKING_AUTHORITY
                or view.get("canonical_v2_retained") is not False
                or not start <= observed <= semantic <= verified <= now
                or now - start > pub.sealed_max_age(view)
                or verified - start > pub.sealed_max_age(view)
                or utc(source["analysis_bundle_observed_at_utc"]) != observed
                or view.get("bindings") != pub.bindings()
                or view.get("source_observation_sha256") != pub.digest(pub.SIDE)
                or view.get("source_sale_sha256") != pub.digest(pub.SALE)):
            return None, {}
        cards = pub.verified_diagnostic_cards(visual)
        if not cards or len(cards) > policy["top100_limit"]:
            return None, {}
        ranked = {}
        for rank, card in enumerate(cards, 1):
            offer = card["purchase_v3"]
            offer_id = offer["offer_id"]
            if offer["rank"] != rank or card["priority_rank"] != rank:
                return None, {}
            if not offer_id.startswith(("Sub_", "Bundle_")):
                continue
            if offer.get("end_utc") and utc(offer["end_utc"]) <= now:
                continue
            inventory = offer.get("content_inventory") or []
            typed = {row["appid"]: row for row in inventory
                     if row.get("app_type") == "game" and isinstance(row.get("appid"), str)
                     and row["appid"].isdigit()}
            if len(typed) < 2:
                continue
            for appid, row in typed.items():
                member = (source.get("analysis_bundle_members") or {}).get(appid) or {}
                route = (member.get("offer_observations") or {}).get(offer_id) or {}
                if (member.get("appid") != appid or not member.get("title")
                        or row.get("title") != member["title"] or row.get("ownership") == "owned"
                        or offer_id not in (member.get("offer_ids") or [])
                        or not route or utc(route["observed_at_utc"]) != observed
                        or (route.get("end_utc") and utc(route["end_utc"]) <= now)):
                    continue
                ranked.setdefault(appid, {})[offer_id] = rank
        proof = {"verified_view_sha256": status["verified_view_sha256"],
                 "commercial_observed_at_utc": observed.isoformat(),
                 "verified_at_utc": verified.isoformat()}
        return proof, ranked
    except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError):
        return None, {}


def queue_priority(source, items, current_state, now, cfg):
    """Stable three groups; rank uncertainty cannot become bundle priority."""
    from deep_lite_last_accepted import exact_game_item
    policy = queue_policy(cfg)
    proof, ranked = current_top100_bundle_members(source, now, policy)
    known_private = set(source.get("analysis_bundle_only_appids") or [])
    live_private = private_scope_appids(source, items, now)
    analyzed = {str(e["appid"]) for e in (current_state.get("entries") or {}).values()
                if isinstance(e, dict) and e.get("appid") is not None}
    groups = {}
    evidence = {}
    appid_counts = {}
    for item in items:
        appid_counts[str(item["appid"])] = appid_counts.get(str(item["appid"]), 0) + 1
    for item in items:
        appid = str(item["appid"])
        exact = exact_game_item(item)
        member = (source.get("analysis_bundle_members") or {}).get(appid) or {}
        top = ranked.get(appid) if exact and item.get("title") == member.get("title") else None
        if appid_counts[appid] > 1:
            # Do not let a role change choose a different identity for the same
            # AppID. The existing reservation writer deduplicates AppIDs in order.
            group = "other_bundle"
            evidence[item["item_id"]] = {"group": group, "classification": "ambiguous_appid"}
        elif top:
            group = "top100_bundle"
            evidence[item["item_id"]] = {"group": group, "top100_offers": top}
        elif exact and appid not in known_private:
            group = "standalone"
            evidence[item["item_id"]] = {"group": group}
        else:
            group = "other_bundle"
            evidence[item["item_id"]] = {"group": group, "classification":
                ("known_bundle_only" if exact and appid in live_private and proof is not None
                 else "unknown_rank_or_scope")}
        groups[item["item_id"]] = policy["group_order"].index(group)
    items.sort(key=lambda row: (groups[row["item_id"]], str(row["appid"]) in analyzed))
    return {"contract": policy["contract"], "ranking_status": "verified" if proof else "unknown",
            "ranking_evidence": proof, "items": evidence}


def _accepted_matches(source, items, current_state, at, cfg, *, holds=None, verified_inflight=None, sale_projection=None, refreshes=None):
    """One current selection, with original historical proof separate from refresh."""
    out = _legacy_accepted_matches(source, items, current_state, at, cfg, holds=holds,
                                  verified_inflight=verified_inflight, sale_projection=sale_projection)
    if not refresh_policy_enabled(cfg):
        return out
    from deep_lite_last_accepted import (compatible_current_evidence, current_reuse_context,
        latest_definitive, sale_episode_context, classify_sale_episode, prior_episode_anchor,
        bind_current_episode, exact_game_item, _valid_shape)
    now = at or datetime.now(timezone.utc)
    latest = latest_definitive(current_state)
    private = private_scope_appids(source, items, now)
    # A missing/ambiguous definitive proof is not a first-ever analysis.
    definitive_history = {e.get("appid") for e in (current_state.get("entries") or {}).values()
                          if isinstance(e, dict) and e.get("fit_status") in {"fit", "not_fit"}}
    profile = source.get("profile_pin") or {}
    semantic = (source.get("semantic_bindings") or {}).get("profile_semantic_sha256")
    context = None
    history_loaded = False
    sale_context = sale_projection[0] if sale_projection is not None else None
    sale_loaded = sale_projection is not None
    relations = sale_projection[1] if sale_projection is not None else {}
    def sale_inputs():
        nonlocal sale_context, sale_loaded
        if not sale_loaded:
            earliest = min((utc(e["accepted_at_utc"]) for e in latest.values()), default=None)
            sale_context = sale_episode_context(now, earliest)
            sale_loaded = True
        return sale_context

    for item in items:
        if (item.get("work_mode") != "normal_first_pass"
                or item.get("profile_pin_sha256") != profile.get("pin_sha256")
                or item.get("profile_semantic_sha256") != semantic):
            continue
        current = _lite_item(item)
        prior = latest.get(item.get("appid"))
        if not exact_game_item(current):
            continue
        work_id = item["work_id"]
        if not prior or prior["title"] != current["title"]:
            # A fresh exact match has already passed the legacy identity,
            # authorization and strict Dossier clock. It does not claim
            # historical reuse (including archived pilot and narrow reads).
            # Only absent exact authority needs the historical work hold.
            if item["appid"] in definitive_history and work_id not in out:
                if holds is not None:
                    holds[work_id] = {"reason": "historical_acceptance_unproved"}
            continue
        old_match = out.get(work_id)
        is_private = item["appid"] in private
        changed = prior["profile_semantic_sha256"] != semantic
        # A newly accepted collision-safe repeat is just as exact as a
        # legacy un-salted current row. This also covers the canonical
        # writer's in-memory transaction before its receipt is committed.
        if not changed and prior.get("refresh_after_item_id"):
            exact = _lite_item({**item, "refresh_after_item_id": prior["refresh_after_item_id"]})
            if (_valid_shape(exact["item_id"], prior)
                    and all(prior.get(k) == exact.get(k) for k in IDENTITY_FIELDS)):
                try:
                    # Exact salted identity by itself is not proof of an
                    # expired original authorization. Historical matching below
                    # replays the original receipt instead.
                    exact_dossier(item, at=at)
                except (ValueError, KeyError, TypeError, OSError):
                    pass
                else:
                    selected = item
                    if not is_private:
                        binding = bind_current_episode(prior, sale_inputs(), exact_profile=True)
                        if binding:
                            selected = {**item, "sale_episode_binding": binding}
                    out[work_id] = (prior, selected)
                    if holds is not None:
                        holds.pop(work_id, None)
                    continue
        # The existing exact or positively protected latest result is already
        # proved. Keep its original anchor treatment and receipt unchanged.
        if old_match and old_match[0] == prior and not prior.get("reserved_history_acceptance"):
            if is_private:
                # Private analysis does not pin an ordinary App sale.
                out[work_id] = (prior, {k: v for k, v in old_match[1].items()
                                       if k != "sale_episode_binding"})
                continue
            if not changed:
                continue
            # Reprove historical origin before interpreting a changed-profile
            # result as an ordinary sale assessment after role transition.
        if not history_loaded:
            context = current_reuse_context()
            history_loaded = True
        transient = (verified_inflight or {}).get(prior["item_id"])
        marker = prior.get("reserved_history_acceptance")
        if transient and transient.get("reserved_issuance"):
            # Canonical writer just checked the original reserved authority.
            # Require the exact newly accepted entry, not an unrelated receipt.
            issuance = transient["reserved_issuance"]
            if (transient.get("accepted_entry") == prior
                    and issuance.get("original_manifest_id") == prior.get("source_manifest_id")
                    and issuance.get("contract") == "DEEP-LITE-RESERVED-HISTORY-V1"):
                marker = issuance
                transient = issuance
        if (marker and transient == marker and marker.get("contract") == "DEEP-LITE-RESERVED-HISTORY-V1"):
            # Transaction-local proof is supplied only by the canonical writer
            # after exact original reservation validation. Persisted rows must
            # independently reproduce the receipt in committed history.
            proof = {"accepted_item_id": prior["item_id"],
                     "original_manifest_id": marker["original_manifest_id"],
                     "accepted_profile_pin_sha256": prior["profile_pin_sha256"],
                     "current_profile_pin_sha256": current["profile_pin_sha256"],
                     "profile_semantic_sha256": prior["profile_semantic_sha256"],
                     "current_work_id": current["work_id"],
                     "current_authorization_id": current["authorization_id"],
                     "dossier_content_sha256": prior["dossier_content_sha256"],
                     "original_dossier_path": prior["dossier_path"],
                     "original_semantic_generation_id": marker["original_semantic_generation_id"],
                     "original_private_bundle": marker["original_private_bundle"],
                     "accepted_at_utc": prior["accepted_at_utc"]}
        else:
            proof = compatible_current_evidence(prior, current, source, context,
                                                sale_source=item, historical_reuse=True)
        if proof is None:
            # Preserve the already-proved strict current match only when it
            # is the latest result and does not require reserved-history proof.
            if old_match and old_match[0] == prior and not prior.get("reserved_history_acceptance") and not changed:
                continue
            out.pop(work_id, None)
            if holds is not None:
                holds[work_id] = {"reason": "historical_acceptance_unproved"}
            continue
        relation = None
        binding = None
        ordinary_baseline = False
        if not is_private:
            inputs = sale_inputs()
            anchor = prior_episode_anchor(prior, inputs)
            relation = relations.get(prior["item_id"])
            if relation is None:
                relation = classify_sale_episode(prior["appid"], anchor, inputs)
            if proof.get("original_private_bundle") and utc(anchor) == utc(prior["accepted_at_utc"]):
                # Private history alone cannot establish an original ordinary
                # App episode. A later genuine ordinary binding can do so.
                relation = {"relation": "unknown", "reason": "original_private_app_sale_unproved"}
                ordinary_baseline = True
            policy = queue_policy(cfg)
            due_without_interval = repeat_required(private=False, profile_changed=changed,
                                                   relation=relation["relation"])
            if repeat_required(private=False, profile_changed=changed, relation=relation["relation"],
                               accepted_at=prior["accepted_at_utc"], at=now, policy=policy):
                # Never fall back to an older assessment on profile reversion.
                out.pop(work_id, None)
                if holds is not None:
                    holds.pop(work_id, None)
                # The last accepted assessment is B but current profile may
                # return to A, whose original immutable ID already exists.
                # A proved new sale is the only permission to mint a new ID.
                entries = current_state.get("entries") or {}
                if current["item_id"] in entries:
                    replacement = _lite_item({**item, "refresh_after_item_id": prior["item_id"]})
                    existing = entries.get(replacement["item_id"])
                    if (isinstance(existing, dict) and existing.get("fit_status") == "insufficient"
                            and existing.get("title") == replacement["title"]
                            and all(existing.get(k) == replacement.get(k) for k in IDENTITY_FIELDS)):
                        try:
                            exact_dossier(item, at=at)
                        except (ValueError, KeyError, TypeError, OSError):
                            pass
                        else:
                            out[work_id] = (existing, item)
                            continue
                    if refreshes is not None:
                        refreshes[work_id] = prior["item_id"]
                continue
            if (old_match and old_match[0] == prior and relation["relation"] == "same"
                    and not proof.get("original_private_bundle") and not prior.get("reserved_history_acceptance")):
                continue
            binding = bind_current_episode(prior, inputs, relation, exact_profile=not changed,
                                           **({"ordinary_baseline": True} if ordinary_baseline else {}))
        # The legacy match in this very invocation already checked the
        # exact current Dossier bytes, binding, identity and strict clock.
        # Reuse only that completed current-input check; never reuse an
        # original receipt/assessment proof or cache mutable eligibility.
        prior_input = old_match[1] if old_match else None
        same_verified_input = (prior_input is not None
            and all(prior_input.get(k) == item.get(k) for k in (
                "appid", "dossier_path", "dossier_content_sha256",
                "dossier_compatibility_binding", "semantic_input")))
        if not same_verified_input:
            try:
                current_work_dossier(item, at, cfg)
            except (ValueError, KeyError, TypeError, OSError):
                continue
        proof = {**proof, "contract": "DEEP-LITE-REFRESH-POLICY-V1",
                 "assessment_profile_status": ("retained_bundle_history" if is_private
                                               else "retained_ordinary_history"),
                 "current_profile_semantic_sha256": semantic,
                 "refresh_pending": False,
                 **({"sale_episode": relation} if relation is not None else {}),
                 **({"repeat_deferred_by_calendar": True} if not is_private and policy is not None
                    and due_without_interval and utc(prior["accepted_at_utc"]) <= now else {})}
        # Only the existing same-sale selection may seed changed-profile
        # anchors. Newly retained historical rows are coverage, not new ratings.
        selected = {**item, "current_compatibility": proof}
        if binding:
            selected["sale_episode_binding"] = binding
        out[work_id] = (prior, selected)
        if holds is not None:
            holds.pop(work_id, None)
    return out


@read_only_git_snapshot
def build_work(source=None, current_state=None, at=None, *, verified_inflight=None):
    cfg = contract()
    source = source if source is not None else load(SOURCE_WORK)
    current_state = current_state if current_state is not None else state()
    if source.get("contract") != "PROGRESSIVE-PASS2-WORK-V1":
        raise ValueError("Deep Lite requires canonical GitHub-owned Deep work")
    profile = source.get("profile_pin") or {}
    identity = profile.get("profile_identity") or {}
    if (
        profile.get("contract") != "PROGRESSIVE-PROFILE-PIN-V1"
        or not identity.get("blob_sha") or not identity.get("content_sha256")
    ):
        raise ValueError("Exact pinned profile missing")
    if not (source.get("pass2_active") and source.get("implemented")):
        raise ValueError("Upstream Deep scope inactive")
    out = []
    blocked = []
    primary = [src for src in source.get("items") or [] if src.get("work_mode") == "normal_first_pass"]
    known_work_ids = {row["work_id"] for row in primary}
    # During active cutover the old V2 authoritative completions may no longer
    # occur in its own queue. Give them new Lite work from exact accepted Dossiers.
    backfill = (
        _current_v3_backfill(source, known_work_ids, at)
        if cfg["active"] else []
    )
    eligible = primary + backfill
    private = private_scope_appids(source, eligible, at or datetime.now(timezone.utc))
    # The daily manifest is also the new-work gate for private Deep Lite.
    # Do NOT narrow the source/backfill/matches used for accepted publication
    # or original reserved-batch intake.
    dossier_manifest = load(ROOT / "data/production/pre_ai/taste_steam_review_dossier_work.json")
    selectivity, deferred = None, set()
    # Frozen historical replays intentionally overlay this producer without
    # future policy modules. A pre-policy manifest must remain independent.
    if "bundle_work_selectivity" in dossier_manifest:
        from bundle_work_selectivity import selection_from_manifest, deferred_private
        selectivity = selection_from_manifest(dossier_manifest)
        deferred = deferred_private(dossier_manifest, private)
    newly_private = (private - (set(dossier_manifest["ordered_appids"]) -
                                set(dossier_manifest["bundle_only_analysis_appids"]))
                     if selectivity else private)
    deferred_pending = set()

    historical_dossier_bindings = {}
    holds = {}
    refreshes = {}
    matches = _accepted_matches(source, eligible, current_state, at, cfg, holds=holds,
                                verified_inflight=verified_inflight, refreshes=refreshes)
    baseline = anchors(cfg, {**profile, "semantic_bindings": source.get("semantic_bindings")},
                       {"entries": {entry["item_id"]: entry for entry, _ in matches.values()},
                        "sale_protected_item_ids": {entry["item_id"] for entry, item in matches.values()
                            if (item.get("current_compatibility") or {}).get("assessment_profile_status") == "current_for_sale"}})
    if not baseline:
        raise ValueError("current profile version has no verified comparison anchors")
    for src in eligible:
        if src.get("work_mode") != "normal_first_pass":
            continue
        if (
            src.get("profile_pin_sha256") != profile.get("pin_sha256")
            or src.get("profile_semantic_sha256") != (
                (source.get("semantic_bindings") or {}).get("profile_semantic_sha256")
            )
        ):
            blocked.append({"appid": src.get("appid"), "reason": "profile_pin_mismatch"})
            continue
        if src["work_id"] in refreshes:
            src = {**src, "refresh_after_item_id": refreshes[src["work_id"]]}
        id_ = item_id(src)
        if src["work_id"] in matches:
            continue
        if str(src["appid"]) in deferred:
            from deep_lite_last_accepted import exact_game_item
            if exact_game_item(src):
                deferred_pending.add(str(src["appid"]))
                continue
        if src["work_id"] in holds:
            evidence = holds[src["work_id"]]
            blocked.append({"appid": src["appid"],
                            "reason": ("historical_acceptance_unproved" if evidence.get("reason") ==
                                       "historical_acceptance_unproved" else "sale_episode_unknown"),
                            "sale_evidence": evidence})
            continue
        if id_ in (current_state.get("entries") or {}):
            # Immutable collision: failed proof is not permission to reissue
            # or overwrite an already accepted exact item ID.
            blocked.append({"appid": src["appid"],
                            "reason": "immutable_existing_result_not_current_compatible"})
            continue
        try:
            historical = current_work_dossier(src, at, cfg)
        except (ValueError, KeyError, TypeError, OSError) as exc:
            blocked.append({"appid": src.get("appid"), "reason": str(exc)})
            continue
        lite_item = _lite_item(src, baseline)
        if historical:
            historical_dossier_bindings[lite_item["item_id"]] = {
                k: lite_item[k] for k in ("appid", "dossier_path", "dossier_content_sha256")}
        out.append(lite_item)
    # Historical analysis is per AppID, not the current profile/Dossier key.
    # Partition the entire eligible queue (primary and backfill) stably, so
    # re-analysis cannot preempt a game with no accepted Deep Lite history.
    analyzed_appids = {str(entry["appid"]) for entry in (current_state.get("entries") or {}).values()}
    priority = set(source.get("analysis_bundle_members") or {})
    if source.get("analysis_bundle_observed_at_utc"):
        from bundle_member_analysis import live_members
        priority = set(live_members(source.get("analysis_bundle_members") or {},
                                    at or datetime.now(timezone.utc)))
    queue_evidence = None
    if queue_policy(cfg) is not None:
        queue_evidence = queue_priority(source, out, current_state, at or datetime.now(timezone.utc), cfg)
    else:
        out.sort(key=lambda row: (str(row["appid"]) not in priority,
                                  str(row["appid"]) in analyzed_appids))
    if selectivity:
        # Keep existing relative ranking within ordinary and private groups;
        # ordinary work (including overlaps) must not wait behind new private work.
        from deep_lite_last_accepted import exact_game_item
        out.sort(key=lambda row: exact_game_item(row) and str(row["appid"]) in newly_private)
    manifest = {
        "contract": WORK_CONTRACT, "schema_version": 1,
        "mode": cfg["status"], "active": cfg["active"],
        "source_work_sha256": sha256(source),
        "eligible_backfill_sha256": sha256([
            {"work_id": row["work_id"], "dossier_sha": row["dossier_content_sha256"]}
            for row in backfill
        ]),
        "profile_pin": profile, "semantic_bindings": source.get("semantic_bindings"),
        "items": out, "blocked": blocked,
        **({"bundle_work_selectivity": {
            "contract": selectivity["contract"], "rank_status": selectivity["rank_status"],
            "dossier_snapshot_id": dossier_manifest["snapshot_id"],
            "deferred_pending_count": len(deferred_pending),
        }} if selectivity else {}),
    }
    if queue_evidence is not None:
        manifest["queue_policy"] = {k: v for k, v in queue_evidence.items() if k != "items"}
    if (cfg.get("sale_episode_policy") or {}).get("contract") == "DEEP-LITE-SALE-EPISODE-V1":
        manifest["sale_observation_sha256"] = sha256(load(ROOT / "data/production/pre_ai/store_snapshot.json"))
        bindings = {}
        if refresh_policy_enabled(cfg):
            from deep_lite_last_accepted import carried_episode_bindings
            bindings = carried_episode_bindings(current_state, at or datetime.now(timezone.utc))
        # Current positively observed ordinary bindings may supersede their
        # retained predecessors. Private selection and absent scope never do.
        bindings.update({entry["item_id"]: item["sale_episode_binding"]
                         for entry, item in matches.values() if item.get("sale_episode_binding")})
        if bindings:
            manifest["sale_episode_bindings"] = bindings
    if source.get("analysis_bundle_observed_at_utc"):
        from bundle_member_analysis import live_members
        live = live_members(source.get("analysis_bundle_members") or {}, at or datetime.now(timezone.utc))
        private = set(source.get("analysis_bundle_only_appids") or []) & set(live)
        # A compatible ordinary backfill still wins. Never label that offer's
        # result as an issued private App for retired-reservation acceptance.
        aliases = set(source.get("analysis_bundle_offer_alias_appids") or [])
        private -= {str(row["appid"]) for row in eligible
                    if str(row["appid"]) in aliases
                    and row["taste_subject_key"] != "App_" + str(row["appid"])}
        manifest["bundle_analysis_scope"] = {
            "contract": "BUNDLE-MEMBER-ANALYSIS-SCOPE-V1",
            "observed_at_utc": source["analysis_bundle_observed_at_utc"],
            "appids": sorted(live),
            "private_appids": sorted(private),
        }
    if refresh_policy_enabled(cfg):
        manifest["refresh_policy_contract"] = cfg["refresh_policy"]["contract"]
    if historical_dossier_bindings:
        manifest["historical_dossier_bindings"] = historical_dossier_bindings
        # The marker is part of the immutable manifest hash/reservation.
        # Previously issued manifests (without marker) keep private-only proof.
        if any(row["appid"] not in private for row in historical_dossier_bindings.values()):
            manifest["dossier_history_policy"] = "DOSSIER-NATIVE-REVIEW-CATEGORY-V1"
    manifest_id = sha256(manifest)
    manifest["manual_manifest_id"] = manifest_id
    manifest["manual_submission_path"] = f"data/ai_inbox/deep_lite/results/batch_{manifest_id}.json"
    return manifest


def validate_result(result, item):
    if not isinstance(result, dict) or result.get("contract") != CONTRACT or result.get("schema_version") != 1:
        raise ValueError("wrong Deep Lite result contract")
    for name in IDENTITY_FIELDS:
        if result.get(name) != item.get(name):
            raise ValueError("Deep Lite result identity mismatch: " + name)
    allowed = {"schema_version", "contract", *IDENTITY_FIELDS, *SECTIONS,
               "placement_reason", "fit_status", "relative_placement"}
    if set(result) != allowed:
        raise ValueError("Deep Lite requires only four semantic sections + minimal identity/placement")
    for name in SECTIONS:
        values = result[name]
        if (
            not isinstance(values, list) or len(values) > 8
            or any(not isinstance(s, str) or not s.strip() or len(s) > 600 for s in values)
        ):
            raise ValueError("invalid qualitative section: " + name)
    reason = result.get("placement_reason")
    if not isinstance(reason, str) or not reason.strip() or len(reason) > 1200:
        raise ValueError("missing specific placement reason")
    status = result.get("fit_status")
    if status not in {"fit", "not_fit", "insufficient"}:
        raise ValueError("unsupported fit status")
    placement = result.get("relative_placement")
    if not isinstance(placement, dict) or set(placement) != {"higher_anchor_id", "lower_anchor_id"}:
        raise ValueError("relative placement missing")
    high = placement["higher_anchor_id"]
    low = placement["lower_anchor_id"]
    if status != "fit":
        if high is not None or low is not None:
            raise ValueError("not-fit/insufficient must not fabricate a fit score")
        return {"fit_points": None, "anchor_span": None}
    if not result.get("positives"):
        raise ValueError("fit requires at least one concrete positive")
    ranking = {a["anchor_id"]: (i, a["fit_points"]) for i, a in enumerate(item["reference_anchors"])}
    if not ranking:
        raise ValueError("fit comparison requires GitHub-selected references")
    if high is None and low is None:
        raise ValueError("fit requires a relative comparison")
    if high is not None and high not in ranking or low is not None and low not in ranking:
        raise ValueError("unknown GitHub-selected anchor")
    if high is not None and low is not None and ranking[high][0] >= ranking[low][0]:
        raise ValueError("reversed/crossed anchor bounds")
    upper = 56.0 if high is None else ranking[high][1]
    lower = 0.0 if low is None else ranking[low][1]
    if not 0 <= lower <= upper <= 56:
        raise ValueError("anchor score interval invalid")
    return {"fit_points": round((upper + lower) / 2, 1), "anchor_span": [high, low]}


def ingest_results(work, results, starting_state=None, accepted_at=None, ranked_scores=None):
    """Each result is isolated; one rejection cannot roll back later accepted siblings."""
    if work.get("contract") != WORK_CONTRACT:
        raise ValueError("unrecognized Deep Lite work")
    current = starting_state if starting_state is not None else state()
    accepted_at = accepted_at or datetime.now(timezone.utc).isoformat()
    eligible = {x["item_id"]: x for x in work.get("items") or []}
    output = {"accepted": [], "rejected": [], "duplicate": []}
    for path, result in results:
        try:
            item = eligible.get(result.get("item_id")) if isinstance(result, dict) else None
            if not item:
                raise ValueError("not in exact current GitHub work")
            verdict = validate_result(result, item)
            id_ = item["item_id"]
            if "refresh_after_item_id" in item and item_id(item) != id_:
                raise ValueError("repeat identity does not bind its predecessor")
            if ranked_scores is not None and result["fit_status"] == "fit":
                points = ranked_scores[id_]
                if not 0 <= points <= 56:
                    raise ValueError("manual comparative placement out of range")
                verdict["fit_points"] = points
            if id_ in current["entries"]:
                if current["entries"][id_].get("result_sha256") == sha256(result):
                    output["duplicate"].append(id_)
                    continue
                raise ValueError("immutable result collision")
            entry = {
                **{name: item[name] for name in IDENTITY_FIELDS},
                "title": item["title"], "fit_status": result["fit_status"],
                "fit_points": verdict["fit_points"], "anchor_span": verdict["anchor_span"],
                **{k: result[k] for k in (*SECTIONS, "placement_reason")},
                "accepted_at_utc": accepted_at, "result_sha256": sha256(result),
                "source_path": str(path),
            }
            if "refresh_after_item_id" in item:
                entry["refresh_after_item_id"] = item["refresh_after_item_id"]
            current["entries"][id_] = entry
            output["accepted"].append({"appid": item["appid"], "item_id": id_, "fit_points": entry["fit_points"]})
        except (ValueError, KeyError, TypeError) as exc:
            output["rejected"].append({"file": str(path), "reason": str(exc)})
    current["order"] = [
        k for k, v in sorted(
            current["entries"].items(),
            key=lambda row: (
                row[1].get("fit_points") is None,
                -(row[1].get("fit_points") if row[1].get("fit_points") is not None else -1),
                row[1].get("accepted_at_utc") or "", row[0],
            ),
        )
    ]
    return current, output


def _same_manual_input(original, current, old_work, current_work):
    """Only queue/anchor drift and a byte-identical profile repin are harmless."""
    if old_work.get("semantic_bindings") != current_work.get("semantic_bindings"):
        return False
    old_pin, new_pin = old_work.get("profile_pin") or {}, current_work.get("profile_pin") or {}
    for item, pin in ((original, old_pin), (current, new_pin)):
        if not pin.get("pin_sha256") or item.get("profile_pin_sha256") != pin["pin_sha256"]:
            return False
    def profile_bytes(pin):
        ident = pin.get("profile_identity") or {}
        keys = ("repository", "path", "blob_sha", "content_sha256", "bytes")
        if not all(ident.get(k) for k in keys):
            return None
        return tuple(ident[k] for k in keys)
    if not profile_bytes(old_pin) or profile_bytes(old_pin) != profile_bytes(new_pin):
        return False
    ignored = {"reference_anchors", "profile_pin_sha256"}
    return ({k: v for k, v in original.items() if k not in ignored}
            == {k: v for k, v in current.items() if k not in ignored})


def _retired_bundle_assignment(original_work, current_work, original, origin, at=None):
    """Narrow historical-only exception; no relaxation of original provenance."""
    import subprocess
    from deep_lite_last_accepted import _verified_profile
    from deep_lite_reserved_batches import reservation_path
    from dossier_v3_canonical import _git_bytes
    try:
        old = original_work["bundle_analysis_scope"]
        new = current_work["bundle_analysis_scope"]
        appid = original["appid"]
        if (old["contract"] != "BUNDLE-MEMBER-ANALYSIS-SCOPE-V1"
                or new["contract"] != old["contract"]
                or appid not in old["private_appids"] or appid not in old["appids"]
                or appid in new["appids"]
                or utc(new["observed_at_utc"]) < utc(old["observed_at_utc"])
                or not original_work.get("reserved_batch")):
            return False
        # The canonical caller resolved the create-only submission against
        # this exact GitHub-issued immutable reservation before intake.
        import re
        if not re.fullmatch(r"[a-f0-9]{40}", origin):
            return False
        committed = expand_work(json.loads(_git_bytes(ROOT, origin, reservation_path(original_work))))
        if committed != original_work:
            return False
        _verified_profile(original_work)
        # The original private assignment alone can authorize an aged
        # Dossier; ordinary and earlier unmarked reservations stay strict.
        if historical_dossier_authorized(original_work, original):
            exact_dossier(original, at=at, original_lite=True, historical=True)
        else:
            exact_dossier(original, at=at, original_lite=True)
        return True
    except (ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError):
        return False


def ingest_manual_batch(work, path, batch, starting_state=None, accepted_at=None, current_work=None, *, sale_origin=None, retired_origin=None):
    """One ordered semantic batch. Bind identity and place scores in GitHub, not in the model."""
    current = starting_state if starting_state is not None else state()
    empty_report = {"accepted": [], "rejected": [], "duplicate": []}
    expected = work.get("manual_manifest_id")
    if (
        not isinstance(batch, dict) or set(batch) != {"contract", "manifest_id", "ranked_games"}
        or batch.get("contract") != "DEEP-LITE-MANUAL-BATCH-V1"
        or not expected or batch.get("manifest_id") != expected
        or Path(path).name != f"batch_{expected}.json"
        or not isinstance(batch.get("ranked_games"), list)
    ):
        empty_report["rejected"].append({"file": str(path), "reason": "invalid or stale manual batch"})
        return current, empty_report
    accepted_at = accepted_at or datetime.now(timezone.utc).isoformat()
    rows = batch["ranked_games"]
    if work.get("reserved_batch") is not None and len(rows) != len(work["items"]):
        empty_report["rejected"].append({"file": str(path), "reason": "incomplete immutable reserved batch"})
        return current, empty_report
    by_appid = {item["appid"]: item for item in work.get("items") or []}
    from collections import Counter
    counts = Counter(str(row.get("appid")) for row in rows if isinstance(row, dict))
    valid, groups, rejected = [], {}, []
    current_by_id = {i["item_id"]: i for i in (current_work or {}).get("items", [])}
    rebound_items = {}
    inflight_proofs = {}
    bundle_inflight_proofs = {}
    historical_proofs = {}
    reserved_history_proofs = {}
    accepted_reserved_history = {}
    # Only the canonical transport resolver supplies a proved original origin.
    # Cache per-item proof here, so original aged-input validation and later
    # historical acceptance do not independently re-read the same reservation.
    def original_reservation(item):
        if not (retired_origin and work.get("reserved_batch") and refresh_policy_enabled(contract())):
            return None
        from deep_lite_last_accepted import reserved_history_proof
        key = item["item_id"]
        if key not in reserved_history_proofs:
            reserved_history_proofs[key] = reserved_history_proof(
                work, item, retired_origin, str(path), accepted_at)
        return reserved_history_proofs[key]
    previous_interval = None
    required = {"appid", *SECTIONS, "placement_reason", "fit_status", "higher_anchor_id", "lower_anchor_id"}
    for index, row in enumerate(rows):
        try:
            if not isinstance(row, dict) or set(row) != required:
                raise ValueError("wrong manual game fields")
            appid = str(row["appid"])
            if counts[appid] != 1 or appid not in by_appid:
                raise ValueError("duplicate or unassigned game")
            item = by_appid[appid]
            if item["item_id"] in (work.get("historical_dossier_bindings") or {}):
                if not historical_dossier_authorized(work, item):
                    raise ValueError("unproved original historical Dossier authorization")
                if not original_reservation(item):
                    exact_dossier(item, at=utc(accepted_at), original_lite=True, historical=True)
            result = {
                "contract": CONTRACT, "schema_version": 1,
                **{key: item[key] for key in IDENTITY_FIELDS},
                **{key: row[key] for key in (*SECTIONS, "placement_reason", "fit_status")},
                "relative_placement": {
                    "higher_anchor_id": row["higher_anchor_id"],
                    "lower_anchor_id": row["lower_anchor_id"],
                },
            }
            validate_result(result, item)
            if row["fit_status"] == "fit":
                ratings = {a["anchor_id"]: a["fit_points"] for a in item["reference_anchors"]}
                hi = 56.0 if row["higher_anchor_id"] is None else ratings[row["higher_anchor_id"]]
                lo = 0.0 if row["lower_anchor_id"] is None else ratings[row["lower_anchor_id"]]
                if not hi > lo or any(lo < score < hi for score in ratings.values()):
                    raise ValueError("choose adjacent distinct anchor levels")
                interval = (hi, lo)
                if previous_interval is not None and interval != previous_interval and hi > previous_interval[1]:
                    raise ValueError("placement contradicts descending batch order")
                previous_interval = interval
                groups.setdefault(interval, []).append(item["item_id"])
            valid.append((str(path), result))
        except (ValueError, KeyError, TypeError) as exc:
            rejected.append({"file": str(path), "row": index + 1, "reason": str(exc)})
    scores = {}
    for (hi, lo), ids in groups.items():
        # Distinct internal ordinal points; presentation may round, ordering must not.
        for i, id_ in enumerate(ids, 1):
            scores[id_] = hi - (hi - lo) * i / (len(ids) + 1)
        if not (hi > scores[ids[0]] and scores[ids[-1]] > lo and
                all(scores[a] > scores[b] for a, b in zip(ids, ids[1:]))):
            # Reject only the exhausted interval rather than silently tie-break by time.
            rejected.extend({"file": str(path), "item_id": id_, "reason": "comparison interval exhausted"} for id_ in ids)
            for id_ in ids:
                scores.pop(id_, None)
    valid = [(p, d) for p, d in valid if d["fit_status"] != "fit" or d["item_id"] in scores]
    # Score the original, complete comparative order before removing stale rows.
    # New queue items cannot silently change the original reference intervals.
    if current_work is not None:
        selected = []
        for p, result in valid:
            id_ = result["item_id"]
            original = by_appid[result["appid"]]
            fresh = current_by_id.get(id_)
            if not fresh or not _same_manual_input(original, fresh, work, current_work):
                # Only a committed pre-submission work origin supplied by the
                # canonical writer can authorize a different-profile result.
                from deep_lite_last_accepted import profile_only_input, classify_sale_episode
                possible = [i for i in current_by_id.values() if i.get("appid") == result["appid"]]
                if (sale_origin is not None and result["fit_status"] in {"fit", "not_fit"}
                        and len(possible) == 1 and id_ not in current["entries"]):
                    candidate = possible[0]
                    source_item = sale_origin["source_items"].get(candidate["work_id"])
                    if (source_item and candidate["item_id"] not in current["entries"]
                            and not any((e.get(marker) or {}).get("accepted_against_item_id") == candidate["item_id"]
                                        for e in current["entries"].values()
                                        for marker in ("sale_inflight_acceptance", "bundle_inflight_acceptance"))
                            and profile_only_input(original, candidate, work, current_work, source_item)):
                        episode = classify_sale_episode(result["appid"], sale_origin["issued_at"], sale_origin["context"])
                        bundle_proof = None
                        if (episode["relation"] == "unknown"
                                and result["appid"] in (work.get("bundle_analysis_scope") or {}).get("private_appids", [])
                                and work.get("reserved_batch") and sale_origin.get("source")
                                and sha256(sale_origin["source"]) == current_work.get("source_work_sha256")):
                            from bundle_member_analysis import current_relevance_proof
                            bundle_proof = current_relevance_proof(result["appid"], sale_origin["issued_at"],
                                                                  sale_origin["source"], utc(accepted_at))
                        if episode["relation"] == "same" or bundle_proof:
                            # Preserve old identity, original anchors and original
                            # qualitative result. The new profile did not analyze it.
                            rebound_items[id_] = original
                            selected.append((p, result))
                            proof = {
                                "contract": "DEEP-LITE-SALE-INFLIGHT-V1",
                                "original_work_commit": sale_origin["commit"],
                                "issued_at_utc": sale_origin["issued_at"].isoformat(),
                                "accepted_against_manifest_id": current_work["manual_manifest_id"],
                                "accepted_against_source_work_sha256": current_work["source_work_sha256"],
                                "accepted_against_item": {k: v for k, v in candidate.items() if k != "reference_anchors"},
                                "accepted_against_item_id": candidate["item_id"],
                                "accepted_against_work_id": candidate["work_id"],
                                "accepted_against_profile_pin_sha256": candidate["profile_pin_sha256"],
                            }
                            if bundle_proof:
                                bundle_inflight_proofs[id_] = {**proof,
                                    "contract": "DEEP-LITE-BUNDLE-INFLIGHT-V1",
                                    "bundle_relevance": bundle_proof}
                            else:
                                inflight_proofs[id_] = {**proof,
                                    "sale_observed_at_utc": episode["current_observed_at_utc"],
                                    "sale_episode_id": episode["episode_id"]}
                            continue
                # New policy: definitive original reserved work remains valid
                # historical research after profile/Dossier/route drift. Do
                # not let a late result supersede an already accepted newer
                # assignment or an immutable collision. Keep original scores.
                proof = original_reservation(original) if result["fit_status"] in {"fit", "not_fit"} else None
                if (proof and id_ not in current["entries"]
                        and not any(e.get("appid") == result["appid"]
                                    and e.get("fit_status") in {"fit", "not_fit"}
                                    and utc(e["accepted_at_utc"]) >= utc(proof["issued_at_utc"])
                                    for e in current["entries"].values())):
                    rebound_items[id_] = original
                    selected.append((p, result))
                    accepted_reserved_history[id_] = proof
                    continue
                if proof:
                    rejected.append({"file": p, "item_id": id_, "reason": "original reservation superseded or immutable collision"})
                    continue
                # Legacy retired-bundle path remains for old contracts and
                # their exact transport regression. It cannot grant scope.
                if (retired_origin and not possible and id_ not in current["entries"]
                        and result["fit_status"] in {"fit", "not_fit"}
                        and _retired_bundle_assignment(work, current_work, original, retired_origin, at=utc(accepted_at))):
                    rebound_items[id_] = original
                    selected.append((p, result))
                    historical_proofs[id_] = {
                        "contract": "DEEP-LITE-BUNDLE-HISTORICAL-V1",
                        "original_work_commit": retired_origin,
                        "original_manifest_id": expected,
                    }
                    continue
                rejected.append({"file": p, "item_id": id_, "reason": "manual game no longer has identical current inputs or proved same-sale authorization"})
                continue
            # The original anchors are the actual semantic comparison evidence;
            # current exact item identity/receipt and identical profile bytes were proved above.
            rebound_items[id_] = {**fresh, "reference_anchors": original["reference_anchors"]}
            selected.append((p, {**result, "profile_pin_sha256": fresh["profile_pin_sha256"]}))
        valid = selected
        work = {**current_work, "items": list(rebound_items.values())}
    current, report = ingest_results(work, valid, starting_state=current, accepted_at=accepted_at, ranked_scores=scores)
    if current_work is not None:
        for accepted in report["accepted"]:
            entry = current["entries"][accepted["item_id"]]
            entry["source_manifest_id"] = expected
            entry["source_profile_pin_sha256"] = by_appid[accepted["appid"]]["profile_pin_sha256"]
            if accepted["item_id"] in inflight_proofs:
                entry["sale_inflight_acceptance"] = inflight_proofs[accepted["item_id"]]
            if accepted["item_id"] in bundle_inflight_proofs:
                entry["bundle_inflight_acceptance"] = bundle_inflight_proofs[accepted["item_id"]]
            if accepted["item_id"] in historical_proofs:
                entry["bundle_historical_acceptance"] = historical_proofs[accepted["item_id"]]
            elif accepted["item_id"] in accepted_reserved_history:
                entry["reserved_history_acceptance"] = accepted_reserved_history[accepted["item_id"]]
    report["rejected"] = rejected + report["rejected"]
    return current, report


def _current_projection_source(source_work, generation):
    """Validate identities before classifying a read-only projection as pending.

    PASS 1 and the commercial persistence boundary precede the PASS 2 rebuild.
    A valid prior semantic generation is expected during this interval; it has
    no current authority, but is not a corrupt current work manifest.
    """
    old_id = source_work.get("semantic_generation_id")
    old_material = source_work.get("semantic_bindings")
    current_id = generation.get("semantic_generation_id")
    current_material = generation.get("bindings")
    for identity, material in ((old_id, old_material), (current_id, current_material)):
        if (
            not isinstance(material, dict) or not material
            or any(not isinstance(value, str) or not value for value in material.values())
            or sha256(material) != identity
        ):
            raise ValueError("Deep Lite projection has invalid semantic generation binding")
    return old_id == current_id


@read_only_git_snapshot
def accepted_current_index(source_work=None, current_state=None, at=None, *, current_generation=None,
                           _only_appids=None):
    """Select exact current or proved already-accepted semantic equivalents.

    This is a read-only consumer, not a work producer or an ingest authority.
    During the daily generation handoff, publish no old-generation authority.
    The original immutable accepted record and new-submission checks remain
    unchanged.
    """
    cfg = contract()
    if not cfg["active"]:
        return {}
    source_work = source_work if source_work is not None else load(SOURCE_WORK)
    if source_work.get("contract") != "PROGRESSIVE-PASS2-WORK-V1":
        return {}
    if current_generation is None:
        import progressive_pass1
        current_generation = progressive_pass1.semantic_generation()
    if not _current_projection_source(source_work, current_generation):
        return {}
    current_state = current_state if current_state is not None else state()
    items = list(source_work.get("items") or [])
    known_ids = {row["work_id"] for row in items if row.get("work_mode") == "normal_first_pass"}
    # No Dossier read or Git provenance validation can turn a work ID absent
    # from accepted state into a publishable result. Still construct canonical
    # current bindings and enforce the generation guard; only prune impossible
    # matches before expensive evidence reads. Matching work IDs continue
    # through the original exact item ID, authorization, hash and TTL gates.
    publication_work_ids = {
        entry["work_id"] for entry in (current_state.get("entries") or {}).values()
        if isinstance(entry, dict) and isinstance(entry.get("work_id"), str)
    }
    publication_appids = set()
    sale_projection = None
    if (cfg.get("sale_episode_policy") or {}).get("contract") == "DEEP-LITE-SALE-EPISODE-V1":
        # The existing narrow backfill only needs current work IDs or a
        # plausible same-sale historical AppID. Establish the temporal gate
        # once, before expensive Dossier and original-manifest reads.
        # This is a rejection-only filter, never a proof of semantic authority.
        from deep_lite_last_accepted import (latest_definitive, sale_episode_context,
            classify_sale_episode, prior_episode_anchor)
        semantic = (source_work.get("semantic_bindings") or {}).get("profile_semantic_sha256")
        latest = latest_definitive(current_state)
        drift = {appid: e for appid, e in latest.items()
                 if e["profile_semantic_sha256"] != semantic}
        if drift:
            earliest = min(utc(e["accepted_at_utc"]) for e in latest.values())
            inputs = sale_episode_context(at or datetime.now(timezone.utc), earliest)
            relations = {e["item_id"]: classify_sale_episode(appid, prior_episode_anchor(e, inputs), inputs)
                         for appid, e in drift.items()}
            publication_appids = {appid for appid, e in drift.items()
                                  if relations[e["item_id"]]["relation"] == "same"}
            # This is only an optimization filter. The matching routine still
            # requires independent continuity and original non-profile proof.
            publication_appids.update(set(drift) & set(source_work.get("analysis_bundle_members") or {}))
            sale_projection = (inputs, relations)
    # The new retention policy can reuse a previous result even when the
    # current profile/Dossier-derived work ID changed or sale is unknown.
    if refresh_policy_enabled(cfg):
        from deep_lite_last_accepted import latest_definitive
        publication_appids.update(latest_definitive(current_state))
    # For the private V3 projection, only these exact AppIDs can be used.
    # Keep the original full generation/sale context and known work IDs;
    # reject unrelated candidates before Dossier reads, not after scoring.
    only = None if _only_appids is None else {str(a) for a in _only_appids}
    if only is not None:
        publication_work_ids = {
            entry["work_id"] for entry in (current_state.get("entries") or {}).values()
            if isinstance(entry, dict) and isinstance(entry.get("work_id"), str)
            and str(entry.get("appid")) in only}
        publication_appids &= only
    kwargs = {"publication_work_ids": publication_work_ids}
    if publication_appids:
        kwargs["publication_appids"] = publication_appids
    items.extend(_current_v3_backfill(source_work, known_ids, at, **kwargs))
    if only is not None:
        items = [item for item in items if str(item.get("appid")) in only]
    return _accepted_matches(source_work, items, current_state, at, cfg, sale_projection=sale_projection)


def semantic_taste_entry(entry, item):
    """Existing visual producer consumes accepted, not guessed, four-section semantics."""
    if entry.get("fit_status") != "fit":
        return {}
    points = entry.get("fit_points")
    if type(points) not in {int, float} or not 0 <= points <= 56:
        raise ValueError("Deep Lite fit cannot project an unaccepted comparison score")
    return {
        "key": item["taste_subject_key"],
        "appid": item["appid"],
        "verdict": "INCLUDE",
        "fit_level": "strong" if points >= 42 else "moderate",
        "reason_code": "deep_lite_exact_comparative_fit",
        "taste_fingerprint": item["taste_fingerprint"],
        "candidate_context_sha256": item["candidate_context_sha256"],
        "positive_evidence": list(entry["positives"]),
        "negative_evidence": list(entry["negatives"]),
        "deep_lite_fit_points": points,
        "deep_lite_positives": list(entry["positives"]),
        "deep_lite_negatives": list(entry["negatives"]),
        "deep_lite_nuances": list(entry["nuances"]),
        "deep_lite_placement_reason": entry["placement_reason"],
        "deep_lite_item_id": entry["item_id"],
        "fit_evidence_state": "sufficient",
        "fit_evidence_confidence": "medium",
        "evaluated_at_utc": entry["accepted_at_utc"],
        "semantic_source": "deep_lite",
        "semantic_generation_id": item["semantic_generation_id"],
        "dossier_content_sha256": entry["dossier_content_sha256"],
    }


def current_fit_semantic_entries(source_work=None, current_state=None):
    return {
        item["taste_subject_key"]: semantic_taste_entry(entry, item)
        for entry, item in accepted_current_index(source_work, current_state).values()
        if entry["fit_status"] == "fit"
    }


def current_entry(binding, current_state=None):
    """Use the same current authority as work preparation and publication."""
    match = accepted_current_index(current_state=current_state).get(binding.get("work_id"))
    if match is None:
        return None
    entry, item = match
    if any(item.get(k) != binding.get(k) for k in (
        "work_id", "appid", "profile_semantic_sha256", "dossier_content_sha256",
        "authorization_id",
    )):
        return None
    return entry

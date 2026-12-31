"""Owner-approved private bundle work selection, owned by the daily GitHub snapshot.

The full eligible manifest and commercial member graph remain intact for
immutable intake, accepted evidence, and later promotion. Only new work is
deferred. No scores are estimated for unknown games and no public ranking is
changed.
"""
from datetime import datetime
import hashlib
import json
import math
from pathlib import Path
import re

CONTRACT = "BUNDLE-PRIVATE-TOP150-WORK-V1"
FIELD = "bundle_work_selectivity"
LIMIT = 150


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def appid(value):
    return isinstance(value, str) and bool(re.fullmatch(r"[1-9][0-9]*", value))


def offer_id(value):
    return isinstance(value, str) and bool(re.fullmatch(r"(?:Sub|Bundle)_[1-9][0-9]*", value))


def independent_contexts(manifest, contexts):
    """Only exact independent base-game rows; never a representative package."""
    private = set(manifest.get("bundle_only_analysis_appids", []))
    ordinary = {row["appid"]: row["title"] for row in manifest["items"]
                if row["appid"] not in private}
    candidates = {}
    for row in contexts:
        aid = str(row.get("taste_subject_key") or "").removeprefix("App_")
        if (not appid(aid) or aid not in ordinary
                or row.get("family_type") != "base_game"
                or row.get("family_id") != "game:" + aid
                or row.get("taste_subject_key") != "App_" + aid
                or (row.get("semantic_condition") or {}).get("base_appids") != [aid]):
            continue
        if aid in candidates:
            raise ValueError("ambiguous independent bundle seed")
        candidates[aid] = {"title": ordinary[aid],
                           "wishlist": bool((row.get("context_only") or {}).get("wishlist"))}
    return candidates


def verified_winner_guards(cards):
    """Caller supplies sealed cards only. Historical IDs are conservative
    protections, never evidence of a current price or entitlement."""
    seeds, routes = set(), set()
    for card in cards:
        row = card["purchase_v3"]
        family = row.get("anchor_family_id", "")
        aid = family.removeprefix("game:")
        if family.startswith("game:") and appid(aid):
            seeds.add(aid)
        for option in [row, *(row.get("purchase_alternatives") or []),
                       *(row.get("content_alternatives") or [])]:
            key = option.get("offer_id")
            if offer_id(key):
                routes.add(key)
    return seeds, routes


def select(manifest, members, candidates, verified, *, score, now,
           winner_seeds=(), winner_routes=(), prior_protected=(), evidence_available=True,
           winner_view_sha256=None):
    """Rank verified ordinary assessments using the existing personal formula.

    The known ranking is provisional until all independent candidates have a
    definitive result. Unknowns stay in ordinary work; no irreversible filter.
    All exact scores tied on the 150th canonical score are protected.
    """
    private = set(manifest.get("bundle_only_analysis_appids") or [])
    ordinary = set(manifest["ordered_appids"]) - private
    if not private <= set(members) or not set(candidates) <= ordinary:
        raise ValueError("bundle selection does not match frozen scope")
    ranked, definitive, rank_inputs = [], set(), []
    for aid, context in candidates.items():
        entry = verified.get(aid) or {}
        if entry.get("appid") != aid or entry.get("title") != context["title"]:
            continue
        try:
            stamp = datetime.fromisoformat(entry["accepted_at_utc"].replace("Z", "+00:00"))
            if stamp > now or entry.get("fit_status") not in {"fit", "not_fit"}:
                continue
            identity = entry["item_id"]
            if not isinstance(identity, str) or not identity:
                continue
            if entry["fit_status"] == "fit":
                points = score({"analysis_semantic_source": "deep_lite_last_accepted",
                                "deep_lite_fit_points": entry["fit_points"],
                                "wishlist": context["wishlist"]})
                if type(points) not in (int, float) or not math.isfinite(points) or not 0 <= points <= 60:
                    continue
                ranked.append((points, aid))
            else:
                points = None
            definitive.add(aid)
            rank_inputs.append([aid, identity, points])
        except (ValueError, KeyError, TypeError, OverflowError):
            continue
    ranked.sort(key=lambda row: (-row[0], int(row[1])))
    cutoff = ranked[min(LIMIT, len(ranked)) - 1][0] if ranked else None
    ranked_seeds = [aid for points, aid in ranked if points >= cutoff]
    # Do not silently use a broken/empty input as proof that no private work
    # is valuable. With a valid partial input, defer reversibly and promote
    # on the following daily snapshot as ordinary assessments arrive.
    fallback = (not evidence_available or not candidates or not definitive
                or (len(definitive) != len(candidates)
                    and len(ranked) < min(LIMIT, len(candidates))))
    rank_status = ("unavailable_preserve_full_scope" if fallback else
                   "complete_observed" if len(definitive) == len(candidates) else "provisional")
    seeds = set(ranked_seeds) | (set(winner_seeds) & set(members))
    routes = {route for aid in seeds for route in members.get(aid, {}).get("offer_ids", [])
              if offer_id(route)} | {route for route in winner_routes if offer_id(route)}
    protected = set(prior_protected) & private
    selected = (private if fallback else
                {aid for aid in private if aid in seeds or
                 routes.intersection(members[aid].get("offer_ids", []))} | protected)
    return {
        "contract": CONTRACT, "rank_status": rank_status,
        "ordinary_anchor_count": len(candidates), "definitive_anchor_count": len(definitive),
        "scored_anchor_count": len(ranked), "rank_input_sha256": digest(sorted(rank_inputs)),
        "winner_view_sha256": winner_view_sha256,
        "ranked_seed_appids": ranked_seeds,
        "winner_seed_appids": sorted(set(winner_seeds) & set(members), key=int),
        "protected_offer_ids": sorted(routes),
        "prior_protected_appids": sorted(protected, key=int),
        "selected_private_appids": sorted(selected, key=int),
        "private_eligible_count": len(private),
        "deferred_private_count": len(private - selected),
    }


def selection_from_manifest(manifest):
    """Validate metadata; absent marker means existing historical policy."""
    selection = manifest.get(FIELD)
    if selection is None:
        return None
    if not isinstance(selection, dict) or selection.get("contract") != CONTRACT:
        raise ValueError("invalid private bundle selectivity contract")
    private = set(manifest["bundle_only_analysis_appids"])
    ordinary = set(manifest["ordered_appids"]) - private
    def ids(name):
        values = selection[name]
        if not isinstance(values, list) or not all(appid(v) for v in values) or len(values) != len(set(values)):
            raise ValueError("invalid private bundle selectivity " + name)
        return set(values)
    chosen = ids("selected_private_appids")
    protected = ids("prior_protected_appids")
    ranked = ids("ranked_seed_appids")
    ids("winner_seed_appids")
    counts = [selection[k] for k in ("scored_anchor_count", "definitive_anchor_count", "ordinary_anchor_count")]
    if (not all(type(n) is int and n >= 0 for n in counts)
            or not len(ranked) <= counts[0] <= counts[1] <= counts[2] <= len(ordinary)
            or not ranked <= ordinary or not protected <= chosen <= private
            or selection["private_eligible_count"] != len(private)
            or selection["deferred_private_count"] != len(private - chosen)
            or selection["rank_status"] not in {"complete_observed", "provisional", "unavailable_preserve_full_scope"}
            or (selection["rank_status"] == "unavailable_preserve_full_scope" and chosen != private)
            or (selection["rank_status"] == "complete_observed" and counts[1] != counts[2])
            or not re.fullmatch(r"[0-9a-f]{64}", selection["rank_input_sha256"])
            or not isinstance(selection["protected_offer_ids"], list)
            or not all(offer_id(v) for v in selection["protected_offer_ids"])):
        raise ValueError("inconsistent private bundle selectivity")
    return selection


def deferred_private(manifest, current_private):
    selection = selection_from_manifest(manifest)
    if not selection or selection["rank_status"] == "unavailable_preserve_full_scope":
        return set()
    # Ordinary in either source wins; private additions after today's frozen
    # selection wait for the next daily preparation.
    ordinary = set(manifest["ordered_appids"]) - set(manifest["bundle_only_analysis_appids"])
    return set(current_private) - ordinary - set(selection["selected_private_appids"])


def prepare(manifest, members, root, now):
    """Existing daily writer's read-only adapter, no additional writer or IO
    to Steam. Reuse verified accepted publication history and canonical score."""
    import deep_lite
    import deep_lite_last_accepted
    import priority_ranking
    import purchase_v3_publication as pub
    root = Path(root)
    def read(path):
        return json.loads((root / path).read_text(encoding="utf-8"))
    candidates, verified, winner_seeds, winner_routes, prior = {}, {}, set(), set(), set()
    available, seal = True, None
    try:
        contexts = [json.loads(line) for line in
                    (root / "data/production/pre_ai/progressive_candidate_context.jsonl").read_text(
                        encoding="utf-8").splitlines() if line.strip()]
        candidates = independent_contexts(manifest, contexts)
        verified = deep_lite_last_accepted.accepted_publication_index(appids=set(candidates))
        policy = priority_ranking.load_final_policy()
        def score(card):
            return priority_ranking.build_personal_breakdown(card, policy)["personal_score"]
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        available = False
        def score(card):
            raise ValueError("rank unavailable")
    try:
        visual = read("data/production/visual/current.json")
        cards = pub.verified_diagnostic_cards(visual)
        if cards:
            winner_seeds, winner_routes = verified_winner_guards(cards)
            seal = visual["purchase_v3_status"]["verified_view_sha256"]
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        pass
    # Preserve previously ready work and refreshes by exact AppID and title.
    # This is conservative protection, never authority to reissue a slot.
    titles = {row["appid"]: row["title"] for row in manifest["items"]}
    for name in ("dossier_v3_resume_ready.json", "dossier_v3_manual_work.json"):
        try:
            view = read("data/production/pre_ai/" + name)
            for row in view.get("ordered_items", []):
                if (name == "dossier_v3_resume_ready.json" or row.get("reason") == "refresh_required"):
                    if titles.get(row.get("appid")) == row.get("title"):
                        prior.add(row["appid"])
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            pass
    # Without a sealed winner/alternative guard we cannot prove what private
    # workload a current/last verified recommendation needs. Preserve scope.
    available = available and seal is not None
    return select(manifest, members, candidates, verified, score=score, now=now,
                  winner_seeds=winner_seeds, winner_routes=winner_routes,
                  prior_protected=prior, evidence_available=available, winner_view_sha256=seal)

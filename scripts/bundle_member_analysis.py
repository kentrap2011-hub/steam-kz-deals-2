"""Read-only analysis relevance from existing validated V3 commercial offers.

No network, price inference, standalone offer construction or new work queue.
Unknown or contradictory App metadata stays unknown.
"""
from datetime import datetime, timedelta, timezone
from functools import lru_cache
import json
import re
from pathlib import Path
import subprocess

import purchase_offer_model_v3_shadow as model


def typed_games(metadata, fixed, member_metadata=None):
    facts = {}

    def add(appid, kind, title, description=None):
        if not isinstance(appid, str) or not appid.isdigit() or int(appid) <= 0:
            return
        if not isinstance(kind, str):
            return
        title = title.strip() if isinstance(title, str) else ""
        facts.setdefault(appid, []).append((kind, title, description))

    for key, row in metadata.get("entries", {}).items():
        if (isinstance(row, dict) and key.startswith("App_")
                and row.get("key") == key and row.get("entity_kind") == "app"
                and str(row.get("steam_id")) == key[4:]
                and row.get("metadata_source") == "IStoreBrowseService/GetItems"):
            add(key[4:], row.get("app_type"), row.get("store_name"), row.get("short_description"))
    for key, row in fixed.get("packages", {}).items():
        if (not isinstance(row, dict) or key != "Sub_" + str(row.get("packageid"))
                or row.get("fixed_price_semantics") is not True
                or row.get("included_content_complete_for_all_included_appids") is not True):
            continue
        members = row.get("included_content") or []
        if model.ids([m.get("appid") for m in members]) != model.ids(row.get("all_included_appids")):
            continue
        for member in members:
            if member.get("source") == "IStoreBrowseService/GetItems":
                add(str(member.get("appid")), member.get("app_type"), member.get("title"))

    for aid, row in (member_metadata or {}).items():
        if (isinstance(row, dict) and row.get('appid') == aid
                and row.get('source') == 'IStoreBrowseService/GetItems'):
            add(aid, row.get('app_type'), row.get('title'), row.get('short_description'))

    out = {}
    for appid, rows in facts.items():
        titles = {title for _, title, _ in rows if title and title != "App " + appid}
        if {kind for kind, _, _ in rows} != {"game"} or len(titles) != 1:
            continue
        descriptions = {desc for _, _, desc in rows if isinstance(desc, str) and desc.strip()}
        out[appid] = {"appid": appid, "title": next(iter(titles)),
                      "short_description": next(iter(descriptions)) if len(descriptions) == 1 else None}
    return out


def select_members(offers, games, ownership, paid_policy, now):
    """Consider every eligible verified multi-game route, not only winners."""
    owned = model.ids(ownership.get("owned_appids")) if ownership.get("source") else set()
    packages = model.ids(ownership.get("owned_packageids")) if ownership.get("source") else set()
    for key, offer in offers.items():
        if (key.startswith("Sub_") and key[4:] in packages
                and offer.get("contents_complete") is True and not offer.get("identity_conflict")):
            owned |= model.ids(offer.get("entitlement_ids"))
    selected = {}
    for key, offer in sorted(offers.items()):
        members = model.ids(offer.get("entitlement_ids"))
        known_games = members & set(games)
        price, discount = offer.get("final_kzt"), offer.get("discount_percent")
        end = model.timestamp(offer.get("end_utc"))
        if (not model.canonical_key(key) or not key.startswith(("Sub_", "Bundle_"))
                or offer.get("id") != key or offer.get("contents_complete") is not True
                or offer.get("identity_conflict") or len(known_games) < 2
                or not model.number(price) or not 0 < price <= paid_policy["maximum_current_paid_price_kzt"]
                or not model.number(discount) or not paid_policy["minimum_current_discount_percent"] <= discount <= 100
                or (offer.get("end_utc") and end is None) or (end and end <= now)
                or (key.startswith("Sub_") and key[4:] in packages)
                or (offer.get("pricing_mode") == "must_purchase_together" and members & owned)):
            continue
        candidates = known_games - owned
        if offer.get("conditional_bundle_price"):
            candidates &= model.ids(offer.get("paid_entitlement_ids"))
        for appid in sorted(candidates, key=int):
            entry = selected.setdefault(appid, {**games[appid], "offer_ids": [], "offer_observations": {}})
            entry["offer_ids"].append(key)
            entry["offer_observations"][key] = {
                "observed_at_utc": offer.get("observed_at_utc"),
                "end_utc": offer.get("end_utc"),
            }
    return selected


def current_scope(now=None):
    """Reuse the commercial facts accepted by the existing V3 evidence gate."""
    import purchase_v3_publication as pub
    from purchase_ownership_evidence_v3 import shadow_ownership
    now = now or datetime.now(timezone.utc)
    try:
        doc = model.load(pub.SIDE)
        if not pub.usable(doc, doc.get("source_mailing_updated_at_utc"), now):
            return {}, None
        owner = shadow_ownership(model.load(pub.OWNER))
        observed = model.timestamp(doc["observed_at_utc"])
        offers, _, _ = model.combined_current_offers(doc["public"], doc["personal"], {}, observed, owner)
        metadata = model.load(pub.PRE / "content_metadata.json")
        fixed = model.load(pub.PRE / "fixed_package_options.json")
        policy = model.load(pub.ROOT / "config/mailing_policy.json")["visible_paid_publication"]
        members = select_members(offers, typed_games(metadata, fixed,
            doc['personal'].get('analysis_member_metadata')), owner, policy, now)
        # One validated commercial collection, one common observation boundary.
        # Preserve offer-specific expiry. Record empty valid scope explicitly.
        for member in members.values():
            for route in member["offer_observations"].values():
                route["observed_at_utc"] = observed.isoformat()
        return members, observed.isoformat()
    except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError, SystemExit):
        return {}, None


def current_members(now=None):
    return current_scope(now)[0]


def member_bound_appids(members, bindings, queue_by_family, known_work_ids=()):
    """A typed commercial subject is not its representative game AppID.

    Only recover a verified member shadowed by a differently titled, exact
    typed offer. Exact App bindings (including genuine title mismatches),
    unknown identities and already eligible ordinary work retain precedence.
    """
    bound = set()
    for family, binding in bindings.items():
        appid = str(binding["appid"])
        subject = binding.get("taste_subject_key")
        title = (queue_by_family.get(family) or {}).get("title")
        typed_offer = (
            isinstance(subject, str) and model.canonical_key(subject)
            and ((subject.startswith("Sub_") and family == "package:" + subject)
                 or (subject.startswith("Bundle_") and family == "bundle:" + subject))
        )
        if (appid in members and typed_offer and isinstance(title, str) and title
                and title != members[appid]["title"]
                and binding.get("work_id") not in known_work_ids):
            continue
        bound.add(appid)
    return bound


def analysis_only_queue_rows(members, existing_appids):
    """Exact private per-game semantic identity; no public family is generated."""
    from progressive_pass1 import canonical_sha256
    result = []
    for appid, member in sorted(members.items(), key=lambda pair: int(pair[0])):
        if appid in existing_appids:
            continue
        semantic = {
            "title": member["title"], "short_description": member.get("short_description"),
            "bundle_members": [], "fit_tags": [], "core_fit_count": 0,
            "release_date": None, "release_year": None,
            "semantic_condition": {
                "ai_condition": "taste_subject_include_controls_purchase_family",
                "requires_ai_base_support": False, "base_appids": [appid],
            },
        }
        material = {"contract": "BUNDLE-MEMBER-ANALYSIS-APP-V1", "appid": appid, **semantic}
        result.append({**semantic, "appid": appid, "family_id": "game:" + appid,
                       "taste_subject_key": "App_" + appid,
                       "taste_fingerprint": canonical_sha256(material),
                       "candidate_context_sha256": canonical_sha256(semantic)})
    return result


def live_members(members, now):
    """No expired or stale commercial observation may open new private work.

    The canonical builder already proved the exact offer and owner scope.
    A missing expiry is not evidence of continuity beyond a fresh observation.
    """
    # A collection repeats the very same offer observation for many AppIDs.
    # Cache only the pure predicate, within this call and its exact clock.
    # Every row is still visited; no member or historical proof is skipped.
    maximum_age = timedelta(hours=30)

    @lru_cache(maxsize=8192)
    def eligible(key, observed, expires):
        stamp = model.timestamp(observed)
        end = model.timestamp(expires)
        return (model.canonical_key(key) and stamp and stamp <= now
                and now - stamp <= maximum_age
                and (not expires or (end and end > now)))

    result = {}
    for appid, member in members.items():
        evidence = member.get("offer_observations") or {}
        current = {}
        for key, row in evidence.items():
            observed = row.get("observed_at_utc")
            expires = row.get("end_utc")
            # Do not cache unexpected types, including unhashable malformed
            # input: run the same predicate and preserve its failure mode.
            check = (eligible if type(key) is str
                     and (type(observed) is str or observed is None)
                     and (type(expires) is str or expires is None)
                     else eligible.__wrapped__)
            if check(key, observed, expires):
                current[key] = row
        if current:
            result[appid] = {**member, "offer_ids": sorted(current),
                             "offer_observations": current}
    return result


def continuous_bundle_relevance(appid, accepted_at, current, archive, now):
    return _continuous_bundle_relevance(appid, accepted_at, current, archive, now)


def _continuous_bundle_relevance(appid, accepted_at, current, archive, now, *, _live_member=None):
    """Independent positive bundle relevance, never an App sale observation.

    Require the same exact AppID and at least one positively observed eligible
    route spanning each successive observation. Overlapping eligible offers may
    hand off relevance. A missing day, missing scope or reported expiry across
    a gap breaks the proof; absence is unknown, never a new standalone sale.
    """
    from zoneinfo import ZoneInfo
    if isinstance(accepted_at, str):
        accepted_at = model.timestamp(accepted_at)
    if accepted_at is None or accepted_at > now:
        return None
    # Keep the canonical observation intact for same-stamp equality. Expiry
    # filtering is a current-eligibility check, not a change to history.
    observed_member = current.get(appid) or {}
    current = (live_members(current, now).get(appid) if _live_member is None
               else _live_member(appid, now))
    if not current:
        return None
    zone = ZoneInfo("Europe/Samara")
    def facts(member):
        return [(key, model.timestamp(row.get("observed_at_utc")),
                 model.timestamp(row.get("end_utc")))
                for key, row in sorted((member.get("offer_observations") or {}).items())]
    # Each committed source snapshot, including one with no member, is an
    # observation boundary. Multiple refreshes of one collection coalesce.
    snapshots = {}
    for stamp, members in archive:
        if stamp is None or stamp > now:
            continue
        rows = facts(members.get(appid) or {})
        prior = snapshots.get(stamp)
        if prior is not None and prior != rows:
            snapshots[stamp] = []
        else:
            snapshots[stamp] = rows
    latest = max(stamp for _, stamp, _ in facts(current) if stamp is not None)
    observed_rows = facts(observed_member)
    # current_scope emits one common observation boundary. Do not normalize
    # malformed or mixed-stamp evidence into a seemingly valid observation.
    if any(not model.canonical_key(key) or stamp != latest
           for key, stamp, _ in observed_rows):
        return None
    if latest in snapshots and snapshots[latest] != observed_rows:
        return None
    snapshots[latest] = observed_rows
    ordered = sorted((stamp, rows) for stamp, rows in snapshots.items() if stamp <= latest)
    anchors = [index for index, (stamp, _) in enumerate(ordered) if stamp <= accepted_at]
    if not anchors:
        return None
    start = anchors[-1]
    if accepted_at - ordered[start][0] > timedelta(hours=30):
        return None
    # A known end must cover the handoff. Unknown expiry can prove only a
    # single fresh observation, not an interval to a later collection.
    def covers(rows, at):
        return any(stamp is not None and stamp <= at and end is not None and end > at
                   for _, stamp, end in rows)
    if not covers(ordered[start][1], accepted_at):
        return None
    for (prev, rows), (stamp, following) in zip(ordered[start:], ordered[start+1:]):
        if ((stamp.astimezone(zone).date() - prev.astimezone(zone).date()).days > 1
                or not covers(rows, stamp) or not covers(following, stamp)):
            return None
    if not covers(ordered[-1][1], now):
        return None
    return {"contract": "BUNDLE-MEMBER-RELEVANCE-V1", "appid": appid,
            "original_observed_at_utc": ordered[start][0].isoformat(),
            "current_observed_at_utc": latest.isoformat(),
            "current_offer_ids": current["offer_ids"]}


@lru_cache(maxsize=4)
def committed_relevance_history(root, head, since):
    """Only existing canonical GitHub work writer commits, no new ledger."""
    # Cache only exact immutable commit histories, never a moving ref.
    # Historical callers may supply a first-parent expression; resolve it.
    if not re.fullmatch(r"[a-f0-9]{40}", head):
        head = subprocess.check_output(
            ["git", "-C", root, "rev-parse", head], text=True).strip()
    if not re.fullmatch(r"[a-f0-9]{40}", head):
        raise ValueError("bundle relevance requires immutable history")
    return _committed_relevance_history(root, head, since)


@lru_cache(maxsize=256)
def _committed_relevance_observation(root, rev):
    """Reuse exact immutable source inputs across overlapping history windows."""
    if not re.fullmatch(r"[a-f0-9]{40}", rev):
        raise ValueError("bundle observation requires immutable commit")
    from dossier_v3_canonical import _git_bytes
    path = "data/production/pre_ai/progressive_pass2_work.json"
    doc = json.loads(_git_bytes(Path(root), rev, path))
    stamp = model.timestamp(doc.get("analysis_bundle_observed_at_utc"))
    members = doc.get("analysis_bundle_members")
    if stamp is None or not isinstance(members, dict):
        return None
    return stamp, members


@lru_cache(maxsize=32)
def _committed_relevance_history(root, head, since):
    path = "data/production/pre_ai/progressive_pass2_work.json"
    def git(*args):
        return subprocess.check_output(["git", "-C", root, *args], text=True)
    records = []
    lines = git("log", "--first-parent", "--format=%H%x00%ae%x00%s",
                "--since=" + since, head, "--", path).splitlines()
    for line in lines:
        rev, author, message = line.split("\0", 2)
        if (author, message) not in {
            ("steam-kz-bot@users.noreply.github.com", "Refresh atomic pre-AI payload"),
            ("41898282+github-actions[bot]@users.noreply.github.com",
             "data(deep): refresh eligible work after V3 acceptance"),
        }:
            continue
        try:
            observation = _committed_relevance_observation(root, rev)
            if observation is not None:
                records.append(observation)
        except (ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError):
            continue
    return tuple(records)


def current_relevance_proof(appid, accepted_at, source, now, *, head=None):
    """Reconstruct positive continuity from prior canonical work snapshots."""
    return _current_relevance_proof(appid, accepted_at, source, now, head=head)


def current_relevance_reader(source):
    """One read-only selection over an independent canonical member snapshot.

    Parse every offer observation once. Only pure, clock-independent facts
    are shared; each App still proves current liveness at its actual clock,
    historical observation continuity, and immutable Git provenance.
    Noncanonical inputs retain the original independent full-reader path.
    """
    from copy import deepcopy
    members = source.get("analysis_bundle_members") or {}
    if type(members) is not dict:
        return lambda appid, accepted_at, now: current_relevance_proof(appid, accepted_at, source, now)
    parsed = {}
    try:
        for member_id, member in members.items():
            if type(member_id) is not str or type(member) is not dict:
                raise TypeError("noncanonical member")
            rows = member.get("offer_observations") or {}
            if type(rows) is not dict:
                raise TypeError("noncanonical observations")
            facts = []
            for key, row in rows.items():
                if type(key) is not str or type(row) is not dict:
                    raise TypeError("noncanonical observation")
                observed, expires = row.get("observed_at_utc"), row.get("end_utc")
                if ((observed is not None and type(observed) is not str)
                        or (expires is not None and type(expires) is not str)):
                    raise TypeError("noncanonical timestamp")
                stamp, end = model.timestamp(observed), model.timestamp(expires)
                facts.append((key, model.canonical_key(key), stamp, end, expires))
            parsed[member_id] = tuple(facts)
        # The selection never modifies source, and the independent copy
        # prevents mutable aliases from changing an already parsed snapshot.
        snapshot = deepcopy(members)
    except (ValueError, KeyError, TypeError, OSError):
        return lambda appid, accepted_at, now: current_relevance_proof(appid, accepted_at, source, now)

    maximum_age = timedelta(hours=30)
    def live_member(appid, now):
        if not isinstance(now, datetime) or now.tzinfo is not timezone.utc:
            return live_members(snapshot, now).get(appid)
        member = snapshot.get(appid)
        if member is None:
            return None
        current = {}
        for key, valid, stamp, end, expires in parsed.get(appid, ()):
            if (valid and stamp and stamp <= now and now - stamp <= maximum_age
                    and (not expires or (end and end > now))):
                current[key] = member["offer_observations"][key]
        if not current:
            return None
        return {**member, "offer_ids": sorted(current), "offer_observations": current}

    def read(appid, accepted_at, now):
        return _current_relevance_proof(appid, accepted_at,
            {"analysis_bundle_members": snapshot}, now, _live_member=live_member)
    return read


def _current_relevance_proof(appid, accepted_at, source, now, *, head=None, _live_member=None):
    if appid not in (source.get("analysis_bundle_members") or {}):
        return None
    try:
        accepted = model.timestamp(accepted_at)
        if accepted is None or now - accepted > timedelta(days=180):
            return None
        # The final continuity gate requires a positively observed current
        # offer with a known future end. An archive cannot rescue an expired,
        # stale or unknown-end-only current member. Reject before Git I/O.
        member = source["analysis_bundle_members"][appid]
        current = live_members({appid: member}, now).get(appid)
        if not current or not any(model.timestamp(row.get("end_utc"))
                                  for row in current["offer_observations"].values()):
            return None
        root = str(Path(__file__).resolve().parents[1])
        head = head or subprocess.check_output(["git", "-C", root, "rev-parse", "HEAD"], text=True).strip()
        history = committed_relevance_history(root, head, (accepted - timedelta(days=2)).date().isoformat())
        if _live_member is None:
            return continuous_bundle_relevance(appid, accepted, source["analysis_bundle_members"], history, now)
        return _continuous_bundle_relevance(appid, accepted, source["analysis_bundle_members"], history, now,
                                            _live_member=_live_member)
    except (ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError):
        return None

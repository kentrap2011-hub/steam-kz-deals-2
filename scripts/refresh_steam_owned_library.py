#!/usr/bin/env python3
"""Owner-approved additive game ownership; existing commercial transaction only.

Never remove prior AppIDs or PackageIDs. The legacy observed_date still
describes the manual Store export, not the age of all current entitlements.
The companion provenance binds the exact effective list and last successful
game API observation. No API claim is a complete license/DLC ledger.
"""
import hashlib
import json
import os
import re
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import purchase_ownership_evidence_v3 as evidence

ROOT = Path(__file__).resolve().parents[1]
OWNER = ROOT / "config/steam_owned_library.json"
PROVENANCE = ROOT / "data/production/pre_ai/steam_owned_api_refresh.json"
PROFILE = "KentRAP"  # exact owner-confirmed profile tested in diagnostic #988
METHOD = "IPlayerService/GetOwnedGames/v1"
LIMIT = 4_000_000


class Unavailable(Exception):
    """Only fixed, non-secret status codes may be emitted."""


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def iso_utc(value):
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is None:
        raise ValueError("timezone required")
    return dt.astimezone(timezone.utc)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def encode(doc):
    return (json.dumps(doc, ensure_ascii=False, indent=2) + "\n").encode()


def request_response(key, path, params, phase, opener):
    url = "https://api.steampowered.com/" + path + "?" + urllib.parse.urlencode({"key": key, **params})
    try:
        with opener.open(url, timeout=8) as reply:
            raw = reply.read(LIMIT + 1)
        if len(raw) > LIMIT:
            raise Unavailable(phase + "_oversize")
        doc = json.loads(raw)
        if not isinstance(doc, dict) or not isinstance(doc.get("response"), dict):
            raise Unavailable(phase + "_invalid_response")
        return doc["response"]
    except urllib.error.HTTPError as error:
        raise Unavailable(phase + "_http_" + str(error.code)) from None
    except (OSError, ValueError, UnicodeError):
        raise Unavailable(phase + "_unavailable") from None


def fetch_games(key, *, request=None):
    if request is None:
        opener = urllib.request.build_opener(NoRedirect())
        def request(path, params, phase):
            return request_response(key, path, params, phase, opener)
    identity = request("ISteamUser/ResolveVanityURL/v1/", {"vanityurl": PROFILE}, "identity")
    sid = identity.get("steamid")
    if (identity.get("success") != 1 or not isinstance(sid, str)
            or not re.fullmatch(r"[0-9]{17}", sid)):
        raise Unavailable("identity_unresolved")
    account = digest(sid.encode("ascii"))
    response = request(METHOD + "/", {
        "input_json": json.dumps({"steamid": sid, "include_appinfo": False,
                                 "include_played_free_games": False})
    }, "library")
    rows, count = response.get("games"), response.get("game_count")
    if not isinstance(rows, list) or type(count) is not int or count <= 0 or count != len(rows):
        raise Unavailable("library_empty_or_count_mismatch")
    if any(not isinstance(row, dict) or type(row.get("appid")) is not int or row["appid"] <= 0
           for row in rows):
        raise Unavailable("library_invalid_appid")
    ids = {row["appid"] for row in rows}
    if len(ids) != count:
        raise Unavailable("library_duplicate_appid")
    return account, ids


def validate_previous(previous, raw, owner):
    if previous is None:
        return set()
    fields = {"schema_version", "source", "account_sha256", "source_mailing_updated_at_utc",
              "last_success_at_utc", "manual_export_observed_date", "effective_snapshot_sha256",
              "api_added_appids", "last_response_count", "coverage_complete", "policy"}
    if (not isinstance(previous, dict) or set(previous) != fields
            or previous["schema_version"] != 1 or previous["source"] != METHOD
            or previous["policy"] != "append_only_positive_game_evidence"
            or previous["coverage_complete"] is not False
            or not isinstance(previous["account_sha256"], str)
            or not re.fullmatch(r"[0-9a-f]{64}", previous["account_sha256"])
            or previous["effective_snapshot_sha256"] != digest(raw)
            or previous["manual_export_observed_date"] != owner["observed_date"]
            or type(previous["last_response_count"]) is not int or previous["last_response_count"] <= 0
            or not isinstance(previous["api_added_appids"], list)):
        raise ValueError("invalid or manually changed previous API binding")
    added = previous["api_added_appids"]
    if (any(type(x) is not int or x <= 0 for x in added)
            or added != sorted(set(added)) or not set(added) <= set(owner["rgOwnedApps"])
            or iso_utc(previous["source_mailing_updated_at_utc"]) > iso_utc(previous["last_success_at_utc"])):
        raise ValueError("invalid prior API positive evidence")
    return set(added)


def merge_observation(raw, previous, account, ids, source, observed):
    owner = json.loads(raw)
    known = evidence.repository_snapshot(owner)
    added_before = validate_previous(previous, raw, owner)
    if (not isinstance(account, str) or not re.fullmatch(r"[0-9a-f]{64}", account)
            or not ids or any(type(x) is not int or x <= 0 for x in ids)):
        raise ValueError("invalid API evidence")
    if previous and account != previous["account_sha256"]:
        raise Unavailable("account_changed")
    if not ids & known["apps"]:
        raise Unavailable("no_known_owner_overlap")
    if (iso_utc(source) > observed or (previous and (
            iso_utc(source) <= iso_utc(previous["source_mailing_updated_at_utc"])
            or observed < iso_utc(previous["last_success_at_utc"])))):
        raise Unavailable("source_not_new")
    new = ids - known["apps"]
    # Preserve exact manual-export date and the package array. If the set
    # didn't grow, retain original bytes so the commercial binding is stable.
    updated = raw if not new else encode({**owner, "rgOwnedApps": sorted(known["apps"] | ids)})
    provenance = {
        "schema_version": 1, "source": METHOD, "account_sha256": account,
        "source_mailing_updated_at_utc": source, "last_success_at_utc": observed.isoformat(),
        "manual_export_observed_date": owner["observed_date"],
        "effective_snapshot_sha256": digest(updated),
        "api_added_appids": sorted(added_before | new),
        "last_response_count": len(ids), "coverage_complete": False,
        "policy": "append_only_positive_game_evidence",
    }
    evidence.repository_snapshot(json.loads(updated))
    validate_previous(provenance, updated, json.loads(updated))
    return updated, provenance, len(new)


def replace_bytes(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        name = tmp.name
        tmp.write(raw)
    try:
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def refresh(source, key, *, owner_path=OWNER, provenance_path=PROVENANCE,
            fetch=fetch_games, clock=lambda: datetime.now(timezone.utc)):
    if not key:
        return "secret_missing_preserved"
    try:
        raw = owner_path.read_bytes()
        owner = json.loads(raw)
        evidence.repository_snapshot(owner)
        previous = json.loads(provenance_path.read_bytes()) if provenance_path.exists() else None
        validate_previous(previous, raw, owner)
        if previous and iso_utc(source) <= iso_utc(previous["source_mailing_updated_at_utc"]):
            return "source_already_observed_preserved"
        if iso_utc(source) > clock():
            return "future_source_preserved"
        account, ids = fetch(key)
        updated, provenance, new_count = merge_observation(raw, previous, account, ids, source, clock())
    except Unavailable as exc:
        # Unavailable is raised only with internally defined status tokens.
        return str(exc) + "_preserved"
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return "invalid_input_or_api_preserved"
    # Local checkout only; both files are persisted together by the existing
    # early commercial commit. Any write failure aborts that transaction.
    if owner_path.read_bytes() != raw:
        raise RuntimeError("owner snapshot changed during refresh")
    if updated != raw:
        replace_bytes(owner_path, updated)
    replace_bytes(provenance_path, encode(provenance))
    print("STEAM_OWNED_API_COUNT=" + str(len(ids)) + " NEW_APPIDS_COUNT=" + str(new_count))
    return "updated" if new_count else "observed_no_additions"


def main():
    # Keep immutable same-source commercial observations intact. No separate
    # polling, retries, or collection when current-source materials exist.
    import collect_commercial_snapshot_v3 as commercial
    import purchase_v3_publication as pub
    from discovery_freshness import require_fresh_discovery
    try:
        scope = pub.collection_scope()
        source = scope["source"]
        if any(commercial.same_source(p, source) for p in (pub.SIDE, *commercial.projection_paths().values())):
            # No owner HTTP on reused/partial same-source materials. The next
            # commercial step verifies exact bound scope, age and integrity.
            print("STEAM_OWNED_API_REFRESH=same_commercial_source_preserved")
            return
        require_fresh_discovery(pub.model.load(commercial.store.MANIFEST),
                                pub.model.load(commercial.store.SHORTLIST_INDEX),
                                pub.model.load(commercial.store.MAILING_INDEX),
                                datetime.now(timezone.utc))
    except (OSError, ValueError, TypeError, KeyError, AttributeError, SystemExit):
        print("STEAM_OWNED_API_REFRESH=invalid_commercial_source_preserved")
        return
    if pub.mode() == "disabled":
        print("STEAM_OWNED_API_REFRESH=v3_disabled_preserved")
        return
    status = refresh(source, os.environ.get("STEAM_API_KEY", "").strip())
    print("STEAM_OWNED_API_REFRESH=" + status)


if __name__ == "__main__":
    main()

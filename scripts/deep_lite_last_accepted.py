"""Read-only, provisional Deep Lite publication authority.

This does not create current work, consume attempts, seed calibration, or write
state. Only the canonical state and its committed ingest receipts can establish
historical authority. The caller must supply the exact current product identity.
"""
from __future__ import annotations

from collections import defaultdict
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re
import subprocess

import deep_lite

ROOT = deep_lite.ROOT
STATE_PATH = "data/cache/deep_lite_state.json"
REPORT_PATH = "data/cache/deep_lite_ingest_report.json"
HASH = re.compile(r"[0-9a-f]{64}")
SOURCE = re.compile(r"data/ai_inbox/deep_lite/results/(?:batch_)?[0-9a-f]{64}\.json")
DEFINITIVE = {"fit", "not_fit"}


def _git(*args):
    return subprocess.check_output(
        ["git", "-C", str(ROOT), *args], stderr=subprocess.DEVNULL
    )


def _committed_json(commit, path):
    return json.loads(_git("show", f"{commit}:{path}"))


def _valid_shape(key, entry):
    try:
        if not isinstance(entry, dict) or entry["fit_status"] not in DEFINITIVE:
            return False
        if key != entry["item_id"] or key != deep_lite.item_id(entry):
            return False
        if not all(isinstance(entry.get(k), str) and HASH.fullmatch(entry[k])
                   for k in ("item_id", "work_id", "profile_pin_sha256",
                             "profile_semantic_sha256", "dossier_content_sha256",
                             "authorization_id", "result_sha256")):
            return False
        if not isinstance(entry["appid"], str) or not entry["appid"].isdigit():
            return False
        if not isinstance(entry["title"], str) or not entry["title"].strip():
            return False
        if not SOURCE.fullmatch(entry["source_path"]):
            return False
        deep_lite.utc(entry["accepted_at_utc"])
        for section in deep_lite.SECTIONS:
            values = entry[section]
            if (not isinstance(values, list) or len(values) > 8 or
                    any(not isinstance(v, str) or not v.strip() or len(v) > 600
                        for v in values)):
                return False
        reason = entry["placement_reason"]
        if not isinstance(reason, str) or not reason.strip() or len(reason) > 1200:
            return False
        points = entry["fit_points"]
        span = entry["anchor_span"]
        if entry["fit_status"] == "fit":
            if (type(points) not in (int, float) or not 0 <= points <= 56
                    or not entry["positives"] or not isinstance(span, list)
                    or len(span) != 2 or span == [None, None]
                    or any(v is not None and not isinstance(v, str) for v in span)):
                return False
        elif points is not None or span is not None:
            return False
        higher, lower = span if span is not None else (None, None)
        original = {
            "contract": deep_lite.CONTRACT, "schema_version": 1,
            **{name: entry[name] for name in deep_lite.IDENTITY_FIELDS},
            **{name: entry[name] for name in (*deep_lite.SECTIONS, "placement_reason", "fit_status")},
            "relative_placement": {"higher_anchor_id": higher, "lower_anchor_id": lower},
        }
        return deep_lite.sha256(original) == entry["result_sha256"]
    except (ValueError, KeyError, TypeError, OverflowError):
        return False


def latest_definitive(current_state):
    """Select the latest definitive entry, not the best score.

    Do not silently fall back to an older assessment if the latest definitive
    row fails integrity/identity checks. Same-time conflicting rows are ambiguous.
    An insufficient assessment does not supersede a definitive one.
    """
    if (current_state.get("contract") != deep_lite.STATE_CONTRACT
            or current_state.get("schema_version") != 1
            or not isinstance(current_state.get("entries"), dict)):
        return {}
    grouped = defaultdict(list)
    blocked = set()
    for key, entry in current_state["entries"].items():
        if not isinstance(entry, dict) or not isinstance(entry.get("appid"), str):
            continue
        appid = entry["appid"]
        if entry.get("fit_status") == "insufficient":
            continue
        try:
            if entry.get("fit_status") not in DEFINITIVE:
                raise ValueError("unrecognized historical result")
            grouped[appid].append((deep_lite.utc(entry["accepted_at_utc"]), key, entry))
        except (ValueError, KeyError, TypeError):
            blocked.add(appid)
    out = {}
    for appid, entries in grouped.items():
        if appid in blocked:
            continue
        entries.sort(key=lambda row: row[0], reverse=True)
        if len(entries) > 1 and entries[0][0] == entries[1][0]:
            continue
        _, key, entry = entries[0]
        if _valid_shape(key, entry):
            out[appid] = entry
    return out


@lru_cache(maxsize=2)
def _accepted_receipts(head, state_digest):
    """Bind immutable state entries to the GitHub canonical writer transaction.

    The inbox is routinely deleted or quarantined after ingest. The committed
    state plus the matching accepted report is the durable acceptance authority,
    never the presence of a candidate file. Require unchanged state bytes.
    """
    current = _committed_json(head, STATE_PATH)
    if deep_lite.sha256(current) != state_digest:
        return {}
    wanted = current.get("entries") or {}
    verified = {}
    commits = _git("log", "--first-parent", "--format=%H", head, "--", STATE_PATH)
    for commit in commits.decode().splitlines():
        message = None
        try:
            message = _git("show", "-s", "--format=%s", commit).decode().strip()
            if _git("show", "-s", "--format=%ae", commit).decode().strip() != "steam-kz-bot@users.noreply.github.com":
                continue
            if message != "data(deep-lite): ingest independent exact-bound one-pass results":
                continue
            doc = _committed_json(commit, STATE_PATH)
            report = _committed_json(commit, REPORT_PATH)
            prior = _committed_json(commit + "^", STATE_PATH)
        except (ValueError, subprocess.CalledProcessError):
            # The first canonical state may not yet exist in the parent.
            try:
                if message != "data(deep-lite): ingest independent exact-bound one-pass results":
                    continue
                doc = _committed_json(commit, STATE_PATH)
                report = _committed_json(commit, REPORT_PATH)
                prior = {"entries": {}}
                _git("rev-parse", commit + "^")
                if STATE_PATH in _git("ls-tree", "-r", "--name-only", commit + "^", "--", STATE_PATH).decode().splitlines():
                    continue
            except (ValueError, subprocess.CalledProcessError, UnboundLocalError):
                continue
        for row in report.get("accepted") or []:
            if not isinstance(row, dict):
                continue
            key = row.get("item_id")
            entry = (doc.get("entries") or {}).get(key)
            if (key in verified or key in (prior.get("entries") or {})
                    or not isinstance(entry, dict) or wanted.get(key) != entry
                    or row.get("appid") != entry.get("appid")
                    or row.get("fit_points") != entry.get("fit_points")):
                continue
            verified[key] = commit
        if len(verified) == len(wanted):
            break
    return verified


@lru_cache(maxsize=1024)
def _original_dossier_valid(head, path, digest, appid, title, accepted_at):
    """Validate original evidence at its acceptance time, not today's TTL.

    An expired but unchanged, accepted Dossier may age normally. Missing or
    mutated immutable evidence is not aging and must fail closed. For legacy
    mutable paths this deliberately does not guess whether replacement is valid.
    """
    try:
        relative = Path(path)
        root = ROOT.resolve()
        local = (root / relative).resolve()
        if relative.is_absolute() or root not in local.parents or not local.is_file():
            return False
        raw = local.read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest or _git("show", f"{head}:{path}") != raw:
            return False
        doc = json.loads(raw)
        if str(doc.get("appid")) != appid or doc.get("title") != title:
            return False
        record = {"path": path, "content_sha256": digest, "doc": doc}
        when = deep_lite.utc(accepted_at)
        if doc.get("schema") == "DOSSIER-V3-CANONICAL-V1":
            from dossier_v3_canonical import inspect_accepted
            inspect_accepted(record, repo_root=root, now=when,
                             expected_appid=appid, expected_title=title, stage="deep")
        else:
            from taste_steam_review_dossier_strict import inspect_accepted_legacy
            inspect_accepted_legacy(record, repo_root=root, now=when,
                                    expected_appid=appid, expected_title=title)
        return True
    except (ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError):
        return False


def accepted_publication_index(current_state=None, *, appids=None):
    """Return verified history indexed by AppID; no effect on current authority."""
    state = current_state if current_state is not None else deep_lite.state()
    selected = latest_definitive(state)
    if appids is not None:
        allowed = set(appids)
        selected = {appid: entry for appid, entry in selected.items() if appid in allowed}
    if not selected:
        return {}
    try:
        head = _git("rev-parse", "HEAD").decode().strip()
        receipts = _accepted_receipts(head, deep_lite.sha256(state))
    except (ValueError, OSError, subprocess.CalledProcessError):
        return {}
    result = {}
    for appid, entry in selected.items():
        receipt = receipts.get(entry["item_id"])
        if receipt and _original_dossier_valid(
            head, entry["dossier_path"], entry["dossier_content_sha256"],
            appid, entry["title"], entry["accepted_at_utc"]
        ):
            result[appid] = {**entry, "acceptance_commit": receipt}
    return result


def publication_entry(index, *, appid, title, current_entry=None):
    """Exact product identity; current definitive verdict always supersedes."""
    if current_entry and current_entry.get("fit_status") in DEFINITIVE:
        return None
    if not isinstance(appid, str) or not isinstance(title, str) or not title:
        return None
    entry = index.get(appid)
    if not entry or entry.get("appid") != appid or entry.get("title") != title:
        return None
    return entry

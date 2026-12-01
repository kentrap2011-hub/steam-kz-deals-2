#!/usr/bin/env python3
"""Inactive by default: GitHub-owned Dossier V3 one-table intake and Deep gate.

The worker publishes only one create-only JSON table under the issued exact
AppID/snapshot path. GitHub validates and persists. No OLD/Lean cache overwrite.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

from dossier_v3_isolated import validate_table, sha256 as table_sha256

ROOT = Path(__file__).resolve().parents[1]
POLICY = ROOT / "config/dossier_v3_canonical_contract.json"
SCHEMA_PATH = ROOT / "config/dossier_v3_table.schema.json"
MANIFEST = Path("data/production/pre_ai/taste_steam_review_dossier_work.json")
INBOX = Path("data/ai_inbox/dossier_v3")
STORE = Path("data/cache/dossier_v3")
RECEIPTS = Path("data/control/dossier_v3/accepted")
DOC_SCHEMA = "DOSSIER-V3-CANONICAL-V1"
RECEIPT_SCHEMA = "DOSSIER-V3-GITHUB-ACCEPTED-V1"
COMPAT_SCHEMA = "DOSSIER-V3-CANONICAL-DEEP-V1"
SNAPSHOT = re.compile(r"[a-f0-9]{64}\Z")
APPID = re.compile(r"[1-9][0-9]*\Z")
CANDIDATE = re.compile(r"App_([1-9][0-9]*)--([a-f0-9]{64})\.json\Z")
UNKNOWN_EXACT = {"", "не применимо", "не установлено", "неизвестно", "нет данных", "n/a", "unknown"}
CATEGORIES = {
    "game_concept": "neutral",
    "gameplay_mechanics_and_feel": "neutral",
    "positives": "positive",
    "negatives": "negative",
    "progression_and_upgrades": "neutral",
    "difficulty_and_accessibility": "neutral",
    "game_modes_and_coop": "neutral",
    "structure_and_pacing": "neutral",
    "length_variety_replay": "neutral",
    "technical_and_localization": "neutral",
    "additional_nuances_and_unknowns": "neutral",
    "edition_scope": "neutral",
}
OFFLINE_MARKER = ".dossier_v3_canonical_disposable_git_fixture"
OFFLINE_MARKER_TEXT = "DOSSIER_V3_CANONICAL_TEST_FIXTURE_ONLY\n"


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _bytes_sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _git(root, *args):
    run = subprocess.run(["git", "-C", str(root), *args],
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    if run.returncode:
        raise ValueError("V3 Git authority failed: " + " ".join(args[:2]))
    return run.stdout


def _is_ancestor(root, older, newer):
    if not re.fullmatch(r"[a-f0-9]{40}", str(older)) or not re.fullmatch(r"[a-f0-9]{40}", str(newer)):
        return False
    return subprocess.run(
        ["git", "-C", str(root), "merge-base", "--is-ancestor", older, newer],
        capture_output=True, check=False,
    ).returncode == 0


def _git_bytes(root, commit, path):
    return _git(root, "show", commit + ":" + str(path))


def _secure_file(root, relative):
    path = root / relative
    if path.is_symlink() or not path.is_file() or not path.resolve().is_relative_to(root):
        raise ValueError("V3 source or canonical file missing/unsafe")
    return path


def _policy():
    doc = _read(POLICY)
    if (doc.get("contract") != "DOSSIER-V3-CANONICAL-TRANSPORT-DEEP-V1"
            or doc.get("owner") != "github_control_plane"
            or doc.get("version") != 1
            or doc.get("status") not in {"implemented_inactive", "authorized"}
            or any(type((doc.get("flags") or {}).get(name)) is not bool
                   for name in ("writer_enabled", "reader_enabled", "deep_enabled"))
            or doc.get("transport", {}).get("candidate_dir") != INBOX.as_posix()
            or doc.get("accepted", {}).get("store") != STORE.as_posix()
            or doc.get("accepted", {}).get("receipt_dir") != RECEIPTS.as_posix()
            or doc.get("source_authority", {}).get("manifest") != MANIFEST.as_posix()
            or doc.get("workflow", {}).get("shared_writer_concurrency")
               != "taste-steam-review-dossier-canonical-writer"
            or (doc.get("status") == "authorized" and (
                doc.get("transport", {}).get("scheduled_worker_prompt")
                  != "config/dossier_v3_scheduled_worker_prompt.md"
                or doc.get("transport", {}).get("scheduled_worker_id")
                  != "chatgpt_scheduled_task:6ab3fff7016881919ac6475022e31b5e"
                or doc.get("activation", {}).get("scheduled_worker_enabled") is not True
                or doc.get("activation", {}).get("production_enabled") is not True
                or any(doc.get("flags", {}).get(name) is not True
                       for name in ("writer_enabled", "reader_enabled", "deep_enabled"))
            ))):
        raise ValueError("unrecognized V3 GitHub authority policy")
    return doc


def enabled(stage):
    if stage not in ("writer", "reader", "deep"):
        raise ValueError("invalid V3 stage")
    p = _policy()
    # Flags alone are not authorization: the owner must also explicitly
    # promote the versioned contract and live activation state.
    return (p["status"] == "authorized"
            and p.get("activation", {}).get("production_enabled") is True
            and p.get("activation", {}).get("scheduled_worker_enabled") is True
            and all(p["flags"][name] is True for name in
                    ("writer_enabled", "reader_enabled", "deep_enabled")))


def require(stage, *, repo_root=ROOT, offline_fixture=False):
    policy = _policy()
    if offline_fixture:
        root = Path(repo_root).resolve()
        if root == ROOT or ROOT in root.parents or root in ROOT.parents:
            raise ValueError("V3 fixture must be a different disposable Git checkout")
        marker = root / OFFLINE_MARKER
        if not marker.is_file() or marker.read_text(encoding="utf-8") != OFFLINE_MARKER_TEXT:
            raise ValueError("V3 offline fixture marker absent")
        if _git(root, "rev-parse", "--show-toplevel").decode().strip() != str(root):
            raise ValueError("V3 fixture must itself be a Git repository")
        if any(policy["flags"].values()):
            raise ValueError("V3 fixture cannot bypass enabled canonical policy")
        return policy
    if not enabled(stage):
        raise ValueError("V3 " + stage + " is not authorized by owner")
    return policy


def _current_manifest(root, *, source_commit=None):
    if source_commit is None:
        raw = _secure_file(root, MANIFEST).read_bytes()
    else:
        raw = _git_bytes(root, source_commit, MANIFEST)
    doc = json.loads(raw.decode("utf-8"))
    if (doc.get("schema") != "TASTE-STEAM-REVIEW-DOSSIER-WORK-V2"
            or doc.get("schema_version") != 2
            or not SNAPSHOT.fullmatch(str(doc.get("snapshot_id") or ""))
            or not isinstance(doc.get("items"), list)
            or not isinstance(doc.get("prepared_required_items"), list)
            or type(doc.get("ttl_days")) is not int
            or not 1 <= doc["ttl_days"] <= 365):
        raise ValueError("V3 requires current GitHub-issued exact Dossier manifest")
    return doc, _bytes_sha(raw)


def _assignment(manifest, appid, title):
    expected = [item for item in manifest["items"] if isinstance(item, dict)
                and item.get("appid") == appid]
    pending = [item for item in manifest["prepared_required_items"]
               if isinstance(item, dict) and item.get("appid") == appid]
    if (len(expected) != 1 or len(pending) != 1
            or expected[0].get("title") != title
            or pending[0].get("title") != title):
        raise ValueError("V3 AppID/title not GitHub-issued required Dossier work")
    return expected[0]


def _expand(table):
    """No truncation; split human bullet lines into stable addressable references."""
    observations = []
    for field, sentiment in CATEGORIES.items():
        full = table[field]
        if not full.strip() or full.strip().casefold() in UNKNOWN_EXACT:
            continue
        chunks = [line.strip() for line in full.splitlines() if line.strip()]
        for chunk in chunks:
            if chunk.casefold() in UNKNOWN_EXACT:
                continue
            observations.append({
                "category": field,
                "statement": chunk,
                "sentiment": sentiment,
                "evidence_status": "researcher_supplied_not_independently_verified",
            })
    conflicts = []
    c = table["conflicting_views"]
    if c.strip() and c.strip().casefold() not in UNKNOWN_EXACT:
        for chunk in (line.strip() for line in c.splitlines()):
            if chunk and chunk.casefold() not in UNKNOWN_EXACT:
                conflicts.append({"statement": chunk, "category": "conflicting_views",
                                  "evidence_status": "researcher_supplied_not_independently_verified"})
    return observations, conflicts


def _exclusive_write(path, data):
    if path.exists() or path.is_symlink():
        raise FileExistsError("V3 immutable canonical slot already exists")
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(prefix=".v3-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True).encode("utf-8") + b"\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.link(temp, path)  # Atomic no-overwrite publication.
    finally:
        Path(temp).unlink(missing_ok=True)


def ingest_one(repo_root, candidate_relative, *, offline_fixture=False, now=None):
    """GitHub-only writer step; returns accepted paths, never marks Deep ready yet."""
    root = Path(repo_root).resolve()
    require("writer", repo_root=root, offline_fixture=offline_fixture)
    candidate_relative = Path(candidate_relative)
    if candidate_relative.parent != INBOX:
        raise ValueError("V3 candidate must use the exact inbox location")
    match = CANDIDATE.fullmatch(candidate_relative.name)
    if not match:
        raise ValueError("V3 candidate filename cannot bind identity/snapshot")
    appid, snapshot = match.groups()
    if not APPID.fullmatch(appid):
        raise ValueError("bad AppID")
    # Each GitHub snapshot has one immutable acceptance; later snapshots refresh
    # without changing a previous Deep run's exact historical evidence.
    accepted_relative = STORE / candidate_relative.name
    receipt_relative = RECEIPTS / candidate_relative.name
    if any((root / p).exists() or (root / p).is_symlink()
           for p in (accepted_relative, receipt_relative)):
        raise FileExistsError("V3 already accepted or ambiguous existing state")

    # GitHub's immutable PRE-publication HEAD is the source authority. Candidate
    # and manifest must be distinct commits; a worker cannot issue its own scope
    # by writing the manifest and candidate in the same commit.
    source_commit = _git(root, "rev-parse", "HEAD").decode().strip()
    manifest, manifest_sha = _current_manifest(root)
    if manifest["snapshot_id"] != snapshot:
        raise ValueError("stale/wrong snapshot submission")
    history = _git(root, "log", source_commit, "-1", "--format=%H", "--", str(MANIFEST)).decode().strip()
    candidate_commit = _git(root, "log", source_commit, "--diff-filter=A", "-1",
                            "--format=%H", "--", str(candidate_relative)).decode().strip()
    if not history or not candidate_commit or history == candidate_commit:
        raise ValueError("V3 candidate cannot issue own manifest authority")
    if not _is_ancestor(root, history, candidate_commit):
        raise ValueError("V3 owner manifest must precede candidate publication")
    # Reject staged/uncommitted/mismatched values and non-create-only rebinding.
    incoming_bytes = _secure_file(root, candidate_relative).read_bytes()
    if incoming_bytes != _git_bytes(root, source_commit, candidate_relative):
        raise ValueError("V3 incoming file is not committed at source HEAD")
    if _secure_file(root, MANIFEST).read_bytes() != _git_bytes(root, source_commit, MANIFEST):
        raise ValueError("V3 source manifest differs from Git HEAD")
    candidate_at_origin = _git_bytes(root, candidate_commit, candidate_relative)
    if candidate_at_origin != incoming_bytes:
        raise ValueError("V3 candidate edited after initial publication")
    try:
        table = json.loads(incoming_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("V3 candidate invalid JSON") from exc
    validate_table(table)
    if table["steam_appid"] != appid:
        raise ValueError("V3 filename AppID differs from table")
    _assignment(manifest, appid, table["title"])
    if table["original_work_year"] is None or table["target_edition_year"] is None:
        raise ValueError("V3 original and edition years must be resolved for Deep")
    now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    expires = now + timedelta(days=manifest["ttl_days"])
    observations, conflicts = _expand(table)
    canonical = {
        "schema": DOC_SCHEMA, "appid": appid, "title": table["title"],
        "generated_at_utc": now.isoformat(),
        "expires_at_utc": expires.isoformat(),
        "game_identity": {
            "resolution_status": "resolved", "work_title": table["title"],
            "release_year": table["original_work_year"],
            "target_edition_year": table["target_edition_year"],
        },
        "source_table": table,
        "observations": observations, "conflicts": conflicts,
    }
    receipt = {
        "schema": RECEIPT_SCHEMA, "status": "github_canonical_writer_published",
        "appid": appid, "title": table["title"],
        "snapshot_id": snapshot, "manifest_sha256": manifest_sha,
        "source_commit": source_commit, "candidate_origin_commit": candidate_commit,
        "candidate_path": candidate_relative.as_posix(),
        "candidate_sha256": _bytes_sha(incoming_bytes),
        "table_sha256": table_sha256(table), "canonical_sha256": table_sha256(canonical),
        "generated_at_utc": canonical["generated_at_utc"],
        "expires_at_utc": canonical["expires_at_utc"],
        "ttl_days": manifest["ttl_days"],
        "receipt_note": "GitHub-created canonical transport, not independent review verification",
    }
    added = False
    try:
        _exclusive_write(root / accepted_relative, canonical)
        added = True
        _exclusive_write(root / receipt_relative, receipt)
    except Exception:
        if added:
            (root / accepted_relative).unlink(missing_ok=True)
        raise
    return {"appid": appid, "store": accepted_relative.as_posix(),
            "receipt": receipt_relative.as_posix(),
            "canonical_deep_ready": False, "source_commit": source_commit}


def ingest_pending(repo_root=ROOT, *, offline_fixture=False):
    """Independent per-candidate results; never modify current OLD cache/queue."""
    root = Path(repo_root).resolve()
    require("writer", repo_root=root, offline_fixture=offline_fixture)
    candidates = sorted((root / INBOX).glob("*.json")) if (root / INBOX).is_dir() else []
    result = {"accepted": [], "already_accepted": [], "rejected": []}
    for path in candidates:
        rel = path.relative_to(root)
        match = CANDIDATE.fullmatch(path.name)
        if match and (root / RECEIPTS / path.name).exists():
            result["already_accepted"].append(str(rel))
            continue
        try:
            result["accepted"].append(ingest_one(root, rel, offline_fixture=offline_fixture))
        except (ValueError, KeyError, TypeError, OSError) as exc:
            result["rejected"].append({"path": str(rel), "reason": str(exc)[:240]})
    return result


def _valid_time(value):
    try:
        result = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if result.tzinfo is None:
            return None
        return result.astimezone(timezone.utc)
    except (ValueError, TypeError, AttributeError):
        return None


def inspect_accepted(record, *, repo_root=ROOT, now=None, expected_appid=None,
                     expected_title=None, stage="deep", offline_fixture=False):
    """Check committed owner manifest/candidate/receipt/store; never schema label alone."""
    root = Path(repo_root).resolve()
    require(stage, repo_root=root, offline_fixture=offline_fixture)
    if not isinstance(record, dict):
        raise ValueError("V3 record missing")
    doc = record.get("doc")
    if not isinstance(doc, dict) or doc.get("schema") != DOC_SCHEMA:
        raise ValueError("V3 canonical document schema invalid")
    appid = str(doc.get("appid") or "")
    canonical_path = Path(str(record.get("path") or ""))
    match = CANDIDATE.fullmatch(canonical_path.name)
    if (not APPID.fullmatch(appid) or canonical_path.parent != STORE
            or not match or match.group(1) != appid):
        raise ValueError("V3 canonical store path or AppID mismatch")
    stored_snapshot = match.group(2)
    if expected_appid is not None and str(expected_appid) != appid:
        raise ValueError("V3 wrong Deep AppID")
    if expected_title is not None and expected_title != doc.get("title"):
        raise ValueError("V3 wrong Deep title/edition")
    store_path = canonical_path
    receipt_path = RECEIPTS / canonical_path.name
    raw = _secure_file(root, store_path).read_bytes()
    raw_receipt = _secure_file(root, receipt_path).read_bytes()
    if (raw != _git_bytes(root, "HEAD", store_path)
            or raw_receipt != _git_bytes(root, "HEAD", receipt_path)):
        raise ValueError("V3 store or receipt not exactly Git-committed")
    if record.get("content_sha256") != _bytes_sha(raw) or json.loads(raw.decode("utf-8")) != doc:
        raise ValueError("V3 exact committed content hash mismatch")
    receipt = json.loads(raw_receipt.decode("utf-8"))
    if (receipt.get("schema") != RECEIPT_SCHEMA
            or receipt.get("status") != "github_canonical_writer_published"
            or receipt.get("appid") != appid
            or receipt.get("title") != doc.get("title")
            or receipt.get("canonical_sha256") != table_sha256(doc)
            or receipt.get("table_sha256") != table_sha256(doc.get("source_table"))
            or receipt.get("generated_at_utc") != doc.get("generated_at_utc")
            or receipt.get("expires_at_utc") != doc.get("expires_at_utc")
            or receipt.get("snapshot_id") != stored_snapshot):
        raise ValueError("V3 canonical owner receipt mismatch")
    source_commit = receipt.get("source_commit")
    origin_commit = receipt.get("candidate_origin_commit")
    candidate_path = Path(str(receipt.get("candidate_path") or ""))
    expected_candidate = INBOX / ("App_" + appid + "--" + receipt["snapshot_id"] + ".json")
    if candidate_path != expected_candidate:
        raise ValueError("V3 candidate path/identity binding mismatch")
    if (not isinstance(source_commit, str) or not re.fullmatch(r"[a-f0-9]{40}", source_commit)
            or not isinstance(origin_commit, str) or not re.fullmatch(r"[a-f0-9]{40}", origin_commit)):
        raise ValueError("V3 immutable source commit binding missing")
    # Every reference is checked against immutable committed bytes, not a local
    # candidate or an unverified claim in the receipt.
    raw_original = _git_bytes(root, origin_commit, candidate_path)
    if (_bytes_sha(raw_original) != receipt.get("candidate_sha256")
            or json.loads(raw_original.decode("utf-8")) != doc.get("source_table")
            or _git_bytes(root, source_commit, candidate_path) != raw_original):
        raise ValueError("V3 original candidate source provenance mismatch")
    manifest, manifest_sha = _current_manifest(root, source_commit=source_commit)
    if (manifest_sha != receipt.get("manifest_sha256")
            or manifest["snapshot_id"] != receipt["snapshot_id"]
            or manifest["ttl_days"] != receipt.get("ttl_days")):
        raise ValueError("V3 manifest authority mismatch")
    _assignment(manifest, appid, doc["title"])
    owner_commit = _git(root, "log", source_commit, "-1", "--format=%H",
                        "--", str(MANIFEST)).decode().strip()
    if owner_commit == origin_commit or not _is_ancestor(root, owner_commit, origin_commit):
        raise ValueError("V3 candidate did not descend from owner manifest")
    # The canonical record must be reproducible from the original table.
    table = validate_table(doc["source_table"])
    if table["title"] != doc["title"] or table["steam_appid"] != appid:
        raise ValueError("V3 canonical table identity mismatch")
    if table["original_work_year"] is None or table["target_edition_year"] is None:
        raise ValueError("V3 original/edition identity unresolved")
    if doc.get("game_identity") != {
        "resolution_status": "resolved", "work_title": doc["title"],
        "release_year": table["original_work_year"],
        "target_edition_year": table["target_edition_year"],
    }:
        raise ValueError("V3 canonical identity derivation mismatch")
    observations, conflicts = _expand(table)
    if doc.get("observations") != observations or doc.get("conflicts") != conflicts:
        raise ValueError("V3 Deep observations/conflicts are not lossless")
    now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    generated = _valid_time(doc.get("generated_at_utc"))
    expires = _valid_time(doc.get("expires_at_utc"))
    if (generated is None or expires is None or generated > now or expires <= now
            or expires - generated != timedelta(days=manifest["ttl_days"])):
        raise ValueError("V3 canonical evidence expired or invalid")
    compatibility = {
        "contract": COMPAT_SCHEMA, "dossier_format": DOC_SCHEMA,
        "schema_sha256": table_sha256(_read(SCHEMA_PATH)),
        "receipt_content_sha256": _bytes_sha(raw_receipt),
    }
    return {"doc": doc, "receipt": receipt, "binding": compatibility}


def candidate_path(appid, snapshot_id):
    if not isinstance(appid, str) or not APPID.fullmatch(appid):
        raise ValueError("V3 AppID invalid")
    if not isinstance(snapshot_id, str) or not SNAPSHOT.fullmatch(snapshot_id):
        raise ValueError("V3 snapshot invalid")
    return (INBOX / ("App_" + appid + "--" + snapshot_id + ".json")).as_posix()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["ingest", "probe"])
    args = parser.parse_args()
    if args.command == "probe":
        print(json.dumps({"enabled": enabled("writer"),
                          "deep_enabled": enabled("deep")}, sort_keys=True))
    else:
        result = ingest_pending(ROOT)
        print(json.dumps(result, ensure_ascii=False, sort_keys=True))



if __name__ == "__main__":
    main()

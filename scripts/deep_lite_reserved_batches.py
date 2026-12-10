"""GitHub-owned durable Deep Lite assignments; existing writer transaction only."""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import deep_lite

INBOX_PATH = "data/ai_inbox/deep_lite/results"
READY = re.compile(r"ready_(\d{12})_([0-9a-f]{64})\.work")
RESULT = re.compile(r"batch_([0-9a-f]{64})\.json")
PIN = re.compile(r"[0-9a-f]{40}")
CONTRACT = "DEEP-LITE-RESERVED-BATCH-V1"
WRITER_EMAIL = "steam-kz-bot@users.noreply.github.com"
WRITER_MESSAGE = "data(deep-lite): ingest independent exact-bound one-pass results"
SIZE = 40


def enabled():
    return (deep_lite.contract().get("manual_execution", {}).get("resume", {})
            .get("reserved_batch_policy", {}).get("enabled") is True)


def reservation_path(work):
    meta = work["reserved_batch"]
    seq = meta["sequence"]
    if (meta["contract"] != CONTRACT or type(seq) is not int
            or not 1 <= seq < 10**12
            or not PIN.fullmatch(meta["source_pin"])
            or meta["target_count"] != len(work["items"])
            or not 1 <= len(work["items"]) <= SIZE):
        raise ValueError("invalid reserved batch metadata")
    manifest = work["manual_manifest_id"]
    name = f"ready_{seq:012d}_{manifest}.work"
    if not READY.fullmatch(name) or work["manual_submission_path"] != f"{INBOX_PATH}/batch_{manifest}.json":
        raise ValueError("invalid reserved batch path")
    return f"{INBOX_PATH}/{name}"


def _check_shape(doc, name):
    if (doc.get("contract") != deep_lite.WORK_CONTRACT or doc.get("schema_version") != 1
            or doc.get("active") is not True or doc.get("mode") != "production_active"
            or Path(reservation_path(doc)).name != name):
        raise ValueError("invalid GitHub reserved assignment")
    appids = [str(x["appid"]) for x in doc["items"]]
    if len(set(appids)) != len(appids) or any(not re.fullmatch(r"[1-9]\d*", a) for a in appids):
        raise ValueError("duplicate or invalid reserved AppID")
    return appids


def issue_ready_batches(work, pin, inbox):
    """Issue only within the serialized, non-force canonical writer.

    Pending legacy submissions must reach terminal intake before first issuance.
    Existing ready files are immutable, even when the broad current work repins.
    Git's atomic writer commit is the reservation transaction.
    """
    inbox = Path(inbox)
    if not PIN.fullmatch(pin):
        raise ValueError("exact committed Dossier source pin required")
    if any(inbox.glob("*.json")):
        return []
    reserved, sequences = set(), set()
    for path in sorted(inbox.glob("ready_*.work")):
        doc = deep_lite.load(path)
        appids = _check_shape(doc, path.name)
        seq = doc["reserved_batch"]["sequence"]
        if reserved.intersection(appids) or seq in sequences:
            raise ValueError("overlapping outstanding reserved assignments")
        reserved.update(appids)
        sequences.add(seq)
    if work.get("reserved_batch") or work.get("contract") != deep_lite.WORK_CONTRACT or not work.get("active"):
        raise ValueError("expected canonical live work for issuance")
    work = deep_lite.expand_work(work)
    selected = []
    for item in work["items"]:
        appid = str(item["appid"])
        if appid not in reserved:
            selected.append(item)
            reserved.add(appid)
    seq = max(sequences, default=0)
    issued = []
    for offset in range(0, len(selected), SIZE):
        seq += 1
        items = selected[offset:offset + SIZE]
        material = {k: v for k, v in work.items()
                    if k not in ("manual_manifest_id", "manual_submission_path", "items")}
        material["items"] = items
        material["reserved_batch"] = {"contract": CONTRACT, "sequence": seq,
                                      "source_pin": pin, "target_count": len(items)}
        manifest = deep_lite.sha256(material)
        batch = {**material, "manual_manifest_id": manifest,
                 "manual_submission_path": f"{INBOX_PATH}/batch_{manifest}.json"}
        path = inbox / Path(reservation_path(batch)).name
        if path.exists():
            raise ValueError("reserved assignment collision")
        _check_shape(batch, path.name)
        deep_lite.dump_work(path, batch)
        issued.append(manifest)
    return issued


def release_processed(inbox, submitted_path):
    """Called only after terminal GitHub intake/quarantine in the same transaction."""
    match = RESULT.fullmatch(Path(submitted_path).name)
    if not match:
        return
    matches = [p for p in Path(inbox).glob("ready_*.work")
               if (m := READY.fullmatch(p.name)) and m.group(2) == match.group(1)]
    if len(matches) > 1:
        raise ValueError("ambiguous reserved manifest")
    if matches:
        matches[0].unlink()


def refresh(work):
    pin = subprocess.check_output(["git", "-C", str(deep_lite.ROOT), "rev-parse", "HEAD"], text=True).strip()
    return issue_ready_batches(work, pin, deep_lite.INBOX)


def committed_reserved_work(git, submission_origin, manifest, expected_path):
    """Prove the immutable issued file existed before the create-only result."""
    if not RESULT.fullmatch(Path(expected_path).name):
        return None
    parent = submission_origin + "^"
    paths = git("ls-tree", "-r", "--name-only", parent, "--", INBOX_PATH).splitlines()
    matched = [p for p in paths
               if (m := READY.fullmatch(Path(p).name)) and m.group(2) == manifest]
    if len(matched) != 1:
        return None
    path = matched[0]
    try:
        issued = git("log", "--first-parent", "--diff-filter=A", "-1", "--format=%H",
                     parent, "--", path).strip()
        if (not PIN.fullmatch(issued)
                or git("show", "-s", "--format=%ae", issued).strip() != WRITER_EMAIL
                or git("show", "-s", "--format=%s", issued).strip() != WRITER_MESSAGE):
            return None
        doc = json.loads(git("show", issued + ":" + path))
        if doc != json.loads(git("show", parent + ":" + path)):
            return None
        _check_shape(doc, Path(path).name)
        if (reservation_path(doc) != path or doc["manual_manifest_id"] != manifest
                or doc["manual_submission_path"] != expected_path
                or doc["reserved_batch"]["source_pin"] != git("rev-parse", issued + "^").strip()):
            return None
        work = deep_lite.expand_work(doc)
        material = {k: v for k, v in work.items()
                    if k not in ("manual_manifest_id", "manual_submission_path")}
        return (work, issued) if deep_lite.sha256(material) == manifest else None
    except (ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError):
        return None

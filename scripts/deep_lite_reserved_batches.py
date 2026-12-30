"""GitHub-owned durable Deep Lite assignments; existing writer transaction only."""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path

import deep_lite

INBOX_PATH = "data/ai_inbox/deep_lite/results"
READY = re.compile(r"ready_(\d{12})_([0-9a-f]{64})\.work")
RETIRED = re.compile(r"retired_(\d{12})_([0-9a-f]{64})\.work")
RESULT = re.compile(r"batch_([0-9a-f]{64})\.json")
REBUFFER_HOLD = re.compile(r"rebuffer_hold_([0-9a-f]{64})\.work")
PIN = re.compile(r"[0-9a-f]{40}")
CONTRACT = "DEEP-LITE-RESERVED-BATCH-V1"
WRITER_EMAIL = "steam-kz-bot@users.noreply.github.com"
WRITER_MESSAGE = "data(deep-lite): ingest independent exact-bound one-pass results"
SIZE = 40


def enabled():
    return (deep_lite.contract().get("manual_execution", {}).get("resume", {})
            .get("reserved_batch_policy", {}).get("enabled") is True)


def ready_batch_limit():
    """Only live opted-in contracts cap ready reservations; old pins replay as issued."""
    policy = (deep_lite.contract().get("manual_execution", {}).get("resume", {})
              .get("reserved_batch_policy", {}))
    if "max_ready_batches" not in policy:
        return None  # pre-buffer historical contract
    limit = policy["max_ready_batches"]
    if type(limit) is not int or limit != 2:
        raise ValueError("unrecognized Deep Lite ready buffer limit")
    return limit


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
    Git's atomic writer commit is the reservation transaction. A full ready
    buffer does not reserve the remaining dynamic broad queue. Old overfull
    inboxes are preserved until reviewed retirement or normal terminal release.
    """
    inbox = Path(inbox)
    if not PIN.fullmatch(pin):
        raise ValueError("exact committed Dossier source pin required")
    if any(inbox.glob("*.json")) or any(inbox.glob("rebuffer_hold_*.work")):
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
    limit = ready_batch_limit()
    slots = None if limit is None else max(0, limit - len(sequences))
    if slots == 0:
        return []
    work = deep_lite.expand_work(work)
    selected = []
    for item in work["items"]:
        appid = str(item["appid"])
        if appid not in reserved:
            selected.append(item)
            reserved.add(appid)
            if slots is not None and len(selected) == slots * SIZE:
                break
    # Do not reuse a retired sequence: a pending old submission and its
    # replacement are correlated by sequence until terminal intake.
    retired_sequences = {int(m.group(1)) for p in inbox.glob("retired_*.work")
                         if (m := RETIRED.fullmatch(p.name))}
    seq = max(sequences | retired_sequences, default=0)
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


def release_processed(inbox, submitted_path, accepted_appids=()):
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
    retired = [p for p in Path(inbox).glob("retired_*.work")
               if (m := RETIRED.fullmatch(p.name)) and m.group(2) == match.group(1)]
    if len(retired) > 1 or (retired and matches):
        raise ValueError("ambiguous retired manifest")
    if retired:
        seq = RETIRED.fullmatch(retired[0].name).group(1)
        # Rebuild surviving current work after a terminal old submission, but
        # only if it actually accepted an item in the replacement.
        for replacement in Path(inbox).glob(f"ready_{seq}_*.work"):
            doc = deep_lite.load(replacement)
            if set(accepted_appids).intersection(_check_shape(doc, replacement.name)):
                replacement.unlink()
        # Unexpected late acceptance after cross-sequence rebuffer: never
        # silently delete another possibly started assignment. Stop future
        # delivery until the overlapping originals finish or are reviewed.
        affected = []
        for other in Path(inbox).glob("ready_*.work"):
            if READY.fullmatch(other.name).group(1) == seq:
                continue
            doc = deep_lite.load(other)
            overlap = sorted(set(accepted_appids).intersection(_check_shape(doc, other.name)))
            if overlap:
                affected.append({"path": other.name, "manifest": doc["manual_manifest_id"],
                                 "appids": overlap})
        if affected:
            hold = Path(inbox)/f"rebuffer_hold_{match.group(1)}.work"
            if hold.exists():
                raise ValueError("unresolved rebuffer overlap collision")
            deep_lite.dump(hold, {"contract": "DEEP-LITE-REBUFFER-HOLD-V1",
                                  "old_manifest": match.group(1),
                                  "affected": sorted(affected, key=lambda x:x["path"])})
        retired[0].unlink()
    # An active original can still finish using its pinned Page. Release a
    # hold only after all exact affected ready manifests reached terminal
    # release; missing evidence is never permission to reissue them here.
    for hold in Path(inbox).glob("rebuffer_hold_*.work"):
        doc = deep_lite.load(hold)
        if (doc.get("contract") != "DEEP-LITE-REBUFFER-HOLD-V1"
                or not REBUFFER_HOLD.fullmatch(hold.name)
                or doc.get("old_manifest") != REBUFFER_HOLD.fullmatch(hold.name).group(1)):
            raise ValueError("invalid rebuffer overlap hold")
        if matches:
            remaining = [row for row in doc["affected"] if row["manifest"] != match.group(1)]
            if not remaining:
                hold.unlink()
            elif remaining != doc["affected"]:
                deep_lite.dump(hold, {**doc, "affected": remaining})


def refresh(work):
    pin = subprocess.check_output(["git", "-C", str(deep_lite.ROOT), "rev-parse", "HEAD"], text=True).strip()
    return issue_ready_batches(work, pin, deep_lite.INBOX)


def _canonical_writer(git, commit):
    return (PIN.fullmatch(commit)
            and git("show", "-s", "--format=%ae", commit).strip() == WRITER_EMAIL
            and git("show", "-s", "--format=%s", commit).strip() == WRITER_MESSAGE)


def committed_reserved_work(git, submission_origin, manifest, expected_path):
    """Prove the immutable issued file existed before the create-only result."""
    return committed_reserved_at(git, submission_origin + "^", manifest, expected_path)


def committed_reserved_at(git, parent, manifest, expected_path):
    if expected_path != f"{INBOX_PATH}/batch_{manifest}.json" or not RESULT.fullmatch(Path(expected_path).name):
        return None
    paths = git("ls-tree", "-r", "--name-only", parent, "--", INBOX_PATH).splitlines()
    matched = [p for p in paths
               if (m := READY.fullmatch(Path(p).name) or RETIRED.fullmatch(Path(p).name)) and m.group(2) == manifest]
    if len(matched) != 1:
        return None
    path = matched[0]
    try:
        original_path = path
        proof_parent = parent
        if RETIRED.fullmatch(Path(path).name):
            original_path = path.replace("/retired_", "/ready_")
            retired = git("log", "--first-parent", "--no-renames", "--diff-filter=A",
                          "-1", "--format=%H", parent, "--", path).strip()
            if not _canonical_writer(git, retired):
                return None
            # A canonical atomic move, not a reconstruction from old history.
            proof_parent = retired + "^"
            raw = git("show", proof_parent + ":" + original_path)
            if raw != git("show", retired + ":" + path) or raw != git("show", parent + ":" + path):
                return None
            if original_path in git("ls-tree", "-r", "--name-only", retired, "--", original_path).splitlines():
                return None
        issued = git("log", "--first-parent", "--no-renames", "--diff-filter=A", "-1", "--format=%H",
                     proof_parent, "--", original_path).strip()
        if not _canonical_writer(git, issued):
            return None
        raw = git("show", issued + ":" + original_path)
        if raw != git("show", proof_parent + ":" + original_path):
            return None
        doc = json.loads(raw)
        _check_shape(doc, Path(original_path).name)
        if (reservation_path(doc) != original_path or doc["manual_manifest_id"] != manifest
                or doc["manual_submission_path"] != expected_path
                or doc["reserved_batch"]["source_pin"] != git("rev-parse", issued + "^").strip()):
            return None
        work = deep_lite.expand_work(doc)
        material = {k: v for k, v in work.items()
                    if k not in ("manual_manifest_id", "manual_submission_path")}
        return (work, issued) if deep_lite.sha256(material) == manifest else None
    except (ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError):
        return None


def ready_appids(inbox):
    return {app for p in Path(inbox).glob("ready_*.work")
            for app in _check_shape(deep_lite.load(p), p.name)}


def prune_preview(work, matches, inbox, pin, never_started=(), *, rebuffer_keep=None):
    """Bounded, reviewable preview; never infer non-started from absent JSON.

    Only proved ordinary same-sale or calendar-deferred retained results
    absent from broad work qualify. Mixed batches require explicit operator evidence that the batch
    was not started and every survivor is available in current canonical work.
    """
    if not PIN.fullmatch(pin):
        raise ValueError("exact main pin required")
    inbox = Path(inbox)
    if any(inbox.glob("rebuffer_hold_*.work")):
        raise ValueError("unresolved late-result rebuffer hold")
    current = {i["appid"]: i for i in work["items"]}
    confirmed = {}
    for entry, item in matches.values():
        proof = item.get("current_compatibility") or {}
        relation = (proof.get("sale_episode") or {}).get("relation")
        if (entry.get("fit_status") in {"fit", "not_fit"}
                and (relation == "same" or (relation == "new"
                     and proof.get("repeat_deferred_by_calendar") is True
                     and proof.get("accepted_item_id") == entry.get("item_id")))
                and item["appid"] not in current
                and proof.get("assessment_profile_status") in
                    {"current_for_sale", "retained_ordinary_history"}):
            confirmed[item["appid"]] = entry["item_id"]
    rows = []
    known = set(never_started)
    pending = any(inbox.glob("*.json"))
    retired_sequences = {m.group(1) for p in inbox.glob("retired_*.work")
                         if (m := RETIRED.fullmatch(p.name))}
    for path in sorted(inbox.glob("ready_*.work")):
        doc = deep_lite.expand_work(deep_lite.load(path))
        apps = _check_shape(doc, path.name)
        manifest = doc["manual_manifest_id"]
        removed = [{"appid": app, "accepted_item_id": confirmed[app]}
                   for app in apps if app in confirmed]
        remain = [app for app in apps if app not in confirmed]
        action = "keep"
        if removed and not pending and READY.fullmatch(path.name).group(1) not in retired_sequences:
            if not remain:
                action = "retire"
            elif manifest in known and all(app in current for app in remain):
                action = "replace"
        rows.append({"path": path.name, "manifest": manifest,
                     "file_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                     "confirmed": removed, "survivors": remain,
                     "start_status": "operator_not_started" if manifest in known else "potentially_started",
                     "action": action})
    manifests = {row["manifest"] for row in rows}
    if known - manifests:
        raise ValueError("unknown operator manifest")
    plan = {"contract": "DEEP-LITE-RESERVED-PRUNE-V1", "base": pin,
            "pending": pending, "work_manifest_id": work["manual_manifest_id"],
            "never_started": sorted(known), "batches": rows}
    if rebuffer_keep is not None:
        # Owner-attested migration, not an ordinary prune. Exactly one
        # protected original; every other ready manifest affirmatively
        # never started. Preserve every original even if no longer eligible.
        if (ready_batch_limit() != 2 or pending
                or any(inbox.glob("rebuffer_hold_*.work"))
                or rebuffer_keep not in manifests
                or known != manifests - {rebuffer_keep}
                or len(manifests) <= 2):
            raise ValueError("rebuffer requires excess ready work, one protected original, and complete never-started evidence")
        for row in rows:
            if row["manifest"] == rebuffer_keep:
                row["action"] = "keep"
            else:
                if READY.fullmatch(row["path"]).group(1) in retired_sequences:
                    raise ValueError("rebuffer would collide with a retired sequence")
                row["action"] = "retire_unstarted"
        plan["rebuffer_keep"] = rebuffer_keep
    return plan


def apply_prune(plan, work, matches, inbox, pin, *, git):
    """Apply only in the existing disposable writer transaction.

    Recompute all evidence; exact base and byte hashes must still match.
    No write on drift, pending submission, or incomplete eligibility.
    """
    inbox = Path(inbox)
    work = deep_lite.expand_work(work)
    if plan != prune_preview(work, matches, inbox, pin, plan["never_started"],
                             rebuffer_keep=plan.get("rebuffer_keep")):
        raise ValueError("reserved prune plan drift; review fresh preview")
    if plan["pending"]:
        raise ValueError("pending submission; complete normal intake first")
    current = {i["appid"]: i for i in work["items"]}
    changes = []
    for row in plan["batches"]:
        if row["action"] == "keep":
            continue
        original = inbox / row["path"]
        old = deep_lite.load(original)
        proved = committed_reserved_at(git, pin, old["manual_manifest_id"], old["manual_submission_path"])
        if not proved or proved[0] != deep_lite.expand_work(old):
            raise ValueError("unproved original reservation")
        archived = inbox / row["path"].replace("ready_", "retired_", 1)
        if archived.exists():
            raise ValueError("retired manifest collision")
        replacement = None
        if row["action"] == "replace":
            items = [current[app] for app in row["survivors"]]
            material = {k: v for k, v in work.items()
                        if k not in ("manual_manifest_id", "manual_submission_path", "items")}
            material["items"] = items
            material["reserved_batch"] = {"contract": CONTRACT,
                "sequence": old["reserved_batch"]["sequence"], "source_pin": pin,
                "target_count": len(items)}
            mid = deep_lite.sha256(material)
            batch = {**material, "manual_manifest_id": mid,
                     "manual_submission_path": f"{INBOX_PATH}/batch_{mid}.json"}
            replacement = inbox / Path(reservation_path(batch)).name
            _check_shape(batch, replacement.name)
            if replacement.exists():
                raise ValueError("replacement manifest collision")
        changes.append((original, archived, replacement, batch if replacement else None))
    # No external effects until the canonical git add/commit/push. A crash
    # discards the disposable worktree; an advanced main rejects the push.
    for original, archived, replacement, batch in changes:
        original.rename(archived)
        if replacement:
            deep_lite.dump_work(replacement, batch)
    return sum(len(row["confirmed"]) + (len(row["survivors"]) if row["action"] == "retire_unstarted" else 0)
               for row in plan["batches"] if row["action"] != "keep")


def submission_order(inbox):
    """If both old and replacement arrived, process replacement first.

    Existing exact-identity collision and later accepted-AppID guards then
    prevent an old historical result from superseding the newer result.
    """
    inbox = Path(inbox)
    paths = sorted(inbox.glob("*.json"))
    by_name = {p.name: p for p in paths}
    for path in sorted(inbox.glob("retired_*.work")):
        m = RETIRED.fullmatch(path.name)
        if not m:
            continue
        old = by_name.get(f"batch_{m.group(2)}.json")
        if old is None:
            continue
        # Same-sequence replacements always have the old priority rule.
        # Across new sequences, order only actual overlapping pending pairs
        # so a late old result cannot supersede a newer pending result.
        old_apps = {str(x["appid"]) for x in deep_lite.load(path).get("items", [])}
        for replacement in inbox.glob("ready_*.work"):
            ready = READY.fullmatch(replacement.name)
            new = by_name.get(f"batch_{ready.group(2)}.json") if ready else None
            if new is None:
                continue
            if ready.group(1) != m.group(1):
                if not old_apps.intersection(_check_shape(deep_lite.load(replacement), replacement.name)):
                    continue
            if paths.index(old) < paths.index(new):
                paths.remove(old)
                paths.insert(paths.index(new) + 1, old)
    return paths

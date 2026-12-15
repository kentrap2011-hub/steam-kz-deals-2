#!/usr/bin/env python3
"""GitHub-owned local JSONL batch transport. Existing V3 validation is unchanged."""
import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import urllib.parse

import dossier_v3_canonical as canonical

ROOT = Path(__file__).resolve().parents[1]
OWNER = "kentrap2011-hub"
REPO = OWNER + "/steam-kz-deals-2"
POLICY = Path("config/dossier_v3_batch_transport_contract.json")
PROJECTION = Path("data/production/pre_ai/dossier_v3_manual_work.json")
READY = Path("data/production/pre_ai/dossier_v3_resume_ready.json")
BATCH_DIR = "data/ai_inbox/dossier_v3_batches"
OUTCOME_DIR = "data/control/dossier_v3/batch_outcomes"
SHA = re.compile(r"[a-f0-9]{40}\Z")
SNAPSHOT = re.compile(r"[a-f0-9]{64}\Z")
APPID = re.compile(r"[1-9][0-9]*\Z")
PATH = re.compile(BATCH_DIR + r"/([a-f0-9]{64})/([a-f0-9]{40})--([a-f0-9]{64})\.jsonl\Z")
TICKET = re.compile(r"\[DOSSIER-V3\] App_([1-9][0-9]*)--([a-f0-9]{64})\Z")
REPORT_SCHEMA = "DOSSIER-V3-BATCH-TERMINAL-V1"
TERMINAL = {"accepted", "rejected_validation", "rejected_collision",
            "rejected_canonical", "excluded_current_scope", "duplicate_ticket"}


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args])


def git_text(root, *args):
    return git(root, *args).decode("utf-8").strip()


def at(root, rev, path):
    return canonical._git_bytes(root, rev, path)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def strict_json(raw):
    def pairs(values):
        result = {}
        for key, value in values:
            if key in result:
                raise ValueError("Duplicate JSON key")
            result[key] = value
        return result
    return json.loads(raw, object_pairs_hook=pairs,
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError("Non-finite JSON value")))


def binding(path):
    match = PATH.fullmatch(str(path))
    if not match:
        raise ValueError("Invalid exact V3 batch path")
    return match.groups()


def outcome_path(path):
    snapshot, pin, sha = binding(path)
    return Path(OUTCOME_DIR) / snapshot / (pin + "--" + sha + ".json")


def checked_rows(raw, expected_sha):
    if digest(raw) != expected_sha or not raw.endswith(b"\n"):
        raise ValueError("Batch SHA256 or newline framing mismatch")
    # UTF-8 only; split LF, not Unicode line separators inside JSON strings.
    lines = raw.decode("utf-8", errors="strict")[:-1].split("\n")
    if not 1 <= len(lines) <= 40:
        raise ValueError("Batch requires 1..40 individual rows")
    return lines


def identities(rows, label):
    if not isinstance(rows, list):
        raise ValueError("Missing " + label)
    result = {}
    for item in rows:
        if not isinstance(item, dict):
            raise ValueError("Invalid " + label)
        appid, title = item.get("appid"), item.get("title")
        if not isinstance(appid, str) or not APPID.fullmatch(appid) or not isinstance(title, str) or not title.strip() or appid in result:
            raise ValueError("Invalid or duplicate " + label + " identity")
        result[appid] = title
    return result


def view(root, rev):
    manifest, _ = canonical._current_manifest(root, source_commit=rev, _reuse_immutable=True)
    source_sha = git_text(root, "rev-parse", rev + ":" + str(canonical.MANIFEST))
    projection = strict_json(at(root, rev, PROJECTION))
    items = identities(manifest["items"], "manifest")
    required = identities(manifest["prepared_required_items"], "required")
    order = identities(projection.get("ordered_items"), "projection")
    if (manifest.get("status") not in {"work_required", "complete"} or
        projection.get("schema") != "DOSSIER-V3-MANUAL-WORK-V1" or
        projection.get("owner") != "github_control_plane" or
        projection.get("snapshot_id") != manifest["snapshot_id"] or
        projection.get("source_manifest_blob_sha") != source_sha or
        projection.get("source_required_count") != len(required) or
        projection.get("work_count") != len(order) or
        projection.get("status") != ("work_required" if order else "scope_exhausted") or
        any(items.get(k) != v for k, v in required.items()) or
        any(required.get(k) != v for k, v in order.items())):
        raise ValueError("GitHub manual projection binding mismatch")
    return manifest, order


def tree_names(root, rev, prefix):
    raw = git(root, "ls-tree", "-r", "--name-only", "-z", rev, "--", str(prefix))
    return [p.decode("utf-8") for p in raw.split(b"\0") if p]


def slot_ids(root, rev, snapshot):
    result = set()
    for folder in (canonical.INBOX, canonical.RECEIPTS):
        for path in tree_names(root, rev, folder):
            m = canonical.CANDIDATE.fullmatch(Path(path).name)
            if m and m[2] == snapshot:
                result.add(m[1])
    return result


def file_exists(root, rev, path):
    return subprocess.run(["git", "-C", str(root), "cat-file", "-e", rev + ":" + str(path)],
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0


def immutable_origin(root, rev, path):
    history = git_text(root, "log", "--first-parent", "--format=%H", rev, "--", str(path)).splitlines()
    if len(history) != 1 or not SHA.fullmatch(history[0]):
        raise ValueError("Batch or outcome file was not immutable create-only")
    origin = history[0]
    # The origin commit and its delta are shared by every row in the same
    # historical batch. Reuse the existing exact immutable history reader;
    # the distinct rev's path history, file mode and bytes remain checked.
    parents = canonical._immutable_manifest_history(root, origin,
        "rev-list", "--parents", "-n", "1", origin).decode().split()
    if len(parents) != 2:
        raise ValueError("Batch or outcome must be introduced by a single-parent commit")
    before = parents[1]
    delta = canonical._immutable_manifest_history(root, origin,
        "diff", "--name-status", before, origin).decode().strip()
    if delta != "A\t" + str(path):
        raise ValueError("Batch or outcome introduction must add exactly its own file")
    mode = git_text(root, "ls-tree", rev, "--", str(path)).split()
    if len(mode) < 4 or mode[:2] != ["100644", "blob"]:
        raise ValueError("Batch or outcome is not a regular Git blob")
    if at(root, rev, path) != at(root, origin, path):
        raise ValueError("Batch or outcome bytes changed")
    return origin, before


def previous_occupancy(root, listing_rev, outcome_rev, snapshot, *, skip=None, only=None):
    """Only transport metadata. Pending earlier same-snapshot batches fail closed."""
    ids = set()
    for name in tree_names(root, listing_rev, BATCH_DIR + "/" + snapshot):
        if name == skip or (only is not None and name != only):
            continue
        _, _, sha = binding(name)
        report = outcome_path(name)
        if not file_exists(root, outcome_rev, report):
            raise ValueError("Earlier batch requires GitHub recovery: " + name)
        immutable_origin(root, outcome_rev, report)
        doc = strict_json(at(root, outcome_rev, report))
        rows = doc.get("rows")
        if (doc.get("schema") != REPORT_SCHEMA or doc.get("batch_path") != name or
            doc.get("batch_sha256") != sha or doc.get("snapshot_id") != snapshot or
            not isinstance(rows, list) or not 1 <= len(rows) <= 40 or
            any(not isinstance(x, dict) or x.get("state") not in TERMINAL for x in rows) or
            [x.get("row") for x in rows] != list(range(1, len(rows) + 1))):
            raise ValueError("Invalid terminal batch outcome")
        for row in rows:
            appid = row.get("assigned_appid")
            if appid is not None:
                if not isinstance(appid, str) or not APPID.fullmatch(appid):
                    raise ValueError("Invalid terminal batch identity")
                ids.add(appid)
    return ids


def select_rows(lines, order, excluded):
    """Parse independently; no invalid row can prevent a valid later sibling."""
    allowed = {appid: (index, title) for index, (appid, title) in
               enumerate([(k, v) for k, v in order.items() if k not in excluded][:40])}
    last = -1
    for n, line in enumerate(lines, 1):
        row = {"row": n, "assigned_appid": None}
        try:
            table = strict_json(line)
            if not isinstance(table, dict):
                raise ValueError("Expected one JSON object")
            appid, title = table.get("steam_appid"), table.get("title")
            if not isinstance(appid, str) or appid not in allowed or allowed[appid][1] != title:
                raise ValueError("Not exact eligible GitHub-issued identity in first 40")
            index = allowed[appid][0]
            if index <= last:
                raise ValueError("Duplicate or out-of-order assigned identity")
            last = index
            row["assigned_appid"] = appid
            canonical.validate_table(table)
            if table["original_work_year"] is None or table["target_edition_year"] is None:
                raise ValueError("Original and edition years must be resolved for canonical Deep")
            yield row, table
        except (ValueError, KeyError, TypeError) as exc:
            yield {**row, "state": "rejected_validation", "reason": str(exc)[:500]}, None


def gh_json(*args):
    return strict_json(subprocess.check_output(["gh", "api", *args]))


def issue_ids(snapshot, prepared_date, origin_time):
    day = datetime.strptime(prepared_date, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    since = (day - timedelta(days=1)).isoformat()
    query = urllib.parse.urlencode({"state": "all", "since": since, "per_page": 100})
    pages = gh_json("--paginate", "--slurp", "repos/" + REPO + "/issues?" + query)
    if not isinstance(pages, list) or any(not isinstance(x, list) for x in pages):
        raise ValueError("Incomplete owner Issue census")
    before, all_ids, seen = set(), set(), set()
    for page in pages:
        for ticket in page:
            if not isinstance(ticket, dict) or type(ticket.get("number")) is not int or ticket["number"] in seen:
                raise ValueError("Invalid Issue census page")
            seen.add(ticket["number"])
            if ticket.get("pull_request") or (ticket.get("user") or {}).get("login") != OWNER:
                continue
            match = TICKET.fullmatch(ticket.get("title") or "")
            if not match or match[2] != snapshot:
                continue
            when = canonical._valid_time(ticket.get("created_at"))
            if when is None:
                raise ValueError("Missing Issue creation timestamp")
            all_ids.add(match[1])
            if when <= origin_time:
                before.add(match[1])
    return before, all_ids


def authorized():
    policy = strict_json((ROOT / POLICY).read_bytes())
    authority = strict_json((ROOT / "config/execution_ownership_contract.json").read_bytes())
    manual = authority["explicit_manual_semantic_worker_chats"]["dossier_v3_manual_40_trial"]
    canonical_policy = strict_json((ROOT / "config/dossier_v3_canonical_contract.json").read_bytes())
    mode = canonical_policy["transport"]["local_batch_transport"]
    if (policy.get("contract") != "DOSSIER-V3-LOCAL-BATCH-TRANSPORT-V1" or
        policy.get("owner") != "github_control_plane" or
        policy.get("status") not in {"implemented_inactive", "authorized"} or
        type(policy.get("activation_enabled")) is not bool or
        mode.get("activation_enabled") != policy["activation_enabled"] or
        mode.get("status") != policy["status"]):
        raise ValueError("Inconsistent batch authority")
    return (policy["status"] == "authorized" and policy["activation_enabled"] is True and
            manual.get("allowed") is True and manual.get("standing_authorization") is True and
            manual.get("conditional_local_batch_transport", {}).get("contract") == str(POLICY) and
            canonical.enabled("writer"))


def event_path(root, rev):
    event = strict_json(Path(os.environ["GITHUB_EVENT_PATH"]).read_bytes())
    if (os.environ.get("GITHUB_REPOSITORY") != REPO or os.environ.get("GITHUB_REF") != "refs/heads/main" or
        os.environ.get("GITHUB_ACTOR") != OWNER or os.environ.get("GITHUB_TRIGGERING_ACTOR") != OWNER or
        (event.get("sender") or {}).get("login") != OWNER):
        raise ValueError("Batch import requires exact owner-origin main event")
    kind = os.environ.get("GITHUB_EVENT_NAME")
    if kind == "push":
        before, after = event.get("before"), event.get("after")
        if not SHA.fullmatch(before or "") or not SHA.fullmatch(after or ""):
            raise ValueError("Missing push authority")
        if not canonical._is_ancestor(root, after, rev):
            raise ValueError("Push is not in current main history")
        delta = git_text(root, "diff", "--name-status", before, after)
        if not delta.startswith("A\t") or "\n" in delta:
            raise ValueError("Owner push must add exactly one batch file")
        path = delta[2:]
    elif kind == "workflow_dispatch":
        path = (event.get("inputs") or {}).get("batch_path")
        before = after = None
    else:
        raise ValueError("Unsupported batch event")
    binding(path)
    origin, parent = immutable_origin(root, rev, path)
    if kind == "push" and (origin != after or parent != before):
        raise ValueError("Push does not exactly introduce the batch")
    remote = gh_json("repos/" + REPO + "/commits/" + origin)
    if (remote.get("sha") != origin or (remote.get("author") or {}).get("login") != OWNER or
        (remote.get("committer") or {}).get("login") != OWNER):
        raise ValueError("Batch origin is not authenticated owner commit")
    when = canonical._valid_time((remote.get("commit") or {}).get("committer", {}).get("date"))
    if when is None:
        raise ValueError("Missing owner batch timestamp")
    return path, origin, parent, when


def original_ready_issuance(root, pin, before, original, order, when):
    """Prove an original published GitHub Ready view, never a worker plan.

    The pin is its existing projection source. Search only subsequent committed
    first-parent Ready changes before the authenticated batch publication.
    Missing/ambiguous Ready is not authority for an exception.
    """
    matches = []
    for commit in canonical._immutable_manifest_history(root, before, "log", "--first-parent",
            "--format=%H", pin + ".." + before, "--", str(READY)).decode().splitlines():
        try:
            doc = strict_json(at(root, commit, READY))
            if doc.get("pin") != pin or doc.get("snapshot") != original["snapshot_id"]:
                continue
            author, _, subject = git_text(root, "show", "-s", "--format=%ae%x09%s", commit).partition("\t")
            if (author not in {canonical.WRITER_EMAIL, "steam-kz-bot@users.noreply.github.com"}
                    or subject != "data(v3): publish GitHub-validated RESUME assignment"):
                return {}
            issued = canonical._valid_time(doc.get("generated_at_utc"))
            prepared = canonical._valid_time(original.get("prepared_at_utc"))
            published = canonical._valid_time(git_text(root, "show", "-s", "--format=%cI", commit))
            items = identities(doc.get("ordered_items"), "original Ready")
            count = doc.get("eligible_count")
            if (doc.get("schema") != "DOSSIER-V3-RESUME-READY-V1"
                    or doc.get("owner") != "github_control_plane"
                    or doc.get("mode") != "explicit_owner_test_only"
                    or doc.get("status") != "ready"
                    or doc.get("source_manifest_blob_sha") != git_text(root, "rev-parse", pin + ":" + str(canonical.MANIFEST))
                    or type(count) is not int or count < 1
                    or type(doc.get("assignment_count")) is not int
                    or doc["assignment_count"] != len(items) or len(items) != min(40, count)
                    or any(order.get(a) != title for a, title in items.items())
                    or [a for a in order if a in items] != list(items)
                    or not (prepared and issued and published and prepared <= issued <= when
                            and issued - prepared < timedelta(days=original["ttl_days"])
                            and published <= when)):
                return {}
            matches.append((commit, issued, items))
        except (ValueError, KeyError, TypeError, AttributeError, OSError, subprocess.CalledProcessError):
            return {}
    if not matches or any(list(m[2].items()) != list(matches[0][2].items()) for m in matches):
        return {}
    commit, issued, items = min(matches, key=lambda m: (m[1], m[0]))
    return {"ready_commit": commit, "issued_at_utc": issued.isoformat(), "items": items}


def original_ready_items(root, pin, before, original, order, when):
    return original_ready_issuance(root, pin, before, original, order, when).get("items", {})


def original_publication_issuance(root, pin, before, original, order, when):
    """A non-RESUME batch already durably submitted while its exact view lived."""
    try:
        current, current_order = view(root, before)
        clock = canonical._valid_time(git_text(root, "show", "-s", "--format=%cI", pin))
        prepared = canonical._valid_time(original.get("prepared_at_utc"))
        if (current["snapshot_id"] != original["snapshot_id"] or not clock or not prepared
                or not prepared <= clock <= when
                or when - prepared >= timedelta(days=original["ttl_days"])):
            return {}
        return {"issued_at_utc": clock.isoformat(),
                "items": {a: title for a, title in order.items() if current_order.get(a) == title}}
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError):
        return {}


def _ready_batch_authority(root, origin, before, batch_path, snapshot, pin, sha):
    """Common committed Ready authority, independently proved once per scope.

    Only called AFTER immutable_origin verified the batch at this candidate's
    own parent. Distinct candidate parents, current receipt checks and mutable
    working files are never substituted. Cache only the small positive Ready
    proof; do not retain full decoded work manifests or mutable eligibility.
    """
    session = (canonical._read_session(root)
               if SHA.fullmatch(origin) and SHA.fullmatch(before) else None)
    key = (origin, before, str(batch_path), snapshot, pin, sha)
    if session is not None and key in session.ready_batch_authority:
        session.ready_batch_authority.move_to_end(key)
        when, ready = session.ready_batch_authority[key]
        return when, None, None, ready
    if pin not in canonical._immutable_manifest_history(root, before, "rev-list",
            "--first-parent", before).decode().splitlines():
        raise ValueError("Original batch pin is not pre-publication main history")
    when = canonical._valid_time(git_text(root, "show", "-s", "--format=%cI", origin))
    original, order = view(root, pin)
    if when is None or original["snapshot_id"] != snapshot:
        raise ValueError("Original batch authority mismatch")
    ready = original_ready_issuance(root, pin, before, original, order, when)
    if session is not None and ready:
        session.ready_batch_authority[key] = (when, ready)
        if len(session.ready_batch_authority) > 256:
            session.ready_batch_authority.popitem(last=False)
    return when, original, order, ready


def _original_batch_rows(root, origin, batch_path, sha):
    """Index the same immutable bytes once; retain all matching duplicate rows."""
    session = canonical._read_session(root) if SHA.fullmatch(origin) else None
    key = (origin, str(batch_path), sha)
    if session is not None and key in session.ready_batch_inputs:
        session.ready_batch_inputs.move_to_end(key)
        return session.ready_batch_inputs[key][0]
    raw = at(root, origin, batch_path)
    rows = {}
    for line in checked_rows(raw, sha):
        try:
            row = strict_json(line)
        except (ValueError, TypeError):
            continue
        if isinstance(row, dict) and isinstance(row.get("steam_appid"), str):
            rows.setdefault(row["steam_appid"], []).append(row)
    if session is not None and len(raw) <= 2 * 1024 * 1024:
        size = len(raw)
        session.ready_batch_inputs[key] = (rows, size)
        session.ready_batch_bytes += size
        while session.ready_batch_bytes > 16 * 1024 * 1024 or len(session.ready_batch_inputs) > 64:
            _, (_, removed) = session.ready_batch_inputs.popitem(last=False)
            session.ready_batch_bytes -= removed
    return rows


def ready_candidate_proof(root, candidate_commit, candidate_path, table, batch_path):
    """Replay the existing one-add batch origin and exact published Ready."""
    snapshot, pin, sha = binding(batch_path)
    parent = git_text(root, "rev-parse", candidate_commit + "^")
    # Keep the distinct per-candidate historical file integrity gate. Reusing
    # an earlier batch origin without this check could hide an intervening edit.
    origin, before = immutable_origin(root, parent, batch_path)
    when, original, order, ready = _ready_batch_authority(
        root, origin, before, batch_path, snapshot, pin, sha)
    appid, title = table["steam_appid"], table["title"]
    if ready.get("items", {}).get(appid) == title:
        publication = {}
    else:
        if original is None:
            original, order = view(root, pin)
        publication = original_publication_issuance(root, pin, before, original, order, when)
    if ((ready.get("items", {}).get(appid) != title
             and publication.get("items", {}).get(appid) != title)
            or candidate_path != Path(canonical.candidate_path(appid, snapshot))):
        raise ValueError("Missing exact originally issued batch identity")
    # Exact per-App row identity, including duplicate detection, stays mandatory.
    rows = _original_batch_rows(root, origin, batch_path, sha)
    if rows.get(appid, []) != [table]:
        raise ValueError("Original batch row does not match canonical candidate")
    if ready.get("items", {}).get(appid) == title:
        return {"kind": "ready_batch", "pin": pin, "ready_commit": ready["ready_commit"],
                "issued_at_utc": ready["issued_at_utc"], "batch_path": batch_path}
    return {"kind": "committed_original_batch", "pin": pin,
            "issued_at_utc": publication["issued_at_utc"], "batch_path": batch_path}


def candidate_state(root, path, table, snapshot):
    candidate = root / path
    receipt = root / canonical.RECEIPTS / path.name
    if not candidate.exists() and not candidate.is_symlink():
        if receipt.exists() or receipt.is_symlink():
            return "collision", None
        return "new", None
    if candidate.is_symlink() or not candidate.is_file():
        return "collision", None
    raw = candidate.read_bytes()
    try:
        if strict_json(raw) != table:
            return "collision", None
    except (ValueError, TypeError):
        return "collision", None
    sha = digest(raw)
    if receipt.exists() or receipt.is_symlink():
        if receipt.is_symlink() or not receipt.is_file():
            return "collision", None
        try:
            doc = strict_json(receipt.read_bytes())
            if not isinstance(doc, dict):
                return "collision", None
        except (ValueError, TypeError):
            return "collision", None
        if (doc.get("status") != "github_canonical_writer_published" or
            doc.get("appid") != table["steam_appid"] or doc.get("snapshot_id") != snapshot or
            doc.get("candidate_sha256") != sha):
            return "collision", None
        return "accepted", sha
    return "existing", sha


def stage(root):
    if git_text(root, "status", "--porcelain", "--untracked-files=all"):
        raise ValueError("Batch import requires clean trusted main checkout")
    if not authorized():
        return {"active": False, "rows": []}
    base = git_text(root, "rev-parse", "HEAD")
    path, origin, parent, when = event_path(root, base)
    snapshot, pin, sha = binding(path)
    if pin not in git_text(root, "rev-list", "--first-parent", parent).splitlines():
        raise ValueError("START pin is not in pre-publication main first-parent history")
    raw = at(root, base, path)
    lines = checked_rows(raw, sha)
    final = outcome_path(path)
    if file_exists(root, base, final):
        previous_occupancy(root, base, base, snapshot, only=path)
        return {"active": True, "already_terminal": True, "batch_path": path, "rows": []}
    original, order = view(root, pin)
    if original["snapshot_id"] != snapshot:
        raise ValueError("Batch snapshot differs from pinned GitHub assignment")
    current, current_order = view(root, base)
    # Pin exclusions reflect the START gate. Earlier batch submissions after
    # START are also checked separately, without granting new worker scope.
    prior = previous_occupancy(root, pin, pin, snapshot)
    earlier = previous_occupancy(root, parent, base, snapshot, skip=path)
    pre_tickets, all_tickets = issue_ids(snapshot, original["prepared_for_date"], when)
    # Owner must not run overlapping Dossier workers. Any observed conflicting
    # tickets remain with their original transport, never overwritten.
    excluded = slot_ids(root, pin, snapshot) | prior | pre_tickets
    rows = []
    # Resolve at most once for this authenticated batch, not once per row.
    original_ready = original_ready_issuance(root, pin, parent, original, order, when)
    original_publication = original_publication_issuance(root, pin, parent, original, order, when)
    for row, table in select_rows(lines, order, excluded):
        if table is None:
            rows.append(row)
            continue
        appid = row["assigned_appid"]
        candidate = canonical.INBOX / ("App_" + appid + "--" + snapshot + ".json")
        row["path"] = candidate.as_posix()
        state, candidate_sha = candidate_state(root, candidate, table, snapshot)
        if state == "collision":
            rows.append({**row, "state": "rejected_collision", "reason": "Existing immutable candidate differs"})
            continue
        if state in {"accepted", "existing"}:
            rows.append({**row, "state": state, "candidate_sha256": candidate_sha})
            continue
        if appid in earlier or appid in all_tickets:
            rows.append({**row, "state": "duplicate_ticket", "reason": "Earlier durable submission exists"})
            continue
        if (current_order.get(appid) != table["title"]
                and not (current["snapshot_id"] != snapshot and canonical.retired_bundle_only_assignment(
                    original, current, appid, table["title"]))):
            if (original_ready.get("items", {}).get(appid) != table["title"]
                    and original_publication.get("items", {}).get(appid) != table["title"]):
                rows.append({**row, "state": "excluded_current_scope", "reason": "No current eligibility or exact durable original issuance"})
                continue
            # A positively issued original plan is not cancelled by a changed
            # projection. Keep the existing canonical snapshot/identity gate.
            # If it cannot reconcile, defer, never terminally discard the row.
        proved_ready = (original_ready.get("items", {}).get(appid) == table["title"]
                        or original_publication.get("items", {}).get(appid) == table["title"])
        try:
            if proved_ready:
                canonical._assignment(original, appid, table["title"])
            elif current["snapshot_id"] != snapshot:
                canonical.historical_assignment(root, current_commit=base, prior_commit=parent,
                    snapshot=snapshot, appid=appid, title=table["title"], when=when)
                canonical._same_assignment(original, current, appid, table["title"])
            else:
                canonical._assignment(current, appid, table["title"])
        except canonical.IncompatibleSnapshot as exc:
            rows.append({**row, "state": "deferred", "reason": str(exc)})
            continue
        canonical._exclusive_write(root / candidate, table)
        candidate_sha = digest((root / candidate).read_bytes())
        git(root, "add", "--", candidate.as_posix())
        if git_text(root, "diff", "--cached", "--name-status") != "A\t" + candidate.as_posix():
            raise ValueError("Refusing non-single-add candidate commit")
        args = ["commit", "-m", "data(v3): queue independent App " + appid]
        if proved_ready:
            args += ["-m", "Dossier-V3-batch: " + path]
        git(root, *args)
        rows.append({**row, "state": "staged", "candidate_sha256": candidate_sha})
    return {"active": True, "batch_path": path, "batch_sha256": sha,
            "snapshot_id": snapshot, "origin": origin, "rows": rows}


def finalize(root, plan, writer):
    if not plan.get("active") or plan.get("already_terminal"):
        return plan
    path = plan["batch_path"]
    snapshot, _, sha = binding(path)
    if sha != plan["batch_sha256"] or snapshot != plan["snapshot_id"]:
        raise ValueError("Plan binding mismatch")
    base = git_text(root, "rev-parse", "HEAD")
    if digest(at(root, base, path)) != sha:
        raise ValueError("Batch changed before finalization")
    rejected = {x["path"]: x.get("reason", "Canonical validation rejected")
                for x in writer.get("rejected", []) if isinstance(x, dict) and "path" in x}
    rows = []
    for row in plan["rows"]:
        row = dict(row)
        if row["state"] in {"staged", "existing", "accepted"}:
            candidate = Path(row["path"])
            receipt = canonical.RECEIPTS / candidate.name
            if file_exists(root, base, receipt):
                doc = strict_json(at(root, base, receipt))
                actual_sha = digest(at(root, base, candidate))
                if (doc.get("status") == "github_canonical_writer_published" and
                    doc.get("appid") == row["assigned_appid"] and doc.get("snapshot_id") == snapshot and
                    doc.get("candidate_sha256") == row["candidate_sha256"] == actual_sha):
                    row.update(state="accepted", receipt=receipt.as_posix())
                else:
                    row.update(state="pending", reason="Canonical receipt identity or bytes mismatch")
            elif row["path"] in rejected and not rejected[row["path"]].startswith("V3 incompatible snapshot:"):
                row.update(state="rejected_canonical", reason=rejected[row["path"]])
            else:
                row.update(state="pending", reason=rejected.get(row["path"], "Canonical receipt not observed"))
        rows.append(row)
    result = {"schema": REPORT_SCHEMA, "batch_path": path, "batch_sha256": sha,
              "snapshot_id": snapshot, "origin": plan["origin"], "rows": rows}
    if not all(x["state"] in TERMINAL for x in rows):
        result["pending"] = True
        return result
    final = outcome_path(path)
    if file_exists(root, base, final):
        if strict_json(at(root, base, final)) != result:
            raise ValueError("Existing terminal report differs")
        return result
    canonical._exclusive_write(root / final, result)
    git(root, "add", "--", final.as_posix())
    if git_text(root, "diff", "--cached", "--name-status") != "A\t" + final.as_posix():
        raise ValueError("Refusing non-single-add terminal outcome commit")
    git(root, "commit", "-m", "data(v3): record terminal batch transport outcomes")
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["stage", "finalize"])
    parser.add_argument("--plan")
    parser.add_argument("--writer")
    args = parser.parse_args()
    if args.command == "stage":
        result = stage(ROOT)
    else:
        if not authorized():
            raise ValueError("Batch authority inactive")
        result = finalize(ROOT, strict_json(Path(args.plan).read_bytes()),
                          strict_json(Path(args.writer).read_bytes()))
    print(json.dumps(result, ensure_ascii=False))
    return 2 if result.get("pending") else 0


if __name__ == "__main__":
    sys.exit(main())

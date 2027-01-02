"""Read-only, provisional Deep Lite publication authority.

This does not create current work, consume attempts, seed calibration, or write
state. Only the canonical state and its committed ingest receipts can establish
historical authority. The caller must supply the exact current product identity.
"""
from __future__ import annotations

from collections import OrderedDict, defaultdict, namedtuple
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
    # The existing snapshot scope already binds its HEAD and refuses a
    # changed/broken reader at exit. Only exact immutable Git inputs may be
    # reused; never cache a current result, mutable work, or negative proof.
    from dossier_v3_canonical import _read_session, _git_bytes, _is_ancestor
    exact = lambda rev: bool(re.fullmatch(r"[0-9a-f]{40}\^?", rev))
    revision = None
    if len(args) == 2 and args[0] == "show" and ":" in args[1]:
        rev, path = args[1].split(":", 1)
        if exact(rev) and re.fullmatch(r"data/[A-Za-z0-9_./-]+", path):
            if _read_session(ROOT) is not None:
                try:
                    return _git_bytes(ROOT, rev, path)
                except ValueError:
                    pass  # Keep Git's original error/type for a missing object.
    elif len(args) == 2 and args[0] == "rev-parse" and exact(args[1]):
        revision = args[1]
    elif len(args) == 4 and args[:2] == ("show", "-s") and args[2] in (
            "--format=%ae", "--format=%s", "--format=%cI") and exact(args[3]):
        revision = args[3]
    elif (len(args) == 6 and args[:3] == ("ls-tree", "-r", "--name-only")
          and exact(args[3]) and args[4] == "--"):
        revision = args[3]
    elif (args and args[0] == "log" and len(args) >= 5 and args[-2] == "--"
          and exact(args[-3]) and all(arg.startswith("-") for arg in args[1:-3])):
        revision = args[-3]
    elif len(args) == 4 and args[:2] == ("merge-base", "--is-ancestor") and all(
            exact(rev) for rev in args[2:]):
        if _read_session(ROOT) is not None:
            older, newer = (rev if not rev.endswith("^") else
                            _git("rev-parse", rev).decode().strip() for rev in args[2:])
            if _is_ancestor(ROOT, older, newer):
                return b""
    if revision is not None:
        session = _read_session(ROOT)
        if session is not None:
            if args in session.history:
                session.history.move_to_end(args)
                return session.history[args]
            raw = subprocess.check_output(["git", "-C", str(ROOT), *args], stderr=subprocess.DEVNULL)
            if len(raw) <= 64 * 1024:
                session.history[args] = raw
                while len(session.history) > 2048:
                    session.history.popitem(last=False)
            return raw
    return subprocess.check_output(
        ["git", "-C", str(ROOT), *args], stderr=subprocess.DEVNULL
    )


def _committed_json(commit, path):
    # Reuse the existing projection-scoped Git object reader for exact
    # immutable SHA/path pairs. The reader still requires a committed blob
    # and checks HEAD on scope exit; unusual revision expressions retain
    # the original git-show route.
    from dossier_v3_canonical import _git_bytes
    return json.loads(_git_bytes(ROOT, commit, path))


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


def _receipt_state_reader():
    """Only one receipt traversal may reuse decoded exact committed states.

    Adjacent canonical receipt transactions commonly have a parent state
    identical to the next older receipt's state, even across intervening
    non-state commits. Re-read Git authority for each commit/path; memoize
    only decoding identical bytes. No result or caller-owned state is cached.
    """
    from dossier_v3_canonical import _git_bytes
    cache = OrderedDict()
    retained = 0
    budget = 32 * 1024 * 1024

    def read(commit):
        nonlocal retained
        raw = _git_bytes(ROOT, commit, STATE_PATH)
        if len(raw) > budget:
            return json.loads(raw)
        if raw not in cache:
            cache[raw] = json.loads(raw)
            retained += len(raw)
            while retained > budget or len(cache) > 2:
                discarded, _ = cache.popitem(last=False)
                retained -= len(discarded)
        else:
            cache.move_to_end(raw)
        return cache[raw]

    return read


@lru_cache(maxsize=2)
def _accepted_receipts(head, state_digest):
    """Bind immutable state entries to the GitHub canonical writer transaction.

    The inbox is routinely deleted or quarantined after ingest. The committed
    state plus the matching accepted report is the durable acceptance authority,
    never the presence of a candidate file. Require unchanged state bytes.
    """
    read_state = _receipt_state_reader()
    current = read_state(head)
    if deep_lite.sha256(current) != state_digest:
        return {}
    wanted = current.get("entries") or {}
    verified = {}
    # Obtain immutable first-parent metadata in one traversal instead of two
    # subprocesses per commit. Check the same author, message and first-parent
    # absence of each exact state row. Read historical states only if the
    # matching accepted report can still contribute a wanted receipt.
    commits = _git("log", "--first-parent", "--format=%H%x00%ae%x00%s%x00%P",
                   head, "--", STATE_PATH)
    for line in commits.decode().splitlines():
        fields = line.split("\0")
        if len(fields) != 4:
            continue
        commit, author, message, parents = fields
        if (author != "steam-kz-bot@users.noreply.github.com"
                or message != "data(deep-lite): ingest independent exact-bound one-pass results"):
            continue
        parent = parents.split()[0] if parents.split() else None
        if not parent:
            continue
        try:
            report = _committed_json(commit, REPORT_PATH)
            candidates = [row for row in report.get("accepted") or []
                          if isinstance(row, dict) and isinstance(row.get("item_id"), str)
                          and row["item_id"] in wanted and row["item_id"] not in verified]
            if not candidates:
                continue
            doc = read_state(commit)
            try:
                prior = read_state(parent)
            except (ValueError, subprocess.CalledProcessError):
                if STATE_PATH in _git("ls-tree", "-r", "--name-only", parent, "--", STATE_PATH).decode().splitlines():
                    continue
                prior = {"entries": {}}
        except (ValueError, KeyError, TypeError, AttributeError, OSError, subprocess.CalledProcessError):
            continue
        for row in candidates:
            key = row["item_id"]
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
def _original_dossier_binding(head, path, digest, appid, title, accepted_at, *, historical=False, historical_ref=None):
    """Original accepted evidence, evaluated at the original authorized clock.

    Immutable V3 paths still require today's exact file and receipt. Only the
    mutable legacy canonical store may use the explicitly proved original pin.
    """
    relative = Path(path)
    root = ROOT.resolve()
    local = (root / relative).resolve()
    if relative.is_absolute() or ".." in relative.parts:
        raise ValueError("unsafe original Dossier path")
    legacy = relative.as_posix() == f"data/cache/taste_steam_review_dossiers/App_{appid}.json"
    historical_ref = historical_ref if legacy else None
    if historical_ref is not None:
        from taste_steam_review_dossier_strict import historical_legacy_blob
        _git("merge-base", "--is-ancestor", historical_ref, head)
        raw = historical_legacy_blob(root, historical_ref, relative)
    else:
        if root not in local.parents or not local.is_file() or (root / relative).is_symlink():
            raise ValueError("original Dossier missing/unsafe")
        raw = local.read_bytes()
        from dossier_v3_canonical import _git_bytes
        if _git_bytes(ROOT, head, path) != raw:
            raise ValueError("original Dossier not exact committed bytes")
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError("original Dossier digest mismatch")
    doc = json.loads(raw)
    if str(doc.get("appid")) != appid or doc.get("title") != title:
        raise ValueError("original Dossier identity mismatch")
    record = {"path": path, "content_sha256": digest, "doc": doc}
    when = deep_lite.utc(accepted_at)
    if historical:
        when = deep_lite.dossier_validation_time(doc, when, historical=True)
    if doc.get("schema") == "DOSSIER-V3-CANONICAL-V1":
        from dossier_v3_canonical import inspect_accepted
        return inspect_accepted(record, repo_root=root, now=when,
                                expected_appid=appid, expected_title=title, stage="deep")["binding"]
    from taste_steam_review_dossier_strict import inspect_accepted_legacy
    return inspect_accepted_legacy(record, repo_root=root, now=when,
                                    expected_appid=appid, expected_title=title,
                                    **({"historical_ref": historical_ref} if historical_ref is not None else {}))


def _original_dossier_valid(*args, **kwargs):
    try:
        _original_dossier_binding(*args, **kwargs)
        return True
    except (ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError):
        return False


def _original_dossier_pin(receipt, original_work):
    """The already verified original reservation, or canonical acceptance parent."""
    if original_work.get("reserved_batch"):
        return original_work["reserved_batch"]["source_pin"]
    return _git("rev-parse", receipt + "^").decode().strip()


def _accepted_dossier_valid(head, receipt, entry, original_work, original):
    if original_work.get("reserved_batch"):
        # Every reserved receipt (including ordinary and sale-inflight intake)
        # owes its Dossier authority to the immutable original issuance.
        proof = _accepted_reserved_issuance(receipt, entry, original_work, original)
        return proof is not None
    historical = deep_lite.historical_dossier_authorized(original_work, original)
    marker = entry.get("reserved_history_acceptance") or {}
    when = marker.get("issued_at_utc", entry["accepted_at_utc"])
    args = (head, entry["dossier_path"], entry["dossier_content_sha256"],
            entry["appid"], entry["title"], when)
    if _original_dossier_valid(*args, historical=historical):
        return True
    if entry["dossier_path"] != f"data/cache/taste_steam_review_dossiers/App_{entry['appid']}.json":
        return False
    if marker:
        pins = [marker["original_work_commit"]]
    else:
        # Legacy work may have been produced together with the original
        # reservation; the acceptance parent is exact original evidence too.
        pins = [_git("rev-parse", receipt + "^").decode().strip(),
                _original_dossier_pin(receipt, original_work)]
    return any(_original_dossier_valid(*args, historical=historical, historical_ref=pin)
               for pin in dict.fromkeys(pins))


@deep_lite.read_only_git_snapshot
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
        if not receipt:
            continue
        args = (head, entry["dossier_path"], entry["dossier_content_sha256"],
                appid, entry["title"], entry["accepted_at_utc"])
        valid = not entry.get("reserved_history_acceptance") and _original_dossier_valid(*args)
        if not valid:
            try:
                work, _ = _original_manual_work(receipt, entry["source_path"])
                candidates = [i for i in work["items"] if i.get("item_id") == entry["item_id"]]
                if len(candidates) == 1:
                    candidate = candidates[0]
                    if entry.get("reserved_history_acceptance") and not _verify_reserved_history(
                            receipt, entry, work, candidate):
                        continue
                    valid = _accepted_dossier_valid(head, receipt, entry, work, candidate)
            except (ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError):
                pass
        if valid:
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


# Current reconciliation is separate from provisional publication. Cache only
# immutable Git inputs by exact acceptance commit/batch, never mutable verdicts.
@lru_cache(maxsize=96)
def _acceptance_work(commit):
    work = deep_lite.expand_work(_committed_json(commit + "^", "data/production/pre_ai/deep_lite_work.json"))
    manifest = work.get("manual_manifest_id")
    material = {k: v for k, v in work.items()
                if k not in ("manual_manifest_id", "manual_submission_path")}
    if (work.get("active") is not True or work.get("mode") != "production_active"
            or not isinstance(manifest, str) or not HASH.fullmatch(manifest)
            or deep_lite.sha256(material) != manifest
            or work.get("manual_submission_path") !=
                f"data/ai_inbox/deep_lite/results/batch_{manifest}.json"):
        raise ValueError("unproved acceptance work")
    return work


def _historical_manual_candidate(candidate, manifest, path):
    """Same exact contract and expanded self-hash as the transport resolver."""
    if (not isinstance(candidate, dict) or candidate.get("manual_manifest_id") != manifest
            or candidate.get("contract") != deep_lite.WORK_CONTRACT
            or candidate.get("schema_version") != 1
            or candidate.get("active") is not True
            or candidate.get("mode") != "production_active"
            or candidate.get("manual_submission_path") != path):
        return None
    try:
        candidate = deep_lite.expand_work(candidate)
        material = {k: v for k, v in candidate.items()
                    if k not in ("manual_manifest_id", "manual_submission_path")}
        return candidate if deep_lite.sha256(material) == manifest else None
    except (ValueError, KeyError, TypeError):
        return None


def _nearby_original_manual_work(commit, path, batch):
    """Prove the exact create-only batch and preceding first-parent work.

    The transport resolver uses an unrestricted Git pickaxe search (-S),
    decompressing/diffing the entire history of large work manifests. Most
    accepted batches are submitted against the immediately preceding work or
    one of its recent versions. A self-hashed exact version on the same
    first-parent ancestry is equivalent evidence. Bound the cheap search and
    retain the original resolver for misses; never substitute current work.
    """
    if not isinstance(batch, dict):
        return None
    manifest = batch.get("manifest_id")
    if (not isinstance(manifest, str) or not HASH.fullmatch(manifest)
            or path != f"data/ai_inbox/deep_lite/results/batch_{manifest}.json"):
        return None
    origin = _git("log", "--first-parent", "--diff-filter=A", "-1", "--format=%H",
                  "HEAD", "--", path).decode().strip()
    if not re.fullmatch(r"[a-f0-9]{40}", origin):
        return None
    if _committed_json(origin, path) != batch:
        return None
    # Acceptance must descend from the original submission; the historical
    # work is read strictly before that submission, never from its own commit.
    _git("merge-base", "--is-ancestor", origin, commit + "^")
    parent = _git("rev-parse", origin + "^").decode().strip()
    work_path = "data/production/pre_ai/deep_lite_work.json"
    revisions = [parent]
    # The first parent itself proves the common case without walking history.
    # Older submitted manifests can still be valid when the queue repinned.
    for phase in range(2):
        for revision in revisions:
            try:
                candidate = _committed_json(revision, work_path)
                verified = _historical_manual_candidate(candidate, manifest, path)
                if verified is not None:
                    return verified
            except (ValueError, KeyError, TypeError, subprocess.CalledProcessError):
                continue
        if phase == 0:
            # Common legacy submissions already proved their exact parent
            # above. Only a miss needs the reserved-file lookup.
            from deep_lite_reserved_batches import committed_reserved_work
            reserved = committed_reserved_work(lambda *args: _git(*args).decode(), origin, manifest, path)
            if reserved is not None:
                return reserved[0]
            revisions = _git("log", "--first-parent", "-n", "32", "--format=%H",
                             parent, "--", work_path).decode().splitlines()
            revisions = [revision for revision in revisions if revision != parent]
    return None


@lru_cache(maxsize=96)
def _original_manual_work(commit, path):
    from ingest_deep_lite import committed_manual_work
    if not SOURCE.fullmatch(path) or not Path(path).name.startswith("batch_"):
        raise ValueError("not a canonical manual batch")
    batch = _committed_json(commit + "^", path)
    try:
        work = _nearby_original_manual_work(commit, path, batch)
    except (ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError):
        work = None
    if work is None:
        # Keep the existing transport proof for older or unusual ancestry.
        work = committed_manual_work(path, batch)
    if not work:
        raise ValueError("unproved original manual work")
    return work, batch


def current_reuse_context():
    """Use committed state even during an in-memory ingest transaction."""
    try:
        head = _git("rev-parse", "HEAD").decode().strip()
        committed = _committed_json(head, STATE_PATH)
        receipts = _accepted_receipts(head, deep_lite.sha256(committed))
        return head, committed.get("entries") or {}, receipts
    except (ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError):
        return None


def _verified_profile(work):
    from progressive_pass1 import validate_profile_pin, profile_semantic_identity
    pin = validate_profile_pin(work.get("profile_pin"))
    identity = profile_semantic_identity(pin)
    bindings = work.get("semantic_bindings") or {}
    if (bindings.get("profile_semantic_sha256") != identity["profile_semantic_sha256"]
            or bindings.get("profile_blob_sha") != identity["blob_sha"]
            or bindings.get("profile_content_sha256") != identity["content_sha256"]
            or not all(isinstance(bindings.get(k), str) and bindings[k] for k in (
                "taste_model_version", "taste_semantics_sha256", "candidate_context_contract_blob_sha"))):
        raise ValueError("unproved semantic profile binding")
    return identity


def compatible_current_evidence(entry, current_item, current_work, context, *, sale_source=None, historical_reuse=False):
    """Prove a provenance-only repin of an already accepted definitive result.

    Original acceptance, batch, work, context, Dossier and ordinal score are
    unchanged. A different work/authorization/receipt/content is not a repin.
    No transport, result, state, score or attempt is rewritten.
    """
    if context is None:
        return None
    try:
        head, committed, receipts = context
        key = entry["item_id"] if sale_source is not None or historical_reuse else current_item["item_id"]
        commit = receipts.get(key)
        if (not commit or committed.get(key) != entry or not _valid_shape(key, entry)
                or entry["fit_status"] not in DEFINITIVE):
            return None
        if not historical_reuse and sale_source is None and any(entry.get(k) != current_item.get(k)
               for k in deep_lite.IDENTITY_FIELDS if k != "profile_pin_sha256"):
            return None
        original_work, batch = _original_manual_work(commit, entry["source_path"])
        original_items = [i for i in original_work["items"] if i.get("item_id") == key]
        if len(original_items) != 1:
            return None
        original = original_items[0]
        if entry.get("reserved_history_acceptance"):
            if not _verify_reserved_history(commit, entry, original_work, original):
                return None
            old_work, old = original_work, original
        elif entry.get("sale_inflight_acceptance") or entry.get("bundle_inflight_acceptance"):
            if sale_source is None or not _verify_inflight_acceptance(
                    commit, entry, original_work, original, sale_source):
                return None
            old_work, old = original_work, original
        elif entry.get("bundle_historical_acceptance"):
            # A retired original reservation is independent of the current
            # broad work at acceptance. Reprove the exact original manifest.
            from deep_lite_reserved_batches import reservation_path
            marker = entry["bundle_historical_acceptance"]
            origin = marker.get("original_work_commit")
            if (marker.get("contract") != "DEEP-LITE-BUNDLE-HISTORICAL-V1"
                    or marker.get("original_manifest_id") != original_work["manual_manifest_id"]
                    or not isinstance(origin, str) or not re.fullmatch(r"[a-f0-9]{40}", origin)
                    or original["appid"] not in (original_work.get("bundle_analysis_scope") or {}).get("private_appids", [])
                    or deep_lite.expand_work(_committed_json(origin, reservation_path(original_work))) != original_work):
                return None
            _git("merge-base", "--is-ancestor", origin, commit + "^")
            old_work, old = original_work, original
        else:
            old_work = _acceptance_work(commit)
            if _verified_profile(old_work) != _verified_profile(original_work):
                return None
            old_items = [i for i in old_work["items"] if i.get("item_id") == key]
            if len(old_items) != 1:
                return None
            old = old_items[0]
        if not historical_reuse and sale_source is None and _verified_profile(old_work) != _verified_profile(current_work):
            return None
        if (any(entry.get(k) != old.get(k) for k in deep_lite.IDENTITY_FIELDS)
                or entry["title"] != old["title"]
                or not deep_lite._same_manual_input(original, old, original_work, old_work)):
            return None
        changed = _verified_profile(old_work) != _verified_profile(current_work)
        if historical_reuse:
            # This is read-only historical selection, not a new submission.
            # Prove both exact game identities and retain original work/score
            # provenance. A refreshed Dossier or derived IDs are not evidence
            # that the accepted original row changed.
            if (not exact_game_item(original) or not exact_game_item(current_item)
                    or original["appid"] != current_item["appid"]
                    or original["title"] != current_item["title"]
                    or sale_source is None
                    or deep_lite._lite_item(sale_source) != current_item):
                return None
            # An incompatible model/semantic contract is not an ordinary
            # profile edit or Dossier refresh. Preserve this genuine guard.
            for field in ("taste_model_version", "taste_semantics_sha256",
                          "candidate_context_contract_blob_sha"):
                if old_work["semantic_bindings"].get(field) != current_work["semantic_bindings"].get(field):
                    return None
            same_input = True
        elif sale_source is None or not changed:
            same_input = deep_lite._same_manual_input(old, current_item, old_work, current_work)
        else:
            same_input = profile_only_input(old, current_item, old_work, current_work, sale_source)
        if not same_input:
            return None
        # The source batch is the original comparison authority, including
        # anchor drift allowed at ingest. Check the original qualitative row,
        # exact anchor interval, and original provenance if it was rebound.
        if entry.get("source_manifest_id") is not None:
            if (entry["source_manifest_id"] != original_work["manual_manifest_id"]
                    or entry.get("source_profile_pin_sha256") != original["profile_pin_sha256"]):
                return None
        elif (entry.get("source_profile_pin_sha256") is not None
              or original["profile_pin_sha256"] != entry["profile_pin_sha256"]):
            return None
        rows = [r for r in batch["ranked_games"] if isinstance(r, dict)
                and str(r.get("appid")) == entry["appid"]]
        if len(rows) != 1:
            return None
        row = rows[0]
        if any(row.get(k) != entry.get(k) for k in
               (*deep_lite.SECTIONS, "placement_reason", "fit_status")):
            return None
        span = [row.get("higher_anchor_id"), row.get("lower_anchor_id")]
        if entry["fit_status"] == "fit":
            if span != entry["anchor_span"]:
                return None
        elif span != [None, None]:
            return None
        result = {
            "contract": deep_lite.CONTRACT, "schema_version": 1,
            **{name: original[name] for name in deep_lite.IDENTITY_FIELDS},
            **{name: row[name] for name in (*deep_lite.SECTIONS, "placement_reason", "fit_status")},
            "relative_placement": {"higher_anchor_id": span[0], "lower_anchor_id": span[1]},
        }
        deep_lite.validate_result(result, original)
        if entry["fit_status"] == "fit":
            levels = {a["anchor_id"]: a["fit_points"] for a in original["reference_anchors"]}
            hi = 56.0 if span[0] is None else levels[span[0]]
            lo = 0.0 if span[1] is None else levels[span[1]]
            if not lo < entry["fit_points"] < hi:
                return None
        if not _accepted_dossier_valid(head, commit, entry, original_work, original):
            return None
        return {
            "contract": ("DEEP-LITE-SALE-EPISODE-V1" if changed
                         else "DEEP-LITE-CURRENT-EQUIVALENCE-V1"),
            "acceptance_commit": commit,
            "original_manifest_id": original_work["manual_manifest_id"],
            "accepted_item_id": key,
            "accepted_profile_pin_sha256": entry["profile_pin_sha256"],
            "current_profile_pin_sha256": current_item["profile_pin_sha256"],
            "profile_semantic_sha256": entry["profile_semantic_sha256"],
            "current_work_id": current_item["work_id"],
            "current_authorization_id": current_item["authorization_id"],
            "dossier_content_sha256": entry["dossier_content_sha256"],
            **({"original_dossier_path": entry["dossier_path"],
                "original_semantic_generation_id": original["semantic_generation_id"],
                "original_private_bundle": entry["appid"] in
                    (original_work.get("bundle_analysis_scope") or {}).get("private_appids", []),
                "accepted_at_utc": entry["accepted_at_utc"]} if historical_reuse else {}),
        }
    except (ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError):
        return None

# App episode boundaries use the known end of exact App Store discount observations.
# Package-only evidence stays separate. This is an operational boundary, not
# proof of a whole-App price interruption. No network or writer.
STORE_SNAPSHOT_PATH = "data/production/pre_ai/store_snapshot.json"
SALE_LOOKBACK_DAYS = 180


def exact_game_item(item):
    appid = item.get("appid")
    return (isinstance(appid, str) and appid.isdigit()
            and item.get("family_id") == "game:" + appid
            and item.get("taste_subject_key") == "App_" + appid
            and (item.get("semantic_input") or {}).get("semantic_condition", {}).get("base_appids") == [appid])


def _sale_snapshot(doc):
    from discovery_freshness import require_store_snapshot_freshness
    if (not isinstance(doc, dict) or doc.get("schema_version") != 3
            or doc.get("purpose") != "pre_ai_current_store_snapshot"
            or doc.get("status") != "complete"
            or doc.get("classification_complete") is not True):
        raise ValueError("unproved Store sale observation")
    require_store_snapshot_freshness(doc)
    active, inactive = doc["entries"], doc["inactive_entries"]
    if (not isinstance(active, dict) or not isinstance(inactive, dict)
            or set(active) & set(inactive)
            or len(active) != doc.get("entry_count")
            or len(active) + len(inactive) != doc.get("source_item_count")
            or doc.get("classified_source_candidate_count") != doc.get("source_item_count")):
        raise ValueError("incomplete Store sale classification")
    return deep_lite.utc(doc["observed_at_utc"])


def _sale_fact(doc, appid, *, observed=None):
    key = "App_" + appid
    observed = observed if observed is not None else _sale_snapshot(doc)
    active = doc["entries"].get(key)
    inactive = doc["inactive_entries"].get(key)
    row = active if active is not None else inactive
    if (not isinstance(row, dict) or row.get("key") != key
            or str(row.get("appid")) != appid):
        return ("unknown", observed, None)
    if active is not None:
        pct, price = row.get("discount_percent"), row.get("final_kzt")
        end = deep_lite.utc(row["discount_end_utc"]) if row.get("discount_end_utc") else None
        if (type(pct) in (int, float) and 0 < pct <= 100
                and type(price) in (int, float) and price > 0
                and (end is None or end > observed)):
            return ("active", observed, end)
    # A missing selected option can also mean unavailable price data; it is
    # not explicit zero-discount evidence. The collector retains no raw options.
    elif (row.get("reason") == "observed_option_is_not_an_active_paid_discount"
            and row.get("observed_discount_percent") == 0
            and type(row.get("observed_final_kzt")) in (int, float)
            and row["observed_final_kzt"] > 0):
        return ("no_sale", observed, None)
    elif (row.get("reason") == "observed_option_outside_paid_50_percent_4500_kzt_scope"
            and type(row.get("observed_discount_percent")) in (int, float)
            and 0 < row["observed_discount_percent"] <= 100
            and type(row.get("observed_final_kzt")) in (int, float)
            and row["observed_final_kzt"] > 0):
        # A lower discount or higher price still proves an App discount.
        return ("active", observed, None)
    # An expired selected option is not a current active observation.
    return ("unknown", observed, None)


@lru_cache(maxsize=96)
def _archive_sale_observation(commit):
    # The log yields exact immutable commits. Fully validate each observation
    # once, then retain only fields read by _sale_fact. Overlapping historical
    # receipt replays otherwise decode the same large Store snapshots many times.
    if not re.fullmatch(r"[a-f0-9]{40}", commit):
        raise ValueError("sale archive requires immutable commit")
    doc = _committed_json(commit, STORE_SNAPSHOT_PATH)
    stamp = _sale_snapshot(doc)
    fields = ("key", "appid", "discount_percent", "final_kzt", "discount_end_utc",
              "reason", "observed_discount_percent", "observed_final_kzt")
    projected = {
        section: {key: ({k: row[k] for k in fields if k in row}
                        if isinstance(row, dict) else row)
                  for key, row in doc[section].items()}
        for section in ("entries", "inactive_entries")
    }
    return stamp, projected


@lru_cache(maxsize=2)
def _sale_archive(head, since):
    # Git approxidate fills a date-only --since with the machine's current
    # time of day. A historical archive must never depend on the replay clock.
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", since):
        since += "T00:00:00+00:00"
    commits = _git("log", "--first-parent", "--format=%H", "--since=" + since,
                   head, "--", STORE_SNAPSHOT_PATH).decode().splitlines()
    out = []
    for commit in commits:
        try:
            out.append(_archive_sale_observation(commit))
        except (ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError):
            continue
    return tuple(out)


_ValidatedSaleContext = namedtuple("_ValidatedSaleContext", "current archive at bindings observed")


def sale_episode_context(at, earliest=None):
    """Existing immutable Git history plus the bound current producer snapshot."""
    from datetime import timedelta
    try:
        current = deep_lite.load(ROOT / STORE_SNAPSHOT_PATH)
        observed = _sale_snapshot(current)
        if observed > at or at - observed > timedelta(hours=24):
            return None
        source = current["discovery_source_updated_at_utc"]
        if (deep_lite.load(ROOT / "data/production/manifest.json").get("updated_at_utc") != source
                or deep_lite.load(ROOT / "data/production/shortlist/index.json").get("source_updated_at_utc") != source
                or deep_lite.load(ROOT / "data/production/mailing/index.json").get("source_updated_at_utc") != source):
            return None
        head = _git("rev-parse", "HEAD").decode().strip()
        lower = observed - timedelta(days=SALE_LOOKBACK_DAYS)
        if earliest is not None:
            lower = max(lower, min(earliest, observed))
        since = (lower - timedelta(days=2)).date().isoformat()
        return _ValidatedSaleContext(current, _sale_archive(head, since), at,
                                     _previous_episode_bindings(head), observed)
    except (ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError):
        return None


def _classify_sale_episode_legacy(appid, accepted_at, context):
    """Observed continuity, not an assertion of unobserved intra-day events.

    A confirmed no-sale followed by a current active exact App is a new sale.
    Otherwise protect only the continuously observed positive run containing
    the original acceptance. An unknown gap never opens a new episode.
    """
    from datetime import timedelta
    from zoneinfo import ZoneInfo
    if context is None:
        return {"relation": "unknown", "reason": "current_sale_snapshot_unproved"}
    current, archive, at = context[:3]
    try:
        accepted = deep_lite.utc(accepted_at) if isinstance(accepted_at, str) else accepted_at
        # The canonical producer has checked the complete snapshot once.
        # External/plain tuple fixtures still take the full validation route.
        checked = context.observed if isinstance(context, _ValidatedSaleContext) else None
        current_fact = _sale_fact(current, appid, observed=checked)
        kind, observed, end = current_fact
        if (kind != "active" or observed > at or accepted > at
                or at - observed > timedelta(hours=24) or (end and end <= at)):
            return {"relation": "unknown", "reason": "current_exact_app_sale_unproved"}
        facts = {}
        for stamp, doc in (*archive, (observed, current)):
            fact = _sale_fact(doc, appid, observed=stamp)
            if fact[1] > observed:
                continue
            prior = facts.get(fact[1])
            facts[fact[1]] = fact if prior is None or prior == fact else ("unknown", fact[1], None)
        if facts.get(observed) != current_fact:
            return {"relation": "unknown", "reason": "conflicting_current_sale_observation"}
        ordered = sorted(facts.values(), key=lambda row: row[1])
        no_sales = [row for row in ordered if row[0] == "no_sale" and accepted < row[1] < observed]
        if no_sales:
            last_no_sale = no_sales[-1][1]
            first = next(row[1] for row in ordered
                         if row[0] == "active" and row[1] > last_no_sale)
            return {"relation": "new", "reason": "observed_no_sale_then_active",
                    "episode_id": deep_lite.sha256({"app": "App_" + appid, "first_observed": first.isoformat()}),
                    "boundary_observed_at_utc": last_no_sale.isoformat(),
                    "current_observed_at_utc": observed.isoformat()}
        # Work backwards through the positively observed run. Gaps, incomplete
        # observations and an unobserved crossing of a reported expiry break
        # proof of continuity but do not prove a new sale.
        zone = ZoneInfo("Europe/Samara")
        start = observed
        following = observed
        for status, stamp, expiry in reversed(ordered[:-1]):
            if status != "active":
                break
            if ((following.astimezone(zone).date() - stamp.astimezone(zone).date()).days > 1
                    or (expiry is not None and expiry <= following)):
                break
            start = stamp
            following = stamp
        anchors = [row for row in ordered if row[1] <= accepted]
        if not anchors:
            return {"relation": "unknown", "reason": "no_original_sale_observation"}
        anchor = anchors[-1]
        if (anchor[0] != "active" or anchor[1] < start
                or accepted - anchor[1] > timedelta(hours=24)
                or (anchor[2] is not None and anchor[2] <= accepted)):
            return {"relation": "unknown", "reason": "original_sale_continuity_unproved"}
        return {"relation": "same", "reason": "continuous_observed_app_discount",
                "episode_id": deep_lite.sha256({"app": "App_" + appid, "first_observed": start.isoformat()}),
                "first_observed_at_utc": start.isoformat(),
                "original_observed_at_utc": anchor[1].isoformat(),
                "current_observed_at_utc": observed.isoformat()}
    except (ValueError, KeyError, TypeError, OSError):
        return {"relation": "unknown", "reason": "invalid_sale_evidence"}

def classify_sale_episode(appid, accepted_at, context):
    """Owner-approved boundary: the previous known selected App end only.

    Missing intermediate observations and zero-discount intervals do not
    define an episode. An active known end observed before the prior end
    updates that end; at or after the prior end it opens a new episode.
    """
    from datetime import timedelta
    if context is None:
        return {"relation": "unknown", "reason": "current_sale_snapshot_unproved"}
    current, archive, at = context[:3]
    try:
        accepted = deep_lite.utc(accepted_at) if isinstance(accepted_at, str) else accepted_at
        checked = context.observed if isinstance(context, _ValidatedSaleContext) else None
        current_fact = _sale_fact(current, appid, observed=checked)
        kind, observed, end = current_fact
        if (kind != "active" or observed > at or accepted > at
                or at - observed > timedelta(hours=24) or (end and end <= at)):
            return {"relation": "unknown", "reason": "current_exact_app_sale_unproved"}
        facts = {}
        for stamp, doc in (*archive, (observed, current)):
            fact = _sale_fact(doc, appid, observed=stamp)
            if fact[1] > observed:
                continue
            prior = facts.get(fact[1])
            facts[fact[1]] = fact if prior is None or prior == fact else ("unknown", fact[1], None)
        if facts.get(observed) != current_fact:
            return {"relation": "unknown", "reason": "conflicting_current_sale_observation"}
        # Only known positive end observations supply boundaries. Keep the
        # original acceptance freshness gate; an expired original anchor is
        # not repaired by guessing from a later discount.
        ordered = sorted((row for row in facts.values()
                          if row[0] == "active" and row[2] is not None),
                         key=lambda row: row[1])
        anchors = [row for row in ordered if row[1] <= accepted]
        if not anchors:
            return {"relation": "unknown", "reason": "no_original_sale_observation"}
        anchor = anchors[-1]
        if accepted - anchor[1] > timedelta(hours=24) or anchor[2] <= accepted:
            return {"relation": "unknown", "reason": "original_sale_continuity_unproved"}
        expiry = anchor[2]
        start = anchor[1]
        boundary = None
        for _, stamp, next_end in ordered:
            if stamp <= anchor[1]:
                continue
            if stamp >= expiry:
                boundary = expiry
                start = stamp
            expiry = next_end
        if expiry <= at:
            return {"relation": "unknown", "reason": "current_exact_app_sale_unproved"}
        episode_id = deep_lite.sha256({"app": "App_" + appid, "first_observed": start.isoformat()})
        if boundary is not None:
            return {"relation": "new", "reason": "known_sale_end_then_active",
                    "episode_id": episode_id, "boundary_observed_at_utc": boundary.isoformat(),
                    "current_observed_at_utc": observed.isoformat()}
        return {"relation": "same", "reason": "before_known_sale_end",
                "episode_id": episode_id, "first_observed_at_utc": start.isoformat(),
                "original_observed_at_utc": anchor[1].isoformat(),
                "current_observed_at_utc": observed.isoformat()}
    except (ValueError, KeyError, TypeError, OSError):
        return {"relation": "unknown", "reason": "invalid_sale_evidence"}


def profile_only_input(original, current, old_work, current_work, source_item, *, verify_current_source=True):
    """Prove every non-profile field and rederive both normal authorizations.

    The current full upstream item is already selected through canonical Dossier
    eligibility. The original exact Lite item is from a committed manifest.
    The receipt/score evidence contract must also reproduce its authorization.
    """
    import progressive_pass2
    try:
        if not exact_game_item(original) or not exact_game_item(current):
            return False
        old_profile, new_profile = _verified_profile(old_work), _verified_profile(current_work)
        if old_profile == new_profile:
            return False
        if (old_profile["repository"], old_profile["path"]) != (new_profile["repository"], new_profile["path"]):
            return False
        profile_fields = {"profile_blob_sha", "profile_content_sha256", "profile_semantic_sha256"}
        old_bindings, new_bindings = old_work["semantic_bindings"], current_work["semantic_bindings"]
        if ({k: v for k, v in old_bindings.items() if k not in profile_fields}
                != {k: v for k, v in new_bindings.items() if k not in profile_fields}):
            return False
        derived = {"reference_anchors", "profile_pin_sha256", "profile_semantic_sha256",
                   "semantic_generation_id", "work_id", "authorization_id", "item_id", "submission_path",
                   "refresh_after_item_id"}
        if ({k: v for k, v in original.items() if k not in derived}
                != {k: v for k, v in current.items() if k not in derived}):
            return False
        if source_item.get("work_mode") != "normal_first_pass":
            return False
        current_source = source_item
        if "refresh_after_item_id" in current:
            current_source = {**source_item, "refresh_after_item_id": current["refresh_after_item_id"]}
        if verify_current_source and deep_lite._lite_item(current_source) != {k: v for k, v in current.items() if k != "reference_anchors"}:
            return False
        for item, work, profile in ((original, old_work, old_profile), (current, current_work, new_profile)):
            if (item["profile_pin_sha256"] != work["profile_pin"]["pin_sha256"]
                    or item["profile_semantic_sha256"] != profile["profile_semantic_sha256"]
                    or item["semantic_generation_id"] != deep_lite.sha256(work["semantic_bindings"])):
                return False
            material = {k: item[k] for k in ("semantic_generation_id", "profile_semantic_sha256",
                        "family_id", "taste_subject_key", "appid", "taste_fingerprint",
                        "candidate_context_sha256")}
            if deep_lite.sha256(material) != item["work_id"]:
                return False
            auth = progressive_pass2.authorization_id(
                item, item["dossier_content_sha256"], source_item["dossier_compatibility_binding"],
                work_mode="normal_first_pass",
                score_evidence_contract_value=source_item["score_evidence_contract"])
            if (auth != item["authorization_id"] or deep_lite.item_id(item) != item["item_id"]
                    or item["submission_path"] != f"data/ai_inbox/deep_lite/results/{item['item_id']}.json"):
                return False
        return True
    except (ValueError, KeyError, TypeError, OSError):
        return False

@lru_cache(maxsize=2)
def _previous_episode_bindings(head):
    """Reuse a binding only from the last canonical writer's immutable work.

    The binding supplies a temporal anchor, never semantic authority: caller
    still verifies original accepted receipt and exact non-profile inputs.
    """
    work_path = "data/production/pre_ai/deep_lite_work.json"
    try:
        rev = _git("log", "--first-parent", "-1", "--format=%H", head, "--", work_path).decode().strip()
        if (not rev or _git("show", "-s", "--format=%ae", rev).decode().strip()
                != "steam-kz-bot@users.noreply.github.com"
                or _git("show", "-s", "--format=%s", rev).decode().strip()
                != "data(deep-lite): ingest independent exact-bound one-pass results"):
            return {}
        doc = _committed_json(rev, work_path)
        verified = _historical_manual_candidate(doc, doc.get("manual_manifest_id"),
                                                  doc.get("manual_submission_path"))
        if not verified:
            return {}
        bindings = verified.get("sale_episode_bindings")
        return bindings if isinstance(bindings, dict) else {}
    except (ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError):
        return {}


def _binding_key(appid, stamp):
    return deep_lite.sha256({"contract": "DEEP-LITE-SALE-EPISODE-V1",
                             "app": "App_" + appid, "protected_since": stamp})


def _verified_episode_anchor(entry, binding, at):
    if (isinstance(binding, dict) and binding.get("contract") == "DEEP-LITE-SALE-EPISODE-V1"
            and binding.get("appid") == entry["appid"]
            and binding.get("accepted_item_id") == entry["item_id"]
            and binding.get("accepted_profile_semantic_sha256") == entry["profile_semantic_sha256"]):
        try:
            stamp = deep_lite.utc(binding["protected_since_observed_at_utc"])
            observed = deep_lite.utc(binding["current_observed_at_utc"])
            if (binding["episode_id"] == _binding_key(entry["appid"], stamp.isoformat())
                    and stamp <= observed <= at):
                return stamp
        except (ValueError, KeyError, TypeError):
            pass
    return None


def carried_episode_bindings(current_state, at):
    """Carry only an existing writer-authenticated ordinary observation.

    Scope exit, private reentry and pending ordinary refresh must not erase a
    previously proved temporal anchor. This is original derived manifest
    metadata, not current offer liveness or authority for a new assessment.
    Never mint or update a sale binding from a private result.
    """
    latest = latest_definitive(current_state)
    if not latest:
        return {}
    try:
        head = _git("rev-parse", "HEAD").decode().strip()
        previous = _previous_episode_bindings(head)
        result = {}
        for entry in latest.values():
            key = entry["item_id"]
            binding = previous.get(key)
            if _verified_episode_anchor(entry, binding, at) is not None:
                result[key] = binding
        return result
    except (ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError):
        return {}


def prior_episode_anchor(entry, context):
    """Never infer a new pin from an unverified historical or current row."""
    if context is not None and len(context) > 3:
        stamp = _verified_episode_anchor(entry, context[3].get(entry["item_id"]), context[2])
        if stamp is not None:
            return stamp
    marker = entry.get("reserved_history_acceptance") or {}
    if marker.get("contract") == "DEEP-LITE-RESERVED-HISTORY-V1" and not marker.get("original_private_bundle"):
        try:
            issued = deep_lite.utc(marker["issued_at_utc"])
            if issued <= deep_lite.utc(entry["accepted_at_utc"]):
                return issued
        except (ValueError, KeyError, TypeError):
            pass
    return deep_lite.utc(entry["accepted_at_utc"])


def bind_current_episode(entry, context, relation=None, *, exact_profile=False, ordinary_baseline=False):
    """Pin an accepted result to an observed current sale without changing it.

    An exact-profile result may be reused at the start of a new observed sale.
    A different-profile ordinary result can be bound to proved continuity.
    On entry from private analysis, a positive current App observation can
    establish a new ordinary baseline without claiming the original result
    came from an App sale or was analyzed under the current profile.
    """
    if context is None:
        return None
    try:
        current, _, at = context[:3]
        checked = context.observed if isinstance(context, _ValidatedSaleContext) else None
        kind, observed, end = _sale_fact(current, entry["appid"], observed=checked)
        if kind != "active" or observed > at or (end and end <= at):
            return None
        anchor = prior_episode_anchor(entry, context)
        relation = relation or classify_sale_episode(entry["appid"], anchor, context)
        if relation["relation"] == "same":
            stamp = relation["original_observed_at_utc"]
        elif exact_profile or ordinary_baseline:
            stamp = observed.isoformat()
        else:
            return None
        return {"contract": "DEEP-LITE-SALE-EPISODE-V1",
                "appid": entry["appid"], "accepted_item_id": entry["item_id"],
                "accepted_profile_semantic_sha256": entry["profile_semantic_sha256"],
                "protected_since_observed_at_utc": stamp,
                "episode_id": _binding_key(entry["appid"], stamp),
                "current_observed_at_utc": observed.isoformat(),
                **({"ordinary_baseline_from_observation": True} if ordinary_baseline else {})}
    except (ValueError, KeyError, TypeError, OSError):
        return None

@lru_cache(maxsize=32)
def _acceptance_source(commit):
    return _committed_json(commit + "^", "data/production/pre_ai/progressive_pass2_work.json")


@lru_cache(maxsize=32)
def _historical_sale_context(commit, at, earliest, *, legacy_cutoff=False):
    from datetime import datetime, timedelta, timezone
    current = _committed_json(commit + "^", STORE_SNAPSHOT_PATH)
    observed = _sale_snapshot(current)
    if observed > at or at - observed > timedelta(hours=24):
        return None
    source = current["discovery_source_updated_at_utc"]
    for path, field in (("data/production/manifest.json", "updated_at_utc"),
                        ("data/production/shortlist/index.json", "source_updated_at_utc"),
                        ("data/production/mailing/index.json", "source_updated_at_utc")):
        if _committed_json(commit + "^", path).get(field) != source:
            return None
    since = (max(observed - timedelta(days=SALE_LOOKBACK_DAYS), min(earliest, observed))
             - timedelta(days=2)).date().isoformat()
    if legacy_cutoff:
        # Old receipts were issued with Git's date-only cutoff on UTC runners.
        # Reconstruct the historical acceptance clock, never today's wall clock.
        # Only use this for replay of the exact old immutable episode ID.
        since = datetime.combine(datetime.fromisoformat(since).date(),
                                 at.astimezone(timezone.utc).timetz()).isoformat()
    # Full immutable snapshot already validated above; reuse that proof
    # across every game accepted in this same historical batch.
    return _ValidatedSaleContext(current, _sale_archive(commit + "^", since), at, {}, observed)


@lru_cache(maxsize=32)
def _acceptance_source_digest(commit):
    return deep_lite.sha256(_acceptance_source(commit))


@lru_cache(maxsize=32)
def _inflight_origin_proof(commit, origin, source_path, manifest, work_path):
    """Batch-common proof, keyed only by exact immutable Git identities.

    Do not repeat the large expanded-manifest hash, Git ancestry and
    submission origin lookup once per accepted game. Per-game compatibility,
    receipt fields and sale continuity are still checked separately.
    """
    _git("merge-base", "--is-ancestor", origin, commit + "^")
    source_origin = _git("log", "--first-parent", "--diff-filter=A", "-1",
                         "--format=%H", commit + "^", "--", source_path).decode().strip()
    if not source_origin:
        return None, None
    _git("merge-base", "--is-ancestor", origin, source_origin + "^")
    pinned = _committed_json(origin, work_path)
    verified = _historical_manual_candidate(pinned, manifest, source_path)
    issued = deep_lite.utc(_git("show", "-s", "--format=%cI", origin).decode().strip())
    return verified, issued


@lru_cache(maxsize=32)
def _reserved_history_origin(head, origin, source_path, manifest):
    """Same create-only submission and canonical reservation proof as intake."""
    from deep_lite_reserved_batches import committed_reserved_work
    if not isinstance(origin, str) or not re.fullmatch(r"[a-f0-9]{40}", origin):
        return None, None
    submission = _git("log", "--first-parent", "--diff-filter=A", "-1",
                      "--format=%H", head, "--", source_path).decode().strip()
    if not submission:
        return None, None
    _git("merge-base", "--is-ancestor", origin, submission + "^")
    if _committed_json(submission, source_path) != _committed_json(head, source_path):
        return None, None
    proved = committed_reserved_work(lambda *args: _git(*args).decode(),
                                     submission, manifest, source_path)
    if not proved or proved[1] != origin:
        return None, None
    work = proved[0]
    _verified_profile(work)
    return work, deep_lite.utc(_git("show", "-s", "--format=%cI", origin).decode().strip())


@lru_cache(maxsize=96)
def _accepted_reserved_origin(receipt, path, manifest):
    from deep_lite_reserved_batches import committed_reserved_work
    parent = receipt + "^"
    submission = _git("log", "--first-parent", "--diff-filter=A", "-1",
                      "--format=%H", parent, "--", path).decode().strip()
    if not submission:
        return None
    return committed_reserved_work(lambda *args: _git(*args).decode(), submission, manifest, path)


def _accepted_reserved_issuance(receipt, entry, work, item):
    """Resolve the canonical ready origin from the acceptance parent's history.

    Never trust an intake marker or the current broad manifest as issuance.
    Reuse the same immutable assignment/authorization proof as retired intake.
    """
    try:
        parent = receipt + "^"
        path = entry["source_path"]
        proved = _accepted_reserved_origin(receipt, path, work["manual_manifest_id"])
        if not proved or proved[0] != work:
            return None
        proof = reserved_history_proof(work, item, proved[1], path,
                                       entry["accepted_at_utc"], head=parent)
        if proof is None:
            return None
        marker = entry.get("reserved_history_acceptance")
        if marker is not None and marker != proof:
            return None
        for name in ("sale_inflight_acceptance", "bundle_inflight_acceptance", "bundle_historical_acceptance"):
            marker = entry.get(name)
            if marker is not None and (marker.get("original_work_commit") != proof["original_work_commit"]
                    or (name != "bundle_historical_acceptance" and
                        marker.get("issued_at_utc") != proof["issued_at_utc"])):
                return None
        return proof
    except (ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError):
        return None


def reserved_history_proof(work, item, origin, source_path, accepted_at, *, head=None):
    """Reprove original assignment and original Dossier, not current inputs.

    This grants historical acceptance only. It never asserts current price,
    current profile, or sale continuity. The original ordinal is retained.
    """
    import progressive_pass2
    from dossier_v3_canonical import _git_bytes
    try:
        if not work.get("reserved_batch") or not exact_game_item(item):
            return None
        head = head or _git("rev-parse", "HEAD").decode().strip()
        verified, issued = _reserved_history_origin(head, origin, source_path,
                                                    work["manual_manifest_id"])
        if verified != work or issued is None or issued > deep_lite.utc(accepted_at):
            return None
        if [i for i in work["items"] if i.get("appid") == item["appid"]] != [item]:
            return None
        if (item["profile_pin_sha256"] != work["profile_pin"]["pin_sha256"]
                or item["profile_semantic_sha256"] != work["semantic_bindings"]["profile_semantic_sha256"]
                or item["semantic_generation_id"] != deep_lite.sha256(work["semantic_bindings"])
                or item["item_id"] != deep_lite.item_id(item)):
            return None
        material = {k: item[k] for k in ("semantic_generation_id", "profile_semantic_sha256",
                    "family_id", "taste_subject_key", "appid", "taste_fingerprint",
                    "candidate_context_sha256")}
        if deep_lite.sha256(material) != item["work_id"]:
            return None
        historical = deep_lite.historical_dossier_authorized(work, item)
        if item["item_id"] in (work.get("historical_dossier_bindings") or {}) and not historical:
            return None
        # The exact Dossier blob must already exist in the writer's issuance
        # commit; a later-created blob is not evidence for original work.
        if hashlib.sha256(_git_bytes(ROOT, origin, item["dossier_path"])).hexdigest() != item["dossier_content_sha256"]:
            return None
        binding = _original_dossier_binding(
            head, item["dossier_path"], item["dossier_content_sha256"], item["appid"],
            item["title"], issued.isoformat(), historical=historical, historical_ref=origin)
        auth = progressive_pass2.authorization_id(
            item, item["dossier_content_sha256"], binding, work_mode="normal_first_pass",
            score_evidence_contract_value=progressive_pass2.SCORE_EVIDENCE_CONTRACT)
        if auth != item["authorization_id"]:
            return None
        scope = work.get("bundle_analysis_scope") or {}
        return {"contract": "DEEP-LITE-RESERVED-HISTORY-V1",
                "original_work_commit": origin,
                "original_manifest_id": work["manual_manifest_id"],
                "issued_at_utc": issued.isoformat(),
                "original_semantic_generation_id": item["semantic_generation_id"],
                "original_private_bundle": item["appid"] in scope.get("private_appids", [])}
    except (ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError):
        return None


def _verify_reserved_history(commit, entry, work, item):
    marker = entry.get("reserved_history_acceptance")
    if not isinstance(marker, dict) or not marker:
        return False
    proof = reserved_history_proof(work, item, marker.get("original_work_commit"),
                                  entry["source_path"], entry["accepted_at_utc"],
                                  head=commit + "^")
    return proof is not None and proof == marker


def _verify_inflight_acceptance(commit, entry, original_work, original, current_source):
    """Independently recover original and acceptance-time authorization.

    The writer may have rebuilt the current queue in the same transaction,
    so the parent work file need not contain that new manifest. Its durable
    canonical PASS2 source and the actual writer receipt remain authoritative.
    """
    bundle = entry.get("bundle_inflight_acceptance")
    sale = entry.get("sale_inflight_acceptance")
    if bundle and sale:
        return False
    proof = bundle or sale
    if not proof or proof.get("contract") != ("DEEP-LITE-BUNDLE-INFLIGHT-V1" if bundle else "DEEP-LITE-SALE-INFLIGHT-V1"):
        return False
    origin = proof["original_work_commit"]
    if not isinstance(origin, str) or not re.fullmatch(r"[a-f0-9]{40}", origin):
        return False
    if original_work.get("reserved_batch") is not None:
        from deep_lite_reserved_batches import reservation_path
        work_path = reservation_path(original_work)
    else:
        work_path = "data/production/pre_ai/deep_lite_work.json"
    verified, issued = _inflight_origin_proof(commit, origin, entry["source_path"],
                                               original_work["manual_manifest_id"], work_path)
    if verified != original_work or issued is None:
        return False
    accepted = deep_lite.utc(entry["accepted_at_utc"])
    if issued.isoformat() != proof["issued_at_utc"] or issued > accepted:
        return False
    old_source = _acceptance_source(commit)
    candidate = proof["accepted_against_item"]
    if (_acceptance_source_digest(commit) != proof["accepted_against_source_work_sha256"]
            or not isinstance(candidate, dict)
            or candidate["item_id"] != proof["accepted_against_item_id"]
            or candidate["work_id"] != proof["accepted_against_work_id"]
            or candidate["profile_pin_sha256"] != proof["accepted_against_profile_pin_sha256"]
            or not HASH.fullmatch(proof["accepted_against_manifest_id"])):
        return False
    # A previous in-flight acceptance is an original receipt, not a
    # judgement about today's Dossier. Prefer the actual acceptance-parent
    # source item, including its original Dossier compatibility binding.
    # Older backfill-only assignments did not appear in that primary list;
    # retain their existing non-profile proof without inventing a source.
    historical_items = [i for i in old_source.get("items") or []
                        if i.get("work_id") == candidate["work_id"]]
    if historical_items:
        if len(historical_items) != 1 or not profile_only_input(
                original, candidate, original_work, old_source, historical_items[0]):
            return False
    else:
        # Backfill-only work was absent from the parent primary queue. The
        # exact historical Dossier receipt can reproduce both authorizations
        # without borrowing a compatibility binding from today's Dossier.
        try:
            import progressive_pass2
            parent = _git("rev-parse", commit + "^").decode().strip()
            reserved = original_work.get("reserved_batch")
            if reserved and not _accepted_reserved_issuance(commit, entry, original_work, original):
                return False
            binding = _original_dossier_binding(
                parent, original["dossier_path"], original["dossier_content_sha256"],
                original["appid"], original["title"], (issued if reserved else accepted).isoformat(),
                historical=deep_lite.historical_dossier_authorized(original_work, original),
                historical_ref=origin if reserved else parent)
            historical_source = {"work_mode": "normal_first_pass",
                                 "dossier_compatibility_binding": binding,
                                 "score_evidence_contract": progressive_pass2.SCORE_EVIDENCE_CONTRACT}
        except (ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError):
            if original_work.get("reserved_batch"):
                return False
            historical_source = current_source
        if not profile_only_input(original, candidate, original_work, old_source,
                                  historical_source, verify_current_source=False):
            return False
    if bundle:
        # Positive bundle continuity is independently re-proved at the actual
        # acceptance parent, never interpreted as an App sale observation.
        from bundle_member_analysis import current_relevance_proof
        if (not original_work.get("reserved_batch") or entry["appid"] not in
                (original_work.get("bundle_analysis_scope") or {}).get("private_appids", [])):
            return False
        relevance = current_relevance_proof(entry["appid"], issued, old_source, accepted, head=commit + "^")
        return relevance is not None and relevance == proof.get("bundle_relevance")
    # Replay old immutable receipts under the policy at their writer parent.
    # The new operational boundary must not invalidate previously accepted proofs.
    policy = _committed_json(commit + "^", "config/deep_lite_contract.json").get("sale_episode_policy", {})
    classifier = (classify_sale_episode if policy.get("boundary_rule") == "known_selected_end_v2"
                  else _classify_sale_episode_legacy)
    def matches(episode):
        return (episode["relation"] == "same"
                and episode["episode_id"] == proof["sale_episode_id"]
                and episode["current_observed_at_utc"] == proof["sale_observed_at_utc"])
    episode = classifier(entry["appid"], issued,
                         _historical_sale_context(commit, accepted, issued))
    if matches(episode):
        return True
    if classifier is _classify_sale_episode_legacy:
        # Legacy episode IDs could begin at a wall-clock-truncated history
        # boundary. Preserve only a receipt that exactly reproduces under
        # the historical clock; no weakening of continuity or identity gates.
        episode = classifier(entry["appid"], issued,
            _historical_sale_context(commit, accepted, issued, legacy_cutoff=True))
        return matches(episode)
    return False

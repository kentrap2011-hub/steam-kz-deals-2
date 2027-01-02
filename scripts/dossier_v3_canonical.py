#!/usr/bin/env python3
"""Inactive by default: GitHub-owned Dossier V3 one-table intake and Deep gate.

The worker publishes only one create-only JSON table under the issued exact
AppID/snapshot path. GitHub validates and persists. No OLD/Lean cache overwrite.
"""
from __future__ import annotations

import argparse
from collections import OrderedDict
from contextlib import contextmanager
from contextvars import ContextVar
from functools import wraps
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



# A read-only projection validates many records against the same immutable Git
# checkout. Keep Git's object reader alive for that projection only, rather
# than starting a process for each store/receipt/candidate/manifest read.
# Never memoize an acceptance verdict, local bytes, policy or TTL.
_READ_SCOPE = ContextVar("v3_read_only_git_snapshot", default=None)
# Bound retained serialized bytes instead of dropping every item above the
# former 4 MiB cliff. Immutable aliases cost no additional blob storage.
_LARGE_OBJECT_BUDGET = 48 * 1024 * 1024
_DECODED_MANIFEST_BUDGET = 24 * 1024 * 1024
_LARGE_PATHS = {MANIFEST.as_posix(), "data/cache/deep_lite_state.json"}


class _GitReadSession:
    def __init__(self, root):
        self.root = root
        self.head = _git(root, "rev-parse", "HEAD").decode().strip()
        if not re.fullmatch(r"[a-f0-9]{40}", self.head):
            raise ValueError("V3 Git snapshot HEAD is not an immutable commit")
        self.process = None
        self.broken = False
        self.large_object_refs = OrderedDict()
        # Bounded exact Git blob inputs for this projection only. Never cache
        # working files, decoded mutable records, or eligibility decisions.
        self.blobs = OrderedDict()
        self.blob_bytes = 0
        self.large_objects = OrderedDict()
        self.large_object_bytes = 0
        # Private read-only decoded manifest inputs, not acceptance results.
        self.decoded_manifests = OrderedDict()
        self.decoded_manifest_bytes = 0
        self.history = OrderedDict()
        # One bounded full first-parent spine and immutable path histories.
        # A query from an ancestor on that spine is precisely a suffix of
        # the same first-parent path query from HEAD (not a second authority).
        self.first_parent_positions = None
        # Complete first-parent candidate additions, only for unique adds.
        self.candidate_additions = None
        self.first_parent_paths = OrderedDict()
        self.first_parent_path_entries = 0
        self.ancestors = set()
        # Exact immutable original issuance, not current eligibility or a
        # receipt acceptance verdict. Every consumer still checks its own
        # committed row, receipt, current policy, clock and binding.
        self.original_issuance_proofs = OrderedDict()
        self.ready_batch_authority = OrderedDict()
        self.ready_batch_inputs = OrderedDict()
        self.ready_batch_bytes = 0

    def blob(self, commit, path):
        if self.broken:
            raise ValueError("V3 Git batch reader failed")
        commit = self.head if commit == "HEAD" else commit
        key = (commit, str(path))
        # Aliases record only immutable commit/path -> Git object identity.
        # An evicted object must be read again; no negative results are cached.
        large = str(path) in _LARGE_PATHS
        if large and key in self.large_object_refs:
            oid = self.large_object_refs[key]
            if oid in self.large_objects:
                self.large_object_refs.move_to_end(key)
                self.large_objects.move_to_end(oid)
                return self.large_objects[oid]
        if key in self.blobs:
            self.blobs.move_to_end(key)
            return self.blobs[key]
        if self.process is None:
            self.process = subprocess.Popen(
                ["git", "-C", str(self.root), "cat-file", "--batch-command"],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
            )
        p = self.process
        try:
            spec = commit + ":" + str(path)
            if large:
                p.stdin.write(("info " + spec + "\n").encode("utf-8"))
                p.stdin.flush()
                info = p.stdout.readline().rstrip(b"\n").split(b" ")
                if len(info) == 2 and info[1] == b"missing":
                    raise ValueError("V3 Git authority failed: show " + commit)
                if (len(info) != 3 or not re.fullmatch(rb"[a-f0-9]{40}", info[0])
                        or info[1] != b"blob" or not info[2].isdigit()):
                    self.broken = True
                    raise ValueError("V3 Git large object identity invalid")
                oid = info[0]
                if oid in self.large_objects:
                    raw = self.large_objects[oid]
                    if len(raw) != int(info[2]):
                        self.broken = True
                        raise ValueError("V3 Git large object size changed")
                    self.large_objects.move_to_end(oid)
                    self._remember_large_ref(key, oid)
                    return raw
                spec = oid.decode("ascii")
            p.stdin.write(("contents " + spec + "\n").encode("utf-8"))
            p.stdin.flush()
            header = p.stdout.readline()
            if header.endswith(b" missing\n"):
                # Missing objects remain rejected; a missing query does not
                # desynchronize the batch protocol or cache a negative result.
                raise ValueError("V3 Git authority failed: show " + commit)
            parts = header.rstrip(b"\n").split(b" ")
            if (len(parts) != 3 or not re.fullmatch(rb"[a-f0-9]{40}", parts[0])
                    or not parts[2].isdigit()):
                self.broken = True
                raise ValueError("V3 Git batch response invalid")
            size = int(parts[2])
            raw = p.stdout.read(size)
            if len(raw) != size or p.stdout.read(1) != b"\n":
                self.broken = True
                raise ValueError("V3 Git batch object truncated")
            if parts[1] != b"blob":
                raise ValueError("V3 Git authority requires committed file bytes")
            if large and (parts[0] != oid or size != int(info[2])):
                self.broken = True
                raise ValueError("V3 Git large object identity changed")
            if large and size <= _LARGE_OBJECT_BUDGET:
                self.large_objects[oid] = raw
                self.large_object_bytes += size
                self._remember_large_ref(key, oid)
                while self.large_object_bytes > _LARGE_OBJECT_BUDGET or len(self.large_objects) > 24:
                    _, discarded = self.large_objects.popitem(last=False)
                    self.large_object_bytes -= len(discarded)
        except OSError as exc:
            self.broken = True
            raise ValueError("V3 Git batch reader failed") from exc
        if not large and size <= 8 * 1024 * 1024:
            # LRU memory and entry bounds also cover large historical states.
            self.blobs[key] = raw
            self.blob_bytes += size
            while self.blob_bytes > 32 * 1024 * 1024 or len(self.blobs) > 4096:
                _, discarded = self.blobs.popitem(last=False)
                self.blob_bytes -= len(discarded)
        return raw

    def _remember_large_ref(self, key, oid):
        self.large_object_refs[key] = oid
        self.large_object_refs.move_to_end(key)
        while len(self.large_object_refs) > 4096:
            self.large_object_refs.popitem(last=False)

    def close(self, *, check):
        if self.process is not None:
            try:
                self.process.stdin.close()
            except OSError:
                self.broken = True
            self.process.stdout.close()
            if self.process.wait():
                self.broken = True
        if check:
            if self.broken:
                raise ValueError("V3 Git batch reader failed")
            if _git(self.root, "rev-parse", "HEAD").decode().strip() != self.head:
                raise ValueError("V3 Git snapshot HEAD changed during read-only projection")


def _read_session(root):
    scope = _READ_SCOPE.get()
    if scope is None:
        return None
    root = Path(root).resolve()
    if root not in scope:
        scope[root] = _GitReadSession(root)
    return scope[root]


@contextmanager
def _read_only_git_scope():
    if _READ_SCOPE.get() is not None:
        yield
        return
    scope = {}
    token = _READ_SCOPE.set(scope)
    completed = False
    try:
        yield
        completed = True
    finally:
        _READ_SCOPE.reset(token)
        errors = []
        for session in scope.values():
            try:
                session.close(check=completed)
            except (OSError, ValueError) as exc:
                errors.append(exc)
        if completed and errors:
            raise errors[0]


def read_only_git_snapshot(function):
    """Reuse immutable reads inside one projection; recheck HEAD on exit."""
    @wraps(function)
    def scoped(*args, **kwargs):
        with _read_only_git_scope():
            return function(*args, **kwargs)
    return scoped


def _immutable_manifest_history(root, commit, *args):
    # Only immutable commit history/metadata queries use this helper.
    # No mutable ref, candidate bytes or acceptance result is cached.
    session = (_read_session(root)
               if re.fullmatch(r"[a-f0-9]{40}", str(commit)) else None)
    if session is None:
        return _git(root, *args)
    if args not in session.history:
        session.history[args] = _git(root, *args)
        if len(session.history) > 2048:
            session.history.popitem(last=False)
    else:
        session.history.move_to_end(args)
    return session.history[args]


def _ensure_first_parent_positions(root, session):
    if session.first_parent_positions is None:
        # Shallow boundaries and off-spine commits retain the original
        # reader. Bound the spine to 65536 commits, with an overflow sentinel.
        session.first_parent_positions = {}
        try:
            if _git(root, "rev-parse", "--is-shallow-repository").decode().strip() == "false":
                chain = _git(root, "rev-list", "--first-parent", "--max-count=65537",
                             session.head).decode().splitlines()
                if (0 < len(chain) <= 65536 and chain[0] == session.head
                        and len(chain) == len(set(chain))
                        and all(re.fullmatch(r"[a-f0-9]{40}", sha) for sha in chain)):
                    session.first_parent_positions = {sha: i for i, sha in enumerate(chain)}
        except (ValueError, OSError):
            pass


def _indexed_create_only_origin(root, source, path, session):
    """One exact candidate addition, indexed from Git's first-parent diff.

    This is only a positive shortcut for a single add in the complete
    history. Modified/recreated, off-spine, shallow or malformed histories
    use the unchanged per-path query. The caller still proves exact bytes,
    candidate commit parent/delta, ancestry and writer authorization.
    """
    path = Path(path)
    def supported(relative):
        return (relative.parent == INBOX and bool(CANDIDATE.fullmatch(relative.name))
                or bool(re.fullmatch(r"data/ai_inbox/dossier_v3_batches/[a-f0-9]{64}/[a-f0-9]{40}--[a-f0-9]{64}\.jsonl", relative.as_posix())))
    if session is None or not supported(path):
        return None
    _ensure_first_parent_positions(root, session)
    positions = session.first_parent_positions
    if source not in positions:
        return None
    if session.candidate_additions is None:
        session.candidate_additions = {}
        try:
            raw = _git(root, "log", "--first-parent", "--diff-merges=first-parent",
                "--no-renames", "--format=%x00%H", "--name-status", "-z",
                session.head, "--", str(INBOX), "data/ai_inbox/dossier_v3_batches")
            if len(raw) > 8 * 1024 * 1024:
                return None
            # Git emits NUL + commit + NUL, then status/path NUL pairs;
            # one leading newline precedes the first status in each commit.
            fields = iter(raw.split(b"\0"))
            index, commit, prior_pos = {}, None, -1
            for field in fields:
                if not field:
                    sha = next(fields, None)
                    if sha is None:
                        break
                    commit = sha.decode("ascii")
                    if commit not in positions or positions[commit] <= prior_pos:
                        raise ValueError("unexpected first-parent candidate ordering")
                    prior_pos = positions[commit]
                    continue
                status = field.removeprefix(b"\n")
                if commit is None or status not in (b"A", b"M", b"D", b"T"):
                    raise ValueError("unexpected first-parent candidate status")
                relative = Path(next(fields).decode("utf-8"))
                if not supported(relative):
                    continue
                key = str(relative)
                index[key] = commit if key not in index and status == b"A" else None
                if len(index) > 32768:
                    raise ValueError("candidate history exceeds bound")
            session.candidate_additions = index
        except (ValueError, StopIteration, OSError):
            return None
    origin = session.candidate_additions.get(str(path))
    if origin is not None and positions[origin] >= positions[source]:
        return origin
    return None


def _candidate_origin(root, source, path):
    session = _read_session(root) if re.fullmatch(r"[a-f0-9]{40}", str(source)) else None
    return (_indexed_create_only_origin(root, source, path, session)
            or _immutable_manifest_history(root, source, "log", "--first-parent",
                "--diff-filter=A", "-1", "--format=%H", source, "--", str(path)).decode().strip())


def _first_parent_path_history(root, rev, path, *, snapshot=None):
    """Reuse exact Git first-parent path history across different start pins.

    A single-parent traversal's suffix at a proved spine member is identical
    to starting at that member. Keep Git's own path/pickaxe selection, ordering
    and merge semantics; never infer path changes from snapshot labels or
    timestamps. Outside a bounded complete spine, run the original query.
    """
    args = ("log", "--first-parent", "--format=%H")
    if snapshot is not None:
        args += ("-S", snapshot)

    def direct():
        return _immutable_manifest_history(
            root, rev, *args, rev, "--", str(path)).decode().splitlines()

    session = (_read_session(root)
               if re.fullmatch(r"[a-f0-9]{40}", str(rev)) else None)
    if session is None:
        return direct()
    # Only a single unique addition can substitute the full path history.
    # Pickaxe semantics and all modified/ambiguous histories remain untouched.
    if snapshot is None:
        origin = _indexed_create_only_origin(root, rev, path, session)
        if origin is not None:
            return [origin]
    _ensure_first_parent_positions(root, session)
    positions = session.first_parent_positions
    if rev not in positions:
        return direct()
    key = (str(path), snapshot)
    cache = session.first_parent_paths
    if key in cache:
        cache.move_to_end(key)
        history = cache[key]
    else:
        try:
            history = tuple(_git(root, *args, session.head, "--", str(path)).decode().splitlines())
            # Never slice an unexpected result (e.g. unavailable object or
            # off-spine history); defer to the original exact start pin.
            if (any(sha not in positions for sha in history)
                    or any(positions[a] >= positions[b] for a, b in zip(history, history[1:]))):
                return direct()
        except (ValueError, OSError):
            return direct()
        cache[key] = history
        session.first_parent_path_entries += len(history)
        while len(cache) > 256 or session.first_parent_path_entries > 65536:
            _, discarded = cache.popitem(last=False)
            session.first_parent_path_entries -= len(discarded)
    start = positions[rev]
    return [sha for sha in history if positions[sha] >= start]


def _is_ancestor(root, older, newer):
    if not re.fullmatch(r"[a-f0-9]{40}", str(older)) or not re.fullmatch(r"[a-f0-9]{40}", str(newer)):
        return False
    session = _read_session(root)
    key = (older, newer)
    if session is not None:
        # A complete immutable first-parent chain already proves ancestry
        # for any two members. Off-chain history still needs merge-base.
        positions = session.first_parent_positions or {}
        if older in positions and newer in positions:
            return positions[older] >= positions[newer]
        if key in session.ancestors:
            return True
    accepted = subprocess.run(
        ["git", "-C", str(root), "merge-base", "--is-ancestor", older, newer],
        capture_output=True, check=False,
    ).returncode == 0
    if accepted and session is not None and len(session.ancestors) < 4096:
        session.ancestors.add(key)
    return accepted


def _git_bytes(root, commit, path):
    # Exact SHA/path queries have the same object authority as git show.
    # A full SHA followed by ^ names its immutable first parent as well.
    # Keep other ref expressions or path encodings on the original route.
    session = (_read_session(root)
               if (commit == "HEAD" or re.fullmatch(r"[a-f0-9]{40}\^?", str(commit)))
               and not any(c in str(path) for c in ("\r", "\n", "\0"))
               else None)
    if session is not None:
        return session.blob(commit, path)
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


def _decode_manifest(raw):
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


def _current_manifest(root, *, source_commit=None, _reuse_immutable=False):
    if source_commit is None:
        return _decode_manifest(_secure_file(root, MANIFEST).read_bytes())
    raw = _git_bytes(root, source_commit, MANIFEST)
    # Only the internal inspect_accepted path opts in. Its manifest consumers
    # never mutate or return these documents. Public callers and working
    # files retain independent decoding. Exact bytes (not a snapshot label,
    # path or mutable ref) identify an already validated immutable input.
    session = (_read_session(root) if _reuse_immutable
               and re.fullmatch(r"[a-f0-9]{40}", str(source_commit)) else None)
    if session is None or len(raw) > _DECODED_MANIFEST_BUDGET:
        return _decode_manifest(raw)
    cache = session.decoded_manifests
    if raw not in cache:
        cache[raw] = _decode_manifest(raw)
        session.decoded_manifest_bytes += len(raw)
        while session.decoded_manifest_bytes > _DECODED_MANIFEST_BUDGET or len(cache) > 24:
            discarded, _ = cache.popitem(last=False)
            session.decoded_manifest_bytes -= len(discarded)
    else:
        cache.move_to_end(raw)
    return cache[raw]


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


class IncompatibleSnapshot(ValueError):
    """Known incompatibility, distinct from an unavailable Git authority."""


def retired_bundle_only_assignment(original, current, appid, title):
    """Preserve exact originally issued independent-game research, not relevance.

    This exception is limited to GitHub-issued analysis-only AppIDs that are
    wholly absent from the next canonical scope. A changed current identity,
    incomplete current marker, or current candidate must never be overridden.
    The original assignment, TTL, source commit and immutable receipt gates
    remain mandatory in historical_assignment and ingest_one.
    """
    try:
        _assignment(original, appid, title)
        for manifest in (original, current):
            priority = manifest.get("bundle_member_priority_appids")
            private = manifest.get("bundle_only_analysis_appids")
            if (not isinstance(priority, list) or not isinstance(private, list)
                    or not set(private) <= set(priority)
                    or len(priority) != len(set(priority))
                    or len(private) != len(set(private))):
                return False
        return (appid in original["bundle_only_analysis_appids"]
                and appid not in current["bundle_member_priority_appids"]
                and all(row.get("appid") != appid for field in ("items", "prepared_required_items")
                        for row in current[field]))
    except (ValueError, KeyError, TypeError, AttributeError):
        return False


def _same_assignment(original, current, appid, title):
    # Compare both complete per-game rows, not just AppID/title. Global queue
    # order, counts, commercial offers and unrelated games are not research.
    retired = retired_bundle_only_assignment(original, current, appid, title)
    try:
        _assignment(original, appid, title)
        if not retired:
            _assignment(current, appid, title)
    except ValueError as exc:
        raise IncompatibleSnapshot("V3 incompatible snapshot: game is no longer exact required work") from exc
    if not retired:
        for field in ("items", "prepared_required_items"):
            old = [x for x in original[field] if isinstance(x, dict) and x.get("appid") == appid]
            new = [x for x in current[field] if isinstance(x, dict) and x.get("appid") == appid]
            if old != new:
                raise IncompatibleSnapshot("V3 incompatible snapshot: per-game assignment changed")
    for field in ("schema", "schema_version", "ttl_days", "identity_policy_revision",
                  "story_dlc_scope_policy_revision", "web_evidence_contract_binding",
                  "preparation_mode", "scope_source", "source_queue_path"):
        if field not in original or field not in current or original[field] != current[field]:
            raise IncompatibleSnapshot("V3 incompatible snapshot: missing/changed " + field)
    # Package and DLC semantics must not silently change. Ignore unrelated
    # package memberships only when their explicit member list is well formed.
    def packages(m):
        rows = m.get("package_member_mappings")
        if not isinstance(rows, list) or any(
            not isinstance(row, dict) or not isinstance(row.get("member_appids"), list)
            for row in rows
        ):
            raise IncompatibleSnapshot("V3 incompatible snapshot: unproved package scope")
        return [row for row in rows if appid in map(str, row["member_appids"])]
    if packages(original) != packages(current):
        raise IncompatibleSnapshot("V3 incompatible snapshot: package identity changed")
    for field in ("story_dlc_scope",):
        if field not in original or field not in current or original[field] != current[field]:
            raise IncompatibleSnapshot("V3 incompatible snapshot: DLC classification changed")


def _bounded_snapshot_history(root, prior, snapshot, hint):
    """Use a receipt authority only as a lower search bound, never proof.

    Search the same Git pickaxe history from HEAD to the parent of the
    claimed authority, then take the suffix at the exact candidate parent.
    If it produces no valid assignment the caller searches the full history.
    Off-spine/shallow/invalid bounds retain the exact unbounded query.
    """
    if not isinstance(hint, str) or not re.fullmatch(r"[a-f0-9]{40}", hint):
        return None
    session = _read_session(root)
    if session is None:
        return None
    _ensure_first_parent_positions(root, session)
    positions = session.first_parent_positions
    if (prior not in positions or hint not in positions
            or positions[hint] < positions[prior] or positions[hint] >= len(positions) - 1):
        return None
    try:
        raw = _immutable_manifest_history(root, session.head, "log", "--first-parent",
            "--format=%H", "-S", snapshot, session.head, "^" + hint + "^", "--", str(MANIFEST))
        history = raw.decode().splitlines()
        if (any(sha not in positions or positions[sha] > positions[hint] for sha in history)
                or any(positions[a] >= positions[b] for a, b in zip(history, history[1:]))):
            return None
        return [sha for sha in history if positions[sha] >= positions[prior]]
    except (ValueError, OSError):
        return None


def historical_assignment(root, *, current_commit, prior_commit, snapshot, appid,
                          title, when, _reuse_immutable=False, _authority_hint=None):
    """Find exact historical first-parent GitHub work and prove current eligibility.

    prior_commit is the current GitHub head before issue publication, or the
    first parent of the candidate's one-add commit at canonical intake.
    Never accept a worker-supplied manifest or merely substitute snapshot IDs.
    """
    if not SNAPSHOT.fullmatch(snapshot) or not APPID.fullmatch(appid):
        raise IncompatibleSnapshot("V3 incompatible snapshot: malformed identity")
    current, current_sha = _current_manifest(
        root, source_commit=current_commit, _reuse_immutable=_reuse_immutable)
    if not _is_ancestor(root, prior_commit, current_commit):
        raise ValueError("V3 historical authority is not in source history")
    bounded = (_bounded_snapshot_history(root, prior_commit, snapshot, _authority_hint)
               if _authority_hint is not None else None)
    def history():
        if bounded:
            yield from bounded
        # A wrong hint cannot grant authority or silently exclude an older
        # valid assignment. The original full search is still mandatory on
        # a miss; the bounded prefix was already checked in the same order.
        for commit in _first_parent_path_history(root, prior_commit, MANIFEST, snapshot=snapshot):
            if not bounded or commit not in bounded:
                yield commit
    for commit in history():
        try:
            original, original_sha = _current_manifest(
                root, source_commit=commit, _reuse_immutable=_reuse_immutable)
        except (ValueError, KeyError, TypeError):
            continue
        if original["snapshot_id"] != snapshot:
            continue
        issued = _valid_time(original.get("prepared_at_utc"))
        committed = _valid_time(_immutable_manifest_history(root, commit, "show",
            "-s", "--format=%cI", commit).decode().strip())
        # Git timestamps bound issue creation, not the later replay/acceptance.
        if issued is None or committed is None or issued > when or committed > when:
            continue
        if when - issued >= timedelta(days=original["ttl_days"]):
            raise IncompatibleSnapshot("V3 incompatible snapshot: original assignment expired")
        _same_assignment(original, current, appid, title)
        return original, original_sha, commit, current_sha
    raise IncompatibleSnapshot("V3 incompatible snapshot: no prior committed owner assignment")


WRITER_EMAIL = "41898282+github-actions[bot]@users.noreply.github.com"
CATEGORY_POLICY = "DOSSIER-NATIVE-REVIEW-CATEGORY-V1"


def _projection_issuance(root, pin, snapshot, appid, title, when):
    """Exact committed selection at the durable original transport boundary."""
    from dossier_v3_batch_transport import view, file_exists
    original, order = view(root, pin)
    prepared = _valid_time(original.get("prepared_at_utc"))
    published = _valid_time(_git(root, "show", "-s", "--format=%cI", pin).decode().strip())
    if (original["snapshot_id"] != snapshot or order.get(appid) != title
            or any(file_exists(root, pin, directory / ("App_" + appid + "--" + snapshot + ".json"))
                   for directory in (INBOX, STORE, RECEIPTS))
            or not prepared or not published or published > when or prepared > when
            or when - prepared >= timedelta(days=original["ttl_days"])):
        return None
    _assignment(original, appid, title)
    return {"pin": pin, "issued_at_utc": when.isoformat()}


def category_policy_at(root, pin):
    try:
        contract = json.loads(_git_bytes(root, pin, "config/dossier_v3_canonical_contract.json"))
        return contract.get("source_authority", {}).get("review_category_evidence", {}).get(
            "source_field") == "IStoreBrowseService.GetItems.reviews.summary_filtered.review_score"
    except (ValueError, KeyError, TypeError, OSError):
        return False


def issue_original_issuance(root, *, before, snapshot, appid, title, when):
    """An authenticated owner ticket created while its original view was live.
    No guess about an unobservable private START or a later-created old ticket.
    """
    try:
        pin = _git(root, "rev-list", "--first-parent", "-1",
                   "--before=" + when.isoformat(), before).decode().strip()
        if not re.fullmatch(r"[a-f0-9]{40}", pin):
            return None
        return _projection_issuance(root, pin, snapshot, appid, title, when)
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError):
        return None


def original_issuance(root, *, candidate_commit, candidate_path, table, snapshot, source_commit):
    """Reuse only an exact successful immutable issuance proof in one read scope."""
    session = (_read_session(root)
               if isinstance(candidate_commit, str) and re.fullmatch(r"[a-f0-9]{40}", candidate_commit)
               and isinstance(source_commit, str) and re.fullmatch(r"[a-f0-9]{40}", source_commit)
               and isinstance(candidate_path, Path) and isinstance(table, dict)
               and isinstance(snapshot, str) and SNAPSHOT.fullmatch(snapshot) else None)
    if session is None:
        return _replay_original_issuance(root, candidate_commit=candidate_commit,
            candidate_path=candidate_path, table=table, snapshot=snapshot, source_commit=source_commit)
    try:
        key = (candidate_commit, str(candidate_path), table_sha256(table), snapshot, source_commit)
        hash(key)
    except (ValueError, KeyError, TypeError, OSError):
        # Keep the original fail-closed behavior for malformed inputs.
        return _replay_original_issuance(root, candidate_commit=candidate_commit,
            candidate_path=candidate_path, table=table, snapshot=snapshot, source_commit=source_commit)
    if key in session.original_issuance_proofs:
        session.original_issuance_proofs.move_to_end(key)
        # Do not let a caller mutate the shared proof.
        return dict(session.original_issuance_proofs[key])
    proof = _replay_original_issuance(root, candidate_commit=candidate_commit,
        candidate_path=candidate_path, table=table, snapshot=snapshot, source_commit=source_commit)
    if proof:
        session.original_issuance_proofs[key] = dict(proof)
        if len(session.original_issuance_proofs) > 4096:
            session.original_issuance_proofs.popitem(last=False)
    return proof


def _replay_original_issuance(root, *, candidate_commit, candidate_path, table, snapshot, source_commit):
    """Replay only positively durable original issuance, using immutable Git.
    Existing legacy compatible receipts without this metadata are not changed.
    """
    try:
        parents = _git(root, "rev-list", "--parents", "-n", "1", candidate_commit).decode().split()
        if len(parents) != 2 or not _is_ancestor(root, candidate_commit, source_commit):
            return None
        parent = parents[1]
        delta = _git(root, "diff", "--name-status", parent, candidate_commit).decode().strip()
        if delta != "A\t" + str(candidate_path):
            return None
        if _candidate_origin(root, source_commit, candidate_path) != candidate_commit:
            return None
        # One exact immutable commit read supplies all three existing checks.
        # Do not start separate Git processes for author, clock and trailer.
        email, clock, body = _git(root, "show", "-s",
            "--format=%ae%x00%cI%x00%B", candidate_commit).decode().split("\0", 2)
        msg = body.splitlines()
        email = email.strip()
        when = _valid_time(clock.strip())
        if when is None:
            return None
        appid, title = table["steam_appid"], table["title"]
        batch = [line.removeprefix("Dossier-V3-batch: ") for line in msg
                 if line.startswith("Dossier-V3-batch: ")]
        issues = [line.removeprefix("Dossier-V3-issue: ") for line in msg
                  if line.startswith("Dossier-V3-issue: ")]
        if batch or issues:
            if (email != WRITER_EMAIL or not msg
                    or msg[0] != "data(v3): queue independent App " + appid
                    or len(batch) + len(issues) != 1):
                return None
            if batch:
                from dossier_v3_batch_transport import ready_candidate_proof
                return ready_candidate_proof(root, candidate_commit, candidate_path, table, batch[0])
            number, sep, clock = issues[0].partition(" ")
            issued = _valid_time(clock)
            if not sep or not APPID.fullmatch(number) or not issued or issued > when:
                return None
            proof = issue_original_issuance(root, before=parent, snapshot=snapshot,
                appid=appid, title=title, when=issued)
            if proof:
                return {"kind": "owner_issue", "issue_number": int(number), **proof}
            # A late-created ticket without durable original assignment does
            # not gain authority from its own trailer.
        proof = _projection_issuance(root, parent, snapshot, appid, title, when)
        if proof:
            return {"kind": "committed_original_candidate", **proof}
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError):
        return None
    return None


def _receipt_assignment_time(root, receipt):
    pin = receipt.get("manifest_authority_commit") or receipt.get("source_commit")
    manifest, _ = _current_manifest(root, source_commit=pin, _reuse_immutable=True)
    if manifest["snapshot_id"] != receipt.get("snapshot_id"):
        raise ValueError("V3 receipt assignment snapshot mismatch")
    clock = _valid_time(manifest.get("prepared_at_utc"))
    if clock is None:
        raise ValueError("V3 receipt assignment clock unknown")
    return clock


def _record_from_path(root, path):
    raw = _secure_file(root, path).read_bytes()
    return {"path": path.as_posix(), "doc": json.loads(raw),
            "content_sha256": _bytes_sha(raw)}


def _newer_receipt(root, appid, original, source_commit, now, *, offline_fixture=False):
    """Prove newer immutable acceptance; never compare arrival times alone.
    If no exact proof, leave the original candidate durable and deferred.
    """
    original_at = _valid_time(original.get("prepared_at_utc"))
    newer = []
    for path in sorted((root / RECEIPTS).glob("App_" + appid + "--*.json")):
        try:
            relative = path.relative_to(root)
            rec = _record_from_path(root, STORE / path.name)
            accepted = inspect_accepted(rec, repo_root=root,
                now=_valid_time(rec["doc"].get("generated_at_utc")), expected_appid=appid,
                stage="reader", offline_fixture=offline_fixture)
            old = accepted["receipt"]
            if _valid_time(old.get("generated_at_utc")) > now:
                raise ValueError("Future competing receipt")
            if old.get("superseded_by"):
                continue
            clock = _receipt_assignment_time(root, old)
            if clock == original_at:
                raise ValueError("Ambiguous competing assignment time")
            if clock > original_at:
                raw = _git_bytes(root, source_commit, relative)
                newer.append((clock, path.name, {"receipt_path": relative.as_posix(),
                    "receipt_sha256": _bytes_sha(raw)}))
        except (ValueError, TypeError, KeyError, OSError, subprocess.SubprocessError) as exc:
            raise IncompatibleSnapshot("V3 incompatible snapshot: unproved competing receipt") from exc
    return max(newer, default=(None, None, None))[2]


def _verify_supersession(root, receipt, appid, source_commit, *, offline_fixture=False):
    marker = receipt.get("superseded_by")
    if not isinstance(marker, dict) or set(marker) != {"receipt_path", "receipt_sha256"}:
        raise ValueError("V3 malformed supersession marker")
    p = Path(marker["receipt_path"])
    m = CANDIDATE.fullmatch(p.name)
    if p.parent != RECEIPTS or not m or m[1] != appid or m[2] == receipt["snapshot_id"]:
        raise ValueError("V3 wrong superseding receipt identity")
    raw = _git_bytes(root, source_commit, p)
    if _bytes_sha(raw) != marker["receipt_sha256"] or _secure_file(root, p).read_bytes() != raw:
        raise ValueError("V3 superseding receipt bytes changed")
    target = json.loads(raw)
    if ("superseded_by" in target
            or _valid_time(target.get("generated_at_utc")) > _valid_time(receipt.get("generated_at_utc"))
            or _receipt_assignment_time(root, target) <= _receipt_assignment_time(root, receipt)):
        raise ValueError("V3 supersession has no newer original assignment")
    record = _record_from_path(root, STORE / p.name)
    if _git_bytes(root, source_commit, STORE / p.name) != _secure_file(root, STORE / p.name).read_bytes():
        raise ValueError("V3 superseding store did not exist at acceptance")
    inspect_accepted(record, repo_root=root, now=_valid_time(target.get("generated_at_utc")),
        expected_appid=appid, stage="reader", offline_fixture=offline_fixture)


def is_superseded_history(root, path, *, offline_fixture=False):
    """Skip only a fully verified archival record, not a forged marker."""
    root, path = Path(root), Path(path)
    try:
        receipt = _read(root / RECEIPTS / path.name)
        if "superseded_by" not in receipt:
            return False
        rec = _record_from_path(root, STORE / path.name)
        inspect_accepted(rec, repo_root=root, now=_valid_time(rec["doc"].get("generated_at_utc")),
            stage="reader", offline_fixture=offline_fixture)
        return True
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError):
        return False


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
    stale = manifest["snapshot_id"] != snapshot
    history = _git(root, "log", source_commit, "-1", "--format=%H", "--", str(MANIFEST)).decode().strip()
    candidate_commit = _git(root, "log", "--first-parent", source_commit, "--diff-filter=A", "-1",
                            "--format=%H", "--", str(candidate_relative)).decode().strip()
    if not candidate_commit:
        raise ValueError("stale/wrong snapshot submission: no committed candidate")
    if not stale:
        if not history or history == candidate_commit:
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
    rebound = {}
    proof = original_issuance(root, candidate_commit=candidate_commit,
        candidate_path=candidate_relative, table=table, snapshot=snapshot, source_commit=source_commit)
    if proof:
        if _valid_time(proof["issued_at_utc"]) > (now or datetime.now(timezone.utc)):
            raise ValueError("V3 original issuance is in the future")
        original, original_sha = _current_manifest(root, source_commit=proof["pin"])
        _assignment(original, appid, table["title"])
        if original["snapshot_id"] != snapshot:
            raise ValueError("V3 original issued snapshot mismatch")
        if stale:
            checked_now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
            superseded = _newer_receipt(root, appid, original, source_commit, checked_now,
                                       offline_fixture=offline_fixture)
            current_name = "App_" + appid + "--" + manifest["snapshot_id"] + ".json"
            if ((root / INBOX / current_name).exists()
                    and not (root / RECEIPTS / current_name).exists()):
                raise IncompatibleSnapshot("V3 incompatible snapshot: current slot awaiting acceptance")
            # Mutable OLD/Lean is not superseded by arrival of a proved older
            # assignment. Keep the candidate durable if that competing source
            # is newer and cannot be expressed as immutable V3 receipt history.
            legacy = root / "data/cache/taste_steam_review_dossiers" / ("App_" + appid + ".json")
            if superseded is None and legacy.exists():
                legacy_date = _valid_time(_read(legacy).get("generated_at_utc"))
                if legacy_date is None or legacy_date > _valid_time(proof["issued_at_utc"]):
                    raise IncompatibleSnapshot("V3 incompatible snapshot: newer/unknown legacy evidence")
            rebound.update(manifest_authority_commit=proof["pin"],
                acceptance_manifest_sha256=manifest_sha,
                acceptance_snapshot_id=manifest["snapshot_id"])
            if superseded:
                rebound["superseded_by"] = superseded
        rebound["original_issuance"] = proof
        manifest, manifest_sha = original, original_sha
    elif category_policy_at(root, source_commit):
        # The old daily manifest alone is not proof of actual issued work.
        # Keep a late ticket/candidate recoverable, not terminally rejected.
        raise IncompatibleSnapshot("V3 incompatible snapshot: no durable original issued work")
    elif stale:
        prior = _git(root, "rev-parse", candidate_commit + "^").decode().strip()
        candidate_time = _valid_time(_git(root, "show", "-s", "--format=%cI",
                                         candidate_commit).decode().strip())
        if candidate_time is None:
            raise ValueError("V3 missing candidate commit timestamp")
        original, original_sha, authority, current_sha = historical_assignment(
            root, current_commit=source_commit, prior_commit=prior, snapshot=snapshot,
            appid=appid, title=table["title"], when=candidate_time)
        # A stale submission must not supersede a fresh current slot or a newer
        # accepted version. Even a damaged competing receipt fails closed.
        current_name = "App_" + appid + "--" + manifest["snapshot_id"] + ".json"
        if any((root / directory / current_name).exists()
               for directory in (INBOX, STORE, RECEIPTS)):
            raise IncompatibleSnapshot("V3 incompatible snapshot: current slot already exists")
        checked_now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
        issued = _valid_time(original.get("prepared_at_utc"))
        if issued is None or checked_now - issued >= timedelta(days=original["ttl_days"]):
            raise IncompatibleSnapshot("V3 incompatible snapshot: original assignment expired")
        for other in (root / RECEIPTS).glob("App_" + appid + "--*.json"):
            old = _read(other)
            expiry = _valid_time(old.get("expires_at_utc"))
            if expiry is None or expiry > checked_now:
                raise IncompatibleSnapshot("V3 incompatible snapshot: competing fresh/invalid receipt")
        rebound = {"manifest_authority_commit": authority,
                   "acceptance_manifest_sha256": current_sha,
                   "acceptance_snapshot_id": manifest["snapshot_id"]}
        manifest, manifest_sha = original, original_sha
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
        **rebound,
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


def _committed_record_pair(record, root, expected_appid=None, expected_title=None):
    """Exact local/HEAD identity and canonical writer receipt checks."""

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
    return doc, appid, stored_snapshot, store_path, receipt_path, raw, raw_receipt, receipt


def inspect_accepted(record, *, repo_root=ROOT, now=None, expected_appid=None,
                     expected_title=None, stage="deep", offline_fixture=False):
    """Check committed owner manifest/candidate/receipt/store; never schema label alone."""
    root = Path(repo_root).resolve()
    require(stage, repo_root=root, offline_fixture=offline_fixture)
    doc, appid, stored_snapshot, store_path, receipt_path, raw, raw_receipt, receipt = (
        _committed_record_pair(record, root, expected_appid, expected_title))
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
    if "original_issuance" in receipt:
        proof = original_issuance(root, candidate_commit=origin_commit, candidate_path=candidate_path,
            table=doc["source_table"], snapshot=stored_snapshot, source_commit=source_commit)
        generated = _valid_time(doc.get("generated_at_utc"))
        if (not proof or proof != receipt["original_issuance"] or generated is None
                or generated < _valid_time(proof["issued_at_utc"])):
            raise ValueError("V3 original issuance proof mismatch")
        session = _read_session(root)
        head = session.head if session is not None else _git(root, "rev-parse", "HEAD").decode().strip()
        if not _is_ancestor(root, source_commit, head):
            raise ValueError("V3 original issuance source is not committed ancestry")
        owner_commit = proof["pin"]
        manifest, manifest_sha = _current_manifest(root, source_commit=owner_commit, _reuse_immutable=True)
        accepted_manifest, accepted_sha = _current_manifest(root, source_commit=source_commit, _reuse_immutable=True)
        if accepted_manifest["snapshot_id"] != stored_snapshot:
            if (receipt.get("manifest_authority_commit") != owner_commit
                    or receipt.get("acceptance_manifest_sha256") != accepted_sha
                    or receipt.get("acceptance_snapshot_id") != accepted_manifest["snapshot_id"]):
                raise ValueError("V3 original issuance acceptance binding mismatch")
        elif any(k in receipt for k in ("manifest_authority_commit", "acceptance_manifest_sha256",
                                        "acceptance_snapshot_id", "superseded_by")):
            raise ValueError("V3 unexpected same-snapshot rebound")
        if "superseded_by" in receipt:
            _verify_supersession(root, receipt, appid, source_commit, offline_fixture=offline_fixture)
            if stage == "deep":
                raise ValueError("V3 superseded archival evidence is not current Deep input")
    elif "manifest_authority_commit" in receipt:
        if "superseded_by" in receipt:
            raise ValueError("V3 superseded history lacks original issuance proof")
        session = _read_session(root)
        head = session.head if session is not None else _git(root, "rev-parse", "HEAD").decode().strip()
        if not _is_ancestor(root, origin_commit, source_commit) or not _is_ancestor(root, source_commit, head):
            raise ValueError("V3 rebound source history mismatch")
        if _candidate_origin(root, source_commit, candidate_path) != origin_commit:
            raise ValueError("V3 rebound candidate origin mismatch")
        prior = _immutable_manifest_history(root, origin_commit, "rev-parse",
            origin_commit + "^").decode().strip()
        when = _valid_time(_immutable_manifest_history(root, origin_commit, "show",
            "-s", "--format=%cI", origin_commit).decode().strip())
        if when is None:
            raise ValueError("V3 rebound candidate timestamp missing")
        manifest, manifest_sha, authority, accepted_sha = historical_assignment(
            root, current_commit=source_commit, prior_commit=prior,
            snapshot=stored_snapshot, appid=appid, title=doc["title"], when=when,
            _reuse_immutable=True, _authority_hint=receipt["manifest_authority_commit"])
        accepted_manifest, _ = _current_manifest(
            root, source_commit=source_commit, _reuse_immutable=True)
        generated = _valid_time(doc.get("generated_at_utc"))
        issued = _valid_time(manifest.get("prepared_at_utc"))
        if (authority != receipt["manifest_authority_commit"]
                or accepted_sha != receipt.get("acceptance_manifest_sha256")
                or accepted_manifest["snapshot_id"] != receipt.get("acceptance_snapshot_id")
                or accepted_manifest["snapshot_id"] == stored_snapshot
                or generated is None or issued is None
                or generated - issued >= timedelta(days=manifest["ttl_days"])):
            raise ValueError("V3 rebound receipt authority mismatch")
        owner_commit = authority
    else:
        if any(key in receipt for key in ("acceptance_manifest_sha256", "acceptance_snapshot_id", "superseded_by")):
            raise ValueError("V3 incomplete rebound receipt")
        manifest, manifest_sha = _current_manifest(
            root, source_commit=source_commit, _reuse_immutable=True)
        owner_commit = _immutable_manifest_history(
            root, source_commit, "log", source_commit, "-1", "--format=%H",
            "--", str(MANIFEST)).decode().strip()
    if (manifest_sha != receipt.get("manifest_sha256")
            or manifest["snapshot_id"] != receipt["snapshot_id"]
            or manifest["ttl_days"] != receipt.get("ttl_days")):
        raise ValueError("V3 manifest authority mismatch")
    _assignment(manifest, appid, doc["title"])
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
    parser.add_argument("command", choices=["ingest", "probe", "check-rebind"])
    parser.add_argument("--base")
    parser.add_argument("--snapshot")
    parser.add_argument("--appid")
    parser.add_argument("--title")
    parser.add_argument("--created-at")
    parser.add_argument("--issue-number")
    args = parser.parse_args()
    if args.command == "check-rebind":
        require("writer")
        when = _valid_time(args.created_at)
        if when is None or not re.fullmatch(r"[a-f0-9]{40}", args.base or ""):
            raise ValueError("V3 issue creation/base authority missing")
        if category_policy_at(ROOT, args.base):
            proof = (issue_original_issuance(ROOT, before=args.base, snapshot=args.snapshot or "",
                       appid=args.appid or "", title=args.title, when=when)
                     if APPID.fullmatch(args.issue_number or "") else None)
            print(json.dumps({"compatible": bool(proof), "reason": None if proof else
                              "V3 incompatible snapshot: no durable original owner issue"}))
            return
        try:
            historical_assignment(ROOT, current_commit=args.base, prior_commit=args.base,
                                  snapshot=args.snapshot or "", appid=args.appid or "",
                                  title=args.title, when=when)
        except IncompatibleSnapshot as exc:
            proof = (issue_original_issuance(ROOT, before=args.base, snapshot=args.snapshot or "",
                       appid=args.appid or "", title=args.title, when=when)
                     if APPID.fullmatch(args.issue_number or "") else None)
            print(json.dumps({"compatible": bool(proof), "reason": None if proof else str(exc)}))
        else:
            print(json.dumps({"compatible": True}))
    elif args.command == "probe":
        print(json.dumps({"enabled": enabled("writer"),
                          "deep_enabled": enabled("deep")}, sort_keys=True))
    else:
        result = ingest_pending(ROOT)
        print(json.dumps(result, ensure_ascii=False, sort_keys=True))



if __name__ == "__main__":
    main()

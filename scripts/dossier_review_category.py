"""Derived review-category evidence from the existing committed Steam index.

No independent state table, network request, cache refresh, or analyst input.
The original native enum is authoritative; percentages are not categories.
"""
from collections import defaultdict
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re
import subprocess

INDEX = Path("data/production/shortlist/index.json")
MANIFEST = Path("data/production/pre_ai/taste_steam_review_dossier_work.json")
FIELD = "native_review_observations"
SOURCE = "storebrowse_summary_filtered"
MAX_AGE = timedelta(hours=30)
# Original historical issuance was validated under its then-current rule.
HISTORICAL_MAX_AGE = timedelta(hours=18)
SHA = re.compile(r"[0-9a-f]{40}\Z")
APPID = re.compile(r"[1-9][0-9]*\Z")


def utc(value):
    try:
        if not isinstance(value, str):
            return None
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return dt.astimezone(timezone.utc) if dt.tzinfo else None
    except (ValueError, TypeError, OverflowError):
        return None


def observations(doc, *, at, commit, max_age=MAX_AGE):
    """Validate actual per-App observations at the specified source boundary."""
    if not isinstance(doc, dict):
        return {}
    stamp = utc(doc.get("source_updated_at_utc"))
    rows = doc.get(FIELD)
    if (stamp is None or stamp > at or at - stamp > max_age
            or not isinstance(rows, dict)):
        return {}
    out = {}
    for aid, row in rows.items():
        if not isinstance(aid, str) or not APPID.fullmatch(aid) or not isinstance(row, dict):
            continue
        if row.get("appid") != aid or row.get("source") != SOURCE:
            continue
        seen = utc(row.get("observed_at_utc"))
        score, count = row.get("review_score"), row.get("review_count")
        if (seen is None or seen > stamp or at - seen > max_age
                or type(score) is not int or not 0 <= score <= 9
                or type(count) is not int or count < 0
                or (score == 0) != (count < 10)):
            continue
        out[aid] = {"appid": aid, "source": SOURCE, "review_score": score,
                    "review_count": count, "observed_at_utc": seen.isoformat(),
                    "source_updated_at_utc": stamp.isoformat(),
                    "source_commit": commit}
    return out


class CategoryHistory:
    """Reconstruct the first real observation after acceptance, even across exits.

    The current source must be committed and fresh. Only immutable first-parent
    source history supplies an original or monitoring baseline. No daily reset
    or fictional retroactive rating; unavailable history means unknown.
    """
    def __init__(self, root, now):
        self.root = Path(root)
        self.now = now
        self.current = {}
        self.history = defaultdict(dict)
        self.conflicts = set()
        self.head = None
        try:
            raw = (self.root / INDEX).read_bytes()
            doc = json.loads(raw)
            if not isinstance(doc, dict) or not doc.get(FIELD):
                return
            self.head = self.git("rev-parse", "HEAD").decode().strip()
            if (not SHA.fullmatch(self.head)
                    or self.git("rev-parse", "--is-shallow-repository").decode().strip() != "false"
                    or self.git("show", self.head + ":" + str(INDEX)) != raw):
                return
            self.current = observations(doc, at=now, commit=self.head)
            if not self.current:
                return
            # Bound the historical walk to the introduction of the actual
            # observation field. The old numeric-only indexes are irrelevant.
            additions = self.git("log", "--first-parent", "--reverse", "--format=%H",
                                 "-S", '"' + FIELD + '"', self.head, "--", str(INDEX)).decode().splitlines()
            if not additions:
                self.current = {}
                return
            start = additions[0]
            commits = self.git("log", "--first-parent", "--format=%H", self.head,
                               "--", str(INDEX)).decode().splitlines()
            if start not in commits:
                self.current = {}
                return
            for commit in reversed(commits[:commits.index(start) + 1]):
                old = json.loads(self.git("show", commit + ":" + str(INDEX)))
                if not isinstance(old, dict):
                    continue
                stamp = utc(old.get("source_updated_at_utc"))
                if stamp is None or stamp > now:
                    continue
                for aid, row in observations(old, at=stamp, commit=commit, max_age=HISTORICAL_MAX_AGE).items():
                    clock = row["observed_at_utc"]
                    prior = self.history[aid].get(clock)
                    if prior is not None and any(prior[k] != row[k] for k in ("review_score", "review_count")):
                        self.conflicts.add((aid, clock))
                    elif prior is None:
                        self.history[aid][clock] = row
            self.current = {aid: row for aid, row in self.current.items()
                            if (aid, row["observed_at_utc"]) not in self.conflicts
                            and row["observed_at_utc"] in self.history.get(aid, {})}
        except (ValueError, OSError, TypeError, AttributeError, subprocess.SubprocessError):
            self.current = {}

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.root), *args],
                                       stderr=subprocess.DEVNULL)

    def original(self, appid, receipt, accepted_at):
        """Use only the original committed assignment source, not today's score."""
        if not isinstance(receipt, dict) or not self.head:
            return None
        try:
            issuance = receipt.get("original_issuance")
            pin = (issuance.get("pin") if isinstance(issuance, dict) else
                   receipt.get("manifest_authority_commit") or receipt.get("source_commit"))
            if not isinstance(pin, str) or not SHA.fullmatch(pin):
                return None
            if subprocess.run(["git", "-C", str(self.root), "merge-base", "--is-ancestor",
                               pin, self.head], stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL).returncode != 0:
                return None
            authority = (pin if isinstance(issuance, dict) else
                         self.git("log", "-1", "--format=%H", pin, "--", str(MANIFEST)).decode().strip())
            manifest = json.loads(self.git("show", authority + ":" + str(MANIFEST)))
            prepared = (utc(issuance.get("issued_at_utc")) if isinstance(issuance, dict)
                        else utc(manifest.get("prepared_at_utc")))
            if (manifest.get("snapshot_id") != receipt.get("snapshot_id")
                    or prepared is None or prepared > accepted_at):
                return None
            index = json.loads(self.git("show", authority + ":" + str(INDEX)))
            # Bind issuance-time validation to the contract committed at that
            # authority, never retroactively extend an earlier 18h issuance.
            contract = json.loads(self.git("show", authority + ":config/dossier_v3_canonical_contract.json"))
            hours = contract.get("source_authority", {}).get("review_category_evidence", {}).get("maximum_observation_age_hours")
            if hours not in (18, 30) or type(hours) is not int:
                return None
            row = observations(index, at=prepared, commit=authority, max_age=timedelta(hours=hours)).get(appid)
            if row and (appid, row["observed_at_utc"]) not in self.conflicts:
                return {**row, "kind": "original_assignment"}
        except (ValueError, TypeError, KeyError, OSError, AttributeError, subprocess.SubprocessError):
            return None
        return None

    def evidence(self, appid, accepted_at, *, receipt=None):
        current = self.current.get(appid)
        if current is None or accepted_at is None or accepted_at > self.now:
            return None
        baseline = self.original(appid, receipt, accepted_at)
        if baseline is None:
            rows = [r for clock, r in self.history.get(appid, {}).items()
                    if (appid, clock) not in self.conflicts
                    and utc(clock) >= accepted_at]
            if not rows:
                return None
            baseline = {**min(rows, key=lambda r: r["observed_at_utc"]),
                        "kind": "first_monitoring_observation"}
        # A conflicting or older current observation cannot authorize work.
        if utc(current["observed_at_utc"]) < utc(baseline["observed_at_utc"]):
            return None
        return {"baseline": baseline, "current": current,
                "accepted_at_utc": accepted_at.isoformat(),
                "changed": (utc(current["observed_at_utc"]) > utc(baseline["observed_at_utc"])
                            and current["review_score"] != baseline["review_score"])}

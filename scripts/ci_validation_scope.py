"""Route existing read-only CI by the exact checked-out PR diff, never by title.
Unknown paths, non-PR events and unavailable base proofs retain the full suite.
"""
import json
import os
import re
import subprocess
from pathlib import Path

BROWSER = frozenset({
    "web/app.js", "web/index.html",
    "web/progressive-personalization-ui.js", "web/progressive-personalization-ui.test.js",
    "web/deferred-feed-mobile.test.js", "web/site-design-browser.test.js",
    "web/deep-history-ui.js", "web/deep-history-ui.test.js", "web/deep-history.css",
    "web/purchase-v3-ui.js", "web/purchase-v3-ui.css",
    "web/package-deal-ui.js", "web/purchase-options.css", "web/score-details.css",
})
PURCHASE = frozenset({
    "scripts/purchase_v3_publication.py", "scripts/test_purchase_v3_publication.py",
    "scripts/render_purchase_v3_ui_preview.cjs",
    "scripts/collect_purchase_offer_v3_shadow.py",
})
# The package-value workflow exercises the V3 producer/preview and ranking.
# These paths cannot alter the historical PASS2 migration or profile authority.
# They CAN affect a real visual build, so the site producer check stays on.
REPORT = "reviews/worker_reports/purchase-v3-expired-offers-filter-01.md"
REPORTS = frozenset({
    REPORT,
    "reviews/worker_reports/purchase-ui-compact-details-sort-alternatives-01.md",
    "reviews/worker_reports/purchase-v3-savings-sort-integrity-01.md",
})
# This test is run by the package-value workflow on its own path.
# It has no production entry point. Allow it alongside proved browser changes,
# never use a test-only diff to infer a browser change.
BROWSER_COMPANION_TESTS = frozenset({"scripts/test_fixed_package_purchase_options.py"})


VISUAL_PRODUCER = "scripts/build_final_visual_payload.py"
VISUAL_SAVINGS_ANCHOR = (b"    project_v3_catalog(ready, ready[\x27items\x27], previous_visual, datetime.now(timezone.utc))\n")
VISUAL_SAVINGS_HOOK = b"    purchase_v3_publication.project_selected_offer_savings(ready)\n"


def exact_visual_savings_hook(before, after):
    """Permit only the exact additive commercial projection call, no other byte change."""
    return (before.count(VISUAL_SAVINGS_ANCHOR) == 1
            and VISUAL_SAVINGS_HOOK not in before
            and after == before.replace(VISUAL_SAVINGS_ANCHOR,
                                        VISUAL_SAVINGS_ANCHOR + VISUAL_SAVINGS_HOOK, 1))


def verified_visual_savings_hook(paths):
    if VISUAL_PRODUCER not in paths:
        return False
    before = subprocess.check_output(["git", "show", "HEAD^1:" + VISUAL_PRODUCER])
    after = subprocess.check_output(["git", "show", "HEAD:" + VISUAL_PRODUCER])
    return exact_visual_savings_hook(before, after)


# Manual RESUME transport is covered by the dedicated Deep Lite CI.
# Prove the exact diff, including shared contracts and semantic handoff.
RESUME_TRIGGER = frozenset({
    "config/deep_lite_contract.json",
    "config/deep_lite_worker_prompt.md",
    "config/deep_lite_resume_worker_prompt.md",
    "scripts/deep_lite_resume_bridge.js",
    "scripts/test_deep_lite_resume_direct.cjs",
})
RESUME_OWNERSHIP = "config/execution_ownership_contract.json"
RESUME_PATHS = RESUME_TRIGGER | frozenset({
    RESUME_OWNERSHIP, "CHAT_PROTOCOL.md", "CURRENT_TASK.md",
    "PROJECT_DECISIONS.md", "PROJECT_ROUTES.md",
    "scripts/ci_validation_scope.py", "scripts/test_ci_validation_scope.py",
})


def resume_candidate(paths):
    changed = frozenset(p for p in paths if not re.fullmatch(
        r"reviews/worker_reports/deep-lite-resume-[a-z0-9-]+\.md", p
    ))
    return bool(changed & RESUME_TRIGGER) and changed <= RESUME_PATHS


def only_json_fields_changed(before, after, section, fields):
    def without_transport(raw):
        doc = json.loads(raw)
        node = doc
        for key in section:
            node = node[key]
        if not isinstance(node, dict):
            raise TypeError("expected transport object")
        for key in fields:
            node.pop(key, None)
        return json.dumps(doc, sort_keys=True, separators=(",", ":"))

    return without_transport(before) == without_transport(after)


def only_resume_handoff_changed(before, after):
    def without_handoff(raw):
        lines = raw.splitlines(keepends=True)
        if sum(line.startswith("**RESUME:**") for line in lines) != 1:
            raise ValueError("unrecognized RESUME handoff")
        return [line for line in lines if not line.startswith("**RESUME:**")]

    return without_handoff(before) == without_handoff(after)


def resume_transport_proof(paths):
    # checked_out_paths already verified the PR merge's exact first parent.
    # No PR title, number or branch name is evidence.
    paths = frozenset(paths)
    if not resume_candidate(paths):
        return False

    def versions(path):
        return tuple(subprocess.check_output(
            ["git", "show", f"{ref}:{path}"], text=True
        ) for ref in ("HEAD^1", "HEAD"))

    if RESUME_OWNERSHIP in paths and not only_json_fields_changed(
        *versions(RESUME_OWNERSHIP),
        ("explicit_manual_semantic_worker_chats", "deep_lite_one_shot",
         "conditional_persistent_resume"), {"worker_may"},
    ):
        return False
    if "config/deep_lite_contract.json" in paths and not only_json_fields_changed(
        *versions("config/deep_lite_contract.json"),
        ("manual_execution", "resume"),
        {"journal", "transport", "journal_filename", "failed_save",
         "owner_transport_correction"},
    ):
        return False
    if "config/deep_lite_worker_prompt.md" in paths and not only_resume_handoff_changed(
        *versions("config/deep_lite_worker_prompt.md")
    ):
        return False
    return True


def classify(paths, *, visual_savings_hook=False, resume_proved=False):
    if resume_proved and resume_candidate(frozenset(paths)):
        return "deep_lite_resume_only", False, True
    changed = frozenset(paths) - REPORTS
    if (visual_savings_hook and VISUAL_PRODUCER in changed
            and "scripts/purchase_v3_publication.py" in changed):
        changed = changed - {VISUAL_PRODUCER}
    if changed and changed <= BROWSER:
        return "browser_only", False, False
    if changed & BROWSER and changed <= BROWSER | BROWSER_COMPANION_TESTS:
        return "browser_only", False, False
    if changed and changed <= BROWSER | PURCHASE:
        return "purchase_v3_only", False, True
    return "full", True, True


def checked_out_paths():
    if os.environ.get("GITHUB_EVENT_NAME") != "pull_request":
        return []
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())
    base = event["pull_request"]["base"]["sha"]
    if not re.fullmatch(r"[a-f0-9]{40}", base):
        return []
    # checkout's PR merge commit has the exact base as its first parent.
    # If a head-only checkout, stale base or other topology is used, run all.
    first_parent = subprocess.check_output(
        ["git", "rev-parse", "HEAD^1"], text=True
    ).strip()
    if first_parent != base:
        return []
    raw = subprocess.check_output(
        ["git", "diff", "--name-only", "--no-renames", "-z", base, "HEAD"]
    )
    return raw.decode("utf-8").rstrip("\0").split("\0") if raw else []


# PASS2 still consumes legacy Lean/strict evidence and must keep the compatibility
# and inactive-activation guards. V2 issuer/replay/writer suites are sandbox-only.
# Only a proved exact PASS2-only change can omit those independent suites.
def full_notes_v2(paths):
    return frozenset(paths) != {"scripts/progressive_pass2.py"}


# Live V3 collection parity is a commercial collector audit, not a second
# Deep Lite publication/score test. Unknown paths or unproved diffs run it.
PURCHASE_LIVE_NONCOMMERCIAL = BROWSER | frozenset({
    "scripts/deep_lite.py", "scripts/deep_lite_last_accepted.py",
    "scripts/ingest_deep_lite.py", "scripts/build_site_status.py",
    "scripts/deep_lite_resume_bridge.js", "scripts/test_deep_lite_resume_direct.cjs",
    "scripts/test_deep_lite_last_accepted.py", "config/deep_lite_contract.json",
    "config/deep_lite_worker_prompt.md", "config/deep_lite_resume_worker_prompt.md",
    "scripts/test_purchase_v3_publication.py", "scripts/render_purchase_v3_ui_preview.cjs",
    "scripts/test_fixed_package_purchase_options.py",
})
PURCHASE_LIVE_COMPANIONS = frozenset({
    "CURRENT_TASK.md", "PROJECT_DECISIONS.md", "PROJECT_ROUTES.md",
    "scripts/ci_validation_scope.py", "scripts/test_ci_validation_scope.py",
    ".github/workflows/validate-package-purchase-value.yml",
    ".github/workflows/validate-site-publication-resilience.yml",
})
PURCHASE_PARITY_HARNESS = "scripts/test_purchase_v3_real_response_parity.py"
# Exact successful real capture/replay: run 48517825840, 509 personal families,
# 100 identical selected offers, no scoring HTTP. Only these same harness
# bytes are exempt when included in an otherwise noncommercial integration.
PURCHASE_VERIFIED_HARNESS = "7d3db682509eb503219bd50c7b00b4d3d1bf0d88"


def full_purchase_live(paths, *, ownership_proved=False, harness_proved=False):
    changed = frozenset(p for p in paths if not re.fullmatch(
        r"reviews/worker_reports/(?:deep-lite|purchase-ui)-[a-z0-9-]+\.md", p
    ))
    if not changed & PURCHASE_LIVE_NONCOMMERCIAL:
        return True
    allowed = PURCHASE_LIVE_NONCOMMERCIAL | PURCHASE_LIVE_COMPANIONS
    if ownership_proved:
        allowed |= {RESUME_OWNERSHIP}
    if harness_proved:
        allowed |= {PURCHASE_PARITY_HARNESS}
    return not changed <= allowed


def purchase_checked_out_paths():
    """Prove the actual PR merge delta even if main advanced after the event.

    Only this live-audit route supports forward base drift. Other CI scope
    gates retain their original strict event-base rule. The exact event head
    must be the second parent of the checked-out two-parent PR merge; the
    event base must be an ancestor of its first parent, not a divergent base.
    """
    if os.environ.get("GITHUB_EVENT_NAME") != "pull_request":
        return []
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())
    pr = event["pull_request"]
    base, head = pr["base"]["sha"], pr["head"]["sha"]
    if not all(re.fullmatch(r"[a-f0-9]{40}", sha) for sha in (base, head)):
        return []
    parents = subprocess.check_output(
        ["git", "rev-list", "--parents", "-n", "1", "HEAD"], text=True
    ).split()
    if len(parents) != 3 or parents[2] != head:
        return []
    actual_base = parents[1]
    if actual_base != base:
        # checkout targets the GitHub-generated merge ref for this PR. Only
        # forward ancestry is accepted; head-only or divergent checkouts
        # cannot reduce coverage.
        if subprocess.run(["git", "merge-base", "--is-ancestor", base, actual_base],
                          check=False).returncode != 0:
            return []
    raw = subprocess.check_output(
        ["git", "diff", "--name-only", "--no-renames", "-z", actual_base, "HEAD"]
    )
    return raw.decode("utf-8").rstrip("\0").split("\0") if raw else []


def purchase_live_scope():
    try:
        paths = purchase_checked_out_paths()
        if not paths:
            print("V3 audit scope: missing or unproved merge delta", file=__import__("sys").stderr)
            return True
        ownership = RESUME_OWNERSHIP not in paths or only_json_fields_changed(
            *(subprocess.check_output(["git", "show", f"{ref}:{RESUME_OWNERSHIP}"], text=True)
              for ref in ("HEAD^1", "HEAD")),
            ("explicit_manual_semantic_worker_chats", "deep_lite_one_shot",
             "conditional_persistent_resume"), {"worker_may"},
        )
        harness = PURCHASE_PARITY_HARNESS not in paths or (
            subprocess.check_output(["git", "show", f"{PURCHASE_VERIFIED_HARNESS}:{PURCHASE_PARITY_HARNESS}"])
            == subprocess.check_output(["git", "show", f"HEAD:{PURCHASE_PARITY_HARNESS}"])
        )
        required = full_purchase_live(paths, ownership_proved=ownership, harness_proved=harness)
        print(f"V3 audit scope: paths={len(paths)} ownership_proved={ownership} "
              f"harness_proved={harness} required={required}", file=__import__("sys").stderr)
        return required
    except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError) as exc:
        print(f"V3 audit scope: unproved input ({type(exc).__name__})", file=__import__("sys").stderr)
        return True



# Owner decision 2026-12-10: one relevant CI suite per responsibility.
# A common ownership file must not trigger old Dossier/translation suites
# when its ONLY semantic delta is the Deep Lite owner subtree.
LITE_CI_SOURCE = frozenset({
    "config/deep_lite_contract.json",
    "config/deep_lite_worker_prompt.md",
    "config/deep_lite_resume_worker_prompt.md",
    "config/deep_lite_resume_legacy_worker_prompt.md",
    "scripts/deep_lite.py",
    "scripts/ingest_deep_lite.py",
    "scripts/deep_lite_last_accepted.py",
    "scripts/deep_lite_reserved_batches.py",
    "scripts/deep_lite_resume_bridge.js",
    "scripts/deep_lite_resume.py",
    "scripts/deep_lite_resume_pack.cjs",
    "scripts/persist_deep_lite.sh",
})
LITE_CI_COMPANIONS = frozenset({
    RESUME_OWNERSHIP, "CHAT_PROTOCOL.md", "PROJECT_DECISIONS.md", "PROJECT_ROUTES.md",
    "docs/deep_lite_minimum_checks.md",
    "scripts/ci_validation_scope.py", "scripts/test_ci_validation_scope.py",
    "scripts/test_deep_lite.py", "scripts/test_deep_lite_last_accepted.py",
    "scripts/test_deep_lite_resume.py", "scripts/test_deep_lite_resume_bridge.cjs",
    "scripts/test_deep_lite_resume_direct.cjs", "scripts/test_deep_lite_persistence.py",
    "scripts/test_deep_lite_reserved_batches.py", "scripts/test_deep_lite_reserved_delivery.cjs",
    "scripts/test_deep_lite_legacy_compatibility.py", "scripts/test_deep_lite_archived_replay.py",
    "reviews/worker_reports/deep-lite-resume-fixed-reserved-batches-01.md",
    ".github/workflows/validate-backlog-disposition.yml",
    ".github/workflows/validate-site-tasks-page.yml",
    ".github/workflows/validate-execution-ownership.yml",
    ".github/workflows/validate-dossier-v3-batch.yml",
    ".github/workflows/validate-dossier-v3-issue-queue.yml",
    ".github/workflows/validate-dossier-old6-control.yml",
    ".github/workflows/validate-dossier-v3-canonical.yml",
    ".github/workflows/validate-progressive-pass2-core.yml",
    ".github/workflows/validate-deep-lite.yml",
    ".github/workflows/validate-site-publication-resilience.yml",
})


def lite_ci_candidate(paths, ownership_versions=None):
    changed = frozenset(paths)
    if not changed & LITE_CI_SOURCE or not changed <= LITE_CI_SOURCE | LITE_CI_COMPANIONS:
        return False
    if RESUME_OWNERSHIP in changed:
        if ownership_versions is None:
            return False
        return only_json_fields_changed(
            *ownership_versions, ("explicit_manual_semantic_worker_chats",),
            {"deep_lite_one_shot"})
    return True


def lite_ci_diff():
    """Exact event-head or GitHub merge checkout. No title/branch exceptions.

    On head-only tests compare the unique merge base; on merge tests compare
    its exact first parent, proving any event-base advancement is ancestral.
    Missing/ambiguous evidence deliberately keeps all tests.
    """
    if os.environ.get("GITHUB_EVENT_NAME") != "pull_request":
        return None
    pr = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())["pull_request"]
    base, head = pr["base"]["sha"], pr["head"]["sha"]
    if not all(re.fullmatch(r"[a-f0-9]{40}", s) for s in (base, head)):
        return None
    parents = subprocess.check_output(
        ["git", "rev-list", "--parents", "-n", "1", "HEAD"], text=True).split()
    if parents[0] == head:
        bases = subprocess.check_output(
            ["git", "merge-base", "--all", base, head], text=True).split()
        if len(bases) != 1:
            return None
        before = bases[0]
    elif len(parents) == 3 and parents[2] == head:
        before = parents[1]
        if before != base and subprocess.run(
            ["git", "merge-base", "--is-ancestor", base, before], check=False
        ).returncode != 0:
            return None
    else:
        return None
    after = parents[0]
    raw = subprocess.check_output(
        ["git", "diff", "--name-only", "--no-renames", "-z", before, after])
    paths = raw.decode("utf-8").rstrip("\0").split("\0") if raw else []
    return before, after, paths


def lite_ci_scope():
    try:
        diff = lite_ci_diff()
        if diff is None:
            return False
        before, after, paths = diff
        ownership = None
        if RESUME_OWNERSHIP in paths:
            ownership = tuple(subprocess.check_output(
                ["git", "show", f"{rev}:{RESUME_OWNERSHIP}"], text=True
            ) for rev in (before, after))
        return lite_ci_candidate(paths, ownership)
    except (OSError, ValueError, TypeError, KeyError, IndexError, subprocess.SubprocessError):
        return False


def main():
    lite_only = lite_ci_scope()
    if __import__('sys').argv[1:] == ['--deep-lite-only']:
        print(f'CI_DEEP_LITE_ONLY={lite_only}; unrelated suites run only when scope is not proved')
        with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as out:
            out.write(f'deep_lite_only={str(lite_only).lower()}\n')
        return
    paths = []
    try:
        paths = checked_out_paths()
        kind, full_pass2, full_site = classify(
            paths, visual_savings_hook=verified_visual_savings_hook(paths),
            resume_proved=resume_transport_proof(paths))
    except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError):
        paths = []
        kind, full_pass2, full_site = "full", True, True
    if lite_only:
        kind, full_pass2, full_site = "deep_lite_code", False, True
    print(f"CI_VALIDATION_SCOPE={kind} full_pass2={full_pass2} full_site={full_site}")
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as out:
        out.write(f"full_pass2={str(full_pass2).lower()}\n")
        out.write(f"full_site={str(full_site).lower()}\n")
        out.write(f"full_notes_v2={str(full_notes_v2(paths)).lower()}\n")
        out.write(f"deep_lite_only={str(lite_only).lower()}\n")


if __name__ == "__main__":
    main()

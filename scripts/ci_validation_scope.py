"""Route existing read-only CI by the exact checked-out PR diff, never by title.
Unknown paths, non-PR events and unavailable base proofs retain the full suite.
"""
import json
import os
import re
import subprocess
from pathlib import Path

BROWSER = frozenset({
    "web/app.js", "web/index.html", "web/styles.css",
    "web/daily-design.css", "web/feed-sync.css", "web/feed-bootstrap.js",
    "web/site-deep-status-browser-feed-refresh.test.js", "web/site-deep-count-queue.test.js",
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
# A bounded routing change paired with its tests and actual browser code may
# omit the unrelated full producer rebuild; other shared CI coverage stays on.
BROWSER_ROUTING_COMPANIONS = frozenset({"scripts/ci_validation_scope.py",
                                       "scripts/test_ci_validation_scope.py"})


def without_worker_reports(paths):
    # Direct Markdown worker reports are documentation, not producer inputs.
    # Do not accept arbitrary reviews, nested paths, or other file types.
    return frozenset(p for p in paths if not re.fullmatch(
        r"reviews/worker_reports/[a-zA-Z0-9][a-zA-Z0-9_-]*\.md", p
    ))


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
    changed = without_worker_reports(paths)
    if (visual_savings_hook and VISUAL_PRODUCER in changed
            and "scripts/purchase_v3_publication.py" in changed):
        changed = changed - {VISUAL_PRODUCER}
    if changed and changed <= BROWSER:
        return "browser_only", False, False
    if changed & BROWSER and changed <= BROWSER | BROWSER_COMPANION_TESTS:
        return "browser_only", False, False
    if (changed & BROWSER and BROWSER_ROUTING_COMPANIONS <= changed
            and changed <= BROWSER | BROWSER_COMPANION_TESTS | BROWSER_ROUTING_COMPANIONS):
        return "browser_scope_update", True, False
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


# Status write/readback is downstream of all commercial collection and scoring.
# Permit only the reviewed byte-exact workflow substitution and exact helper,
# CI and regression files. Any additional commercial/shared path still requires
# live parity. This is not a general exemption for visual workflow changes.
STATUS_READBACK_RUNTIME = ".github/workflows/build-daily-visual-payload.yml"
STATUS_READBACK_HELPER = "scripts/build_site_status_verified.py"
STATUS_READBACK_TEST = "scripts/test_site_publication_resilience.py"
STATUS_READBACK_CI = ".github/workflows/validate-site-publication-resilience.yml"
STATUS_READBACK_REPORT = "reviews/worker_reports/full-visual-status-readback-runtime-20261211-chat1.md"
STATUS_READBACK_FILES = {
    STATUS_READBACK_HELPER: "873d4fcc2fcbe0e59cee665bf75edfa493288df3",
    STATUS_READBACK_TEST: "a0c46689c077fa685f459e62f662066bb2d1eb98",
    STATUS_READBACK_CI: "2ab98570bf44976642305bbf87845e3278b98905",
}
# The historical CI partition is validation-only; require both exact blob
# identities when combined with the reviewed status-readback substitution.
STATUS_READBACK_DEEP_CI = ".github/workflows/validate-deep-lite.yml"
STATUS_READBACK_DEEP_CI_BLOBS = (
    "696b6aa61d6a31b2cec1f53bcad5191a0153b414",
    "92b510ef6fdeb281b14201b57248eb77941956de",
)
STATUS_READBACK_PATHS = frozenset({
    STATUS_READBACK_RUNTIME, *STATUS_READBACK_FILES, STATUS_READBACK_REPORT,
})
STATUS_READBACK_BEFORE = (
    b"          python scripts/build_site_status.py\n"
    b"          python scripts/build_site_status.py --validate-current data/production/site/current_status.json"
)
STATUS_READBACK_AFTER = (
    b"          # The writer already independently revalidates the full canonical status.\n"
    b"          # Verify the exact saved bytes and current source bindings without a third\n"
    b"          # full Deep/Dossier projection in a fresh Python process.\n"
    b"          python scripts/build_site_status_verified.py"
)


def exact_status_readback_workflow(before, after):
    return (before.count(STATUS_READBACK_BEFORE) == 1
            and after == before.replace(STATUS_READBACK_BEFORE, STATUS_READBACK_AFTER, 1))


def status_readback_proof(paths):
    if not {STATUS_READBACK_RUNTIME, *STATUS_READBACK_FILES} <= frozenset(paths):
        return False
    before, after = (subprocess.check_output(
        ["git", "show", f"{ref}:{STATUS_READBACK_RUNTIME}"]
    ) for ref in ("HEAD^1", "HEAD"))
    if STATUS_READBACK_DEEP_CI in paths:
        actual = tuple(subprocess.check_output(
            ["git", "rev-parse", ref + ":" + STATUS_READBACK_DEEP_CI], text=True
        ).strip() for ref in ("HEAD^1", "HEAD"))
        if actual != STATUS_READBACK_DEEP_CI_BLOBS:
            return False
    return exact_status_readback_workflow(before, after) and all(
        subprocess.check_output(["git", "rev-parse", "HEAD:" + path], text=True).strip() == sha
        for path, sha in STATUS_READBACK_FILES.items()
    )


def full_purchase_live(paths, *, ownership_proved=False, harness_proved=False, status_readback_proved=False):
    changed = without_worker_reports(paths)
    if STATUS_READBACK_RUNTIME in changed:
        # This specific substitution is exempt only as an isolated delta.
        # Do not combine it with even ordinarily exempt semantic changes.
        return not (status_readback_proved
                    and {STATUS_READBACK_RUNTIME, *STATUS_READBACK_FILES} <= changed
                    and changed <= STATUS_READBACK_PATHS | {
                        "scripts/ci_validation_scope.py", "scripts/test_ci_validation_scope.py",
                        STATUS_READBACK_DEEP_CI,
                    })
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

    Used by live purchase audit and the browser-only site build decision.
    Other CI scope gates retain their original strict event-base rule. The exact event head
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
        status_readback = status_readback_proof(paths)
        required = full_purchase_live(paths, ownership_proved=ownership, harness_proved=harness,
                                      status_readback_proved=status_readback)
        print(f"V3 audit scope: paths={len(paths)} ownership_proved={ownership} "
              f"harness_proved={harness} required={required}", file=__import__("sys").stderr)
        return required
    except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError) as exc:
        print(f"V3 audit scope: unproved input ({type(exc).__name__})", file=__import__("sys").stderr)
        return True


def browser_site_scope():
    """Reuse exact event-head/ancestral-base proof for the site rebuild only."""
    kind, _, _ = classify(purchase_checked_out_paths())
    return kind if kind in {"browser_only", "browser_scope_update"} else None


def main():
    paths = []
    try:
        paths = checked_out_paths()
        kind, full_pass2, full_site = classify(
            paths, visual_savings_hook=verified_visual_savings_hook(paths),
            resume_proved=resume_transport_proof(paths))
    except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError):
        paths = []
        kind, full_pass2, full_site = "full", True, True
    # The event base can lag the actual PR merge parent as main advances.
    # Reuse the already verified live-audit diff: never include unrelated
    # upstream data commits in the browser-only decision. Keep other lanes
    # fail-closed when their original strict topology proof is unavailable.
    try:
        browser_kind = browser_site_scope()
    except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError):
        browser_kind = None
    if kind in {"browser_only", "browser_scope_update"} and browser_kind is None:
        kind, full_pass2, full_site = "full", True, True
    elif full_site and browser_kind is not None:
        kind, full_site = browser_kind + "_proved_merge", False
    print(f"CI_VALIDATION_SCOPE={kind} full_pass2={full_pass2} full_site={full_site}")
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as out:
        out.write(f"full_pass2={str(full_pass2).lower()}\n")
        out.write(f"full_site={str(full_site).lower()}\n")
        out.write(f"full_notes_v2={str(full_notes_v2(paths)).lower()}\n")


if __name__ == "__main__":
    main()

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


def classify(paths, *, visual_savings_hook=False):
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


def main():
    paths = []
    try:
        paths = checked_out_paths()
        kind, full_pass2, full_site = classify(
            paths, visual_savings_hook=verified_visual_savings_hook(paths))
    except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError):
        paths = []
        kind, full_pass2, full_site = "full", True, True
    print(f"CI_VALIDATION_SCOPE={kind} full_pass2={full_pass2} full_site={full_site}")
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as out:
        out.write(f"full_pass2={str(full_pass2).lower()}\n")
        out.write(f"full_site={str(full_site).lower()}\n")
        out.write(f"full_notes_v2={str(full_notes_v2(paths)).lower()}\n")


if __name__ == "__main__":
    main()

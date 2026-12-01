#!/usr/bin/env python3
"""Offline regression for first Pages deploy, metadata delay, and job reruns."""
from __future__ import annotations

import re
from pathlib import Path

from pages_artifact_identity import artifact_name, inspect_artifacts

RUN_ID = 46643254438
HEAD_SHA = "a" * 40


def item(attempt: int, *, run_id: int = RUN_ID, head_sha: str = HEAD_SHA) -> dict:
    return {
        "id": 15486785712 + attempt,
        "name": artifact_name(attempt),
        "expired": False,
        "workflow_run": {"id": run_id, "head_sha": head_sha},
    }


def rejected(listing: dict, attempt: int) -> None:
    try:
        inspect_artifacts(listing, run_id=RUN_ID, attempt=attempt, head_sha=HEAD_SHA)
    except ValueError:
        return
    raise AssertionError("invalid/duplicate Pages artifact must fail closed")


def main() -> None:
    assert artifact_name(1) == "github-pages-attempt-1"
    assert artifact_name(2) == "github-pages-attempt-2"
    assert inspect_artifacts({"artifacts": []}, run_id=RUN_ID, attempt=1, head_sha=HEAD_SHA) == "pending"
    assert inspect_artifacts({"artifacts": [item(1)]}, run_id=RUN_ID, attempt=1, head_sha=HEAD_SHA) == "ready"

    # Reruns share the same run ID but not the artifact name. A prior attempt
    # cannot confuse the current deploy-pages@v4 artifact lookup.
    assert inspect_artifacts({"artifacts": [item(1)]}, run_id=RUN_ID, attempt=2, head_sha=HEAD_SHA) == "pending"
    assert inspect_artifacts({"artifacts": [item(1), item(2)]}, run_id=RUN_ID, attempt=2, head_sha=HEAD_SHA) == "ready"
    rejected({"artifacts": [item(2), item(2)]}, 2)
    rejected({"artifacts": [item(2, run_id=RUN_ID + 1)]}, 2)
    rejected({"artifacts": [item(2, head_sha="b" * 40)]}, 2)
    rejected({"artifacts": [{**item(2), "expired": True}]}, 2)
    rejected({"artifacts": [{**item(2), "id": 0}]}, 2)
    rejected({}, 2)

    # Keep both ends of the Pages action handoff wired to the same attempt name.
    workflow = (Path(__file__).resolve().parents[1] / ".github/workflows/deploy-visual.yml").read_text(
        encoding="utf-8"
    )
    name = "github-pages-attempt-${{ github.run_attempt }}"
    assert re.search(r"uses: actions/upload-pages-artifact@v3\s+with:\s+name: " + re.escape(name), workflow)
    assert re.search(r"uses: actions/deploy-pages@v4\s+with:\s+artifact_name: " + re.escape(name), workflow)
    assert "python scripts/pages_artifact_identity.py" in workflow
    print("PAGES_ARTIFACT_IDENTITY_TESTS=PASS cases=first,visibility_delay,retry,duplicate,wrong_identity,expired")


if __name__ == "__main__":
    main()

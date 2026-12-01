#!/usr/bin/env python3
"""Fail-closed, attempt-specific Pages artifact metadata preflight."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any


def artifact_name(attempt: int) -> str:
    if type(attempt) is not int or attempt < 1:
        raise ValueError("invalid Pages workflow attempt")
    return f"github-pages-attempt-{attempt}"


def inspect_artifacts(
    listing: dict[str, Any], *, run_id: int, attempt: int, head_sha: str
) -> str:
    """Return pending only for an as-yet invisible artifact, never for a mismatch."""
    if type(run_id) is not int or run_id < 1:
        raise ValueError("invalid Pages workflow run ID")
    if not re.fullmatch(r"[0-9a-f]{40}", head_sha):
        raise ValueError("invalid Pages workflow head SHA")
    name = artifact_name(attempt)
    artifacts = listing.get("artifacts")
    if not isinstance(artifacts, list):
        raise ValueError("missing GitHub Actions artifact listing")
    matches = [
        item for item in artifacts
        if isinstance(item, dict) and item.get("name") == name
    ]
    if not matches:
        return "pending"
    if len(matches) != 1:
        raise ValueError(f"duplicate Pages artifacts for attempt {attempt}: {len(matches)}")
    item = matches[0]
    source = item.get("workflow_run") or {}
    if (
        item.get("expired") is not False
        or type(item.get("id")) is not int
        or item["id"] < 1
        or source.get("id") != run_id
        or source.get("head_sha") != head_sha
    ):
        raise ValueError("Pages artifact provenance or availability mismatch")
    return "ready"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--listing", type=Path, required=True)
    parser.add_argument("--run-id", type=int, required=True)
    parser.add_argument("--attempt", type=int, required=True)
    parser.add_argument("--head-sha", required=True)
    args = parser.parse_args()
    try:
        listing = json.loads(args.listing.read_text(encoding="utf-8"))
        result = inspect_artifacts(
            listing, run_id=args.run_id, attempt=args.attempt, head_sha=args.head_sha
        )
    except (OSError, ValueError, TypeError) as exc:
        parser.exit(1, f"PAGES_ARTIFACT_METADATA=invalid reason={exc}\n")
    print(f"PAGES_ARTIFACT_METADATA={result} attempt={args.attempt}")
    if result == "pending":
        parser.exit(2)


if __name__ == "__main__":
    main()

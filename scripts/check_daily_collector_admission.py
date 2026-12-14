#!/usr/bin/env python3
"""Reject a second collection after a current-day manifest is recorded."""
import json
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ZONE = ZoneInfo("Europe/Samara")


def assert_admissible(manifest, now):
    if now.tzinfo is None:
        raise ValueError("Current time must be timezone aware")
    cycle = now.astimezone(ZONE).date()
    for field in ("started_at_utc", "updated_at_utc"):
        raw = manifest[field]
        stamp = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        if stamp.tzinfo is None:
            raise ValueError("Manifest timestamp must be timezone aware")
        if stamp.astimezone(ZONE).date() >= cycle:
            raise ValueError("Collection already recorded for current day or later")


def main():
    try:
        manifest = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
        assert_admissible(manifest, datetime.now(ZONE))
    except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError) as exc:
        print(f"Collection admission denied: {exc}", file=sys.stderr)
        return 1
    print("Collection admission allowed: prior manifest is from an earlier local day")
    return 0


if __name__ == "__main__":
    sys.exit(main())

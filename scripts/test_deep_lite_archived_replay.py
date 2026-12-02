"""CI-only replay of real archived pilot against its immutable original source.

No live state, result, profile, Dossier or source identity is rewritten. The
historical clock is used only inside this detached replay process; live work
is independently validated against current source and time by the workflow.
"""
from contextlib import ExitStack
from datetime import datetime, timezone
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

import deep_lite
import dossier_v3_canonical
import progressive_pass1
import progressive_pass2
import progressive_personalization
import ingest_deep_lite
import test_deep_lite


def main():
    root = Path(__file__).resolve().parents[1]
    pin = deep_lite.contract()["pilot"]["source_main_sha"]
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=root, text=True).strip()
    if git("rev-parse", "HEAD") != pin:
        raise RuntimeError("archived pilot must run in its exact historical source checkout")
    as_of = datetime.fromisoformat(git("show", "-s", "--format=%cI", pin)).astimezone(timezone.utc)

    class ArchiveDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            return as_of.astimezone(tz) if tz is not None else as_of.astimezone().replace(tzinfo=None)

    with ExitStack() as stack:
        # Validate original real receipts at the source's actual immutable time,
        # not today's date. Expiry and identity checks themselves stay enabled.
        for module in (deep_lite, dossier_v3_canonical, progressive_pass1,
                       progressive_pass2, progressive_personalization):
            if getattr(module, "datetime", None) is datetime:
                stack.enter_context(patch.object(module, "datetime", ArchiveDatetime))
        suite = unittest.defaultTestLoader.loadTestsFromModule(test_deep_lite)
        result = unittest.TextTestRunner(verbosity=2).run(suite)
        if not result.wasSuccessful():
            raise SystemExit(1)
        receipt = ingest_deep_lite.pilot()
        assert len(receipt["accepted"]) == 6 and not receipt["rejected"] and not receipt["duplicate"]
        print("ARCHIVED_PILOT_EXACT_SOURCE_PASS", pin, as_of.isoformat())


if __name__ == "__main__":
    main()

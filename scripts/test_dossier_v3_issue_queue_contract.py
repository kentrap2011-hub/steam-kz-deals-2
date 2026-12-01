#!/usr/bin/env python3
"""Verify inactive transport and shared-writer queue policy without production writes."""
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
WRITER_WORKFLOWS = [
    ".github/workflows/authorize-progressive-pass2-recovery.yml",
    ".github/workflows/build-pre-ai-store-snapshot.yml",
    ".github/workflows/ingest-progressive-pass1.yml",
    ".github/workflows/ingest-progressive-pass2.yml",
    ".github/workflows/ingest-taste-steam-review-dossier-checkpoint.yml",
    ".github/workflows/ingest-dossier-v3.yml",
    ".github/workflows/dossier-lean-writer-auto-ready.yml",
    ".github/workflows/ingest-dossier-v3-issue-queue.yml",
]


class IssueQueueContractTests(unittest.TestCase):
    def test_inactive_contract_blocks_live_issue_transport(self):
        data = json.loads((ROOT / "config/dossier_v3_issue_queue_contract.json").read_text())
        self.assertEqual(data["contract"], "DOSSIER-V3-GITHUB-ISSUE-QUEUE-V1")
        self.assertEqual(data["status"], "implemented_inactive")
        self.assertIs(data["activation_enabled"], False)

    def test_all_shared_writers_use_bounded_fifo_queue(self):
        # GitHub Actions May 2026: queue:max preserves up to 100 pending runs.
        group = re.compile(
            r"(?m)^concurrency:\s*\n"
            r"  group: taste-steam-review-dossier-canonical-writer\s*\n"
            r"  queue: max\s*\n"
            r"  cancel-in-progress: false\s*$"
        )
        for path in WRITER_WORKFLOWS:
            with self.subTest(path=path):
                data = (ROOT / path).read_text(encoding="utf-8")
                self.assertRegex(data, group)
                self.assertNotIn("cancel-in-progress: true", data)

    def test_same_job_canonical_writer_keeps_strict_original(self):
        path = ROOT / ".github/workflows/ingest-dossier-v3-issue-queue.yml"
        data = path.read_text(encoding="utf-8")
        self.assertIn("scripts/dossier_v3_canonical.py ingest", data)
        self.assertIn("scripts/build_progressive_pass2_work.py", data)
        self.assertIn("finalizeQueue", data)
        self.assertIn("has_pending", data)
        self.assertIn("steps.drain.outputs.has_pending == 'true'", data)
        self.assertIn("drainQueue", data)
        self.assertNotIn("actions.createWorkflowDispatch", data)
        self.assertNotIn("git push --force", data)
        self.assertNotIn("git push -f", data)

    def test_manual_prompt_is_activation_gated(self):
        manual = (ROOT / "config/dossier_v3_manual_40_trial_prompt.md").read_text()
        self.assertIn("activation_enabled=true", manual)
        self.assertIn("GitHub Issues replaces every", manual)
        conditional = (ROOT / "config/dossier_v3_manual_issue_transport.md").read_text()
        self.assertIn("queued_for_transport", conditional)
        self.assertIn("40", conditional)


if __name__ == "__main__":
    unittest.main()

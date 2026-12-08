"""Fail-closed routing for read-only V2 compatibility/isolated suites."""
import unittest
from unittest.mock import patch

import ci_validation_scope as scope


class NotesV2ScopeTests(unittest.TestCase):
    def test_only_exact_pass2_change_omits_sandbox(self):
        self.assertFalse(scope.full_notes_v2(["scripts/progressive_pass2.py"]))

    def test_unknown_or_shared_changes_keep_full(self):
        for paths in (
            [],
            ["scripts/progressive_pass2.py", "unknown.py"],
            ["scripts/progressive_pass2.py", "scripts/test_dossier_notes_v2_batch_route.py"],
            ["scripts/dossier_notes_v2_generic_replay.py"],
            ["config/dossier_research_notes_v2_contract.json"],
            ["scripts/dossier_lean_canonical_dual.py"],
            [".github/workflows/validate-dossier-research-notes-v2.yml"],
            ["scripts/ci_validation_scope.py"],
        ):
            with self.subTest(paths=paths):
                self.assertTrue(scope.full_notes_v2(paths))

    def test_non_pr_is_full(self):
        with patch.dict(scope.os.environ, {"GITHUB_EVENT_NAME": "push"}):
            self.assertTrue(scope.full_notes_v2(scope.checked_out_paths()))


if __name__ == "__main__":
    unittest.main()

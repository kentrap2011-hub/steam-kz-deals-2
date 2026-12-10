"""Regression of the isolated Deep Lite CI scope gate."""
import unittest
from unittest.mock import patch
import deep_lite_ci_scope as scope

class LiteCodeScopeTests(unittest.TestCase):
    def test_only_exact_lite_delta_and_ownership_subtree(self):
        import json
        before = {"explicit_manual_semantic_worker_chats": {
            "deep_lite_one_shot": {"worker_may": ["old"]},
            "dossier_v3_manual_40_trial": {"allowed": True}},
            "other": "github"}
        after = json.loads(json.dumps(before))
        after["explicit_manual_semantic_worker_chats"]["deep_lite_one_shot"]["worker_may"] = ["new"]
        paths = ["scripts/deep_lite.py", "scripts/deep_lite_reserved_batches.py",
                 scope.RESUME_OWNERSHIP, "PROJECT_DECISIONS.md",
                 ".github/workflows/validate-site-publication-resilience.yml"]
        versions = json.dumps(before), json.dumps(after)
        self.assertTrue(scope.lite_ci_candidate(paths, versions))
        self.assertFalse(scope.lite_ci_candidate(paths))
        for extra in ("scripts/progressive_pass2.py", "config/dossier_v3_canonical_contract.json",
                      "scripts/build_site_tasks.py", "BACKLOG.md", "web/app.js",
                      "scripts/unknown.py", "data/cache/deep_lite_state.json"):
            self.assertFalse(scope.lite_ci_candidate(paths + [extra], versions), extra)
        after["explicit_manual_semantic_worker_chats"]["dossier_v3_manual_40_trial"]["allowed"] = False
        self.assertFalse(scope.lite_ci_candidate(paths, (json.dumps(before), json.dumps(after))))
        self.assertFalse(scope.lite_ci_candidate([scope.RESUME_OWNERSHIP], versions))
        self.assertFalse(scope.lite_ci_candidate(["scripts/ci_validation_scope.py"]))
        self.assertFalse(scope.lite_ci_candidate([]))

    def test_no_proof_keeps_full(self):
        with patch.object(scope, "lite_ci_diff", return_value=None):
            self.assertFalse(scope.lite_ci_scope())
        with patch.object(scope, "lite_ci_diff", side_effect=OSError("missing history")):
            self.assertFalse(scope.lite_ci_scope())


if __name__ == "__main__":
    unittest.main()

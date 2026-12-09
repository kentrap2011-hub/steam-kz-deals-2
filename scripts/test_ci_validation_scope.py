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


class BrowserScopeTests(unittest.TestCase):
    # Exact changed paths of PR #921 at cb9a65e; no producer/config/data change.
    COMPACT_PR = [
        "reviews/worker_reports/purchase-ui-compact-details-sort-alternatives-01.md",
        "scripts/test_fixed_package_purchase_options.py",
        "web/app.js",
        "web/deferred-feed-mobile.test.js",
        "web/index.html",
        "web/package-deal-ui.js",
        "web/progressive-personalization-ui.js",
        "web/progressive-personalization-ui.test.js",
        "web/purchase-options.css",
        "web/score-details.css",
        "web/site-design-browser.test.js",
    ]

    def test_exact_compact_pr_uses_browser_route(self):
        self.assertEqual(scope.classify(self.COMPACT_PR), ("browser_only", False, False))

    def test_new_assets_individually_use_browser_route(self):
        for path in ("web/package-deal-ui.js", "web/purchase-options.css", "web/score-details.css"):
            with self.subTest(path=path):
                self.assertEqual(scope.classify([path]), ("browser_only", False, False))

    def test_unknown_and_authority_changes_keep_full(self):
        for path in (
            "scripts/build_final_visual_payload.py",
            "scripts/build_site_status.py",
            "scripts/progressive_pass2.py",
            "scripts/ci_validation_scope.py",
            "config/execution_ownership_contract.json",
            "data/production/visual/current.json",
            ".github/workflows/validate-site-publication-resilience.yml",
            "web/unknown.js",
            "reviews/worker_reports/unrelated.md",
        ):
            with self.subTest(path=path):
                self.assertEqual(scope.classify(self.COMPACT_PR + [path]), ("full", True, True))

    def test_report_and_test_alone_never_select_browser_route(self):
        for paths in ([], self.COMPACT_PR[:1], self.COMPACT_PR[1:2], self.COMPACT_PR[:2]):
            with self.subTest(paths=paths):
                self.assertEqual(scope.classify(paths), ("full", True, True))

    def test_existing_purchase_producer_route_preserved(self):
        self.assertEqual(
            scope.classify(["web/app.js", "scripts/purchase_v3_publication.py", scope.REPORT]),
            ("purchase_v3_only", False, True),
        )

    def test_exact_savings_producer_hook_only(self):
        before = b"prefix\n" + scope.VISUAL_SAVINGS_ANCHOR + b"suffix\n"
        after = before.replace(scope.VISUAL_SAVINGS_ANCHOR,
                               scope.VISUAL_SAVINGS_ANCHOR + scope.VISUAL_SAVINGS_HOOK)
        self.assertTrue(scope.exact_visual_savings_hook(before, after))
        for bad in (before, after + b"extra", after.replace(b"prefix", b"other"),
                    after.replace(scope.VISUAL_SAVINGS_HOOK, b"    other()\n")):
            self.assertFalse(scope.exact_visual_savings_hook(before, bad))
        self.assertFalse(scope.exact_visual_savings_hook(before + before, after + before))
        paths = ["scripts/build_final_visual_payload.py", "scripts/purchase_v3_publication.py",
                 "scripts/collect_purchase_offer_v3_shadow.py", "scripts/test_purchase_v3_publication.py",
                 "web/app.js", "web/index.html", "web/progressive-personalization-ui.js",
                 "web/progressive-personalization-ui.test.js", "web/site-design-browser.test.js",
                 "reviews/worker_reports/purchase-v3-savings-sort-integrity-01.md"]
        self.assertEqual(scope.classify(paths), ("full", True, True))
        self.assertEqual(scope.classify(paths, visual_savings_hook=True), ("purchase_v3_only", False, True))
        for additional in ("scripts/ci_validation_scope.py", "scripts/progressive_pass2.py",
                           "config/execution_ownership_contract.json", "data/cache/progressive_pass2_state.json"):
            self.assertEqual(scope.classify(paths + [additional], visual_savings_hook=True), ("full", True, True))
        self.assertEqual(scope.classify([scope.VISUAL_PRODUCER], visual_savings_hook=True), ("full", True, True))

    def test_added_assets_trigger_actual_browser_workflow(self):
        from pathlib import Path
        workflow = (Path(__file__).resolve().parents[1] /
                    ".github/workflows/validate-browser-deep-feed-refresh.yml").read_text()
        for path in ("web/package-deal-ui.js", "web/purchase-options.css", "web/score-details.css"):
            self.assertIn(f"- '{path}'", workflow)
        self.assertIn("run: node web/site-design-browser.test.js", workflow)


if __name__ == "__main__":
    unittest.main()

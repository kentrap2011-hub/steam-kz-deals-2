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
            "reviews/unrelated.md",
            "reviews/worker_reports/unrelated.json",
        ):
            with self.subTest(path=path):
                self.assertEqual(scope.classify(self.COMPACT_PR + [path]), ("full", True, True))

    def test_report_and_test_alone_never_select_browser_route(self):
        for paths in ([], self.COMPACT_PR[:1], self.COMPACT_PR[1:2], self.COMPACT_PR[:2]):
            with self.subTest(paths=paths):
                self.assertEqual(scope.classify(paths), ("full", True, True))

    def test_future_browser_report_and_style_changes_skip_real_producer_build(self):
        for report in ("reviews/worker_reports/site-deep-lite-statistics-dossier-layout-01.md",
                       "reviews/worker_reports/new-future-ui-task.md"):
            for path in ("web/styles.css", "web/daily-design.css", "web/feed-sync.css",
                         "web/feed-bootstrap.js", "web/site-deep-status-browser-feed-refresh.test.js",
                         "web/site-deep-count-queue.test.js"):
                with self.subTest(path=path, report=report):
                    paths = [path, report]
                    self.assertEqual(scope.classify(paths), ("browser_only", False, False))
                    self.assertFalse(scope.full_purchase_live(paths))
            self.assertEqual(scope.classify([report]), ("full", True, True))
            self.assertTrue(scope.full_purchase_live([report]))

    def test_actual_statistics_and_paired_routing_delta(self):
        paths = ["reviews/worker_reports/site-deep-lite-statistics-dossier-layout-01.md",
                 "web/app.js", "web/index.html", "web/progressive-personalization-ui.js",
                 "web/progressive-personalization-ui.test.js", "web/site-design-browser.test.js",
                 "web/styles.css"]
        self.assertEqual(scope.classify(paths), ("browser_only", False, False))
        paired = paths + sorted(scope.BROWSER_ROUTING_COMPANIONS)
        self.assertEqual(scope.classify(paired), ("browser_scope_update", True, False))
        self.assertFalse(scope.full_purchase_live(paired))
        self.assertEqual(scope.classify(sorted(scope.BROWSER_ROUTING_COMPANIONS)),
                         ("full", True, True))
        for path in scope.BROWSER_ROUTING_COMPANIONS:
            self.assertEqual(scope.classify(paths + [path]), ("full", True, True))
        for extra in ("scripts/build_final_visual_payload.py", "scripts/build_site_status.py",
                      "scripts/purchase_v3_publication.py", "scripts/progressive_pass2.py",
                      "config/execution_ownership_contract.json", "data/production/visual/current.json",
                      ".github/workflows/validate-site-publication-resilience.yml",
                      "web/unknown.js", "reviews/unrelated.md",
                      "reviews/worker_reports/unknown.json", "reviews/worker_reports/nested/report.md"):
            with self.subTest(extra=extra):
                self.assertEqual(scope.classify(paired + [extra]), ("full", True, True))

    def test_site_main_reuses_proved_browser_merge_without_weakening_other_lanes(self):
        import os
        import tempfile
        from pathlib import Path
        browser_paths = ["web/styles.css", "web/app.js",
                         "reviews/worker_reports/future-ui.md"]
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "output"
            for strict, proved, expected_site, expected_pass2 in (
                ([], browser_paths, "false", "true"),
                (browser_paths, browser_paths, "false", "false"),
                ([], browser_paths + sorted(scope.BROWSER_ROUTING_COMPANIONS), "false", "true"),
                ([], browser_paths + ["scripts/build_final_visual_payload.py"], "true", "true"),
                ([], [], "true", "true"),
                (browser_paths, [], "true", "true"),
            ):
                with self.subTest(strict=strict, proved=proved):
                    out.write_text("")
                    with patch.dict(os.environ, {"GITHUB_OUTPUT": str(out)}), \
                            patch.object(scope, "checked_out_paths", return_value=strict), \
                            patch.object(scope, "purchase_checked_out_paths", return_value=proved):
                        scope.main()
                    result = dict(line.split("=", 1) for line in out.read_text().splitlines())
                    self.assertEqual(result["full_site"], expected_site)
                    self.assertEqual(result["full_pass2"], expected_pass2)
            out.write_text("")
            with patch.dict(os.environ, {"GITHUB_OUTPUT": str(out)}), \
                    patch.object(scope, "checked_out_paths", return_value=[]), \
                    patch.object(scope, "purchase_checked_out_paths", side_effect=OSError("missing proof")):
                scope.main()
            self.assertIn("full_site=true", out.read_text())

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
        for path in ("web/package-deal-ui.js", "web/purchase-options.css", "web/score-details.css",
                     "web/styles.css", "web/daily-design.css", "web/feed-sync.css",
                     "web/feed-bootstrap.js", "web/site-deep-status-browser-feed-refresh.test.js",
                     "web/site-deep-count-queue.test.js"):
            self.assertIn(f"- '{path}'", workflow)
        self.assertIn("run: node web/site-design-browser.test.js", workflow)


class ResumeScopeTests(unittest.TestCase):
    def setUp(self):
        self.paths = sorted(scope.RESUME_PATHS) + [
            "reviews/worker_reports/deep-lite-resume-minimal-transport-20261209.md"]
        self.ownership = {
            "explicit_manual_semantic_worker_chats": {"deep_lite_one_shot": {
                "conditional_persistent_resume": {"worker_may": "old", "active": True}
            }},
            "other_owner": "github",
        }
        self.contract = {"manual_execution": {"resume": {
            "journal": "old", "active": True, "submission_batch_size": 40
        }}, "active": True}

    def proof(self, ownership=None, contract=None, handoff=None):
        import json
        from copy import deepcopy
        new_owner = deepcopy(self.ownership) if ownership is None else ownership
        new_owner["explicit_manual_semantic_worker_chats"]["deep_lite_one_shot"][
            "conditional_persistent_resume"]["worker_may"] = "new"
        new_contract = deepcopy(self.contract) if contract is None else contract
        new_contract["manual_execution"]["resume"]["journal"] = "new"
        versions = {
            scope.RESUME_OWNERSHIP: (json.dumps(self.ownership), json.dumps(new_owner)),
            "config/deep_lite_contract.json": (json.dumps(self.contract), json.dumps(new_contract)),
            "config/deep_lite_worker_prompt.md": (
                "semantic rules\n**RESUME:** old\n",
                handoff or "semantic rules\n**RESUME:** new\n"
            ),
        }
        def show(command, **kwargs):
            ref, path = command[-1].split(":", 1)
            return versions[path][0 if ref == "HEAD^1" else 1]
        with patch.object(scope.subprocess, "check_output", side_effect=show):
            return scope.resume_transport_proof(self.paths)

    def test_exact_resume_transport_routes_only_heavy_pass2_away(self):
        self.assertTrue(self.proof())
        self.assertEqual(scope.classify(self.paths, resume_proved=True),
                         ("deep_lite_resume_only", False, True))
        self.assertEqual(scope.classify(self.paths), ("full", True, True))

    def test_shared_contract_and_semantic_changes_keep_full(self):
        from copy import deepcopy
        owner = deepcopy(self.ownership)
        owner["other_owner"] = "chat"
        self.assertFalse(self.proof(ownership=owner))
        contract = deepcopy(self.contract)
        contract["manual_execution"]["resume"]["submission_batch_size"] = 20
        self.assertFalse(self.proof(contract=contract))
        self.assertFalse(self.proof(handoff="changed semantic rules\n**RESUME:** new\n"))

    def test_unrelated_paths_and_missing_trigger_keep_full(self):
        for paths in ([], [scope.RESUME_OWNERSHIP],
                      self.paths + ["scripts/progressive_pass2.py"],
                      self.paths + ["data/cache/progressive_pass2_state.json"]):
            self.assertFalse(scope.resume_transport_proof(paths))
            self.assertEqual(scope.classify(paths, resume_proved=True), ("full", True, True))

    def test_missing_proof_cannot_reduce_scope(self):
        with patch.object(scope.subprocess, "check_output", side_effect=OSError("missing")):
            with self.assertRaises(OSError):
                scope.resume_transport_proof(self.paths)
        self.assertEqual(scope.classify(self.paths), ("full", True, True))

    def test_dedicated_ci_triggers_exist(self):
        from pathlib import Path
        workflow = (Path(__file__).resolve().parents[1] /
                    ".github/workflows/validate-deep-lite.yml").read_text()
        for path in scope.RESUME_TRIGGER:
            self.assertIn(f'- "{path}"', workflow)


class PurchaseLiveScopeTests(unittest.TestCase):
    def test_exact_lite_and_ui_changes_keep_live_audit_off(self):
        for paths in (["scripts/deep_lite.py"], ["web/app.js"],
                      ["scripts/test_purchase_v3_publication.py"],
                      ["scripts/deep_lite_last_accepted.py", "config/deep_lite_contract.json",
                       "scripts/build_site_status.py", "web/progressive-personalization-ui.js"]):
            self.assertFalse(scope.full_purchase_live(paths), paths)

    def test_deep_lite_statistics_layout_omits_only_live_commercial_audit(self):
        # Actual #955 UI delta plus this bounded CI-routing correction.
        paths = [
            "reviews/worker_reports/site-deep-lite-statistics-dossier-layout-01.md",
            "web/app.js", "web/index.html", "web/progressive-personalization-ui.js",
            "web/progressive-personalization-ui.test.js",
            "web/site-design-browser.test.js", "web/styles.css",
        ]
        self.assertFalse(scope.full_purchase_live(paths))
        self.assertFalse(scope.full_purchase_live(paths + [
            "scripts/ci_validation_scope.py", "scripts/test_ci_validation_scope.py"]))
        self.assertFalse(scope.full_purchase_live(["web/styles.css"]))
        self.assertTrue(scope.full_purchase_live(paths[:1]))
        self.assertTrue(scope.full_purchase_live(["scripts/ci_validation_scope.py",
                                                  "scripts/test_ci_validation_scope.py"]))
        for extra in ("scripts/build_final_visual_payload.py",
                      "scripts/purchase_v3_publication.py",
                      "scripts/test_purchase_v3_real_response_parity.py",
                      "config/execution_ownership_contract.json",
                      "web/unknown.js", "reviews/unrelated.md",
                      "reviews/worker_reports/unrelated.json",
                      "data/production/visual/current.json"):
            with self.subTest(extra=extra):
                self.assertTrue(scope.full_purchase_live(paths + [extra]))

    def test_collector_projector_and_unknown_keep_full(self):
        for path in ("scripts/collect_commercial_snapshot_v3.py",
                     "scripts/build_pre_ai_store_snapshot.py", "scripts/build_pre_ai_fx_snapshot.py",
                     "scripts/collect_purchase_offer_v3_shadow.py",
                     "scripts/purchase_offer_model_v3_shadow.py", "scripts/purchase_v3_publication.py",
                     "scripts/build_final_visual_payload.py", "scripts/priority_ranking.py",
                     "scripts/collect_purchase_archive_history_v3.py",
                     "config/steam_owned_library.json", "config/purchase_v3_publication.json",
                     "scripts/unknown.py", "data/production/pre_ai/store_snapshot.json"):
            self.assertTrue(scope.full_purchase_live(["scripts/deep_lite.py", path]), path)
        self.assertTrue(scope.full_purchase_live([]))
        self.assertTrue(scope.full_purchase_live(["scripts/ci_validation_scope.py"]))

    def test_shared_contract_and_replay_harness_require_exact_proof(self):
        paths=["scripts/deep_lite.py", scope.RESUME_OWNERSHIP, scope.PURCHASE_PARITY_HARNESS]
        self.assertTrue(scope.full_purchase_live(paths, ownership_proved=True))
        self.assertTrue(scope.full_purchase_live(paths, harness_proved=True))
        self.assertFalse(scope.full_purchase_live(paths, ownership_proved=True, harness_proved=True))
        self.assertTrue(scope.full_purchase_live([scope.PURCHASE_PARITY_HARNESS], harness_proved=True))

    def test_status_readback_requires_exact_noncommercial_proof(self):
        paths = sorted(scope.STATUS_READBACK_PATHS) + [
            "scripts/ci_validation_scope.py", "scripts/test_ci_validation_scope.py"]
        self.assertTrue(scope.full_purchase_live(paths))
        self.assertFalse(scope.full_purchase_live(paths, status_readback_proved=True))
        split_paths = paths + [scope.STATUS_READBACK_DEEP_CI]
        self.assertTrue(scope.full_purchase_live(split_paths))
        self.assertFalse(scope.full_purchase_live(split_paths, status_readback_proved=True))
        self.assertTrue(scope.full_purchase_live(split_paths + ["scripts/deep_lite.py"],
                                                status_readback_proved=True))
        for path in ("scripts/purchase_v3_publication.py",
                     "scripts/build_final_visual_payload.py",
                     "scripts/collect_commercial_snapshot_v3.py",
                     "scripts/build_site_status.py",
                     "config/purchase_offer_model_v3_shadow.json", "unknown.py"):
            self.assertTrue(scope.full_purchase_live(paths + [path], status_readback_proved=True))
        self.assertTrue(scope.full_purchase_live([scope.STATUS_READBACK_RUNTIME],
                                                status_readback_proved=True))
        before = b"prefix\n" + scope.STATUS_READBACK_BEFORE + b"\nsuffix\n"
        after = before.replace(scope.STATUS_READBACK_BEFORE, scope.STATUS_READBACK_AFTER)
        self.assertTrue(scope.exact_status_readback_workflow(before, after))
        self.assertFalse(scope.exact_status_readback_workflow(before, after + b"changed"))
        self.assertFalse(scope.exact_status_readback_workflow(before, after.replace(b"prefix", b"other")))
        def read(args, **kwargs):
            key = args[-1]
            if key == "HEAD^1:" + scope.STATUS_READBACK_RUNTIME:
                return before
            if key == "HEAD:" + scope.STATUS_READBACK_RUNTIME:
                return after
            if key == "HEAD^1:" + scope.STATUS_READBACK_DEEP_CI:
                return scope.STATUS_READBACK_DEEP_CI_BLOBS[0] + "\n"
            if key == "HEAD:" + scope.STATUS_READBACK_DEEP_CI:
                return scope.STATUS_READBACK_DEEP_CI_BLOBS[1] + "\n"
            return scope.STATUS_READBACK_FILES[key.split(":", 1)[1]] + "\n"
        with patch.object(scope.subprocess, "check_output", side_effect=read):
            self.assertTrue(scope.status_readback_proof(paths))
            self.assertTrue(scope.status_readback_proof(split_paths))
            self.assertFalse(scope.status_readback_proof([scope.STATUS_READBACK_RUNTIME]))
        def altered(args, **kwargs):
            if args[-1] == "HEAD:" + scope.STATUS_READBACK_HELPER:
                return "0" * 40 + "\n"
            return read(args, **kwargs)
        with patch.object(scope.subprocess, "check_output", side_effect=altered):
            self.assertFalse(scope.status_readback_proof(paths))
        for rev in ("HEAD^1", "HEAD"):
            def altered_split(args, **kwargs):
                if args[-1] == rev + ":" + scope.STATUS_READBACK_DEEP_CI:
                    return "0" * 40 + "\n"
                return read(args, **kwargs)
            with patch.object(scope.subprocess, "check_output", side_effect=altered_split):
                self.assertFalse(scope.status_readback_proof(split_paths))

    def test_missing_diff_or_proof_fails_closed(self):
        with patch.object(scope, "purchase_checked_out_paths", return_value=[]):
            self.assertTrue(scope.purchase_live_scope())
        with patch.object(scope, "purchase_checked_out_paths", side_effect=OSError("missing")):
            self.assertTrue(scope.purchase_live_scope())


    def test_real_git_forward_base_drift_ignores_only_already_merged_changes(self):
        import json
        import os
        import subprocess
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            repo = root / "repo"
            repo.mkdir()
            event = root / "event.json"
            def git(*args):
                return subprocess.check_output(
                    ["git", "-C", str(repo), *args], text=True,
                    stderr=subprocess.DEVNULL).strip()
            def commit(path, value):
                target = repo / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(value, encoding="utf-8")
                git("add", path)
                git("commit", "-qm", value)
                return git("rev-parse", "HEAD")
            git("init", "-q", "-b", "main")
            git("config", "user.name", "CI scope test")
            git("config", "user.email", "ci-scope@example.invalid")
            base = commit("README.md", "initial")
            git("checkout", "-qb", "feature")
            head = commit("scripts/deep_lite.py", "personal change")
            git("checkout", "-q", "main")
            actual = commit("data/production/pre_ai/store_snapshot.json", "daily update")
            git("merge", "--no-ff", "-qm", "test merge", "feature")
            merged = git("rev-parse", "HEAD")
            def write_event(b, h):
                event.write_text(json.dumps({"pull_request": {
                    "base": {"sha": b}, "head": {"sha": h}}}), encoding="utf-8")
            previous = os.getcwd()
            try:
                os.chdir(repo)
                with patch.dict(os.environ, {"GITHUB_EVENT_NAME": "pull_request",
                                             "GITHUB_EVENT_PATH": str(event)}):
                    write_event(base, head)
                    self.assertEqual(scope.checked_out_paths(), [])
                    self.assertEqual(scope.purchase_checked_out_paths(), ["scripts/deep_lite.py"])
                    self.assertFalse(scope.purchase_live_scope())
                    write_event(actual, head)
                    self.assertFalse(scope.purchase_live_scope())
                    write_event(base, "a" * 40)
                    self.assertTrue(scope.purchase_live_scope())
                    write_event(head, head)  # base is not ancestor of first parent
                    self.assertTrue(scope.purchase_live_scope())
                    write_event(base, head)
                    git("checkout", "-q", "--detach", head)
                    self.assertTrue(scope.purchase_live_scope())
                    git("checkout", "-q", "--detach", merged)
                    git("checkout", "-qb", "commercial", head)
                    commercial = commit("scripts/collect_commercial_snapshot_v3.py", "collector change")
                    git("checkout", "-q", "main")
                    git("merge", "--no-ff", "-qm", "commercial merge", "commercial")
                    write_event(base, commercial)
                    self.assertTrue(scope.purchase_live_scope())
                    # Same real Git proof for browser-only site CI, with main
                    # ahead of the event base and the exact head as parent 2.
                    git("checkout", "-qb", "browser", base)
                    browser = commit("web/styles.css", "layout only")
                    git("checkout", "-q", "--detach", actual)
                    git("merge", "--no-ff", "-qm", "browser merge", "browser")
                    write_event(base, browser)
                    self.assertEqual(scope.checked_out_paths(), [])
                    self.assertEqual(scope.browser_site_scope(), "browser_only")
                    write_event(base, "a" * 40)
                    self.assertIsNone(scope.browser_site_scope())
                    write_event(browser, browser)
                    self.assertIsNone(scope.browser_site_scope())
                    write_event(base, browser)
                    git("checkout", "-q", "--detach", browser)
                    self.assertIsNone(scope.browser_site_scope())
            finally:
                os.chdir(previous)


if __name__ == "__main__":
    unittest.main()

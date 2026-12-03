#!/usr/bin/env python3
"""Focused contract/prompt regressions for standing owner-launched Dossier V3 R06.

This tests the documented authorization boundary, not the external ChatGPT
scheduler's actual on/off setting or semantic quality.
"""
from __future__ import annotations

import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
OWNERSHIP_PATH = ROOT / "config/execution_ownership_contract.json"
CANONICAL_PATH = ROOT / "config/dossier_v3_canonical_contract.json"
LEGACY_STABLE_KEY = "dossier_v3_manual_40_trial"


class StandingManualPermissionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ownership = json.loads(OWNERSHIP_PATH.read_text(encoding="utf-8"))
        cls.v3 = json.loads(CANONICAL_PATH.read_text(encoding="utf-8"))
        cls.manual = cls.ownership["explicit_manual_semantic_worker_chats"][LEGACY_STABLE_KEY]
        cls.launcher_path = ROOT / cls.manual["canonical_launcher_prompt"]
        cls.launcher = cls.launcher_path.read_text(encoding="utf-8")
        cls.sender = (ROOT / cls.manual["canonical_worker_prompt"]).read_text(
            encoding="utf-8"
        )

    def test_owner_permission_is_standing_but_requires_explicit_fresh_action(self):
        grant = self.manual
        self.assertTrue(grant["allowed"])
        self.assertTrue(grant["standing_authorization"])
        self.assertEqual(grant["authorization_mode"], "standing_owner_initiated_manual_only")
        self.assertTrue(grant["authorization_effective_only_from_reviewed_merged_main"])
        self.assertTrue(grant["requires_reviewed_merged_source_on_main"])
        self.assertTrue(grant["requires_fresh_explicit_user_launch_every_run"])
        self.assertTrue(grant["no_repeated_one_time_grant_or_director_registration_required"])
        self.assertIn("standing", grant["authorization_source"])
        self.assertIn("2026-12-01", grant["authorization_source"])
        self.assertIn("new chat", self.launcher)
        self.assertIn("main", self.launcher)
        self.assertIn("BLOCKED_MANUAL_AUTHORIZATION", self.launcher)

    def test_each_of_repeated_owner_launches_has_independent_maximum_not_cumulative(self):
        self.assertEqual(self.manual["manual_invocation_max_new_create_only_submissions"], 40)
        self.assertIn("per separate owner-launched manual invocation", self.manual["limit_type"])
        self.assertIn("not a lifetime", self.manual["limit_type"])
        self.assertIn("no global trial tally", self.launcher)
        self.assertIn("no new one-time GitHub grant", self.launcher)
        self.assertIn("MANUAL_INVOCATION_40_SUBMITTED", self.launcher)
        self.assertNotIn("MANUAL_TRIAL_40_SUBMITTED", self.launcher)
        self.assertIn("GITHUB_SCOPE_EXHAUSTED", self.launcher)
        self.assertIn("new_successful_candidate_submissions: N/40", self.launcher)
        self.assertIn("Do not launch new work after count=40", self.launcher)
        self.assertIn("Never automatically start another invocation", self.launcher)

    def test_no_self_authorization_or_scheduled_execution(self):
        self.assertFalse(self.manual["recurring_schedule_allowed"])
        self.assertFalse(self.manual["may_create_or_modify_scheduled_task"])
        self.assertEqual(
            self.manual["role"], "isolated_user_launched_dossier_v3_semantic_data_plane_only"
        )
        self.assertTrue(self.v3["activation"]["external_schedule_must_remain_disabled_for_manual_only_policy"])
        self.assertTrue(self.v3["activation"]["scheduled_worker_enabled_is_github_ingest_compatibility_not_external_scheduler_state"])
        # Preserve the GitHub ingest gate; it does not switch on an external task.
        self.assertTrue(self.v3["activation"]["scheduled_worker_enabled"])
        self.assertEqual(
            self.v3["transport"]["scheduled_worker_id"],
            "chatgpt_scheduled_task:6ab3fff7016881919ac6475022e31b5e",
        )
        self.assertIn("worker itself cannot authorize", self.launcher)
        self.assertIn("Scheduled Task must remain disabled", self.launcher)
        self.assertIn("scheduler_action: none", self.launcher)
        self.assertIn("a new owner-started chat is required", self.launcher)
        self.assertIn("self-start a second invocation", " ".join(self.manual["forbidden"]))

    def test_preserves_github_control_plane_and_sequential_create_only(self):
        self.assertEqual(self.v3["owner"], "github_control_plane")
        self.assertEqual(self.v3["status"], "authorized")
        self.assertEqual(self.v3["flags"], {
            "writer_enabled": True, "reader_enabled": True, "deep_enabled": True
        })
        self.assertEqual(self.v3["transport"]["manual_worker_prompt"],
                         self.manual["canonical_launcher_prompt"])
        self.assertEqual(self.v3["activation"]["manual_launch_standing_authorization_source"],
                         "config/execution_ownership_contract.json#explicit_manual_semantic_worker_chats.dossier_v3_manual_40_trial")
        self.assertIn("prepared_required_items", self.launcher)
        self.assertIn("already accepted", self.launcher.lower())
        self.assertIn("STOP", self.launcher)
        self.assertIn("fresh external research", self.launcher)
        self.assertIn("18-field", self.launcher)
        self.assertIn("recheck current", self.launcher.lower())
        self.assertIn("create_file", self.launcher)
        self.assertIn("branch=main", self.launcher)
        self.assertIn("Never overwrite", self.launcher)
        self.assertIn("candidate_submitted", self.launcher)
        self.assertIn("not canonically", self.launcher)
        self.assertIn("GitHub", " ".join(self.manual["github_owns"]))
        # Reused scheduled-worker instructions remain a semantic reference only.
        self.assertIn("fresh", self.sender)
        self.assertIn("prepared_required_items", self.sender)
        self.assertIn("18 properties", self.sender)

    def test_no_change_to_legacy_source_transport_or_accepted_state(self):
        self.assertEqual(self.v3["source_authority"]["manifest"],
                         "data/production/pre_ai/taste_steam_review_dossier_work.json")
        self.assertEqual(self.v3["transport"]["candidate_dir"], "data/ai_inbox/dossier_v3")
        self.assertEqual(self.v3["accepted"]["receipt_dir"], "data/control/dossier_v3/accepted")
        self.assertTrue(self.v3["accepted"]["no_automatic_retry_or_replacement"])
        self.assertTrue(self.v3["accepted"]["immutable_once_per_appid_snapshot"])
        self.assertIn("exact candidate without accepted", self.launcher.lower())


    def test_isolated_external_block_is_not_a_global_stop_or_submission(self):
        grant = self.manual["per_item_external_block"]
        self.assertIn("active manual Issue mode only", grant)
        self.assertIn("do not publish or count an incomplete dossier", grant)
        self.assertIn("next GitHub-issued item in frozen order", grant)
        self.assertIn("No retry within the invocation, permanent exclusion", grant)
        self.assertIn("Systemic external research outage", grant)
        self.assertIn("inability to durably publish a completed result still stops", grant)
        self.assertIn("a login wall or inaccessible Steam page is not by itself a STOP".lower(),
                      self.launcher.lower())
        self.assertIn("materially distinct permitted public sources", self.launcher)
        self.assertIn("record BLOCKED_EXTERNAL", self.launcher)
        self.assertIn("do not publish or count it", self.launcher)
        self.assertIn("continue the next frozen item", self.launcher)
        self.assertIn("confirmed systemic inability to conduct external research is a STOP", self.launcher)
        self.assertIn("No retry of that item in this invocation", self.launcher)
        self.assertIn("not a persistent exclusion", self.launcher)
        self.assertIn("in this legacy mode unresolved critical evidence is STOP", self.launcher)
        self.assertIn("durable-write failure", self.launcher)
        self.assertNotIn("If critical required external evidence is unavailable, STOP", self.launcher)
        protocol = (ROOT / "CHAT_PROTOCOL.md").read_text(encoding="utf-8")
        self.assertIn("per_item_external_block", protocol)
        self.assertIn("сбой записи готового результата по-прежнему останавливает запуск", protocol)

    def test_one_shot_historical_direct_control_is_narrow_and_normal_issue_mode_unchanged(self):
        grant = self.manual["direct_control_20261203"]
        self.assertTrue(grant["allowed"])
        self.assertFalse(grant["standing_authorization"])
        self.assertEqual(grant["maximum_invocations"], 1)
        self.assertEqual(grant["maximum_new_candidate_submissions"], 40)
        self.assertEqual(grant["branch"], "main")
        self.assertRegex(grant["source_manifest_blob_sha"], r"^[0-9a-f]{40}$")
        self.assertRegex(grant["snapshot_id"], r"^[0-9a-f]{64}$")
        self.assertRegex(grant["first_eligible_appid"], r"^[1-9][0-9]*$")
        self.assertIn("consumes the launch grant", grant["consumption"])
        self.assertIn("no simultaneous normal Issue worker", grant["exclusive"])
        control = (ROOT / grant["canonical_launcher_prompt"]).read_text(encoding="utf-8")
        for marker in (grant["explicit_owner_launch_phrase"], "guardUsable=true",
                       "first_eligible_appid/title", "no per-game Issue delta/census",
                       "After each successful step immediately execute the next required step",
                       "collect and synthesize useful balanced information",
                       "create_file, branch=main", "No Issue, no batch",
                       "candidate_submitted, not canonical acceptance",
                       "Do not start a second invocation", "40 new submissions"):
            self.assertIn(marker, control)
        self.assertNotIn("create_issue", control)
        self.assertNotIn(grant["canonical_launcher_prompt"], self.launcher)
        self.assertTrue(self.v3["transport"]["issue_queue"]["activation_enabled"])
        self.assertFalse(self.v3["transport"]["issue_queue"]["worker_write_directly_to_main_when_activated"])
        queue = json.loads((ROOT / "config/dossier_v3_issue_queue_contract.json").read_text())
        self.assertTrue(queue["activation_enabled"])
        self.assertEqual(queue["direct_control_exception"]["authorization"],
                         self.v3["transport"]["direct_control_exception"]["authorization"])

    def test_historical_cycle_control_is_one_shot_with_original_order_and_checks(self):
        grant = self.manual["historical_cycle_control_20261203"]
        self.assertTrue(grant["allowed"])
        self.assertFalse(grant["standing_authorization"])
        self.assertEqual(grant["maximum_invocations"], 1)
        self.assertEqual(grant["maximum_new_candidate_submissions"], 40)
        self.assertEqual(grant["historical_instruction_commit"], "aa359b374ceec7112a64f0d1a02bec11c9968d47")
        self.assertEqual(grant["historical_manual_blob"], "d137611f4a5303421fe0b626666993a2f936d4ce")
        self.assertEqual(grant["historical_scheduled_blob"], "ac620f53c9656c8ed9f518fe6e47d1f7b1ea7b49")
        self.assertRegex(grant["source_manifest_blob_sha"], r"^[0-9a-f]{40}$")
        self.assertRegex(grant["snapshot_id"], r"^[0-9a-f]{64}$")
        self.assertIn("consumes this launch grant", grant["consumption"])
        control = (ROOT / grant["canonical_launcher_prompt"]).read_text(encoding="utf-8")
        for marker in (grant["explicit_owner_launch_phrase"], grant["historical_instruction_commit"],
                       grant["historical_manual_blob"], grant["historical_scheduled_blob"],
                       "v.requiredItems.filter(x=>membership.has(x[0])&&!occupied.has(x[0]))",
                       "Re-read the full current source manifest before research and before publication",
                       "no per-game Issue census/delta", "no external eligibility metadata check",
                       "create_file, branch=main", "Do not start a second invocation"):
            self.assertIn(marker.lower(), control.lower())
        self.assertNotIn("create_issue", control)
        self.assertNotIn("await readR06Start(", control)
        self.assertNotIn(grant["canonical_launcher_prompt"], self.launcher)
        self.assertTrue(self.v3["transport"]["issue_queue"]["activation_enabled"])
        self.assertFalse(self.v3["transport"]["issue_queue"]["worker_write_directly_to_main_when_activated"])
        queue = json.loads((ROOT / "config/dossier_v3_issue_queue_contract.json").read_text())
        self.assertTrue(queue["activation_enabled"])
        self.assertEqual(queue["direct_control_exception"]["authorization"], "config/execution_ownership_contract.json#explicit_manual_semantic_worker_chats.dossier_v3_manual_40_trial.historical_cycle_control_20261203")
        self.assertEqual(self.v3["transport"]["direct_control_exception"]["authorization"], "config/execution_ownership_contract.json#explicit_manual_semantic_worker_chats.dossier_v3_manual_40_trial.historical_cycle_control_20261203")


if __name__ == "__main__":
    unittest.main()

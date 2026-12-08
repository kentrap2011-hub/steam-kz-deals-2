import tempfile
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from datetime import datetime, timezone
import build_dossier_v3_resume_ready as ready

class ResumeReadyTests(TestCase):
    def build(self, *, count=45, tickets=None, slots=None, prior=None, known=None, allowed=True, fail=False):
        root = Path(tempfile.mkdtemp())
        self.addCleanup(__import__("shutil").rmtree, root)
        snapshot = "a"*64
        order = {str(n): "Game "+str(n) for n in range(1,count+1)}
        manifest = {"snapshot_id": snapshot, "prepared_for_date": "2026-12-04"}
        with patch.object(ready,"authority",return_value=allowed), \
             patch.object(ready.batch,"git_text",return_value="b"*40), \
             patch.object(ready.batch,"view",return_value=(manifest,order)), \
             patch.object(ready,"batch_index",return_value=(known or {},{snapshot: prior or set()})), \
             patch.object(ready,"instructions",return_value={"research_prompt":"full R06","worker_prompt":"resume","bridge_source":"exact helper"}), \
             patch.object(ready.batch,"slot_ids",return_value=slots or set()), \
             patch.object(ready.batch,"issue_ids",side_effect=ValueError("census unavailable") if fail else None,return_value=(set(),tickets or set())):
            return ready.build_ready(root,now=datetime(2026,12,4,tzinfo=timezone.utc))

    def test_exact_forty_after_all_exclusions(self):
        d=self.build(tickets={"1","4"},slots={"2"},prior={"3"})
        self.assertEqual(d["status"],"ready")
        self.assertEqual(d["eligible_count"],41)
        self.assertEqual(d["assignment_count"],40)
        self.assertEqual([x["appid"] for x in d["ordered_items"]],list(map(str,range(5,45))))
        self.assertEqual(d["bridge_source"],"exact helper")

    def test_small_and_empty_scope(self):
        self.assertEqual(self.build(count=3,tickets={"1"})["assignment_count"],2)
        self.assertEqual(self.build(count=0)["status"],"scope_exhausted")

    def test_pending_batch_blocks_assignment(self):
        path=ready.batch.BATCH_DIR+"/"+("a"*64)+"/"+("b"*40)+"--"+("c"*64)+".jsonl"
        d=self.build(known={path:{"state":"pending","sha256":"c"*64}})
        self.assertEqual(d["status"],"blocked")
        self.assertEqual(d["reason"],"pending_batch")
        self.assertEqual(d["ordered_items"],[])

    def test_failed_census_and_disabled_permission_fail_closed(self):
        self.assertEqual(self.build(fail=True)["ordered_items"],[])
        self.assertEqual(self.build(fail=True)["status"],"blocked")
        self.assertEqual(self.build(allowed=False)["reason"],"resume_authority_inactive")

    def test_actual_research_instructions_preserved(self):
        d=ready.instructions(ready.batch.ROOT)
        self.assertIn("Perform fresh external research",d["research_prompt"])
        self.assertIn("Exact 18-field table, unchanged",d["research_prompt"])
        self.assertIn("publishLocalBatch",d["bridge_source"])
        self.assertIn("Zero GitHub calls during semantic research",d["worker_prompt"])

    def test_quiet_timestamped_checkpoints_preserve_old_recovery(self):
        import re
        prompt = ready.instructions(ready.batch.ROOT)["worker_prompt"]
        self.assertIn("Круг 01/40 завершён.", prompt)
        self.assertIn("Do not ask the owner to supply information", prompt)
        self.assertIn("Immediately continue", prompt)
        pattern = re.search(r"Parse count and digest with `([^`]+)`", prompt).group(1)
        digest = "a"*64
        old = re.fullmatch(pattern, "checkpoint-22-"+digest+".jsonl")
        new = re.fullmatch(pattern, "checkpoint-22-2026-12-04_14-18-45_SAMT-"+digest+".jsonl")
        self.assertEqual(old.groups(), ("22", digest))
        self.assertEqual(new.groups(), old.groups())
        self.assertIsNone(re.fullmatch(pattern, "checkpoint-22-other-"+digest+".jsonl"))
        self.assertIn("reuse the exact same filename", prompt)
        self.assertIn("never rename or discard old checkpoints", prompt)

    def test_recovery_continues_same_invocation_with_bounded_confirmation(self):
        import json
        root = ready.batch.ROOT
        prompt = ready.instructions(root)["worker_prompt"]
        ownership = json.loads((root / "config/execution_ownership_contract.json").read_text())
        grant = ownership["explicit_manual_semantic_worker_chats"]["dossier_v3_manual_40_trial"]["conditional_persistent_resume"]
        self.assertEqual(grant["normal_github_calls"], 2)
        self.assertEqual(grant["recovery_confirmation_max_additional_ready_reads"], 8)
        self.assertEqual(grant["recovery_confirmation_interval_seconds"], 30)
        self.assertIn("at most eight additional reads", prompt)
        self.assertIn("30-second recovery wait", prompt)
        self.assertIn("A confirmed upload is not a reason to end this invocation.", prompt)
        self.assertIn("proceed directly to Fresh research in the SAME invocation", prompt)
        self.assertIn("Previously recovered accepted identities must not be reissued", prompt)
        self.assertIn("no polling during research or after the final new batch", prompt)
        self.assertIn("If the eight-read recovery bound is exhausted", prompt)
        self.assertNotIn("make at most one extra fresh ready read", prompt)
        self.assertNotIn("If pending, STOP without fresh research", prompt)

    def test_complete_assignment_only_and_save_retry_policy(self):
        root = ready.batch.ROOT
        prompt = ready.instructions(root)["worker_prompt"]
        import json
        grant = json.loads((root / "config/execution_ownership_contract.json").read_text())["explicit_manual_semantic_worker_chats"]["dossier_v3_manual_40_trial"]["conditional_persistent_resume"]
        self.assertEqual(grant["minimum_submission_rows"], 40)
        self.assertTrue(grant["allow_smaller_submission_only_for_complete_github_issued_final_assignment"])
        self.assertEqual(grant["library_checkpoint_max_upload_attempts"], 3)
        self.assertIn("completed count == original assignment_count == original ordered_items.length", prompt)
        self.assertIn("a checkpoint of 1..39 for a 40-item plan must never be sent", prompt)
        self.assertIn("do NOT transfer it, do NOT archive it", prompt)
        self.assertIn("up to three total upload attempts", prompt)
        self.assertIn("A successful retry is not a STOP", prompt)
        self.assertIn("continue the next missing game", prompt)
        self.assertIn("never fall back to an older partial-publication rule", prompt)
        self.assertNotIn("When all assigned items visited or an observed real STOP occurs, publish", prompt)

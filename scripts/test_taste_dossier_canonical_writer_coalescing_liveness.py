#!/usr/bin/env python3
"""Regression for coalesced/cancelled Dossier wake-ups inside the shared writer."""

import copy
import hashlib
import json
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path

import progressive_pass2
import test_progressive_pass2 as deep_core
import test_taste_steam_review_dossier_buffered_submission as fixture
from ingest_taste_steam_review_dossier_inbox import drain_inbox_state
from taste_steam_review_dossier_parallel_validation import write_parallel_validation_status
from taste_steam_review_dossier_web import build_daily_work_manifest_web


ROOT = Path(__file__).resolve().parents[1]
WRITER_GROUP = "group: taste-steam-review-dossier-canonical-writer"
RECONCILE = "python scripts/ingest_taste_steam_review_dossier_inbox.py --reconcile-nonfatal"
VALIDATE = "python scripts/taste_steam_review_dossier_parallel_validation.py"
DEEP_RECOMPUTE = "python scripts/build_progressive_pass2_work.py"
WRITERS = {
    ".github/workflows/build-pre-ai-store-snapshot.yml",
    ".github/workflows/ingest-taste-steam-review-dossier-checkpoint.yml",
    ".github/workflows/ingest-progressive-pass1.yml",
    ".github/workflows/ingest-progressive-pass2.yml",
    ".github/workflows/authorize-progressive-pass2-recovery.yml",
}

# This single owner-gated writer shares the safety/serialization lock but
# writes ONLY isolated sandbox Lean trial records. It must not touch canonical
# main Dossier state or recompute Deep. The original five shared canonical
# writers still MUST reconcile before projecting or writing.
ISOLATED_SANDBOX_ONLY_WRITERS = {
    ".github/workflows/dossier-lean-writer-auto-ready.yml",
}

# V3 has a different strict candidate validator and its own same-job V3/Deep
# path; it shares the GitHub canonical serialization domain, not the legacy
# Dossier reconcile/parallel-validation helpers.
V3_CANONICAL_WRITERS = {
    ".github/workflows/ingest-dossier-v3.yml",
    ".github/workflows/ingest-dossier-v3-issue-queue.yml",
    ".github/workflows/ingest-dossier-v3-batch.yml",
}


# Deep Lite consumes already canonical Dossier receipts and exact Deep work.
# Its retry/reconciliation boundary is the dedicated GitHub-owned writer.
DEEP_LITE_CANONICAL_WRITERS = {
    ".github/workflows/ingest-deep-lite.yml",
}

# These reviewed one-time reservation maintenance operations use the existing
# Deep Lite writer, not the legacy Dossier reconcile path. They share the
# same lock and must retain their exact manual, fresh-plan and readback gates.
DEEP_LITE_ONE_SHOT_WRITERS = {
    ".github/workflows/deep-lite-prune-once-20261230.yml": "RETIRE-88-KEEP-23",
    ".github/workflows/deep-lite-rebuffer-once-20261230.yml": "REBUFFER-17-KEEP-23",
}


def _write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _isolated_contract(td):
    root = Path(td)
    contract = copy.deepcopy(fixture.BASE_CONTRACT)
    paths = contract["paths"]
    paths["submission_inbox_dir"] = (root / "buffer").as_posix()
    paths["dossier_store_dir"] = (root / "store").as_posix()
    paths["work_manifest"] = (root / "work.json").as_posix()
    paths["worker_index"] = (root / "worker_index.json").as_posix()
    paths["worker_groups_root"] = (root / "worker_groups").as_posix()
    contract["worker_read_projection"]["descriptor_path_template"] = (
        paths["worker_groups_root"].rstrip("/") + "/{snapshot_id}/g{sequence:06d}.json"
    )
    contract_path = root / "contract.json"
    _write_json(contract_path, contract)
    return contract, contract_path


def _setup_candidate(td, *, invalid=False):
    root = Path(td)
    contract, contract_path = _isolated_contract(td)
    store = root / "store"
    work = build_daily_work_manifest_web(
        fixture.queue([1, 2, 3]),
        contract,
        store,
        now=fixture.NOW,
    )
    manifest_path = Path(contract["paths"]["work_manifest"])
    _write_json(manifest_path, work)

    def mutate(artifact):
        if invalid:
            artifact["dossiers"][0]["appid"] = "999999"

    candidate = fixture.write_group(
        work,
        contract,
        1,
        mutate=mutate if invalid else None,
    )
    return {
        "root": root,
        "contract": contract,
        "contract_path": contract_path,
        "manifest_path": manifest_path,
        "store": store,
        "candidate": candidate,
        "work": work,
        "quarantine": root / "quarantine",
        "audit": root / "failures.jsonl",
        "rejection_audit": root / "rejections.jsonl",
    }


def _drain(env):
    return drain_inbox_state(
        manifest_path=env["manifest_path"],
        contract_path=env["contract_path"],
        store_dir=env["store"],
        buffer_dir=env["contract"]["paths"]["submission_inbox_dir"],
        failed_quarantine_root=env["quarantine"],
        failure_audit_path=env["audit"],
        retryable_rejection_root=env["quarantine"],
        rejection_audit_path=env["rejection_audit"],
        fail_on_blocked=False,
    )


def _canonical_dossier_loader(store):
    def load(appid):
        path = Path(store) / f"App_{appid}.json"
        if not path.exists():
            return None
        raw = path.read_bytes()
        return {
            "path": path.as_posix(),
            "doc": json.loads(raw.decode("utf-8")),
            "content_sha256": hashlib.sha256(raw).hexdigest(),
        }
    return load


class CanonicalWriterCoalescingLivenessTests(unittest.TestCase):
    def test_cancelled_wakeup_surviving_writer_classifies_present_candidate_once(self):
        """Durable candidate + lost wake-up is recovered from repository state by writer B."""
        with tempfile.TemporaryDirectory() as td:
            env = _setup_candidate(td)

            # Equivalent causal point after writer A is active and the Dossier
            # wake-up is cancelled before job start: transport exists durably,
            # but canonical progress still says pending.
            before = json.loads(env["manifest_path"].read_text(encoding="utf-8"))
            self.assertEqual(before["group_progress"]["pending_group_count"], 1)
            self.assertTrue(env["candidate"].exists())
            self.assertEqual(list(env["store"].glob("App_*.json")), [])

            # Align the generic Deep semantic fixture to the generic Dossier
            # fixture's release year; this test is about canonical visibility,
            # not historical/current production game identity.
            deep_queue = copy.deepcopy(deep_core.queue())
            for row in deep_queue:
                row["release_date"] = "1 Jan, 2020"

            # Transport alone must not unlock Deep.
            pre_deep = progressive_pass2.recompute_eligibility(
                context_rows=deep_core.contexts(),
                projection_doc=deep_core.projection(),
                queue_rows=deep_queue,
                pass1_state_doc=deep_core.empty_pass1_state(),
                pass2_state_doc=deep_core.empty_pass2_state(),
                current_binding=env["work"]["web_evidence_contract_binding"],
                dossier_loader=lambda _appid: None,
                now=fixture.NOW + timedelta(hours=1),
            )
            self.assertEqual(pre_deep["items"], [])

            # Surviving writer B does not need the original event. It reads the
            # current repository state and classifies the already-present candidate.
            first = _drain(env)
            self.assertEqual(first["accepted_group_count_this_run"], 1)
            self.assertEqual(first["failed_group_count_this_run"], 0)
            self.assertEqual(len(first["persisted"]), 3)
            self.assertFalse(env["candidate"].exists())

            after = json.loads(env["manifest_path"].read_text(encoding="utf-8"))
            self.assertEqual(after["group_progress"]["accepted_group_count"], 1)
            self.assertEqual(after["group_progress"]["pending_group_count"], 0)
            self.assertEqual(after["group_progress"]["groups"][0]["state"], "accepted")

            index = json.loads(Path(env["contract"]["paths"]["worker_index"]).read_text(encoding="utf-8"))
            self.assertIsNone(index["next_pending_sequence"])
            self.assertEqual(index["pending_group_sequences"], [])
            self.assertTrue(index["normal_first_pass_complete"])

            # Downstream Deep projection now sees only the post-reconcile canonical
            # dossier store, never the transport candidate itself.
            post_deep = progressive_pass2.recompute_eligibility(
                context_rows=deep_core.contexts(),
                projection_doc=deep_core.projection(),
                queue_rows=deep_queue,
                pass1_state_doc=deep_core.empty_pass1_state(),
                pass2_state_doc=deep_core.empty_pass2_state(),
                current_binding=env["work"]["web_evidence_contract_binding"],
                dossier_loader=_canonical_dossier_loader(env["store"]),
                now=fixture.NOW + timedelta(hours=1),
            )
            self.assertEqual(
                {item["family_id"] for item in post_deep["items"]},
                {"game:1", "game:2"},
            )

            status_path = env["root"] / "validation_status.json"
            _, status = write_parallel_validation_status(
                manifest_path=env["manifest_path"],
                dossier_contract_path=env["contract_path"],
                buffer_dir=env["contract"]["paths"]["submission_inbox_dir"],
                output_path=status_path,
            )
            self.assertEqual(status["accepted_group_count"], 1)
            self.assertEqual(status["pending_group_count"], 0)
            self.assertEqual(status["candidate_count"], 0)

            # A later surviving writer is idempotent: no double accept, no double
            # persistence, and the semantic worker is not re-authorized.
            second = _drain(env)
            self.assertEqual(second["accepted_group_count_this_run"], 0)
            self.assertEqual(second["failed_group_count_this_run"], 0)
            self.assertEqual(second["persisted"], [])
            self.assertEqual(len(list(env["store"].glob("App_*.json"))), 3)
            index2 = json.loads(Path(env["contract"]["paths"]["worker_index"]).read_text(encoding="utf-8"))
            self.assertIsNone(index2["next_pending_sequence"])
            self.assertEqual(index2["accepted_group_count"], 1)

    def test_invalid_present_candidate_is_quarantined_retryable_without_attempt_consumption(self):
        with tempfile.TemporaryDirectory() as td:
            env = _setup_candidate(td, invalid=True)
            first = _drain(env)
            self.assertEqual(first["accepted_group_count_this_run"], 0)
            self.assertEqual(first["failed_group_count_this_run"], 0)
            self.assertEqual(first["retryable_transport_rejection_count_this_run"], 1)
            self.assertFalse(env["candidate"].exists())

            after = json.loads(env["manifest_path"].read_text(encoding="utf-8"))
            entry = after["group_progress"]["groups"][0]
            self.assertEqual(entry["state"], "pending")
            index = json.loads(Path(env["contract"]["paths"]["worker_index"]).read_text(encoding="utf-8"))
            self.assertEqual(index["failed_group_sequences"], [])
            self.assertEqual(index["pending_group_sequences"], [1])
            self.assertEqual(index["next_pending_sequence"], 1)
            self.assertFalse(env["audit"].exists())
            self.assertEqual(len(env["rejection_audit"].read_text(encoding="utf-8").splitlines()), 1)

            second = _drain(env)
            self.assertEqual(second["accepted_group_count_this_run"], 0)
            self.assertEqual(second["failed_group_count_this_run"], 0)
            self.assertEqual(second["retryable_transport_rejection_count_this_run"], 0)
            self.assertEqual(len(env["rejection_audit"].read_text(encoding="utf-8").splitlines()), 1)

    def test_every_shared_writer_reconciles_state_before_dependent_projection_or_write(self):
        actual = set()
        text_by_path = {}
        for path in sorted((ROOT / ".github/workflows").glob("*.yml")):
            text = path.read_text(encoding="utf-8")
            if "taste-steam-review-dossier-canonical-writer" in text:
                rel = path.relative_to(ROOT).as_posix()
                actual.add(rel)
                text_by_path[rel] = text

        self.assertEqual(actual, WRITERS | ISOLATED_SANDBOX_ONLY_WRITERS |
                         V3_CANONICAL_WRITERS | DEEP_LITE_CANONICAL_WRITERS |
                         set(DEEP_LITE_ONE_SHOT_WRITERS))
        for rel in sorted(actual):
            # Shared GitHub Actions group uses 2026 queue:max rather than
            # cancelling the previous pending run under a later event.
            self.assertIn("queue: max", text_by_path[rel])
            self.assertIn("cancel-in-progress: false", text_by_path[rel])
        for rel in sorted(DEEP_LITE_CANONICAL_WRITERS):
            workflow = text_by_path[rel]
            self.assertIn(WRITER_GROUP, workflow)
            self.assertIn("contents: write", workflow)
            self.assertNotIn("schedule:", workflow)
            self.assertIn("run: bash scripts/persist_deep_lite.sh", workflow)
            writer = (ROOT / "scripts/persist_deep_lite.sh").read_text(encoding="utf-8")
            self.assertIn("for attempt in 1 2 3; do", writer)
            self.assertLess(writer.index('base="$(fetch_main)"'),
                            writer.index("python scripts/ingest_deep_lite.py --live-build"))
            self.assertLess(writer.index("python scripts/ingest_deep_lite.py --live-build"),
                            writer.index("python scripts/ingest_deep_lite.py --live-ingest"))
            self.assertLess(writer.index("python scripts/ingest_deep_lite.py --live-ingest"),
                            writer.index("push origin HEAD:refs/heads/main"))
        for rel in sorted(V3_CANONICAL_WRITERS):
            workflow = text_by_path[rel]
            self.assertIn(WRITER_GROUP, workflow)
            self.assertIn("scripts/dossier_v3_canonical.py ingest", workflow)
            self.assertIn("scripts/build_progressive_pass2_work.py", workflow)
            self.assertNotIn("schedule:", workflow)
            self.assertIn("contents: write", workflow)
        for rel in sorted(ISOLATED_SANDBOX_ONLY_WRITERS):
            workflow = text_by_path[rel]
            self.assertIn(WRITER_GROUP, workflow)
            self.assertIn("cancel-in-progress: false", workflow)
            self.assertNotIn(RECONCILE, workflow)
            self.assertNotIn(VALIDATE, workflow)
            self.assertNotIn(DEEP_RECOMPUTE, workflow)
            self.assertNotIn("schedule:", workflow)
            self.assertIn("python scripts/dossier_lean_writer_auto_ready.py run",
                          workflow)
            self.assertIn("workflow_run:", workflow)
            self.assertIn("config/dossier_lean_writer_auto_ready_v1.json",
                          workflow)
            self.assertIn("contents: write", workflow)
            # This narrow owner-approved activation keeps only isolated N+N
            # write destinations and leaves canonical production disabled.
            contract = json.loads((ROOT / "config/dossier_lean_writer_auto_ready_v1.json").read_text())
            self.assertTrue(contract["activation_enabled"])
            self.assertTrue(contract["owner_L3_waiver"]["explicit"])
            self.assertTrue(contract["owner_L3_waiver"]["does_not_waive_runtime_gates"])
            self.assertFalse(contract["canonical_main_acceptance"])
            # Current owner-approved Lean writer policy allows strictly
            # bounded, explicitly scoped recovery (not automatic semantic
            # re-research or unbounded replay). This older assertion was
            # obsolete on main before the V3 issue transport PR.
            self.assertTrue(contract["automatic_retry_after_failure"])
            retry = contract["retry_lifecycle"]
            self.assertTrue(retry["enabled_for_new_scoped_grants"])
            self.assertEqual(retry["max_total_attempts"], 3)
            self.assertFalse(retry["same_source_retry"])
            source = (ROOT / "scripts/dossier_lean_writer_auto_ready.py").read_text()
            self.assertIn("data/control/dossier_notes_v2/batch_pilot_store/", source)
            self.assertIn("data/control/dossier_notes_v2/batch_pilot_accepted/", source)
            self.assertIn("def claim_once(", source)
            self.assertIn("def authenticated_auto_context(", source)
        for rel in sorted(WRITERS):
            workflow = text_by_path[rel]
            self.assertIn(WRITER_GROUP, workflow)
            self.assertIn("cancel-in-progress: false", workflow)
            self.assertEqual(workflow.count(RECONCILE), 1)
            self.assertEqual(workflow.count(VALIDATE), 1)
            self.assertNotIn("schedule:", workflow)
            staging_surface = workflow
            for helper in (
                "scripts/stage_taste_dossier_canonical_writer.sh",
                "scripts/stage_progressive_pass1_canonical_writer.sh",
                "scripts/stage_progressive_pass2_canonical_writer.sh",
            ):
                if helper in workflow:
                    staging_surface += "\n" + (ROOT / helper).read_text(encoding="utf-8")
            for staged in (
                "data/cache/taste_steam_review_dossiers",
                "data/production/pre_ai/taste_steam_review_dossier_work.json",
                "data/production/pre_ai/taste_steam_review_dossier_worker_index.json",
                "data/production/pre_ai/taste_steam_review_dossier_validation_status.json",
                "data/ai_inbox/taste_steam_review_dossiers",
            ):
                self.assertIn(staged, staging_surface)

        for rel in (
            ".github/workflows/build-pre-ai-store-snapshot.yml",
            ".github/workflows/ingest-taste-steam-review-dossier-checkpoint.yml",
            ".github/workflows/ingest-progressive-pass1.yml",
        ):
            workflow = text_by_path[rel]
            self.assertLess(workflow.index(RECONCILE), workflow.index(DEEP_RECOMPUTE))

        pass1 = text_by_path[".github/workflows/ingest-progressive-pass1.yml"]
        self.assertLess(pass1.index(RECONCILE), pass1.index("python scripts/ingest_progressive_pass1.py"))
        self.assertLess(pass1.index("python scripts/ingest_progressive_pass1.py"), pass1.index(DEEP_RECOMPUTE))

        pass2 = text_by_path[".github/workflows/ingest-progressive-pass2.yml"]
        self.assertLess(
            pass2.index(RECONCILE),
            pass2.index("python scripts/ingest_progressive_pass2.py"),
        )
        pass2_ingest = (ROOT / "scripts/ingest_progressive_pass2.py").read_text(
            encoding="utf-8"
        )
        self.assertIn("build_progressive_pass2_work.build_work_document()", pass2_ingest)

        recovery = text_by_path[".github/workflows/authorize-progressive-pass2-recovery.yml"]
        self.assertLess(recovery.index(RECONCILE), recovery.index("python scripts/authorize_progressive_pass2_recovery.py"))
        recovery_script = (ROOT / "scripts/authorize_progressive_pass2_recovery.py").read_text(encoding="utf-8")
        self.assertIn("build_progressive_pass2_work.build_work_document()", recovery_script)

    def test_deep_lite_one_shot_writers_keep_exact_manual_transaction_gates(self):
        for rel, confirmation in sorted(DEEP_LITE_ONE_SHOT_WRITERS.items()):
            with self.subTest(workflow=rel):
                workflow = (ROOT / rel).read_text(encoding="utf-8")
                header, apply = workflow.split("  apply-once:", 1)
                self.assertIn("workflow_dispatch:", header)
                self.assertIn("pull_request:", header)
                self.assertNotIn("schedule:", workflow)
                self.assertNotIn("  push:", workflow)
                self.assertNotIn("workflow_run:", workflow)
                self.assertIn("permissions:\n  contents: read", header)
                self.assertIn("if: github.event_name == 'pull_request'", header)
                self.assertIn("persist-credentials: false", header)
                self.assertNotIn("contents: write", header)
                self.assertIn(
                    "if: github.event_name == 'workflow_dispatch' && "
                    "github.ref == 'refs/heads/main' && github.run_attempt == 1",
                    apply,
                )
                for gate in (
                    "contents: write",
                    WRITER_GROUP,
                    "queue: max",
                    "cancel-in-progress: false",
                    'test "$DELIVERY_PAUSED" = true',
                    'ref: ${{ github.sha }}',
                    "DEEP_LITE_PRUNE_DELIVERY_PAUSED: '1'",
                ):
                    self.assertIn(gate, apply)
                self.assertLess(
                    apply.index('test "$CONFIRMATION" = ' + confirmation),
                    apply.index("uses: actions/checkout@v4"),
                )
                self.assertLess(
                    apply.index('test "$DELIVERY_PAUSED" = true'),
                    apply.index("uses: actions/checkout@v4"),
                )
                self.assertNotIn("git push", apply)
                for command in (RECONCILE, VALIDATE, DEEP_RECOMPUTE):
                    self.assertNotIn(command, workflow)

        prune = (ROOT / ".github/workflows/deep-lite-prune-once-20261230.yml").read_text()
        prune_steps = (
            'test "$base" = "$GITHUB_SHA"',
            'test "$(git rev-parse refs/remotes/origin/main)" = "$base"',
            "python scripts/ingest_deep_lite.py --prune-preview",
            "python scripts/deep_lite_prune_once_20261230.py validate",
            "bash scripts/persist_deep_lite.sh --prune-plan",
            "python scripts/deep_lite_prune_once_20261230.py readback",
        )
        self.assertEqual(sorted(prune.index(step) for step in prune_steps),
                         [prune.index(step) for step in prune_steps])

        rebuffer = (ROOT / ".github/workflows/deep-lite-rebuffer-once-20261230.yml").read_text()
        self.assertIn("run: bash scripts/run_deep_lite_rebuffer_once_20261230.sh", rebuffer)
        runner = (ROOT / "scripts/run_deep_lite_rebuffer_once_20261230.sh").read_text()
        rebuffer_steps = (
            'base="$(fetch_main)"',
            'git merge-base --is-ancestor "$GITHUB_SHA" "$base"',
            'git diff --quiet "$GITHUB_SHA" "$base" -- "${policy_paths[@]}"',
            "python scripts/ingest_deep_lite.py --prune-preview",
            "python scripts/deep_lite_rebuffer_once_20261230.py validate",
            "bash scripts/persist_deep_lite.sh --prune-plan",
            "python scripts/deep_lite_rebuffer_once_20261230.py readback",
        )
        self.assertEqual(sorted(runner.index(step) for step in rebuffer_steps),
                         [runner.index(step) for step in rebuffer_steps])
        self.assertIn('if ! safe_advance "$base" "$tip"', runner)
        self.assertIn('git diff --quiet "$base" "$tip" -- "${protected_paths[@]}"', runner)
        self.assertIn('git log --full-history --format=%H "$base..$tip" -- "${protected_paths[@]}"', runner)
        self.assertNotIn("git push", runner)

        writer = (ROOT / "scripts/persist_deep_lite.sh").read_text()
        self.assertIn('[[ $# == 2 && "$1" == "--prune-plan" ]]', writer)
        self.assertIn('[[ "${DEEP_LITE_PRUNE_DELIVERY_PAUSED:-}" == 1 ]]', writer)
        self.assertIn('python scripts/ingest_deep_lite.py --live-build "${prune_args[@]}"', writer)
        self.assertIn('main advanced during reserved prune; obtain fresh reviewed plan', writer)


if __name__ == "__main__":
    unittest.main()

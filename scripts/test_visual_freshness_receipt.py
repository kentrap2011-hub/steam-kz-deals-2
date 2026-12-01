#!/usr/bin/env python3
from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import visual_freshness_receipt as freshness
import visual_material_freshness_guard as material_guard


SOURCE = "2026-09-03T00:00:00+00:00"


def run(repo: Path, *args: str) -> str:
    return subprocess.check_output(list(args), cwd=repo, text=True).strip()


def write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, separators=(",", ":")) + "\n", encoding="utf-8")


def commit_all(repo: Path, message: str) -> str:
    subprocess.check_call(["git", "add", "-A"], cwd=repo)
    subprocess.check_call(["git", "commit", "-m", message], cwd=repo, stdout=subprocess.DEVNULL)
    return run(repo, "git", "rev-parse", "HEAD")


def make_repo(root: Path) -> tuple[Path, dict]:
    repo = root / "repo"
    repo.mkdir()
    subprocess.check_call(["git", "init", "-q", "-b", "main"], cwd=repo)
    subprocess.check_call(["git", "config", "user.email", "test@example.com"], cwd=repo)
    subprocess.check_call(["git", "config", "user.name", "test"], cwd=repo)
    # Prevent detached git-auto-gc/maintenance processes from racing with
    # TemporaryDirectory cleanup (OSError: Directory not empty: objects).
    subprocess.check_call(["git", "config", "gc.auto", "0"], cwd=repo)
    subprocess.check_call(["git", "config", "maintenance.auto", "false"], cwd=repo)

    for material_path in material_guard.unique_material_paths():
        path = repo / material_path
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            path.write_text(f"fixture:{material_path}\n", encoding="utf-8")

    write_json(
        repo / freshness.HISTORY_PATH,
        {
            "status": "complete",
            "complete_coverage": True,
            "source_mailing_updated_at_utc": SOURCE,
        },
    )
    write_json(
        repo / freshness.COMMERCIAL_PAYLOAD_PATH,
        {
            "source_mailing_updated_at_utc": SOURCE,
            "fx_binding": {"kzt_per_rub": 5.0},
            "profile_binding": {
                "canonical_profile_blob_sha": "profile-fixture",
                "taste_model_version": "taste-v3",
            },
        },
    )
    write_json(
        repo / freshness.COMMERCIAL_STORE_PATH,
        {
            "status": "complete",
            "discovery_source_updated_at_utc": SOURCE,
            "observed_at_utc": "2026-09-03T01:00:00+00:00",
            "entries": {},
        },
    )
    write_json(
        repo / freshness.COMMERCIAL_FAMILY_PATH,
        {
            "status": "complete",
            "source_updated_at_utc": SOURCE,
            "families": [],
        },
    )
    helper = repo / freshness.COMMERCIAL_HELPER_PATH
    helper.parent.mkdir(parents=True, exist_ok=True)
    helper.write_text("# test commercial helper\n", encoding="utf-8")
    write_json(
        repo / freshness.GIVEAWAY_PATH,
        {
            "contract": "CROSS-PLATFORM-GIVEAWAY-V1",
            "schema_version": 1,
            "snapshot_status": "complete",
        },
    )
    write_json(
        repo / freshness.VISUAL_PATH,
        {
            "production_contract": {
                "source_history_snapshot_blob_sha": "old-history",
                "source_giveaway_snapshot_blob_sha": "old-giveaway",
            },
            "giveaways": {"state": "unavailable"},
            "items": [],
        },
    )
    commit_all(repo, "seed")
    intent = freshness.capture_intent(repo)
    assert freshness._commercial_intent_ready(intent["commercial_source"])
    return repo, intent


def full_material_contract(intent: dict, **overrides) -> dict:
    contract = {
        key: spec["blob_sha"]
        for key, spec in intent["full_visual_material"]["visual_contract_bindings"].items()
    }
    contract.update(intent["full_visual_material"]["derived_visual_bindings"])
    contract.update(overrides)
    return contract


def commercial_contract(commercial: dict) -> dict:
    return {
        contract_key: commercial[intent_key]
        for intent_key, (_, contract_key) in freshness.COMMERCIAL_BLOB_BINDINGS.items()
    }


def paid_freshness(commercial: dict) -> dict:
    return {
        "status": "published",
        "scope": freshness.COMMERCIAL_SCOPE,
        "source_mailing_updated_at_utc": commercial["source_mailing_updated_at_utc"],
        "store_observed_at_utc": commercial["store_observed_at_utc"],
        **{intent_key: commercial[intent_key] for intent_key in freshness.COMMERCIAL_BLOB_BINDINGS},
    }


def test_fresh_path() -> None:
    with tempfile.TemporaryDirectory() as td:
        repo, intent = make_repo(Path(td))
        history_blob = intent["history_snapshot_blob_sha"]
        write_json(
            repo / freshness.VISUAL_PATH,
            {
                "production_contract": full_material_contract(
                    intent,
                    source_history_snapshot_blob_sha=history_blob,
                ),
                "items": [{"id": 1}],
            },
        )
        commit_all(repo, "fresh visual")
        receipt = freshness.create_receipt(
            repo,
            intent,
            run_id="101",
            run_attempt="1",
            event_name="workflow_run",
            workflow_head_sha=run(repo, "git", "rev-parse", "HEAD"),
            upstream_run_id="77",
            upstream_head_sha="abc123",
            build_reported=True,
            persisted=True,
            history_ready=True,
            reason_override=None,
        )
        assert receipt["fresh_build"] is True
        assert receipt["freshness_scope"] == freshness.FULL_SCOPE
        assert receipt["full_visual_freshness"] is True
        assert receipt["outcome"] == "fresh_build"
        assert receipt["produced_visual"]["blob_sha"] == run(repo, "git", "rev-parse", f"HEAD:{freshness.VISUAL_PATH}")
        staged = repo / "web/data/current.json"
        staged.parent.mkdir(parents=True)
        staged.write_bytes((repo / freshness.VISUAL_PATH).read_bytes())
        assert freshness.verify_receipt(repo, receipt, expected_run_id="101", staged_path=staged) == "fresh"


def test_fresh_giveaway_only_path_does_not_claim_full_visual_freshness() -> None:
    with tempfile.TemporaryDirectory() as td:
        repo, intent = make_repo(Path(td))
        giveaway_blob = intent["giveaway_snapshot_blob_sha"]
        write_json(
            repo / freshness.VISUAL_PATH,
            {
                "production_contract": {
                    "source_history_snapshot_blob_sha": "old-history",
                    "source_giveaway_snapshot_blob_sha": giveaway_blob,
                },
                "giveaways": {
                    "state": "active",
                    "generated_at_utc": "2026-09-05T20:45:35Z",
                    "fresh_until_utc": "2026-09-07T02:45:35Z",
                },
                "items": [{"id": 1}],
            },
        )
        commit_all(repo, "fresh giveaway sibling")
        receipt = freshness.create_receipt(
            repo,
            intent,
            run_id="151",
            run_attempt="1",
            event_name="push",
            workflow_head_sha=run(repo, "git", "rev-parse", "HEAD"),
            upstream_run_id=None,
            upstream_head_sha=None,
            build_reported=False,
            persisted=True,
            history_ready=False,
            reason_override=freshness.GIVEAWAY_REASON,
        )
        assert receipt["fresh_build"] is True
        assert receipt["freshness_scope"] == freshness.GIVEAWAY_SCOPE
        assert receipt["full_visual_freshness"] is False
        assert receipt["reason"] is None
        assert receipt["produced_visual"]["source_giveaway_snapshot_blob_sha"] == giveaway_blob
        staged = repo / "staged.json"
        staged.write_bytes((repo / freshness.VISUAL_PATH).read_bytes())
        assert freshness.verify_receipt(repo, receipt, expected_run_id="151", staged_path=staged) == "fresh"


def test_fresh_commercial_only_path_does_not_claim_full_visual_freshness() -> None:
    with tempfile.TemporaryDirectory() as td:
        repo, intent = make_repo(Path(td))
        commercial = intent["commercial_source"]
        contract = commercial_contract(commercial)
        contract.update({
            "source_history_snapshot_blob_sha": "old-semantic-history",
            "source_giveaway_snapshot_blob_sha": "old-giveaway",
        })
        write_json(
            repo / freshness.VISUAL_PATH,
            {
                "production_contract": contract,
                "commercial_source_mailing_updated_at_utc": commercial["source_mailing_updated_at_utc"],
                "commercial_store_observed_at_utc": commercial["store_observed_at_utc"],
                "paid_list_freshness": paid_freshness(commercial),
                "giveaways": {"state": "active"},
                "items": [{"id": 1, "fit": "strong"}],
            },
        )
        commit_all(repo, "fresh commercial sibling")
        receipt = freshness.create_receipt(
            repo,
            intent,
            run_id="181",
            run_attempt="1",
            event_name="push",
            workflow_head_sha=run(repo, "git", "rev-parse", "HEAD"),
            upstream_run_id=None,
            upstream_head_sha=None,
            build_reported=False,
            persisted=True,
            history_ready=False,
            reason_override=freshness.COMMERCIAL_REASON,
        )
        assert receipt["fresh_build"] is True
        assert receipt["freshness_scope"] == freshness.COMMERCIAL_SCOPE
        assert receipt["full_visual_freshness"] is False
        assert receipt["reason"] is None
        assert receipt["produced_visual"]["commercial_source_mailing_updated_at_utc"] == SOURCE
        staged = repo / "commercial-staged.json"
        staged.write_bytes((repo / freshness.VISUAL_PATH).read_bytes())
        assert freshness.verify_receipt(repo, receipt, expected_run_id="181", staged_path=staged) == "fresh"


def test_progressive_open_semantic_queue_is_fresh_current_catalogue() -> None:
    with tempfile.TemporaryDirectory() as td:
        repo, _ = make_repo(Path(td))
        write_json(
            repo / freshness.COMMERCIAL_PAYLOAD_PATH,
            {
                "source_mailing_updated_at_utc": SOURCE,
                "fx_binding": {"kzt_per_rub": 5.0},
                "status": "degraded",
                "ai_queue_count": 3,
                "complete_family_partition": True,
                "profile_binding": {
                    "canonical_profile_blob_sha": "profile-fixture",
                    "taste_model_version": "taste-v3",
                },
            },
        )
        commit_all(repo, "open semantic queue")
        intent = freshness.capture_intent(repo)
        history_blob = intent["history_snapshot_blob_sha"]
        write_json(
            repo / freshness.VISUAL_PATH,
            {
                "status": "complete",
                "production_contract": full_material_contract(
                    intent,
                    source_history_snapshot_blob_sha=history_blob,
                ),
                "progressive_personalization": {
                    "contract": "PROGRESSIVE-PERSONALIZED-DEALS-V1",
                    "phase": "phase_a",
                    "publication_status": "current_deterministic_catalogue",
                    "semantic_queue_zero_required_for_publication": False,
                    "pass1_active": False,
                    "pass2_active": False,
                },
                "processing_status": {
                    "contract": "PROGRESSIVE-PERSONALIZED-DEALS-V1",
                    "semantic_queue_zero_required_for_publication": False,
                    "total_current_candidates": 3,
                    "analyzed_success_count": 0,
                    "analyzed_fit_count": 0,
                    "analyzed_not_fit_count": 0,
                    "analysis_incomplete_count": 0,
                    "not_analyzed_count": 3,
                    "normal_visible_count": 3,
                },
                "items": [
                    {"id": "A", "analysis_state": "not_analyzed", "analysis_tier": 3},
                    {"id": "B", "analysis_state": "not_analyzed", "analysis_tier": 3},
                    {"id": "C", "analysis_state": "not_analyzed", "analysis_tier": 3},
                ],
            },
        )
        commit_all(repo, "progressive visual")
        receipt = freshness.create_receipt(
            repo,
            intent,
            run_id="191",
            run_attempt="1",
            event_name="push",
            workflow_head_sha=run(repo, "git", "rev-parse", "HEAD"),
            upstream_run_id=None,
            upstream_head_sha=None,
            build_reported=True,
            persisted=True,
            history_ready=True,
            reason_override=None,
        )
        assert receipt["fresh_build"] is True
        assert receipt["freshness_scope"] == freshness.FULL_SCOPE
        assert receipt["full_visual_freshness"] is True
        assert receipt["reason"] is None
        assert receipt["produced_visual"] is not None



def test_phase_b_open_pass1_is_fresh_current_catalogue() -> None:
    with tempfile.TemporaryDirectory() as td:
        repo, _ = make_repo(Path(td))
        write_json(
            repo / freshness.COMMERCIAL_PAYLOAD_PATH,
            {
                "source_mailing_updated_at_utc": SOURCE,
                "fx_binding": {"kzt_per_rub": 5.0},
                "status": "degraded",
                "ai_queue_count": 3,
                "complete_family_partition": True,
                "profile_binding": {
                    "canonical_profile_blob_sha": "profile-fixture",
                    "taste_model_version": "taste-v3",
                },
            },
        )
        commit_all(repo, "open semantic queue phase b")
        intent = freshness.capture_intent(repo)
        history_blob = intent["history_snapshot_blob_sha"]
        write_json(
            repo / freshness.VISUAL_PATH,
            {
                "status": "complete",
                "production_contract": full_material_contract(
                    intent,
                    source_history_snapshot_blob_sha=history_blob,
                ),
                "progressive_personalization": {
                    "contract": "PROGRESSIVE-PERSONALIZED-DEALS-V1",
                    "phase": "phase_b",
                    "publication_status": "current_deterministic_catalogue_with_incremental_pass1",
                    "semantic_queue_zero_required_for_publication": False,
                    "pass1_active": True,
                    "pass2_active": False,
                },
                "processing_status": {
                    "contract": "PROGRESSIVE-PERSONALIZED-DEALS-V1",
                    "semantic_queue_zero_required_for_publication": False,
                    "pass1_active": True,
                    "pass2_active": False,
                    "pass1_total_scope": 3,
                    "pass1_attempted_count": 0,
                    "pass1_remaining_count": 3,
                    "total_current_candidates": 3,
                    "analyzed_success_count": 0,
                    "analyzed_fit_count": 0,
                    "analyzed_not_fit_count": 0,
                    "analysis_incomplete_count": 0,
                    "not_analyzed_count": 3,
                    "normal_visible_count": 3,
                },
                "items": [
                    {"id": "A", "analysis_state": "not_analyzed", "analysis_tier": 3},
                    {"id": "B", "analysis_state": "not_analyzed", "analysis_tier": 3},
                    {"id": "C", "analysis_state": "not_analyzed", "analysis_tier": 3},
                ],
            },
        )
        commit_all(repo, "phase b progressive visual")
        receipt = freshness.create_receipt(
            repo,
            intent,
            run_id="192",
            run_attempt="1",
            event_name="push",
            workflow_head_sha=run(repo, "git", "rev-parse", "HEAD"),
            upstream_run_id=None,
            upstream_head_sha=None,
            build_reported=True,
            persisted=True,
            history_ready=True,
            reason_override=None,
        )
        assert receipt["fresh_build"] is True
        assert receipt["freshness_scope"] == freshness.FULL_SCOPE
        assert receipt["full_visual_freshness"] is True
        assert receipt["reason"] is None


def test_contradictory_progressive_flags_fail_closed() -> None:
    with tempfile.TemporaryDirectory() as td:
        repo, _ = make_repo(Path(td))
        write_json(
            repo / freshness.COMMERCIAL_PAYLOAD_PATH,
            {
                "source_mailing_updated_at_utc": SOURCE,
                "fx_binding": {"kzt_per_rub": 5.0},
                "status": "degraded",
                "ai_queue_count": 3,
                "complete_family_partition": True,
                "profile_binding": {
                    "canonical_profile_blob_sha": "profile-fixture",
                    "taste_model_version": "taste-v3",
                },
            },
        )
        commit_all(repo, "open semantic queue contradictory")
        intent = freshness.capture_intent(repo)
        history_blob = intent["history_snapshot_blob_sha"]
        write_json(
            repo / freshness.VISUAL_PATH,
            {
                "status": "complete",
                "production_contract": full_material_contract(
                    intent,
                    source_history_snapshot_blob_sha=history_blob,
                ),
                "progressive_personalization": {
                    "contract": "PROGRESSIVE-PERSONALIZED-DEALS-V1",
                    "phase": "phase_a",
                    "publication_status": "current_deterministic_catalogue",
                    "semantic_queue_zero_required_for_publication": False,
                    "pass1_active": True,
                    "pass2_active": False,
                },
                "items": [{"id": "A", "analysis_state": "not_analyzed", "analysis_tier": 3}],
            },
        )
        commit_all(repo, "contradictory progressive visual")
        receipt = freshness.create_receipt(
            repo, intent, run_id="193", run_attempt="1", event_name="push",
            workflow_head_sha=run(repo, "git", "rev-parse", "HEAD"),
            upstream_run_id=None, upstream_head_sha=None,
            build_reported=True, persisted=True, history_ready=True, reason_override=None,
        )
        assert receipt["fresh_build"] is False
        assert receipt["reason"] == freshness.DETERMINISTIC_REFRESH_REASON



def test_open_pass2_preserves_semantics_without_claiming_full_freshness() -> None:
    """Fresh commercial fields do not make incomplete Deep semantics globally fresh."""
    with tempfile.TemporaryDirectory() as td:
        repo, _ = make_repo(Path(td))
        payload_path = repo / freshness.COMMERCIAL_PAYLOAD_PATH
        payload = json.loads(payload_path.read_text(encoding="utf-8"))
        payload["ai_queue_count"] = 708
        payload["status"] = "degraded"
        write_json(payload_path, payload)
        commit_all(repo, "incomplete current semantic queue")
        intent = freshness.capture_intent(repo)
        visual_path = repo / freshness.VISUAL_PATH
        write_json(
            visual_path,
            {
                "status": "complete",
                "production_contract": full_material_contract(
                    intent, source_history_snapshot_blob_sha=intent["history_snapshot_blob_sha"]
                ),
                "commercial_source_mailing_updated_at_utc": SOURCE,
                "paid_list_freshness": paid_freshness(intent["commercial_source"]),
                "progressive_personalization": {
                    "contract": "PROGRESSIVE-PERSONALIZED-DEALS-V1",
                    "phase": "phase_b",
                    "publication_status": "current_deterministic_catalogue_with_incremental_pass1",
                    "semantic_queue_zero_required_for_publication": False,
                    "pass1_active": True,
                    "pass2_active": True,
                },
                "items": [{"id": "A", "analysis_state": "not_analyzed"}],
            },
        )
        commit_all(repo, "deterministic commercial update with old semantic overlay")
        receipt = freshness.create_receipt(
            repo, intent, run_id="194", run_attempt="1", event_name="workflow_run",
            workflow_head_sha=run(repo, "git", "rev-parse", "HEAD"),
            upstream_run_id=None, upstream_head_sha=None,
            build_reported=True, persisted=True, history_ready=True, reason_override=None,
        )
        assert receipt["fresh_build"] is False
        assert receipt["full_visual_freshness"] is False
        assert receipt["outcome"] == "degraded/no_fresh_build"
        assert receipt["reason"] == freshness.DETERMINISTIC_REFRESH_REASON
        assert receipt["observed_visual"]["commercial_source_mailing_updated_at_utc"] == SOURCE
        assert receipt["produced_visual"] is None
        staged = repo / "staged.json"
        staged.write_bytes(visual_path.read_bytes())
        assert freshness.verify_receipt(
            repo, receipt, expected_run_id="194", staged_path=staged
        ) == "degraded/no_fresh_build"


def test_degraded_no_build() -> None:
    with tempfile.TemporaryDirectory() as td:
        repo, intent = make_repo(Path(td))
        receipt = freshness.create_receipt(
            repo,
            intent,
            run_id="202",
            run_attempt="1",
            event_name="workflow_run",
            workflow_head_sha=run(repo, "git", "rev-parse", "HEAD"),
            upstream_run_id=None,
            upstream_head_sha=None,
            build_reported=False,
            persisted=False,
            history_ready=False,
            reason_override=None,
        )
        assert receipt["fresh_build"] is False
        assert receipt["outcome"] == "degraded/no_fresh_build"
        assert receipt["reason"] == "prerequisite_not_ready"
        assert receipt["produced_visual"] is None
        staged = repo / "staged.json"
        staged.write_bytes((repo / freshness.VISUAL_PATH).read_bytes())
        assert freshness.verify_receipt(repo, receipt, expected_run_id="202", staged_path=staged) == "degraded/no_fresh_build"


def test_stale_mismatch_fails_closed() -> None:
    with tempfile.TemporaryDirectory() as td:
        repo, intent = make_repo(Path(td))
        history_blob = intent["history_snapshot_blob_sha"]
        write_json(
            repo / freshness.VISUAL_PATH,
            {"production_contract": full_material_contract(intent, source_history_snapshot_blob_sha=history_blob), "items": [{"id": 1}]},
        )
        commit_all(repo, "fresh visual")
        receipt = freshness.create_receipt(
            repo,
            intent,
            run_id="303",
            run_attempt="1",
            event_name="workflow_run",
            workflow_head_sha=run(repo, "git", "rev-parse", "HEAD"),
            upstream_run_id=None,
            upstream_head_sha=None,
            build_reported=True,
            persisted=True,
            history_ready=True,
            reason_override=None,
        )

        write_json(
            repo / freshness.VISUAL_PATH,
            {"production_contract": full_material_contract(intent, source_history_snapshot_blob_sha=history_blob), "items": [{"id": 0}]},
        )
        commit_all(repo, "stale replacement")
        staged = repo / "staged.json"
        staged.write_bytes((repo / freshness.VISUAL_PATH).read_bytes())
        try:
            freshness.verify_receipt(repo, receipt, expected_run_id="303", staged_path=staged)
        except SystemExit as exc:
            assert "stale visual blob mismatch" in str(exc) or "visual commit mismatch" in str(exc)
        else:
            raise AssertionError("stale mismatch was accepted")


def test_giveaway_source_mismatch_fails_closed() -> None:
    with tempfile.TemporaryDirectory() as td:
        repo, intent = make_repo(Path(td))
        write_json(
            repo / freshness.VISUAL_PATH,
            {
                "production_contract": {
                    "source_history_snapshot_blob_sha": "old-history",
                    "source_giveaway_snapshot_blob_sha": "wrong-giveaway",
                },
                "items": [{"id": 1}],
            },
        )
        commit_all(repo, "wrong giveaway visual")
        receipt = freshness.create_receipt(
            repo,
            intent,
            run_id="404",
            run_attempt="1",
            event_name="push",
            workflow_head_sha=run(repo, "git", "rev-parse", "HEAD"),
            upstream_run_id=None,
            upstream_head_sha=None,
            build_reported=False,
            persisted=True,
            history_ready=False,
            reason_override=freshness.GIVEAWAY_REASON,
        )
        assert receipt["fresh_build"] is False
        assert receipt["freshness_scope"] == freshness.GIVEAWAY_SCOPE
        assert receipt["reason"] == "visual_source_giveaway_mismatch"


def test_commercial_source_mismatch_fails_closed() -> None:
    with tempfile.TemporaryDirectory() as td:
        repo, intent = make_repo(Path(td))
        commercial = intent["commercial_source"]
        contract = commercial_contract(commercial)
        contract["commercial_source_store_snapshot_blob_sha"] = "wrong-store"
        write_json(
            repo / freshness.VISUAL_PATH,
            {
                "production_contract": contract,
                "commercial_source_mailing_updated_at_utc": SOURCE,
                "commercial_store_observed_at_utc": commercial["store_observed_at_utc"],
                "paid_list_freshness": paid_freshness(commercial),
                "items": [{"id": 1}],
            },
        )
        commit_all(repo, "wrong commercial visual")
        receipt = freshness.create_receipt(
            repo,
            intent,
            run_id="505",
            run_attempt="1",
            event_name="push",
            workflow_head_sha=run(repo, "git", "rev-parse", "HEAD"),
            upstream_run_id=None,
            upstream_head_sha=None,
            build_reported=False,
            persisted=True,
            history_ready=False,
            reason_override=freshness.COMMERCIAL_REASON,
        )
        assert receipt["fresh_build"] is False
        assert receipt["freshness_scope"] == freshness.COMMERCIAL_SCOPE
        assert receipt["full_visual_freshness"] is False
        assert receipt["reason"] == "visual_source_commercial_mismatch"


def test_material_drift_abort_is_explicit() -> None:
    with tempfile.TemporaryDirectory() as td:
        repo, intent = make_repo(Path(td))
        receipt = freshness.create_receipt(
            repo,
            intent,
            run_id="606",
            run_attempt="1",
            event_name="workflow_run",
            workflow_head_sha=run(repo, "git", "rev-parse", "HEAD"),
            upstream_run_id=None,
            upstream_head_sha=None,
            build_reported=True,
            persisted=False,
            history_ready=True,
            reason_override="material_source_drift_after_rebuild",
        )
        assert receipt["fresh_build"] is False
        assert receipt["outcome"] == "aborted_on_material_drift"
        assert receipt["reason"] == "material_source_drift_after_rebuild"
        staged = repo / "staged.json"
        staged.write_bytes((repo / freshness.VISUAL_PATH).read_bytes())
        assert freshness.verify_receipt(
            repo, receipt, expected_run_id="606", staged_path=staged
        ) == "aborted_on_material_drift"


if __name__ == "__main__":
    test_fresh_path()
    test_fresh_giveaway_only_path_does_not_claim_full_visual_freshness()
    test_fresh_commercial_only_path_does_not_claim_full_visual_freshness()
    test_progressive_open_semantic_queue_is_fresh_current_catalogue()
    test_phase_b_open_pass1_is_fresh_current_catalogue()
    test_contradictory_progressive_flags_fail_closed()
    test_open_pass2_preserves_semantics_without_claiming_full_freshness()
    test_degraded_no_build()
    test_stale_mismatch_fails_closed()
    test_giveaway_source_mismatch_fails_closed()
    test_commercial_source_mismatch_fails_closed()
    test_material_drift_abort_is_explicit()
    print(
        "VISUAL_FRESHNESS_RECEIPT_TESTS=PASS "
        "cases=fresh_full,fresh_giveaway,fresh_commercial,phase_a_open_queue,phase_b_open_pass1,pass2_incomplete_degraded,contradictory_progressive,degraded,stale_mismatch,giveaway_mismatch,commercial_mismatch"
    )

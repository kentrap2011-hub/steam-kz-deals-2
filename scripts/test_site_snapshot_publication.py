#!/usr/bin/env python3
"""Offline Git fixtures for continued publication under upstream progress."""
import tempfile
from pathlib import Path

import site_snapshot_publication as publication
import test_visual_freshness_receipt as fixture
import visual_freshness_receipt as freshness


def git(repo, *args):
    return fixture.run(repo, "git", *args)


def write(repo, path, text):
    p = repo / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def test_feed_snapshot():
    with tempfile.TemporaryDirectory() as td:
        repo, intent = fixture.make_repo(Path(td))
        base = git(repo, "rev-parse", "HEAD")
        fixture.write_json(repo / publication.VISUAL, {
            "production_contract": fixture.full_material_contract(intent),
            "items": [{"id": 123}],
        })
        write(repo, publication.STATUS, '{"prepared":true}')
        candidate = fixture.commit_all(repo, "validated feed")
        git(repo, "reset", "--hard", base)
        write(repo, "data/cache/deep_lite_state.json", '{"new":1}')
        fixture.commit_all(repo, "Deep Lite acceptance")
        write(repo, "data/production/pre_ai/taste_steam_review_dossier_work.json", '{"new":2}')
        write(repo, publication.STATUS, '{"newer":true}')
        remote = fixture.commit_all(repo, "Dossier acceptance and independent status")
        publication.prepare(repo, candidate, remote, "visual")
        assert publication.ancestor(repo, remote, "HEAD")
        assert publication.ancestor(repo, candidate, "HEAD")
        assert (repo / publication.STATUS).read_text() == '{"newer":true}'
        assert (repo / "data/cache/deep_lite_state.json").read_text() == '{"new":1}'
        assert (repo / "data/production/pre_ai/taste_steam_review_dossier_work.json").read_text() == '{"new":2}'
        assert git(repo, "rev-parse", "HEAD:" + publication.VISUAL) == git(repo, "rev-parse", candidate + ":" + publication.VISUAL)
        intent[publication.SNAPSHOT_KEY] = candidate
        receipt = freshness.create_receipt(
            repo, intent, run_id="101", run_attempt="1", event_name="workflow_run",
            workflow_head_sha=base, upstream_run_id=None, upstream_head_sha=None,
            build_reported=True, persisted=True, history_ready=True, reason_override=None)
        assert not receipt["fresh_build"]
        assert receipt["reason"] == freshness.SNAPSHOT_PROGRESS_REASON
        staged = repo / publication.VISUAL
        assert freshness.verify_receipt(repo, receipt, expected_run_id="101", staged_path=staged) == "degraded/no_fresh_build"
        write(repo, "data/cache/deep_lite_state.json", '{"new":3}')
        fixture.commit_all(repo, "another acceptance before Pages")
        assert freshness.verify_receipt(repo, receipt, expected_run_id="101", staged_path=staged) == "degraded/no_fresh_build"
        original = (repo / publication.VISUAL).read_bytes()
        write(repo, publication.VISUAL, '{"tampered":true}')
        try:
            freshness.verify_receipt(repo, receipt, expected_run_id="101", staged_path=staged)
        except SystemExit:
            pass
        else:
            raise AssertionError("tampered working visual must not pass snapshot receipt")
        (repo / publication.VISUAL).write_bytes(original)
        write(repo, publication.VISUAL, '{"newer_feed":true}')
        newest = fixture.commit_all(repo, "newer feed")
        try:
            publication.prepare(repo, candidate, newest, "visual")
        except publication.Superseded:
            pass
        else:
            raise AssertionError("older feed must not overwrite newer publication")
        try:
            freshness.verify_receipt(repo, receipt, expected_run_id="101", staged_path=staged)
        except SystemExit:
            pass
        else:
            raise AssertionError("old receipt must not authorize newer/different visual bytes")


def test_status_snapshot():
    with tempfile.TemporaryDirectory() as td:
        repo, _ = fixture.make_repo(Path(td))
        write(repo, "status-source", "one")
        write(repo, "scripts/build_site_status.py",
              "import json\nfrom pathlib import Path\n"
              "assert json.loads(Path('data/production/site/current_status.json').read_text())['value'] == Path('status-source').read_text()\n")
        write(repo, publication.STATUS, '{"value":"old"}')
        base = fixture.commit_all(repo, "status fixture")
        fixture.write_json(repo / publication.STATUS, {
            publication.STATUS_PARENT_KEY: base, "value": "one",
        })
        candidate = fixture.commit_all(repo, "validated status")
        git(repo, "reset", "--hard", base)
        write(repo, "status-source", "two")
        remote = fixture.commit_all(repo, "new analysis")
        publication.prepare(repo, candidate, remote, "status")
        assert (repo / "status-source").read_text() == "two"
        publication.validate_published_status(repo)
        write(repo, publication.STATUS, '{"value":"corrupt"}')
        try:
            publication.validate_published_status(repo)
        except publication.PublicationConflict:
            pass
        else:
            raise AssertionError("modified status must not pass snapshot validation")
        git(repo, "reset", "--hard", "HEAD")
        fixture.write_json(repo / publication.STATUS, {"value": "two"})
        newest = fixture.commit_all(repo, "newer status")
        try:
            publication.prepare(repo, candidate, newest, "status")
        except publication.Superseded:
            pass
        else:
            raise AssertionError("older status must not overwrite newer publication")


def test_auxiliary_conflict():
    with tempfile.TemporaryDirectory() as td:
        repo, _ = fixture.make_repo(Path(td))
        base = git(repo, "rev-parse", "HEAD")
        write(repo, publication.VISUAL, '{"candidate":true}')
        path = "data/cache/duration_estimates.json"
        write(repo, path, "candidate duration")
        candidate = fixture.commit_all(repo, "validated feed and cache")
        git(repo, "reset", "--hard", base)
        write(repo, path, "concurrent duration")
        remote = fixture.commit_all(repo, "different cache update")
        try:
            publication.prepare(repo, candidate, remote, "visual")
        except publication.PublicationConflict:
            pass
        else:
            raise AssertionError("concurrent cache update must not be overwritten")
        assert (repo / path).read_text() == "concurrent duration"


if __name__ == "__main__":
    test_feed_snapshot()
    test_status_snapshot()
    test_auxiliary_conflict()
    print("SITE_SNAPSHOT_PUBLICATION_TESTS=PASS")

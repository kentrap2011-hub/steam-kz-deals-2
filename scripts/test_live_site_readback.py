import json
from pathlib import Path
from tempfile import TemporaryDirectory
from verify_live_site_readback import check_payloads

with TemporaryDirectory() as tmp:
    root = Path(tmp)
    (root / "data").mkdir()
    files = {"index.html": b"html", "app.js": b"app",
             "progressive-personalization-ui.js": b"ui",
             "data/publication-disposition.json": json.dumps({"sections": {"status": {"disposition": "fresh"}}}).encode(),
             "data/current.json": json.dumps({"items": [{"title": "test", "priority_rank": 1,
                 "analysis_semantic_source": "deep_lite", "total_score": 50}]}).encode(),
             "data/status.json": json.dumps({"processing_status": {"deep_lite_completed_count": 1}}).encode()}
    for path, body in files.items():
        (root / path).write_bytes(body)
    result = check_payloads(root, files.__getitem__)
    assert result["statistics"]["deep_lite_completed_count"] == 1
    assert result["visible_lite"] == 1
    def stale(path):
        return b"old" if path == "data/status.json" else files[path]
    try:
        check_payloads(root, stale)
    except ValueError as exc:
        assert "data/status.json" in str(exc)
    else:
        raise AssertionError("stale live status passed")
print("LIVE_SITE_READBACK_TESTS=PASS")

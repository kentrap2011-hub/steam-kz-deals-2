import json
from pathlib import Path
from tempfile import TemporaryDirectory
from verify_live_site_readback import check_payloads, catalog_date_summary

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

dates = [
    {"id": "late", "catalog_added_at_utc": "2026-12-04T10:00:00Z"},
    {"id": "early", "catalog_added_at_utc": "2026-11-23T00:54:40+00:00"},
    {"id": "same", "catalog_added_at_utc": "2026-12-04T13:00:00+03:00"},
    {"id": "unknown", "updated_at_utc": "2026-12-04T15:00:00Z"},
    {"id": "invalid", "catalog_added_at_utc": "2026-12-04T12:00:00"},
]
summary = catalog_date_summary(dates)
assert (summary["known"], summary["unknown"], summary["distinct"]) == (3, 2, 2)
assert summary["newest_first"]["id"] == "late" and summary["oldest_first"]["id"] == "early"
assert catalog_date_summary([dates[3]])["newest_first"] is None
assert result["catalog_added_dates"]["unknown"] == 1
print("LIVE_SITE_CATALOG_DATE_READBACK_TESTS=PASS")

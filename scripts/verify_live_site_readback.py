"""Verify live HTTP bytes after a successful Pages deployment, never write state."""
import argparse
import hashlib
import json
from pathlib import Path
import time
from urllib.parse import urljoin
from urllib.request import Request, urlopen


def check_payloads(staged, fetch):
    manifest = json.loads((staged / "data/publication-disposition.json").read_bytes())
    paths = ["index.html", "app.js", "progressive-personalization-ui.js",
             "data/publication-disposition.json", "data/current.json"]
    fresh_status = manifest["sections"]["status"]["disposition"] == "fresh"
    if fresh_status:
        paths.append("data/status.json")
    for path in paths:
        local = (staged / path).read_bytes()
        remote = fetch(path)
        if remote != local:
            raise ValueError(f"live byte mismatch: {path}")
        print("LIVE_HTTP_EXACT", path, hashlib.sha256(remote).hexdigest())
    visual = json.loads((staged / "data/current.json").read_bytes())
    rows = visual.get("items") or []
    lite = [r for r in rows if r.get("analysis_semantic_source") == "deep_lite"]
    summary = {"visible": len(rows), "visible_lite": len(lite),
               "top": [{"title": r.get("title"), "priority_rank": r.get("priority_rank"),
                        "analysis_source": r.get("analysis_semantic_source"),
                        "total_score": r.get("total_score")} for r in rows[:8]]}
    if fresh_status:
        status = json.loads((staged / "data/status.json").read_bytes())["processing_status"]
        summary["statistics"] = {k: v for k, v in status.items()
                                 if k.startswith("deep_lite_") or k.startswith("dossier_v3_")}
        summary["status_disposition"] = "fresh_exact_live"
    else:
        summary["status_disposition"] = "omitted_not_verified"
    return summary


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", required=True)
    parser.add_argument("--staged", type=Path, required=True)
    args = parser.parse_args()
    base = args.url.rstrip("/") + "/"
    if not base.startswith("https://"):
        raise ValueError("expected HTTPS Pages URL")
    # Bounded CDN propagation allowance, no deployment retries or new schedule.
    for attempt in range(6):
        def fetch(path):
            url = urljoin(base, path) + "?live_readback=" + str(time.time_ns())
            with urlopen(Request(url, headers={"Cache-Control": "no-cache, no-store",
                         "Pragma": "no-cache", "Accept-Encoding": "identity"}), timeout=12) as response:
                if response.status != 200:
                    raise ValueError(f"HTTP {response.status}: {path}")
                return response.read()
        try:
            print("LIVE_SITE_READBACK", json.dumps(check_payloads(args.staged, fetch), ensure_ascii=False))
            return
        except (OSError, ValueError) as exc:
            print(f"LIVE_READBACK_ATTEMPT {attempt+1}: {exc}")
            if attempt == 5:
                raise
            time.sleep(5)


if __name__ == "__main__":
    main()

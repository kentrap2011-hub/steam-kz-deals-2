#!/usr/bin/env python3
from __future__ import annotations

import json
from pathlib import Path

SRC = Path("data/production/visual/current.json")
OUT = Path("data/production/visual/ranking_review.jsonl")


from build_ranking_lookup import v3_compact_row
import purchase_v3_publication as publication


def build() -> None:
    data = json.loads(SRC.read_text(encoding="utf-8"))
    status = data.get('purchase_v3_status') or {}
    rows = []
    for game in publication.verified_diagnostic_cards(data):
        offer = game['purchase_v3']
        row = v3_compact_row(game, status)
        row.update(id=game['id'], title=game.get('title'), summary=game.get('summary'),
                   strengths=game.get('why_fit') or [], weaknesses_risks=game.get('risks') or [],
                   anchor_publication_provenance=offer.get('anchor_publication_provenance'),
                   provisional_personal_evidence=offer.get('provisional_personal_evidence') or [],
                   content_inventory=offer.get('content_inventory') or [],
                   purchase_alternatives=offer.get('purchase_alternatives') or [],
                   content_alternatives=offer.get('content_alternatives') or [])
        rows.append(json.dumps(row, ensure_ascii=False, separators=(",", ":")))
    OUT.write_text("".join(row+"\n" for row in rows), encoding="utf-8")
    print(f"RANKING_REVIEW_ROWS={len(rows)}")
    print(f"RANKING_REVIEW_CONTRACT={publication.RANKING_AUTHORITY}")
    print(f"RANKING_REVIEW_SNAPSHOT_STATUS={status.get('status', 'unavailable')}")


if __name__ == "__main__":
    build()

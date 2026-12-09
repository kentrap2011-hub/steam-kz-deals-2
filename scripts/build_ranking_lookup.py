import json
import shutil
import purchase_v3_publication as publication
from collections import defaultdict
from pathlib import Path

ROOT = Path('.')
SOURCE = ROOT / 'data/production/visual/current.json'
LEGACY_LOOKUP = ROOT / 'data/production/visual/ranking_lookup.json'
LOOKUP_DIR = ROOT / 'data/production/visual/ranking_lookup'
MANIFEST = LOOKUP_DIR / '_manifest.json'


def bucket_for(title):
    text = str(title or '').strip().casefold()
    if not text:
        return '_'
    first = text[0]
    if 'a' <= first <= 'z':
        return first
    if '0' <= first <= '9':
        return '0-9'
    return '_'


def component_points(game, section, component_id):
    score = game.get('score_breakdown') or {}
    for row in score.get(section) or []:
        if row.get('id') == component_id:
            return row.get('points')
    return None


def compact_row(game):
    score = game.get('score_breakdown') or {}
    precision = score.get('precision') or {}
    return {
        'rank': game.get('priority_rank'),
        'total_score': game.get('total_score'),
        'personal_score': game.get('personal_score'),
        'purchase_score': game.get('purchase_score'),
        'score_precision': precision.get('code'),
        'taste_points': component_points(game, 'personal_components', 'taste'),
        'wishlist_points': component_points(game, 'personal_components', 'wishlist'),
        'achievement_points': component_points(game, 'personal_components', 'achievements'),
        'duration_points': component_points(game, 'personal_components', 'duration'),
        'risk_points': component_points(game, 'personal_components', 'risk'),
        'savings_rub': game.get('savings_rub'),
        'savings_points': component_points(game, 'purchase_components', 'savings'),
        'price_points': component_points(game, 'purchase_components', 'price'),
        'history_points': component_points(game, 'purchase_components', 'history'),
        'fit': game.get('fit'),
        'fit_evidence_state': game.get('fit_evidence_state'),
        'fit_evidence_confidence': game.get('fit_evidence_confidence'),
        'fit_evidence_state_source': game.get('fit_evidence_state_source'),
        'play_role': game.get('play_role'),
        'play_role_confidence': game.get('play_role_confidence'),
        'play_role_provenance': game.get('play_role_provenance') or [],
        'relative_start_priority': game.get('relative_start_priority'),
        'relative_start_priority_confidence': game.get('relative_start_priority_confidence'),
        'relative_start_priority_provenance': game.get('relative_start_priority_provenance') or [],
        'play_priority_context_source': game.get('play_priority_context_source'),
        'decision': game.get('decision'),
        'risk_level': game.get('risk_level'),
        'risk_status': game.get('risk_status'),
        'risk_codes': game.get('risk_codes') or [],
        'wishlist': bool(game.get('wishlist')),
        'discount_percent': game.get('discount_percent'),
        'history_quality': game.get('history_quality'),
        'original_price_rub': game.get('original_price_rub'),
        'current_price_rub': game.get('current_price_rub'),
        'sale_expiry_urgency': game.get('sale_expiry_urgency'),
    }


def v3_compact_row(game, snapshot_status):
    """Only V3 commercial metrics; preserve independently accepted personal evidence."""
    offer = game['purchase_v3']
    historical = snapshot_status.get('status') == 'stale'
    personal_prior = historical or bool(game.get('deep_lite_publication'))
    shared = compact_row(game)
    # Keep neutral personal/explanation metadata and compatible factual price names.
    for field in ('rank','total_score','purchase_score','savings_points','price_points',
                  'history_points','savings_rub','original_price_rub','current_price_rub','history_quality'):
        shared.pop(field, None)
    return {
        **shared,
        'ranking_contract': publication.RANKING_AUTHORITY,
        'rank': offer['rank'], 'offer_id': offer['offer_id'],
        'total_score': offer['score'], 'score_max': 100,
        'components': offer.get('components') or {},
        'personal_score': game.get('personal_score'),
        'personal_score_status': 'historical' if personal_prior else 'current_or_provisional_as_bound',
        'personal_provenance': game.get('deep_lite_publication'),
        'snapshot_status': snapshot_status.get('status'),
        'source_mailing_updated_at_utc': snapshot_status.get('source_mailing_updated_at_utc'),
        'prices_historical': historical, 'price_status': offer.get('price_status'),
        'price_rub': offer['price_rub'], 'price_range_rub': offer.get('price_range_rub'),
        'current_price_rub': None if historical else offer['price_rub'],
        'historical_price_rub': offer['price_rub'] if historical else None,
        'original_price_rub': None if historical else game.get('original_price_rub'),
        'sale_end_utc': offer.get('end_utc'), 'history_quality': offer.get('history_quality'),
        'fit': game.get('fit'), 'wishlist': bool(game.get('wishlist')),
        'store_url': offer.get('store_url'),
        'play_role': game.get('play_role'),
        'relative_start_priority': game.get('relative_start_priority'),
    }


def main():
    data = json.loads(SOURCE.read_text(encoding='utf-8'))
    status = data.get('purchase_v3_status') or {}
    games = sorted(publication.verified_diagnostic_cards(data), key=lambda g: str(g.get('title') or '').casefold())

    if LOOKUP_DIR.exists():
        shutil.rmtree(LOOKUP_DIR)
    LOOKUP_DIR.mkdir(parents=True, exist_ok=True)
    if LEGACY_LOOKUP.exists():
        LEGACY_LOOKUP.unlink()

    buckets = defaultdict(dict)
    for game in games:
        title = str(game.get('title') or game.get('id') or '').strip()
        if not title:
            continue
        buckets[bucket_for(title)][title] = v3_compact_row(game, status)

    counts = {}
    for bucket, rows in sorted(buckets.items()):
        path = LOOKUP_DIR / f'{bucket}.json'
        path.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        counts[bucket] = len(rows)

    manifest = {
        'schema_version': 5,
        'source': str(SOURCE),
        'bucket_rule': 'first case-folded title character; a-z, 0-9, or _',
        'item_count': sum(counts.values()),
        'bucket_counts': counts,
        'ranking_contract': publication.RANKING_AUTHORITY,
        'snapshot_status': status.get('status', 'unavailable'),
        'source_mailing_updated_at_utc': status.get('source_mailing_updated_at_utc'),
    }
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'RANKING_LOOKUP_ITEMS={manifest["item_count"]}')
    print(f'RANKING_LOOKUP_BUCKETS={len(counts)}')


if __name__ == '__main__':
    main()

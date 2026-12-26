import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import apply_fixed_package_purchase_options as package_options
import build_daily_visual_payload as base_builder
import card_explanation_policy
import duration_enrichment
import deep_lite
import visual_material_freshness_guard as material_guard
import giveaway_visual_handoff
import giveaway_analysis_reuse
import play_priority_context
import priority_ranking
import progressive_personalization
import refine_visual_ranking as refiner
import refresh_visual_commercial_fields as commercial_refresh
import purchase_v3_publication
from semantic_runtime_completion import apply_visual_semantic_status
from dossier_v3_canonical import read_only_git_snapshot

ROOT = Path('.')
OUT = ROOT / 'data/production/visual/current.json'
SEMANTIC_PAYLOAD = ROOT / 'data/production/pre_ai/chatgpt_payload.json'
DURATION_CONTRACT = ROOT / 'config/duration_enrichment_contract.json'
DURATION_CACHE = ROOT / 'data/cache/duration_estimates.json'
COMMERCIAL_STORE = ROOT / 'data/production/pre_ai/store_snapshot.json'
COMMERCIAL_FAMILY = ROOT / 'data/production/pre_ai/family_graph.json'
COMMERCIAL_HISTORY = ROOT / 'data/production/pre_ai/history_snapshot.json'

COMMERCIAL_SOURCE_PATHS = {
    'payload_blob_sha': 'data/production/pre_ai/chatgpt_payload.json',
    'store_snapshot_blob_sha': 'data/production/pre_ai/store_snapshot.json',
    'family_graph_blob_sha': 'data/production/pre_ai/family_graph.json',
    'history_snapshot_blob_sha': 'data/production/pre_ai/history_snapshot.json',
}
COMMERCIAL_CONTRACT_KEYS = {
    'payload_blob_sha': 'commercial_source_payload_blob_sha',
    'store_snapshot_blob_sha': 'commercial_source_store_snapshot_blob_sha',
    'family_graph_blob_sha': 'commercial_source_family_graph_blob_sha',
    'history_snapshot_blob_sha': 'commercial_source_history_snapshot_blob_sha',
}
# Only precomputed canonical semantic evidence, never off-screen paid offers.
# Bind the preserved full-scope index to the same GitHub-owned semantic inputs.
GIVEAWAY_SEMANTIC_SOURCE_PATHS = {
    'payload': 'data/production/pre_ai/chatgpt_payload.json',
    'progressive_context': 'data/production/pre_ai/progressive_candidate_context.jsonl',
    'dossier': 'data/production/pre_ai/taste_steam_review_dossier_work.json',
    'translation': 'data/production/pre_ai/chatgpt_ru_description_status.json',
    'taste_queue': 'data/production/pre_ai/chatgpt_taste_queue.jsonl',
    'deep_state': 'data/cache/progressive_pass2_state.json',
    'explanation_policy': 'scripts/card_explanation_policy.py',
}


def giveaway_semantic_source_binding():
    return {
        key: base_builder.git_sha(path)
        for key, path in GIVEAWAY_SEMANTIC_SOURCE_PATHS.items()
    }


def attach_precomputed_giveaway_analysis(ready):
    cards = giveaway_analysis_reuse.canonical_sources_for_refresh(
        ready.get('giveaway_analysis_source'),
        ready.get('items') or [],
        giveaway_semantic_source_binding(),
    )
    return giveaway_analysis_reuse.attach(giveaway_visual_handoff.derive_from_path(), cards)


SEMANTIC_PRESERVED_FIELDS = (
    'deep_lite_publication',
    'current_analysis_state',
    'current_effective_analysis_source',
    'fit',
    'source_fit',
    'taste_factors',
    'why_fit',
    'why_fit_status',
    'why_fit_provenance',
    'score_explainability_status',
    'risks',
    'risk_codes',
    'risk_status',
    'risk_provenance',
    'cautions',
    'caution_provenance',
    'negative_assessment_status',
    'risk_level',
    'risk_penalty',
    'direct_user_evidence',
    'taste_rank',
    'play_role',
    'start_priority',
    'play_priority_context',
    'analysis_state',
    'analysis_tier',
    'ranking_stage',
    'ranking_stage_rank',
    'analysis_issue_code',
    'analysis_semantic_source',
    'analysis_semantic_generation_id',
    'pass1_attempted',
    'pass2_attempted',
    'analysis_resolution_pass',
    'fast_stage_state',
    'fast_stage_outcome',
    'dossier_stage_state',
    'deep_stage_state',
    'deep_stage_outcome',
    'deep_recovery_state',
    'effective_analysis_source',
    'deep_lite',
    'deep_lite_fit_points',
)


def bound_paid_source_funnel(ready, path=None):
    """Expose only a complete manifest bound to this visual's discovery source."""
    path = Path(path or 'data/production/manifest.json')
    if not path.is_file():
        return None
    manifest = json.loads(path.read_text(encoding='utf-8'))
    if manifest.get('complete') is not True or manifest.get('country_code') != 'kz':
        return None
    visual_source = (ready.get('source_mailing_updated_at_utc')
                     or ready.get('commercial_source_mailing_updated_at_utc'))
    if not visual_source or manifest.get('updated_at_utc') != visual_source:
        return None
    funnel = manifest.get('filtering_funnel') or {}
    fields = (
        'source_reported_rows', 'source_rows_seen', 'parsed_rows',
        'removed_non_paid_or_missing_price', 'removed_discount_below_50',
        'removed_price_above_4500', 'removed_obvious_extras',
        'removed_software_only', 'removed_obscure_low_signal',
        'eligible_rows_before_partition_dedupe',
        'unique_eligible_after_partition_dedupe',
        'base_candidates_entering_lightweight_suitability',
        'eligible_suitable_base_games', 'dlc_identified_from_admitted_bases',
        'dlc_admitted_after_price_discount', 'dlc_rejected_after_price_discount',
        'bundle_offers_seen', 'bundle_offers_surviving_cheap_gate',
        'bundle_offers_admitted', 'eligible_paid_rows_after_targeted_dlc',
        'broad_shortlist_items', 'paid_shortlist_items',
    )
    metrics = {}
    for key in fields:
        value = funnel.get(key)
        if type(value) is int and value >= 0:
            metrics[('paid_' if key.startswith('source_') else 'paid_source_') + key] = value
    partitions = [
        {
            'partition_id': row.get('id'),
            'rows_seen': row.get('rows_seen'),
            'eligible_rows_after_local_gate': row.get('eligible_rows_after_local_gate'),
        }
        for row in (manifest.get('search_partitions') or [])
        if isinstance(row, dict) and row.get('id') in {'games', 'dlc'}
        and type(row.get('rows_seen')) is int
    ]
    if metrics.get('paid_source_rows_seen') is not None:
        if sum(row['rows_seen'] for row in partitions) != metrics['paid_source_rows_seen']:
            raise ValueError('paid discovery partition row counts do not reconcile')
    parsed = metrics.get('paid_source_parsed_rows')
    accepted = metrics.get('paid_source_eligible_rows_before_partition_dedupe')
    rejection_keys = (
        'non_paid_or_missing_price', 'discount_below_50',
        'price_above_4500', 'obvious_extras', 'software_only',
        'obscure_low_signal',
    )
    if parsed is not None and accepted is not None and all(
        'paid_source_removed_' + key in metrics for key in rejection_keys
    ):
        rejected = sum(metrics['paid_source_removed_' + key] for key in rejection_keys)
        if parsed != accepted + rejected:
            raise ValueError('paid discovery filtering funnel does not reconcile')
    # Other stage denominators are sourced from their own complete, current
    # GitHub producer artifacts; no inferred membership/price/suitability.
    graph_path = Path('data/production/pre_ai/family_graph.json')
    if graph_path.is_file():
        graph = json.loads(graph_path.read_text(encoding='utf-8'))
        if (graph.get('status') == 'complete'
                and graph.get('source_updated_at_utc') == visual_source):
            count = graph.get('family_count')
            if type(count) is int and count >= 0:
                metrics['paid_source_family_resolved_offers'] = count
    package_path = Path('data/production/pre_ai/fixed_package_options.json')
    if package_path.is_file():
        packages = json.loads(package_path.read_text(encoding='utf-8'))
        if (packages.get('status') == 'complete'
                and packages.get('source_mailing_updated_at_utc') == visual_source):
            count = packages.get('verified_package_content_resolution_count')
            if type(count) is int and count >= 0:
                metrics['paid_source_bundle_contents_resolved'] = count
    return {'metrics': metrics, 'partitions': partitions,
            'discovery_source_updated_at_utc': visual_source}


def cap_v3_family_projection(ready, *, full_ranked_scope):
    """Non-public bounded current V3 anchor-family projection, no legacy score."""
    rows = ready.get('items') or []
    by_id = {str(row['id']): row for row in rows}
    if len(by_id) != len(rows):
        raise ValueError('duplicate internal family identity')
    status = ready.setdefault('processing_status', {})
    previous = status.get('ranked_internal_paid_offer_count')
    internal = len(rows) if full_ranked_scope else max(len(rows), int(previous or 0))
    if full_ranked_scope:
        funnel = bound_paid_source_funnel(ready)
        if funnel is not None:
            status.update(funnel['metrics'])
            ready['paid_source_partitions_funnel'] = funnel['partitions']
    state = (ready.get('purchase_v3_status') or {}).get('status')
    cards = purchase_v3_publication.verified_diagnostic_cards(ready) if purchase_v3_publication.current_projection(ready) else []
    if purchase_v3_publication.current_projection(ready) and not cards:
        purchase_v3_publication.clear_view(ready, 'unverified_current_v3_projection')
        state = 'unavailable'
    visible = []
    for card in cards:
        row = by_id.get(str(card['id']))
        if row is None:
            # A private anchor can be projected only from the actual sealed
            # multi-game offer. It is never a separate App sale family.
            offer = card.get('purchase_v3') or {}
            inventory = offer.get('content_inventory') or []
            if (card.get('bundle_only_analysis') is True
                    and offer.get('offer_id') in (card.get('bundle_member_offer_ids') or [])
                    and len({str(x.get('appid')) for x in inventory if x.get('app_type') == 'game'}) >= 2
                    and card.get('base_appids') == [str(card['id']).removeprefix('game:')]
                    and any(x.get('appid') == card['base_appids'][0] and x.get('accepted_personal_score') == card.get('personal_score')
                            for x in inventory)):
                row = dict(card)
            elif full_ranked_scope:
                raise ValueError('V3 current offer lacks exact anchor family')
            else:
                continue
        progressive_personalization.remove_legacy_purchase_fields(row)
        row['priority_rank'] = card['priority_rank']
        visible.append(row)
    current_count = len(cards)
    if full_ranked_scope:
        internal += sum(row.get('bundle_only_analysis') is True for row in visible
                        if str(row['id']) not in by_id)
    status.update(ranked_internal_paid_offer_count=internal,
                  visible_paid_offer_count=current_count,
                  visible_paid_offer_limit=100,
                  hidden_below_visible_line_count=max(0, internal-current_count))
    ready['visible_paid_publication'] = {
        'maximum': 100, 'ranked_internal_count': internal,
        'visible_count': current_count,
        'hidden_below_visible_line_count': max(0, internal-current_count),
        'mode': 'v3_only_bound_family_projection',
        'purchase_ranking_state': state,
        'internal_family_projection_count': len(visible),
        'full_ranked_scope_at_build': full_ranked_scope,
        'deep_scope_truncated': False,
    }
    ready['items'] = visible
    ready['item_count'] = len(visible)
    return ready['visible_paid_publication']


def cap_visible_paid_offers(ready, *, full_ranked_scope):
    """Current V3 cap; retain legacy branch for explicit historical tests."""
    if ready.get('purchase_ranking_authority') == purchase_v3_publication.RANKING_AUTHORITY:
        return cap_v3_family_projection(ready, full_ranked_scope=full_ranked_scope)
    rule = json.loads(
        Path('config/mailing_policy.json').read_text(encoding='utf-8')
    ).get('visible_paid_publication') or {}
    maximum = rule.get('maximum_current_paid_offers')
    if type(maximum) is not int or maximum != 100:
        raise ValueError('canonical paid visual cap must be exactly 100')
    if rule.get('cap_only_after_family_resolution_and_canonical_final_ranking') is not True:
        raise ValueError('paid visual cap cannot be applied before canonical ranking')
    if rule.get('reduces_eligible_deep_analysis_scope') is not False:
        raise ValueError('paid visual cap cannot limit Deep scope')

    ranked = ready.get('items') or []
    for expected, item in enumerate(ranked, 1):
        if item.get('priority_rank') != expected:
            raise ValueError('paid visual cap requires finalized canonical priority ranks')

    visible = ranked[:maximum]
    # This is a fail-closed publication check, not a new discovery eligibility
    # gate. Paid candidates outside the visible line stay in Deep's own scope.
    for item in visible:
        try:
            discount = float(item.get('discount_percent'))
            price = float(item.get('current_price_kzt'))
        except (TypeError, ValueError):
            raise ValueError('visible paid offer missing KZ price/discount')
        if not (discount >= 50.0 and 0.0 < price <= 4500.0):
            raise ValueError('visible paid offer violates current 50%/4500 KZT bound')

    status = ready.setdefault('processing_status', {})
    if full_ranked_scope:
        funnel = bound_paid_source_funnel(ready)
        if funnel is not None:
            status.update(funnel['metrics'])
            ready['paid_source_partitions_funnel'] = funnel['partitions']
    previous_internal = status.get('ranked_internal_paid_offer_count')
    internal = (
        len(ranked) if full_ranked_scope
        else max(len(ranked), int(previous_internal or 0))
    )
    status['ranked_internal_paid_offer_count'] = internal
    status['visible_paid_offer_count'] = len(visible)
    status['visible_paid_offer_limit'] = maximum
    status['hidden_below_visible_line_count'] = max(0, internal - len(visible))
    ready['visible_paid_publication'] = {
        'maximum': maximum,
        'ranked_internal_count': internal,
        'visible_count': len(visible),
        'hidden_below_visible_line_count': max(0, internal - len(visible)),
        'mode': 'rolling_after_canonical_ranking',
        'full_ranked_scope_at_build': full_ranked_scope,
        'deep_scope_truncated': False,
    }
    ready['items'] = visible
    ready['item_count'] = len(visible)
    return ready['visible_paid_publication']


def normalize_media_url(value):
    if isinstance(value, str) and value.startswith('https://shared.fastly.steamstatic.com/'):
        return 'https://shared.akamai.steamstatic.com/' + value[len('https://shared.fastly.steamstatic.com/'):]
    return value


def load_duration_entries():
    if not DURATION_CONTRACT.exists():
        return {}
    contract = duration_enrichment.load_json(DURATION_CONTRACT)
    cache = duration_enrichment.load_cache(DURATION_CACHE, contract)
    entries = cache.get('entries') or {}
    return entries if isinstance(entries, dict) else {}


def apply_duration_resolution(game, projection, duration_entries, preserve_existing_fallback=False):
    structured = duration_enrichment.structured_duration_for_game(game, duration_entries)
    if structured:
        resolved = structured
    elif preserve_existing_fallback and game.get('duration_estimate_source') != 'igdb_game_time_to_beats_normally':
        return False
    else:
        resolved = duration_enrichment.resolve_duration_for_game(
            game,
            projection,
            duration_entries,
            refiner.extract_duration_hours,
        )

    hours = resolved.get('hours')
    band, penalty = refiner.duration_band(hours)
    fields = {
        'estimated_duration_hours': hours,
        'duration_estimate_source': resolved.get('source'),
        'duration_estimate_provenance': resolved.get('provenance'),
        'duration_preference_band': band,
        'duration_tiebreak_penalty': penalty,
    }
    changed = False
    for key, value in fields.items():
        if game.get(key) != value:
            game[key] = value
            changed = True
    return changed


def duration_source_distribution(items):
    counts = {'structured_igdb': 0, 'legacy_text': 0, 'unknown': 0}
    for game in items or []:
        source = game.get('duration_estimate_source')
        if source == 'igdb_game_time_to_beats_normally':
            counts['structured_igdb'] += 1
        elif source == 'legacy_text_explicit_duration_phrase':
            counts['legacy_text'] += 1
        else:
            counts['unknown'] += 1
    return counts


def _set_if_changed(game, key, value):
    if game.get(key) == value:
        return False
    game[key] = value
    return True


def explanation_risk_candidates(taste_entry, projection, practical):
    risks = refiner.personal_taste_risks(taste_entry)
    for code, row in refiner.structural_risks(projection, practical).items():
        refiner.add_risk(
            risks,
            code,
            row['score'],
            row['text'],
            row.get('source') or 'derived',
        )
    return risks


def apply_card_explanation_policy(game, taste_entry, projection, update_scoring=True):
    """Apply the one canonical player-facing explanation policy.

    Ranking/scoring still receives the full existing risk candidate set. Only the
    player-facing negative block is fail-closed to grounded sources.
    """
    changed = False

    is_deep = taste_entry.get('semantic_source') == 'progressive_pass2'
    is_lite = taste_entry.get('semantic_source') in {'deep_lite', 'deep_lite_last_accepted'}
    if is_lite:
        accepted_reasons = taste_entry.get('deep_lite_positives') or []
        reasons = (
            card_explanation_policy.historical_lite_visible_positives(accepted_reasons)
            if game.get('deep_lite_publication') else list(accepted_reasons)[:2]
        )
        why_fit_provenance = [{
            'source': ('deep_lite_last_accepted_provisional' if game.get('deep_lite_publication') else 'deep_lite_exact_accepted_one_pass'),
            'item_id': taste_entry.get('deep_lite_item_id'),
            'dossier_content_sha256': taste_entry.get('dossier_content_sha256'),
        } for _ in reasons]
    elif is_deep:
        reasons, why_fit_provenance = card_explanation_policy.deep_score_reasons(taste_entry)
    else:
        reasons, why_fit_provenance = card_explanation_policy.positive_reasons(
            taste_entry.get('positive_evidence') or [],
            source_binding=taste_entry.get('positive_evidence_binding'),
        )
    changed |= _set_if_changed(game, 'why_fit', reasons)
    changed |= _set_if_changed(
        game,
        'why_fit_status',
        {
            'has_described_fit': bool(reasons),
            'grounding': (
                'grounded' if reasons else (
                    'migration_required'
                    if is_deep and taste_entry.get('deep_score_explainability_status') == 'migration_required'
                    else 'insufficient_evidence'
                )
            ),
        },
    )
    changed |= _set_if_changed(game, 'why_fit_provenance', why_fit_provenance)
    changed |= _set_if_changed(
        game,
        'score_explainability_status',
        taste_entry.get('deep_score_explainability_status') if is_deep else None,
    )

    risks = explanation_risk_candidates(taste_entry, projection, game.get('practical') or {})
    visible = card_explanation_policy.visible_risk_payload(risks)
    cautions, caution_provenance = card_explanation_policy.deep_cautions(taste_entry)
    if is_lite:
        cautions = list(taste_entry.get('deep_lite_negatives') or [])[:2]
        caution_provenance = [{
            'source': ('deep_lite_last_accepted_provisional' if game.get('deep_lite_publication') else 'deep_lite_exact_accepted_one_pass'),
            'item_id': taste_entry.get('deep_lite_item_id'),
            'dossier_content_sha256': taste_entry.get('dossier_content_sha256'),
        } for _ in cautions]
    factor_cautions, factor_caution_provenance = card_explanation_policy.deep_score_qualifiers(taste_entry)
    for text, provenance in zip(factor_cautions, factor_caution_provenance):
        if text not in cautions and len(cautions) < 2:
            cautions.append(text)
            caution_provenance.append(provenance)
    negative_status = (
        taste_entry.get('deep_negative_assessment_status')
        if taste_entry.get('semantic_source') == 'progressive_pass2'
        else None
    )
    changed |= _set_if_changed(game, 'risks', visible['risks'])
    changed |= _set_if_changed(game, 'risk_codes', visible['risk_codes'])
    changed |= _set_if_changed(game, 'risk_status', visible['risk_status'])
    changed |= _set_if_changed(game, 'risk_provenance', visible['risk_provenance'])
    changed |= _set_if_changed(game, 'cautions', cautions)
    changed |= _set_if_changed(game, 'caution_provenance', caution_provenance)
    changed |= _set_if_changed(game, 'negative_assessment_status', negative_status)

    if update_scoring:
        # Preserve the existing ranking semantics: scoring sees all candidates,
        # including derived heuristics, while visibility requires grounding.
        _, _, risk_penalty, risk_level = refiner.risk_summary(risks)
        changed |= _set_if_changed(game, 'risk_penalty', risk_penalty)
        changed |= _set_if_changed(game, 'risk_level', risk_level)

    return changed, risks


def current_explanation_context():
    context_by_family = {
        str(row.get('family_id')): row
        for row in progressive_personalization.load_jsonl(progressive_personalization.PROGRESSIVE_CONTEXT)
        if row.get('family_id')
    }
    taste_entries = progressive_personalization.effective_taste_entries()
    projections = (
        (refiner.load_json(refiner.TASTE_PROJECTION).get('entries') or {})
        if refiner.TASTE_PROJECTION.exists()
        else {}
    )
    return context_by_family, taste_entries, projections


def explanation_inputs_for_game(game, context_by_family, taste_entries, projections):
    context = context_by_family.get(str(game.get('id') or '')) or {}
    taste_key = context.get('taste_subject_key')
    taste_entry = (progressive_personalization.publication_taste_entry(game)
                   if game.get('deep_lite_publication') else (taste_entries.get(taste_key) if taste_key else {}))
    projection = projections.get(taste_key) if taste_key else {}
    return (
        taste_entry if isinstance(taste_entry, dict) else {},
        projection if isinstance(projection, dict) else {},
    )


def bundle_only_personal_projection(items, payload, now):
    """Read accepted private App assessments for exact current bundle routes.

    These are inputs to V3 only, not ordinary paid families, giveaways or
    independent offers. Original Deep evidence and existing 0–60 formula
    are reused without a new semantic pass or a new price.
    """
    source = deep_lite.load(deep_lite.SOURCE_WORK)
    private = set(source.get('analysis_bundle_only_appids') or [])
    if not private or not deep_lite.contract()['active']:
        return []
    from bundle_member_analysis import current_scope, live_members
    current, observed = current_scope(now)
    prepared = live_members(source.get('analysis_bundle_members') or {}, now)
    if not observed or observed != source.get('analysis_bundle_observed_at_utc'):
        return []
    # A collection's representative or entitlement list is not an ordinary
    # independent App assessment. Only a genuine singleton game row wins.
    existing = {str(aid) for game in items for aid in game.get('base_appids') or []
                if len(game.get('base_appids') or []) == 1
                and (game.get('family_type') == 'base_game'
                     or game.get('id') == 'game:' + str(aid))}
    private &= set(current) & set(prepared) - existing
    if not private:
        return []
    wishlist = payload.get('wishlist_binding') or {}
    wish_context = wishlist.get('bundle_member_context') or {}
    wishlist_known = set(wish_context.get('checked_appids') or []) if (
        wish_context.get('observed_at_utc') == observed and wishlist.get('blob_sha')
        and wishlist.get('is_context_only_not_taste_proof') is True) else set()
    wishlist_ids = set(wish_context.get('wishlist_appids') or []) & wishlist_known
    matches = deep_lite.accepted_current_index(source, at=now, _only_appids=private)
    policy = priority_ranking.load_final_policy()
    result = []
    used = set()
    for entry, item in matches.values():
        appid = str(entry.get('appid') or '')
        if appid not in private or entry.get('fit_status') != 'fit':
            continue
        member = current[appid]
        if (item.get('family_id') != 'game:' + appid or item.get('taste_subject_key') != 'App_' + appid
                or entry.get('title') != member.get('title')
                or appid in used):
            continue
        routes = sorted(set(member.get('offer_ids') or []) & set(prepared[appid].get('offer_ids') or []))
        if not routes:
            continue
        used.add(appid)
        lite = {k: entry[k] for k in ('positives', 'negatives', 'nuances', 'placement_reason',
                                     'fit_status', 'fit_points', 'item_id', 'dossier_content_sha256')}
        if item.get('current_compatibility'):
            lite['current_compatibility'] = item['current_compatibility']
        card = {
            'id': item['family_id'], 'family_type': 'base_game', 'base_appids': [appid],
            'title': member['title'], 'bundle_only_analysis': True,
            'bundle_member_offer_ids': routes, 'analysis_state': 'analyzed_fit',
            'analysis_tier': 1, 'effective_analysis_source': 'deep',
            'analysis_semantic_source': 'deep_lite',
            'analysis_semantic_generation_id': item['semantic_generation_id'],
            'analysis_resolution_pass': 'deep_lite', 'deep_stage_state': 'completed',
            'deep_stage_outcome': 'analyzed_fit', 'pass2_attempted': True,
            'fit': 'strong' if entry['fit_points'] >= 42 else 'moderate',
            'deep_lite': lite, 'deep_lite_fit_points': entry['fit_points'],
            'ranking_stage': 'deep_fit', 'ranking_stage_rank': 1,
            'wishlist': appid in wishlist_ids if appid in wishlist_known else None,
            'practical': {}, 'offers': [],
            'summary': None,
            'description_status': 'needs_translation' if member.get('short_description') else 'missing_source',
        }
        taste = deep_lite.semantic_taste_entry(entry, item)
        apply_card_explanation_policy(card, taste, {}, update_scoring=False)
        # Lite negatives are exact accepted cautions, never legacy Taste risks.
        # This private projection bypasses the ordinary family presentation pass.
        for field in ('risks', 'risk_codes', 'risk_provenance', 'risk_status'):
            card.pop(field, None)
        priority_ranking.stamp_personal_projection(card, policy, now)
        if appid not in wishlist_known:
            for component in card['score_breakdown']['personal_components']:
                if component['id'] == 'wishlist':
                    component['value'] = 'не подтверждено'
        result.append(card)
    return sorted(result, key=lambda row: row['id'])


def annotate_v3_provisional(ready, items):
    """Carry personal-evidence provenance into V3 without changing its formula."""
    view = ready.get('purchase_v3_view')
    if not isinstance(view, dict):
        return
    by_family = {}
    by_appid = {}
    for game in items:
        proof = game.get('deep_lite_publication')
        if not proof:
            continue
        by_family[str(game.get('id'))] = proof
        for appid in game.get('base_appids') or []:
            by_appid[str(appid)] = proof
    for offer in view.get('items') or []:
        anchor = by_family.get(str(offer.get('anchor_family_id')))
        if anchor:
            offer['anchor_publication_provenance'] = anchor
        prior = []
        for entry in offer.get('content_inventory') or []:
            proof = by_appid.get(str(entry.get('appid')))
            if proof and entry.get('accepted_personal_score') is not None:
                prior.append({'appid': entry.get('appid'), 'provenance': proof})
        if prior:
            offer['provisional_personal_evidence'] = prior


def project_v3_catalog(ready, items, previous, now):
    """Project existing V3 winners onto complete game cards before V2 cap."""
    view = ready.get('purchase_v3_view')
    if not isinstance(view, dict):
        return
    try:
        by_id = {str(g['id']): g for g in items}
        if len(by_id) != len(items):
            raise ValueError('duplicate anchor family')
        old = {}
        if isinstance(previous, dict):
            old.update({str(g['id']): g for g in previous.get('items', [])})
            old.update({str(g['id']): g for g in (previous.get('purchase_v3_view') or {}).get('catalog_items', [])})
        observations = purchase_v3_publication.model.load(purchase_v3_publication.SIDE)
        if purchase_v3_publication.digest(purchase_v3_publication.SIDE) != view['source_observation_sha256']:
            raise ValueError('observation changed')
        public = {r['id']: r for r in observations['public']['public_offer_observations']}
        personal = {r['id']: r for r in observations['personal']['rows']}
        cards = []
        for rank, offer in enumerate(view['items'], 1):
            anchor = by_id[str(offer['anchor_family_id'])]
            if offer['rank'] != rank:
                raise ValueError('invalid V3 rank')
            key = offer['offer_id']
            conditional = offer['price_status'] == 'conditional_estimate'
            discount = (personal[key]['conditional_estimate']['personal_discount_lower_bound']
                        if conditional else public[key]['discount_percent'])
            if type(discount) not in (int, float) or not 0 <= discount <= 100:
                raise ValueError('invalid route discount')
            old_price = None
            if not conditional:
                for route in anchor.get('offers') or []:
                    if ((route.get('web_url') or '').rstrip('/') == offer['store_url'].rstrip('/')
                            and route.get('discount_percent') == discount
                            and route.get('current_price_rub') == offer['price_rub']):
                        old_price = route.get('original_price_rub')
                        break
            card = dict(anchor)
            prior = old.get(str(anchor['id']))
            added = (prior.get('catalog_added_at_utc') if prior is not None
                     else now.isoformat() if isinstance(previous, dict) and 'items' in previous else None)
            card.update(priority_rank=rank, purchase_v3=offer,
                        catalog_added_at_utc=added,
                        current_price_rub=offer['price_rub'], current_price_kzt=offer['price_kzt'],
                        original_price_rub=old_price, discount_percent=discount,
                        sale_end_utc=offer.get('end_utc'), web_url=offer['store_url'], steam_url=None,
                        better_purchase_option=None, previously_free=False, historical_minimum_rub=None)
            end = purchase_v3_publication.model.timestamp(offer.get('end_utc'))
            days = (end.date()-now.date()).days if end else None
            card['sale_expiry_urgency_rank'] = 0 if days == 0 else 1 if days == 1 else 2
            cards.append(card)
        if len(cards) != view['item_count'] or not cards or len({c['id'] for c in cards}) != len(cards):
            raise ValueError('incomplete V3 card projection')
        view['catalog_items'] = cards
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        purchase_v3_publication.clear_view(ready, 'catalog_projection_unavailable')


def apply_deterministic_purchase_refresh(ready):
    """Historical V2 helper, retained for archive compatibility regressions only.

    This path is intentionally price/Taste independent: it operates on an already
    accepted visual snapshot and is safe while semantic Taste work is still queued.
    """
    package_stats = package_options.apply_current_artifacts_to_visual(ready)
    items = ready.get('items') or []
    if any(game.get('analysis_state') for game in items):
        ranked, final_priority_order = progressive_personalization.apply_progressive_order(items)
    else:
        ranked, final_priority_order = priority_ranking.apply_final_priority_order(items)
    ready['items'] = ranked
    ready['item_count'] = len(ranked)
    if any(game.get('analysis_state') for game in ranked):
        # A commercial-only refresh has only the previously published 100
        # cards. Preserve last full-build Deep scope statistics until the next
        # normal full build rather than reporting off-screen games as excluded.
        if 'visible_paid_publication' not in ready:
            progressive_personalization.stamp_processing_status(ready)
    # Synthetic/helper-only callers without a bound production source use this
    # scorer without publishing a paid visual snapshot.
    if ready.get('source_mailing_updated_at_utc') or ready.get('visible_paid_publication'):
        cap_visible_paid_offers(ready, full_ranked_scope=False)

    contract = ready.setdefault('production_contract', {})
    contract.update({
        'ranking_helper_blob_sha': base_builder.git_sha('scripts/priority_ranking.py'),
        'ranking_policy_blob_sha': base_builder.git_sha('config/final_ranking_policy.json'),
        'fixed_package_helper_blob_sha': base_builder.git_sha('scripts/apply_fixed_package_purchase_options.py'),
        'fixed_package_options_blob_sha': package_options.git_blob_sha(package_options.PACKAGE_OPTIONS),
        'purchase_equivalence_blob_sha': package_options.git_blob_sha(package_options.PURCHASE_EQUIVALENCE),
        'duration_enrichment_helper_blob_sha': base_builder.git_sha('scripts/duration_enrichment.py'),
        'duration_enrichment_contract_blob_sha': base_builder.git_sha('config/duration_enrichment_contract.json'),
        'duration_cache_blob_sha': base_builder.git_sha('data/cache/duration_estimates.json'),
        'card_explanation_policy_blob_sha': base_builder.git_sha('scripts/card_explanation_policy.py'),
        'duration_source_precedence': [
            'validated_structured_igdb_normally',
            'legacy_text_explicit_duration_phrase',
            'unknown',
        ],
        'ranking_stage': 'single_canonical_sort_after_deterministic_purchase_option_refresh',
        'priority_factors': final_priority_order,
        'priority_ranking_contract': 'FINAL-PRIORITY-RANKING-V2',
        'card_explanation_rule': 'positive requires specific Taste evidence; visible negative requires grounded provenance; scoring/ranking semantics unchanged',
        'fixed_package_purchase_option_rule': (
            'fixed Sub only; >=2 visible base-game families by exact appid or explicit verified '
            'purchase equivalence; relevant package information may be displayed without strict '
            'savings; ranking boost remains fail-closed and requires the commercial package route '
            'to satisfy ranking policy; personalized bundles excluded'
        ),
        'fixed_package_qualifying_count': package_stats.get('qualifying_package_count'),
        'fixed_package_strict_savings_count': package_stats.get('strict_savings_package_count'),
        'fixed_package_verified_equivalence_count': package_stats.get('verified_equivalence_package_count'),
        'fixed_package_touched_game_count': package_stats.get('visible_game_count_with_better_package'),
    })
    return package_stats, final_priority_order


def refresh_v3_family_projection(ready):
    """Scoped refresh never invokes an old purchase scorer or invents V3 ranks."""
    package_stats = package_options.apply_current_artifacts_to_visual(ready)
    for game in ready.get('items') or []:
        progressive_personalization.remove_legacy_purchase_fields(game)
    ready['purchase_ranking_authority'] = purchase_v3_publication.RANKING_AUTHORITY
    contract = ready.setdefault('production_contract', {})
    contract.update({
        'ranking_helper_blob_sha': base_builder.git_sha('scripts/priority_ranking.py'),
        'ranking_policy_blob_sha': base_builder.git_sha('config/final_ranking_policy.json'),
        'fixed_package_helper_blob_sha': base_builder.git_sha('scripts/apply_fixed_package_purchase_options.py'),
        'fixed_package_options_blob_sha': package_options.git_blob_sha(package_options.PACKAGE_OPTIONS),
        'purchase_equivalence_blob_sha': package_options.git_blob_sha(package_options.PURCHASE_EQUIVALENCE),
        'duration_enrichment_helper_blob_sha': base_builder.git_sha('scripts/duration_enrichment.py'),
        'duration_enrichment_contract_blob_sha': base_builder.git_sha('config/duration_enrichment_contract.json'),
        'duration_cache_blob_sha': base_builder.git_sha('data/cache/duration_estimates.json'),
        'card_explanation_policy_blob_sha': base_builder.git_sha('scripts/card_explanation_policy.py'),
        'ranking_stage': 'v3_only_no_scoped_ranking_recalculation',
        'priority_factors': ['published_v3_rank'],
        'priority_ranking_contract': purchase_v3_publication.RANKING_AUTHORITY,
        'fixed_package_qualifying_count': package_stats.get('qualifying_package_count'),
        'fixed_package_strict_savings_count': package_stats.get('strict_savings_package_count'),
        'fixed_package_verified_equivalence_count': package_stats.get('verified_equivalence_package_count'),
        'fixed_package_touched_game_count': package_stats.get('visible_game_count_with_better_package'),
    })
    return package_stats, ['published_v3_rank']


def current_commercial_lineage():
    payload = base_builder.load_json(SEMANTIC_PAYLOAD)
    store = base_builder.load_json(COMMERCIAL_STORE)
    family = base_builder.load_json(COMMERCIAL_FAMILY)
    source, _ = commercial_refresh.validate_commercial_binding(payload, store, family)
    discovery_freshness = store.get('discovery_freshness') or {}
    lineage = {
        key: base_builder.git_sha(path)
        for key, path in COMMERCIAL_SOURCE_PATHS.items()
    }
    return source, store.get('observed_at_utc'), lineage, discovery_freshness


def stamp_paid_list_freshness(ready, *, scope, include_commercial_helper):
    source, observed_at, lineage, discovery_freshness = current_commercial_lineage()
    contract = ready.setdefault('production_contract', {})
    for key, contract_key in COMMERCIAL_CONTRACT_KEYS.items():
        contract[contract_key] = lineage[key]
    if include_commercial_helper:
        helper_blob = base_builder.git_sha('scripts/refresh_visual_commercial_fields.py')
        contract['commercial_refresh_helper_blob_sha'] = helper_blob
    else:
        helper_blob = None

    ready['commercial_source_mailing_updated_at_utc'] = source
    ready['commercial_store_observed_at_utc'] = observed_at
    ready['discovery_freshness'] = discovery_freshness
    paid = {
        'status': 'published',
        'scope': scope,
        'source_mailing_updated_at_utc': source,
        'store_observed_at_utc': observed_at,
        'discovery_freshness': discovery_freshness,
        **lineage,
    }
    if helper_blob:
        paid['helper_blob_sha'] = helper_blob
    ready['paid_list_freshness'] = paid
    return paid


def semantic_preservation_snapshot(items):
    return {
        str(game.get('id')): {
            key: game.get(key)
            for key in SEMANTIC_PRESERVED_FIELDS
        }
        for game in items or []
        if game.get('id') is not None
    }


# Presentation-only metadata: start of the current uninterrupted membership in
# the published canonical paid catalogue, never the last update of a card.
def catalog_membership_rows(snapshot):
    rows = snapshot.get('items') if isinstance(snapshot, dict) else None
    if not isinstance(rows, list):
        return None
    by_id = {}
    for row in rows:
        key = row.get('id') if isinstance(row, dict) else None
        if not isinstance(key, str) or not key or key in by_id:
            return None
        by_id[key] = row
    return by_id


def catalog_date_utc(value):
    if not isinstance(value, str) or 'T' not in value:
        return None
    try:
        date = datetime.fromisoformat(value.replace('Z', '+00:00'))
        return date.astimezone(timezone.utc).isoformat() if date.tzinfo else None
    except (ValueError, OverflowError):
        return None


def catalog_history_dates(previous_ids, wanted, *, root=ROOT, path=OUT):
    """Backfill legacy rows from committed first-parent catalogue transitions.

    Stop at a missing/invalid snapshot rather than infer a date. A shallow clone
    cannot establish that the oldest available snapshot was the first one.
    """
    remaining = set(wanted)
    found = {}
    if not remaining:
        return found

    def git(*args):
        return subprocess.check_output(
            ['git', *args], cwd=root, text=True, encoding='utf-8',
            stderr=subprocess.DEVNULL,
        ).strip()

    try:
        history = git('log', '--first-parent', '--format=%H%x09%cI', '--', str(path))
        shallow = git('rev-parse', '--is-shallow-repository') != 'false'
        newer_date = None
        for line in history.splitlines():
            commit, timestamp = line.split('\t', 1)
            date = catalog_date_utc(timestamp)
            rows = catalog_membership_rows(json.loads(git('show', f'{commit}:{path.as_posix()}')))
            if not date or rows is None:
                return found
            if newer_date is None:
                # The committed snapshot must actually be the prior membership.
                if set(rows) != set(previous_ids):
                    return found
            else:
                departed = remaining - rows.keys()
                found.update(dict.fromkeys(departed, newer_date))
                remaining.difference_update(departed)
                if not remaining:
                    return found
            newer_date = date
        if newer_date and not shallow:
            # Complete first-parent history: the first canonical snapshot is
            # itself an observed addition for IDs present from its creation.
            found.update(dict.fromkeys(remaining, newer_date))
    except (OSError, ValueError, subprocess.SubprocessError):
        # Missing historical evidence is an unknown date, not a build failure.
        pass
    return found


def stamp_catalog_added_dates(ready, previous, *, root=ROOT, path=OUT, added_at=None):
    current = catalog_membership_rows(ready)
    prior = catalog_membership_rows(previous)
    if current is None:
        return
    now = catalog_date_utc(added_at) if added_at is not None else datetime.now(timezone.utc).isoformat()
    known = {
        key: catalog_date_utc(prior[key].get('catalog_added_at_utc'))
        for key in current if prior is not None and key in prior
    }
    missing = {key for key, date in known.items() if not date}
    recovered = catalog_history_dates(prior.keys(), missing, root=root, path=path) if missing else {}
    for key, row in current.items():
        if prior is None:
            date = None
        elif key not in prior:
            date = now
        else:
            date = known[key] or recovered.get(key)
        row['catalog_added_at_utc'] = date
    # Make the migration and any remaining genuine history gaps observable in
    # the existing producer logs, not via a second writer or a guessed date.
    covered = sum(row['catalog_added_at_utc'] is not None for row in current.values())
    retained = sum(date is not None for date in known.values())
    added = sum(key not in prior for key in current) if prior is not None and now else 0
    print(
        f'CATALOG_ADDED_DATES known={covered}/{len(current)} retained={retained} '
        f'git_recovered={len(recovered)} new={added} unknown={len(current)-covered}'
    )


def refresh_existing_giveaways_only():
    """Update only the giveaway sibling on an already accepted visual payload.

    This bounded path exists so an auxiliary giveaway refresh never has to rewrite
    paid cards while an independent paid-card prerequisite is blocked. It preserves
    the canonical final visual producer and explicitly asserts that paid `items`
    remain byte-equivalent after JSON normalization.
    """
    if not OUT.exists():
        raise RuntimeError(f'missing canonical visual payload: {OUT}')

    before = OUT.read_text(encoding='utf-8')
    ready = json.loads(before)
    paid_before = json.dumps(ready.get('items') or [], ensure_ascii=False, separators=(',', ':'))

    giveaways = attach_precomputed_giveaway_analysis(ready)
    ready['giveaways'] = giveaways
    contract = ready.setdefault('production_contract', {})
    contract['final_visual_producer_blob_sha'] = base_builder.git_sha('scripts/build_final_visual_payload.py')
    contract['giveaway_visual_handoff_blob_sha'] = base_builder.git_sha('scripts/giveaway_visual_handoff.py')
    contract['source_giveaway_snapshot_blob_sha'] = base_builder.git_sha('data/production/giveaways/v1/current.json')
    contract['giveaway_visual_schema_version'] = 1

    paid_after = json.dumps(ready.get('items') or [], ensure_ascii=False, separators=(',', ':'))
    if paid_after != paid_before:
        raise RuntimeError('giveaway-only refresh mutated paid items')

    after = json.dumps(ready, ensure_ascii=False, separators=(',', ':'))
    changed = after != before
    if changed:
        OUT.write_text(after, encoding='utf-8')

    return changed, giveaways.get('state'), giveaways.get('accepted_offer_count_at_build')


def refresh_existing_commercial_only():
    """Refresh deterministic paid commercial state without rebuilding Taste semantics."""
    if not OUT.exists():
        raise RuntimeError(f'missing canonical visual payload: {OUT}')

    before = OUT.read_text(encoding='utf-8')
    ready = json.loads(before)
    semantic_before = semantic_preservation_snapshot(ready.get('items') or [])
    giveaway_before = json.dumps(
        ready.get('giveaways') or {}, ensure_ascii=False, sort_keys=True, separators=(',', ':')
    )
    giveaway_contract_keys = (
        'giveaway_visual_handoff_blob_sha',
        'source_giveaway_snapshot_blob_sha',
        'giveaway_visual_schema_version',
    )
    contract_before = ready.get('production_contract') or {}
    giveaway_contract_before = {key: contract_before.get(key) for key in giveaway_contract_keys}

    stats = commercial_refresh.refresh_visual_commercial_fields(ready)
    package_stats, _ = refresh_v3_family_projection(ready)
    stamp_paid_list_freshness(
        ready,
        scope='commercial_only',
        include_commercial_helper=True,
    )

    purchase_v3_publication.retain_or_clear_view(ready, datetime.now(timezone.utc), previous=json.loads(before))
    if ready.get('purchase_ranking_authority') == purchase_v3_publication.RANKING_AUTHORITY:
        cap_visible_paid_offers(ready, full_ranked_scope=False)
    stamp_catalog_added_dates(ready, json.loads(before))
    semantic_after = semantic_preservation_snapshot(ready.get('items') or [])
    for family_id, fields in semantic_after.items():
        if semantic_before.get(family_id) != fields:
            raise RuntimeError(f'commercial-only refresh mutated Taste/semantic fields for {family_id}')

    giveaway_after = json.dumps(
        ready.get('giveaways') or {}, ensure_ascii=False, sort_keys=True, separators=(',', ':')
    )
    if giveaway_after != giveaway_before:
        raise RuntimeError('commercial-only refresh mutated giveaway sibling')
    contract_after = ready.get('production_contract') or {}
    giveaway_contract_after = {key: contract_after.get(key) for key in giveaway_contract_keys}
    if giveaway_contract_after != giveaway_contract_before:
        raise RuntimeError('commercial-only refresh mutated giveaway provenance')

    after = json.dumps(ready, ensure_ascii=False, separators=(',', ':'))
    changed = after != before
    if changed:
        OUT.write_text(after, encoding='utf-8')

    return changed, stats, package_stats


def refresh_existing_media():
    if not OUT.exists():
        return False, 0, 0, {}

    before = OUT.read_text(encoding='utf-8')
    ready = json.loads(before)
    semantic_payload = json.loads(SEMANTIC_PAYLOAD.read_text(encoding='utf-8')) if SEMANTIC_PAYLOAD.exists() else {}
    apply_visual_semantic_status(ready, semantic_payload)
    items = ready.get('items') or []
    duration_entries = load_duration_entries()
    context_by_family, taste_entries, projections = current_explanation_context()
    translation_cache = base_builder.visual_builder.load_translation_cache(
        base_builder.visual_builder.TRANSLATION_CACHE
    )
    wanted_appids = set()
    for game in items:
        if game.get('analysis_state') not in {None, 'analyzed_fit'} or game.get('deep_lite_publication'):
            continue
        for appid in game.get('base_appids') or []:
            appid = str(appid)
            if appid.isdigit():
                wanted_appids.add(appid)

    media = base_builder.visual_builder.storebrowse_media(wanted_appids) if wanted_appids else {}
    content_metadata_by_appid = base_builder.visual_builder.load_content_metadata_by_appid()
    touched = 0
    duration_touched = 0
    explanation_touched = 0
    for game in items:
        screenshots = []
        header = None
        for appid in game.get('base_appids') or []:
            m = media.get(str(appid)) or {}
            header = header or normalize_media_url(m.get('header_image'))
            for url in m.get('screenshots') or []:
                url = normalize_media_url(url)
                if url not in screenshots:
                    screenshots.append(url)

        changed = False
        if screenshots and screenshots != (game.get('screenshots') or []):
            game['screenshots'] = screenshots
            changed = True
        if header and header != game.get('header_image'):
            game['header_image'] = header
            changed = True
        description = base_builder.visual_builder.resolve_description_for_appids(
            game.get('base_appids') or [],
            media,
            content_metadata_by_appid,
            translation_cache,
        )
        description_fields = {
            'summary': description.get('summary'),
            'description_status': description.get('description_status'),
            'description_source_locale': description.get('description_source_locale'),
            'description_source_quality': description.get('description_source_quality'),
            'description_source_appid': description.get('description_source_appid'),
            'description_source_path': description.get('description_source_path'),
            'description_source_text': description.get('description_source_text'),
        }
        for key, value in description_fields.items():
            if game.get(key) != value:
                game[key] = value
                changed = True

        if game.get('analysis_state') in {None, 'analyzed_fit'}:
            if apply_duration_resolution(game, {}, duration_entries, preserve_existing_fallback=True):
                duration_touched += 1
                changed = True

            taste_entry, projection = explanation_inputs_for_game(
                game,
                context_by_family,
                taste_entries,
                projections,
            )
            explanation_changed, _ = apply_card_explanation_policy(
                game,
                taste_entry,
                projection,
                update_scoring=True,
            )
            if explanation_changed:
                explanation_touched += 1
                changed = True

            if not game.get('deep_lite_publication') and play_priority_context.apply_to_game(game, taste_entry):
                changed = True
        else:
            progressive_personalization.strip_unresolved_personalization(game)

        if changed:
            touched += 1

    # Even when there is no new semantic Taste result, package/equivalence/price/duration
    # logic is deterministic and must be allowed to refresh the current visual snapshot.
    package_stats, _ = refresh_v3_family_projection(ready)
    items = ready.get('items') or []

    with_screenshots = sum(bool(game.get('screenshots')) for game in items)
    with_any_image = sum(bool(game.get('screenshots') or game.get('header_image')) for game in items)
    ready['media_coverage'] = {
        'visible_item_count': len(items),
        'with_screenshots': with_screenshots,
        'with_any_image': with_any_image,
        'without_any_image': len(items) - with_any_image,
        'coverage_percent': round((with_any_image / len(items)) * 100, 1) if items else 100.0,
    }
    ready['giveaways'] = attach_precomputed_giveaway_analysis(ready)
    contract = ready.setdefault('production_contract', {})
    contract['visual_builder_blob_sha'] = base_builder.git_sha('scripts/build_visual_feed_v2.py')
    contract['final_visual_producer_blob_sha'] = base_builder.git_sha('scripts/build_final_visual_payload.py')
    contract['card_explanation_policy_blob_sha'] = base_builder.git_sha('scripts/card_explanation_policy.py')
    contract['card_explanation_rule'] = 'positive requires specific Taste evidence; visible negative requires grounded provenance; scoring/ranking semantics unchanged'
    contract['play_priority_context_helper_blob_sha'] = base_builder.git_sha('scripts/play_priority_context.py')
    contract['play_priority_context_contract_blob_sha'] = base_builder.git_sha('config/play_priority_context_contract.json')
    contract['play_priority_context_rule'] = 'play role and relative start priority are producer-owned semantic context; they do not change eligibility, fit, sale urgency, total_score, priority_rank, or create a second sorter'
    contract['play_priority_context_distribution'] = play_priority_context.distributions(items)
    contract['duration_source_distribution'] = duration_source_distribution(items)
    contract['duration_structured_refresh_touched_count'] = duration_touched
    contract['card_explanation_refresh_touched_count'] = explanation_touched
    contract['giveaway_visual_handoff_blob_sha'] = base_builder.git_sha('scripts/giveaway_visual_handoff.py')
    contract['source_giveaway_snapshot_blob_sha'] = base_builder.git_sha('data/production/giveaways/v1/current.json')
    contract['giveaway_visual_schema_version'] = 1

    purchase_v3_publication.retain_or_clear_view(ready, datetime.now(timezone.utc), previous=json.loads(before))
    if ready.get('purchase_ranking_authority') == purchase_v3_publication.RANKING_AUTHORITY:
        cap_visible_paid_offers(ready, full_ranked_scope=False)
    stamp_catalog_added_dates(ready, json.loads(before))
    after = json.dumps(ready, ensure_ascii=False, separators=(',', ':'))
    if after == before:
        return False, touched, len(media), package_stats

    OUT.write_text(after, encoding='utf-8')
    return True, touched, len(media), package_stats


@read_only_git_snapshot
def main():
    if os.environ.get('GIVEAWAY_VISUAL_REFRESH_ONLY') == '1':
        changed, state, offer_count = refresh_existing_giveaways_only()
        print(
            f'VISUAL_GIVEAWAY_REFRESH=BUILT changed={str(changed).lower()} '
            f'state={state} offers={offer_count}'
        )
        return

    if os.environ.get('COMMERCIAL_VISUAL_REFRESH_ONLY') == '1':
        changed, stats, package_stats = refresh_existing_commercial_only()
        print(
            f'VISUAL_COMMERCIAL_REFRESH=BUILT changed={str(changed).lower()} '
            f'source={stats.get("commercial_source_mailing_updated_at_utc")} '
            f'items_before={stats.get("visible_item_count_before_refresh")} '
            f'items_after={stats.get("visible_item_count_after_refresh")} '
            f'removed_stale={stats.get("removed_stale_family_count")} '
            f'prices_changed={stats.get("price_changed_item_count")} '
            f'offers_changed={stats.get("offer_set_changed_item_count")} '
            f'package_touched={package_stats.get("visible_game_count_with_better_package")} '
            f'taste_recalculated={str(stats.get("taste_recalculated")).lower()} '
            f'semantic_fields_rewritten={str(stats.get("semantic_fields_rewritten")).lower()}'
        )
        return

    source_key, payload = base_builder.current_production_readiness()
    if source_key is None:
        if os.environ.get('FORCE_VISUAL_BUILD') == '1':
            changed, refreshed, media_keys, package_stats = refresh_existing_media()
            if changed:
                print(
                    f'VISUAL_FINAL_BUILD=BUILT mode=deterministic_refresh '
                    f'items_refreshed={refreshed} media_keys={media_keys} '
                    f'package_qualifying={package_stats.get("qualifying_package_count")} '
                    f'package_strict={package_stats.get("strict_savings_package_count")} '
                    f'package_equivalence={package_stats.get("verified_equivalence_package_count")} '
                    f'package_touched={package_stats.get("visible_game_count_with_better_package")} '
                    f'ai_queue={payload.get("ai_queue_count")}'
                )
                return
        print(
            f'VISUAL_FINAL_BUILD=WAIT source={payload.get("source_mailing_updated_at_utc")} '
            f'ai_queue={payload.get("ai_queue_count")}'
        )
        return

    context_by_family = {
        str(row.get('family_id')): row
        for row in progressive_personalization.load_jsonl(progressive_personalization.PROGRESSIVE_CONTEXT)
        if row.get('family_id')
    }

    previous_visual = base_builder.load_json(OUT) if OUT.exists() else None
    OUT.parent.mkdir(parents=True, exist_ok=True)
    base_builder.visual_builder.OUT = OUT
    from time import perf_counter
    started = perf_counter()
    state_index = base_builder.visual_builder.main()
    print(f"VISUAL_BASE_PROJECTION_SECONDS={perf_counter()-started:.3f}", flush=True)
    started = perf_counter()

    ready = base_builder.load_json(OUT)
    apply_visual_semantic_status(ready, payload)
    ready['items'] = base_builder.achievement_quality.enrich_visual_items(ready.get('items') or [])
    ready = base_builder.enrich_history_and_remove_expired(ready, context_by_family, payload)
    achievement_distribution = base_builder.achievement_quality_distribution(ready.get('items') or [])

    taste_entries = (progressive_personalization.lite_fit_entries_from_state_index(state_index)
                     if state_index is not None and deep_lite.contract()['active']
                     else progressive_personalization.effective_taste_entries())
    projections = (
        (refiner.load_json(refiner.TASTE_PROJECTION).get('entries') or {})
        if refiner.TASTE_PROJECTION.exists()
        else {}
    )
    duration_entries = load_duration_entries()
    has_personalized_items = any(
        game.get('analysis_state') in {None, 'analyzed_fit'} and not game.get('deep_lite_publication')
        for game in ready.get('items') or []
    )
    if has_personalized_items:
        profile, profile_error = refiner.fetch_bound_profile(payload)
        direct_index = refiner.direct_profile_index(profile)
    else:
        profile, profile_error, direct_index = None, None, {}

    fit_changes = 0
    removed = 0
    windows_labels_neutralized = 0
    refined = []

    for game in ready.get('items') or []:
        family_id = str(game.get('id') or '')
        context = context_by_family.get(family_id) or {}

        if game.get('analysis_state') not in {None, 'analyzed_fit'}:
            progressive_personalization.strip_unresolved_personalization(game)
            refined.append(game)
            continue
        taste_key = context.get('taste_subject_key')
        taste_entry = (progressive_personalization.publication_taste_entry(game)
                   if game.get('deep_lite_publication') else (taste_entries.get(taste_key) if taste_key else {}))
        projection = projections.get(taste_key) if taste_key else {}
        taste_entry = taste_entry if isinstance(taste_entry, dict) else {}
        projection = projection if isinstance(projection, dict) else {}

        practical = game.setdefault('practical', {})
        old_windows = practical.get('windows_status')
        refiner.normalize_windows(practical)
        if old_windows in {'legacy', 'older_but_plausible'}:
            windows_labels_neutralized += 1

        _, risks = apply_card_explanation_policy(
            game,
            taste_entry,
            projection,
            update_scoring=True,
        )

        if game.get('deep_lite_publication'):
            # Preserve the accepted ordinal and fit; new-profile evidence must not
            # silently turn an old verdict into a new assessment.
            game.pop('direct_user_evidence', None)
            eligibility_bridge = None
        else:
            evidence = refiner.direct_evidence(game, direct_index)
            game['direct_user_evidence'] = evidence or {'level': 'none'}
            eligibility_bridge = refiner.validated_commercial_bridge(context, taste_entry)
            old_fit = game.get('fit')
            refiner.apply_fit_adjustment(game, evidence, risks, taste_entry, projection, eligibility_bridge)
            if game.get('fit') != old_fit:
                fit_changes += 1

        apply_duration_resolution(game, projection, duration_entries)
        if not game.get('deep_lite_publication'):
            play_priority_context.apply_to_game(game, taste_entry)

        if not refiner.apply_commercial_branch(game, context, eligibility_bridge):
            removed += 1
            continue
        refined.append(game)

    # Purchase-option enrichment belongs before the one canonical final ranking pass.
    # This lets the ranking compare the economics of buying the game alone with the
    # economics of a fixed multi-game package without inventing a second sort layer.
    ready['items'] = refined
    package_stats = package_options.apply_current_artifacts_to_visual(ready)
    refined = ready.get('items') or []

    # taste_rank remains diagnostic only and exists only for trustworthy Tier 1.
    taste_items = [
        game for game in refined
        if game.get('analysis_state') in {None, 'analyzed_fit'}
    ]
    taste_sorted = sorted(taste_items, key=refiner.taste_sort_key)
    for index, game in enumerate(taste_sorted, 1):
        game['taste_rank'] = index

    # V3 receives the entire independent accepted personal projection.
    # No old price score or priority rank is calculated by the live producer.
    rank_clock = datetime.now(timezone.utc)
    refined = progressive_personalization.prepare_personal_projection(refined, rank_clock)
    ready['items'] = refined
    print(f"VISUAL_REFINEMENT_SECONDS={perf_counter()-started:.3f}", flush=True)
    started = perf_counter()
    private_projection = bundle_only_personal_projection(refined, payload, rank_clock)
    print(f"VISUAL_PRIVATE_PROJECTION_SECONDS={perf_counter()-started:.3f}", flush=True)
    started = perf_counter()
    rank_inputs = list(refined) + private_projection
    purchase_v3_publication.attach_view(ready, rank_inputs, payload, rank_clock)
    ready['purchase_ranking_authority'] = purchase_v3_publication.RANKING_AUTHORITY
    final_priority_order = ['published_v3_rank']

    # Capture complete canonical analyzed scope before any paid top-100 cut.
    ready['giveaway_analysis_source'] = giveaway_analysis_reuse.capture_canonical_sources(
        refined, giveaway_semantic_source_binding(),
    )
    ready['items'] = refined
    ready['item_count'] = len(refined)
    processing_status = progressive_personalization.stamp_processing_status(ready, state_index=state_index)
    processing_status['deep_lite_active'] = deep_lite.contract()['active']
    annotate_v3_provisional(ready, rank_inputs)
    project_v3_catalog(ready, rank_inputs, previous_visual, datetime.now(timezone.utc))
    purchase_v3_publication.project_selected_offer_savings(ready)
    # Seal only an actual fresh full-scope result. Historical carry is exact
    # and does not pass through projection or current commercial calculation.
    if isinstance(ready.get('purchase_v3_view'), dict):
        ready['purchase_v3_view'].update(canonical_v2_retained=False,
                                         ranking_authority=purchase_v3_publication.RANKING_AUTHORITY)
    purchase_v3_publication.seal_publication_view(ready, datetime.now(timezone.utc))
    if (ready.get('purchase_v3_status') or {}).get('reason') == 'missing_or_stale_collection':
        purchase_v3_publication.carry_or_recover_view(ready, previous_visual, datetime.now(timezone.utc))
    cap_visible_paid_offers(ready, full_ranked_scope=True)
    refined = ready.get('items') or []
    with_screenshots = sum(bool(game.get('screenshots')) for game in refined)
    with_any_image = sum(bool(game.get('screenshots') or game.get('header_image')) for game in refined)
    ready['media_coverage'] = {
        'visible_item_count': len(refined),
        'with_screenshots': with_screenshots,
        'with_any_image': with_any_image,
        'without_any_image': len(refined) - with_any_image,
        'coverage_percent': round((with_any_image / len(refined)) * 100, 1) if refined else 100.0,
    }
    ready['giveaways'] = attach_precomputed_giveaway_analysis(ready)
    duration_distribution = duration_source_distribution(refined)
    contract = ready.setdefault('production_contract', {})
    contract.clear()
    contract.update({
        **material_guard.deep_lite_working_bindings(ROOT),
        'schema_version': 8,
        'mode': 'daily_precomputed_read_only_for_ui',
        'heavy_calculation_allowed_in_ui': False,
        'external_lookup_allowed_in_ui': False,
        'visual_builder_blob_sha': base_builder.git_sha('scripts/build_visual_feed_v2.py'),
        'final_visual_producer_blob_sha': base_builder.git_sha('scripts/build_final_visual_payload.py'),
        'card_explanation_policy_blob_sha': base_builder.git_sha('scripts/card_explanation_policy.py'),
        'play_priority_context_helper_blob_sha': base_builder.git_sha('scripts/play_priority_context.py'),
        'play_priority_context_contract_blob_sha': base_builder.git_sha('config/play_priority_context_contract.json'),
        'achievement_quality_builder_blob_sha': base_builder.git_sha('scripts/achievement_quality.py'),
        'ranking_helper_blob_sha': base_builder.git_sha('scripts/priority_ranking.py'),
        'ranking_policy_blob_sha': base_builder.git_sha('config/final_ranking_policy.json'),
        'refinement_helper_blob_sha': base_builder.git_sha('scripts/refine_visual_ranking.py'),
        'duration_enrichment_helper_blob_sha': base_builder.git_sha('scripts/duration_enrichment.py'),
        'duration_enrichment_contract_blob_sha': base_builder.git_sha('config/duration_enrichment_contract.json'),
        'duration_cache_blob_sha': base_builder.git_sha('data/cache/duration_estimates.json'),
        'fixed_package_helper_blob_sha': base_builder.git_sha('scripts/apply_fixed_package_purchase_options.py'),
        'fixed_package_options_blob_sha': package_options.git_blob_sha(package_options.PACKAGE_OPTIONS),
        'purchase_equivalence_blob_sha': package_options.git_blob_sha(package_options.PURCHASE_EQUIVALENCE),
        'source_chatgpt_payload_blob_sha': base_builder.git_sha('data/production/pre_ai/chatgpt_payload.json'),
        'source_purchase_context_blob_sha': base_builder.git_sha('data/production/pre_ai/chatgpt_purchase_context.jsonl'),
        'source_progressive_candidate_context_blob_sha': base_builder.git_sha('data/production/pre_ai/progressive_candidate_context.jsonl'),
        'source_taste_steam_review_dossier_work_blob_sha': base_builder.git_sha('data/production/pre_ai/taste_steam_review_dossier_work.json'),
        'source_russian_description_status_blob_sha': base_builder.git_sha('data/production/pre_ai/chatgpt_ru_description_status.json'),
        'russian_description_translation_contract_blob_sha': base_builder.git_sha('config/russian_description_translation_contract.json'),
        'progressive_personalization_contract_blob_sha': base_builder.git_sha('config/progressive_personalization_contract.json'),
        'site_publication_resilience_contract_blob_sha': base_builder.git_sha('config/site_publication_resilience_contract.json'),
        'progressive_pass1_contract_blob_sha': base_builder.git_sha('config/progressive_pass1_contract.json'),
        'progressive_pass1_state_blob_sha': base_builder.git_sha('data/cache/progressive_pass1_state.json'),
        'progressive_pass2_contract_blob_sha': base_builder.git_sha('config/progressive_pass2_contract.json'),
        'progressive_pass2_state_blob_sha': base_builder.git_sha('data/cache/progressive_pass2_state.json'),
        'source_taste_queue_blob_sha': base_builder.git_sha('data/production/pre_ai/chatgpt_taste_queue.jsonl'),
        'source_history_snapshot_blob_sha': base_builder.git_sha('data/production/pre_ai/history_snapshot.json'),
        'giveaway_visual_handoff_blob_sha': base_builder.git_sha('scripts/giveaway_visual_handoff.py'),
        'source_giveaway_snapshot_blob_sha': base_builder.git_sha('data/production/giveaways/v1/current.json'),
        'giveaway_visual_schema_version': 1,
        'source_family_count': payload.get('source_family_count'),
        'ready_family_count_before_expiry_filter': payload.get('ready_without_ai_count'),
        'visible_family_count': len(refined),
        'expired_family_count_removed_at_build': ready.get('expired_family_count_removed_at_build'),
        'ai_queue_count': payload.get('ai_queue_count'),
        'complete_family_partition': payload.get('complete_family_partition'),
        'canonical_profile_blob_sha': (payload.get('profile_binding') or {}).get('canonical_profile_blob_sha'),
        'taste_model_version': (payload.get('profile_binding') or {}).get('taste_model_version'),
        'ranking_stage': 'v3_only_full_scope_accepted_personal_projection',
        'progressive_processing_status': processing_status,
        'priority_factors': final_priority_order,
        'priority_ranking_contract': purchase_v3_publication.RANKING_AUTHORITY,
        'card_explanation_rule': 'positive requires specific Taste evidence; visible negative requires grounded provenance; scoring/ranking semantics unchanged',
        'play_priority_context_rule': 'play role and relative start priority are producer-owned semantic context; they do not change eligibility, fit, sale urgency, total_score, priority_rank, or create a second sorter',
        'play_priority_context_distribution': play_priority_context.distributions(refined),
        'fixed_package_purchase_option_rule': (
            'fixed Sub only; >=2 visible base-game families by exact appid or explicit verified '
            'purchase equivalence; relevant package information may be displayed without strict '
            'savings; ranking boost remains fail-closed and requires the commercial package route '
            'to satisfy ranking policy; personalized bundles excluded'
        ),
        'fixed_package_qualifying_count': package_stats.get('qualifying_package_count'),
        'fixed_package_strict_savings_count': package_stats.get('strict_savings_package_count'),
        'fixed_package_verified_equivalence_count': package_stats.get('verified_equivalence_package_count'),
        'fixed_package_touched_game_count': package_stats.get('visible_game_count_with_better_package'),
        'direct_user_evidence_rule': 'adjusts fit/bucket upstream; not a second final sort factor',
        'windows_rule': 'legacy Steam XP/7/8 requirement label alone is neutral; only confirmed modern-Windows friction may penalize',
        'ui_manual_end_rule': 'local explicit end-of-queue override is applied by UI after production priority_rank',
        'backtracking_rule': 'location reuse itself is neutral; penalize unchanged repetition without new gameplay value',
        'duration_rule': 'structured IGDB normally -> legacy explicit-text fallback -> unknown; ranking weights unchanged',
        'duration_source_precedence': [
            'validated_structured_igdb_normally',
            'legacy_text_explicit_duration_phrase',
            'unknown',
        ],
        'duration_source_distribution': duration_distribution,
        'achievement_profile_scale': {
            '5': 'new_play_styles_or_challenges',
            '4': 'deeper_mechanic_use',
            '3': 'meaningful_optional_goals_or_secrets',
            '2': 'mostly_grind_or_collectathon',
            '1': 'mostly_automatic_story_progression',
        },
        'achievement_quality_distribution': achievement_distribution,
        'refinement_stats': {
            'fit_changes': fit_changes,
            'removed_after_fit_change_and_commercial_recheck': removed,
            'legacy_windows_labels_neutralized': windows_labels_neutralized,
            'direct_profile_loaded': profile is not None,
            'direct_profile_error': profile_error,
        },
    })
    stamp_paid_list_freshness(
        ready,
        scope='full_visual',
        include_commercial_helper=False,
    )

    stamp_catalog_added_dates(ready, previous_visual)
    OUT.write_text(json.dumps(ready, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print(
        f'VISUAL_FINAL_BUILD=BUILT source={source_key} items={len(refined)} '
        f'expired_removed={ready.get("expired_family_count_removed_at_build")} '
        f'fit_changes={fit_changes} removed={removed} '
        f'windows_labels_neutralized={windows_labels_neutralized} '
        f'duration_igdb={duration_distribution.get("structured_igdb")} '
        f'duration_text={duration_distribution.get("legacy_text")} '
        f'duration_unknown={duration_distribution.get("unknown")} '
        f'package_qualifying={package_stats.get("qualifying_package_count")} '
        f'package_strict={package_stats.get("strict_savings_package_count")} '
        f'package_equivalence={package_stats.get("verified_equivalence_package_count")} '
        f'package_touched={package_stats.get("visible_game_count_with_better_package")} '
        f'giveaways={ready.get("giveaways", {}).get("state")} '
        f'force={os.environ.get("FORCE_VISUAL_BUILD") == "1"}'
    )
    print(f"VISUAL_V3_FINAL_PROJECTION_SECONDS={perf_counter()-started:.3f}", flush=True)
    return state_index, private_projection


if __name__ == '__main__':
    main()

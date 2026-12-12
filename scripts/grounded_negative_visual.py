"""Finalize paid-card negative explanations from structured Taste findings.

This module is intentionally run after the legacy visual builder and before final
validation/commit. It makes the structured finding contract authoritative for
both visible grounded negatives and the existing risk/fit ranking semantics, so
free-text keyword recognition is no longer a critical filter.
"""

import json
from pathlib import Path

import apply_fixed_package_purchase_options as package_options
import priority_ranking
import progressive_personalization
import refine_visual_ranking as refiner
from taste_negative_contract import negative_readiness, structured_grounded_risks

VISUAL = Path('data/production/visual/current.json')
PURCHASE_CONTEXT = Path('data/production/pre_ai/progressive_candidate_context.jsonl')
TASTE_PROJECTION = Path('data/production/pre_ai/taste_projection.json')


def load_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def load_jsonl(path):
    return [
        json.loads(line)
        for line in Path(path).read_text(encoding='utf-8').splitlines()
        if line.strip()
    ]


def record_local_defect(ready, *, category, family_id, field, reason_code, label=None):
    defect = {
        'category': category,
        'object_type': 'paid_game',
        'object_id': str(family_id),
        'field': field,
        'reason_codes': [reason_code],
    }
    if label:
        defect['label'] = str(label)
    ready.setdefault('_publication_local_defects', []).append(defect)


def merge_risk(risks, row):
    code = str(row.get('code') or '')
    text = str(row.get('text') or '').strip()
    if not code or not text:
        return
    current = risks.get(code)
    score = int(row.get('score') or 0)
    if current is None or score > int(current.get('score') or 0):
        risks[code] = dict(row)


def taste_grounded_risks(taste_entry):
    """Preserve exact Deep provenance while keeping Fast/cache V4/V5 behavior unchanged."""
    if (
        isinstance(taste_entry, dict)
        and taste_entry.get('semantic_source') == 'progressive_pass2'
        and 'deep_negative_assessment_status' in taste_entry
    ):
        return refiner.personal_taste_risks(taste_entry)
    return structured_grounded_risks(taste_entry)


def all_risk_candidates(taste_entry, projection, practical):
    risks = {}
    for row in taste_grounded_risks(taste_entry).values():
        merge_risk(risks, row)
    for row in refiner.structural_risks(projection, practical).values():
        merge_risk(risks, row)
    return risks


def visible_grounded_payload(risks):
    taste_rows = [
        row for row in risks.values()
        if isinstance(row, dict) and row.get('source') == 'taste_negative_evidence'
    ]
    practical_rows = [
        row for row in risks.values()
        if isinstance(row, dict) and row.get('source') == 'confirmed_practical'
    ]
    taste_rows.sort(key=lambda row: (-int(row.get('score') or 0), str(row.get('code') or '')))
    practical_rows.sort(key=lambda row: (-int(row.get('score') or 0), str(row.get('code') or '')))

    if not taste_rows:
        raise ValueError('normal paid card has no visible grounded Taste negative candidate')

    # The mandatory Taste witness always occupies one visible slot. A stronger
    # confirmed practical downside may occupy the second slot.
    visible = [taste_rows[0]]
    remaining = taste_rows[1:] + practical_rows
    remaining.sort(key=lambda row: (-int(row.get('score') or 0), str(row.get('code') or '')))
    for row in remaining:
        if row.get('code') == visible[0].get('code') and row.get('source') == visible[0].get('source'):
            continue
        visible.append(row)
        break

    heuristic_candidates = sum(
        1
        for row in risks.values()
        if isinstance(row, dict) and row.get('source') not in {'taste_negative_evidence', 'confirmed_practical'}
    )
    provenance = []
    for row in visible:
        item = {
            'code': str(row.get('code')),
            'source': str(row.get('source')),
        }
        if row.get('source') == 'taste_negative_evidence':
            item.update({
                'category': str(row.get('category') or ''),
                'evidence': str(row.get('evidence') or ''),
            })
            for field in ('evidence_refs', 'semantic_binding', 'disposition'):
                value = row.get(field)
                if value is not None and value != '':
                    item[field] = value
        provenance.append(item)

    return {
        'risks': [str(row.get('text')).strip() for row in visible],
        'risk_codes': [str(row.get('code')) for row in visible],
        'risk_status': {
            'has_described_risk': True,
            'described_risk_count': len(visible),
            'grounding': 'grounded',
            'grounded_taste_negative_witness': True,
            'heuristic_candidate_count': heuristic_candidates,
        },
        'risk_provenance': provenance,
    }


def canonical_fit_from_structured_risks(game, risks):
    source_fit = game.get('source_fit') or game.get('fit') or 'moderate'
    evidence = game.get('direct_user_evidence') or None
    if isinstance(evidence, dict) and evidence.get('level') == 'none':
        evidence = None
    fit, reason = refiner.direct_fit_cap(source_fit, evidence)
    if not evidence and fit == 'strong' and refiner.serious_taste_risk(risks):
        fit = 'moderate'
        reason = 'serious_confirmed_personal_risk_caps_strong'
    game['source_fit'] = source_fit
    game['fit'] = fit
    game['fit_adjustment_reason'] = reason


def has_current_personalized_binding(game, projection, taste_entry=None):
    if game.get('analysis_semantic_source') == 'deep_lite':
        # The supplied entry is from effective_taste_entries(), which resolves
        # exact current accepted Lite results, never a stale V2 cache hit.
        entry = taste_entry or {}
        lite = game.get('deep_lite') or {}
        return (
            entry.get('semantic_source') == 'deep_lite'
            and entry.get('verdict') == 'INCLUDE'
            and bool(entry.get('deep_lite_item_id'))
            and lite.get('item_id') == entry['deep_lite_item_id']
            and bool(entry.get('dossier_content_sha256'))
            and lite.get('dossier_content_sha256') == entry['dossier_content_sha256']
            and bool(entry.get('semantic_generation_id'))
            and game.get('analysis_semantic_generation_id') == entry['semantic_generation_id']
            and type(entry.get('deep_lite_fit_points')) in {int, float}
            and 0 <= entry['deep_lite_fit_points'] <= 56
            and lite.get('fit_points') == game.get('deep_lite_fit_points') == entry['deep_lite_fit_points']
            and lite.get('fit_status') == 'fit'
            and lite.get('positives') == entry.get('deep_lite_positives')
            and lite.get('negatives') == entry.get('deep_lite_negatives')
            and lite.get('nuances') == entry.get('deep_lite_nuances')
            and lite.get('placement_reason') == entry.get('deep_lite_placement_reason')
            and game.get('analysis_state') == 'analyzed_fit'
            and game.get('analysis_resolution_pass') == 'pass2'
            and game.get('pass2_attempted') is True
            and game.get('deep_stage_state') == 'completed'
            and game.get('deep_stage_outcome') == 'fit'
            and game.get('effective_analysis_source') == 'deep'
        )
    if projection.get('status') == 'cache_hit':
        return True
    source = game.get('analysis_semantic_source')
    if source == 'progressive_pass1':
        return True
    if source != 'progressive_pass2':
        return False
    return (
        game.get('analysis_resolution_pass') == 'pass2'
        and game.get('pass2_attempted') is True
        and game.get('deep_stage_state') == 'completed'
        and game.get('deep_stage_outcome') in {'fit', 'not_fit'}
        and game.get('effective_analysis_source') == 'deep'
        and game.get('analysis_state') in {'analyzed_fit', 'analyzed_not_fit'}
    )


PRIVATE_BINDING_FIELDS = (
    'id', 'family_type', 'base_appids', 'title', 'bundle_only_analysis',
    'bundle_member_offer_ids', 'analysis_state', 'analysis_tier',
    'effective_analysis_source', 'analysis_semantic_source',
    'analysis_semantic_generation_id', 'analysis_resolution_pass',
    'deep_stage_state', 'deep_stage_outcome', 'pass2_attempted',
    'deep_lite', 'deep_lite_fit_points', 'personal_score', 'fit',
)


def private_bundle_binding_matches(game, expected, sealed):
    """Private App evidence can anchor only its exact sealed multi-game offer."""
    if not expected or not sealed or expected.get('bundle_only_analysis') is not True:
        return False
    if any(game.get(k) != expected.get(k) or sealed.get(k) != expected.get(k)
           for k in PRIVATE_BINDING_FIELDS):
        return False
    offer = game.get('purchase_v3') or {}
    if offer != sealed.get('purchase_v3') or offer.get('anchor_family_id') != game['id']:
        return False
    inventory = [r for r in offer.get('content_inventory') or [] if r.get('app_type') == 'game']
    return (
        offer.get('offer_id') in expected['bundle_member_offer_ids']
        and len({str(r.get('appid')) for r in inventory}) >= 2
        and game.get('base_appids') == [game['id'].removeprefix('game:')]
        and any(str(r.get('appid')) == game['base_appids'][0]
                and r.get('accepted_personal_score') == expected['personal_score']
                for r in inventory)
    )


def apply_to_document(ready, *, contexts, taste_entries, projections, state_index=None,
                      private_projection=None):
    unresolved = []
    corrected = []
    negative_pending_count = 0
    mapped_count = 0
    neutral_other_count = 0
    fit_change_count = 0
    removed_after_structured_fit = 0

    # Resolve from canonical state, independently of the serialized card.
    # No current-generation semantic entry is fabricated for historical cards.
    history_states = state_index if state_index is not None else (
        progressive_personalization.build_state_index()
        if any(row.get('analysis_semantic_source') == 'deep_lite_last_accepted'
               for row in ready.get('items') or []) else None
    )
    import purchase_v3_publication as pub
    v3_authority = ready.get('purchase_ranking_authority') == pub.RANKING_AUTHORITY
    v3_current = (v3_authority
                  and (ready.get('purchase_v3_status') or {}).get('status') == 'available')
    private_by_id = {row['id']: row for row in private_projection or []}
    sealed_by_id = ({row['id']: row for row in pub.verified_diagnostic_cards(ready)}
                    if v3_current and any(g.get('bundle_only_analysis') for g in ready.get('items') or [])
                    else {})
    for game in ready.get('items') or []:
        if game.get('bundle_only_analysis') is True:
            family_id = str(game.get('id') or '')
            if private_bundle_binding_matches(game, private_by_id.get(family_id), sealed_by_id.get(family_id)):
                for field in ('risks', 'risk_codes', 'risk_status', 'risk_provenance'):
                    game.pop(field, None)
                corrected.append(game)
            else:
                unresolved.append({'family_id': family_id, 'reason': 'private_bundle_binding_invalid'})
                record_local_defect(ready, category='card_binding', family_id=family_id,
                                    field='card', reason_code='private_bundle_binding_invalid',
                                    label=game.get('title'))
                pub.clear_view(ready, 'private_bundle_binding_invalid')
            continue
        if game.get('analysis_state') in {'analysis_incomplete', 'not_analyzed'}:
            progressive_personalization.strip_unresolved_personalization(game)
            corrected.append(game)
            continue
        family_id = str(game.get('id') or '')
        context = contexts.get(family_id) or {}
        taste_key = context.get('taste_subject_key')
        taste_entry = taste_entries.get(taste_key) if taste_key else None
        projection = projections.get(taste_key) if taste_key else None
        taste_entry = taste_entry if isinstance(taste_entry, dict) else {}
        projection = projection if isinstance(projection, dict) else {}

        readiness = negative_readiness(taste_entry)
        provisional = game.get('analysis_semantic_source') == 'deep_lite_last_accepted'
        if provisional:
            strict = (history_states or {}).get(family_id)
            current_bound = progressive_personalization.publication_card_matches(game, strict)
            taste_entry = (progressive_personalization.publication_state(strict)['taste_entry']
                           if current_bound else {})
        else:
            current_bound = has_current_personalized_binding(game, projection, taste_entry)
        verdict = taste_entry.get('verdict')
        if not current_bound or verdict != 'INCLUDE':
            unresolved.append({
                'family_id': family_id,
                'taste_subject_key': taste_key,
                'projection_status': projection.get('status'),
                'verdict': verdict,
                **readiness,
            })
            record_local_defect(
                ready,
                category='card_binding',
                family_id=family_id,
                field='card',
                reason_code=(
                    'personalized_binding_not_current'
                    if not current_bound else 'personalized_verdict_not_include'
                ),
                label=game.get('title'),
            )
            if provisional:
                # The optional view was built before this final authority check;
                # a rejected historical card must not survive as a V3 anchor.
                import purchase_v3_publication
                purchase_v3_publication.clear_view(ready, 'historical_publication_binding_invalid')
            # Exact object identity is known but its personalized presentation
            # authority is not. Hide only this card instead of freezing unrelated
            # current cards/status.
            continue
        if game.get('analysis_semantic_source') in {'deep_lite', 'deep_lite_last_accepted'}:
            # Lite negatives are exact qualitative cautions, not V2 structured
            # score findings. Keep the accepted score and producer cautions;
            # never reclassify them through the frozen V2 negative mapper.
            for field in ('risks', 'risk_codes', 'risk_status', 'risk_provenance'):
                game.pop(field, None)
            corrected.append(game)
            continue
        if not readiness['negative_analysis_ready']:
            # Progressive Phase A allows a trustworthy fit card before richer
            # grounded-negative enrichment completes. Do not invent "no risk".
            for field in ('risks','risk_codes','risk_status','risk_provenance','risk_penalty','risk_level'):
                game.pop(field, None)
            negative_pending_count += 1
            corrected.append(game)
            continue

        risks = all_risk_candidates(taste_entry, projection, game.get('practical') or {})
        try:
            visible = visible_grounded_payload(risks)
        except ValueError:
            for field in ('risks', 'risk_codes', 'risk_status', 'risk_provenance'):
                game.pop(field, None)
            record_local_defect(
                ready,
                category='grounded_negative',
                family_id=family_id,
                field='risks',
                reason_code='missing_grounded_taste_negative_candidate',
                label=game.get('title'),
            )
            corrected.append(game)
            continue
        structured = taste_grounded_risks(taste_entry)
        mapped_count += len(structured)
        neutral_other_count += int('other_grounded_taste_risk' in structured)

        old_fit = game.get('fit')
        canonical_fit_from_structured_risks(game, risks)
        if game.get('fit') != old_fit:
            fit_change_count += 1

        game['risks'] = visible['risks']
        game['risk_codes'] = visible['risk_codes']
        game['risk_status'] = visible['risk_status']
        game['risk_provenance'] = visible['risk_provenance']
        _, _, risk_penalty, risk_level = refiner.risk_summary(risks)
        game['risk_penalty'] = risk_penalty
        game['risk_level'] = risk_level

        if not refiner.apply_commercial_branch(game, context):
            removed_after_structured_fit += 1
            continue
        corrected.append(game)

    if unresolved:
        print('GROUNDED_NEGATIVE_BINDING_DEFECTS=' + json.dumps(unresolved, ensure_ascii=False, sort_keys=True))
    ready['items'] = corrected
    ready['item_count'] = len(corrected)
    if v3_authority:
        # Full producer already stamped complete ordinary semantic scope
        # before capping, and counted the sealed paid offers after capping.
        # The post-cap list can include private bundle anchors outside that
        # ordinary scope. Never reclassify off-screen families as excluded,
        # or count a private bundle member as an ordinary standalone game.
        ranked, final_priority_order = corrected, ['published_v3_rank']
        status = ready['processing_status']
        progressive_personalization.validate_processing_status(status)
        if (ready.get('purchase_v3_status') or {}).get('status') == 'available':
            cards = pub.verified_diagnostic_cards(ready)
            if (not cards or [r['id'] for r in ranked] != [r['id'] for r in cards]
                    or [r['priority_rank'] for r in ranked] != [r['priority_rank'] for r in cards]):
                pub.clear_view(ready, 'v3_finalized_family_binding_mismatch')
            else:
                cap = ready.get('visible_paid_publication') or {}
                if (status.get('visible_paid_offer_count') != len(cards)
                        or cap.get('visible_count') != len(cards)
                        or cap.get('internal_family_projection_count') != len(ranked)):
                    raise ValueError('V3 paid offer count mismatch after presentation finalization')
        if (ready.get('purchase_v3_status') or {}).get('status') != 'available':
            # No current view: never leave a standalone family list behind.
            # Preserve the previously measured full scope while setting only
            # the visible paid-offer counters to zero.
            from build_final_visual_payload import cap_v3_family_projection
            cap_v3_family_projection(ready, full_ranked_scope=False)
            ranked = ready['items']
    else:
        package_options.apply_current_artifacts_to_visual(ready)
        ranked, final_priority_order = progressive_personalization.apply_progressive_order(ready.get('items') or [])
        ready['items'] = ranked
        ready['item_count'] = len(ranked)
        if history_states is not None:
            progressive_personalization.stamp_processing_status(ready, state_index=history_states)
        else:
            progressive_personalization.stamp_processing_status(ready)

    contract = ready.setdefault('production_contract', {})
    contract['grounded_negative_contract'] = 'TASTE-SEMANTIC-RESULT-V4'
    contract['grounded_negative_mapper'] = 'structured_code_category_no_keyword_admission'
    contract['normal_paid_card_requires_grounded_taste_negative_witness'] = False
    contract['progressive_fit_may_publish_before_optional_negative_enrichment'] = True
    contract['grounded_negative_pending_count'] = negative_pending_count
    contract['legacy_free_text_keyword_mapper_is_readiness_critical'] = False
    contract['other_grounded_taste_risk_ranking_score'] = 0
    contract['grounded_negative_mapped_finding_count'] = mapped_count
    contract['grounded_negative_neutral_other_count'] = neutral_other_count
    contract['grounded_negative_fit_change_count'] = fit_change_count
    contract['grounded_negative_removed_after_structured_fit_count'] = removed_after_structured_fit
    contract['priority_factors'] = final_priority_order
    return {
        'visible_item_count': len(ranked),
        'mapped_finding_count': mapped_count,
        'neutral_other_count': neutral_other_count,
        'fit_change_count': fit_change_count,
        'removed_after_structured_fit_count': removed_after_structured_fit,
        'negative_pending_count': negative_pending_count,
        'isolated_binding_count': len(unresolved),
    }


def apply_to_current_visual(*, state_index=None, private_projection=None):
    if not VISUAL.exists():
        raise RuntimeError(f'missing visual payload: {VISUAL}')
    ready = load_json(VISUAL)
    contexts = {
        str(row.get('family_id')): row
        for row in load_jsonl(PURCHASE_CONTEXT)
        if row.get('family_id')
    }
    # Reuse the full producer's verified in-memory index; standalone still validates.
    if not progressive_personalization.deep_lite.contract()['active']:
        state_index = None
    elif state_index is None:
        state_index = progressive_personalization.build_state_index()
    taste_entries = (progressive_personalization.lite_fit_entries_from_state_index(state_index)
                     if state_index is not None
                     else progressive_personalization.effective_taste_entries())
    projections = (load_json(TASTE_PROJECTION).get('entries') or {}) if TASTE_PROJECTION.exists() else {}

    if private_projection is None and any(g.get('bundle_only_analysis') for g in ready.get('items') or []):
        # Standalone finalization must reconstruct the same canonical private
        # evidence, not trust the serialized card's own claim.
        from datetime import datetime, timezone
        from build_final_visual_payload import bundle_only_personal_projection, SEMANTIC_PAYLOAD
        private_projection = bundle_only_personal_projection(
            [g for g in ready['items'] if not g.get('bundle_only_analysis')],
            load_json(SEMANTIC_PAYLOAD), datetime.now(timezone.utc))
    before = json.dumps(ready, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    stats = apply_to_document(
        ready,
        contexts=contexts,
        taste_entries=taste_entries,
        projections=projections,
        state_index=state_index,
        private_projection=private_projection,
    )
    after = json.dumps(ready, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    changed = before != after
    if changed:
        VISUAL.write_text(json.dumps(ready, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    return changed, stats


if __name__ == '__main__':
    changed, stats = apply_to_current_visual()
    print(json.dumps({'changed': changed, **stats}, ensure_ascii=False, indent=2))
    print('GROUNDED_NEGATIVE_VISUAL=PASS')

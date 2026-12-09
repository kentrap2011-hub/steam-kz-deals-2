import json
import sys
from pathlib import Path

import build_daily_visual_payload as readiness_builder
from card_explanation_policy import (
    DEEP_SCORE_REQUIRED_BINDING_FIELDS, GROUNDED_RISK_SOURCES,
    GENERIC_POSITIVE_PREFIX, COMMERCIAL_ONLY_TERMS,
    positive_has_commercial_language, historical_lite_visible_positives,
)


CURRENT_VISUAL = Path('data/production/visual/current.json')


def load_items(path):
    data = json.loads(Path(path).read_text(encoding='utf-8'))
    if data.get('purchase_ranking_authority')=='PURCHASE-V3-ONLY-V1':
        import purchase_v3_publication as publication
        items = publication.verified_diagnostic_cards(data) if (data.get('purchase_v3_status') or {}).get('status')=='available' else []
    else:
        items = data.get('items') or []  # historical validation inputs
    return sorted(items, key=lambda game: int(game.get('priority_rank') or 999999))


def semantic_validation_required(path):
    candidate = Path(path)
    if candidate.resolve() != CURRENT_VISUAL.resolve():
        return True
    source_key, _payload = readiness_builder.current_production_readiness()
    return source_key is not None


def validate_item(game):
    errors = []
    title = str(game.get('title') or game.get('id') or '<unknown>')

    presentation_state = game.get('publication_presentation_state') or {}
    if presentation_state.get('explanations') == 'quarantined':
        visible_fields = (
            'why_fit', 'why_fit_status', 'why_fit_provenance',
            'risks', 'risk_codes', 'risk_status', 'risk_provenance',
            'cautions', 'caution_provenance',
        )
        leaked = [field for field in visible_fields if game.get(field)]
        if leaked:
            errors.append(f'{title}: quarantined explanation fields remain visible: {",".join(leaked)}')
        return errors

    reasons = [str(x).strip() for x in game.get('why_fit') or [] if str(x).strip()]
    fit_status = game.get('why_fit_status') or {}
    fit_provenance = game.get('why_fit_provenance') or []

    provisional = game.get('analysis_semantic_source') == 'deep_lite_last_accepted'
    is_lite = game.get('analysis_semantic_source') in {'deep_lite', 'deep_lite_last_accepted'}
    is_deep = game.get('effective_analysis_source') == 'deep' and not is_lite
    linked_deep_positive = is_deep and game.get('score_explainability_status') == 'linked_v1'
    lite = game.get('deep_lite') or {}

    def exact_lite_text(texts, provenance, source_key):
        expected = lite.get(source_key)
        return (
            isinstance(expected, list)
            and texts == (historical_lite_visible_positives(expected)
                          if provisional and source_key == 'positives' else expected[:len(texts)])
            and len(provenance) == len(texts)
            and all(isinstance(row, dict)
                    and row.get('source') == ('deep_lite_last_accepted_provisional' if provisional else 'deep_lite_exact_accepted_one_pass')
                    and row.get('item_id') == lite.get('item_id')
                    and row.get('dossier_content_sha256') == lite.get('dossier_content_sha256')
                    for row in provenance)
        )

    if is_lite:
        import re
        if not (
            all(isinstance(lite.get(key), str) and re.fullmatch(r'[0-9a-f]{64}', lite[key])
                for key in ('item_id', 'dossier_content_sha256'))
            and lite.get('fit_status') == 'fit'
            and type(lite.get('fit_points')) in {int, float}
            and 0 <= lite['fit_points'] <= 56
            and lite['fit_points'] == game.get('deep_lite_fit_points')
            and game.get('effective_analysis_source') == 'deep'
            and game.get('analysis_state') == 'analyzed_fit'
        ):
            errors.append(f'{title}: Lite accepted result presentation binding invalid')
        if provisional:
            proof = game.get('deep_lite_publication') or {}
            if not (
                proof.get('status') == 'provisional_last_accepted'
                and proof.get('refresh_pending') is True
                and proof.get('fit_status') == 'fit'
                and proof.get('item_id') == lite.get('item_id')
                and proof.get('dossier_content_sha256') == lite.get('dossier_content_sha256')
                and all(isinstance(proof.get(key), str) and re.fullmatch(r'[0-9a-f]{64}', proof[key])
                        for key in ('profile_semantic_sha256', 'profile_pin_sha256'))
                and isinstance(proof.get('acceptance_commit'), str)
                and re.fullmatch(r'[0-9a-f]{40}', proof['acceptance_commit'])
                and proof.get('accepted_at_utc')
                and game.get('current_analysis_state') in {'not_analyzed', 'analysis_incomplete'}
                and game.get('analysis_semantic_generation_id') is None
                and game.get('analysis_resolution_pass') is None
                and game.get('deep_stage_state') != 'completed'
            ):
                errors.append(f'{title}: provisional Lite presentation binding invalid')
        if not exact_lite_text(reasons, fit_provenance, 'positives'):
            errors.append(f'{title}: Lite positive text/provenance differs from accepted result')

    for reason in reasons:
        if reason.startswith(GENERIC_POSITIVE_PREFIX):
            errors.append(f'{title}: generic positive fallback is visible')
        # Authoritative linked Deep reasons prove personalization through the
        # accepted DEEP-SCORE-EVIDENCE-V1 provenance below. Legacy/non-Deep
        # reasons keep the older explicit-text compatibility guard.
        if not (linked_deep_positive or is_lite) and 'теб' not in reason.casefold():
            errors.append(f'{title}: positive lacks explicit personal-taste link')
        if positive_has_commercial_language(reason, accepted_lite=is_lite):
            errors.append(f'{title}: positive contains commercial/ranking-only language')

    if reasons:
        if fit_status.get('has_described_fit') is not True:
            errors.append(f'{title}: positive text exists but why_fit_status is not described')
        if is_deep and fit_status.get('grounding') != 'grounded':
            errors.append(f'{title}: Deep positive why_fit_status is not grounded')
        if is_deep and game.get('score_explainability_status') != 'linked_v1':
            errors.append(f'{title}: Deep positive is not linked to accepted score evidence')
        if len(fit_provenance) < len(reasons):
            errors.append(f'{title}: positive text lacks provenance')
        if is_deep and len(fit_provenance) != len(reasons):
            errors.append(f'{title}: Deep positive text/provenance count mismatch')
        for row in fit_provenance[:len(reasons)]:
            if is_deep:
                if row.get('source') != 'deep_score_finding':
                    errors.append(f'{title}: Deep positive is not sourced from an accepted score finding')
                    continue
                impacts = row.get('factor_impacts') or []
                if not row.get('finding_id') or not impacts:
                    errors.append(f'{title}: Deep positive lacks score-factor provenance')
                elif not any(
                    isinstance(impact, dict) and impact.get('effect') == 'supports'
                    for impact in impacts
                ):
                    errors.append(f'{title}: Deep positive lacks supporting score-factor provenance')
                if not row.get('evidence_refs') or not row.get('profile_evidence_refs'):
                    errors.append(f'{title}: Deep positive lacks exact candidate/profile evidence refs')
                binding = row.get('semantic_binding') or {}
                if any(binding.get(field) in {None, ''} for field in DEEP_SCORE_REQUIRED_BINDING_FIELDS):
                    errors.append(f'{title}: Deep positive provenance lacks exact accepted-state binding')
                if binding.get('semantic_source') != 'progressive_pass2':
                    errors.append(f'{title}: Deep positive provenance has wrong semantic source')
                if str(binding.get('family_id') or '') != str(game.get('id') or ''):
                    errors.append(f'{title}: Deep positive provenance family binding mismatch')
                if str(binding.get('semantic_generation_id') or '') != str(
                    game.get('analysis_semantic_generation_id') or ''
                ):
                    errors.append(f'{title}: Deep positive provenance generation binding mismatch')
            elif not is_lite and (row.get('source') != 'taste_positive_evidence' or not str(row.get('evidence') or '').strip()):
                errors.append(f'{title}: positive provenance is not grounded Taste evidence')
    elif fit_status.get('has_described_fit') is True:
        errors.append(f'{title}: why_fit_status describes a positive but why_fit is empty')
    if (
        game.get('effective_analysis_source') == 'deep'
        and game.get('score_explainability_status') == 'migration_required'
        and reasons
    ):
        errors.append(f'{title}: legacy unlinked Deep result exposes a positive reason before migration')

    risks = [str(x).strip() for x in game.get('risks') or [] if str(x).strip()]
    risk_codes = [str(x).strip() for x in game.get('risk_codes') or [] if str(x).strip()]
    risk_status = game.get('risk_status') or {}
    risk_provenance = game.get('risk_provenance') or []
    cautions = [str(x).strip() for x in game.get('cautions') or [] if str(x).strip()]
    caution_provenance = game.get('caution_provenance') or []
    negative_status = game.get('negative_assessment_status')

    if is_lite:
        if not exact_lite_text(cautions, caution_provenance, 'negatives'):
            errors.append(f'{title}: Lite caution text/provenance differs from accepted result')
        if risks or risk_codes or risk_provenance or risk_status.get('has_described_risk'):
            errors.append(f'{title}: Lite card exposes unsupported legacy risk presentation')
    elif cautions:
        if len(caution_provenance) != len(cautions):
            errors.append(f'{title}: visible caution count and provenance count differ')
        has_dossier_caution = False
        for row in caution_provenance[:len(cautions)]:
            source = row.get('source')
            binding = row.get('semantic_binding') or {}
            if source == 'deep_dossier_caution':
                has_dossier_caution = True
                if row.get('disposition') != 'caution':
                    errors.append(f'{title}: Deep Dossier caution lacks caution disposition')
                if not row.get('evidence_refs'):
                    errors.append(f'{title}: Deep caution lacks exact Dossier evidence refs')
                if binding.get('semantic_source') != 'progressive_pass2':
                    errors.append(f'{title}: Deep caution lacks exact accepted-state binding')
            elif source == 'deep_score_finding_qualifier':
                impacts = row.get('factor_impacts') or []
                effects = {
                    impact.get('effect')
                    for impact in impacts
                    if isinstance(impact, dict)
                }
                if game.get('score_explainability_status') != 'linked_v1':
                    errors.append(f'{title}: Deep score qualifier is not linked to accepted score evidence')
                if not row.get('finding_id') or not impacts:
                    errors.append(f'{title}: Deep score qualifier lacks score-factor provenance')
                elif not effects.intersection({'lowers', 'qualifies'}) or 'supports' in effects:
                    errors.append(f'{title}: Deep score qualifier has incompatible factor impacts')
                if not row.get('evidence_refs') or not row.get('profile_evidence_refs'):
                    errors.append(f'{title}: Deep score qualifier lacks exact candidate/profile evidence refs')
                if any(binding.get(field) in {None, ''} for field in DEEP_SCORE_REQUIRED_BINDING_FIELDS):
                    errors.append(f'{title}: Deep score qualifier lacks exact accepted-state binding')
                if binding.get('semantic_source') != 'progressive_pass2':
                    errors.append(f'{title}: Deep score qualifier has wrong semantic source')
            else:
                errors.append(f'{title}: caution provenance is not producer-owned Deep caution or score qualifier')
                continue
            if str(binding.get('family_id') or '') != str(game.get('id') or ''):
                errors.append(f'{title}: Deep caution family binding mismatch')
            if str(binding.get('semantic_generation_id') or '') != str(
                game.get('analysis_semantic_generation_id') or ''
            ):
                errors.append(f'{title}: Deep caution generation binding mismatch')
        if (
            has_dossier_caution
            and negative_status not in {'completed_with_caution', 'completed_with_confirmed_risk'}
        ):
            errors.append(f'{title}: Dossier cautions visible under incompatible negative-assessment status')
    elif caution_provenance:
        errors.append(f'{title}: caution provenance exists without visible caution')

    if is_deep:
        allowed_negative = {
            'completed_with_confirmed_risk',
            'completed_with_caution',
            'completed_no_relevant_negative',
            'unresolved',
            'legacy_not_evaluated',
        }
        if negative_status not in allowed_negative:
            errors.append(f'{title}: Deep fit lacks producer-owned negative-assessment status')
        if negative_status == 'legacy_not_evaluated' and risk_status.get('code') == 'no_confirmed_risk':
            errors.append(f'{title}: legacy Deep result falsely claims no confirmed risk')
        if negative_status == 'unresolved' and risk_status.get('code') == 'no_confirmed_risk':
            errors.append(f'{title}: unresolved Deep negative assessment falsely claims no risk')

    # In Progressive Phase A a trustworthy fit may publish before optional
    # grounded-negative enrichment. If a risk is shown it must still be fully grounded.
    if risks:
        if risk_status.get('has_described_risk') is not True:
            errors.append(f'{title}: visible risks lack described-risk status')
        if risk_status.get('grounded_taste_negative_witness') is not True:
            errors.append(f'{title}: visible risks lack grounded Taste negative witness status')
        if len(risk_codes) != len(risks):
            errors.append(f'{title}: visible risk count and risk_codes count differ')
        if len(risk_provenance) != len(risks):
            errors.append(f'{title}: visible risk count and provenance count differ')

        taste_witnesses = 0
        for row in risk_provenance:
            source = row.get('source')
            if source not in GROUNDED_RISK_SOURCES or not row.get('code'):
                errors.append(f'{title}: visible risk lacks grounded provenance')
                continue
            if source == 'taste_negative_evidence':
                taste_witnesses += 1
                if not str(row.get('category') or '').strip():
                    errors.append(f'{title}: Taste negative provenance lacks category')
                if not str(row.get('evidence') or '').strip():
                    errors.append(f'{title}: Taste negative provenance lacks raw grounded evidence')
                if game.get('effective_analysis_source') == 'deep':
                    binding = row.get('semantic_binding') or {}
                    if binding.get('semantic_source') != 'progressive_pass2':
                        errors.append(f'{title}: Deep risk lacks exact accepted-state binding')
                    if not row.get('evidence_refs'):
                        errors.append(f'{title}: Deep risk lacks exact Dossier evidence refs')
        if taste_witnesses < 1:
            errors.append(f'{title}: visible risks contain no grounded Taste negative provenance')
    elif risk_codes or risk_provenance or risk_status.get('has_described_risk') is True:
        errors.append(f'{title}: risk metadata exists without a visible supported risk')

    return errors


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else str(CURRENT_VISUAL)
    sample_limit = int(sys.argv[2]) if len(sys.argv) > 2 else 30
    items = load_items(path)

    if not semantic_validation_required(path):
        print(json.dumps({
            'path': path,
            'sample_size': min(len(items), sample_limit),
            'item_count': len(items),
        'personalized_item_count': len(personalized),
        'unresolved_item_count': len(unresolved),
            'validation_mode': 'preserve_existing_semantics',
            'reason': 'pending_ai_queue',
        }, ensure_ascii=False, indent=2))
        print('CARD_EXPLANATION_VALIDATION=SKIP reason=pending_ai_queue_preserve_existing_semantics')
        return

    personalized = [
        game for game in items
        if game.get('analysis_state') in {None, 'analyzed_fit'}
    ]
    unresolved = [
        game for game in items
        if game.get('analysis_state') in {'analysis_incomplete', 'not_analyzed'}
    ]
    sample = personalized[:sample_limit]
    errors = []
    for game in sample:
        errors.extend(validate_item(game))
    for game in unresolved:
        title = str(game.get('title') or game.get('id') or '<unknown>')
        if game.get('total_score') is not None or game.get('score_breakdown') is not None:
            errors.append(f'{title}: unresolved progressive card exposes personalized score')
        if game.get('why_fit'):
            errors.append(f'{title}: unresolved progressive card exposes why_fit')
        if game.get('risks') or game.get('risk_status') or game.get('risk_provenance'):
            errors.append(f'{title}: unresolved progressive card exposes personal risk conclusion')

    summary = {
        'path': path,
        'sample_size': len(sample),
        'visible_positive_cards': sum(bool(game.get('why_fit')) for game in sample),
        'omitted_positive_cards': sum(not bool(game.get('why_fit')) for game in sample),
        'visible_risk_cards': sum(bool(game.get('risks')) for game in sample),
        'no_visible_risk_cards': sum(not bool(game.get('risks')) for game in sample),
        'grounded_taste_witness_cards': sum(
            any((row or {}).get('source') == 'taste_negative_evidence' for row in game.get('risk_provenance') or [])
            for game in sample
        ),
        'sample_titles': [str(game.get('title') or game.get('id') or '') for game in sample[:5]],
        'violation_count': len(errors),
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if errors:
        for error in errors[:30]:
            print(f'CARD_EXPLANATION_VIOLATION={error}')
        raise SystemExit(f'CARD_EXPLANATION_VALIDATION=FAIL count={len(errors)}')
    print('CARD_EXPLANATION_VALIDATION=PASS')


if __name__ == '__main__':
    main()

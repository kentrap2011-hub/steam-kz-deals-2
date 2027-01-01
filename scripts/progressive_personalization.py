import json
import subprocess
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path

import priority_ranking
from dossier_v3_canonical import read_only_git_snapshot
import deep_lite
import deep_lite_last_accepted
import progressive_pass1
import progressive_pass2
import progressive_deep_history
import progressive_profile_content_dates

ROOT = Path('.')
CONTRACT = ROOT / 'config/progressive_personalization_contract.json'
PROGRESSIVE_CONTEXT = ROOT / 'data/production/pre_ai/progressive_candidate_context.jsonl'
TASTE_PROJECTION = ROOT / 'data/production/pre_ai/taste_projection.json'
TASTE_CACHE = ROOT / 'data/cache/taste_fit.json'
TASTE_OVERLAY = ROOT / 'data/cache/taste_fit.entry_overlay.json'
RUSSIAN_TRANSLATION_STATUS = ROOT / 'data/production/pre_ai/chatgpt_ru_description_status.json'

STATE_TIER = {
    'analyzed_fit': 1,
    'analysis_incomplete': 2,
    'not_analyzed': 3,
    'analyzed_not_fit': None,
}
VISIBLE_STATES = {'analyzed_fit', 'analysis_incomplete', 'not_analyzed'}
RANKING_STAGE_PRECEDENCE = ['deep_fit', 'fast_fit', 'analysis_incomplete', 'not_analyzed']
RANKING_STAGE_RANK = {stage: index for index, stage in enumerate(RANKING_STAGE_PRECEDENCE, 1)}
UNRESOLVED_SEMANTIC_FIELDS = {
    'fit', 'source_fit', 'taste_factors', 'why_fit', 'why_fit_status',
    'why_fit_provenance', 'risks', 'risk_codes', 'risk_status',
    'risk_provenance', 'risk_level', 'risk_penalty', 'direct_user_evidence',
    'taste_rank', 'fit_adjustment_reason', 'taste_confidence', 'play_role',
    'play_role_confidence', 'play_role_provenance', 'relative_start_priority',
    'relative_start_priority_confidence', 'relative_start_priority_provenance',
    'play_priority_context_source', 'play_priority_context_contract',
    'total_score', 'personal_score', 'score_breakdown', 'priority_factors',
    'priority_vs_next', 'practical_or_personal_risk_rank',
    'deep_lite', 'deep_lite_fit_points',
}


def load_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def load_jsonl(path):
    return [
        json.loads(line)
        for line in Path(path).read_text(encoding='utf-8').splitlines()
        if line.strip()
    ]


def cache_entries(doc):
    entries = doc.get('entries') if isinstance(doc, dict) else None
    return entries if isinstance(entries, dict) else {}


def canonical_taste_entries():
    merged = dict(cache_entries(load_json(TASTE_CACHE))) if TASTE_CACHE.exists() else {}
    if TASTE_OVERLAY.exists():
        merged.update(cache_entries(load_json(TASTE_OVERLAY)))
    return merged


def effective_taste_entries():
    """Current rendering view: Deep > Fast > reusable canonical Taste.

    Exact reusable-cache compatibility is still decided by projection_state; this
    merged semantic lookup only controls the payload used after a current source
    has already been selected.
    """
    # Atomic Lite cutover: Fast and historical Deep semantic cards remain
    # archived, but cease to be current ranking or explanation authority.
    if deep_lite.contract()["active"]:
        return deep_lite.current_fit_semantic_entries()
    canonical = canonical_taste_entries()
    pass1 = progressive_pass1.current_fit_semantic_entries() if progressive_pass1.STATE.exists() else {}
    pass2 = progressive_pass2.current_fit_semantic_entries() if progressive_pass2.STATE.exists() else {}
    merged = dict(canonical)
    merged.update(pass1)
    merged.update(pass2)
    merged.update(deep_lite.current_fit_semantic_entries())
    return merged

def lite_fit_entries_from_state_index(state_index):
    """Reuse a strict, in-memory projection built from canonical acceptance.

    Only definitive current Lite results can supply the effective taste map.
    Never use a serialized card, a provisional historical result or a Fast/V2
    semantic entry. The caller must own the same read-only projection.
    """
    entries = {}
    for state in state_index.values():
        if (state.get('analysis_semantic_source') != 'deep_lite'
                or state.get('analysis_state') != 'analyzed_fit'
                or state.get('deep_authoritative_completed') is not True):
            continue
        key = state['taste_subject_key']
        entry = state['taste_entry']
        if (not key or entry.get('key') != key
                or entry.get('semantic_source') != 'deep_lite'
                or entry.get('verdict') != 'INCLUDE'):
            raise ValueError('inconsistent current Lite semantic projection')
        if key in entries and entries[key] != entry:
            raise ValueError('ambiguous current Lite semantic projection')
        entries[key] = deepcopy(entry)
    return entries


def load_contract(path=CONTRACT):
    contract = load_json(path)
    if contract.get('contract') != 'PROGRESSIVE-PERSONALIZED-DEALS-V1':
        raise ValueError('progressive personalization contract mismatch')
    if contract.get('status') != 'canonical' or contract.get('phase') != 'phase_b':
        raise ValueError('progressive personalization Phase B is not canonical')
    if contract.get('durable_in_progress_state') is not False:
        raise ValueError('Progressive publication must not add durable analysis_in_progress')
    if contract.get('tier_precedence') != ['analyzed_fit', 'analysis_incomplete', 'not_analyzed']:
        raise ValueError('progressive tier precedence mismatch')
    ranking_model = contract.get('ranking_stage_model') or {}
    if ranking_model.get('precedence') != RANKING_STAGE_PRECEDENCE:
        raise ValueError('progressive ranking-stage precedence mismatch')
    sorting = contract.get('sorting') or {}
    if sorting.get('canonical_default_order') != ['ranking_stage_asc', 'stage_score_desc', 'title_asc']:
        raise ValueError('progressive default ranking order mismatch')
    if sorting.get('explicit_urgency_view_order') != [
        'ranking_stage_asc', 'sale_expiry_urgency_asc', 'stage_score_desc', 'title_asc'
    ]:
        raise ValueError('progressive urgency-view ranking order mismatch')
    phase = contract.get('phase_b_execution') or {}
    if phase.get('pass1_active') is not True or phase.get('pass2_active') is not True:
        raise ValueError('Progressive runtime must activate both Fast/PASS 1 and Deep/PASS 2')
    if phase.get('pass2_implemented') is not True:
        raise ValueError('Phase C PASS 2 core must be implemented before projection')
    progressive_pass1.load_contract()
    progressive_pass2.load_contract()
    return contract


def _base_state(analysis_state='not_analyzed', *, issue=None, fit=None, evaluated_at=None, source=None):
    return {
        'analysis_state': analysis_state,
        'analysis_tier': STATE_TIER[analysis_state],
        'analysis_issue_code': issue,
        'fit': fit,
        'evaluated_at_utc': evaluated_at,
        'analysis_semantic_source': source,
        'analysis_resolution_pass': None,
        'semantic_generation_id': None,
        'pass1_attempted': False,
        'pass2_attempted': False,
    }


def projection_state(projection, taste_entry):
    """Map only current exact-compatible canonical Taste cache into progressive state."""
    if not isinstance(projection, dict) or projection.get('status') != 'cache_hit':
        return _base_state()

    cached = projection.get('cached_taste') or {}
    verdict = str(cached.get('verdict') or '').upper()
    fit = cached.get('fit_level')
    evidence_state = projection.get('fit_evidence_state')
    evidence_ready = projection.get('fit_evidence_ready') is True
    backfill = projection.get('fit_evidence_backfill_required') is True

    if not isinstance(taste_entry, dict):
        return _base_state()
    if (
        str(taste_entry.get('verdict') or '').upper() != verdict
        or taste_entry.get('fit_level') != fit
        or taste_entry.get('taste_fingerprint') != projection.get('taste_fingerprint')
        or taste_entry.get('candidate_context_sha256') != projection.get('candidate_context_sha256')
    ):
        return _base_state()

    evaluated_at = taste_entry.get('evaluated_at_utc')

    if verdict == 'INCLUDE' and fit in {'strong', 'moderate'}:
        return _base_state(
            'analyzed_fit',
            fit=fit,
            evaluated_at=evaluated_at,
            source='compatible_cache',
        )

    if verdict == 'EXCLUDE':
        if evidence_state == 'insufficient' or backfill or not evidence_ready:
            return _base_state(
                'analysis_incomplete',
                issue='insufficient_current_semantic_evidence',
                source='compatible_cache',
            )
        if evidence_state in {'confirmed_negative', 'reconsiderable'}:
            return _base_state(
                'analyzed_not_fit',
                evaluated_at=evaluated_at,
                source='compatible_cache',
            )

    return _base_state()


def _fast_stage(pass1_entry):
    if not isinstance(pass1_entry, dict):
        return 'not_started', None
    outcome = pass1_entry.get('outcome')
    if outcome == 'analyzed_fit':
        return 'completed', 'fit'
    if outcome == 'analyzed_not_fit':
        return 'completed', 'not_fit'
    if outcome == 'analysis_incomplete':
        if pass1_entry.get('analysis_issue_code') in {'worker_failure', 'invalid_semantic_result'}:
            return 'error', None
        return 'incomplete', None
    return 'error', None


def _last_accepted_lite_for_row(row, binding, lite_entry, historical_lite, queue_row, lite_active):
    """One exact historical publication selection for cards and status counters."""
    if not (lite_active and binding and row.get('family_type') == 'base_game'):
        return None
    if lite_entry is not None and lite_entry['fit_status'] in {'fit', 'not_fit'}:
        return None
    appid = binding.get('appid')
    base_appids = (row.get('semantic_condition') or {}).get('base_appids')
    if base_appids != [appid] or row.get('taste_subject_key') != 'App_' + str(appid):
        return None
    return deep_lite_last_accepted.publication_entry(
        historical_lite, appid=appid,
        title=progressive_pass2._semantic_input(queue_row).get('title'),
        current_entry=lite_entry,
    )


@read_only_git_snapshot
def build_state_index(context_rows=None, projection_doc=None, taste_entries=None, *,
                      _pass1_work_only=False, _lite_publication_only=False,
                      _verified_lite_source=None):
    """Build the full publication state, or its exact current PASS 1 work subset.

    Work preparation never consumes historical publication evidence, display
    dates, or Dossier/recovery diagnostics. Strict current state selection and
    exact current Lite acceptance remain shared with the full producer.
    """
    load_contract()
    context_rows = context_rows if context_rows is not None else load_jsonl(PROGRESSIVE_CONTEXT)
    projection_doc = projection_doc if projection_doc is not None else load_json(TASTE_PROJECTION)
    if _pass1_work_only and _lite_publication_only:
        raise ValueError('incompatible state projection modes')
    if not _lite_publication_only:
        taste_entries = taste_entries if taste_entries is not None else canonical_taste_entries()
        projections = projection_doc.get('entries') or {}
        pass1_state_doc = progressive_pass1.load_state()
        pass2_state_doc = progressive_pass2.load_state()
    queue_rows = progressive_pass1.load_jsonl(progressive_pass1.TASTE_QUEUE)
    generation, pass1_bindings, queue_by_family = progressive_pass1.current_bindings(
        context_rows,
        projection_doc,
        queue_rows,
    )
    current_dossier_binding = {}
    dossier_work_doc = {}
    if not _pass1_work_only and not _lite_publication_only:
        try:
            current_dossier_binding = progressive_pass2.current_dossier_binding()
        except Exception:
            pass
        dossier_work_doc = progressive_pass2.load_json(progressive_pass2.DOSSIER_WORK)
    deep_work_doc = progressive_pass2.load_json(progressive_pass2.WORK)
    lite_active = deep_lite.contract()['active']
    # Only the site status producer may pass its own just-verified matches
    # to this narrow projection. Require the exact same source work and
    # generation; never use a published card or a persisted verdict cache.
    if (_lite_publication_only and _verified_lite_source is not None
            and _verified_lite_source[0] == deep_work_doc
            and lite_active
            and deep_lite._current_projection_source(deep_work_doc, generation)):
        lite_matches = _verified_lite_source[1]
    else:
        # This projection can consume only matches keyed by its own current
        # family bindings. Private bundle-only AppIDs outside that set are
        # independently checked by the existing private V3/status/work paths.
        # Keep the canonical generation, full sale context and exact receipt
        # checks in accepted_current_index; its existing AppID restriction
        # excludes unrelated candidates before the expensive Dossier reads.
        # If a noncanonical binding cannot identify its AppID, fall back to
        # the unrestricted reader, rather than hide a validation failure.
        appids = {binding.get('appid') for binding in pass1_bindings.values()}
        restriction = (
            {'_only_appids': appids}
            if all(isinstance(appid, str) and appid.isdigit() for appid in appids)
            else {}
        )
        lite_matches = deep_lite.accepted_current_index(
            deep_work_doc, current_generation=generation, **restriction,
        )
    # Publication history is a separate read-only authority. Never pass it to
    # work preparation, ingest, current calibration or completion counters.
    # A current definitive assessment already supersedes history for this
    # family. Only validate historical dossiers which can still be displayed;
    # if another family for the same AppID needs history, keep it in scope.
    historical_lite = {}
    if (not _pass1_work_only and lite_active
            and (deep_lite.contract().get('publication_authority') or {}).get('enabled') is True):
        historical_appids = set()
        for row in context_rows:
            if row.get('family_type') != 'base_game':
                continue
            binding = pass1_bindings.get(str(row.get('family_id') or ''))
            match = lite_matches.get(binding.get('work_id')) if binding else None
            if match is not None and match[0].get('fit_status') in {'fit', 'not_fit'}:
                continue
            historical_appids.update(str(appid) for appid in
                (row.get('semantic_condition') or {}).get('base_appids', []))
        historical_lite = deep_lite_last_accepted.accepted_publication_index(appids=historical_appids)
    if _lite_publication_only:
        # Status needs only this exact historical selection, not per-family
        # Dossier stage/recovery, profile dates, legacy Deep history or scoring.
        # Keep the same current binding, accepted receipts and identity checks.
        index = {}
        for row in context_rows:
            family_id = str(row.get('family_id') or '')
            if not family_id or not row.get('taste_subject_key'):
                raise ValueError('progressive candidate context requires family_id and taste_subject_key')
            if family_id in index:
                raise ValueError(f'duplicate progressive family_id: {family_id}')
            binding = pass1_bindings.get(family_id)
            match = lite_matches.get(binding.get('work_id')) if binding else None
            entry = match[0] if match is not None else None
            index[family_id] = {'last_accepted_publication': _last_accepted_lite_for_row(
                row, binding, entry, historical_lite, queue_by_family.get(family_id) or {}, lite_active)}
        return index

    # A previous-generation manifest may legitimately still exist while PASS 1
    # prepares the current commercial snapshot. Do not report its old assignments
    # as current ready work; exact current bindings remain the authority.
    current_work_ids = {binding['work_id'] for binding in pass1_bindings.values()}
    deep_ready_families = {
        row.get('family_id') for row in deep_work_doc.get('items') or []
        if row.get('family_id')
        and (not lite_active or row.get('work_id') in current_work_ids)
    }
    lite_work_doc = deep_lite.load(deep_lite.WORK) if lite_active else {}
    lite_ready_families = {
        row.get('family_id') for row in lite_work_doc.get('items') or []
        if row.get('family_id') and row.get('work_id') in current_work_ids
    }
    current_pin_identity = ((generation.get('profile_pin') or {}).get('profile_identity') or {})
    current_profile_version_date = (
        progressive_profile_content_dates.profile_version_date(current_pin_identity)
        if not _pass1_work_only else None
    )

    index = {}
    for row in context_rows:
        family_id = str(row.get('family_id') or '')
        taste_key = row.get('taste_subject_key')
        if not family_id or not taste_key:
            raise ValueError('progressive candidate context requires family_id and taste_subject_key')
        if family_id in index:
            raise ValueError(f'duplicate progressive family_id: {family_id}')

        projection = projections.get(taste_key) or {}
        canonical_entry = taste_entries.get(taste_key) or {}
        cache_state = projection_state(projection, canonical_entry)
        state = dict(cache_state)
        binding = pass1_bindings.get(family_id)
        pass1_entry = progressive_pass1.matching_state_entry(binding, pass1_state_doc) if binding else None
        deep_entry = progressive_pass2.matching_state_entry(binding, pass2_state_doc) if binding else None
        deep_authoritative = (
            progressive_pass2.authoritative_completion_entry(binding, pass2_state_doc)
            if binding else None
        )
        lite_match = lite_matches.get(binding.get('work_id')) if binding else None
        lite_entry, lite_work = lite_match if lite_match is not None else (None, None)
        lite_complete = lite_entry is not None and lite_entry['fit_status'] in {'fit', 'not_fit'}
        # Fast remains the provisional current result when no compatible reusable
        # cache already resolved the identity.
        if cache_state.get('analysis_semantic_source') != 'compatible_cache' and pass1_entry is not None:
            pass1_state = progressive_pass1.project_state(binding, pass1_state_doc)
            if pass1_state is not None:
                state = pass1_state
                state['analysis_resolution_pass'] = 'pass1'

        # Authoritative Deep always wins. Unresolved Deep is diagnostic/recovery
        # state only and must not erase a valid Fast or reusable-cache success.
        if deep_authoritative is not None:
            deep_state = progressive_pass2.project_state(binding, pass2_state_doc)
            if deep_state is not None:
                state = deep_state
        elif deep_entry is not None and state.get('analysis_state') not in {'analyzed_fit', 'analyzed_not_fit'}:
            deep_state = progressive_pass2.project_state(binding, pass2_state_doc)
            if deep_state is not None:
                state = deep_state

        # Lite replaces the old Deep verdict only after exact accepted current
        # GitHub proof. Historical V2 completion remains intact and auditable.
        if lite_complete:
            lite_outcome = (
                'analyzed_fit' if lite_entry['fit_status'] == 'fit'
                else 'analyzed_not_fit'
            )
            state = _base_state(
                lite_outcome,
                fit=('strong' if lite_entry['fit_points'] >= 42 else 'moderate')
                if lite_outcome == 'analyzed_fit' else None,
                evaluated_at=lite_entry['accepted_at_utc'],
                source='deep_lite',
            )
            state['analysis_resolution_pass'] = 'pass2'
            state['semantic_generation_id'] = binding['semantic_generation_id']
            state['pass2_attempted'] = True

        if lite_active and not lite_complete:
            # Do not silently recycle Fast or old Deep V1/V2 recommendations
            # while the replacement Lite analysis has not yet been accepted.
            state = _base_state('not_analyzed', source='deep_lite_pending')
            if binding:
                state['semantic_generation_id'] = binding.get('semantic_generation_id')
        authoritative_completed = (
            lite_complete if lite_active else deep_authoritative is not None
        )
        if _pass1_work_only:
            index[family_id] = {
                'analysis_state': state.get('analysis_state'),
                'analysis_semantic_source': state.get('analysis_semantic_source'),
                'deep_authoritative_completed': authoritative_completed,
            }
            continue

        # Historical completion is independent from current semantic authority.
        # It is never fed into ranking, personalized scores or taste_entry.
        historical = progressive_deep_history.latest_completed(
            pass2_state_doc, family_id, binding
        ) if binding else None
        profile_identity = (
            ((generation.get('profile_pin') or {}).get('profile_identity') or {})
            or (projection_doc.get('current_profile') or {})
        )
        current_profile_content = profile_identity.get('content_sha256')
        old_profile = (historical or {}).get('profile_version') or {}
        if not historical:
            history_freshness = 'never_completed'
            history_reason = 'no_accepted_completed_deep_revision'
        elif deep_authoritative is not None:
            history_freshness = 'current'
            history_reason = 'exact_current_semantic_deep_authority'
        else:
            history_freshness = 'outdated'
            if old_profile.get('content_version_id') is None:
                history_reason = 'historical_profile_content_version_unattested'
            elif old_profile['content_version_id'] != current_profile_content:
                history_reason = 'profile_content_version_changed'
            else:
                history_reason = 'semantic_or_candidate_context_not_current_compatible'
        old_result = (historical or {}).get('result') or {}
        history_projection = {
            'status': history_freshness,
            'reason': history_reason,
            'current_compatible': deep_authoritative is not None,
            'current_profile_content_version_id': current_profile_content,
            'current_profile_source_commit_sha': profile_identity.get('resolved_commit_sha'),
            # The pinned profile contract contains no Git commit timestamp.
            'current_profile_version_at_utc': current_profile_version_date,
            'last_completed_revision_id': (historical or {}).get('revision_id'),
            'last_completed_at_utc': (historical or {}).get('accepted_at_utc'),
            'last_completed_profile_content_version_id': old_profile.get('content_version_id'),
            'last_completed_profile_source_commit_sha': old_profile.get('source_commit_sha'),
            'last_completed_profile_version_at_utc': (
                progressive_profile_content_dates.historical_profile_date(old_profile)
                if historical else None
            ),
            'last_completed_outcome': old_result.get('outcome'),
            'last_completed_appid': old_result.get('appid'),
            'last_completed_taste_subject_key': old_result.get('taste_subject_key'),
            'last_completed_positive_evidence': deepcopy(old_result.get('positive_evidence') or []),
            'last_completed_not_fit_evidence': deepcopy(old_result.get('not_fit_evidence') or []),
            'last_completed_negative_assessment': deepcopy(old_result.get('negative_assessment')),
            'last_completed_score_findings': deepcopy(old_result.get('score_findings') or []),
        }

        fast_stage_state, fast_stage_outcome = _fast_stage(pass1_entry)
        queue_row = queue_by_family.get(family_id) or {}
        semantic_input = progressive_pass2._semantic_input(queue_row)
        last_accepted = _last_accepted_lite_for_row(
            row, binding, lite_entry, historical_lite, queue_row, lite_active,
        )
        if binding and current_dossier_binding:
            try:
                dossier_stage = progressive_pass2.dossier_stage_state(
                    binding=binding,
                    semantic_input=semantic_input,
                    current_binding=current_dossier_binding,
                    dossier_work_doc=dossier_work_doc,
                )
            except Exception:
                dossier_stage = 'not_ready'
        else:
            dossier_stage = 'not_ready'

        if not binding:
            deep_stage = 'not_started'
        elif lite_complete or deep_authoritative is not None:
            deep_stage = 'completed'
        elif lite_entry is not None or deep_entry is not None:
            deep_stage = 'incomplete_or_recovery'
        elif dossier_stage == 'accepted':
            deep_stage = 'eligible_or_pending'
        else:
            deep_stage = 'waiting_for_dossier'

        # deep_recovery_state starts with this exact matched-entry gate.
        # Ordinary/unattempted/completed rows cannot have recovery authority.
        # Do not read their dossiers again just to return "none".
        deep_recovery = (
            progressive_pass2.deep_recovery_state(
                binding,
                pass2_state_doc,
                deep_work_doc,
                dossier_record=progressive_pass2.canonical_dossier_loader(binding.get('appid')),
                current_binding=current_dossier_binding,
            )
            if (binding and deep_entry is not None
                and deep_entry.get('authoritative_completed') is not True
                and deep_entry.get('recovery_owned') is True)
            else 'none'
        )
        deep_outcome = None
        if lite_complete:
            deep_outcome = lite_entry['fit_status']
        elif not lite_active and deep_authoritative is not None:
            deep_outcome = 'fit' if deep_authoritative.get('outcome') == 'analyzed_fit' else 'not_fit'

        if lite_complete or (not lite_active and deep_authoritative is not None):
            effective_source = 'deep'
        elif (
            pass1_entry is not None
            and pass1_entry.get('outcome') in {'analyzed_fit', 'analyzed_not_fit'}
            and state.get('analysis_semantic_source') == 'progressive_pass1'
        ):
            effective_source = 'fast'
        else:
            effective_source = 'none'

        state['pass1_attempted'] = pass1_entry is not None
        state['pass2_attempted'] = (
            lite_entry is not None if lite_active
            else deep_entry is not None
        )
        state['_fast_last_write_at_utc'] = (
            _normalize_utc_timestamp(pass1_entry.get('accepted_at_utc'))
            if isinstance(pass1_entry, dict) else None
        )
        state['_deep_last_write_at_utc'] = (
            _normalize_utc_timestamp((lite_entry if lite_active else deep_entry).get('accepted_at_utc'))
            if isinstance(lite_entry if lite_active else deep_entry, dict) else None
        )
        if lite_active and not lite_complete:
            deep_stage = (
                'eligible_or_pending'
                if family_id in deep_ready_families or family_id in lite_ready_families
                else 'waiting_for_dossier'
            )
            deep_outcome = None
            effective_source = 'none'
        state['fast_stage_state'] = fast_stage_state
        state['fast_stage_outcome'] = fast_stage_outcome
        state['dossier_stage_state'] = dossier_stage
        state['deep_stage_state'] = deep_stage
        state['deep_stage_outcome'] = deep_outcome
        state['deep_recovery_state'] = deep_recovery
        state['effective_analysis_source'] = effective_source
        state['deep_authoritative_completed'] = authoritative_completed
        state['deep_first_pass_attempted'] = (
            lite_entry is not None if lite_active else deep_entry is not None
        )
        state['deep_history'] = history_projection
        state['_current_profile_version_at_utc'] = current_profile_version_date
        state['_deep_completed_profile_versions'] = sorted({
            (v.get('profile_version') or {}).get('content_version_id')
            or ('legacy-unverified:' + str((v.get('profile_version') or {}).get('pin_sha256') or 'unknown'))
            for v in progressive_deep_history.completed_versions(
                ((pass2_state_doc.get('entries') or {}).get(family_id))
            )
            if isinstance(v, dict) and
            all(str(v['result'].get(k) or '') == str(binding.get(k) or '') and str(binding.get(k) or '')
                for k in ('family_id', 'taste_subject_key', 'appid'))
        }) if binding else []
        state['fast_scope_eligible'] = bool(binding) and cache_state.get('analysis_semantic_source') != 'compatible_cache'
        state['deep_scope_eligible'] = bool(binding)

        if lite_complete and lite_entry['fit_status'] == 'fit':
            semantic_entry = deep_lite.semantic_taste_entry(lite_entry, lite_work)
        elif not lite_active and deep_authoritative is not None and deep_authoritative.get('outcome') == 'analyzed_fit':
            semantic_entry = progressive_pass2.semantic_taste_entry(deep_authoritative)
        elif state.get('analysis_state') == 'analyzed_fit' and state.get('analysis_semantic_source') == 'progressive_pass1':
            semantic_entry = progressive_pass1.semantic_taste_entry(pass1_entry)
        elif state.get('analysis_state') == 'analyzed_fit' and state.get('analysis_semantic_source') == 'compatible_cache':
            semantic_entry = canonical_entry
        else:
            semantic_entry = {}

        state['deep_lite'] = (
            {
                'positives': deepcopy(lite_entry['positives']),
                'negatives': deepcopy(lite_entry['negatives']),
                'nuances': deepcopy(lite_entry['nuances']),
                'placement_reason': lite_entry['placement_reason'],
                'fit_status': lite_entry['fit_status'],
                'fit_points': lite_entry['fit_points'],
                'item_id': lite_entry['item_id'],
                'dossier_content_sha256': lite_entry['dossier_content_sha256'],
            } if lite_complete else None
        )
        if lite_complete and lite_work.get('current_compatibility'):
            state['deep_lite']['current_compatibility'] = deepcopy(lite_work['current_compatibility'])
        state['deep_lite_fit_points'] = (
            lite_entry['fit_points'] if lite_complete and lite_entry['fit_status'] == 'fit'
            else None
        )
        index[family_id] = {
            **state,
            'taste_subject_key': taste_key,
            'taste_entry': semantic_entry,
            'last_accepted_publication': last_accepted,
            'projection': projection,
            'context': row,
            'pass1_scope_eligible': state['fast_scope_eligible'],
            'pass1_work_id': binding.get('work_id') if binding else None,
            'pass1_current_generation_id': generation['semantic_generation_id'] if binding else None,
        }
    return index


def build_lite_publication_index(context_rows=None, projection_doc=None, *, _verified_lite_source=None):
    """Status-only projection; exact same provisional evidence as full cards."""
    return build_state_index(context_rows, projection_doc, _lite_publication_only=True,
                             _verified_lite_source=_verified_lite_source)


def build_pass1_work_state_index(context_rows=None, projection_doc=None, taste_entries=None):
    return build_state_index(context_rows, projection_doc, taste_entries, _pass1_work_only=True)


def publication_state(state):
    """Project a card, without mutating strict current-generation state."""
    prior = state.get('last_accepted_publication')
    if not prior:
        return state
    if state.get('deep_authoritative_completed'):
        raise ValueError('historical publication cannot override current definitive result')
    fit = prior['fit_status'] == 'fit'
    analysis = 'analyzed_fit' if fit else 'analyzed_not_fit'
    result = dict(state)
    result.update({
        'current_analysis_state': state['analysis_state'],
        'current_effective_analysis_source': state['effective_analysis_source'],
        'analysis_state': analysis,
        'analysis_tier': STATE_TIER[analysis],
        'analysis_semantic_source': 'deep_lite_last_accepted',
        'effective_analysis_source': 'deep',
        'fit': ('strong' if prior['fit_points'] >= 42 else 'moderate') if fit else None,
        'semantic_generation_id': None,
        'analysis_resolution_pass': None,
        'deep_lite_publication': {
            'status': 'provisional_last_accepted',
            'refresh_pending': True,
            'accepted_at_utc': prior['accepted_at_utc'],
            'profile_semantic_sha256': prior['profile_semantic_sha256'],
            'profile_pin_sha256': prior['profile_pin_sha256'],
            'dossier_path': prior['dossier_path'],
            'dossier_content_sha256': prior['dossier_content_sha256'],
            'item_id': prior['item_id'],
            'acceptance_commit': prior['acceptance_commit'],
            'fit_status': prior['fit_status'],
        },
        'deep_lite': {k: deepcopy(prior[k]) for k in (
            'positives', 'negatives', 'nuances', 'placement_reason',
            'fit_status', 'fit_points', 'item_id', 'dossier_content_sha256',
        )},
        'deep_lite_fit_points': prior['fit_points'],
    })
    result['taste_entry'] = publication_taste_entry(result)
    return result


def publication_card_matches(game, strict_state):
    """Match independently selected accepted history; never trust card self-claims."""
    if not strict_state or not strict_state.get('last_accepted_publication'):
        return False
    expected = publication_state(strict_state)
    prior = strict_state['last_accepted_publication']
    return (
        prior.get('fit_status') == 'fit'
        and game.get('family_type') == 'base_game'
        and game.get('base_appids') == [prior['appid']]
        and game.get('analysis_semantic_source') == expected['analysis_semantic_source']
        and game.get('analysis_state') == expected['analysis_state']
        and game.get('analysis_tier') == expected['analysis_tier']
        and game.get('current_analysis_state') == expected['current_analysis_state']
        and game.get('current_effective_analysis_source') == expected['current_effective_analysis_source']
        and game.get('effective_analysis_source') == expected['effective_analysis_source']
        and game.get('deep_lite_publication') == expected['deep_lite_publication']
        and game.get('deep_lite') == expected['deep_lite']
        and game.get('deep_lite_fit_points') == expected['deep_lite_fit_points']
        and game.get('fit') == expected['fit']
        and game.get('analysis_resolution_pass') is None
        and game.get('analysis_semantic_generation_id') is None
        and bool(game.get('pass2_attempted')) == bool(strict_state.get('pass2_attempted'))
        and game.get('deep_stage_state') == strict_state.get('deep_stage_state')
        and game.get('deep_stage_outcome') == strict_state.get('deep_stage_outcome')
        and game.get('deep_stage_state') != 'completed'
    )


def publication_taste_entry(game):
    """Only original evidence; do not bind it to a new profile or generation."""
    if game.get('analysis_semantic_source') != 'deep_lite_last_accepted':
        return {}
    proof = game.get('deep_lite_publication') or {}
    lite = game.get('deep_lite') or {}
    if proof.get('status') != 'provisional_last_accepted' or lite.get('fit_status') != 'fit':
        return {}
    return {
        'semantic_source': 'deep_lite_last_accepted',
        'verdict': 'INCLUDE',
        'fit_level': game.get('fit'),
        'positive_evidence': deepcopy(lite['positives']),
        'negative_evidence': deepcopy(lite['negatives']),
        'deep_lite_positives': deepcopy(lite['positives']),
        'deep_lite_negatives': deepcopy(lite['negatives']),
        'deep_lite_nuances': deepcopy(lite['nuances']),
        'deep_lite_placement_reason': lite['placement_reason'],
        'deep_lite_item_id': proof['item_id'],
        'deep_lite_fit_points': lite['fit_points'],
        'dossier_content_sha256': proof['dossier_content_sha256'],
        'evaluated_at_utc': proof['accepted_at_utc'],
        'publication_provenance': deepcopy(proof),
    }


def selected_scenario(context, fit):
    if fit == 'strong':
        return context.get('deal_if_strong') or {}
    if fit == 'moderate':
        return context.get('deal_if_moderate') or {}
    return {}


def strip_unresolved_personalization(game):
    for field in UNRESOLVED_SEMANTIC_FIELDS:
        game.pop(field, None)
    game['decision'] = 'Ожидает персонального разбора'
    return game


def ranking_stage_from_state(state):
    analysis_state = state.get('analysis_state')
    if analysis_state == 'analyzed_fit':
        if state.get('effective_analysis_source') == 'deep':
            return 'deep_fit'
        if (
            state.get('effective_analysis_source') == 'fast'
            or state.get('analysis_semantic_source') == 'compatible_cache'
        ):
            return 'fast_fit'
        raise ValueError('analyzed_fit requires current Deep or provisional Fast/cache ranking authority')
    if analysis_state == 'analysis_incomplete':
        return 'analysis_incomplete'
    if analysis_state == 'not_analyzed':
        return 'not_analyzed'
    return None


def stamp_ranking_stage(game):
    stage = game.get('ranking_stage')
    if stage not in RANKING_STAGE_RANK:
        stage = ranking_stage_from_state(game)
    if stage is None:
        game.pop('ranking_stage', None)
        game.pop('ranking_stage_rank', None)
        return None
    game['ranking_stage'] = stage
    game['ranking_stage_rank'] = RANKING_STAGE_RANK[stage]
    return stage


def apply_state_fields(game, state):
    analysis_state = state['analysis_state']
    game['analysis_state'] = analysis_state
    game['analysis_tier'] = state['analysis_tier']
    issue = state.get('analysis_issue_code')
    if issue:
        game['analysis_issue_code'] = issue
    else:
        game.pop('analysis_issue_code', None)
    source = state.get('analysis_semantic_source')
    if source:
        game['analysis_semantic_source'] = source
    else:
        game.pop('analysis_semantic_source', None)
    generation = state.get('semantic_generation_id')
    if generation:
        game['analysis_semantic_generation_id'] = generation
    else:
        game.pop('analysis_semantic_generation_id', None)
    game['pass1_attempted'] = bool(state.get('pass1_attempted'))
    game['pass2_attempted'] = bool(state.get('pass2_attempted'))
    resolution_pass = state.get('analysis_resolution_pass')
    if resolution_pass:
        game['analysis_resolution_pass'] = resolution_pass
    else:
        game.pop('analysis_resolution_pass', None)

    game['deep_history'] = deepcopy(state.get('deep_history') or {})
    for field in ('current_analysis_state', 'current_effective_analysis_source', 'deep_lite_publication'):
        if state.get(field) is not None:
            game[field] = deepcopy(state[field])
        else:
            game.pop(field, None)
    if state.get('deep_lite') is not None:
        game['deep_lite'] = deepcopy(state['deep_lite'])
    else:
        game.pop('deep_lite', None)
    if state.get('deep_lite_fit_points') is not None:
        game['deep_lite_fit_points'] = state['deep_lite_fit_points']
    else:
        game.pop('deep_lite_fit_points', None)
    for field in (
        'fast_stage_state',
        'fast_stage_outcome',
        'dossier_stage_state',
        'deep_stage_state',
        'deep_stage_outcome',
        'deep_recovery_state',
        'effective_analysis_source',
    ):
        game[field] = state.get(field)

    stage = ranking_stage_from_state(state)
    if stage is not None:
        game['ranking_stage'] = stage
        game['ranking_stage_rank'] = RANKING_STAGE_RANK[stage]
    else:
        game.pop('ranking_stage', None)
        game.pop('ranking_stage_rank', None)

    if analysis_state != 'analyzed_fit':
        strip_unresolved_personalization(game)
    return game

def _ranking_stage_score(game):
    stage = game.get('ranking_stage')
    if stage in {'deep_fit', 'fast_fit'}:
        if stage == 'deep_fit' and game.get('analysis_semantic_source') in {'deep_lite', 'deep_lite_last_accepted'} and game.get('deep_lite_fit_points') is not None:
            # Use underlying ordinal fit for ordering; displayed totals stay at
            # one decimal. Purchase and wishlist contributions remain unchanged.
            components = (game.get('score_breakdown') or {}).get('personal_components') or []
            wishlist = next((float(c.get('points') or 0) for c in components if c.get('id') == 'wishlist'), 0.0)
            return float(game['deep_lite_fit_points']) + wishlist + float(game.get('purchase_score') or 0)
        return float(game.get('total_score') or 0)
    return float(game.get('deterministic_purchase_score') or 0)


def _ranking_title_key(game):
    return (str(game.get('title') or '').casefold(), str(game.get('id') or '').casefold())


def _default_ranking_key(game):
    return (
        int(game.get('ranking_stage_rank') or 99),
        -_ranking_stage_score(game),
        *_ranking_title_key(game),
    )


def _priority_factors(game):
    stage = game.get('ranking_stage')
    stage_labels = {
        'deep_fit': 'Глубокий разбор завершён',
        'fast_fit': 'Быстрый/предварительный разбор завершён',
        'analysis_incomplete': 'Разбор не завершён',
        'not_analyzed': 'Разбор ещё не выполнен',
    }
    score_label = 'Итоговый балл' if stage in {'deep_fit', 'fast_fit'} else 'Выгодность покупки'
    score = _ranking_stage_score(game)
    return [
        {
            'id': 'ranking_stage_asc',
            'label': 'Этап разбора',
            'value': stage_labels.get(stage, stage or 'неизвестно'),
            'sort_value': int(game.get('ranking_stage_rank') or 99),
        },
        {
            'id': 'stage_score_desc',
            'label': score_label,
            'value': f'{score:g}',
            'sort_value': -score,
        },
        {
            'id': 'title_asc',
            'label': 'Название (последний критерий)',
            'value': str(game.get('title') or ''),
            'sort_value': _ranking_title_key(game),
        },
    ]


def _priority_vs_next(current, next_game):
    if next_game is None:
        return None
    if current.get('ranking_stage_rank') != next_game.get('ranking_stage_rank'):
        explanation = (
            f'Этап «{current.get("ranking_stage")}» выше этапа «{next_game.get("ranking_stage")}»; '
            'баллы разных этапов напрямую не сравниваются.'
        )
        factor = 'ranking_stage_asc'
        label = 'Этап разбора'
        current_value = current.get('ranking_stage')
        next_value = next_game.get('ranking_stage')
    elif _ranking_stage_score(current) != _ranking_stage_score(next_game):
        explanation = (
            f'Внутри одного этапа выше итоговый показатель: '
            f'{_ranking_stage_score(current):g} против {_ranking_stage_score(next_game):g}.'
        )
        factor = 'stage_score_desc'
        label = 'Итоговый показатель этапа'
        current_value = _ranking_stage_score(current)
        next_value = _ranking_stage_score(next_game)
    else:
        explanation = 'Этап и итоговый показатель совпали; порядок определён названием/ID только для стабильности.'
        factor = 'title_asc'
        label = 'Название/ID (последний критерий)'
        current_value = str(current.get('title') or '')
        next_value = str(next_game.get('title') or '')
    return {
        'next_game_id': next_game.get('id'),
        'next_game_title': next_game.get('title'),
        'deciding_factor_id': factor,
        'deciding_factor_label': label,
        'current_value': current_value,
        'next_value': next_value,
        'explanation': explanation,
    }


LEGACY_PURCHASE_FIELDS = (
    'total_score', 'purchase_score', 'purchase_route', 'package_value_points',
    'deterministic_purchase_score', 'progressive_purchase_breakdown',
    'personalized_priority_rank', 'priority_rank', 'priority_factors',
    'priority_vs_next', 'savings_rub',
)
PERSONAL_BREAKDOWN_FIELDS = (
    'personal_score', 'personal_max', 'personal_label', 'personal_components', 'precision',
)


def remove_legacy_purchase_fields(game):
    """Retain accepted personal evidence; discard obsolete commercial score envelope."""
    for field in LEGACY_PURCHASE_FIELDS:
        game.pop(field, None)
    breakdown = game.get('score_breakdown')
    if isinstance(breakdown, dict):
        game['score_breakdown'] = {key: breakdown[key] for key in PERSONAL_BREAKDOWN_FIELDS if key in breakdown}
        if not game['score_breakdown']:
            game.pop('score_breakdown')
    return game


def prepare_personal_projection(items, now=None):
    """Prepare full eligible scope for V3 without calculating or sorting V2 purchase scores."""
    now = now or datetime.now(timezone.utc)
    policy = priority_ranking.load_final_policy()
    visible = [
        game for game in items
        if game.get('analysis_state') in {'analyzed_fit', 'analysis_incomplete', 'not_analyzed'}
    ]
    for game in visible:
        remove_legacy_purchase_fields(game)
        stage = stamp_ranking_stage(game)
        if stage in {'deep_fit', 'fast_fit'}:
            priority_ranking.stamp_personal_projection(game, policy, now)
        elif stage in {'analysis_incomplete', 'not_analyzed'}:
            strip_unresolved_personalization(game)
        else:
            raise ValueError(f'visible game missing canonical ranking stage: {game.get("id")}')
    return visible


def apply_legacy_purchase_order(items, now=None):
    """Non-public compatibility envelope for current legacy consumers.

    The caller has already prepared personal evidence. The redundant old
    per-stage sort is retired: only the historical cross-stage ordering is
    retained for its existing validators/lookup/review consumers.
    """
    now = now or datetime.now(timezone.utc)
    contract = load_contract()
    policy = priority_ranking.load_final_policy()
    deep_fit, fast_fit, unresolved = [], [], []
    for game in items:
        stage = game['ranking_stage']
        if stage in {'deep_fit', 'fast_fit'}:
            priority_ranking.stamp_legacy_purchase_diagnostics(game, policy)
            for field in ('personalized_priority_rank', 'priority_rank', 'priority_factors',
                          'priority_vs_next', 'deterministic_purchase_score'):
                game.pop(field, None)
            (deep_fit if stage == 'deep_fit' else fast_fit).append(game)
        elif stage in {'analysis_incomplete', 'not_analyzed'}:
            urgency_rank, urgency_code = priority_ranking.sale_expiry_urgency(game, now)
            purchase = priority_ranking.build_purchase_breakdown(game, policy)
            game['sale_expiry_urgency'] = urgency_code
            game['sale_expiry_urgency_rank'] = urgency_rank
            game['deterministic_purchase_score'] = purchase['purchase_score']
            game['purchase_route'] = purchase['purchase_route']
            game['purchase_score'] = purchase['purchase_score']
            game['progressive_purchase_breakdown'] = purchase
            strip_unresolved_personalization(game)
            unresolved.append(game)
        else:
            raise ValueError(f'unprepared compatibility row: {game.get("id")}')

    ordered = sorted(deep_fit + fast_fit + unresolved, key=_default_ranking_key)
    for index, game in enumerate(ordered, 1):
        game['priority_rank'] = index
        game['priority_factors'] = _priority_factors(game)
    for index, game in enumerate(ordered):
        next_game = ordered[index + 1] if index + 1 < len(ordered) else None
        game['priority_vs_next'] = _priority_vs_next(game, next_game)

    return ordered, list((contract.get('sorting') or {})['canonical_default_order'])


def apply_progressive_order(items, now=None):
    """Compatibility entry point for older partial producers and validators."""
    now = now or datetime.now(timezone.utc)
    return apply_legacy_purchase_order(prepare_personal_projection(items, now), now)



_DOSSIER_CLASSIFIED_STATES = {'accepted', 'failed_or_invalid_pending_recovery'}


def _normalize_utc_timestamp(value):
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    if text.endswith('Z'):
        text = text[:-1] + '+00:00'
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return None
    return parsed.astimezone(timezone.utc).replace(microsecond=0).isoformat()


def _dossier_group_states(doc):
    progress = (doc or {}).get('group_progress') or {}
    states = {}
    for entry in progress.get('groups') or []:
        if not isinstance(entry, dict):
            continue
        try:
            sequence = int(entry.get('sequence'))
        except (TypeError, ValueError):
            continue
        state = entry.get('state')
        if isinstance(state, str):
            states[sequence] = state
    return states


def _latest_dossier_transition_from_versions(current_doc, versions):
    """Return the latest durable current-snapshot accepted/failed group transition."""
    snapshot_id = (current_doc or {}).get('snapshot_id')
    if not snapshot_id:
        return None

    previous = {}
    latest = None
    for committed_at_utc, version in versions:
        if not isinstance(version, dict) or version.get('snapshot_id') != snapshot_id:
            continue
        current = _dossier_group_states(version)
        transitioned = any(
            state in _DOSSIER_CLASSIFIED_STATES and previous.get(sequence) != state
            for sequence, state in current.items()
        )
        if transitioned:
            normalized = _normalize_utc_timestamp(committed_at_utc)
            if normalized is not None:
                latest = normalized
        previous = current
    return latest


def _dossier_current_snapshot_history(current_doc, path=None):
    """Read only durable Git revisions belonging to the manifest's current snapshot."""
    snapshot_id = (current_doc or {}).get('snapshot_id')
    path = Path(path or progressive_pass2.DOSSIER_WORK)
    if not snapshot_id or path.is_absolute():
        return []

    rel = path.as_posix()
    try:
        log = subprocess.check_output(
            ['git', 'log', '--format=%H%x09%cI', '--', rel],
            cwd=ROOT,
            text=True,
            stderr=subprocess.DEVNULL,
        )
    except (OSError, subprocess.CalledProcessError):
        return []

    versions_newest_first = []
    found_current_snapshot = False
    for line in log.splitlines():
        if '\t' not in line:
            continue
        commit_sha, committed_at_utc = line.split('\t', 1)
        try:
            raw = subprocess.check_output(
                ['git', 'show', f'{commit_sha}:{rel}'],
                cwd=ROOT,
                text=True,
                stderr=subprocess.DEVNULL,
            )
            version = json.loads(raw)
        except (OSError, subprocess.CalledProcessError, json.JSONDecodeError):
            continue

        if version.get('snapshot_id') == snapshot_id:
            found_current_snapshot = True
            versions_newest_first.append((committed_at_utc, version))
        elif found_current_snapshot:
            break

    versions_newest_first.reverse()
    return versions_newest_first


def _dossier_last_write_at_utc(doc):
    versions = _dossier_current_snapshot_history(doc)
    return _latest_dossier_transition_from_versions(doc, versions)


def _translation_processing_metrics():
    try:
        doc = load_json(RUSSIAN_TRANSLATION_STATUS)
        scope_count = int(doc.get('scope_record_count'))
        published_untranslated = doc.get('untranslated_game_count')
        if published_untranslated is not None:
            untranslated = int(published_untranslated)
            if untranslated < 0 or untranslated > scope_count:
                raise ValueError('Russian untranslated-game count outside current scope')
        else:
            # Backward-compatible projection for the one legacy status shape that
            # predates untranslated_game_count. Only derive when every scope row
            # maps to one unique base app; otherwise fail observable rather than guess.
            unique_count = int(doc.get('unique_base_app_key_count'))
            if unique_count != scope_count:
                raise ValueError('legacy Russian status cannot derive game count safely')
            resolved_direct = int(doc.get('resolved_direct_ru_count') or 0)
            resolved_cache = int(doc.get('resolved_translation_cache_count') or 0)
            untranslated = scope_count - resolved_direct - resolved_cache
            if untranslated < 0:
                raise ValueError('Russian translation scope arithmetic underflow')
        diagnostic_count = int(doc.get('translation_diagnostic_count') or 0)
        if diagnostic_count < 0 or diagnostic_count > untranslated:
            raise ValueError('Russian translation diagnostic count outside untranslated scope')
        return {
            'translation_observability': 'available',
            'untranslated_game_count': untranslated,
            'translation_diagnostic_count': diagnostic_count,
            'last_translation_attempt_at_utc': _normalize_utc_timestamp(
                doc.get('last_translation_attempt_at_utc')
            ),
            'last_successful_translation_at_utc': _normalize_utc_timestamp(
                doc.get('last_successful_translation_at_utc')
            ),
        }
    except Exception as exc:
        return {
            'translation_observability': f'unavailable:{type(exc).__name__}',
            'untranslated_game_count': None,
            'translation_diagnostic_count': None,
            'last_translation_attempt_at_utc': None,
            'last_successful_translation_at_utc': None,
        }


def _dossier_processing_metrics():
    try:
        doc = progressive_pass2.load_json(progressive_pass2.DOSSIER_WORK)
        progress = doc.get('group_progress') or {}
        total = int(doc.get('eligible_scope_count'))
        prepared_required = int(doc.get('prepared_required_count'))
        if prepared_required > total:
            raise ValueError('Dossier required scope exceeds current eligible scope')
        already_current_accepted = total - prepared_required
        accepted = already_current_accepted + int(progress.get('accepted_dossier_count'))
        failed = int(progress.get('failed_dossier_count'))
        pending = int(progress.get('pending_dossier_count'))
        if total != accepted + failed + pending:
            raise ValueError('Dossier current-scope arithmetic mismatch')
        return {
            'dossier_observability': 'available',
            'dossier_last_write_at_utc': _dossier_last_write_at_utc(doc),
            'dossier_total_current_scope': total,
            'dossier_accepted_count': accepted,
            'dossier_pending_count': pending,
            'dossier_failed_or_recovery_count': failed,
            'dossier_normal_first_pass_complete': bool(progress.get('normal_first_pass_complete')),
            'dossier_all_accepted_or_recovered_complete': bool(progress.get('all_groups_accepted')),
        }
    except Exception as exc:
        return {
            'dossier_observability': f'unavailable:{type(exc).__name__}',
            'dossier_last_write_at_utc': None,
            'dossier_total_current_scope': None,
            'dossier_accepted_count': None,
            'dossier_pending_count': None,
            'dossier_failed_or_recovery_count': None,
            'dossier_normal_first_pass_complete': None,
            'dossier_all_accepted_or_recovered_complete': None,
        }


def build_processing_status(state_index, visible_items, business_excluded_family_ids=None):
    business_excluded = {str(x) for x in (business_excluded_family_ids or [])}
    counts = {
        'analyzed_fit': 0,
        'analyzed_not_fit': 0,
        'analysis_incomplete': 0,
        'not_analyzed': 0,
    }
    accepted_times = []
    provisional_fit = provisional_not_fit = 0

    fast_total = fast_attempted = fast_fit = fast_not_fit = 0
    fast_incomplete = fast_error = fast_skipped_deep = fast_remaining = 0
    fast_write_times = []
    deep_total = deep_first_pass_attempted = deep_authoritative = 0
    deep_write_times = []
    deep_fit = deep_not_fit = deep_incomplete = deep_waiting = deep_ready = 0
    historical_only = never_completed = 0
    per_profile_games = {}
    current_profile_version = None
    current_profile_version_date = None

    for family_id, state in state_index.items():
        if family_id in business_excluded:
            continue
        key = state['analysis_state']
        if key not in counts:
            raise ValueError(f'unknown analysis state: {key}')
        counts[key] += 1
        prior = state.get('last_accepted_publication')
        if prior:
            if prior['fit_status'] == 'fit':
                provisional_fit += 1
            else:
                provisional_not_fit += 1
        if state.get('evaluated_at_utc'):
            accepted_times.append(str(state['evaluated_at_utc']))

        if state.get('fast_scope_eligible'):
            fast_total += 1
            fast_written = _normalize_utc_timestamp(state.get('_fast_last_write_at_utc'))
            if fast_written is not None:
                fast_write_times.append(fast_written)
            fast_state = state.get('fast_stage_state')
            fast_outcome = state.get('fast_stage_outcome')
            if fast_state == 'completed':
                fast_attempted += 1
                if fast_outcome == 'fit':
                    fast_fit += 1
                elif fast_outcome == 'not_fit':
                    fast_not_fit += 1
                else:
                    raise ValueError('completed Fast stage missing fit/not_fit outcome')
            elif fast_state == 'incomplete':
                fast_attempted += 1
                fast_incomplete += 1
            elif fast_state == 'error':
                fast_attempted += 1
                fast_error += 1
            elif fast_state == 'not_started':
                if state.get('deep_authoritative_completed'):
                    fast_skipped_deep += 1
                else:
                    fast_remaining += 1
            else:
                raise ValueError(f'unknown Fast stage state: {fast_state!r}')

        if state.get('deep_scope_eligible'):
            deep_total += 1
            history_projection = state.get('deep_history') or {}
            version_name = history_projection.get('current_profile_content_version_id')
            if version_name:
                if current_profile_version is not None and current_profile_version != version_name:
                    raise ValueError('mixed current profile content versions in Deep scope')
                current_profile_version = version_name
            dated = history_projection.get('current_profile_version_at_utc')
            if dated is not None:
                if current_profile_version_date is not None and current_profile_version_date != dated:
                    raise ValueError('mixed current profile content-change dates')
                current_profile_version_date = dated
            for profile_version in set(state.get('_deep_completed_profile_versions') or []):
                per_profile_games[profile_version] = per_profile_games.get(profile_version, 0) + 1
            # Current authority includes exact accepted Deep Lite, which need
            # not have a historical V2 revision. Classify CURRENT first so the
            # current / historical-only / never-completed partition is disjoint.
            if not state.get('deep_authoritative_completed'):
                if history_projection.get('last_completed_revision_id') is None:
                    never_completed += 1
                else:
                    historical_only += 1
            deep_written = _normalize_utc_timestamp(state.get('_deep_last_write_at_utc'))
            if deep_written is not None:
                deep_write_times.append(deep_written)
            if state.get('deep_first_pass_attempted'):
                deep_first_pass_attempted += 1
            if state.get('deep_authoritative_completed'):
                deep_authoritative += 1
                if state.get('deep_stage_outcome') == 'fit':
                    deep_fit += 1
                elif state.get('deep_stage_outcome') == 'not_fit':
                    deep_not_fit += 1
                else:
                    raise ValueError('completed Deep stage missing fit/not_fit outcome')
            elif state.get('deep_first_pass_attempted'):
                deep_incomplete += 1

            deep_stage = state.get('deep_stage_state')
            recovery_state = state.get('deep_recovery_state')
            if deep_stage == 'waiting_for_dossier':
                deep_waiting += 1
            elif deep_stage == 'eligible_or_pending':
                deep_ready += 1
            elif recovery_state in {'recovery_eligible', 'recovery_pending'}:
                deep_ready += 1

    total = sum(counts.values())
    analyzed_success = counts['analyzed_fit'] + counts['analyzed_not_fit']
    normal_visible = counts['analyzed_fit'] + counts['analysis_incomplete'] + counts['not_analyzed'] - provisional_not_fit
    # A standalone current-status projection has no rendered-card list by design.
    # In that mode the canonical state itself is the denominator. Visual builders
    # still pass a concrete list and keep the existing strict visible-count check.
    actual_visible = normal_visible if visible_items is None else len(visible_items)
    if visible_items is not None and actual_visible != normal_visible:
        raise ValueError(
            f'progressive visible count mismatch: projected={normal_visible} actual={actual_visible}'
        )
    if total != analyzed_success + counts['analysis_incomplete'] + counts['not_analyzed']:
        raise ValueError('progressive total arithmetic mismatch')
    if fast_total != fast_attempted + fast_skipped_deep + fast_remaining:
        raise ValueError('Fast stage arithmetic mismatch')

    if deep_total != deep_authoritative + historical_only + never_completed:
        raise ValueError('Deep history/current partition mismatch')
    if sum(per_profile_games.values()) < 0:
        raise ValueError('invalid per-profile Deep counts')
    deep_normal_remaining = deep_total - deep_first_pass_attempted
    deep_authoritative_remaining = deep_total - deep_authoritative
    if deep_normal_remaining < 0 or deep_authoritative_remaining < 0:
        raise ValueError('Deep progress arithmetic underflow')

    translation = _translation_processing_metrics()
    dossier = _dossier_processing_metrics()
    pass2_work = progressive_pass2.load_json(progressive_pass2.WORK)
    legacy_reanalysis = deepcopy(
        ((pass2_work.get('scope') or {}).get('legacy_full_reanalysis')) or {
            'migration_id': None,
            'migration_authority_commit': None,
            'total_count': 0,
            'pending_count': 0,
            'submitted_count': 0,
            'accepted_count': 0,
            'accepted_completed_count': 0,
            'changed_result_count': 0,
            'unchanged_result_count': 0,
            'changed_fit_outcome_count': 0,
            'unchanged_fit_outcome_count': 0,
            'incomplete_count': 0,
            'confirmed_risk_count': 0,
            'caution_count': 0,
            'completed_no_relevant_negative_count': 0,
            'stale_or_missing_prior_count': 0,
            'last_accepted_at_utc': None,
            'complete': True,
        }
    )
    return {
        'schema_version': 3,
        'contract': 'PROGRESSIVE-PERSONALIZED-DEALS-V1',
        'phase': 'phase_b',
        'total_current_candidates': total,
        'analyzed_success_count': analyzed_success,
        'analyzed_fit_count': counts['analyzed_fit'],
        'analyzed_not_fit_count': counts['analyzed_not_fit'],
        'analysis_incomplete_count': counts['analysis_incomplete'],
        'not_analyzed_count': counts['not_analyzed'],
        'normal_visible_count': normal_visible,
        'publication_provisional_fit_count': provisional_fit,
        'publication_provisional_not_fit_count': provisional_not_fit,
        'last_accepted_analysis_at_utc': max(accepted_times) if accepted_times else None,
        'pass1_active': True,
        'pass1_total_scope': fast_attempted + fast_remaining,
        'pass1_attempted_count': fast_attempted,
        'pass1_remaining_count': fast_remaining,
        'pass2_implemented': True,
        'pass2_active': True,
        'semantic_queue_zero_required_for_publication': False,

        **translation,

        'fast_total_current_scope': fast_total,
        'fast_attempted_count': fast_attempted,
        'fast_completed_fit_count': fast_fit,
        'fast_completed_not_fit_count': fast_not_fit,
        'fast_incomplete_count': fast_incomplete,
        'fast_error_count': fast_error,
        'fast_skipped_due_to_authoritative_deep_count': fast_skipped_deep,
        'fast_remaining_count': fast_remaining,
        'fast_last_write_at_utc': max(fast_write_times) if fast_write_times else None,

        **dossier,

        'deep_total_current_coverage_target': deep_total,
        'deep_first_pass_attempted_count': deep_first_pass_attempted,
        'deep_authoritative_completed_count': deep_authoritative,
        'deep_completed_fit_count': deep_fit,
        'deep_completed_not_fit_count': deep_not_fit,
        'deep_incomplete_or_recovery_count': deep_incomplete,
        'deep_waiting_for_dossier_count': deep_waiting,
        'deep_ready_or_pending_count': deep_ready,
        'deep_normal_first_pass_remaining_count': deep_normal_remaining,
        'deep_remaining_until_all_authoritative_count': deep_authoritative_remaining,
        'deep_normal_first_pass_complete': deep_normal_remaining == 0,
        'deep_all_current_authoritative_complete': deep_authoritative_remaining == 0,
        'deep_last_write_at_utc': max(deep_write_times) if deep_write_times else None,
        'deep_legacy_full_reanalysis': legacy_reanalysis,
        'deep_completed_history_contract': progressive_deep_history.HISTORY_CONTRACT,
        'deep_current_profile_content_version_id': current_profile_version,
        'deep_current_profile_version_at_utc': current_profile_version_date,
        'deep_profile_version_unique_game_counts': dict(sorted(per_profile_games.items())),
        'deep_current_version_target': deep_total,
        'deep_current_version_completed_count': deep_authoritative,
        'deep_historical_only_not_current_compatible_count': historical_only,
        'deep_never_completed_count': never_completed,
        'deep_current_version_remaining_count': deep_total - deep_authoritative,

        'fast_stage_counts': {
            'total_current_scope': fast_total,
            'attempted': fast_attempted,
            'completed_fit': fast_fit,
            'completed_not_fit': fast_not_fit,
            'incomplete': fast_incomplete,
            'error': fast_error,
            'skipped_due_to_authoritative_deep': fast_skipped_deep,
            'remaining': fast_remaining,
            'last_write_at_utc': max(fast_write_times) if fast_write_times else None,
        },
        'dossier_stage_counts': {
            key: dossier[key]
            for key in (
                'dossier_observability',
                'dossier_total_current_scope',
                'dossier_accepted_count',
                'dossier_pending_count',
                'dossier_failed_or_recovery_count',
                'dossier_normal_first_pass_complete',
                'dossier_all_accepted_or_recovered_complete',
                'dossier_last_write_at_utc',
            )
        },
        'deep_stage_counts': {
            'total_current_coverage_target': deep_total,
            'first_pass_attempted': deep_first_pass_attempted,
            'authoritative_completed': deep_authoritative,
            'completed_fit': deep_fit,
            'completed_not_fit': deep_not_fit,
            'incomplete_or_recovery': deep_incomplete,
            'waiting_for_dossier': deep_waiting,
            'ready_or_pending': deep_ready,
            'normal_first_pass_remaining': deep_normal_remaining,
            'remaining_until_all_authoritative': deep_authoritative_remaining,
            'normal_first_pass_complete': deep_normal_remaining == 0,
            'all_current_authoritative_complete': deep_authoritative_remaining == 0,
            'last_write_at_utc': max(deep_write_times) if deep_write_times else None,
            'legacy_full_reanalysis': legacy_reanalysis,
        },
        'effective_result_counts': {
            'deep': sum(
                1 for fid, state in state_index.items()
                if fid not in business_excluded
                and state.get('effective_analysis_source') == 'deep'
            ),
            'fast': sum(
                1 for fid, state in state_index.items()
                if fid not in business_excluded
                and state.get('effective_analysis_source') == 'fast'
            ),
            'none': sum(
                1 for fid, state in state_index.items()
                if fid not in business_excluded
                and state.get('effective_analysis_source') == 'none'
            ),
        },
    }

def business_excluded_family_ids(state_index):
    excluded = set()
    for family_id, strict_state in state_index.items():
        state = publication_state(strict_state)
        if state.get('analysis_state') != 'analyzed_fit':
            continue
        scenario = selected_scenario(state.get('context') or {}, state.get('fit'))
        if scenario.get('disposition') != 'INCLUDE':
            excluded.add(str(family_id))
    return excluded


def stamp_processing_status(visual, state_index=None):
    state_index = state_index if state_index is not None else build_state_index()
    visible_items = visual.get('items') or []
    visible_ids = {str(game.get('id') or '') for game in visible_items}
    hard_excluded = business_excluded_family_ids(state_index)
    for family_id, state in state_index.items():
        if (publication_state(state).get('analysis_state') in VISIBLE_STATES
                and str(family_id) not in visible_ids):
            hard_excluded.add(str(family_id))

    status = build_processing_status(
        state_index,
        visible_items,
        business_excluded_family_ids=hard_excluded,
    )
    validate_processing_status(status)
    visual['processing_status'] = status
    visual['progressive_personalization'] = {
        'contract': 'PROGRESSIVE-PERSONALIZED-DEALS-V1',
        'phase': 'phase_b',
        'publication_status': 'current_deterministic_catalogue_with_independent_fast_dossier_deep_runtime',
        'semantic_queue_zero_required_for_publication': False,
        'pass1_active': True,
        'pass2_implemented': True,
        'pass2_active': True,
        'deep_runtime_adapted': True,
    }
    visual['status'] = 'complete'
    return status


def validate_processing_status(status):
    required = {
        'total_current_candidates', 'analyzed_success_count', 'analyzed_fit_count',
        'analyzed_not_fit_count', 'analysis_incomplete_count', 'not_analyzed_count',
        'normal_visible_count', 'pass1_total_scope', 'pass1_attempted_count',
        'pass1_remaining_count',
        'fast_total_current_scope', 'fast_attempted_count',
        'fast_completed_fit_count', 'fast_completed_not_fit_count',
        'fast_incomplete_count', 'fast_error_count',
        'fast_skipped_due_to_authoritative_deep_count', 'fast_remaining_count',
        'dossier_total_current_scope', 'dossier_accepted_count',
        'dossier_pending_count', 'dossier_failed_or_recovery_count',
        'dossier_normal_first_pass_complete', 'dossier_all_accepted_or_recovered_complete',
        'deep_total_current_coverage_target', 'deep_first_pass_attempted_count',
        'deep_current_version_target', 'deep_current_version_completed_count',
        'deep_historical_only_not_current_compatible_count',
        'deep_never_completed_count', 'deep_current_version_remaining_count',
        'deep_authoritative_completed_count', 'deep_completed_fit_count',
        'deep_completed_not_fit_count', 'deep_incomplete_or_recovery_count',
        'deep_waiting_for_dossier_count', 'deep_ready_or_pending_count',
        'deep_normal_first_pass_remaining_count',
        'deep_remaining_until_all_authoritative_count',
        'deep_normal_first_pass_complete', 'deep_all_current_authoritative_complete',
        'fast_last_write_at_utc', 'dossier_last_write_at_utc', 'deep_last_write_at_utc',
        'untranslated_game_count', 'translation_diagnostic_count',
        'last_translation_attempt_at_utc',
        'last_successful_translation_at_utc', 'deep_legacy_full_reanalysis',
    }
    if not required.issubset(status):
        raise ValueError('progressive processing status missing required counters')
    for key in (
        'fast_last_write_at_utc',
        'dossier_last_write_at_utc',
        'deep_last_write_at_utc',
        'last_translation_attempt_at_utc',
        'last_successful_translation_at_utc',
    ):
        value = status.get(key)
        if value is not None and _normalize_utc_timestamp(value) is None:
            raise ValueError(f'progressive processing status has invalid UTC timestamp: {key}')

    untranslated = status.get('untranslated_game_count')
    if untranslated is not None and int(untranslated) < 0:
        raise ValueError('Russian untranslated-game count must be nonnegative')

    total = int(status['total_current_candidates'])
    fit = int(status['analyzed_fit_count'])
    not_fit = int(status['analyzed_not_fit_count'])
    incomplete = int(status['analysis_incomplete_count'])
    untouched = int(status['not_analyzed_count'])
    analyzed = int(status['analyzed_success_count'])
    visible = int(status['normal_visible_count'])
    if total != fit + not_fit + incomplete + untouched:
        raise ValueError('total_current_candidates invariant failed')
    if analyzed != fit + not_fit:
        raise ValueError('analyzed_success_count invariant failed')
    provisional_not_fit = int(status.get('publication_provisional_not_fit_count') or 0)
    provisional_fit = int(status.get('publication_provisional_fit_count') or 0)
    if min(provisional_fit, provisional_not_fit) < 0 or provisional_fit + provisional_not_fit > incomplete + untouched:
        raise ValueError('provisional publication must remain in pending current scope')
    if visible != fit + incomplete + untouched - provisional_not_fit:
        raise ValueError('normal_visible_count invariant failed')

    pass1_total = int(status['pass1_total_scope'])
    pass1_attempted = int(status['pass1_attempted_count'])
    pass1_remaining = int(status['pass1_remaining_count'])
    if pass1_total != pass1_attempted + pass1_remaining:
        raise ValueError('PASS 1 scope invariant failed')

    fast_total = int(status['fast_total_current_scope'])
    fast_attempted = int(status['fast_attempted_count'])
    fast_skipped = int(status['fast_skipped_due_to_authoritative_deep_count'])
    fast_remaining = int(status['fast_remaining_count'])
    if fast_total != fast_attempted + fast_skipped + fast_remaining:
        raise ValueError('Fast scope invariant failed')
    if fast_attempted != (
        int(status['fast_completed_fit_count'])
        + int(status['fast_completed_not_fit_count'])
        + int(status['fast_incomplete_count'])
        + int(status['fast_error_count'])
    ):
        raise ValueError('Fast attempted-outcome invariant failed')

    dossier_total = status.get('dossier_total_current_scope')
    if dossier_total is not None:
        if int(dossier_total) != (
            int(status['dossier_accepted_count'])
            + int(status['dossier_pending_count'])
            + int(status['dossier_failed_or_recovery_count'])
        ):
            raise ValueError('Dossier scope invariant failed')

    deep_total = int(status['deep_total_current_coverage_target'])
    if deep_total != (
        int(status['deep_current_version_completed_count'])
        + int(status['deep_historical_only_not_current_compatible_count'])
        + int(status['deep_never_completed_count'])
    ) or deep_total != int(status['deep_current_version_target']):
        raise ValueError('Deep history partition invariant failed')
    if int(status['deep_current_version_remaining_count']) != (
        deep_total - int(status['deep_current_version_completed_count'])
    ):
        raise ValueError('Deep current version remaining invariant failed')
    date = status.get('deep_current_profile_version_at_utc')
    if date is not None and _normalize_utc_timestamp(date) is None:
        raise ValueError('Deep content version date must be Git-attested UTC or null')
    for name, count in (status.get('deep_profile_version_unique_game_counts') or {}).items():
        if not isinstance(name, str) or int(count) < 0 or int(count) > deep_total:
            raise ValueError('Deep per-profile unique games invariant failed')
    deep_first = int(status['deep_first_pass_attempted_count'])
    deep_authoritative = int(status['deep_authoritative_completed_count'])
    if deep_first + int(status['deep_normal_first_pass_remaining_count']) != deep_total:
        raise ValueError('Deep normal first-pass invariant failed')
    if deep_authoritative + int(status['deep_remaining_until_all_authoritative_count']) != deep_total:
        raise ValueError('Deep authoritative completion invariant failed')
    if deep_authoritative != (
        int(status['deep_completed_fit_count']) + int(status['deep_completed_not_fit_count'])
    ):
        raise ValueError('Deep completed-outcome invariant failed')
    if bool(status['deep_normal_first_pass_complete']) != (
        int(status['deep_normal_first_pass_remaining_count']) == 0
    ):
        raise ValueError('Deep normal first-pass completion flag mismatch')
    if bool(status['deep_all_current_authoritative_complete']) != (
        int(status['deep_remaining_until_all_authoritative_count']) == 0
    ):
        raise ValueError('Deep all-authoritative completion flag mismatch')

    migration = status.get('deep_legacy_full_reanalysis')
    if not isinstance(migration, dict):
        raise ValueError('Deep legacy reanalysis observability is missing')
    migration_total = int(migration.get('total_count') or 0)
    migration_pending = int(migration.get('pending_count') or 0)
    migration_accepted = int(migration.get('accepted_count') or 0)
    migration_stale = int(migration.get('stale_or_missing_prior_count') or 0)
    migration_completed = int(migration.get('accepted_completed_count') or 0)
    migration_incomplete = int(migration.get('incomplete_count') or 0)
    if migration_total != migration_pending + migration_accepted + migration_stale:
        raise ValueError('Deep legacy reanalysis scope invariant failed')
    if migration_accepted != migration_completed + migration_incomplete:
        raise ValueError('Deep legacy reanalysis accepted-outcome invariant failed')
    if migration_completed != (
        int(migration.get('changed_fit_outcome_count') or 0)
        + int(migration.get('unchanged_fit_outcome_count') or 0)
    ):
        raise ValueError('Deep legacy reanalysis verdict-change invariant failed')
    if migration_completed != (
        int(migration.get('changed_result_count') or 0)
        + int(migration.get('unchanged_result_count') or 0)
    ):
        raise ValueError('Deep legacy reanalysis result-change invariant failed')
    if bool(migration.get('complete')) != (migration_accepted == migration_total):
        raise ValueError('Deep legacy reanalysis completion flag mismatch')
    migration_last = migration.get('last_accepted_at_utc')
    if migration_last is not None and _normalize_utc_timestamp(migration_last) is None:
        raise ValueError('Deep legacy reanalysis last accepted timestamp is invalid')

    if (
        status.get('pass1_active') is not True
        or status.get('pass2_implemented') is not True
        or status.get('pass2_active') is not True
    ):
        raise ValueError('Fast/Deep implementation or activation flags invalid')
    return True


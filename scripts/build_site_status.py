#!/usr/bin/env python3
import argparse
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import deep_lite
from dossier_v3_canonical import read_only_git_snapshot
import progressive_pass1
import progressive_pass2
import progressive_personalization
import site_v3_statistics
import site_publication_resilience

ROOT = Path('.')
OUT = ROOT / 'data/production/site/current_status.json'
CONTRACT_PATH = ROOT / 'config/site_publication_resilience_contract.json'

SOURCE_PATHS = {
    'progressive_pass1_work_blob_sha': progressive_pass1.WORK,
    'progressive_pass1_state_blob_sha': progressive_pass1.STATE,
    'progressive_pass2_work_blob_sha': progressive_pass2.WORK,
    'progressive_pass2_state_blob_sha': progressive_pass2.STATE,
    'dossier_work_blob_sha': progressive_pass2.DOSSIER_WORK,
    'russian_description_status_blob_sha': progressive_personalization.RUSSIAN_TRANSLATION_STATUS,
    'publication_quarantine_blob_sha': site_publication_resilience.QUARANTINE_PATH,
    'progressive_personalization_contract_blob_sha': progressive_personalization.CONTRACT,
    'progressive_pass1_contract_blob_sha': progressive_pass1.CONTRACT,
    'progressive_pass2_contract_blob_sha': progressive_pass2.CONTRACT,
    'site_publication_resilience_contract_blob_sha': CONTRACT_PATH,
    'dossier_v3_contract_blob_sha': Path('config/dossier_v3_canonical_contract.json'),
}

FAST_SCOPE_FIELDS = (
    'fast_total_current_scope',
    'fast_attempted_count',
    'fast_completed_fit_count',
    'fast_completed_not_fit_count',
    'fast_incomplete_count',
    'fast_error_count',
    'fast_skipped_due_to_authoritative_deep_count',
    'fast_remaining_count',
)
DEEP_SCOPE_FIELDS = (
    'deep_total_current_coverage_target',
    'deep_first_pass_attempted_count',
    'deep_authoritative_completed_count',
    'deep_completed_fit_count',
    'deep_completed_not_fit_count',
    'deep_incomplete_or_recovery_count',
    'deep_waiting_for_dossier_count',
    'deep_ready_or_pending_count',
    'deep_normal_first_pass_remaining_count',
    'deep_remaining_until_all_authoritative_count',
    'deep_normal_first_pass_complete',
    'deep_all_current_authoritative_complete',
)


def utc_now():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def load_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def working_blob_sha(path):
    path = str(path)
    candidate = Path(path)
    if not candidate.is_file():
        raise RuntimeError(f'missing site-status source: {path}')
    return subprocess.check_output(['git', 'hash-object', path], text=True).strip()


def source_bindings():
    result = {key: working_blob_sha(path) for key, path in SOURCE_PATHS.items()}
    # Committed Git tree identities prevent a stale V3 count surviving a
    # store/receipt update. Neither directory may be read as a loose cache.
    if site_v3_statistics.v3.enabled('reader'):
        queue = site_v3_statistics.MANUAL_WORK
        result['dossier_v3_manual_work_blob_sha'] = working_blob_sha(queue) if queue.is_file() else None
        for key, path in (
            ('dossier_v3_store_tree_sha', 'data/cache/dossier_v3'),
            ('dossier_v3_receipt_tree_sha', 'data/control/dossier_v3/accepted'),
        ):
            result[key] = subprocess.check_output(
                ['git', 'rev-parse', 'HEAD:' + path], text=True
            ).strip()
    # The absent initial state is explicitly legal in Deep Lite's canonical
    # state() contract. Bind absence too, so the first acceptance invalidates
    # a previously published zero. Never silently omit a missing binding.
    result['deep_lite_contract_blob_sha'] = working_blob_sha(deep_lite.CONFIG)
    if deep_lite.contract()['active']:
        if (deep_lite.contract().get('sale_episode_policy') or {}).get('contract') == 'DEEP-LITE-SALE-EPISODE-V1':
            path = ROOT / 'data/production/pre_ai/store_snapshot.json'
            result['deep_lite_sale_store_snapshot_blob_sha'] = working_blob_sha(path) if path.is_file() else None
        for key, path in (
            ('deep_lite_state_blob_sha', deep_lite.STATE),
            ('deep_lite_work_blob_sha', deep_lite.WORK),
            ('deep_lite_ingest_report_blob_sha', ROOT / 'data/cache/deep_lite_ingest_report.json'),
            ('deep_lite_context_blob_sha', progressive_pass1.PROGRESSIVE_CONTEXT),
            ('deep_lite_taste_projection_blob_sha', progressive_pass1.TASTE_PROJECTION),
            ('deep_lite_taste_queue_blob_sha', progressive_pass1.TASTE_QUEUE),
        ):
            result[key] = working_blob_sha(path) if Path(path).is_file() else None
    return result


def _normalized_timestamp(value):
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip().replace('Z', '+00:00')
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return None
    return parsed.astimezone(timezone.utc).replace(microsecond=0).isoformat()


def _last_state_write(state_doc, generation_id):
    values = []
    for entry in (state_doc.get('entries') or {}).values():
        if not isinstance(entry, dict):
            continue
        if generation_id and entry.get('semantic_generation_id') != generation_id:
            continue
        accepted = _normalized_timestamp(entry.get('accepted_at_utc'))
        if accepted:
            values.append(accepted)
    return max(values) if values else None


def _copy_scope(scope, fields, label):
    result = {}
    for field in fields:
        if field not in scope:
            raise RuntimeError(f'{label} source scope missing {field}')
        result[field] = scope[field]
    return result


def validate_stage_status(status):
    required = {
        *FAST_SCOPE_FIELDS,
        *DEEP_SCOPE_FIELDS,
        'fast_last_write_at_utc',
        'dossier_observability',
        'dossier_last_write_at_utc',
        'dossier_total_current_scope',
        'dossier_accepted_count',
        'dossier_pending_count',
        'dossier_failed_or_recovery_count',
        'deep_last_write_at_utc',
        'translation_observability',
        'untranslated_game_count',
        'translation_diagnostic_count',
        'last_translation_attempt_at_utc',
        'last_successful_translation_at_utc',
        'site_quarantine_pending_count',
        'site_quarantine_category_counts',
        'site_status_generated_at_utc',
    }
    missing = sorted(required - set(status))
    if missing:
        raise RuntimeError(f'site status missing required fields: {missing}')

    fast_total = int(status['fast_total_current_scope'])
    fast_attempted = int(status['fast_attempted_count'])
    fast_skipped = int(status['fast_skipped_due_to_authoritative_deep_count'])
    fast_remaining = int(status['fast_remaining_count'])
    if fast_total != fast_attempted + fast_skipped + fast_remaining:
        raise RuntimeError('site status Fast current-scope arithmetic mismatch')
    if fast_attempted != (
        int(status['fast_completed_fit_count'])
        + int(status['fast_completed_not_fit_count'])
        + int(status['fast_incomplete_count'])
        + int(status['fast_error_count'])
    ):
        raise RuntimeError('site status Fast attempted-outcome arithmetic mismatch')

    dossier_total = int(status['dossier_total_current_scope'])
    if dossier_total != (
        int(status['dossier_accepted_count'])
        + int(status['dossier_pending_count'])
        + int(status['dossier_failed_or_recovery_count'])
    ):
        raise RuntimeError('site status Dossier arithmetic mismatch')

    deep_total = int(status['deep_total_current_coverage_target'])
    deep_first = int(status['deep_first_pass_attempted_count'])
    deep_authoritative = int(status['deep_authoritative_completed_count'])
    if deep_first + int(status['deep_normal_first_pass_remaining_count']) != deep_total:
        raise RuntimeError('site status Deep first-pass arithmetic mismatch')
    if deep_authoritative + int(status['deep_remaining_until_all_authoritative_count']) != deep_total:
        raise RuntimeError('site status Deep authoritative arithmetic mismatch')
    if deep_authoritative != (
        int(status['deep_completed_fit_count']) + int(status['deep_completed_not_fit_count'])
    ):
        raise RuntimeError('site status Deep completed-outcome arithmetic mismatch')
    if bool(status['deep_normal_first_pass_complete']) != (
        int(status['deep_normal_first_pass_remaining_count']) == 0
    ):
        raise RuntimeError('site status Deep first-pass completion mismatch')
    if bool(status['deep_all_current_authoritative_complete']) != (
        int(status['deep_remaining_until_all_authoritative_count']) == 0
    ):
        raise RuntimeError('site status Deep authoritative completion mismatch')

    if status.get('dossier_observability') != 'available':
        raise RuntimeError('Dossier statistics are not canonically observable')
    if status.get('translation_observability') != 'available':
        raise RuntimeError('Russian translation statistics are not canonically observable')
    untranslated = int(status['untranslated_game_count'])
    diagnostics = int(status['translation_diagnostic_count'])
    if untranslated < 0 or diagnostics < 0 or diagnostics > untranslated:
        raise RuntimeError('site status translation arithmetic mismatch')

    pending = int(status['site_quarantine_pending_count'])
    categories = status.get('site_quarantine_category_counts')
    if pending < 0 or not isinstance(categories, dict):
        raise RuntimeError('site status quarantine summary invalid')
    if sum(int(value) for value in categories.values()) != pending:
        raise RuntimeError('site status quarantine category arithmetic mismatch')

    for field in (
        'fast_last_write_at_utc',
        'dossier_last_write_at_utc',
        'deep_last_write_at_utc',
        'last_translation_attempt_at_utc',
        'last_successful_translation_at_utc',
        'site_quarantine_last_change_at_utc',
        'site_status_generated_at_utc',
    ):
        value = status.get(field)
        if value is not None and _normalized_timestamp(value) is None:
            raise RuntimeError(f'site status timestamp invalid: {field}')
    return status



def _unique_game_scope(rows, live):
    """Read-only identity census; never expand a representative offer AppID."""
    from taste_steam_review_dossier_web import (
        _resolve_queue_row_dossier_identities, classify_story_dlc_scope)
    ordinary, direct = set(), {}
    unresolved = excluded = 0
    for i, (family, row) in enumerate(rows.items()):
        story = classify_story_dlc_scope(row)
        if story is not None and not story['eligible']:
            excluded += 1
            continue
        resolved = _resolve_queue_row_dossier_identities(row, i)
        targets = resolved.get('rows') or []
        if resolved['status'] != 'resolved' or not targets or any(
                t['key'] != 'App_' + t['appid'] or not t['title']
                for t in targets):
            unresolved += 1
            continue
        ordinary.update(t['appid'] for t in targets)
        if (len(targets) == 1 and
                row.get('taste_subject_key') == targets[0]['key']):
            direct[family] = (targets[0]['appid'], targets[0]['title'])
    return ordinary | set(live), direct, unresolved, excluded


def _game_statistics(source, accepted, work, queue_current, eligible, idx, live):
    """Project current accepted evidence onto exact AppIDs, not offer units."""
    if not source.get('semantic_generation_id'):
        return {'state': 'unavailable'}
    generation, bindings, rows = progressive_pass1.current_bindings()
    if (not deep_lite._current_projection_source(source, generation)
            or len(bindings) != source['scope']['deep_total_current_coverage_target']):
        return {'state': 'unavailable'}
    scope, direct, unresolved, excluded = _unique_game_scope(rows, live)
    result = {'state': 'available', 'total_current_scope': len(scope),
              'unresolved_offer_count': unresolved, 'excluded_scope_count': excluded}

    def exact(item):
        appid = item.get('appid')
        if appid not in scope or item.get('taste_subject_key') != 'App_' + appid:
            return None
        family = item.get('family_id')
        semantic = item.get('semantic_input') or {}
        title = semantic.get('title') or item.get('title')
        if (direct.get(family) == (appid, title)
                and item.get('work_id') == bindings[family]['work_id']):
            return appid
        if (appid in live and family == 'game:' + appid
                and title == live[appid]['title']
                and (semantic.get('semantic_condition') or {}).get('base_appids') == [appid]):
            return appid
        return None

    outcomes, protected, retained, timestamps = {}, set(), set(), []
    for entry, item in accepted.values():
        appid = exact(item)
        if appid is None:
            continue
        outcome = entry['fit_status']
        if (entry.get('appid') != appid or outcome not in ('fit', 'not_fit', 'insufficient')
                or (appid in outcomes and outcomes[appid] != outcome)):
            return {**result, 'state': 'unavailable', 'reason': 'conflicting_game_acceptance'}
        outcomes[appid] = outcome
        timestamps.append(_normalized_timestamp(entry.get('accepted_at_utc')))
        profile_status = (item.get('current_compatibility') or {}).get('assessment_profile_status')
        if outcome != 'insufficient' and profile_status == 'current_for_sale':
            protected.add(appid)
        if outcome != 'insufficient' and profile_status in ('retained_bundle_history', 'retained_ordinary_history'):
            retained.add(appid)
    counts = {kind: sum(v == kind for v in outcomes.values())
              for kind in ('fit', 'not_fit', 'insufficient')}
    definitive = {a for a, v in outcomes.items() if v != 'insufficient'}
    remaining = scope - definitive
    unanalyzed = scope - outcomes.keys()
    ready = {a for row in work.get('items') or [] if (a := exact(row)) in unanalyzed}
    # Blocked rows retain only AppID, not family identity. Do not assign an
    # ambiguous offer-level block to an exact game.
    candidates = {}
    for item in eligible:
        candidates.setdefault(item.get('appid'), set()).add(exact(item))
    unknown = set()
    unknown_proved = queue_current
    for row in work.get('blocked') or []:
        if row.get('reason') != 'sale_episode_unknown':
            continue
        appid = row.get('appid')
        if appid not in remaining:
            continue
        if candidates.get(appid) != {appid}:
            unknown_proved = False
        else:
            unknown.add(appid)
    history = {}
    history_proved = idx is not None
    for value in (idx or {}).values():
        prior = value.get('last_accepted_publication') or {}
        appid, outcome = prior.get('appid'), prior.get('fit_status')
        if appid not in remaining:
            continue
        if outcome not in ('fit', 'not_fit') or (appid in history and history[appid] != outcome):
            history_proved = False
        else:
            history[appid] = outcome
    return {
        **result,
        'accepted_count': len(outcomes), 'completed_count': len(definitive),
        **{kind + '_count': n for kind, n in counts.items()},
        'remaining_count': len(remaining), 'not_analyzed_count': len(unanalyzed),
        'queue_current': queue_current, 'ready_count': len(ready) if queue_current else None,
        'sale_protected_count': len(protected),
        **({'retained_history_count': len(retained)} if retained else {}),
        'sale_unknown_count': len(unknown) if unknown_proved else None,
        'provisional_fit_count': sum(v == 'fit' for v in history.values()) if history_proved else None,
        'provisional_not_fit_count': sum(v == 'not_fit' for v in history.values()) if history_proved else None,
        'last_write_at_utc': max(timestamps, default=None),
    }


@read_only_git_snapshot
def build_deep_lite_metrics(source, at=None):
    """Project exact-current Lite acceptance, not archived PASS2 completions.

    A saved queue can lag a refreshed source snapshot; do not present its
    length as current work until the source and V3 backfill identities match.
    No external profile fetch or semantic calculation is performed here.
    """
    if not deep_lite.contract()['active']:
        return {'deep_lite_active': False}
    if source.get('contract') != 'PROGRESSIVE-PASS2-WORK-V1':
        raise RuntimeError('invalid canonical Deep Lite source work')
    total = (source.get('scope') or {}).get('deep_total_current_coverage_target')
    if type(total) is not int or total < 0:
        raise RuntimeError('invalid Deep Lite scope')
    # Private analysis scope is additive only for Lite metrics; ordinary
    # progressive family and commercial card totals retain their meaning.
    from bundle_member_analysis import live_members
    at = at or datetime.now(timezone.utc)
    live = live_members(source.get('analysis_bundle_members') or {}, at)
    if live:
        total += len((set(source.get('analysis_bundle_only_appids') or []) & set(live))
                     - set(source.get('analysis_bundle_offer_alias_appids') or []))
    state = deep_lite.state()
    accepted = deep_lite.accepted_current_index(source, state, at=at) if state['entries'] else {}
    by_family = {}
    for entry, item in accepted.values():
        family = item.get('family_id')
        if not family or family in by_family:
            raise RuntimeError('duplicate or missing current Deep Lite family')
        by_family[family] = entry
    counts = {kind: sum(e['fit_status'] == kind for e in by_family.values())
              for kind in ('fit', 'not_fit', 'insufficient')}
    accepted_count = sum(counts.values())
    if accepted_count != len(by_family) or accepted_count > total:
        raise RuntimeError('Deep Lite current acceptance outside scope')
    completed = counts['fit'] + counts['not_fit']
    timestamps = [_normalized_timestamp(e.get('accepted_at_utc')) for e in by_family.values()]
    if any(t is None for t in timestamps):
        raise RuntimeError('current Deep Lite acceptance timestamp invalid')

    work = deep_lite.load(deep_lite.WORK)
    queue_current = (
        work.get('contract') == deep_lite.WORK_CONTRACT
        and work.get('active') is True
        and work.get('source_work_sha256') == deep_lite.sha256(source)
    )
    if queue_current and deep_lite.refresh_policy_enabled(deep_lite.contract()):
        queue_current = work.get('refresh_policy_contract') == deep_lite.contract()['refresh_policy']['contract']
    if queue_current and (deep_lite.contract().get('sale_episode_policy') or {}).get('contract') == 'DEEP-LITE-SALE-EPISODE-V1':
        queue_current = work.get('sale_observation_sha256') == deep_lite.sha256(deep_lite.load(ROOT / 'data/production/pre_ai/store_snapshot.json'))
    backfill = []
    if queue_current:
        ids = {row['work_id'] for row in source.get('items') or []
               if row.get('work_mode') == 'normal_first_pass'}
        backfill = deep_lite._current_v3_backfill(source, ids, at)
        queue_current = work.get('eligible_backfill_sha256') == deep_lite.sha256([
            {'work_id': row['work_id'], 'dossier_sha': row['dossier_content_sha256']}
            for row in backfill
        ])
    ready = None
    if queue_current:
        families = {row.get('family_id') for row in work.get('items') or []}
        if (None in families or len(families) != len(work.get('items') or [])
                or families.intersection(by_family)
                or len(families) + accepted_count > total):
            queue_current = False
        else:
            ready = len(families)
    report = deep_lite.load(ROOT / 'data/cache/deep_lite_ingest_report.json')
    rejected = report.get('rejected')
    provisional = None
    idx = None
    if deep_lite.contract().get('publication_authority', {}).get('enabled'):
        idx = progressive_personalization.build_lite_publication_index(
            _verified_lite_source=(source, accepted))
        provisional = {kind: sum((v.get('last_accepted_publication') or {}).get('fit_status') == kind for v in idx.values()) for kind in ('fit', 'not_fit')}
    sale_metrics = {}
    if (deep_lite.contract().get('sale_episode_policy') or {}).get('contract') == 'DEEP-LITE-SALE-EPISODE-V1':
        sale_metrics = {
            'deep_lite_sale_protected_count': sum(
                (item.get('current_compatibility') or {}).get('assessment_profile_status') == 'current_for_sale'
                for _, item in accepted.values()),
            'deep_lite_sale_unknown_count': sum(row.get('reason') == 'sale_episode_unknown'
                for row in work.get('blocked') or []) if queue_current else None,
        }
    return {
        **sale_metrics,
        'deep_lite_game_statistics': _game_statistics(
            source, accepted, work, queue_current,
            list(source.get('items') or []) + backfill, idx, live),
        'deep_lite_provisional_fit_count': provisional['fit'] if provisional is not None else None,
        'deep_lite_provisional_not_fit_count': provisional['not_fit'] if provisional is not None else None,
        'deep_lite_active': True,
        'deep_lite_total_current_scope': total,
        'deep_lite_accepted_count': accepted_count,
        'deep_lite_completed_count': completed,
        'deep_lite_fit_count': counts['fit'],
        'deep_lite_not_fit_count': counts['not_fit'],
        'deep_lite_insufficient_count': counts['insufficient'],
        'deep_lite_remaining_count': total - completed,
        'deep_lite_not_analyzed_count': total - accepted_count,
        'deep_lite_queue_current': bool(queue_current),
        'deep_lite_ready_count': ready,
        'deep_lite_last_write_at_utc': max(timestamps, default=None),
        'deep_lite_last_intake_rejected_count': len(rejected) if isinstance(rejected, list) else None,
        'deep_lite_last_intake_stale_batch': any(
            isinstance(row, dict) and row.get('reason') == 'invalid or stale manual batch'
            for row in rejected
        ) if isinstance(rejected, list) else None,
    }


def build_processing_status(generated_at):
    pass1_work = load_json(progressive_pass1.WORK)
    pass2_work = load_json(progressive_pass2.WORK)
    pass1_scope = pass1_work.get('scope') or {}
    pass2_scope = pass2_work.get('scope') or {}

    status = {}
    status.update(_copy_scope(pass1_scope, FAST_SCOPE_FIELDS, 'Fast'))
    status['fast_last_write_at_utc'] = _last_state_write(
        progressive_pass1.load_json(progressive_pass1.STATE),
        pass1_work.get('semantic_generation_id'),
    )

    dossier = progressive_personalization._dossier_processing_metrics()
    status.update(dossier)
    # V3 is a distinct, immutable, snapshot-bound accepted store. Do not mix
    # its completions into the legacy V2 group-progress counter or Deep claims.
    from time import perf_counter
    started = perf_counter()
    status.update(site_v3_statistics.build(
        ROOT.resolve(), now=datetime.fromisoformat(generated_at.replace('Z', '+00:00')),
        reuse_archived_writer_receipts=True))
    print(f"SITE_STATUS_V3_CENSUS_SECONDS={perf_counter()-started:.3f}", flush=True)
    started = perf_counter()
    status.update(build_deep_lite_metrics(pass2_work, at=datetime.fromisoformat(generated_at.replace('Z', '+00:00'))))
    print(f"SITE_STATUS_LITE_SECONDS={perf_counter()-started:.3f}", flush=True)
    if status.get('deep_lite_active'):
        print('SITE_STATUS_UNIQUE_GAME_STATISTICS=' + json.dumps(
            status.get('deep_lite_game_statistics'), sort_keys=True), flush=True)

    status.update(_copy_scope(pass2_scope, DEEP_SCOPE_FIELDS, 'Deep'))
    # The current Deep history scope is already projected by the canonical
    # GitHub-owned PASS 2 work producer. It is broader than the top-100 feed.
    if pass2_scope.get('deep_history_contract') == 'PROGRESSIVE-DEEP-COMPLETED-HISTORY-V1':
        status['deep_completed_history_contract'] = pass2_scope['deep_history_contract']
        for field in (
            'deep_profile_version_unique_game_counts',
            'deep_current_profile_content_version_id',
            'deep_current_version_target',
            'deep_current_version_completed_count',
            'deep_historical_only_not_current_compatible_count',
            'deep_never_completed_count',
            'deep_current_version_remaining_count',
        ):
            if field not in pass2_scope:
                raise RuntimeError('missing current Deep history scope field: ' + field)
            status[field] = pass2_scope[field]
        status['deep_current_profile_version_at_utc'] = pass2_scope.get(
            'deep_current_profile_version_at_utc'
        )
        if (status['deep_current_version_completed_count']
                + status['deep_historical_only_not_current_compatible_count']
                + status['deep_never_completed_count']
                != status['deep_current_version_target']):
            raise RuntimeError('Deep history current-scope partition mismatch')
    status['deep_last_write_at_utc'] = _last_state_write(
        progressive_pass2.load_state(),
        pass2_work.get('semantic_generation_id'),
    )
    status['deep_legacy_full_reanalysis'] = pass2_scope.get('legacy_full_reanalysis') or {}

    translation = progressive_personalization._translation_processing_metrics()
    status.update(translation)

    quarantine = site_publication_resilience.load_quarantine()
    qsummary = site_publication_resilience.active_summary(quarantine)
    status.update({
        'site_quarantine_pending_count': qsummary['pending_count'],
        'site_quarantine_category_counts': qsummary['category_counts'],
        'site_quarantine_last_change_at_utc': qsummary['last_change_at_utc'],
        'site_status_generated_at_utc': generated_at,
    })
    return validate_stage_status(status)


def build_document(generated_at_utc=None):
    contract = load_json(CONTRACT_PATH)
    if contract.get('contract') != 'SITE-PUBLICATION-RESILIENCE-V1' or contract.get('status') != 'canonical':
        raise RuntimeError('site publication resilience contract is not canonical')

    generated_at = generated_at_utc or utc_now()
    processing_status = build_processing_status(generated_at)
    return {
        'schema_version': 1,
        'contract': 'SITE-CURRENT-STATUS-V1',
        'generated_at_utc': generated_at,
        'source_snapshot_parent_commit_sha': subprocess.check_output(
            ['git', 'rev-parse', 'HEAD'], text=True
        ).strip(),
        'source_bindings': source_bindings(),
        'processing_status': processing_status,
        'publication_quarantine': {
            'pending_count': processing_status['site_quarantine_pending_count'],
            'category_counts': processing_status['site_quarantine_category_counts'],
            'last_change_at_utc': processing_status['site_quarantine_last_change_at_utc'],
        },
    }


def _require_scope_match(status, scope, fields, label):
    for field in fields:
        if field not in scope:
            raise RuntimeError(f'{label} source scope missing {field}')
        if status.get(field) != scope.get(field):
            raise RuntimeError(
                f'{label} statistics mismatch for {field}: '
                f'status={status.get(field)!r} source={scope.get(field)!r}'
            )


def validate_document(doc, *, require_current_bindings=False, _locally_built=False):
    if not isinstance(doc, dict):
        raise RuntimeError('site current status must be an object')
    if doc.get('schema_version') != 1 or doc.get('contract') != 'SITE-CURRENT-STATUS-V1':
        raise RuntimeError('site current status contract mismatch')
    if not doc.get('generated_at_utc'):
        raise RuntimeError('site current status generated_at_utc missing')

    status = doc.get('processing_status')
    if not isinstance(status, dict):
        raise RuntimeError('site current status processing_status missing')
    validate_stage_status(status)

    pass1_scope = (load_json(progressive_pass1.WORK).get('scope') or {})
    pass2_scope = (load_json(progressive_pass2.WORK).get('scope') or {})
    _require_scope_match(status, pass1_scope, FAST_SCOPE_FIELDS, 'Fast')
    _require_scope_match(status, pass2_scope, DEEP_SCOPE_FIELDS, 'Deep')
    if status.get('deep_completed_history_contract') == 'PROGRESSIVE-DEEP-COMPLETED-HISTORY-V1':
        for field in (
            'deep_profile_version_unique_game_counts',
            'deep_current_profile_content_version_id',
            'deep_current_version_target',
            'deep_current_version_completed_count',
            'deep_historical_only_not_current_compatible_count',
            'deep_never_completed_count',
            'deep_current_version_remaining_count',
        ):
            if status.get(field) != pass2_scope.get(field):
                raise RuntimeError('site Deep history does not match canonical current work: ' + field)

    if status.get('dossier_v3_observability') == 'available':
        total = status.get('dossier_v3_current_total')
        accepted = status.get('dossier_v3_current_accepted_count')
        pending = status.get('dossier_v3_current_pending_count')
        previous = status.get('dossier_v3_other_snapshots_accepted_count')
        all_snapshots = status.get('dossier_v3_all_snapshots_accepted_count')
        if any(type(x) is not int or x < 0 for x in
               (total, accepted, pending, previous, all_snapshots)):
            raise RuntimeError('V3 current site statistics invalid')
        if accepted + pending != total or accepted + previous != all_snapshots:
            raise RuntimeError('V3 current site statistics arithmetic mismatch')
        # Legacy sealed statuses have neither daily field. New projections
        # bind a distinct all-snapshot count and exact current-snapshot count.
        if ('dossier_v3_today_accepted_count' in status or
                'dossier_v3_current_snapshot_today_accepted_count' in status):
            daily = status.get('dossier_v3_today_accepted_count')
            current_daily = status.get('dossier_v3_current_snapshot_today_accepted_count')
            if (type(daily) is not int or type(current_daily) is not int
                    or not 0 <= current_daily <= accepted
                    or not current_daily <= daily <= all_snapshots):
                raise RuntimeError('V3 daily site statistics invalid')
            progress = status.get('dossier_v3_queue_progress')
            if isinstance(progress, dict) and progress.get('state') in ('available', 'partial'):
                reuse = progress.get('same_day_reuse', 0)
                if (type(reuse) is not int or reuse < 0
                        or progress.get('today') != current_daily + reuse
                        or current_daily + reuse > daily):
                    raise RuntimeError('V3 daily queue statistics arithmetic mismatch')
        if status.get('dossier_v3_current_snapshot_id') != load_json(
            progressive_pass2.DOSSIER_WORK
        ).get('snapshot_id'):
            raise RuntimeError('V3 statistics use a different manifest snapshot')

    quarantine = doc.get('publication_quarantine')
    if not isinstance(quarantine, dict):
        raise RuntimeError('site current status quarantine summary missing')
    if int(quarantine.get('pending_count') or 0) != int(status.get('site_quarantine_pending_count') or 0):
        raise RuntimeError('site current status quarantine count mismatch')
    if (quarantine.get('category_counts') or {}) != (status.get('site_quarantine_category_counts') or {}):
        raise RuntimeError('site current status quarantine category mismatch')

    if require_current_bindings:
        if status.get('dossier_v3_observability') == 'available':
            progress = status.get('dossier_v3_queue_progress')
            if not isinstance(progress, dict):
                raise RuntimeError('V3 queue progress missing')
            manifest = load_json(progressive_pass2.DOSSIER_WORK)
            expected = site_v3_statistics.read_manual_progress(
                ROOT.resolve(), snapshot=manifest['snapshot_id'],
                required_count=len(manifest['prepared_required_items']),
                accepted_count=status['dossier_v3_current_accepted_count'],
                accepted_today=status.get('dossier_v3_current_snapshot_today_accepted_count',
                                          progress.get('today', 0)),
                same_day_reuse=progress.get('same_day_reuse', 0))
            if progress != expected and progress != {'state': 'unavailable'}:
                raise RuntimeError('V3 queue progress does not match bound queue')
        if _locally_built:
            validate_lite_arithmetic(status)
        else:
            lite = build_deep_lite_metrics(load_json(progressive_pass2.WORK), at=datetime.fromisoformat(doc['generated_at_utc'].replace('Z', '+00:00')))
            if any(key not in status or status[key] != value for key, value in lite.items()):
                raise RuntimeError('Deep Lite statistics do not match exact current sources')
        current = source_bindings()
        published = doc.get('source_bindings') or {}
        mismatches = {
            key: {'published': published.get(key), 'current': value}
            for key, value in current.items()
            if key not in published or published.get(key) != value
        }
        if mismatches:
            raise RuntimeError(
                'site current status source binding mismatch: '
                + json.dumps(mismatches, ensure_ascii=False, separators=(',', ':'))
            )
        current_q = site_publication_resilience.active_summary()
        if int(quarantine.get('pending_count') or 0) != int(current_q.get('pending_count') or 0):
            raise RuntimeError('site current status quarantine summary is stale')
        if (quarantine.get('category_counts') or {}) != (current_q.get('category_counts') or {}):
            raise RuntimeError('site current status quarantine categories are stale')
    return doc


def validate_lite_arithmetic(status):
    if status.get('deep_lite_active') is not deep_lite.contract()['active']:
        raise RuntimeError('Deep Lite active status mismatch')
    if not status['deep_lite_active']:
        return
    keys = ('total_current_scope', 'accepted_count', 'completed_count', 'fit_count',
            'not_fit_count', 'insufficient_count', 'remaining_count', 'not_analyzed_count')
    values = [status.get('deep_lite_' + key) for key in keys]
    if any(type(x) is not int or x < 0 for x in values):
        raise RuntimeError('Deep Lite count missing or invalid')
    total, accepted, completed, fit, not_fit, insufficient, remaining, unanalyzed = values
    if (accepted != fit + not_fit + insufficient or completed != fit + not_fit
            or remaining != total - completed or unanalyzed != total - accepted):
        raise RuntimeError('Deep Lite statistics arithmetic mismatch')
    game = status.get('deep_lite_game_statistics')
    if game is not None:
        if not isinstance(game, dict) or game.get('state') not in ('available', 'unavailable'):
            raise RuntimeError('Deep Lite game statistics state invalid')
        if game['state'] == 'available':
            if any(type(game.get(k)) is not int or game[k] < 0 for k in keys):
                raise RuntimeError('Deep Lite game statistics count invalid')
            t, a, c, f, n, i, r, u = (game[k] for k in keys)
            if a != f+n+i or c != f+n or r != t-c or u != t-a:
                raise RuntimeError('Deep Lite game statistics arithmetic mismatch')
            for k, bound in (('ready_count', u), ('sale_protected_count', c),
                             ('sale_unknown_count', r), ('retained_history_count', c), ('provisional_fit_count', r),
                             ('provisional_not_fit_count', r)):
                v = game.get(k)
                if v is not None and (type(v) is not int or not 0 <= v <= bound):
                    raise RuntimeError('Deep Lite game subset arithmetic mismatch')
            game_queue = game.get('queue_current')
            game_ready = game.get('ready_count')
            if type(game_queue) is not bool or (game_queue and type(game_ready) is not int) or (not game_queue and game_ready is not None):
                raise RuntimeError('Deep Lite game queue is stale')
            pfit, pnot = game.get('provisional_fit_count'), game.get('provisional_not_fit_count')
            if (pfit is None) != (pnot is None) or (pfit is not None and pfit+pnot > r):
                raise RuntimeError('Deep Lite game provisional arithmetic mismatch')
    ready = status.get('deep_lite_ready_count')
    current = status.get('deep_lite_queue_current')
    if type(current) is not bool or (current and (type(ready) is not int or not 0 <= ready <= unanalyzed)) or (not current and ready is not None):
        raise RuntimeError('Deep Lite queue statistics arithmetic mismatch')


@read_only_git_snapshot
def write_current():
    # One calculation on a pinned checkout, with independent arithmetic and bindings.
    before = source_bindings()
    head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
    doc = build_document()
    if doc['source_bindings'] != before or doc['source_snapshot_parent_commit_sha'] != head:
        raise RuntimeError('site status sources changed during calculation')
    validate_document(doc, require_current_bindings=True, _locally_built=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(
        'SITE_STATUS=BUILT '
        f"generated={doc['generated_at_utc']} "
        f"deep_completed={doc['processing_status'].get('deep_authoritative_completed_count')} "
        f"quarantine={doc['publication_quarantine'].get('pending_count')}"
    )
    return doc


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--validate-current', metavar='PATH')
    args = parser.parse_args()
    if args.validate_current:
        doc = load_json(args.validate_current)
        validate_document(doc, require_current_bindings=True)
        print(
            'SITE_STATUS=VALID_CURRENT '
            f"generated={doc.get('generated_at_utc')} "
            f"deep_completed={(doc.get('processing_status') or {}).get('deep_authoritative_completed_count')}"
        )
        return
    write_current()


if __name__ == '__main__':
    main()

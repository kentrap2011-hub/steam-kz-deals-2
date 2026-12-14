import hashlib
import json
import re
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path

import progressive_pass1
from progressive_commercial_language import score_explanation_hit
import progressive_deep_history
import progressive_work_authority
from taste_cache_common import validate_taste_factors
from taste_negative_contract import NEGATIVE_FINDING_CATALOG


ROOT = Path('.')
CONTRACT = ROOT / 'config/progressive_pass2_contract.json'
STATE = ROOT / 'data/cache/progressive_pass2_state.json'
WORK = ROOT / 'data/production/pre_ai/progressive_pass2_work.json'
DOSSIER_STORE = ROOT / 'data/cache/taste_steam_review_dossiers'
DOSSIER_WORKER_INDEX = ROOT / 'data/production/pre_ai/taste_steam_review_dossier_worker_index.json'
DOSSIER_WORK = ROOT / 'data/production/pre_ai/taste_steam_review_dossier_work.json'
CANONICAL_EXECUTION_RECEIPTS = ROOT / 'data/cache/progressive_pass2_execution_receipts'
LEGACY_REANALYSIS_MANIFEST = ROOT / 'data/control/progressive_pass2_legacy_full_reanalysis_manifest.json'
LEGACY_REANALYSIS_MODE = 'legacy_full_reanalysis'
LEGACY_REANALYSIS_CONTRACT = 'PROGRESSIVE-PASS2-LEGACY-FULL-REANALYSIS-MANIFEST-V1'
SCORE_EXPLAINABILITY_MANIFEST = ROOT / 'data/control/progressive_pass2_score_explainability_migration_manifest.json'
SCORE_EXPLAINABILITY_MODE = 'score_explainability_migration'
SCORE_EXPLAINABILITY_MIGRATION_CONTRACT = 'PROGRESSIVE-PASS2-SCORE-EXPLAINABILITY-MIGRATION-V1'
SCORE_EVIDENCE_CONTRACT = {
    'schema_version': 1,
    'contract': 'DEEP-SCORE-EVIDENCE-V1',
    'required': True,
}
SCORE_FACTOR_IDS = (
    'gameplay_mastery',
    'development_variety',
    'structure_pacing_direction',
    'identity_hooks',
    'breadth_of_match',
)
SCORE_EFFECTS = {'supports', 'lowers', 'qualifies'}
GENERIC_SCORE_EXPLANATION_TEXT = {
    'отличная игра',
    'хорошая игра',
    'хороший файтинг',
    'подходит тебе',
    'great game',
    'good game',
    'great fighting game',
    'good fighting game',
}

STATE_SCHEMA_VERSION = 2
STATE_CONTRACT = 'PROGRESSIVE-PASS2-STATE-V2'
WORK_MODES = {'normal_first_pass', 'recovery', LEGACY_REANALYSIS_MODE, SCORE_EXPLAINABILITY_MODE}
FIT_LEVELS = {'strong', 'moderate'}
CONFIDENCE = {'medium', 'high'}
NOT_FIT_BASES = {'completed_below_threshold', 'confirmed_personal_negative'}
INCOMPLETE_CODES = {
    'insufficient_evidence',
    'evidence_unavailable',
    'worker_failure',
    'base_support_unresolved',
    'terminal_execution_failure',
}
TERMINAL_REASONS = set(INCOMPLETE_CODES)
OUTCOMES = {'analyzed_fit', 'analyzed_not_fit', 'analysis_incomplete'}
AUTHORITATIVE_OUTCOMES = {'analyzed_fit', 'analyzed_not_fit'}
RECOVERY_REASONS = {
    'materially_changed_canonically_accepted_dossier_or_evidence',
    'corrected_runtime_or_validation_defect_material_to_the_prior_failure',
    'explicit_canonical_github_recovery_action_with_recorded_reason',
}
SEMANTIC_CONTRACT_FAILURE_ATTEMPT_SOURCE = 'github_derived_semantic_contract_failure'
PASS1_IDENTITY_FIELDS = progressive_pass1.IDENTITY_FIELDS
IMMUTABLE_RESULT_FIELDS = PASS1_IDENTITY_FIELDS + (
    'dossier_content_sha256',
    'authorization_id',
    'work_mode',
    'recovery_authorization_id',
    'recovery_reason',
)


def load_json(path):
    path = Path(path)
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding='utf-8'))


def canonical_sha256(value):
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode('utf-8')
    return hashlib.sha256(raw).hexdigest()


def load_legacy_reanalysis_manifest(path=LEGACY_REANALYSIS_MANIFEST):
    manifest = load_json(path)
    if not manifest:
        return {}
    if manifest.get('schema_version') != 1 or manifest.get('contract') != LEGACY_REANALYSIS_CONTRACT:
        raise ValueError('legacy Deep reanalysis manifest contract mismatch')
    if manifest.get('status') != 'prepared' or manifest.get('one_off') is not True:
        raise ValueError('legacy Deep reanalysis manifest is not prepared one-off work')
    migration_id = manifest.get('migration_id')
    authority = str(manifest.get('migration_authority_commit') or '').lower()
    frozen_at = parse_utc(manifest.get('migration_frozen_at_utc'))
    if not isinstance(migration_id, str) or not migration_id:
        raise ValueError('legacy Deep reanalysis migration_id is missing')
    if not re.fullmatch(r'[0-9a-f]{40}', authority):
        raise ValueError('legacy Deep reanalysis authority commit is invalid')
    if frozen_at is None:
        raise ValueError('legacy Deep reanalysis frozen time is invalid')
    targets = manifest.get('targets')
    scope = manifest.get('scope') or {}
    if not isinstance(targets, list) or int(scope.get('target_count') or -1) != len(targets):
        raise ValueError('legacy Deep reanalysis target count mismatch')
    seen_ids = set()
    seen_families = set()
    for sequence, target in enumerate(targets, 1):
        if not isinstance(target, dict) or target.get('sequence') != sequence:
            raise ValueError('legacy Deep reanalysis target order is invalid')
        target_id = target.get('target_id')
        family_id = target.get('family_id')
        if not isinstance(target_id, str) or not target_id or target_id in seen_ids:
            raise ValueError('legacy Deep reanalysis target id is invalid or duplicated')
        if not isinstance(family_id, str) or not family_id or family_id in seen_families:
            raise ValueError('legacy Deep reanalysis family id is invalid or duplicated')
        if target.get('semantic_generation_id') != manifest.get('semantic_generation_id'):
            raise ValueError('legacy Deep reanalysis target generation mismatch')
        if target.get('profile_pin_sha256') != (manifest.get('profile_pin') or {}).get('pin_sha256'):
            raise ValueError('legacy Deep reanalysis target profile pin mismatch')
        if target.get('dossier_compatibility_binding') != manifest.get('dossier_compatibility_binding'):
            raise ValueError('legacy Deep reanalysis target Dossier binding mismatch')
        prior = target.get('prior_revision') or {}
        if prior.get('outcome') == 'analyzed_fit':
            if not isinstance(prior.get('positive_evidence'), list) or not prior.get('positive_evidence'):
                raise ValueError('legacy Deep fit target lacks preserved positive evidence')
        elif prior.get('outcome') == 'analyzed_not_fit':
            if not isinstance(prior.get('not_fit_evidence'), list) or not prior.get('not_fit_evidence'):
                raise ValueError('legacy Deep not-fit target lacks preserved baseline evidence')
        else:
            raise ValueError('legacy Deep reanalysis prior outcome is not authoritative')
        seen_ids.add(target_id)
        seen_families.add(family_id)
    return manifest


def migration_provenance(manifest, target):
    prior = target.get('prior_revision') or {}
    return {
        'migration_id': manifest['migration_id'],
        'migration_target_id': target['target_id'],
        'migration_authority_commit': manifest['migration_authority_commit'],
        'migration_frozen_at_utc': manifest['migration_frozen_at_utc'],
        'prior_outcome': prior.get('outcome'),
        'prior_fit_level': prior.get('fit_level'),
        'prior_confidence': prior.get('confidence'),
        'prior_taste_factors': deepcopy(prior.get('taste_factors')),
        'prior_not_fit_basis': prior.get('not_fit_basis'),
        'prior_work_id': target.get('work_id'),
        'prior_authorization_id': prior.get('authorization_id'),
        'prior_accepted_at_utc': prior.get('accepted_at_utc'),
        'preserved_positive_evidence': deepcopy(prior.get('positive_evidence') or []),
        'preserved_not_fit_evidence': deepcopy(prior.get('not_fit_evidence') or []),
    }


def _profile_ref(value, field):
    if not isinstance(value, dict):
        raise ValueError(f'{field} must be an object')
    pointer = value.get('json_pointer')
    digest = value.get('profile_value_sha256')
    match_text = ' '.join(str(value.get('match_text_ru') or '').split())
    if not isinstance(pointer, str) or not pointer.startswith('/'):
        raise ValueError(f'{field}.json_pointer must be an exact JSON pointer')
    if not isinstance(digest, str) or not re.fullmatch(r'[0-9a-f]{64}', digest):
        raise ValueError(f'{field}.profile_value_sha256 must be sha256')
    if not match_text or not re.search(r'[А-Яа-яЁё]', match_text):
        raise ValueError(f'{field}.match_text_ru must be non-empty Russian text')
    return {
        'json_pointer': pointer,
        'profile_value_sha256': digest,
        'match_text_ru': match_text,
    }


def _score_candidate_ref(value, field, dossier):
    ref = _normalize_negative_ref(value, field)
    kind = ref['kind']
    rows = dossier.get('observations') if kind == 'observation' else dossier.get('conflicts')
    if not isinstance(rows, list) or ref['index'] >= len(rows):
        raise ValueError(f'{field} points outside exact accepted Dossier')
    return ref


def normalize_score_findings(value, work_item, factors):
    if not isinstance(value, list) or not value:
        raise ValueError('Deep analyzed_fit requires non-empty score_findings')
    dossier = _bound_dossier(work_item)
    if not dossier:
        raise ValueError('Deep score findings require exact bound Dossier bytes')

    normalized = []
    seen_ids = set()
    factor_coverage = set()
    support_count = 0
    for index, raw in enumerate(value):
        field = f'score_findings[{index}]'
        if not isinstance(raw, dict):
            raise ValueError(f'{field} must be an object')
        allowed = {'finding_id', 'text_ru', 'candidate_evidence_refs', 'profile_evidence_refs', 'factor_impacts'}
        if set(raw) != allowed:
            raise ValueError(f'{field} has unsupported or missing fields')
        finding_id = str(raw.get('finding_id') or '').strip()
        text_ru = ' '.join(str(raw.get('text_ru') or '').split())
        if not finding_id or finding_id in seen_ids:
            raise ValueError(f'{field}.finding_id is missing or duplicated')
        if not text_ru or not re.search(r'[А-Яа-яЁё]', text_ru):
            raise ValueError(f'{field}.text_ru must be non-empty Russian user-facing text')
        lowered = text_ru.casefold()
        if score_explanation_hit(text_ru) is not None:
            raise ValueError(f'{field}.text_ru contains commercial/ranking-only language')
        if lowered.strip(' .,!?:;—-') in GENERIC_SCORE_EXPLANATION_TEXT:
            raise ValueError(f'{field}.text_ru is generic praise, not a concrete score reason')

        candidate_refs_raw = raw.get('candidate_evidence_refs')
        if not isinstance(candidate_refs_raw, list) or not candidate_refs_raw:
            raise ValueError(f'{field} requires exact candidate_evidence_refs')
        candidate_refs = [
            _score_candidate_ref(ref, f'{field}.candidate_evidence_refs[{i}]', dossier)
            for i, ref in enumerate(candidate_refs_raw)
        ]
        if len({(ref['kind'], ref['index']) for ref in candidate_refs}) != len(candidate_refs):
            raise ValueError(f'{field}.candidate_evidence_refs contains duplicates')

        profile_refs_raw = raw.get('profile_evidence_refs')
        if not isinstance(profile_refs_raw, list) or not profile_refs_raw:
            raise ValueError(f'{field} requires exact pinned-profile evidence refs')
        profile_refs = [
            _profile_ref(ref, f'{field}.profile_evidence_refs[{i}]')
            for i, ref in enumerate(profile_refs_raw)
        ]

        impacts_raw = raw.get('factor_impacts')
        if not isinstance(impacts_raw, list) or not impacts_raw:
            raise ValueError(f'{field} requires factor_impacts')
        impacts = []
        local_factors = set()
        local_effects = set()
        for i, impact in enumerate(impacts_raw):
            impact_field = f'{field}.factor_impacts[{i}]'
            if not isinstance(impact, dict) or set(impact) != {'factor_id', 'effect', 'normalized_value'}:
                raise ValueError(f'{impact_field} has unsupported or missing fields')
            factor_id = impact.get('factor_id')
            effect = impact.get('effect')
            normalized_value = impact.get('normalized_value')
            if factor_id not in SCORE_FACTOR_IDS or factor_id in local_factors:
                raise ValueError(f'{impact_field}.factor_id is invalid or duplicated in finding')
            if effect not in SCORE_EFFECTS:
                raise ValueError(f'{impact_field}.effect is invalid')
            expected = factors.get(factor_id)
            if (
                not isinstance(normalized_value, (int, float))
                or isinstance(normalized_value, bool)
                or float(normalized_value) != float(expected)
            ):
                raise ValueError(f'{impact_field}.normalized_value must equal accepted taste_factors')
            impacts.append({
                'factor_id': factor_id,
                'effect': effect,
                'normalized_value': normalized_value,
            })
            local_factors.add(factor_id)
            local_effects.add(effect)
            factor_coverage.add(factor_id)
            if effect == 'supports':
                support_count += 1

        observation_rows = [
            dossier['observations'][ref['index']]
            for ref in candidate_refs
            if ref['kind'] == 'observation'
        ]
        sentiments = {str(row.get('sentiment') or '') for row in observation_rows if isinstance(row, dict)}
        if 'supports' in local_effects and not sentiments.intersection({'positive', 'mixed'}):
            raise ValueError(f'{field} supporting impact lacks positive/mixed Dossier evidence')
        if local_effects.intersection({'lowers', 'qualifies'}):
            has_conflict = any(ref['kind'] == 'conflict' for ref in candidate_refs)
            if not has_conflict and not sentiments.intersection({'negative', 'mixed'}):
                raise ValueError(f'{field} lowering/qualifying impact lacks negative/mixed Dossier evidence')

        normalized.append({
            'finding_id': finding_id,
            'text_ru': text_ru,
            'candidate_evidence_refs': candidate_refs,
            'profile_evidence_refs': profile_refs,
            'factor_impacts': impacts,
        })
        seen_ids.add(finding_id)

    if factor_coverage != set(SCORE_FACTOR_IDS):
        missing = sorted(set(SCORE_FACTOR_IDS) - factor_coverage)
        raise ValueError(f'Deep score_findings do not explain every score-bearing factor: {missing}')
    if support_count < 1:
        raise ValueError('Deep analyzed_fit requires at least one supporting score finding')
    return normalized


def score_explainability_status(entry):
    if not isinstance(entry, dict) or entry.get('outcome') != 'analyzed_fit':
        return 'not_applicable'
    if (
        entry.get('score_evidence_contract') == SCORE_EVIDENCE_CONTRACT
        and isinstance(entry.get('score_findings'), list)
        and entry.get('score_findings')
    ):
        return 'linked_v1'
    return 'migration_required'


def load_score_explainability_manifest(path=SCORE_EXPLAINABILITY_MANIFEST):
    manifest = load_json(path)
    if not manifest:
        return {}
    if (
        manifest.get('schema_version') != 1
        or manifest.get('contract') != SCORE_EXPLAINABILITY_MIGRATION_CONTRACT
        or manifest.get('status') != 'prepared'
        or manifest.get('one_off') is not True
    ):
        raise ValueError('Deep score explainability migration manifest contract mismatch')
    migration_id = manifest.get('migration_id')
    authority = str(manifest.get('migration_authority_commit') or '').lower()
    frozen_at = parse_utc(manifest.get('migration_frozen_at_utc'))
    targets = manifest.get('targets')
    if not isinstance(migration_id, str) or not migration_id:
        raise ValueError('Deep score explainability migration_id is missing')
    if not re.fullmatch(r'[0-9a-f]{40}', authority) or frozen_at is None:
        raise ValueError('Deep score explainability migration authority is invalid')
    if not isinstance(targets, list) or int((manifest.get('scope') or {}).get('target_count') or -1) != len(targets):
        raise ValueError('Deep score explainability migration target count mismatch')
    seen = set()
    for sequence, target in enumerate(targets, 1):
        if not isinstance(target, dict) or target.get('sequence') != sequence:
            raise ValueError('Deep score explainability migration target order is invalid')
        family_id = target.get('family_id')
        target_id = target.get('target_id')
        if not isinstance(family_id, str) or not family_id or family_id in seen:
            raise ValueError('Deep score explainability migration family is invalid or duplicated')
        if not isinstance(target_id, str) or not target_id:
            raise ValueError('Deep score explainability migration target_id is missing')
        if not isinstance(target.get('prior_authorization_id'), str):
            raise ValueError('Deep score explainability migration prior authorization is missing')
        if parse_utc(target.get('prior_accepted_at_utc')) is None:
            raise ValueError('Deep score explainability migration prior accepted time is invalid')
        seen.add(family_id)
    return manifest


def _json_at_commit(commit, path, *, repo_root=ROOT):
    raw = progressive_work_authority.file_bytes_at_commit(commit, str(path), repo_root=repo_root)
    return json.loads(raw.decode('utf-8'))


def _jsonl_at_commit(commit, path, *, repo_root=ROOT):
    raw = progressive_work_authority.file_bytes_at_commit(commit, str(path), repo_root=repo_root)
    return [
        json.loads(line)
        for line in raw.decode('utf-8').splitlines()
        if line.strip()
    ]


def _score_migration_provenance(manifest, target, prior):
    return {
        'migration_id': manifest['migration_id'],
        'migration_target_id': target['target_id'],
        'migration_authority_commit': manifest['migration_authority_commit'],
        'migration_frozen_at_utc': manifest['migration_frozen_at_utc'],
        'prior_authorization_id': prior.get('authorization_id'),
        'prior_accepted_at_utc': prior.get('accepted_at_utc'),
        'prior_outcome': prior.get('outcome'),
        'prior_fit_level': prior.get('fit_level'),
        'prior_confidence': prior.get('confidence'),
        'prior_taste_factors': deepcopy(prior.get('taste_factors')),
        'prior_positive_evidence': deepcopy(prior.get('positive_evidence') or []),
        'prior_work_id': prior.get('work_id'),
    }


def _score_explainability_frozen_scope(manifest, *, repo_root=ROOT):
    authority = manifest['migration_authority_commit']
    frozen_at = parse_utc(manifest['migration_frozen_at_utc'])
    contexts = _jsonl_at_commit(authority, progressive_pass1.PROGRESSIVE_CONTEXT, repo_root=repo_root)
    projection = _json_at_commit(authority, progressive_pass1.TASTE_PROJECTION, repo_root=repo_root)
    queue_rows = _jsonl_at_commit(authority, progressive_pass1.TASTE_QUEUE, repo_root=repo_root)
    state = _json_at_commit(authority, STATE, repo_root=repo_root)
    index_doc = _json_at_commit(authority, DOSSIER_WORKER_INDEX, repo_root=repo_root)
    current_binding = index_doc.get('web_evidence_contract_binding') or {}
    generation, bindings, queue_by_family = progressive_pass1.current_bindings(
        contexts, projection, queue_rows
    )
    context_families = {str(row.get('family_id') or '') for row in contexts}
    items = []
    for target in manifest.get('targets') or []:
        family_id = target['family_id']
        if family_id not in context_families:
            raise ValueError(f'Deep score migration target left frozen candidate scope: {family_id}')
        prior = (state.get('entries') or {}).get(family_id)
        if (
            not isinstance(prior, dict)
            or prior.get('authoritative_completed') is not True
            or prior.get('outcome') != 'analyzed_fit'
            or score_explainability_status(prior) != 'migration_required'
        ):
            raise ValueError(f'Deep score migration target is not frozen legacy fit: {family_id}')
        if (
            prior.get('authorization_id') != target.get('prior_authorization_id')
            or prior.get('accepted_at_utc') != target.get('prior_accepted_at_utc')
        ):
            raise ValueError(f'Deep score migration prior revision binding changed: {family_id}')
        binding = bindings.get(family_id)
        queue_row = queue_by_family.get(family_id)
        if not isinstance(binding, dict) or not isinstance(queue_row, dict):
            raise ValueError(f'Deep score migration target lacks frozen current semantic binding: {family_id}')
        dossier_path = DOSSIER_STORE / f"App_{binding['appid']}.json"
        raw = progressive_work_authority.file_bytes_at_commit(
            authority, str(dossier_path).replace('\\', '/'), repo_root=repo_root
        )
        dossier = json.loads(raw.decode('utf-8'))
        dossier_record = {
            'path': str(dossier_path).replace('\\', '/'),
            'doc': dossier,
            'content_sha256': hashlib.sha256(raw).hexdigest(),
        }
        ok, reason = dossier_is_eligible(
            binding=binding,
            semantic_input=_semantic_input(queue_row),
            dossier_record=dossier_record,
            current_binding=current_binding,
            now=frozen_at,
        )
        if not ok:
            raise ValueError(f'Deep score migration frozen Dossier is ineligible for {family_id}: {reason}')
        provenance = _score_migration_provenance(manifest, target, prior)
        auth = authorization_id(
            binding,
            dossier_record['content_sha256'],
            current_binding,
            work_mode=SCORE_EXPLAINABILITY_MODE,
            score_migration_provenance_value=provenance,
            score_evidence_contract_value=SCORE_EVIDENCE_CONTRACT,
        )
        prefix = f"{binding['semantic_generation_id'][:16]}--{binding['work_id']}--{auth}"
        items.append({
            **binding,
            'work_mode': SCORE_EXPLAINABILITY_MODE,
            'migration_sequence': target['sequence'],
            'semantic_input': _semantic_input(queue_row),
            'dossier_path': dossier_record['path'],
            'dossier_content_sha256': dossier_record['content_sha256'],
            'dossier_compatibility_binding': deepcopy(current_binding),
            'dossier_expires_at_utc': dossier.get('expires_at_utc'),
            'recovery_authorization_id': None,
            'recovery_reason': None,
            'recovery_condition_binding': None,
            'score_evidence_contract': deepcopy(SCORE_EVIDENCE_CONTRACT),
            'score_migration_provenance': provenance,
            'authorization_id': auth,
            'result_submission_path': f'data/ai_inbox/progressive_pass2/results/{prefix}.json',
            'terminal_execution_submission_path': (
                f'data/ai_inbox/progressive_pass2/execution_receipts/{prefix}.json'
            ),
        })
    return {
        'semantic_generation_id': generation['semantic_generation_id'],
        'semantic_bindings': generation['bindings'],
        'profile_pin': generation['profile_pin'],
        'dossier_compatibility_binding': current_binding,
        'items': items,
    }


def parse_utc(value):
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = datetime.fromisoformat(value.strip().replace('Z', '+00:00'))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


DEEP_NEGATIVE_STATUSES = {'completed', 'unresolved'}
DEEP_NEGATIVE_DISPOSITIONS = {'confirmed_personal_risk', 'caution'}


def _negative_ref_key(ref):
    return (ref['kind'], ref['index'])


def _normalize_negative_ref(value, field):
    if not isinstance(value, dict) or set(value) != {'kind', 'index'}:
        raise ValueError(f'{field} must contain only kind/index')
    kind = value.get('kind')
    index = value.get('index')
    if kind not in {'observation', 'conflict'}:
        raise ValueError(f'{field}.kind is unsupported')
    if isinstance(index, bool) or not isinstance(index, int) or index < 0:
        raise ValueError(f'{field}.index must be a non-negative integer')
    return {'kind': kind, 'index': index}


def dossier_negative_candidate_refs(dossier):
    if not isinstance(dossier, dict):
        raise ValueError('Deep bound Dossier is missing')
    refs = []
    for index, row in enumerate(dossier.get('observations') or []):
        if isinstance(row, dict) and row.get('sentiment') in {'negative', 'mixed'}:
            refs.append({'kind': 'observation', 'index': index})
    for index, row in enumerate(dossier.get('conflicts') or []):
        if isinstance(row, dict):
            refs.append({'kind': 'conflict', 'index': index})
    return refs


def _bound_dossier(work_item):
    record = work_item.get('_dossier_record')
    if not isinstance(record, dict):
        raise ValueError('Deep negative assessment lacks exact bound Dossier record')
    if record.get('path') != work_item.get('dossier_path'):
        raise ValueError('Deep negative assessment Dossier path mismatch')
    if record.get('content_sha256') != work_item.get('dossier_content_sha256'):
        raise ValueError('Deep negative assessment Dossier SHA mismatch')
    dossier = record.get('doc')
    if not isinstance(dossier, dict):
        raise ValueError('Deep negative assessment Dossier document is missing')
    if str(dossier.get('appid') or '') != str(work_item.get('appid') or ''):
        raise ValueError('Deep negative assessment Dossier appid mismatch')
    if dossier.get('schema') == 'DOSSIER-NOTES-V2-LEAN-FINAL-V1':
        if work_item.get('_sandbox_lean_preview') is True and work_item.get('preview_only') is True:
            from dossier_notes_v2_deep_compat import lean_preview_eligibility
            ok, reason = lean_preview_eligibility(
                binding={'appid': work_item.get('appid')},
                semantic_input={'title': dossier.get('title')},
                dossier_record=record,
                current_binding=work_item.get('dossier_compatibility_binding'),
            )
            if not ok:
                raise ValueError('Deep lean sandbox preview binding mismatch: ' + reason)
        else:
            from dossier_lean_canonical_dual import inspect_accepted_lean
            fixture_root = work_item.get('_lean_offline_fixture_root')
            try:
                accepted = inspect_accepted_lean(
                    record, repo_root=fixture_root or ROOT,
                    expected_appid=work_item.get('appid'),
                    expected_title=(work_item.get('semantic_input') or {}).get('title'),
                    offline_fixture=fixture_root is not None, stage='deep',
                )
            except (ValueError, OSError) as exc:
                raise ValueError('lean Dossier cannot be consumed as canonical Deep evidence: ' + str(exc)) from exc
            if accepted['binding'] != work_item.get('dossier_compatibility_binding'):
                raise ValueError('Deep lean quality/receipt binding mismatch')
    elif dossier.get('schema') == 'DOSSIER-V3-CANONICAL-V1':
        from dossier_v3_canonical import inspect_accepted
        fixture_root = work_item.get('_v3_offline_fixture_root')
        try:
            accepted = inspect_accepted(
                record, repo_root=fixture_root or ROOT,
                expected_appid=work_item.get('appid'),
                expected_title=(work_item.get('semantic_input') or {}).get('title'),
                offline_fixture=fixture_root is not None, stage='deep',
            )
        except (ValueError, OSError, TypeError, KeyError) as exc:
            raise ValueError('V3 Dossier lacks canonical Deep evidence: ' + str(exc)) from exc
        if accepted['binding'] != work_item.get('dossier_compatibility_binding'):
            raise ValueError('Deep V3 receipt compatibility binding mismatch')
    elif dossier.get('web_evidence_contract_binding') != work_item.get('dossier_compatibility_binding'):
        raise ValueError('Deep negative assessment Dossier binding mismatch')
    return dossier


def normalize_negative_assessment(value, work_item):
    if not isinstance(value, dict) or set(value) != {'status', 'evaluated_candidate_refs', 'findings'}:
        raise ValueError('Deep negative_assessment must contain only status/evaluated_candidate_refs/findings')
    status = value.get('status')
    if status not in DEEP_NEGATIVE_STATUSES:
        raise ValueError('Deep negative_assessment status is unsupported')

    dossier = _bound_dossier(work_item)
    canonical_refs = dossier_negative_candidate_refs(dossier)
    canonical_keys = {_negative_ref_key(ref) for ref in canonical_refs}

    raw_evaluated = value.get('evaluated_candidate_refs')
    if not isinstance(raw_evaluated, list):
        raise ValueError('Deep negative_assessment evaluated_candidate_refs must be an array')
    evaluated = [
        _normalize_negative_ref(ref, f'negative_assessment.evaluated_candidate_refs[{index}]')
        for index, ref in enumerate(raw_evaluated)
    ]
    evaluated_keys = [_negative_ref_key(ref) for ref in evaluated]
    if len(set(evaluated_keys)) != len(evaluated_keys):
        raise ValueError('Deep negative_assessment evaluated_candidate_refs contains duplicates')
    if any(key not in canonical_keys for key in evaluated_keys):
        raise ValueError('Deep negative_assessment references non-candidate Dossier evidence')

    raw_findings = value.get('findings')
    if not isinstance(raw_findings, list):
        raise ValueError('Deep negative_assessment findings must be an array')

    if status == 'unresolved':
        if not canonical_refs or not evaluated:
            raise ValueError('Deep unresolved negative_assessment requires existing evaluated candidate evidence')
        if raw_findings:
            raise ValueError('Deep unresolved negative_assessment must not publish partial findings')
        return {
            'status': status,
            'evaluated_candidate_refs': evaluated,
            'findings': [],
        }

    if set(evaluated_keys) != canonical_keys:
        raise ValueError('Deep completed negative_assessment must evaluate every negative/mixed Dossier candidate')

    findings = []
    for index, finding in enumerate(raw_findings):
        field = f'negative_assessment.findings[{index}]'
        if not isinstance(finding, dict) or set(finding) != {'disposition', 'risk_code', 'text_ru', 'evidence_refs'}:
            raise ValueError(f'{field} has invalid fields')
        disposition = finding.get('disposition')
        if disposition not in DEEP_NEGATIVE_DISPOSITIONS:
            raise ValueError(f'{field}.disposition is unsupported')
        risk_code = finding.get('risk_code')
        if disposition == 'confirmed_personal_risk':
            if risk_code not in NEGATIVE_FINDING_CATALOG:
                raise ValueError(f'{field}.risk_code must be an existing canonical grounded risk code')
        elif risk_code is not None:
            raise ValueError(f'{field}.caution risk_code must be null')
        text_ru = finding.get('text_ru')
        if not isinstance(text_ru, str) or not text_ru.strip():
            raise ValueError(f'{field}.text_ru must be non-empty')
        raw_refs = finding.get('evidence_refs')
        if not isinstance(raw_refs, list) or not raw_refs:
            raise ValueError(f'{field}.evidence_refs must be a non-empty array')
        refs = [
            _normalize_negative_ref(ref, f'{field}.evidence_refs[{ref_index}]')
            for ref_index, ref in enumerate(raw_refs)
        ]
        ref_keys = [_negative_ref_key(ref) for ref in refs]
        if len(set(ref_keys)) != len(ref_keys):
            raise ValueError(f'{field}.evidence_refs contains duplicates')
        if any(key not in canonical_keys or key not in set(evaluated_keys) for key in ref_keys):
            raise ValueError(f'{field} is not grounded in evaluated candidate Dossier evidence')
        findings.append({
            'disposition': disposition,
            'risk_code': risk_code,
            'text_ru': text_ru.strip(),
            'evidence_refs': refs,
        })

    return {
        'status': status,
        'evaluated_candidate_refs': evaluated,
        'findings': findings,
    }


def deep_negative_projection(entry):
    assessment = entry.get('negative_assessment') if isinstance(entry, dict) else None
    if not isinstance(assessment, dict):
        return {
            'status': 'legacy_not_evaluated',
            'findings': [],
            'evaluated_candidate_refs': [],
        }
    if assessment.get('status') == 'unresolved':
        return {
            'status': 'unresolved',
            'findings': [],
            'evaluated_candidate_refs': deepcopy(assessment.get('evaluated_candidate_refs') or []),
        }
    findings = deepcopy(assessment.get('findings') or [])
    if any(row.get('disposition') == 'confirmed_personal_risk' for row in findings if isinstance(row, dict)):
        status = 'completed_with_confirmed_risk'
    elif any(row.get('disposition') == 'caution' for row in findings if isinstance(row, dict)):
        status = 'completed_with_caution'
    else:
        status = 'completed_no_relevant_negative'
    return {
        'status': status,
        'findings': findings,
        'evaluated_candidate_refs': deepcopy(assessment.get('evaluated_candidate_refs') or []),
    }


def load_contract(path=CONTRACT):
    contract = load_json(path)
    if contract.get('contract') != 'PROGRESSIVE-PASS2-V1':
        raise ValueError('progressive PASS 2 contract mismatch')
    if contract.get('implemented') is not True:
        raise ValueError('progressive PASS 2 core is not implemented')
    if contract.get('active') not in {True, False}:
        raise ValueError('progressive PASS 2 active flag must be boolean')
    architecture = contract.get('runtime_architecture') or {}
    if architecture.get('target_architecture_runtime_adapted') is not True:
        raise ValueError('progressive Deep runtime is not adapted to FAST-DOSSIER-DEEP-V1')
    budget = contract.get('attempt_budget') or {}
    if budget.get('normal_first_pass_attempts_per_deep_identity') != 1:
        raise ValueError('progressive Deep normal first-pass budget mismatch')
    if budget.get('recovery_attempts_share_normal_first_pass_budget') is not False:
        raise ValueError('Deep recovery must remain separate from normal first-pass accounting')
    if budget.get('recovery_requires_fresh_github_authorization_each_attempt') is not True:
        raise ValueError('Deep recovery requires fresh GitHub authorization')
    if budget.get('recovery_has_hidden_fixed_quota') is not False:
        raise ValueError('Deep recovery must not introduce a hidden fixed quota')
    semantic_failure = budget.get('semantic_contract_invalid_exact_bound_result') or {}
    if semantic_failure.get('deterministic_confidence_rewrite_forbidden') is not True:
        raise ValueError('Deep semantic-contract failure must never auto-rewrite confidence')
    not_fit = ((contract.get('outcomes') or {}).get('analyzed_not_fit') or {})
    if not_fit.get('confirmed_personal_negative_requires_confidence') != 'high':
        raise ValueError('Deep confirmed-personal-negative confidence invariant mismatch')
    transport = contract.get('transport') or {}
    if transport.get('batch_atomicity') is not False or transport.get('maximal_contiguous_prefix') is not False:
        raise ValueError('progressive Deep must remain independent item-level transport')
    return contract


def empty_state():
    return {
        'schema_version': STATE_SCHEMA_VERSION,
        'contract': STATE_CONTRACT,
        'entries': {},
    }


def load_state(path=None):
    path = STATE if path is None else Path(path)
    doc = load_json(path)
    if not doc:
        return empty_state()
    # The only production migration authorized by this task is the known zero-entry
    # V1 state. Non-empty legacy state would require a separate explicit migration.
    if doc.get('schema_version') == 1 and doc.get('contract') == 'PROGRESSIVE-PASS2-STATE-V1':
        if doc.get('entries') == {}:
            return empty_state()
        raise ValueError('non-empty legacy PASS 2 state requires explicit migration')
    if doc.get('schema_version') != STATE_SCHEMA_VERSION or doc.get('contract') != STATE_CONTRACT:
        raise ValueError('progressive Deep state schema mismatch')
    if not isinstance(doc.get('entries'), dict):
        raise ValueError('progressive Deep entries must be an object')
    return doc


def current_dossier_binding(index_doc=None):
    index_doc = index_doc if index_doc is not None else load_json(DOSSIER_WORKER_INDEX)
    binding = index_doc.get('web_evidence_contract_binding') if isinstance(index_doc, dict) else None
    if not isinstance(binding, dict) or not binding:
        raise ValueError('current Dossier compatibility binding is missing')
    return deepcopy(binding)


def release_year_from_semantic_input(semantic_input):
    if not isinstance(semantic_input, dict):
        return None
    direct = semantic_input.get('release_year')
    if isinstance(direct, int) and 1900 <= direct <= 2200:
        return direct
    value = semantic_input.get('release_date')
    if not isinstance(value, str):
        return None
    match = re.search(r'\b(19\d{2}|20\d{2}|21\d{2})\b', value)
    return int(match.group(1)) if match else None


def _cross_stage_release_year_compatible(dossier_release_year, semantic_input):
    if not isinstance(dossier_release_year, int) or isinstance(dossier_release_year, bool):
        return False
    if not 1900 <= dossier_release_year <= 2200:
        return False
    # PPD-011: Dossier release_year is original/work identity evidence, while
    # semantic_input release_year/release_date is Steam/storefront context.
    # Cross-kind equality is therefore not a hard compatibility key.
    release_year_from_semantic_input(semantic_input)
    return True

def _identity_matches_binding(entry, binding):
    if not isinstance(entry, dict) or not isinstance(binding, dict):
        return False
    return all(
        str(entry.get(field) or '') == str(binding.get(field) or '')
        for field in PASS1_IDENTITY_FIELDS
    )


def matching_state_entry(binding, state_doc=None, *, repo_root=ROOT):
    if not isinstance(binding, dict):
        return None
    state_doc = state_doc if state_doc is not None else load_state()
    family_id = str(binding.get('family_id') or '')
    entry = (state_doc.get('entries') or {}).get(family_id)
    if not progressive_pass1.state_entry_semantically_matches(
        entry,
        binding,
        manifest_path=WORK,
        expected_contract='PROGRESSIVE-PASS2-WORK-V1',
        repo_root=repo_root,
    ):
        return None
    if entry.get('normal_first_pass_attempted') is not True:
        return None
    return entry


def authoritative_completion_entry(binding, state_doc=None):
    entry = matching_state_entry(binding, state_doc)
    if not isinstance(entry, dict):
        return None
    if entry.get('authoritative_completed') is not True:
        return None
    if entry.get('outcome') not in AUTHORITATIVE_OUTCOMES:
        return None
    return entry


def authorization_id(
    binding,
    dossier_content_sha256,
    dossier_compatibility_binding,
    *,
    work_mode='normal_first_pass',
    recovery_authorization_id=None,
    migration_provenance_value=None,
    score_migration_provenance_value=None,
    score_evidence_contract_value=None,
):
    if work_mode not in WORK_MODES:
        raise ValueError('unknown Deep work mode')
    material = {
        'semantic_generation_id': binding.get('semantic_generation_id'),
        'work_id': binding.get('work_id'),
        'appid': binding.get('appid'),
        'dossier_content_sha256': dossier_content_sha256,
        'dossier_compatibility_binding': dossier_compatibility_binding,
        'work_mode': work_mode,
        'recovery_authorization_id': recovery_authorization_id,
        'migration_provenance': migration_provenance_value,
    }
    if score_migration_provenance_value is not None:
        material['score_migration_provenance'] = score_migration_provenance_value
    if score_evidence_contract_value is not None:
        material['score_evidence_contract'] = score_evidence_contract_value
    if any(not material.get(key) for key in ('semantic_generation_id', 'work_id', 'appid', 'dossier_content_sha256')):
        raise ValueError('Deep authorization material is incomplete')
    if work_mode == 'recovery' and not recovery_authorization_id:
        raise ValueError('Deep recovery work requires recovery_authorization_id')
    if work_mode == LEGACY_REANALYSIS_MODE:
        if recovery_authorization_id is not None:
            raise ValueError('legacy Deep reanalysis cannot consume recovery authorization')
        if not isinstance(migration_provenance_value, dict) or not migration_provenance_value:
            raise ValueError('legacy Deep reanalysis requires migration provenance')
        if score_migration_provenance_value is not None:
            raise ValueError('legacy Deep reanalysis cannot carry score migration provenance')
    elif work_mode == SCORE_EXPLAINABILITY_MODE:
        if recovery_authorization_id is not None:
            raise ValueError('score explainability migration cannot consume recovery authorization')
        if migration_provenance_value is not None:
            raise ValueError('score explainability migration cannot carry legacy migration provenance')
        if not isinstance(score_migration_provenance_value, dict) or not score_migration_provenance_value:
            raise ValueError('score explainability migration requires provenance')
        if score_evidence_contract_value != SCORE_EVIDENCE_CONTRACT:
            raise ValueError('score explainability migration requires current score evidence contract')
    elif migration_provenance_value is not None or score_migration_provenance_value is not None:
        raise ValueError('normal/recovery Deep work cannot carry migration provenance')
    if not isinstance(dossier_compatibility_binding, dict) or not dossier_compatibility_binding:
        raise ValueError('Deep Dossier compatibility binding is missing')
    return canonical_sha256(material)


def _semantic_input(queue_row):
    return {
        'title': queue_row.get('title'),
        'short_description': queue_row.get('short_description'),
        'bundle_members': list(queue_row.get('bundle_members') or []),
        'fit_tags': list(queue_row.get('fit_tags') or []),
        'core_fit_count': int(queue_row.get('core_fit_count') or 0),
        'release_date': queue_row.get('release_date'),
        'release_year': queue_row.get('release_year'),
        'semantic_condition': dict(queue_row.get('semantic_condition') or {}),
    }


def canonical_dossier_loader(appid):
    path = DOSSIER_STORE / f'App_{appid}.json'
    from dossier_v3_canonical import STORE as V3_STORE, enabled as v3_enabled, is_superseded_history
    if v3_enabled('deep'):
        # Append-only per-snapshot V3: select newest issued GitHub record;
        # its receipt and immutable commit lineage still must pass eligibility.
        v3_candidates = list(V3_STORE.glob(f'App_{appid}--*.json'))
        if len(v3_candidates) == 1:
            # A positively verified supersession necessarily has its newer
            # same-App canonical store too. A lone invalid archival marker
            # still fails closed at the unchanged strict eligibility reader.
            path = v3_candidates[0]
        elif v3_candidates:
            def v3_order(candidate):
                try:
                    record = json.loads(candidate.read_text(encoding='utf-8'))
                    timestamp = record.get('generated_at_utc') or ''
                    if not isinstance(timestamp, str):
                        timestamp = ''
                except (ValueError, OSError, UnicodeDecodeError):
                    timestamp = '9999-corrupt-expected-to-fail-closed'
                return timestamp, candidate.name
            # No need to inspect older receipts once the newest non-archival
            # record is selected; it still undergoes complete strict intake.
            for candidate in sorted(v3_candidates, key=v3_order, reverse=True):
                if not is_superseded_history(ROOT, candidate):
                    path = candidate
                    break
    if not path.exists():
        return None
    raw = path.read_bytes()
    try:
        doc = json.loads(raw.decode('utf-8'))
    except Exception:
        return None
    return {
        'path': str(path).replace('\\', '/'),
        'doc': doc,
        'content_sha256': hashlib.sha256(raw).hexdigest(),
    }




def validate_run_start_authority(
    work_item,
    run_start_receipt,
    *,
    repo_root=ROOT,
):
    """Validate Deep evidence against one GitHub-confirmed invocation-start snapshot."""
    if not isinstance(work_item, dict):
        raise ValueError('Deep run-start prepared work item is missing')
    if not isinstance(run_start_receipt, dict):
        raise ValueError('Deep GitHub run-start confirmation receipt is missing')
    if run_start_receipt.get('status') != 'confirmed':
        raise ValueError('Deep GitHub run-start confirmation is not confirmed')

    authority = str(run_start_receipt.get('run_start_authority_commit') or '').lower()
    anchor = str(run_start_receipt.get('run_start_anchor_commit') or '').lower()
    started_text = run_start_receipt.get('run_started_at_utc')
    if work_item.get('_work_authority_commit') != authority:
        raise ValueError('Deep run-start authority commit does not match resolved work')
    started = parse_utc(started_text)
    if started is None:
        raise ValueError('Deep GitHub-confirmed run_started_at_utc is invalid')
    if not anchor:
        raise ValueError('Deep GitHub-confirmed run-start anchor is missing')

    dossier_path = work_item.get('dossier_path')
    if not isinstance(dossier_path, str) or not dossier_path:
        raise ValueError('Deep run-start Dossier path is missing')

    evidence_authority = authority
    evidence_time = started
    migration_mode = work_item.get('work_mode')
    if migration_mode in {LEGACY_REANALYSIS_MODE, SCORE_EXPLAINABILITY_MODE}:
        provenance_field = (
            'migration_provenance'
            if migration_mode == LEGACY_REANALYSIS_MODE
            else 'score_migration_provenance'
        )
        provenance = work_item.get(provenance_field)
        if not isinstance(provenance, dict):
            raise ValueError('Deep migration provenance is missing')
        evidence_authority = str(provenance.get('migration_authority_commit') or '').lower()
        evidence_time = parse_utc(provenance.get('migration_frozen_at_utc'))
        if evidence_time is None:
            raise ValueError('Deep migration frozen evidence time is invalid')
        if not progressive_work_authority.commit_is_ancestor(
            evidence_authority, authority, repo_root=repo_root
        ):
            raise ValueError('Deep migration authority is not an ancestor of run-start authority')

    raw = progressive_work_authority.file_bytes_at_commit(
        evidence_authority, dossier_path, repo_root=repo_root
    )
    digest = hashlib.sha256(raw).hexdigest()
    if digest != work_item.get('dossier_content_sha256'):
        raise ValueError('Deep run-start Dossier content SHA does not match prepared work')
    try:
        dossier = json.loads(raw.decode('utf-8'))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError('Deep run-start Dossier is not valid JSON') from exc
    if dossier.get('expires_at_utc') != work_item.get('dossier_expires_at_utc'):
        raise ValueError('Deep run-start Dossier expiry binding changed')

    record = {
        'path': dossier_path,
        'doc': dossier,
        'content_sha256': digest,
    }
    ok, reason = dossier_is_eligible(
        binding=work_item,
        semantic_input=work_item.get('semantic_input') or {},
        dossier_record=record,
        current_binding=work_item.get('dossier_compatibility_binding'),
        now=evidence_time,
    )
    if not ok:
        raise ValueError('Deep run-start authority is not live: ' + reason)
    work_item['_dossier_record'] = record
    work_item['_dossier_evidence_authority_commit'] = evidence_authority
    return True

def prepared_work_item_dossier_is_live(work_item, now=None):
    """Revalidate Deep evidence liveness without rebinding semantic/profile identity."""
    if not isinstance(work_item, dict):
        return False, 'prepared_work_item_missing'
    current_binding = current_dossier_binding()
    record = canonical_dossier_loader(work_item.get('appid'))
    if isinstance(record, dict) and (record.get('doc') or {}).get('schema') == 'DOSSIER-NOTES-V2-LEAN-FINAL-V1':
        current_binding = work_item.get('dossier_compatibility_binding')
    if isinstance(record, dict) and (record.get('doc') or {}).get('schema') == 'DOSSIER-V3-CANONICAL-V1':
        from dossier_v3_canonical import inspect_accepted
        try:
            accepted_v3 = inspect_accepted(
                record, repo_root=ROOT,
                expected_appid=work_item.get('appid'),
                expected_title=(work_item.get('semantic_input') or {}).get('title'),
                stage='deep',
            )
        except (ValueError, OSError, TypeError, KeyError):
            return False, 'v3_dossier_is_not_canonical_deep_evidence'
        current_binding = accepted_v3['binding']
    if work_item.get('dossier_compatibility_binding') != current_binding:
        return False, 'dossier_compatibility_binding_mismatch'
    if not isinstance(record, dict):
        return False, 'no_canonically_accepted_dossier'
    if record.get('path') != work_item.get('dossier_path'):
        return False, 'dossier_path_changed'
    if record.get('content_sha256') != work_item.get('dossier_content_sha256'):
        return False, 'dossier_content_changed'
    dossier = record.get('doc') or {}
    if dossier.get('expires_at_utc') != work_item.get('dossier_expires_at_utc'):
        return False, 'dossier_expiry_binding_changed'
    return dossier_is_eligible(
        binding=work_item,
        semantic_input=work_item.get('semantic_input') or {},
        dossier_record=record,
        current_binding=current_binding,
        now=now,
    )


def _resolve_v3_dossier_binding(
    *, binding, semantic_input, dossier_record, now=None,
    v3_offline_fixture=False, v3_repo_root=ROOT,
):
    """Derive a binding only from one complete V3 evidence verification.

    No caller-supplied acceptance flag or cached mutable proof is trusted.
    The same exact record, identity, clock and checkout are checked here.
    """
    if not isinstance(binding, dict):
        return None, 'current_deep_identity_missing'
    if not isinstance(dossier_record, dict):
        return None, 'no_canonically_accepted_dossier'
    dossier = dossier_record.get('doc')
    digest = dossier_record.get('content_sha256')
    path = dossier_record.get('path')
    if (not isinstance(dossier, dict)
            or dossier.get('schema') != 'DOSSIER-V3-CANONICAL-V1'
            or not isinstance(digest, str) or len(digest) != 64 or not path):
        return None, 'canonical_dossier_record_invalid'
    if str(dossier.get('appid') or '') != str(binding.get('appid') or ''):
        return None, 'dossier_wrong_appid'
    if not isinstance(semantic_input, dict) or semantic_input.get('title') != dossier.get('title'):
        return None, 'dossier_wrong_work_title'
    if not _cross_stage_release_year_compatible(
        (dossier.get('game_identity') or {}).get('release_year'), semantic_input
    ):
        return None, 'dossier_release_year_missing_or_invalid'
    from dossier_v3_canonical import inspect_accepted
    try:
        accepted = inspect_accepted(
            dossier_record, repo_root=v3_repo_root, now=now or datetime.now(timezone.utc),
            expected_appid=binding.get('appid'),
            expected_title=semantic_input.get('title'),
            offline_fixture=v3_offline_fixture, stage='deep',
        )
        return accepted['binding'], 'eligible'
    except (ValueError, OSError, TypeError, KeyError):
        return None, 'v3_dossier_is_not_canonical_deep_evidence'


def dossier_is_eligible(
    *,
    binding,
    semantic_input,
    dossier_record,
    current_binding,
    now=None,
    pass1_entry=None,
    pass2_state_doc=None,
    lean_sandbox_preview=False,
    lean_offline_fixture=False,
    lean_repo_root=ROOT,
    v3_offline_fixture=False,
    v3_repo_root=ROOT,
):
    """Validate only the current Deep evidence gate.

    Fast/PASS 1 parameters remain accepted for call-site compatibility but are
    intentionally irrelevant to FAST-DOSSIER-DEEP-V1 eligibility.
    """
    del pass1_entry, pass2_state_doc
    now = now or datetime.now(timezone.utc)

    if not isinstance(binding, dict):
        return False, 'current_deep_identity_missing'
    if not isinstance(dossier_record, dict):
        return False, 'no_canonically_accepted_dossier'

    dossier = dossier_record.get('doc')
    digest = dossier_record.get('content_sha256')
    path = dossier_record.get('path')
    if not isinstance(dossier, dict) or not isinstance(digest, str) or len(digest) != 64 or not path:
        return False, 'canonical_dossier_record_invalid'
    if str(dossier.get('appid') or '') != str(binding.get('appid') or ''):
        return False, 'dossier_wrong_appid'

    if dossier.get('schema') == 'DOSSIER-V3-CANONICAL-V1':
        verified_binding, reason = _resolve_v3_dossier_binding(
            binding=binding, semantic_input=semantic_input, dossier_record=dossier_record,
            now=now, v3_repo_root=v3_repo_root, v3_offline_fixture=v3_offline_fixture,
        )
        if verified_binding is None:
            return False, reason
        if current_binding != verified_binding:
            return False, 'dossier_compatibility_binding_mismatch'
        return True, 'eligible'

    if dossier.get('schema') == 'DOSSIER-NOTES-V2-LEAN-FINAL-V1':
        if lean_sandbox_preview:
            from dossier_notes_v2_deep_compat import lean_preview_eligibility
            return lean_preview_eligibility(
                binding=binding, semantic_input=semantic_input,
                dossier_record=dossier_record, current_binding=current_binding, now=now
            )
        from dossier_lean_canonical_dual import inspect_accepted_lean
        if not isinstance(semantic_input, dict) or semantic_input.get('title') != dossier.get('title'):
            return False, 'dossier_wrong_work_title'
        if not _cross_stage_release_year_compatible(
            (dossier.get('game_identity') or {}).get('release_year'), semantic_input
        ):
            return False, 'dossier_release_year_missing_or_invalid'
        try:
            accepted = inspect_accepted_lean(
                dossier_record, repo_root=lean_repo_root,
                now=now, expected_appid=binding.get('appid'),
                expected_title=semantic_input.get('title'),
                offline_fixture=lean_offline_fixture, stage='deep',
            )
        except (ValueError, OSError, TypeError, KeyError):
            return False, 'lean_dossier_is_not_canonical_deep_evidence'
        if current_binding != accepted['binding']:
            return False, 'dossier_compatibility_binding_mismatch'
        return True, 'eligible'

    identity = dossier.get('game_identity')
    if not isinstance(identity, dict) or identity.get('resolution_status') != 'resolved':
        return False, 'dossier_identity_unresolved_or_ambiguous'
    title = semantic_input.get('title')
    if (
        not isinstance(title, str)
        or dossier.get('title') != title
        or identity.get('work_title') != title
    ):
        return False, 'dossier_wrong_work_title'
    corroborators = identity.get('corroborators')
    if not isinstance(corroborators, list) or not any(
        isinstance(item, dict)
        and item.get('kind') == 'appid'
        and str(item.get('value') or '') == str(binding.get('appid') or '')
        for item in corroborators
    ):
        return False, 'dossier_identity_missing_exact_appid_corroborator'
    identity_source_ids = identity.get('identity_source_ids')
    sources = ((dossier.get('provenance') or {}).get('sources') or [])
    sources_by_id = {
        item.get('source_id'): item
        for item in sources
        if isinstance(item, dict) and isinstance(item.get('source_id'), str)
    }
    if (
        not isinstance(identity_source_ids, list)
        or not identity_source_ids
        or any(source_id not in sources_by_id for source_id in identity_source_ids)
        or not any(
            sources_by_id[source_id].get('evidence_role') == 'identity'
            for source_id in identity_source_ids
        )
    ):
        return False, 'dossier_identity_evidence_missing_or_incompatible'
    if not _cross_stage_release_year_compatible(identity.get('release_year'), semantic_input):
        return False, 'dossier_release_year_missing_or_invalid'

    binding_copy = dossier.get('web_evidence_contract_binding')
    if not isinstance(current_binding, dict) or binding_copy != current_binding:
        return False, 'dossier_compatibility_binding_mismatch'

    expires = parse_utc(dossier.get('expires_at_utc'))
    generated = parse_utc(dossier.get('generated_at_utc'))
    if expires is None or expires <= now:
        return False, 'dossier_expired_or_missing_expiry'
    if generated is None or generated > now:
        return False, 'dossier_generated_at_invalid'

    return True, 'eligible'


def _latest_attempt_dossier_sha(entry):
    attempts = list(entry.get('recovery_attempts') or [])
    if attempts:
        return attempts[-1].get('dossier_content_sha256')
    first = entry.get('normal_first_pass') or {}
    return first.get('dossier_content_sha256') or entry.get('dossier_content_sha256')


def _recovery_history_authorization_ids(entry):
    return {
        str(row.get('recovery_authorization_id'))
        for row in (entry.get('recovery_attempts') or [])
        if isinstance(row, dict) and row.get('recovery_authorization_id')
    }


def recovery_authorization_is_live(entry, dossier_record, current_binding):
    if not isinstance(entry, dict) or entry.get('recovery_owned') is not True:
        return False
    auth = entry.get('recovery_authorization')
    if not isinstance(auth, dict) or auth.get('status') != 'authorized':
        return False
    if not _identity_matches_binding(auth, entry):
        return False
    auth_id = auth.get('recovery_authorization_id')
    if not isinstance(auth_id, str) or len(auth_id) != 64:
        return False
    if auth_id in _recovery_history_authorization_ids(entry):
        return False
    if not isinstance(dossier_record, dict):
        return False
    if auth.get('dossier_content_sha256') != dossier_record.get('content_sha256'):
        return False
    if auth.get('dossier_compatibility_binding') != current_binding:
        return False
    if auth.get('recovery_reason') not in RECOVERY_REASONS:
        return False
    if not isinstance(auth.get('recovery_condition_binding'), dict) or not auth.get('recovery_condition_binding'):
        return False
    return True


def authorize_recovery(
    *,
    binding,
    state_doc,
    dossier_record,
    current_binding,
    recovery_reason,
    recovery_condition_binding,
    authorized_at_utc=None,
):
    if recovery_reason not in RECOVERY_REASONS:
        raise ValueError('unsupported Deep recovery reason')
    if not isinstance(recovery_condition_binding, dict) or not recovery_condition_binding:
        raise ValueError('Deep recovery requires a concrete recovery_condition_binding')

    state = deepcopy(state_doc)
    state.setdefault('entries', {})
    entry = matching_state_entry(binding, state)
    if entry is None:
        raise ValueError('Deep recovery authorization requires a consumed normal first pass')
    if entry.get('authoritative_completed') is True:
        raise ValueError('authoritative Deep completion cannot enter recovery')
    if entry.get('recovery_owned') is not True:
        raise ValueError('Deep identity is not recovery-owned')

    semantic_input = recovery_condition_binding.get('semantic_input')
    if not isinstance(semantic_input, dict):
        raise ValueError('recovery_condition_binding must include current semantic_input')
    eligible, reason = dossier_is_eligible(
        binding=binding,
        semantic_input=semantic_input,
        dossier_record=dossier_record,
        current_binding=current_binding,
    )
    if not eligible:
        raise ValueError(f'current Dossier cannot authorize Deep recovery: {reason}')

    digest = dossier_record['content_sha256']
    if (
        recovery_reason == 'materially_changed_canonically_accepted_dossier_or_evidence'
        and digest == _latest_attempt_dossier_sha(entry)
    ):
        raise ValueError('material Dossier/evidence recovery requires a changed canonical Dossier digest')

    material = {
        **{field: binding[field] for field in PASS1_IDENTITY_FIELDS},
        'dossier_content_sha256': digest,
        'dossier_compatibility_binding': deepcopy(current_binding),
        'recovery_reason': recovery_reason,
        'recovery_condition_binding': deepcopy(recovery_condition_binding),
    }
    recovery_authorization_id = canonical_sha256(material)
    if recovery_authorization_id in _recovery_history_authorization_ids(entry):
        raise ValueError('recovery authorization must be fresh and cannot replay a consumed authorization')

    existing_auth = entry.get('recovery_authorization')
    if isinstance(existing_auth, dict) and existing_auth.get('status') == 'authorized':
        if existing_auth.get('recovery_authorization_id') == recovery_authorization_id:
            return state, deepcopy(existing_auth)
        # A stale/unusable authorization may be superseded only by a different
        # concrete GitHub-owned condition binding. No attempt is consumed here.

    authorized_at_utc = authorized_at_utc or datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    auth = {
        **{field: binding[field] for field in PASS1_IDENTITY_FIELDS},
        'recovery_authorization_id': recovery_authorization_id,
        'status': 'authorized',
        'recovery_reason': recovery_reason,
        'recovery_condition_binding': deepcopy(recovery_condition_binding),
        'dossier_content_sha256': digest,
        'dossier_compatibility_binding': deepcopy(current_binding),
        'authorized_at_utc': authorized_at_utc,
    }
    state['entries'][binding['family_id']]['recovery_authorization'] = auth
    return state, deepcopy(auth)


def make_work_item(
    binding,
    queue_row,
    dossier_record,
    current_binding,
    *,
    work_mode='normal_first_pass',
    recovery_authorization=None,
):
    semantic_input = _semantic_input(queue_row)
    digest = dossier_record['content_sha256']
    dossier = dossier_record['doc']
    recovery_authorization = recovery_authorization if isinstance(recovery_authorization, dict) else None
    recovery_authorization_id = (
        recovery_authorization.get('recovery_authorization_id')
        if recovery_authorization else None
    )
    recovery_reason = recovery_authorization.get('recovery_reason') if recovery_authorization else None
    recovery_condition_binding = (
        deepcopy(recovery_authorization.get('recovery_condition_binding'))
        if recovery_authorization else None
    )
    score_contract = deepcopy(SCORE_EVIDENCE_CONTRACT)
    auth = authorization_id(
        binding,
        digest,
        current_binding,
        work_mode=work_mode,
        recovery_authorization_id=recovery_authorization_id,
        score_evidence_contract_value=score_contract,
    )
    prefix = f"{binding['semantic_generation_id'][:16]}--{binding['work_id']}--{auth}"
    return {
        **binding,
        'work_mode': work_mode,
        'semantic_input': semantic_input,
        'dossier_path': dossier_record['path'],
        'dossier_content_sha256': digest,
        'dossier_compatibility_binding': deepcopy(current_binding),
        'dossier_expires_at_utc': dossier['expires_at_utc'],
        'recovery_authorization_id': recovery_authorization_id,
        'recovery_reason': recovery_reason,
        'recovery_condition_binding': recovery_condition_binding,
        'score_evidence_contract': score_contract,
        'authorization_id': auth,
        'result_submission_path': f'data/ai_inbox/progressive_pass2/results/{prefix}.json',
        'terminal_execution_submission_path': (
            f'data/ai_inbox/progressive_pass2/execution_receipts/{prefix}.json'
        ),
    }



def make_legacy_reanalysis_work_item(manifest, target):
    binding = {field: target.get(field) for field in PASS1_IDENTITY_FIELDS}
    missing = [field for field, value in binding.items() if not isinstance(value, str) or not value]
    if missing:
        raise ValueError(f'legacy Deep reanalysis target binding is incomplete: {missing}')
    provenance = migration_provenance(manifest, target)
    auth = authorization_id(
        binding,
        target['dossier_content_sha256'],
        target['dossier_compatibility_binding'],
        work_mode=LEGACY_REANALYSIS_MODE,
        migration_provenance_value=provenance,
    )
    prefix = f"{binding['semantic_generation_id'][:16]}--{binding['work_id']}--{auth}"
    return {
        **binding,
        'work_mode': LEGACY_REANALYSIS_MODE,
        'migration_sequence': target.get('sequence'),
        'semantic_input': deepcopy(target.get('semantic_input') or {}),
        'dossier_path': target['dossier_path'],
        'dossier_content_sha256': target['dossier_content_sha256'],
        'dossier_compatibility_binding': deepcopy(target['dossier_compatibility_binding']),
        'dossier_expires_at_utc': target['dossier_expires_at_utc'],
        'recovery_authorization_id': None,
        'recovery_reason': None,
        'recovery_condition_binding': None,
        'migration_provenance': provenance,
        'authorization_id': auth,
        'result_submission_path': f'data/ai_inbox/progressive_pass2/results/{prefix}.json',
        'terminal_execution_submission_path': (
            f'data/ai_inbox/progressive_pass2/execution_receipts/{prefix}.json'
        ),
    }


def legacy_reanalysis_attempts(entry, migration_id=None):
    rows = list((entry or {}).get('legacy_reanalysis_attempts') or [])
    if migration_id is None:
        return rows
    return [
        row for row in rows
        if isinstance(row, dict)
        and ((row.get('migration_provenance') or {}).get('migration_id') == migration_id)
    ]


def legacy_reanalysis_target_status(entry, target, migration_id):
    attempts = legacy_reanalysis_attempts(entry, migration_id)
    for attempt in reversed(attempts):
        provenance = attempt.get('migration_provenance') or {}
        if provenance.get('migration_target_id') != target.get('target_id'):
            continue
        if attempt.get('outcome') in AUTHORITATIVE_OUTCOMES:
            return 'accepted_completed', attempt
        if attempt.get('outcome') == 'analysis_incomplete':
            return 'accepted_incomplete', attempt
    prior = target.get('prior_revision') or {}
    if not isinstance(entry, dict):
        return 'stale_or_missing_prior', None
    if entry.get('authorization_id') != prior.get('authorization_id'):
        return 'stale_or_missing_prior', None
    if entry.get('outcome') != prior.get('outcome'):
        return 'stale_or_missing_prior', None
    return 'pending', None


def legacy_reanalysis_work_and_metrics(state_doc, manifest=None):
    manifest = manifest if manifest is not None else load_legacy_reanalysis_manifest()
    if not manifest:
        return [], {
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
    migration_id = manifest['migration_id']
    work = []
    metrics = {
        'migration_id': migration_id,
        'migration_authority_commit': manifest['migration_authority_commit'],
        'total_count': len(manifest.get('targets') or []),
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
        'complete': False,
    }
    accepted_times = []
    for target in manifest.get('targets') or []:
        entry = (state_doc.get('entries') or {}).get(target.get('family_id'))
        status, attempt = legacy_reanalysis_target_status(entry, target, migration_id)
        if status == 'pending':
            item = make_legacy_reanalysis_work_item(manifest, target)
            work.append(item)
            metrics['pending_count'] += 1
            if Path(item['result_submission_path']).exists() or Path(item['terminal_execution_submission_path']).exists():
                metrics['submitted_count'] += 1
            continue
        if status == 'stale_or_missing_prior':
            metrics['stale_or_missing_prior_count'] += 1
            continue
        metrics['accepted_count'] += 1
        accepted_at = attempt.get('accepted_at_utc') if isinstance(attempt, dict) else None
        if accepted_at:
            accepted_times.append(accepted_at)
        if status == 'accepted_incomplete':
            metrics['incomplete_count'] += 1
            continue
        metrics['accepted_completed_count'] += 1
        if attempt.get('migration_result_changed') is True:
            metrics['changed_result_count'] += 1
        else:
            metrics['unchanged_result_count'] += 1
        if attempt.get('migration_fit_outcome_changed') is True:
            metrics['changed_fit_outcome_count'] += 1
        else:
            metrics['unchanged_fit_outcome_count'] += 1
        assessment = attempt.get('negative_assessment') or {}
        findings = list(assessment.get('findings') or [])
        if any(row.get('disposition') == 'confirmed_personal_risk' for row in findings if isinstance(row, dict)):
            metrics['confirmed_risk_count'] += 1
        elif any(row.get('disposition') == 'caution' for row in findings if isinstance(row, dict)):
            metrics['caution_count'] += 1
        elif assessment.get('status') == 'completed':
            metrics['completed_no_relevant_negative_count'] += 1
    metrics['last_accepted_at_utc'] = max(accepted_times) if accepted_times else None
    metrics['complete'] = metrics['accepted_count'] == metrics['total_count']
    return work, metrics



def score_explainability_migration_attempts(entry, migration_id=None):
    rows = list((entry or {}).get('score_explainability_migration_attempts') or [])
    if migration_id is None:
        return rows
    return [
        row for row in rows
        if isinstance(row, dict)
        and ((row.get('score_migration_provenance') or {}).get('migration_id') == migration_id)
    ]


def score_explainability_target_status(entry, item, migration_id):
    target_id = (item.get('score_migration_provenance') or {}).get('migration_target_id')
    for attempt in reversed(score_explainability_migration_attempts(entry, migration_id)):
        provenance = attempt.get('score_migration_provenance') or {}
        if provenance.get('migration_target_id') != target_id:
            continue
        if attempt.get('outcome') in AUTHORITATIVE_OUTCOMES:
            return 'accepted_completed', attempt
        if attempt.get('outcome') == 'analysis_incomplete':
            return 'accepted_incomplete', attempt
    if not isinstance(entry, dict):
        return 'stale_or_missing_prior', None
    if score_explainability_status(entry) == 'linked_v1':
        return 'already_compliant', entry
    provenance = item.get('score_migration_provenance') or {}
    if (
        entry.get('authorization_id') != provenance.get('prior_authorization_id')
        or entry.get('outcome') != 'analyzed_fit'
        or entry.get('authoritative_completed') is not True
    ):
        return 'stale_or_missing_prior', None
    return 'pending', None


def score_explainability_work_and_metrics(state_doc, manifest=None, *, repo_root=ROOT):
    manifest = manifest if manifest is not None else load_score_explainability_manifest()
    if not manifest:
        return [], {
            'migration_id': None,
            'migration_authority_commit': None,
            'total_count': 0,
            'pending_count': 0,
            'submitted_count': 0,
            'accepted_count': 0,
            'accepted_completed_count': 0,
            'incomplete_count': 0,
            'already_compliant_count': 0,
            'stale_or_missing_prior_count': 0,
            'complete': True,
            'exhausted': False,
        }, {}
    frozen = _score_explainability_frozen_scope(manifest, repo_root=repo_root)
    migration_id = manifest['migration_id']
    metrics = {
        'migration_id': migration_id,
        'migration_authority_commit': manifest['migration_authority_commit'],
        'total_count': len(frozen['items']),
        'pending_count': 0,
        'submitted_count': 0,
        'accepted_count': 0,
        'accepted_completed_count': 0,
        'incomplete_count': 0,
        'already_compliant_count': 0,
        'stale_or_missing_prior_count': 0,
        'last_accepted_at_utc': None,
        'complete': False,
        'exhausted': False,
    }
    work = []
    accepted_times = []
    for item in frozen['items']:
        entry = (state_doc.get('entries') or {}).get(item['family_id'])
        status, attempt = score_explainability_target_status(entry, item, migration_id)
        if status == 'pending':
            work.append(deepcopy(item))
            metrics['pending_count'] += 1
            if Path(item['result_submission_path']).exists() or Path(item['terminal_execution_submission_path']).exists():
                metrics['submitted_count'] += 1
            continue
        if status == 'stale_or_missing_prior':
            metrics['stale_or_missing_prior_count'] += 1
            continue
        metrics['accepted_count'] += 1
        accepted_at = attempt.get('accepted_at_utc') if isinstance(attempt, dict) else None
        if accepted_at:
            accepted_times.append(accepted_at)
        if status == 'accepted_incomplete':
            metrics['incomplete_count'] += 1
        elif status == 'already_compliant':
            metrics['already_compliant_count'] += 1
            metrics['accepted_completed_count'] += 1
        else:
            metrics['accepted_completed_count'] += 1
    metrics['last_accepted_at_utc'] = max(accepted_times) if accepted_times else None
    metrics['complete'] = metrics['accepted_count'] == metrics['total_count']
    # Exhausting executable frozen targets is not the same as accepting them all.
    # A stale prior revision stays unresolved (no invented acceptance or retry),
    # but must not globally starve unrelated normal Deep work.
    metrics['exhausted'] = (
        not metrics['complete']
        and metrics['pending_count'] == 0
        and metrics['stale_or_missing_prior_count'] > 0
    )
    return work, metrics, frozen

def recompute_eligibility(
    *,
    context_rows,
    projection_doc,
    queue_rows,
    pass1_state_doc,
    pass2_state_doc,
    current_binding,
    dossier_loader=canonical_dossier_loader,
    now=None,
    lean_offline_fixture=False,
    lean_repo_root=ROOT,
    v3_offline_fixture=False,
    v3_repo_root=ROOT,
):
    now = now or datetime.now(timezone.utc)
    generation, bindings, queue_by_family = progressive_pass1.current_bindings(
        context_rows,
        projection_doc,
        queue_rows,
    )
    items = []
    counts = {
        'deep_total_current_coverage_target': 0,
        'deep_first_pass_attempted_count': 0,
        'deep_authoritative_completed_count': 0,
        'deep_completed_fit_count': 0,
        'deep_completed_not_fit_count': 0,
        'deep_incomplete_or_recovery_count': 0,
        'deep_waiting_for_dossier_count': 0,
        'deep_ready_or_pending_count': 0,
        'deep_normal_first_pass_remaining_count': 0,
        'deep_remaining_until_all_authoritative_count': 0,
        'deep_normal_first_pass_complete': False,
        'deep_all_current_authoritative_complete': False,
        'recovery_owned_count': 0,
        'recovery_eligible_count': 0,
        'recovery_pending_count': 0,
        # Compatibility counters retained for existing operational surfaces.
        'current_analysis_incomplete_count': 0,
        'dossier_waiting_count': 0,
        'pass2_attempted_count': 0,
        'pass2_eligible_count': 0,
    }
    reasons = {}

    for context in context_rows:
        family_id = str(context.get('family_id') or '')
        binding = bindings.get(family_id)
        if binding is None:
            continue
        counts['deep_total_current_coverage_target'] += 1
        pass1_entry = progressive_pass1.matching_state_entry(binding, pass1_state_doc)
        if pass1_entry is not None and pass1_entry.get('outcome') == 'analysis_incomplete':
            counts['current_analysis_incomplete_count'] += 1

        entry = matching_state_entry(binding, pass2_state_doc)
        if entry is not None:
            counts['deep_first_pass_attempted_count'] += 1
            counts['pass2_attempted_count'] += 1
            if entry.get('authoritative_completed') is True and entry.get('outcome') in AUTHORITATIVE_OUTCOMES:
                counts['deep_authoritative_completed_count'] += 1
                if entry.get('outcome') == 'analyzed_fit':
                    counts['deep_completed_fit_count'] += 1
                else:
                    counts['deep_completed_not_fit_count'] += 1
                reasons[family_id] = 'deep_authoritative_completed'
                continue
            counts['deep_incomplete_or_recovery_count'] += 1

        queue_row = queue_by_family.get(family_id) or {}
        semantic_input = _semantic_input(queue_row)
        dossier_record = dossier_loader(binding['appid'])
        item_binding = current_binding
        if isinstance(dossier_record, dict) and (dossier_record.get('doc') or {}).get('schema') == 'DOSSIER-NOTES-V2-LEAN-FINAL-V1':
            from dossier_lean_canonical_dual import inspect_accepted_lean
            try:
                accepted_lean = inspect_accepted_lean(
                    dossier_record, repo_root=lean_repo_root, now=now,
                    expected_appid=binding['appid'], expected_title=semantic_input.get('title'),
                    offline_fixture=lean_offline_fixture, stage='deep',
                )
                item_binding = accepted_lean['binding']
            except (ValueError, OSError, TypeError, KeyError):
                pass  # Fail closed in dossier_is_eligible; never rebind on a schema label.
        if isinstance(dossier_record, dict) and (dossier_record.get('doc') or {}).get('schema') == 'DOSSIER-V3-CANONICAL-V1':
            verified_binding, dossier_reason = _resolve_v3_dossier_binding(
                binding=binding, semantic_input=semantic_input, dossier_record=dossier_record,
                now=now, v3_repo_root=v3_repo_root, v3_offline_fixture=v3_offline_fixture,
            )
            dossier_ok = verified_binding is not None
            if dossier_ok:
                item_binding = verified_binding
        else:
            dossier_ok, dossier_reason = dossier_is_eligible(
                binding=binding,
                semantic_input=semantic_input,
                dossier_record=dossier_record,
                current_binding=item_binding,
                now=now,
                lean_offline_fixture=lean_offline_fixture,
                lean_repo_root=lean_repo_root,
                v3_offline_fixture=v3_offline_fixture,
                v3_repo_root=v3_repo_root,
            )

        if entry is None:
            if not dossier_ok:
                counts['deep_waiting_for_dossier_count'] += 1
                reasons[family_id] = dossier_reason
                continue
            items.append(
                make_work_item(
                    binding,
                    queue_row,
                    dossier_record,
                    item_binding,
                    work_mode='normal_first_pass',
                )
            )
            counts['deep_ready_or_pending_count'] += 1
            reasons[family_id] = 'eligible_normal_first_pass'
            continue

        # Any unresolved consumed normal first pass is recovery-owned. It is never
        # silently re-emitted into normal work, regardless of Fast state or time.
        auth = entry.get('recovery_authorization')
        if not dossier_ok:
            counts['recovery_owned_count'] += 1
            reasons[family_id] = f'recovery_owned_{dossier_reason}'
            continue
        if not recovery_authorization_is_live(entry, dossier_record, item_binding):
            counts['recovery_owned_count'] += 1
            reasons[family_id] = 'recovery_owned_fresh_authorization_required'
            continue

        items.append(
            make_work_item(
                binding,
                queue_row,
                dossier_record,
                item_binding,
                work_mode='recovery',
                recovery_authorization=auth,
            )
        )
        counts['recovery_eligible_count'] += 1
        counts['recovery_pending_count'] += 1
        counts['deep_ready_or_pending_count'] += 1
        reasons[family_id] = 'eligible_recovery_authorization'

    counts['deep_normal_first_pass_remaining_count'] = (
        counts['deep_total_current_coverage_target'] - counts['deep_first_pass_attempted_count']
    )
    counts['deep_remaining_until_all_authoritative_count'] = (
        counts['deep_total_current_coverage_target'] - counts['deep_authoritative_completed_count']
    )
    counts['deep_normal_first_pass_complete'] = counts['deep_normal_first_pass_remaining_count'] == 0
    counts['deep_all_current_authoritative_complete'] = counts['deep_remaining_until_all_authoritative_count'] == 0
    counts['dossier_waiting_count'] = counts['deep_waiting_for_dossier_count']
    counts['pass2_eligible_count'] = len(items)

    return {
        'semantic_generation_id': generation['semantic_generation_id'],
        'semantic_bindings': generation['bindings'],
        'profile_pin': generation['profile_pin'],
        'items': items,
        'counts': counts,
        'reasons': reasons,
    }


def _identity_matches(doc, work_item, contract_name):
    if not isinstance(doc, dict):
        return False
    if doc.get('schema_version') != 1 or doc.get('contract') != contract_name:
        return False
    for field in IMMUTABLE_RESULT_FIELDS:
        if str(doc.get(field) or '') != str(work_item.get(field) or ''):
            return False
    if doc.get('dossier_compatibility_binding') != work_item.get('dossier_compatibility_binding'):
        return False
    if doc.get('recovery_condition_binding') != work_item.get('recovery_condition_binding'):
        return False
    if doc.get('migration_provenance') != work_item.get('migration_provenance'):
        return False
    if doc.get('score_migration_provenance') != work_item.get('score_migration_provenance'):
        return False
    if doc.get('score_evidence_contract') != work_item.get('score_evidence_contract'):
        return False
    run_anchor = work_item.get('_run_start_anchor_commit')
    if run_anchor is not None and doc.get('run_start_anchor_commit') != run_anchor:
        return False
    run_commit = work_item.get('_run_start_authority_commit')
    if run_commit is not None and doc.get('run_start_authority_commit') != run_commit:
        return False
    run_started = work_item.get('_run_started_at_utc')
    if run_started is not None and doc.get('run_started_at_utc') != run_started:
        return False
    return True


def _attempt_base(work_item, outcome, accepted_at_utc, source):
    attempt = {
        **{field: work_item[field] for field in PASS1_IDENTITY_FIELDS},
        'profile_semantic_sha256': work_item.get('profile_semantic_sha256'),
        'dossier_content_sha256': work_item['dossier_content_sha256'],
        'dossier_compatibility_binding': deepcopy(work_item['dossier_compatibility_binding']),
        'authorization_id': work_item['authorization_id'],
        'work_mode': work_item['work_mode'],
        'recovery_authorization_id': work_item.get('recovery_authorization_id'),
        'recovery_reason': work_item.get('recovery_reason'),
        'recovery_condition_binding': deepcopy(work_item.get('recovery_condition_binding')),
        'migration_provenance': deepcopy(work_item.get('migration_provenance')),
        'outcome': outcome,
        'analysis_issue_code': None,
        'attempt_consumption_source': source,
        'accepted_at_utc': accepted_at_utc,
        'run_start_anchor_commit': work_item.get('_run_start_anchor_commit'),
        'run_start_authority_commit': work_item.get('_run_start_authority_commit'),
        'run_started_at_utc': work_item.get('_run_started_at_utc'),
        'work_authority_commit': work_item.get('_work_authority_commit'),
    }
    if work_item.get('score_migration_provenance') is not None:
        attempt['score_migration_provenance'] = deepcopy(work_item.get('score_migration_provenance'))
    if work_item.get('score_evidence_contract') is not None:
        attempt['score_evidence_contract'] = deepcopy(work_item.get('score_evidence_contract'))
    return attempt


def semantic_contract_failure_attempt(work_item, reason, accepted_at_utc=None):
    accepted_at_utc = accepted_at_utc or datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    attempt = _attempt_base(
        work_item,
        'analysis_incomplete',
        accepted_at_utc,
        SEMANTIC_CONTRACT_FAILURE_ATTEMPT_SOURCE,
    )
    attempt['analysis_issue_code'] = 'terminal_execution_failure'
    attempt['semantic_contract_failure_reason'] = str(reason)
    return attempt


def _migration_result_changed(work_item, attempt):
    provenance = work_item.get('migration_provenance') or {}
    if work_item.get('work_mode') != LEGACY_REANALYSIS_MODE:
        return None
    if attempt.get('outcome') != provenance.get('prior_outcome'):
        return True
    findings = list((attempt.get('negative_assessment') or {}).get('findings') or [])
    if findings:
        return True
    if attempt.get('outcome') == 'analyzed_fit':
        return any((
            attempt.get('fit_level') != provenance.get('prior_fit_level'),
            attempt.get('confidence') != provenance.get('prior_confidence'),
            attempt.get('taste_factors') != provenance.get('prior_taste_factors'),
        ))
    if attempt.get('outcome') == 'analyzed_not_fit':
        return any((
            attempt.get('confidence') != provenance.get('prior_confidence'),
            attempt.get('not_fit_basis') != provenance.get('prior_not_fit_basis'),
            list(attempt.get('not_fit_evidence') or [])
            != list(provenance.get('preserved_not_fit_evidence') or []),
        ))
    return None


def normalize_result(doc, work_item, accepted_at_utc=None):
    if not _identity_matches(doc, work_item, 'PROGRESSIVE-PASS2-RESULT-V1'):
        raise ValueError('Deep result identity does not exactly match prepared work')
    outcome = doc.get('outcome')
    if outcome not in OUTCOMES:
        raise ValueError(f'unknown Deep outcome: {outcome!r}')

    accepted_at_utc = accepted_at_utc or datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    base = _attempt_base(work_item, outcome, accepted_at_utc, 'accepted_result')
    if outcome == 'analyzed_fit':
        negative_assessment = normalize_negative_assessment(doc.get('negative_assessment'), work_item)
        fit_level = doc.get('fit_level')
        confidence = doc.get('confidence')
        if fit_level not in FIT_LEVELS:
            raise ValueError('Deep analyzed_fit requires strong/moderate fit_level')
        if confidence not in CONFIDENCE:
            raise ValueError('Deep analyzed_fit requires medium/high confidence')
        evidence = progressive_pass1._validate_text_list(
            'positive_evidence', doc.get('positive_evidence'), require_nonempty=True
        )
        if work_item.get('work_mode') == LEGACY_REANALYSIS_MODE:
            preserved = list((work_item.get('migration_provenance') or {}).get('preserved_positive_evidence') or [])
            if not preserved:
                raise ValueError('legacy Deep reanalysis cannot create fit without preserved accepted positives')
            if evidence != preserved:
                raise ValueError('legacy Deep reanalysis fit must reuse exact preserved positive evidence')
        factors = doc.get('taste_factors')
        validate_taste_factors(factors)
        score_findings = None
        if work_item.get('score_evidence_contract') == SCORE_EVIDENCE_CONTRACT:
            score_findings = normalize_score_findings(doc.get('score_findings'), work_item, factors)
        elif 'score_findings' in doc or doc.get('score_evidence_contract') is not None:
            raise ValueError('legacy Deep work cannot invent score evidence binding')
        requires_base = bool(
            ((work_item.get('semantic_input') or {}).get('semantic_condition') or {}).get(
                'requires_ai_base_support'
            )
        )
        if requires_base and doc.get('base_support_compatible') is not True:
            raise ValueError('Deep analyzed_fit addon requires base_support_compatible=true')
        base.update({
            'fit_level': fit_level,
            'confidence': confidence,
            'positive_evidence': evidence,
            'taste_factors': deepcopy(factors),
            'score_findings': deepcopy(score_findings) if score_findings is not None else None,
            'score_explainability_status': 'linked_v1' if score_findings is not None else 'migration_required',
            'base_support_compatible': True if requires_base else None,
            'negative_assessment': deepcopy(negative_assessment),
        })
        if base.get('score_findings') is None:
            base.pop('score_findings', None)
        if work_item.get('work_mode') == LEGACY_REANALYSIS_MODE:
            base['migration_result_changed'] = _migration_result_changed(work_item, base)
            base['migration_fit_outcome_changed'] = (
                base.get('outcome') != (work_item.get('migration_provenance') or {}).get('prior_outcome')
            )
        return base

    if outcome == 'analyzed_not_fit':
        negative_assessment = normalize_negative_assessment(doc.get('negative_assessment'), work_item)
        confidence = doc.get('confidence')
        basis = doc.get('not_fit_basis')
        if confidence not in CONFIDENCE:
            raise ValueError('Deep analyzed_not_fit requires medium/high confidence')
        if basis not in NOT_FIT_BASES:
            raise ValueError('Deep analyzed_not_fit requires completed not-fit basis')
        if basis == 'confirmed_personal_negative' and confidence != 'high':
            raise ValueError('confirmed personal negative requires high confidence')
        evidence = progressive_pass1._validate_text_list(
            'not_fit_evidence', doc.get('not_fit_evidence'), require_nonempty=True
        )
        if work_item.get('work_mode') == LEGACY_REANALYSIS_MODE:
            provenance = work_item.get('migration_provenance') or {}
            if provenance.get('prior_outcome') == 'analyzed_not_fit':
                preserved = list(provenance.get('preserved_not_fit_evidence') or [])
                if not preserved or any(row not in evidence for row in preserved):
                    raise ValueError('legacy Deep reanalysis not-fit must retain the accepted prior not-fit baseline')
        if basis == 'confirmed_personal_negative':
            confirmed = [
                row for row in negative_assessment.get('findings') or []
                if row.get('disposition') == 'confirmed_personal_risk'
            ]
            if negative_assessment.get('status') != 'completed' or not confirmed:
                raise ValueError('confirmed personal negative requires a completed Deep negative assessment with a confirmed personal risk')
        base.update({
            'confidence': confidence,
            'not_fit_basis': basis,
            'not_fit_evidence': evidence,
            'negative_assessment': deepcopy(negative_assessment),
        })
        if work_item.get('work_mode') == LEGACY_REANALYSIS_MODE:
            base['migration_result_changed'] = _migration_result_changed(work_item, base)
            base['migration_fit_outcome_changed'] = (
                base.get('outcome') != (work_item.get('migration_provenance') or {}).get('prior_outcome')
            )
        return base

    if 'negative_assessment' in doc:
        raise ValueError('Deep analysis_incomplete must not publish negative_assessment')
    issue = doc.get('issue_code')
    if issue not in INCOMPLETE_CODES:
        raise ValueError('Deep analysis_incomplete has unsupported issue_code')
    base['analysis_issue_code'] = issue
    return base


def normalize_terminal_execution_receipt(doc, work_item, accepted_at_utc=None, source_sha256=None):
    if not _identity_matches(doc, work_item, 'PROGRESSIVE-PASS2-EXECUTION-RECEIPT-V1'):
        raise ValueError('Deep execution receipt identity does not exactly match prepared work')
    if doc.get('execution_status') != 'executed_no_accepted_result':
        raise ValueError('Deep execution receipt does not prove an executed terminal attempt')
    reason = doc.get('terminal_reason')
    if reason not in TERMINAL_REASONS:
        raise ValueError('Deep execution receipt terminal_reason is unsupported')
    started = parse_utc(doc.get('execution_started_at_utc'))
    finished = parse_utc(doc.get('execution_finished_at_utc'))
    if started is None or finished is None or finished < started:
        raise ValueError('Deep execution receipt timestamps are invalid')

    accepted_at_utc = accepted_at_utc or datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    attempt = _attempt_base(
        work_item,
        'analysis_incomplete',
        accepted_at_utc,
        'terminal_execution_receipt',
    )
    attempt['analysis_issue_code'] = reason
    canonical_receipt = {
        'schema_version': 2,
        'contract': 'PROGRESSIVE-PASS2-CANONICAL-EXECUTION-RECEIPT-V2',
        **{field: work_item[field] for field in PASS1_IDENTITY_FIELDS},
        'dossier_content_sha256': work_item['dossier_content_sha256'],
        'dossier_compatibility_binding': deepcopy(work_item['dossier_compatibility_binding']),
        'authorization_id': work_item['authorization_id'],
        'work_mode': work_item['work_mode'],
        'recovery_authorization_id': work_item.get('recovery_authorization_id'),
        'recovery_reason': work_item.get('recovery_reason'),
        'recovery_condition_binding': deepcopy(work_item.get('recovery_condition_binding')),
        'migration_provenance': deepcopy(work_item.get('migration_provenance')),
        'execution_status': 'executed_no_accepted_result',
        'execution_started_at_utc': doc['execution_started_at_utc'],
        'execution_finished_at_utc': doc['execution_finished_at_utc'],
        'terminal_reason': reason,
        'source_transport_sha256': source_sha256,
        'accepted_at_utc': accepted_at_utc,
        'run_start_anchor_commit': work_item.get('_run_start_anchor_commit'),
        'run_start_authority_commit': work_item.get('_run_start_authority_commit'),
        'run_started_at_utc': work_item.get('_run_started_at_utc'),
    }
    if work_item.get('score_migration_provenance') is not None:
        canonical_receipt['score_migration_provenance'] = deepcopy(work_item.get('score_migration_provenance'))
    if work_item.get('score_evidence_contract') is not None:
        canonical_receipt['score_evidence_contract'] = deepcopy(work_item.get('score_evidence_contract'))
    return attempt, canonical_receipt


def _work_by_artifact_name(work_doc, path_field):
    return {
        Path(item.get(path_field) or '').name: item
        for item in (work_doc.get('items') or [])
        if isinstance(item, dict) and item.get(path_field)
    }


def _attempt_authorization_status(existing, work_item):
    mode = work_item.get('work_mode')
    if mode == 'normal_first_pass':
        return 'new' if existing is None else 'replay'
    if mode == SCORE_EXPLAINABILITY_MODE:
        if existing is None:
            return 'unauthorized'
        provenance = work_item.get('score_migration_provenance') or {}
        migration_id = provenance.get('migration_id')
        target_id = provenance.get('migration_target_id')
        for attempt in score_explainability_migration_attempts(existing, migration_id):
            attempt_provenance = attempt.get('score_migration_provenance') or {}
            if (
                attempt_provenance.get('migration_target_id') == target_id
                and attempt.get('authorization_id') == work_item.get('authorization_id')
            ):
                return 'replay'
        if existing.get('authorization_id') != provenance.get('prior_authorization_id'):
            return 'unauthorized'
        if existing.get('authoritative_completed') is not True or existing.get('outcome') != 'analyzed_fit':
            return 'unauthorized'
        if score_explainability_status(existing) != 'migration_required':
            return 'unauthorized'
        return 'new'
    if mode == LEGACY_REANALYSIS_MODE:
        if existing is None:
            return 'unauthorized'
        provenance = work_item.get('migration_provenance') or {}
        migration_id = provenance.get('migration_id')
        target_id = provenance.get('migration_target_id')
        for attempt in legacy_reanalysis_attempts(existing, migration_id):
            attempt_provenance = attempt.get('migration_provenance') or {}
            if (
                attempt_provenance.get('migration_target_id') == target_id
                and attempt.get('authorization_id') == work_item.get('authorization_id')
            ):
                return 'replay'
        if existing.get('authorization_id') != provenance.get('prior_authorization_id'):
            return 'unauthorized'
        if existing.get('authoritative_completed') is not True:
            return 'unauthorized'
        if existing.get('outcome') != provenance.get('prior_outcome'):
            return 'unauthorized'
        return 'new'
    if mode != 'recovery' or existing is None:
        return 'unauthorized'
    recovery_authorization_id = work_item.get('recovery_authorization_id')
    if recovery_authorization_id in _recovery_history_authorization_ids(existing):
        return 'replay'

    # Exact run-start authority is immutable for the invocation. A later mutable
    # authorization projection must not invalidate work that was authorized then.
    if work_item.get('_run_start_authority_verified') is True:
        return 'new' if existing.get('recovery_owned') is True else 'unauthorized'

    auth = existing.get('recovery_authorization')
    if not isinstance(auth, dict) or auth.get('status') != 'authorized':
        return 'unauthorized'
    if auth.get('recovery_authorization_id') != recovery_authorization_id:
        return 'unauthorized'
    if auth.get('recovery_reason') != work_item.get('recovery_reason'):
        return 'unauthorized'
    if auth.get('recovery_condition_binding') != work_item.get('recovery_condition_binding'):
        return 'unauthorized'
    if auth.get('dossier_content_sha256') != work_item.get('dossier_content_sha256'):
        return 'unauthorized'
    if auth.get('dossier_compatibility_binding') != work_item.get('dossier_compatibility_binding'):
        return 'unauthorized'
    return 'new'

def _apply_attempt(existing, work_item, attempt):
    authoritative = attempt.get('outcome') in AUTHORITATIVE_OUTCOMES
    if work_item.get('work_mode') == 'normal_first_pass':
        if existing is not None:
            raise ValueError('normal Deep first pass cannot overwrite existing current state')
        entry = {
            **{field: work_item[field] for field in PASS1_IDENTITY_FIELDS},
            'profile_semantic_sha256': work_item.get('profile_semantic_sha256'),
            'pass2_attempted': True,
            'normal_first_pass_attempted': True,
            'authoritative_completed': authoritative,
            'outcome': attempt['outcome'],
            'analysis_issue_code': attempt.get('analysis_issue_code'),
            'attempt_consumption_source': attempt.get('attempt_consumption_source'),
            'accepted_at_utc': attempt.get('accepted_at_utc'),
            'work_authority_commit': attempt.get('work_authority_commit'),
            'dossier_content_sha256': attempt.get('dossier_content_sha256'),
            'dossier_compatibility_binding': deepcopy(attempt.get('dossier_compatibility_binding')),
            'authorization_id': attempt.get('authorization_id'),
            'work_mode': 'normal_first_pass',
            'recovery_authorization_id': None,
            'recovery_reason': None,
            'recovery_condition_binding': None,
            'normal_first_pass': deepcopy(attempt),
            'recovery_attempts': [],
            'recovery_owned': not authoritative,
            'recovery_authorization': None,
        }
        for field in (
            'fit_level', 'confidence', 'positive_evidence', 'taste_factors',
            'score_evidence_contract', 'score_findings', 'score_explainability_status',
            'base_support_compatible', 'not_fit_basis', 'not_fit_evidence',
            'negative_assessment',
        ):
            if field in attempt:
                entry[field] = deepcopy(attempt[field])
        return entry

    if work_item.get('work_mode') == SCORE_EXPLAINABILITY_MODE:
        if existing is None or existing.get('authoritative_completed') is not True:
            raise ValueError('score explainability migration requires an existing authoritative prior revision')
        provenance = work_item.get('score_migration_provenance') or {}
        if existing.get('authorization_id') != provenance.get('prior_authorization_id'):
            raise ValueError('score explainability migration prior revision authorization changed')
        entry = deepcopy(existing)
        attempts = list(entry.get('score_explainability_migration_attempts') or [])
        attempts.append(deepcopy(attempt))
        entry['score_explainability_migration_attempts'] = attempts
        entry['score_explainability_migration_status'] = {
            'migration_id': provenance.get('migration_id'),
            'migration_target_id': provenance.get('migration_target_id'),
            'attempt_outcome': attempt.get('outcome'),
            'accepted_at_utc': attempt.get('accepted_at_utc'),
            'completed_revision_promoted': bool(authoritative),
        }
        if not authoritative:
            return entry

        prior_snapshot = deepcopy(existing)
        prior_snapshot.pop('revision_history', None)
        prior_snapshot.pop('score_explainability_migration_attempts', None)
        prior_snapshot.pop('score_explainability_migration_status', None)
        history = list(entry.get('revision_history') or [])
        history.append({
            'revision_kind': 'pre_score_explainability_migration',
            'migration_id': provenance.get('migration_id'),
            'superseded_at_utc': attempt.get('accepted_at_utc'),
            'state': prior_snapshot,
        })
        entry['revision_history'] = history

        for field in (
            'fit_level', 'confidence', 'positive_evidence', 'taste_factors',
            'score_evidence_contract', 'score_findings', 'score_explainability_status',
            'base_support_compatible', 'not_fit_basis', 'not_fit_evidence',
            'negative_assessment',
        ):
            entry.pop(field, None)
        for field in PASS1_IDENTITY_FIELDS:
            entry[field] = work_item[field]
        entry['profile_semantic_sha256'] = work_item.get('profile_semantic_sha256')
        entry['pass2_attempted'] = True
        entry['authoritative_completed'] = True
        entry['outcome'] = attempt['outcome']
        entry['analysis_issue_code'] = attempt.get('analysis_issue_code')
        entry['attempt_consumption_source'] = attempt.get('attempt_consumption_source')
        entry['accepted_at_utc'] = attempt.get('accepted_at_utc')
        entry['work_authority_commit'] = attempt.get('work_authority_commit')
        entry['dossier_content_sha256'] = attempt.get('dossier_content_sha256')
        entry['dossier_compatibility_binding'] = deepcopy(attempt.get('dossier_compatibility_binding'))
        entry['authorization_id'] = attempt.get('authorization_id')
        entry['work_mode'] = SCORE_EXPLAINABILITY_MODE
        entry['recovery_authorization_id'] = None
        entry['recovery_reason'] = None
        entry['recovery_condition_binding'] = None
        entry['recovery_owned'] = False
        entry['recovery_authorization'] = None
        entry['score_migration_provenance'] = deepcopy(attempt.get('score_migration_provenance'))
        for field in (
            'fit_level', 'confidence', 'positive_evidence', 'taste_factors',
            'score_evidence_contract', 'score_findings', 'score_explainability_status',
            'base_support_compatible', 'not_fit_basis', 'not_fit_evidence',
            'negative_assessment',
        ):
            if field in attempt:
                entry[field] = deepcopy(attempt[field])
        return entry

    if work_item.get('work_mode') == LEGACY_REANALYSIS_MODE:
        if existing is None or existing.get('authoritative_completed') is not True:
            raise ValueError('legacy Deep reanalysis requires an existing authoritative prior revision')
        provenance = work_item.get('migration_provenance') or {}
        if existing.get('authorization_id') != provenance.get('prior_authorization_id'):
            raise ValueError('legacy Deep reanalysis prior revision authorization changed')
        entry = deepcopy(existing)
        migration_attempts = list(entry.get('legacy_reanalysis_attempts') or [])
        migration_attempts.append(deepcopy(attempt))
        entry['legacy_reanalysis_attempts'] = migration_attempts
        entry['legacy_reanalysis_status'] = {
            'migration_id': provenance.get('migration_id'),
            'migration_target_id': provenance.get('migration_target_id'),
            'attempt_outcome': attempt.get('outcome'),
            'accepted_at_utc': attempt.get('accepted_at_utc'),
            'completed_revision_promoted': bool(authoritative),
        }
        if not authoritative:
            # Fail-safe continuity: an incomplete migration attempt is terminal for
            # this one-off target but cannot displace the prior completed result.
            return entry

        prior_snapshot = deepcopy(existing)
        prior_snapshot.pop('revision_history', None)
        prior_snapshot.pop('legacy_reanalysis_attempts', None)
        prior_snapshot.pop('legacy_reanalysis_status', None)
        history = list(entry.get('revision_history') or [])
        history.append({
            'revision_kind': 'pre_legacy_full_reanalysis',
            'migration_id': provenance.get('migration_id'),
            'superseded_at_utc': attempt.get('accepted_at_utc'),
            'state': prior_snapshot,
        })
        entry['revision_history'] = history

        for field in (
            'fit_level', 'confidence', 'positive_evidence', 'taste_factors',
            'score_evidence_contract', 'score_findings', 'score_explainability_status',
            'base_support_compatible', 'not_fit_basis', 'not_fit_evidence',
            'negative_assessment',
        ):
            entry.pop(field, None)
        entry['pass2_attempted'] = True
        entry['authoritative_completed'] = True
        entry['outcome'] = attempt['outcome']
        entry['analysis_issue_code'] = attempt.get('analysis_issue_code')
        entry['attempt_consumption_source'] = attempt.get('attempt_consumption_source')
        entry['accepted_at_utc'] = attempt.get('accepted_at_utc')
        entry['work_authority_commit'] = attempt.get('work_authority_commit')
        entry['dossier_content_sha256'] = attempt.get('dossier_content_sha256')
        entry['dossier_compatibility_binding'] = deepcopy(attempt.get('dossier_compatibility_binding'))
        entry['authorization_id'] = attempt.get('authorization_id')
        entry['work_mode'] = LEGACY_REANALYSIS_MODE
        entry['recovery_authorization_id'] = None
        entry['recovery_reason'] = None
        entry['recovery_condition_binding'] = None
        entry['recovery_owned'] = False
        entry['recovery_authorization'] = None
        entry['migration_provenance'] = deepcopy(attempt.get('migration_provenance'))
        entry['migration_result_changed'] = attempt.get('migration_result_changed')
        entry['migration_fit_outcome_changed'] = attempt.get('migration_fit_outcome_changed')
        for field in (
            'fit_level', 'confidence', 'positive_evidence', 'taste_factors',
            'score_evidence_contract', 'score_findings', 'score_explainability_status',
            'base_support_compatible', 'not_fit_basis', 'not_fit_evidence',
            'negative_assessment',
        ):
            if field in attempt:
                entry[field] = deepcopy(attempt[field])
        return entry

    if work_item.get('work_mode') != 'recovery' or existing is None:
        raise ValueError('Deep recovery attempt lacks current recovery-owned state')
    entry = deepcopy(existing)
    entry.setdefault('recovery_attempts', []).append(deepcopy(attempt))
    entry['pass2_attempted'] = True
    entry['authoritative_completed'] = authoritative
    entry['outcome'] = attempt['outcome']
    entry['analysis_issue_code'] = attempt.get('analysis_issue_code')
    entry['attempt_consumption_source'] = attempt.get('attempt_consumption_source')
    entry['accepted_at_utc'] = attempt.get('accepted_at_utc')
    entry['work_authority_commit'] = attempt.get('work_authority_commit')
    entry['dossier_content_sha256'] = attempt.get('dossier_content_sha256')
    entry['dossier_compatibility_binding'] = deepcopy(attempt.get('dossier_compatibility_binding'))
    entry['authorization_id'] = attempt.get('authorization_id')
    entry['work_mode'] = 'recovery'
    entry['recovery_authorization_id'] = attempt.get('recovery_authorization_id')
    entry['recovery_reason'] = attempt.get('recovery_reason')
    entry['recovery_condition_binding'] = deepcopy(attempt.get('recovery_condition_binding'))
    entry['recovery_owned'] = not authoritative
    entry['recovery_authorization'] = None
    for field in (
        'fit_level', 'confidence', 'positive_evidence', 'taste_factors',
        'base_support_compatible', 'not_fit_basis', 'not_fit_evidence',
        'negative_assessment',
    ):
        entry.pop(field, None)
        if field in attempt:
            entry[field] = deepcopy(attempt[field])
    return entry


def process_result_documents(work_doc, state_doc, documents, accepted_at_utc=None):
    state = deepcopy(state_doc)
    state.setdefault('entries', {})
    work_by_name = _work_by_artifact_name(work_doc, 'result_submission_path')
    receipts = []

    for artifact_name, doc, parse_error in documents:
        receipt = {'artifact': artifact_name}
        work_item = work_by_name.get(artifact_name)
        if work_item is None:
            receipt.update({
                'status': 'rejected_stale_or_mismatched',
                'work_id': doc.get('work_id') if isinstance(doc, dict) else None,
                'reason': 'artifact_path_not_current',
            })
            receipts.append(receipt)
            continue
        existing = matching_state_entry(work_item, state)
        auth_status = _attempt_authorization_status(existing, work_item)
        if auth_status == 'replay':
            receipt.update({
                'status': 'replay_ignored',
                'work_id': work_item['work_id'],
                'work_mode': work_item.get('work_mode'),
                'outcome': existing.get('outcome') if existing else None,
            })
            receipts.append(receipt)
            continue
        if auth_status != 'new':
            receipt.update({
                'status': 'rejected_stale_or_mismatched',
                'work_id': work_item['work_id'],
                'reason': 'recovery_authorization_not_current',
            })
            receipts.append(receipt)
            continue
        if parse_error is not None or not isinstance(doc, dict):
            receipt.update({
                'status': 'rejected_invalid_result_no_attempt',
                'work_id': work_item['work_id'],
                'reason': parse_error or 'malformed_json',
                'attempt_consumed': False,
            })
            receipts.append(receipt)
            continue
        if not _identity_matches(doc, work_item, 'PROGRESSIVE-PASS2-RESULT-V1'):
            receipt.update({
                'status': 'rejected_invalid_result_no_attempt',
                'work_id': work_item['work_id'],
                'reason': 'Deep result identity does not exactly match prepared work',
                'attempt_consumed': False,
            })
            receipts.append(receipt)
            continue
        try:
            attempt = normalize_result(doc, work_item, accepted_at_utc=accepted_at_utc)
        except ValueError as exc:
            # Exact authorization/identity has already been proven before this
            # semantic validator runs. A parseable result that now violates the
            # result contract proves an executed semantic attempt and must not
            # return to ordinary first-pass work as if nothing happened.
            failure_attempt = semantic_contract_failure_attempt(
                work_item,
                str(exc),
                accepted_at_utc=accepted_at_utc,
            )
            try:
                entry = _apply_attempt(existing, work_item, failure_attempt)
            except ValueError as state_exc:
                receipt.update({
                    'status': 'rejected_invalid_result_no_attempt',
                    'work_id': work_item['work_id'],
                    'reason': str(state_exc),
                    'attempt_consumed': False,
                })
                receipts.append(receipt)
                continue
            entry = progressive_deep_history.preserve_completion(
                state['entries'].get(work_item['family_id']), entry, work_item,
                failure_attempt, profile_pin=work_doc.get('profile_pin'),
            )
            state['entries'][work_item['family_id']] = entry
            receipt.update({
                'status': 'rejected_semantic_contract_result_attempt_consumed',
                'work_id': work_item['work_id'],
                'family_id': work_item['family_id'],
                'work_mode': work_item.get('work_mode'),
                'reason': str(exc),
                'attempt_consumed': True,
                'outcome': 'analysis_incomplete',
                'analysis_issue_code': 'terminal_execution_failure',
                'authoritative_completed': False,
                'recovery_owned': bool(entry.get('recovery_owned')),
            })
            receipts.append(receipt)
            continue
        try:
            entry = _apply_attempt(existing, work_item, attempt)
        except ValueError as exc:
            receipt.update({
                'status': 'rejected_invalid_result_no_attempt',
                'work_id': work_item['work_id'],
                'reason': str(exc),
                'attempt_consumed': False,
            })
            receipts.append(receipt)
            continue

        entry = progressive_deep_history.preserve_completion(
            state['entries'].get(work_item['family_id']), entry, work_item,
            attempt, profile_pin=work_doc.get('profile_pin'),
        )
        state['entries'][work_item['family_id']] = entry
        receipt.update({
            'status': 'accepted',
            'work_id': work_item['work_id'],
            'family_id': work_item['family_id'],
            'work_mode': work_item.get('work_mode'),
            'outcome': attempt['outcome'],
            'analysis_issue_code': attempt.get('analysis_issue_code'),
            'authoritative_completed': attempt.get('outcome') in AUTHORITATIVE_OUTCOMES,
            'recovery_owned': entry.get('recovery_owned'),
            'attempt_consumed': True,
        })
        receipts.append(receipt)

    return state, receipts


def process_terminal_execution_documents(
    work_doc,
    state_doc,
    documents,
    accepted_at_utc=None,
    source_sha256_by_name=None,
):
    state = deepcopy(state_doc)
    state.setdefault('entries', {})
    work_by_name = _work_by_artifact_name(work_doc, 'terminal_execution_submission_path')
    receipts = []
    canonical_receipts = {}
    source_sha256_by_name = source_sha256_by_name or {}

    for artifact_name, doc, parse_error in documents:
        receipt = {'artifact': artifact_name}
        work_item = work_by_name.get(artifact_name)
        if work_item is None:
            receipt.update({
                'status': 'rejected_stale_or_mismatched',
                'work_id': doc.get('work_id') if isinstance(doc, dict) else None,
                'reason': 'artifact_path_not_current',
            })
            receipts.append(receipt)
            continue
        existing = matching_state_entry(work_item, state)
        auth_status = _attempt_authorization_status(existing, work_item)
        if auth_status == 'replay':
            receipt.update({
                'status': 'replay_ignored',
                'work_id': work_item['work_id'],
                'work_mode': work_item.get('work_mode'),
                'outcome': existing.get('outcome') if existing else None,
            })
            receipts.append(receipt)
            continue
        if auth_status != 'new':
            receipt.update({
                'status': 'rejected_stale_or_mismatched',
                'work_id': work_item['work_id'],
                'reason': 'recovery_authorization_not_current',
            })
            receipts.append(receipt)
            continue
        if parse_error is not None or not isinstance(doc, dict):
            receipt.update({
                'status': 'rejected_invalid_execution_receipt_no_attempt',
                'work_id': work_item['work_id'],
                'reason': parse_error or 'malformed_json',
            })
            receipts.append(receipt)
            continue
        try:
            attempt, canonical = normalize_terminal_execution_receipt(
                doc,
                work_item,
                accepted_at_utc=accepted_at_utc,
                source_sha256=source_sha256_by_name.get(artifact_name),
            )
            entry = _apply_attempt(existing, work_item, attempt)
        except ValueError as exc:
            receipt.update({
                'status': 'rejected_invalid_execution_receipt_no_attempt',
                'work_id': work_item['work_id'],
                'reason': str(exc),
            })
            receipts.append(receipt)
            continue

        entry = progressive_deep_history.preserve_completion(
            state['entries'].get(work_item['family_id']), entry, work_item,
            attempt, profile_pin=work_doc.get('profile_pin'),
        )
        state['entries'][work_item['family_id']] = entry
        canonical_path = (
            CANONICAL_EXECUTION_RECEIPTS
            / f"{work_item['semantic_generation_id']}--{work_item['work_id']}--{work_item['authorization_id']}.json"
        )
        canonical_receipts[str(canonical_path).replace('\\', '/')] = canonical
        receipt.update({
            'status': 'accepted_terminal_execution_receipt',
            'work_id': work_item['work_id'],
            'family_id': work_item['family_id'],
            'work_mode': work_item.get('work_mode'),
            'outcome': 'analysis_incomplete',
            'analysis_issue_code': attempt['analysis_issue_code'],
            'authoritative_completed': False,
            'recovery_owned': bool(entry.get('recovery_owned')),

            'attempt_consumed': True,
            'canonical_receipt_path': str(canonical_path).replace('\\', '/'),
        })
        receipts.append(receipt)

    return state, receipts, canonical_receipts


def project_state(binding, state_doc=None):
    entry = matching_state_entry(binding, state_doc)
    if entry is None:
        return None
    outcome = entry.get('outcome')
    if outcome not in OUTCOMES:
        raise ValueError(f'unknown Deep persisted outcome: {outcome!r}')
    authoritative = entry.get('authoritative_completed') is True and outcome in AUTHORITATIVE_OUTCOMES
    return {
        'analysis_state': outcome if authoritative else 'analysis_incomplete',
        'analysis_tier': 1 if authoritative and outcome == 'analyzed_fit' else (
            None if authoritative and outcome == 'analyzed_not_fit' else 2
        ),
        'analysis_issue_code': None if authoritative else (
            entry.get('analysis_issue_code') or 'insufficient_evidence'
        ),
        'fit': entry.get('fit_level') if authoritative and outcome == 'analyzed_fit' else None,
        'evaluated_at_utc': entry.get('accepted_at_utc'),
        'analysis_semantic_source': 'progressive_pass2',
        'analysis_resolution_pass': 'pass2',
        'semantic_generation_id': entry.get('semantic_generation_id'),
        'pass1_attempted': False,
        'pass2_attempted': True,
    }


def semantic_taste_entry(entry):
    if (
        not isinstance(entry, dict)
        or entry.get('authoritative_completed') is not True
        or entry.get('outcome') != 'analyzed_fit'
    ):
        return {}

    binding = {
        'semantic_source': 'progressive_pass2',
        **{field: entry.get(field) for field in PASS1_IDENTITY_FIELDS},
        'dossier_content_sha256': entry.get('dossier_content_sha256'),
        'authorization_id': entry.get('authorization_id'),
        'accepted_at_utc': entry.get('accepted_at_utc'),
        'work_authority_commit': entry.get('work_authority_commit'),
        'migration_provenance': deepcopy(entry.get('migration_provenance')),
    }
    negative = deep_negative_projection(entry)
    confirmed = [
        row for row in negative['findings']
        if row.get('disposition') == 'confirmed_personal_risk'
    ]
    legacy_findings = []
    legacy_evidence = []
    for row in confirmed:
        code = row.get('risk_code')
        spec = NEGATIVE_FINDING_CATALOG.get(code)
        if not spec:
            continue
        evidence = '; '.join(
            f"dossier_{ref['kind']}[{ref['index']}]"
            for ref in row.get('evidence_refs') or []
        )
        legacy_findings.append({
            'category': spec['category'],
            'code': code,
            'evidence': evidence,
            'risk_text_ru': row.get('text_ru'),
        })
        legacy_evidence.append(evidence)

    return {
        'key': entry.get('taste_subject_key'),
        'appid': entry.get('appid'),
        'verdict': 'INCLUDE',
        'fit_level': entry.get('fit_level'),
        'reason_code': 'progressive_deep_authoritative_fit',
        'taste_fingerprint': entry.get('taste_fingerprint'),
        'candidate_context_sha256': entry.get('candidate_context_sha256'),
        'positive_evidence': list(entry.get('positive_evidence') or []),
        'positive_evidence_binding': deepcopy(binding),
        'deep_score_findings': deepcopy(entry.get('score_findings') or []),
        'deep_score_evidence_contract': deepcopy(entry.get('score_evidence_contract')),
        'deep_score_explainability_status': score_explainability_status(entry),
        'deep_score_evidence_binding': deepcopy(binding),
        'negative_analysis_status': (
            'complete_with_confirmed_negative'
            if legacy_findings else 'incomplete_no_confirmed_negative'
        ),
        'negative_findings': legacy_findings,
        'negative_evidence': legacy_evidence,
        'deep_negative_assessment_status': negative['status'],
        'deep_negative_findings': deepcopy(negative['findings']),
        'deep_negative_evaluated_candidate_refs': deepcopy(negative['evaluated_candidate_refs']),
        'deep_negative_assessment_binding': deepcopy(binding),
        'taste_factors': dict(entry.get('taste_factors') or {}),
        'fit_evidence_state': 'sufficient',
        'fit_evidence_confidence': entry.get('confidence') or 'medium',
        'fit_evidence_basis': ['candidate_specific_positive_match', 'accepted_dossier_deep'],
        'historical_negative_context': None,
        'candidate_quality_findings': [],
        'evaluated_at_utc': entry.get('accepted_at_utc'),
        'semantic_source': 'progressive_pass2',
        'semantic_generation_id': entry.get('semantic_generation_id'),
        'dossier_content_sha256': entry.get('dossier_content_sha256'),
    }

def current_fit_semantic_entries(context_rows=None, projection_doc=None, queue_rows=None, state_doc=None):
    context_rows = context_rows if context_rows is not None else progressive_pass1.load_jsonl(progressive_pass1.PROGRESSIVE_CONTEXT)
    projection_doc = projection_doc if projection_doc is not None else load_json(progressive_pass1.TASTE_PROJECTION)
    queue_rows = queue_rows if queue_rows is not None else progressive_pass1.load_jsonl(progressive_pass1.TASTE_QUEUE)
    state_doc = state_doc if state_doc is not None else load_state()
    _generation, bindings, _queue = progressive_pass1.current_bindings(
        context_rows, projection_doc, queue_rows
    )
    out = {}
    for binding in bindings.values():
        entry = authoritative_completion_entry(binding, state_doc)
        if entry and entry.get('outcome') == 'analyzed_fit':
            out[binding['taste_subject_key']] = semantic_taste_entry(entry)
    return out


def dossier_group_state_index(dossier_work_doc=None):
    dossier_work_doc = dossier_work_doc if dossier_work_doc is not None else load_json(DOSSIER_WORK)
    plan = (dossier_work_doc.get('submission_group_plan') or {}).get('groups') or []
    progress = (dossier_work_doc.get('group_progress') or {}).get('groups') or []
    progress_by_sequence = {
        int(row.get('sequence')): row.get('state')
        for row in progress
        if isinstance(row, dict) and row.get('sequence') is not None
    }
    out = {}
    for group in plan:
        if not isinstance(group, dict):
            continue
        state = progress_by_sequence.get(int(group.get('sequence') or 0), 'pending')
        for appid in group.get('appids') or []:
            out[str(appid)] = state
    return out


def dossier_stage_state(
    *,
    binding,
    semantic_input,
    current_binding,
    dossier_record=None,
    dossier_work_doc=None,
    now=None,
):
    dossier_record = dossier_record if dossier_record is not None else canonical_dossier_loader(binding.get('appid'))
    if isinstance(dossier_record, dict) and (dossier_record.get('doc') or {}).get('schema') == 'DOSSIER-V3-CANONICAL-V1':
        # The display status derives its V3 binding from the receipt, not the
        # legacy binding argument. The same complete exact proof suffices for
        # eligibility; do not immediately inspect the same receipt a second time.
        verified_binding, _reason = _resolve_v3_dossier_binding(
            binding=binding, semantic_input=semantic_input, dossier_record=dossier_record,
            now=now, v3_repo_root=ROOT,
        )
        eligible = verified_binding is not None
    else:
        eligible, _reason = dossier_is_eligible(
            binding=binding,
            semantic_input=semantic_input,
            dossier_record=dossier_record,
            current_binding=current_binding,
            now=now,
        )
    if eligible:
        return 'accepted'
    group_state = dossier_group_state_index(dossier_work_doc).get(str(binding.get('appid') or ''))
    if group_state == 'failed_or_invalid_pending_recovery':
        return 'failed_or_recovery'
    return 'not_ready'


def deep_recovery_state(
    binding,
    state_doc=None,
    work_doc=None,
    *,
    dossier_record=None,
    current_binding=None,
):
    entry = matching_state_entry(binding, state_doc)
    if entry is None or entry.get('authoritative_completed') is True or entry.get('recovery_owned') is not True:
        return 'none'
    work_doc = work_doc if work_doc is not None else load_json(WORK)
    for item in work_doc.get('items') or []:
        if (
            isinstance(item, dict)
            and item.get('family_id') == binding.get('family_id')
            and item.get('work_id') == binding.get('work_id')
            and item.get('work_mode') == 'recovery'
            and item.get('recovery_authorization_id')
                == (entry.get('recovery_authorization') or {}).get('recovery_authorization_id')
        ):
            return 'recovery_pending'
    if (
        dossier_record is not None
        and current_binding is not None
        and recovery_authorization_is_live(entry, dossier_record, current_binding)
    ):
        return 'recovery_eligible'
    return 'recovery_owned'

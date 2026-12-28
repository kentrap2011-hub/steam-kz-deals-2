"""Explicit offline replay; never publish, never invoke production schedules.

Run from repository root in an isolated CI checkout. The old producer is
intercepted immediately before its top-100 cap, using a temporary output path.
"""
import argparse
import json
import hashlib
import subprocess
import tempfile
from datetime import datetime
from pathlib import Path
import purchase_offer_model_v3_shadow as model


def full_scope_matches(visible, items, *, full_scope_rebuilt):
    """Prove exact full membership, not the size of the rolling visible slice."""
    published=[row['id'] for row in visible.get('giveaway_analysis_source',{}).get('cards',[])]
    rebuilt=[row['id'] for row in items]
    return (full_scope_rebuilt and bool(published)
            and len(published)==len(set(published))
            and len(rebuilt)==len(set(rebuilt))
            and set(published)==set(rebuilt))


def frozen_report_binding(args, as_of):
    """Bind the runner-local baseline to the same checkout and exact inputs."""
    return {
        'checkout': subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip(),
        'as_of': as_of.isoformat(),
        'inputs': {key: hashlib.sha256(Path(getattr(args, key)).read_bytes()).hexdigest()
                   for key in ('evidence', 'archive_history', 'owner_snapshot')},
    }


def load_frozen_report(args, root, output, as_of):
    report_path = Path(args.frozen_report).resolve()
    if report_path.is_relative_to(root) or report_path == output:
        raise SystemExit('frozen report must be a separate runner-local file')
    result = model.load(report_path)
    if (result.pop('_ci_frozen_report_binding', None) != frozen_report_binding(args, as_of)
            or result.get('as_of') != as_of.isoformat()
            or result.get('full_scope_rebuilt') is not True
            or not result.get('old_full_scope_count')
            or 'current_ownership_scenario' not in result
            or any(k in result for k in ('isolated_joint_scenario', 'joint_current_scenario', 'later_public_corroboration'))):
        raise SystemExit('invalid or unbound frozen baseline report')
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    parser.add_argument('--visible-only', action='store_true',
                        help='explicit incomplete diagnostic; not full replay')
    parser.add_argument('--evidence', default='reviews/purchase_model_shadow_evidence_20261204.json')
    parser.add_argument('--archive-history', help='optional verified archived price observations')
    parser.add_argument('--public-observations', help='optional later public discovery, used only for corroboration diagnostics')
    parser.add_argument('--owner-snapshot', help='owner-approved current ownership; separate scenario, not historical evidence')
    parser.add_argument('--current-bundles',help='separate joint live comparison, requires public discovery and owner snapshot')
    parser.add_argument('--optimized-bundles',help='same-response optimized counterfactual, no extra network')
    parser.add_argument('--isolated-joint', help='CI-only exact current-scope parity artifact; never historical evidence')
    parser.add_argument('--isolated-preview', help='matching validated CI current-scope preview')
    parser.add_argument('--prepare-frozen-report', action='store_true',
                        help='CI-only runner-local full historical report for concurrent replay')
    parser.add_argument('--frozen-report', help='runner-local bound report from --prepare-frozen-report')
    args = parser.parse_args()
    if args.prepare_frozen_report and (args.frozen_report or args.visible_only or args.public_observations
            or args.current_bundles or args.isolated_joint or args.isolated_preview
            or not args.archive_history or not args.owner_snapshot):
        parser.error('frozen preparation requires full historical replay and owner/archive inputs only')
    if args.frozen_report and (not args.isolated_joint or not args.archive_history):
        parser.error('prepared frozen report requires exact isolated joint and archive inputs')
    if bool(args.isolated_joint) != bool(args.isolated_preview) or (args.isolated_joint and
            (not args.current_bundles or args.optimized_bundles or args.visible_only)):
        parser.error('isolated joint requires exact parity preview and current inputs, without legacy optimization or visible-only mode')
    if args.optimized_bundles and not args.current_bundles:
        parser.error('optimized comparison requires full current baseline')
    if args.current_bundles and (not args.public_observations or not args.owner_snapshot):
        parser.error('joint comparison requires both current discovery and owner snapshot')
    output = Path(args.output).resolve()
    root = Path.cwd().resolve()
    if output.is_relative_to(root / 'data') or output.is_relative_to(root / 'web'):
        raise SystemExit('shadow output must not overwrite production or site data')
    if args.prepare_frozen_report and output.is_relative_to(root):
        raise SystemExit('prepared report must remain outside the repository')
    pre = Path('data/production/pre_ai')
    visible = model.load('data/production/visual/current.json')
    as_of = model.timestamp(visible.get('generated_at_utc'))
    if as_of is None:
        raise SystemExit('missing frozen visual observation timestamp')
    payload = model.load(pre/'chatgpt_payload.json')
    rate = payload['fx_binding']['kzt_per_rub']
    isolated = None
    if args.isolated_joint:
        import purchase_v3_publication as publication
        import build_pre_ai_store_snapshot as store
        from test_purchase_v3_audit_clock import validate_isolated_joint
        if Path(args.owner_snapshot).resolve() != root/'config/steam_owned_library.json':
            raise SystemExit('expected approved minimized owner snapshot')
        if any(Path(p).resolve().is_relative_to(root) for p in (args.isolated_joint, args.isolated_preview)):
            raise SystemExit('isolated audit artifacts must be outside the repository')
        artifact = model.load(args.isolated_joint)
        isolated = validate_isolated_joint(artifact,
            documents=tuple(model.load(p) for p in (store.MANIFEST, store.SHORTLIST_INDEX, store.MAILING_INDEX)),
            scope=publication.collection_scope(), public=model.load(args.public_observations),
            personal=model.load(args.current_bundles), payload=payload,
            owner=model.load(args.owner_snapshot), preview=model.load(args.isolated_preview), frozen_clock=as_of)

    if args.frozen_report:
        result = load_frozen_report(args, root, output, as_of)
    else:
        extra = model.load(args.evidence)
        if args.archive_history:
            archived = model.load(args.archive_history)
            if archived.get('as_of') != as_of.isoformat():
                raise SystemExit('archive clock mismatch')
            extra['archive_price_observations'] = archived.get('entries', {})
        if args.visible_only:
            items = visible['items']
        else:
            import build_final_visual_payload as old
            # Freeze the old producer's existing clock inputs to the frozen snapshot.
            class FrozenDateTime(datetime):
                @classmethod
                def now(cls, tz=None):
                    return as_of.astimezone(tz) if tz else as_of.replace(tzinfo=None)
            class Captured(Exception):
                pass
            captured = []
            clock_diagnostics = {}
            def capture(ready, *, full_ranked_scope):
                if not full_ranked_scope:
                    raise RuntimeError('not full pre-cap ranked scope')
                captured.extend(ready['items'])
                raise Captured()
            with tempfile.TemporaryDirectory(prefix='purchase-v3-shadow-') as td:
                old.OUT = Path(td)/'old.json'
                old.OUT.write_text(json.dumps(visible), encoding='utf-8')
                from unittest.mock import patch
                from contextlib import ExitStack
                original_expiry = old.base_builder.sale_expired
                original_enrich = old.base_builder.enrich_history_and_remove_expired
                def expiry_at_snapshot(value, ignored_now):
                    return original_expiry(value, as_of)
                def enrich_at_snapshot(ready, context, payload):
                    clock_diagnostics['before_expiry'] = len(ready.get('items', []))
                    result = original_enrich(ready, context, payload)
                    clock_diagnostics['after_expiry'] = len(result.get('items', []))
                    clock_diagnostics['removed_by_expiry'] = result.get('expired_family_ids_removed_at_build', [])
                    return result
                old.cap_visible_paid_offers = capture
                with ExitStack() as stack:
                    for module in (old, old.base_builder, old.base_builder.visual_builder,
                                   old.progressive_personalization, old.priority_ranking, old.commercial_refresh):
                        if hasattr(module, 'datetime'):
                            stack.enter_context(patch.object(module, 'datetime', FrozenDateTime))
                    stack.enter_context(patch.object(old.base_builder, 'sale_expired', expiry_at_snapshot))
                    stack.enter_context(patch.object(old.base_builder, 'enrich_history_and_remove_expired', enrich_at_snapshot))
                    try:
                        old.main()
                    except Captured:
                        pass
            if not captured:
                raise SystemExit('canonical old full build did not reach pre-cap capture')
            items = captured
        result = model.replay(items,model.load(pre/'store_snapshot.json'),
            model.load(pre/'fixed_package_options.json'), model.load(pre/'content_metadata.json'),
            model.load(pre/'history_snapshot.json'),extra,as_of,rate,model.load(model.CONFIG),
            model.load('config/mailing_policy.json'))
        result['full_scope_rebuilt'] = not args.visible_only
        result['clock_diagnostics'] = clock_diagnostics if not args.visible_only else None
        # Commercial-only refresh rewrites this counter to the visible slice.
        # Preserve it for diagnostics; the full source index is authoritative.
        result['published_visible_internal_count'] = visible['visible_paid_publication']['ranked_internal_count']
        result['published_old_internal_count'] = len(visible.get('giveaway_analysis_source',{}).get('cards',[]))
        result['old_rebuilt_top100_matches_published'] = result['old_top100'] == [x['id'] for x in visible['items']]
        result['old_scope_count_matches_published'] = len(items) == result['published_old_internal_count']
        published_ids = {x['id'] for x in visible.get('giveaway_analysis_source',{}).get('cards',[])}
        rebuilt_ids = {x['id'] for x in items}
        result['published_full_ids_not_rebuilt'] = sorted(published_ids-rebuilt_ids)
        result['rebuilt_ids_not_in_published_full_scope'] = sorted(rebuilt_ids-published_ids)
        result['comparison_status'] = 'REBUILT_OLD_VS_NEW_NOT_EXACT_PUBLISHED_REPLAY'
        result['published_visible_scores'] = [{'id':x['id'],'rank':x.get('priority_rank'),'score':x.get('total_score')} for x in visible['items']]
        result['published_full_scope_ids'] = sorted(published_ids)
        # The full source index preserves the full-build order; the commercial-only
        # refresh can reorder the visible 100 without changing that stored order.
        result['published_full_build_order'] = [x['id'] for x in visible.get('giveaway_analysis_source',{}).get('cards',[])]
        result['published_scope_exact'] = full_scope_matches(visible,items,full_scope_rebuilt=not args.visible_only)
        if result['published_scope_exact']:
            result['comparison_status'] = ('EXACT_PUBLISHED_REPLAY' if result['old_rebuilt_top100_matches_published']
                else 'SAME_FULL_SCOPE_REBUILT_OLD_VS_NEW_NOT_EXACT_VISIBLE_REFRESH_ORDER')
        if args.owner_snapshot:
            from purchase_ownership_evidence_v3 import shadow_ownership
            owner_path=Path(args.owner_snapshot).resolve()
            if owner_path != root/'config/steam_owned_library.json':
                raise SystemExit('expected approved minimized owner snapshot')
            current=shadow_ownership(model.load(owner_path))
            scenario=model.replay(items,model.load(pre/'store_snapshot.json'),
                model.load(pre/'fixed_package_options.json'), model.load(pre/'content_metadata.json'),
                model.load(pre/'history_snapshot.json'),{**extra,'ownership':current},as_of,rate,
                model.load(model.CONFIG),model.load('config/mailing_policy.json'))
            result['current_ownership_scenario']={
                'status':'current_owner_positive_evidence_against_frozen_catalogue',
                'ownership_observed_date':current['observed_date'],
                'not_historical_ownership':True,'ownership_complete':False,
                'owned_app_count':len(current['owned_appids']),
                'owned_package_count':len(current['owned_packageids']),
                'counts':scenario['counts'],'conditional_top100':scenario['new_conditional_top100'],
                'offers':scenario['offers'],'comparison':scenario['comparison']}
            print('OWNER_SCENARIO',json.dumps({k:v for k,v in result['current_ownership_scenario'].items()
                if k not in ('offers','comparison')}))
    if args.public_observations:
        live = model.load(args.public_observations)
        later = {x['id']:x for x in live.get('public_offer_observations', []) if x.get('status')=='public_observation_only'}
        result['later_public_corroboration'] = {'observed_at_utc':live.get('observed_at_utc'),
            'observed_offer_count':len(later),'matching_frozen_prices':sum(x['offer_id'] in later and later[x['offer_id']].get('public_final_kzt')==x['price_kzt'] for x in result['offers']),
            'new_public_dynamic_count':sum(k.startswith('Bundle_') for k in later),
            'not_used_as_frozen_evidence':True}
    if isolated is not None:
        # Keep the independent historical membership proof on the frozen
        # report only; the strict projector must never inherit it for a
        # different current-scope scenario.
        result['isolated_joint_scenario'] = isolated
        result['isolated_joint_evidence'] = {k:v for k,v in artifact.items() if k != 'scenario'}
        result['isolated_joint_evidence']['historical_price_evidence'] = False
        result['isolated_joint_evidence']['historical_scope_proof_applies'] = False
        result['later_public_corroboration']['clock_semantics'] = artifact['clock_semantics']
        result['later_public_corroboration']['capture_completed_at_utc'] = artifact['capture_completed_at_utc']
        print('ISOLATED_CURRENT_SCOPE_JOINT', json.dumps({'clock':isolated['as_of'],
              'frozen_visual_clock':as_of.isoformat(), 'counts':isolated['counts'],
              'historical_scope_proof_applies':False, 'publication_allowed':False}))
    elif args.current_bundles:
        from purchase_ownership_evidence_v3 import shadow_ownership
        owner=shadow_ownership(model.load(args.owner_snapshot))
        live=model.load(args.public_observations)
        bundles=model.load(args.current_bundles)
        current_as_of=model.timestamp(bundles.get('observed_at_utc'))
        if not current_as_of or current_as_of<as_of:
            raise SystemExit('invalid current commercial clock')
        import purchase_v3_publication as publication
        current_extra=publication.scoring_evidence(owner,extra.get('archive_price_observations',{}))
        scenario=model.replay(items,model.load(pre/'store_snapshot.json'),
            model.load(pre/'fixed_package_options.json'), model.load(pre/'content_metadata.json'),
            model.load(pre/'history_snapshot.json'),current_extra,current_as_of,rate,
            model.load(model.CONFIG),model.load('config/mailing_policy.json'),current_inputs=(live,bundles))
        scenario['semantic_snapshot_at_utc']=as_of.isoformat()
        scenario['fx_rate_from_frozen_payload']=rate
        scenario['not_frozen_replay_evidence']=True
        scenario['source_discovery_observed_at_utc']=live.get('observed_at_utc')
        scenario['limitations'].extend(['current commercial observations, older accepted semantic evidence and bound FX',
            'personal bundle prices estimated; upper endpoint used for ranking and budget',
            'no assumed lifetime history for dynamic paid subset; no new semantic analyses'])
        if args.optimized_bundles:
            opt_bundles=model.load(args.optimized_bundles)
            if opt_bundles.get('observed_at_utc')!=bundles.get('observed_at_utc'):
                raise ValueError('optimized comparison clock mismatch')
            optimized=model.replay(items,model.load(pre/'store_snapshot.json'),
                model.load(pre/'fixed_package_options.json'),model.load(pre/'content_metadata.json'),
                model.load(pre/'history_snapshot.json'),current_extra,current_as_of,rate,
                model.load(model.CONFIG),model.load('config/mailing_policy.json'),current_inputs=(live,opt_bundles))
            full_eligible={r['offer_id']:r for r in scenario['offers'] if r['score'] is not None and not r['blocked']}
            opt_eligible={r['offer_id']:r for r in optimized['offers'] if r['score'] is not None and not r['blocked']}
            if full_eligible!=opt_eligible or scenario['new_conditional_top100']!=optimized['new_conditional_top100']:
                raise ValueError('optimized collection changed eligible scores, alternatives or top100')
            result['optimization_ranking_audit']={'eligible_offers':len(full_eligible),
                'eligible_scores_and_alternatives_identical':True,'top100_identical':True,
                'full_offers':scenario['counts']['offers'],'optimized_offers':optimized['counts']['offers']}
            print('OPTIMIZATION_RANKING_AUDIT',json.dumps(result['optimization_ranking_audit']))
        # Exercise the actual optional publication adapter using the same real
        # commercial response and complete pre-cap catalogue, no extra HTTP.
        if args.optimized_bundles:
            import copy
            from unittest.mock import patch
            import purchase_v3_publication as publication
            from purchase_v3_shared_collection import compact_sale_snapshot
            owner_doc=model.load(args.owner_snapshot)
            with tempfile.TemporaryDirectory(prefix='purchase-v3-publication-') as td:
                side=Path(td)/'current.json'
                sale=Path(td)/'sale.json'
                source=payload['source_mailing_updated_at_utc']
                publication.write(sale,compact_sale_snapshot(live,opt_bundles,owner_doc,source))
                publication.write(side,{'status':'complete','schema_version':2,'scope':publication.collection_scope(),'source_mailing_updated_at_utc':source,
                    'observed_at_utc':current_as_of.isoformat(),'bindings':publication.collection_bindings(),
                    'public':live,'personal':opt_bundles,'sale_sha256':publication.digest(sale)})
                ready={'items':copy.deepcopy(items),'source_mailing_updated_at_utc':source,'giveaways':[]}
                original=copy.deepcopy(ready)
                with patch.object(publication,'mode',return_value='visible'),patch.object(publication,'SIDE',side),patch.object(publication,'SALE',sale),patch.object(publication,'validate_evidence'),patch('collect_purchase_archive_history_v3.collect',return_value={'entries':extra.get('archive_price_observations',{})}):
                    publication.attach_view(ready,ready['items'],payload,current_as_of)
                    if ready.get('purchase_v3_status',{}).get('status')!='available':
                        raise ValueError('publication integration failed: '+str(ready.get('purchase_v3_status')))
                    view=ready[publication.VIEW]
                    from project_purchase_model_v3_site_preview import project
                    expected_view=project({'joint_current_scenario':scenario,'published_scope_exact':True},model.load(model.CONFIG),model.load('config/mailing_policy.json'))
                    if view['items']!=expected_view['items']:
                        raise ValueError('live V3 publication scores/alternatives differ from identical-input replay')
                    if ready['items']!=original['items'] or ready['giveaways']!=original['giveaways']:
                        raise ValueError('V3 mutated canonical V2 or giveaway scope')
                    result['publication_integration_audit']={'visible_offers':view['item_count'],
                        'full_family_count':view['full_family_count'],'v2_unchanged':True,
                        'history_series':len(model.load(sale)['entries']),
                        'source_bound':True,'fixture_collection_evidence_gate_simulated':True,'identical_input_scores_and_alternatives':True,'mode':'isolated_no_production_write'}
                    publication.retain_or_clear_view(ready,current_as_of+__import__('datetime').timedelta(hours=19))
                    if publication.VIEW in ready:
                        raise ValueError('stale V3 view not removed')
                with patch.object(publication,'mode',return_value='disabled'):
                    publication.retain_or_clear_view(ready,current_as_of)
                if ready!=original:
                    raise ValueError('rollback mutated canonical V2')
                result['publication_integration_audit']['rollback_exact']=True
                print('V3_PUBLICATION_INTEGRATION',json.dumps(result['publication_integration_audit']))
        result['joint_current_scenario']=scenario
        top=set(scenario['new_conditional_top100'])
        print('JOINT_CURRENT_SCENARIO',json.dumps({'counts':scenario['counts'],
            'top100_dynamic':sum(k.startswith('Bundle_') for k in top),
            'top100_fixed':sum(k.startswith('Sub_') for k in top),
            'rejected_count':len(scenario['rejected']),
            'top15':[{'id':k,'title':r['title'],'price_rub':r['price_rub'],'score':r['score'],
                     'price_range_kzt':r['price_range_kzt'],'price_status':r['price_status']}
                    for k in scenario['new_conditional_top100'][:15]
                    for r in scenario['offers'] if r['offer_id']==k]}))
    if args.prepare_frozen_report:
        result['_ci_frozen_report_binding'] = frozen_report_binding(args, as_of)
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:result[k] for k in ('full_scope_rebuilt','old_full_scope_count','published_old_internal_count','published_visible_internal_count',
        'old_scope_count_matches_published','old_rebuilt_top100_matches_published','comparison_status','published_scope_exact','clock_diagnostics','published_full_ids_not_rebuilt','rebuilt_ids_not_in_published_full_scope','counts','new_conditional_top100')},ensure_ascii=False))
    print('TOP_COMPARISON',json.dumps([r for r in result['comparison'] if r['old']['rank'] and r['old']['rank'] <= 15],ensure_ascii=False))
    print('REAL_CASES',json.dumps([r for r in result['offers'] if r['offer_id'] in {
        'Sub_13770','Sub_89935','Sub_1066634','Sub_1197937','Sub_466138','Sub_47491','Sub_692569','Sub_648168','Sub_466140'}],ensure_ascii=False))


if __name__ == '__main__':
    main()

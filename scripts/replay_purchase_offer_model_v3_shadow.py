"""Explicit offline replay; never publish, never invoke production schedules.

Run from repository root in an isolated CI checkout. The old producer is
intercepted immediately before its top-100 cap, using a temporary output path.
"""
import argparse
import json
import tempfile
from datetime import datetime
from pathlib import Path
import purchase_offer_model_v3_shadow as model


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    parser.add_argument('--visible-only', action='store_true',
                        help='explicit incomplete diagnostic; not full replay')
    parser.add_argument('--evidence', default='reviews/purchase_model_shadow_evidence_20261204.json')
    args = parser.parse_args()
    output = Path(args.output).resolve()
    root = Path.cwd().resolve()
    if output.is_relative_to(root / 'data') or output.is_relative_to(root / 'web'):
        raise SystemExit('shadow output must not overwrite production or site data')
    pre = Path('data/production/pre_ai')
    visible = model.load('data/production/visual/current.json')
    as_of = model.timestamp(visible.get('generated_at_utc'))
    if as_of is None:
        raise SystemExit('missing frozen visual observation timestamp')
    payload = model.load(pre/'chatgpt_payload.json')
    rate = payload['fx_binding']['kzt_per_rub']
    extra = model.load(args.evidence)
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
        def capture(ready, *, full_ranked_scope):
            if not full_ranked_scope:
                raise RuntimeError('not full pre-cap ranked scope')
            captured.extend(ready['items'])
            raise Captured()
        with tempfile.TemporaryDirectory(prefix='purchase-v3-shadow-') as td:
            old.OUT = Path(td)/'old.json'
            old.OUT.write_text(json.dumps(visible), encoding='utf-8')
            old.datetime = FrozenDateTime
            old.base_builder.datetime = FrozenDateTime
            old.progressive_personalization.datetime = FrozenDateTime
            old.cap_visible_paid_offers = capture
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
    result['published_old_internal_count'] = visible['visible_paid_publication']['ranked_internal_count']
    result['old_rebuilt_top100_matches_published'] = result['old_top100'] == [x['id'] for x in visible['items']]
    result['old_scope_count_matches_published'] = len(items) == result['published_old_internal_count']
    published_ids = {x['id'] for x in visible.get('giveaway_analysis_source',{}).get('cards',[])}
    rebuilt_ids = {x['id'] for x in items}
    result['published_full_ids_not_rebuilt'] = sorted(published_ids-rebuilt_ids)
    result['rebuilt_ids_not_in_published_full_scope'] = sorted(rebuilt_ids-published_ids)
    result['comparison_status'] = ('EXACT_PUBLISHED_REPLAY' if result['old_scope_count_matches_published'] and result['old_rebuilt_top100_matches_published'] else 'REBUILT_OLD_VS_NEW_NOT_EXACT_PUBLISHED_REPLAY')
    result['published_visible_scores'] = [{'id':x['id'],'rank':x.get('priority_rank'),'score':x.get('total_score')} for x in visible['items']]
    result['published_full_scope_ids'] = sorted(published_ids)
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:result[k] for k in ('full_scope_rebuilt','old_full_scope_count','published_old_internal_count',
        'old_scope_count_matches_published','old_rebuilt_top100_matches_published','comparison_status','published_full_ids_not_rebuilt','rebuilt_ids_not_in_published_full_scope','counts','new_conditional_top100')},ensure_ascii=False))
    print('TOP_COMPARISON',json.dumps([r for r in result['comparison'] if r['old']['rank'] and r['old']['rank'] <= 15],ensure_ascii=False))
    print('REAL_CASES',json.dumps([r for r in result['offers'] if r['offer_id'] in {
        'Sub_13770','Sub_89935','Sub_1066634','Sub_1197937','Sub_466138','Sub_47491','Sub_692569','Sub_648168','Sub_466140'}],ensure_ascii=False))


if __name__ == '__main__':
    main()

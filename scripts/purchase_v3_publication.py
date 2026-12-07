"""Optional V3 integration into existing pre-AI and full visual transactions.

V2 remains canonical; disabled is the default. No independent scheduler.
"""
import hashlib
import json
import tempfile
from pathlib import Path
from datetime import datetime, timezone, timedelta
import purchase_offer_model_v3_shadow as model

ROOT=Path(__file__).resolve().parents[1]
PRE=ROOT/'data/production/pre_ai'
CONFIG=ROOT/'config/purchase_v3_publication.json'
OWNER=ROOT/'config/steam_owned_library.json'
CONTENT_EVIDENCE=ROOT/'config/purchase_v3_content_evidence.json'
SIDE=PRE/'purchase_v3_current_observations.json'
SALE=PRE/'purchase_v3_bundle_sale_observations.json'
VIEW='purchase_v3_view'
FILES=('config/purchase_v3_publication.json','config/purchase_offer_model_v3_shadow.json',
       'config/steam_owned_library.json','config/mailing_policy.json',
       'config/purchase_v3_content_evidence.json',
       'scripts/purchase_v3_shared_collection.py','scripts/purchase_ownership_evidence_v3.py',
       'scripts/purchase_offer_model_v3_shadow.py','scripts/collect_purchase_offer_v3_shadow.py',
       'scripts/build_fixed_package_purchase_options.py','scripts/purchase_v3_publication.py',
       'scripts/collect_purchase_archive_history_v3.py','scripts/project_purchase_model_v3_site_preview.py')


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def bindings():
    # Visibility changes do not invalidate already collected commercial facts.
    result={p:digest(ROOT/p) for p in FILES if p!='config/purchase_v3_publication.json'}
    cfg=model.load(CONFIG)
    cfg.pop('mode',None)
    result['config/purchase_v3_publication.json']=hashlib.sha256(
        json.dumps(cfg,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    return result


def mode():
    try:
        cfg=model.load(CONFIG)
        value=cfg.get('mode')
        if cfg.get('contract')!='PURCHASE-V3-OPTIONAL-PUBLICATION-V1' or value not in ('disabled','collect','visible'):
            raise ValueError('invalid V3 publication contract')
        return value
    except (OSError,ValueError,TypeError,AttributeError):
        print('PURCHASE_V3_MODE=FALLBACK_INVALID_CONFIG')
        return 'disabled'


def fresh(doc, source, now, expected):
    if not isinstance(doc,dict):
        return False
    end=model.timestamp(doc.get('observed_at_utc'))
    start=model.timestamp(doc.get('source_mailing_updated_at_utc'))
    return (isinstance(doc,dict) and doc.get('status')=='complete' and doc.get('source_mailing_updated_at_utc')==source
            and doc.get('bindings')==expected and end is not None and start is not None
            and start<=end<=now and now-start<=timedelta(hours=18))


def write(path,doc):
    tmp=path.with_suffix(path.suffix+'.tmp')
    tmp.write_text(json.dumps(doc,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
    tmp.replace(path)


def collect_in_existing_step():
    """Only invoked by existing pre-AI workflow; preserve V2 on optional failure."""
    import build_fixed_package_purchase_options as fixed
    from purchase_v3_shared_collection import compact_sale_snapshot
    source=model.load(fixed.MAILING_INDEX).get('source_updated_at_utc')
    if mode()=='disabled':
        fixed.main()
        return
    try:
        expected=bindings()
    except OSError:
        fixed.main()
        print('PURCHASE_V3_COLLECTION=FALLBACK_MISSING_BINDING')
        return
    now=datetime.now(timezone.utc)
    reuse=False
    try:
        existing=model.load(SIDE)
        reuse=fresh(existing,source,now,expected) and SALE.exists() and digest(SALE)==existing.get('sale_sha256')
    except (OSError,ValueError,TypeError,AttributeError):
        pass
    if reuse:
        fixed.main()
        print('PURCHASE_V3_COLLECTION=REUSED')
        return
    # A same-day re-run (including first installation or changed ownership)
    # must not start another V3 price collection. Wait for a new mailing source.
    # The normal V2 step still runs exactly as it did before this integration.
    same_cycle=False
    for path in (fixed.OUT,SIDE):
        try:
            previous=model.load(path)
            same_cycle |= bool(source and previous.get('source_mailing_updated_at_utc')==source)
        except (OSError,ValueError,TypeError,AttributeError):
            pass
    if same_cycle:
        fixed.main()
        print('PURCHASE_V3_COLLECTION=WAIT_NEXT_COMMERCIAL_CYCLE')
        return
    with tempfile.TemporaryDirectory(prefix='purchase-v3-') as td:
        tmp=Path(td)
        fixed_path=tmp/'fixed_package_options.json'
        try:
            fixed.main(shadow_dir=tmp,optimized_only=True)
            public=model.load(tmp/'purchase-model-v3-public-bundles.json')
            personal=model.load(tmp/'purchase-model-v3-personal-bundles.json')
            sale=compact_sale_snapshot(public,personal,model.load(OWNER),source)
            metrics=model.load(tmp/'purchase-model-v3-collection-metrics.json')
            if metrics.get('source_mailing_updated_at_utc')!=source or metrics.get('optimization_audit',{}).get('mode')!='actual_optimized_collection':
                raise ValueError('unbound optimized collection')
            doc={'status':'complete','schema_version':1,'source_mailing_updated_at_utc':source,
                 'observed_at_utc':personal['observed_at_utc'],'bindings':expected,
                 'public':public,'personal':personal,'metrics':metrics}
            if not fresh(doc,source,datetime.now(timezone.utc),expected):
                raise ValueError('invalid collection clock')
            write(SALE,sale)
            doc['sale_sha256']=digest(SALE)
            write(SIDE,doc)
            print('PURCHASE_V3_COLLECTION=COMPLETE')
        except Exception as exc:
            # Existing fixed stage must succeed. Optional collection failure
            # never replaces its prior sale history with fabricated observations.
            if not fixed_path.exists():
                raise
            write(SIDE,{'status':'unavailable','source_mailing_updated_at_utc':source,
                        'reason':type(exc).__name__})
            print('PURCHASE_V3_COLLECTION=FALLBACK '+type(exc).__name__)
        fixed.OUT.write_bytes(fixed_path.read_bytes())


def scoring_evidence(ownership, archive):
    """Durable exact-content evidence shared by live and diagnostic replay."""
    doc=model.load(CONTENT_EVIDENCE)
    if doc.get('schema_version')!=1:
        raise ValueError('invalid V3 content evidence schema')
    content=doc['content_evidence']
    complete=doc['comprehensive_offer_evidence']
    kinds=model.load(model.CONFIG)['completeness']
    if not isinstance(content,dict) or not isinstance(complete,dict):
        raise ValueError('invalid V3 content evidence maps')
    def positive(value):
        return isinstance(value,str) and value.isdigit() and int(value)>0
    def source(row):
        return isinstance(row.get('source'),str) and row['source'].startswith('https://store.steampowered.com/')
    for aid,row in content.items():
        if (not positive(aid) or not positive(row.get('parent_appid'))
                or aid==row['parent_appid'] or row.get('kind') not in kinds or not source(row)):
            raise ValueError('invalid DLC evidence '+str(aid))
        children=row.get('covers_appids',[])
        if (not isinstance(children,list) or any(not positive(x) for x in children)
                or len(children)!=len(set(children)) or aid in children):
            raise ValueError('invalid DLC coverage '+aid)
        for child in children:
            if child not in content or content[child].get('parent_appid')!=row['parent_appid']:
                raise ValueError('unbound DLC coverage '+aid)
    def walk(aid, parents):
        if aid in parents:
            raise ValueError('cyclic DLC coverage')
        for child in content[aid].get('covers_appids',[]):
            walk(child,parents|{aid})
    for aid in content:
        walk(aid,set())
    for key,row in complete.items():
        required=model.ids(row.get('required_playable_appids'))
        members=model.ids(row.get('offer_entitlement_ids'))
        if (not model.canonical_key(key) or not source(row)
                or row.get('all_playable_expansions_verified') is not True
                or not required or not required<=members or not required<=set(content)
                or any(content[aid]['kind'] not in {'substantial','smaller'}
                       or content[aid]['parent_appid'] not in members for aid in required)):
            raise ValueError('invalid comprehensive offer evidence '+str(key))
    return {'ownership':ownership,'archive_price_observations':archive,
            'content_evidence':content,'comprehensive_offer_evidence':complete}


def clear_view(ready,reason):
    ready.pop(VIEW,None)
    ready['purchase_v3_status']={'status':'fallback_v2','reason':reason}


def attach_view(ready,items,payload,now):
    """Only at the full pre-cap scope. All canonical V2 fields stay intact."""
    if mode()!='visible':
        ready.pop(VIEW,None)
        ready.pop('purchase_v3_status',None)
        return
    clear_view(ready,'full_scope_rebuild_required')
    try:
        from purchase_ownership_evidence_v3 import shadow_ownership
        from collect_purchase_archive_history_v3 import collect
        from project_purchase_model_v3_site_preview import project
        source=payload.get('source_mailing_updated_at_utc')
        current=model.load(SIDE)
        expected=bindings()
        if not fresh(current,source,now,expected) or digest(SALE)!=current.get('sale_sha256'):
            clear_view(ready,'missing_or_stale_collection')
            return
        clock=model.timestamp(current['observed_at_utc'])
        public=current['public']
        personal=current['personal']
        # Never score an offer already expired at actual build time.
        for row in public['public_offer_observations']:
            end=model.timestamp(row.get('end_utc'))
            if end and end<=now:
                row['status']='expired_before_visual_build'
        for row in personal['rows']:
            end=model.timestamp(row.get('public_package_evidence',{}).get('end_utc'))
            if end and end<=now:
                row['conditional_estimate']['status']='expired_before_visual_build'
        rate=payload['fx_binding']['kzt_per_rub']
        policy=model.load(model.CONFIG)
        mailing=model.load(ROOT/'config/mailing_policy.json')
        archive=collect(clock)
        scenario=model.replay(items,model.load(PRE/'store_snapshot.json'),
            model.load(PRE/'fixed_package_options.json'),model.load(PRE/'content_metadata.json'),
            model.load(PRE/'history_snapshot.json'),scoring_evidence(shadow_ownership(model.load(OWNER)),
            archive['entries']),clock,rate,policy,mailing,
            current_inputs=(public,personal))
        if scenario['old_full_scope_count']!=len(items) or scenario['source_mailing_updated_at_utc']!=source:
            raise ValueError('scope mismatch')
        scenario.update(semantic_snapshot_at_utc=now.isoformat(),fx_rate_from_frozen_payload=rate,
                        not_frozen_replay_evidence=True)
        view=project({'joint_current_scenario':scenario,'published_scope_exact':True},policy,mailing)
        if not view['items']:
            clear_view(ready,'no_eligible_v3_offers')
            return
        view.update(mode='optional_purchase_ranking_v3',publication_allowed=True,
                    source_observation_sha256=digest(SIDE),source_sale_sha256=digest(SALE),
                    bindings=expected,full_family_count=len(items),
                    unmatched_family_count=len(scenario['unresolved_or_unmatched_old_families']),
                    canonical_v2_retained=True)
        ready[VIEW]=view
        ready['purchase_v3_status']={'status':'available','source_mailing_updated_at_utc':source}
    except Exception as exc:
        clear_view(ready,'v3_validation_'+type(exc).__name__)



def requires_full_build(payload, visual, now):
    """Route only a fresh, bound V3 source through the existing full producer.

    A commercial-only refresh has at most the prior visible 100 V2 families;
    it is not a valid input for V3. No new schedule, producer or retry loop.
    """
    if mode()!='visible':
        # The next ordinary publication must remove the optional view on rollback.
        return VIEW in visual
    try:
        source=payload.get('source_mailing_updated_at_utc')
        current=model.load(SIDE)
        expected=bindings()
        if not fresh(current,source,now,expected) or digest(SALE)!=current.get('sale_sha256'):
            return False
        view=visual.get(VIEW)
        return not (isinstance(view,dict) and visual.get('purchase_v3_status',{}).get('status')=='available'
                    and view.get('source_mailing_updated_at_utc')==source
                    and view.get('source_observation_sha256')==digest(SIDE)
                    and view.get('source_sale_sha256')==digest(SALE)
                    and view.get('bindings')==expected)
    except (OSError,ValueError,TypeError,AttributeError):
        return False


def retain_or_clear_view(ready,now):
    """Partial refresh cannot rebuild a full-scope ranking."""
    view=ready.get(VIEW)
    if mode()!='visible':
        ready.pop(VIEW,None)
        ready.pop('purchase_v3_status',None)
        return
    if not isinstance(view,dict):
        clear_view(ready,'no_full_scope_view')
        return
    try:
        source=ready.get('commercial_source_mailing_updated_at_utc') or ready.get('source_mailing_updated_at_utc')
        doc=model.load(SIDE)
        if (not fresh(doc,source,now,bindings()) or view.get('source_mailing_updated_at_utc')!=source
                or view.get('source_observation_sha256')!=digest(SIDE)
                or view.get('source_sale_sha256')!=digest(SALE)
                or any((model.timestamp(c.get('end_utc')) or now+timedelta(seconds=1))<=now for c in view.get('items',[]))):
            clear_view(ready,'full_scope_rebuild_required')
    except (OSError,ValueError,TypeError):
        clear_view(ready,'full_scope_rebuild_required')


if __name__=='__main__':
    collect_in_existing_step()

"""Optional V3 integration into existing pre-AI and full visual transactions.

Legacy internal ranking inputs remain for compatibility; no public V2 fallback. No independent scheduler.
"""
import ast
import hashlib
import re
import json
import tempfile
import subprocess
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
RANKING_AUTHORITY='PURCHASE-V3-ONLY-V1'
COMMERCIAL_MAX_AGE=timedelta(hours=30)
LEGACY_COMMERCIAL_MAX_AGE=timedelta(hours=18)
FRESHNESS_CONTRACT='COMMERCIAL-FRESHNESS-30H-V1'
FRESHNESS_PREDECESSOR='9a9c674898fe9b7b71c915042c740afe02fd6be6'
FRESHNESS_PREDECESSOR_SHA256='878117c5d53d2349bc8ade2a1d008434ddd52a98bc709def8ed9793291c16eac'
FRESHNESS_COLLECTOR_PAIR=('1c395f0dc1442baed1441abcf17f1277f82b5118efc99ea3a7715945a482a8d9',
                          'ec6d1374735d19040e5c61b32c85c5ce24fd711cd3e015fbd6149f648cd628bf')


def sealed_max_age(view):
    # Old seals are never retroactively authorized at a newer verification time.
    contract=view.get('commercial_freshness_contract')
    if contract is None:
        return LEGACY_COMMERCIAL_MAX_AGE
    if contract==FRESHNESS_CONTRACT:
        return COMMERCIAL_MAX_AGE
    raise ValueError('unknown freshness seal contract')

FILES=('config/purchase_v3_publication.json','config/purchase_offer_model_v3_shadow.json',
       'config/steam_owned_library.json','config/mailing_policy.json',
       'config/purchase_v3_content_evidence.json',
       'scripts/purchase_v3_shared_collection.py','scripts/purchase_ownership_evidence_v3.py',
       'scripts/purchase_offer_model_v3_shadow.py','scripts/collect_purchase_offer_v3_shadow.py',
       'scripts/build_fixed_package_purchase_options.py','scripts/purchase_v3_publication.py',
       'scripts/collect_purchase_archive_history_v3.py','scripts/project_purchase_model_v3_site_preview.py')


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


PERSONAL_PROJECTION_FILES=('scripts/priority_ranking.py','scripts/progressive_personalization.py',
                           'config/final_ranking_policy.json')


def bindings():
    # Visibility changes do not invalidate already collected commercial facts.
    result={p:digest(ROOT/p) for p in FILES if p!='config/purchase_v3_publication.json'}
    result.update({p:digest(ROOT/p) for p in PERSONAL_PROJECTION_FILES})
    cfg=model.load(CONFIG)
    cfg.pop('mode',None)
    result['config/purchase_v3_publication.json']=hashlib.sha256(
        json.dumps(cfg,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    return result


# Full bindings() remains the calculation/publication identity. Commercial
# reuse is bound only to the actual collector and exact mailing input.
COLLECTION_FILES=('config/steam_owned_library.json','config/mailing_policy.json',
    'scripts/purchase_v3_shared_collection.py','scripts/purchase_ownership_evidence_v3.py',
    'scripts/collect_purchase_offer_v3_shadow.py','scripts/build_fixed_package_purchase_options.py')
MODEL_ROOTS={'load','number','ids','timestamp','canonical_key','rarity_archive_key','combined_current_offers'}
# Exact pre-#904 stored schema-1 snapshot and mailing index, main@45dded497.
# Schema 1 did not pin the scope or distinguish collection from calculation.
# Do not bless arbitrary legacy observations. This proof expires with normal TTL.
LEGACY_SIDE_BLOB='f2dd9d03d943c700991d20afb71a0d26df4d22f6'
LEGACY_INDEX_BLOB='ed8e4a41ec9d0c1a1ccf2ed53f945d3eb1fabfd6'
LEGACY_MODEL='cf459d58e9e2eea87162c7e7bd7f3a9b2b2d7b12ba184991edf7427adae1e1b9'
LEGACY_PUBLICATION='529eecbe94c2cf99621e4dcdf279e870b0e29d968c98aa8fa31edd6cf3d07cc1'
LEGACY_MODEL_COLLECTION='f67b82315bf1d8b09c721167064f8eb67cee5940c2e5ac0086682430dec46bae'
LEGACY_NEW_PRODUCER='f5d8bb480de6320e4f5359a44461184f79b5aa2ebb94d8bf594879e616b87487'


def git_blob(path):
    raw=Path(path).read_bytes()
    return hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()


def collection_model_fingerprint(source=None):
    """Fingerprint collection-facing code and its transitive module helpers."""
    if source is None:
        source=(ROOT/'scripts/purchase_offer_model_v3_shadow.py').read_text(encoding='utf-8')
    tree=ast.parse(source)
    functions={n.name:n for n in tree.body if isinstance(n,ast.FunctionDef)}
    if len(functions)!=sum(isinstance(n,ast.FunctionDef) for n in tree.body):
        raise ValueError('duplicate model function')
    if not MODEL_ROOTS<=set(functions):
        raise ValueError('missing collection model helper')
    first=min(n.lineno for n in functions.values())
    if any(n.lineno>=first and not isinstance(n,ast.FunctionDef) for n in tree.body):
        raise ValueError('unclassified model module code')
    if any(n.decorator_list for n in functions.values()):
        raise ValueError('unclassified model decorators')
    needed=set(MODEL_ROOTS)
    pending=list(needed)
    while pending:
        for node in ast.walk(functions[pending.pop()]):
            if isinstance(node,ast.Name) and node.id in functions and node.id not in needed:
                needed.add(node.id)
                pending.append(node.id)
    parts=re.split(r'(?=^def )',source,flags=re.M)
    selected=[parts[0].strip()]
    for part in parts[1:]:
        if part.split('(',1)[0][4:] in needed:
            selected.append(part.strip())
    if len(selected)!=len(needed)+1:
        raise ValueError('unclassified collection model source')
    return hashlib.sha256('\n\n'.join(selected).encode()).hexdigest()


def collection_config_identity():
    """Preserve the exact collection-only identity across the public cutover.

    The old metadata described presentation, not observation scope. Normalize
    only the new exact policy; all collection-affecting fields remain bound.
    """
    cfg=model.load(CONFIG)
    cfg.pop('mode',None)
    # Publication lifetime is not a collection input. Preserve the exact old
    # collection fingerprint; other config changes remain bound.
    if cfg.get('maximum_collection_age_hours')==30:
        cfg['maximum_collection_age_hours']=18
    if (cfg.get('publication_policy')=='v3_only_verified_last_good_or_unavailable'
            and cfg.get('canonical_fallback')=='none'):
        cfg.pop('publication_policy')
        cfg['canonical_fallback']='FINAL-PRIORITY-RANKING-V2'
        cfg['notes']="Proposed integration release in draft PR #891; no activation until Director-approved merge. First V3 collection waits for the next new commercial source if today's V2 snapshot already exists. collect persists observations without changing UI; visible adds read-only V3 view alongside existing V2 catalogue. No new scheduler or same-cycle V3 refresh. disabled restores V2."
    return cfg


def collection_bindings():
    result={p:digest(ROOT/p) for p in COLLECTION_FILES}
    cfg=collection_config_identity()
    result['config/purchase_v3_publication.json']=hashlib.sha256(
        json.dumps(cfg,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    result['model_collection_sha256']=collection_model_fingerprint()
    source=Path(__file__).read_text(encoding='utf-8')
    producer=next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef)
                  and n.name=='collect_in_existing_step')
    result['publication_collection_sha256']=hashlib.sha256(
        ast.get_source_segment(source,producer).strip().encode()).hexdigest()
    return result


def collection_scope():
    """Bind the entire existing verified mailing input, not visible top100."""
    import build_fixed_package_purchase_options as fixed
    index,appids=fixed.load_current_appids()
    if index.get('source_complete') is not True or index.get('manifest_complete') is not True:
        raise ValueError('incomplete mailing source')
    att=index['integrity_attestation']['mailing_chunks']
    if len(att)!=index['chunk_count']:
        raise ValueError('incomplete mailing chunk proof')
    for n,row in enumerate(att,1):
        path=index['chunk_pattern'].replace('NNN',f'{n:03d}')
        if row['path']!=path or digest(ROOT/path)!=row['sha256']:
            raise ValueError('changed mailing scope')
    return {'source':index['source_updated_at_utc'],'index_blob':git_blob(fixed.MAILING_INDEX),
            'chunk_sha256':[row['sha256'] for row in att],
            'appids':[str(a) for a in appids],
            'direct_subids':['Sub_'+str(a) for a in fixed.directly_discounted_subids(index)]}



# Narrow compatibility for the additive original-price capture only. Verify
# the exact prior collector bytes; all other source bindings remain mandatory.
SAVINGS_COLLECTOR = 'scripts/collect_purchase_offer_v3_shadow.py'
SAVINGS_PREVIOUS_COLLECTOR_SHA256 = 'eace140297e04812b01c5f612e04885ca4437b6f3392b7a4a493d944c3af4bb1'
SAVINGS_ADDITIVE_LINES = (
    "    originals = [o.get('original_price_in_cents') for o in exact]\n",
    "            **({'public_original_price_in_cents': originals[0] if all(type(v) is int and v == originals[0] and v / 100 >= next(iter(prices)) for v in originals) else None} if not is_bundle else {}),\n",
)


def previous_savings_collector_digest():
    raw = (ROOT / SAVINGS_COLLECTOR).read_bytes()
    for line in SAVINGS_ADDITIVE_LINES:
        encoded = line.encode()
        if raw.count(encoded) != 1:
            return None
        raw = raw.replace(encoded, b'', 1)
    result = hashlib.sha256(raw).hexdigest()
    return result if result == SAVINGS_PREVIOUS_COLLECTOR_SHA256 else None


def compatible_savings_collection(doc, expected):
    old = previous_savings_collector_digest()
    if (not old or expected.get(SAVINGS_COLLECTOR) != digest(ROOT / SAVINGS_COLLECTOR)
            or any('public_original_price_in_cents' in row for row in
                   doc['public']['public_offer_observations'])):
        return expected
    return {**expected, SAVINGS_COLLECTOR: old}


def legacy_compatible(doc, expected, scope):
    old=doc.get('bindings') or {}
    return (git_blob(SIDE)==LEGACY_SIDE_BLOB and scope.get('index_blob')==LEGACY_INDEX_BLOB
            and expected.get('model_collection_sha256')==LEGACY_MODEL_COLLECTION
            and expected.get('publication_collection_sha256')==LEGACY_NEW_PRODUCER
            and old.get('scripts/purchase_offer_model_v3_shadow.py')==LEGACY_MODEL
            and old.get('scripts/purchase_v3_publication.py')==LEGACY_PUBLICATION
            and all(old.get(k)==expected[k] for k in (*COLLECTION_FILES,'config/purchase_v3_publication.json')))


def validate_evidence(doc, scope, sale):
    """Validate complete discovery, bundle accounting and bound owner/sale evidence."""
    from purchase_v3_shared_collection import compact_sale_snapshot, validate_member_metadata
    public,personal,metrics=doc['public'],doc['personal'],doc['metrics']
    validate_member_metadata(public, personal, model.load(OWNER),
        model.load(ROOT/'config/mailing_policy.json')['visible_paid_publication'])
    rows=public['public_offer_observations']
    keys=[row['id'] for row in rows]+public['missing_offer_ids']
    bundles={row['id'] for row in rows if row['id'].startswith('Bundle_')}
    personal_ids=[row['id'] for row in personal['rows']]
    appids=set(scope['appids'])
    if (public.get('schema_version')!=1 or public.get('source_app_count')!=len(appids)
            or public.get('discovered_offer_count')!=len(keys)
            or len(keys)!=len(set(keys)) or not all(model.canonical_key(k) for k in keys)
            or not set(scope['direct_subids'])<=set(keys)
            or any(not set(row['source_appids'])<=appids for row in rows)
            or len(personal_ids)!=len(set(personal_ids)) or set(personal_ids)!=bundles
            or personal.get('bundle_count')!=len(bundles)
            or personal.get('observed_at_utc')!=doc['observed_at_utc']
            or metrics.get('source_mailing_updated_at_utc')!=scope['source']
            or metrics.get('regular_price_polling_added') is not False
            or metrics['optimization_audit'].get('mode')!='actual_optimized_collection'
            or metrics['optimization_audit'].get('budget_cap_kzt')!=
                model.load(ROOT/'config/mailing_policy.json')['visible_paid_publication']['maximum_current_paid_price_kzt']):
        raise ValueError('incomplete or changed commercial evidence')
    # Existing collector validates currency, membership, price, owner, and
    # observation clock. Reconstruct the exact sale snapshot without HTTP.
    if compact_sale_snapshot(public,personal,model.load(OWNER),scope['source'])!=sale:
        raise ValueError('sale/ownership evidence mismatch')
    if metrics.get('sale_bundle_series')!=len(sale['entries']):
        raise ValueError('incomplete sale series')


# Exact additive member-metadata upgrade. Old commercial bytes remain usable
# at their original clock; they do not acquire any new type evidence.
MEMBER_METADATA_PREDECESSORS = {
    'scripts/purchase_v3_shared_collection.py': ('4f8fc860474de93c1257720cda5eb8704b0b6a62914ccc2806438c7d66dd63fd', '2700a5721c7d177486ebaf4d092ab4b64b492451b1baad9a283495bdb7f03787'),
    'scripts/collect_commercial_snapshot_v3.py': ('be8ab27c4a976bf09c8e6625c8493bd89f12215ee91dd571a3876cc16069aa2d', '1c395f0dc1442baed1441abcf17f1277f82b5118efc99ea3a7715945a482a8d9'),
}


def member_metadata_collector_compatible(path, prior, expected):
    return MEMBER_METADATA_PREDECESSORS.get(path) == (prior, expected)


# Exact owner-approved 2026-12-24 policy transition. It changes ingest QA
# and downstream family eligibility only, not the complete commercial input
# scope, request shape, price/FX collection, entitlement evidence or scoring.
# Permit old commercial observations only for this exact digest pair; new
# collections retain the new policy digest. Never use it for sealed view carry.
COMMERCIAL_POLICY_PREDECESSOR = (
    '8e4b5eb0b8b8794f4ee187087069fdf2c9004646c62907072f9a870dfb0f9204',
    'd3e678a8563df66a22adc7bd7a5c0e84806710cf7a4a2c5266107e7861f73c73',
)


# Exact QA-only policy revision. It changes no collected fact or score.
QA_30H_PREDECESSOR = 'b668e5860db9464f7d1930ca8f7ddf8a79cc65e1'  # immutable main source for transition
QA_30H_OLD_POLICY = 'd3e678a8563df66a22adc7bd7a5c0e84806710cf7a4a2c5266107e7861f73c73'
QA_30H_NEW_POLICY = '8c596e24dc4f09de28fb9de4457e47a662e7dc7bca80a0a7648e4c3bc0210792'
QA_30H_OLD_PUBLICATION = 'cab50db97bf80937a82e6295248926c4cb54fcfa6d573a63f2f486503636acc9'

# Exact previous and current collection-source digests for the 30h preparation
# policy. Accept both predecessor files together, never a partial/mixed pair.
PREPARATION_DISCOVERY_PAIR=('aa3acd57c6f1152f87b9685c8f10fda99ff62b9823380d742a11681426f3965f',
                            'c385e3ad68a20d69492aca270354cf3b85fd9a70d5357714386dcbd90ccde394')
PREPARATION_COLLECTOR_PAIR=(FRESHNESS_COLLECTOR_PAIR[1],
                            'bff6815b228cf6c7315d4afd24ec9eff625dafe692dcfe32ca8a9dedd9fe618a')
PREPARATION_PREDECESSOR='8c72fb9d3e06b835f54914c735d934e553ff68c7'
PREPARATION_PUBLICATION_SHA256='a36aea2c2b0a50a1c66c6d5b827ee10ea7aab0206f929c9709a3777198745347'


def member_metadata_compatible_bindings(doc, expected):
    prior = doc.get('bindings') or {}
    old_metadata = 'analysis_member_metadata' not in (doc.get('personal') or {})
    discovery='scripts/discovery_freshness.py'
    collector='scripts/collect_commercial_snapshot_v3.py'
    previous_collector=prior.get(collector)
    earlier_collector=(previous_collector == FRESHNESS_COLLECTOR_PAIR[0]
                       or (old_metadata and member_metadata_collector_compatible(
                           collector, previous_collector, FRESHNESS_COLLECTOR_PAIR[0])))
    # Both files must come from the same reviewed predecessor generation.
    preparation_compatible=(expected.get(discovery)==PREPARATION_DISCOVERY_PAIR[1]
        and expected.get(collector)==PREPARATION_COLLECTOR_PAIR[1]
        and prior.get(discovery)==PREPARATION_DISCOVERY_PAIR[0]
        and (previous_collector==PREPARATION_COLLECTOR_PAIR[0] or earlier_collector))
    return {path: prior[path] if path in prior and (
            (preparation_compatible and path in (discovery,collector))
            or
            (path == 'config/mailing_policy.json'
             and ((prior[path], value) == COMMERCIAL_POLICY_PREDECESSOR
                  or (prior[path] in (COMMERCIAL_POLICY_PREDECESSOR[0], QA_30H_OLD_POLICY)
                      and value == QA_30H_NEW_POLICY)))
            or (path == 'scripts/collect_commercial_snapshot_v3.py'
                and (prior[path], value) == FRESHNESS_COLLECTOR_PAIR)
            or (old_metadata and (member_metadata_collector_compatible(path, prior[path], value)
                or (path == 'scripts/collect_commercial_snapshot_v3.py'
                    and value == FRESHNESS_COLLECTOR_PAIR[1]
                    and member_metadata_collector_compatible(path, prior[path], FRESHNESS_COLLECTOR_PAIR[0])))))
            else value for path, value in expected.items()}


def usable(doc, source, now):
    """One read-only gate for reuse, full rebuild, and partial retention."""
    try:
        scope=collection_scope()
        expected=collection_bindings()
        if scope['source']!=source or digest(SALE)!=doc.get('sale_sha256'):
            return False
        if doc.get('schema_version')==3:
            from collect_commercial_snapshot_v3 import validate_bound_projection, consolidated_bindings
            if not fresh(doc,source,now,member_metadata_compatible_bindings(doc, consolidated_bindings())):
                return False
            validate_bound_projection(doc,scope,now)
        elif doc.get('schema_version')==2:
            if 'projection_manifest' in doc:
                return False
            if (doc.get('scope')!=scope or not (fresh(doc,source,now,expected)
                    or fresh(doc,source,now,compatible_savings_collection(doc,expected))
                    or fresh(doc,source,now,member_metadata_compatible_bindings(doc,expected)))):
                return False
        elif doc.get('schema_version')==1:
            if 'projection_manifest' in doc:
                return False
            if not fresh(doc,source,now,doc.get('bindings')) or not legacy_compatible(doc,expected,scope):
                return False
        else:
            return False
        validate_evidence(doc,scope,model.load(SALE))
        return True
    except (OSError,ValueError,TypeError,AttributeError,KeyError,IndexError,OverflowError,SyntaxError,SystemExit):
        return False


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
            and start<=end<=now and now-start<=COMMERCIAL_MAX_AGE)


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
        expected=collection_bindings()
        scope=collection_scope()
        if scope['source']!=source:
            raise ValueError('collection source mismatch')
    except (OSError,ValueError,TypeError,AttributeError,KeyError,SyntaxError,SystemExit):
        fixed.main()
        print('PURCHASE_V3_COLLECTION=FALLBACK_MISSING_BINDING')
        return
    now=datetime.now(timezone.utc)
    reuse=False
    try:
        existing=model.load(SIDE)
        reuse=usable(existing,source,now)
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
            doc={'status':'complete','schema_version':2,'source_mailing_updated_at_utc':source,
                 'observed_at_utc':personal['observed_at_utc'],'bindings':expected,'scope':scope,
                 'public':public,'personal':personal,'metrics':metrics}
            if not fresh(doc,source,datetime.now(timezone.utc),expected):
                raise ValueError('invalid collection clock')
            validate_evidence(doc,scope,sale)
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


def view_sha256(view):
    return hashlib.sha256(json.dumps(view,sort_keys=True,separators=(',',':'),
        ensure_ascii=False,allow_nan=False).encode('utf-8')).hexdigest()


def verified_view_structure(view):
    """Check the entire original projection; expiry never relaxes integrity."""
    if (not isinstance(view,dict) or view.get('mode')!='optional_purchase_ranking_v3'
            or view.get('publication_allowed') is not True
            or not (view.get('canonical_v2_retained') is True or
                    (view.get('canonical_v2_retained') is False and
                     view.get('ranking_authority')==RANKING_AUTHORITY))):
        return False
    rows,cards=view.get('items'),view.get('catalog_items')
    if (not isinstance(rows,list) or not isinstance(cards,list)
            or not 1<=len(rows)<=100 or len(cards)!=len(rows)
            or view.get('item_count')!=len(rows)):
        return False
    ids,offers=set(),set()
    for rank,(offer,card) in enumerate(zip(rows,cards),1):
        key=offer['offer_id']
        family=str(offer['anchor_family_id'])
        score,price=offer['score'],offer['price_rub']
        store_url='https://store.steampowered.com/'+('sub/' if key.startswith('Sub_') else 'bundle/')+key.split('_',1)[1]+'/'
        if (not model.canonical_key(key) or not family or family in ids or key in offers
                or offer['rank']!=rank or card['priority_rank']!=rank
                or str(card['id'])!=family or card['purchase_v3']!=offer
                or type(score) not in (int,float) or not 0<=score<=100
                or type(price) not in (int,float) or not 0<price<float('inf')
                or offer['automatic_purchase_authorized'] is not False
                or card['current_price_rub']!=price or card['current_price_kzt']!=offer['price_kzt']
                or card['sale_end_utc']!=offer.get('end_utc')
                or card['web_url']!=store_url or offer['store_url']!=store_url
                or (offer.get('end_utc') is not None and model.timestamp(offer['end_utc']) is None)):
            return False
        if 'savings_projection_version' in view and (view['savings_projection_version'] != 1
                or not verified_savings_card(view,card,offer)):
            return False
        ids.add(family)
        offers.add(key)
    return True



def savings_projection(view, observations):
    """Project savings only from the same sealed collection and selected offer."""
    public = observations['public']
    personal = observations['personal']
    start = model.timestamp(public.get('observed_at_utc'))
    end = model.timestamp(personal.get('observed_at_utc'))
    rate = view.get('fx_rate_from_frozen_payload')
    if (public.get('country_code') != 'KZ' or personal.get('country_code') != 'KZ'
            or not start or not end or start > end
            or (end-start).total_seconds() > 900
            or end != model.timestamp(observations.get('observed_at_utc'))
            or end != model.timestamp(view.get('commercial_observed_at_utc'))
            or observations.get('source_mailing_updated_at_utc') != view.get('source_mailing_updated_at_utc')
            or not model.number(rate) or rate <= 0):
        raise ValueError('savings source or FX mismatch')
    public_by = {r['id']: r for r in public['public_offer_observations']}
    personal_by = {r['id']: r for r in personal['rows']}
    if (len(public_by) != len(public['public_offer_observations'])
            or len(personal_by) != len(personal['rows'])):
        raise ValueError('ambiguous savings observation')
    # SharedFetch is keyed by exact type/ID; component evidence can establish
    # a fixed Sub baseline from the same cached response in old snapshots.
    components = {}
    for row in personal_by.values():
        e = row.get('public_package_evidence') or {}
        if (e.get('contents_complete') is not True or e.get('country_code') != 'KZ'
                or e.get('id') != row['id']):
            continue
        for p in e.get('packages') or []:
            components.setdefault('Sub_'+str(p.get('packageid')), []).append((row['id'], p))

    def cents(v):
        return type(v) is int and v >= 0

    def membership(values):
        return sorted(model.ids(values), key=int)

    def publish(card, original, status, reason, **proof):
        offer = card['purchase_v3']
        original_kzt = original / 100 if original is not None else None
        original_rub = round(original_kzt / rate, 2) if original_kzt is not None else None
        current = offer['price_rub']
        if original_rub is not None and original_rub < current:
            original_kzt = original_rub = None
            status, reason = 'unknown', 'baseline_below_current'
        card.update(original_price_kzt=original_kzt, original_price_rub=original_rub,
                    savings_rub=round(original_rub-current, 2) if original_rub is not None else None,
                    savings_evidence=dict(status=status, reason=reason,
                        offer_id=offer['offer_id'], country_code='KZ',
                        source_observation_sha256=view['source_observation_sha256'],
                        source_mailing_updated_at_utc=view['source_mailing_updated_at_utc'],
                        fx_kzt_per_rub=rate, original_price_kzt=original_kzt,
                        original_price_rub=original_rub, current_price_kzt=offer['price_kzt'],
                        current_price_rub=current, **proof))

    for card in view['catalog_items']:
        offer = card['purchase_v3']
        key = offer['offer_id']
        row = public_by.get(key) or {}
        members = membership([x.get('appid') for x in offer.get('content_inventory', [])])
        price = offer['price_kzt']
        common = dict(entitlement_ids=members)
        if (not members or not model.number(price) or price <= 0
                or offer.get('price_rub') != round(price/rate, 2)
                or card.get('current_price_rub') != offer['price_rub']
                or card.get('current_price_kzt') != price):
            publish(card,None,'unknown','offer_price_or_membership_unverified',**common)
            continue
        if key.startswith('Sub_') and offer.get('price_status') == 'public_fixed_observation':
            common.update(observed_at_utc=public['observed_at_utc'])
            if (row.get('status') != 'public_observation_only' or row.get('pricing_mode') != 'fixed_sub'
                    or row.get('membership_requires_review') is not False
                    or model.timestamp(row.get('observed_at_utc')) != start
                    or membership(row.get('entitlement_ids')) != members
                    or row.get('public_final_kzt') != price
                    or row.get('discount_percent') != card.get('discount_percent')
                    or row.get('end_utc') != offer.get('end_utc')):
                publish(card,None,'unknown','fixed_offer_identity_mismatch',**common)
                continue
            if 'public_original_price_in_cents' in row:
                original = row['public_original_price_in_cents']
                if cents(original) and original/100 >= price:
                    publish(card,original,'verified_fixed','same_offer_original_price',
                            baseline_type='exact_fixed_offer_original',source='public_offer_observations',**common)
                else:
                    publish(card,None,'unknown','fixed_original_missing_or_ambiguous',**common)
                continue
            matches = components.get(key, [])
            if (matches and all(cents(p.get('final_price_in_cents'))
                    and p['final_price_in_cents']/100 == price
                    and cents(p.get('original_price_in_cents'))
                    and p['original_price_in_cents']/100 >= price
                    and membership(p.get('appids')) == members
                    and p['original_price_in_cents'] == matches[0][1].get('original_price_in_cents')
                    for _,p in matches)):
                publish(card,matches[0][1]['original_price_in_cents'],'verified_fixed','same_cached_sub_original_price',
                        baseline_type='exact_fixed_offer_original',source='shared_cached_package_evidence',
                        component_evidence_bundle_ids=sorted({bid for bid,_ in matches}),**common)
            else:
                publish(card,None,'unknown','fixed_original_missing_or_ambiguous',**common)
        elif key.startswith('Bundle_') and offer.get('price_status') == 'conditional_estimate':
            b = personal_by.get(key) or {}
            est = b.get('conditional_estimate') or {}
            evidence = b.get('public_package_evidence') or {}
            all_packages = evidence.get('packages') or []
            package_ids = membership([p.get('packageid') for p in all_packages])
            paid_ids = membership(est.get('paid_package_ids'))
            paid = [p for p in all_packages if str(p.get('packageid')) in paid_ids]
            paid_members = membership([a for p in paid for a in p.get('appids', [])])
            prices = est.get('estimates_kzt') or []
            common.update(observed_at_utc=personal['observed_at_utc'],
                          paid_package_ids=paid_ids, paid_entitlement_ids=paid_members,
                          ownership_observed_date=personal.get('ownership_observed_date'))
            if (row.get('id') != key or est.get('id') != key or evidence.get('id') != key
                    or evidence.get('country_code') != 'KZ' or evidence.get('contents_complete') is not True
                    or est.get('status') != 'estimated_not_checkout_verified'
                    or est.get('account_quote_verified') is not False
                    or evidence.get('pricing_mode') not in ('complete_the_set','must_purchase_together')
                    or len(package_ids) != len(all_packages)
                    or not paid_ids or len(paid) != len(paid_ids)
                    or not paid_members or paid_members != membership(est.get('paid_entitlement_ids'))
                    or membership([a for p in all_packages for a in p.get('appids', [])]) != members
                    or not prices or not all(model.number(v) and v > 0 for v in prices)
                    or [min(prices),max(prices)] != offer.get('price_range_kzt') or max(prices) != price
                    or evidence.get('end_utc') != offer.get('end_utc')
                    or est.get('personal_discount_lower_bound') != card.get('discount_percent')):
                publish(card,None,'unknown','conditional_paid_scope_unverified',**common)
                continue
            if (est.get('original_component_prices_verified') is not True
                    or not all(cents(p.get('final_price_in_cents'))
                               and cents(p.get('original_price_in_cents'))
                               and p['original_price_in_cents'] >= p['final_price_in_cents']
                               for p in paid)):
                publish(card,None,'unknown','conditional_original_components_unverified',**common)
                continue
            original = sum(p['original_price_in_cents'] for p in paid)
            publish(card,original,'conditional_estimate','original_paid_component_sum',
                    baseline_type='paid_component_original_sum',source='personal.public_package_evidence',
                    account_quote_verified=False,current_price_range_kzt=offer['price_range_kzt'],**common)
        else:
            publish(card,None,'unknown','unsupported_offer_price_status',**common)
    view['savings_projection_version'] = 1


def project_selected_offer_savings(ready):
    """Only invoked for the newly built view before its original seal."""
    view = ready.get(VIEW)
    if not isinstance(view, dict):
        return
    try:
        if digest(SIDE) != view['source_observation_sha256']:
            raise ValueError('savings observation changed')
        savings_projection(view, model.load(SIDE))
        if digest(SIDE) != view['source_observation_sha256']:
            raise ValueError('savings observation changed')
    except (OSError,ValueError,TypeError,KeyError,AttributeError,IndexError):
        clear_view(ready,'v3_savings_projection_integrity')


def verified_savings_card(view, card, offer):
    e = card.get('savings_evidence')
    if not isinstance(e, dict) or e.get('offer_id') != offer['offer_id']:
        return False
    if (e.get('source_observation_sha256') != view.get('source_observation_sha256')
            or e.get('source_mailing_updated_at_utc') != view.get('source_mailing_updated_at_utc')
            or e.get('country_code') != 'KZ'
            or e.get('fx_kzt_per_rub') != view.get('fx_rate_from_frozen_payload')
            or e.get('current_price_rub') != offer['price_rub']
            or e.get('current_price_kzt') != offer['price_kzt']
            or e.get('original_price_rub') != card.get('original_price_rub')
            or e.get('original_price_kzt') != card.get('original_price_kzt')):
        return False
    original = card.get('original_price_kzt')
    rub = card.get('original_price_rub')
    savings = card.get('savings_rub')
    if e.get('status') == 'unknown':
        return original is None and rub is None and savings is None
    status = {'public_fixed_observation': ('verified_fixed','exact_fixed_offer_original'),
              'conditional_estimate': ('conditional_estimate','paid_component_original_sum')}.get(offer.get('price_status'))
    rate = view.get('fx_rate_from_frozen_payload')
    return bool(status and (e.get('status'),e.get('baseline_type')) == status
                and model.number(rate) and rate > 0 and model.number(original)
                and original >= offer['price_kzt'] and model.number(rub)
                and rub == round(original/rate,2)
                and savings == round(rub-offer['price_rub'],2))


def verified_diagnostic_cards(ready):
    """Read the exact sealed V3 projection, never the old top-level family list."""
    try:
        view=ready[VIEW]
        status=ready['purchase_v3_status']
        if (status.get('status') not in ('available','stale')
                or (status.get('status')=='stale' and status.get('prices_historical') is not True)
                or status.get('source_mailing_updated_at_utc')!=view.get('source_mailing_updated_at_utc')
                or status.get('verified_view_sha256')!=view_sha256(view)
                or not verified_view_structure(view)):
            return []
        return view['catalog_items']
    except (ValueError,TypeError,KeyError,AttributeError,IndexError):
        return []


def seal_verified_view(ready,now):
    """Only the successful full producer may seal an exact fresh projection."""
    view=ready.get(VIEW)
    status=ready.get('purchase_v3_status') or {}
    if status.get('status')!='available':
        return
    try:
        start=model.timestamp(view['source_mailing_updated_at_utc'])
        observed=model.timestamp(view['commercial_observed_at_utc'])
        semantic=model.timestamp(view['semantic_snapshot_at_utc'])
        if (not verified_view_structure(view) or view.get('bindings')!=bindings()
                or status.get('source_mailing_updated_at_utc')!=view['source_mailing_updated_at_utc']
                or not start or not observed or not semantic
                or not start<=observed<=semantic<=now or now-start>COMMERCIAL_MAX_AGE
                or not all(re.fullmatch(r'[0-9a-f]{64}',view.get(k,'')) for k in
                           ('source_observation_sha256','source_sale_sha256'))):
            raise ValueError('unverified V3 projection')
        if now-start>LEGACY_COMMERCIAL_MAX_AGE:
            view['commercial_freshness_contract']=FRESHNESS_CONTRACT
        elif 'commercial_freshness_contract' in view:
            if view['commercial_freshness_contract']!=FRESHNESS_CONTRACT:
                raise ValueError('unknown freshness seal contract')
        status.update(verified_view_sha256=view_sha256(view),verified_at_utc=now.isoformat())
    except (OSError,ValueError,TypeError,KeyError,AttributeError,IndexError):
        clear_view(ready,'v3_projection_integrity')


def collection_delayed(doc,source,now):
    """A missing/older collection is not equivalent to corrupt fresh evidence."""
    if doc is None:
        return True
    if not isinstance(doc,dict) or doc.get('status')!='complete':
        return False
    start=model.timestamp(doc.get('source_mailing_updated_at_utc'))
    observed=model.timestamp(doc.get('observed_at_utc'))
    wanted=model.timestamp(source)
    return bool(start and observed and wanted and start<=observed<=now
        and (now-start>COMMERCIAL_MAX_AGE or start<wanted))


# Exact known pre-cutover canonical fallback and preceding verified snapshot.
# This is a one-time bounded compatibility migration, not a history search.
ARCHIVE_VISUAL='data/production/visual/current.json'
ARCHIVE_FALLBACK_BLOB='314e227ba08093af3fd6d189977c1533bfec1886'
ARCHIVE_ORIGIN={'commit':'f16f8e515e25fd8e9806e8667b88f892df19a11c',
                'prepared_commit':'f25d79a9343ba94134ff0e5381ee188777f9a800',
                'visual_blob':'093be7ddeffc3a3f324a693562551273ab1fd0eb'}
ARCHIVE_COMPATIBLE_PROJECTOR_BLOB='9f0b305d0b41adcd56654375f11e22c8a00009c4'
# Exact predecessor, before the presentation-only metadata projection.
DISPLAY_PREDECESSOR='3e495ed776b71fd0deaaa9c92fa6305bca65d56e'
DISPLAY_PREDECESSOR_BINDINGS={
    'scripts/purchase_v3_publication.py':'44c9c544ebd4d1e08b0af926a82c29ab112b1de3698f46623c3f7950e0f01650',
    'scripts/project_purchase_model_v3_site_preview.py':'99df3e7d527caf7045581ccf6a6cd1a1df090c18123c355b380aa097037c9e4b',
}


def git_bytes(*args):
    return subprocess.check_output(['git',*args],cwd=ROOT)


def blob_of_bytes(raw):
    return hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()


def function_ast(source,name):
    return next(node for node in ast.parse(source).body
                if isinstance(node,ast.FunctionDef) and node.name==name)


def scoring_tail(source):
    body=next(node for node in function_ast(source,'attach_view').body if isinstance(node,ast.Try)).body
    first=next(i for i,node in enumerate(body) if isinstance(node,ast.Assign)
               and any(isinstance(t,ast.Name) and t.id=='clock' for t in node.targets))
    return ast.dump(ast.Module(body=body[first:],type_ignores=[]))


# Exact accepted Chat 1 predecessor. The new scorer only narrows which
# accepted private App inputs are visible to each offer; all ordinary
# arithmetic is unchanged. This compatibility is historical read-only.
BUNDLE_SCOPE_PREDECESSOR='156713cdb068546091b08aa9ebc90bf8473f7f1a'
BUNDLE_SCOPE_MODEL_PATH='scripts/purchase_offer_model_v3_shadow.py'
BUNDLE_SCOPE_MODEL_BLOB='ce58a6825ed7f9339f66a7148df2d559a7aa7015'


def bundle_scope_model_compatible(prior_digest,expected_digest):
    try:
        prior=git_bytes('show',BUNDLE_SCOPE_PREDECESSOR+':'+BUNDLE_SCOPE_MODEL_PATH)
        path=ROOT/BUNDLE_SCOPE_MODEL_PATH
        return (hashlib.sha256(prior).hexdigest()==prior_digest
                and git_blob(path)==BUNDLE_SCOPE_MODEL_BLOB
                and digest(path)==expected_digest)
    except (OSError,ValueError,TypeError,subprocess.CalledProcessError):
        return False


def bundle_scope_predecessor_compatible(prior,expected):
    """Carry the exact previously sealed Chat 1 view, never rerank it."""
    if not isinstance(prior,dict) or set(prior)!=set(expected):
        return False
    try:
        pub_path='scripts/purchase_v3_publication.py'
        predecessor=freshness_predecessor_bindings(expected)
        if predecessor is not None:
            expected=predecessor
        for path,sha in prior.items():
            if path==BUNDLE_SCOPE_MODEL_PATH:
                if not bundle_scope_model_compatible(sha,expected[path]):
                    return False
            elif path==pub_path:
                if hashlib.sha256(git_bytes('show',BUNDLE_SCOPE_PREDECESSOR+':'+path)).hexdigest()!=sha:
                    return False
            elif expected[path]!=sha and not member_metadata_collector_compatible(path,sha,expected[path]):
                return False
        old=git_bytes('show',BUNDLE_SCOPE_PREDECESSOR+':'+pub_path).decode()
        new=(git_bytes('show',FRESHNESS_PREDECESSOR+':'+pub_path).decode()
             if predecessor is not None else Path(__file__).read_text(encoding='utf-8'))
        return (expected[pub_path]==hashlib.sha256(new.encode()).hexdigest()
                and scoring_tail(old)==scoring_tail(new)
                and all(ast.dump(function_ast(old,name))==ast.dump(function_ast(new,name))
                        for name in ('scoring_evidence','collect_in_existing_step','verified_view_structure','seal_verified_view')))
    except (OSError,ValueError,TypeError,KeyError,StopIteration,SyntaxError,subprocess.CalledProcessError):
        return False


def recover_registered_legacy_view(ready,previous,now):
    """Adopt only the exact already-published, reviewed Dec 8 source.

    A changed initial canonical fallback, unavailable Git ancestry, different
    scorer, changed ownership, different projection or bad evidence fails closed.
    The immutable archived bytes are retained; only a historical status is added.
    """
    if mode()!='visible' or not isinstance(previous,dict):
        return False
    if previous.get('purchase_v3_status')!={'status':'fallback_v2','reason':'missing_or_stale_collection'}:
        return False
    try:
        fallback=git_bytes('show','HEAD:'+ARCHIVE_VISUAL)
        if blob_of_bytes(fallback)!=ARCHIVE_FALLBACK_BLOB or json.loads(fallback)!=previous:
            return False
        origin=ARCHIVE_ORIGIN
        commit,prepared=origin['commit'],origin['prepared_commit']
        if subprocess.run(['git','merge-base','--is-ancestor',commit,'HEAD'],cwd=ROOT).returncode:
            return False
        parents=git_bytes('rev-list','--parents','-n','1',commit).decode().split()
        if len(parents)!=3 or parents[2]!=prepared:
            return False
        raw=git_bytes('show',commit+':'+ARCHIVE_VISUAL)
        if (blob_of_bytes(raw)!=origin['visual_blob']
                or git_bytes('show',prepared+':'+ARCHIVE_VISUAL)!=raw):
            return False
        doc=json.loads(raw)
        view=doc[VIEW]
        old_status=doc['purchase_v3_status']
        if old_status.get('status')!='available' or not verified_view_structure(view):
            return False
        if old_status.get('source_mailing_updated_at_utc')!=view['source_mailing_updated_at_utc']:
            return False
        # The source snapshot itself binds its exact inputs, including the
        # commercial observation and sale snapshots at the prepared commit.
        for key,path in (('source_observation_sha256','data/production/pre_ai/purchase_v3_current_observations.json'),
                         ('source_sale_sha256','data/production/pre_ai/purchase_v3_bundle_sale_observations.json')):
            if hashlib.sha256(git_bytes('show',prepared+':'+path)).hexdigest()!=view.get(key):
                return False
        old_bindings=view['bindings']
        current_bindings=bindings()
        if set(old_bindings)!=set(FILES) or set(current_bindings)!=set(FILES)|set(PERSONAL_PROJECTION_FILES):
            return False
        for path in FILES:
            historical=git_bytes('show',prepared+':'+path)
            if path=='config/purchase_v3_publication.json':
                old_cfg=json.loads(historical)
                old_cfg.pop('mode',None)
                if old_cfg!=collection_config_identity():
                    return False
                historical=json.dumps(old_cfg,sort_keys=True,separators=(',',':')).encode()
            if hashlib.sha256(historical).hexdigest()!=old_bindings[path]:
                return False
            if path not in ('config/purchase_v3_publication.json','scripts/purchase_v3_publication.py',
                            'scripts/project_purchase_model_v3_site_preview.py') and old_bindings[path]!=current_bindings[path]:
                if not ((path == SAVINGS_COLLECTOR and old_bindings[path] == previous_savings_collector_digest())
                        or (path == BUNDLE_SCOPE_MODEL_PATH and bundle_scope_model_compatible(
                            old_bindings[path],current_bindings[path]))
                        or member_metadata_collector_compatible(path,old_bindings[path],current_bindings[path])):
                    return False
        # The shared personal extraction preserves the original exact component
        # implementations and policy. Bind the new sources on future carry.
        old_rank=git_bytes('show',prepared+':scripts/priority_ranking.py').decode()
        new_rank=(ROOT/'scripts/priority_ranking.py').read_text(encoding='utf-8')
        for name in ('_as_number','_round','_clamp','_taste_component','_wishlist_component',
                     '_achievement_component','_duration_component','_risk_component','_effective_risk_codes'):
            if ast.dump(function_ast(old_rank,name))!=ast.dump(function_ast(new_rank,name)):
                return False
        # Exact personal calculation/precision statements, excluding the old
        # purchase and total operations and the combined return envelope.
        old_body=function_ast(old_rank,'build_score_breakdown').body
        new_body=function_ast(new_rank,'build_personal_breakdown').body
        new_body=[node for node in new_body if not isinstance(node,ast.Expr)]
        old_body=[node for node in old_body if not (isinstance(node,ast.Assign) and
                   any(isinstance(t,ast.Name) and t.id in ('purchase','total') for t in node.targets))]
        if ast.dump(ast.Module(body=old_body[:-1],type_ignores=[]))!=ast.dump(ast.Module(body=new_body[:-1],type_ignores=[])):
            return False
        if git_bytes('show',prepared+':config/final_ranking_policy.json')!=(ROOT/'config/final_ranking_policy.json').read_bytes():
            return False
        # The reviewed #921 change added only RUB/expiry presentation metadata;
        # historical alternatives are not presented as active offers.
        if git_blob(ROOT/'scripts/project_purchase_model_v3_site_preview.py')!=ARCHIVE_COMPATIBLE_PROJECTOR_BLOB:
            return False
        old_source=git_bytes('show',prepared+':scripts/purchase_v3_publication.py').decode()
        new_source=Path(__file__).read_text(encoding='utf-8')
        for name in ('scoring_evidence','collect_in_existing_step'):
            if ast.dump(function_ast(old_source,name))!=ast.dump(function_ast(new_source,name)):
                return False
        if scoring_tail(old_source)!=scoring_tail(new_source):
            return False
        old_producer=git_bytes('show',prepared+':scripts/build_final_visual_payload.py').decode()
        new_producer=(ROOT/'scripts/build_final_visual_payload.py').read_text(encoding='utf-8')
        for name in ('project_v3_catalog','annotate_v3_provisional'):
            if ast.dump(function_ast(old_producer,name))!=ast.dump(function_ast(new_producer,name)):
                return False
        verified=model.timestamp(git_bytes('show','-s','--format=%cI',commit).decode().strip())
        start=model.timestamp(view['source_mailing_updated_at_utc'])
        observed=model.timestamp(view['commercial_observed_at_utc'])
        semantic=model.timestamp(view['semantic_snapshot_at_utc'])
        if (not start or not observed or not semantic or not verified
                or not start<=observed<=semantic<=verified<=now or verified-start>timedelta(hours=18)):
            return False
        ready[VIEW]=view
        ready['purchase_v3_status']={**old_status,'status':'stale','reason':'commercial_collection_delayed',
            'prices_historical':True,'verified_at_utc':verified.isoformat(),
            'verified_view_sha256':view_sha256(view),'archive_origin':dict(origin),
            'archive_compatibility_bindings':current_bindings}
        return True
    except (OSError,ValueError,TypeError,KeyError,AttributeError,IndexError,StopIteration,SyntaxError,
            subprocess.CalledProcessError):
        return False


def display_compatible_bindings(prior, expected):
    """Only the exact reviewed predecessor may carry without the new fields."""
    if not isinstance(prior, dict) or set(prior) != set(expected):
        return False
    predecessor=freshness_predecessor_bindings(expected)
    if predecessor is not None:
        expected=predecessor
    if any(prior.get(k) != v for k,v in DISPLAY_PREDECESSOR_BINDINGS.items()):
        return False
    if any(expected[k] != v and not (k==BUNDLE_SCOPE_MODEL_PATH and bundle_scope_model_compatible(v,expected[k]))
           and not member_metadata_collector_compatible(k,v,expected[k])
           for k,v in prior.items() if k not in DISPLAY_PREDECESSOR_BINDINGS):
        return False
    if git_blob(ROOT/'scripts/project_purchase_model_v3_site_preview.py') != ARCHIVE_COMPATIBLE_PROJECTOR_BLOB:
        return False
    old_source=git_bytes('show',DISPLAY_PREDECESSOR+':scripts/purchase_v3_publication.py').decode()
    new_source=(git_bytes('show',FRESHNESS_PREDECESSOR+':scripts/purchase_v3_publication.py').decode()
                if predecessor is not None else Path(__file__).read_text(encoding='utf-8'))
    return (scoring_tail(old_source)==scoring_tail(new_source)
            and all(ast.dump(function_ast(old_source,name))==ast.dump(function_ast(new_source,name))
                    for name in ('scoring_evidence','collect_in_existing_step','verified_view_structure','seal_verified_view')))


def freshness_predecessor_bindings(expected):
    path='scripts/purchase_v3_publication.py'
    cfg_path='config/purchase_v3_publication.json'
    if path not in expected or cfg_path not in expected:
        return None
    old=git_bytes('show',FRESHNESS_PREDECESSOR+':'+path)
    cfg=json.loads(git_bytes('show',FRESHNESS_PREDECESSOR+':'+cfg_path))
    cfg.pop('mode',None)
    current=model.load(CONFIG)
    current.pop('mode',None)
    if (hashlib.sha256(old).hexdigest()!=FRESHNESS_PREDECESSOR_SHA256
            or current!={**cfg,'maximum_collection_age_hours':30}
            or expected[path]!=digest(Path(__file__))
            or expected[cfg_path]!=hashlib.sha256(json.dumps(current,sort_keys=True,separators=(',',':')).encode()).hexdigest()
            or scoring_tail(old.decode())!=scoring_tail(Path(__file__).read_text(encoding='utf-8'))):
        return None
    return {**expected,path:FRESHNESS_PREDECESSOR_SHA256,
            cfg_path:hashlib.sha256(json.dumps(cfg,sort_keys=True,separators=(',',':')).encode()).hexdigest()}


def freshness_predecessor_compatible(prior,expected):
    try:
        # The previous 30h seal remains valid with its ORIGINAL verification
        # clock and full bindings. Only the exact reviewed publication file
        # transition is compatible; never reseal or relabel historical bytes.
        path='scripts/purchase_v3_publication.py'
        if (expected.get(path)==digest(Path(__file__)) and isinstance(prior,dict)
                and prior=={**expected,path:PREPARATION_PUBLICATION_SHA256}):
            old=git_bytes('show',PREPARATION_PREDECESSOR+':'+path)
            if (hashlib.sha256(old).hexdigest()==PREPARATION_PUBLICATION_SHA256
                    and scoring_tail(old.decode())==scoring_tail(Path(__file__).read_text(encoding='utf-8'))):
                return True
        predecessor=freshness_predecessor_bindings(expected)
        return predecessor is not None and prior==predecessor
    except (OSError,ValueError,TypeError,KeyError,StopIteration,SyntaxError,subprocess.CalledProcessError):
        return False


def qa_30h_predecessor_compatible(prior, expected):
    """Accept only the exact old seal across the QA-only policy transition."""
    try:
        policy_path = 'config/mailing_policy.json'
        pub_path = 'scripts/purchase_v3_publication.py'
        if not isinstance(prior, dict) or set(prior) != set(expected):
            return False
        old_policy = git_bytes('show', QA_30H_PREDECESSOR + ':' + policy_path)
        old_pub = git_bytes('show', QA_30H_PREDECESSOR + ':' + pub_path)
        new_policy = (ROOT / policy_path).read_bytes()
        if (hashlib.sha256(old_policy).hexdigest() != QA_30H_OLD_POLICY
                or hashlib.sha256(new_policy).hexdigest() != QA_30H_NEW_POLICY
                or hashlib.sha256(old_pub).hexdigest() != QA_30H_OLD_PUBLICATION
                or expected.get(policy_path) != QA_30H_NEW_POLICY
                or expected.get(pub_path) != digest(Path(__file__))
                or scoring_tail(old_pub.decode()) != scoring_tail(Path(__file__).read_text())):
            return False
        return prior == {**expected, policy_path: QA_30H_OLD_POLICY,
                         pub_path: QA_30H_OLD_PUBLICATION}
    except (OSError, ValueError, TypeError, KeyError, SyntaxError,
            subprocess.CalledProcessError):
        return False


def carry_last_good_view(ready,previous,now):
    """Carry one exact previously verified canonical view, without new scoring.

    No legacy/unsealed view is promoted, no fresh price is asserted, and any
    compatibility or integrity failure leaves the neutral unavailable state.
    """
    if mode()!='visible' or not isinstance(previous,dict):
        return False
    try:
        view=previous[VIEW]
        status=previous['purchase_v3_status']
        start=model.timestamp(view['source_mailing_updated_at_utc'])
        observed=model.timestamp(view['commercial_observed_at_utc'])
        semantic=model.timestamp(view['semantic_snapshot_at_utc'])
        verified=model.timestamp(status.get('verified_at_utc'))
        expected=bindings()
        compatible=(view.get('bindings')==expected or
                    qa_30h_predecessor_compatible(view.get('bindings'),expected) or
                    freshness_predecessor_compatible(view.get('bindings'),expected) or
                    (status.get('archive_origin')==ARCHIVE_ORIGIN and
                     status.get('archive_compatibility_bindings')==expected) or
                    display_compatible_bindings(view.get('bindings'),expected) or
                    bundle_scope_predecessor_compatible(view.get('bindings'),expected) or
                    (status.get('archive_origin')==ARCHIVE_ORIGIN and
                     (freshness_predecessor_compatible(status.get('archive_compatibility_bindings'),expected)
                       or display_compatible_bindings(status.get('archive_compatibility_bindings'),expected)
                      or bundle_scope_predecessor_compatible(status.get('archive_compatibility_bindings'),expected))))
        if (status.get('status') not in ('available','stale')
                or status.get('source_mailing_updated_at_utc')!=view['source_mailing_updated_at_utc']
                or not start or not observed or not semantic or not verified
                or not start<=observed<=semantic<=verified<=now
                or verified-start>sealed_max_age(view)
                or not compatible
                or status.get('verified_view_sha256')!=view_sha256(view)
                or not verified_view_structure(view)):
            return False
        ready[VIEW]=view
        ready['purchase_v3_status']={**status,'status':'stale','reason':'commercial_collection_delayed',
                                     'prices_historical':True}
        return True
    except (OSError,ValueError,TypeError,KeyError,AttributeError,IndexError,StopIteration,SyntaxError,
            subprocess.CalledProcessError):
        return False


def carry_or_recover_view(ready,previous,now):
    return carry_last_good_view(ready,previous,now) or recover_registered_legacy_view(ready,previous,now)


def clear_view(ready,reason):
    ready.pop(VIEW,None)
    ready['purchase_v3_status']={'status':'unavailable','reason':reason}


def attach_view(ready,items,payload,now):
    """Only at the full pre-cap scope. All canonical V2 fields stay intact."""
    if mode()!='visible':
        clear_view(ready,'publication_mode_not_visible')
        return
    clear_view(ready,'full_scope_rebuild_required')
    try:
        from purchase_ownership_evidence_v3 import shadow_ownership
        from collect_purchase_archive_history_v3 import collect
        from functools import partial
        from project_purchase_model_v3_site_preview import project as project_view
        source=payload.get('source_mailing_updated_at_utc')
        try:
            current=model.load(SIDE)
        except FileNotFoundError:
            current=None
        expected=bindings()
        if not usable(current,source,now):
            clear_view(ready,'missing_or_stale_collection' if collection_delayed(current,source,now)
                       else 'invalid_collection')
            return
        if current.get('schema_version')==3:
            from collect_commercial_snapshot_v3 import bound_payload_fx_matches
            if not bound_payload_fx_matches(current,payload):
                clear_view(ready,'v3_fx_binding_mismatch')
                return
        # Existing frozen local evidence, display metadata only. The scoring tail is unchanged.
        project=partial(project_view, metadata=model.load(PRE/'content_metadata.json'),
                        fixed=model.load(PRE/'fixed_package_options.json'), store=model.load(PRE/'store_snapshot.json'))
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
        if not usable(current,source,now):
            return False
        if current.get('schema_version')==3:
            from collect_commercial_snapshot_v3 import bound_payload_fx_matches
            if not bound_payload_fx_matches(current,payload):
                return False
        view=visual.get(VIEW)
        return not (isinstance(view,dict) and visual.get('purchase_v3_status',{}).get('status')=='available'
                    and view.get('source_mailing_updated_at_utc')==source
                    and view.get('source_observation_sha256')==digest(SIDE)
                    and view.get('source_sale_sha256')==digest(SALE)
                    and view.get('bindings')==expected
                    and (current.get('schema_version')!=3
                         or view.get('fx_rate_from_frozen_payload')==current['projection_manifest']['fx_rate'])
                    and not any(c.get('end_utc') is not None and model.timestamp(c.get('end_utc')) is None
                                for c in view.get('items',[])))
    except (OSError,ValueError,TypeError,AttributeError):
        return False


def retain_or_clear_view(ready,now,previous=None):
    """Partial refresh cannot rebuild a full-scope ranking."""
    view=ready.get(VIEW)
    if mode()!='visible':
        clear_view(ready,'publication_mode_not_visible')
        return
    previous=dict(ready) if previous is None else previous
    if not isinstance(view,dict):
        clear_view(ready,'no_full_scope_view')
        try:
            source=ready.get('commercial_source_mailing_updated_at_utc') or ready.get('source_mailing_updated_at_utc')
            try:
                doc=model.load(SIDE)
            except FileNotFoundError:
                doc=None
            if collection_delayed(doc,source,now):
                recover_registered_legacy_view(ready,previous,now)
        except (OSError,ValueError,TypeError,KeyError,AttributeError):
            pass
        return
    try:
        source=ready.get('commercial_source_mailing_updated_at_utc') or ready.get('source_mailing_updated_at_utc')
        try:
            doc=model.load(SIDE)
        except FileNotFoundError:
            doc=None
        if not usable(doc,source,now):
            clear_view(ready,'full_scope_rebuild_required')
            if collection_delayed(doc,source,now):
                carry_or_recover_view(ready,previous,now)
            return
        if (view.get('bindings')!=bindings()
                or view.get('source_mailing_updated_at_utc')!=source
                or view.get('source_observation_sha256')!=digest(SIDE)
                or view.get('source_sale_sha256')!=digest(SALE)
                or (doc.get('schema_version')==3
                    and view.get('fx_rate_from_frozen_payload')!=doc['projection_manifest']['fx_rate'])
                or any(c.get('end_utc') is not None and model.timestamp(c.get('end_utc')) is None
                       for c in view.get('items',[]))):
            predecessor = qa_30h_predecessor_compatible(view.get('bindings'), bindings())
            clear_view(ready,'full_scope_rebuild_required')
            if predecessor:
                carry_last_good_view(ready, previous, now)
    except (OSError,ValueError,TypeError,KeyError,AttributeError):
        clear_view(ready,'full_scope_rebuild_required')


if __name__=='__main__':
    collect_in_existing_step()

"""Single commercial producer and immutable same-cycle reuse.

The existing GitHub pre-AI transaction remains the only writer. Store keeps
its positional/cardinality gates; fixed and V3 share only exact typed rows.
Legacy projections are retained for existing readers and price history.
"""
import hashlib
import json
import math
import os
import re
import tempfile
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path
from contextlib import contextmanager, ExitStack

import build_pre_ai_store_snapshot as store
import build_fixed_package_purchase_options as fixed
import build_pre_ai_fx_snapshot as fx
import purchase_v3_publication as pub
from purchase_v3_shared_collection import SharedFetch
from discovery_freshness import (require_fresh_discovery, require_reusable_discovery,
                                 require_store_snapshot_freshness)

REQUEST = {
    'endpoint': 'IStoreBrowseService/GetItems/v1',
    'context': {'language': 'english', 'country_code': 'KZ', 'steam_realm': 1},
    'data_request': {'include_all_purchase_options': True, 'include_basic_info': True,
                     'include_included_items': True},
}
PREFIX = {'appid': 'App_', 'packageid': 'Sub_', 'bundleid': 'Bundle_'}
BOUND_FILES = ('scripts/collect_commercial_snapshot_v3.py',
               'scripts/build_pre_ai_store_snapshot.py',
               'scripts/build_pre_ai_fx_snapshot.py',
               'scripts/discovery_freshness.py',
               'config/fixed_package_purchase_option_contract.json',
               'config/deal_quality_contract.json')


@contextmanager
def temporary_bindings(module, **values):
    originals = {k: getattr(module, k) for k in values}
    try:
        for key, value in values.items():
            setattr(module, key, value)
        yield
    finally:
        for key, value in originals.items():
            setattr(module, key, value)


def canonical_digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def consolidated_bindings():
    return {**pub.collection_bindings(), **{p: pub.digest(pub.ROOT / p) for p in BOUND_FILES},
            'request_shape_sha256': canonical_digest(REQUEST)}


def v3_evidence_digest(doc):
    if doc.get('status') == 'complete':
        return canonical_digest({k:doc[k] for k in ('public','personal','metrics')})
    if doc.get('status') == 'unavailable' and not any(k in doc for k in ('public','personal','metrics')):
        return None
    raise ValueError('invalid bound V3 evidence status')


def projection_paths():
    return {'store': store.STORE_OUT, 'content': store.METADATA_OUT,
            'fixed': fixed.OUT, 'fx': fx.OUT}


def checked_time(value):
    dt = pub.model.timestamp(value)
    if dt is None:
        raise ValueError('invalid bound commercial clock')
    return dt


def exact_key(kind, pid):
    if kind not in PREFIX or type(pid) is not int or pid <= 0:
        raise ValueError('invalid exact typed identity')
    return PREFIX[kind] + str(pid)


class CommercialFetch(SharedFetch):
    """Reuse only exact raw rows after the original full Store validation."""
    def __init__(self, fetch):
        super().__init__(fetch)
        self.store_inputs = {}

    def seed_validated_store_batch(self, requested, returned):
        if len(requested) != len(returned):
            raise ValueError('incomplete Store batch')
        self.requests['store_content_collection'] += 1
        self.ids['store_content_collection'] += len(requested)
        for (feed_key, rid), row in zip(requested, returned):
            kind, pid = next(iter(rid.items()))
            key = exact_key(kind, pid)
            exact = row.get('item_type', 0) == self.kinds[kind] and row.get('id') == pid
            raw_digest = canonical_digest(row)
            if feed_key in self.store_inputs:
                raise ValueError('duplicate Store source identity')
            self.store_inputs[feed_key] = {'identity': key, 'response_sha256': raw_digest, 'shared': exact}
            if exact:
                typed = (kind, pid)
                if typed in self.cache and self.cache[typed] != row:
                    raise ValueError('conflicting exact Store observations')
                self.cache[typed] = row

    def fact_manifest(self):
        return {exact_key(kind, pid): None if row is None else canonical_digest(row)
                for (kind, pid), row in sorted(self.cache.items())}


def earliest_known_expiry(store_doc, fixed_doc, cache):
    """Keep the original price selection; bind its actual singleton expiry.

    The legacy fixed content projection does not store singleton expiry.
    Never infer it from an anchor or a different offer. Ambiguity prevents
    reuse, not a new unverified price.
    """
    ends = []
    def add(value):
        if value is not None:
            ends.append(int(checked_time(value).timestamp()))
    for row in store_doc['entries'].values():
        add(row.get('discount_end_utc'))
    content_ends = {}
    reusable = True
    for package in fixed_doc['packages'].values():
        add(package.get('discount_end_utc'))
        for row in package['included_content']:
            pid = row.get('standalone_purchase_packageid')
            if pid is None:
                continue
            aid = int(row['appid'])
            item = cache.cache.get(('appid', aid))
            if item is None:
                raise ValueError('missing selected singleton App observation')
            matches = [o for p, price, o in fixed.candidate_single_app_purchase_options(aid, item)
                       if p == pid and price == row['current_standalone_kzt']]
            def option_end(o):
                return min((int(d['discount_end_date']) for d in o.get('active_discounts') or []
                            if int(d.get('discount_end_date') or 0) > 0), default=None)
            facts = {(o.get('final_price_in_cents'), o.get('original_price_in_cents'),
                      o.get('discount_pct'), option_end(o)) for o in matches}
            if not facts:
                raise ValueError('missing selected singleton price/expiry')
            if len(facts) != 1:
                reusable = False
                continue
            end = next(iter(facts))[-1]
            key = f'App_{aid}/Sub_{pid}'
            if key in content_ends and content_ends[key] != end:
                reusable = False
            content_ends[key] = end
            if end is not None:
                ends.append(end)
    return min(ends, default=None), content_ends, reusable


def validate_bound_projection(doc, scope, now, *, paths=None, require_reusable=False):
    """Validate all exact current materials; never upgrade legacy evidence."""
    paths = projection_paths() if paths is None else paths
    manifest = doc['projection_manifest']
    if (doc.get('schema_version') != 3 or doc.get('scope') != scope
            or doc.get('source_mailing_updated_at_utc') != scope['source']
            or doc.get('bindings') != pub.member_metadata_compatible_bindings(doc, consolidated_bindings())
            or manifest['schema_version'] != 1 or manifest['request'] != REQUEST
            or manifest['v3_evidence_sha256'] != v3_evidence_digest(doc)
            or manifest['sha256'] != canonical_digest({k: v for k, v in manifest.items() if k != 'sha256'})
            or manifest['artifact_sha256'] != {k: pub.digest(p) for k, p in paths.items()}):
        raise ValueError('commercial manifest/material mismatch')
    start = checked_time(scope['source'])
    observed = checked_time(doc['observed_at_utc'])
    completed = checked_time(manifest['completed_at_utc'])
    if not start <= observed <= completed <= now or now - start > pub.COMMERCIAL_MAX_AGE:
        raise ValueError('stale or future commercial projection')
    st, md, fp, fd = (pub.model.load(paths[k]) for k in ('store','content','fixed','fx'))
    require_store_snapshot_freshness(st)
    if (any(d.get('status') != 'complete' for d in (st,md,fp,fd))
            or st['discovery_source_updated_at_utc'] != scope['source']
            or md['source_updated_at_utc'] != scope['source']
            or fp['source_mailing_updated_at_utc'] != scope['source']
            or not start <= checked_time(st['observed_at_utc']) <= checked_time(fp['observed_at_utc']) <= observed
            or md['observed_at_utc'] != st['observed_at_utc']
            or fd['source_store_observed_at_utc'] != st['observed_at_utc']
            or not observed <= checked_time(fd['observed_at_utc']) <= completed
            or st.get('classification_complete') is not True
            or md.get('complete_coverage') is not True
            or fp.get('classification_complete') is not True
            or fd.get('complete_coverage') is not True):
        raise ValueError('incomplete or misaligned commercial projections')
    active, inactive = set(st['entries']), set(st['inactive_entries'])
    if (active & inactive or active | inactive != set(md['entries'])
            or len(active | inactive) != st['source_item_count']
            or len(md['entries']) != md['entry_count']
            or len(active) != st['entry_count']
            or active != set(fd['entries']) or len(active) != fd['entry_count']
            or len(active) != fd['source_store_entry_count']
            or fp['current_app_candidate_count'] != len(scope['appids'])
            or set(fp['packages']) - set(fp['package_classifications'])
            or not set(scope['direct_subids']) <= set(fp['package_classifications'])
            or len(fp['package_classifications']) != fp['classified_package_count']
            or fp['classified_package_count'] != fp['discovered_packageid_count']
            or len(fp['packages']) != fp['eligible_package_count']):
        raise ValueError('commercial projection coverage mismatch')
    facts, store_inputs = manifest['facts'], manifest['store_inputs']
    if (set(store_inputs) != active | inactive
            or not {'App_'+str(x) for x in scope['appids']} <= set(facts)
            or not set(scope['direct_subids']) <= set(facts)
            or not set(fp['package_classifications']) <= set(facts)):
        raise ValueError('incomplete exact response manifest')
    for key, value in facts.items():
        if not re.fullmatch(r'(App|Sub|Bundle)_[1-9][0-9]*', key) or (value is not None and
                not re.fullmatch(r'[0-9a-f]{64}', value)):
            raise ValueError('invalid response manifest identity/digest')
    for row in store_inputs.values():
        if (row['identity'] not in facts or not re.fullmatch(r'[0-9a-f]{64}', row['response_sha256'])
                or type(row['shared']) is not bool
                or (row['shared'] and facts[row['identity']] != row['response_sha256'])):
            raise ValueError('Store response manifest mismatch')
    if any(facts['App_'+str(x)] is None for x in scope['appids']):
        raise ValueError('missing source App evidence')
    if doc['status'] == 'complete':
        from purchase_v3_shared_collection import validate_member_metadata
        validate_member_metadata(doc['public'], doc['personal'], pub.model.load(pub.OWNER),
            pub.model.load(pub.ROOT/'config/mailing_policy.json')['visible_paid_publication'])
        for aid in doc['personal'].get('analysis_member_metadata', {}):
            if not facts.get('App_'+aid):
                raise ValueError('unbound member metadata App')
        for row in doc['public']['public_offer_observations']:
            if not facts.get(row['id']):
                raise ValueError('unbound returned V3 offer')
        for key in doc['public']['missing_offer_ids']:
            if key not in facts or facts[key] is not None:
                raise ValueError('unbound V3 omission')
        for row in doc['personal']['rows']:
            evidence = row.get('public_package_evidence') or {}
            if evidence.get('contents_complete') is True:
                for component in evidence['packages']:
                    if not facts.get('Sub_'+str(component['packageid'])):
                        raise ValueError('unbound V3 component')
    selected_singletons = set()
    for key, package in fp['packages'].items():
        if (facts[key] is None or package['key'] != key
                or package.get('included_content_complete_for_all_included_appids') is not True
                or {str(x) for x in package['all_included_appids']} !=
                   {str(x['appid']) for x in package['included_content']}):
            raise ValueError('incomplete bound fixed membership')
        for row in package['included_content']:
            aid='App_'+str(row['appid'])
            if not facts.get(aid):
                raise ValueError('unbound fixed content App')
            pid=row.get('standalone_purchase_packageid')
            if pid is not None:
                sub='Sub_'+str(pid)
                if not facts.get(sub):
                    raise ValueError('unbound fixed singleton Sub')
                selected_singletons.add(aid+'/'+sub)
    singleton_ends=manifest['singleton_expiry_epochs']
    if (not set(singleton_ends)<=selected_singletons
            or (manifest['selected_singleton_evidence_unambiguous'] is True
                and set(singleton_ends)!=selected_singletons)
            or any(v is not None and (type(v) is not int or v<=0) for v in singleton_ends.values())):
        raise ValueError('unbound singleton expiry')
    known_ends=[int(checked_time(row['discount_end_utc']).timestamp())
                for row in (*st['entries'].values(),*fp['packages'].values())
                if row.get('discount_end_utc') is not None]
    known_ends.extend(v for v in singleton_ends.values() if v is not None)
    if manifest['earliest_known_expiry_epoch']!=min(known_ends,default=None):
        raise ValueError('changed known price expiry')
    rate = fd['fx']['kzt_per_rub']
    if (fd['fx']['base'] != 'RUB' or fd['fx']['quote'] != 'KZT'
            or not math.isfinite(rate) or rate <= 0 or manifest['fx_rate'] != rate):
        raise ValueError('invalid bound FX')
    for key, row in fd['entries'].items():
        sr = st['entries'][key]
        if (row['final_kzt'] != sr['final_kzt'] or row['original_kzt'] != sr['original_kzt']
                or not math.isclose(row['final_rub_unrounded'], sr['final_kzt']/rate, abs_tol=1e-12, rel_tol=0)
                or not math.isclose(row['original_rub_unrounded'], sr['original_kzt']/rate, abs_tol=1e-12, rel_tol=0)):
            raise ValueError('changed exact FX conversion')
    if require_reusable:
        if manifest['v3_enabled'] != (pub.mode() != 'disabled'):
            raise ValueError('commercial mode changed')
        if manifest['selected_singleton_evidence_unambiguous'] is not True:
            raise ValueError('selected singleton evidence ambiguous')
        end = manifest['earliest_known_expiry_epoch']
        if end is not None and end <= now.timestamp():
            raise ValueError('known bound price expired')
        age = (now - checked_time(fd['fx']['provider_updated_at_utc'])).total_seconds()/3600
        if age < -1 or age > fd['fx']['max_rate_age_hours']:
            raise ValueError('bound FX expired')
    return manifest


def bound_payload_fx_matches(doc, payload):
    """The canonical payload must use the exact FX projection, not another rate."""
    if doc.get('schema_version') != 3:
        return True
    try:
        frozen = pub.model.load(fx.OUT)['fx']
        binding = payload['fx_binding']
        return (binding['kzt_per_rub'] == frozen['kzt_per_rub']
                == doc['projection_manifest']['fx_rate']
                and binding['provider_updated_at_utc'] == frozen['provider_updated_at_utc'])
    except (OSError, ValueError, TypeError, AttributeError, KeyError):
        return False


def same_source(path, source):
    try:
        row = pub.model.load(path)
        return source in (row.get('source_mailing_updated_at_utc'),
                          row.get('discovery_source_updated_at_utc'), row.get('source_updated_at_utc'))
    except (OSError,ValueError,TypeError,AttributeError):
        return False


def main():
    started = time.monotonic()
    scope = pub.collection_scope()
    source = scope['source']
    now = datetime.now(timezone.utc)
    discovery = (pub.model.load(store.MANIFEST),pub.model.load(store.SHORTLIST_INDEX),
                 pub.model.load(store.MAILING_INDEX))
    expected = consolidated_bindings()
    outputs = projection_paths()
    if any(same_source(path,source) for path in (pub.SIDE,*outputs.values())):
        # Only the existing non-daily GitHub trigger may reuse a previous
        # cycle, and only through the exact bound projection checks below.
        require_reusable_discovery(*discovery,now,
            allow_prior_cycle=os.environ.get('PRE_AI_ALLOW_BOUND_PRIOR_CYCLE_REUSE')=='true')
        try:
            previous = pub.model.load(pub.SIDE)
            validate_bound_projection(previous,scope,now,require_reusable=True)
            if previous['status'] == 'complete':
                if not pub.usable(previous,source,now):
                    raise ValueError('invalid bound V3 evidence')
            elif previous['status'] != 'unavailable':
                raise ValueError('unknown bound V3 status')
        except (OSError,ValueError,TypeError,AttributeError,KeyError,IndexError,SystemExit) as exc:
            raise SystemExit('COMMERCIAL_COLLECTION=WAIT_NEXT_COMMERCIAL_CYCLE '+type(exc).__name__) from exc
        print('COMMERCIAL_COLLECTION=REUSED http_batches=0 elapsed_seconds='+str(round(time.monotonic()-started,3)))
        return

    # A new collection always needs a complete current-cycle discovery.
    require_fresh_discovery(*discovery,now)
    with tempfile.TemporaryDirectory(prefix='commercial-v3-') as td:
        tmp = Path(td)
        staged = {k: tmp/p.name for k,p in outputs.items()}
        cache = CommercialFetch(fixed.fetch_raw_batch)
        enabled = pub.mode() != 'disabled'
        with ExitStack() as stack:
            stack.enter_context(temporary_bindings(store,OUT_DIR=tmp,STORE_OUT=staged['store'],
                                                   METADATA_OUT=staged['content']))
            stack.enter_context(temporary_bindings(fixed,OUT=staged['fixed'],fetch_raw_batch=cache))
            store.main(on_validated_batch=cache.seed_validated_store_batch)
            cache.phase='existing_fixed_collection'
            reason = None
            try:
                fixed.main_with_shared_collection(cache if enabled else None,tmp if enabled else None,
                                                  optimized_only=enabled)
                if not enabled:
                    reason='collection_disabled'
            except Exception as exc:
                # The fixed producer writes only after complete classification.
                # Preserve the existing optional V3 failure isolation.
                if not staged['fixed'].exists():
                    raise
                reason=type(exc).__name__
        fixed_doc = pub.model.load(staged['fixed'])
        store_doc = pub.model.load(staged['store'])
        end, singleton_ends, reusable = earliest_known_expiry(store_doc,fixed_doc,cache)
        doc = {'schema_version':3,'source_mailing_updated_at_utc':source,
               'bindings':expected,'scope':scope,'status':'unavailable',
               'observed_at_utc':fixed_doc['observed_at_utc']}
        sale = None
        if reason is None:
            try:
                public=pub.model.load(tmp/'purchase-model-v3-public-bundles.json')
                personal=pub.model.load(tmp/'purchase-model-v3-personal-bundles.json')
                metrics=pub.model.load(tmp/'purchase-model-v3-collection-metrics.json')
                sale=pub.model.load(tmp/'purchase-model-v3-bundle-sale-observations.json')
                doc.update(status='complete',observed_at_utc=personal['observed_at_utc'],
                           public=public,personal=personal,metrics=metrics)
                if not pub.fresh(doc,source,datetime.now(timezone.utc),expected):
                    raise ValueError('invalid V3 collection clock')
                pub.validate_evidence(doc,scope,sale)
            except Exception as exc:
                reason=type(exc).__name__
                sale=None
                doc={k:v for k,v in doc.items() if k not in ('public','personal','metrics')}
                doc.update(status='unavailable',observed_at_utc=fixed_doc['observed_at_utc'])
        if reason is not None:
            doc['reason']=reason
        fx.main(store_path=staged['store'],out_path=staged['fx'])
        manifest = {'schema_version':1,'request':REQUEST,'v3_enabled':enabled,
                    'completed_at_utc':datetime.now(timezone.utc).isoformat(),
                    'artifact_sha256':{k:pub.digest(p) for k,p in staged.items()},
                    'facts':cache.fact_manifest(),'store_inputs':cache.store_inputs,
                    'v3_evidence_sha256':v3_evidence_digest(doc),
                    'earliest_known_expiry_epoch':end,'singleton_expiry_epochs':singleton_ends,
                    'selected_singleton_evidence_unambiguous':reusable,
                    'fx_rate':pub.model.load(staged['fx'])['fx']['kzt_per_rub']}
        manifest['sha256']=canonical_digest(manifest)
        doc['projection_manifest']=manifest
        validate_bound_projection(doc,scope,datetime.now(timezone.utc),paths=staged)
        if pub.collection_scope()!=scope or consolidated_bindings()!=expected:
            raise ValueError('commercial scope or collector changed during collection')
        if sale is not None:
            sale_path=tmp/'sale.json'
            pub.write(sale_path,sale)
            doc['sale_sha256']=pub.digest(sale_path)
        side_path=tmp/'side.json'
        pub.write(side_path,doc)
        # The existing persistence step commits all these bytes together.
        for key,path in outputs.items():
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(staged[key].read_bytes())
        if sale is not None:
            pub.SALE.write_bytes(sale_path.read_bytes())
        pub.SIDE.write_bytes(side_path.read_bytes())
        print('COMMERCIAL_COLLECTION='+doc['status'].upper(),json.dumps({
            'http_batches_by_phase':dict(cache.requests),'cached_item_reads':cache.reused,
            'fx_http_batches':1,'response_manifest_identities':len(manifest['facts']),
            'elapsed_seconds':round(time.monotonic()-started,3)},sort_keys=True))


if __name__ == '__main__':
    main()

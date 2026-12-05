"""Inactive offer-model V3 scorer and deterministic catalogue replay.

Input is the canonical OLD full pre-cap ranked catalogue; no taste generation,
no HTTP calls, no writes to production. All money in exact KZT until division.
"""
import json
import math
from datetime import datetime, date, timedelta
from pathlib import Path

ROOT = Path('.')
CONFIG = ROOT / 'config/purchase_offer_model_v3_shadow.json'


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def number(x):
    return isinstance(x, (float, int)) and not isinstance(x, bool) and math.isfinite(x)


def ids(values):
    return {str(x) for x in values or [] if str(x).isdigit() and int(x) > 0}


def timestamp(s):
    if not isinstance(s, str):
        return None
    try:
        dt = datetime.fromisoformat(s.replace('Z', '+00:00'))
        return dt if dt.tzinfo else None
    except ValueError:
        return None


def canonical_key(key):
    return isinstance(key, str) and any(
        key.startswith(prefix) and key[len(prefix):].isdigit()
        and int(key[len(prefix):]) > 0 for prefix in ('Sub_', 'Bundle_')
    )


def history_position(entry, offer):
    """Only exact entitlement/region-bound histories; no App price borrowed by bundles."""
    if not isinstance(entry, dict) or entry.get('offer_id') != offer['id']:
        return 'unverified'
    if (entry.get('country_code') != 'KZ'
            or ids(entry.get('entitlement_ids')) != ids(offer['entitlement_ids'])
            or not entry.get('source')
            or not offer.get('contents_complete')
            or entry.get('account_binding') != offer.get('account_binding')):
        return 'unverified'
    if entry.get('previously_free') is True:
        return 'previously_free'
    minimum = entry.get('historical_min_kzt')
    if not number(minimum) or minimum <= 0:
        return 'unverified'
    delta = offer['final_kzt'] / minimum - 1
    return ('record' if delta <= 0 else 'near_record' if delta <= .1000000001
            else 'good_vs_history' if delta <= .2500000001 else 'well_above_history')


def rarity_points(entry, offer, as_of, policy):
    """Conservative recurrence proxy; gaps/duplicates/future days fail closed."""
    if (not isinstance(entry, dict) or entry.get('offer_id') != offer['id']
            or entry.get('country_code') != 'KZ'
            or ids(entry.get('entitlement_ids')) != ids(offer['entitlement_ids'])
            or entry.get('account_binding') != offer.get('account_binding')
            or not offer.get('contents_complete')
            or not entry.get('source') or entry.get('daily_coverage_complete') is not True):
        return None
    rows = entry.get('daily_prices') or []
    try:
        days = [(date.fromisoformat(x['date']), x['final_kzt']) for x in rows]
    except (ValueError, KeyError, TypeError):
        return None
    days.sort()
    minimum = policy['rarity']['minimum_daily_observations']
    if (len(days) < minimum or not days or days[-1][0] != as_of.date() - timedelta(days=1)
            or any(not number(p) or p <= 0 for _, p in days)
            or any(b[0] - a[0] != timedelta(days=1) for a, b in zip(days, days[1:]))):
        return None
    count = sum(p <= offer['final_kzt'] for _, p in days)
    episodes = sum(p <= offer['final_kzt'] and (i == 0 or days[i-1][1] > offer['final_kzt'])
                   for i, (_, p) in enumerate(days))
    episodes_per_90 = episodes * 90 / len(days)
    frequency_factor = max(0, 1-episodes_per_90/policy['rarity']['full_frequency_episodes_per_90_days'])
    return {'points': policy['weights']['rarity'] * (1-count/len(days)) * frequency_factor,
            'equal_or_lower_days': count, 'observed_days': len(days),
            'equal_or_lower_episodes': episodes}



def archive_evidence(entry, offer, as_of, policy):
    """Exact past observations only: missing days never become no-sale days.

    A cheaper verified past observation can disprove a current record claim,
    but a sample minimum cannot establish a lifetime record. For incomplete
    windows report frequency bounds, not a rarity score.
    """
    if (not isinstance(entry,dict) or entry.get('offer_id')!=offer['id']
            or entry.get('country_code')!='KZ' or not entry.get('source')
            or not offer.get('contents_complete') or offer.get('account_binding')
            or entry.get('account_binding') is not None
            or ids(entry.get('entitlement_ids'))!=ids(offer.get('entitlement_ids'))):
        return None
    by_day={}
    for row in entry.get('daily_prices') or []:
        try:
            day=date.fromisoformat(row['date'])
            observed=timestamp(row.get('observed_at_utc'))
            price=row['final_kzt']
        except (ValueError,TypeError,KeyError):
            return None
        if (not observed or observed>=as_of or observed.date()!=day
                or day in by_day or not row.get('source_commit')
                or not number(price) or price<=0):
            return None
        by_day[day]=price
    if not by_day:
        return None
    window=policy['rarity']['minimum_daily_observations']
    start=as_of.date()-timedelta(days=window)
    recent={d:p for d,p in by_day.items() if start<=d<as_of.date()}
    qualifying=sum(p<=offer['final_kzt'] for p in recent.values())
    unknown=window-len(recent)
    minimum=min(by_day.values())
    delta=offer['final_kzt']/minimum-1
    ceiling=('record' if delta<=0 else 'near_record' if delta<=.1000000001
             else 'good_vs_history' if delta<=.2500000001 else 'well_above_history')
    return {'source':entry['source'],'observed_days':len(by_day),
            'equal_or_lower_observed_days':sum(p<=offer['final_kzt'] for p in by_day.values()),
            'observed_period_min_kzt':minimum,'missing_days_are_unknown':True,
            'historical_position_best_possible':ceiling,
            'window_days':window,'window_observed_days':len(recent),
            'window_unknown_days':unknown,'window_equal_or_lower_observed_days':qualifying,
            'daily_observation_frequency_bounds':[qualifying/window,(qualifying+unknown)/window],
            'sample_minimum_is_not_lifetime_minimum':True}



def observed_sale_recurrence(entry,offer,as_of,policy):
    """Report observed comparable sale groups, never infer missing regular prices."""
    if (not isinstance(entry,dict) or entry.get('offer_id')!=offer['id']
            or entry.get('country_code')!='KZ' or not entry.get('source')
            or not offer.get('contents_complete') or offer.get('account_binding')
            or entry.get('account_binding') is not None
            or ids(entry.get('entitlement_ids'))!=ids(offer.get('entitlement_ids'))):
        return None
    groups=entry.get('sale_episodes')
    if not isinstance(groups,list):
        return None
    if not groups:
        return None
    start=as_of.date()-timedelta(days=policy['rarity']['minimum_daily_observations'])
    comparable=0
    days=set()
    latest=None
    uncertain=0
    observed_groups=0
    for g in groups:
        first=timestamp(g.get('first_observed_utc'))
        last=timestamp(g.get('last_observed_utc'))
        if not first or not last or first>last or last>=as_of:
            return None
        observed=set()
        qualifying=set()
        for seg in g.get('segments',[]):
            price=seg.get('final_kzt')
            pct=seg.get('discount_percent')
            if not number(price) or price<=0 or not number(pct) or not 0<pct<=100 or not seg.get('first_source_commit'):
                return None
            try:
                ds={date.fromisoformat(d) for d in seg['observed_dates']}
            except (TypeError,KeyError,ValueError):
                return None
            if any(d<first.date() or d>last.date() for d in ds):
                return None
            recent={d for d in ds if start<=d<as_of.date()}
            observed |= recent
            if price<=offer['final_kzt']:
                qualifying |= recent
        if observed:
            observed_groups+=1
            uncertain+=int(g.get('gap_or_end_change_uncertain') is True)
        if qualifying:
            comparable+=1
            days |= qualifying
            latest=max(qualifying | ({latest} if latest else set()))
    return {'window_days':policy['rarity']['minimum_daily_observations'],
            'observed_sale_groups':observed_groups,
            'observed_equal_or_lower_sale_groups':comparable,
            'observed_equal_or_lower_discount_days':len(days),
            'last_equal_or_lower_observed_date':latest.isoformat() if latest else None,
            'groups_with_gap_or_end_change':uncertain,
            'observed_groups_not_complete_frequency':True,
            'missing_days_are_unknown':True,
            'no_additional_price_requests':True}



def budget_reason(offer, fit, history, rub, mailing):
    d = mailing['deal_selection']
    v = mailing['visible_paid_publication']
    if not number(rub) or rub <= 0 or rub > d['strong_absolute_ceiling_rub']:
        return 'absolute_budget'
    if (offer['discount_percent'] < v['minimum_current_discount_percent']
            or offer['final_kzt'] > v['maximum_current_paid_price_kzt']):
        return 'paid_discovery_scope'
    if fit == 'strong':
        if rub > d['strong_standard_overage_ceiling_rub'] and (
                offer['discount_percent'] < d['exceptional_discount_min_percent_for_high_overage']
                or history not in {'record', 'near_record'}):
            return 'exceptional_budget_evidence_missing'
    elif rub > d['moderate_absolute_ceiling_rub']:
        return 'moderate_budget'
    return None


def accepted_game_index(items):
    result = {}
    for card in items:
        appids = ids(card.get('base_appids'))
        # A collection's aggregate taste is not independent per-game evidence.
        if len(appids) != 1 or card.get('family_type') != 'base_game':
            continue
        if card.get('analysis_state') != 'analyzed_fit':
            continue
        s = card.get('personal_score')
        if not number(s) or not 0 <= s <= 60:
            continue
        aid = next(iter(appids))
        if aid in result and result[aid]['id'] != card['id']:
            raise ValueError('ambiguous accepted app evidence: ' + aid)
        result[aid] = card
    return result


def build_offers(store, fixed, metadata, extra, as_of):
    """Resolve physical offer identities rather than App-card price aliases.

    Store-selected Sub IDs are exact price identities, but membership is
    incomplete unless separately resolved. Never invent a singleton set.
    """
    offers, rejected, aliases = {}, [], {}
    content = {}
    for key, row in metadata.get('entries', {}).items():
        if key.startswith('App_') and isinstance(row, dict):
            content[key[4:]] = {'appid': key[4:], 'app_type': row.get('app_type'),
                                  'parent_appid': row.get('fullgame_appid')}
    def put(row, replace=False):
        key = row['id']
        if not canonical_key(key) or not number(row.get('final_kzt')) or row['final_kzt'] <= 0:
            rejected.append({'id': key, 'reason': 'invalid_offer_identity_or_price'})
            return
        if not number(row.get('discount_percent')) or not 0 <= row['discount_percent'] <= 100:
            rejected.append({'id': key, 'reason': 'discount_unverified'})
            return
        end = timestamp(row.get('end_utc'))
        if end and end <= as_of:
            rejected.append({'id': key, 'reason': 'expired_at_replay'})
            return
        if key in offers and not replace:
            if (abs(offers[key]['final_kzt'] - row['final_kzt']) > .000001
                    or (offers[key].get('contents_complete') and row.get('contents_complete')
                        and ids(offers[key]['entitlement_ids']) != ids(row.get('entitlement_ids')))):
                rejected.append({'id': key, 'reason': 'conflicting_price_observations'})
                offers[key]['identity_conflict'] = True
            return
        row['entitlement_ids'] = sorted(ids(row.get('entitlement_ids')), key=int)
        offers[key] = row

    for key, p in fixed.get('packages', {}).items():
        if key != 'Sub_' + str(p.get('packageid')) or not p.get('fixed_price_semantics'):
            rejected.append({'id': key, 'reason': 'fixed_identity_mismatch'})
            continue
        members = ids(p.get('all_included_appids'))
        rows = p.get('included_content') or []
        rowids = ids([r.get('appid') for r in rows])
        for r in rows:
            content[str(r['appid'])] = r
        put({'id': key, 'title': p.get('title'), 'final_kzt': p.get('final_kzt'),
             'discount_percent': p.get('discount_percent'), 'end_utc': p.get('discount_end_utc'),
             'entitlement_ids': members, 'contents_complete': bool(members and members == rowids
                  and p.get('included_content_complete_for_all_included_appids')),
             'source': 'fixed_package_options', 'account_binding': None})

    # Source-verified singleton routes: include even if not selected on App card.
    for aid, r in content.items():
        pid = r.get('standalone_purchase_packageid')
        if r.get('valuation_status') != 'verified_single_app_purchase_route' or not pid:
            continue
        key = 'Sub_' + str(pid)
        put({'id': key, 'title': r.get('standalone_purchase_option_name') or r.get('title'),
             'final_kzt': r.get('current_standalone_kzt'),
             'discount_percent': r.get('standalone_discount_percent'), 'end_utc': None,
             'entitlement_ids': [aid], 'contents_complete': True,
             'source': 'verified_single_app_purchase_route', 'account_binding': None})

    for key, r in store.get('entries', {}).items():
        pid = r.get('purchase_packageid')
        if not pid or not str(pid).isdigit() or int(pid) <= 0:
            rejected.append({'id': key, 'reason': 'no_exact_selected_packageid'})
            continue
        route = 'Sub_' + str(pid)
        if key.startswith('Sub_') and key != route:
            rejected.append({'id': key, 'reason': 'sub_route_identity_mismatch'})
            continue
        aliases[key] = route
        if route not in offers:
            put({'id': route, 'title': r.get('purchase_option_name') or r.get('title'),
                 'final_kzt': r.get('final_kzt'), 'discount_percent': r.get('discount_percent'),
                 'end_utc': r.get('discount_end_utc'), 'entitlement_ids': [],
                 'contents_complete': False, 'source': 'store_selected_route',
                 'account_binding': None})
        o = offers.get(route)
        if not o:
            continue
        if not number(r.get('final_kzt')) or abs(o['final_kzt'] - r['final_kzt']) > .000001:
            o['identity_conflict'] = True
        if key.startswith('App_') and key[4:].isdigit():
            if o['contents_complete'] and key[4:] not in o['entitlement_ids']:
                o['identity_conflict'] = True
            elif not o['contents_complete']:
                o['entitlement_ids'] = sorted(ids(o['entitlement_ids']) | {key[4:]}, key=int)
        if r.get('discount_end_utc'):
            o['end_utc'] = r['discount_end_utc']

    # Dynamic / account-specific input is a distinct, explicitly verified
    # purchase quote; anonymous Complete The Set estimates cannot be ranked.
    if extra.get('country_code') == 'KZ' and extra.get('source_mailing_updated_at_utc') == fixed.get('source_mailing_updated_at_utc'):
        for row in extra.get('dynamic_offers', []):
            key = row.get('id')
            if not canonical_key(key) or not key.startswith('Bundle_'):
                rejected.append({'id': key, 'reason': 'dynamic_identity_invalid'})
                continue
            if (row.get('price_verified') is not True or row.get('contents_complete') is not True
                    or not row.get('source') or not ids(row.get('entitlement_ids'))
                    or row.get('pricing_mode') not in {'must_purchase_together', 'complete_the_set'}
                    or (row.get('pricing_mode') == 'complete_the_set' and (
                        not row.get('account_binding') or row.get('account_quote_verified') is not True
                        or row.get('account_binding') != (extra.get('ownership') or {}).get('account_binding')
                        or not (extra.get('ownership') or {}).get('source')
                        or (extra.get('ownership') or {}).get('complete') is not True
                        or ids(row.get('paid_entitlement_ids')) != (ids(row.get('entitlement_ids')) - ids((extra.get('ownership') or {}).get('owned_appids')))))):
                rejected.append({'id': key, 'reason': 'dynamic_exact_quote_unverified'})
                continue
            for member in row.get('content') or []:
                content[str(member['appid'])] = member
            put(dict(row))
    return offers, content, aliases, rejected


def score_offers(items, offers, content, aliases, extra, history_snapshot, as_of, rate, policy, mailing):
    accepted = accepted_game_index(items)
    membership = {}
    for card in items:
        for aid in ids(card.get('base_appids')):
            membership.setdefault(aid, []).append(card)
    ownership = extra.get('ownership') or {}
    owned = ids(ownership.get('owned_appids')) if ownership.get('source') else set()
    owned_packages = ids(ownership.get('owned_packageids')) if ownership.get('source') else set()
    ownership_complete = bool(ownership.get('source') and ownership.get('complete') is True
                              and ownership.get('account_binding'))
    exact_history = extra.get('offer_history') or {}
    archived_history = extra.get('archive_price_observations') or {}
    dlc_evidence = extra.get('content_evidence') or {}
    novelty = extra.get('novelty_evidence') or {}
    weights = policy['weights']
    scores = []
    for key, offer in sorted(offers.items()):
        member_ids = ids(offer['entitlement_ids'])
        package_owned = key.startswith('Sub_') and key[4:] in owned_packages
        unowned = set() if package_owned else member_ids - owned
        offer_owned = member_ids if package_owned else member_ids & owned
        rub = offer['final_kzt'] / rate
        games = [aid for aid in unowned if (content.get(aid) or {}).get('app_type') == 'game' or aid in accepted]
        anchors = [accepted[aid] for aid in games if aid in accepted]
        anchors.sort(key=lambda c: (c['ranking_stage_rank'], -c['personal_score'], c['id']))
        anchor = anchors[0] if anchors else None
        reasons = []
        if not offer.get('contents_complete'):
            reasons.append('entitlements_incomplete')
        if not ownership_complete:
            reasons.append('ownership_incomplete')
        if offer.get('identity_conflict'):
            reasons.append('conflicting_identity_or_price')
        # Existing app minimum is safe only when the exact selected acquisition
        # is verified as a single-app entitlement at the same observed price.
        h = exact_history.get(key)
        if not h and offer.get('contents_complete') and len(member_ids) == 1:
            aid = next(iter(member_ids))
            appkey = 'App_' + aid
            hr = history_snapshot.get('entries', {}).get(appkey) or {}
            if (aliases.get(appkey) == key and hr.get('current_kzt') == offer['final_kzt']
                    and hr.get('cache_status') in {'confirmed_min', 'previously_free'}):
                h = {'offer_id': key, 'country_code': 'KZ', 'entitlement_ids': [aid],
                     'source': 'exact_single_app_acquisition_history',
                     'historical_min_kzt': hr.get('historical_min_kzt'),
                     'previously_free': hr.get('history_quality') == 'previously_free'}
        hist = history_position(h, offer)
        rare = rarity_points(h, offer, as_of, policy)
        archived = archived_history.get(key+':'+','.join(sorted(member_ids,key=int))) if offer.get('contents_complete') else None
        archive_summary = archive_evidence(archived,offer,as_of,policy)
        observed_sales=observed_sale_recurrence(archived,offer,as_of,policy)
        history_bound_applied=False
        if archive_summary:
            ceiling=archive_summary['historical_position_best_possible']
            # Never upgrade unknown history from a sale-oriented sample.
            # Only downgrade an optimistic cached tier contradicted by an
            # exact earlier price, or prove a >25% premium even without a min.
            if hist!='previously_free' and policy['history_points'][ceiling]<policy['history_points'][hist]:
                hist=ceiling
                history_bound_applied=True
                reasons.append('history_position_bounded_by_observed_price')
                # Do not use a bounded history for exceptional budget gates.
                reasons.append('history_position_unknown')
            if rare is None and archive_summary['window_unknown_days']==0:
                recent=[r for r in archived['daily_prices'] if
                        as_of.date()-timedelta(days=policy['rarity']['minimum_daily_observations'])
                        <=date.fromisoformat(r['date'])<as_of.date()]
                rare=rarity_points({**archived,'daily_prices':recent,'daily_coverage_complete':True},offer,as_of,policy)
        if hist == 'unverified':
            reasons.append('history_position_unknown')
        if rare is None:
            reasons.append('recurrence_unknown')
        if not anchor:
            reasons.append('no_independent_accepted_anchor')
        if package_owned or (not unowned and member_ids and offer.get('contents_complete')):
            reasons.append('all_entitlements_owned')
        if offer.get('pricing_mode') == 'must_purchase_together' and not ownership_complete:
            reasons.append('bundle_account_eligibility_unknown')
        comps = dict.fromkeys(weights, 0.0)
        comps['history_position'] = policy['history_points'][hist]
        comps['rarity'] = rare['points'] if rare else 0
        comps['price'] = weights['price'] * max(0, 1-rub/mailing['deal_selection']['strong_absolute_ceiling_rub'])
        unknown_games = sorted(set(games) - set(accepted), key=int)
        extra_games = []
        dlcs = []
        if anchor:
            anchor_ids = ids(anchor['base_appids'])
            comps['anchor'] = weights['anchor'] * anchor['personal_score']/60
            distinct = {}
            for c in anchors[1:]:
                if c['id'] != anchor['id']:
                    distinct[c['id']] = c
            extra_games = sorted(distinct.values(), key=lambda c: (-c['personal_score'], c['id']))
            for i, c in enumerate(extra_games):
                slot = policy['additional_game_slots'][i] if i < 2 else policy['additional_game_slots'][2]/max(1,len(extra_games)-2)
                comps['additional_games'] += slot*c['personal_score']/60
            supported = [aid for aid in unknown_games if (
                (extra.get('potential_game_evidence') or {}).get(aid) or {}).get('positive_evidence_verified') is True
                and ((extra.get('potential_game_evidence') or {}).get(aid) or {}).get('source')]
            comps['additional_games'] = min(weights['additional_games'], comps['additional_games'] +
                min(policy['potential_extra_cap'], policy['potential_extra_points']*len(supported)))
            if unknown_games:
                reasons.append('additional_game_fit_unknown')
            # Only exact parent and factual evidence; no value for an orphan
            # expansion or a pass whose contents might duplicate child DLCs.
            eligible_parents = ids([next(iter(ids(c['base_appids']))) for c in anchors])
            known_levels = []
            for aid in sorted(unowned, key=int):
                meta = content.get(aid) or {}
                if meta.get('app_type') not in {'dlc', 'music'}:
                    continue
                ev = dlc_evidence.get(aid) or {}
                parent = str(meta.get('parent_appid'))
                if meta.get('app_type') == 'music':
                    state = 'nonplayable'
                elif parent not in eligible_parents or ev.get('parent_appid') != parent or not ev.get('source'):
                    state = 'unknown_or_unassessed_parent'
                else:
                    state = ev.get('kind', 'unknown')
                dlcs.append({'appid': aid, 'parent_appid': parent, 'kind': state})
                if state in policy['completeness']:
                    known_levels.append(policy['completeness'][state])
                else:
                    reasons.append('dlc_value_unknown')
            # Saturating max: overlapping campaign/pass cannot multiply points.
            comps['playable_completeness'] = min(weights['playable_completeness'], max(known_levels, default=0))
            if len([v for v in known_levels if v >= policy['completeness']['smaller']]) >= 2:
                comps['playable_completeness'] = min(weights['playable_completeness'],
                    max(comps['playable_completeness'], policy['completeness']['substantial']))
            ev = novelty.get(next(iter(anchor_ids))) or {}
            complete = (extra.get('comprehensive_offer_evidence') or {}).get(key) or {}
            required = ids(complete.get('required_playable_appids'))
            if (complete.get('source') and required and required <= unowned
                    and required <= {d['appid'] for d in dlcs if d['kind'] in {'substantial','smaller'}}
                    and complete.get('all_playable_expansions_verified') is True):
                comps['playable_completeness'] = weights['playable_completeness']
            if (ownership_complete and ev.get('verified') is True and ev.get('source')
                    and ev.get('account_binding') == ownership.get('account_binding') and number(ev.get('fraction'))):
                comps['library_novelty'] = weights['library_novelty'] * max(0,min(1,ev['fraction']))
            else:
                reasons.append('novelty_unknown')
            # Savings vs independently desired, non-overlapping exact singleton
            # acquisition routes; unknown DLC/extras never priced at full MSRP.
            desired = {next(iter(ids(c['base_appids']))) for c in anchors}
            desired |= {d['appid'] for d in dlcs if d['kind'] in {'substantial','smaller','minor_requested'}}
            prices = []
            for aid in desired:
                m = content.get(aid) or {}
                if m.get('valuation_status') == 'verified_single_app_purchase_route' and number(m.get('current_standalone_kzt')) and m['current_standalone_kzt'] > 0:
                    prices.append(m['current_standalone_kzt'])
                else:
                    break
            if desired and len(prices) == len(desired):
                comparable = sum(prices)
                comps['comparable_savings'] = weights['comparable_savings'] * max(0,min(1,(comparable-offer['final_kzt'])/comparable/policy['comparison']['savings_full_points_fraction']))
            else:
                reasons.append('comparable_savings_unknown')
        fit = anchor.get('fit') if anchor else None
        budget = budget_reason(offer, fit, 'unverified' if history_bound_applied else hist, rub, mailing)
        blocked = (('already_owned_package' if package_owned else None)
                   or budget or ('identity_conflict' if offer.get('identity_conflict') else None)
                   or ('already_owned' if not unowned and member_ids and offer.get('contents_complete') else None)
                   or ('must_purchase_together_owned_member' if offer.get('pricing_mode') == 'must_purchase_together' and member_ids & owned else None))
        stage = anchor.get('ranking_stage_rank') if anchor else min(
            [c.get('ranking_stage_rank', 99) for aid in unowned for c in membership.get(aid, [])] or [99])
        score = sum(comps.values()) if anchor else None
        local = sum(comps[k] for k in ('anchor','additional_games','playable_completeness','price')) if anchor else None
        inventory = [{'appid':aid,'title':(content.get(aid) or {}).get('title'),
                      'app_type':(content.get(aid) or {}).get('app_type') or 'unknown',
                      'parent_appid':(content.get(aid) or {}).get('parent_appid'),
                      'ownership':'owned' if aid in offer_owned else 'unowned' if ownership_complete else 'unknown',
                      'accepted_personal_score':accepted[aid]['personal_score'] if aid in accepted else None}
                     for aid in sorted(member_ids,key=int)]
        scores.append({'offer_id': key, 'title': offer.get('title'), 'price_kzt': offer['final_kzt'],
                       'price_rub': round(rub,2), 'anchor_family_id': anchor['id'] if anchor else None,
                       'stage_rank': stage, 'score': round(score, 4) if score is not None else None,
                       'local_score': round(local,4) if local is not None else None,
                       'components': {k:round(v,4) for k,v in comps.items()},
                       'content_inventory': inventory,
                       'owned_appids': sorted(offer_owned, key=int),
                       'new_or_ownership_unknown_appids': sorted(unowned,key=int),
                       'unknown_fit_game_appids': unknown_games, 'dlc': dlcs, 'history_quality':hist,
                       'rarity': rare, 'observed_sale_recurrence':observed_sales, 'archive_observed_history':archive_summary, 'history_bound_applied':history_bound_applied, 'uncertainty': sorted(set(reasons)), 'blocked':blocked,
                       'entitlements_complete': offer.get('contents_complete') is True})
    return scores


def replay(old_items, store, fixed, metadata, history, extra, as_of, rate, policy, mailing):
    if policy.get('activation_enabled') is not False or sum(policy['weights'].values()) != 100:
        raise ValueError('shadow policy must remain inactive and sum to 100')
    if not number(rate) or rate <= 0:
        raise ValueError('missing bound KZT/RUB rate')
    source = store.get('discovery_source_updated_at_utc')
    if not source or fixed.get('source_mailing_updated_at_utc') != source or metadata.get('source_updated_at_utc') != source:
        raise ValueError('commercial source mismatch')
    offers, content, aliases, rejected = build_offers(store,fixed,metadata,extra,as_of)
    scores = score_offers(old_items,offers,content,aliases,extra,history,as_of,rate,policy,mailing)
    eligible = [r for r in scores if r['score'] is not None and not r['blocked']]
    eligible.sort(key=lambda r: (r['stage_rank'],-r['score'],r['offer_id']))
    by_family = {}
    for r in eligible:
        by_family.setdefault(r['anchor_family_id'], []).append(r)
    # One physical offer appears once. Compare every route first; retain close
    # alternatives explicitly, do not claim a precise winner when evidence gaps.
    # Compare routes for one anchor using only mutually supported dimensions.
    # Do not let an unverified bundle history defeat (or inherit) an App record.
    for rows in by_family.values():
        missing = {x for r in rows for x in r['uncertainty']}
        comparison_keys = ['anchor','additional_games','playable_completeness','price']
        for component, flag in [('history_position','history_position_unknown'),('rarity','recurrence_unknown'),
                                ('library_novelty','novelty_unknown'),('comparable_savings','comparable_savings_unknown')]:
            if flag not in missing:
                comparison_keys.append(component)
        for r in rows:
            r['route_comparison_score'] = round(sum(r['components'][k] for k in comparison_keys),4)
        rows.sort(key=lambda r:(-r['route_comparison_score'],r['price_kzt'],r['offer_id']))
        # An exact cheaper superset of the same acquisition is preferable even
        # if unassessed added content has zero points. No unsafe dynamic route.
        first = rows[0]
        if first['entitlements_complete']:
            base_members = ids(first['new_or_ownership_unknown_appids'])
            dominant = [r for r in rows[1:] if r['entitlements_complete']
                        and r['price_kzt'] <= first['price_kzt']
                        and base_members < ids(r['new_or_ownership_unknown_appids'])
                        and 'bundle_account_eligibility_unknown' not in r['uncertainty']]
            if dominant:
                preferred = min(dominant,key=lambda r:(-r['route_comparison_score'],r['price_kzt'],r['offer_id']))
                rows.remove(preferred)
                rows.insert(0,preferred)
    winners = [rows[0] for rows in by_family.values()]
    winners.sort(key=lambda r: (r['stage_rank'],-r['score'],r['offer_id']))
    for i,r in enumerate(winners,1):
        r['new_rank'] = i
        r['close_alternative_ids'] = [x['offer_id'] for x in by_family[r['anchor_family_id']][1:]
            if abs(r['route_comparison_score']-x['route_comparison_score']) <= policy['comparison']['near_score_delta']
            or set(r['uncertainty']) != set(x['uncertainty'])]
        r['close_global_offer_ids'] = [x['offer_id'] for x in winners if x is not r
            and x['stage_rank']==r['stage_rank'] and abs(r['score']-x['score']) <= policy['comparison']['near_score_delta']]
    old = {r['id']: {'rank':r.get('priority_rank'), 'score':r.get('total_score'),
                     'title':r.get('title')} for r in old_items}
    # All old family rows kept in comparison incl unresolved and excluded; no
    # claim that unscored rows can safely be removed from active publication.
    comparisons = [{'family_id':k,'old':v,'new_offer':by_family[k][0]['offer_id'] if k in by_family else None,
                    'new_rank':by_family[k][0].get('new_rank') if k in by_family else None,
                    'new_score':by_family[k][0]['score'] if k in by_family else None}
                   for k,v in old.items()]
    return {'schema_version':1,'mode':'inactive_shadow_only','as_of':as_of.isoformat(),
            'source_mailing_updated_at_utc':source,'old_full_scope_count':len(old_items),
            'old_top100': [r['id'] for r in old_items[:100]],
            'unresolved_or_unmatched_old_families':[k for k in old if k not in by_family],
            'new_conditional_top100':[r['offer_id'] for r in winners[:100]],
            'comparison':comparisons,'offers':scores,'aliases':aliases,'rejected':rejected,
            'counts':{'offers':len(scores),'scored':sum(r['score'] is not None for r in scores),
              'eligible_conditional':len(eligible),'winners':len(winners),
              'exact_content':sum(r['entitlements_complete'] for r in scores),
              'rarity_known':sum(r['rarity'] is not None for r in scores),
              'observed_sale_recurrence_available':sum(r.get('observed_sale_recurrence') is not None for r in scores),
              'archived_price_observations_available':sum(r.get('archive_observed_history') is not None for r in scores),
              'history_downgraded_by_exact_observation':sum(r.get('history_bound_applied') is True for r in scores),
              'dynamic':sum(r['offer_id'].startswith('Bundle_') for r in scores),
              'blocked':sum(bool(r['blocked']) for r in scores),
              'unknown_ownership':sum('ownership_incomplete' in r['uncertainty'] for r in scores)},
            'activation_ready':False,
            'limitations':['unknown ownership/recurrence/contents are not verified; conditional ranking only',
                           'unresolved/negative semantic evidence is not fabricated; all rows retained in comparison',
                           'no published payload changed; full activation requires director acceptance']}

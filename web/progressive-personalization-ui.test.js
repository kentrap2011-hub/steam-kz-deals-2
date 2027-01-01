const assert=require('assert');
const fs=require('fs');
const ui=require('./progressive-personalization-ui.js');
const {withV3Fixture,readVerifiedDec15Fixture}=require('./purchase-v3-test-fixture.cjs');

const deep60={id:'deep60',title:'Deep 60',analysis_state:'analyzed_fit',analysis_tier:1,ranking_stage:'deep_fit',ranking_stage_rank:1,total_score:60,priority_rank:1,sale_expiry_urgency_rank:2};
const deep70={...deep60,id:'deep70',title:'Deep 70',total_score:70,priority_rank:1};
const fast99={id:'fast99',title:'Fast 99',analysis_state:'analyzed_fit',analysis_tier:1,ranking_stage:'fast_fit',ranking_stage_rank:2,total_score:99,priority_rank:2,sale_expiry_urgency_rank:0};
const fast80={...fast99,id:'fast80',title:'Fast 80',total_score:80,priority_rank:3,sale_expiry_urgency_rank:2};
const error={id:'error',title:'Error',analysis_state:'analysis_incomplete',analysis_tier:2,ranking_stage:'analysis_incomplete',ranking_stage_rank:3,deterministic_purchase_score:40,priority_rank:4,sale_expiry_urgency_rank:0};
const untouched={id:'untouched',title:'Untouched',analysis_state:'not_analyzed',analysis_tier:3,ranking_stage:'not_analyzed',ranking_stage_rank:4,deterministic_purchase_score:40,priority_rank:5,sale_expiry_urgency_rank:0};

assert.deepStrictEqual(ui.sortItems([fast99,deep60],false).map(x=>x.id),['deep60','fast99']);
assert.deepStrictEqual(ui.sortItems([fast99,deep60],true).map(x=>x.id),['deep60','fast99']);
assert.deepStrictEqual(ui.sortItems([deep60,deep70],false).map(x=>x.id),['deep70','deep60']);
assert.deepStrictEqual(ui.sortItems([fast80,fast99],false).map(x=>x.id),['fast99','fast80']);
assert.deepStrictEqual(ui.sortItems([untouched,error,fast99,deep60],false).map(x=>x.id),['deep60','fast99','error','untouched']);

// Known passed sale ends are a local visibility gate, independent of semantic stage/state.
const expiryNow=Date.parse('2026-09-29T07:00:00+00:00');
const expiryPast='2026-09-28T17:00:00+00:00';
const expiryExact='2026-09-29T07:00:00+00:00';
const expiryFuture='2026-09-30T07:00:00+00:00';
const expiredDeep={...deep60,id:'expired-deep',sale_end_utc:expiryPast};
const expiredFast={...fast99,id:'expired-fast',sale_end_utc:expiryPast};
const expiredUnresolved={...error,id:'expired-unresolved',sale_end_utc:expiryPast};
const expiredManual={...untouched,id:'expired-manual',sale_end_utc:expiryPast,manual_end_at:123};
for(const game of [expiredDeep,expiredFast,expiredUnresolved,expiredManual]){
  assert.strictEqual(ui.hasKnownExpiredSale(game,expiryNow),true,`${game.id} must be hidden after its known sale end`);
}
assert.strictEqual(ui.hasKnownExpiredSale({...deep60,sale_end_utc:expiryExact},expiryNow),true,'sale end exactly now must be hidden');
assert.strictEqual(ui.hasKnownExpiredSale({...deep60,sale_end_utc:expiryFuture},expiryNow),false,'future sale remains visible');
assert.strictEqual(ui.hasKnownExpiredSale({...deep60,sale_end_utc:null},expiryNow),false,'unknown sale end remains visible');
assert.strictEqual(ui.hasKnownExpiredSale({...deep60,sale_end_utc:'not-a-date'},expiryNow),false,'malformed sale end follows unknown-date semantics');
assert.strictEqual(ui.hasKnownExpiredSale({...deep60},expiryNow),false,'missing sale end remains visible');

const titanfall={...deep60,id:'1237970',title:'Titanfall® 2',sale_end_utc:'2026-09-28T17:00:00+00:00'};
assert.strictEqual(ui.filterActiveSaleItems([titanfall],expiryNow).length,0,'pinned Titanfall sale must not remain in active feed after expiry');

const preservedSemantic={...deep60,id:'preserved',sale_end_utc:expiryFuture,deep_stage_state:'completed',deep_stage_outcome:'fit',dossier_stage_state:'accepted',fast_stage_state:'completed',fast_stage_outcome:'fit'};
const preservedBefore=JSON.parse(JSON.stringify(preservedSemantic));
const visibleAfterFilter=ui.filterActiveSaleItems([
  expiredDeep,expiredFast,expiredUnresolved,expiredManual,
  {...deep60,id:'future',sale_end_utc:expiryFuture},
  {...deep60,id:'unknown',sale_end_utc:null},
  {...deep60,id:'malformed',sale_end_utc:'bad-date'},
  preservedSemantic,
],expiryNow);
assert.deepStrictEqual(visibleAfterFilter.map(x=>x.id),['future','unknown','malformed','preserved']);
assert.strictEqual(visibleAfterFilter[visibleAfterFilter.length-1],preservedSemantic,'visibility filter must preserve semantic object/result identity');
assert.deepStrictEqual(preservedSemantic,preservedBefore,'visibility filter must not mutate Taste/Fast/Deep/Dossier fields');

const laterSale={...titanfall,sale_end_utc:expiryFuture};
assert.strictEqual(ui.filterActiveSaleItems([laterSale],expiryNow).length,1,'fresh later sale with new future end becomes visible normally');

const currentExpired={...deep60,id:'current-expired',sale_end_utc:expiryPast,sale_expiry_urgency_rank:0};
const nextVisible={...deep60,id:'next-visible',sale_end_utc:expiryFuture,sale_expiry_urgency_rank:2};
const laterVisible={...fast99,id:'later-visible',sale_end_utc:null,sale_expiry_urgency_rank:2};
const visibleQueue=ui.filterActiveSaleItems([currentExpired,nextVisible,laterVisible],expiryNow);
assert.deepStrictEqual(visibleQueue.map(x=>x.id),['next-visible','later-visible']);
assert.strictEqual(visibleQueue.length,2,'visible feed count must exclude expired cards');
assert.strictEqual(ui.cursorForVisibleIds(['current-expired','next-visible','later-visible'],0,visibleQueue.map(x=>x.id)),0,'expired current card must advance to the next visible card');
assert.strictEqual(`${ui.cursorForVisibleIds(['current-expired','next-visible','later-visible'],0,visibleQueue.map(x=>x.id))+1} из ${visibleQueue.length}`,'1 из 2','position text inputs must use the filtered visible set');
assert.deepStrictEqual(ui.sortItems(ui.filterActiveSaleItems([currentExpired,nextVisible],expiryNow),true).map(x=>x.id),['next-visible'],'urgency mode must not resurrect an expired card');

// Urgency may reorder only inside the same producer-owned ranking stage.
const deepUrgentLow={...deep60,id:'deep-urgent-low',title:'Deep urgent low',total_score:40,priority_rank:2,sale_expiry_urgency_rank:0};
const deepLaterHigh={...deep60,id:'deep-later-high',title:'Deep later high',total_score:90,priority_rank:1,sale_expiry_urgency_rank:2};
assert.deepStrictEqual(ui.sortItems([deepUrgentLow,deepLaterHigh],false).map(x=>x.id),['deep-later-high','deep-urgent-low']);
assert.deepStrictEqual(ui.sortItems([deepUrgentLow,deepLaterHigh],true).map(x=>x.id),['deep-urgent-low','deep-later-high']);
assert.deepStrictEqual(ui.sortItems([fast99,deepLaterHigh],true).map(x=>x.id),['deep-later-high','fast99']);

const e1={...error,id:'e1',title:'E1',deterministic_purchase_score:10,priority_rank:5,sale_expiry_urgency_rank:0};
const e2={...error,id:'e2',title:'E2',deterministic_purchase_score:40,priority_rank:4,sale_expiry_urgency_rank:2};
assert.deepStrictEqual(ui.sortItems([e1,e2],false).map(x=>x.id),['e2','e1']);
assert.deepStrictEqual(ui.sortItems([e1,e2],true).map(x=>x.id),['e1','e2']);

// Stage indicators consume only the explicit producer-owned stage fields.
const stages=ui.stageIndicators({
  fast_stage_state:'completed',fast_stage_outcome:'fit',
  dossier_stage_state:'accepted',
  deep_stage_state:'completed',deep_stage_outcome:'fit',deep_recovery_state:'none',
});
assert.deepStrictEqual(stages.map(x=>x.key),['fast','dossier','deep']);
assert.deepStrictEqual(stages.map(x=>x.symbol),['⚡','▤','◆']);
assert.deepStrictEqual(stages.map(x=>x.lit),[true,true,true]);
assert.strictEqual(stages.length,3);
assert(stages[0].title.includes('Быстрый разбор'));
assert(stages[1].title.includes('Подготовка досье'));
assert(stages[2].title.includes('Глубокий разбор'));

// Lit means exact completed-stage truth only. Pending/incomplete/error/recovery/unknown stay dim.
const fastCases=[
  [{fast_stage_state:'completed',fast_stage_outcome:'fit'},true],
  [{fast_stage_state:'completed',fast_stage_outcome:'not_fit'},true],
  [{fast_stage_state:'completed',fast_stage_outcome:null},false],
  [{fast_stage_state:'incomplete',fast_stage_outcome:null},false],
  [{fast_stage_state:'error',fast_stage_outcome:null},false],
  [{fast_stage_state:'not_started',fast_stage_outcome:null},false],
  [{fast_stage_state:'unknown',fast_stage_outcome:null},false],
];
for(const [game,expected] of fastCases)assert.strictEqual(ui.stageIndicators(game)[0].lit,expected);

const dossierCases=[
  [{dossier_stage_state:'accepted'},true],
  [{dossier_stage_state:'failed_or_recovery'},false],
  [{dossier_stage_state:'not_ready'},false],
  [{dossier_stage_state:'unknown'},false],
];
for(const [game,expected] of dossierCases)assert.strictEqual(ui.stageIndicators(game)[1].lit,expected);

const deepCases=[
  [{deep_stage_state:'completed',deep_stage_outcome:'fit',deep_recovery_state:'none'},true],
  [{deep_stage_state:'completed',deep_stage_outcome:'not_fit',deep_recovery_state:'none'},true],
  [{deep_stage_state:'completed',deep_stage_outcome:null,deep_recovery_state:'none'},false],
  [{deep_stage_state:'waiting_for_dossier',deep_stage_outcome:null,deep_recovery_state:'none'},false],
  [{deep_stage_state:'eligible_or_pending',deep_stage_outcome:null,deep_recovery_state:'none'},false],
  [{deep_stage_state:'incomplete_or_recovery',deep_stage_outcome:null,deep_recovery_state:'recovery_owned'},false],
  [{deep_stage_state:'incomplete_or_recovery',deep_stage_outcome:null,deep_recovery_state:'recovery_eligible'},false],
  [{deep_stage_state:'incomplete_or_recovery',deep_stage_outcome:null,deep_recovery_state:'recovery_pending'},false],
  [{deep_stage_state:'not_started',deep_stage_outcome:null,deep_recovery_state:'none'},false],
  [{deep_stage_state:'unknown',deep_stage_outcome:null,deep_recovery_state:'none'},false],
];
for(const [game,expected] of deepCases)assert.strictEqual(ui.stageIndicators(game)[2].lit,expected);

const recovery=ui.stageIndicators({
  fast_stage_state:'incomplete',fast_stage_outcome:null,
  dossier_stage_state:'failed_or_recovery',
  deep_stage_state:'incomplete_or_recovery',deep_stage_outcome:null,deep_recovery_state:'recovery_pending',
});
assert.deepStrictEqual(recovery.map(x=>x.lit),[false,false,false]);
assert(recovery[2].title.includes('восстановление ожидает выполнения'));

// Generic analysis state must never be used as a fallback for stage truth.
const noStageFallback=ui.stageIndicators({analysis_state:'analyzed_fit',analysis_resolution_pass:'pass2'});
assert.deepStrictEqual(noStageFallback.map(x=>x.lit),[false,false,false]);
assert.deepStrictEqual(noStageFallback.map(x=>x.tone),['unknown','unknown','unknown']);

// Statistics keep Fast, Dossier and Deep on their own canonical scopes.
const stageTimes={
  fast:'2026-09-27T11:03:00+00:00',
  dossier:'2026-09-27T10:05:00+00:00',
  deep:'2026-09-27T12:04:00+00:00',
  translationSuccess:'2026-09-29T07:20:00+00:00',
  translationAttempt:'2026-09-29T08:15:00+00:00',
};
const stats=ui.statisticsSections({
  fast_last_write_at_utc:stageTimes.fast,
  dossier_last_write_at_utc:stageTimes.dossier,
  deep_last_write_at_utc:stageTimes.deep,
  fast_total_current_scope:511,fast_attempted_count:86,fast_completed_fit_count:10,fast_completed_not_fit_count:4,
  fast_incomplete_count:68,fast_error_count:4,fast_skipped_due_to_authoritative_deep_count:7,fast_remaining_count:418,
  dossier_total_current_scope:187,dossier_accepted_count:12,dossier_pending_count:170,dossier_failed_or_recovery_count:5,
  dossier_normal_first_pass_complete:false,dossier_all_accepted_or_recovered_complete:false,
  deep_total_current_coverage_target:499,deep_first_pass_attempted_count:2,deep_authoritative_completed_count:1,
  deep_completed_fit_count:1,deep_completed_not_fit_count:0,deep_incomplete_or_recovery_count:1,
  deep_waiting_for_dossier_count:470,deep_ready_or_pending_count:27,deep_normal_first_pass_remaining_count:497,
  deep_remaining_until_all_authoritative_count:498,deep_normal_first_pass_complete:false,deep_all_current_authoritative_complete:false,
  untranslated_game_count:71,
  translation_diagnostic_count:4,
  last_successful_translation_at_utc:stageTimes.translationSuccess,
  last_translation_attempt_at_utc:stageTimes.translationAttempt,
  site_quarantine_pending_count:3,
  site_quarantine_category_counts:{card_explanation:2,description:1},
  site_status_generated_at_utc:'2026-10-07T10:45:00+00:00',
});
assert.deepStrictEqual(stats.map(x=>x.key),['fast','dossier','deep','translation','publication']);
assert.deepStrictEqual(stats.map(x=>x.lastWriteAtUtc),[
  stageTimes.fast,stageTimes.dossier,stageTimes.deep,null,'2026-10-07T10:45:00+00:00'
]);
const offerSections=ui.statisticsSections({
  visible_paid_offer_count:100,
  ranked_internal_paid_offer_count:163,
  hidden_below_visible_line_count:63,
  paid_source_rows_seen:3000,
  paid_source_removed_discount_below_50:1200,
  paid_source_unique_eligible_after_partition_dedupe:174,
});
const offers=offerSections.find(section=>section.key==='offers');
assert(offers);
assert.strictEqual(offers.denominator,100);
assert.deepStrictEqual(offers.rows.map(row=>row.value),[163,63,3000,1200,174]);
assert(offers.note.includes('глубокого разбора'));
assert(!ui.statisticsSections({}).some(section=>section.key==='offers'),
  'older payload without current offer counters must not show invented numbers');
const noWriteStats=ui.statisticsSections({});
assert.deepStrictEqual(noWriteStats.map(x=>x.lastWriteAtUtc),[null,null,null,null,null]);
assert.strictEqual(ui.formatLastWriteAt(null),'ещё не было записей');
assert.strictEqual(ui.formatLastWriteAt(''),'ещё не было записей');
assert.strictEqual(ui.formatLastWriteAt('not-a-date'),'ещё не было записей');
assert.notStrictEqual(ui.formatLastWriteAt(stageTimes.fast),'ещё не было записей');
assert(!ui.formatLastWriteAt.toString().includes('Date.now'),'timestamp formatter must not infer a heartbeat');
assert.deepStrictEqual(stats.map(x=>x.denominator),[511,187,499,71,3]);
assert.deepStrictEqual(stats.map(x=>x.scopeLabel),[
  'Всего игр для быстрого разбора','Всего игр для подготовки досье','Всего игр для глубокого разбора','Игр без перевода:','Ожидает исправления или диагностики'
]);
assert.deepStrictEqual(stats.map(x=>x.denominatorKey),[
  'fast_total_current_scope','dossier_total_current_scope','deep_total_current_coverage_target','untranslated_game_count','site_quarantine_pending_count'
]);

const fastRows=Object.fromEntries(stats[0].rows.map(row=>[row.key,row.label]));
assert.strictEqual(fastRows.fast_attempted_count,'Обработано');
assert.strictEqual(fastRows.fast_incomplete_count,'Не удалось сделать вывод');
assert.strictEqual(fastRows.fast_error_count,'Ошибки');
assert.strictEqual(fastRows.fast_skipped_due_to_authoritative_deep_count,'Не требовался: есть готовый глубокий разбор');
assert(stats[0].note.includes('Это сумма'));
assert(stats[0].note.includes('надёжных данных'));
assert(stats[0].note.includes('технический'));

assert.deepStrictEqual(stats[1].rows.map(row=>row.key),[
  'dossier_accepted_count','dossier_pending_count','dossier_failed_or_recovery_count'
]);
assert.deepStrictEqual(stats[1].rows.map(row=>row.label),['Готово','Ожидает','Требует восстановления']);
assert(!stats[1].rows.some(row=>/подходит/i.test(row.label)),'Dossier must remain neutral, not fit/not-fit');

assert.deepStrictEqual(stats[2].rows.map(row=>row.key),[
  'deep_authoritative_completed_count','deep_completed_fit_count','deep_completed_not_fit_count',
  'deep_incomplete_or_recovery_count','deep_waiting_for_dossier_count','deep_ready_or_pending_count',
  'deep_remaining_until_all_authoritative_count'
]);
assert.strictEqual(stats[2].rows[0].label,'Окончательно разобрано');
assert.strictEqual(stats[2].rows[stats[2].rows.length-1].label,'Осталось до окончательного разбора');
assert(stats[2].note.includes('глубокий разбор завершён'));

const translationSection=stats[3];
assert.strictEqual(translationSection.title,'Переводы описаний');
assert.strictEqual(translationSection.showLastWrite,false);
assert.deepStrictEqual(translationSection.rows.map(row=>row.key),[
  'translation_diagnostic_count','last_successful_translation_at_utc','last_translation_attempt_at_utc'
]);
assert.deepStrictEqual(translationSection.rows.map(row=>row.label),[
  'На диагностике перевода','Последний успешный перевод','Последняя попытка перевода'
]);
assert.strictEqual(translationSection.rows[0].value,4);
assert.strictEqual(translationSection.rows[1].value,ui.formatLastWriteAt(stageTimes.translationSuccess));
assert.strictEqual(translationSection.rows[2].value,ui.formatLastWriteAt(stageTimes.translationAttempt));
assert(translationSection.note.includes('не возвращаются автоматически'));
assert(translationSection.note.includes('не останавливает публикацию'));
const noTranslationHistory=ui.statisticsSections({untranslated_game_count:5,translation_diagnostic_count:0})[3];
assert.strictEqual(noTranslationHistory.rows[0].value,0);
assert.strictEqual(noTranslationHistory.rows[1].value,'ещё не было записей');
assert.strictEqual(noTranslationHistory.rows[2].value,'ещё не было записей');
assert(!ui.statisticsSections.toString().includes('Date.now'),'Statistics must not invent translation timestamps');

const publicationSection=stats[4];
assert.strictEqual(publicationSection.title,'Диагностика публикации');
assert.strictEqual(publicationSection.denominator,3);
assert.deepStrictEqual(publicationSection.rows.map(row=>row.label),[
  'Текст персонального объяснения','Описание игры'
]);
assert.deepStrictEqual(publicationSection.rows.map(row=>row.value),[2,1]);
assert(publicationSection.note.includes('не должна останавливать'));

const userFacingStats=stats.flatMap(section=>[section.scopeLabel,section.note||'',...section.rows.map(row=>row.label)]).join(' ');
for(const jargon of ['authoritative','Fast-scope','Dossier-scope','Deep-покрытие']){
  assert(!userFacingStats.includes(jargon),`user-facing statistics jargon remains: ${jargon}`);
}
for(const removedKey of [
  'dossier_normal_first_pass_complete','dossier_all_accepted_or_recovered_complete',
  'deep_first_pass_attempted_count','deep_normal_first_pass_remaining_count',
  'deep_normal_first_pass_complete','deep_all_current_authoritative_complete'
]){
  assert(!stats.flatMap(section=>section.rows).some(row=>row.key===removedKey),`technical statistics row remains: ${removedKey}`);
}


// A top-100 visual is not the GitHub-owned 708-game work scope.
const oldVisualStats={
  deep_completed_history_contract:'PROGRESSIVE-DEEP-COMPLETED-HISTORY-V1',
  deep_total_current_coverage_target:120,
  deep_current_version_target:120,
  deep_current_version_completed_count:45,
};
const liveStats={
  deep_completed_history_contract:'PROGRESSIVE-DEEP-COMPLETED-HISTORY-V1',
  deep_total_current_coverage_target:708,
  deep_current_version_target:708,
  deep_current_version_completed_count:46,
  deep_profile_version_unique_game_counts:{},
  dossier_v3_observability:'available',
  dossier_v3_current_total:685,
  dossier_v3_queue_progress:{state:'available',total:641,today:12,fresh:260,refresh:155,missing:214,unconfirmed:0,ready:272,remaining:369},
  dossier_v3_current_accepted_count:13,
  dossier_v3_current_pending_count:672,
  dossier_v3_other_snapshots_accepted_count:100,
  dossier_v3_all_snapshots_accepted_count:113,
  dossier_v3_last_current_accept_at_utc:'2026-12-01T12:50:00+00:00',
  dossier_accepted_count:0,
  dossier_total_current_scope:685,
};
assert.strictEqual(ui.selectStatisticsStatus(oldVisualStats,{processing_status:liveStats},null),liveStats,
  'a validated full-scope status must outrank a stale top-100 visual');
const currentStats=ui.statisticsSections(
  ui.selectStatisticsStatus(oldVisualStats,{processing_status:liveStats},null)
);
const currentDossier=currentStats.find(section=>section.key==='dossier');
assert.strictEqual(currentDossier.title,'Подготовка досье V3');
assert.strictEqual(currentDossier.denominator,641);
assert.deepStrictEqual(currentDossier.rows.map(row=>row.value),[12,260,155,214]);
assert.deepStrictEqual(currentDossier.totals.map(t=>t.value),[272,369]);
assert.deepStrictEqual(currentDossier.totals.map(t=>t.percent.toFixed(1)),['42.4','57.6']);
assert(Math.abs(currentDossier.rows.reduce((sum,row)=>sum+row.percent,0)-100)<1e-8);
const dossierFor=p=>ui.statisticsSections({...liveStats,dossier_v3_queue_progress:p}).find(s=>s.key==='dossier');
const partial=dossierFor({state:'partial',total:10,today:1,fresh:2,refresh:3,missing:1,unconfirmed:3,ready:3,remaining:7});
assert.deepStrictEqual(partial.totals.map(t=>t.value),[3,7]);
assert.strictEqual(partial.rows.reduce((sum,row)=>sum+row.percent,0),70);
assert(partial.note.includes('3'));
const categoryPending=dossierFor({state:'available',total:100,today:10,fresh:20,
  historical_bundle_reuse:5,historical_ordinary_reuse:5,refresh:20,missing:40,unconfirmed:0,
  ready:40,remaining:60,review_category_pending:12,usable_dossier_count:52});
assert.deepStrictEqual(categoryPending.totals.map(t=>t.value),[40,60,52]);
assert.deepStrictEqual(categoryPending.rows.map(r=>r.value),[10,20,5,5,20,40]);
assert(Math.abs(categoryPending.rows.reduce((sum,row)=>sum+row.percent,0)-100)<1e-8);
const empty=dossierFor({state:'available',total:0,today:0,fresh:0,refresh:0,missing:0,unconfirmed:0,ready:0,remaining:0});
assert.strictEqual(empty.denominator,0);
assert.deepStrictEqual(empty.totals.map(t=>t.percent),[0,0]);
for(const invalid of [undefined,{state:'available',total:10,today:1},{...liveStats.dossier_v3_queue_progress,ready:999}]){
  const section=dossierFor(invalid);
  assert.strictEqual(section.denominator,null);
  assert(section.rows.every(row=>row.value===null));
  assert.deepStrictEqual(section.totals,[]);
}
// The Jan 1 rollover reclassifies forty same-day prior-snapshot results
// from fresh_v3 to today. The existing chart still partitions only its scope.
const rolledDossier=ui.statisticsSections({...liveStats,
  dossier_v3_today_accepted_count:40,
  dossier_v3_current_snapshot_today_accepted_count:0,
  dossier_v3_queue_progress:{state:'available',total:3233,today:40,same_day_reuse:40,
    fresh:659,historical_bundle_reuse:72,historical_ordinary_reuse:1213,
    refresh:12,missing:1237,unconfirmed:0,ready:1984,remaining:1249,
    review_category_pending:2,usable_dossier_count:1986}
}).find(s=>s.key==='dossier');
assert.deepStrictEqual(rolledDossier.rows.map(r=>r.value),[40,659,72,1213,12,1237]);
assert.deepStrictEqual(rolledDossier.totals.map(t=>t.value),[1984,1249,1986]);
assert(Math.abs(rolledDossier.rows.reduce((sum,row)=>sum+row.percent,0)-100)<1e-8);
assert.strictEqual(currentDossier.lastWriteAtUtc,'2026-12-01T12:50:00+00:00');
assert.strictEqual(currentStats.find(section=>section.key==='deep').denominator,708);
assert.strictEqual(currentStats.find(section=>section.key==='deep_history').denominator,708);
assert.strictEqual(ui.selectStatisticsStatus(oldVisualStats,{},null),oldVisualStats,
  'missing site status falls back to the visual without inventing freshness');
assert.strictEqual(ui.selectStatisticsStatus(oldVisualStats,{processing_status:liveStats},
  'DEEP-TWO-STAGE-SITE-PROJECTION-V1'),oldVisualStats,
  'two-stage card projection must keep its own authority');
assert.strictEqual(ui.selectStatisticsStatus(oldVisualStats,
  {processing_status:{...liveStats,deep_current_version_target:120}},null),oldVisualStats,
  'mismatched full-scope and history denominators cannot be merged');

const app=fs.readFileSync('web/app.js','utf8');
assert(app.includes("if(r.manual_end_at)manual.push(g.id);else normal.push(g.id);"));
assert(app.includes("return [...normal,...manual];"));
assert(app.includes("r.manual_end_at=Date.now();"));
assert(app.includes("progressiveUi().sortItems(items,urgencyFirstEnabled())"));
assert(app.includes("items=progressiveUi().filterActiveSaleItems(payloadItems(nowMs),nowMs);"));
assert(app.includes("progressiveUi().selectCatalogItems(data,nowMs)"));
assert(app.includes("function render(){buildQueue();"));
assert(app.includes("function searchRender(){\n  buildQueue();"));
assert(app.includes("progressiveUi().cursorForVisibleIds(oldIds,oldCursor,ids)"));
assert(app.includes("if(Number.isNaN(d.getTime()))return 'Срок скидки неизвестен';"));
assert(app.indexOf("items=progressiveUi().filterActiveSaleItems(payloadItems(nowMs),nowMs);")<app.indexOf("const activeIds=new Set(items.map(x=>x.id));"),'expiry filtering must happen before queue/manual-end reconciliation');
assert(app.includes("const STATUS_URL='data/status.json';"));
assert(app.includes('progressiveUi().selectStatisticsStatus('));
assert(!app.includes("(siteStatus&&siteStatus.processing_status)||visualStatus"),
  'site stats cannot merge fallback figures from a stale visual');



assert(!app.includes('deepHistoryDetail')&&!app.includes('DeepHistoryUI'), 'history is not rendered in game cards');
assert(app.includes("$('deepTwoStageDetail').innerHTML=twoStage?window.DeepTwoStageUI.detailHtml(g):''"));
assert(app.includes("fetch(STATUS_URL,{cache:'no-store'})"));
assert(app.includes("progressiveUi().statisticsSections"));
assert(app.includes("progressiveUi().formatLastWriteAt(section.lastWriteAtUtc)"));
assert(app.includes("section.showLastWrite===false"));
assert(app.includes('Последняя запись:'));
assert(app.includes("progressiveUi().stageIndicators"));
assert(app.includes("ind.lit===true"));
assert(app.includes("'unlit'"));
assert(app.includes('statistics-note'));
assert(app.includes("$('decision').classList.toggle('hidden',!!g.purchase_v3||(!personalized&&!twoStage))"));
for(const stale of ['analysisBadge','processingStats','processingUpdated','progressiveUi().labelFor','progressiveUi().processingLines']){
  assert(!app.includes(stale),`stale large-status hook remains: ${stale}`);
}

const html=fs.readFileSync('web/index.html','utf8');
assert(html.includes('Быстрый разбор, подготовка досье и глубокий разбор считаются отдельно — у каждого свой объём работы.'));
for(const id of ['statisticsBtn','statisticsView','stageStatistics','stageIndicators','personalizationSection']){
  assert(html.includes(`id="${id}"`));
}
for(const removed of ['id="stats"','id="processingStats"','id="processingUpdated"','id="analysisBadge"']){
  assert(!html.includes(removed),`old always-visible status UI remains: ${removed}`);
}
for(const label of ['Подходит вам','Не подходит','Нужен дополнительный разбор','Ещё не проверена']){
  assert(!html.includes(label));
  assert(!app.includes(label));
}

const css=fs.readFileSync('web/styles.css','utf8');
assert(css.includes('.stage-indicators{'));
assert(css.includes('.statistics-stage-list{'));
assert(css.includes('@media(max-width:430px)'));
assert(css.includes('.statistics-metrics{display:grid;grid-template-columns:repeat(2,minmax(0,1fr))'));
assert(css.includes('.stage-indicator{display:inline-flex;align-items:center;justify-content:center;width:27px;height:24px'));
assert(css.includes('.stage-indicator.unlit{'));
assert(css.includes('.stage-indicator.lit.ready{'));
assert(css.includes('.stage-indicator.lit.positive{'));
assert(css.includes('.stage-indicator.lit.negative{'));
assert(css.includes('.statistics-note{'));
assert(css.includes('.statistics-last-write{'));
assert(css.includes('.list-card-head{display:flex;align-items:flex-start;justify-content:space-between;gap:8px;min-width:0}'));

console.log('progressive personalization stage/statistics UI regression: ok');


// Active Lite never borrows the archived 46/708 V2 or Fast counters.
const liteStats={deep_lite_active:true,deep_lite_game_statistics:{state:'available',total_current_scope:679,
  completed_count:2,fit_count:1,not_fit_count:1,insufficient_count:1,remaining_count:677,ready_count:null,queue_current:false},deep_lite_total_current_scope:700,
  deep_lite_completed_count:2,deep_lite_fit_count:1,deep_lite_not_fit_count:1,
  deep_lite_insufficient_count:1,deep_lite_remaining_count:677,deep_lite_ready_count:null,
  deep_lite_queue_current:false,deep_lite_last_intake_stale_batch:true,
  dossier_v3_observability:'available',dossier_v3_current_total:656,
  deep_authoritative_completed_count:47,fast_total_current_scope:679};
const liteSections=ui.statisticsSections(ui.selectStatisticsStatus({}, {processing_status:liteStats},null));
assert.deepStrictEqual(liteSections.map(s=>s.key),['dossier','deep_lite','translation','publication']);
assert.strictEqual(liteSections[1].denominator,679);
assert.strictEqual(liteSections[1].rows.find(r=>r.key==='deep_lite_completed_count').value,2);
assert.strictEqual(liteSections[1].rows.find(r=>r.key==='deep_lite_ready_count').value,null);
assert(liteSections[1].note.includes('отклонён'));
const liteFallback=ui.statisticsSections(ui.selectStatisticsStatus({deep_authoritative_completed_count:47},null,null,true));
assert.strictEqual(liteFallback[1].denominator,null);
assert.strictEqual(liteFallback[1].rows.find(r=>r.key==='deep_lite_completed_count').value,null);
assert(!liteFallback.some(s=>s.key==='fast'||s.key==='deep'));


// The producer counts insufficient inside remaining. Do not double count it or
// overlap protected/provisional/ready/intake counters in the progress bar.
const liteProgress=patch=>ui.statisticsSections({...liteStats,...patch,deep_lite_game_statistics:{
  ...liteStats.deep_lite_game_statistics,
  ...Object.fromEntries(Object.entries(patch).map(([k,v])=>[k.slice('deep_lite_'.length),v]))
}}).find(s=>s.key==='deep_lite');
assert.strictEqual(ui.statisticsSections({...liteStats,deep_lite_game_statistics:null})[1].denominator,null);
const unavailableGame=ui.statisticsSections({...liteStats,deep_lite_game_statistics:{...liteStats.deep_lite_game_statistics,state:'unavailable'}})[1];
assert.strictEqual(unavailableGame.denominator,null);
assert(unavailableGame.totals.every(row=>row.value===null));
assert.strictEqual(unavailableGame.lastWriteAtUtc,null);
const liteLayout=liteProgress({deep_lite_sale_protected_count:1,deep_lite_sale_unknown_count:0,
  deep_lite_provisional_fit_count:3,deep_lite_provisional_not_fit_count:4,
  deep_lite_last_intake_rejected_count:5,deep_lite_last_write_at_utc:'2026-12-11T08:00:00Z'});
assert(liteLayout.deepLiteProgress);
assert.deepStrictEqual(liteLayout.legendRows.map(r=>r.key),['deep_lite_fit_count','deep_lite_not_fit_count','deep_lite_remaining_count']);
assert(Math.abs(liteLayout.legendRows.reduce((n,r)=>n+r.percent,0)-100)<1e-8);
assert.deepStrictEqual(liteLayout.totals.map(r=>r.value),[2,677]);
assert.deepStrictEqual(liteLayout.detailRows.map(r=>r.value),[1,0,3,4,1,null,5]);
assert.equal(liteLayout.lastWriteAtUtc,'2026-12-11T08:00:00Z');
const unknownOutcome=liteProgress({deep_lite_fit_count:null});
assert.deepStrictEqual(unknownOutcome.legendRows.map(r=>r.key),['deep_lite_completed_count','deep_lite_remaining_count']);
assert(unknownOutcome.detailRows.some(r=>r.key==='deep_lite_fit_count'&&r.value===null));
const mismatch=liteProgress({deep_lite_remaining_count:700});
assert.deepStrictEqual(mismatch.legendRows,[]);
assert.deepStrictEqual(mismatch.totals.map(r=>r.percent),[null,null]);
const zero=liteProgress({deep_lite_total_current_scope:0,deep_lite_completed_count:0,
  deep_lite_fit_count:0,deep_lite_not_fit_count:0,deep_lite_insufficient_count:0,deep_lite_remaining_count:0});
assert.deepStrictEqual(zero.totals.map(r=>r.value),[0,0]);
assert(zero.legendRows.every(r=>r.percent===null));
assert.deepStrictEqual(zero.totals.map(r=>r.percent),[null,null]);
const absent=liteFallback[1];
assert.deepStrictEqual(absent.legendRows,[]);
assert.deepStrictEqual(absent.totals.map(r=>[r.value,r.percent]),[[null,null],[null,null]]);
assert.equal(absent.showLastWrite,false);
assert.deepStrictEqual(ui.statisticsSections({...liveStats,deep_lite_active:true})[0],currentDossier);

// Exercise the real feed actions and storage lifecycle in an isolated browser-like VM.
{
  const vm=require('vm');
  const storage=new Map();
  const elements=new Map();
  let confirmed=false, confirmations=0;
  function element(id){
    if(!elements.has(id)){
      const classes=new Set();
      elements.set(id,{textContent:'',classList:{
        toggle:(name,on)=>on?classes.add(name):classes.delete(name),
        add:name=>classes.add(name),remove:name=>classes.delete(name),
        contains:name=>classes.has(name)
      }});
    }
    return elements.get(id);
  }
  function boot(){
    const sandbox={
      console,Date,Intl,Map,Set,
      document:{getElementById:element},
      localStorage:{getItem:k=>storage.get(k)||null,setItem:(k,v)=>storage.set(k,v)},
      window:{ProgressivePersonalizationUI:ui,scrollTo(){},confirm(){confirmations++;return confirmed}},
      setTimeout:()=>0,clearTimeout(){}
    };
    vm.createContext(sandbox);
    const listenerStart=app.indexOf("document.querySelectorAll('.tab').forEach(b=>b.addEventListener");
    assert(listenerStart>0);
    vm.runInContext(app.slice(0,listenerStart),sandbox);
    // Rendering other card sections is orthogonal; exercise actual queue controls.
    vm.runInContext("render=function(){buildQueue();renderQueueControls(currentGame(),currentIndex());saveState()}",sandbox);
    return code=>vm.runInContext(code,sandbox);
  }
  const fixture=(id,rank,score,extra={})=>({id,title:id,priority_rank:rank,
    ranking_stage:'deep_fit',ranking_stage_rank:1,total_score:score,...extra});
  let run=boot();
  const A=fixture('A',1,98,{wishlist:true}),B=fixture('B',2,90),C=fixture('C',3,80);
  const sourceClock=Date.now()-60000;
  const sourceIndex={first:0,second:1,third:2,empty:3};
  const load=(games,source)=>run('data='+JSON.stringify(withV3Fixture({items:games,
    source_mailing_updated_at_utc:new Date(sourceClock+sourceIndex[source]*1000).toISOString()}))+';render()');
  const snapshot=()=>JSON.parse(storage.get('steam-deals-visual-state-v1'));
  const ids=()=>snapshot().queue.ids;
  const current=()=>ids()[snapshot().queue.cursor];
  load([A,B,C],'first');
  run("rec('A').status='liked';rec('A').seen=4;rec('B').status='final';rec('B').last_seen='preserved';rec('inactive').manual_end_at=100;saveState()");
  run('goToLast()');
  assert.deepStrictEqual(ids(),['A','B','C']);
  assert.strictEqual(current(),'C');
  assert.strictEqual(snapshot().games.A.seen,4);
  assert(!snapshot().games.C.manual_end_at);
  assert(element('lastBtn').classList.contains('hidden'));
  run('goToStart();sendCurrentToEnd()');
  assert.deepStrictEqual(ids(),['B','C','A']);
  assert.strictEqual(current(),'B');
  run('sendCurrentToEnd()');
  assert.deepStrictEqual(ids(),['C','A','B']);
  run('goToLast()');
  assert.strictEqual(current(),'B');
  assert(!element('restoreDeferredBtn').classList.contains('hidden'));
  assert(element('endBtn').classList.contains('hidden'));
  assert(!element('deferredInfo').classList.contains('hidden'));
  // Reload preserves deferred flags, current identity and all unrelated state.
  run=boot();load([A,B,C],'first');
  assert.deepStrictEqual(ids(),['C','A','B']);
  assert.strictEqual(current(),'B');
  // New payload reverses rankings while overrides remain at the tail.
  const newer=[fixture('B',1,99),fixture('C',2,90),fixture('A',3,70,{wishlist:true}),fixture('D',4,60)];
  load(newer,'second');
  assert.deepStrictEqual(ids(),['C','D','A','B']);
  run('restoreCurrentDeferred()');
  assert.deepStrictEqual(ids(),['B','C','D','A']);
  assert.strictEqual(current(),'B');
  assert(!snapshot().games.B.manual_end_at);
  assert.strictEqual(snapshot().games.B.status,'final');
  assert(element('restoreDeferredBtn').classList.contains('hidden'));
  assert(!element('endBtn').classList.contains('hidden'));
  const before=snapshot();
  run('resetAllDeferred()');
  assert.deepStrictEqual(snapshot(),before,'cancel changes nothing');
  assert.strictEqual(confirmations,1);
  confirmed=true;run('resetAllDeferred()');
  assert.strictEqual(confirmations,2);
  assert.deepStrictEqual(ids(),['B','C','A','D']);
  assert.strictEqual(current(),'B');
  assert(element('resetDeferredBtn').classList.contains('hidden'));
  for(const [id,rec] of Object.entries(before.games)){
    const expected={...rec};delete expected.manual_end_at;
    assert.deepStrictEqual(snapshot().games[id],expected,'only defer flag cleared: '+id);
  }
  assert.strictEqual(run("byId.get('A').wishlist"),true);
  run=boot();load(newer,'second');
  assert.deepStrictEqual(ids(),['B','C','A','D']);
  // Inactive deferral reset also survives reappearance in later feed.
  load([...newer,fixture('inactive',5,50)],'third');
  assert.deepStrictEqual(ids(),['B','C','A','D','inactive']);
  const beforeUnavailable=snapshot();
  run("data={items:[{id:'legacy'}],purchase_v3_status:{status:'unavailable'}};render()");
  assert.deepStrictEqual(snapshot(),beforeUnavailable,'unavailable data does not reset queue or records');
  assert.strictEqual(run('items.length'),0);
  load([],'empty');
  run('goToLast();restoreCurrentDeferred();resetAllDeferred()');
  assert.deepStrictEqual(ids(),[]);
  assert.strictEqual(confirmations,2);
  for(const id of ['startBtn','lastBtn','resetDeferredBtn','restoreDeferredBtn'])
    assert(element(id).classList.contains('hidden'));
  for(const id of ['lastBtn','endBtn','restoreDeferredBtn','resetDeferredBtn'])
    assert(html.includes('id="'+id+'"')&&app.includes("$('"+id+"').addEventListener('click'"));
  for(const label of ['Перейти в конец ленты','Отложить игру','Вернуть в обычную очередь','Сбросить все отложенные игры'])
    assert(html.includes(label));
  assert(!html.includes('deepHistoryDetail')&&!html.includes('deep-history-ui.js'));
  assert(css.includes('.position-actions{flex-wrap:wrap')&&css.includes('.actions .deferred-action{grid-column:1/-1'));
  console.log('Deferred feed controls: navigation, reload, refreshed rank, per-game restore, confirmed reset and preserved local records: OK');
}


{
  // Alternate sorting only reorders the published catalogue; ties and unknowns preserve canonical order.
  const a={id:'a',title:'Zulu',analysis_state:'analyzed_fit',current_price_rub:400,original_price_rub:1000,discount_percent:60,sale_end_utc:'2027-01-02T00:00:00Z',score_breakdown:{personal_score:55,personal_max:60,total_score:70,purchase_score:15}};
  const b={id:'b',title:'Alpha',analysis_state:'analyzed_fit',current_price_rub:100,original_price_rub:1000,discount_percent:90,sale_end_utc:'2027-01-01T00:00:00Z',score_breakdown:{personal_score:40,personal_max:60,total_score:79,purchase_score:39}};
  const c={id:'c',title:'Beta',analysis_state:'not_analyzed',current_price_rub:50,original_price_rub:100,discount_percent:50,total_score:99,personal_score:59,purchase_score:12};
  const d={id:'d',title:'Delta',analysis_state:'analyzed_fit',current_price_rub:null,original_price_rub:null,discount_percent:null,total_score:null};
  const rows=[a,b,c,d],snapshot=JSON.stringify(rows);
  const order=mode=>ui.sortCatalog(rows,mode).map(g=>g.id);
  assert.deepStrictEqual(order('canonical'),['a','b','c','d']);
  assert.deepStrictEqual(order('invalid'),order('canonical'));
  assert.deepStrictEqual(order('taste'),['a','b','c','d']);
  assert.deepStrictEqual(order('value'),['b','a','c','d']);
  assert.deepStrictEqual(order('total'),['b','a','c','d']);
  assert.deepStrictEqual(order('cheapest'),['c','b','a','d']);
  assert.deepStrictEqual(order('discount'),['b','a','c','d']);
  assert.deepStrictEqual(order('savings'),['b','a','c','d']);
  assert.deepStrictEqual(order('purchase'),['b','a','c','d']);
  assert.deepStrictEqual(order('ending'),['b','a','c','d']);
  assert.deepStrictEqual(order('title'),['b','c','d','a']);
  assert.strictEqual(ui.catalogMetric(b,'value'),79);
  assert.strictEqual(ui.catalogMetric({...b,current_price_rub:0},'value'),null);
  assert.strictEqual(ui.catalogMetric({...b,current_price_rub:0},'cheapest'),0);
  assert.strictEqual(ui.catalogMetric({...b,score_breakdown:{personal_score:0,personal_max:60}},'taste'),0);
  assert.strictEqual(ui.catalogMetric(c,'taste'),null);
  assert.strictEqual(ui.catalogMetric(c,'total'),null);
  assert.strictEqual(ui.catalogMetric(d,'cheapest'),null);
  assert.strictEqual(ui.catalogMetric({...b,original_price_rub:1},'savings'),null);
  assert.strictEqual(ui.catalogMetricLabel(b,'value'),'79 балла / 100 ₽');
  const two={...a,deep_two_stage_site_contract:'DEEP-TWO-STAGE-SITE-PROJECTION-V1',stage2_status:'calibrated',stage2_calibrated_deep_fit_score_0_56:48,personal_quality_score_0_60:50,total_score_0_100:88,purchase_score_0_40:38};
  assert.strictEqual(ui.catalogMetric(two,'taste'),50);
  assert.strictEqual(ui.catalogMetric(two,'total'),88);
  assert.strictEqual(ui.catalogMetric({...two,stage2_status:'awaiting_calibration'},'total'),null);
  const dated=[{...a,catalog_added_at_utc:'2026-11-02T10:00:00Z'},{...b,catalog_added_at_utc:'2026-12-01T10:00:00Z'},{...c,catalog_added_at_utc:'2026-11-02T13:00:00+03:00'},{...d,updated_at_utc:'2026-12-04T10:00:00Z'}];
  const saved=JSON.stringify(dated);
  assert.deepStrictEqual(ui.sortCatalog(dated,'added_newest').map(g=>g.id),['b','a','c','d']);
  assert.deepStrictEqual(ui.sortCatalog(dated,'added_oldest').map(g=>g.id),['a','c','b','d']);
  assert.strictEqual(ui.catalogMetric({...d,catalog_added_at_utc:'invalid'},'added_newest'),null);
  assert.strictEqual(ui.catalogMetric({...d,catalog_added_at_utc:'2026-12-04'},'added_oldest'),null);
  assert.strictEqual(ui.catalogMetric(dated[3],'added_newest'),null);
  for(const mode of ['added_newest','added_oldest']){
    assert.match(ui.catalogSortHint([d],mode),/ещё не опубликованы/);
    assert.match(ui.catalogSortHint(dated,mode),/3 из 4/);
    assert.equal(ui.catalogSortHint(dated.slice(0,3),mode),ui.CATALOG_SORTS[mode].hint);
    assert.equal(ui.catalogMetricLabel(dated[3],mode),'Дата добавления неизвестна');
    const label=ui.catalogMetricLabel(dated[0],mode);
    const expected=new Intl.DateTimeFormat('ru-RU',{day:'2-digit',month:'2-digit',year:'numeric',hour:'2-digit',minute:'2-digit',second:'2-digit',hourCycle:'h23',timeZoneName:'shortOffset'}).format(new Date(dated[0].catalog_added_at_utc));
    assert.equal(label,'В списке с '+expected);
    assert.match(label,/\d{2}:\d{2}:\d{2}/);
    assert.equal(ui.catalogMetricLabel(dated[2],mode),label,'Same instant in different offsets has same local display');
    assert.deepEqual(ui.sortCatalog([c,d],mode),[c,d],'Legacy payload stays in canonical order');
  }
  assert.equal(ui.catalogSortHint(dated,'cheapest'),ui.CATALOG_SORTS.cheapest.hint);
  const ranked=dated.map((g,i)=>({...g,priority_rank:[1,4,8,12][i]}));
  const displayed=games=>games.map(g=>[g.id,ui.catalogCanonicalPosition(g)]);
  assert.deepStrictEqual(displayed(ui.sortCatalog(ranked.filter(g=>g.id!=='a'),'added_newest')),[['b',4],['c',8],['d',12]]);
  assert.deepStrictEqual(displayed([ranked[2],ranked[1],ranked[3],ranked[0]]),[['c',8],['b',4],['d',12],['a',1]]);
  for(const mode of Object.keys(ui.CATALOG_SORTS)){
    for(const g of ui.sortCatalog(ranked,mode))assert.equal(ui.catalogCanonicalPosition(g),ranked.find(x=>x.id===g.id).priority_rank);
  }
  for(const priority_rank of [null,undefined,0,-1,1.5,'3',Infinity])assert.equal(ui.catalogCanonicalPosition({priority_rank}),null);
  assert.strictEqual(JSON.stringify(dated),saved);
  assert.strictEqual(JSON.stringify(rows),snapshot);
  assert.deepStrictEqual(ui.sortCatalog([b,a].map(g=>({...g,current_price_rub:100})),'cheapest').map(g=>g.id),['b','a']);
  console.log('Catalogue sorting: all modes, null and zero handling, stable ties, two-stage scores and immutable input: OK');
}

// Frozen Dec 7 snapshot shape: 24/100 expire at 18:00 UTC, 76 survive.
const v3Clock=Date.parse('2026-12-07T18:14:00Z');
const v3Source='2026-12-07T10:00:00Z';
function expiryV3Fixture(ends){
  const offers=ends.map((end_utc,i)=>({offer_id:'Sub_'+(i+1),anchor_family_id:'v3-'+(i+1),rank:i+1,score:100-i,price_status:'observed',price_rub:100,price_kzt:500,end_utc,automatic_purchase_authorized:false,store_url:'https://store.steampowered.com/sub/'+(i+1)+'/'}));
  const cards=offers.map(o=>({id:o.anchor_family_id,title:o.anchor_family_id,priority_rank:o.rank,current_price_rub:o.price_rub,current_price_kzt:o.price_kzt,sale_end_utc:o.end_utc,web_url:o.store_url,purchase_v3:{...o}}));
  return {source_mailing_updated_at_utc:v3Source,items:[{id:'v2-only',sale_end_utc:'2026-12-08T18:00:00Z'}],purchase_v3_status:{status:'available'},purchase_v3_view:{mode:'optional_purchase_ranking_v3',publication_allowed:true,canonical_v2_retained:true,source_mailing_updated_at_utc:v3Source,item_count:offers.length,items:offers,catalog_items:cards}};
}
const v3Past='2026-12-07T18:00:00Z',v3Future='2026-12-08T18:00:00Z';
const v3Day=expiryV3Fixture(Array.from({length:100},(_,i)=>i<24?v3Past:v3Future));
const frozenV3=JSON.stringify(v3Day);
const v3Only={...v3Day,purchase_v3_view:{...v3Day.purchase_v3_view,canonical_v2_retained:false,ranking_authority:'PURCHASE-V3-ONLY-V1'}};
assert.deepStrictEqual(ui.selectCatalogItems(v3Only,v3Clock),ui.selectCatalogItems(v3Day,v3Clock));
assert.deepStrictEqual(ui.selectCatalogItems({...v3Only,purchase_v3_view:{...v3Only.purchase_v3_view,ranking_authority:'unknown'}},v3Clock),[]);
// Producer-authorized stale snapshot retains original rank and date, never unknown/expired offers.
const staleClock=Date.parse('2026-12-08T05:00:00Z');
const stale=expiryV3Fixture([v3Past,v3Future,null]);
stale.purchase_v3_status={status:'stale',prices_historical:true,
  source_mailing_updated_at_utc:v3Source,verified_at_utc:'2026-12-07T17:00:00Z',
  verified_view_sha256:'a'.repeat(64)};
stale.commercial_source_mailing_updated_at_utc='2026-12-08T04:00:00Z';
const oldRows=ui.selectCatalogItems(stale,staleClock);
assert.deepStrictEqual(oldRows.map(g=>g.priority_rank),[2]);
assert(oldRows[0].purchase_snapshot_stale);
assert.equal(ui.purchaseRankingStatus(stale,staleClock).timestamp,v3Source);
assert.equal(ui.purchaseRankingStatus(stale,staleClock).stale,true);
assert.equal(ui.currentPersonalScore({...oldRows[0],analysis_semantic_source:'deep_lite',analysis_state:'analyzed_fit',deep_lite:{fit_status:'fit'},score_breakdown:{personal_score:42,personal_max:60}}),null);
assert.deepStrictEqual(ui.selectCatalogItems(stale,Date.parse(v3Future)),[]);
assert.deepStrictEqual(ui.selectCatalogItems({...stale,purchase_v3_status:{...stale.purchase_v3_status,verified_view_sha256:'invalid'}},staleClock),[]);
for(const status of ['fallback_v2','unavailable','disabled','collect','partial',null]){
  const missing={...v3Day,purchase_v3_status:{status}};
  assert.deepStrictEqual(ui.selectCatalogItems(missing,v3Clock),[]);
  assert.equal(ui.purchaseRankingStatus(missing,v3Clock).available,false);
}
assert.deepStrictEqual(ui.selectCatalogItems({items:v3Day.items},v3Clock),[]);
assert.equal(ui.purchaseRankingStatus(v3Day,v3Clock).available,true);
assert.equal(ui.purchaseRankingStatus(expiryV3Fixture([v3Past]),v3Clock).available,true);
assert.equal(ui.purchaseRankingStatus(v3Day,Date.parse(v3Source)+18*3600000+1).available,false);
assert.equal(ui.catalogSortOptions([]).length,10);
assert.equal(ui.selectCatalogItems(v3Day,Date.parse(v3Past)-1).length,100);
const v3Visible=ui.selectCatalogItems(v3Day,v3Clock);
assert.deepStrictEqual(v3Visible,v3Day.purchase_v3_view.catalog_items.slice(24));
assert.equal(v3Visible.length,76);
assert.deepStrictEqual(ui.sortItems(v3Visible).map(g=>g.priority_rank),Array.from({length:76},(_,i)=>i+25));
assert.equal(ui.catalogCanonicalPosition(v3Visible[0]),25);
assert.equal(v3Visible[0].purchase_v3.score,76);
assert.equal(JSON.stringify(v3Day),frozenV3,'no published rank or card mutation');
assert.deepStrictEqual(ui.selectCatalogItems(expiryV3Fixture([v3Past,v3Future,null]),v3Clock).map(g=>g.priority_rank),[2,3]);
assert.deepStrictEqual(ui.selectCatalogItems(expiryV3Fixture([v3Past]),Date.parse(v3Past)),[]);
assert.deepStrictEqual(ui.selectCatalogItems(expiryV3Fixture([v3Past,v3Past]),v3Clock),[]);
for(const bad of ['not-a-date','',false]){
  const broken=expiryV3Fixture([bad,v3Future]);
  assert.deepStrictEqual(ui.selectCatalogItems(broken,v3Clock),[]);
}
const expiredCorrupt=expiryV3Fixture([v3Past,v3Future]);
expiredCorrupt.purchase_v3_view.catalog_items[0].purchase_v3.score=-1;
assert.deepStrictEqual(ui.selectCatalogItems(expiredCorrupt,v3Clock),[],'expired rows still require full structural validation');
const duplicate=expiryV3Fixture([v3Past,v3Future]);
duplicate.purchase_v3_view.items[1].offer_id=duplicate.purchase_v3_view.items[0].offer_id;
assert.deepStrictEqual(ui.selectCatalogItems(duplicate,v3Clock),[]);
assert.deepStrictEqual(ui.selectCatalogItems(v3Day,Date.parse(v3Source)+18*3600000+1),[],'stale source still fails closed');

{
  const current=(id,score)=>({id,purchase_v3:{score:80},analysis_state:'analyzed_fit',analysis_semantic_source:'deep_lite',deep_lite:{fit_status:'fit'},score_breakdown:{personal_score:score,personal_max:60}});
  const a=current('a',12),b=current('b',50),zero=current('zero',0);
  const old={...current('old',59),analysis_semantic_source:'deep_lite_last_accepted',deep_lite_publication:{status:'provisional_last_accepted',refresh_pending:true,fit_status:'fit'}};
  const unknown={...current('unknown',58),analysis_semantic_source:'compatible_cache'};
  const noProof={...current('noProof',57),deep_lite:null};
  const rows=[old,a,unknown,zero,noProof,b];
  assert.deepEqual(ui.catalogSortOptions(rows).map(([k])=>k),['canonical','taste','value','cheapest','discount','savings','ending','title','added_newest','added_oldest']);
  for(const mode of ['total','purchase']){
    assert.equal(ui.catalogSortMode(mode,rows),'canonical');
    assert.deepEqual(ui.sortCatalog(rows,mode),rows);
    assert.equal(ui.catalogSortMode(mode,[{id:'legacy'}]),mode);
  }
  assert.equal(ui.catalogSortOptions([{id:'legacy'}]).length,12);
  assert.deepEqual(ui.sortCatalog(rows,'taste').map(g=>g.id),['old','b','a','zero','unknown','noProof']);
  assert.equal(ui.currentPersonalScore(old),null);
  assert.equal(ui.currentPersonalScore({...b,deep_lite_publication:{refresh_pending:true}}),null);
  assert.equal(ui.currentPersonalScore({...b,score_breakdown:{personal_score:61,personal_max:60}}),null);
  assert.equal(ui.currentPersonalScore(zero),0);
  assert.equal(ui.catalogMetricLabel(old,'taste'),'Прежняя оценка: 59/60 · ожидает обновления');
  const protectedSale={...current('sale',43.7),deep_lite:{fit_status:'fit',current_compatibility:{assessment_profile_status:'current_for_sale'}}};
  assert.equal(ui.personalScoreLabel(protectedSale),'Личная оценка: 43,7/60');
  assert.equal(ui.catalogMetricLabel(protectedSale,'taste'),'Личная оценка: 43,7/60');
  assert.equal(ui.currentPersonalScore(protectedSale),43.7);
  assert.equal(ui.personalScoreLabel({...protectedSale,purchase_snapshot_stale:true}),'Личная оценка на дату снимка');
  assert.equal(ui.personalScoreLabel(old),'Прежняя оценка: 59/60 · ожидает обновления');
  assert.equal(ui.personalScoreLabel({...old,score_breakdown:null}),'Прежняя оценка: · ожидает обновления');
  assert.equal(ui.personalScoreLabel({...old,analysis_semantic_source:'deep_lite_pending',deep_lite_publication:null}),'Оценка ожидается');
  assert.equal(ui.catalogMetric(old,'taste'),59);
  assert.equal(ui.catalogMetric({...old,purchase_snapshot_stale:true},'taste'),59);
  assert.equal(ui.catalogMetric({...old,purchase_snapshot_stale:true,analysis_state:'analyzed_not_fit'},'taste'),null);
  assert.equal(ui.catalogMetricLabel({...old,purchase_snapshot_stale:true},'taste'),'Личная оценка на дату снимка: 59/60');
  assert.deepEqual(ui.sortCatalog([{...protectedSale,purchase_snapshot_stale:true},{...old,purchase_snapshot_stale:true}],'taste').map(g=>ui.catalogMetric(g,'taste')),[59,43.7]);
  assert.equal(ui.catalogMetric({...old,deep_lite_publication:{refresh_pending:true}},'taste'),null);
  assert.equal(ui.catalogMetric({...old,analysis_state:'analyzed_not_fit'},'taste'),null);
  assert.equal(ui.catalogMetric({...old,score_breakdown:{personal_score:61,personal_max:60}},'taste'),null);
  assert.deepEqual(ui.sortCatalog([old,current('equal',59)],'taste').map(g=>g.id),['old','equal']);
  const refreshed=current('old',10);
  assert.deepEqual(ui.sortCatalog([refreshed,a,b,zero],'taste').map(g=>g.id),['b','a','old','zero']);
  assert.equal(ui.catalogMetricLabel(refreshed,'taste'),'Личная оценка: 10/60');
  assert.equal(ui.catalogMetricLabel(b,'taste'),'Личная оценка: 50/60');
  assert.equal(ui.catalogMetric({...old,purchase_v3:undefined},'taste'),null);
}

{
  const fixed=(id,savings,rank)=>({id,priority_rank:rank,purchase_v3:{offer_id:'Sub_'+rank},savings_rub:savings,savings_evidence:{offer_id:'Sub_'+rank,status:'verified_fixed'}});
  const estimate={id:'conditional',priority_rank:1,purchase_v3:{offer_id:'Bundle_1'},savings_rub:1000,savings_evidence:{offer_id:'Bundle_1',status:'conditional_estimate'}};
  const missing={id:'missing',priority_rank:4,purchase_v3:{offer_id:'Sub_4'},current_price_rub:10,original_price_rub:999};
  const rows=[estimate,fixed('fixed-1',100,2),fixed('fixed-2',100,3),missing];
  assert.deepEqual(ui.sortCatalog(rows,'savings').map(g=>g.id),['fixed-1','fixed-2','conditional','missing']);
  assert.equal(ui.catalogMetric(missing,'savings'),null);
  assert.match(ui.catalogMetricLabel(estimate,'savings'),/≈.*компонентов/);
  assert.match(ui.catalogMetricLabel(missing,'savings'),/не подтверждена/);
  assert.equal(ui.catalogMetric({...rows[1],savings_evidence:{offer_id:'Sub_999',status:'verified_fixed'}},'savings'),null);
  assert.match(ui.catalogMetricLabel({...rows[1],purchase_snapshot_stale:true},'savings'),/На дату снимка/);
}

{
  const rows=[{id:'z',title:'A',purchase_v3:{title:'Z'}},{id:'a',title:'Z',purchase_v3:{title:'A'}},{id:'b',title:'B',purchase_v3:{title:'a'}},{id:'m',purchase_v3:{}}];
  assert.deepEqual(ui.sortCatalog(rows,'title').map(g=>g.id),['a','b','z','m']);
}


 // Replay exact original producer bytes, not a JSON.stringify approximation of Python floats.
(async function verifiedCatalogueAgeContinuity(){
  const {createHash}=require('node:crypto');
  const raw=readVerifiedDec15Fixture();
  const original=JSON.parse(raw),st=original.purchase_v3_status,v=original.purchase_v3_view;
  const hash=s=>createHash('sha256').update(s,'utf8').digest('hex');
  const parsed=await ui.parseVerifiedPurchasePayload(raw,hash);
  const oldBoundary=Date.parse(v.source_mailing_updated_at_utc)+18*3600000;
  const boundary=Date.parse(v.source_mailing_updated_at_utc)+30*3600000;
  const incident=Date.parse('2026-12-15T16:57:00Z');
  const clocks=[oldBoundary-1,oldBoundary,oldBoundary+1,incident,boundary-1,boundary,boundary+1,boundary+6*3600000,boundary+30*3600000,Date.parse('2026-12-23T18:00:00Z')];
  const cases=clocks.map(now=>[now,v.catalog_items.filter(card=>{
    const end=card.sale_end_utc==null?null:Date.parse(card.sale_end_utc);
    return (end==null||end>now)&&(now<=boundary||end!=null);
  }).length,now>boundary]);
  // Exercise the real render helpers over the same sealed catalogue. No
  // production clock, verification time or discovery timestamp replaces the
  // original commercial observation in the historical notice.
  const vm=require('node:vm');
  const appSource=app.slice(0,app.indexOf("document.querySelectorAll('.tab').forEach(b=>b.addEventListener"));
  const sandbox={console,Date:class extends Date{},Intl,Map,Set,document:{getElementById:()=>({})},localStorage:{getItem:()=>null},window:{ProgressivePersonalizationUI:ui}};
  sandbox.window.ProgressivePersonalizationUI={...ui,purchaseRankingStatus:(payload)=>ui.purchaseRankingStatus(payload,sandbox.clock)};
  vm.createContext(sandbox);vm.runInContext(appSource,sandbox);
  sandbox.fixture=parsed;
  const observedLabel=new Intl.DateTimeFormat('ru-RU',{day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'}).format(new Date(v.commercial_observed_at_utc));
  const historicalNotice='Последнее обновление цен — '+observedLabel+'. Цены могли измениться. Рейтинг рассчитан по данным снимка.';
  for(const [now,count,historical] of cases){
    const rows=ui.selectCatalogItems(parsed,now),status=ui.purchaseRankingStatus(parsed,now);
    sandbox.clock=now;
    const label=vm.runInContext('data=fixture;Date.now=()=>clock;sourceLabel()',sandbox);
    if(historical)assert.equal(label,historicalNotice);
    else assert.match(label,/^Скидки: обновлено /);
    if(historical&&rows.length)assert.equal(ui.catalogSortHint(rows,'canonical'),'');
    for(const row of rows){
      sandbox.row=row;
      const shown=vm.runInContext('({price:gamePrice(row),discount:gameDiscount(row),stage:stageIndicatorsHtml(row)})',sandbox);
      const originalCard=v.catalog_items.find(x=>x.id===row.id);
      sandbox.row=originalCard;
      const normal=vm.runInContext('({price:gamePrice(row),discount:gameDiscount(row),stage:stageIndicatorsHtml(row)})',sandbox);
      assert.equal(shown.price,normal.price);
      assert.equal(shown.discount,normal.discount);
      assert.equal(shown.stage,historical?'':normal.stage);
    }
    assert.deepEqual(status,{available:true,stale:historical,timestamp:v.source_mailing_updated_at_utc,count});
    assert.equal(rows.length,count);
    for(const row of rows){
      const originalCard=v.catalog_items.find(x=>x.id===row.id);
      assert.deepEqual(row,historical?{...originalCard,purchase_snapshot_stale:true}:originalCard);
      if(historical)assert.equal(ui.personalScoreLabel(row),'Личная оценка на дату снимка');
    }
  }
  assert.deepEqual(parsed,original);
  assert(Object.isFrozen(parsed.purchase_v3_view));
  assert.equal(ui.purchaseRankingStatus(original,incident).available,false,'raw parse alone is not proof');
  sandbox.fixture=original;sandbox.clock=incident;
  assert.match(vm.runInContext('data=fixture;Date.now=()=>clock;sourceLabel()',sandbox),/^Рейтинг временно недоступен/);

  assert.equal(ui.purchaseRankingStatus({...parsed},incident).available,false,'proof is bound to the exact parsed payload');
  const statusText=JSON.stringify(st);
  assert(raw.includes(statusText));
  const statusRaw=updates=>raw.replace(statusText,JSON.stringify({...st,...updates}));
  const split=raw.indexOf('"purchase_v3_view":');
  assert(split>=0);
  const changeView=(from,to)=>raw.slice(0,split)+raw.slice(split).replace(from,to);
  const binding=Object.values(v.bindings)[0],offer=v.items[0].offer_id;
  const bad=[
    statusRaw({verified_view_sha256:'0'.repeat(64)}),
    statusRaw({verified_view_sha256:undefined}),
    statusRaw({source_mailing_updated_at_utc:'2026-12-14T20:00:00Z'}),
    statusRaw({verified_at_utc:'2026-12-16T00:00:00Z'}),
    statusRaw({verified_at_utc:'2026-11-31T10:00:00Z'}),
    statusRaw({verified_at_utc:'not-a-date'}),
    statusRaw({status:'unavailable'}),
    changeView(binding,'0'.repeat(64)),
    changeView(offer,'Sub_999999999')
  ];
  for(const candidate of bad){
    assert.notEqual(candidate,raw);
    const broken=await ui.parseVerifiedPurchasePayload(candidate,hash);
    assert.equal(ui.purchaseRankingStatus(broken,incident).available,false);
    assert.deepEqual(ui.selectCatalogItems(broken,incident),[]);
  }
  await assert.rejects(ui.parseVerifiedPurchasePayload('{',hash));
  const noCrypto=await ui.parseVerifiedPurchasePayload(raw,()=>{throw Error('crypto unavailable')});
  assert.equal(ui.purchaseRankingStatus(noCrypto,incident).available,false);
  function sorted(x){return Array.isArray(x)?x.map(sorted):x&&typeof x==='object'?Object.fromEntries(Object.keys(x).sort().map(k=>[k,sorted(x[k])])):x}
  function synthetic(ends,source,verified,overrides={}){
    const payload=expiryV3Fixture(ends),view=payload.purchase_v3_view;
    payload.source_mailing_updated_at_utc=source;
    Object.assign(view,{source_mailing_updated_at_utc:source,commercial_observed_at_utc:verified,semantic_snapshot_at_utc:verified,source_observation_sha256:'1'.repeat(64),source_sale_sha256:'2'.repeat(64),bindings:{fixture:'3'.repeat(64)},canonical_v2_retained:false,ranking_authority:'PURCHASE-V3-ONLY-V1'},overrides);
    payload.purchase_v3_status={status:'available',source_mailing_updated_at_utc:source,verified_at_utc:verified,verified_view_sha256:hash(JSON.stringify(sorted(view)))};
    return JSON.stringify(payload);
  }
  const oldSource='2026-12-14T20:00:00Z',oldVerify='2026-12-15T10:00:00Z';
  const ends=['2026-12-15T16:00:00Z','2026-12-16T18:00:00Z',null];
  const aged=await ui.parseVerifiedPurchasePayload(synthetic(ends,oldSource,oldVerify),hash);
  assert.deepEqual(ui.selectCatalogItems(aged,incident).map(x=>x.priority_rank),[2,3]);
  const cutoff=Date.parse(oldSource)+30*3600000;
  assert.equal(ui.purchaseRankingStatus(aged,cutoff).stale,false);
  assert.deepEqual(ui.selectCatalogItems(aged,cutoff+1).map(x=>x.priority_rank),[2]);
  const extendedVerify='2026-12-15T20:00:00Z';
  const extension=await ui.parseVerifiedPurchasePayload(synthetic(ends,oldSource,extendedVerify,{commercial_freshness_contract:'COMMERCIAL-FRESHNESS-30H-V1'}),hash);
  assert.equal(ui.purchaseRankingStatus(extension,cutoff).stale,false);
  const oldSeal=await ui.parseVerifiedPurchasePayload(synthetic(ends,oldSource,extendedVerify),hash);
  assert.equal(ui.purchaseRankingStatus(oldSeal,cutoff).available,false);
  const badContract=await ui.parseVerifiedPurchasePayload(synthetic(ends,oldSource,extendedVerify,{commercial_freshness_contract:'tampered'}),hash);
  assert.equal(ui.purchaseRankingStatus(badContract,cutoff).available,false);
  assert.deepEqual(ui.purchaseRankingStatus(aged,Date.parse(ends[1])),{available:true,stale:true,timestamp:oldSource,count:0});
  const incompatible=await ui.parseVerifiedPurchasePayload(synthetic(ends,oldSource,oldVerify,{ranking_authority:'unknown'}),hash);
  assert.equal(ui.purchaseRankingStatus(incompatible,incident).available,false);
  const freshSource='2026-12-15T16:00:00Z';
  const fresh=await ui.parseVerifiedPurchasePayload(synthetic(ends,freshSource,'2026-12-15T16:10:00Z'),hash);
  assert.deepEqual(ui.purchaseRankingStatus(fresh,incident),{available:true,stale:false,timestamp:freshSource,count:2});
  assert(ui.selectCatalogItems(fresh,incident).every(x=>!x.purchase_snapshot_stale));
  console.log('Exact Dec 15 verified catalogue age continuity and fail-closed negatives: OK');
})().catch(error=>{console.error(error);process.exitCode=1;});

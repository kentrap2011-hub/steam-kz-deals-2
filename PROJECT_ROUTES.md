# PROJECT_ROUTES

## Статистика текущего сайта: Dossier V3 и полный Deep-охват (2026-12-01)

**Проверено:** main@854341d594c0524766ae527fe1de6df6f429ab91, ветка `fix/site-statistics-v3-current-deep-scope-20261201`.

- Legacy Dossier V2: `data/production/pre_ai/taste_steam_review_dossier_work.json` → `progressive_personalization._dossier_processing_metrics`. Он **не** содержит результаты Dossier V3; ноль V2 не значит ноль V3.
- Канонические V3: `data/cache/dossier_v3/App_<appid>--<snapshot>.json` и `data/control/dossier_v3/accepted/` → `dossier_v3_canonical.inspect_accepted` (включая исходный Git manifest/candidate/receipt/store) → `scripts/site_v3_statistics.py`, считая текущий snapshot отдельно от подтверждённой истории.
- Общие Deep/история: `data/production/pre_ai/progressive_pass2_work.json#scope` → `scripts/build_site_status.py` → `data/production/site/current_status.json`. Полный scope может быть 708, даже если витрина содержит 100 офферов и старый `visual.processing_status` был построен по меньшему набору.
- Existing GitHub producer `.github/workflows/build-site-current-status.yml` → `.github/workflows/deploy-visual.yml` → read-only `web/data/status.json`. Проверено 2027-01-01 на `main@99522f0efb9aa54134395bcda98289139a03563e`: V3 issue и RESUME/JSONL batch writers сохраняют store/receipt через GITHUB_TOKEN, их push не будит Actions; требуется existing `workflow_run` successful main для `Durable nonblocking Dossier V3 issue transport and canonical intake` и `Dossier V3 local JSONL batch intake` (source repair, не live verification). Для Today см. `scripts/site_v3_statistics.py`: UTC receipt timestamp, distinct AppID across snapshots; current queue reclassifies only verified same-day fresh reuse without double-counting ready/remaining. Report: `reviews/worker_reports/dossier-site-today-statistics-20270101-01.md`.
- UI: `web/progressive-personalization-ui.js::selectStatisticsStatus` выбирает **один** согласованный источник текущих stage/history метрик, а `statisticsSections` отображает V3 как самостоятельную стадию без смешения V2/V3. `web/app.js::renderStatisticsView` не читает историю из старого visual, когда доступна проверенная текущая статистика. Fallback остаётся явно прошлым visual при отсутствии статуса.
- Регрессии: `scripts/test_site_v3_statistics.py`, `web/progressive-personalization-ui.test.js`, `validate-site-publication-resilience.yml`; никакого нового semantic/worker/scheduler/queue нет.

---


Практическая карта маршрутов проекта. Это быстрый индекс уже исследованных участков, чтобы будущий чат не восстанавливал структуру проекта заново.

## Как вести карту

- Не описывать весь проект заранее. Добавлять маршрут только тогда, когда он реально понадобился в текущей работе и был найден/проверен.
- Перед широким поиском по репозиторию сначала проверить, есть ли нужная тема здесь.
- Если маршрут есть, начинать с указанных точек входа, state/validation-файлов и workflow, а не перечитывать дерево репозитория и историю коммитов.
- Если во время задачи пришлось заметно разбираться, где находится нужная логика или кто ею владеет, найденный путь нужно сохранить или уточнить здесь до завершения подзадачи.
- Не дублировать здесь канонические business rules: при конфликте contract/policy имеет приоритет.

## Исторические Deep-разборы на карточках и в статистике (PR #224)

- Каноническая история: `scripts/progressive_deep_history.py::completed_versions/latest_completed`; источник — только принятые `data/cache/progressive_pass2_state.json` V1/V2/revision_history; строгое совпадение family_id + taste_subject_key + appid, история не является scoring authority.
- Producer projection: `scripts/progressive_personalization.py::build_state_index` → `game.deep_history` → `apply_state_fields` → `scripts/build_final_visual_payload.py` → visual `items`. `build_processing_status` → `processing_status.deep_*history/version*` (current/old/never partition and per-profile unique games); source-of-truth dates are null unless independently Git-attested.
- Источник даты изменения содержания профиля: `scripts/progressive_profile_content_dates.py` проверяет `PROGRESSIVE-PROFILE-PIN-V1` из generation, исходные байты + Git blob SHA + SHA256 в указанном commit и последнюю действительно меняющую blob правку по `gaming_taste_live.json` в `kentrap2011-hub/stopgame-ratings-data`; только read-only. Same-content новый commit не обновляет дату; недоказуемое = null.
- UI: `web/deep-history-ui.js` + `web/deep-history.css` в карточке (`web/index.html`/`web/app.js`); статистика — `web/progressive-personalization-ui.js::deepHistoryStatisticsSection`; для совпадения со снимком карточек при наличии V1 history contract статистика берётся из **visual** `processing_status`, а не более старого `status.json`.
- Тесты: `scripts/test_progressive_deep_versioned_history.py`, `scripts/test_progressive_profile_content_dates.py`, `web/deep-history-ui.test.js`, `web/progressive-personalization-ui.test.js`; GitHub CI PASS2/site publication + Deep mirror/feed. Worker-report: `reviews/worker_reports/deep-history-site-cards-stats-01.md`. Продакшен не затрагивается до merge/deploy; Scheduled Tasks, Fast, Dossier, Deep канонические state и ranking не изменяются.

---

## Исторический минимум SteamDB (KZ / KZT)

**Что ищем:** точный исторический минимум цены SteamDB для текущих primary offer keys.

**Последняя проверка:** 2026-08-31

**Канонический контракт:**
- `config/steamdb_lookup_contract.json`
- `config/steamdb_checkpoint_contract.json`
- ownership: `config/execution_ownership_contract.json`

**Быстрая точка входа:**
1. `data/cache/steamdb_runtime_work.json` — текущая GitHub-derived незакрытая работа.
2. При unresolved/retry проверять GitHub → external runtime → GitHub handoff; не искать исторические минимумы вручную в interactive chat.
3. После runtime submissions проверить ingest/completeness, validation/checkpoint и downstream.

**Маршрут данных:**
1. GitHub определяет true misses → `data/cache/steamdb_miss_manifest.json`.
2. Runtime state → `data/cache/steamdb_runtime_state.json`.
3. Незакрытая работа → `data/cache/steamdb_runtime_work.json`.
4. Внешний runtime-worker возвращает факты в `data/inbox/steamdb_runtime/*.json`.
5. GitHub ingest → `.github/workflows/ingest-steamdb-runtime-submissions.yml` + `scripts/ingest_steamdb_runtime_submissions.py`.
6. После полного resolution → `data/cache/steamdb_web_resolutions.json`.
7. Validation → `scripts/validate_steamdb_runtime_resolutions.py` → `data/cache/steamdb_lookup.validation.json`.
8. Checkpoint → `data/cache/steamdb_history.json`.
9. Downstream → `scripts/build_pre_ai_history_snapshot.py` → `data/production/pre_ai/history_snapshot.json`.

**Текущее состояние:** 9 ожидаемых ключей, 8 resolved, 1 unresolved retry — `App_901735`. Для него сохранены две transient ошибки `steamdb_runtime_disabled_error`; interactive chat не должен подменять runtime ручным lookup.

---

## Taste V3 / normalized factors

**Что ищем:** текущий semantic scope Taste V3, exact bindings, inbox submissions, canonical ingest и downstream propagation пяти нормализованных price-blind факторов.

**Последняя проверка:** 2026-08-31
**Проверенный recovery ref:** после commit `31a3f3e2b84185ab32cf0a4e5bbdf1776681331b`.

**Канонические контракты:**
- `config/taste_result_contract.json` — допустимый semantic result и exact binding requirements;
- `config/taste_cache_entry_contract.json` — canonical cache entry;
- `config/execution_ownership_contract.json` — GitHub владеет scope/queue/validation/persistence, scheduled ChatGPT только semantic data-plane;
- `config/daily_execution_contract.json` — один nightly production cycle, batch не является суточной квотой.

**Быстрая точка входа — читать в таком порядке:**
1. `data/production/pre_ai/chatgpt_payload.json` — количество текущей AI queue и canonical model/profile binding.
2. `data/production/pre_ai/taste_projection.json` — exact global binding, с которым обязан совпасть submission.
3. `data/production/pre_ai/chatgpt_taste_queue.jsonl` — открывать только конкретный key/строку, а не весь файл без необходимости.
4. `data/ai_inbox/taste/` — только список submission-файлов; полный большой JSON не читать, если достаточно metadata или точечного key.
5. `.github/workflows/ingest-taste-batch.yml` → `scripts/process_taste_inbox.py` → `scripts/ingest_taste_results.py` — единственный штатный ingest path.
6. После ingest проверять компактные `data/cache/taste_fit.entry_index.json`, `data/cache/taste_ingest_receipts/`, новый `chatgpt_payload.json` и только bounded downstream diagnostics.

**Критический recovery-инвариант:**
- submission с несовпадающим top-level `profile_blob_sha` / `taste_model_version` / `taste_semantics_sha256` / source binding нельзя «починить» простым переименованием полей;
- сначала доказать, что semantic worker действительно выполнил **тот же** канонический semantic contract. Без такого доказательства exact binding validator должен остаться fail-closed;
- механическое совпадение отдельных key/fingerprint/context не доказывает semantic equivalence всей оценки;
- не обходить `ingest_taste_results.py` и не писать результаты напрямую в canonical cache.

**Anti-stall / экономия контекста:**
- для состояния очереди не считать строки вручную: брать `ai_queue_count` из `chatgpt_payload.json`;
- для provenance сначала сравнить bindings одного submission с `taste_projection.json`, а не читать все 500 результатов;
- при failed ingest открыть один конкретный run → job → log; не polling и не repository-wide search;
- если требуется простая визуальная проверка существующей scheduled-задачи ChatGPT, сначала попросить пользователя открыть её настройки/текст prompt и прислать нужный фрагмент; не тратить контекст на обходные поиски, если пользователь может проверить это напрямую.

**Текущее recovery-состояние:**
- canonical pre-AI snapshot перед ingest: `ai_queue_count=634`;
- опубликовано пять файлов `data/ai_inbox/taste/2026-08-31T0630Z-001..005.json`, по 100 результатов каждый;
- все пять имеют одинаковую stale/noncanonical global binding: model `price_blind_taste_v3`, semantic digest `fc0e4846…`, source timestamp `2026-08-30T14:27:39Z`, тогда как текущая canonical projection использует `taste-v3` и другой semantic digest/source snapshot;
- в `001` дополнительно подтверждён typo `App_1261040.taste_fingerprint`: лишняя завершающая `a`;
- one-shot repair run `33372236792` корректно остановился fail-closed на global binding mismatch до commit/persistence; ошибочный helper затем удалён commit `31a3f3e2b84185ab32cf0a4e5bbdf1776681331b`;
- эти 500 результатов **не считать ingested/canonical** и не relabel-ить без проверки provenance существующего scheduled semantic worker;
- следующий шаг — проверить конфигурацию/инструкцию именно существующего scheduled worker и установить, почему он записал старую binding-метку. Если semantic contract реально был старым — результаты нужно переоценить штатным worker-ом; если contract был текущим, а ошибочна только serialization/binding metadata, эквивалентность нужно доказать до bounded migration.

---

## Финальная сортировка / прозрачный рейтинг 0–100

**Что ищем:** где формируется production ranking, из каких баллов он складывается и как локальная мобильная очередь может его отображать.

**Последняя проверка:** 2026-08-30
**Последний успешный production build:** GitHub Actions run `33325344781` (`Build daily visual payload`, run 64) — success.
**Последний успешный deploy:** run `33325360599` (`Deploy visual mailing`, run 100) — success.
**Production payload commit:** `491b1660dcca7a4b069978c29e9ff46e071252e2`.

**Сначала открыть:**
1. `config/final_ranking_policy.json` — канонический источник весов и production ranking contract.
2. `PROJECT_DECISIONS.md` → `RANK-001..RANK-011`, `UI-001`.
3. `scripts/priority_ranking.py` — config-driven scorer.
4. `scripts/validate_priority_ranking.py` — regression guard production ranking.
5. `web/app.js` — local queue/view overrides поверх готового payload.
6. ownership: `config/execution_ownership_contract.json`.

### Production ranking

**Канонический контракт:** `FINAL-PRIORITY-RANKING-V2`.

Production `priority_rank` строится только GitHub producer-ом и означает позицию в обычной Deep-first ленте:
1. `ranking_stage_asc` — `deep_fit → fast_fit → analysis_incomplete → not_analyzed`;
2. `stage_score_desc` — для Deep/Fast это видимый `total_score` 0–100, для unresolved/not-analyzed — существующий deterministic purchase-only score;
3. `title_asc` / ID — deterministic fallback.

Срочность находится вне 100 баллов, не меняет сам score и не входит в default production `priority_rank`. В явно выбранном режиме «Срочные» она применяется браузером только внутри опубликованного producer-owned `ranking_stage`.

`total_score = personal_score + purchase_score`:
- personal: максимум 60;
- purchase: максимум 40.

Personal:
- taste до 50;
- wishlist до +4;
- achievements до +3;
- duration до +3;
- risk до −12.

Purchase:
- `savings` до 20 — `max(0, original_price_rub - current_price_rub)`;
- current price до 12;
- history до 8.

`discount_percent` остаётся отображением/context и не даёт V2 score сам по себе.

### Локальные режимы очереди в UI

Production ranking **не меняется**. В `web/app.js` есть отдельный локальный view-mode:

- кнопка **`⏱ Срочные` выключена (default)** → локальная очередь следует готовому production `priority_rank`: `stage → stage score → title/id`;
- кнопка **`✓ Срочные` включена** → локальный view-mode: `stage → urgency → stage score → title/id`; срочность никогда не пересекает границу Deep/Fast/unresolved;
- выбранный режим хранится в localStorage как `state.settings.urgency_first`;
- `QUEUE_VERSION=7` сохраняет старые игровые записи и пересобирает очередь по текущему default;
- при переключении `buildQueue()` сохраняет текущую открытую игру, если она остаётся активной;
- UI не выводит semantic stage из истории или значков: default использует producer-owned `priority_rank`, а explicit urgency view — опубликованные `ranking_stage_rank`, `sale_expiry_urgency_rank` и stage score.

**Критически:** `manual_end_at` («Отложить игру») остаётся абсолютным локальным override в обоих режимах. `canonicalQueueIds()` сначала формирует automatic order, затем всегда отделяет manual items и ставит их после automatic items; manual items сохраняют порядок по времени отправки в конец.

**Уточнение 2026-12-02, branch `fix/site-deferred-feed-controls-20261202`, base `87517c051ae7d0ec348ac4c4ffb382cc3e62d754`:** `goToLast` меняет курсор без переупорядочивания, `restoreCurrentDeferred` / `resetAllDeferred` снимают только `manual_end_at`, после чего `buildQueue` использует текущий published rank (с выбранным urgency view). Reset требует подтверждения и охватывает также отсутствующие в текущем payload игры. История Deep остаётся в producer/storage и Statistics, не в карточке. Проверки: `web/progressive-personalization-ui.test.js`, `web/deferred-feed-mobile.test.js`, существующий `validate-browser-deep-feed-refresh.yml`.

`renderPriority()` учитывает локальный режим:
- без срочности показывает позицию в текущей очереди и явно пишет, что срочность сейчас не влияет на порядок;
- со срочностью может показывать canonical production comparison;
- у вручную отправленной в конец игры явно пишет про manual override.

### Taste precision

Большинство старых taste-cache записей пока имеют только `strong/moderate`, поэтому V2 использует явный fallback:
- strong → 42/50;
- moderate → 34/50;
- `score_precision=legacy_coarse_fit`.

Следующая отдельная ranking-задача в `BACKLOG.md` — детальные normalized price-blind taste factors 0..100.

### Production-путь

1. `.github/workflows/build-daily-visual-payload.yml` → `scripts/validate_priority_ranking.py`.
2. `scripts/build_final_visual_payload.py` — единственный final producer.
3. `scripts/priority_ranking.py::apply_final_priority_order()` считает score и production rank.
4. Итог → `data/production/visual/current.json`.
5. Full audit → `ranking_review.jsonl`.
6. Bounded diagnostics → `data/production/visual/ranking_lookup/<bucket>.json`.
7. `web/app.js` читает готовые поля и применяет только local queue/view overrides.

### Проверенный пример

**High On Life:** 62.5/100, production rank 220.
**Seraph's Last Stand:** 44.5/100, production rank 348.

High On Life выше по score благодаря wishlist, отсутствию серьёзного риска и большей реальной экономии. Seraph получает +12/12 за низкую текущую цену, но её экономия 17 ₽ даёт 0/20 и серьёзный риск даёт −10.

### Regression / invariants

Production validator проверяет:
- canonical Deep-first stage → stage score → title/id;
- explicit urgency view не пересекает ranking-stage boundary;
- 60 + 40 = 100;
- ruble savings вместо discount percentage;
- risk/wishlist/achievements/duration weights;
- `manual_end_at` UI invariant.

Для local UI режима обязательные implementation-инварианты:
- default `urgency_first=false`;
- off-mode следует готовому canonical `priority_rank`;
- on-mode применяет urgency только внутри producer-owned `ranking_stage`;
- mode входит в queue signature, поэтому переключение реально пересобирает очередь;
- manual items всегда добавляются после automatic items;
- `sendCurrentToEnd()` остаётся без изменения семантики.

**Открытые отдельные задачи:**
- детальный taste-factor migration;
- automatic Windows compatibility evidence-source;
- оставшиеся SteamDB retry (пользователь отложил).

---

## Inactive Lean Dossier canonical writer/store → Taste semantic input → normal Deep (2026-11-22)

- **Last code route check:** 2026-11-22, PR #471, source branch `fix/dossier-assembly-no-routine-discovery-20261119`, checked at `32d8a67968c8b481c490d00ff1fe46530a03d7b7`. **Draft, not merged, not activated.**
- **Format/owner authority:** `config/dossier_lean_canonical_dual_format_contract.json` — Lean writer, reader and Deep are all **false by default**. Existing GitHub source/writer permissions remain mandatory; legacy strict V2 format and old Deep binding unchanged.
- **Shared writer:** `scripts/taste_steam_review_dossier_buffered.py::_drain_notes_v2_individual` → strict legacy validator or Lean-specific `scripts/dossier_lean_canonical_dual.py::validate_writer_lean` and `lean_receipt_fields`; exact GitHub-controlled per-item receipt, atomic cache+receipt staging via existing `scripts/stage_taste_dossier_canonical_writer.sh`.
- **Canonical read/freshness:** `scripts/dossier_lean_canonical_dual.py::inspect_accepted_lean` checks committed exact cache+receipt, original frozen Research→Assembly Git lineage, edition/AppID/release-year, source freshness and separate quality+receipt binding; `versioned_dossier_state` is called from `scripts/taste_steam_review_dossier_buffered.py` cache reuse and `scripts/taste_steam_review_dossier_web.py` manifest + semantic input.
- **Deep:** `scripts/progressive_pass2.py::dossier_is_eligible`, `recompute_eligibility` and `_bound_dossier` use exact canonical Lean owner acceptance only when enabled, retain normalizer inputs `observations/conflicts` and original strict fallback; sandbox preview still separate.
- **Offline verification:** `scripts/test_dossier_lean_canonical_dual.py` uses the existing disposable Git fixture + real writer boundary, semantic reader, normal Deep work projection and score/negative normalizers. Run via PR-only `.github/workflows/validate-dossier-research-notes-v2.yml`. The synthetic Git test does not authenticate actual GitHub owner action.
- **No activation:** production acceptance, Deep semantics, migrations, scheduled tasks, live GitHub writer and source merge forbidden without separate owner decision and independent L3 on final CI HEAD.

---

## Taste Steam review dossier: non-blocking per-group progress and immutable recovery

**Что ищем:** как Scheduled ChatGPT публикует immutable predeclared 3-game candidates, а GitHub независимо классифицирует каждую группу как `pending`, `accepted` или `failed_or_invalid_pending_recovery` без head-of-line blocking.

**Последняя проверка:** 2026-09-27.

**Быстрая точка входа:**
1. `config/taste_steam_review_dossier_contract.json` — canonical GitHub-owned per-group progress/completeness contract; `checkpoint_size=3` остаётся transport/group boundary, не quota.
2. `scripts/taste_steam_review_dossier_group_progress.py` — canonical state transitions, counts, `next_pending_sequence`, normal-first-pass vs all-accepted semantics.
3. `scripts/taste_steam_review_dossier_buffered.py` + `scripts/taste_steam_review_dossier_strict.py` — strict independent validation/persistence; invalid transport quarantine affects only its exact group.
4. `scripts/taste_steam_review_dossier_worker_projection.py` — V2 compact index; worker resumes from GitHub-owned next pending group, not first historical failure.
5. `scripts/taste_steam_review_dossier_parallel_validation.py` — validation/recovery observability; not queue/progress authority.
6. `scripts/taste_steam_review_dossier_recovery.py` — separate GitHub-owned failed-group recovery after normal first pass; no automatic semantic retry.
7. Exact shared-writer inventory: `.github/workflows/build-pre-ai-store-snapshot.yml`, `.github/workflows/ingest-taste-steam-review-dossier-checkpoint.yml`, `.github/workflows/ingest-progressive-pass1.yml`, `.github/workflows/ingest-progressive-pass2.yml`, `.github/workflows/authorize-progressive-pass2-recovery.yml`; all use the single `taste-steam-review-dossier-canonical-writer` boundary and state-reconcile current Dossier inbox before dependent Deep projection/write.
8. `scripts/test_taste_dossier_canonical_writer_coalescing_liveness.py` — regression for cancelled/coalesced zero-job Dossier wake-up, exactly-once classification, idempotence and post-reconcile Deep visibility.
9. `scripts/stage_taste_dossier_canonical_writer.sh` — real ingest staging helper: mandatory canonical paths fail closed, optional `data/control` / `data/quarantine` / `data/audit` are staged independently, and `assert-clean` proves no tracked/untracked leftovers before rebase/push.
10. `scripts/test_taste_dossier_github_date_derivation.py` + `scripts/test_taste_dossier_ingest_atomic_staging.py` — focused DATE-01..10 and real Git staging/clean-worktree regressions.
11. `config/taste_steam_review_dossier_worker_prompt.md` — create-only semantic data-plane rules; worker supplies factual publication dates/null only, while GitHub derives temporal state.

**Runtime / recovery-инварианты:**
- create-only deterministic transport remains immutable and is not canonical acceptance;
- every present pending group is strict-validated independently; valid later groups may persist even when an earlier different group failed;
- invalid group is recorded `failed_or_invalid_pending_recovery`, moved out of normal forward progress and remains separately recoverable;
- missing pending group remains pending but does not prevent processing another present pending group;
- accepted and failed groups are excluded from normal first-pass traversal; future worker invocations start from `next_pending_sequence`;
- `normal_first_pass_complete=true` means no pending groups remain; `full_backlog_complete` retains the stricter legacy/all-accepted meaning and failures never count as accepted evidence;
- Scheduled ChatGPT cannot overwrite/rename/delete transport, own retry/completeness, or enable/disable/edit its own schedule;
- snapshot/plan/binding exactness, strict dossier semantics, story-DLC scope, Russian retrieval/provenance and stale-snapshot isolation remain fail-closed;
- current/historical temporal qualification uses GitHub-derived state from actual bound feedback-record publication dates; unknown date never qualifies as recent;
- failed-group audit/quarantine are canonical outputs and must be staged atomically with progress; no optional-path failure may hide another path, and the local canonical commit must leave a clean worktree before rebase/push;
- old snapshot artifacts never rebind to a new snapshot; same-snapshot descriptors stay immutable.
- Dossier wake-up events are advisory only: durable repository state is authoritative, so cancellation/coalescing of the original zero-job wake-up cannot strand a current candidate while another shared writer survives.


---

## Inactive asynchronous Dossier Research → Assembly → strict final group bridge

**Последняя проверка:** 2026-10-11, PR #188 (`implement/dossier-async-final-acceptance-integration-01`; synthetic Git-only; non-production).

**Быстрый маршрут:**
1. `config/dossier_two_stage_final_acceptance_bridge_contract.json` — live/canonical acceptance **disabled** (`active=false`, `authorized_for_canonical_ingest=false`), Research-year cross-PR joint retest still required.
2. `scripts/dossier_two_stage_final_acceptance.py::inspect_original_groups` — typed local chain dispositions and strict ready original ordered three-game group proof; frozen Assembly marker, original GitHub descriptor/index and Research+Assembly exact Git chain. `offline_existing_writer_handoff` rechecks original bytes at the writer boundary in a **marked disposable temp Git repo only**.
3. Existing `scripts/dossier_two_stage_async_buffer.py::inspect_buffered_assembly_candidate` — single-item Research→Assembly validation, never canonical acceptance.
4. Existing `scripts/taste_steam_review_dossier_buffered.py::validate_buffer_artifact` and `drain_buffered_groups` — only strict three-game group validator/final canonical writer (reused, not duplicated).
5. Shared GitHub lock is still `taste-steam-review-dossier-canonical-writer` (`cancel-in-progress: false`); actual production transaction still belongs to `.github/workflows/ingest-taste-steam-review-dossier-checkpoint.yml` + `scripts/stage_taste_dossier_canonical_writer.sh`. **No new live event hook**.
6. Isolated proof `scripts/test_dossier_two_stage_final_acceptance.py`; PR-only `.github/workflows/validate-dossier-async-final-acceptance-integration.yml`; worker report `reviews/worker_reports/dossier-async-github-final-acceptance-integration-01.md`.

**Gate:** this adapter cannot run on main/production; Research conflicting original-work-year XFAIL in separate ЧАТ 1 PR must be genuinely fixed and jointly retested, followed by real-evidence parity, shadow and separately authorized cutover inside the *existing* writer lock. Failed game may defer its **own** original group, never independent group or semantic sibling.

---

## Progressive Fast / Dossier / Deep: stage architecture and Deep recomputation boundary

**Что ищем:** canonical Fast/Dossier/Deep semantics, effective-result precedence, Deep first-pass/recovery ownership and the reusable GitHub recomputation hooks.

**Последняя проверка:** 2026-09-27.

**Быстрая точка входа:**
1. `config/progressive_personalization_contract.json` — canonical three-stage model, effective-result precedence, explicit UI stage states and statistics-page metric contract.
2. `config/progressive_pass1_contract.json` — PASS 1 as provisional user-facing `Быстрый разбор`; no Dossier requirement and no Fast prerequisite for Deep.
3. `config/progressive_pass2_contract.json` — technical PASS 2 as eventual authoritative `Глубокий разбор`, all-current-game coverage target, one normal first pass plus separate GitHub-owned recovery authorization model; production-active under current `FAST-DOSSIER-DEEP-V1` contracts.
4. `config/taste_steam_review_dossier_contract.json` — independent neutral Dossier acceptance/recovery truth; buffered/failed candidates never count as accepted Deep evidence.
5. `config/execution_ownership_contract.json` — GitHub owns Deep scope/order/first-pass/recovery/completeness; under the current production-active architecture Scheduled ChatGPT is only the bounded Deep semantic data plane, while scheduler configuration remains outside repository-owned execution.
6. `scripts/progressive_pass2.py::recompute_eligibility` + `scripts/build_progressive_pass2_work.py` — runtime-adapted `FAST-DOSSIER-DEEP-V1` recomputation: all-current Deep first-pass scope, no Fast prerequisite, explicit authoritative-completion exclusion and separate GitHub-authorized recovery.
7. Recompute hooks exist after canonical Dossier persistence, Fast/PASS 1 persistence, daily/current generation-work-binding-freshness preparation, Deep/PASS 2 persistence, and explicit Deep recovery authorization.
8. Those writers remain inside `taste-steam-review-dossier-canonical-writer` with `cancel-in-progress:false`; do not split them into unsynchronized authority domains.
9. `PROJECT_DECISIONS.md#PPD-004` — rationale for Fast/Dossier/Deep independence, Deep precedence, all-game coverage and non-blocking recovery.
10. `PROJECT_DECISIONS.md#PPD-006` + `#PPD-007` + `#PPD-008` — V2 creates one nonce-only marker first; the marker commit's actual Git parent is the GitHub-selected immutable Deep authority, then the worker freezes the exact PASS 2 contract/work/profile/Dossier/recovery view from that parent; a durable confirmed GitHub receipt remains mandatory before first semantic transport.
11. `config/progressive_pass2_worker_prompt.md` + `scripts/test_progressive_async_traversal.py` — bounded worker timing and regressions for delayed/missing/rejected confirmation, authority equality, no pre-confirmation publication and continued sibling traversal.
12. Dossier statistics source: `data/production/pre_ai/taste_steam_review_dossier_work.json` → `scripts/progressive_personalization.py::_dossier_processing_metrics()` → `processing_status` in `data/production/visual/current.json`; browser only renders that prepared block.
13. Dossier progress activation: successful `Ingest Steam review dossier checkpoint` completion is an upstream `workflow_run` trigger for `.github/workflows/build-daily-visual-payload.yml`, parallel to Fast/Deep ingest triggers; no second scheduler is used.
14. Visual freshness binds the published statistics to `source_taste_steam_review_dossier_work_blob_sha`; `scripts/progressive_visual_activation_routing.py` forces a full Progressive rebuild on Dossier-manifest drift instead of allowing a bounded commercial/giveaway refresh to preserve stale counts.
15. Publication remains `.github/workflows/build-daily-visual-payload.yml` → `scripts/build_final_visual_payload.py` → `data/production/visual/current.json` → `.github/workflows/deploy-visual.yml` → `web/data/current.json`.
   - full-build persistence: `scripts/site_snapshot_publication.py` replays only validated owned outputs on latest main, preserving immutable snapshot ancestry and rejecting competing published output writes. Material guard verifies the original build tree; `scripts/visual_freshness_receipt.py` verifies snapshot and exact canonical/staged visual before deploy. Independent status uses the same snapshot policy; `stage_site_optional_sections.py` validates frozen status against its original committed inputs if later sources advanced.
**Deep versioned-history producer (2026-10-13; branch `implement/deep-versioned-history-first-core-01`, checked against `540eb303`):** `scripts/progressive_deep_history.py` preserves exact completed Deep snapshots across per-family semantic-generation replacement, legacy revision history and incomplete attempts; `scripts/progressive_pass2.py::process_result_documents`/`process_terminal_execution_documents` are the only ingests updating the additive `completed_versions` field. `scripts/build_progressive_pass2_work.py::order_normal_items` orders never completed first and previously completed by oldest last successful UTC date, never by latest attempt. `scripts/progressive_personalization.py::build_state_index` and `build_processing_status` project history+freshness and unique per-profile counts; stale history is not scoring authority. Profile source commit date is null unless trusted provenance exists; `resolved_commit_sha` alone is NOT a timestamp. Tests: `scripts/test_progressive_deep_versioned_history.py`, `scripts/test_semantic_queue_priority.py`, existing PASS 2 core and site resilience CI. Website rendering intentionally deferred.\n\n16. Positive card explanation path: current exact-compatible semantic entry (`Deep > Fast > reusable cache`) is selected in `scripts/progressive_personalization.py`; authoritative Deep entries are materialized by `scripts/progressive_pass2.py::semantic_taste_entry()` with accepted-state identity and `positive_evidence`.
17. User-facing `Почему может зайти` is rendered only through `scripts/card_explanation_policy.py::positive_reasons()`; both `scripts/build_visual_feed_v2.py` and the final canonical `scripts/build_final_visual_payload.py` use that shared fail-closed policy. Deep positives carry `positive_evidence_binding` into `why_fit_provenance.semantic_binding`; stale/unbound Deep is excluded earlier by exact binding matching.
18. Explanation acceptance guard: `scripts/test_card_explanation_policy.py` is exercised from the PASS 2 core regression, and `scripts/validate_card_explanations.py` rejects ungrounded visible positives and, for Deep cards, missing/mismatched accepted-state provenance.
19. Balanced Deep negative path: `PROJECT_DECISIONS.md#PPD-009` + `config/progressive_pass2_result_schema.json` require every new completed Deep result to evaluate the exact accepted Dossier negative/mixed observations and conflicts. `scripts/progressive_pass2.py` validates exact Dossier refs and preserves historical missing fields as `legacy_not_evaluated`; `scripts/refine_visual_ranking.py` sends only explicit `confirmed_personal_risk` findings through existing risk codes/policy, while `scripts/card_explanation_policy.py::deep_cautions()` and `scripts/build_final_visual_payload.py` expose grounded display-only cautions without a new penalty. `scripts/test_deep_balanced_negative_assessment.py` is the bounded Jedi transport/projection regression; it is not production semantic truth for any specific Jedi finding.
20. Dossier/Deep year-kind compatibility: `PROJECT_DECISIONS.md#PPD-011` + `config/dossier_deep_identity_compatibility_contract.json` define Dossier `game_identity.release_year` as original/work identity evidence and Progressive semantic-input year as Steam/storefront context. `scripts/progressive_pass2.py::dossier_is_eligible` keeps exact AppID/title/resolved/current-binding/freshness fail-closed while forbidding cross-kind year equality as a hard gate; `scripts/test_dossier_deep_release_year_identity_compatibility.py` enumerates the eight historical false rejects and wrong-product regressions.
21. Profile semantic identity stability: `PROJECT_DECISIONS.md#PPD-012` separates content-based `profile_semantic_sha256` from exact immutable `PROGRESSIVE-PROFILE-PIN-V1` execution provenance. `scripts/progressive_pass1.py` derives global/item semantic identity from profile blob/content plus model/semantics/context, while `historical_semantic_equivalence()` may keep an immutable accepted Fast/Deep result current only after its exact `work_authority_commit` manifest proves identical profile content and semantic/item bindings. Exact worker transport still echoes the current prepared provenance pin; missing or inconsistent historical proof fails closed. `scripts/test_progressive_profile_semantic_identity_stability.py` covers commit-only churn, real invalidators, exact transport provenance, PPD-010 reconciliation and no re-emission.


**Bundle / 429 continuation after PR #148:**
- normal main run `37345668260` completed games (`63,645`, 637 pages, ~1573s) and DLC (`34,342`, 344 pages, ~822s), then timed out inside standalone `category1=996` at `48,000 / ~105,326` rows; Reviews had not started;
- by timeout Search logged 192 HTTP 429 responses and 2160s accumulated backoff; the stable pattern was four 429s (`3/6/12/24s`) about every 30 successful 100-row pages;
- bounded PR #151 evidence proved standalone `category1=996` is not bundle-only: it matched the no-category broad scope at ~105.3k rows and sampled overwhelmingly ordinary `App_` rows, including DLC/soundtracks/extras;
- a representative purchasable package, `Sub_76471` / “Daedalic - Gigantic Bundle”, was returned under `category1=998` as well as `996`; therefore package opportunity semantics are preserved inside the games traversal and the redundant standalone 996 crawl is removed;
- `category1=998,996` had the same total as games-only and `21,996` the same total as DLC-only in bounded controls, reinforcing that 996 is additive rather than an exclusive bundle class;
- live pacing probe: 0.5s cadence produced 14×429 in 35 requests (first at request 22 in that shared rate window); after cooldown, 1.8s produced 35/35 HTTP 200 with no 429; `Retry-After` was absent. Production Search pacing is therefore 1.8s while the existing explicit retry ladder remains unchanged.

**Инварианты:** Deep eligibility never requires prior Fast/PASS 1 attempt or Fast `analysis_incomplete`; the V2 marker contains no worker-chosen authority and its actual Git parent is the frozen invocation authority; the worker reads/fixes all PASS 2 work/profile/Dossier/recovery inputs only from that parent; a write before the marker is part of that view, while later parallel `main` movement belongs to the next invocation and does not invalidate the current one; no Deep result/terminal receipt may be published until GitHub durably confirms the same marker-parent authority and lineage; missing/rejected/mismatched confirmation consumes no attempt and publishes nothing; exact-compatible canonically accepted Dossier remains the evidence gate; completed authoritative Deep suppresses future Fast for the same current identity while Fast success never suppresses Deep; Deep incomplete/error does not erase a valid Fast provisional result; unresolved consumed Deep becomes recovery-owned and can return only through a fresh concrete GitHub-owned recovery authorization; normal Deep first-pass completeness and eventual all-authoritative completeness are separate; no blind retry loop or hidden recovery quota; Deep semantic execution remains forbidden while active flags are false.


## Russian game descriptions — direct Steam source to publication

Use this route for Russian-description resolution, translation observability, or publication diagnostics.

1. GitHub-owned pre-AI scope: `scripts/build_russian_description_translation_queue.py` calls `scripts/russian_description_translation_runtime.py`.
2. Direct Russian precedence inside that runtime:
   - exact-app `IStoreBrowseService/GetItems(language=russian)`;
   - if that is not `good_ru`, exact-app official Steam `/api/appdetails?cc=kz&l=russian`;
   - a `good_ru` appdetails description remains a direct Russian source;
   - if StoreBrowse has no already-translatable source and exact-app appdetails contains meaningful `non_ru` / `weak_ru` text, preserve that exact text and app provenance only as the existing translation/rewrite source; it is not publishable Russian;
   - only an exact-bound accepted translation/cache entry can then turn that unresolved source into `ready_ru`.
3. Canonical unresolved/observability state: `data/production/pre_ai/chatgpt_ru_description_queue.jsonl` and `chatgpt_ru_description_status.json`; accepted semantic translations persist only through `data/cache/russian_description_translations.json`; exact current item-level translation-quality failures persist separately in `data/cache/russian_description_translation_diagnostics.json`.
   - submission/container corruption, duplicate identities and stale/wrong AppID/hash/source-version bindings remain fail-closed before persistence;
   - after those exact-safety checks pass, a translated item that fails `good_ru` is not cached: only that exact request enters GitHub-owned translation diagnostics while safe valid siblings remain persistable;
   - an active exact diagnostic request is excluded from the normal translation queue and is never an automatic translation retry; a source-binding/request-id change cannot inherit the stale diagnostic, direct `ready_ru` makes it non-current, and only explicit GitHub-owned resolution may return the exact unchanged request to normal work;
   - `untranslated_game_count` is the current producer-owned count of scope records without valid `ready_ru`;
   - `translation_diagnostic_count` is the current producer-owned count of unresolved exact requests isolated from normal translation work for diagnosis;
   - `last_translation_attempt_at_utc` advances on a current exact-bound attempt/check, including a zero-queue check;
   - `last_successful_translation_at_utc` advances on at least one accepted exact-bound sibling translation or a zero-queue successful check; quarantining an item alone never manufactures translation success;
   - a valid exact-bound worker error advances attempt only; invalid/stale/wrong-AppID transport remains rejected and does not create success.
4. Visual producer: `scripts/build_visual_feed_v2.py` resolves card descriptions; `scripts/progressive_personalization.py::_translation_processing_metrics` projects translation observability into `processing_status`; `scripts/build_final_visual_payload.py` binds the final payload to the translation-status/contract blobs.
5. `scripts/validate_russian_descriptions.py` remains strict by default, but the normal build/deploy workflows call its explicit `--allow-untranslated` diagnostic mode. Missing translations therefore remain visible/unresolved facts but do not alone block replacing or deploying the visual payload.
6. Statistics route: producer-owned `processing_status` -> `web/progressive-personalization-ui.js::statisticsSections` -> dedicated `Переводы описаний` block, including `На диагностике перевода`. The browser formats only the prepared counts/timestamps and does not infer them.
7. Explicit manual one-shot semantic worker: a fresh user-launched chat reads `config/russian_description_manual_semantic_worker_prompt.md`. It may consume only the exact current normal GitHub queue in order and create only result transport under `data/ai_inbox/russian_descriptions/*.json`; diagnostic items are intentionally absent and must never be reconstructed/retried by the worker. GitHub ingest remains the sole validator/cache/diagnostic/timestamp/completeness owner. Empty normal queue is recorded by a zero-result submission that GitHub validates against the current queue. No Scheduled Task is created or modified.
8. Publication chain remains `.github/workflows/build-daily-visual-payload.yml` -> `data/production/visual/current.json` -> `.github/workflows/deploy-visual.yml` -> `web/data/current.json`.

The browser does not fetch or repair descriptions. Ordinary interactive developer/operator chat does not translate production rows or populate the translation cache manually. Only the explicitly user-launched canonical one-shot semantic-worker role may translate current prepared requests, and it still cannot write canonical cache/state directly. Translation acceptance remains fail-closed even though publication is nonblocking for unresolved descriptions.

## Legacy Deep full reanalysis migration

Use this route only for the finite PPD-010 migration `deep-legacy-full-reanalysis-with-preserved-positives-01`.

- Decision: `PROJECT_DECISIONS.md#PPD-010`.
- Frozen finite scope/evidence authority: `data/control/progressive_pass2_legacy_full_reanalysis_manifest.json`.
- Runtime contract: `config/progressive_pass2_contract.json#legacy_full_reanalysis`.
- Semantic worker: existing `config/progressive_pass2_worker_prompt.md`; there is no migration-specific worker or Scheduled Task.
- Prepared work projection: `scripts/build_progressive_pass2_work.py` -> `data/production/pre_ai/progressive_pass2_work.json`, work mode `legacy_full_reanalysis`.
- Exact evidence gate: `scripts/progressive_pass2.py::validate_run_start_authority` uses the migration authority Dossier bytes and frozen time while preserving the ordinary V2 run-start publication guard.
- Result validation/history: `scripts/progressive_pass2.py::normalize_result`, `_attempt_authorization_status`, `_apply_attempt`; prior authoritative Deep revision is archived under `revision_history`, incomplete migration leaves it current.
- Ingest: `scripts/ingest_progressive_pass2.py::resolve_candidate_authority`; migration requires exact confirmed run-start authority and never falls back to mutable current Dossier bytes.
- Observability: `scripts/progressive_pass2.py::legacy_reanalysis_work_and_metrics` -> PASS 2 work scope -> `scripts/progressive_personalization.py` producer status.
- Regression: `scripts/test_deep_legacy_full_reanalysis.py`.
- Dossier remains in the existing shared canonical-writer domain and continues independently. Scheduled Task configuration is unchanged.

Rediscovery invariant: never regenerate migration membership from later legacy state. The committed manifest is the complete one-off target set.

Currentness invariant after PPD-012:
- the finite PPD-010 manifest is immutable historical membership, not permanent membership in today's commercial/Progressive scope;
- first determine whether a target exists in the current GitHub-owned Progressive scope;
- only a target that is currently in scope must have a current binding; a missing binding for such an in-scope target remains a regression;
- an out-of-scope target keeps its immutable accepted Deep history but has no current binding/result selection until it re-enters current scope;
- when it re-enters, PPD-012 historical semantic-equivalence must prove the current semantic identity before the old revision can be selected current; a real profile/model/semantics/item-context change remains stale and may establish ordinary new work rather than replaying PPD-010;
- regression coverage: `scripts/test_progressive_profile_semantic_identity_stability.py` classifies every frozen migration target individually as current+equivalent, current+stale, or outside current scope.

## Production workflow_run authority / PR isolation

**Что ищем:** почему validation-run или другой upstream GitHub Actions run может/не может запустить downstream, который пишет canonical production state в `main`.

**Последняя проверка:** 2026-10-03.

**Быстрая точка входа:**
1. `.github/workflows/steam-test.yml` — `Steam KZ production shortlist`: PR запускает только `regression`; production `collect` исключает `pull_request`.
2. `.github/workflows/build-mailing-feed.yml` — первый production-mutating downstream после shortlist.
3. `.github/workflows/build-feed-ingest-validation.yml` и `.github/workflows/build-pre-ai-store-snapshot.yml` — mailing successors.
4. `.github/workflows/build-daily-visual-payload.yml` — visual producer; все jobs, которые могут push в `main`, обязаны применять production-source guard.
5. `.github/workflows/deploy-visual.yml` — read-only checkout / Pages publication; workflow-run trigger уже требует successful `main`.
6. SteamDB workflow-run chain: `checkpoint-steamdb-history.yml` → `build-steamdb-cache-classification.yml` → `export-steamdb-miss-manifest.yml` → `ingest-steamdb-runtime-submissions.yml`.
7. `scripts/test_workflow_run_production_authority.py` — каноническая regression/audit поверхность для mutating `workflow_run` jobs; вызывается из `validate-execution-ownership.yml`.

**Инвариант:** имя upstream workflow и `conclusion == success` сами по себе не дают production authority. Для `workflow_run` job, способного записать canonical repository state, текущая минимальная authority — successful run с `head_branch == main`; direct `workflow_dispatch` / `push` / schedule поведение остаётся отдельным существующим entrypoint. PR-only run с feature head branch обязан skip mutating job.


## Steam KZ discovery — bounded paid source scope

**Что ищем:** где задаётся и выполняется current paid Steam KZ discovery scope до Reviews API, как доказать KZ price bound и где смотреть funnel.

**Последняя проверка:** 2026-10-05.  
**Implementation refs:** PR #146 (base implementation) + PR #147 (live maxprice validation correction) + PR #148 (runtime observability / 100-row pagination continuation) + PR #151 (bundle-scope / rate-limit correction).

**Канонические правила:**
1. `config/mailing_policy.json#paid_discovery` — canonical games/Sub-only traversal (`category1=998`) without standalone DLC until owned-game search, `discount >= 50%`, `price <= 4500 KZT`, no raw top-N, separate free/giveaway lane. Independent package/bundle `Sub_` identities are preserved from the games partition; `category1=21` and standalone `category1=996` traversals are forbidden.
2. `config/execution_ownership_contract.json` — GitHub owns discovery scope, completeness, persistence and orchestration.
3. `config/daily_execution_contract.json` — discovery remains inside the existing GitHub-owned daily production cycle.

**PR #311 implementation continuation (2026-10-26, draft/unmerged):** `scripts/steam_targeted_paid_lanes.py` derives DLC only from review-approved base AppIDs through verified KZ appdetails and independent KZ current-sale Sub_ candidates; `scripts/steam_partial_publish_runner.py` owns all collection, with one games/Sub_ category1=998 traversal. `scripts/build_fixed_package_purchase_options.py` also enumerates current Sub_ from the mailing feed without requiring member games to be on sale; member fit remains semantic, never inferred. `config/progressive_pass2_work_order_policy.json` orders normal Deep work without reducing scope, `scripts/build_final_visual_payload.py` applies post-ranking paid top-100 and source-bound funnel counters. Tests: `scripts/test_steam_targeted_paid_lanes.py`, `scripts/test_visible_paid_offer_limit.py`, `scripts/test_semantic_queue_priority.py`. Existing `steam-test.yml` PR suite does not perform live collect; a normal main run remains an explicit acceptance gate. Do not reintroduce global category1=21 or 996. 

**Standalone DLC disabled for current paid scope (2026-11-09; source PR #428, pending activation):** user's new product decision supersedes broad DLC lookup from earlier scope tasks until owned Steam games are available. Canonical new contract `game_and_independent_sub_without_standalone_dlc_v1` in `config/mailing_policy.json`; `steam_production.py` enforces binding; `steam_partial_publish_runner.py` calls `steam_targeted_paid_lanes.current_standalone_dlc_offers()` (zero appdetails network) but keeps `Sub_` package handling unchanged. Legacy `discover_dlc_for_bases` stays only for bounded regression/future owned-game feature. CI `scripts/test_steam_targeted_paid_lanes.py`, `scripts/validate_mailing_policy.py`; real source/mailing baseline 2026-11-09 complete 907 with 528 standalone DLC, replay test PR #427 proved 365 games +14 Sub retained, 368 family-eligible before runtime cutover. Commit/PR validation does not establish production deployment; changes to `scripts/steam_partial_publish_runner.py` or `config/mailing_policy.json` on `main` trigger a new full collector through existing `steam-test.yml` push path, so do not merge under a no-extra-collector-run constraint without explicitly evaluating that trigger.

**Targeted DLC identity failure repair (2026-11-03; main source `cc04dab`, PR #388):** `scripts/steam_targeted_paid_lanes.py::discover_dlc_for_bases` incorrectly equated duplicate valid parent-list AppIDs with invalid identities; the 2026-11-01 `steam-test.yml` main run `41362591621` aborted for base 239140 without logging the raw values, so exact live failure class is unknown. PR #388 normalizes only positive canonical AppID set membership, leaves malformed/contradictory relationships fail-closed; tests `scripts/test_steam_targeted_paid_lanes.py`, existing PR-only `steam-test.yml` regression. Neither targeted source file is in `steam-test.yml` main-push trigger paths, so only existing main schedule (20:10 UTC) can confirm fresh collector+Dossier production after Director QA/merge. No manual index edit or forced run.

**Targeted appdetails 429 bounded recovery (2026-11-04; source PR #392):** `scripts/steam_targeted_paid_lanes.py::get_appdetails` retains exact `cc=kz/l=english` and existing three-thread shared pacing; per-AppID 429 retries max four total attempts, 120-second retry/pacing deadline, shared cooldown with capped trusted `Retry-After` or fallback 5/15/30s. Persistent 429/5xx/network/invalid identity remain fail-closed with no paid/Dossier partial publication. Test entry: `scripts/test_steam_targeted_paid_lanes.py` (10/10 on PR-only `steam-test.yml`, run `41849535988`, implementation ref `3900eab`). PR-only collect is skipped; an actual normal main run after Director merge is the required live acceptance, no new workflow/scheduler.\n\n**Post-merge family binding fix (2026-10-28; base `fcbbec1eacdc`):** `scripts/legacy_offer_scope.py` scopes legacy historical taste includes to exact current mailing keys, carries a complete out-of-feed receipt through `build-content-metadata.yml` and `build-content-eligibility-validation.yml`, and rejects stale feed/eligibility/metadata binding at `build-offer-family-resolution.yml`. Test: `scripts/test_legacy_offer_scope.py` in PR-only `steam-test.yml`. Historical verdicts are not discarded; no synthetic purchase price.
**Storefront appdetails rolling-window cap (2026-11-04; proposed source PR #397):** `scripts/steam_targeted_paid_lanes.py::_SharedAppdetailsPacer` now admits at most 180 physical starts in each process-local rolling 300s interval, covering parent GETs, distinct DLC child GETs and every 429 retry; FIFO condition guards the three workers. `APPDETAILS_MAX_WAIT_SECONDS=120` is cumulative *own 429 cooldown*; planned quota-slot waits use a separate finite `APPDETAILS_MAX_TOTAL_SECONDS=900` deadline, with original four attempts and strict fail-closed intact. Deterministic proof in `scripts/test_steam_targeted_paid_lanes.py`; calculations, confidence boundary and required main live gate in `reviews/worker_reports/steam-store-appdetails-sliding-window-429-guard-01.md`. PR-only `steam-test.yml` regression does not run live collect; neither modified targeted file triggers main push collect, so post-Director acceptance needs an existing normal main workflow run. 60min job and 50min freshness capacity depend on unknown distinct DLC count; do not claim recovery without full live completion.

**Current route check (2026-12-18, main `5e824be433ecb7361672893eef362ccd6ab599ce`):** collector workflow is `.github/workflows/steam-collector.yml`; older `steam-test.yml` references above are historical. The daily admission guard checks the current manifest before network; no automatic retry after failed collection is authorized by `config/daily_execution_contract.json`.

**Быстрая точка входа:**
1. `scripts/steam_partial_publish_runner.py` — production collector owner; validates the exact live KZ `maxprice=4500` filter with capped-vs-uncapped controls, traverses explicit partitions, deterministic App/Sub dedupe, early paid gate, review enrichment and funnel publication.
2. `scripts/steam_production.py` — shared Steam Search parsing/rules and policy-derived paid gate.
3. `.github/workflows/steam-collector.yml` — PR runs deterministic regression only; `workflow_dispatch` on `main` runs the 60-minute production `collect`. External cron-job.org normally dispatches at 00:10 Europe/Samara; no main-push collection trigger.
4. `scripts/test_steam_discovery_scope_reduction.py` — deterministic regression for partitions, dedupe, 50%/4500, non-monotonic Steam price ordering, fail-closed source-bound validation, giveaway separation, ownership and no Catalyst special case.
5. `data/production/manifest.json` and `data/production/shortlist/index.json` — after a successful main production run, read `search_partitions`, `source_price_bound_validation`, `filtering_funnel`, request/review counts and source completeness.

**Live evidence / correction:**
- PR #146 merged as `fb21b704ac36f56d40bdc6a00175864538dbcee7`; first normal acceptance run `37319401442` failed only because the old proof required strict `Price_ASC` monotonicity.
- bounded PR #147 probe run `37334852442` showed exact `cc=kz&maxprice=4500` is active: games `total_count=63681` under `Price_ASC`, `Price_DESC` and `Name_ASC`; capped `Price_DESC` sampled maximum exactly `4500 KZT`.
- the same bounded probe showed arbitrary low `maxprice` values are not safe substitutes: values 10/20/50/100/1000 behaved as ignored/unbounded controls (`total_count=65097`, sampled prices up to `74400 KZT`). Therefore production trusts only the exact current policy value after live control validation; it does not infer general numeric semantics.
- the corrected proof does **not** use `Price_ASC` positional early stop. It checks every paid partition's capped `Price_DESC` sample for no over-cap row, requires the games capped total to be sort-invariant, and requires an otherwise-identical uncapped games control to have both a larger total and an over-cap KZT row.

**Live runtime continuation after PR #147:**
- normal main run `37335826933` completed games traversal at ~63,689 rows / 41,654 locally eligible rows, then reached only `13,700 / ~34,356` DLC rows before the existing 60-minute job timeout; bundles never started;
- the same run logged 204 HTTP 429 responses, with repeated `3/6/12/24s` backoff; Search traversal, not Reviews enrichment, consumed the acceptance window;
- bounded PR #148 probes proved tested minimum-discount query parameters are ignored, so the local `>=50%` gate remains authoritative;
- bounded live pagination proved Steam returns complete non-overlapping 100-row pages for `start=0` and `start=100`, while larger requested counts are capped at 100; canonical `PAGE_SIZE=100` is therefore the largest live-proven semantics-preserving request reduction;
- PR #148 adds unbuffered `[steam-progress]` heartbeats/stages plus Search/Reviews request, retry, 429, backoff and stage-timing metrics so the next main run is diagnosable while it is running.

**Инварианты:**
- production never trusts `maxprice=4500` only because the query string exists; the bounded capped-vs-uncapped KZ control must pass first;
- `Price_ASC` global monotonicity is explicitly **not** required and is not a completeness authority;
- source-side minimum-discount parameter is not assumed; parsed-row gate `>=50%` remains authoritative before Reviews API;
- paid traversals use `hidef2p`, but free/giveaway remains a separate existing lane;
- standalone `category1=996` must not be reintroduced as a bundle partition unless new bounded live evidence proves exclusive bundle semantics;
- no raw top-N, second collector/scheduler, ChatGPT-owned loop or Catalyst special case;
- live acceptance is an ordinary GitHub-owned `Steam KZ production shortlist` run on `main`; PR `collect` remains intentionally disabled.

## Deep two-stage frozen architecture: Stage 1 -> Stage 2 -> ranking

**Что ищем:** target architecture and exact parallel implementation interfaces for replacing Fast/current monolithic Deep with independent Deep analysis and comparative calibration.

**Последняя проверка:** 2026-10-06.  
**Проверенный ref:** branch `feature/deep-two-stage-architecture-freeze-01` before production cutover.

**Быстрая точка входа:**
1. `config/deep_two_stage_architecture_contract.json` — pipeline, 56+4+40 scoring split, ownership, precision and activation gates.
2. `config/deep_stage1_contract.json` + `config/deep_stage1_result_schema.json` — independent per-game analysis interface and dynamic point-breakdown semantics.
3. `config/deep_stage2_contract.json` + `config/deep_stage2_result_schema.json` — GitHub-selected anchor-window comparative calibration interface and strict-order output.
4. `config/deep_two_stage_site_projection_contract.json` — compact card/detail/Statistics producer fields and section order.
5. `config/deep_two_stage_migration_contract.json` — legacy Dossier/Deep reuse classification, old arithmetic retirement and no-mixed-authority boundary.
6. `config/deep_two_stage_dependency_map.json` — which four implementation tasks may proceed in parallel and which shared files they may not redefine.
7. `PROJECT_DECISIONS.md#PPD-013` — rationale and activation boundary.
8. `scripts/test_deep_two_stage_architecture_freeze.py` — bounded invariant regression proving the frozen target is non-active and current production remains unchanged.

**Критические инварианты:**
- Stage 1 and Stage 2 are different semantic workers with different manifests/results/state.
- Stage 1 never sees ranking neighbors; Stage 2 never researches or invents facts.
- Stage-2 semantic comparison is not itself canonical numeric placement; GitHub inserts/re-spaces locally.
- active calibrated fit scores are strictly monotonic/unique and displayed to two decimals.
- Wishlist remains deterministic +4; purchase remains deterministic /40.
- old achievements/duration/risk arithmetic cannot survive as independent post-Deep adjustments after cutover.
- current `FAST-DOSSIER-DEEP-V1` remains production authority until the integration task performs coherent cutover.
- no Scheduled Task change is part of the freeze.

**Stage-2 implementation path (non-active, 2026-10-07):**
- `scripts/deep_stage2.py` — frozen Stage-1/Stage-2 binding validation, exact neighbor-comparison validation, GitHub-owned unique two-decimal placement and smallest local one-cent re-spacing;
- `scripts/build_deep_stage2_work.py` — consumes only explicit accepted Stage-1 result references/profile pins and current calibrated Stage-2 state; never infers acceptance from inbox artifacts and never auto-retries diagnostics;
- `scripts/ingest_deep_stage2.py` — strict exact-path ingest, create-only accepted-result/receipt persistence and idempotent replay;
- `config/deep_stage2_manual_worker_prompt.md` — manual semantic data-plane prompt; implementation presence is not launch authority;
- `data/production/pre_ai/deep_stage2_work.json` + `data/cache/deep_stage2_state.json` — non-active manifest/state surfaces;
- `.github/workflows/validate-deep-stage2-calibration.yml` + `scripts/test_deep_stage2_calibration.py` — bounded compile/frozen-interface/runtime regression.
- Stage-2 bootstrap anchors are intentionally not invented: the frozen contract requires already-calibrated anchors, so seed/migration activation remains an integration/cutover responsibility.
- No mutating production ingest workflow is activated by this implementation task; the ingest script exists for later canonical integration wiring.




---

## Site publication resilience / current Statistics / local quarantine

**Что ищем:** почему один presentation-дефект больше не должен удерживать свежие Statistics/остальной сайт и где проходит global fail-closed boundary.

**Последняя проверка:** 2026-10-07, branch `fix/site-nonblocking-freshness-quarantine-01`.

**Быстрая точка входа:**
1. `config/site_publication_resilience_contract.json` — canonical local-vs-global classification, quarantine/status/publication rules.
2. `scripts/isolate_site_publication_defects.py` — per-item isolation for card explanations/descriptions plus giveaway diagnostics; semantic score/ranking is not rewritten.
3. `scripts/site_publication_resilience.py` + `data/production/site/publication_quarantine.json` — stable defect identity, pending/resolved reconciliation and category counts.
4. `scripts/build_site_status.py` — independent current Fast/Dossier/Deep/translation + quarantine projection with exact source bindings.
5. `.github/workflows/build-site-current-status.yml` — GitHub-owned status persistence independent of full visual card success.
6. `.github/workflows/build-daily-visual-payload.yml` — full visual build → local isolation → strict post-isolation validators → exact material binding/persistence.
7. `.github/workflows/deploy-visual.yml` — stage visual plus optional `web/data/status.json`; status-only publication preserves existing visual and validates exact status bindings.
8. `web/app.js` + `web/progressive-personalization-ui.js` — Statistics prefers `data/status.json`, fallback is legacy `data.current.processing_status`; browser never reconstructs canonical state.
9. `scripts/test_site_publication_resilience.py` + `web/progressive-personalization-ui.test.js` — Tetris/local-defect, quarantine dedupe/resolution, global identity guard, status/UI regressions.

**Global guards that remain intentionally blocking:** canonical source/schema/authority contradictions, Progressive scope/accounting invariants, full visual exact material binding, persistent material drift, missing mandatory global identity. Do not route those through local quarantine.

## Deep Stage 1 independent semantic analysis (non-active implementation)

**Checked:** 2026-10-08; implementation branch `implement/deep-stage1-worker-01`, PR #163.

**Short path (do not load previous chats):**
1. `config/deep_stage1_contract.json` + `config/deep_stage1_result_schema.json` — frozen independent score 0–56, game-specific finding/point breakdown interface; never redefine here.
2. `scripts/build_deep_stage1_work.py` + `scripts/deep_stage1.py` — prepare only existing exact GitHub-owned normal first-pass PASS-2 items, preserving order and immutable profile/Dossier binding; no implicit legacy migration, scope expansion or retry.
3. `data/production/pre_ai/deep_stage1_work.json` — non-active prepared Stage-1 work; current zero work is not a production readiness claim.
4. `config/deep_stage1_manual_worker_prompt.md` — separate Stage-1 semantic worker with explicit execution activation gate, Dossier facts only, pinned profile, no wishlist/purchase/ranking neighbors.
5. `scripts/ingest_deep_stage1.py` — independent exact-path strict validation, create-only accepted results/receipts, nonblocking rejected-transport diagnostics; canonical state `data/cache/deep_stage1_state.json` and accepted results `data/cache/deep_stage1_results/<work_id>.json`.
6. `scripts/test_deep_stage1_worker.py` + `.github/workflows/validate-deep-stage1-analysis.yml` — regression for exact inputs, dynamic point reconciliation, nonblocking ingest, idempotent replay and Stage-2 accepted Stage-1 consumption.

**Boundaries:** Stage 1 implementation does not activate production; current `FAST-DOSSIER-DEEP-V1` remains authoritative until explicit integration/cutover. No Stage-2 artifacts, ranking/UI, Fast removal, Scheduled Tasks or new production ingress workflow were changed. Current legacy PASS-2 work is a bounded pre-cutover source adapter, not independent activation or migration authority.

---

## Site tasks page / canonical Director forward plan

**Проверено:** 2026-10-08, branch `implement/site-current-tasks-page-01` (использовать main после merge).

1. `config/director_task_plan.json` — один структурированный реестр известных текущих и будущих задач, включая неназначенные, статусы, причины трудоёмкости/срочности, порядок, зависимости и дату проверки.
2. `DIRECTOR_TASK_BOARD.md` — human-readable состояние директора; текущие forward-секции и `config/deep_two_stage_dependency_map.json` сверяются при публикации, а исторические sections не превращаются в очередь.
3. `scripts/build_site_tasks.py` — проверка полноты, связности и безопасности, статический `web/data/tasks.json` в существующем GitHub Pages deploy.
4. `.github/workflows/deploy-visual.yml` — read-only построение task-payload перед Pages artifact, без API-запросов из браузера и без нового scheduler.
5. `web/tasks.html`, `web/tasks.js`, `web/tasks.css` — адаптивная страница; `web/index.html` — вход.
6. `scripts/test_site_tasks.py`, `web/tasks.test.js`, `.github/workflows/validate-site-tasks-page.yml` — обязательные PR checks.

При назначении/изменении/закрытии задачи директор меняет Board current planning + JSON в одном update. CI запрещает новые task-file ссылки в forward-секциях Board и Deep map без registry entry. Старые исторические sections не являются live state. После merged PR #162: статус `site-tasks` синхронизирован с Board как complete. Не фиксировать численность незавершённых задач в тестах: сверять весь набор ID со статусами текущего реестра. Для блока «Недавно завершено» сортировать по точному UTC `updated_at_utc` (а не по дню/ID), включая проверку закрытия очередной задачи, чтобы свежий Deep Stage 1 не исчезал из-за алфавитного порядка.


---

## Inactive two-stage Dossier: fully async Research → Assembly

**Checked:** 2026-10-09; `implement/dossier-fully-async-pipeline-01` against current `main` after PR #177. Not production-authorized.

**Short route:**
1. `config/dossier_two_stage_interfaces_contract.json`, `config/dossier_two_stage_staging_contract.json`, `config/dossier_two_stage_async_buffer_contract.json` — preauthorized item scope, exact submitted Research handoff, GitHub-only eventual validation and local quarantine.
2. `scripts/dossier_two_stage_async_buffer.py` — offline finite preauthorization, Git frozen marker-parent verification, exact original Research create-only commit/blob/raw and canonical SHA, provisional Assembly handoff and eventual per-item Research → Assembly → strict V2 validation. No unresolved-slot cap, sibling-ack read or GH accepted receipt in Assembly liveness.
3. `config/dossier_async_assembly_result_v1.schema.json` — create-only Assembly candidate references original submitted Research transport, NOT an accepted receipt.
4. `scripts/dossier_two_stage_staging.py` + `scripts/dossier_two_stage_contract_guard.py` — unchanged inactive legacy P2 accepted-only strict validators reused only AFTER eventual GH Research validation; not Assembly semantic handoff.
5. `scripts/test_dossier_two_stage_async_buffer.py` — disposable Git history: Research A not accepted while B/C traverse, Assembly A direct Research, rejected A chain isolation, immutable bytes, no worker retry/reordering.
6. `.github/workflows/validate-dossier-two-stage-contract-interfaces.yml` — PR-only offline regression, also verifies legacy P1/P2 and live one-stage compatibility.
7. `reviews/worker_reports/dossier-fully-async-pipeline-01.md` — worker boundaries, regression status, next activation gates.

**Invariants:** GitHub may cap only **future new preauthorizations**, never pause workers already holding an exact frozen manifest; Assembly directly consumes exact submitted immutable Research package, never requires Research acceptance; later GH checks Research, Assembly identity and strict final three-game Dossier as one provenance chain. Invalid A is item-local and cannot become canonical or Deep-ready. One-stage remains production authority. No semantic workers, live ingest integration, new scheduler or Scheduled Task mutation.

---

## Frozen 18-game shadow Assembly — canonical GitHub Python handoff (nonproduction)

**Checked:** 2026-10-19, draft PR #230 (`fix/dossier-shadow-assembly-github-python-handoff-01`), reference original marker `2c2649fb98322507cd3758ff0ff7992128f94de0`; real GitHub Actions read-only inspect run `39212219378` (success).

**Minimal route:**
1. `config/dossier_shadow_18_github_python_handoff_pins_v1.json` — original issuer run, 14 introducing Research Git commits, four absent AppIDs, exact unchanged Git marker and buffer pins, separately authorized typed Git transport destination.
2. `scripts/dossier_shadow_18_github_python_handoff.py` — original **sandbox** `scripts/dossier_shadow_18_assembly_stage_b.py::inspect` (not a parallel port), GitHub-owned source verification / strict original `build_candidate` / `verify_candidate`. New adapter validates only namespace, immutability, order and safe handoff. No source revalidation rewrite or loose schema.
3. `.github/workflows/validate-dossier-shadow-18-github-python-handoff.yml` — install in `main` only after Director review; PR read-only check with full historical checkout and fixture mock-semantic tests; future main `workflow_dispatch(operation=inspect)` is read-only. A distinct gated `publish` mode needs fresh manual Director confirmation and an original one-file semantic Git commit; no scheduled activation.
4. `scripts/test_dossier_shadow_18_github_python_handoff.py` — synthetic exact Git ancestry, immutable typed handoff, original V1/schema + strict Stage B builder/verifier, collision/order/race rejection; original `scripts/test_dossier_shadow_18_assembly_stage_b.py` unchanged.
5. `reviews/worker_reports/dossier-shadow-assembly-github-python-handoff-fix-01.md` — actor/permissions, preflight, CI and blocker ledger.

**Real inspect (GitHub Actions #39212219378):** 12 `ready`, 2 `research_transport_invalid` (SULFUR 2124120; Sifu 2138710), 4 `research_not_submitted`. This is read-only structural eligibility, not semantic Assembly, canonical acceptance or a retry. The first original GitHub issuer run `39054131983` must **never** be retriggered. Original sandbox branch, Research artifacts, issuer marker/buffer and live Dossier/Deep stay unchanged until a separately authorized manual candidate publication.

---

## Inactive Notes V2 → independent Assembly (ЧАТ 3, draft PR #239)

**Verified:** 2026-10-21, code HEAD `0e2b2a7adee39fa59f192aa410f9a8132e6c8549`; synthetic PR-only validation `39645191028` (21/21 PASS). No production authority.

**Read in order:** `config/dossier_research_notes_v2_contract.json` (inactive; pinned six original three-game groups); `config/dossier_research_notes_v2.schema.json`; `config/dossier_autonomous_assembly_result_v2.schema.json`; `config/dossier_notes_v2_item_receipt.schema.json`; `scripts/dossier_research_notes_v2.py`; `scripts/dossier_two_stage_versioned.py`; the two V2-only inactive prompt files; `scripts/test_dossier_research_notes_v2.py` + `.github/workflows/validate-dossier-research-notes-v2.yml`.

**Boundary:** strict old `DOSSIER-RESEARCH-PACKAGE-V1` and historic Git blobs left untouched. Future V2 namespace uses a new create-only run-start marker in a GitHub-prepared manifest parent with exact 18 frozen AppIDs; safe sparse Research Notes (even zero sources) transfer as unverified leads via original one-add Git blob/raw proof, without accepted Research receipt. Stage 2 can independently find sources/resolve SULFUR source role and Sifu work year, but final strict V2 and atomic existing three-member writer remain sole eventual acceptance. No third semantic stage, no autopublishing, auto-retry, scheduler or authorization for another run.

**Handoff:** `reviews/worker_reports/research-assembly-notes-v2-autonomous-assembly-implement-01.md`; independent QA must verify exact final PR HEAD, V1 compatibility, Git lineage, strict final and source-quality policy. The PR232 double-publish helper is V2-only future compatibility evidence; it **does not** fix or supersede PR #232's production/publisher code or its CHANGES_REQUIRED verdict. All activation gates remain false.


**2026-10-22 QA hardening / independent PR #239 CHANGES_REQUIRED follow-up:** versioned original identity is now pinned through byte-identical original Research buffer `config/dossier_notes_v2_pinned_original_research_buffer_v1.json` (Git blob `c8a6b6f515162f431c0e3d86175376114c0acf7e`). `scripts/dossier_research_notes_v2.py::_original_rows` derives immutable exact work/title/edition-suffixed name/original assignment digest from it, and `_manifest` rejects forged names/IDs with otherwise correct AppIDs. Stage2 `assembly_work` uses typed `classify_research`, and `frozen_assembly_traversal` quarantines individual bad/unsafe/missing packages while keeping all 18 ordered siblings eligible. Tests in `scripts/test_dossier_research_notes_v2.py`: new poisoned Git manifest and multi-item unsafe/invalid UTF-8 A → B/C ready. Original old Research/year/PR232 still untouched.

## Dossier V2 original18 executable scoped pilot (PR #309)

**Checked:** 2026-10-27, implementation code HEAD `46a0ffbe041f9a64f99b7a520067a8866232b0f8`; existing [GitHub V2 validation 40462620881](https://github.com/kentrap2011-hub/steam-kz-deals-2/actions/runs/40462620881) SUCCESS (52 issuer/V2 + 15 Git transport + 1 existing writer). **Real semantics 0/18**, sandbox ref absent (404). No production authority; PR draft, not merged.

**Minimal next-use route:** [PR #309](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/309) → `config/dossier_research_notes_v2_contract.json::original18_trial_scoped_authorization` → existing `.github/workflows/publish-dossier-shadow-research-freeze.yml` and `authorize-dossier-shadow-research-feasibility.yml` (owner manual Actions with original18 v2 confirmations) → `scripts/dossier_notes_v2_original18_pilot.py` plus unchanged `scripts/dossier_notes_v2_per_item_receipts.py` for exactly one Research candidate/receipt and one independent Assembly candidate/receipt per immutable item → existing `ingest-taste-steam-review-dossier-checkpoint.yml` with `notes_v2_original18_pilot_writer=true` and **sandbox-only** store/receipt. Both one-shot semantic prompts remain under `config/dossier_two_stage_*v2_worker_prompt.md`; full exact dispatch inputs, launcher prompts and blocker ledger in `reviews/worker_reports/dossier-v2-original18-real-pilot-end-to-end-route-implement-01.md`.

**Boundaries:** global V2 flags and V1/Deep/production stay inactive/unchanged. Real manual GitHub Actions dispatch and authenticated GitHub readback cannot be impersonated by a developer chat; existing connector does not offer workflow_dispatch. Dispose/mock Git passes do not count toward the original 18 real items. No new workflow or scheduled task.

---

## Pages artifact retry identity and two-dimensional freshness (2026-12-01, main@807e118d361590faa50525c3bcb8731365b9644d)

- Site deploy: `.github/workflows/deploy-visual.yml` stages immutable `data/production/visual/current.json` into `web/data/current.json`; `scripts/stage_site_optional_sections.py` and `scripts/visual_freshness_receipt.py verify-receipt` must remain fail-closed. Artifact is now `github-pages-attempt-${{ github.run_attempt }}`; `scripts/pages_artifact_identity.py` checks current run/head and bounded API visibility before `deploy-pages@v4` selects that same attempt. Test: `scripts/test_pages_artifact_identity.py` in PR-only `validate-site-deploy-isolation.yml`.
- Evidence: run `46643254438` attempt 1 artifact `15486785712`, deploy API found 0 immediately after upload; attempt 2 uploaded `15487360086` and API found both `github-pages` artifacts. Do not retry this old run. Subsequent push deploy `46644400116` succeeded and staged visual Git blob `25ad48a9c00210362dec11f0756ddc5485507da7` but was `unbound/non_workflow_run`; successful workflow is not live-byte readback.
- Semantic freshness: `scripts/visual_freshness_receipt.py::create_receipt` distinguishes a current deterministic/paid catalogue from completeness of historical/Deep semantic analysis; active queue with Phase B/PASS 2 retains `degraded/no_fresh_build` despite exact material binding. `web/paid-freshness-ui.js` independently reads `paid_list_freshness.source_mailing_updated_at_utc`, not the overall semantic receipt. Regression: `scripts/test_visual_freshness_receipt.py::test_open_pass2_preserves_semantics_without_claiming_full_freshness`.
- Worker report: `reviews/worker_reports/pages-artifact-and-degraded-visual-recovery-01.md`. A PR-only green check does not attest live Pages bytes; Director-controlled merge and one receipt-pinned normal publication with cache-bypassed readback are separate acceptance steps.

---

## Site Pages deploy: independent optional sections (2026-10-21, base a2f734d15ddd)

- Core source/staged Git-blob and SHA256 preflight: `scripts/stage_site_optional_sections.py::check_core`; canonical visual `data/production/visual/current.json` remains byte-identical in `web/data/current.json` and mandatory `scripts/visual_freshness_receipt.py verify-receipt` stays in `.github/workflows/deploy-visual.yml`.
- Optional site-status/task/giveaway presentation dispositions: `scripts/stage_site_optional_sections.py`, `web/data/publication-disposition.json`; failed task page must remove its index navigation; failed optional giveaway presentation is hidden by `web/app.js` without mutating canonical JSON. Status-only and giveaway-only continue to require exact valid own section.
- Synthetic regression suite moved out of Deploy: `.github/workflows/validate-site-deploy-isolation.yml` and `scripts/test_site_deploy_isolation.py`, plus existing visual receipt/material + task UI tests. Live Pages read-back remains separate QA; no publication attested by PR tests.


---

## Nightly visual → Pages depth-safe handoff (2026-11-11, PR #434)

- Diagnosis: reviews/worker_reports/site-nov11-83-vs-100-pages-deploy-recon-01.md — normal scheduled Steam → Feed → Pre-AI → Visual = three workflow_run links; the fourth visual → Deploy workflow_run never fires. The 11 Nov 83-card display is explained by 17 expired offers from the 10 Nov snapshot (live CDN read-back not independently confirmed).
- Producer: .github/workflows/build-daily-visual-payload.yml::dispatch_deploy — after scope and one successful main-branch full/giveaway/commercial producer job; job-local actions:write; gh workflow run deploy-visual.yml with exact run ID/attempt.
- Consumer: .github/workflows/deploy-visual.yml — workflow_dispatch paired inputs; downloads same producer visual-freshness-receipt; scripts/visual_deploy_dispatch.py verifies GitHub run metadata and completed producing job; scripts/visual_freshness_receipt.py verify-receipt verifies staged canonical bytes. Existing Build site current status workflow_run and manual/push paths remain.
- CI: scripts/test_visual_deploy_dispatch.py via .github/workflows/validate-execution-ownership.yml, plus scripts/test_site_publication_resilience.py and validate-site-deploy-isolation workflow.
- Decision: PROJECT_DECISIONS.md VISUAL-003. Implementation report: reviews/worker_reports/visual-depth-safe-direct-pages-dispatch-implement-01.md. Draft PR #434 is unmerged/unactivated; independent QA, then actual scheduled nightly Pages + live read-back required. No recurring schedule, second queue, ChatGPT production publisher or Steam rerun.

---

## Dossier V2 connected GitHub tokenless manual Research/Assembly (2026-11-13)

- **Source PR:** [#445](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/445), based on `main` commit `60641c5b5d4cf40dd0447316e7af0c186f542721` (not active production).
- **Route:** `config/dossier_notes_v2_connector_transport_manual_runbook.md` → `scripts/dossier_notes_v2_connector_transport.mjs::connectorPreflight/connectorPublishItem` → connected GitHub Git objects + nonforce expected-HEAD CAS → independent one-add Git readback → existing immutable typed receipt and strict sandbox-only Python writer.
- **Operator prompts:** `config/dossier_notes_v2_batch_research_manual_one_shot_prompt.md` and `config/dossier_notes_v2_batch_assembly_manual_one_shot_prompt.md`. No separate `GH_TOKEN` in connector path. Existing `scripts/dossier_notes_v2_batch_pilot.py` remains token-backed for checkout environments and must not be tricked into anonymous writes.
- **Authority (historical PR #445):** owner first-attempt issue/authorize Actions and frozen AppID/title/edition/assignment remain mandatory. Extra timestamp/push-permission/file readbacks from PR #445 have been removed in PR #446; see the newer lean connector route below. The existing GitHub strict writer, not ChatGPT, remains the acceptance and canonical truth.
- **Tests:** `scripts/test_dossier_notes_v2_connector_transport.mjs` + unchanged `scripts/test_dossier_notes_v2_batch_route.py` and `scripts/test_dossier_notes_v2_per_item_receipts.py`; CI `.github/workflows/validate-dossier-research-notes-v2.yml`. This is a synthetic transport regression, not live semantic evidence.
- **STOP:** any tool/proof absence, wrong issuer, moved SHA, duplicate path, CAS mismatch, unconfirmed readback, missing Research typed receipt. No retry or separate queue, no Freeze/Authorize reissue, no V1/Deep/production mutation.
- **Worker report:** `reviews/worker_reports/dossier-v2-connector-transport-no-gh-token-implement-01.md`.

---

## Dossier V2 lean connector transport optimization (2026-11-14)

- **Scope:** `scripts/dossier_notes_v2_connector_transport.mjs` only, runbook and related semantic worker prompts; no change to token-backed Python, issuers, writer, V1/Deep/production.
- **Reason:** Code Mode per-execution tool-call cap and repeated checks; see `PROJECT_DECISIONS.md` DOSSIER-CONNECTOR-001.
- **Fast path:** first read the exact `config/dossier_notes_v2_connector_transport_manual_runbook.md`. `connectorPreflight(phase:"research"|"assembly")` authenticates two owner Actions, exact immutable issuer/manifest and current branch **once per invocation**. On later sandbox HEAD it uses a single GitHub compare rather than one Git commit read per ancestor. For one item `connectorPublishItem` performs two create-only non-force CAS commits, each with one remote HEAD readback (10 GitHub tool operations total, assuming preflight already completed).
- **Mandatory survivors:** owner Actions proof and grant/manifest/marker parent, frozen AppID/title/edition/assignment, phase schema and typed Research/Assembly receipts, stale-HEAD CAS, no duplicate/overwrite, strict GitHub-only writer's independent byte/one-add/privacy acceptance.
- **Tests:** `scripts/test_dossier_notes_v2_connector_transport.mjs`; `.github/workflows/validate-dossier-research-notes-v2.yml`. Source branch `optimize/dossier-v2-connector-checks-20261114`; checked against base `main@03a014caeceb7aba6e79b76c5f03e83ba8140b60`, PR #446. Verify exact final PR HEAD and CI before merge.


**Critical 2026-11-14 self-QA correction on PR #446:** the connector Code Mode budget is experimentally **20 GitHub calls per invocation**. **Do not combine** `connectorPreflight` (~14 calls) and `connectorPublishItem` (10 calls). Use a separate preflight-only call that outputs `connectorHandoff(ctx)`, then a separate item-only call with `connectorResumeHandoff(api, exact_previous_handoff)` (1 HEAD read) + `connectorPublishItem` (10 calls). Publish exactly one game per Code Mode call; after confirmed receipt use the new returned handoff for the next item. If the handoff is lost or a write fails ambiguously, STOP and preflight the actual sandbox again. The complete canonical sequence lives in `config/dossier_notes_v2_connector_transport_manual_runbook.md`.

---

## Dossier V2 Research single-write GitHub receipt route (2026-11-14, source PR #450)

- New Research prompt: `config/dossier_notes_v2_batch_research_manual_one_shot_prompt.md`; read only original owner-authorized `sandbox/<trial_id>` manifest with `mcp__GitHub__fetch_file`, then `mcp__GitHub__create_file` once per exact game at existing `data/ai_inbox/dossier_notes_v2/<trial_id>/gXXXXXX/<appid>--<assignment_id>.json`.
- Source provenance fields are not mandatory: `source_log` optional in `config/dossier_research_notes_v2.schema.json`; safe-public-locator/privacy checks retained if supplied. A GitHub candidate commit is not yet a typed receipt.
- After all currently ready Research candidates, repository owner can manually dispatch `.github/workflows/ingest-dossier-notes-v2-research.yml` (input: `trial_id`) on merged main. It runs trusted main `scripts/dossier_notes_v2_research_receipt_ingest.py`, authenticates existing Freeze/Authorize issuer, inspects each immutable candidate independently and creates one strict typed Research receipt on the cohort sandbox. No automatic trigger, retries, main or canonical writes.
- Assembly and existing strict isolated writer consume the **same typed Research receipt** as before; `scripts/dossier_notes_v2_per_item_receipts.py` remains the independent GitHub validation authority. Old two-call connector runbook retained for Assembly/legacy only.
- Offline regression: `scripts/test_dossier_notes_v2_research_receipt_ingest.py` plus existing V2 tests, CI `.github/workflows/validate-dossier-research-notes-v2.yml`. No live performance metric until a fresh, user-authorized cohort after merge; do not reuse previous fresh6.

---

## Dossier V2 no-UI owner rerun fresh6 (2026-11-15, source PR #452)

- **Scope:** `config/dossier_notes_v2_batches/dossier-notes-v2-fresh6-20261114-rerun1.json`; same six exact AppIDs/editions and pinned **2026-11-11** snapshot as older fresh6, independently calculated assignment IDs. Never modify `sandbox/dossier-notes-v2-fresh6-20261111-first` or original18.
- **Owner launch (after source merge only):** `.github/workflows/issue-dossier-notes-v2-on-owner-push.yml` → `scripts/dossier_notes_v2_batch_issuer.py::guard_owner_push/owner_push_launch` → independent one-add grant/manifest/nonce marker/direct-child authorization. `scripts/dossier_notes_v2_batch_route.py::authenticated_owner_run` authenticates completed **push** Actions run with owner ID, source main SHA, path/title and first attempt; manual workflow_dispatch path is unchanged.
- **One-write Research:** `config/dossier_notes_v2_batch_research_manual_one_shot_prompt.md` → owner `mcp__GitHub__create_file` once per frozen item. Exact sandbox candidate push → `.github/workflows/ingest-dossier-notes-v2-research-on-owner-push.yml` → **trusted main** `scripts/dossier_notes_v2_research_receipt_ingest.py::_owner_push_candidate_gate/run_authorized` → existing `dossier_notes_v2_per_item_receipts.py` technical receipts (isolated, CAS, idempotent, non-blocking siblings). Legacy manual ingestion remains for prior authorized trials.
- **Checks:** `scripts/test_dossier_notes_v2_owner_push.py`, existing batch/receipt/writer tests via `.github/workflows/validate-dossier-research-notes-v2.yml`; 4 PR workflow check requirement and post-merge real owner run readback are distinct gates. No real Research/Assembly from developer PR.
- **Status:** source PR #452 draft pending code CI/independent acceptance; no owner main push auth run, no rerun sandbox and no Research performed at time of this route entry. **Verified structure on source branch based on main `268abd13816fac0866a677103ef75be82cc26a56`; actual runtime verification pending.**

**Assembly compatibility amendment (2026-11-15):** `scripts/dossier_notes_v2_connector_transport.mjs::connectorPreflight({phase:"assembly"})` accepts precisely rerun1 `authority_origin:"owner_main_push"`, pinning source main SHA and the single verified successful owner push Action, but requires the existing separate Git commits. Legacy cohorts still require two separately verified manual Actions. Entry in `config/dossier_notes_v2_batch_assembly_manual_one_shot_prompt.md` and `config/dossier_notes_v2_connector_transport_manual_runbook.md`; tested in `scripts/test_dossier_notes_v2_connector_transport.mjs`.

---

## Dossier V2 — независимый Research Quality Audit / Evidence Gate

- **Проверено:** 2026-11-16 на `main@cc85a48433916255296be9e9ecaece9c9771df75`; task `WORKER_TASK_DOSSIER_V2_RESEARCH_QA_EVIDENCE_GATE_PROTOCOL_01.md`.
- **Обязательный вход аудитора:** `CHAT_PROTOCOL.md` → `config/dossier_research_independent_quality_audit_protocol.md` → frozen manifest конкретного audit task → самостоятельные открытые внешние источники → только затем Research claims → evidence-backed вердикт каждой игры.
- **Инцидент:** исправленный report-only [PR #456](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/456), `reviews/worker_reports/dossier-v2-fresh6-rerun1-research-quality-independent-audit-01.md`, «Director handoff — исправление процедуры аудита». Прежние 4 GOOD / 2 WEAK дезавуированы: `opened` и фактический веб-контент не были подтверждены.
- **Граница:** GitHub receipts/CI = технический транспорт, не внешнее подтверждение claims; отсутствие веб-доступа = `BLOCKED_EVIDENCE`. Новый независимый READ-ONLY аудит назначает Director отдельно, без повторного Research/Assembly. Исторический task содержит postmortem-ссылку.

---

## Fresh six Dossier V2 Assembly rerun2 — GitHub one-use Research-copy launch (source PR #470)

**Checked:** 2026-11-17, branch `implement/dossier-v2-fresh6-assembly-rerun2-20261117` based on `main@6a24f2c9a7c4019d17c6f635739da2f4467f88b8`. **Not merged/activated.** Prior read-only recon: PR #469.

**Entry:** `config/dossier_notes_v2_batches/dossier-notes-v2-fresh6-assembly-rerun2-20261117.json` (same exact six / pinned 2026-11-11 source; old Research Git SHA/blob/receipt pins) → `.github/workflows/issue-dossier-notes-v2-assembly-rerun-on-owner-push.yml` (first actual owner main push introducing source once) → `scripts/dossier_notes_v2_batch_issuer.py::owner_push_launch` → `scripts/dossier_notes_v2_assembly_replay_seed.py::seed`. This verifies old `sandbox/dossier-notes-v2-fresh6-20261114-rerun1@c4232fb579fa88c4ed01afd5c45c57792c309984`, genuine original owner Action, six one-add old Research candidates and typed receipts; creates new grant/manifest/marker/authorization then six independent NEW assignment-bound Research candidate+typed receipt pairs in a separate new sandbox. No repeated semantic Research. Old Assembly outcomes remain immutable; two old item-ready are not treated as accepted in the new trial.

**Manual semantic launcher only after verified owner success + all six typed Research pairs:** `config/dossier_notes_v2_fresh6_assembly_rerun2_manual_one_shot_prompt.md` → current `config/dossier_notes_v2_batch_assembly_manual_one_shot_prompt.md` → existing connector preflight/handoff/publish one item per call using **new-trial Research introduction SHAs only**. Strict final validation and separate owner-approved existing sandbox-only V2 writer; no original18/V1/Deep/production change. Full source/trust boundaries: `reviews/worker_reports/dossier-v2-fresh6-assembly-rerun2-implement-01.md`; independent L3 and exact-head CI required before merge. No automatic recovery, additional scheduler or repeat issuer.

---

## Generic owner-requested Notes V2 Assembly replay — single reusable entrypoint (2026-11-23, source PR #476)

**State:** source draft only; no live request, source merge, semantic Assembly or owner issuance done. Versioned contract `config/dossier_notes_v2_generic_replay_policy.json`, rationale `PROJECT_DECISIONS.md#DOSSIER-GENERIC-REPLAY-005`, full operator runbook `config/dossier_notes_v2_generic_assembly_replay_runbook.md`. Supersedes the abandoned **unmerged** trial-specific rerun3 PR #475, which must not be merged or activated to fulfill this request.

**Owner request:** user explicitly authorizes one subset of an existing owner-approved Notes V2 Research cohort → GitHub connector `create_branch` from exact live main to `dossier-assembly-requests/<32hex-nonce>` → one `create_file` under `data/control/dossier_notes_v2/replay_requests/<nonce>.json` → first-attempt owner-only `.github/workflows/issue-dossier-notes-v2-generic-assembly-replay.yml` (NO `on: main push`, NO schedule). `scripts/dossier_notes_v2_generic_replay.py::request_guard/_source_from_git/launch` checks real owner push event/actor/ref/main ancestry/one-add request, validates source `batch.issuer_structure + authenticated_owner_run` and each source `v2.submitted_research` + exact typed receipt, creates new `dossier-notes-v2-assembly-replay-<nonce>` grant → manifest → marker → direct-child auth, then one-add re-bound Research candidate/receipt pairs. Any failure is fail-closed; job rerun is NOT another semantic attempt. No arbitrary AppIDs or cross-source guessed editions; user subset must follow frozen source manifest order. Source generic replays cannot become source of another replay.

**Consumer:** after verified real successful owner GitHub run and all new Research receipt commits, separate physical Assembly chat reads `config/dossier_notes_v2_generic_assembly_replay_manual_one_shot_prompt.md` → standard `config/dossier_notes_v2_batch_assembly_manual_one_shot_prompt.md` → `scripts/dossier_notes_v2_connector_transport.mjs::connectorPreflight` generic owner path → one-item handoff/CAS publish. `dossier_research_notes_v2.py::_manifest` uses immutable grant for generic trial instead of per-run `main` cohort source. Existing `dossier_notes_v2_batch_route.py`, typed receipts, `dossier_notes_v2_batch_pilot.py` and shared `taste_steam_review_dossier_buffered.py::_drain_notes_v2_individual` retain isolated writer boundary; normal Lean writer/reader/Deep flags OFF, production/canonical strictly unchanged.

**Regression:** `scripts/test_dossier_notes_v2_generic_replay.py` disposable two-request issue, immutable Research candidate/receipt, owner gate negatives and missing/mutated source receipt; `scripts/test_dossier_notes_v2_connector_transport.mjs` exact owner request/manifest preflight and forged actor/run/request negatives; both routed via existing `.github/workflows/validate-dossier-research-notes-v2.yml`. Merge only after exact final HEAD mandatory CI and independent risk/Director review. Connector has **create_branch/create_file**, not verified workflow_dispatch; actual first live owner-branch event remains a separate end-to-end verification.

---

## Generic Lean Notes V2 isolated writer preflight — live failure fix route (2026-11-25)

**Route verified:** main base `a8708f68081abf4dcfdae08bae6fdca373318bdc`, source draft [PR #482](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/482). Real owner writer [run 45540222575](https://github.com/kentrap2011-hub/steam-kz-deals-2/actions/runs/45540222575) failed **before writer** at unconditional `scripts/dossier_notes_v2_batch_preflight.py` because a generic owner-requested trial does not have `config/dossier_notes_v2_batches/<trial>.json`. This is a routing defect, not absent Research/Assembly.

**Required path:** `.github/workflows/ingest-taste-steam-review-dossier-checkpoint.yml` owner/ref/first-attempt gate → sandbox checkout + main-pinned source worktree for generic prefix → `scripts/dossier_notes_v2_writer_preflight.py` exact 32-hex generic owner request (immutable `generic.issuer_structure`, authenticated completed owner Actions run, frozen grant/manifest/marker/authorization, exact-six Lean grant/HEAD/typed receipts/no prior acceptance) **OR** unchanged strict `scripts/dossier_notes_v2_batch_preflight.py` for genuine legacy cohort → existing `taste_steam_review_dossier_buffered.py::_drain_notes_v2_individual` typed Research/Assembly and final validation → exact-six 12-file stage/commit/readback → one nonforce sandbox-only push/readback. `dossier_notes_v2_batch_route.py::scope` is still strict legacy-only; generic route uses `generic.frozen_plan`, not a fabricated cohort file.

**Regression/limits:** `scripts/test_dossier_notes_v2_writer_preflight.py` disposable Git simulated owner-run + actual writer boundary and fail-closed negatives; `.github/workflows/validate-dossier-research-notes-v2.yml` PR-only. All recorded PR checks are **offline**, not a real owner credential or acceptance. Global Lean reader/writer/Deep flags OFF, six real acceptance receipts 0/6, failed job must not be rerun. Independent security L3 and Director review before merge; next owner-run decision needs fresh explicit authorization. Worker report: `reviews/worker_reports/dossier-lean-generic-writer-preflight-route-fix-01.md`.

---

## Dossier Lean automatic writer ready-gate — scoped historical six, inactive (2026-11-25)

**Last source route check:** main base `bf5a017392f5ffa491d10ef513d7232b5229d643`, draft [PR #484](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/484), source HEAD must be reverified at final CI. **No live writer / no activation.**

**Route:** `config/dossier_lean_writer_auto_ready_v1.json` (new separate one-use recovery authorization for already-failed owner manual run `45540222575`, `activation_enabled=false`) → read-only `.github/workflows/dossier-lean-writer-ready-signal.yml` sandbox receipt hint / one source main activation-file catch-up → trusted main `.github/workflows/dossier-lean-writer-auto-ready.yml` in existing `taste-steam-review-dossier-canonical-writer` lock → `scripts/dossier_lean_writer_auto_ready.py` real Git/owner failed run/Research+Assembly receipt/Lean year-TTL readiness → atomically create once-only `refs/heads/dossier-lean-auto-attempts/<nonce>` claim before writer → existing `scripts/taste_steam_review_dossier_buffered.py::_drain_notes_v2_individual` → real exact six 12-path staged/committed/postpush readback `scripts/dossier_notes_v2_isolated_lean_readback.py`. Manual actor workflow_dispatch remains strict, and original18/V1/canonical/Deep flags unchanged.

**Tests:** `scripts/test_dossier_lean_writer_auto_ready.py` and extended `scripts/test_dossier_notes_v2_isolated_lean_acceptance.py`, PR-only `.github/workflows/validate-dossier-research-notes-v2.yml`. A test-mocked event is NOT real GitHub Actions auth proof. Automatic execution is off until independent L3/exact-HEAD CI and a separately approved activation change.

**Future owner-opted-in Lean batches implemented in draft source:** `config/dossier_notes_v2_generic_replay_request.schema.json#lean_auto_writer` optional `true` → `scripts/dossier_notes_v2_generic_replay.py::request_doc/_source_from_git/expected_grant/expected_authorization/issuer_structure` verifies real owner request plus original source strict baseline Git blob/year; adds versioned opt-in immutable grant and authorization only for newly requested trial → `scripts/dossier_lean_writer_auto_ready.py::future_plan` derives Git SHA map from immutable terminal typed receipts and checks original year/Lean source/TTL + exact N+N persistence. Legacy request semantics unchanged; no blanket `allow_automatic_writer`. **All live execution remains OFF.** Exact final PR HEAD CI, independent L3 and Director approval plus separately authorized activation still required. Report `reviews/worker_reports/dossier-lean-writer-auto-ready-gate-01.md`.

**2026-11-25 activated-source follow-up:** PR #486 merged as `main@cfd29df88311af8749428f580dfa3dff236f9dba`, but owner activation event [Actions #45591943959](https://github.com/kentrap2011-hub/steam-kz-deals-2/actions/runs/45591943959) failed **before one-use claim**. Read `scripts/dossier_lean_writer_auto_ready.py::verify_source_signal`: push gate wrongly required `head_commit.added` globally empty; PR #486 genuinely modified `config/dossier_lean_writer_auto_ready_v1.json` yet added one worker report. Fix branch `fix/dossier-lean-auto-main-push-added-files-gate-20261125` preserves owner/main/auth+modified config requirement, allows unrelated additions, rejects config-as-added and malformed events, extends `scripts/test_dossier_lean_writer_auto_ready.py`, and updates the config `status` for the next owner merge event. No claims, sandbox remains original SHA; *real* acceptance and next Actions ID still pending. **Do not rerun either failed workflow**; source PR Director-owned, verify final HEAD CI and new GitHub event before claiming 6+6.

**2026-11-25 root-cause correction (source [PR #488](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/488), branch `fix/dossier-lean-owner-activation-verified-git-delta-20261125`):** merged PR #487 `main@5456a5a3f9b0e53702d1422cab531a079b4ced7c` triggered a second **preclaim failure**, [run 45603534459](https://github.com/kentrap2011-hub/steam-kz-deals-2/actions/runs/45603534459), with the exact same `catch-up only on a genuine separate activation contract change` error. **Verified actual root cause:** GitHub Actions `push` event *omits* `head_commit.added/modified/removed` fields; old PR-mock supplied fictional arrays. Do **not** remove owner activation proof entirely: GitHub `paths` workflow filter can execute regardless of diff for pushes exceeding 1,000 commits or diff timeouts. Correct route: `verify_source_signal` validates owner/ref/event/GITHUB_SHA, `verify_main_checkout` authenticates exact Git checkout and remote main, new `require_activation_git_change` validates real nonzero `event.before` ancestor and changed existing policy blob between `before/after` at Git object level, **before claim**. `config/dossier_lean_writer_auto_ready_v1.json#status` gets one narrow versioned activation push change, with no change to one-use recovery authority. Tests create actual disposable git before/after commits and verify valid report-added merge, reject no policy delta, newly added config, invalid before, forged owner. No claim refs created; sandbox remains `d1b9a9e78dcde879a03370682ade4969763fd9d1`. Final PR Head CI/Director merge and actual 6+6 readback pending.


**2026-11-25 Lean auto writer path-layout FIX (source-only, main base `2a98a3d57b2a97e2c1239804ec0285a55220b513`):** real run [45628656098](https://github.com/kentrap2011-hub/steam-kz-deals-2/actions/runs/45628656098) crossed the irrevocable one-use claim `refs/heads/dossier-lean-auto-attempts/cdcdb4951e2fc98336729af75b954da4` (`6df354d024b0e3104ee408e815a1e5d141fb8e84`) then failed because `dossier_lean_writer_auto_ready.py::run` passed main-workflow-cwd-relative `store_dir/accepted_dir` to the unchanged sandbox-rooted `_drain_notes_v2_individual`. Fix uses `sandbox_writer_destinations(dest, trial)` from `dossier_notes_v2_batch_route.py::paths` for both absolute paths inside the temp sandbox checkout. Existing `test_dossier_notes_v2_isolated_lean_acceptance.py` tests real disposable Git six-item writer and rejects workflow-relative, overlapping and forbidden manual/canonical targets. Frozen sandbox still `d1b9a9e78dcde879a03370682ade4969763fd9d1`, 0/6 accepted, claim spent; never rerun old IDs. See `reviews/worker_reports/dossier-lean-writer-auto-path-layout-fix-01.md`. Source-only PR requires exact-final-HEAD CI and Director merge; no activation event permission in this fix.


## Lean Writer immutable-grant / resumable technical attempts — source-only (2026-11-25)

**Source:** draft [PR #494](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/494), `WORKER_TASK_DOSSIER_LEAN_WRITER_RESUMABLE_RETRY_01.md`. Existing sandbox writer `scripts/taste_steam_review_dossier_buffered.py::_drain_notes_v2_individual` and original strict/Lean validators are preserved.

**Fast route:** versioned `config/dossier_lean_writer_auto_ready_v1.json#retry_lifecycle` → trusted main `.github/workflows/dossier-lean-writer-auto-ready.yml` (shared `taste-steam-review-dossier-canonical-writer` concurrency) → `scripts/dossier_lean_writer_auto_ready.py::{verify_source_signal,require_activation_git_change,run,authenticated_auto_context}` → append-only `scripts/dossier_lean_writer_retry_state.py::{read,eligible,append,active_for_writer}` → frozen sandbox write → `scripts/dossier_notes_v2_isolated_lean_readback.py::exact_transaction` / `exact_generic_transaction` → one non-force sandbox push → independent exact commit readback → terminal accepted journal. Original control claim ref is never rewritten. Strict manual V1/V2 unchanged.

**CI:** `scripts/test_dossier_lean_writer_auto_ready.py`, `scripts/test_dossier_lean_writer_retry_state.py` (real disposable Git control history), `scripts/test_dossier_notes_v2_isolated_lean_acceptance.py` (6+6 sandbox), all via existing `.github/workflows/validate-dossier-research-notes-v2.yml`. No sandbox/live writer, production, Deep or semantic Research/Assembly runs during source work. Legacy spent historical claim `6df354d...` needs distinct exact owner-reviewed migration, `historical_live_retry_authorized=false` until such a decision.

## Dossier V3 one-table → GitHub custody → Deep (inactive source, 2026-11-30)

- **Design:** docs/dossier_v3_spec_proposal.md + docs/dossier_v3_research_prompt_proposal.md, merged PR #511; preserve current main clean-room additions.
- **Schema / original offline fixture:** config/dossier_v3_table.schema.json, config/dossier_v3_isolated_contract.json, scripts/dossier_v3_isolated.py, draft PR #512.
- **Canonical source implementation, still OFF:** config/dossier_v3_canonical_contract.json, scripts/dossier_v3_canonical.py, .github/workflows/ingest-dossier-v3.yml, Deep adapter in scripts/progressive_pass2.py, draft PR #513. Exact GitHub-issued current Dossier manifest → one create-only 18-field JSON candidate in data/ai_inbox/dossier_v3/App_<appid>--<snapshot_id>.json → append-only versioned V3 cache+receipt → current Deep work builder. Shares taste-steam-review-dossier-canonical-writer; **not production or an installed sender**.
- **Tests:** scripts/test_dossier_v3_canonical.py (disposable real Git/negative Deep refs) and scripts/test_dossier_v3_isolated.py, PR-only .github/workflows/validate-dossier-v3-canonical.yml.
- **Runbook and proven one-shot path:** docs/dossier_v3_canonical_integration.md §6; original report reviews/worker_reports/dossier-v3-canonical-integration-01.md; integration report reviews/worker_reports/dossier-v3-r06-end-to-end-integration-01.md. One authenticated manual GitHub-connector publication of real R06 App_49520 → GitHub Actions run 46488374311 SUCCESS → sandbox-only committed V3 store/receipt → actual Deep eligibility/binding preflight, proof at reviews/dossier_v3_r06_e2e_trial_20261130/deep_preflight.json on sandbox/dossier-v3-r06-e2e-proof-20261130-chat1. No autonomous external coordinator, full six-game Deep study, production enablement, or merge; all live V3 flags remain OFF. Route reviewed 2026-11-30 against source PR #513 and sandbox proof head faf02bf61aea1cc08c07f45bf2cba5872d5eb629.

- **2026-12-01 owner-authorized R06 activation (PR #529, not merged):** existing Scheduled Task `Taste Steam Review Dossier` / `6ab3fff7016881919ac6475022e31b5e` was reconfigured and enabled with fail-closed OFF-on-main gate. Source branch `implement/dossier-v3-r06-production-activation-01` stages `config/dossier_v3_scheduled_worker_prompt.md`, `config/dossier_v3_canonical_contract.json` activation flags, pinned sender check in `scripts/dossier_v3_canonical.py`, PR-only targeted CI and worker report `reviews/worker_reports/dossier-v3-r06-production-activation-01.md`. Runtime source route: exact main `taste_steam_review_dossier_work.json` ordered required item → one independent 18-field research table → connected GitHub `create_file` at V3 inbox → existing `ingest-dossier-v3.yml` → immutable V3 receipt/store → existing Deep work builder. Still no V3 live claim until PR merge and real scheduled GitHub candidate acceptance. Source route checked 2026-12-01 against main and PR #529 pre-report head `b1a7a826478afa42bcf70d10b88bbf5af8ca616e`; main feature flags remain OFF until accepted merge.

---

## Stale paid site catalogue since 2026-11-23: current-Store package grouping

- **Pending source:** [PR #543](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/543); no merge or live paid-site proof yet.
- **Source chain:** GitHub-owned collector/feed → `.github/workflows/build-pre-ai-store-snapshot.yml` → `scripts/build_pre_ai_store_snapshot.py` / `scripts/build_pre_ai_content_rules.py` → `scripts/build_pre_ai_family_graph.py` → full visual / read-only Pages.
- **Original blocker:** Nov 24–Dec 1 pre-AI failed on `Pre-AI family grouping differs from comparable validated control families`. Old `compare_control` compared partitioning against `data/cache/offer_family.validation.json`, independent of whether Store membership had legitimately changed.
- **User decision:** completely remove the historical purchase-family comparison, its outputs, its historical-control dependency and its tests. Do not retain it as an advisory report. Current family grouping is calculated solely from current Store/feed/rules; a package with unclassified members does not get forced into a discounted standalone game. Keep independently justified source-freshness checks.
- **Regression:** `scripts/test_pre_ai_family_current_packages.py` and PR-only `.github/workflows/validate-pre-ai-family-identity.yml`. CI uses full-history checkout only for separate existing visual-material fixture; that is unrelated to family-history comparisons.
- **Downstream:** verify fresh full paid visual and site-status after Director-authorized merge and subsequent GitHub-owned cycle. Giveaway-only, skipped full-build and isolated Pages artifact incident are not paid-catalog evidence.
- **Report:** `reviews/worker_reports/site-nov23-stale-preai-publication-repair-01.md`.

## Dossier V3 durable issue transport (implementation INACTIVE, 2026-12-01)
- Source base: main@854341d594c0524766ae527fe1de6df6f429ab91; review branch: feature/dossier-v3-durable-nonblocking-issue-queue-20261201. Checked on 2026-12-01.
- Entry: config/dossier_v3_issue_queue_contract.json (disabled); config/dossier_v3_issue_queue_runbook.md.
- Candidate intake: owner-authored issue title [DOSSIER-V3] App_<appid>--<snapshot>; body = exact 18-field JSON; no user-launched scheduler. GitHub Action .github/workflows/ingest-dossier-v3-issue-queue.yml drains ALL open exact issues under existing shared writer lock; scripts/dossier_v3_issue_queue.mjs parses, validates and independently classifies each.
- GitHub writes each candidate as a SEPARATE nonforce main Git tree/ref CAS; a failed per-game slot stays an OPEN GitHub Issue while later candidates proceed. The same shared-writer GitHub Actions job directly invokes existing scripts/dossier_v3_canonical.py ingest and scripts/build_progressive_pass2_work.py (no second dispatch event). The original ingest-dossier-v3.yml and canonical validator/receipt semantics stay unchanged. Shared writer workflows now use GitHub Actions concurrency `queue: max` (up to 100 pending runs; overflow still possible). Unprocessed open issues remain durable for owner event or explicit workflow_dispatch until live liveness is proven.
- Tests: scripts/test_dossier_v3_issue_queue.mjs, .github/workflows/validate-dossier-v3-issue-queue.yml. No live activation, semantic research or production verification from a draft PR.

---

## Deep Lite (2026-12-01; CHAT 3, source PR #552)

- **Authority:** `main` task `WORKER_TASK_DEEP_LITE_ONE_PASS_PILOT_PERMANENT_ACTIVATION_01.md` and `config/deep_lite_contract.json`. Feature branch `implement/deep-lite-one-pass-20261201-chat3`; worker report `reviews/worker_reports/deep-lite-one-pass-pilot-permanent-activation-01.md`.
- **Source → semantic:** `data/production/pre_ai/progressive_pass2_work.json` + exact accepted canonical V3 and pinned profile → `scripts/deep_lite.py::build_work` (new first, valid oldest prior Deep via accepted V3 backfill) → `data/production/pre_ai/deep_lite_work.json` → explicit user-launched manual analyst reads `config/deep_lite_worker_prompt.md`, emits a single ordered batch under the prepared inbox path.
- **Acceptance → site:** `.github/workflows/ingest-deep-lite.yml` → `scripts/ingest_deep_lite.py` (exact identity + V3 receipt, independent sibling quarantine) → `data/cache/deep_lite_state.json` → `progressive_personalization.build_state_index` → `priority_ranking` (Lite fit 0–56 + wishlist 0/4 + purchase 0–40) → `build-final-visual`/site.
- **Validation:** `reviews/deep_lite_pilot/20261201/submissions/App_*.json` six real qualitative one-pass evaluations; `.github/workflows/validate-deep-lite.yml`, `scripts/test_deep_lite.py`, PR exact HEAD. Pilot sandbox cannot itself authorize a live claim.
- **Cutover:** until approved PR merged to `main` and accepted manual live receipt/site readback, `main` remains legacy. Once active, old Fast/V1/V2 may remain in audit history but cannot serve current site ranking; manual Dossier V3 and its disabled scheduled task are untouched. Director merges source; worker does not self-merge.

## Deep Lite manual-only correction (2026-12-02)
- Independent pilot: `config/deep_lite_pilot_prompt.md` + `reviews/deep_lite_pilot/20261202/input.json` (read-only, no previous judgments).
- Manual production analyst: `config/deep_lite_worker_prompt.md` → GitHub-prepared `data/production/pre_ai/deep_lite_work.json` → one ordered `batch_<manual_manifest_id>.json` in existing inbox; `scripts/deep_lite.py::ingest_manual_batch` binds exact identity and preserves interval order; `scripts/ingest_deep_lite.py` accepts only new manual batches in live mode, never seeds archive. No scheduled semantic worker.

## Dossier V3 current manual priority view (2026-12-02)
- Immutable assignment source remains data/production/pre_ai/taste_steam_review_dossier_work.json; its snapshot, required identities, canonical validator and accepted receipts are unchanged.
- GitHub computes data/production/pre_ai/dossier_v3_manual_work.json via scripts/build_dossier_v3_manual_work.py from that source plus current-snapshot receipts/candidates, historical V3 receipt/store pairs and compatible legacy dossier state. View binds exact source blob and snapshot; never-researched first, then oldest latest research dates, unknown dates last in the refresh tier. Fresh evidence and previously submitted exact slots do not enter manual traversal.
- Existing shared-writer issue intake, direct intake and pre-AI preparation refresh the view; merging its source bootstraps the view without semantic research or issue drain. Manual worker freezes the view order at entry and preserves current source freshness and per-item duplicate checks. No new scheduler or independent assignment authority. Tests: scripts/test_dossier_v3_manual_work.py and existing V3 canonical validation workflow.

## Deep Lite compatible legacy evidence (2026-12-02)
- The same GitHub-owned `scripts/taste_steam_review_dossier_strict.py::inspect_accepted_legacy` gate controls Deep Lite reuse and the Dossier V3 manual work exclusion. Exact committed OLD bytes, AppID/title, current full strict quality checks and unchanged 20-day TTL; the specific #371 prompt clarification is accepted only with its original verified binding and full current validation. Lean still needs its enabled Deep gate and canonical receipt; no sandbox promotion. Current accepted V3 is preferred, independently eligible legacy can be used without writing a V3 or changing the semantic scoring algorithm. Validation: existing Deep Lite CI plus `scripts/test_deep_lite_legacy_compatibility.py` (real historical acceptance timestamps and current census; no production writes).


## Dossier V3 local JSONL batch transport — explicit diagnostic tests only (2026-12-03)

- Contract: config/dossier_v3_batch_transport_contract.json; launcher config/dossier_v3_batch_worker_prompt.md; same existing readR06Start + scripts/dossier_v3_batch_bridge.js readR06BatchOccupancy/publishLocalBatch. Frozen up-to-40 GitHub-selected identities, independent R06 research + local fsync per game, one create-only digest-bound JSONL to main; no GitHub calls during semantic loop.
- GitHub: .github/workflows/ingest-dossier-v3-batch.yml, same writer lock -> scripts/dossier_v3_batch_transport.py stage (owner event, immutable first-parent source pin, exact projection and per-item current eligibility, one-add candidate commits) -> unchanged scripts/dossier_v3_canonical.py ingest -> canonical receipts + Deep -> terminal batch report and manual projection refresh. Explicit owner recovery exact existing batch_path only; no scheduler. Normal Issue mode is the default; batch is test-only.
- Regression: scripts/test_dossier_v3_batch_transport.py, scripts/test_dossier_v3_batch_bridge.mjs, .github/workflows/validate-dossier-v3-batch.yml. Cross-turn file bridge verified with 398613-byte 40-table test artifact, actual Git blob 58dccdf8b6162041a5303d995f3b11f02c9ec246; Library bridge verified with explicit owner permission; full 398613-byte test read and Git blob checksum matched, transient 504 recovered by repeat upload. Source branch implement/dossier-v3-local-batch-20261203-chat1; report reviews/worker_reports/dossier-v3-local-batch-20261203.md. PR #813 merged with 10/10 checks. Real batch c8608fdb: 8/40 research rows, 6 accepted directly, 2 already accepted through concurrent Issues; workflow 47145563126 success. Owner decision: retain batch for explicit tests only, restore default Issues, no permanent adoption until reliable full 40-game research at unchanged quality and separate owner approval.


## Dossier V3 RESUME — one ready read, durable Library checkpoints (2026-12-04)

- Explicit owner test only, normal Issue route retained. Authority: config/execution_ownership_contract.json#explicit_manual_semantic_worker_chats.dossier_v3_manual_40_trial.conditional_persistent_resume; self-contained data/production/pre_ai/dossier_v3_resume_ready.json, produced by scripts/build_dossier_v3_resume_ready.py under existing shared writer from committed projection, exact slot/Issue/batch occupancy. No separate queue or new scheduler.
- Worker: config/dossier_v3_resume_worker_prompt.md plus unchanged research section and reviewed bridge embedded in ready file. Exactly first up to 40 identities; persistent immutable cumulative Library checkpoints under /Dossier-R06-RESUME; recovery of exact prior bytes at next explicit launch; one normal read and one batch write, zero GitHub calls in research. Extra exact recovery reads/writes only when necessary. Existing canonical intake and Deep unchanged.
- Existing projection persistence and atomic pre-AI commit publish ready against a real ancestor pin; blocked view replaces stale assignment on failed checks. Tests: scripts/test_dossier_v3_resume_ready.py in existing batch validation. Report: reviews/worker_reports/dossier-v3-resume-two-call-20261204.md. Source CI and post-merge real ready/Library/receipt verification required, no claim of 40-game reliability.

- 2026-12-04 owner continuation correction: actual recovery of 22/22 preserved rows from Library succeeded (commit fbea30fc58a69aea34273cf755af8253e6c32c9a; intake run 47322089188). Instead of a second manual launch after sending old work, RESUME now uses a narrow START-only confirmation window (up to eight ready reads, 30-second spacing) and proceeds with the next GitHub-issued up-to-40 fresh assignment in the same invocation once prior terminal outcome and ready view are confirmed. No polling during research or after final fresh batch; no scheduler or semantic retries. Report reviews/worker_reports/dossier-r06-resume-continue-after-recovery-20261204.md.
- 2026-12-08 owner correction (source PR): Library checkpoint after each game, bounded exact-file reconciliation and up to three identical upload attempts. Resume incomplete original plan/snapshot/pin and research missing positions before publication; only complete original 40-item assignment (or GitHub-issued smaller exhausted final assignment) can be sent. Real STOP retains incomplete active plan; already submitted legacy partial batches use existing terminal recovery, never duplicated. Canonical rules: launcher and conditional_persistent_resume ownership grant. No writer, research depth, scheduler or production changes.


## Deep Lite lossless shared anchors (2026-12-05)

- GitHub-owned live work serialization: `scripts/deep_lite.py::{compact_work,expand_work,dump_work}`; publish one full ordered `reference_anchors` array at top-level, no per-item duplicate. `build_work` and semantic acceptance remain expanded V1 internally; `scripts/ingest_deep_lite.py` expands legacy/compact files before historical manifest hash proof. Existing ID, submission path, profile/Dossier pin, relative order and scoring unchanged. Empty queue and legacy snapshots supported; mixed/different anchor lists fail closed. Existing contract push wakes existing writer, no new schedule. Test archived real six and current live work round-trip in existing CI. Report `reviews/worker_reports/deep-lite-shared-reference-anchors-20261205.md`.


## Deep Lite RESUME (2026-12-06, CHAT 4)
- `config/deep_lite_resume_worker_prompt.md` + `scripts/deep_lite_resume_bridge.js::directResume` run exact pinned assignment, append-only Library checkpoints, comparative insertion and sealed batch reconstruction inside JavaScript Code Mode. No live Python, full plan file or manual plan/batch transfer. V1 journal recovery retained; same calibration reuses exact keys; profile/Dossier changes change key; anchors allow placement-only evidence reuse. CI `scripts/test_deep_lite_resume_direct.cjs` plus retained V1 tests. Existing GitHub ingest/scoring/purchase/schedule unchanged. Director merge and real cross-chat verification required.

## Deep Lite RESUME — durable ready batch (2026-12-08)
- `config/deep_lite_resume_worker_prompt.md` -> `scripts/deep_lite_resume_bridge.js::prepareReady/reconcile` -> `scripts/deep_lite_resume_pack.cjs`: exact ordered recipe, raw immutable checkpoint materialization only if missing, digest-bound complete Library ready file; retry reads only ready file and existing history checks, never rebuilds. Old sealed intent migrates once; no schedule/scoring/acceptance changes. Regression `scripts/test_deep_lite_resume_direct.cjs`; report `reviews/worker_reports/deep-lite-resume-durable-ready-batch-20261208.md`.


### V3-only public purchase route (2026-12-09; implementation PR #924, base e7d642883457dbbe6a9ad8129960140945527fcc)

`scripts/purchase_v3_publication.py` validates commercial evidence and attaches V3; `scripts/build_final_visual_payload.py::project_v3_catalog` binds full-scope cards, then seals exact verified view. A later existing full/partial paid publication may carry that one compatible sealed view unchanged as stale; unknown/expired offers are filtered in the read-only browser. `web/progressive-personalization-ui.js::selectCatalogItems` never selects top-level legacy items; app labels unavailable/historical prices and preserves local settings. Legacy `priority_ranking.py` / `final_ranking_policy.json` remain internal compatibility for existing producers/validators, not public selection. No schedule change. Existing historical records remain intact.

Initial migration only: `recover_registered_legacy_view` verifies the exact existing fallback and archived canonical V3 commit/parent/blob, original commercial hashes and scoring compatibility. It does not collect or search history, and it refuses changed or unverified initial states. Existing CI uses actual historical Git bytes at frozen clock.

V3 input: `prepare_personal_projection` -> `priority_ranking.stamp_personal_projection` / `build_personal_breakdown` -> `purchase_v3_publication.attach_view`. Only after V3 scoring: `apply_legacy_purchase_order` -> `stamp_legacy_purchase_diagnostics` / old cap and internal consumers. Existing legacy wrapper remains for partial producers. Tests explicitly fail if purchase scoring is called during shared personal preparation and compare original historical score breakdown.

Live V3-only producer retirement: full `build_final_visual_payload.main` uses independent personal projection then V3 attach/project/seal; `cap_v3_family_projection` retains only current V3 anchor family rows in the bounded non-public compatibility envelope (no V2 purchase scores). Scoped commercial/media `refresh_v3_family_projection` never recalculates a ranking; existing verified view is carried/cleared, then current-only family cap. Giveaway-only keeps paid bytes untouched. `build_ranking_review` and `build_ranking_lookup` read `verified_diagnostic_cards` and exact V3 offers/provenance, not old top-level items. Historical helpers/tests remain for archive/independent inactive two-stage readers. No new writer or workflow.

## Deep Lite RESUME — minimal transport (owner correction 2026-12-09)
- Canonical launcher `config/deep_lite_resume_worker_prompt.md`, `scripts/deep_lite_resume_bridge.js::lightResume`: filename metadata for last sequence, exact saved keys and ordinal interval; one create-only Library upload per result with no post-save confirmation or retry; old V1/V2 headers read only when necessary for comparative placement. One actual row assembly and create-only GitHub batch, no local checksums, ready-file duplication or prior-submit history lookup. Old sealed transport retains compatibility via `directResume`. GitHub retains canonical validation, scoring and acceptance. Source-only PR; existing Library files and production untouched. Regression in `scripts/test_deep_lite_resume_direct.cjs`; report `reviews/worker_reports/deep-lite-resume-minimal-transport-20261209.md`.

## Deep Lite sale-period refresh (2026-12-10; main base ca732126d29a8f2fe85d65628cc8058c3081ca4b)

Authority: config/deep_lite_contract.json#sale_episode_policy, registration #935. Exact App sale observations: data/production/pre_ai/store_snapshot.json and first-parent Git history; build_pre_ai_store_snapshot.py::choose_option / fetch_batches. Offer-level fixed-package history is not proof of game-wide absence. scripts/deep_lite_last_accepted.py::{classify_sale_episode, profile_only_input, compatible_current_evidence} -> scripts/deep_lite.py::_accepted_matches -> build_work and accepted_current_index -> progressive_personalization and build_site_status. Existing work manifest carries derived temporal binding (not independent state or a semantic result). Historical intake: ingest_deep_lite.py::committed_manual_work -> original-pin same-sale intake and immutable receipt. Test: scripts/test_deep_lite_last_accepted.py including frozen real main census. Report reviews/worker_reports/deep-lite-sale-episode-profile-refresh-01.md. No live execution or scheduler change; exact source PR CI required.

## Deep Lite RESUME — ChatGPT Pages (owner correction 2026-12-10)
- Актуальный маршрут, заменяющий обычный Library transport выше: `config/deep_lite_resume_worker_prompt.md` -> private ChatGPT Page (один append-only JSON-блок на игру) -> read-only adapter к неизменному `scripts/deep_lite_resume_bridge.js::lightResume` -> один create-only GitHub batch. Контейнер и новый Library upload исключены; старые немигрированные журналы и архивы — только legacy compatibility, мигрированный backup не отправлять повторно. Профиль, scope, проверка, scoring и acceptance принадлежат GitHub. Пилот 5/5 без потерь; перенос 12 строк и dry-run исходного old-profile manifest успешны; реальная отправка не запускалась. Канонические разрешения в `config/execution_ownership_contract.json` и `config/deep_lite_contract.json`.

## Deep Lite RESUME — immutable reserved batches (owner decision issue 943)

- `scripts/persist_deep_lite.sh` existing canonical writer → `scripts/ingest_deep_lite.py` → `scripts/deep_lite_reserved_batches.py`: immutable `ready_<sequence>_<manifest>.work` beside existing `batch_<manifest>.json` result. Existing live `deep_lite_work.json` remains GitHub-owned eligibility/intake projection, never a new analyst assignment on resume. Existing writer non-force transaction reserves distinct AppIDs, releases terminal intake, and issues further groups in original order. `committed_manual_work` and `deep_lite_last_accepted.py` resolve original ready issuance from Git history; original score and sale proof unchanged. `scripts/deep_lite_resume_bridge.js::nextReservedBatch` only at new batch boundary; `recoverReservedSubmission` only narrow interrupted-full handoff recovery. `config/deep_lite_resume_worker_prompt.md` holds exact ready path/pin in active Page, resumes same work. Legacy prompt isolated. Developer regressions `scripts/test_deep_lite_reserved_batches.py` and `scripts/test_deep_lite_reserved_delivery.cjs` run in existing Deep Lite CI. Permanent owner approval guard: canonical contracts and PROJECT_DECISIONS.md.

## Dossier / Deep Lite — ordinary refresh and bundle-only history (2026-12-13)

Authority: `WORKER_TASK_DOSSIER_DEEP_LITE_REFRESH_POLICY_BUNDLE_REUSE_01.md`, `config/deep_lite_contract.json#refresh_policy` and canonical Dossier policy. Supersedes the earlier current-result TTL/hash/unknown-sale hold and private continuity portions of the compatible legacy/sale-period/bundle-relevance routes above; old genuine receipts are replayed under their original contract. Fixed daily Dossier source → `build_dossier_v3_manual_work.py::build_projection` → exact current V3 or independently validated OLD/Lean historical gate; ordinary eligible scope uses the owner-approved #981 native review-category policy instead of age-only semantic expiry; private historical coverage remains first-only and never claims freshness. Existing StoreBrowse filtered global enum → committed shortlist index native_review_observations → dossier_review_category.py original/first-monitoring baseline → manual projection; missing/stale/conflicting category cannot schedule work. Original receipt/transport TTL and exact evidence gates stay separate. Ordinary aged evidence for new Deep requires an exact immutable historical_dossier_authorized work binding. PASS2 source and `deep_lite.py::_current_v3_backfill` → `_accepted_matches` → `build_work`, current coverage/index and visual publication. Ordinary repeat needs BOTH distinct App sale and changed profile; private history needs neither. New work still requires valid original evidence. `ingest_deep_lite.py::committed_manual_work` → immutable reserved original proof in `deep_lite_last_accepted.py::reserved_history_proof` → original-score historical acceptance and independent receipt replay; `historical_legacy_blob` and Lean receipt validator can recover exact original committed bytes, not arbitrary fallback. Existing GitHub control plane and analyst transport unchanged. Report: `reviews/worker_reports/dossier-deep-lite-refresh-policy-bundle-reuse-01.md`.


### 2026-12-24 — volume QA and early positive ownership gate

`steam_partial_publish_runner.py` and legacy `steam_production.py` no longer emit the obsolete volume flag; `build-mailing-feed.yml`, `build_feed_ingest_validation.py`, `build-store-state-validation.yml`, canonical mailing and feed integrity contracts no longer consume or require it. `build-pre-ai-store-snapshot.yml` already refreshes the owned snapshot before `build_pre_ai_family_graph.py`; that graph now removes exact positively owned offers before creating taste subjects, with source hash/count/key evidence. Existing test route `validate-pre-ai-family-identity.yml` (frozen feed integrity + family regressions). No production data is edited by the source PR.

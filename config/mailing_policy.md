# GAME-DEALS-MAILING v1.22

`config/mailing_policy.json` — канонический источник общих правил отбора и production. `config/final_ranking_policy.json` — специализированный канонический контракт финального `priority_rank` и имеет приоритет над историческими sorting-массивами общего policy. `config/daily_execution_contract.json` — канонический источник расписания и способа получения результата. Этот файл — только краткое человекочитаемое описание.

## Текущая модель выполнения

- Суточный смысловой production выполняется по ночному регламенту в **01:00 Europe/Samara**.
- После завершения текущего production и закрытия AI taste queue формируется готовый `data/production/visual/current.json`.
- Отдельная рассылка/доставка в **08:00 отменена** и не должна создаваться заново.
- Пользователь открывает визуализацию сам в любое удобное время в течение дня; она показывает уже подготовленный замороженный суточный snapshot.
- Открытие/refresh витрины не запускает Steam/Store/SteamDB/web lookup и не пересчитывает taste, deal, eligibility/family, risk, reasons или `priority_rank`.

## Что исправляет v1.9

### 1. Taste fit стал строже

В v1.8 цена и скидка уже были отделены от вкуса, но semantic threshold оказался слишком мягким: generic tags позволяли получить слишком много положительных «аналогий».

В v1.9 действует `taste-v2`:

- цена, скидка, reviews, popularity, SteamDB и историческая цена полностью запрещены в taste verdict;
- `strong_fit`, `strong_niche_fit`, `recent_fit`, `high_confidence_adjacent` — только recall/audit flags, не taste evidence;
- `core_fit_count` — recall context, не положительный taste evidence;
- generic tags (`Action`, `Adventure`, `RPG`, `Singleplayer`, `Story Rich`, `Open World`, `Horror`, `Exploration` и т.п.) сами по себе не считаются содержательными сигналами;
- каждое положительное evidence должно связывать **конкретное свойство игры** с **конкретным якорем/устойчивым паттерном канонического профиля**;
- для `moderate+` нужен либо минимум один high-specificity механический/структурный якорь + независимый второй содержательный плюс, либо минимум три независимых specific signal из разных факторов профиля;
- хотя бы один плюс обязательно должен относиться к gameplay/mechanics/structure, а не только к теме, сюжету или визуалу;
- неизвестные свойства игры нельзя придумывать;
- audit использует тот же порог и не может его снижать.

Никаких whitelist конкретных игр и control-game names в policy нет.

### 2. Taste-cache теперь имеет ранний обязательный checkpoint

Файл: `data/cache/taste_fit.json`.

Cache hit возможен только при совпадении:

- exact production key;
- Git blob SHA `gaming_taste_live.json`;
- `taste_model_version` (`taste-v2`);
- price-blind fingerprint.

Главное новое правило: после того как все taste-cache misses получили окончательные post-audit verdict, pipeline **обязан сразу записать изменённый taste-cache одним GitHub write** — ещё до content eligibility, family resolution, Store, SteamDB, deal-quality и sorting.

Это сделано специально, чтобы длинный внешний этап больше не мог уничтожить уже выполненную работу по 597 кандидатам при timeout.

### 3. Остальные правила сохранены

- полный daily snapshot, не delta и не raw TOP-N; **после** полной eligibility/family/ranking-обработки витрина публикует не больше 100 текущих платных предложений; внутренняя область Deep никогда не ограничена 100 и пересчитывается после принятых Deep-результатов;
- платный Steam Kazakhstan discovery — полный детерминированный проход `games` (`category1=998`), включая независимые `Sub_` комплекты; **без** самостоятельного поиска `DLC` до подключения библиотеки купленных игр. Скидка >= 50%, цена <= 4500 KZT; KZ `maxprice` разрешено доверять только после bounded live boundary-validation; `category1=21` и `category1=996` не обходятся; содержимое комплектов (включая входящие DLC) по-прежнему проверяет независимый package route;
- source-side minimum-discount параметр не предполагается: 50% применяется к распарсенной строке до review enrichment;
- free/giveaway остаётся отдельным lane и не удаляется paid-only фильтрами;
- completed не является auto-exclude;
- wishlist не discovery, не taste proof и не ownership proof;
- DLC/chapter не рекомендуется самостоятельно по умолчанию;
- одна итоговая строка на purchase family с лучшим App/Sub/edition/bundle вариантом;
- свежий production snapshot подтверждает current price/discount;
- Store live только условно;
- SteamDB только history после персонального отбора;
- SteamDB legacy cache v1 читается, writer v2 поддерживает `confirmed_min`, `previously_free`, `unavailable_exact_history`;
- negative history cache TTL — 14 дней только для реально подтверждённо отсутствующей exact history;
- blocked/timeout/tool failure не записываются как negative-cache;
- runtime SteamDB cache count всегда `len(entries)`;
- historical 0 = `previously_free`, не платный минимум;
- единый provider+exact-key registry запрещает повторные Store/SteamDB lookup;
- исключённые позиции пользователю не показываются;
- upcoming — максимум одно ближайшее релевантное событие;
- финальный автоматический `priority_rank` задаётся только `config/final_ranking_policy.json` и рассчитывается один раз после refinement; rationale см. `PROJECT_DECISIONS.md`.

## Current games/Sub-only paid source (STEAM-DLC-SCOPE-002, 2026-11-09)

Canonical scope `game_and_independent_sub_without_standalone_dlc_v1` uses one complete KZ games sale partition `category1=998` (discount >=50%, price >0 <=4500 KZT), including independent `Sub_` package identities. The standalone DLC relation lane is explicitly disabled: zero `appdetails` parent or child calls and zero standalone DLC candidates. This is an intentional user-approved source-scope change, not a failed relation lookup: `relation_complete=null`, `scope_complete=true` only for the **new** games/Sub scope. `category1=21` and broad `category1=996` remain forbidden. Steam review/quality gates and the family/Deep top-100 semantics are unchanged. Verified package contents, which may include DLC members, remain in their separate source path. Future owned-game DLC lookup requires its own approved policy change; historical semantic caches are not removed. A fresh current source generation and matching downstream publication are required before declaring production cutover successful.

## Candidate volume and ownership eligibility (owner decision 2026-12-24)

Candidate count is descriptive, not an ingest quality gate. The obsolete 800-offer
`needs_tuning` producer field and its QA/consumer requirements are removed without
replacement. Existing complete coverage, review, exact-file and price gates remain.

Before purchase-family formation and subsequent personal analysis, use the existing
validated owner Steam entitlement snapshot to exclude exact owned base-game AppIDs
and exact owned package IDs. Unknown or mixed packages are not excluded solely
because their representative AppID is owned. Absence from the incomplete snapshot
is not proof of nonownership. Missing/invalid snapshot blocks family generation;
failed API refresh preserves the last valid snapshot. No standalone DLC expansion,
semantic cache deletion, ranking change or new scheduler.

## Additive game ownership refresh (owner decision 2026-12-15)

The existing pre-AI commercial producer uses the owner-approved minimized
`config/steam_owned_library.json`. Before a new verified commercial source
is collected, its existing workflow may obtain the owner-confirmed KentRAP
game list via Steam Web API (ResolveVanityURL + GetOwnedGames, excluding
played free games, with repository secret STEAM_API_KEY). This is an additive
positive-evidence refresh only: union the returned AppIDs with previously
known AppIDs, preserve every existing AppID and PackageID, never infer
nonownership from absence, and never replace the manual package/DLC evidence.
The manual export's observation date remains unchanged; separate exact
effective-snapshot hash, last successful API observation, account binding
digest and cumulative API-added AppIDs are stored in
`data/production/pre_ai/steam_owned_api_refresh.json`, with incomplete coverage
explicit. Missing credentials, unavailable or malformed responses, identity
mismatch or invalid prior provenance preserve the last valid list. No
same-source refresh, independent writer, scheduler, retries, or new DLC lane.
Only the existing early atomic commercial commit may persist the refreshed
list and its provenance together with the bound commercial projections.
Append-only intentionally does not auto-remove refunded/revoked/expired
licenses; owner correction requires explicit reconciliation. No completeness
or checkout-verified price claim. Purchase V3 exclusion and mixed-bundle
semantics are unchanged.

## Historical targeted current-sale DLC lane (superseded in active paid discovery)

The earlier `eligible_base_targeted_dlc_and_independent_sub_v3` scope traversed the same games/Sub partition and fetched parent-linked DLC `appdetails` for eligible bases. This path is retained only for historical diagnosis and future DLC-specific tests, and is **not** part of active paid source completeness after 2026-11-09.


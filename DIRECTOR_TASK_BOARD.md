# DIRECTOR TASK BOARD

**Canonical forward registry for the website:** `config/director_task_plan.json`. When Director/worker tooling assigns, adds, closes or reorders forward tasks, update this registry **in the same change** as the current Board planning section. The registry is the one machine-readable task source; historical accepted Board sections must not be parsed as live tasks. Check with `python scripts/test_site_tasks.py` and `python scripts/build_site_tasks.py --output /tmp/tasks.json`. New forward task filenames in the current Board lanes/Deep map fail validation until registered. No new scheduler is involved.


`DIRECTOR_HANDOFF_CURRENT.md` is the required compact entry point for the next Director chat. Do not reconstruct context by broadly scanning GitHub; read the handoff + current top Board state, then inspect only exact files needed for the user's current request.

## НОВЫЕ НАЗНАЧЕНИЯ — Dossier и Pre-AI, 2027-01-02 (Самара)
- **НОВЫЙ ЧАТ — ЧАТ 1**: `dossier-site-queue-progress-regression-20270102-01` → `WORKER_TASK_DOSSIER_SITE_QUEUE_PROGRESS_REGRESSION_20270102_01.md`. Владелец одобрил ограниченную диагностику и исправление. Исправить недоступность прогресса очереди Dossier после обновления счётчика принятых результатов.
- **НОВЫЙ ЧАТ — ЧАТ 2**: `pre-ai-recurring-timeout-20270102-01` → `WORKER_TASK_PRE_AI_RECURRING_TIMEOUT_20270102_01.md`. Владелец одобрил ограниченную диагностику и исправление. Устранить повторный сбой штатного Pre-AI и подтвердить прохождение цепочки публикации на воспроизводимых входах.
- Работы изолированы; пересечение файлов согласовывать с директором. Визуал не менять без согласия.

## НОВОЕ НАЗНАЧЕНИЕ — статистика Dossier, 2027-01-01
- **НОВЫЙ ЧАТ — ЧАТ 1**: `dossier-site-today-statistics-20270101-01` → `WORKER_TASK_DOSSIER_SITE_TODAY_STATISTICS_20270101_01.md`. Владелец одобрил исправление обновления статистики и счётчика сегодня. Предыдущий worker сдал PR 1037.

## НОВОЕ НАЗНАЧЕНИЕ — остановка обновления сайта, 2027-01-01
- **НОВЫЙ ЧАТ — ЧАТ 1**: `pre-ai-pass2-publication-recovery-20270101-01` → `WORKER_TASK_PRE_AI_PASS2_PUBLICATION_RECOVERY_20270101_01.md`. Владелец одобрил диагностику и исправление подтверждённых дефектов PASS 2 и публикации. Предыдущая задача завершена PR 1035.

## НОВОЕ НАЗНАЧЕНИЕ — сокращение Dossier, 2026-12-30
- **НОВЫЙ ЧАТ — ЧАТ 1**: `dossier-pre-ai-selectivity-recon-20261230-01` → `WORKER_TASK_DOSSIER_PRE_AI_SELECTIVITY_RECON_20261230_01.md`. Владелец одобрил RECON без изменений алгоритма, очереди или глубины исследования. Предыдущая очистка Deep Lite успешно завершена run 52796826188.

## РЕГИСТРАЦИЯ — King's Bounty и аудит 18 часов, 2026-12-30
- **СУЩЕСТВУЮЩИЙ ЧАТ 2**: `kings-bounty-catalog-date-recon-20261230-01` → `WORKER_TASK_KINGS_BOUNTY_CATALOG_DATE_RECON_20261230_01.md`. Владелец расширил диагностику проверкой и исправлением устаревших ограничений 18 часов; PR реализации 1027. Согласование регистрации с текущей доской вместо конфликтующего регистрационного PR. ЧАТ 1 отдельно ведёт очистку очереди.

## НОВОЕ НАЗНАЧЕНИЕ — полгода между разборами и приоритет комплектов, 2026-12-29
- **НОВЫЙ ЧАТ — ЧАТ 1**: `deep-lite-six-month-top100-queue-20261229-01` → `WORKER_TASK_DEEP_LITE_SIX_MONTH_TOP100_QUEUE_20261229_01.md`. Пользователь поручил шестимесячный интервал, приоритет комплектов из топ-100 и безопасное обновление текущей очереди с приёмом уже начатых разборов.

## НОВОЕ НАЗНАЧЕНИЕ — проверка ежедневной передачи, 2026-12-29
- **СУЩЕСТВУЮЩИЙ ЧАТ 2**: `daily-handoff-incomplete-check-20261229-01` → `WORKER_TASK_DAILY_HANDOFF_INCOMPLETE_CHECK_20261229_01.md`. Пользователь согласовал диагностику ошибки незавершённых данных и исправление доказанного дефекта без ослабления проверок и изменения расписания.

## НОВОЕ НАЗНАЧЕНИЕ — подготовка свежих скидок, 2026-12-28
- **СУЩЕСТВУЮЩИЙ ЧАТ 2**: `pre-ai-discovery-stale-failure-20261228-01` → `WORKER_TASK_PRE_AI_DISCOVERY_STALE_FAILURE_20261228_01.md`. Пользователь поручил выяснить причину ошибки источника и исправить подтверждённый технический дефект с сохранением проверок качества.

## НОВОЕ НАЗНАЧЕНИЕ — актуальность скидок 30 часов, 2026-12-28
- **НОВЫЙ ЧАТ — ЧАТ 2**: `site-commercial-freshness-30h-20261228-01` → `WORKER_TASK_SITE_COMMERCIAL_FRESHNESS_30H_20261228_01.md`. Владелец согласовал 30 часов для текущих коммерческих данных с проверкой срока скидки и совместимостью существующих привязок. Без изменения расписания и неутверждённого визуала.

## НОВОЕ НАЗНАЧЕНИЕ — очистка пакетов Deep Lite, 2026-12-28
- **СУЩЕСТВУЮЩИЙ ЧАТ 1**: `deep-lite-reserved-prune-inflight-20261228-01` → `WORKER_TASK_DEEP_LITE_RESERVED_PRUNE_INFLIGHT_20261228_01.md`. Пользователь поручил убрать подтверждённые лишние повторы и сохранить приём уже начатых разборов. Учесть смешанные пакеты и конкурентный приём.

## НОВОЕ НАЗНАЧЕНИЕ — ложные повторы Deep Lite, 2026-12-27
- **НОВЫЙ ЧАТ — ЧАТ 1**: `deep-lite-reserved-receipt-fix-20261227-01` → `WORKER_TASK_DEEP_LITE_RESERVED_RECEIPT_FIX_20261227_01.md`. Пользователь поручил ограниченное исправление после отчёта #1010. Не менять существующие резервирования, политику, расписания и визуал.

## ЗАВЕРШЕНО — снятие лимита Steam feed и исключение купленных игр, 2026-12-25
- `steam-feed-uncapped-owned-pre-ai-20261224-01` → `WORKER_TASK_STEAM_FEED_UNCAPPED_OWNED_PRE_AI_20261224_01.md`: регистрация #1002 принята 0941afc6841af9ac068d9abf657c33d5b3b8596e; source #1001 принят 1359823559eb3f85c7ec7f5b840cc572eb9b3fac (7/7 exact HEAD 308e66722ddf512a7a425cc329e0f06ac664c903 workflows). Владелец прямо поручил исправить регистрацию и принять source. ЧАТ 1 свободен; повторный запуск worker не нужен. Live штатная активация ещё не проверена, ручной production не разрешён. ЧАТ 2 свободен после #1000; его запись не изменяется.

## РЕТРОСПЕКТИВНАЯ РЕГИСТРАЦИЯ — уже сданное исправление Steam feed, 2026-12-25
- **ЧАТ 1 — финальная сдача, номер свободен**: `steam-feed-uncapped-owned-pre-ai-20261224-01` → `WORKER_TASK_STEAM_FEED_UNCAPPED_OWNED_PRE_AI_20261224_01.md`. Владелец 24 декабря прямо поручил снять лимит 800 без замены и исключать купленные игры перед персональным анализом; 25 декабря явно поручил исправить отсутствие регистрации и принять существующий PR #1001. Не запускать новый worker: отчёт сдан, source PR ожидает формального принятия. Не разрешены production, deploy, изменение расписаний, scoring или UI.
- ЧАТ 2: ранее сданный #1000 принят; номер свободен. Независимые задачи не меняются.

## НОВОЕ НАЗНАЧЕНИЕ — восстановление зимнего каталога, 2026-12-22
- **НОВЫЙ ЧАТ — ЧАТ 1**: `steam-feed-winter-quality-20261222-01` → `WORKER_TASK_STEAM_FEED_WINTER_QUALITY_20261222_01.md`. Установить точную причину needs_tuning и устранить доказанный технический дефект без ослабления качества. Владелец одобрил параллельное назначение. Предыдущие задачи #997 и #995 завершены; новые физические чаты. Без production и изменения policy.
- **НОВЫЙ ЧАТ — ЧАТ 2**: `pre-ai-winter-timeout-20261222-01` → `WORKER_TASK_PRE_AI_WINTER_TIMEOUT_20261222_01.md`. Устранить доказанное узкое место pre-AI при полном объёме зимней распродажи с сохранением результатов и проверок. Владелец одобрил параллельное назначение. Предыдущие задачи #997 и #995 завершены; новые физические чаты. Без production и изменения policy.

## НОВОЕ НАЗНАЧЕНИЕ — устойчивость сбора скидок Steam, 2026-12-18
- **НОВЫЙ ЧАТ — ЧАТ 1**: `steam-discovery-sort-count-reliability-20261218-01` → `WORKER_TASK_STEAM_DISCOVERY_SORT_COUNT_RELIABILITY_20261218_01.md`. Владелец одобрил диагностику и устранение сбоя сортировки Steam с сохранением гарантий качества, без новых расписаний и самостоятельного запуска production. Чат 1 свободен после сдачи задачи ownership API.

## НОВОЕ НАЗНАЧЕНИЕ — убрать повторяющиеся подписи исторического каталога, 2026-12-16
- **НОВЫЙ ЧАТ — ЧАТ 2**: `site-historical-catalog-label-cleanup-20261216-01` → `WORKER_TASK_SITE_HISTORICAL_CATALOG_LABEL_CLEANUP_20261216_01.md`. Владелец прямо ответил «Назначь» на удаление повторяющихся «Было» и «Разбор на дату снимка» с сохранением одного предупреждения над списком с датой последней подтверждённой цены. Bounded IMPLEMENT только согласованных подписей, без прочих визуальных изменений, перерасчётов, смены условий исторического V3, production/deploy или расписаний. Владелец также отдельно потребовал предварительное согласование любого изменения визуала существующих элементов сайта.
- `site-verified-catalog-age-continuity-20261215-01` принят #991 merged в main, 10/10 workflows exact HEAD ae6b3845184926f28765feb7af955a258bc0138a; финальная сдача CHAT 2 состоялась; владелец уточнил, что прежний физический чат удалён, номер переиспользуется в НОВОМ чате. Новая задача независима от CHAT 1 ownership API.

## НОВОЕ НАЗНАЧЕНИЕ — непрерывность отображения проверенного каталога, 2026-12-15
- **НОВЫЙ ЧАТ — ЧАТ 2**: `site-verified-catalog-age-continuity-20261215-01` → `WORKER_TASK_SITE_VERIFIED_CATALOG_AGE_CONTINUITY_20261215_01.md`. Владелец прямо назначил ЧАТ 2 решить исчезновение списка сайта после 18 часов, после предложения разделить свежесть формирования и отображения. CONTRACT + bounded IMPLEMENT: проверенный V3 last-good с честными историческими ценами, известным действующим сроком скидки и исходной датой, без ослабления producer 18h/identity/receipt/validation, без V2, новых запросов, schedule, production dispatch или рейтинговых изменений. Реальный pinned Dec15 replay и exact-HEAD CI. Предыдущий ЧАТ 2 #985 завершён, номер переиспользуется в новом физическом чате по прямому указанию владельца. ЧАТ 1 ownership API отдельно, не менять.

## НОВОЕ НАЗНАЧЕНИЕ — исключение купленных игр Steam, 2026-12-15
- **НОВЫЙ ЧАТ — ЧАТ 1**: `site-owned-steam-games-exclusion-20261215-01` → `WORKER_TASK_SITE_OWNED_STEAM_GAMES_EXCLUSION_20261215_01.md`. Владелец сообщил о купленной REMNANT II (AppID 1282100, Standard Edition, 282 ₽, rank 20) и ответил «Да» на поиск и устранение причины, проверку актуальности списка приобретённых игр и других утечек. RECON + bounded IMPLEMENT только подтверждённой системной ошибки исключения базовых игр в существующем GitHub-owned маршруте; при необходимости нового источника/полномочия — NEEDS_OWNER_DECISION. Не расширять DLC, не менять рейтинг, семантические записи, расписания или production. ЧАТ 2 #985 финально сдал, PR merged; номер свободен. Независимые задачи не менять.

## НОВОЕ НАЗНАЧЕНИЕ — регрессия скорости сборки сайта и масштабирование архива
- **НОВЫЙ ЧАТ — ЧАТ 2**: `site-visual-history-scaling-regression-20261215-01` → `WORKER_TASK_SITE_VISUAL_HISTORY_SCALING_REGRESSION_20261215_01.md`. Владелец ответил «Да» на сравнение старого/нового кода на одинаковых данных, выявление повторных проверок Dossier/Deep, замедления обработки наборов и масштабирование 2x/5x/10x. RECON + bounded IMPLEMENT, устранить доказанные узкие места без изменения тайм-аутов, правил, рейтинга, проверок, сетевых запросов, расписаний или production. Успешный и отменённый реальные запуски оба после #982; причинность требует измерений. Использовать #962/#982, реальный frozen full-build/parity и exact-HEAD CI.
- `nightly-collector-github-only-reliability-recon-01` RECON завершён #978 NEEDS_OWNER_DECISION, не внедрять его рекомендации в этой задаче; старый ЧАТ 2 достиг лимита, освободить слот. `dossier-review-category-refresh-policy-01` принят #982 merged 3b848e22e4c0fb78fefb96cc173ee4bfc552785a, 17/17 CI, live очередь 222→207, индекс нового сбора содержит 332 native observations. Закрыть только эти два ID. ЧАТ 1 свободен; #980 не менять.

## НОВОЕ НАЗНАЧЕНИЕ — Dossier по изменению категории отзывов Steam вместо 20 дней
- **НОВЫЙ ЧАТ — ЧАТ 1**: `dossier-review-category-refresh-policy-01` → `WORKER_TASK_DOSSIER_REVIEW_CATEGORY_REFRESH_POLICY_01.md`. Владелец ответил «Назначаем» и прямо потребовал убрать из текущей очереди игры, назначенные только по истечении 20 дней, и принимать уже выполненные разборы. CONTRACT + bounded IMPLEMENT: обычный Dossier первый раз или подтверждённое изменение общей категории Steam относительно последнего принятого разбора, не процент внутри категории, возраст, профиль, скидка или неизвестная оценка. Игры только в наборах — первый раз, Deep #976 неизменен. Существующие данные без новых запросов/автоматизаций. Сверить реальные AppID очереди и сохранить оригинальные полномочия/приём уже выданных и выполненных работ; не отменять неизменные задания, не терять результаты. No production dispatch/retry, no external service.
- `dossier-deep-lite-refresh-policy-bundle-reuse-01` принят #976 merged 894543f659eaa0c59cc5e2b6f35f11bbd7ccad15, 14/14 CI, frozen 44 restored, live readback not yet independently confirmed by Director. Закрыть только этот исходный implementation ID; задачи сборщика ЧАТА 2 не менять.

## НОВОЕ НАЗНАЧЕНИЕ — надёжный ночной сбор исключительно внутри GitHub
- **НОВЫЙ ЧАТ — ЧАТ 2**: `nightly-collector-github-only-reliability-recon-01` → `WORKER_TASK_NIGHTLY_COLLECTOR_GITHUB_ONLY_RELIABILITY_RECON_01.md`. Владелец прямо исключил внешнего посредника и ответил «Да» на исследование штатного решения GitHub. RECON/report only: новый инцидент после toggle 13 декабря, реальные native trigger alternatives, защита от пропуска и дубля с одним сбором/сутки, переиспользовать #949/#972, не повторять старую диагностику. Никаких внешних сервисов/аккаунтов, изменения кода, расписания, production, новых обязанностей. Реализация и activation отдельно после решения владельца.
- `nightly-collector-reliable-trigger-alternatives-recon-01` завершён, report #972 COMPLETE, внешние рекомендации отклонены владельцем. Закрыть только этот ID. ЧАТ 1 продолжает #976, не менять.

## НОВОЕ НАЗНАЧЕНИЕ — правила обновления Dossier и Deep Lite без лишнего анализа
- **НОВЫЙ ЧАТ — ЧАТ 1**: `dossier-deep-lite-refresh-policy-bundle-reuse-01` → `WORKER_TASK_DOSSIER_DEEP_LITE_REFRESH_POLICY_BUNDLE_REUSE_01.md`. Владелец ответил «Назначаем» на системное закрепление правил: профиль сам по себе не обнуляет разбор; обычный Dossier по TTL 20 дней, Deep повторно только новая скидка + изменённый профиль относительно последнего разбора; обновление Dossier не триггер Deep; игры только из наборов — последний действительный принятый Dossier и Deep независимо от возраста, первый разбор только при отсутствии. CONTRACT + bounded IMPLEMENT, сохранить точную идентичность, доказательства, цены/актуальность коммерческих данных, неизменные результаты и резервации, GitHub ownership, без новых очередей, расписаний, ручного production или обязанностей аналитика. Проверить переход между областями и реальный случай 44.
- `deep-lite-sale-holds-growth-44-recon-20261213-01` завершён, report #974 NEEDS_OWNER_DECISION, 36/7/1, решение владельца получено. Закрыть только этот ID. ЧАТ 2 #970 не менять.

## НОВОЕ НАЗНАЧЕНИЕ — рост блокировок Deep Lite до 44 игр, 2026-12-13
- **НОВЫЙ ЧАТ — ЧАТ 1**: `deep-lite-sale-holds-growth-44-recon-20261213-01` → `WORKER_TASK_DEEP_LITE_SALE_HOLDS_GROWTH_44_RECON_20261213_01.md`. Владелец ответил «Назначь чат» на диагностику роста с 10 до 44 и риска бессрочного ожидания. Report-only RECON, точные AppID sets, реальные причины и условия снятия, учитывать #957/#958/#964/#968, без повторного анализа или внедрения.
- `site-unique-appid-dossier-deep-lite-statistics-01` завершён: #971 merged bb50b89d99919312395537f8d11a89cbf53cabef, 9/9 exact HEAD, владелец подтвердил live UI и совпадение 1138 уникальных игр. Старый ЧАТ 1 достиг лимита, освобождён. Закрыть только этот завершённый ID. ЧАТ 2 #970 не менять.

## НОВОЕ НАЗНАЧЕНИЕ — альтернативный надёжный запуск суточного сборщика
- **НОВЫЙ ЧАТ — ЧАТ 2**: `nightly-collector-reliable-trigger-alternatives-recon-01` → `WORKER_TASK_NIGHTLY_COLLECTOR_RELIABLE_TRIGGER_ALTERNATIVES_RECON_01.md`. Владелец ответил «Да» на поиск альтернативного надёжного механизма запуска без внедрения и изменения расписания. Report-only RECON, использовать готовую диагностику #949 (не повторять), сравнить доступные механизмы, реальные гарантии, цену, полномочия, защиту от пропуска/дублирования суточного сбора, сохранить GitHub control plane. Отдельное разрешение необходимо для внедрения, расписания и внешних настроек. ЧАТ 1 #969 не менять.

## НОВОЕ НАЗНАЧЕНИЕ — единый подсчёт уникальных игр в Dossier V3 и Deep Lite
- **НОВЫЙ ЧАТ — ЧАТ 1**: `site-unique-appid-dossier-deep-lite-statistics-01` → `WORKER_TASK_SITE_UNIQUE_APPID_DOSSIER_DEEP_LITE_STATISTICS_01.md`. Владелец ответил «Делаем» на унификацию игровых счётчиков по уникальным AppID с сохранением правил анализа и актуальности скидок. Реальный статус 1175 vs 1166: Dossier 596+579, Lite 624 family/offer +542 additive; 26 участников истекли, 11 aliases excluded. RECON + bounded IMPLEMENT, статистика/UI only, точные AppID sets и согласованные числители, различить daily fixed vs live current, не принуждать одинаковые итоги; без новых очередей, semantic runs, production dispatch, scoring или расписания.
- #967 принят 5fcda6ddd99a1822d18b44a5f98248aecf2ae555; ЧАТ 1 завершён, live receiver корректно skip при отсутствии durable witness, полноценная live recovery ещё не требовалась.
- #968 принят 4e156b4d6f91c86924185c3a7edcb309b2e25d06; ЧАТ 2 завершён, Turlock not_fit восстановлен автоматически в main, no repeated analysis. Закрыть только два указанных завершённых ID; ЧАТ 2 свободен.

## НОВОЕ НАЗНАЧЕНИЕ — диагностика и устранение дефектов блокировок игр из наборов, 2026-12-12
- **НОВЫЙ ЧАТ — ЧАТ 2**: `deep-lite-bundle-sale-holds-recon-20261212-01` → `WORKER_TASK_DEEP_LITE_BUNDLE_SALE_HOLDS_RECON_20261212_01.md`. Владелец расширил разрешение «Разреши найти проблемы и устранить»: RECON + bounded IMPLEMENT, устранить подтверждённые дефекты в рамках уже утверждённых правил #958/#946/#964, реальная регрессия и exact-HEAD CI, сохранить обоснованные блокировки, immutable receipt/reservation и запрет самостоятельных карточек. Шесть исходных блокировок и адресный census того же механизма; без повторного анализа 28 игр, новых правил, очередей, расписаний или ручного production.
- ЧАТ 1: #965 registration merged 038254c85f49b131e8b815aae019230da91c39aa; независимое восстановление записи очереди, не менять его назначение. Прежний read-only launcher #966 superseded, тот же ЧАТ 2 и ID, новая точная ревизия.

## НОВОЕ НАЗНАЧЕНИЕ — автоматическое восстановление записи Deep Lite после прерывания pre-AI, 2026-12-12
- **НОВЫЙ ЧАТ — ЧАТ 1**: `deep-lite-pre-ai-timeout-persistence-recovery-20261212-01` → `WORKER_TASK_DEEP_LITE_PRE_AI_TIMEOUT_PERSISTENCE_RECOVERY_20261212_01.md`. Владелец ответил «Назначай» на системное устранение потери очереди после конкурентной записи и отмены pre-AI. #573 уже принят; новый incident 48987603567 подготовил 12, push rejected после visual publication, attempt 2 cancelled до persistence. RECON + bounded IMPLEMENT, существующий GitHub writer, точный CAS/пины/резервации, автоматическое восстановление через существующий маршрут, без новой очереди, расписания, повторного семантического анализа или ручного production.
- #962 source merged 8c838d8748bf47160ab8d7b845329891dfac479c; полная сборка 48984103632 и точная публикация 48984718753 success. Предыдущий ЧАТ 1 финально сдал, освобождён.
- #964 source merged 85b2bbe381275b783bee0479c9f61f7011f47b68; ЧАТ 2 финально сдал, освобождён. Владелец самостоятельно запустил 48998339075, success, main 4ce2488a53c7d63f89e80d7ed91dd68d485bc120: 12 ready, все 12 исправленных AppID; 6 blocked отдельно. Не повторять здоровую recovery. Закрыть только эти два принятых предыдущих ID; историческое поручение #573 не дублировать.

## НОВОЕ НАЗНАЧЕНИЕ — потеря игр из наборов при передаче Dossier → Deep Lite, 2026-12-12
- **НОВЫЙ ЧАТ — ЧАТ 2**: `deep-lite-bundle-member-identity-handoff-fix-01` → `WORKER_TASK_DEEP_LITE_BUNDLE_MEMBER_IDENTITY_HANDOFF_FIX_01.md`. Владелец ответил «Назначаем» на диагностику и ограниченное исправление передачи. По отчёту аналитика 40 принятых Dossier, 32 переданы, 6 предположительно исключены из-за идентичности набора, 2 предположительно истекли; подтвердить реальный incident и весь затронутый scope. GitHub-owned typed App/offer identity, сохранение receipt, bundle-first, immutable reservations, дедупликация, без повторного Dossier, самостоятельных карточек, новых очередей, обязанностей аналитика, расписаний, ручного production или изменения scoring.
- Владелец 2026-12-12 уточнил, что ЧАТ 1 занят текущей задачей #962. Не освобождать и не менять её назначение. ЧАТ 2 завершил предыдущую диагностику #957, #958 merged; для нового задания использовать новый физический ЧАТ 2. Предыдущий launcher #963 на ЧАТ 1 отменён.

## НОВОЕ НАЗНАЧЕНИЕ — устранение повторного timeout полной сборки сайта, 2026-12-12
- **НОВЫЙ ЧАТ — ЧАТ 1**: `site-visual-build-recurrent-timeout-20261212-01` → `WORKER_TASK_SITE_VISUAL_BUILD_RECURRENT_TIMEOUT_20261212_01.md`. Владелец ответил «Да» на оптимизацию систематического превышения времени сборки с сохранением проверок. Dec12 run 48942511210 job150530721883 cancelled после 8 минут на шаге status; свежий collector/pre-AI успешны. RECON + bounded IMPLEMENT, реальное измерение, без ослабления проверок, новой очереди, расписания или ручного production.
- Предыдущий `dossier-v3-one-time-bundle-expansion-source-drift-01` complete: #959 registration merged c012fa69e1104db7d5fff27ef934e03c917448a8; #960 source merged 2b4bbba19f405fd47e79ab5db51ebfbce4a92e3b; writer 48796981859 success; live Pages 48853419070 confirmed 1197 Dossier, 559 ready/638 remaining at Dec11 final publication. Dec12 normal scope 1175. ЧАТ 1 освобождён перед новым назначением.

## НОВОЕ НАЗНАЧЕНИЕ — устранение конфликта расширения Dossier V3, 2026-12-11
- **НОВЫЙ ЧАТ — ЧАТ 1**: `dossier-v3-one-time-bundle-expansion-source-drift-01` → `WORKER_TASK_DOSSIER_V3_ONE_TIME_BUNDLE_EXPANSION_SOURCE_DRIFT_01.md`. Владелец ответил «Да» на устранение ошибки Taste source и фактическое расширение с сохранением результатов. #953 merged, writer 48786463158 failed: one-time expansion cannot replace the original Taste source. 608 исходных игр, 40 принятых сегодня, 474 fresh, 589 дополнительных на проверенном срезе. RECON + bounded IMPLEMENT, без снятия защит, смены daily policy, расписаний, ручного production или новой очереди.
- Предыдущий `site-deep-lite-statistics-dossier-layout-01` complete: #954 registration merged, #955 exact HEAD 27478fac9c79de4545592a23a0e69e77ea00a1ee, 11/11 CI success, merge c21b6f174a1cca1a4a2778454b5dbd5e0f8e6f7c. ЧАТ 1 освобождён перед назначением. #958 merged, живой результат 20 reuse/6 ready/2 out of scope, отдельная задача завершена; не менять unrelated registry entries здесь.

## НОВОЕ НАЗНАЧЕНИЕ — диагностика блокировок периода скидки Deep Lite, 2026-12-11
- **НОВЫЙ ЧАТ — ЧАТ 2**: `deep-lite-sale-episode-unknown-recon-01` → `WORKER_TASK_DEEP_LITE_SALE_EPISODE_UNKNOWN_RECON_01.md`. Владелец ответил «Назначаем» на проверку 28 sale_episode_unknown (26 original_sale_continuity_unproved, 2 current_exact_app_sale_unproved), условий снятия и риска бессрочной блокировки. Только RECON и report-only PR; минимальная рекомендация без лишнего анализа. Никаких изменений кода, контрактов, состояния, расписаний, новых запросов или production/semantic.
- ЧАТ 1: #954 registration accepted, #955 UI source PR открыт по последней проверке; независимый scope. #953 отдельное расширение Dossier, не пересекать.

## НОВОЕ НАЗНАЧЕНИЕ — статистика Deep Lite в стиле Dossier V3, 2026-12-11
- **НОВЫЙ ЧАТ — ЧАТ 1**: `site-deep-lite-statistics-dossier-layout-01` → `WORKER_TASK_SITE_DEEP_LITE_STATISTICS_DOSSIER_LAYOUT_01.md`. Владелец ответил «Да» на оформление блока Deep Lite по образцу Dossier: отдельный общий счётчик, полоса прогресса, легенда и карточки разобрано/осталось, компактные дополнительные показатели. Только UI, существующие значения/семантика/источники, без новых полей, расчётов producer, изменения публикации или расписаний.
- Предыдущий `site-v3-deep-lite-statistics-publication-regression-01` complete: #951 и #952 merged, exact source HEAD bcbfa902625e75fb1e82adb59d740919c88729b7, 4/4 CI success, merge 5fef21f0dc264378db532fefa305a544f4945e39; владелец подтвердил появление статистики на сайте. Долговременная устойчивость ещё не измерена. ЧАТ 1 освобождён перед новым назначением. #953 отдельный scope.

## НОВОЕ НАЗНАЧЕНИЕ — повторный сбой статистики Dossier V3 и Deep Lite, 2026-12-11
- **НОВЫЙ ЧАТ — ЧАТ 1**: `site-v3-deep-lite-statistics-publication-regression-01` → `WORKER_TASK_SITE_V3_DEEP_LITE_STATISTICS_PUBLICATION_REGRESSION_01.md`. Владелец ответил «Да» на диагностику и устранение причины исчезновения статистики (скриншот 11.12, оба раздела с прочерками). RECON + bounded IMPLEMENT только доказанного дефекта существующей цепочки status/visual/Pages; не менять расписания, оценки, semantic state, коммерческую свежесть или guards. Не запускать вручную production/deploy; новые полномочия отдельно. #549 ранее merged, не дублировать; проверять актуальный live readback и точные источники.
- Предыдущий ЧАТ 1 сдал report-only #949 (финальная сдача освобождает номер; принятие отчёта отдельно). #946 merged; старые записи registry не являются фактом занятости. Не менять их в этом назначении.

## НОВОЕ НАЗНАЧЕНИЕ — задержки ночного запуска, 2026-12-11
- **НОВЫЙ ЧАТ — ЧАТ 1**: `nightly-collector-schedule-delay-recon-20261211-01` → `WORKER_TASK_NIGHTLY_COLLECTOR_SCHEDULE_DELAY_RECON_20261211_01.md`. Владелец: «Оставь только разобраться с задержками ночного запуска. Назначай». RECON report-only: сопоставить actual cron, ожидаемый и наблюдаемый schedule/start, задержку триггера и исполнения, доказать причину либо явно указать неизвестную; минимальное предложение для отдельного решения. Не менять UI, 18h freshness, fallback, expiry, расписания или production. 
- Закрыть `purchase-v3-offer-content-explanation-ui-01` как source acceptance: #947 exact HEAD f2ffd9240f68423547ddb46cb5160abc4e5d9267, 10/10 workflows green, merged 156713cdb068546091b08aa9ebc90bf8473f7f1a; ЧАТ 1 освобождён. Не утверждать отдельный live UI readback.
- ЧАТ 2: bundle-member-priority-dossier-deep-lite-01, PR #946 in progress, #945 registration accepted b919a925dbdb2cb12137436e69929024c0ebc4ee; независимое поручение, не пересекать scope.

## НОВОЕ НАЗНАЧЕНИЕ — приоритет анализа участников наборов, 2026-12-10
- **НОВЫЙ ЧАТ — ЧАТ 2**: `bundle-member-priority-dossier-deep-lite-01` → `WORKER_TASK_BUNDLE_MEMBER_PRIORITY_DOSSIER_DEEP_LITE_01.md`. Владелец ответил «Делаем» на приоритетный Dossier и Deep Lite для неоценённых игр актуальных наборов, включая отсутствующие в очереди и альтернативные варианты. Без самостоятельной скидки игра видна только в наборе, не отдельной карточкой. GitHub-owned existing scope/order/acceptance; сохранение выданных партий, дедупликация, актуальные оценки, отсутствие новых расписаний/очередей/операционных проверок. Один source PR, обычная условная приёмка директором; новая политика отдельно согласуется с владельцем.
- ЧАТ 1 зарезервирован, не запущен по словам владельца: purchase-v3-offer-content-explanation-ui-01, регистрация #941 принята; его UI/display fileset не пересекать.

## НОВОЕ НАЗНАЧЕНИЕ — понятные варианты покупки V3, 2026-12-10
- **НОВЫЙ ЧАТ — ЧАТ 1**: `purchase-v3-offer-content-explanation-ui-01` → `WORKER_TASK_PURCHASE_V3_OFFER_CONTENT_EXPLANATION_UI_01.md`. Владелец указал на AppID вместо названий и потребовал убрать подпись актуальной оценки; объяснить варианты Strayed Lights на точных frozen данных. Исправление display metadata/UI и точное объяснение компонентов без формул/выбора/новых сборов; не менять Control policy. #937/#939, #936/#940 merged; оба предыдущих чата свободны. ЧАТ 2 не назначен.

## ПРИЁМКА — восстановление свежести сайта штатным циклом, 2026-12-10
- `site-nightly-commercial-freshness-recovery-20261210-01` — complete; report-only #938 HEAD b4846d354f0ee73311857c483e296ec12b941e83. Scheduled 48508087288 started 08:48 UTC Dec10, source 08:53:54 UTC; feed/pre-AI schema3 COMPLETE (6+15+42 Steam batches, 1 FX), fresh visual and Pages success. Latest exact live readback 48528297694/job149089814357 at 10:49:58 UTC: 100 V3 offers, 82 current Lite/18 provisional, fresh exact live. #933 fresh-source transition validated; no source fix, manual dispatch or schedule change. Cause of GitHub schedule delay unknown; no independent browser check. ЧАТ 2 свободен. #939 merged cb3e31511e7e105f93e246e8efa6b8159d359078; ЧАТ 1 свободен.

## ПРИЁМКА — актуальность Deep Lite на период скидки, 2026-12-10
- `deep-lite-sale-episode-profile-refresh-01` — complete (source acceptance). #937 exact HEAD aefeef66e1d8f26671eb6fa564dd70bce6a289a9, 16/16 required workflows success, merged be56ea73b77825a884bcdaf6d6dd76edb932e3bb. Frozen census 358→174 ready, 130 protected same-sale, 54 unknown held, 277 definitive current; no confirmed new sale on fixture. Original score/provenance, non-profile gates, owner-authorized partial old-profile RESUME submission, and dedicated regression checks preserved. Full visual core 363/420s; cumulative receipt-history growth remains documented, no new storage/schedule. No actual Library submission or production acceptance claimed; unknown sale boundary may persist. ЧАТ 1 свободен.
- #936 registration merged d8d352c26ce041634df12f84d45e90516dc7528d; independent site incident task remains assigned, no alteration of its registry status here.

## НОВОЕ НАЗНАЧЕНИЕ — восстановление сайта после пропуска ночного обновления, 2026-12-10
- **НОВЫЙ ЧАТ — ЧАТ 2**: `site-nightly-commercial-freshness-recovery-20261210-01` → `WORKER_TASK_SITE_NIGHTLY_COMMERCIAL_FRESHNESS_RECOVERY_20261210_01.md`. Владелец ответил «Делаем» на диагностику и восстановление сайта. Проверить отсутствующий schedule 10.12, #933 pre-AI WAIT_NEXT_COMMERCIAL_CYCLE KeyError, фактическую доступность Pages и свежий source; bounded source fix только если доказан дефект; one existing recovery only with explicit direct owner authorization if needed. Не менять расписания, scoring, guards или semantic state; не дублировать сбор. Обычная приёмка директором; новые решения согласовывать напрямую с владельцем.
- ЧАТ 1: `deep-lite-sale-episode-profile-refresh-01`, #935 merged, независимое поручение, не пересекать fileset/семантическую логику. #933/#934 merged; не откатывать без доказанного дефекта.

## НОВОЕ НАЗНАЧЕНИЕ — Deep Lite актуален на период скидки, 2026-12-09
- **НОВЫЙ ЧАТ — ЧАТ 1**: `deep-lite-sale-episode-profile-refresh-01` → `WORKER_TASK_DEEP_LITE_SALE_EPISODE_PROFILE_REFRESH_01.md`. Прямое решение владельца: принятая оценка актуальна до завершения текущей акции несмотря на profile drift; убрать завершённые игры из списка Deep Lite на разбор; при новой подтверждённой акции повторить только при изменении профиля относительно принятой оценки. GitHub-owned episode evidence, единый eligibility decision, provenance/история и non-profile gates, без новых запросов/расписаний/формул; сохранить #929 transport. Worker решает технические вопросы и согласует новые решения с владельцем напрямую; обычная итоговая приёмка директором. Один source PR.
- #933 merged, closeout #934 merged; предыдущий ЧАТ 1 освобождён. #929 merged; no unrelated transport redesign.

## ПРИЁМКА — объединение коммерческого сбора V3, 2026-12-09
- `purchase-v3-commercial-collector-consolidation-implement-01` — complete (source acceptance). #933 exact HEAD 6b9dd748d791d6cfe79fe7b900ef587627eb1b47, 9/9 required workflow runs success, merged c6ba3587fc38d54ec0d7546678e2c5220c241295. Real-response replay 5402 typed identities: 65→59 Steam batches, compatible same-cycle reuse 0 Steam/FX; identical four projections and 100 selected offers/cards on matching frozen inputs. Necessary compatibility projections and history retained. Production wall-time and next normal cycle not yet measured; legacy same-source fail-closed until next fresh source, no manual dispatch. Final evidence #933 issuecomment-7562029565. ЧАТ 1 свободен по финальной сдаче. Control conditional estimate/route comparison unchanged.

## НОВОЕ НАЗНАЧЕНИЕ — реализация объединения коммерческого сбора V3, 2026-12-09
- **НОВЫЙ ЧАТ — ЧАТ 1**: `purchase-v3-commercial-collector-consolidation-implement-01` → `WORKER_TASK_PURCHASE_V3_COMMERCIAL_COLLECTOR_CONSOLIDATION_IMPLEMENT_01.md`. Владелец явно ответил «Разрешаю» на реализацию трёх этапов из диагностики #931. Сначала полный адресный inventory, затем compatible same-cycle reuse, единый совместимый producer, миграция и удаление только доказанных лишних legacy writes после parity. GitHub ownership, once/day, формулы, семантика, история и расписания неизменны. Один source PR, existing CI, no manual production. Выбор рекомендованного варианта Control отдельно, формулу не менять.
- Предыдущий `purchase-v3-commercial-collector-consolidation-recon-01` complete: #930 merged, report-only #931 HEAD 5afcc2735313c5516d52e24528de412937e95961, 2/2 CI success, финальная сдача освобождает ЧАТ 1. Отчёт принят как основание реализации, не как доказательство полной инвентаризации; source changes пока отсутствуют. #929 не входит в scope.

## НОВОЕ НАЗНАЧЕНИЕ — диагностика объединения коммерческого сбора V3, 2026-12-09
- **НОВЫЙ ЧАТ — ЧАТ 1**: `purchase-v3-commercial-collector-consolidation-recon-01` → `WORKER_TASK_PURCHASE_V3_COMMERCIAL_COLLECTOR_CONSOLIDATION_RECON_01.md`. Владелец ответил «да» на предложение отдельной диагностики и плана оптимизации после отчёта #928. Только RECON/CONTRACT и report-only PR, карта зависимостей, измерение HTTP и времени, конкретный план и проверка связи с задержкой; реализация отдельно согласуется. Не менять формулы, сбор, расписания или semantic/production.
- Предыдущий `purchase-v3-savings-sort-integrity-01` завершён: #928 merged, exact source HEAD 74028533fcec18fd8f4aa40261d2afcb1568945f, 13/13 workflows success. ЧАТ 1 освобождён по финальной сдаче. Фактическая публикация не заявляется. #929 не входит в scope.

## НОВОЕ НАЗНАЧЕНИЕ — экономия в рублях и десять сортировок V3, 2026-12-09
- **НОВЫЙ ЧАТ — ЧАТ 1**: `purchase-v3-savings-sort-integrity-01` → `WORKER_TASK_PURCHASE_V3_SAVINGS_SORT_INTEGRITY_01.md`. Владелец согласовал исправление после скриншота 17:07: 100/100 current RUB и 0/100 original RUB; исходные цены только с доказанной идентичностью выбранного предложения, не anchor; conditional estimate отдельно и честно, unknown last. Проверить все десять существующих сортировок на реальном V3, формулу/порядок рейтинга и расписания не менять. Один source PR, existing CI, без ручного production/semantic.
- Предыдущий `deep-lite-compatible-accepted-reuse-01` завершён по #926 (merged 42c76f343e2b3c2562574695a2de12d55b9a8641, 13/13 PR workflows success, live 107 current/521, 25 current/75 provisional top100, build/deploy success). ЧАТ 1 освобождён перед новым назначением.

## НОВОЕ НАЗНАЧЕНИЕ — восстановление актуальности Deep Lite при неизменном профиле, 2026-12-09
- **НОВЫЙ ЧАТ — ЧАТ 1**: `deep-lite-compatible-accepted-reuse-01` → `WORKER_TASK_DEEP_LITE_COMPATIBLE_ACCEPTED_REUSE_01.md`. Владелец согласовал исправление актуальности после проверки 503 сохранённых записей/0 current и 100/100 provisional видимых предложений; сегодня приняты 40. Доказан repin byte-identical профиля, но полное per-item совпадение проверять строго. GitHub-owned reconciliation, неизменные original receipts/оценки; не переисследовать совместимые игры, не выдавать несовместимые за текущие, не менять формулу или расписания. Один source PR, существующий CI, без ручного production/semantic.
- Предыдущий `purchase-v3-only-retire-v2-ranking-01` завершён по #924 (merged 9962e8fd228edf450b370a154e2747ef1bed2606, 13/13 PR workflows success, live V3 available, build/deploy success); ЧАТ 1 освобождён перед новым назначением.

## НОВОЕ НАЗНАЧЕНИЕ — единственный рейтинг покупок без V2, 2026-12-09
- **НОВЫЙ ЧАТ — ЧАТ 1**: `purchase-v3-only-retire-v2-ranking-01` → `WORKER_TASK_PURCHASE_V3_ONLY_RETIRE_V2_RANKING_01.md`. Владелец явно согласовал отказ от старого покупочного рейтинга и сохранение всех ранее принятых исследований/совместимых личных оценок. V3 only, безопасная последняя корректная выдача с честной датой/устареванием либо недоступность, expired/invalid fail closed. Удалять только доказанно ненужные зависимости V2; не трогать другие схемы. Проверить причины задержек штатного сбора, без изменений расписания и ручного production. Формула V3 и семантический scope неизменны.
- Предыдущий `purchase-ui-compact-details-sort-alternatives-01` завершён по #921 (merged 6418f2d9119b61114943ddb06d47d7aa8402e110, 14/14 exact HEAD, deploy success); screenshot выявил новый отдельный fallback из-за freshness, не откат UI. Один source PR, existing CI, без отдельной QA. ЧАТ 1 освобождён перед новым назначением.

## НОВОЕ НАЗНАЧЕНИЕ — компактная детализация и раскрываемые альтернативы, 2026-12-08
- **НОВЫЙ ЧАТ — ЧАТ 1**: `purchase-ui-compact-details-sort-alternatives-01` → `WORKER_TASK_PURCHASE_UI_COMPACT_DETAILS_SORT_ALTERNATIVES_01.md`. Владелец подтвердил появление RUB на сайте и согласовал отдельное UI исправление: единая компактная детализация, только рубли, другие варианты под кнопкой, убрать дублирующие сортировки, актуальная личная оценка без ложной актуальности, краткие пояснения. Формула, scope и расписания неизменны.
- Предыдущий `purchase-v3-first-rank-and-display-clarity-01` завершён: #919 merged 759aa4907a7b4e7954302d984e26fb7409a9ff99, 13/13 exact HEAD; владелец подтвердил публикацию цен, остальные замечания — новый scope. ЧАТ 1 свободен перед новой резервацией. Один source PR, existing CI, без отдельной QA и ручного production/deploy.

## НОВОЕ НАЗНАЧЕНИЕ — объяснение первого места и понятные цены, 2026-12-08
- **НОВЫЙ ЧАТ — ЧАТ 1**: `purchase-v3-first-rank-and-display-clarity-01` → `WORKER_TASK_PURCHASE_V3_FIRST_RANK_AND_DISPLAY_CLARITY_01.md`. Владелец согласовал ограниченное исправление после скриншотов 14:34: проверить Crypt AND Rift of the NecroDancer #1 (51.6/100), убрать технические обозначения, объяснить позицию и унифицировать отображение RUB/KZT. Формулу и порядок не менять; выявленный дефект расчёта — отдельное решение.
- Предыдущий ЧАТ 1 `purchase-v3-ui-single-authority-01` завершён по исходнику #917 (merged b4fcaf947271d63e5e4998801c1762126689f877, exact HEAD 13/13 success), номер освобождён владельцем; отдельно не объявлять полную live-проверку всех экранов. Один source PR, существующий CI, без дополнительного QA-чата, без ручного production/deploy. Остальные назначения сохраняются.

## НОВОЕ НАЗНАЧЕНИЕ — устранение смешивания V2/V3 в интерфейсе, 2026-12-08
- **НОВЫЙ ЧАТ — ЧАТ 1**: `purchase-v3-ui-single-authority-01` → `WORKER_TASK_PURCHASE_V3_UI_SINGLE_AUTHORITY_01.md`. Владелец одобрил ограниченное UI исправление: SKYHILL V3 #48 41.7744, Daedalic - Gigantic Bundle #27 44.4997; старые поздние модули перезаписывают V3 детализацию и варианты покупки. Формула V3 не меняется.
- Предыдущий ЧАТ 1 (#911, 13/13, merge ed1c2d4, live 48025387839) и ЧАТ 2 (#913, 12/12, merge 5b9c92b) завершены, registry transitions complete. Новая задача отдельная; один source PR, реальные браузерные регрессии с полным index script order, штатная публикация после приёмки.

## НОВОЕ НАЗНАЧЕНИЕ — оптимизация CI и устранение ненужных проверок, 2026-12-08
- **НОВЫЙ ЧАТ — ЧАТ 2**: `ci-runtime-evidence-based-optimization-01` → `WORKER_TASK_CI_RUNTIME_EVIDENCE_BASED_OPTIMIZATION_01.md`. Владелец явно поручил отдельную оптимизацию, см. handoff ЧАТА 1 в PR #911: https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/911#issuecomment-7505095856. Прежняя Pages работа ЧАТА 2 принята (#547); статистика передана ЧАТУ 4.
- Первый приоритет: удаление/объединение проверок без доказанной актуальной уникальной функции. Второй: замеры и устранение повторной работы. Сохранить действующие существенные guards, результаты и расписания; не увеличивать лимиты вместо оптимизации. Один source PR.
- ЧАТ 1 остаётся ответственным за #911 (blocked CI, 459/420 с и PASS2 timeout); не расширять его scope. Директор координирует последовательную интеграцию.

## НОВОЕ НАЗНАЧЕНИЕ — исключение истёкших предложений V3, 2026-12-07
- **НОВЫЙ ЧАТ — ЧАТ 1 (новый физический диалог)**: `purchase-v3-expired-offers-filter-01` → `WORKER_TASK_PURCHASE_V3_EXPIRED_OFFERS_FILTER_01.md`. Владелец согласовал устранение полного V2 fallback при истечении части предложений. Предыдущий ЧАТ 1 завершил задачу пересчёта (PR #908 принят, штатный deploy проверен); номер освобождён.
- Исключать истёкшие карточки без изменения канонических баллов и порядка остальных; сохранить fail-closed для реальной порчи/устаревания. Один source PR, existing CI, без новых сборов/расписаний/ручной публикации.

## НОВОЕ НАЗНАЧЕНИЕ — пересчёт V3 без повторного сбора Steam, 2026-12-07
- **НОВЫЙ ЧАТ — ЧАТ 1 (новый физический диалог, зарезервирован до запуска владельцем)**. По указанию владельца прежний физический ЧАТ 1 выведен из этой работы; новому передаётся продолжение PR #904 и ожидаемая проверка сайта: `purchase-v3-reuse-commercial-observations-01` → `WORKER_TASK_PURCHASE_V3_REUSE_COMMERCIAL_OBSERVATIONS_01.md`. Владелец явно согласовал ограниченное исправление; не создавать параллельного исполнителя.
- Пересчёт V3 на пригодных исходных данных без лишнего сбора и необоснованного V2 fallback. Реальная несовместимость и свежесть остаются fail-closed. Один новый source PR, обязательный CI exact HEAD, директор принимает по исходному разрешению. Не запускать Steam/production/расписание вручную.

## НОВОЕ НАЗНАЧЕНИЕ — устойчивое сохранение очереди и результатов Deep Lite, 2026-12-02

- **НОВЫЙ ЧАТ 6 — зарезервирован, ожидает запуска владельцем:** `deep-lite-canonical-write-conflict-recovery-01` → `WORKER_TASK_DEEP_LITE_CANONICAL_WRITE_CONFLICT_RECOVERY_01.md`. Явное поручение пользователя устранить сбой записи после активного PR #552.
- Первый запуск [46904581745](https://github.com/kentrap2011-hub/steam-kz-deals-2/actions/runs/46904581745) сформировал 91 игру, 0 блокировок, но получил non-fast-forward при единственной попытке push. Повторный запуск, attempt 2, **SUCCESS 2026-12-02 14:52:03 UTC**; наличие очереди в main и 91 позиция подтверждены чтением `data/production/pre_ai/deep_lite_work.json`. Повторно запускать здоровую очередь не требуется.
- Исправить GitHub-owned writer: общий `queue: max`, ограниченная повторная сборка/проверка от свежего main после конфликта записи, исключение потери корректных результатов/дублирования, адресно проверить существующие wakeup-триггеры при GitHub-token обновлениях Dossier. Один source PR, необходимые exact-HEAD тесты, без отдельной QA, без self-merge. Не усложнять ручного Deep Lite, не менять Dossier, смысловую оценку, расписания или параллельные задачи. Директор принимает готовый bounded PR по уже выданному разрешению.

## НОВОЕ НАЗНАЧЕНИЕ — отображение статистики сайта, передача PR #549 другому чату, 2026-12-01

- **НОВЫЙ ЧАТ 4 — зарезервирован, ожидает запуска владельцем:** `site-statistics-pr549-takeover-finish-01` → `WORKER_TASK_SITE_STATISTICS_PR549_TAKEOVER_FINISH_01.md`. Пользователь сообщил, что прежний чат по статистике завис, и явно поручил передать задачу **другому** чату. Старый исполнитель (прошлый физический ЧАТ 2) более не является назначенным исполнителем этой части; его иные задачи не расширять.
- **Продолжать существующий [PR #549](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/549), не начинать заново.** На проверенном source HEAD `1719c95f5efe05761184038f677a25f2d1ae7913` все 10 релевантных GitHub PR jobs **PASS**; source PR остаётся OPEN / не merged. Уже реализованы отдельный учёт принятых Dossier V3 (включая верную разницу current-snapshot vs history), актуальный весь Deep scope и выбор текущего site status вместо устаревшей visual-статистики. Старый экран показывал Dossier 0/685 и Deep 45/120; source-статус Deep на момент отчёта 46/708. Фактические значения перед выпуском читать заново.
- **Действия CHAT 4:** адресно проверить существующий код/текущий HEAD/конфликты; исправить только доказанные блокеры **на той же ветке PR #549**; передать директору готовый HEAD для уже санкционированной bounded приёмки. После принятия проверить реальные опубликованные stats/JS и байты live Pages, не выдавать зелёный CI/Pages workflow за подтверждённое отображение. Не создавать дубль PR, не выполнять независимую QA, не включать scheduler, не заниматься Deep Lite, Steam или Dossier research. При необходимости отдельного ручного workflow/deploy полномочия честно обозначить границу.
- **Слоты:** ЧАТ 3 выделен на Deep Lite; ЧАТ 2 ранее выделен на Pages (source PR #547 уже merged), и владелец сообщает о зависании при работе со статистикой; новое поручение выделено ЧАТУ 4 без ожидания старой физической беседы.

## НОВОЕ НАЗНАЧЕНИЕ — Deep Lite, единый анализ + сравнение, проба и постоянное включение, 2026-12-01

- **НОВЫЙ ЧАТ 3 — зарезервирован, ожидает отдельного запуска владельцем:** `deep-lite-one-pass-pilot-permanent-activation-01` → `WORKER_TASK_DEEP_LITE_ONE_PASS_PILOT_PERMANENT_ACTIVATION_01.md`. **Явное решение владельца:** создать облегчённый Deep, в одном семантическом разборе оценивать игру и сравнивать с другими, оставить только плюсы, минусы, особенности и обоснование места. Тот же чат проводит реальный пробный прогон и **при успешном результате включает на постоянную работу** без повторного согласия и отдельного QA-чата. Провал теста или недоступность обязательной runtime-автоматизации — стоп, не имитировать успешную активацию.
- **Границы Deep Lite:** Dossier V3 только с канонической приёмкой и точной привязкой к профилю; одноразовый семантический вывод без обязательных Stage 1/2, score breakdown, per-finding proof chains, фиксированных весов; GitHub сохраняет scope, очередь, якоря сравнения, валидацию и ранжирование. Прежняя шкала: fit /56 + Wishlist 4 = personal /60, purchase /40 = итог /100. Дубликаты и устаревшие входы fail-closed; честные близкие оценки не превращать искусственно в разные; не терять исторические результаты.
- **Тест и cutover:** минимум 6 реальных независимых игр в обратимом pilot, фактическое принятие и относительное размещение, никаких выдуманных тестовых результатов. Постоянная работа только после PASS, принятого GitHub PR и проверенных источников/автозапуска/приёмки. Не включать отменённый внешний Dossier Scheduled Task; если Deep Lite нуждается в отдельном внешнем расписании, настроить только разрешённым способом и подтвердить работающий механизм, иначе честно зафиксировать блокер. **ЧАТ 2** отдельно занимается Pages; не переписывать его работу.
- **Полномочие:** владелец явно одобрил implement + semantic pilot + production activation именно Deep Lite, без второго запроса после PASS. Если repo требует директорского HEAD-bound merge вместо self-merge, исполнитель передаёт один source PR директору для уже разрешённой приёмки, затем продолжает до фактической активации; не объявлять готовым без реального включения. **ЧАТ 1**: состояние физического окна по GitHub не подтверждено.

## НОВОЕ НАЗНАЧЕНИЕ — Pages artifact + degraded full-visual, 2026-12-01

- **НОВЫЙ ЧАТ 2 — зарезервирован, ожидает отдельного запуска пользователем:** `pages-artifact-and-degraded-visual-recovery-01` → `WORKER_TASK_PAGES_ARTIFACT_AND_DEGRADED_VISUAL_RECOVERY_01.md`. Владелец одобрил узкое исправление двух проблем и последующую одну проверяемую штатную публикацию сайта, без лишних QA-аудитов.
- **Точные входные факты:** принят source PR #543; 2026-12-01 pre-AI run `46642763611` PASS, visual producer `46642994102` full build PASS, но `FRESHNESS_RECEIPT fresh_build=false ... deterministic_refresh_preserved_semantic_history`; новый visual generated `2026-12-01T12:08:25Z` с mail source `2026-12-01T09:26:42Z` и обновлённым status `12:08:39Z`. Pages run `46643254438` attempt 1 failed on missing metadata artifact `15486785712`, one owner-approved retry attempt 2 failed on **duplicate artifact name** `github-pages` (IDs `15486785712` and `15487360086`). ЧАТ 2 не должен повторять этот запуск без исправления; успешный более ранний deploy `46643055452` не доказывает публикацию новой версии.
- **Границы:** worker доказывает первопричину Pages и отдельно различает законное сохранение старой семантики от ошибочного "degraded"; без фальшивого `fresh`, обхода freshness/Pages receipts, обновления Steam сверх суточного контракта, нового расписания или массового рефакторинга. Один source PR + необходимые exact-HEAD проверки. **Worker НЕ merge-ит source PR; Director принимает и использует уже данное пользователем разрешение максимум на одну корректную штатную GitHub-owned live-публикацию после принятия исходника**, только если возможны проверяемый доступ и точные readiness gates. Без корректного инструмента dispatch — указать exact UI-инструкцию, не заявлять запуск. Live Pages доказать по действительным байтам, не по одному статусу `success`.
- **ЧАТ 2** был свободен после PR #543 и теперь выделен под новое задание. **ЧАТ 1** — прежний ручной Dossier launcher выдан, фактическое состояние окна не подтверждено.

## ПРИНЯТО — исправление остановки платного каталога с 23 ноября, 2026-12-01

- **ЧАТ 2 завершил задачу `site-nov23-stale-preai-publication-repair-01`**, source [PR #543](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/543) принят директором в `main` (exact PR HEAD `53a0658cfea674913e505a40bbd5497eb495a459`, merge `374a55cb5b3f9c369a8231216f61d5219e08d924`, 3/3 PR checks success). Отчёт `reviews/worker_reports/site-nov23-stale-preai-publication-repair-01.md`. **ЧАТ 2 свободен.**
- **Причина:** `Build purchase-family graph` блокировал обновление с 2026-11-24 исторической сверкой групп (`Pre-AI family grouping differs from comparable validated control families`). По отдельному явному указанию владельца проверка `compare_control` полностью удалена, включая исторический эталон, поля и отчёт; текущие package/base/DLC связи определяются только свежими источниками. Остальные source/freshness/identity проверки не ослаблены; неизвестные package members не объединяются с конкретной игрой автоматически.
- **Live paid-сайт пока НЕ подтверждён обновлённым.** Полный свежий paid visual и точная GitHub Pages публикация после merge не проверены. Отдельные `manifest_needs_tuning/source_needs_tuning` (Nov 27–30) не обойдены, по 1 Dec feed QA была актуальна; одиночный Pages artifact failure остается независимым событием. Вручную dispatch/rerun/Pages deploy, правку canonical data и включение automation не запускали; для самостоятельного live-цикла требуется отдельное решение пользователя.
- **ЧАТ 1:** ранее выдан ручной Dossier launcher; наличие активного физического чата по GitHub не подтверждено.

## ПРИНЯТО — постоянное разрешение ручного Dossier V3 R06, 2026-12-01

- **Задача выполнена, source PR #540 MERGED:** `dossier-v3-r06-standing-manual-launch-permission-implement-01` / `WORKER_TASK_DOSSIER_V3_R06_STANDING_MANUAL_LAUNCH_PERMISSION_IMPLEMENT_01.md`. Verified exact PR HEAD `770168122fe63fe12caf9f02a7060140138a7b31`, 8/8 required-relevant PR checks success, director merge commit `034adf129b9b7bc7e0a47d8ed1269977dbc51b54`.
- **Постоянное разрешение действует из `main`:** владелец может запускать *новый ручной ChatGPT Dossier V3 R06* по собственной явной команде без нового one-time GitHub grant или директорской регистрации. Каждый запуск обязан читать текущие разрешение и готовность из `main`. Максимум **40 новых успешных candidate submissions за один запуск**, без глобального лимита; только следующие GitHub-issued игры, ранее принятые пропускаются. Автоматический Scheduled Task остаётся выключенным; GitHub сохраняет scope/order/ingest/receipts/Deep.
- **ЧАТ 2 — свободен после финальной сдачи и принятия PR #540.** ЧАТ 1: прежний отдельный manual launcher был выдан пользователю, но подтверждения его запуска по состоянию этой записи нет. Не запускать повторный анализ 40 уже принятых игр.

## ТЕКУЩИЙ ИТОГ — ручной Dossier V3 R06, 2026-12-01

- **Оценка качества по сообщению владельца (без отдельного доступного отчёта):** другая беседа уже проверила 40 игр; по итоговой оценке владельца существенного ухудшения качества относительно первых 20 нет. Замечание только к чуть менее подробному описанию русификации/локализации. Это **owner-reported verdict**, а не заново выполненный независимый аудит или подтверждение 60 внешних факт-проверок.
- **Повторная QA отменена по прямому указанию пользователя:** `dossier-v3-r06-manual40-quality-comparison-20-baseline-01` административно закрыта без запуска worker-а; прежний `WORKER_TASK_DOSSIER_V3_R06_MANUAL40_QUALITY_COMPARISON_20_BASELINE_01.md` сохранён с отметкой CLOSED, резерв нового ЧАТА 1 снят. Не искать и не перепроверять эти 40 игр заново.
- **Завершён предыдущий физический ЧАТ 1** `dossier-v3-r06-manual-40-new-games-trial-01`: ручное исследование **40/40 новых игр** действительно выполнено. На main verified **60 candidates / 60 immutable accepted receipts / 60 canonical V3 stores** для exact snapshot `3e65cb431e6708ea8112fe4946254e7387bc552063c3bddb47ebad4613dcd96a`. Позиции 1–20 — первая ручная серия, 21–60 — второй эксперимент. Последняя 60-я AppID `1238040`, Dragon Age II: Ultimate Edition, отправлена в 2026-12-01T08:59:39Z. Следующая 61-я AppID 1238060 не исследована. Ручная серия завершена, без новых запросов к исполнителю.
- **Базовый аудит первых 20 принят в main:** report-only PR #534, 20/20 содержательных PASS и 40 проверок фактов, без обнаруженной деградации. Разовый manual40 source PR #535 merged, директорское поручение #536 merged. Результат 40-game серии принят владельцем для текущего управленческого решения без нового аудита. **Постоянное число 10/20/40 не закреплено**, отдельного решения пользователя о постоянном лимите не было.
- **ЧАТЫ 1, 2 и 3 — свободны по текущему учёту.** Не запускать отдельный ЧАТ 1 для закрытой проверки. Фактическое состояние окон ChatGPT UI не устанавливается GitHub.
- **Авто Dossier отменён и отключён:** ChatGPT `Taste Steam Review Dossier` / `6ab3fff7016881919ac6475022e31b5e` остаётся disabled. Без повторного включения, без новых расписаний. GitHub V3 canonical intake/Deep флаги остаются для ручных результатов. Неразрешённая сортировка missing-before-refresh — отдельный вопрос, в этот аудит не входит.

## АКТУАЛЬНОЕ СОСТОЯНИЕ — вложенные DLC, 2026-11-05

- **ЧАТ 1 — свободен:** bounded исправление `steam-targeted-dlc-nested-parent-chain-guard-01` сдано новым физическим ЧАТОМ 1; исходный [PR №404](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/404) принят в main `dd20a9b973db`. Итоговый worker-report `reviews/worker_reports/steam-targeted-dlc-nested-parent-chain-guard-01.md`. Exact исходный HEAD `f3bfde4bff9a0a63152e6ac9f88de2ce53429573`; `regression` (17/17 targeted, 20/20 Search), `validate`, `backlog-disposition` PASS. Отдельного QA-чата не было. Strict parent two-hop evidence и KZT price gates сохранены; unsupported/malformed relations fail closed.
- **Ожидает отдельной live приёмки:** на новом main выполнить один штатный `Steam KZ production shortlist` и проверить collector→mailing→pre-AI, факт прохождения App_235960, завершение полного scope и свежие Dossier binding. Ранее raw Steam `cc=kz` JSON для App_2820/App_201310/App_235960 не сохранён. Не считать исправление доказанным в настоящем production без этого запуска; самостоятельный ручной запуск требует отдельного разрешения. Dossier one-shot и V2 пока не запускать.
- **ЧАТЫ 2–6 свободны** по текущей проверенной директорской доске. Никаких новых задач или QA-чатов не регистрировать без решения пользователя.

## ИСТОРИЯ НАЗНАЧЕНИЯ — вложенный DLC, 2026-11-05

## СДАННОЕ НАЗНАЧЕНИЕ — вложенный DLC, 2026-11-05

- **НОВЫЙ ЧАТ 1 — историческое назначение, завершено:** `steam-targeted-dlc-nested-parent-chain-guard-01` → `WORKER_TASK_STEAM_TARGETED_DLC_NESTED_PARENT_CHAIN_GUARD_01.md`. Пользователь разрешил исправление `App_235960` после подтверждения, что это DLC к DLC. Новый production main [run 42012646983](https://github.com/kentrap2011-hub/steam-kz-deals-2/actions/runs/42012646983) завершился `DLC App_235960 contradicts verified parent relation` уже **после успешного прохождения App_201877**, без appdetails 429 (449×HTTP 200). Рабочий чат доказывает и локально поддерживает строго подтверждённую вложенную цепочку `2820 → 201310 → 235960`, без ослабления exact parent links/identity или KZT pricing. Один source PR + self-tests + CI, **без дополнительного QA-чата**. Если доказательство не проходит, fail closed и объяснить блокер; не внедрять обход чужого parent или blind skip.
- **ЧАТЫ 2–6 свободны.** Прежний ЧАТ 1 завершил no-price fix, source [PR 401](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/401) принят, регистрационное закрытие [PR 402](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/402) принято; новая задача идёт в **НОВЫЙ физический ЧАТ 1**.
- **Следующая проверка:** после Director acceptance source PR отдельно один настоящий `main` Steam collector → mailing → pre-AI, только штатным GitHub Actions; ручной запуск требует отдельного разрешения. Не объявлять полный успех заранее, Dossier semantic workers и V2 не запускать, новых Scheduled Tasks нет.

## ИСТОРИЯ СОСТОЯНИЯ — Steam DLC без цены, 2026-11-05

- **ЧАТ 1 — свободен:** последнее разрешённое исправление `steam-targeted-dlc-missing-price-guard-01` завершено, source [PR №401](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/401) принят на main `e2aaf007ad00`. Итоговый worker-report `reviews/worker_reports/steam-targeted-dlc-missing-price-guard-01.md`; исходный exact PR HEAD `492e045c6730e70255bed41fb02e8ae3dd53b727`. Существующие `regression`, `validate`, `backlog-disposition` PASS. **Отдельного QA-чата не создавалось.** No-price `price_overview` отсутствует/null/`{}` → skip одного DLC; присутствующая и некорректная валюта/частичная структура → strict fail-closed. Подлинный live `cc=kz` ответ App_201877 в инциденте не сохранён.
- **Следующий отдельный gate — реальная проверка после merge:** сбор Steam KZ на актуальном main и следующие mailing/pre-AI; не объявлять результат production до полного workflow. Если штатный auto не запустился, ручной `Run workflow` требует отдельного пользовательского разрешения. Dossier V1 worker без свежего binding не запускать; V2 NO_GO. **ЧАТЫ 2–6 свободны** по известным назначениям.

## ИСТОРИЯ НАЗНАЧЕНИЙ — Steam Search KZ maxprice sort-total validation, 2026-11-04

- **НОВЫЙ ЧАТ 1 — зарезервирован, ожидает запуска:** `steam-search-kz-maxprice-sort-total-drift-guard-01` → `WORKER_TASK_STEAM_SEARCH_KZ_MAXPRICE_SORT_TOTAL_DRIFT_GUARD_01.md`. Одно ограниченное IMPLEMENT: source validation `maxprice=4500` завершился `9593 != 9594` между `Price_DESC` и `Name_ASC` в main run `41873904803`. Разобраться, транзиентное ли это расхождение, добавить строго bounded повторный контроль с доказательством KZ cap, без допуска «±1=равенство». При persistent mismatch / ignored cap / price leak оставить fail-closed. Разработчик самостоятельно тестирует и сдаёт один PR, не нужны новые QA/research чаты.
- **ЧАТЫ 2, 3, 4, 5, 6 свободны.** Предыдущий ЧАТ 1 закончил sliding physical cap для appdetails, source PR #397 merged в main; после реального ручного запуска `41873904803` упал ранее в `source_validation_failed`, поэтому sliding cap 180/300 ещё не проверен production. Новый физический ЧАТ 1 резервируется под отдельную KZ source-validation проблему.
- **Dossier V1:** индекс `prepared_for_date=2026-10-27`, upstream Steam не подтверждён, mailing/pre-AI skipped. Semantic one-shot Dossier запрещён до успешного полного GitHub main collector→mailing→pre-AI и актуальной worker binding. V2 отдельно NO_GO.
- **Safety/owner:** GitHub owns daily collection and exact KZ integrity. Нужно проверить exact source PR HEAD/CI/merge gate, затем один реальный main Actions. Не упрощать source price proof ради успеха и не назначать дополнительные QA, Scheduled Tasks, semantic workers.
- **Отдельно:** issue #375 по durable recovery остаётся открыт; остальные поручения без нового пользовательского решения не создаются.

## СДАННЫЙ АУДИТ — прежний физический ЧАТ 3, 2026-10-28

- **Куда отправить: НОВЫЙ ЧАТ — ЧАТ 3.** `director-repeated-registration-failures-systemic-fix-01` → `WORKER_TASK_DIRECTOR_REPEATED_REGISTRATION_FAILURES_SYSTEMIC_FIX_01.md`. Независимый **read-only** системный разбор повторения регистрационных ошибок PR №338 после почти аналогичного случая PR №317 и уже подготовленного report-only аудита PR №319: точная причинность, принятые против оставшихся на бумаге рекомендации, несколько реально разных архитектурных вариантов, **один исполнимый план исправления**. Итог — один report-only draft PR, без самостоятельной реализации/очередного общего аудита/параллельного QA.
- **Физические чаты:** пользователь подтвердил **запуск** новых ЧАТОВ 1 и 2 по заданиям PR №322 / PR №323. Они заняты независимой QA; назначенный новый ЧАТ 3 запускается отдельно после этой регистрации в `main` и успешной существующей CI. Ни одному из этих чатов не передавать Steam Actions или иные независимые задачи без нового назначения.
- **Другое:** `steam-postmerge-actions-failures-fix-01` всё ещё без worker-слота; PR №319 — уже существующий черновой отчет по предыдущему схожему эпизоду, не дублировать его исследование. Настоящие Dossier/Deep/production и Scheduled Tasks не запускать.

## СДАННЫЕ QA — прежние физические ЧАТЫ 1 и 2, 2026-10-28

- **Куда отправить: НОВЫЙ ЧАТ — ЧАТ 1**. `dossier-v1-pr322-frozen-rollover-final-delta-l3-qa-01` → `WORKER_TASK_DOSSIER_V1_PR322_FROZEN_ROLLOVER_FINAL_DELTA_L3_QA_01.md`. Отдельная физическая беседа, **не** продолжение завершённого ЧАТА 1 разработчика: одна независимая L3-проверка **только материальной поправки** frozen old-snapshot candidate+terminal в исходном PR #322, точного HEAD/CI и ранее принятых замечаний QA #330. Один report-only PR, без запуска Dossier, без merge/production и без нового source PR.
- **Куда отправить: НОВЫЙ ЧАТ — ЧАТ 2**. `progressive-deep-pr323-commercial-guard-final-delta-qa-01` → `WORKER_TASK_PROGRESSIVE_DEEP_PR323_COMMERCIAL_GUARD_FINAL_DELTA_QA_01.md`. Отдельная физическая беседа, **не** продолжение завершённого ЧАТА 2 разработчика: одна независимая проверка **только материальных изменений** Fast/Deep lexical guard в исходном PR #323 после QA #329, а также точное разбирательство красного Deep Stage 1 check в пределах merge gate. Один report-only PR, никаких повторных семантических Deep или общего аудита.
- **Подтверждено пользователем:** предыдущие физические ЧАТЫ 1 и 2 завершили работу и свободны. Их implementation reports в открытых исходных PR #322/#323 имеют статус `READY_FOR_NARROW_INDEPENDENT_DELTA_QA`; соответствующие предыдущие task IDs остаются в реестре как **complete** (исполнение заданий, не merge исходных PR). Только **новые физические** ЧАТЫ 1/2 предназначены для поручений выше. Старые беседы не переиспользовать для независимого QA.
- **Прочие pending:** `steam-postmerge-actions-failures-fix-01` сохраняет `status=active, worker_slot=null`, не резервирует номер. Dossier V2 original18 остаётся isolated/NO_GO; никакие Research/Assembly/scheduled/production запуски не разрешены.
- Запуск QA только после регистрации этой пары в `main` с успешной существующей site-task/backlog CI. Первичные PR #322/#323 остаются unmerged; приёмка — после независимых QA verdict и exact required CI, решение директора отдельно.

## ЗАВЕРШЁННЫЕ АДРЕСНЫЕ ИСПРАВЛЕНИЯ — прежние физические ЧАТЫ 1 и 2, 2026-10-28

- **ЗАВЕРШЕНО — прежний физический ЧАТ 1**. `dossier-v1-pr322-frozen-rollover-collision-repair-01` → `WORKER_TASK_DOSSIER_V1_PR322_FROZEN_ROLLOVER_COLLISION_REPAIR_01.md`. По принятой QA №330 исправить конфликт frozen rollover прямо в существующем implementation PR №322. Старую завершённую беседу ЧАТ 7 не продолжать; прежний физический QA ЧАТ 2 также выведен. Ни новый implementation PR, ни реальные Dossier запуски не разрешены.
- **ЗАВЕРШЕНО — прежний физический ЧАТ 2**. `progressive-deep-pr323-commercial-guard-targeted-repair-01` → `WORKER_TASK_PROGRESSIVE_DEEP_PR323_COMMERCIAL_GUARD_TARGETED_REPAIR_01.md`. По принятой QA №329 исправить конкретные обходы валют и смешанных алфавитов в существующем implementation PR №323. Старую завершённую беседу ЧАТ 8 не продолжать; прежний QA ЧАТ 3 выведен. Не повторять Deep и не создавать новый implementation PR.
- **Steam post-merge Actions**: отдельная незавершённая задача `steam-postmerge-actions-failures-fix-01` сохранена в registry, но прежнее назначение ЧАТ 1 снято: физический ЧАТ 1 завершился по информации пользователя, а запуск последующего задания в той беседе не подтверждён. Новое назначение для Steam Actions будет выдано отдельно; эта ожидающая задача не резервирует физический номер. В предыдущем назначении номер 1 относился к ремонту PR №322, номер 2 — PR №323; физические беседы завершены пользователем. Исторические QA/работы не переписывать.
- **Рекомендация ЧАТА 9 внедряется здесь**: DIRECTOR_PROTOCOL.md STATUS превращён в read-only STATUS/CHAT_AVAILABILITY; GitHub task status не показывает открыт ли физический ChatGPT-чат, вопрос о занятости не запускает переназначение. В §3 уточнено: тот же PR сам по себе не означает обязанность повторно использовать прежнюю завершённую беседу. Это минимальная текстовая замена, без новых валидаторов или автоматизаций. Исправление 28.10: статус `active`/`worker_slot` неначатого назначения не доказывает физическую занятость и не резервирует номер навсегда — непроверенное устаревшее назначение снимается с сохранением Task ID, затем используется минимальный доступный номер.
- Эти прежние исправления сданы в исходные PR №322/323. Дальнейший шаг — отдельная независимая QA из самого верхнего раздела, затем директорская приёмка.

## СЛЕДУЮЩИЕ ДЕЙСТВИЯ — после завершения ЧАТОВ 6–8, 2026-10-28

- **ПРИЁМКА ЧАТОВ 2–4 (28.10)**: report-only изменения №330 (Dossier V1 L3 QA), №329 (Fast/Deep lexical QA), №331 (Dossier V2 targeted diagnosis) приняты в `main`. Оба source-изменения №322 и №323 пока **НЕ ПРИНЯТЫ**: у №322 обнаружен frozen-rollover collision, у №323 — обходы валют/смешанных алфавитов. Директор отправил адресные замечания разработчикам прямо в существующие №322 и №323; исправление в тех же PR, без новых глобальных аудитов и без семантического запуска. Dossier V2 original18 остаётся isolated/no-go; отчёт №331 не разрешает автоматические semantic retries. Новые задачи или физические слоты не создавались.
- **ЗАВЕРШЕНО — физический ЧАТ 2**: `dossier-v1-pr322-manual-auth-l3-independent-qa-01` → `WORKER_TASK_DOSSIER_V1_PR322_MANUAL_AUTH_L3_INDEPENDENT_QA_01.md`. Независимая report-only проверка PR #322 с правом ручного Dossier V1: конкретно заморозка полномочий, одновременные Scheduled/Manual и create-only конфликт, точный final CI. Без запусков и изменения PR.
- **ЗАВЕРШЕНО — физический ЧАТ 3**: `progressive-deep-pr323-commercial-guard-independent-qa-01` → `WORKER_TASK_PROGRESSIVE_DEEP_PR323_COMMERCIAL_GUARD_INDEPENDENT_QA_01.md`. Независимая report-only QA PR #323: контроль реальных цен при исправлении ложных совпадений в Fast и Deep, обязательная проверка точного scope, включая CURRENT_TASK.md и добавленный read-only workflow. Без исторического replay.
- **ЗАВЕРШЕНО — физический ЧАТ 4**: `dossier-v2-original18-strict-mismatch-targeted-fix-01` → `WORKER_TASK_DOSSIER_V2_ORIGINAL18_STRICT_MISMATCH_TARGETED_FIX_01.md`. Адресно проверить причину pre-writer→writer отказа AppID 206420, enum AppID 1607130 и свежесть SULFUR; исправлять лишь доказанные V2-only дефекты. Не повторять исходный Research/Assembly и не активировать production.
- **ЧАТ 6 / Dossier V2 аудит**: завершён; report-only PR #324 принят в main, commit `49b201b3e6f87ce12b8969929a56acdf8b83d0e5`, verdict NO_GO для production. PR #322 и #323 ещё открыты; никакого самостоятельного merge до независимой QA. ЧАТЫ 1–9 и их физические номера не переназначать.
- **Переназначение до запуска (2026-10-28)**: пользователь сообщил, что новые физические ЧАТЫ 10–12 НЕ запускал. Ранее завершённые работы позволяют использовать минимальные номера 2, 3, 4 только как **НОВЫЕ физические чаты**, не продолжение старых бесед. Соответствия: 10→2 (QA Dossier V1), 11→3 (QA Fast/Deep), 12→4 (V2 mismatch). Изменены только три новые неисполненные назначения и их task-файлы; остальные физические чаты и исторические задачи не переназначались.
- Эти три задания запускаются только после merge текущей регистрации с успешным существующим site task/backlog CI; никаких дополнительных CI workflows для регистрации.

## НОВОЕ НАЗНАЧЕНИЕ — независимый разбор повторной путаницы номеров директора, 2026-10-28

- **ПРИЁМКА ОТЧЁТА**: изменение №325 принято в `main`, commit `bd5bd1f0178f8be796666b3ae36c642a1a475d52`; вывод: статусы GitHub не являются подтверждением занятости физического ChatGPT-чата. Рекомендовано отдельное read-only правило для ответов о доступности; пока не внедрено. Номера ЧАТОВ 1–12 не переназначены.
- **ЗАВЕРШЕНО — физический ЧАТ 9**: `director-chat-numbering-recurrent-after-fix-audit-01` → `WORKER_TASK_DIRECTOR_CHAT_NUMBERING_RECURRENT_AFTER_FIX_AUDIT_01.md`. Независимый report-only разбор новой ошибки «объявить 2–5 свободными по GitHub и предложить заменить только что назначенные 6–8» с сопоставлением предыдущего аудита нумерации (№306), реально принятого исправления (№308) и общего аудита директора (№319). Вывести отличающийся исполнимый способ предотвращения; один draft PR отчёта, никаких изменений правил или перераспределения физических чатов. ЧАТЫ 1–8 сохраняют свои назначения. Запуск только после merge регистрационного PR с успешными существующими CI.

## АКТУАЛЬНЫЕ НОВЫЕ НАЗНАЧЕНИЯ — 2026-10-28

- **ЗАВЕРШЕНО — физический ЧАТ 6, аудит нового Dossier V2**: `dossier-v2-real-original18-quality-audit-01` → `WORKER_TASK_DOSSIER_V2_REAL_ORIGINAL18_QUALITY_AUDIT_01.md`. Независимый report-only аудит реальных 14 сохранённых sandbox-досье и четырёх исключений, включая точную причину расхождения по AppID 206420. Без новых семантических запусков, изменений state и production.
- **ЗАВЕРШЕНО — физический ЧАТ 7, исходная реализация ручного Dossier**: `dossier-v1-explicit-manual-one-shot-authorization-01` → `WORKER_TASK_DOSSIER_V1_EXPLICIT_MANUAL_ONE_SHOT_AUTHORIZATION_01.md`. Ограниченное разрешение user-launched one-shot через существующий GitHub runtime, без новых scheduler/queue/retry; implementation PR и независимая L3 QA **до merge**, никаких настоящих ручных запусков во время разработки.
- **ЗАВЕРШЕНО — физический ЧАТ 8, исходная реализация исправления Deep**: `progressive-deep-commercial-token-false-positives-fix-01` → `WORKER_TASK_PROGRESSIVE_DEEP_COMMERCIAL_TOKEN_FALSE_POSITIVES_FIX_01.md`. Исправить обнаружение валютного фрагмента внутри обычного слова и все подтверждённые аналогичные дефекты той же проверки; сохранить коммерческие запреты. Один ограниченный PR с регрессионными тестами; GitHub recovery не трогать.
- Три независимых fileset/owner. Все задачи доступны к запуску **только после merge этого регистрационного PR и успешного существующего CI**. Прежние физические чаты и registry items не переназначаются.

## НОВОЕ НАЗНАЧЕНИЕ — повторные ошибки директора, 2026-10-27

- **НОВЫЙ физический ЧАТ 5**: `director-recurrent-long-prompts-slow-registration-audit-01` → `WORKER_TASK_DIRECTOR_RECURRENT_LONG_PROMPTS_AND_SLOW_REGISTRATION_AUDIT_01.md`. Независимое исследование повторения длинных директорских запусков и многоэтапной регистрации после прежних аудитов и частично принятых правок. Проверить фактический цикл предыдущего регистрационного задания и почему существующие правила не сработали; предложить несколько новых механизмов с сопоставлением цены/рисков и практичный вариант. Только один report-only draft PR. НЕ менять правила/CI/production, не назначать дополнительно другие аудиты. Запуск после подтверждения успешной регистрации в `main`.

## АКТУАЛЬНО — Steam post-merge исправления, 2026-10-27

- **НАЗНАЧЕНИЕ СЛОТА СНЯТО — ОЖИДАЕТ НОВОГО ЧАТА**: `steam-postmerge-actions-failures-fix-01` → `WORKER_TASK_STEAM_POSTMERGE_ACTIONS_FAILURES_FIX_01.md`. Два подтверждённых красных main GitHub Actions после принятия PR #311: `Validate mailing policy` (version/profile-binding check) и `Build offer family resolution` (`App_1492680` missing from mailing feed). Одна ограниченная исправляющая ветка/PR, только связанные regression/CI. Директор принимает результат; manual production НЕ запускать. Назначение готово только после merge регистрационного PR с успешным site tasks CI.
- **Принятые PR #311 и #312** уже в `main`. Изменения кода объединены; задачи витрины и ITAD в реестре остаются активными до реальной production-приёмки. Не пересоздавать прежние PR. Реальный Steam collector после merge запущен штатно, но production acceptance ещё не доказан.
- **Dossier V2 original18**: owner Freeze+Authorize уже успешно создали isolated sandbox; ЧАТ 4 ведёт отдельный настоящий Research. Старый Dossier/Deep остаются production-active по своим существующим контрактам; новую разработку/расписания не включать.

## ИСТОРИЯ — прежний handoff перед запуском original18, 2026-10-27

- Сначала готовить пользователю **настоящий Dossier V2 Research launcher**, с ручными owner GitHub Actions freeze v2 + authorize v2 и только фактическими маркерами. PR #309 **merged** 27.10, main `3210d0fd58b9bad687ab8f70d529fdf0535e586b`, кодовая CI 68/68 зелёная, но реальный trial **0/18** и `sandbox/dossier-notes-v2-original18-first` пока отсутствует; глобальная семантика/production выключены. Нет отчёта независимой pre-merge L3 QA; не заявлять PASS, применять адресные рисковые запреты. Полный короткий запуск и актуальная последовательность в самом верху `DIRECTOR_HANDOFF_CURRENT.md`; без нового проекта.
- **Затем ITAD:** #311 отдельный code PASS по QA #314, draft/unmerged; #312 уже исправил конкретную проблему offscreen analysis после топ-100, новый head `f27a85d4f6f3c22f682932a64d0026e633d01f60`, targeted CI success, всё ещё unmerged. Выполнить только узкую совместную проверку дельты, согласовать единый `scripts/build_final_visual_payload.py`, принять оба в main по gates, провести одно **штатное** real production обновление с проверкой метрик и UI. Не повторять зелёный общий QA и не назначать новый ЧАТ 2.
- После merge №309 существующий main build имел **FAIL freshness** из-за stale Steam source, не из-за доказанного Dossier defect. Реальное коммерческое обновление должно закрыть freshness; не делать вид, что уже прошло.

## К ЗАВЕРШЕНИЮ PR №309 — финальная risk-based приёмка, 2026-10-27

- **НОВЫЙ ЧАТ 4**: `dossier-v2-original18-pr309-final-l3-acceptance-01` → `WORKER_TASK_DOSSIER_V2_ORIGINAL18_PR309_FINAL_L3_ACCEPTANCE_01.md`. Пользователь прямо поручил принять готовый PR #309 original18 Dossier V2. Исходный ЧАТ 3 закончил реализацию; 68/68 целевых CI уже прошли. Одно узкое независимое L3 review только владельческого grant, GitHub workflows, scoped sandbox, typed Research/Assembly receipts и строгого writer; не повторять тесты, не запускать реальные 18, не создавать новую QA цепочку. После PASS директор объединяет тот же PR #309, затем владелец вручную выполняет actions freeze/authorization.
- Прежний ЧАТ 4 по ITAD/Steam завершил report-only PR #314: #311 PASS standalone, combined CHANGES_REQUIRED из-за утраты анализов игр вне топ-100. Конкретная исправимая дельта направлена **существующему ЧАТУ 2 в PR #312**, никаких новых экспертиз для неё.

## ЗАВЕРШЕНИЕ РАЗРАБОТКИ: совместная приёмка №311 + №312, 2026-10-27

- **НОВЫЙ ЧАТ 4**: `steam-50-top100-itad-joint-production-acceptance-01` → `WORKER_TASK_STEAM_50_TOP100_ITAD_JOINT_PRODUCTION_ACCEPTANCE_01.md`. Одна независимая ограниченная L3-проверка производственных изменений PR #311 и #312, обоих уже прошедших CI, с совместной проверкой `scripts/build_final_visual_payload.py` и конкретным PASS/CHANGES_REQUIRED без второй цепочки проверок. Никаких правок runtime/production или принятия PR самим QA.
- После положительного результата директор последовательно согласует и объединяет оба PR и выполняет **один штатный** `main` Steam production update с проверкой действительных результатов скидок, DLC, комплектов, ITAD, сайта. Не смешивать с отдельным PR #309 по Dossier V2 ЧАТА 3.

## НОВЫЕ ПАРАЛЛЕЛЬНЫЕ ПОРУЧЕНИЯ — 2026-10-26

- **НОВЫЙ ЧАТ 1 — Steam KZ скидки ≥50% / топ-100:** `steam-50-top100` → `WORKER_TASK_STEAM_DISCOVERY_50_PERCENT_DISCOUNT_TOP100_IMPLEMENT_01.md`. Реализовать прежнее пользовательски согласованное предложение в существующем Steam discovery/selection/site пути, без второй очереди и без перезапуска Dossier. Не редактировать файлы giveaway identity и общие директорские файлы.
- **НОВЫЙ ЧАТ 2 — ITAD для раздач Epic/GOG:** `giveaway-itad` → `WORKER_TASK_GIVEAWAY_ITAD_IDENTITY_IMPLEMENT_01.md`. Реализовать ранее согласованный provider-neutral ITAD identity adapter для раздач; не менять Steam shortlist/top-100 filters, Dossier V2 и директорские файлы, не сохранять API secrets в Git.
- **ЧАТ 3 — Dossier V2 original18:** отдельное ранее назначенное `dossier-v2-original18-real-pilot-end-to-end-route-implement-01`; НЕ переиспользовать его номер или пересекаться с issuer, Research/Assembly receipts и V2 contracts.
- Ранее назначенные задачи нумерации ЧАТ 1 (report #306), provenance ЧАТ 2 (merged #266), overhead ЧАТ 4 (report #305) фактически завершены; их registry status приведён к `complete`. Это новые физические ЧАТЫ 1/2, а не продолжения старых контекстов. Работа ЧАТА 3 не блокирует задачи 1/2. Прежние записи ниже — исторические snapshots, не live назначения.

## НОВОЕ ИСПОЛНЕНИЕ — Dossier V2 на исходных 18 играх, 2026-10-26

- **НОВЫЙ ЧАТ 3**: `dossier-v2-original18-real-pilot-end-to-end-route-implement-01` → `WORKER_TASK_DOSSIER_V2_ORIGINAL18_REAL_PILOT_END_TO_END_ROUTE_IMPLEMENT_01.md`. Задача — не RECON и не QA: реализовать и, при наличии инструментов, осуществить исполняемый one-shot scoped Research → Assembly → GitHub sandbox receipts/штатное сохранение для исходных 18 игр. Пользователь дал явное разрешение на это испытание; не повторять запрос, не включать production/V1. Не заявлять живой запуск без фактического GitHub run/semantic результата.
- Уже в main №266 (исправлен issuer), №270 (14/14 тестов receipt), №274 (штатное изолированное сохранение). Главная недостающая часть — разрешённая связь с реальным semantic worker, а не очередная проверка тестов. Нельзя автоматически превращать offline tests в выполнение.
- **ЧАТ 1:** завершён report-only draft [№306](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/306), причины путаницы нумерации и варианты модели. Это не зависимость и не gate для испытания 18 игр.

## НОВОЕ НЕЗАВИСИМОЕ ПОРУЧЕНИЕ — НУМЕРАЦИЯ И МОДЕЛЬ ЧАТОВ, 2026-10-26

- **НОВЫЙ ЧАТ 1**: `director-chat-numbering-cause-and-redesign-options-audit-01` → `WORKER_TASK_DIRECTOR_CHAT_NUMBERING_CAUSE_AND_REDESIGN_OPTIONS_AUDIT_01.md`. Независимо выяснить причины повторной путаницы номеров, физического чата и task ID; сравнить любые варианты от точечной правки правил до отказа от самой модели Director/worker или введения другой роли; для каждого варианта плюсы, минусы, риски и цена внедрения. Только самостоятельный отчёт, не изменять текущую схему до решения пользователя.
- **НОВЫЕ ЧАТЫ 2 и 4** пользователь уже запустил по другим заданиям. Они остаются самостоятельными активными физическими диалогами; этот ЧАТ 1 их не переназначает. ЧАТ 3 свободен. Поручение ЧАТА 1 не является prerequisite для завершения Dossier V2 или параллельного широкого исследования ЧАТА 4.

## НОВЫЕ ПОРУЧЕНИЯ ПО РЕШЕНИЮ ПОЛЬЗОВАТЕЛЯ — 2026-10-26

- **НОВЫЙ ЧАТ 2:** `dossier-v2-pr266-remove-extra-freeze-provenance-gate-01` → `WORKER_TASK_DOSSIER_V2_PR266_REMOVE_EXTRA_FREEZE_PROVENANCE_GATE_01.md`. Пользователь отверг дополнительную внешнюю аттестацию происхождения freeze в личном проекте. Удалить именно искусственный блокирующий gate из уже исправленного №266; штатное разрешение на конкретный запуск, записи по 18 и режим V1 сохранять. Не запускать настоящий V2 Research/Assembly.
- **НОВЫЙ ЧАТ 4:** `director-verification-overhead-operating-model-options-audit-01` → `WORKER_TASK_DIRECTOR_VERIFICATION_OVERHEAD_OPERATING_MODEL_OPTIONS_AUDIT_01.md`. Независимо разобрать циклические перепроверки и конфликтующие director PR и **свободно** сравнить минимальные изменения, релизные роли, полный редизайн рабочего процесса и прочие модели. Не ограничивать число альтернатив или их глубину, но не менять код/правила без решения пользователя.
- Прежние ЧАТ 2 (исправил №266) и ЧАТ 4 (проанализировал Dossier) **завершены**; номера выше только для НОВЫХ физических диалогов. Работы параллельны. Предыдущее №299 принято в main, №270 тесты 14/14 прошли, но №270 пока не принято в main. №300 обновлялось после №301, однако из-за дальнейших изменений правила снова возник merge conflict; до нового совместимого решения не говорить, что оно принято. Ни один настоящий V2 запуск не разрешён.

## ТЕКУЩИЕ ЗАВЕРШЁННЫЕ РАБОТЫ — 2026-10-26

- Старые ЧАТЫ 1–4 из предыдущего назначения завершены, отчёты №302, исправление №266, тесты №270 и №298. Для №270 GitHub фактически выполнил **14/14** целевых и **37/37** сопутствующих тестов, а после тестов добавлен только отчёт. Повторять их не нужно. Код №270 ещё не принят в main.
- Исправление коротких команд №299 принято в main, предыдущие №290 и старые назначения не переносились. Сверка статусов и простое объяснение решений находятся в этом №300.
- В №266 подтверждённая ошибка формы заморозки исправлена; штатный путь будущего запуска ещё заблокирован отдельной внешней аттестацией, которую пользователь счёл лишней. **НОВЫЙ ЧАТ 2** по зарегистрированному выше поручению делает только её удаление. Новый Research/Assembly пока выключен.
- Не назначать больше общий QA по уже закрытым пунктам; будущие изменения правил работы чатов пользователь поручил исследовать **НОВОМУ ЧАТУ 4** без навязанного решения.

## ИСТОРИЧЕСКАЯ ПЕРЕДАЧА — 2026-10-25 (устаревшие назначения, не использовать как текущее состояние)

- **ЧАТ 1 завершил код:** draft PR #274, exact HEAD `f7f2f54023acf2d66a8fd54a2888ec1497582781`; отдельное принятие готового Dossier V2, старая ошибка разрешений исправлена, 8 checks green. Не сливать без точного gate.
- **ЧАТ 2 завершил независимый QA:** report-only PR #284 — `PASS_FOR_DIRECTOR_MERGE_REVIEW` ровно для этого HEAD #274. Следующий Director должен принять решение о безопасном merge неактивного кода по protocol (не равно запуску).
- **ЧАТ 3 завершил QA Research:** report-only PR #282 — нет доказанных дефектов #270, но 14 тестов не запущены; #270 НЕ принят.
- **ЧАТ 4 назначен:** `dossier-v2-pr270-existing-tests-execution-qa-01`; требуется фактический запуск 14 уже написанных тестов. Пока нет подтверждённого итогового отчёта.
- **ЧАТ 5 назначен:** `director-launch-prompt-length-drift-diagnosis-01`; задача уже зарегистрирована PR #286, диагностика почему длиннеют копируемые промпты. Только отчёт, не менять директорские правила.
- **План:** (1) решение о #274 после актуальных merge gates, (2) фактические тесты #270 и решение о его принятии, (3) отчёт #5, (4) отдельный PR #266 с прежним QA CHANGES_REQUIRED и необходимые V2 полномочия/совместимость, (5) только после разрешения пользователя реальная проба на исходных 18 играх. Старый Dossier и production не трогать; новые GitHub Actions/CI не создавать. Подробнее — верх `DIRECTOR_HANDOFF_CURRENT.md`.
- **Launch policy:** краткие команды `ЧАТ N — название / Repository / main / CHAT_PROTOCOL START / WORKER_TASK_*.md` с запретом других repo; вся подробная инструкция уже в GitHub. Не пересказывать её пользователю.

## DIRECTOR PARALLEL DIAGNOSIS — 2026-10-25: why director launch prompts grow

- **USER DECISION:** create one independent investigation of recurring director-chat drift toward increasingly long copyable worker-launch prompts, despite the already required short-launch contract in DIRECTOR_PROTOCOL.md §2.
- **НОВЫЙ ЧАТ 5:** `director-launch-prompt-length-drift-diagnosis-01` → `WORKER_TASK_DIRECTOR_LAUNCH_PROMPT_LENGTH_DRIFT_DIAGNOSIS_01.md`. Read-only diagnosis of repeated task-content duplication across director handoffs, rule/application gaps and confusing examples; one grounded minimal recommendation, a short sample launch, and report-only PR. Distinct from earlier Chat 4 work on overly technical wording (PR #272 / proposed #275).
- **Separation:** ЧАТЫ 2 и 4 continue PR #274 final QA and PR #270 existing-test execution independently. This task does not edit protocols or any current work, and makes no new governance rule without user approval.
- **Constraints:** no new scripts, CI, workflows, validators, automations, Research/Assembly or production modifications.

## DIRECTOR CURRENT PARALLEL FINAL CHECKS — 2026-10-25: accept PR #274 and run PR #270 tests

- **USER DECISION:** finish verification without introducing another development/review loop. Two separate, non-overlapping tasks registered to process completed drafts #274 and #270. These are checks of inactive code, not V2 Research/Assembly execution or permission to change production.
- **НОВЫЙ ЧАТ 2:** `dossier-v2-pr274-enabled-fix-final-independent-qa-01` → `WORKER_TASK_DOSSIER_V2_PR274_ENABLED_FIX_FINAL_INDEPENDENT_QA_01.md`. One bounded independent review of newly corrected PR #274 HEAD `f7f2f54023acf2d66a8fd54a2888ec1497582781` for the previously proven enabled-state contradiction from QA #279. Existing green test coverage for `offline_fixture=False`, A/C accepted despite invalid B, V1 unchanged. Report-only PR, no new CI/Actions.
- **НОВЫЙ ЧАТ 4:** `dossier-v2-pr270-existing-tests-execution-qa-01` → `WORKER_TASK_DOSSIER_V2_PR270_EXISTING_TESTS_EXECUTION_QA_01.md`. Execute the **already authored** 14 Research Notes V2 tests in PR #270 at HEAD `97f30cbfe3285610649c85e96d4ae179644d677e`, using a narrow source retrieval path through available GitHub connector if direct checkout is unavailable. Do not repeat solely read-only review #282. Report actual executed cases or precise irreducible barrier.
- **Prior completed work:** ЧАТ 1 update #274 passed eight GitHub checks; independent ЧАТ 3 report #282 identified no code defect but could not execute 14 Research tests. Do not merge #274/#270 without corresponding finished evidence and separate Director decision.
- **Restrictions:** no new workflows, CI, GitHub Actions, validators, automation, production changes, real Research/Assembly, or V2 enablement. Do not edit #266, #270 or #274 implementation branches.

## DIRECTOR CURRENT PARALLEL QA — 2026-10-25: PR #270 Research storage

- **USER DECISION:** независимо проверить окончательную версию кода Research Notes V2 в PR #270, не повторяя проверку готового Dossier PR #274. Это проверка сохранения **промежуточных сведений**, а не финального анализа; настоящий Research/Assembly не запускать.
- **НОВЫЙ ЧАТ 3:** `dossier-v2-pr270-remote-research-independent-qa-01` → `WORKER_TASK_DOSSIER_V2_PR270_REMOTE_RESEARCH_INDEPENDENT_QA_01.md`. Проверить PR #270 на HEAD `97f30cbfe3285610649c85e96d4ae179644d677e` (обновить SHA при фактическом изменении): отдельная удалённая GitHub-запись Research, точное подтверждение после записи, независимость игр, запрет ложного успеха при ошибках, существующие тесты. Только отчёт в отдельном черновике, никаких изменений кода.
- **Параллельно НОВЫЙ ЧАТ 1:** `dossier-v2-pr274-enabled-path-contract-fix-01` исправляет конкретную ошибку допусков финального Dossier V2 в PR #274. Файлы и назначения не пересекаются; не смешивать результаты этих двух чатов.
- **Границы:** без новых GitHub Actions, CI, валидаторов, автоматизаций, реальных Research/Assembly, публикации, production или самостоятельного объединения PR. Заключение независимого проверяющего не заменяет разрешение настоящего запуска.

## DIRECTOR CURRENT FIX — 2026-10-25: resolve proven V2 authorized-path contradiction

- **USER DECISION:** ЧАТ 1 исправляет ровно один обнаруженный независимой проверкой №279 дефект в существующем PR #274. Действительный V2 режим требует активного допуска, а вложенная старая проверка запрещает активный режим; текущий успешно проверенный offline-путь этого не замечал.
- **НОВЫЙ ЧАТ 1:** `dossier-v2-pr274-enabled-path-contract-fix-01` → `WORKER_TASK_DOSSIER_V2_PR274_ENABLED_PATH_CONTRACT_FIX_01.md`. Продолжить черновик PR #274 от проверенного HEAD `7d1167ae4201c712fcdcf18330d55c3be5889fb1` с обновлением до фактического HEAD; исправить несовместимые правила без ослабления выключенного по умолчанию V2, независимости игр, общего писателя или старого Dossier. Добавить один целевой тест для `offline_fixture=False`, используя прежние проверки.
- **QA №279:** отчёт готов, доказанный дефект; PR #274 **не принимать** до исправления и последующей краткой независимой проверки нового HEAD. Не повторять теоретический аудит или старые этапы.
- **Parallel suggestion, NOT assigned:** Независимая итоговая проверка обновлённого PR #270 Research Notes V2 (фактическая возможность отдельной удалённой записи и подтверждения, выполнение уже написанных тестов без новой инфраструктуры). ЧАТ 3 закончил разработку, но последний код не проверялся независимым проверяющим; начинать только после отдельного согласия пользователя.
- **Restrictions:** никакого реального Research, Assembly, включения production, Deploy, изменения PR #266/#270, новых GitHub Actions/CI/автоматизаций.

## DIRECTOR CURRENT QA ASSIGNMENT — 2026-10-25: verify PR #274 per-game GitHub hookup

- НОВЫЙ ЧАТ 2: dossier-v2-pr274-writer-hookup-independent-qa-01 / WORKER_TASK_DOSSIER_V2_PR274_WRITER_HOOKUP_INDEPENDENT_QA_01.md. Независимая read-only проверка draft PR #274 на exact HEAD 7d1167ae4201c712fcdcf18330d55c3be5889fb1. Проверить выключенный ручной V2-вход в existing shared writer, поштучную запись A/C при ошибке B и сохранность V1, уже существующие тесты/CI. Отдельный короткий отчёт, без изменений кода.
- ЧАТ 1 завершил реализацию PR #274, восемь существующих проверок GitHub на этой версии прошли. Принятия кода и разрешения реального запуска пока нет.
- Запреты: никакого Research/Assembly, production, workflow dispatch, новых GitHub Actions/CI/автоматизаций или работ над PR #266/#270. Вывод только по конкретному PR #274.

## DIRECTOR CURRENT ASSIGNMENT — 2026-10-24: finish V2 individual GitHub writer hookup

- **USER DECISION:** finish connecting the already-written per-game final V2 acceptance in draft PR #274 to the existing locked GitHub canonical writer. Prior Chat 1 delivered offline writer logic but not the live GitHub entry. This is authorization to implement and test with synthetic/disposable data, NOT authorization to execute actual Research/Assembly, make production writes or enable V2.
- **НОВЫЙ ЧАТ 1:** `dossier-v2-individual-github-writer-hookup-01` → `WORKER_TASK_DOSSIER_V2_INDIVIDUAL_GITHUB_WRITER_HOOKUP_01.md`. Continue existing draft PR #274 at reference HEAD `5caa9024741383517d49140fda64b394d3c7235b`, then refresh exact GitHub HEAD. Implement bounded disabled-by-default V2-only input hook and shared-writer integration; preserve atomic 3-game V1 legacy. Test A valid / B invalid / C valid from end to end on safe test data where tooling allows, without mistaking local fixture for live GitHub.
- **Dependency/ownership:** PR #266 issuer and PR #270 Research receipts remain open, separately owned. Do not edit their files or merge/activate them. If canonical V2 contract conflicts with PR #266, resolve narrow V2-only precedence without overwriting the other branch or report one exact necessary merge/order constraint. No new Actions, CI, validators, writer, scheduler or automation.
- **After Chat 1:** check updated code + existing checks and assign one independent exact-HEAD review before any merge or real one-shot trial; no production changes.

## DIRECTOR CURRENT NEXT IMPLEMENTATION — 2026-10-24: finish real Research save and per-game V2 acceptance

- **USER DECISION:** complete two necessary components, then decide a separately authorized real one-shot trial with the unchanged original 18 games. This is developer authorization only, not actual Research/Assembly, remote semantic writes, production, Deploy, or changing the current inactive V2 flags.
- **НОВЫЙ ЧАТ 1:** `dossier-v2-individual-canonical-publish-finish-01` → `WORKER_TASK_DOSSIER_V2_INDIVIDUAL_CANONICAL_PUBLISH_FINISH_01.md`. Continue draft PR #274 on its existing implementation branch (or one explicitly dependent proposal) and finish future V2 canonical single-game acceptance using current strict validator and shared writer, without changing V1 atomic publication. If owner/authorization prevents safe path, report exact blocker, do not fake acceptance.
- **НОВЫЙ ЧАТ 3:** `dossier-v2-research-github-persistence-finish-01` → `WORKER_TASK_DOSSIER_V2_RESEARCH_GITHUB_PERSISTENCE_FINISH_01.md`. Continue draft PR #270 on its existing branch (or one explicitly dependent proposal). Finish remote GitHub create-only per-game Research receipts and re-fetch proof, and run authored tests; report blocked instead of claiming success when local-only.
- **Separation:** ЧАТ 1 stays on PR #274 final acceptance paths; ЧАТ 3 stays on PR #270 Research receipt paths. Neither edits PR #266 issuer or PR #275 director protocol. No new GitHub Actions, CI, validators, recurring workers or automation. Existing checks and final bounded independent review before any live trial. No real research authorization is implied by this task.
- **Prior deliveries:** ЧАТ 1 #274 complete but final canonical writer blocked; ЧАТ 2 QA #273 complete with tests unexecuted; ЧАТ 4 #272 complete and minimal director language patch in draft #275 pending separate review.

## DIRECTOR CURRENT PARALLEL ASSIGNMENTS — 2026-10-24: individual Dossier, receipt QA, plain Russian

- **РЕШЕНИЕ ПОЛЬЗОВАТЕЛЯ:** для Dossier V2 оценить и, если действительно нужно, немедленно реализовать поштучное принятие итоговых анализов: ошибочная игра не задерживает готовые. Research→Assembly independent handling **already exists**, не переписывать. Не трогать общий V1 production writer и не активировать V2.
- **НОВЫЙ ЧАТ 1:** `dossier-v2-individual-final-acceptance-implement-01` → `WORKER_TASK_DOSSIER_V2_INDIVIDUAL_FINAL_ACCEPTANCE_IMPLEMENT_01.md`. Один ограниченный draft PR после текущей регистрации; реализовать только при подтверждённой необходимости и безопасной границе, иначе конкретный блокер или ALREADY_SUPPORTED. Не пересекаться с незавершёнными PR #266 и #270.
- **НОВЫЙ ЧАТ 2:** `dossier-v2-pr270-receipts-independent-qa-01` → `WORKER_TASK_DOSSIER_V2_PR270_RECEIPTS_INDEPENDENT_QA_01.md`. Независимо проверить код ЧАТА 3 в PR #270, HEAD `676d7473e5fda85e8e07bfdbb206859d69e3be69` и реально запустить новые offline тесты если возможно. ЧАТ 3 код сдал; сейчас QA отдельно.
- **НОВЫЙ ЧАТ 4:** `director-plain-russian-communication-diagnosis-01` → `WORKER_TASK_DIRECTOR_PLAIN_RUSSIAN_COMMUNICATION_DIAGNOSIS_01.md`. Чётко установить, почему директор нарушает ожидание пользователя «объясняй простым русским, без лишних терминов». Диагноз и одно малое предложение, report-only. Не вводить новые правила без отдельного решения.
- Все три чата независимы. NO new GitHub Actions/CI/validators/automations, no real Research/Assembly, Deploy, canonical writes, production or self-merge. Previously completed QA of PR #266 found one uncorrected issue; не объявлять PR #266 принятым.

## DIRECTOR CURRENT QA ASSIGNMENT — 2026-10-24: independent exact-HEAD PR #266 issuer review

- **НОВЫЙ ЧАТ 2:** `dossier-v2-existing-issuer-pr266-independent-qa-01` / `WORKER_TASK_DOSSIER_V2_EXISTING_ISSUER_PR266_INDEPENDENT_QA_01.md`. Report-only independent QA of existing manual Dossier V2 issuer adapter in **draft PR #266 HEAD `1d46b84aff35feee0aca68fc8ad9f3154a330036`**. Starts after registration PR merge and existing green checks. Investigate legacy V1 compatibility, immutable grants, default-disabled V2, authority/actor proof and replay/ref races; give PASS_FOR_DIRECTOR_MERGE_REVIEW or CHANGES_REQUIRED, independent branch and exact-HEAD evidence.
- **ЧАТ 1 implementation:** draft PR #266 submitted, awaiting QA. Do NOT merge or authorize any real V2 issuer dispatch, Research, Assembly, canonical ingest or production on the strength of this task. No new GitHub Actions/CI/validators/automations.
- **НОВЫЙ ЧАТ 3 PLANNED (registration gates first):** `dossier-v2-research-per-item-receipts-implement-01` / `WORKER_TASK_DOSSIER_V2_RESEARCH_PER_ITEM_RECEIPTS_IMPLEMENT_01.md`. Independently implement only a bounded inactive per-item Research Notes V2 GitHub receipt component reusing existing transport/receipt primitives; no overlap with seven PR #266 paths, no new workflow/CI/validator or live writes. Stop as BLOCKED if strict ownership/authority prevents safe offline implementation. Chat 2's PR #266 independent QA continues unchanged.

## DIRECTOR CURRENT ASSIGNMENT — 2026-10-24: implement V2 reuse of original manual Research issuer

- **USER AUTHORIZATION:** adapt existing V1 GitHub-owned **manual** freeze + separate one-use Research feasibility approval pattern for **inactive** Notes V2, as proven in report-only PR #264. This is code/contract implementation authorization only, **NOT** a human Research grant, marker issuance, workflow dispatch, real semantics, Assembly, production or cutover.
- **НОВЫЙ ЧАТ 1:** `dossier-v2-existing-issuer-adapt-implement-01` → `WORKER_TASK_DOSSIER_V2_EXISTING_ISSUER_ADAPT_IMPLEMENT_01.md`, PLANNED until registration PR merge and successful **existing** CI. One minimal code/contract + existing tests draft PR using already existing manual issuer machinery; preserve V1 and V2 inactive fail-closed state. No NEW workflows/CI/Actions/validators. A minimal additive switch in an existing manual issuer workflow is allowed only if provably required and disabled by default; existing CI checks are untouchable.
- **NEXT:** after Chat 1 code draft with exact HEAD, Director assigns an independent NEW ЧАТ 2 QA. No real V2 trial or activation yet.
- Previous ЧАТ 1 report #264 (`CONTRACT_BLOCKED_REUSE_DECISION`) is concluded; authorizes reasoning but is not a live V2 grant. Historic V1 authorization commit cannot be reused.

## DIRECTOR CURRENT ASSIGNMENT — 2026-10-24: REUSE existing Dossier Research launch before a new V2 issuer

- **User decision:** priority Dossier, not new Progressive Deep worker. Already-run original Research (18 games, 14 received, 2 invalid/4 missing) had an actual sandbox marker and GitHub confirmation; first prove what can safely be reused by V2. Do **not** invent a new issuer/CI/check by default.
- **НОВЫЙ ЧАТ 1**: `dossier-v2-original-run-issuer-reuse-01` / `WORKER_TASK_DOSSIER_V2_ORIGINAL_RUN_ISSUER_REUSE_01.md`, PLANNED until registration PR existing CI success and main merge. Compare exact original marker `bb63cc291eba5aa8fc56e2920ef84d131ac28a4f` and authorization `2a726cf6731c0fc1e7bc809474627383c107ef9b` with the proved V2 trusted prospective issuer blocker (report PR #261). Single compatibility matrix, one minimal inactive offline adapter ONLY if no new authority is created; otherwise contract blocked report. No Research/Assembly execution, marker/manifest issuance, new CI/Actions/validators or production changes.
- Previous ЧАТ 1 (#261) and ЧАТ 2 (#262) finished report-only. No new Deep task here; manual Deep run is user's separate choice. Existing Fast remains authoritative until separately authorized cutover.

## DIRECTOR CURRENT AUTHORIZATION — 2026-10-23: parallel Dossier V2 and Progressive Deep

- **USER APPROVED launch prompts:** New independent ЧАТ 1 and ЧАТ 2 to move analysis work forward; neither replaces an already-running semantic worker. No new GitHub Actions/CI/validators/automations or changes to existing checks, no real semantic execution, deploy or production.
- **НОВЫЙ ЧАТ 1:** `dossier-v2-next-safe-component-01`, `WORKER_TASK_DOSSIER_V2_NEXT_SAFE_COMPONENT_01.md`: one proven first inactive V2 technical component after merged PRs #239/#243. If authority cannot safely be bounded, report `CONTRACT_BLOCKED` rather than create fake writer. One draft PR + independent QA before code merge.
- **НОВЫЙ ЧАТ 2:** `progressive-deep-current-queue-unblock-01`, `WORKER_TASK_PROGRESSIVE_DEEP_CURRENT_QUEUE_UNBLOCK_01.md`: exact existing Deep queue/receipt status and one proven local blockage, optionally small offline fix, otherwise report only. Do not run semantic Deep or Fast cutover.
- Past physical ЧАТ 1/#255 protocol work and ЧАТ 2/#257 QA are DONE; new slots refer to new physical conversations. Report-only ЧАТ 3 #258 and ЧАТ 4 #259 are also complete and not authority for repairs.

## DIRECTOR PARALLEL ASSIGNMENTS — 2026-10-23: Steam Reviews and public Pages

- User approved **parallel** new worker assignments, no new CI/Actions/validators and no edits to Dossier/Deep.
- **НОВЫЙ ЧАТ 3:** `steam-reviews-429-publication-reliability-01`, `WORKER_TASK_STEAM_REVIEWS_429_PUBLICATION_RELIABILITY_01.md`: existing Steam Reviews 429/publication lane; evidence-first single isolated bug fix only if proven, otherwise report-only, draft PR and independent QA before implementation merge. No site workflow or production execution.
- **НОВЫЙ ЧАТ 4:** `pages-live-delivery-freshness-followup-01`, `WORKER_TASK_PAGES_LIVE_DELIVERY_FRESHNESS_FOLLOWUP_01.md`: address previous PR #245 live Pages HTTP readback and freshness proof, report-only; no deployment, UI/currency, source/data writes.
- Separate owners: common publication changes must be escalated; no competing edits. ЧАТ 1 draft PR #255 awaits independent ЧАТ 2 QA. Old ЧАТ 3 #244 / ЧАТ 4 #245 are completed reports, not permission for settings changes or a Deploy.

## DIRECTOR CURRENT ASSIGNMENT — 2026-10-23: typed decision fast path without new CI

- **РЕШЕНИЕ ПОЛЬЗОВАТЕЛЯ:** approved limited director protocol fast path and human anti-aging guard. **Rejected any NEW GitHub Actions, CI, automated validators, pipelines or scheduled checks** for this governance change. Preserve already existing checks/QA/authorization. No Dossier/Deep modification.
- **НОВЫЙ ЧАТ 1, implementation PLANNED:** `director-typed-fastpath-anti-aging-implement-01` → `WORKER_TASK_DIRECTOR_TYPED_FASTPATH_ANTI_AGING_IMPLEMENT_01.md`. Edit only `DIRECTOR_PROTOCOL.md` plus worker report, small draft PR, no merge; STOP/typed STATUS/DECIDE/REGISTER/MERGE and one human future-rule replacement discipline from ЧАТ 6/7 audit reports. This supersedes neither the already merged inactive V2 PR #243 nor its real activation blockers.
- **НОВЫЙ ЧАТ 2, independent QA PLANNED/BLOCKED until ЧАТ 1 draft PR:** `director-typed-fastpath-anti-aging-independent-qa-01` → `WORKER_TASK_DIRECTOR_TYPED_FASTPATH_ANTI_AGING_INDEPENDENT_QA_01.md`. Review exact implementation HEAD, report-only draft PR, no source edits or merge. Do not dispatch simultaneously before developer PR.
- **RECENTLY COMPLETED:** previous ЧАТ 1 V2 task accepted via implementation PR #243, old ЧАТ 2 QA PR #249 reported PASS; ЧАТ 5 #248, ЧАТ 6 #251, ЧАТ 7 #253 completed audit reports. Their *old physical chats retire*; draft reports may remain open, but they are not active implementations. ЧАТ 3 #244 and ЧАТ 4 #245 report-only audits have no requested implementation now.
- **Director next:** existing required registration checks, merge this registration to main; launch only new physical ЧАТ 1 with task. When developer reports exact HEAD, dispatch new physical ЧАТ 2; Director reviews final QA and merge conditions. No extra work order.

## DIRECTOR CURRENT AUTHORIZATION — 2026-10-23 (main e9d9fd64986a)

- **ЧАТ 1: worker task COMPLETED, physical worker retires.** Task `research-assembly-v2-safe-use-readiness-01`, draft [PR #243](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/243) HEAD `7765083edfff0802026f1f16b663cef3518c7ed7`, 3 exact-HEAD CI checks SUCCESS. Dedicated worker report in PR branch. Source is **DRAFT / NOT MERGED**, not accepted independently; no semantic or production run, no real activation.
- **НОВЫЙ ЧАТ 2: independent QA assigned PLANNED until this director registration PR is merged and CI green.** Task `research-assembly-v2-pr243-independent-qa-01`, `WORKER_TASK_RESEARCH_ASSEMBLY_V2_PR243_INDEPENDENT_QA_01.md`, READ-ONLY code/evidence review of exact PR #243 HEAD; own separate report-only draft PR plus review verdict on PR #243. Independent of Chat1; no code edits/self-merge/real run.
- **ЧАТ 3: audit work submitted, Director review pending.** Task `main-branch-protection-audit-01`; draft report [PR #244](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/244), head `342e636546adec3d7c999ae9051e2efef1cb39e4`. Audit report does not change GitHub protection.
- **ЧАТ 4: audit work submitted, Director review pending.** Task `pages-live-publication-readback-audit-01`; draft report [PR #245](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/245), head `82e933622dd828fb95d64af383c23f226f723c7e`. Report does not prove or authorize Deploy by itself.
- Existing inactive [PR #239](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/239) merged. Historical [PR #232](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/232) remains CHANGES_REQUIRED. Notes V2 contract stays `active=false`, no real semantic Research/Assembly or canonical ingest authority. Independent QA passing #243 permits **Director merge consideration only**, not trial activation.
- **Director next:** finish registration merge after successful exact-head validation, send ЧАТ 2 prompt to a NEW physical chat. Evaluate independent QA verdict before code merge. Read ЧАТ 3/4 reports separately. Keep ownership isolated, no deployment, no Scheduling Tasks.

## DIRECTOR ASSIGNMENT — 2026-10-23: independent diagnosis of director role/context regression

- **НОВЫЙ ЧАТ 5**: task `director-role-context-regression-diagnosis-01`, `WORKER_TASK_DIRECTOR_ROLE_CONTEXT_REGRESSION_DIAGNOSIS_01.md`, registered **PLANNED** pending exact-HEAD CI + merge. One read-only/diagnostic report-only draft PR; determine evidenced cause of Director repeatedly re-reading huge GitHub governance documents, over-scanning tasks and drifting into worker implementation. Must separate actual rule gaps from Director disobedience and resource overhead. **NO rule changes, code changes, production operations, user-approval claims or self-directed fixes.**
- Director keeps conversation/priority/handoffs short and does not independently redo worker's diagnosis. Read worker's verdict after PR; decide any subsequent action separately. Existing ЧАТ 2 QA for #243, ЧАТ 3 audit #244, ЧАТ 4 audit #245 remain unchanged.

## DIRECTOR ASSIGNMENT — 2026-10-23: close out prior director-context audits

- **НОВЫЙ ЧАТ 6**: task `director-audits-followthrough-action-plan-01`, `WORKER_TASK_DIRECTOR_AUDITS_FOLLOWTHROUGH_ACTION_PLAN_01.md`, PLAN ONLY until this registration PR is merged and required CI green. Single report-only draft PR. Compare previously documented director/governance audit recommendations around PR #241 with independent ЧАТ 5 report PR #248, distinguish implemented vs unimplemented, and prepare **one bounded next implementation assignment** or explain why behavioral enforcement alone suffices. No new wide-ranging audit, no changes to rules, source, registry/Board, site or production.
- This new assignment does not supersede independent ЧАТ 2 QA of PR #243 or ЧАТ 3/4 audits, and does not authorize real Research/Assembly/Deploy. Director only registers/dispatches and reviews compact result.

## DIRECTOR ASSIGNMENT — 2026-10-23: long-term director architecture resilience

- **НОВЫЙ ЧАТ 7**: task `director-governance-aging-resilience-review-01`, `WORKER_TASK_DIRECTOR_GOVERNANCE_AGING_RESILIENCE_REVIEW_01.md`, PLANNED pending exact-head registration CI + merge to main. READ-ONLY follow-up to existing audits from ЧАТ 5/6; test whether their solution survives growing documentation, new rules and director rotation in six to twelve months. Produce only report and one bounded follow-on correction proposal (or explain none needed).
- No rule/source/CI changes, no whole-system audit, no new governance redesign, no implementation, no semantics/production/deploy. This task does not supersede ЧАТ 2 QA of PR #243 or other independent worker tasks.

## DIRECTOR DECISION — 2026-10-20: redesign Research Stage 1 before rerunning all original 18

- **User direction:** Stage 1 semantic Research must concentrate on game investigation and source-supported facts; mechanical technical JSON/IDs/normalization/binding belongs to GitHub-owned deterministic code, without weakening evidence/semantic truth. First audit and fix Stage 1; then execute a separately authorized **new full Research run for the same original 18 games**, preserving original six groups/order and immutable historical records. Do NOT merely patch the six old payloads; do NOT run Research yet.
- **New bounded assignment:** **НОВЫЙ ЧАТ 4** (not launched), `WORKER_TASK_DOSSIER_SHADOW_RESEARCH_STAGE1_TECHNICAL_BOUNDARY_AUDIT_01.md`, Task ID `dossier-shadow-research-stage1-technical-boundary-audit-01`, READ-ONLY architecture recon + contract design, report-only PR allowed. Field-by-field responsibility, failure trace, safe architecture, new immutable namespace/marker/one-shot approval plan, PR232 impact. Developer IMPLEMENT + independent QA must precede new 18-item semantic run.
- **Dependency:** PR #232 prospective Assembly gate and planned ЧАТ 3 multipublish fix are **ON HOLD / do not launch or merge** until Research Stage 1 contract redesign scope/compatibility is known. Existing ЧАТ 2 QA CHANGES_REQUIRED remains valid for current exact HEAD. No Assembly, Research retry, marker reissue, publish or production action authorized by this decision.
- **Existing status:** ЧАТ 1 recon saved in report-only PR #233, two proven technical rejection predicates, four absent transports with unknown attempt history; ЧАТ 2 QA waiting; ЧАТ 3 planned PR232 correction paused. Numbering remains simple unique `ЧАТ N`.

## DIRECTOR VERIFIED — 2026-10-20: ЧАТ 1 six-Research RECON_PARTIAL_BLOCKED

- **Exact GitHub durable result:** [draft report-only PR #233](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/233) OPEN, exact head `d068f57fb983809906da7e7ac1dd805f32042b98`, single new file `reviews/worker_reports/dossier-shadow-18-six-research-gaps-recon-01.md`, no source/test/workflow mutations. [Backlog CI #39425646855](https://github.com/kentrap2011-hub/steam-kz-deals-2/actions/runs/39425646855) SUCCESS. The worker's report is **RECON_PARTIAL_BLOCKED** because absent-transports' attempt history is not provable from frozen Git; this is a completed bounded inquiry with unresolved historical facts, NOT a reason to run Research again.
- **Two proven Research strict defect predicates:** SULFUR `2124120`, old `identity_source_refs` points to source `rsource-002` tagged `current_state` not `identity`; Sifu `2138710`, `source.domain=www.sifugame.com` mismatches normalized public URL host `sifugame.com`. Original Git introductions otherwise one-add-only. Sifu original work year 2022 versus legacy baseline claim 2023 is a separate comparison discrepancy, **not** proven Research transport rejection reason. Neither package may be overwritten/relabelled.
- **Four absent slots:** `1508750`, `1607130`, `1849000`, `1857090` exact expected frozen transport paths absent, and no original introduction commit; semantic attempt history / non-publication causes **UNKNOWN**. Original fixed 18 membership retained; other 12 `ready` structurally independent and still NOT semantically assembled or canonically accepted.
- **Required next scope (not authorized to execute):** a **new separate GitHub-owned prospective Research six-slot recovery CONTRACT/RECON** determining whether append-only namespace/new marker and explicit item retry permission can coexist with original Stage B immutable trial, or whether an entirely new fixed-same-18 trial is necessary. No Research recovery, extra semantic attempt, Assembly, publish, canonical/cache/production mutation or Scheduled Task authorized by PR #233. Report-only PR should not be merged without separate review decision.
- **Worker numbering:** original **ЧАТ 1** six-gaps inquiry report is saved, no more RECON work required from that physical chat unless specifically assigned; **ЧАТ 2** remains in `CHANGES_REQUIRED` for PR #232 awaiting developer code fix; planned **НОВЫЙ ЧАТ 3** owns PR #232 multi-publish fix if user launches it. Do not confuse with historical PR232 developer formerly labelled ЧАТ 1.

## DIRECTOR OPERATING POLICY — 2026-10-20: no fixed chat limit, retain simple numeric names

- **User choice:** Remove the historical maximum of two concurrent physical worker chats. Updated `DIRECTOR_PROTOCOL.md#10` plus pre-send check in `CHAT_PROTOCOL.md`. Launch 3, 5, 10 or more only for independently owned tasks with separate Task IDs, branches/reports, clear dependencies and GitHub checkpoints. GitHub evidence/independent exact-HEAD QA remain mandatory; this rule is NOT new authorization for semantics, publish, auto-launch, Scheduled Tasks or production.
- **User-facing naming stays simple:** `ЧАТ 1`, `ЧАТ 2`, `ЧАТ 3`, etc., one unique number per concurrently assigned physical dialogue. Status queries `что по чату 2?` resolve against Board + exact GitHub task/PR, not an arbitrary reused same-number physical conversation. Distinguish `assigned/planned` from `user explicitly launched` and from `GitHub report confirmed`.
- **Current slot bookkeeping:** `ЧАТ 1` = **new physical** six-invalid/missing Research RECON (`dossier-shadow-18-six-research-gaps-recon-01`, active/assigned; no proof of execution implied); `ЧАТ 2` = existing independent QA for PR #232, verdict CHANGES_REQUIRED, waiting for developer fix; `ЧАТ 3` = **new physical** PR #232 multipublish regression developer correction, `dossier-shadow-18-pr232-multipublish-prefix-remediation-01`, task prepared **PLANNED / NOT LAUNCHED**. Original finished PR232 physical developer previously called ЧАТ 1 is retired as distinct historical physical conversation; avoid giving two different active physical conversations the label ЧАТ 1.
- **Next:** user may separately launch planned ЧАТ 3 with `WORKER_TASK_DOSSIER_SHADOW_18_PR232_MULTIPUBLISH_PREFIX_REMEDIATION_01.md` from main; until launched no runtime progress is claimed. ЧАТ 2 re-reviews only the new exact-head PR after fix, no automatic merge.

## DIRECTOR VERIFIED QA — 2026-10-20: PR #232 CHANGES_REQUIRED, multi-publish lifecycle

- **Independent exact-HEAD verdict:** existing physical **ЧАТ 2** posted [CHANGES_REQUIRED on PR #232](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/232#issuecomment-6291021685) at 2026-10-20T12:38:21Z, reviewed unchanged `9b8535f406c9f22de319156e5f568d0981f5140f`, PR open/DRAFT/unmerged. Eight HEAD CI successes do **not** cover publication 1 -> 2.
- **Blocking root cause:** new `verified_handoff_progress` recomputes expected historical typed prefix from *current sandbox* `inspect.rows where status=="ready"`; after first sandbox `publish(1517180)`, original Stage B marks `1517180` `candidate_already_submitted` and deletes it from the shrinking `ready` list, while valid typed Git history remains immutable. Thus second `publish(1533420)` fails despite correct lineage. Must decouple stable original frozen typed order from mutable per-game publish status and add two-publish end-to-end-like synthetic regression. Secondary: regex-valid A/B/C usernames do not prove actual reviewer identity/appointment.
- **Safe current state:** NO real Assembly, Research retry, candidate, publish, production change or reviewer appointments; PR #232 must NOT merge until repaired and new exact-HEAD independent ЧАТ 2 QA verdict.
- **Director remediation task prepared for NEW ЧАТ 3 (NOT LAUNCHED):** `WORKER_TASK_DOSSIER_SHADOW_18_PR232_MULTIPUBLISH_PREFIX_REMEDIATION_01.md`, task `dossier-shadow-18-pr232-multipublish-prefix-remediation-01`, status `planned`, destination **НОВЫЙ ФИЗИЧЕСКИЙ ЧАТ — ЧАТ 3**, dedicated PR #232 developer correction. Other unique active labels: ЧАТ 1 six-Research RECON; ЧАТ 2 independent QA. No fixed two-worker cap; no branch conflict, no QA acting as developer.
- **Next step:** original developer fixes PR #232 on existing branch; await exact-new-HEAD CI and re-review by SAME existing QA ЧАТ 2; only after independent PASS Director evaluates merge. Six-game Research recon may continue independently and does not authorize retries.

## DIRECTOR PARALLEL TASK — 2026-10-20: NEW ЧАТ 1 read-only diagnosis of six Research gaps

- **User requested new work for ЧАТ 1, independent of PR #232 QA.** By `DIRECTOR_PROTOCOL.md` one finished task = retired physical worker; destination **НОВЫЙ ФИЗИЧЕСКИЙ ЧАТ — ЧАТ 1**, not the closed original PR #232 developer conversation. Task `WORKER_TASK_DOSSIER_SHADOW_18_SIX_RESEARCH_GAPS_RECON_01.md` (`dossier-shadow-18-six-research-gaps-recon-01`), mode **READ-ONLY / RECON** with optionally ONE report-only branch/draft PR, otherwise final evidence. Expected report `reviews/worker_reports/dossier-shadow-18-six-research-gaps-recon-01.md`.
- **Exact six:** original submitted invalid SULFUR `2124120` and Sifu `2138710`; unsubmitted `1508750`, `1607130`, `1849000`, `1857090`. Existing original read-only `inspect` [#39413937596](https://github.com/kentrap2011-hub/steam-kz-deals-2/actions/runs/39413937596) proves 18 original rows, 12 ready / 2 transport-invalid / 4 not submitted; generic origin/binding diagnostic does **not** prove why. Worker must establish item-level evidence, unknowns and authorized future remediation path, NOT run Research or mutate frozen data. Strict original one-shot no retry and historical Research authority remains.
- **Parallel isolation:** PR #232 remains unmerged and is under independent exact-head QA by the existing physical ЧАТ 2; no QA verdict is assumed or preempted here. No overlap: ЧАТ 1 only original Research diagnostic, no source/config/workflow/developer PR edits; ЧАТ 2 independently reviews PR #232 and must not incorporate an unaudited new source patch. No real semantic Assembly, canonical ingest, production or Scheduled Tasks.
- **Director next:** inspect exact six-item report and independent PR #232 QA separately; plan bounded recovery **only** if original contract permits and user separately authorizes. Don't infer missing attempts or retry permission.

## DIRECTOR NEXT ACTION — 2026-10-20: ЧАТ 1 COMPLETE; assign ЧАТ 2 exact-head QA of PR #232

- **ЧАТ 1 developer done:** [draft PR #232](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/232) open/unmerged, HEAD `9b8535f406c9f22de319156e5f568d0981f5140f`, 19 commits, 11 changed files, no conflict. Real source PR comment [final CI report](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/232#issuecomment-6290844977) states `PR_READY_FOR_INDEPENDENT_QA`. **Eight same-HEAD CI workflows all SUCCESS**: `39422164552`, `39422164712`, `39422164495`, `39422164500`, `39422164690`, `39422164560`, `39422164775`, `39422164796`. Main remains unaffected by developer branch. No real Assembly, GitHub `publish`, new marker or scheduled task.
- **ЧАТ 2 independent preflight done:** separate [report-only draft PR #231](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/231) `PREFLIGHT_READY_FOR_PR_QA`, **NOT** code QA / live semantics approval. Report branch `report/dossier-shadow-18-independent-execution-preflight-01`; one Markdown report, no source code changes.
- **Assignment RIGHT NOW:** **СУЩЕСТВУЮЩИЙ ФИЗИЧЕСКИЙ ЧАТ — ЧАТ 2**, using its existing `WORKER_TASK_DOSSIER_SHADOW_18_INDEPENDENT_EXECUTION_PREFLIGHT_01.md` as baseline and original independent preflight findings, perform new bounded **READ-ONLY developer PR #232 exact-head security/contract review**. Check every changed path, negative authority, original immutable marker, reviewer appointments gate, GitHub run/artifact authenticity, exact 18/12/2/4, typed first-ref/append-only order, per-AppID human publish and production isolation. Post complete `PASS_FOR_DIRECTOR_MERGE_REVIEW` or `CHANGES_REQUIRED` with findings + evidence in GitHub PR #232 Conversation. **Do not modify implementation code or merge, do not run semantic Assembly/Research/publish.** If PR HEAD changes, independently recheck against its fresh HEAD before verdict.
- **Director next:** require independent QA, then merge decision. After merge separate human operator reviewer appointment, first typed branch setup, one read-only authority dispatch, fresh one-shot semantic launch. No one-game-only or automatic bulk publish permission.

## DIRECTOR TWO-CHAT PARALLEL ASSIGNMENT — 2026-10-20: unblock original shadow Assembly for all 18, 12 eligible

- **User decision:** split into **TWO WORKER CHATS NOW**, without 12 semantic chats or an additional one-game-only approval. Scope is the immutable original 18-row/six-group experiment; only 12 are currently `ready`, 2 Research-invalid and 4 missing must be skipped until separately addressed. A single explicitly launched semantic chat is the eventual intended execution mode; **not authorized to start now**.
- **НОВЫЙ ФИЗИЧЕСКИЙ ЧАТ — ЧАТ 1 (developer):** `WORKER_TASK_DOSSIER_SHADOW_18_TRIAL_WIDE_SEMANTIC_AUTHORITY_01.md` (`dossier-shadow-18-trial-wide-semantic-authority-01`) — implement additive, canonical, versioned **trial-wide isolated sandbox-only semantic permission** and strict one-session/12-ready traversal/typed handoff ownership; isolated DRAFT PR, negative tests and durable report. Contract-block if original frozen authority cannot be reconciled without weakening protection. No real Assembly or any `publish`.
- **НОВЫЙ ФИЗИЧЕСКИЙ ЧАТ — ЧАТ 2 (independent preflight):** `WORKER_TASK_DOSSIER_SHADOW_18_INDEPENDENT_EXECUTION_PREFLIGHT_01.md` (`dossier-shadow-18-independent-execution-preflight-01`) — independently audit full original frozen order/12 readiness, exact authority contradiction, handoff/runtime feasibility, reviewer-role gate, GitHub per-AppID publication approval, acceptance/negative test checklist. READ-ONLY except optional dedicated report-only PR. Later re-use this physical Chat2 for **independent QA of Chat1's developer PR** after Director names actual PR. Do not begin semantic execution before acceptance.
- **Old `WORKER_TASK_DOSSIER_SHADOW_18_SANDBOX_SEMANTIC_AUTHORITY_FIX_01.md` is explicitly SUPERSEDED**; it was one-game-only and is not to be dispatched. Original semantic `1517180` worker result `BLOCKED_AUTHORITY` remains historically correct and **must not be restarted**.
- **Immutable evidence:** merged PR #230, successful original GitHub manual read-only [inspect #39413937596](https://github.com/kentrap2011-hub/steam-kz-deals-2/actions/runs/39413937596), original Assembly marker `2c2649fb98322507cd3758ff0ff7992128f94de0`, original 12/2/4 disposition, no real semantic Assembly or candidate publish. Never modify original Research/marker or production activation; no Scheduled Tasks.
- **Next Director gate:** review both actual worker reports and Chat1 PR/CI; then independent Chat2 PR QA; only after Director merger and separate launch user approval can one semantic conversation process eligible original games. Original GitHub `publish` per game remains separately human-gated.

## DIRECTOR BLOCKER + ASSIGNMENT — 2026-10-20: original one-game Assembly BLOCKED_AUTHORITY

- **Real worker result:** NEW one-shot physical ЧАТ 1 stopped `BLOCKED_AUTHORITY` BEFORE semantic work on exact AppID `1517180`. No typed handoff branch/JSON/commit or Assembly, no publish, frozen sandbox unchanged. This is **correct contract compliance**, not Research failure. Chat-only worker result, no durable authored worker report yet.
- **Independently confirmed main contracts:** `config/dossier_shadow_research_trial_contract_v1.json` has `no_assembly_activation=true`, `standalone_sandbox_semantics_approved=false`; immutable original Director decision has `actual_semantic_execution_permitted_now=false` and requires compatible sandbox gate plus review-role appointments; `config/execution_ownership_contract.json#explicit_manual_semantic_worker_chats` has Russian translation/Deep exceptions only, no Dossier shadow one-shot. Research feasibility authorization `assembly_authorized=false` was reported by worker and must be rechecked from immutable Git proof. The prior Director task could **not** authorize semantics by itself.
- **NEW physical developer worker destination: ЧАТ 2** (`НЕ` reuse previous QA ЧАТ 2); complete task `WORKER_TASK_DOSSIER_SHADOW_18_SANDBOX_SEMANTIC_AUTHORITY_FIX_01.md`. Mode IMPLEMENT in isolated PR with mandatory architecture/contract preflight, strict additive sandbox-only versioned one-game gate, current ownership explicit exception, tests and durable report; or `CONTRACT_BLOCKED` if any immutable authority forbids compatible exception. Do not modify frozen authority, approve appointments on worker's behalf, run semantics/publish/Actions/Scheduled Tasks or enable full Dossier production.
- **Next Director action after Chat 2:** inspect worker PR/security tests and independent QA; obtain required user/Director approval to merge such governance before separately asking user to launch ONE new explicit semantic worker. Manual candidate `publish` remains separately unapproved per AppID. The former physical Chat1 is blocked/completed and should not be resumed as an implicit retry.
- **Owner:** GitHub owns exact frozen scope/marker/validation/transport/persistence. ChatGPT semantic worker may only act under an explicit canonical one-shot exception. No new control-plane or recurring task owner.

## DIRECTOR NEXT WORK — 2026-10-20: first original-ready one-game Assembly handoff

- **User instruction:** stop waiting after each declared next step. Director assigns the bounded actual worker step; Director itself does NOT perform semantic research/Assembly or Git candidate publication.
- **Куда отправить:** **НОВЫЙ ФИЗИЧЕСКИЙ ЧАТ — ЧАТ 1**, task `WORKER_TASK_DOSSIER_SHADOW_18_FIRST_ONE_GAME_ASSEMBLY_HANDOFF_01.md`, `id=dossier-shadow-18-first-one-game-assembly-handoff-01`, scoped to original frozen **AppID `1517180`**, first transport-ready row in original 18 order (previous `1508750` is research_not_submitted). Task begins with READ-ONLY authority/transport preflight. If and ONLY if immutable canonical isolated sandbox one-shot is explicitly allowed, worker may produce exactly one genuine semantic typed Git handoff commit on `handoff/dossier-shadow-18-assembly-typed`. No ordinary developer PR or source changes. On any authority/runtime ambiguity, fail closed with exact evidence.
- **Current real evidence:** merged [PR #230](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/230); manual inspect [39413937596](https://github.com/kentrap2011-hub/steam-kz-deals-2/actions/runs/39413937596) SUCCESS, 12 ready / 2 invalid / 4 missing, sandbox unchanged at `2c2649fb98322507cd3758ff0ff7992128f94de0`, no semantic output. First ready `1517180` Research SHA `33faf93e578d32dd5e694f72f119041eb102021d` pinned in `config/dossier_shadow_18_github_python_handoff_pins_v1.json`.
- **Next Director gate:** inspect actual worker report / new typed introducing SHA and original immutable Git branch/bytes before separately deciding an exact authorized **one-game** manual `publish` UI dispatch. **No `publish` authorization now.** No original marker/Research/source/production/Deep/Task changes; no Scheduled Tasks. `WORKER_TASK.md` belongs to unrelated task.
- **Physical chat state:** prior developer/QA Chat1/Chat2 are completed/retired. This is a new physical Chat1, not a continuation of merged PR #230 implementation.

## DIRECTOR VERIFIED — 2026-10-20: one post-merge read-only Assembly inspect PASSED

- **EXECUTED, COMPLETE**: user manually triggered existing merged workflow `Isolated shadow 18 Assembly canonical Python handoff` **run #16 / ID `39413937596`** on `main` at `dfa159f6ac6826bad5dc38ef59f113c8638b156d`, `event=workflow_dispatch`, `run_attempt=1`, final `SUCCESS`. https://github.com/kentrap2011-hub/steam-kz-deals-2/actions/runs/39413937596
- **Jobs:** `read-only-inspect` SUCCESS; `manually-gated-candidate` SKIPPED; semantic fixture suite skipped as expected for non-PR event. Actual original GitHub Python `inspect` ran successfully; run logs print `{'ready': 12, 'research_not_submitted': 4, 'research_transport_invalid': 2}` (all 18). The active workflow also asserts `semantic_attempts=0`, `canonical_acceptance=false`, `deep_ready=false`. Result artifact `frozen-shadow-18-python-inspect` ID `12260293764` was uploaded: https://github.com/kentrap2011-hub/steam-kz-deals-2/actions/runs/39413937596/artifacts/12260293764
- **Frozen sandbox unchanged:** `sandbox/dossier-shadow-calibration-20261011-6x3-frozen-research` HEAD still `2c2649fb98322507cd3758ff0ff7992128f94de0`; 12 transport ready only, 2 invalid (SULFUR `2124120`, Sifu `2138710`), 4 missing (`1508750`,`1607130`,`1849000`,`1857090`). No candidate writes, no real semantic Assembly, no canonical Dossier/Deep acceptance. User granted **only** this one inspection; authorization is consumed, not permission for publish, semantic work, other manual runs or Scheduled Tasks.
- **Next Director gate:** design and separately obtain user's explicit authorization for ONE real semantic Assembly candidate from the original 12 ready, with exact original AppID, immutable typed handoff git introduction SHA/branch, documented human approval and separately authorized single `publish` dispatch. First perform bounded feasibility/preflight of available tools if unclear; do not launch real work merely because `inspect` succeeded. The connected GitHub tool cannot manually dispatch Actions; a GitHub UI operator is required. Do not repeat inspect without new consent.

## DIRECTOR ACCEPTED MERGE — 2026-10-20: PR #230 MERGED and bounded Assembly next gate

- **Latest verified main at PR merge:** `d543337e3613bc0542b7a89018ff980e9b2189a3` (refresh before decisions); [PR #230](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/230) is **CLOSED/MERGED**, GitHub `merged_at=2026-10-20T11:07:22Z`, merged from head `48db1de81294008e1f55e857c4a42c663184e8a3`. User explicitly authorized only the merge. Source commit history preserved.
- **Independent QA:** [re-review #6274188636](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/230#issuecomment-6274188636) gave `PASS_FOR_DIRECTOR_MERGE_REVIEW`; final-head GitHub actions `39297241772`, `39297241824`, `39297242033` all succeeded; publish job skipped. Prior `CHANGES_REQUIRED` no longer applies to merged code.
- **Pilot state unchanged:** original sandbox `sandbox/dossier-shadow-calibration-20261011-6x3-frozen-research`, original Assembly marker `2c2649fb98322507cd3758ff0ff7992128f94de0`, issuer `39054131983`, original Research frozen. Authentic read-only Python inspect shows **12 transport-ready, 2 invalid (SULFUR/Sifu), 4 not submitted** out of 18. **Zero real semantic Assembly candidate submissions/publish**; no canonical Dossier acceptance or production activation by PR #230.
- **NEXT director decision (not yet authorized):** plan one separately permissioned **read-only** `inspect` of the merged workflow through supported human GitHub Actions UI or equivalent proven operator path; separately authorize even read-only manual dispatch. Only after evidence and new explicit per-candidate consent plan individually scoped semantic Assembly typed handoffs and candidate publications. There is no supported connected GitHub workflow-dispatch action; do NOT invent one, auto-launch, reissue issuer, or alter Scheduled Tasks.
- **Worker status:** initial developer ЧАТ 1, independent QA ЧАТ 2 closed their PR work and may be retired. For any NEW task create a **NEW physical worker chat**, not a stale continuation, unless specifically fixing the just-merged PR; do not recycle old physical chats for unrelated work. `WORKER_TASK.md` belongs to unrelated task, do not overwrite without authority.
- **Residual scope:** approved technical code has a narrow non-atomic handoff-ref race and unrelated flaky P2 fixture. Recheck current GitHub before any operational call; no live semantics or source/production changes were authorized by the merge.



## DIRECTOR NEXT QA — 2026-10-19: independent post-remediation re-review of PR #230

- **Verified** existing [PR #230](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/230) stays OPEN/DRAFT/UNMERGED, observed head `48db1de81294008e1f55e857c4a42c663184e8a3`. Post-remediation [author comment](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/230#issuecomment-6273611265) and report exist. Final-head GitHub CI runs `39297241772`, `39297241824`, `39297242033` passed; no real candidate publish or semantic Assembly, human consent not demonstrated by CI.
- **НОВЫЙ ФИЗИЧЕСКИЙ ЧАТ — ЧАТ 2:** `WORKER_TASK_DOSSIER_SHADOW_ASSEMBLY_PR230_POST_REMEDIATION_QA_01.md`; independent read-only re-review of all 7 QA gates, latest PR SHA, final-head CI and original authority. One NEW durable top-level PR #230 Conversation verdict; no PR/code changes, manual Action dispatch, Research/Assembly, sandbox mutations or Scheduled Tasks.
- **Роль ЧАТА 1:** remediation code and synthetic tests done, held for potential direct continuation if new QA finds defects. Remediation ≠ Director acceptance or merge.
- **Next Director gate:** read independently recorded PR verdict before any merge/ready decision. `PASS_FOR_DIRECTOR_MERGE_REVIEW` allows further Director acceptance evaluation only, never automatic merge. Keep `WORKER_TASK.md` assigned to unrelated work.

## DIRECTOR QA REMEDIATION — 2026-10-19: CHANGES_REQUIRED on PR #230

- **Confirmed read-only QA:** [PR #230 independent comment](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/230#issuecomment-6264321596) = `CHANGES_REQUIRED` for exact head `f7e02689cf73b54b068fd042ba4abe7270a1871c`. Original GitHub Python `inspect` still 12 ready / 2 Research transport invalid / 4 Research missing. No real Assembly output exists.
- **Next:** **СУЩЕСТВУЮЩИЙ ЧАТ — ЧАТ 1 (author of still-DRAFT PR #230, direct remediation continuation)** implements `WORKER_TASK_DOSSIER_SHADOW_ASSEMBLY_PR230_QA_REMEDIATION_01.md` **on the same PR branch**. Requirements: remove cross-ready deadlock; pin original immutable executable/scripts/schema and reject post-marker sandbox tampering; guard stale/rewritten typed handoff branch; prove manual GitHub Actions UI dispatch route and human authorization boundary; add negative tests and re-run exact-head CI.
- **Boundaries:** do NOT merge, run semantic Assembly, Research, action issuer, Scheduled Tasks or production. QA ЧАТ 2 read-only work is closed. `WORKER_TASK.md` remains reserved for unrelated task. Director re-reviews the PR delta before merge.

## DIRECTOR QA ASSIGNMENT — 2026-10-19: independent security review of draft PR #230

- **Verified candidate:** PR [#230](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/230), implementation branch `fix/dossier-shadow-assembly-github-python-handoff-01`, observed head `f7e02689cf73b54b068fd042ba4abe7270a1871c`, **DRAFT**, not merged. Read-only authentic GitHub Python inspect `39212984487` passed with **12 ready / 2 invalid / 4 Research missing**; no semantic Assembly and no candidate publications.
- **Assigned:** **НОВЫЙ ФИЗИЧЕСКИЙ ЧАТ — ЧАТ 2**; independent read-only task `WORKER_TASK_DOSSIER_SHADOW_ASSEMBLY_PR230_SECURITY_REVIEW_01.md`. Reviewer examines original authority, typed handoff, workflow permissions, immutable Git provenance, candidate isolation, race, and possible sequential ordering deadlock; writes **one permanent PR #230 Conversation QA comment** with verdict. No PR modifications, merge or dispatch.
- **Next Director decision:** Review independent `PASS_FOR_DIRECTOR_MERGE_REVIEW` / `CHANGES_REQUIRED` / `UNVERIFIED_BLOCKED` before deciding whether to accept PR #230. Keep original Assembly issuer, frozen Research, sandbox and production unchanged.
- **Parallel safety:** `WORKER_TASK.md` is owned by unrelated project work and remains untouched. This separate QA file and canonical forward registry are published together.

## CURRENT DIRECTOR ASSIGNMENT — 2026-10-19: GitHub Python handoff for blocked shadow Assembly

- **Trigger:** real Assembly issuer run `39054131983` succeeded, frozen assembly marker `2c2649fb98322507cd3758ff0ff7992128f94de0`, original 14/18 Research files still immutable. A separate manually launched Assembly semantic chat stopped `BLOCKED` before any semantic attempt because its environment lacked an authentic Git checkout; canonical Python `inspect` was never run. No new Assembly results exist.
- **Assigned:** **НОВЫЙ ФИЗИЧЕСКИЙ ЧАТ — ЧАТ 1**; task: `WORKER_TASK_DOSSIER_SHADOW_ASSEMBLY_GITHUB_PYTHON_HANDOFF_FIX_01.md`. This is a bounded **developer** task, not real Assembly execution.
- **Required boundary:** architecture preflight, reproduce canonical Python `inspect` in a real GitHub-owned checkout, and prove the FULL semantic-result → Python `build_candidate` → strict GitHub verification handoff. Respect frozen sandbox source/marker and preserve 14 Research files. No new Research, no reissued Assembly marker, no production/Scheduled Task changes. Worker submits PR for Director review only if whole path is feasible; otherwise precise CONTRACT/RUNTIME BLOCKED report.
- **Parallel safety:** `WORKER_TASK.md` remains assigned to unrelated Taste Dossier temporal/ingest task and is NOT overwritten. This new assignment is kept in a uniquely named file and registered in the canonical forward-task plan.

## DIRECTOR CHECK — 2026-10-16: REAL Research authorization present; no semantic results

- **REAL GitHub Actions passed:** Original sandbox freeze Actions run `38941191322` success first attempt; separate feasibility Actions run `38942024445` success first attempt. Canonical branch `sandbox/dossier-shadow-calibration-20261011-6x3-frozen-research` EXISTS; its current HEAD is exact authorized commit `2a726cf6731c0fc1e7bc809474627383c107ef9b`, direct-child of original marker `bb63cc291eba5aa8fc56e2920ef84d131ac28a4f` which is direct-child of immutable buffer commit `343e5956ceda07c728c00371301c418036068a22` which is direct-child of original source `b81873a2af5615b0057faf236d3374a5b4e46877`. The authorized buffer's exact 6×3/18 original AppIDs and all frozen authority blob pins were independently verified; Research authorization is READY for bounded isolated semantic work; original `frozen_trial` remains BLOCKED by design.
- **Sandbox tree HEAD independently checked:** zero Research result files under `reviews/dossier_shadow_offline/trials/dossier-shadow-calibration-20261011-6x3/research/`, zero Assembly results/markers; only frozen buffer, original marker and separate feasibility authorization file exist. No semantic output has been published or accepted in this trial. Do not claim zero private attempts solely from lack of Git files.
- **Critical handoff text correction:** prior Director-generated Research invocation mistakenly labeled `original_marker_parent=b81873a2af5615b0057faf236d3374a5b4e46877`; that SHA is **the parent of the Research buffer commit / source commit**, NOT the immediate Git parent of the marker. **Actual `shadow_marker_commit` parent** `343e5956ceda07c728c00371301c418036068a22`. The separately authorized Research one-shot canonical prompt requires only `shadow_marker_commit`, `research_buffer_path` and `research_feasibility_authorization_commit`; do not supply a false `original_marker_parent` hint. Verify chain with GitHub, never accept user-selected parent. This mismatch COULD explain a blocked worker; without worker's transcript actual stopping reason is unknown.
- **NEXT:** No repeat of either successful one-shot GitHub Action. On fresh explicit user semantic launch use canonical `config/dossier_shadow_research_feasibility_one_shot_prompt.md` frozen at `b81873a2af5615b0057faf236d3374a5b4e46877`, real marker `bb63cc291eba5aa8fc56e2920ef84d131ac28a4f`, frozen buffer path and separate auth commit `2a726cf6731c0fc1e7bc809474627383c107ef9b`; first independently verify both Actions/lineage. If prior chat already did semantic attempts but could not publish, preserve one-shot/anti-retry rules and diagnose rather than recreating attempts. Keep production and Scheduled Tasks unchanged. Supersedes old Board assertion that sandbox branch was absent.

## DIRECTOR NEXT ACTION — 2026-10-16: Deep queue live, Dossier 18 freeze next

- **Verified, NEW after PR #229 merged**: latest GitHub-produced `data/production/pre_ai/progressive_pass2_work.json` is now **ACTIVE** `projection_status=current_github_owned_fast_dossier_deep_v1_projection`, **151 exact ordered items**, `normal_pass2_eligible_count=151` (first 3 AppIDs `200260,208650,225260`), frozen score migration unchanged `43 targets/42 accepted/1 stale/0 pending`, `complete=false, exhausted=true`. This supersedes prior Board note stating work `items=[]`. Manual, separately explicitly user-launched **existing** Progressive Deep one-shot IS NOW USEFUL; use current-main canonical launcher and V2 marker+confirmed receipt, no Scheduled Task.
- **Existing one-stage Dossier** continues independent: current `data/production/pre_ai/taste_steam_review_dossier_worker_index.json`, prepared 2026-10-16, **71 pending groups / 211 pending games**, 5 accepted groups / 15 accepted dossiers, 0 failed groups; manual runtime bounded semantic chat can run with its current frozen GitHub index and prompt. Its results/production queue are not the new 18-game sandbox trial.
- **New Dossier sandbox Research→Assembly implementation merged** PR #227 + #228; current canonical sandbox branch `sandbox/dossier-shadow-calibration-20261011-6x3-frozen-research` ABSENT in latest branch search. Do not launch Research semantics without exact real marker+separate GitHub authorization.
- **Next user-operated step, NOT another implementation worker:** one-time `.github/workflows/publish-dossier-shadow-research-freeze.yml` manually dispatched on `main`, exact then-current main SHA and `PUBLISH_DOSSIER_SHADOW_18_ONCE` only after rechecking branch absence. Inspect successful GH run, marker and buffer first parent. Then separately manually dispatch `.github/workflows/authorize-dossier-shadow-research-feasibility.yml` on current `main` with fresh SHA, actual original marker commit and `AUTHORIZE_DOSSIER_SHADOW_18_FEASIBILITY_ONCE`; verify successful run and direct-child authorization commit BEFORE separately user-launched Research worker. Stage-B GitHub issuer later needs real Research submitted and original same branch. Neither manual Action is a Scheduled Task.
- **To avoid race** with new `main` writers, perform the two one-shot Github Actions and exact SHA/marker validation before starting other manual Deep/old Dossier semantic chats if practical. Those old semantic runtimes remain independently authorized. No new ЧАТ 1/ЧАТ 2 coding assignment is currently required. Do not invent old accepted Dossier or Research/Assembly semantics from synthetic tests.

## DIRECTOR ACCEPTANCE — 2026-10-16: Deep PR229 merged; wait for canonical producer

- **ЧАТ 1 accepted and finished:** existing Deep PR #229 final head `85210ae5e7f9d69f5cd72cf1310b7cc198a4083b`, all **3/3 final-head PR Actions success**: `Validate backlog dispositions` run `38790795083`, `Validate Deep Stage 1 migration preparation` run `38790795147`, `Validate Progressive PASS 2 core` run `38790795092`. Mergeable=true, no overlap with newer main production data; Director **MERGED** to `main` at `d526c9bceef1406162777a332a94b4c151def325`. Exact Stage1 PR-only validation now proves strict stale committed snapshot rejection AND read-only fresh Deep producer Stage1 preview without activating Stage1, writing state or weakening protection.
- PR preserves historical 43 frozen score-migration targets, 42 accepted incl. 1 already compliant, exactly 1 stale/previous auth mismatch, 0 pending; `complete=false`, `exhausted=true`, no forged acceptance or migration retry. When GitHub **canonical producer** next recomputes the active work, normal Deep can resume in existing queue priority.
- **Not yet a live queue revival**: independent current-main `data/production/pre_ai/progressive_pass2_work.json` still contains `items=[]`, `projection_status=score_explainability_migration_active`, and `normal_pass2_eligible_count=145` at director check. This is the stale committed source artifact and must only be rebuilt through its owner GitHub producer, not edited by Director/ChatGPT. No Deep semantic run until GitHub actually publishes work. Eligible counts vary by snapshot.
- **Worker routing:** completed physical ЧАТ 1 may be retired; no new code task, PR or scheduled tasks needed for this acceptance. Dossier Research→Assembly code (PR #227 + #228) was already merged; separately authorized GitHub sandbox freeze/semantic pilot still unexecuted.

## DIRECTOR REVIEW — 2026-10-15: Chat 2 accepted; Chat 1 PR229 needs Stage1 CI follow-through

- **ЧАТ 2 finished and accepted.** Existing Assembly PR #228 corrected the exact Research PR #227 integration: real canonical `sandbox/dossier-shadow-calibration-20261011-6x3-frozen-research` ref, separate GitHub direct-child feasibility authority via `authorized_trial`, original `frozen_trial` remains deliberately BLOCKED, Research create-only source/privacy provenance and Stage B GitHub marker/plan. Final PR head `2365942b56af1a39dc76cc7b089a0e122520e3d6` 3/3 GitHub checks successful, zero source-path overlap with Deep PR #229 and no main drift at merge gate; Director MERGED PR #228 as `06dedc0186f448a7f167029fc9c484ba9c8005a0`. No real sandbox publication, semantic Research/Assembly or A/B/C evaluation occurred. Physical ЧАТ 2 done, no worker continuation needed.
- **ЧАТ 1 implemented correct Deep queue root fix but NOT accepted yet:** existing PR #229 final head `c4296e4c683bd9f8ddd2ed8fc1b8677e530c9c91`, `Validate Progressive PASS 2 core` SUCCESS + backlog SUCCESS; `Validate Deep Stage 1 migration preparation` FAIL because current **committed pre-fix** Deep work `items=[]` / score migration active cannot satisfy read-only Stage1 preview requirement `current_github_owned_fast_dossier_deep_v1_projection`. Existing Stage1 isolated unit tests passed. Core PR predicts 158 existing normal eligibles after GitHub producer recompute; `43 total/42 accepted/1 stale/0 pending` intentionally remains `complete=false`, separately `exhausted=true`. Do not manually change production queue or claim a run succeeded.
- **СУЩЕСТВУЮЩИЙ физический ЧАТ — ЧАТ 1:** exact same PR #229 direct closeout `WORKER_TASK_DEEP_SCORE_MIGRATION_PR229_FINAL_CI_CLOSEOUT_01.md`. Make relevant PR-only Stage1 guard/CI meaningfully handle stale committed queue **without bypassing Stage1 nonactivation**, rerun exact checks and report. No new PR, no semantic Deep or scheduler action. After success Director can merge and verify next actual GitHub producer work count.
- Dossier real trial publisher remains separate: sandbox `...-frozen-research` ref absent on latest Director check; first original GitHub freeze, then separate feasibility authorization, then actual manual Research and GitHub Assembly marker+manual Assembly on fixed original 18 games. Don't call synthetic QA real semantic evidence and don't run publisher on stale main SHA.

## DIRECTOR NEW ASSIGNMENTS — 2026-10-15: real Deep queue and Dossier PR228 compatibility

- **Deep verified:** current `data/production/pre_ai/progressive_pass2_work.json` `items=[]`, normal `normal_pass2_eligible_count=158`; score migration `pending_count=0`, `accepted_count=42` incl. 1 already compliant, `stale_or_missing_prior_count=1`, `complete=false`; `scripts/build_progressive_pass2_work.py` pauses ALL normal Deep simply when `!complete`. No fabricated acceptance/retry. **НОВЫЙ физический ЧАТ — ЧАТ 1:** `WORKER_TASK_DEEP_SCORE_MIGRATION_ZERO_PENDING_RELEASE_NORMAL_01.md`, narrow PR to resume normal queue only when migration has zero runnable work, tests, report. Do not run semantics or change Scheduled Tasks.
- **Dossier PR #228 actual incompatibility despite its 3/3 CI:** Stage B currently demands `frozen_trial.sandbox_semantics_authorized=true`, whereas merged Research PR #227 explicitly preserves original frozen_trial BLOCKED and permits feasibility via separate `authorized_trial`. Stage-B workflow uses `sandbox/dossier-shadow-calibration-20261011-6x3`, not the actual Research GitHub publisher branch `sandbox/dossier-shadow-calibration-20261011-6x3-frozen-research`. **Do not merge #228 unchanged.** **СУЩЕСТВУЮЩИЙ физический ЧАТ — ЧАТ 2:** `WORKER_TASK_DOSSIER_SHADOW_18_ASSEMBLY_PR228_RESEARCH_COMPAT_FIX_01.md`, continue its SAME open PR #228 and add cross-stage exact Git tests for true GitHub direct-child Research authorization and correct branch. No separate PR required.
- Disjoint task files: Chat 1 owns only Deep score migration/work builder, Chat 2 only Assembly sandbox and same PR. Neither changes shared production, canonical cache, Fast/ranking, scheduled tasks, `CURRENT_TASK.md`, Board/registry or normal single-stage Dossier. Both implementation workers stop after report; neither starts real semantic Research/Assembly or GitHub marker publication.
- These are new user-directed follow-ups: Chat1 requires NEW physical chat after prior Research #227 completion, Chat2 gets direct SAME-PR correction of still-open #228 so existing physical chat may continue. This section supersedes old worker handoffs below.
- After clean Assembly acceptance, Director must authorize manual GitHub original Research freeze and separate feasibility authorization with then-current SHA, then real Research and corresponding Assembly marker in the actual sandbox branch. No fake marker or early semantic worker launch.

## DIRECTOR CHECK — 2026-10-15: accepted Chat 1 Research feasibility; real trial not yet launched

- **ЧАТ 1 implementation accepted**: PR #227 `feat/dossier-shadow-18-feasibility-research-gate-01` final head `d67e6003451203bf3a34d650c747969ca34ddcff`; GitHub 3/3 final-head checks success. Director independently read Research feasibility verifier/authorization contract/manual prompt, checked source/path boundaries and zero overlap with both production progress on main and Chat 2 PR #228. GitHub reported mergeable=true. **Merged PR #227** to main at `7d4a39b8ede4e858ae9ef58442c6cdb34df227fe`. Physical ЧАТ 1 task is complete/retired.
- **What is live in source code, NOT yet executed**: old once-only Research frozen-buffer/marker publisher remains unchanged and blocked under original A/B/C flags. A NEW separate once-only GitHub-owned `Authorize Dossier 18 sandbox Research FEASIBILITY` workflow can produce an independently pinned, direct-child authorization commit AFTER a genuine original frozen marker is published. Exactly 6×3/18 original games, no upfront A/B/C for isolated evidence-generation, but independent quality gate still required before production. No scheduled tasks, no real semantic work, no production/cache/Deep/Fast/rank changes from PR.
- **Current control-plane status:** exact sandbox Research branch was ABSENT in latest Director branch-name search; neither original freeze nor separate Research feasibility-authorization Action has been executed or verified. Do NOT give Research chat any placeholder marker or launch semantics. Actual GitHub Action dispatch requires an independently explicit manual trigger with then-current main SHA, original marker and confirmation; unavailable from connector's current exposed write actions. If a marker appears subsequently, verify it rather than repeat.
- **ЧАТ 2**: PR #228 Stage B is open, separate, with zero file overlap. Review it independently before publishing first frozen marker to pin both compatible Research/Assembly source contracts; only then authorize original freeze once. No producer control-plane ownership transferred to a semantic chat.
- **Director next step:** inspect and (if clean) accept PR #228; after both PRs on stable main, proceed through strictly sequenced real GitHub Action publications and manually authorized Research→Assembly.

## CURRENT EXECUTION ASSIGNMENT — 2026-10-14: first real 18-game Dossier, parallel unblockers

- **Explicit user decision:** advance NOW to the original fixed 6×3=18-game isolated Research→Assembly trial (actual source-grounded results and timings), no upfront A/B/C reviewer sessions. Formal independent quality parity is a later gate before production switch. Existing one-stage Dossier/Deep/Fast still authoritative; no automatic or scheduled task.
- **НОВЫЙ ЧАТ — ЧАТ 1:** `WORKER_TASK_DOSSIER_SHADOW_18_REAL_RESEARCH_FEASIBILITY_GATE_01.md` — IMPLEMENT smallest **real sandbox Research semantic authorization**, not another audit. Current publisher explicitly requires `standalone_sandbox_semantics_approved=false` and `reviewer_roles_finalized=false` while frozen verifier demands both true for Research readiness. Do NOT toggle flags; implement GitHub-pinned separate one-shot sandbox feasibility authorization preserving unmodified original publisher and frozen lineage. Only PR/CI; no live semantic work.
- **НОВЫЙ ЧАТ — ЧАТ 2:** `WORKER_TASK_DOSSIER_SHADOW_18_REAL_ASSEMBLY_SANDBOX_EXECUTION_01.md` — IMPLEMENT minimum truly runnable sandbox stage-B GitHub marker/plan/transport and independent Assembly one-shot handoff from exact Research submissions. Current helper and production Assembly prompt are deliberately OFFLINE/INACTIVE. No production activation or semantic run by the implementation worker.
- **Strict no-overlap:** ЧАТ 1 owns Research trial/publisher contract and checks. ЧАТ 2 owns assembly-specific new paths/workflow and minimal existing sandbox Assembly helper changes. Neither touches shared `CURRENT_TASK.md`, Board/registry, Deep UI, ranking, cache, production, `data/control/**`, Scheduled Tasks, historical sources or arbitrary sample selection. Both produce independent PR+worker-report, no self-merge.
- **Important actual execution order:** first accept both narrowly validated implementation PRs. **Only then** run GitHub's pre-existing create-once frozen Research publisher (from current main SHA, absent sandbox ref), confirm actual branch/nonce/parent/buffer, and manually launch separately authorized Research semantic worker. Subsequent original Research create-only submissions enable GitHub-pinned Assembly frozen preparation + separate manual Assembly semantic worker. A frozen marker produced BEFORE revised Research semantic protocol would pin the old blocked contract, so do not publish it prematurely or later reinterpret it.
- No real GitHub sandbox ref existed on Director's exact-name branch search at assignment time; publication is still manual and not performable through current GitHub connector's available Action APIs. Do not invent SHA, dispatch, semantic results or acceptance. Existing proposed `WORKER_TASK_DOSSIER_SHADOW_18_REVIEWER_HANDOFFS_REAL_TRIAL_01.md` is superseded/blocked and **not dispatched**.

## DIRECTOR ACCEPTANCE & TRIAL-SCOPE REVIEW — 2026-10-14

- **Deep ЧАТ 1 complete; PR #224 accepted and merged** on final tested head `6e62c3000f2d0020e510e6887de6ab06d4510212`, GitHub 8/8 PR checks success, post-merge SHA `41e2ba1df511e443653d9444f8cb919e9bcd0c9b`. Site has historical current/outdated/never-completed Deep in cards, Git-attested profile date or explicit unknown and per-version statistics; actual deployed GitHub Pages/user browser still needs an independent verification, not assumed.
- **ЧАТ 2 proposed A/B/C reviewer-handoffs task was NEVER DISPATCHED to a physical worker.** It is now PAUSED / not a current assignment. Its previous active Board entry below is historical and SUPERSEDED by this decision. Do not send `WORKER_TASK_DOSSIER_SHADOW_18_REVIEWER_HANDOFFS_REAL_TRIAL_01.md` without a new explicit Director choice.
- Reassess proportionality of 3 independent A/B/C reviewer sessions for a **preliminary, isolated 18-game Research→Assembly feasibility pilot**. Three separate handoff prompts are not essential to technical feasibility/latency/evidence transport. However existing sandbox semantic authority contract *currently* requires reviewer A/B/C appointments before ANY real Research semantics. That gate CANNOT be ignored: if the user chooses a lighter early pilot, first make a narrowly reviewed, explicit sandbox-only contract revision separating (a) isolated evidence-generation with original fixed 18, source/privacy/identity/freeze protection, from (b) formal independent quality parity/production activation requiring actual independent evaluation.
- Nonnegotiable protections: GitHub-owned 6 original three-game groups = 18 exact AppIDs and original immutable marker/buffer, no new scope/retry/recovery/scheduler, no production/cache/state/Deep/Fast/ranking write, no invented player sources or raw personal review data, no automatic production cutover. Never claim source quality parity from only schema tests. The existing user-approved first real pilot intent remains, but the required A/B/C gate cannot be waived by a conversational shortcut.
- Next operational priority: verify Pages publication of merged PR #224; then settle the separate sandbox 18-game pilot gate decision. The GitHub-only one-shot Research freeze publisher is ready but its actual original branch/marker publication has not yet been independently verified since this acceptance. Distinguish publication authorization from semantic authorization.

## CURRENT PARALLEL ASSIGNMENT — 2026-10-14: Dossier A/B/C reviewer handoffs alongside Deep UI

- **СУЩЕСТВУЮЩИЙ ЧАТ — ЧАТ 1** remains exclusively on `WORKER_TASK_DEEP_HISTORY_SITE_CARDS_STATS_PR224_CLOSEOUT_01.md`: close out existing Deep website PR #224 with current-main compatibility and green full checks. Nothing about Dossier is added to this worker.
- **НОВЫЙ ЧАТ — ЧАТ 2:** `WORKER_TASK_DOSSIER_SHADOW_18_REVIEWER_HANDOFFS_REAL_TRIAL_01.md` creates three independent, copy-ready A/B/C source-safe review instructions and a narrow Director operations/quality-sign-off packet for the ALREADY-FIXED six 3-game Dossier shadow cohort. It reuses the existing review form, offline gate and Research/Assembly sandbox; **no duplicate broad source/year audit**. Only `reviews/dossier_shadow_offline/reviewer_handoffs/**`, targeted tests, report and isolated PR.
- **Why concurrent work is safe:** Deep ЧАТ 1 touches website/current producer and isolated Deep contracts; Dossier ЧАТ 2 does NOT edit `web/**`, `CURRENT_TASK.md`, `PROJECT_ROUTES.md`, Deep control/manifest/contracts/CI, producer, registry/Board or any canonical production state. No Scheduled Tasks, semantic work, GitHub frozen-publisher dispatch or publication authority is delegated by this assignment.
- Existing Dossier review gate (`reviews/dossier_shadow_quality_review_form.md`, `scripts/dossier_shadow_quality_review_gate.py`) is implemented already; the missing deliverable is independent runnable role handoffs, not another evaluator. Real Research freeze/semantics and A/B/C decisions still await separate Director/user authorization and GitHub immutable marker. The six fixed groups are [3,8,13,15,18,20] = 18 games. Never self-assign a real reviewer or numeric parity threshold.

## CURRENT DIRECTOR NEXT STEP — 2026-10-14: finish Deep history site PR and preserve Dossier launch gate

- **СУЩЕСТВУЮЩИЙ ЧАТ — ЧАТ 1:** `WORKER_TASK_DEEP_HISTORY_SITE_CARDS_STATS_PR224_CLOSEOUT_01.md`. Its existing PR #224 has 7/8 PR CI success and stale main ancestry; the failed `Validate site task registry and page` originated in invalid Director registry enum `небольшая` on two independent tasks. Director corrected both to `низкая` in main (`3f2cbc7f3c6746c339482cda64eb68a2b7f66f97`), but PR must be safely refreshed and **new** CI/mergeability demonstrated before Director merge. No scheduled tasks, production semantics or source Deep work.
- **Dossier ЧАТ 2 review:** report-only PR #225 independently accepted/merged at `00084f6727d6c6779ba98072063d3929c8bbe9db`, without any real trial publication or semantics. The exact 18-game nonproduction Research freeze may be performed only as a separately approved single manual GitHub Action after the current main is stable and the original sandbox ref is confirmed absent. The report establishes GO for publication readiness, NO-GO for Research/Assembly semantic execution until A/B reviewers, C adjudicator and separate sandbox approval.
- Manual one-shot Deep PR #226 already merged; canonical launcher can be used as a **new user-launched semantic invocation**, not in this developer closeout. Deep producer unchanged. Do not mutate Scheduled Tasks.
- After PR #224 accepts, verify Pages deployment and real user-visible Deep history/stats; then plan evidence-backed missing legacy revisions and 18-game shadow trial independently.

## DIRECTOR ACCEPTANCE — 2026-10-14: manual one-shot Deep canonical

- Worker task `WORKER_TASK_PROGRESSIVE_DEEP_MANUAL_ONE_SHOT_AUTHORIZATION_01.md`, report `reviews/worker_reports/progressive-deep-manual-one-shot-authorization-01.md`: independently checked only 5 files in PR #226 (two contracts, reusable launcher, ownership validator, report); required PR CI **4/4 success** on final head `b71c008f8a3c74c829607fa00e25b451e74c16d5`.
- Director **merged PR #226** into main, merge commit `3a1b6eceece36d3d15ec457bf6a60ebc28fc4f20`. Manual one-shot Progressive Deep is officially authorized as **explicitly user-launched** isolated worker via `config/progressive_pass2_manual_one_shot_prompt.md`. The FULL canonical `config/progressive_pass2_worker_prompt.md` remains unchanged. Deep production runtime, immutable run-start authority/confirmation, work/order/recovery and Russian translation one-shot unchanged.
- No semantic run was launched, no Scheduled Task or automation changed, no Deep production state/manifest modified. User reports manual-only is the mode operating for several weeks; external task configuration was not inspected. Each future invocation requires a new explicit user request.
- Physical worker ЧАТ 2 finished and may be retired. Separate Deep website PR #224 and Dossier launch-gate report PR #225 remain independent Director decisions.

## ACTIVE DIRECTOR DECISION — 2026-10-14: authorize manual Deep without scheduler

- **User decision:** explicitly authorizes existing manual one-shot Progressive Deep semantic execution; states manual mode has been the only operating Deep mode for weeks. Do not infer or change the actual external Scheduled Task status. Same GitHub-owned work/order/pins, run-start V2 marker and confirmed receipt, normal/recovery attempts and canonical writes; no second executor or queue.
- **НОВЫЙ ЧАТ — ЧАТ 2:** `WORKER_TASK_PROGRESSIVE_DEEP_MANUAL_ONE_SHOT_AUTHORIZATION_01.md`, bounded independent IMPLEMENT: align `config/execution_ownership_contract.json` and `config/progressive_pass2_contract.json`, add short canonical user-launched Deep one-shot launcher and checks. No semantic execution or Scheduled Task editing. The prior Dossier ЧАТ 2 worker completed report-only PR #225 and is retired; that review remains independent.
- **ЧАТ 1:** finished implementation PR #224 for historical Deep cards/statistics, under separate Director acceptance. New ЧАТ 2 does NOT edit Deep UI, `config/progressive_personalization_contract.json`, common `CURRENT_TASK.md`, Fast, Dossier or site.
- User must explicitly start each manual Deep invocation; new authorization becomes canonical after this PR is reviewed and merged. Existing worker prompt remains the source of execution rules and frozen marker-parent logic.

## ACTIVE DIRECTOR PARALLEL ASSIGNMENT — 2026-10-14: Dossier isolation alongside Deep UI

- **ЧАТ 1 (unchanged):** `WORKER_TASK_DEEP_HISTORY_SITE_CARDS_STATS_01.md` implements historic Deep display/cards/versioned Statistics and optional attested profile date; writes may affect `web/**`, producer presentation. Do not interrupt or hand it Dossier work.
- **НОВЫЙ ЧАТ — ЧАТ 2:** `WORKER_TASK_DOSSIER_SHADOW_18_FIRST_REAL_LAUNCH_GATE_01.md` — independent READ-ONLY/ACCEPTANCE verification of already implemented one-time Dossier 18-game GitHub Research publisher and real sandbox-marker existence; produce exact Director GO/NO-GO manual launch packet, one report-only PR. No new past game/source/year audits; no semantics, dispatch, production writes, shared `CURRENT_TASK.md`, site, Deep, Scheduled Tasks or auto-activation.
- Fixed trial groups [3,8,13,15,18,20] = exact 18 games. As checked before this assignment, isolated real frozen sandbox branch is not present, but worker must independently recheck at execution. Main SHA may advance because Chat 1 and CI work; publisher input must be current only at actual dispatch.
- After report Director decides **separately** whether to authorize one-time frozen Github publishing; semantically running Research/Assembly and A/B/C independent review gate need separate approval. This does not change existing production Dossier.

## ACTIVE DIRECTOR WORK — 2026-10-14: restore Deep history visibility on website

- **User Android acceptance:** after PR #223 merge, user independently confirmed the new gamepad icon now appears on Android home screen. Icon task is **fully accepted for user's SVG-only goal**; do not reopen PNG/ICO work.
- **НОВЫЙ ЧАТ — ЧАТ 1:** `WORKER_TASK_DEEP_HISTORY_SITE_CARDS_STATS_01.md` — after merged Deep producer PR #222, implement user-facing last completed Deep history on cards, clearly outdated/current, accepted analysis date and honest Git-proven current profile-version date (or explicit unknown), versioned unique-game Statistics. Current scores/ranking must never treat stale Deep as current. One isolated PR, no self-merge.
- **ЧАТ 2:** no parallel assignment. Original icon worker is retired after successful user device confirmation. Do not launch another large same-area task until Deep website changes are reviewed.
- Following waves: if absent old accepted Deep need Git proof, separately reconstruct exact provenance without silent replay; then return to 18-game Research→Assembly Dossier shadow validation and controlled production rollout. No Scheduled Task changes.

## DIRECTOR PRODUCT DECISION — 2026-10-14: icon format is not a requirement

- User clarified: **only replace the site's icon with the approved gamepad artwork**; PNG/ICO binaries and full Apple/Android/Windows launcher deployment are **not** acceptance requirements. Previous binary-upload blocker was an over-scoped interpretation.
- Existing verified SVG-with-embedded-WebP from the approved archive meets this scoped website favicon goal. Browser Chromium and 16/32/192/512 raster checks confirmed artwork; web/index.html, web/tasks.html and PWA manifest references in main are updated. Device-level launcher compatibility remains unverified and must not be claimed.
- PR #223 merged to main as `5948767c536a8f7eef1f97f171c2819d8da7d861` after explicit user clarification; no PNG/ICO upload required. Prior single failing PR site-tasks validation was a Director public-registry `PR #` leak, already corrected in main; current publication and live browser cache still require ordinary deployment/user check before claiming displayed on all devices.
- Close prior blocked PNG task as superseded by SVG, mark SVG delivery complete. Primary next priority remains showing historic Deep results in cards/Statistics after the accepted producer PR #222.

## DIRECTOR ACCEPTANCE — 2026-10-13: Deep core merged; gamepad remains partial

- ЧАТ 1 closeout `WORKER_TASK_DEEP_VERSIONED_HISTORY_PR222_CLOSEOUT_01.md`: independently verified history tamper guards and exact ordering; 4/4 final PR CI passed. PR #222 merged to main as `d273e707fa00087fe2d36d1383cb39431c0747c0`. **Producer-only:** historic-card and Statistics UI, verified profile version commit dates, and any Git-proven missing older rows are separate follow-up tasks. No bulk Deep rerun authorized.
- ЧАТ 2 closeout `WORKER_TASK_SITE_GAMEPAD_PR223_CLOSEOUT_01.md`: SVG-from-original tests and off-device headless Chromium verified, but PR #223 remains open: no real PNG/ICO, not iOS/Android launcher validated. One unrelated site tasks CI failed because Director registry improperly exposed historical `PR #` wording. Director corrected public registry wording directly in `config/director_task_plan.json` (commit `1328032f43733371806896c4937bfa81290287b3`); PR branch CI must still be rerun/confirmed. No claim of complete icon installation or merge.
- Old paired closeout worker chats are finished. Next priority: separately scope the user-visible Deep cards/Statistics phase after the accepted producer PR. No Scheduled Task changes.

## CURRENT DIRECTOR ASSIGNMENT — 2026-10-13: paired independent PR closeout

- **НОВЫЙ ЧАТ — ЧАТ 1**: `WORKER_TASK_DEEP_VERSIONED_HISTORY_PR222_CLOSEOUT_01.md` — acceptance and minimal fixes of PR #222, actual mergeability/CI and Deep history correctness; producer only, no web/**; cards/Statistics assigned only after Director accepts PR.
- **НОВЫЙ ЧАТ — ЧАТ 2**: `WORKER_TASK_SITE_GAMEPAD_PR223_CLOSEOUT_01.md` — fix/review PR #223 SVG gamepad compatibility, original exact ZIP, potential real PNG/ICO Git upload or truthful PARTIAL; no Deep.
- Both PRs open, `mergeable=false` requires verification; green workflows are not publication proof. Workers make no merges, production-semantic runs or Scheduled Task changes.

## NEXT DIRECTOR WAVE — 2026-10-13: user approves Deep versioning + icon SVG conversion

- **NEW ЧАТ 1**: `WORKER_TASK_DEEP_VERSIONED_HISTORY_FIRST_CORE_01.md` — implement **producer-side** permanent per-game old-version Deep history and stale/current compatibility, source/analysis dates, never analyzed first → oldest last completed next queue. Store all accepted prior results; no forcing recomputation due punctuation; no old result silently becomes current score. No `web/**` overlap. Later separate UI/statistics phase.
- **NEW ЧАТ 2**: `WORKER_TASK_SITE_GAMEPAD_SVG_TEXT_CONVERSION_01.md` — reuse exact provided original ZIP gamepad artwork; convert to text SVG (like existing text icons) so GitHub text write APIs can commit favicon/PWA assets; keep true Apple/PNG limitations visible and manual binary fallback if necessary. No changes to Deep.
- **Follow-up waves, not started:** Deep cards show latest completed historic result even outdated + last analyzed date + current profile-version date; statistics show analyzed counts per profile version and current pending split (never analyzed vs old only vs current), no double counts. Then finish Dossier 18-game Research→Assembly real shadow experiment through accepted PR #218 manual GitHub freeze, evaluate quality/speed, move Dossier into production if approved; then Deep two-stage production and Fast retirement. Do not reset or blindly rerun all prior Deep due profile edits.
- Source facts: current 2026-10-13 site 425 candidate scope, only 8 current-compatible Deep, 4 incomplete, 219 waiting Dossier; earlier 47 completed under old profile, 30 and 43 migrations overlapping. The cardinal issue affects cards as well as statistics, not merely UI-only. Two physical new workers in parallel, isolated PRs, no Scheduled Tasks or production writes.

## DIRECTOR STATUS UPDATE — 2026-10-13: real Research publisher accepted; icon binary transfer blocked

- **ЧАТ 1**: PR #218 independently reviewed, PR-only checks **2/2 PASS**, merged to `main` with merge SHA `c23d952418edca8adbc8e6db0a69ba89698830b4`. Delivered manually triggered one-use GitHub Actions workflow `.github/workflows/publish-dossier-shadow-research-freeze.yml`, strict original 6×3 scope and two separate create-only frozen Git commits; **the real workflow dispatch has NOT happened**, so `research_buffer.json`/original marker still absent, **0 new semantic Research or Assembly**. No production or Scheduled Tasks changed. Developer implementation task complete; live experimental publication remains separate.
- **ЧАТ 2**: inspected `implement/site-gamepad-icon-pack-replacement-01` worker branch/report at `reviews/worker_reports/site-gamepad-icon-pack-replacement-01.md`. Actual original ZIP **3,281,824 bytes**, SHA-256 **`c73d3d1a36de580f3dc7318dbc3cd410cdfd0826bd62cb19887bb9d514efe2c4`** matched; PNG/ICO and sizes validated, relevant favicon/Android/Apple/manifest paths identified. **BLOCKED** because GitHub connector cannot receive original mounted PNG/ICO byte streams from worker sandbox, and worker verified container Git internet connection unavailable. No icon binaries uploaded, HTML/manifest unchanged, no icon implementation PR, only blocked report branch. Do not claim icons installed or substitute placeholders.
- **Unblock for ЧАТ 2**: obtain a real binary-asset upload path to GitHub for exact eight selected extracted user-supplied files under `web/` on the assigned worker branch; then a newly approved bounded worker continuation can complete HTML + manifest + Apple/maskable/PWA cache-versioning tests and create PR. User should not need another duplicate old-source audit. Do not introduce fake base64 text files.
- Next research step is a separate **one-time manual GitHub Actions dispatch** on main with exact post-merge/current SHA and explicit confirmation, followed by independent A/B/C reviewer sign-off before **any** real Research semantics. Do not change site ranking, Deep/Fast, Scheduled Tasks, production cache, or semantic worker configuration from this Director status update.

## DIRECTOR PARALLEL ASSIGNMENT — 2026-10-12: replace website favicon/PWA icon from user's exact ZIP

- **НОВЫЙ ЧАТ — ЧАТ 2:** `WORKER_TASK_SITE_GAMEPAD_ICON_PACK_REPLACEMENT_01.md`, mode IMPLEMENT, user expressly supplies `steam_icon_pack.zip` in Director conversation; archive SHA-256 `c73d3d1a36de580f3dc7318dbc3cd410cdfd0826bd62cb19887bb9d514efe2c4`, 3,281,824 bytes. **User must reattach original ZIP when launching worker chat**: this Director conversation attachment is not guaranteed to cross physical chats. Worker must verify actual ZIP bytes and not invent a replacement icon.
- Current `web/index.html` uses `icon.svg?v=shortcut-icon-1`, `web/manifest.webmanifest` uses old `icon.svg` and `icon-maskable.svg`. Worker replaces actual browser favicon + relevant Android PWA normal/maskable + Apple (and Windows where used) using user-supplied PNG/ICO variants, updates targeted manifest/HTML/PWA cache-busting, proves references and binary assets, PR + worker report without self-merge. Scope is static site icon only; no redesign, no schema/data/ranking changes.
- **ЧАТ 1 retains the independent Dossier sandbox marker-publication assignment** from prior Director wave. Its task is NOT replaced or cancelled, and this icon task requires no Dossier interaction. No Scheduled Tasks, semantic execution, production cache/queues/ranking modification by Chat 2.
- Director review/merge happens after one isolated worker PR with test evidence; do not describe this task as already replacing the deployed icon.

## DIRECTOR CURRENT RESULT / NEXT BLOCKER — 2026-10-11: both sandbox implementation PRs merged, publish real frozen Research authority next

- **ЧАТ 1 PR #215** merged `25f6ca93bbcf8a95176ee0c519298962f684e261` after **3/3 green PR-only checks**. Real reusable sandbox Research strict marker/buffer validator, proposal tool, bounded semantic prompt and 8 disposable-Git tests; exact original groups **3,8,13,15,18,20 (18 games)** and historic accepted writer receipts. **Zero real Research calls**; `sandbox_research_invocation_ready=blocked` since no durable GitHub-owned public sandbox buffer/marker, no finalized A/B/C reviewer assignment and semantic activation contract. No change to production two-stage inactive flags.
- **ЧАТ 2 PR #214** merged `55cffacc3e234ff0424e49c566b9593e094bf4f2` after **2/2 green PR-only checks**, upgraded from draft by Director. Isolated Stage-B exact submitted Research transport and historical strict comparison/independent A/B/C structural gate, missing-work 0-attempt accounting and timings as unknown. **Zero real Assembly calls**, waiting on valid Research. Separate code paths, no collision or production actions.
- Both previous worker implementation tasks are **complete as implemented sandbox components, NOT a completed real 18-game trial**. Production one-stage Dossier remains authoritative. User explicitly decided to stop broad old source/date pre-audits; no new such audit required for this calibration.
- **НОВЫЙ ЧАТ 1**: `WORKER_TASK_DOSSIER_SHADOW_FIRST_18_PUBLISH_GITHUB_FROZEN_RESEARCH_AUTHORITY_01.md` — resolve **one concrete technical blocker**: true **GitHub-control-plane-published** safe immutable 18-item Research buffer and separate marker-only Git commit under isolated nonproduction trial namespace with exact Git ancestry and writer SHA, not synthetic-only or developer-minted semantic authority. Provide precise one-time manual GitHub action if final publication requires Director dispatch. PR-only negative tests, report, no real semantic run or production.
- **ЧАТ 2 stays unassigned** until real Research evidence exists. After true Git-authorized freeze Director must separately approve independent A/B and separate C reviewer roles + sandbox semantic execution flag/protocol, then manually launch a NEW finite Research semantic worker against exact marker, later Assembly/comparison. No automatic launch, no Scheduled Tasks, no live Dossier/Fast/Deep/cache/worker/index/writer/UI mutation.

## DIRECTOR CURRENT WAVE — 2026-10-11: move straight toward first REAL 18-game Research→Assembly trial, not another old-source audit

- **Explicit new user decision:** stop demanding the remaining 114 historical source probes or 55 original-year checks as preconditions. Proceed with a **bounded one-shot real semantic shadow experiment** measuring processing time and source-grounded quality on the exact six original groups **3,8,13,15,18,20 (18 AppIDs)** from accepted deterministic PR #205. This is **biased calibration**, not a representative or production-ready quality certification. Exact governed intent and group SHA/AppID roster are committed as `reviews/dossier_shadow_offline/dossier_shadow_calibration_20261011_6x3_director_decision_v1.json`.
- **Critical discovered canonical gate:** current `config/dossier_two_stage_interfaces_contract.json` and staging/async contracts still set `active=false`, `authorized_for_semantic_execution=false`, `executable_in_production=false`; no GitHub-prepared real sandbox buffer, marker or role appointment yet. The Director file **does not override these gates**. No real Research/Assembly may be launched before a genuine sandbox-only GitHub-owned immutable scope/marker+separate operator/reviewer controls exist. Existing one-stage Dossier/Deep stay authoritative.
- **НОВЫЙ ЧАТ 1:** `WORKER_TASK_DOSSIER_SHADOW_FIRST_REAL_18_RESEARCH_SANDBOX_AUTHORITY_01.md` — implement minimal nonproduction, exact GitHub-owned frozen 18-game Research pilot and later manual one-shot semantic entry; immutable source/write bindings, 3-game group discipline, source evidence during real Research, no production flips. Must report actual executable `ready` or precise `blocked`, never fake a semantic trial.
- **НОВЫЙ ЧАТ 2:** `WORKER_TASK_DOSSIER_SHADOW_FIRST_REAL_18_ASSEMBLY_COMPARE_SANDBOX_INTEGRATION_01.md` — independently implement sandbox-only exact submitted-Research-to-Assembly path and strict old-writer comparison/independent reviewer gate; no real semantics until Chat1 Research and accepted GitHub authority exist. Reuse existing Research/Assembly validators and PR #206 reviewer gate.
- **Known adversarial cases:** old Dossier claims Sonic Adventure 2/213610 original 2012 vs independently checked original 2001; Sifu/2138710 old 2023 vs original 2022. Do not silently bind new Research to wrong legacy year; allow typed disagreement/block but retain trial denominator. Adult/limited-source games also count without silent substitution.
- The workers implement **actual future launch capability**, not further blanket audits. Two independent new worker chats, separate PRs/reports, green isolated PR-only checks, Director review/merge. No automatic stage execution by merging; no Scheduled Tasks, no production queue/cache/receipts/Deep/Fast/UI mutation. After both integration PRs, immediately issue the authorized finite real semantic worker invocations if all hard gates are genuinely satisfied; otherwise expose the **single concrete authority blocker**, not another open-ended research checklist.

## DIRECTOR CURRENT RESULT — 2026-10-11: PR #209/#210 pre-output audits accepted, pilot remains blocked

- **PR #210 (ЧАТ 1)** merged `04a8eec3d8e851137248d30d807cdbcc03e628e0` after 2 green PR checks, 5 isolated files and no shared path overlap: **20 original groups / 60 old Dossiers** safely inventoried by pinned Git provenance. Existing *claims*, NOT external truth: 258 source entries, 198 player-labeled entries, 163 summed within-game parent claims, 512 feedback-support records, 54/60 claimed Russian evidence and 87 negative + 257 mixed observations. Predeclared original distinct parent checks: **118** possible probes, **only 4 attempted / 2 metadata-visible / 2 inaccessible / 114 not measured**; only 2 games from 1 group have externally observed source metadata. Actual source authenticity/independence, player-content truth, material negative retention and fair strata **NOT proven**. Report explicitly says `NOT_READY_FOR_PILOT_APPROVAL`.
- **PR #209 (ЧАТ 2)** merged `a89540707e72f9d966c87995df4e47ee016bb14b` after 2 green PR checks, 5 isolated files. All **60 AppID/Steam product locators documented** but only **5/60 original-work years independently corroborated**, **13/60 displayed Steam Store dates documented**, **55/60 original-work years unknown**. **Three potential old original-work-year binding conflicts**: AppID 1638220 (old 2021 vs original 2000), 213610 Sonic Adventure 2 (old 2012 vs original 2001), 2138710 Sifu (old 2023 vs original 2022). Storefront dates/editions differ from original release; five ambiguous edition/early-access boundaries, not automatically erroneous. External data facts in worker report are safe public-source cited, not comprehensive real-year verification. `NOT_READY_FOR_APPROVAL`.
- Both worker implementation deliverables are **complete with partial external evidence**, not a successful external audit of 60 games. Their registry tasks marked complete for the bounded delivered report, but **evidence gate remains unresolved**. Reconcile all 20 group SHA bindings and keep PR #205's six groups 3,8,13,15,18,20 **provisional, unapproved and not necessarily diverse**; none frozen or authorized.
- **Next separate Director/user decision:** more systematic, predeclared source verification (remaining 114 original player-parent candidates, privacy/first-source caps and bounded budget), independent original work/edition dates for remaining 55 games, and conflict adjudication BEFORE a fair six-group choice. Consider whether scope/budget should be optimized and who independently reviews. No new worker task assigned by this closure.
- One-stage Dossier remains production authority. No actual Research→Assembly semantic trial, pilot selection/freeze, quality verdict, two-stage activation, Deep/Fast/visual changes, writer/cache/progress modifications or Scheduled Tasks changes. Both chats can end.

## DIRECTOR CURRENT WAVE — 2026-10-11: pre-output evidence audit for eventual 6×3 Dossier trial

- **User approved continuing read-only source-check preparation**, NOT an actual Research→Assembly semantic pilot or production activation. Previous PR #205 (20 proven old groups / 60 AppIDs; provisional 3,8,13,15,18,20 only) and PR #206 (synthetic independent 13-dimension A/B adjudication gate) already accepted; they showed source-provenance/real original-year diversity not measured, so exact six cannot yet be approved.
- **НОВЫЙ ЧАТ 1:** `WORKER_TASK_DOSSIER_SHADOW_PREOUTPUT_SOURCE_PROVENANCE_AUDIT_01.md` — investigate original 20 × 3 accepted Dossier groups' safe structured source/feedback *metadata*, limited public accessibility and independence checks, Russian signals/date buckets/claimed negatives/gaps with honest unknowns. Full 60-game safe metadata accounting; bounded public sources only, no review semantics or personal data, no selection.
- **НОВЫЙ ЧАТ 2:** `WORKER_TASK_DOSSIER_SHADOW_PREOUTPUT_IDENTITY_YEAR_READINESS_QA_01.md` — independent all-60-AppID public original-work/edition/Steam release-year corroboration, distinguish first work year and storefront/port/DLC dates, produce fair-selection read-only checklist with missing categories, no source-review text/real semantic analysis or selected cohort.
- Two workers operate concurrently, separate output JSON/report/script/CI namespaces and **must not consume the other's unfinished output**. Director merges independent results and determines whether a defensible 6 original-group/18-game candidate can be presented for **separate explicit user authorization**. Even a complete metadata audit cannot prove semantic source truth/quality or approve real worker runtime.
- Fixed old historical pin: `95a4bf4990a60082ecb3302da5bc7f23b618d93e`, original 76 groups/228 games, **20 verified accepted groups/60 AppIDs** (PR #201 strict old writer/Actions verification). Moving current main must not change the frozen audit denominator. Candidate-preview six remain only provisional; no silent cherry-picking or backfilling.
- Do NOT execute real semantic Research/Assembly, freeze GitHub worker scope, activate two-stage Dossier, modify canonical writer/cache/Deep/Fast/UI/stats, touch Scheduled Tasks/automations or change production. Each worker opens separate PR+worker report, no self-merge.

## DIRECTOR CURRENT RESULT — 2026-10-11: both inactive Dossier pilot prep PRs accepted

- **PR #205 (ЧАТ 1)** merged `063ed71826d60a7028906217c3cd327901ceb8d7`, 2 PR-only CI checks green: pinned historical old Dossier frame 20 accepted/strict-attested groups = 60 AppIDs, transparent reproducible **provisional** six original groups 3, 8, 13, 15, 18, 20 = 18 distinct games. Includes all 14 nonselected group accounting and exact Git SHA bindings. **`NOT_READY_FOR_APPROVAL`** because original-vs-storefront year/edition, Russian player reviews, source independence, review age, substantive negatives, local/technical risk, source gaps and external source provenance were **not measured** for all 20; these groups cannot be approved as fair/representative merely from hash/year binding. Does not select or freeze live pilot.
- **PR #206 (ЧАТ 2)** merged `c3f766730e81e9316d1b80a77279b46a5dc99f24`, 2 PR-only CI checks green: inactive, synthetic Git/Research→Assembly strict-chain historical writer-bound reviewer A/B + independent adjudicator gate, 13 explicit quality dimensions, source/negative/unknown completeness and fail-closed rejection. Acknowledges machine cannot prove actual reviewer independence or real source authenticity. **No real semantic trial, no measured quality.**
- **Both old physical worker chats finished** and do not owe further work; no new task is assigned in this closure. **Next Director/user decision**: whether to separately authorize a bounded read-only pre-output public source-metadata and real original-work/year verification of **all 20** eligible old groups, with privacy/sources and independent reviewer rules fixed **before** proposing a fair six-group real Research→Assembly pilot. Alternatively revisit sampling policy. Do not treat the provisional six as user-approved or run semantic analysis.
- Current one-stage Dossier remains authoritative. Two-stage `active=false`; no Scheduled Tasks change, real Research/Assembly work, canonical cache/writer/Deep/Fast/ranking changes or site UI change. Separate real-pilot user approval still required.

## DIRECTOR CURRENT WAVE — 2026-10-11: two independent pilot decision prerequisites

- **PR #201 (ЧАТ 1)** merged `d98966c64cf088fe28854a2f42408fd75f9daffd`. Pinned original old Dossier evidence: 20/20 accepted original 3-game groups = 60 games passed unmodified strict Git-local preflight and exact GitHub Actions writer provenance. This verifies old **writer baseline integrity**, not real source truth or new semantic quality; pilot remains not authorized.
- **PR #203 (ЧАТ 2)** merged `a1f1c5fa2d38727f8ee8cd44d6a3464d25085dbb`. Compact status popover now has outside-click close and synthetic regressions; real Android acceptance has **not yet been reported**. No further frontend task until device feedback.
- **НОВЫЙ ЧАТ 1:** `WORKER_TASK_DOSSIER_SHADOW_PILOT_COHORT_DECISION_PACKET_01.md` — metadata-only deterministic proposal of exactly 6 original whole groups / 18 games from verified old history, **not selection or freeze**. Report source/year/negative/Russian/identity gaps as not measured, independent reproducibility and an approval decision card. If defensible diversity cannot be proved, return NOT_READY_FOR_APPROVAL. No semantics.
- **НОВЫЙ ЧАТ 2:** `WORKER_TASK_DOSSIER_SHADOW_QUALITY_REVIEW_GATE_01.md` — independent offline synthetic, fail-closed blinded two-reviewer + adjudicator quality gate for paired accepted one-stage vs future Research/Assembly, exact source anchors and negative-evidence omissions, no invented semantic parity. Separate files, synthetic PR-only CI, no actual games analyzed.
- Both tasks run in independent new worker chats. Worker PR/report only; Director reviews/merges when green. User still must **separately approve exact trial groups, source/evidence policy, independent reviewers, stop rules and actual semantic work**. Neither task writes GitHub production or enables new two-stage Dossier, Deep/Fast changes, or Scheduled Tasks.

## DIRECTOR CURRENT SITE UX FOLLOW-UP — 2026-10-11: dismiss popover outside tap

- **ЧАТ 2 completed PR #199**, squash merged `7683c94ce5736052e1e071593f58ab6bad4e7545`. Compact truthful freshness icon/popover works; user Android screenshot confirms visible icon and expanded details.
- **Confirmed UX defect:** tapping empty outside the expanded `#feedSyncDetails` window does **not reliably close** it, covering site feed. Director inspected actual `main` `web/feed-bootstrap.js`: toggle and Escape listeners exist, **no global outside-click listener**. This is a frontend interaction defect, not a Deep/cache freshness regression.
- **НОВЫЙ ЧАТ 2:** `WORKER_TASK_SITE_FEED_SYNC_POPOVER_OUTSIDE_DISMISS_FIX_01.md` — narrowly fix outside tap/click and view transitions, no overlay interception, preserve inside clicks/retry, toggle, Escape/focus and aria, unregister listeners on destroy; actual synthetic mobile tests, worker PR/report and Director merge only.
- **ЧАТ 1 independently has** `WORKER_TASK_DOSSIER_SHADOW_REAL_BASELINE_ELIGIBILITY_AUDIT_01.md`; preserve all its Dossier files and current PR work. No change to semantic/scheduler/canonical data, existing Deep feed, production writer, local queue or settings.

## DIRECTOR NEXT TASK — 2026-10-11: реальная проверка пригодности принятых Dossier для shadow-пилота

- **НОВЫЙ ЧАТ 1:** `WORKER_TASK_DOSSIER_SHADOW_REAL_BASELINE_ELIGIBILITY_AUDIT_01.md` — в одном зафиксированном Git-снимке провести **read-only** строгую проверку всех реально принятых старых трёхигровых групп, сопоставить исторические GitHub writer-транзакции, frozen invocation acceptance audit, исходные AppID/year, три cache blob SHA и возможность применить принятый PR #197 preflight. Выдать по каждой группе статус `eligible/ineligible/not_verifiable`, доказательство/причину, отдельный статус GitHub Actions происхождения. Не запускать семантику и не выбирать реальные игры к запуску без отдельного одобрения.
- **Evidence before assignment:** current `data/production/pre_ai/taste_steam_review_dossier_work.json` snapshot `4d7be57c9a1a90482d948270ab034c49eca3dd84102d28fc67b6fbc1d33f8239` has **76 immutable original three-game groups, 19 accepted, 57 pending**. Tracked frozen-invocation audit has **19** `dossier_candidate_accepted_current_snapshot` records with unique sequences for that snapshot. **Count match does not prove true history/cache/writer receipts.** Worker must pin exact real Git HEAD and report changed-snapshot drift, if any.
- **Decision sought:** are there at least **6 strictly verified original groups / 18 games** for the separately authorized calibration shadow trial? If yes, propose only a diverse deterministic not-yet-approved candidate plan, not a freeze. If no, identify precise missing authority/run provenance and minimum future safe fix, no history backfill.
- **ЧАТ 2 remains independently assigned** `WORKER_TASK_SITE_FEED_SYNC_COMPACT_FRESHNESS_UX_FIX_01.md` after PR #198; do not change that task or its site files. Both are independent PR/report worker tasks and must not self-merge.
- No live Research/Assembly, canonical writer/Deep/Fast/scheduler/production writes or Scheduled Tasks changes. Existing one-stage Dossier and production gates unchanged; real pilot still requires separate explicit user/Director authorization.

## DIRECTOR CURRENT TASK — 2026-10-11: compact/truthful visual feed freshness

- **PR #197 (ЧАТ 1)** merged `a216807f95cfa71bb28435142af10605c5c1aa60`: inactive historical writer receipt/shadow pilot preflight implemented with synthetic QA; some old accepted one-stage groups lack frozen audit receipts, so real pilot/eligible cohort NOT authorized. ЧАТ 1 completed and remains idle until separate user decision.
- **PR #196 (ЧАТ 2)** merged `d75c60d8d1a7eb2bc3dfd1f83051cdb27781b431`: normal browser now shows `Strange Horticulture` position #26 with correct lit Deep status; user directly confirmed after new UI appeared. Cache/feed fix has worked.
- **New user UX defect confirmed via screenshot:** large amber `feedSyncNotice` under header with full-size `Проверить свежие данные` button crowds mobile page; at ~15:09 notice claims saved copy from ~15:08 and `Не удалось проверить обновления; отметки Deep могут устареть`. In merged code `freshnessNotice('stale')` runs for **any** failed network revalidation, regardless of producer-cache age. `verification_failed` must not be equated with `proven_outdated`, and user settings must remain untouched.
- **НОВЫЙ ЧАТ — ЧАТ 2:** `WORKER_TASK_SITE_FEED_SYNC_COMPACT_FRESHNESS_UX_FIX_01.md`: change to compact contextual status + accessible minimal retry/details, distinguish current/cached-unverified/confirmed old/error; PR-only mobile/Deep regression. No need to reassign ЧАТ 1 for site issue.
- No direct production deploy or new Scheduled Tasks, no semantic execution, no Dossier cutover, no cancellation of cache-first resilience, no loss of local queue. Chat 2 opens PR+report; Director separately reviews/merges after green checks.

## DIRECTOR CURRENT WAVE — 2026-10-11: site stale Deep fix and Dossier pilot preflight

- PR #193 ЧАТ 1 merged `f6718dafe3267d926e72e4070e134e011d2187a7`: corrected inert `cross_pr_research_original_year_fix_verified=true` guard, actual production activation false, all joint/bridge tests green. Previous physical worker retired.
- PR #194 ЧАТ 2 merged `85e320eb8bc88310f75a3c0a28cefb722c7c1850`: proposed future shadow pilot and investigated browser deep-count difference. Prior physical worker retired; no real semantic trial.
- **New strong user evidence:** `Strange Horticulture` (`game:1574580`) appears standard browser position **45** with **Deep indicator OFF**, but the identical card in incognito has **Deep indicator ON**. Canonical current producer has `deep_stage_state=completed,deep_stage_outcome=fit` for this exact card. Manual queue deferral can affect position but **cannot suppress Deep indicator**; stale local visual payload/refresh path is the leading explanation, device cause not yet proven.
- **НОВЫЙ ЧАТ — ЧАТ 1:** `WORKER_TASK_DOSSIER_SHADOW_PILOT_PREFLIGHT_01.md` — technical read-only historical one-stage writer-receipt and immutable group provenance preflight for a **future separately authorized** small real-evidence Dossier shadow pilot. Synthetic tests and PR-only QA; no real semantic run/selection/scope freeze/approval.
- **НОВЫЙ ЧАТ — ЧАТ 2:** `WORKER_TASK_SITE_DEEP_STATUS_BROWSER_FEED_REFRESH_FIX_01.md` — fix reproducible site stale-feed bootstrap/revalidation so accepted Deep statuses render in persistent browsers, visibly mark stale fallback and preserve `manual_end_at`, queue and all user settings. PR-only UI fixes/tests; no direct deploy.
- Each worker independent branch/PR+report; do not self-merge. No Scheduled Tasks, real semantic runs, canonical writes or production activation. Deep Stage1 migration remains unauthorized and Fast authority unchanged.

## DIRECTOR CURRENT WAVE — 2026-10-11: proof flag, future shadow plan, site counts

- **PR #190 (ЧАТ 1)** merged as `44b1d8f54aa7692220439b82892999de7a75e1dd`: corrected Research original release year + Research→Assembly→GitHub final original three-game strict acceptance **joint offline** regression passed. An inactive bridge guard incorrectly couples `cross_pr_research_original_year_fix_verified=false` to offline fixture eligibility; previous worker retired.
- **PR #191 (ЧАТ 2)** merged as `42919b50af4df6212a9d2ab7233635c438571a7f`: inactive shadow-quality evaluation harness and draft future real-evidence protocol. Real semantic parity not proven; previous worker retired.
- **НОВЫЙ ЧАТ — ЧАТ 1:** `WORKER_TASK_DOSSIER_ASYNC_BRIDGE_PROOF_GATE_DECOUPLE_01.md`: narrowly decouple year-fix proof metadata from true inactive/activation gates; repeat joint regression, no production.
- **НОВЫЙ ЧАТ — ЧАТ 2:** `WORKER_TASK_DOSSIER_SHADOW_TRIAL_PLAN_AND_SITE_DEEP_COUNT_QA_01.md`: (A) concrete future **not yet authorized** real-evidence shadow trial pre-registration and (B) **read-only** detailed diagnosis of user-reported UI `8 deep + 9 not deep` versus `14 suitable` statistic; do not change UI or run semantics.
- **Preliminary verified published GitHub producer:** site `deep_completed_fit_count=14`; full 297-card producer contained **all 14** Deep-fit game cards, alongside 2 incomplete and 281 not analyzed. `14` is global Deep suitable, while user's `8+9` appears to be a smaller UI-visible set; cause of subset reduction is **not yet proven**. No blanket claim that six games were lost.
- Both workers create separate PR/report and do not self-merge. Production, real semantic execution, Scheduled Tasks and Stage1 mass migration remain unchanged/forbidden; Fast stays until atomic Deep cutover.

## DIRECTOR NEXT WAVE — 2026-10-11: joint validation and quality readiness

- User confirmed the newly translated Russian description of `Being a DIK - Season 1` is now displayed in the normal browser; the visual symptom is closed, no further cache fix needed.
- **PR #187 — Research original-year correction** merged `aec7701dfb484bbe3d0165e3dc75875c4d2e2c23`. Previously known Research XFAIL is now a passing negative test. Original ЧАТ 1 retired.
- **PR #188 — inactive Dossier final GitHub bridge** merged `0549dc00b4a96833f747707f92c000bf44f443fc`. Tests only, current one-stage production authority unchanged. Original ЧАТ 2 retired.
- **Куда отправить: НОВЫЙ ЧАТ — ЧАТ 1** `WORKER_TASK_DOSSIER_ASYNC_POSTMERGE_JOINT_INTEGRATION_QA_01.md`: one isolated actual Research→Assembly→final-bridge joint regression including original-year contradiction and exact original groups; PR-only.
- **Куда отправить: НОВЫЙ ЧАТ — ЧАТ 2** `WORKER_TASK_DOSSIER_ASYNC_SHADOW_QUALITY_READINESS_01.md`: independent offline semantic-evidence quality/parity harness and protocol for a future separately authorized real-evidence trial; PR-only.
- Inactive flags stay false; no real semantic execution, no Scheduled Tasks or production changes, no Deep Stage 1 authorization. Fast remains until final atomic Deep cutover.

## LATEST DIRECTOR ASSIGNMENT — 2026-10-11

- **PR #184 (ЧАТ 1 offline Research→Assembly E2E QA)** merged as `2a5f0fe0173848b8e5baf6b488bb923be8cb4efd`. 87 unit tests passed; prior physical worker chat retired.
- **PR #185 (ЧАТ 2 offline GitHub eventual chain QA)** merged as `6bbfadeeada12f46955fa60bc3b26f820bd7a429`. Found **known XFAIL**: Research source original release year may contradict identity original year. Also found **no inactive GitHub final three-game assembler/ingest bridge**. Prior physical worker chat retired.
- **Куда отправить: НОВЫЙ ЧАТ — ЧАТ 1.** `WORKER_TASK_DOSSIER_RESEARCH_ORIGINAL_YEAR_BINDING_FIX_01.md` — repair Research P1 original-work-year inconsistency; turn known XFAIL into strict passing negative regression. Offline only.
- **Куда отправить: НОВЫЙ ЧАТ — ЧАТ 2.** `WORKER_TASK_DOSSIER_ASYNC_GITHUB_FINAL_ACCEPTANCE_INTEGRATION_01.md` — implement only inactive, strictly GitHub-owned original three-game group acceptance adapter/bridge with disposable-Git QA. Offline only; production writer and scheduled workflows must not be changed.
- Different file ownership; both workers create independent PR + report, do **not** self-merge. Joint revalidation requires both PRs. No production activation or real semantics, no Scheduled Tasks.
- Deep Stage 1 migration remains blocked (`mass_migration_authorized=false`). Fast production authority remains until final atomic Deep cutover after real accepted new Stage 1/2 and approved Stage 2 anchors.

## CURRENT DIRECTOR WORKER ASSIGNMENTS — 2026-10-10

- **PR #181 / ЧАТ 1 Research:** merged (squash `8bba23fca6337e06504f819c8ccda298ffd8505a`), offline checks passed. Prior physical conversation retired.
- **PR #182 / ЧАТ 2 Assembly:** merged (squash `4cca97a838e42b275259751010f339116d068adc`), offline checks passed. Prior physical conversation retired.
- **НОВЫЙ ЧАТ — ЧАТ 1:** `WORKER_TASK_DOSSIER_ASYNC_END_TO_END_COMPATIBILITY_01.md`, inactive Research→Assembly end-to-end **helper interoperability** on disposable Git fixtures.
- **НОВЫЙ ЧАТ — ЧАТ 2:** `WORKER_TASK_DOSSIER_ASYNC_GITHUB_CHAIN_ACCEPTANCE_QA_01.md`, inactive **GitHub eventual chain / strict atomic three-game acceptance QA** on disposable Git fixtures.
- Both tasks require separate implementation PRs and reports. Do not run real semantics, activate production or modify Scheduled Tasks. `mass_migration_authorized=false` still blocks Deep Stage 1 semantic migration, and Fast stays until final atomic Deep cutover.

## CURRENT DIRECTOR STATE — 2026-10-09

- **Context discipline:** new Director must stay shallow. Use `DIRECTOR_HANDOFF_CURRENT.md` + this top section only; do not broadly inspect code/history. Deep implementation analysis belongs in worker chats.
- **Mandatory first response in new Director chat:** answer the user's three pending questions about (1) concrete deferred-game examples and why reserve is not deletion, (2) why PR #157 exists/diverged, and (3) why the previous Chat 2 continuation message was too long.
- **ЧАТ 1:** site-task regression work is complete. Follow-up PR #172 merged as `31f5049c1366c59a125ed73db2e74cf5e77e1b72`; remaining hard-coded `deep-site` / `deep-cutover` lifecycle assertions were replaced with canonical-plan-driven checks. Real merged-main Pages run #37803117331 succeeded. Physical slot is free.
- **ЧАТ 2:** two-stage Dossier Research/Assembly architecture accepted via PR #171, merge `290d31a52c00d9feea86ecfc78fdb1f037db66bb`. Architecture only, no activation. Proposed design keeps one GitHub control plane, immutable per-game Research packages, bounded Assembly gap-fill, unchanged strict final validator and pipelined Research N+1 / Assembly N. Physical slot is free.
- Deep site/UI PR #168 accepted and merged as `ae06070f6e26ae8bdf7cf1864981b78c0e31cee7`; its previous only-red check was the now-fixed shared site-task regression. All Deep prerequisites are implemented, so final integration/cutover is unblocked.
- PR #156 architecture freeze remains accepted and must not be re-audited without direct contradiction.
- **ЧАТ 2:** Dossier two-stage P1 accepted via PR #173; P2 inactive GitHub Research→Assembly staging/control-plane accepted via PR #175, merge `ae92337ae5e8360ec15a4af4f85802bad39767b7`. Both remain inactive/non-authoritative; current one-stage Dossier stays production authority. Physical slot is free.
- **ЧАТ 1:** commercial/Dossier isolation accepted via PR #174, merge `a243b7bf61b2127a75491646ca1265fa5d13e149`. Fresh deterministic commercial state is persisted before Dossier; new current games can publish honestly as `not_analyzed / waiting_for_dossier`; strict Dossier validation remains unchanged. Real pre-AI run #37909195575 and visual run #37909274274 succeeded. Physical slot is free.
- **ЧАТ 1:** async Dossier amendment accepted via PR #177, merge `d4a19c595fbd20cebe8f3f186c0afc1bfb63ff3f`. Research and Assembly use immutable preauthorized buffers and do not wait for the previous item's GitHub receipt. New path remains inactive/non-authoritative. Physical slot is free.
- **ЧАТ 2:** Deep cutover preflight accepted via PR #176, merge `a2eaeef1a3203585970b62cb548e801faa073bc4`. Actual production cutover is blocked at the authorized semantic boundary: no accepted new Stage 1/Stage 2 semantics and no approved Stage 2 bootstrap anchors. No semantic results were invented. Physical slot is free pending Director/user authorization of the next semantic migration step.
- **ЧАТ 1:** fully asynchronous Dossier amendment accepted via PR #179, merge `707e4b44a582fa11833fd17059e3cd413fe5d268`. No fixed unresolved-slot liveness gate; Assembly can consume the exact submitted Research package before GitHub acceptance; GitHub validates the chain later. New path remains inactive/non-authoritative. Previous physical conversation retired; new ЧАТ 1 assigned to inactive Research worker.
- **ЧАТ 2:** Deep Stage 1 migration preparation accepted via PR #178, merge `c429cead3788875e36f2596f2abb770307cd75cc`. Current preview found 27 Stage-1-ready candidates and 218 waiting/blocked; executable materialization remains gated by `mass_migration_authorized=false`. No semantic execution or cutover occurred. Previous physical conversation retired; new ЧАТ 2 assigned to inactive Assembly worker.
- **ЧАТ 1 — НОВЫЙ разговор назначен, запуск пользователем ожидается:** `WORKER_TASK_DOSSIER_ASYNC_RESEARCH_SEMANTIC_WORKER_IMPLEMENT_01.md`. Inactive Research semantic worker, offline PR-only; Research никогда не ждёт GitHub acknowledgement; PR #179 уже merged. Старый физический ЧАТ 1 retired.
- **ЧАТ 2 — НОВЫЙ разговор назначен, запуск пользователем ожидается:** `WORKER_TASK_DOSSIER_ASYNC_ASSEMBLY_SEMANTIC_WORKER_IMPLEMENT_01.md`. Inactive Assembly semantic worker, offline PR-only; exact submitted Research без GitHub acceptance; PR #178 уже merged. Старый физический ЧАТ 2 retired. Deep Stage 1 materialization/semantic остаётся отдельно заблокированным до разрешения.
- **ОБЯЗАТЕЛЬНЫЙ отдельный видимый production-подшаг:** `deep-fast-production-off` — выключить Fast **только одновременно** с atomic Deep cutover после accepted новых Stage 1 + Stage 2 результатов/anchors; никогда не выключать заранее. Fast-free код уже готов, production Fast пока остаётся authoritative.
- No Scheduled Task changes are authorized.



## CURRENT ASSIGNED WORKER TASKS — 2026-10-09

- **Куда отправить: НОВЫЙ ЧАТ — ЧАТ 1.** `WORKER_TASK_DOSSIER_ASYNC_RESEARCH_SEMANTIC_WORKER_IMPLEMENT_01.md`: inactive fully-async Research semantic worker; PR-only offline implementation. Does not consume Deep Stage 1 authorization.
- **Куда отправить: НОВЫЙ ЧАТ — ЧАТ 2.** `WORKER_TASK_DOSSIER_ASYNC_ASSEMBLY_SEMANTIC_WORKER_IMPLEMENT_01.md`: inactive fully-async Assembly semantic worker using exact submitted Research without GitHub acceptance; PR-only offline implementation.
- Research and Assembly are independently implementable; each worker must avoid concurrent edits to the other stage/shared contracts; no production activation or Scheduled Task change.
- **Deep:** `mass_migration_authorized=false`. No executable Stage 1 migration queue or manual semantic run without explicit separate user decision; semantic runs do not occupy developer slots.
- **Fast final production removal:** tracked visibly as `deep-fast-production-off`, executed only as part of the atomic Deep cutover after genuinely accepted Stage 1/2 and bootstrap anchors. Fast remains active until then.

## TWO-STAGE DEEP IMPLEMENTATION WAVES — 2026-10-06

User revised worker allocation:
- Deep logic is intentionally serialized through **ЧАТ 2 only** to reduce cross-chat logic conflicts.
- ЧАТ 2 sequence:
  1. `WORKER_TASK_DEEP_STAGE2_CALIBRATION_WORKER_IMPLEMENT_01.md`
  2. `WORKER_TASK_DEEP_STAGE1_WORKER_IMPLEMENT_01.md`
  3. `WORKER_TASK_DEEP_FAST_REMOVAL_RANKING_MIGRATION_01.md`
- Keep separate task boundaries/reports/PRs even though the same physical chat owns the sequence.
- ЧАТ 1 is diverted to independent shortlist-scope reduction analysis: `WORKER_TASK_STEAM_SHORTLIST_SCOPE_REDUCTION_DIAGNOSTIC_02.md`.
- Site/UI implementation remains a later independent task after logic contracts/results are sufficiently stable.
- Final integration/cutover remains `WORKER_TASK_DEEP_TWO_STAGE_INTEGRATION_CUTOVER_01.md`.



## QUEUED PRODUCT WORK — 2026-10-04

Priority order:
1. `WORKER_TASK_STEAM_DISCOVERY_50_PERCENT_DISCOUNT_TOP100_IMPLEMENT_01.md` — minimum current discount **50%**, existing price bound, early low-signal filtering, base-games first, then DLC only for admitted bases, bundles as an independent lane, and funnel counts. **Deep scope is never reduced to 100.** Site shows up to 100 immediately from current evidence and re-ranks as Deep results arrive. Any positive Deep result outranks every not-yet-Deep-completed candidate. Deep order: purchase value → Steam positive rating → review count; sale expiry is ignored. Queue-order tuning must be done through a dedicated GitHub instruction/policy file, not by changing the Deep worker prompt.
   - трудоёмкость: **высокая** — границы выборки, момент поиска дополнений, оценка наборов, сортировка и проверка обычного запуска взаимосвязаны;
   - срочность: **высокая** — текущая выборка Steam может разрастаться примерно до 100 тысяч строк и не успевать сохраниться.
2. `WORKER_TASK_STEAM_OWNED_LIBRARY_DLC_SUPPORT_01.md` — научиться безопасно получать список принадлежащих пользователю игр Steam и затем разрешать дополнения к подходящим **или принадлежащим** базовым играм.
   - трудоёмкость: **средняя** — нужны безопасное получение библиотеки, свежесть данных и связь дополнения с базовой игрой;
   - срочность: **обычная** — полезно для полноты дополнений, но временно можно работать по правилу подходящей базовой игры.
3. `WORKER_TASK_SITE_CURRENT_TASKS_PAGE_01.md` — **выполнено и принято через PR #162**; страница показывает текущие и все известные запланированные задачи, включая порядок/зависимости там, где они определены.

Corrected user product decisions behind this queue:
- “50” means **minimum discount 50%**, not 50 offers;
- visible site list remains capped at **at most 100** strong current offers;
- very obscure low-signal indie titles may be rejected early, with an exception path for exceptional quality/value;
- base games are narrowed first; only then are DLC discovered for admitted base games;
- bundles remain independently discoverable/value-scored before the final top-100 cap and may receive member-game assessment even when members are not standalone sale candidates;
- a later owned-library task adds DLC for games actually owned by the user;
- funnel counts must show how much each narrowing step removes.

## ACTIVE SEMANTIC — Russian description manual translation

Mode:
`MANUAL ONE-SHOT SEMANTIC WORKER`

Canonical prompt:
`config/russian_description_manual_semantic_worker_prompt.md`

Status:
`active_checkpoint_1_submitted_pending_fresh_canonical_check`

Current handoff facts:
- checkpoint 1 submission: `32caa3b35fb750cd31da7198f28e34855928edd6`;
- authorization commit: `30f59b693cdef3eca520ddc78334850fdf850948`;
- at handoff snapshot the canonical status still showed 82 queued/untranslated, so acceptance had not yet been observed;
- before continuation, check whether GitHub ingest consumed checkpoint 1 and reread the fresh queue/status;
- do not redo checkpoint 1;
- GitHub remains owner of queue/order/bindings/ingest/completeness;
- no Scheduled Task action is authorized;
- this semantic run does not occupy physical worker slots ЧАТ 1/2.


## ACCEPTED — ЧАТ 1 — Mirror's Edge Catalyst post-refresh absence diagnostic

Task:
`WORKER_TASK_MIRRORS_EDGE_CATALYST_POST_REFRESH_ABSENCE_DIAGNOSTIC_01.md`

Mode:
`DIAGNOSTIC / READ-ONLY PRODUCTION TRACE`

Status:
`diagnosis_complete_root_cause_identified`

Director handoff:
- diagnosis report is on `main`;
- post-PR-#140 production discovery run `37120664964` really executed but hit the 60-minute collector timeout;
- live Steam still exposed about 100307 rows despite the intended category bound;
- canonical discovery therefore remained stale and Catalyst never reached downstream stages;
- PR #140 freshness fail-closed guards work, but its live discovery-bounding path is insufficient;
- do not redo diagnosis;
- wait for explicit user authorization before creating the bounded implementation follow-up.


## ACCEPTED — ЧАТ 1 — fresh deal discovery refresh fix

Task:
`WORKER_TASK_FRESH_DEAL_DISCOVERY_REFRESH_FIX_01.md`

Status:
`implementation_complete_live_refresh_pending`

Director acceptance:
- PR #140 merged as `7df5ed0cbe9dd9217c56344e0caab47dd366915f`;
- required PR checks were green before merge;
- fresh discovery handoff fix is now on `main`;
- live production acceptance remains owned by the existing GitHub production chain;
- a separate incident discovered during PR validation showed that PR workflow completion can incorrectly trigger production, now assigned to a dedicated follow-up task.


## ACCEPTED — ЧАТ 1 — PR production trigger isolation

Task:
`WORKER_TASK_PR_PRODUCTION_TRIGGER_ISOLATION_FIX_01.md`

Mode:
`IMPLEMENT / VALIDATE`

Status:
`implementation_complete_ready_for_director_acceptance`

Director acceptance:
- PR #141 merged as `da71fb7578c5fe467da0ce8e3decfbc62a6465a4`;
- closeout PR #142 merged as `89fb793b275e811023ea5f1a6e387a962240d289`;
- the incident edge PR shortlist -> mailing -> pre-AI was confirmed and fixed;
- all audited production-mutating `workflow_run` jobs now require successful upstream execution from `main`;
- PR validation remains enabled;
- post-merge `Validate execution ownership` run `37122344406` succeeded;
- current `main` still contains the production-source guards;
- no semantic worker or ChatGPT Scheduled Task was run or modified.


## ACCEPTED — ЧАТ 2 — Dossier frozen invocation rollover safety

Task:
`WORKER_TASK_DOSSIER_FROZEN_INVOCATION_ROLLOVER_SAFETY_FIX_01.md`

Mode:
`IMPLEMENT / VALIDATE`

Status:
`implementation_complete_ready_for_director_acceptance`

Director acceptance:
- PR #143 merged as `a354500fc83d20fff89d19c0752aa2810898861e`;
- durable report is present on `main`;
- final PR-head checks were green: Dossier runtime, execution ownership, Progressive PASS 2 core, and backlog dispositions;
- frozen GitHub-prepared Dossier authority now survives later daily snapshot rollover without rebinding old work to a new snapshot;
- late valid results can be persisted/reused when current semantic/evidence/TTL compatibility permits;
- forged historical authority, material binding changes, duplicate transport and false current-snapshot progress remain fail-closed;
- no production Dossier semantic run or ChatGPT Scheduled Task was used as implementation validation.


## ACCEPTED — ЧАТ 2 — personal taste game-guess diagnostic

Task:
`WORKER_TASK_PERSONAL_TASTE_GAME_GUESS_DIAGNOSTIC_01.md`

Mode:
`INTERACTIVE / DIAGNOSTIC`

Status:
`diagnostic_complete_correct_guess_at_attempt_2`

Director acceptance:
- successful game: Mirror's Edge Catalyst;
- correct on explicit attempt 2;
- movement/continuous-flow fit and the current unusually deep deal were decisive;
- the run exposed a finer movement distinction but did not justify direct scoring changes;
- no canonical Taste profile, production scoring/ranking, Deep/Dossier state or Scheduled Task was modified.


## ACCEPTED — ЧАТ 1 — bounded personal taste calibration questionnaire run

Task:
`WORKER_TASK_BOUNDED_PERSONAL_TASTE_CALIBRATION_QUESTIONNAIRE_RUN_01.md`

Mode:
`INTERACTIVE / BOUNDED CALIBRATION`

Status:
`questionnaire_complete_ready_for_profile_update`

Director acceptance:
- questionnaire completed exactly 14/14;
- no question 15 and no automatic second round;
- clarifications stayed attached to the same primary question;
- canonical Taste profile was not modified;
- strongest new evidence includes gameplay-feel sensitivity, context-dependent repetition tolerance, sequel-improvement expectations, strong personal-hook dominance over generic polish, and rejection of automatic similarity bonuses;
- unresolved items remain explicit: information-density veto, universal first-contact-vs-sequel weighting, and nostalgia magnitude;
- next step is a separate reviewed profile-update/validation task.

## ACCEPTED — ЧАТ 1 — bounded personal taste calibration questionnaire design

Task:
`WORKER_TASK_BOUNDED_PERSONAL_TASTE_CALIBRATION_QUESTIONNAIRE_DESIGN_01.md`

Mode:
`READ-ONLY / RESEARCH / DESIGN`

Status:
`design_complete_ready_for_director_review`

Director acceptance:
- fixed total selected before questionnaire start: exactly 14 primary questions;
- no early finish for the first calibration run;
- clarifications remain attached to the same primary question and do not increment the counter;
- clarifications may not collect a second independent preference signal;
- if a future planned target becomes redundant, that same slot is reassigned rather than increasing the total;
- progress stays visible as X / 14 throughout;
- the run ends at 14 / 14 even if some targets remain unresolved;
- expected user time is about 18–25 minutes including occasional clarifications;
- no profile, scoring, ranking, Deep/Dossier, site or Scheduled Task changes were made.

## ACCEPTED — ЧАТ 2 — personal taste scoring targeted offline backtest 02

Task:
`WORKER_TASK_PERSONAL_TASTE_SCORING_TARGETED_OFFLINE_BACKTEST_02.md`

Mode:
`READ-ONLY / OFFLINE EXPERIMENT`

Status:
`evidence_inconclusive`

Director acceptance:
- PR #139 merged as `ff6993faad5f8cb02b3f12d12c5dd3f618edbf2f`;
- Architecture A materially improved MAE/RMSE/calibration and overall ordering on the targeted set;
- it still failed the preregistered hard-case gates for false-highs, false-lows, severe deal-breaker misses, decisive-positive misses and decisive-reason explanation accuracy;
- no production implementation is justified;
- recommended next evidence step requires genuinely new explained historical ratings rather than another reuse of the same canonical 120-card profile.

## ACCEPTED — ЧАТ 1 — personal taste scoring architecture research

Task:
`WORKER_TASK_PERSONAL_TASTE_SCORING_ARCHITECTURE_RESEARCH_01.md`

Mode:
`READ-ONLY / RESEARCH / DESIGN`

Status:
`research_complete_ready_for_director_review`

Director acceptance:
- four materially different architectures researched;
- external recommender/preference-learning/calibration/explainability literature reviewed;
- current five-factor architecture was not treated as a constraint;
- strongest candidate: anchor-calibrated evidence-grounded hybrid;
- serious runner-up: pure pairwise latent preference model;
- recommended next step is a bounded offline backtest against known historical user ratings before implementation;
- no production/scoring/ranking/Deep/Dossier or Scheduled Task changes were made.

## ACCEPTED — ЧАТ 2 — Deep invalid-not-fit current-state regression fix

Task:
`WORKER_TASK_DEEP_INVALID_NOT_FIT_CURRENT_STATE_REGRESSION_FIX_01.md`

Mode:
`IMPLEMENT / VALIDATE`

Status:
`complete_ready_for_director_acceptance`

Director acceptance:
- PR #133 merged as `b6019c11fa202c73e5470af3d2eb9a4b5900f476`;
- final PASS 2 core run `36808488154` succeeded;
- final backlog run `36808488153` succeeded;
- regression now pins immutable historical attempt provenance instead of mutable current Deep outcome;
- no Deep/Dossier semantic execution or production state mutation;
- PR #132 implementation was not modified.

Next dependency action:
- ЧАТ 1 must refresh/rebase PR #132 onto current main and rerun mandatory validation.

## ACCEPTED — ЧАТ 1 — card explanation producer / validator publication parity fix

Task:
`WORKER_TASK_CARD_EXPLANATION_PRODUCER_VALIDATOR_PUBLICATION_PARITY_FIX_01.md`

Mode:
`IMPLEMENT / VALIDATE`

Status:
`complete_ready_for_director_acceptance`

Director acceptance:
- PR #132 merged as `a225989b2a914e580114a5ec6212ae1486516af8`;
- final PR checks PASS 2 `36855327276` and backlog `36855327307` succeeded;
- post-merge qualifier parity issue was fixed in bounded follow-up PR #136 / merge `7a0b6d87b38c23afe3fee116c8425ff336eaf230`;
- successful normal full visual build `36855944330`;
- canonical visual commit `0cd51fb46182561c8cbd237bb630a870654db99b`;
- normal Pages deploy `36856010448` succeeded;
- deployed `web/data/current.json` matches the new canonical visual blob exactly;
- live/deployed Statistics are no longer the old stale Dossier `60/200/6` and Deep `41/37/4/7/206/8/221` snapshot;
- no manual build/deploy, semantic Deep/Dossier execution, ranking change or Scheduled Task change was used.

## ACCEPTED — ЧАТ 1 — stale live Statistics publication diagnostic

Task:
`WORKER_TASK_STALE_LIVE_STATISTICS_PUBLICATION_DIAGNOSTIC_01.md`

Mode:
`READ-ONLY / RECON`

Status:
`diagnosed_needs_fix`

Director acceptance:
- stale values are already present in canonical visual `data/production/visual/current.json`; browser is not inventing them;
- fresh Dossier/Deep truth reaches the full visual producer;
- first stale boundary is `Validate generated card explanations` after fresh candidate generation and before canonical visual persistence;
- current validator rejects Deep positive explanations lacking literal personal-link text, e.g. `positive lacks explicit personal-taste link`;
- latest observed full build failed with 60 such violations;
- Pages deploy correctly stages the last successful old canonical visual, so Pages/browser are downstream consequences, not root cause;
- prior PR #126 stale-snapshot protection is not the failing component;
- top `Скидки: обновлено 24 сент., 03:12` is a separate mailing-source timestamp, not the site-build timestamp.

Recommended next action:
- bounded implementation to align card-explanation producer/validator semantics and restore full visual publication; no manual redeploy, no Dossier/Deep/Scheduled Task changes.

## ACCEPTED — ЧАТ 1 — Deep invalid not-fit contract loop fix

Task:
`WORKER_TASK_DEEP_INVALID_NOT_FIT_CONTRACT_LOOP_FIX_01.md`

Mode:
`IMPLEMENT / VALIDATE`

Status:
`recovery_prepared_needs_semantic_execution`

Director acceptance:
- PR #129 merged as `49151c6e688174e965493020624e63f48e20eebc`;
- final head `4edb95fe0fe73421eef4c3ebb24d5f335e837213`;
- PASS 2 core and backlog validations passed on the final head;
- schema/prompt/contract/ingest now agree that `confirmed_personal_negative` requires `confidence=high`;
- deterministic `medium -> high` promotion is forbidden;
- proven exact-bound semantic-contract failures consume the existing first-pass attempt and move to existing recovery ownership rather than looping as fresh normal work;
- Five Dates, Her New Memory - Hentai Simulator and Blazing Sails are confirmed in current `main` `progressive_pass2_work.json` with `work_mode=recovery` and bounded recovery authorizations;
- no semantic recovery was executed by the developer worker and no Scheduled Task was changed.

## ACCEPTED — ЧАТ 1 — Deep score evidence / explainability alignment

Task:
`WORKER_TASK_DEEP_SCORE_EVIDENCE_EXPLAINABILITY_ALIGNMENT_01.md`

Mode:
`IMPLEMENT / VALIDATE`

Status:
`migration_prepared_needs_semantic_execution`

User requirement:
- the reasons allowed to influence Deep personal score must be the same grounded reasons the site can show;
- invalid/generic hidden positives must not raise the score;
- valid specific positives must not disappear due to a small lexical/template whitelist;
- visible positive and negative/caution reasons must explain the actual personal rating;
- purchase value remains separate from personal fit.

Architecture:
- semantic specificity remains owned by the existing Deep semantic worker;
- GitHub validates bindings, factor/evidence linkage, completeness and provenance;
- browser remains read-only;
- no second scoring system, semantic worker, scheduler, queue or retry owner;
- if historical Deep results lack provable linkage, prepare a finite migration through the existing Deep worker rather than inventing compatibility.

Pinned regression:
- KOF XV / AppID 1498570.

Expected report:
`reviews/worker_reports/deep-score-evidence-explainability-alignment-01.md`

Director acceptance:
- PR #128 merged as `d6221868a5e78b9852a0720319de036f76e6ec68`;
- final branch head `348f24a83ff8a25e907739a502001eade898aec3`;
- PASS 2 core, execution ownership, backlog dispositions and package purchase value all passed on the final head;
- canonical structured `DEEP-SCORE-EVIDENCE-V1` links score-bearing findings to exact Dossier/profile evidence and Taste factors;
- card reasons for linked Deep results project from those accepted findings rather than the old lexical whitelist;
- finite 43-target historical fit migration is prepared through the existing Progressive Deep worker; KOF XV is included;
- semantic migration has NOT yet been executed;
- do not run Deep semantic migration until the already-authorized invalid-not-fit loop fix is completed, because it changes the same Deep contract/ingest boundary and prevents known repeat/rejection behavior.


## ACCEPTED — ЧАТ 1 — KOF XV missing positive reasons diagnostic

Task:
`WORKER_TASK_KOF_XV_MISSING_POSITIVE_REASONS_DIAGNOSTIC_01.md`

Mode:
`READ-ONLY / RECON`

Status:
`diagnosed_needs_fix`

Director acceptance:
- KOF XV current authority is authoritative Deep, not Fast;
- Deep contains three grounded positive rows with exact accepted-state provenance;
- the first divergence is `scripts/card_explanation_policy.py::_positive_reason()`, whose hard-coded lexical/template coverage rejects all three valid KOF positives;
- canonical visual therefore gets `why_fit=[]`, and browser correctly shows the placeholder;
- current snapshot shows 34 visible analyzed-fit Deep cards, only 7 with non-empty `why_fit` and 27 with empty `why_fit`, so this is a broader positive-explanation projection coverage defect;
- ranking is unaffected: KOF XV remains `deep_fit`, total score 68.9, priority rank 3;
- no Fast/Dossier/Deep rerun, provenance weakening, ranking change, browser workaround, publication change or Scheduled Task change is warranted by this diagnosis.

Pinned symptom:
- KOF XV / AppID 1498570 is near the top of the live feed;
- current Fast/PASS1 state is `analyzed_fit` with non-empty grounded `positive_evidence` and taste factors;
- current Dossier also contains positive mechanics/variety observations;
- visible card nevertheless shows `Персональная причина пока не подготовлена.`

Diagnostic goal:
- identify current selected semantic authority;
- trace the exact positive-evidence projection chain;
- find the first boundary where evidence or provenance is lost/rejected;
- determine affected scope with a small deterministic comparison set;
- distinguish producer/provenance defect from UI-only defect;
- confirm whether ranking is unaffected.

No implementation, semantic rerun, publication rewrite or Scheduled Task change is authorized.

Expected report:
`reviews/worker_reports/kof-xv-missing-positive-reasons-diagnostic-01.md`


## ACCEPTED — ЧАТ 1 — Visual stale-snapshot rebase race fix

Task:
`WORKER_TASK_VISUAL_STALE_SNAPSHOT_REBASE_RACE_FIX_01.md`

Mode:
`IMPLEMENT / VALIDATE`

Status:
`complete_ready_for_director_acceptance`

Director acceptance:
- implementation PR #126 merged as `f57d5b922ee333759c951de38686eb448a8c10fd`;
- closeout PR #127 merged with the durable worker report;
- post-merge build `36596838833` succeeded and persisted visual commit `51a37b14c38b7f27d103c5f50e2e0788dece4a25`;
- Pages deploy `36596937298` succeeded with exact material binding and artifact `11046512431`;
- stale mixed-parent/mixed-source persistence is fixed: material drift rebuilds once from fresh main and a second drift/rebuild failure is fail-closed;
- current `degraded/no_fresh_build` status may still legitimately appear for `deterministic_refresh_preserved_semantic_history`, but this no longer means the visual is bound to stale material inputs.

User authorization:
- fix the already accepted stale visual freshness race;
- generated visual must never be persisted on a newer parent when material source blobs changed unless it is rebuilt against that state;
- freshness receipts must remain truthful and must not equate workflow success with fresh data.

Accepted root cause:
- old full visual was built from checkout `53767218...` / PASS2 blob `4435430...`;
- `main` advanced to `dede9ea...` / PASS2 blob `b1967e42...`;
- the already-generated visual was rebased and persisted as `2202a668...` without recomputation;
- this mixed newer parent with older semantic-derived Statistics.

Scope boundaries:
- GitHub/GitHub Actions remains visual build/persistence/publication owner;
- browser remains read-only;
- preserve PR #125 translation nonblocking + Statistics behavior;
- preserve concurrent Dossier/Deep/translation production writes;
- no Fast/Dossier/Deep semantic reruns and no Scheduled Task changes.

Expected report:
`reviews/worker_reports/visual-stale-snapshot-rebase-race-fix-01.md`


## ACTIVE — ЧАТ 1 — Manual current Russian-description translation

Task:
`WORKER_TASK_RUSSIAN_DESCRIPTION_MANUAL_TRANSLATION_RUN_01.md`

Mode:
`SEMANTIC / MANUAL ONE-SHOT`

Status:
`authorized_ready_for_worker`

User authorization:
- one immediate manual worker invocation only;
- process exact current GitHub-prepared Russian translation work through the canonical translation path;
- do not change translation/publication/UI logic;
- do not create or modify any Scheduled Task.

Concurrency:
- may run in parallel with ЧАТ 2;
- preserve concurrent `main` and production writes;
- if ЧАТ 2 changes the canonical translation contract in a way that invalidates current work, fail closed rather than rebinding or guessing.

Expected report:
`reviews/worker_reports/russian-description-manual-translation-run-01.md`


## ACCEPTED — ЧАТ 2 — Nonblocking translations + Statistics observability

Task:
`WORKER_TASK_RUSSIAN_TRANSLATION_NONBLOCKING_PUBLICATION_STATISTICS_01.md`

Mode:
`IMPLEMENT / VALIDATE`

Status:
`complete_ready_for_director_acceptance`

Director acceptance:
- PR #125 merged as `070f30807acceffed36a342e1d442f5dcd1c99c7`;
- superseded PR #124 closed unmerged;
- post-merge full visual build `36559340201` succeeded and produced visual commit `1b556604aa99ec8bcd9b22ce1a3a72996de4576e`;
- Pages deploy `36559403117` succeeded with artifact `11028907548`;
- Russian translation absence is no longer a publication blocker, while invalid/stale/wrong-AppID/non-Russian masquerading remains fail-closed;
- Statistics translation block and producer-owned attempt/success timestamps are implemented;
- canonical manual one-shot semantic worker is now authorized through `config/russian_description_manual_semantic_worker_prompt.md` with no Scheduled Task;
- current untranslated count remains 71 and timestamps remain null until the first canonical manual/normal translation attempt;
- separate site freshness remains `degraded/no_fresh_build` because of `deterministic_refresh_preserved_semantic_history`; this is not reopened by this acceptance.

User-approved behavior:
- missing translations do not block visual build/site publication;
- untranslated state remains explicit and must not be mislabeled as Russian;
- Statistics gets a dedicated translation block analogous to existing blocks;
- block shows current untranslated-game count, last successful translation date/time, and last translation-attempt date/time;
- zero games needing translation counts as successful translation handling;
- an unsuccessful attempt advances only the attempt timestamp, allowing the user to see that translation was tried but did not succeed.
- add a canonical manual one-shot Russian semantic-worker mode launched from a normal new chat only by explicit user action;
- the manual semantic worker uses GitHub-prepared scope/order/bindings and canonical ingest, never direct cache writes;
- no Scheduled Task or recurring automation is created or modified;
- general interactive chats remain non-production by default.

Concurrency:
- may run in parallel with ЧАТ 1;
- preserve valid translation outputs that land while implementation is in progress;
- do not depend on ЧАТ 1 completing before making missing translations nonblocking.

Expected report:
`reviews/worker_reports/russian-translation-nonblocking-publication-statistics-01.md`

Dossier / Deep concurrency:
- current canonical architecture explicitly allows Dossier and Progressive Deep to run in parallel;
- PR #101 / merge `544c0400b3290f945d1de5464d8dfa9f4faf2aa0` corrected the old whole-`main` startup coupling;
- Deep freezes one GitHub-confirmed invocation view; Dossier changes after that boundary belong to a later Deep invocation and must not retroactively cancel the frozen one.


## VERIFIED CURRENT PAGES STATE — 2026-09-29 Director reconciliation

Confirmed against the actual latest successful Pages artifact and current Actions history:
- latest successful `Deploy visual mailing` is run `36516701438`, Pages artifact `11011058068`, created from workflow head `c25762948500d6f64158047de01c7e4f5952911f`;
- all later deploy attempts relevant to PR #121 were non-successful: `36518618351` cancelled, `36518623279` skipped, `36518660075` skipped;
- the deployed artifact's `app.js` blob is `204d854a49ff7ea2a98a17b70fb1fdcace87d07e` and `progressive-personalization-ui.js` blob is `09de470e8692d6d2de060d6e8cdf6553bffd1341`;
- those browser blobs exactly match commit `c25762948500d6f64158047de01c7e4f5952911f` and do **not** match PR #121/main browser blobs `911232bd29f81773c9f7894bace2b39e481de52a` / `63e4ad5d6944aad6d219ffde5b42c9a97e360bb0`;
- therefore the actual Pages artifact does not contain the merged PR #121 expired-sale browser filtering;
- deployed `data/current.json` blob is `77ca2cbbb83695055d76e99577d37f98e1c57464`, exactly the same blob as current canonical `data/production/visual/current.json` in `main`;
- deploy log classifies that publication as `degraded/no_fresh_build` and identifies canonical visual commit `2202a668cad11f67f0659aa6bcfe5e6cf34bb9ab`;
- latest full visual build after PR #121, run `36518618313`, failed; no later successful Pages deploy exists in the checked current Actions window.

Director conclusion:
- the unchanged live site is **not** evidence that PR #121, RANK-013, or the current-binding fix regressed;
- there are two proven publication gaps in the currently deployed artifact: browser assets are behind `main`, while the canonical visual payload itself remains the stale `2202a668...` snapshot;
- next work must stay in the publication/build/deploy layer and must not reimplement expiry/ranking/current-binding business logic;
- architecture preflight confirms GitHub/GitHub Actions owns publication and downstream orchestration; the next fix must remain GitHub-owned, add no scheduler/queue/retry owner, and keep the browser read-only;
- proposed next bounded task (not yet authorized/assigned): `WORKER_TASK_PAGES_BROWSER_ASSET_PUBLICATION_DECOUPLING_FIX_01.md` — make current browser assets publishable without pretending the stale visual payload is fresh; Statistics freshness remains a separate accepted visual-build/control-plane problem.


## CURRENT USER-OBSERVED BLOCKER — Live site unchanged after accepted fixes

Observed by user after PR #121/#122/#123 acceptance:
- games with already-ended discounts are still visible on the live site;
- Statistics still has the old values.

Known facts:
- PR #121 expiry filtering is merged in `main`, but its worker report explicitly had no successful live Pages proof;
- post-merge visual build was blocked by the meaningful-Russian gate and deploy attempts were cancelled/skipped;
- the previously accepted stale-Statistics diagnostic proved the old payload can be successfully redeployed as `degraded/no_fresh_build`;
- the stale-snapshot rebase-race implementation has not yet been done;
- pre-AI current-binding blocker is now fixed and Russian translation scope is persisted normally.

Director decision:
- do not infer current Pages contents from `main`;
- first delegate a bounded read-only live-publication diagnostic that pins the exact current Pages artifact, deployed browser code and deployed `web/data/current.json`;
- determine whether both symptoms come from the same stale Pages deployment or from separate code/payload publication paths;
- only after that diagnosis authorize the smallest implementation.


## ACCEPTED — ЧАТ 1 — Progressive migration current-binding regression fix

Task:
`WORKER_TASK_PROGRESSIVE_MIGRATION_CURRENT_BINDING_REGRESSION_FIX_01.md`

Report:
`reviews/worker_reports/progressive-migration-current-binding-regression-fix-01.md`

Final status:
`complete_ready_for_director_acceptance`

Director acceptance:
- implementation accepted;
- PR #122 merged as `1d8b54114d5aef09adb1c244a848f356987f3048`;
- closeout PR #123 merged as `0c9c343cdde12480d4ae631ba2f5f161d1e8b5d0`;
- root cause was not a lost Progressive binding: the regression incorrectly treated the fixed 30-game PPD-010 historical migration set as permanent current-catalogue membership;
- Black Skylands / `game:1143810` correctly left current Progressive scope after its known sale ended; therefore no current binding should exist while it is outside current discounted scope;
- immutable PPD-010/PPD-012 Deep history remains preserved and is not rewritten or rerun;
- the regression now classifies each migration target as current+equivalent, current+semantically-stale, or outside current scope;
- current-scope items still require a valid current binding and stale/incompatible semantic truth remains fail-closed;
- out-of-scope migration targets retain durable history but are not required to have a current binding and are not emitted as ordinary work;
- no semantic attempt was consumed and no Fast/Dossier/Deep result was changed;
- post-merge pre-AI run `36518529454` succeeded end-to-end, including the formerly failing Progressive regression and Russian translation-scope persistence;
- fresh atomic pre-AI payload commit is `4836bea4c7c0822baa08c954cfbcfe6651ccb0d5`;
- fresh migration classification: 30 total, 18 current+equivalent, 0 current+stale, 12 outside current Progressive scope;
- normal Russian translation scope is now restored: 283 scoped records, 71 queued translations, 212 direct-Russian resolutions, 0 nontranslatable blockers;
- App_13500 / Prince of Persia: Warrior Within™ and App_1155970 / Roadwarden now have normal exact-bound translation requests persisted;
- no manual translations, translation-cache edits, scheduler changes or Scheduled Task changes were made;
- canonical repository truth shows Black Skylands' preserved PPD-010 migration result as `analyzed_fit`; the earlier task prose saying `analyzed_not_fit` was incorrect and was not used to rewrite state.

Decision:
- task complete and accepted;
- physical ЧАТ 1 is retired and may be deleted;
- do not reopen this current-binding task for the remaining Russian semantic translations or unrelated visual-publication race.


## ACCEPTED IMPLEMENTATION / BLOCKED LIVE PUBLICATION — ЧАТ 2 — Expired sale immediate visibility fix

Task:
`WORKER_TASK_EXPIRED_SALE_IMMEDIATE_VISIBILITY_FIX_01.md`

Report:
`reviews/worker_reports/expired-sale-immediate-visibility-fix-01.md`

Final status:
`complete_ready_for_director_acceptance`

Director acceptance:
- implementation accepted;
- PR #121 merged into `main` as `9a500cefd3ec3bf460cf3c51afe92c35e55ab97b`;
- rebuilt PR head `382432734586d2b7951dde060ad05dd40a13903a` was reconciled onto fresh main without reverting concurrent ЧАТ 1 or Dossier/production writes;
- known valid `sale_end_utc <= now` now removes a paid-sale card from the browser-visible active sale set before queue, manual-end, urgency, cursor and count reconciliation;
- unknown/null/malformed sale-end remains visible under the existing fail-open unknown-date policy;
- the pinned Titanfall® 2 / AppID 1237970 case is covered: after `2026-09-28T17:00:00+00:00` it is excluded locally;
- expired Deep-fit, Fast-fit and unresolved cards are all hidden consistently;
- local `В конец очереди`, old queue state, urgency mode or display history cannot resurrect an expired card;
- feed count and `Позиция в ленте` are computed from the filtered visible set;
- Taste/Fast/Dossier/Deep state, score weights, RANK-013, commercial source data and Scheduled Tasks were unchanged;
- PR checks passed on the rebuilt head, including Progressive PASS 2 core, backlog dispositions, package purchase value and UI provenance/expiry regressions;
- post-merge PASS 2 core and backlog validations also passed;
- live Pages proof is not yet available because the independent meaningful-Russian gate still blocks creation of a fresh canonical visual payload;
- this does not invalidate the scoped implementation: the fix is intentionally browser-local and will hide an already-expired timestamp even when the payload itself is stale.

Decision:
- scoped task complete and accepted;
- physical ЧАТ 2 is retired and may be deleted;
- do not reopen this task for the independent Russian-description/publication blockers.


## ACCEPTED IMPLEMENTATION / BLOCKED PUBLICATION — ЧАТ 1 — Current Russian description publication blocker fix

Task:
`WORKER_TASK_CURRENT_RUSSIAN_DESCRIPTION_PUBLICATION_BLOCKER_FIX_02.md`

Report:
`reviews/worker_reports/current-russian-description-publication-blocker-fix-02.md`

Final worker status:
`blocked`

Director acceptance:
- implementation itself is accepted;
- PR #119 merged as `c25762948500d6f64158047de01c7e4f5952911f`;
- closeout PR #120 merged as `cdbdfa721ced95a280fea7289330cae439150d0e`;
- the pinned blocker was `game:13500` / Prince of Persia: Warrior Within™;
- before the fix, exact-app Steam appdetails contained meaningful non-Russian text but the runtime discarded it completely, leaving `missing_source` and therefore no authorized translation request;
- the fix now preserves meaningful exact-app `non_ru` / `weak_ru` appdetails text only as exact-bound translation input when StoreBrowse has no translatable source;
- non-Russian text still cannot become `ready_ru` directly; the meaningful-Russian gate remains fail-closed;
- PR #103 direct-`good_ru` precedence and App_1213210 regression remain preserved;
- wrong AppID/edition, English-as-Russian, empty/boilerplate and stale/incompatible translation controls remain fail-closed;
- fresh full visual build reached the final Russian gate and proved App_13500 now moves from `missing_source` to `needs_translation`, which is the intended unresolved state;
- Roadwarden is also currently `needs_translation`;
- no manual translation/cache write, Fast/Dossier/Deep run, ranking change, RANK-013 change, scheduler/retry change or Scheduled Task change was made;
- end-to-end publication is still blocked because the normal pre-AI workflow fails earlier on the pre-existing Progressive regression `migration target missing current binding: game:1143810`;
- that same `game:1143810` failure existed before this task, so it is not caused by PR #119;
- because pre-AI stops before the Russian translation-scope step, App_13500's newly valid translation request cannot yet be persisted normally;
- no fresh canonical visual newer than `2202a668cad11f67f0659aa6bcfe5e6cf34bb9ab` has been published yet.

Decision:
- physical ЧАТ 1 is complete and retired;
- do not reopen or redo the Russian fallback implementation;
- next required bounded fix is the pre-existing Progressive current-binding regression for `game:1143810`;
- after that, allow the normal translation-scope/semantic translation path to process App_13500 and Roadwarden; do not manually populate translations.


## ACCEPTED IMPLEMENTATION / BLOCKED PUBLICATION — ЧАТ 1 — Deep-first final-score order fix

Task:
`WORKER_TASK_DEEP_FIRST_FINAL_SCORE_ORDER_FIX_01.md`

Report:
`reviews/worker_reports/deep-first-final-score-order-fix-01.md`

Final worker status:
`blocked`

Director acceptance:
- implementation itself is accepted;
- PR #117 merged as `9cb123765884440d37632740d51695a371338483`;
- closeout PR #118 merged as `f200e809f169c7bd6b0ee74de3775bc8b6043614`;
- canonical RANK-013 now defines the intended order: current Deep fit -> Fast/provisional fit -> analysis incomplete -> not analyzed;
- inside current Deep and Fast stages, order is `total_score DESC`;
- a Fast result cannot outrank a current Deep result merely because its score is higher;
- default feed no longer lets urgency cross stage boundaries;
- explicit urgency view, if used, may reorder only inside one stage;
- score weights/formulas, semantic results, Dossier, risks, purchase rules and Scheduled Tasks were not changed;
- UI wording was changed from ambiguous `Приоритет: N из M` to `Позиция в ленте: N из M`;
- KOF XV Fast 68.0 vs MY HERO Deep 67.1 is covered by regression: MY HERO must be above KOF under the new rule;
- all focused/PR validations passed;
- no fresh canonical visual payload/Pages proof exists yet because normal publication stopped at the pre-existing `Require meaningful Russian descriptions before canonical commit` gate;
- the later overall-success visual workflow only skipped the full build after a failed/ineligible upstream and is not proof of publication;
- do not treat the ranking implementation as unmerged or lost: it is in `main`; only production publication/verification remains blocked.

Decision:
- physical ЧАТ 1 is complete and retired;
- do not rerun or reopen this implementation task;
- resolve the independent publication blocker before claiming the live site reflects RANK-013;
- active ЧАТ 2 continues diagnosing the stale publication/statistics chain and may identify the exact follow-up needed.


## ACCEPTED — ЧАТ 2 — Stale Deep statistics publication diagnostic

Task:
`WORKER_TASK_STALE_DEEP_STATISTICS_PUBLICATION_DIAGNOSTIC_01.md`

Report:
`reviews/worker_reports/stale-deep-statistics-publication-diagnostic-01.md`

Final status:
`needs_fix`

Director acceptance:
- diagnosis accepted;
- the public Statistics screenshot was not merely a stale browser render: Pages artifact `10986847860` itself contained the old Deep counters;
- canonical Deep/PASS 2 state had already advanced correctly, so Deep accounting is healthy;
- first proven divergence occurred in Build daily visual payload run `36453699478`: the visual was built from checkout `53767218...` using old PASS 2 state blob `4435430...`;
- while that build was running, `main` advanced to `dede9ea...` with newer PASS 2 blob `b1967e42...`;
- after the initial push was rejected, the workflow rebased the already-generated visual commit onto the newer parent but did not rebuild the JSON from that new parent;
- final visual commit `2202a668...` therefore had newer parent `dede9ea...` while still carrying old Deep statistics/source binding from `53767218...`;
- later full visual rebuilds repeatedly failed on the independent Russian-description validation gate, so the stale visual remained canonical;
- later build run `36459026993` was workflow-level success only because the actual build job was skipped and a degraded/no-fresh-build receipt was emitted;
- deploy run `36459102720` successfully deployed the existing stale canonical visual and explicitly classified it as `degraded/no_fresh_build`;
- browser cache/service worker is not the root cause; clearing cache would fetch the same stale Pages payload;
- 399 vs 387 vs 381 are legitimate different scopes: 399 Deep control-plane target, 387 publication-filtered Statistics scope in that old snapshot, 381 visible cards after excluding 6 analyzed_not_fit;
- no Fast/Dossier/Deep state, visual, workflow, deployment, ranking or Scheduled Task was changed by the diagnostic.

Decision:
- diagnostic complete and accepted;
- exact required next fix is the GitHub-owned full-visual stale-snapshot rebase race;
- generated visual must be bound to exact semantic/control-plane source blobs;
- if relevant source blobs change before rebase/push, stale generated JSON must not be persisted unchanged: rebuild on fresh main or fail closed;
- add focused regression reproducing old PASS 2 blob on a newer parent;
- physical ЧАТ 2 is complete, retired, and can be deleted.


## ACCEPTED — ЧАТ 2 — Atelier Deep without positive reason diagnostic

Task:
`WORKER_TASK_ATELIER_ESCHA_LOGY_DEEP_WITHOUT_POSITIVE_REASON_DIAGNOSTIC_01.md`

Report:
`reviews/worker_reports/atelier-escha-logy-deep-without-positive-reason-diagnostic-01.md`

Final status:
`needs_fix`

Director acceptance:
- diagnosis accepted;
- Atelier Escha & Logy (AppID 1152310) has a current authoritative Deep `analyzed_fit` result restored through PPD-012 historical semantic equivalence;
- the accepted Deep result contains three non-empty positive-evidence rows: synthesis/crafting development, six-character party/support tactical depth, and clear short-term assignment goals;
- PPD-010 preserved those positives exactly; the Deep result is not a zero-positive fit;
- positive evidence survives Deep persistence and exact provenance handoff into the semantic taste entry;
- the loss occurs in the shared fail-closed positive explanation mapper: none of Atelier's three sentence shapes matches a currently supported mapping rule;
- therefore `why_fit=[]` and the UI falls back to `Персональная причина пока не подготовлена`;
- the caution is visible because PPD-009 negative/caution findings are already stored as structured display-ready Russian text with exact Dossier evidence refs, so they use a different projection path;
- `МОЖНО БРАТЬ` remains mechanically valid because the authoritative strong Deep fit and commercial branch are separate from the user-facing positive prose mapper, and the caution has no separate penalty;
- this is the same broad defect class as the prior Jedi positive-projection issue but a different still-uncovered mapper-coverage gap, not a provenance regression;
- no Deep/Fast/Dossier, ranking, card, visual or Scheduled Task state was changed.

Decision:
- diagnostic accepted;
- a bounded follow-up implementation should extend the shared fail-closed positive explanation policy for these grounded evidence shapes while preserving exact Deep provenance and all semantic/ranking behavior;
- physical Atelier diagnostic CHAT 2 is complete and retired.


## ACCEPTED — ЧАТ 1 — KOF XV high priority without Deep diagnostic

Task:
`WORKER_TASK_KOF_XV_HIGH_PRIORITY_WITHOUT_DEEP_DIAGNOSTIC_01.md`

Report:
`reviews/worker_reports/kof-xv-high-priority-without-deep-diagnostic-01.md`

Final status:
`complete`

Director acceptance:
- diagnosis accepted against the deployed 391-item snapshot `d6d1b6a0ca15a243459b4007df6edaccfb78e39a`;
- THE KING OF FIGHTERS XV (AppID 1498570) was not unanalyzed: it had a completed current Fast/PASS 1 `analyzed_fit` result;
- Dossier was missing and Deep had not been attempted, so Deep correctly remained `waiting_for_dossier`;
- effective personalized source was Fast, not Deep or stale cache;
- Fast contributed a real personal score of 45/60 and the commercial/deal component contributed 23/40, total 68/100;
- in the default local feed, analyzed-fit cards are sorted by total score, so 68 points placed KOF XV second in that exact 391-item snapshot;
- canonical producer-owned urgency-aware `priority_rank` for the same game was 12, not 2;
- the large UI label `Приоритет: 2 из 391` actually represented local feed position, not canonical priority rank;
- `Показ №13` is only browser-local display history and does not affect score/order;
- there is no bonus for missing Deep or being unexplored;
- missing Deep carries no numeric penalty while a trustworthy current Fast fit/not-fit result is effective;
- no ranking defect was found; the defect is misleading UI wording/presentation;
- no production state, ranking, Fast/Dossier/Deep state, workflows, deployment or Scheduled Tasks were changed.

Decision:
- diagnostic accepted and complete;
- recommended bounded follow-up is UI-only: rename the large header to `Позиция в ленте: N из M` and optionally show canonical urgency-aware rank separately;
- physical ЧАТ 1 is complete, retired, and can be deleted.


## ACCEPTED — ЧАТ 1 — Progressive profile semantic identity stability fix

Task:
`WORKER_TASK_PROGRESSIVE_PROFILE_SEMANTIC_IDENTITY_STABILITY_FIX_01.md`

Report:
`reviews/worker_reports/progressive-profile-semantic-identity-stability-fix-01.md`

Final status:
`complete_ready_for_director_acceptance`

Director acceptance:
- PR #113 merged as `bf4061d3b46f53b3dfcf0fe2a6eee83e770e1896`;
- PR #114 merged as `32f3354d1e43647271e8f1aac8884cec4ec92f77`;
- PR #115 merged as `e864f882d74d26512d1430ab1632d7c93654f058`;
- PPD-012 separates semantic Taste-profile identity from exact immutable execution provenance;
- a provenance-only resolved-commit change no longer resets the Progressive semantic generation when profile bytes/content and other semantic bindings are unchanged;
- exact repository/path/commit/blob/content provenance remains strict for prepared work, run-start, result transport and audit;
- real profile/model/taste-semantics/candidate-context changes still invalidate as before;
- GitHub-owned historical semantic-equivalence proof restores accepted results without rewriting them, creating fake results, consuming semantic attempts or weakening fail-closed matching;
- all 30 completed PPD-010 migration results were proven semantically equivalent and restored as current authority;
- none of those 30 is re-emitted as ordinary Deep work;
- the two other durable non-migration Deep completions are handled by the same generic rule;
- Fast uses the same semantic/provenance split without inventing completions;
- PPD-010 remains complete 30/30 and its immutable history is unchanged;
- PPD-011 release-year compatibility remains intact;
- PR #115 additionally preserves exact Deep risk semantic binding and Dossier evidence refs through final visual projection;
- no Dossier/Fast/Deep semantic worker was manually run and no Scheduled Task setting was changed.

Current canonical Deep state:
- total scope 399;
- first-pass attempted 42;
- authoritative completed 32;
- fit 26;
- not-fit 6;
- incomplete/recovery 10;
- waiting for Dossier 344;
- ready/pending 13;
- remaining until all authoritative 367;
- migration complete 30/30;
- the 13 ready/pending items are genuine not-yet-current Deep work and contain none of the reconciled 30 migration targets.

Published result:
- Statistics/cards/ranking now consume current reconciled Deep authority instead of showing zero because of provenance-only profile commit churn;
- final publication/deploy validations succeeded;
- final Pages deploy run `36432075275` succeeded from `d6d1b6a0ca15a243459b4007df6edaccfb78e39a`.

Decision:
- implementation accepted and complete;
- keep current Dossier/Fast/Deep workers and Scheduled Task configuration unchanged;
- physical ЧАТ 1 is complete, retired, and can be deleted.


## ACCEPTED — ЧАТ 2 — Deep migration results not reflected on site diagnostic

Task:
`WORKER_TASK_DEEP_MIGRATION_RESULTS_NOT_REFLECTED_ON_SITE_DIAGNOSTIC_01.md`

Report:
`reviews/worker_reports/deep-migration-results-not-reflected-on-site-diagnostic-01.md`

Final status:
`needs_fix`

Director acceptance:
- diagnosis accepted;
- durable PASS 2 state retains the completed 30-game migration: 30 accepted completed, 26 fit, 4 not-fit, 0 incomplete;
- the deployed site zeros are not a Pages/browser/cache problem and are not Statistics-only;
- the first divergence occurs when durable Deep revisions are matched against the current exact semantic identity;
- all 30 migration results were created under semantic generation `4596...`, while current work moved to `f76f...`;
- the underlying taste profile blob/content did NOT change; only the profile provenance commit changed, producing a different profile pin and therefore a different global semantic generation;
- because exact current matching includes that pin/generation, all 30 valid migrated results became non-current immediately after the provenance-only refresh;
- consequently cards, ranking, risk/caution presentation and Deep counters all ignore those 30 migrated revisions;
- the same 30 games were re-emitted as ordinary current Deep work, which would cause unnecessary re-analysis if allowed to proceed;
- this is broader than the site statistics and is a semantic-identity stability defect;
- PR #111 from ЧАТ 1 is independent and does not repair this issue;
- no workers, migration state, visual state, Scheduled Tasks or ЧАТ 1 work were changed by the diagnostic.

Decision:
- diagnostic complete and accepted;
- next implementation must be contract-first and make Progressive profile semantic identity stable across byte-identical profile content while preserving immutable provenance/verification;
- physical ЧАТ 2 is complete, retired, and can be deleted.


## ACCEPTED — ЧАТ 1 — Dossier / Deep release-year identity compatibility fix

Task:
`WORKER_TASK_DOSSIER_DEEP_RELEASE_YEAR_IDENTITY_COMPATIBILITY_FIX_01.md`

Report:
`reviews/worker_reports/dossier-deep-release-year-identity-compatibility-fix-01.md`

Final status:
`complete_ready_for_director_acceptance`

Director acceptance:
- implementation PR #111 merged to `main` as `ebaa18ff406fb9c1744ed559990043570080b7b2`;
- closeout PR #112 merged as `765bbb609585fdd5535ea1ebdf86ee83ca75fab1`;
- PPD-011 and a shared Dossier/Deep identity compatibility contract now distinguish original/work release year from Steam/storefront release-date year;
- cross-kind year equality is no longer a hard compatibility gate;
- exact AppID, exact title/work identity, resolved identity, current evidence binding, freshness and exact-product provenance remain fail-closed;
- all eight known false rejects are repaired without rewriting their Dossier history;
- negative regressions preserve wrong-AppID, wrong-title/product, unresolved identity, stale/expired Dossier, incompatible binding and cross-product/edition protection;
- final current counters after recomputation: Dossier accepted 46, pending 353; ordinary Deep ready/pending 46, waiting 353;
- all eight repaired identities are now ordinary Deep eligible with zero semantic attempts consumed;
- legacy 30-game migration completed concurrently and was not changed by this task;
- Dossier remained independent; no backlog/manual semantic execution/Scheduled Task changes.

Decision:
- implementation accepted and complete;
- physical ЧАТ 1 is complete, retired, and can be deleted.


## ACCEPTED — ЧАТ 1 — Dossier / Deep ready count gap diagnostic

Task:
`WORKER_TASK_DOSSIER_DEEP_READY_COUNT_GAP_DIAGNOSTIC_01.md`

Report:
`reviews/worker_reports/dossier-deep-ready-count-gap-diagnostic-01.md`

Final status:
`needs_fix`

Director acceptance:
- diagnosis accepted at pinned `main@637b5e9cdda16f73e31aac05b09b99c88f9f5ce9`;
- Dossier 46 means 46 current/fresh reusable dossiers in the current 399-game scope;
- ordinary Deep 38 means 38 dossiers that additionally pass Deep's compatibility gate;
- the exact eight-game difference is not caused by the 30-game legacy migration;
- all eight have exact AppID/title/current binding and are fresh, but Deep rejects them as `dossier_wrong_release_year`;
- Dossier resolves the original/work release year while Deep compares against the current Steam queue release-date year, creating a false incompatibility for older titles re-released on Steam;
- exact discrepant AppIDs: 1170760, 1237950, 1237970, 1237980, 1238040, 1238060, 1238820, 13500;
- migration intersection with these eight is zero; concurrent migration progress did not change 46 or 38;
- this is a cross-stage contract-boundary defect, not missing Dossier work;
- no production state, backlog, Scheduled Task, Dossier, Deep, Fast, migration or recovery state was changed.

Decision:
- diagnostic complete and accepted;
- implementation requires a separate contract-first Dossier/Deep identity compatibility task;
- physical ЧАТ 1 is complete, retired, and can be deleted.


## ACCEPTED — ЧАТ 1 — Legacy Deep full reanalysis migration preparation

Task:
`WORKER_TASK_DEEP_LEGACY_FULL_REANALYSIS_WITH_PRESERVED_POSITIVES_01.md`

Report:
`reviews/worker_reports/deep-legacy-full-reanalysis-with-preserved-positives-01.md`

Final status:
`complete_ready_for_director_acceptance`

Director acceptance:
- implementation PR #109 `Add one-off legacy Deep full reanalysis migration` merged to `main` as `5219062702be4b9f07e075bfd704bc6d50caf90c`;
- closeout PR #110 merged as `f2966aaf43c92789e72f888599b7ce262956ae63`;
- canonical PPD-010 defines a finite one-off migration using the existing Progressive Deep Worker rather than normal first-pass/recovery semantics or a second scheduler;
- frozen migration scope contains exactly 30 current old-contract authoritative Deep results: 26 prior fit and 4 prior not-fit;
- accepted positive evidence / old not-fit baseline is preserved and reused; fresh positive research is forbidden for this migration;
- frozen current Dossier negative/mixed evidence is used for the new full judgment, and the new result may change fit/not-fit, fit level, confidence, taste factors, risk/caution state and ranking when supported;
- prior Deep revisions remain auditable; only an accepted completed migration revision becomes current authority;
- incomplete migration does not silently erase prior completed Deep truth;
- Dossier remains independent and may continue concurrently; later Dossier writes do not replace the frozen evidence inside an in-flight migration;
- normal Deep first-pass/recovery accounting remains separate;
- PR and post-merge PASS 2/backlog/pre-AI/visual/deploy checks all succeeded;
- no Scheduled Task setting was changed and no per-game semantic conclusion was manually authored by the worker chat.

Important execution state:
- the migration control path is complete and accepted;
- the 30 games themselves have NOT yet been re-evaluated;
- current migration accounting at acceptance: 30 pending / 0 submitted / 0 accepted;
- 38 ordinary Deep ready/pending items are kept separately from the finite migration while it is active;
- actual semantic reanalysis remains owned by the existing Progressive Deep Worker.

Decision:
- accept the implementation/control-path task as complete;
- do not claim migration completion until canonical accepted semantic results exist;
- physical ЧАТ 1 is complete and retired.


## ACCEPTED — ЧАТ 2 — Deep balanced negative assessment contract fix

Task:
`WORKER_TASK_DEEP_BALANCED_NEGATIVE_ASSESSMENT_CONTRACT_FIX_01.md`

Report:
`reviews/worker_reports/deep-balanced-negative-assessment-contract-fix-01.md`

Final status:
`complete_ready_for_director_acceptance`

Director acceptance:
- implementation PR #107 `Add balanced Deep negative assessment contract` merged to `main` as `54591936f1c31c9cf974a222296913def746e6d5`;
- closeout PR #108 merged as `ef18eb539a03d42a8a8f213e9e9829852e8c6a92`;
- new completed Deep results now explicitly evaluate negative/mixed Dossier evidence;
- the contract distinguishes confirmed personal risks, display-only cautions, evaluated-no-relevant-negative, unresolved negative assessment and historical legacy/not-evaluated;
- confirmed personal risks may affect score only through existing canonical risk codes/policy; cautions add no new penalty by themselves;
- historical old-contract Deep results remain valid but no longer falsely say that negatives were checked and none found;
- malformed/unbound negative findings remain fail-closed;
- no automatic replay/requeue/backfill of historical Deep results was introduced;
- no Deep/Dossier/Fast semantic worker was manually rerun, no backlog was processed, and Scheduled Tasks were unchanged;
- PR, post-merge PASS 2, backlog, full visual build and Pages deploy validations all succeeded;
- deployed Jedi card now truthfully shows the old-result compatibility state: `В старом Deep-разборе минусы отдельно не оценивались`, while preserving the two grounded positive reasons from ЧАТ 1 and unchanged ranking.

Decision:
- implementation accepted and complete;
- future naturally authorized Deep executions may populate the new balanced negative assessment;
- historical Deep results are intentionally not backfilled without a separately authorized future migration/reanalysis task.

Worker state:
- physical ЧАТ 2 is complete, retired, and can be deleted.


## ACCEPTED — ЧАТ 1 — Deep positive evidence card projection fix

Task:
`WORKER_TASK_DEEP_POSITIVE_EVIDENCE_CARD_PROJECTION_FIX_01.md`

Report:
`reviews/worker_reports/deep-positive-evidence-card-projection-fix-01.md`

Final status:
`complete_ready_for_director_acceptance`

Director acceptance:
- implementation PR #105 `Project authoritative Deep positives into card why-fit` merged to `main` as `21c3331eec471a18889de0264776216490bee7bf`;
- closeout PR #106 merged as `9e6f80e20eaa12a64c5d9c941038300746543703`;
- root cause was not Deep ingest or frontend loss: accepted Deep `positive_evidence` already reached the semantic entry, but the shared explanation mapper did not recognize the Jedi evidence and emitted empty `why_fit`;
- the fix adds grounded mappings for combat mastery and ability progression and binds every displayed Deep reason to the exact accepted Deep work/Dossier/authorization/state identity;
- stale/mismatched Deep evidence remains fail-closed; empty evidence remains empty; existing Fast/cache behavior remains unchanged;
- fit/ranking values were not changed;
- relevant PR validation, post-merge full visual build and Pages deploy succeeded;
- deployed Jedi card now has two grounded Russian `Почему может зайти` reasons with exact Deep provenance;
- Jedi ranking remains unchanged at rank 1, fit strong, total score 68.6, personal 43.6, purchase 25;
- no Deep/Dossier/Fast rerun, backlog processing, Scheduled Task change, negative-risk implementation or ranking-weight change was performed.

Decision:
- positive-evidence projection repair accepted and complete;
- the separate negative-assessment contract work remains exclusively in active ЧАТ 2.

Worker state:
- physical ЧАТ 1 is complete, retired, and can be deleted.


## ACCEPTED — ЧАТ 2 — Jedi Deep missing negative evidence diagnostic

Task:
`WORKER_TASK_JEDI_DEEP_MISSING_NEGATIVE_EVIDENCE_DIAGNOSTIC_01.md`

Report:
`reviews/worker_reports/jedi-deep-missing-negative-evidence-diagnostic-01.md`

Final status:
`needs_fix`

Director acceptance:
- diagnosis accepted;
- accepted Jedi Dossier does contain concrete mixed/negative material, including divisive backtracking/no-fast-travel friction and current EA-app launch/access friction;
- therefore the absence of negatives is not explained by an empty Dossier;
- the current successful Deep `analyzed_fit` contract/prompt allows positive evidence and taste factors but has no general field for a balanced negative/risk assessment;
- the exact accepted Jedi Deep result consequently contained no negative/risk field;
- ingest/state persistence faithfully preserved what Deep returned; no persistence loss was found;
- downstream PASS 2 projection then explicitly produces empty negative arrays, so visual/risk mapping has nothing grounded to show;
- two additional authoritative Deep fit games showed the same pattern, proving this is systematic for current `analyzed_fit`, not Jedi-specific;
- conclusion label accepted: `DEEP_PROMPT_OR_CONTRACT_OMISSION`;
- current card text `Подтверждённых персональных рисков не найдено` must not be interpreted as proof that the Dossier contained no drawbacks.

Decision:
- a separate contract-first implementation task is required;
- that future task must distinguish evaluated grounded negative findings from scoring risk and any allowed display-only caution;
- no implementation or production rerun was performed here.

Worker state:
- physical ЧАТ 2 is complete, retired, and can be deleted.


## ACCEPTED — ЧАТ 2 — Analysis last-write timestamps UI

Task:
`WORKER_TASK_ANALYSIS_LAST_WRITE_TIMESTAMPS_UI_01.md`

Report:
`reviews/worker_reports/analysis-last-write-timestamps-ui-01.md`

Final status:
`complete_ready_for_director_acceptance`

Director acceptance:
- PR #104 `Add Fast Dossier Deep last-write timestamps` merged to `main` as `132baf949178b7d57dd164c2ab12cd5d1d890082`;
- Statistics now receives producer-owned durable `Последняя запись` timestamps for Fast, Dossier and Deep;
- Fast uses latest exact-bound durable PASS 1 acceptance, Dossier uses latest current-snapshot accepted/failed canonical group transition, Deep uses latest exact-bound durable PASS 2 acceptance;
- page/build/deploy/Scheduled Task times and buffer-only candidates are not used as progress timestamps;
- browser is formatting-only and displays null as `ещё не было записей`;
- no scheduler, heartbeat, watchdog, queue, retry logic or semantic-stage behavior was added or changed;
- relevant regressions and post-merge validation passed;
- full visual build and Pages deploy succeeded;
- deployed artifact confirmed timestamps and unchanged stage counts/provenance;
- no Fast/Dossier/Deep backlog or Scheduled Task was manually processed/changed.

Decision:
- implementation accepted;
- observability feature is live;
- no further implementation work is required for this task.

Worker state:
- physical ЧАТ 2 is complete, retired, and can be deleted.


## ACCEPTED — ЧАТ 1 — Russian description publication blocker fix

Task:
`WORKER_TASK_RUSSIAN_DESCRIPTION_PUBLICATION_BLOCKER_FIX_01.md`

Report:
`reviews/worker_reports/russian-description-publication-blocker-fix-01.md`

Final status:
`complete_ready_for_director_acceptance`

Director acceptance:
- PR #103 `Fix Russian description fallback before translation` merged to `main` as `f950944b1e9e7ee4433e0ed90c4d262b6ac24c91`;
- root cause was an over-broad Russian quality classifier: bare `издани[ея]` matched the substring inside `Переиздание`, incorrectly rejecting a meaningful Russian remaster description for `game:1213210`;
- the repair made that classifier more precise and reused the existing official Steam exact-app Russian source before semantic translation when StoreBrowse is not already `good_ru`;
- the meaningful-Russian validation gate remains fail-closed and was not bypassed or weakened;
- focused regressions, PR validation and post-merge validation passed;
- the normal full visual build succeeded with `invalid_count=0`;
- Pages deploy run `36339924386` succeeded and artifact `10938334090` contains `game:1213210` as `ready_ru`;
- the deployed artifact also contains current non-zero Deep statistics: target 397, attempted/completed 29, fit 25, not-fit 4, waiting for Dossier 365, ready/pending 3;
- this proves the Russian-description blocker and the stale zero-Deep publication chain are repaired end to end;
- Dossier/Deep/Fast semantic backlogs and Scheduled Tasks were not changed.

Decision:
- implementation accepted;
- no further work is required for this publication blocker;
- ЧАТ 2 remains independently active on last-write timestamps.

Worker state:
- physical ЧАТ 1 is complete, retired, and can be deleted.


## ACCEPTED / BLOCKED — ЧАТ 1 — Deep visual authoritative binding fix

Task:
`WORKER_TASK_DEEP_VISUAL_AUTHORITATIVE_BINDING_FIX_01.md`

Report:
`reviews/worker_reports/deep-visual-authoritative-binding-fix-01.md`

Final status:
`blocked`

Director acceptance:
- PR #102 `Fix authoritative Deep visual binding` merged to `main` as `54eea6427ff3a5a03643507865d5a02442737831`;
- the original Deep publication defect is fixed: trustworthy current authoritative `progressive_pass2` is now recognized by the visual personalized-binding guard;
- stale/non-current Deep remains fail-closed and existing Fast/cache behavior remains preserved;
- focused and post-merge PASS 2 validations passed;
- post-merge full visual builds now pass the previously failing Deep-binding stage and reach `VISUAL_FINAL_BUILD=BUILT`;
- end-to-end publication remains blocked later by an independent Russian-description gate for `game:1213210` / `Command & Conquer™ Remastered Collection`, whose current description status is `needs_translation`;
- because that later gate fails, canonical visual persistence and Pages deploy are still skipped, so current non-zero Deep statistics are not yet published;
- Dossier was explicitly out of scope and was not investigated or changed.

Decision:
- original Deep visual-binding implementation accepted;
- a separate bounded follow-up is required for the Russian-description publication blocker before end-to-end site acceptance can complete.

Worker state:
- physical ЧАТ 1 is complete, retired, and can be deleted.


## ACCEPTED — ЧАТ 1 — Deep visual statistics staleness diagnostic

Task:
`WORKER_TASK_DEEP_VISUAL_STATISTICS_STALENESS_DIAGNOSTIC_01.md`

Report:
`reviews/worker_reports/deep-visual-statistics-staleness-diagnostic-01.md`

Final status:
`needs_fix`

Director acceptance:
- diagnosis accepted; the browser is not the primary cause of stale Deep counters;
- canonical Deep had already advanced to 27 authoritative completions at the worker's pinned snapshot while canonical visual and deployed Pages still showed zero;
- PASS 2 ingest correctly triggers the existing visual rebuild and PASS 2 provenance mismatch correctly requests a fresh full build;
- the full visual builder reads and projects current Deep state correctly;
- publication fails later in `scripts/grounded_negative_visual.py::apply_to_document()` because its current personalized-binding guard recognizes compatible cache/Fast but omits trustworthy authoritative `progressive_pass2`;
- the first post-Deep build and later builds fail with `personalized card binding is not current/INCLUDE`, so a new visual is never persisted/deployed;
- exact bounded repair is required in the GitHub-owned visual producer guard plus focused regression and successful full visual build/deploy;
- no implementation was performed by this diagnostic worker.

Decision:
- diagnosis accepted;
- a separate IMPLEMENT task is required before the site can publish current Deep statistics.

Worker state:
- physical ЧАТ 1 is complete, retired, and can be deleted.


## ACCEPTED — ЧАТ 1 — Deep parallel frozen start authority fix

Task:
`WORKER_TASK_PROGRESSIVE_DEEP_PARALLEL_FROZEN_START_AUTHORITY_FIX_01.md`

Report:
`reviews/worker_reports/progressive-deep-parallel-frozen-start-authority-fix-01.md`

Final status:
`complete_ready_for_director_acceptance`

Director acceptance:
- PR #101 `Fix Deep frozen start authority under parallel Dossier writes` merged to `main` as `544c0400b3290f945d1de5464d8dfa9f4faf2aa0`;
- Deep start no longer depends on the entire repository head remaining unchanged between observation and durable marker creation;
- GitHub now selects the exact frozen Deep invocation authority from the actual V2 marker parent and confirms the exact PASS 2 contract/work bindings from that authority;
- legitimate concurrent Dossier or unrelated GitHub writes no longer cancel a valid frozen Deep invocation merely because `main` advanced;
- Dossier/profile/work/recovery changes after the frozen invocation boundary belong to a later Deep invocation and are not substituted into the current one;
- stale, forged, mismatched, arbitrary historical, missing-confirmation and rejected-confirmation cases remain fail-closed;
- GitHub remains the Deep control-plane authority; no scheduler, queue, retry daemon, backlog manager or per-item mutable reread was introduced;
- Scheduled Task configuration was not changed and no production Deep backlog was manually processed for validation;
- PR-head validations passed;
- post-merge validations passed: PASS 2 core run `36334678553`, backlog dispositions run `36334678558`, execution ownership run `36334678675`.

Decision:
- implementation accepted;
- Dossier and Deep are now architecturally allowed to progress independently in parallel without whole-`main` movement invalidating an already frozen valid Deep invocation;
- no additional implementation task is required for this defect.

Worker state:
- physical ЧАТ 1 is complete, retired, and can be deleted.


## ACCEPTED — ЧАТ 2 — Dossier visual progress refresh fix

Task:
`WORKER_TASK_DOSSIER_VISUAL_PROGRESS_REFRESH_FIX_01.md`

Report:
`reviews/worker_reports/dossier-visual-progress-refresh-fix-01.md`

Final status:
`complete_ready_for_director_acceptance`

Director acceptance:
- PR #100 merged to `main` as `2ca0d40d65b13cf02dbc684699d95135f1813bbb`;
- root cause had two parts: canonical Dossier ingest did not activate the existing visual rebuild path, and the published visual had no exact Dossier-work provenance binding;
- the existing GitHub-owned visual workflow now reacts to successful Dossier ingest; no new scheduler, queue, retry loop or Scheduled Task was added;
- the visual production contract now binds the exact canonical Dossier work-manifest blob so stale Dossier counters cannot pass compatibility solely because other Progressive state is unchanged;
- browser/frontend remains read-only and no Dossier semantic/recovery rule was changed;
- focused Progressive validation passed on PR head;
- post-merge full visual build and Pages deploy succeeded;
- deployed artifact contained current canonical Dossier statistics: total 418, accepted 6, pending 412, failed/recovery 0;
- subsequent commercial-only refresh preserved the corrected Dossier statistics and provenance;
- no manual Fast/Dossier/Deep semantic production or Scheduled Task change was used for validation.

Decision:
- implementation accepted;
- repository-owned Dossier -> visual statistics propagation is repaired end to end;
- no additional implementation task is required for this defect;
- an already-open browser may require an ordinary refresh to load the newly deployed artifact.

Worker state:
- physical ЧАТ 2 is complete, retired, and can be deleted.


## ACCEPTED — ЧАТ 1 — stale Dossier snapshot reconciliation

Task:
`WORKER_TASK_TASTE_DOSSIER_STALE_SNAPSHOT_RECONCILIATION_01.md`

Report:
`reviews/worker_reports/taste-dossier-stale-snapshot-reconciliation-01.md`

Final status:
`complete`

Director acceptance:
- conclusion `NO_EXPLICIT_RECONCILIATION_REQUIRED` accepted;
- current Dossier authority is fully bound to snapshot `81e44a924e2df85dcd3acab12954c12a5b2a04ab42f09405460a53d42ea241ea`;
- current progress had advanced to 2 accepted groups / 6 accepted dossiers, 0 failed, next pending sequence 3 at the worker's final consistent read;
- obsolete snapshot `b98f869...` is absent from current progress/index/recovery authority;
- its old candidate is isolated only in GitHub-owned stale quarantine and cannot enter current recovery because recovery is fail-closed to the current manifest snapshot;
- no deletion, rewrite, rerun, recovery, reconciliation or cleanup of old `g000001` is required;
- normal current-snapshot Dossier production may continue.

Worker state:
- physical ЧАТ 1 is complete, retired, and can be deleted.


## ACCEPTED — ЧАТ 2 — GitHub-derived Dossier dates + ingest atomicity fix

Task:
`WORKER_TASK_TASTE_DOSSIER_GITHUB_DATE_DERIVATION_AND_INGEST_ATOMICITY_FIX_01.md`

Report:
`reviews/worker_reports/taste-dossier-github-date-derivation-and-ingest-atomicity-fix-01.md`

Final status:
`complete_ready_for_director_acceptance`

Director acceptance:
- PR #99 `Derive Dossier dates in GitHub and make ingest staging atomic` merged to `main` as `5a296a98b256ea32ea1e0eb6e7d05b64ebefffc3`;
- semantic worker now supplies factual publication dates/null and no longer owns recent/older classification;
- GitHub deterministically derives recent/older/unknown under the unchanged 365-day rule;
- unknown dates cannot satisfy recent-current-state requirements merely because a page is currently reachable;
- temporal qualification uses the dates of the actual supporting feedback records rather than a guessed parent-page freshness label;
- current binding is active with revision `github-derived-temporal-classification-2026-09-27`;
- failed-group audit/quarantine staging is now handled independently from optional `data/control`;
- staging errors are no longer broadly suppressed;
- a clean-worktree assertion runs after the canonical commit and before rebase/push and prints exact leftovers on failure;
- DATE-01..DATE-10 and the temporary-Git staging regression passed;
- full buffered Dossier validation run `36312723478`, Progressive PASS 2 core run `36312723454`, and backlog disposition run `36312723552` all succeeded;
- PR #99 changed only source/contracts/tests/docs/workflow/report; no production Dossier/cache/audit/quarantine data files were part of the implementation PR;
- no Scheduled Task action, Tiny Snow rerun, g000001 recovery/reconciliation, Deep recovery or manual backlog processing was performed.

Decision:
- implementation accepted;
- GitHub-owned date derivation and atomic failed-group staging are canonical;
- stale production g000001 remains a separate post-acceptance reconciliation/recovery decision.

Worker state:
- physical ЧАТ 2 used for this implementation is retired and can be deleted.

## ACCEPTED — ЧАТ 1 — Dossier production failure diagnostic

Task:
`WORKER_TASK_TASTE_DOSSIER_PRODUCTION_FAILURE_DIAGNOSTIC_01.md`

Report:
`reviews/worker_reports/taste-dossier-production-failure-diagnostic-01.md`

Final status:
`complete_root_cause_proven`

Director acceptance:
- freshness failure is real and independently reproduced: Tiny Snow contains old dated feedback under a parent source marked recent, and also contains an older source incorrectly marked as current-state evidence;
- the 365-day rule and strict validator were already correct; the defect is that the Scheduled Dossier publication path does not machine-run the canonical validator before the immutable create-only candidate is written;
- the safe future direction is a machine-enforced pre-create validation barrier reusing the canonical buffered/prepublication validator rather than relying on prompt memory or duplicating date logic;
- the Git publication failure is separately proven: the workflow command `git add -A -- data/control data/quarantine data/audit 2>/dev/null || true` fails as a whole when optional `data/control` is absent, silently leaving intended audit/quarantine changes unstaged;
- exact leftover paths were reproduced: `data/audit/taste_steam_review_dossier_group_failures.jsonl` and the deterministic failed-group quarantine artifact under `data/quarantine/taste_steam_review_dossier_inbox/failed_group/...`;
- those leftovers are produced by the failed-group drain/classification step; the tracked audit modification alone is sufficient to make rebase fail;
- no concurrent movement of main is required to reproduce the dirty-worktree failure;
- the two defects are independent and sequential: invalid candidate -> correct local failed classification -> separate Git staging defect prevents that failed state from reaching main;
- the current main can therefore remain stale/pending even though the failed run had already classified group 1 as failed locally;
- diagnostic changed no source/runtime/workflow/contract/production state; only the durable report was committed.

Decision:
- root-cause diagnostic accepted;
- do not recover or rerun group 1 yet;
- any implementation must be separately authorized and should address both defects with focused regressions.

Worker state:
- physical ЧАТ 1 used for this diagnostic is retired and can be deleted.

## ACCEPTED — ЧАТ 2 — Pragmatic Dossier evidence model fix

Task:
`WORKER_TASK_TASTE_DOSSIER_PRAGMATIC_EVIDENCE_MODEL_FIX_01.md`

Report:
`reviews/worker_reports/taste-dossier-pragmatic-evidence-model-fix-01.md`

Final status:
`complete_ready_for_director_acceptance`

Director acceptance:
- authoritative implementation is PR #98 / `worker/taste-dossier-pragmatic-evidence-01`; superseded PR #97 was closed unmerged;
- PR #98 merged to `main` as `d3b0e40256b31b5444fe7c5ddd8ced49c078b81c`;
- final PR head `43e76b553c4e6ca46a6f9f4e871e7ff758b5cadf` passed full buffered Dossier validation run #184 / `36212911900`;
- PRAG-01..PRAG-15 all passed, including Tiny Snow / appid 1002560 search-result Russian evidence without per-item locator and simulated 436 follow-up open failure;
- exact-product/AppID/release/DLC/remake identity remains strict;
- raw review/search-result text, quotes and author/profile identity remain forbidden in persistence;
- stable item locators remain preferred auditability but are no longer evidence-validity gates;
- exact-product `inspected_collection_item` and `search_result_observation` are valid acquisition modes when concrete player feedback was actually observed;
- Russian `found_and_used` now depends on usable observed Russian/mixed player feedback, not permanent item identity;
- exact per-review identity/counting is no longer a completion or recurrence threshold; recurrence remains qualitative/evidence-grounded;
- TASTE-012 temporal completeness, TASTE-014 semantic/adaptive boundedness and TASTE-015 downstream-ready neutral coverage remain strict;
- post-merge `Build pre-AI deterministic payload` run #203 / `36212950419`, execution ownership run #207 / `36212950383`, and backlog disposition run #1228 / `36212950417` all succeeded;
- normal GitHub-owned projection activation produced binding revision `pragmatic-observed-feedback-2026-09-26` for both current work and worker index;
- no Scheduled Task mutation, manual Tiny Snow recovery, Dossier recovery, Deep recovery or manual backlog replay was performed by the implementation worker.

Decision:
- implementation accepted;
- new pragmatic evidence model is canonical;
- subsequent normal Dossier production should use the activated binding;
- any later production group result is evaluated independently from this implementation acceptance.

Worker state:
- physical ЧАТ 2 used for the final continuation is retired and can be deleted.

## ACCEPTED — ЧАТ 1 — Dossier purpose + coverage sufficiency fix

Task:
`WORKER_TASK_TASTE_DOSSIER_PURPOSE_AND_COVERAGE_SUFFICIENCY_FIX_01.md`

Report:
`reviews/worker_reports/taste-dossier-purpose-and-coverage-sufficiency-fix-01.md`

Final status:
`complete_ready_for_director_acceptance`

Director acceptance:
- Dossier now explicitly exists to prepare a neutral, sufficiently complete evidence package for downstream personalized Deep analysis while remaining itself profile-agnostic;
- completeness/downstream usefulness now outrank throughput, ordinary latency and minimizing tool calls;
- `research_state:sufficient / stop_reason:evidence_stable` now requires a structured neutral coverage attestation instead of merely finding one valid fact;
- 12 canonical neutral game-experience dimensions are classified as covered, not material/not applicable, exhausted unavailable, or materially unresolved;
- any `materially_unresolved` dimension makes a sufficient/stable persisted Dossier invalid;
- narrow-topic evidence such as localization-only, generic social enjoyment, one isolated mechanic/complaint or aggregate sentiment cannot close research while broader material exact-product feedback remains reasonably discoverable;
- compact decisive Dossiers remain valid; no minimum count of reviews, sources, searches, pages, observations or covered dimensions was introduced;
- balanced investigation requires meaningful strengths and weaknesses/trade-offs without fabricating artificial symmetry;
- strict validator now enforces the coverage attestation and central-experience closure;
- COV-01..COV-15 passed in buffered Dossier validation run `36058048358`;
- PR #96 merged as `d8061c470cff903fc13ca7f4f5038e95ff232bee`;
- post-merge pre-AI run `36058130032` succeeded and current Dossier work/index are bound to revision `purpose-coverage-sufficiency-2026-09-25`;
- no Scheduled Task action, Dossier recovery, Deep recovery or manual production semantic rerun occurred.

Decision:
- implementation accepted;
- future Dossiers must satisfy the new semantic coverage gate before Deep receives them;
- historical thin Dossiers/Deep outcomes remain untouched until normal GitHub-owned refresh/recovery makes them eligible.

Worker state:
- physical ЧАТ 1 used for this implementation is retired and can be deleted.

## ACCEPTED — ЧАТ 2 — Deep insufficient-evidence diagnostic

Task:
`WORKER_TASK_PROGRESSIVE_DEEP_INSUFFICIENT_EVIDENCE_DIAGNOSTIC_01.md`

Report:
`reviews/worker_reports/progressive-deep-insufficient-evidence-diagnostic-01.md`

Final status:
`complete_root_cause_proven`

Director acceptance:
- dominant root cause is `DOSSIER_TOO_THIN`;
- all 8 sampled current `analysis_incomplete / insufficient_evidence` outcomes are justified when reviewed closed-book against only their exact pinned profile, candidate context and accepted Dossier;
- all 8 incomplete Dossiers are `overall_strength=limited`, contain only 1–2 observations, and several cover only a narrow/non-decision-ready topic;
- bounded current-public-evidence checks found additional exact-product, decision-relevant player evidence readily discoverable for all 8 sampled incomplete games;
- all 4 successful Deep controls are `analyzed_not_fit` and cross the final threshold because their compact Dossiers contain direct high-weight profile conflicts, proving Deep does not mechanically require multi-source or high-volume evidence;
- no current semantic-input/profile/Dossier/run-start binding defect was found in the fixed sample;
- one Trepang2 `terminal_execution_failure` is separate technical noise, not the dominant semantic pattern;
- fit/not-fit contract asymmetry exists structurally, but this sample does not prove Deep is materially over-conservative;
- the Dossier defect is specifically premature `research_state=sufficient / stop_reason=evidence_stable` on sparse material play coverage, not the absence of a fixed numeric quota;
- no PASS 2/Dossier/recovery/Scheduled Task/runtime change or semantic retry was performed by the diagnostic.

Decision:
- diagnostic accepted;
- do not weaken Deep thresholds yet;
- next implementation should be a bounded Dossier adaptive-sufficiency/stop-rule repair that preserves compact decisive dossiers while preventing narrow sparse evidence from being called `evidence_stable`;
- do not authorize recovery solely from this diagnostic; recovery remains GitHub-owned after an approved implementation/change in evidence.

Worker state:
- physical ЧАТ 2 used for this diagnostic is retired and can be deleted.

## ACCEPTED — ЧАТ 1 — Deep deferred run-start confirmation

Task:
`WORKER_TASK_PROGRESSIVE_DEEP_DEFERRED_RUN_START_CONFIRMATION_01.md`

Report:
`reviews/worker_reports/progressive-deep-deferred-run-start-confirmation-01.md`

Final status:
`complete_ready_for_director_acceptance`

Director acceptance:
- PASS 2 contract is now v8 and permits provisional semantic computation after marker creation, before GitHub confirmation;
- no Deep result or terminal execution receipt may be serialized/published before the exact GitHub-owned confirmation receipt is durably `confirmed`;
- confirmed authority must equal the exact `observed_main_commit` used for provisional semantics; rejected/inconsistent confirmation discards provisional work with zero attempt;
- missing receipt is handled only by a bounded three-read / ~15-second maximum wait after the first outcome becomes ready, with no unbounded polling or retry owner;
- after one confirmed receipt, later frozen siblings still traverse without waiting for sibling ingest or mutable manifest advancement;
- ingest was tightened so a claimed run-start artifact cannot fall back to current-work authority when exact receipt/lineage proof fails;
- PASS 2 core validation run `36032288111` succeeded on head `84dc3574a6a8deef8b38a738db28036bd40f1d14`;
- execution ownership validation run `36031531931` succeeded;
- current `main` contains the worker closeout at `ad984aa4b7c105b88102a31ab4fa957f9a61d30e`;
- no Scheduled Task action and no manual Deep backlog processing occurred.

Decision:
- implementation accepted;
- the run-start liveness defect is repaired without removing the anti-race publication guard;
- next meaningful proof is a normal/user-triggered Progressive Deep Worker run under the new v8 prompt.

Worker state:
- physical ЧАТ 1 used for this implementation is retired and can be deleted.

## ACCEPTED — ЧАТ 1 — Progressive Fast controlled shadow replay

Task:
`WORKER_TASK_PROGRESSIVE_FAST_CONTROLLED_SHADOW_REPLAY_01.md`

Report:
`reviews/worker_reports/progressive-fast-controlled-shadow-replay-01.md`

Final status:
`complete_ready_for_director_review`

Director acceptance:
- replay used immutable historical authority `a1fe53af3e77c21e8fd4de61da6324c11c9c575a`, historical Fast prompt blob `03b0cba057f7b8205e5b2232f578b32369151700`, work blob `f3dd4b1d756becc77eb0770c580afcd3aa63a775`, semantic generation `b33cc4416860bd15a37f530c9daef8fb7755ae440929f93aa915d5363e31c490` and profile pin `cf4a4ecf03e72d0d77c85c5e101ce4e37ab36b8547d1bcc1deada780a8df2a6c`;
- production Fast/Deep/Dossier state and Scheduled Tasks were not modified by the replay; task-owned writes are isolated diagnostic artifacts plus the durable report;
- the replay processed 12 historical frozen items and crossed the critical 5 -> 6 boundary successfully;
- Borderlands 3 explicitly recorded `continue_next_item`, item 6 The Bureau: XCOM Declassified was then completed, and later items also continued;
- classification `STOP_AT_FIVE_NOT_REPRODUCED` is accepted as behavioral replay evidence;
- this does NOT establish the historical Scheduled Task stop reason; exact timeout/runtime/tool/platform/voluntary-stop mechanism remains unknown without the original invocation trace;
- RV There Yet?, Nimbatus and Borderlands 3 reached normal Fast conclusions after lightweight exact-product evidence; the replay therefore strengthens the finding that genuine Fast-level evidence absence did not explain their historical `insufficient_evidence`;
- Uncanny Tales also did not require `insufficient_evidence`, but replay and the independent semantic review reached opposite provisional directions from different lightweight evidence: replay `fit`, independent review `not_fit`;
- that Uncanny disagreement is accepted as an important additional diagnosis: evidence selection/sufficiency is underconstrained, so a future fix must not merely lower the confidence threshold or globally suppress `insufficient_evidence`;
- next design must define a lightweight profile-risk coverage gate: before Fast declares fit/not-fit, it must check material candidate-specific positive and negative dimensions relevant to the pinned profile, while remaining substantially lighter than Deep;
- the exact historical mechanism behind the original four `insufficient_evidence` results remains unresolved among retrieval-not-attempted, retrieval failure/weaker results, retrieved-but-not-used evidence, overly conservative threshold, and underconstrained evidence selection;
- the replay also exposed that the previously accepted five-item diagnostic report contains stale historical authority identifiers inconsistent with immutable Git; its high-level no-five-quota conclusion remains valid, but those documentary identifiers require a separate docs-only correction if we want the durable record fully clean;
- Director reread the replay report from fresh `main` at head `e89bca51ebc46fb1f578398a793a6a1328bad071`, report blob `7fbfaf058c756544bed8b8634607b60ec7162ab0`.

Decision:
- controlled shadow replay accepted;
- do not implement a five-item quota fix;
- do not fix Fast by simply lowering the decision threshold;
- any implementation should first define the precise lightweight evidence-selection / profile-risk sufficiency rule and future observability needed to distinguish retrieval failure from semantic refusal.

Worker state:
- physical ЧАТ 1 is retired for independent future work;
- this replay chat can be deleted.

## ACCEPTED — ЧАТ 2 — Fast insufficient-evidence semantic review

Task:
`WORKER_TASK_PROGRESSIVE_FAST_INSUFFICIENT_EVIDENCE_REVIEW_01.md`

Report:
`reviews/worker_reports/progressive-fast-insufficient-evidence-review-01.md`

Final status:
`complete_ready_for_director_review`

Director acceptance:
- review used the exact historical Fast work identity and exact pinned Taste profile for the four intended games;
- RV There Yet?, Uncanny Tales: Cold Road, Nimbatus - The Space Drone Constructor and Borderlands 3 were all originally `analysis_incomplete / insufficient_evidence`;
- for all four, lightweight exact-product evidence was reasonably available and sufficient under Fast standards for a provisional fit/not-fit conclusion;
- overall classification accepted: `FAST_TOO_CONSERVATIVE_PATTERN_CONFIRMED`;
- the confirmed defect is at the semantic decision/outcome layer: Fast applied a stricter evidence threshold than its own lightweight coverage-first contract required;
- exact mechanism remains unproven: repository evidence does not distinguish skipped retrieval, failed retrieval, retrieved-but-not-used evidence, or an overly high confidence threshold;
- current web evidence was used only to judge reasonable Fast-level sufficiency, not to claim exact historical search results at 10:02Z;
- no canonical Fast results were replaced, no attempts were reset, no retry/recovery was authorized, no production worker or Scheduled Task was changed.

Decision:
- semantic quality review accepted;
- do not implement a fix yet until the actual Scheduled Task execution evidence is inspected for the mechanism.

Worker state:
- physical ЧАТ 2 is retired for independent future work;
- this worker chat can be deleted.

## ACCEPTED — ЧАТ 1 — Progressive Fast five-item stop diagnostic

Task:
`WORKER_TASK_PROGRESSIVE_FAST_FIVE_ITEM_STOP_DIAGNOSTIC_01.md`

Report:
`reviews/worker_reports/progressive-fast-five-item-stop-diagnostic-01.md`

Final status:
`needs_external_invocation_evidence`

Final classification:
`NOT_PROVABLE_FROM_REPOSITORY_EVIDENCE`

Director acceptance:
- immutable Git proves the real five-item sequence was BOKURA, RV There Yet?, Uncanny Tales: Cold Road, Nimbatus - The Space Drone Constructor, Borderlands 3;
- FACT-01 correction is complete and the report no longer misidentifies items 2/3;
- there is no canonical/config/code/current-bootstrap five-item quota;
- the invocation-side rules explicitly allowed continuing beyond five while runtime/tool budget safely permitted;
- item 6 was The Bureau: XCOM Declassified and remained current, valid and unsubmitted immediately after item 5;
- no GitHub ingest/state/profile/pin/path collision blocked item 6 before it could run;
- BOKURA produced fit and the next four produced analysis_incomplete; those per-item outcomes were not valid whole-invocation stop reasons;
- repository evidence does not prove runtime/tool budget exhaustion, timeout, platform interruption, tool/API error, context/token limit, or an unjustified voluntary stop;
- therefore the exact stop cause cannot be classified more strongly without the actual Scheduled Task execution record;
- no production worker, source, prompt, contract, state or Scheduled Task was modified by this diagnostic;
- Director reread the corrected report from fresh `main` at head `ba8f1af739330725853556fe195f7408a775b42b`, report blob `2cfeb088ac2f6949ac66353506bc6935045c9a16`.

Decision:
- diagnostic accepted;
- do not implement a five-item-limit fix because no such canonical limit was found;
- if exact root cause is still needed, inspect the actual Scheduled Task execution record after Borderlands 3.

Worker state:
- physical ЧАТ 1 is retired for independent future work;
- this worker chat can be deleted.

## ACCEPTED — ЧАТ 1 — Progressive async traversal + Deep invalid transport fix

Task:
`WORKER_TASK_PROGRESSIVE_ASYNC_TRAVERSAL_AND_DEEP_INVALID_TRANSPORT_FIX_01.md`

Report:
`reviews/worker_reports/progressive-async-traversal-and-deep-invalid-transport-fix-01.md`

Final status:
`complete_ready_for_director_acceptance`

Director acceptance:
- Fast/PASS 1 now freezes one invocation-start manifest/profile pin and traverses its already-predeclared ordered items without waiting for prior sibling GitHub ingest or manifest advancement;
- an exact existing Fast submission path means only “already submitted, do not recreate”, never canonical acceptance or attempt consumption;
- Deep/PASS 2 now establishes one GitHub-confirmed invocation-start authority before semantic execution, freezes the work/Dossier/recovery/profile view once, and performs no mutable-current rereads between games;
- later profile/Dossier/recovery/work changes apply only to the next Deep invocation and do not invalidate the current confirmed run;
- DRG-01 is closed: the worker's own timestamp is not authority; a create-only run-start marker is confirmed by the existing GitHub PASS 2 ingest path, and the actual marker commit parent/time define the trusted run-start authority;
- forged-time regression proves an older superseded authority A cannot be accepted even when a transport claims an earlier `run_started_at_utc`;
- GitHub ingest requires the confirmed start receipt to predate result transport and re-proves marker/parent/time lineage before accepting a Deep result;
- invalid authorized Deep result/receipt with zero-attempt rejection now preserves the rejection reason, removes the bad active candidate, consumes no semantic attempt, and leaves any later resubmission decision to a later GitHub-confirmed invocation;
- no raw rejected-payload archive and no new rejected-payload fingerprint/hash field were added;
- same deterministic Deep path reuse after GitHub-owned invalid cleanup is covered by regression;
- Dossier progression/evidence behavior and Fast/Deep stage independence were not changed;
- no Scheduled Task configuration/action and no manual semantic backlog processing occurred;
- relevant PR and fresh-main gates were green, including Progressive PASS 2 core, execution ownership, deterministic pre-AI build, daily visual build, and buffered Dossier runtime validation;
- unrelated SteamDB true-miss validation failure remains outside this task and was not modified;
- Director independently reread the final report from fresh `main` at head `b344bbd11bbdad387dda9764892a8fdf69b29dcc`, report blob `7eb5ab481f6f385293a671de1aaf6a986c7e5f57`.

Decision:
- task accepted;
- no further source change is required for the approved Fast/Deep traversal and invalid-transport behavior;
- normal Scheduled Fast/Dossier/Deep production may continue under the updated canonical contracts.

Worker state:
- physical ЧАТ 1 is retired for independent future work;
- this worker chat can be deleted.

## ACCEPTED — ЧАТ 1 — Progressive runtime rule rationale consistency audit

Task:
`WORKER_TASK_PROGRESSIVE_RUNTIME_RULE_RATIONALE_CONSISTENCY_AUDIT_01.md`

Report:
`reviews/worker_reports/progressive-runtime-rule-rationale-consistency-audit-01.md`

Final status:
`complete_ready_for_director_review`

Director acceptance:
- audit traced suspicious Fast / Dossier / Deep runtime rules back to their original rationale rather than treating throughput cost alone as a defect;
- confirmed PASS 1 per-item reload/take-current-next was strengthened by pinned-profile fix commit `4e9b2f84...` and is a regression against PPD-002 independent multi-item progress;
- confirmed Fast can traverse later already-predeclared immutable items without waiting for prior sibling GitHub ingest;
- on later Fast invocation, an exact current-manifest create-only path may serve only as a transport-progress marker (“already submitted, do not recreate”), never as canonical acceptance/attempt state;
- confirmed Deep sibling traversal also must not wait for prior sibling ingest, but per-item current authorization, Dossier SHA/binding/expiry, profile pin and recovery authorization checks remain required;
- confirmed Dossier normal buffered progression already does not wait for canonical ingest; its later-invocation occupied-pending collision stop is intentional under the accepted GitHub classification/coalescing architecture and is not a current bug;
- confirmed no hidden current Fast->Deep / Deep->Fast global completion gate remains;
- confirmed immutable profile pin, Git-history pre-semantic authority, Fast one-shot semantics, Deep Dossier liveness, Deep explicit recovery authorization, shared canonical writer serialization and Dossier failed-group quarantine remain necessary safeguards;
- identified one unresolved Deep policy defect: malformed/invalid exact current result/receipt can consume no attempt while leaving its deterministic create-only path occupied, which can strand that exact identity;
- SAFE_BOUNDED_FIXES: SBF-01 Fast asynchronous traversal/transport-marker semantics; SBF-02 Deep reload clarification as liveness-only with no sibling-ingest wait;
- DISCUSSION_REQUIRED: DR-01 Deep invalid-no-attempt transport disposition;
- no code, contracts, prompts, workflows, state, scheduler or production semantic execution was changed by the audit;
- Director independently reread the current final report from fresh `main` at head `f8dd0c0329440a9c41aba4248daaa47049349cfb`, report blob `bd5b2d5ecb707ce3333d726557b9e12db7f6003d`.

Decision:
- audit accepted;
- no implementation is authorized yet;
- discuss DR-01 with the user, then issue one coordinated IMPLEMENT task for SBF-01/SBF-02 plus the approved DR-01 policy.

Worker state:
- physical ЧАТ 1 is retired for independent future work;
- this worker chat can be deleted.

## ACCEPTED — ЧАТ 1 — Progressive pinned live-profile handoff fix

Task:
`WORKER_TASK_PROGRESSIVE_PINNED_LIVE_PROFILE_HANDOFF_FIX_01.md`

Report:
`reviews/worker_reports/progressive-pinned-live-profile-handoff-fix-01.md`

Final status:
`complete_ready_for_director_acceptance`

Director acceptance:
- canonical profile authority remains `kentrap2011-hub/stopgame-ratings-data:gaming_taste_live.json`;
- Progressive Fast and Deep now receive/read an exact GitHub-pinned immutable profile reference/content rather than only profile hashes;
- the pin contains exact immutable commit/blob/content identity and is part of semantic generation/work/result validation;
- Fast and Deep worker contracts require reading/verifying that exact pinned profile and forbid switching to mutable/latest profile or chat memory;
- profile updates before pin are handled by the bounded existing freeze rule;
- profile updates after pin do not mutate or invalidate already pinned/in-flight work merely because live `main` advances;
- newly prepared work after a profile update uses the newer profile;
- no mixed-profile or arbitrary unpinned historical result can pass validation;
- GitHub performs deterministic fetch/freeze/hash/binding only; no semantic profile summarizer/AI stage was introduced;
- Fast/Deep fit thresholds and Dossier evidence semantics were not weakened;
- existing Fast/Deep state was not manually reset; old state becomes non-current under the new pin-aware semantic identity through normal generation logic;
- no Scheduled Task action, manual recovery authorization, or manual Fast/Dossier/Deep production run occurred;
- PIN-01..20 accepted;
- validation workflows reported green, including pin-aware pre-AI rebuild and PASS 2 core validation;
- Director independently reread the current final report from fresh `main` at head `ae6a3083f7ba13734a7baf4ed7a1ead0065f00bd`, report blob `1b8bbc9d9b7b05ad610d308b8f3c7c102b1d8c52`.

Decision:
- task accepted;
- the primary semantic-input handoff defect is repaired;
- actual fit/not-fit quality must now be judged from later naturally scheduled Fast/Deep results, not from this implementation task.

Worker state:
- physical ЧАТ 1 is retired for independent future work;
- this worker chat can be deleted.

## ACCEPTED — ЧАТ 1 — Stage indicator completion + Statistics copy fix

Task:
`WORKER_TASK_PROGRESSIVE_SITE_STAGE_INDICATOR_COMPLETION_STATS_COPY_FIX_01.md`

Report:
`reviews/worker_reports/progressive-site-stage-indicator-completion-stats-copy-fix-01.md`

Final status:
`complete_ready_for_director_acceptance`

Director acceptance:
- exactly three visible stage icons remain;
- Fast is lit only for exact completed fit/not-fit;
- Dossier is lit only when canonically accepted;
- Deep is lit only for exact completed fit/not-fit;
- incomplete/error/pending/recovery/unknown states remain visually dim;
- user-facing Statistics no longer exposes `authoritative`, `Fast-scope`, `Dossier-scope` or `Deep-покрытие`;
- Fast `Обработано` is explained as completed fit + completed not-fit + no-conclusion + errors;
- Dossier is simplified to `Готово / Ожидает / Требует восстановления`;
- Deep first-pass processed/remaining and redundant all-complete boolean rows are removed from the user-facing page;
- FIX-01..18 passed;
- visual build run `35914688960` succeeded;
- final Pages deploy run `35914767930` succeeded;
- FIX-18 closeout was committed and reread from fresh `main` with exact blob verification;
- no Scheduled Task action or semantic production run occurred.

Decision:
- task accepted;
- no further source change is required for this UI correction.

Worker state:
- physical ЧАТ 1 is retired for independent future work;
- this worker chat can be deleted.

## ACCEPTED — ЧАТ 2 — Fast + Deep zero completion diagnostic

Task:
`WORKER_TASK_PROGRESSIVE_FAST_DEEP_ZERO_COMPLETION_DIAGNOSTIC_01.md`

Report:
`reviews/worker_reports/progressive-fast-deep-zero-completion-diagnostic-01.md`

Final status:
`complete_multiple_root_causes_proven`

Director acceptance:
- current Statistics is correct; no Statistics projection bug was found;
- fresh current state at report time: Fast 91 processed = 87 insufficient-evidence + 3 worker_failure + 1 invalid semantic result, with 0 current completed fit/not-fit;
- the 9 historical Fast analyzed-fit results are genuinely non-current because those families are outside the current candidate scope, not because current Statistics dropped valid current completions;
- the dominant Fast defect is a systemic semantic-input handoff gap: work binds the canonical taste/profile semantics by hashes but does not actually hand the bounded worker the canonical personalized decision context needed to produce reproducible fit/not-fit and five-factor outputs;
- all four current Fast error outcomes were separated from the dominant semantic-insufficiency pattern; one invalid-result identity defect is proven exactly, while three worker_failure sub-causes are not durably persisted;
- both current Deep attempts were exact/current and used accepted current Dossiers, but both Dossiers were limited single-source evidence and both Deep results were accepted as `analysis_incomplete / insufficient_evidence`;
- Deep therefore has a contributing evidence-readiness weakness, but the missing canonical personalized semantic payload is independently a cross-stage blocker affecting both Fast and Deep;
- workers are running; zero completion means zero useful current completion, not zero execution;
- no source/runtime/scheduler/recovery mutation occurred;
- DIAG-01..13 passed.

Root-cause classification:
- `mixed_root_causes`;
- primary: missing canonical personalized semantic payload at the Fast/Deep worker boundary;
- contributing Deep cause: accepted Dossiers can be structurally valid yet too thin for a final personalized verdict;
- secondary Fast causes: four error outcomes;
- Statistics projection is behaving correctly.

Recommended next step:
- only after explicit user authorization, create one bounded implementation task for the Progressive canonical taste-semantic input handoff fix under PASS 1 + PASS 2 contracts;
- require that fix to regenerate exact semantic identity/work and then retest Fast completion plus the two traced Deep examples before deciding whether a separate Dossier-to-Deep evidence-readiness fix is needed;
- do not manually retry/recover existing consumed attempts.

Worker state:
- physical ЧАТ 2 is retired for independent future work;
- this worker chat can be deleted.

## ACCEPTED — ЧАТ 1 — Progressive site stage icons + Statistics UI

Task:
`WORKER_TASK_PROGRESSIVE_SITE_STAGE_ICONS_STATISTICS_UI_01.md`

Report:
`reviews/worker_reports/progressive-site-stage-icons-statistics-ui-01.md`

Final status:
`complete_ready_for_director_acceptance`

Director acceptance:
- the large always-visible statistics/status panel was removed from the main page;
- a compact `Статистика` entry now opens a dedicated statistics view;
- the Statistics view presents Fast / Dossier / Deep separately with their own canonical producer-owned denominators and metrics;
- visible recommendation cards now render three compact stage indicators directly from producer-owned Fast/Dossier/Deep stage fields;
- large generic card statuses were removed from the normal card presentation;
- trustworthy analyzed-fit cards preserve supported personalized score/reasons/ranking semantics;
- unresolved cards receive no fabricated personalized score or explanation, and analyzed-not-fit remains excluded by producer semantics;
- browser remains presentation-only; no Fast/Dossier/Deep semantic contract, scheduler, queue, retry or ranking policy was changed;
- mobile structural validation covers 360/390/412/430px and desktop/tablet behavior remained usable;
- SITE-01..18 passed;
- `Build daily visual payload` run `35909184960` succeeded;
- Pages deploy run `35909243926` succeeded;
- no Scheduled Task action or semantic production run was performed by this worker.

Decision:
- task accepted;
- no further source change is required from automated validation;
- optional human visual smoke-check on the deployed Pages site at ~390px is the only remaining non-blocking check.

Worker state:
- physical ЧАТ 1 used for this task is retired for independent future work;
- this worker chat can be deleted.

## ACCEPTED — ЧАТ 1 — Progressive PASS 2 optional Dossier inbox staging recovery fix

Task:
`WORKER_TASK_PROGRESSIVE_PASS2_OPTIONAL_DOSSIER_INBOX_STAGING_RECOVERY_FIX_01.md`

Report:
`reviews/worker_reports/progressive-pass2-optional-dossier-inbox-staging-recovery-fix-01.md`

Final status:
`complete_ready_for_director_acceptance`

Director acceptance:
- the confirmed PASS 2 post-ingest persistence blocker was fixed inside the existing GitHub-owned canonical-writer path;
- absent optional `data/ai_inbox/taste_steam_review_dossiers` no longer breaks staging, while required PASS 2 state/work/result paths remain strict;
- focused PASS 2 staging/integration validation passed; the unrelated stale PASS 1 generic coalescing assertion remains separate and did not block this recovery;
- no Progressive Deep Scheduled Task action and no semantic Deep rerun occurred;
- operator recovery workflow_dispatch run `35905337526` completed successfully;
- canonical ingest processed four existing PASS 2 artifacts: exactly one current exact-compatible Shadow Warrior 3 result was accepted, and the three old-binding artifacts were rejected as `rejected_stale_or_mismatched` with `artifact_path_not_current`;
- current PASS 2 state records Shadow Warrior 3 exactly once as normal-first-pass `analysis_incomplete / insufficient_evidence`, accepted at `2026-09-23T18:51:26+00:00`;
- current projection reports `deep_first_pass_attempted_count=1`, `deep_ready_or_pending_count=11`, `deep_waiting_for_dossier_count=499`, and no authoritative Deep completion;
- recovery commit `053a1260d2306b77a15fe546e06343fb92efe500` persisted canonical state;
- downstream visual build run `35905367380` and deploy run `35905431802` both completed successfully.

Decision:
- task fully accepted after operator recovery validation;
- no further manual recovery or Deep rerun is required for this incident.

Live PASS 2 follow-up:
- a subsequent Progressive Deep run submitted current result for `App_1072150` / work `9759f2fbc9c65e75657627fb306d45bc2c1ac284d8c24c77d600336379e1dca0`;
- ingest run `35906320990` completed successfully and accepted exactly one result;
- outcome was `analysis_incomplete / insufficient_evidence`, so the item is recovery-owned rather than authoritative complete;
- current projection reports `deep_first_pass_attempted_count=2`, `deep_ready_or_pending_count=10`, `deep_waiting_for_dossier_count=499`, `deep_authoritative_completed_count=0`;
- downstream visual build run `35906366780` and deploy run `35906473685` completed successfully;
- no new PASS 2 blocker is indicated; normal Deep cadence may continue.

Worker state:
- physical ЧАТ 1 used for this task is retired for independent future work;
- this worker chat can be deleted.

## ACCEPTED — Taste Dossier semantic bounded retrieval

Task:
`WORKER_TASK_TASTE_DOSSIER_SEMANTIC_BOUNDED_RETRIEVAL_01.md`

Report:
`reviews/worker_reports/taste-dossier-semantic-bounded-retrieval-01.md`

Final status:
`complete_ready_for_director_acceptance`

Director acceptance:
- both hard per-game numeric Dossier retrieval ceilings are removed: no 8-search ceiling and no 16-opened/read-page ceiling;
- active machine evidence contract now has `max_web_search_queries:null`, `max_opened_or_read_source_pages:null`, `numeric_limits_active:false`, and `counts_are_semantic_stop_gates:false`;
- boundedness is semantic/adaptive: stop when evidence is sufficient, when all reasonably discoverable mandatory materially distinct routes are exhausted, on directly observed runtime/tool/transport blockers, binding/liveness changes, or ordinary invocation runtime;
- materially equivalent query/locale/endpoint/list/index variants remain non-new routes and may not be retried without a materially new factual lead;
- exact-product, Russian, temporal, privacy/provenance, source-diversification, create-only publication, V2 traversal, GitHub recovery/completeness, and scheduler ownership remain unchanged;
- fail-closed ledger keeps search/page counts as diagnostics only with null limit fields; numeric counts cannot justify exhaustion or `why_not_executed`;
- focused SEMBOUND-01..11 acceptance gates passed and all task-relevant Dossier regressions passed;
- PR #94 merged as `915e9eec9795215df02a6c214f4b65dabddffa14`;
- deterministic projection rebuild succeeded in run `35896659610`, producing projection commit `cf3215f35d0d883701ab116eb530734dd3072533`;
- no Scheduled Task action and no production Dossier semantic run occurred;
- the red overall PR workflow was caused only by a pre-existing unrelated Progressive PASS 1 canonical-writer staging/test mismatch; this task did not alter that surface.

Decision:
- task accepted;
- no further Dossier contract change is required for numeric retrieval ceilings;
- the unrelated Progressive PASS 1 baseline regression remains a separate issue and is not silently treated as fixed here.

Worker state:
- physical ЧАТ 1 used for this task is retired for independent future work.

## ACCEPTED — Taste Dossier clean Scheduled Task regulation

Task:
`WORKER_TASK_TASTE_DOSSIER_CLEAN_SCHEDULED_TASK_REGULATION_01.md`

Report:
`reviews/worker_reports/taste-dossier-clean-scheduled-task-regulation-01.md`

Final status:
`complete_ready_for_director_acceptance`

Director acceptance:
- a dedicated copy-paste Scheduled Task bootstrap now exists at `config/taste_steam_review_dossier_scheduled_task_regulation.md`;
- every invocation is required to re-anchor to current `main` and current canonical Dossier/runtime/ownership contracts;
- remembered chat state, old worker conclusions, prior snapshot/binding assumptions, and previous task state are explicitly non-authoritative without current-main revalidation;
- V2 traversal via `next_pending_sequence` / `pending_group_sequences` is preserved and stale V1/`canonical_expected_sequence` behavior is forbidden;
- invocation-level STOP/fail-closed/no-work/runtime failure is explicitly separated from recurring Scheduled Task lifecycle;
- scheduler enable/disable/pause/delete/reschedule/rename/recreate/edit remains external operator-owned and worker-forbidden;
- GitHub remains control plane for scope/order/projection/validation/persistence/progress/recovery/completeness;
- semantic/evidence/privacy/exact-product behavior is referenced from current canonical contracts rather than forked;
- no external Scheduled Task action, Run now, semantic production, recovery, or scheduler creation occurred;
- REG-01..10 PASS;
- the fresh-chat hypothesis remains unproven until a later controlled run.

Key refs:
- regulation implementation commit `f911c0995eaf00ef3a4d4a433911cfe3e4bb1139`;
- regulation blob `c4cc3564744ef2d44f8cacdc5aa694d8479e262c`;
- durable report reread from fresh `main`.

Worker state:
- this physical ЧАТ 1 is retired for independent future work.


## ACCEPTED — Taste Dossier worker prompt V2 alignment fix

Task:
`WORKER_TASK_TASTE_DOSSIER_WORKER_PROMPT_V2_ALIGNMENT_FIX_01.md`

Report:
`reviews/worker_reports/taste-dossier-worker-prompt-v2-alignment-fix-01.md`

Final status:
`complete_ready_for_director_acceptance`

Director acceptance:
- primary canonical Dossier worker prompt is aligned to the active non-blocking V2 index/runtime;
- stale V1/`canonical_expected_sequence` traversal text was removed without changing evidence/privacy/exact-app/create-only/ownership semantics;
- live anti-drift regression now checks the primary prompt, runtime prompt, manifest, index, next descriptor and bindings;
- canonical projection/binding was refreshed through the existing GitHub-owned build path;
- current index is V2 with `next_pending_sequence=1`, 187 pending groups, 0 accepted, 0 failed, and a readable consistent `g000001` descriptor;
- no Dossier candidate/progress/history was fabricated or manually advanced;
- no Scheduled Task setting or Run now was used during implementation;
- FIX-01..06 PASS.

Key refs:
- prompt implementation `17eba7f5ba616e53d45ef63ec835d35a4eb60913`;
- anti-drift regression `5e068f5ed4c97e6b9372b4d0b9fd6f2f6836b2d0`;
- canonical projection refresh `2ba1ef1aa197c7ab0076b302df32ba6e55b22e57`;
- validation run `35875165680`;
- report state reread from fresh main.

Worker state:
- this physical ЧАТ 2 is retired for independent future work.


## ACCEPTED — Progressive PASS 1 coactive ingest + recovery fix

Task:
`WORKER_TASK_PROGRESSIVE_PASS1_COACTIVE_INGEST_RECOVERY_FIX_01.md`

Report:
`reviews/worker_reports/progressive-pass1-coactive-ingest-recovery-fix-01.md`

Final status:
`complete_ready_for_director_acceptance`

Director acceptance:
- PASS 1 coactive Fast+Deep ingest guard is corrected and fail-closed for incompatible activation states;
- focused activation and staging regressions are live in the validation surface;
- optional Dossier-path absence no longer breaks the canonical PASS 1 commit stage;
- second operator workflow dispatch completed successfully as run `35870243352`;
- canonical ingest commit `9c51743030d9f6cba62648a27b3a8f3d1af937f8` accepted all five already-existing PASS 1 artifacts without semantic re-execution;
- PASS 1 advanced from 100 attempted / 460 remaining to 105 / 455;
- Friends vs Friends was consumed exactly once from its original byte-identical artifact and no longer remains in work;
- PASS 2 recompute succeeded without advancing Deep attempt/state accounting;
- unrelated Fast/Dossier/Deep semantic histories were not rewritten;
- downstream visual build/deploy succeeded;
- FIX-01..10 PASS;
- no further recovery action is required.

Key refs:
- final report commit `450602fd7c23b83aa5ce7bb1b4325148a4b90a98`;
- successful recovery run `35870243352`;
- canonical ingest commit `9c51743030d9f6cba62648a27b3a8f3d1af937f8`;
- visual commit `c44825bf11c875f30cb534239170a627adc1ecd9`.

Worker state:
- this physical ЧАТ 2 is retired for independent future work.


## ACCEPTED — Progressive Fast/Deep coactivation stale-guard audit

Task:
`WORKER_TASK_PROGRESSIVE_FAST_DEEP_COACTIVATION_STALE_GUARD_AUDIT_01.md`

Report:
`reviews/worker_reports/progressive-fast-deep-coactivation-stale-guard-audit-01.md`

Final status:
`complete_additional_analogues_found`

Director acceptance:
- F-01 is the only production runtime blocker of the stale pre-Deep mutual-exclusion class in the bounded current production paths;
- no second production Fast/Deep coactivation blocker was found;
- F-02/F-03 are regression/CI coverage gaps;
- DOC-01/DOC-02 are stale non-runtime guidance;
- AUD-01..08 all PASS after exact report reread from `main`;
- report closeout commit `15e1a94e2ab68977cc2722101f259db9b75b7ec6`;
- this physical audit chat is retired.


## ACCEPTED — ЧАТ 2 — Taste Dossier Scheduled Task self-disable ownership diagnostic

Task:
`WORKER_TASK_TASTE_DOSSIER_SCHEDULED_TASK_SELF_DISABLE_OWNERSHIP_DIAGNOSTIC_01.md`

Report:
`reviews/worker_reports/taste-dossier-scheduled-task-self-disable-ownership-diagnostic-01.md`

Report status:
`needs_user_evidence`

Director conclusion:
- canonical STOP means stop the current invocation, not disable recurrence;
- no canonical or operator-reported live-prompt rule authorizes self-disable;
- self-disable was classified as unsupported worker interpretation / ownership-layer conflation;
- external task enabled/disabled/cadence/last-run state remains unverified and user-owned evidence;
- no scheduler or production mutation occurred;
- this physical Chat 2 is retired.


## Current rules
- Keep at most two independent worker slots busy when safe.
- `ЧАТ 1` and `ЧАТ 2` are reusable worker slots, not historical chat identities.
- If a physical worker conversation has been declared overloaded/stale/retired, it must not be reused as an existing chat. Reusing its slot number requires an explicitly NEW physical chat and the Board assignment must say so.
- No autonomous IMPLEMENT without separate user approval.
- Reconcile Board -> exact task -> exact durable report before assigning follow-up work.
- Every nontrivial worker task must finish with its compact durable report committed to `main` at the task-declared `reviews/worker_reports/...` path before the worker presents the task as complete/ready for Director acceptance.
- When the user says `Проверь`, `Готово, читай` or equivalent after worker completion, Director reads the expected durable worker-report directly from GitHub. Director may also read `DIRECTOR_TASK_BOARD.md`, `CURRENT_TASK.md`, `CHAT_PROTOCOL.md`, `DIRECTOR_PROTOCOL.md` and other compact operating rules needed for orchestration.
- Director must not inspect source code, diffs, workflow implementation, logs, production artifacts or other deep project state to compensate for an incomplete worker-report. If the report is insufficient or internally inconsistent, Director asks the worker to investigate and update the durable report.
- The user should not need to relay normal worker results between chats; GitHub worker-reports are the normal handoff channel.
- Proactive gap detection follows `PROACTIVE_PROJECT_AUDITOR_PROTOCOL.md`; the user is not the project's monitoring layer.
- Current priority is operational speed with GitHub-owned production control-plane boundaries preserved.
- Director project state must be reconstructed from canonical compact state, not from conversational momentum. After a Director chat is retired, continue only in a NEW physical Director conversation using `DIRECTOR_BOOTSTRAP.md`.

## DIRECTOR CHAT ROTATION — COMPLETED

State:
- the previous physical Director conversation is retired;
- the current Director conversation was started from `DIRECTOR_BOOTSTRAP.md` and canonical compact state;
- continue orchestration from the current Director conversation while its state remains consistent;
- do not reconstruct project truth from the retired Director transcript unless canonical compact state is genuinely insufficient.

Immediate active work:
- Progressive PASS 1 Scheduled worker is configured, deduplicated, and proven invocable;
- live PASS 1 semantic execution, ingest, durable state, automatic progressive visual rebuild, and site deployment are now proven end-to-end;
- current published projection reflects accepted PASS 1 results;
- PASS 2 remains inactive and requires separate authorization.

## ACTIVE — Scheduled production blockers diagnostics

Two independent READ-ONLY / RECON tasks are authorized before any PASS 2 implementation.

### ACCEPTED — ЧАТ 1 — Taste Dossier g000005 existing-artifact block diagnostic

Task:
`WORKER_TASK_TASTE_DOSSIER_G000005_DUPLICATE_ARTIFACT_BLOCK_DIAGNOSTIC_01.md`

Report:
`reviews/worker_reports/taste-dossier-g000005-existing-artifact-block-diagnostic-01.md`

Final status:
`complete_root_cause_proven`

Director acceptance:
- g000005 deterministic artifact is current/exact for the active snapshot and was observed by GitHub ingest;
- canonical validation rejected it because observation evidence_languages did not exactly match the bound-record language projection;
- canonical sequence correctly remained at 5 while the invalid immutable artifact remained at the deterministic path;
- subsequent Scheduled runs therefore cannot overwrite/skip and will remain blocked until GitHub-owned recovery runs;
- an existing canonical recovery path already exists: `quarantine_invalid_expected` for only the current expected artifact, after which the same deterministic path may be recreated;
- the Dossier worker's self-disable was unauthorized; the correct behavior was only to stop the current invocation.

Next step:
- only after explicit user approval, execute the existing GitHub-owned bounded recovery for current g000005 and then validate that Dossier can resume normally.

### ACCEPTED — ЧАТ 2 — PASS 1 create-only environment rejection diagnostic

Task:
`WORKER_TASK_PROGRESSIVE_PASS1_CREATE_ONLY_ENVIRONMENT_REJECTION_DIAGNOSTIC_01.md`

Report:
`reviews/worker_reports/progressive-pass1-create-only-environment-rejection-diagnostic-01.md`

Final status:
`complete_narrowed_root_cause`

Director acceptance:
- Bear and Breakfast remains the exact current PASS 1 head with no accepted state/artifact collision;
- intended create-only write is contract-valid and repository/GitHub state exposes no legitimate blocker;
- the narrowest proven failure boundary is the Scheduled-runtime/platform/tool write-authorization layer before GitHub mutation;
- exact internal platform guard remains unobservable from repository evidence;
- the worker had no authority to disable its own Scheduled Task; that self-disable is a separate runtime/entrypoint contract violation;
- hourly reruns would not progress while the same blocked transport condition remains.

### RESOLVED BY LIVE RETRY — ЧАТ 2 — PASS 1 Scheduled runtime transport authorization issue

Task:
`WORKER_TASK_PROGRESSIVE_PASS1_SCHEDULED_RUNTIME_TRANSPORT_AUTHORIZATION_FIX_01.md`

Report:
`reviews/worker_reports/progressive-pass1-scheduled-runtime-transport-authorization-fix-01.md`

Prior task status:
`blocked_external_operator_action`

Live follow-up evidence:
- user re-ran the existing Progressive PASS 1 Scheduled Task without changing repository contracts or GitHub connection;
- Bear and Breakfast and The Medium both produced exact create-only artifacts successfully;
- canonical state accepted both as `analysis_incomplete / insufficient_evidence`;
- PASS 2 remained inactive;
- current PASS 1 manifest now reports total scope 492, attempted 12, remaining 480, with Starcom: Nexus as the next normal head;
- therefore the earlier pre-GitHub write rejection was transient/runtime-specific rather than a persistent repository or account-level GitHub authorization defect;
- stopping after two items on tool/runtime budget is a normal bounded invocation stop, not a production blocker.

Director conclusion:
- no repository transport fix is currently required;
- do not alter the PASS 1 contract or GitHub connection based on the prior transient failure;
- continue normal Scheduled PASS 1 operation and only reopen transport diagnosis if the pre-GitHub rejection recurs persistently.

## ACCEPTED — Taste Dossier non-blocking group progress

Task:
`WORKER_TASK_TASTE_DOSSIER_NONBLOCKING_GROUP_PROGRESS_IMPLEMENT_01.md`

Report:
`reviews/worker_reports/taste-dossier-nonblocking-group-progress-implement-01.md`

Final status:
`complete_ready_for_user_scheduled_validation`

Director acceptance:
- the old single canonical-expected / maximal-contiguous-prefix model is replaced by independent per-group `pending / accepted / failed_or_invalid_pending_recovery` state;
- one invalid group no longer blocks valid later groups;
- valid groups persist independently and failed groups move to separate GitHub-owned recovery;
- normal traversal resumes from the next pending group rather than the first historical failure;
- strict validation, create-only transport, snapshot binding, and GitHub ownership are preserved;
- the historical g000005 was never accepted and is now stale-quarantined because its snapshot was legitimately superseded during activation;
- the 12 previously accepted dossiers remain in canonical cache;
- focused and canonical build validation passed;
- PASS 1, PASS 2, and Taste Semantic Producer behavior were not changed.

Current Dossier state:
- active snapshot `9cf59f4d94d1b4c7270bece5464666e3eb2359b87bd74cbefe3883b969f90689`;
- 184 canonical groups, 184 pending, 0 accepted, 0 failed;
- next pending `g000001`;
- normal first pass not complete;
- all-groups-accepted/full-backlog-complete remain false.

Remaining validation:
- exactly one clean `Run now` of the existing `Taste Steam Review Dossier` Scheduled Task against the current V2 index;
- do not change its schedule and do not create another task;
- after the run, verify GitHub ingest classified any published groups independently before PASS 2 activation/integration proceeds.


Live Scheduled validation:
- one clean existing `Taste Steam Review Dossier` Run now published g000001 and g000002 for the current snapshot;
- GitHub independently classified both groups as `failed_or_invalid_pending_recovery`;
- both failures have the same validator error: `buffered dossier group identity mismatch: items`;
- both artifacts were moved to failed-group quarantine and are recovery eligible;
- normal forward progress did not pin: `next_pending_sequence=3`, with g000003 and later still pending;
- therefore the non-blocking progress architecture is live-proven, but a new systematic candidate-generation identity mismatch is now exposed;
- current counts after validation: accepted groups 0, failed groups 2, pending groups 182; accepted dossiers 0, failed dossiers 6, pending dossiers 544.

Director conclusion:
- non-blocking Dossier progress implementation is accepted;
- do not treat g000001/g000002 as accepted Dossiers;
- do not proceed to PASS 2 production integration/activation until the repeated `items` identity mismatch is corrected and at least one clean Dossier group is canonically accepted.
## ACCEPTED — Taste Dossier group identity items mismatch fix

Task:
`WORKER_TASK_TASTE_DOSSIER_GROUP_IDENTITY_ITEMS_MISMATCH_FIX_01.md`

Report:
`reviews/worker_reports/taste-dossier-group-identity-items-mismatch-fix-01.md`

Final status:
`complete_ready_for_director_acceptance`

Director acceptance:
- g000001 and g000002 shared one exact producer-side defect: both buffered candidates omitted the required top-level `items` field;
- immutable descriptors and the strict validator were correct;
- the runtime/index producer path is now explicit and machine-readable: deep-copy the exact immutable descriptor, replace only the schema marker, then add `dossiers`;
- `items` is mandatory and cannot be substituted by `items_sha256`;
- validator exact-equality semantics were not weakened;
- g000001/g000002 remain failed/recovery-owned and were not rewritten or manually accepted;
- g000003 remains the next pending group under the corrected generation path;
- PASS 1, PASS 2, Taste Semantic Producer, and Scheduled Task configuration were not changed;
- focused and canonical Dossier validation passed, including PR #85 / run 35745448678.

Remaining live validation:
- use the existing `Taste Steam Review Dossier` Scheduled Task for exactly one clean `Run now`;
- require at least one new group to become canonically accepted before PASS 2 integration/activation resumes;
- if the task was temporarily disabled for the defect, re-enable only for this validation and keep its existing schedule/prompt unchanged.


Live acceptance:
- one clean existing `Taste Steam Review Dossier` Run now published g000003 and g000004 for the same current snapshot;
- GitHub canonically accepted both groups;
- accepted groups are now 2, failed groups 2, pending groups 180;
- accepted dossiers are now 6; failed dossiers 6; pending dossiers 538;
- g000001/g000002 remain failed/recovery-owned and were not reprocessed;
- `next_pending_sequence=5`, proving normal forward traversal continued after the historical failures;
- the exact-buffer-identity fix is therefore live-proven.

Director conclusion:
- Dossier candidate-generation identity mismatch fix is fully accepted;
- the existing Dossier Scheduled Task may remain enabled on its normal cadence;
- the gate “at least one canonically accepted current Dossier group before PASS 2 integration” is satisfied;
- next work is a separate bounded Dossier-persistence -> PASS 2 eligibility integration/activation task, requiring explicit user approval before IMPLEMENT.
## COMPLETED / SUPERSEDED BEFORE ACTIVATION — Progressive PASS 2 Dossier integration + activation prep

Task:
`WORKER_TASK_PROGRESSIVE_PASS2_DOSSIER_INTEGRATION_ACTIVATION_PREP_01.md`

Report:
`reviews/worker_reports/progressive-pass2-dossier-integration-activation-prep-01.md`

Worker status:
`complete_ready_for_activation`

Director acceptance of landed reusable work:
- GitHub-owned PASS 2 recomputation wiring is complete across canonical Dossier persistence, PASS 1 persistence, daily/current preparation, and PASS 2 attempt persistence;
- the implementation remains inactive and consumed zero PASS 2 attempts;
- no PASS 2 Scheduled Task was created or run;
- current inactive projection proved four eligible items under the OLD recovery-only eligibility model;
- control-plane ownership, exact binding, liveness checks, and idempotent zero-attempt recomputation are reusable in the new architecture.

Superseded parts:
- the activation plan and eligibility premise are NOT accepted for production activation because the user changed the target architecture before activation;
- deep analysis is now intended to eventually cover every current eligible game, not only PASS 1 `analysis_incomplete`;
- PASS 1 is provisional/fast coverage; deep analysis becomes the eventual authoritative analysis layer;
- do not create/enable/run `Progressive PASS 2 Worker` using the report's old activation plan.

Next step:
- first create a canonical architecture amendment for fast-analysis vs dossier vs deep-analysis eligibility, precedence, coverage, recovery, state projection, and site-stage semantics;
- only after that amendment is accepted may the landed recomputation wiring be adapted and production activation resume.


## ACCEPTED — Fast / Dossier / Deep architecture amendment

Task:
`WORKER_TASK_PROGRESSIVE_FAST_DOSSIER_DEEP_ARCHITECTURE_AMENDMENT_01.md`

Report:
`reviews/worker_reports/progressive-fast-dossier-deep-architecture-amendment-01.md`

Final status:
`complete_architecture_amendment`

Director acceptance:
- Fast / PASS 1 is now canonically provisional early analysis;
- Dossier remains independent neutral evidence preparation and never decides fit/not-fit;
- Deep / technical PASS 2 is the eventual authoritative analysis layer for every current eligible game;
- Deep eligibility no longer requires a prior Fast attempt or Fast `analysis_incomplete`;
- accepted current Dossier evidence is the Deep evidence gate;
- Deep may run before Fast; authoritative Deep completion suppresses future Fast for that current identity;
- Fast success never suppresses eventual Deep coverage;
- authoritative completed Deep fit/not-fit supersedes Fast as effective current personalized truth;
- Deep incomplete/error does not erase a still-valid Fast provisional result;
- Deep normal first-pass failure enters separate non-blocking GitHub-owned recovery rather than permanent completion;
- no blind retry loop or hidden retry quota is introduced; every recovery attempt requires fresh concrete GitHub authorization;
- normal Deep first-pass completeness and eventual all-current authoritative completeness are separate metrics;
- explicit producer-owned Fast/Dossier/Deep stage states and dedicated per-stage statistics metrics are canonically defined for future card indicators/statistics UI;
- reusable GitHub-owned recomputation/exact-binding/liveness scaffolding from the prior PASS 2 integration remains preserved;
- the old recovery-only PASS 2 activation plan remains superseded;
- Deep/PASS 2 remains inactive, durable PASS 2 attempts remain zero, and no Scheduled Deep worker/run occurred.

Next step:
- only after explicit user approval, create one bounded runtime-adaptation task to bring inactive Deep/PASS 2 eligibility/state/projection/tests into the accepted `FAST-DOSSIER-DEEP-V1` model, including producer-owned stage/statistics fields;
- keep Deep inactive throughout that adaptation; activation/live acceptance remains a later separate step.


## ACCEPTED — Progressive Deep runtime adaptation

Task:
`WORKER_TASK_PROGRESSIVE_DEEP_RUNTIME_ADAPTATION_01.md`

Report:
`reviews/worker_reports/progressive-deep-runtime-adaptation-01.md`

Final status:
`complete_ready_for_director_acceptance`

Director acceptance:
- inactive Deep/PASS 2 runtime is adapted to the accepted `FAST-DOSSIER-DEEP-V1` model;
- normal Deep eligibility now covers any current eligible game with exact-compatible accepted Dossier, independent of Fast state;
- Fast fit/not-fit/incomplete/error/not-started no longer suppresses Deep;
- authoritative current Deep fit/not-fit suppresses future Fast for the same current identity, while stale/unresolved Deep does not;
- authoritative Deep result supersedes Fast as effective personalized truth; unresolved Deep preserves a valid Fast provisional result;
- Deep state migrated to V2 with separate normal-first-pass accounting and GitHub-owned explicit recovery authorization;
- unresolved consumed first pass becomes recovery-owned and is not normally re-emitted;
- recovery requires an exact fresh GitHub authorization with reason/binding; no blind retry loop, time retry, or hidden fixed quota exists;
- producer-owned Fast/Dossier/Deep per-game stage fields are implemented;
- independent Fast/Dossier/Deep statistics fields are implemented; Dossier observability failure is non-blocking for core visual publication;
- existing recomputation/exact-binding/concurrency safeguards are preserved;
- inactive Deep projection was regenerated under the new predicate with zero attempt consumption;
- current inactive projection at report snapshot: Fast 65/540 attempted, Dossier 24/556 accepted, Deep 22 ready / 518 waiting / 0 attempted / 0 authoritative complete;
- all Deep/PASS 2 activation mirrors remain false; durable Deep state has zero attempts; no Deep Scheduled Task or production Deep execution occurred;
- validation DEEP-01..22 passed, including successful main PASS 2 validation run 35771819937.

Next step:
- only after explicit user approval, create a separate bounded Deep production activation/live-acceptance task;
- the final pixel-icon/card indicators and dedicated Statistics page remain separate UI work.


## ACCEPTED — Progressive Deep production activation + live acceptance

Task:
`WORKER_TASK_PROGRESSIVE_DEEP_PRODUCTION_ACTIVATION_LIVE_ACCEPTANCE_01.md`

Report:
`reviews/worker_reports/progressive-deep-production-activation-live-acceptance-01.md`

Final status:
`complete_live_accepted`

Director acceptance:
- Deep/PASS 2 production activation is live under the accepted `FAST-DOSSIER-DEEP-V1` model;
- activation from fresh `main` consumed zero attempts before semantic execution;
- exactly one canonical `Progressive Deep Worker` Scheduled Task was established at hourly :30 Europe/Samara;
- exactly one manual first `Run now` was used for live acceptance;
- the exact Monster Train normal-first-pass result was eventually canonically ingested without a second semantic run;
- durable Deep accounting records exactly 1 normal-first-pass attempt, 0 authoritative completions, and 1 incomplete/recovery-owned item;
- unrelated normal Deep work remained live and advanced from 28 to 27 ready/pending items at the acceptance snapshot;
- Fast and Dossier histories were not rewritten by Deep ingest;
- GitHub-owned revalidation/staging defects exposed by the first ingest were repaired and regressions/main validations passed;
- downstream visual projection rebuilt successfully from accepted PASS 2 provenance;
- ACT-01..17 all passed and the durable report was reread from `main`.

Key refs:
- activation merge `36113dcd6e29307006f2d1dca6e4a5a6063b6a39`;
- canonical accepted-result persistence `f3030a14bb458bba6f2b6d108d82f1448678df9d`;
- final report commit `dcc0d73360b3a0c481c0093141eee45411d70380`;
- accepted report blob `b84256eed99fd98dfc078bcf80468487093f1045`.

Operator state:
- no further manual `Run now` is required for this acceptance;
- normal automatic Deep cadence may continue;
- the physical ЧАТ 2 used for this task is retired for independent future work.

## ACCEPTED — Taste Dossier g000012 existing-artifact collision diagnostic

Task:
`WORKER_TASK_TASTE_DOSSIER_G000012_EXISTING_ARTIFACT_COLLISION_DIAGNOSTIC_01.md`

Report:
`reviews/worker_reports/taste-dossier-g000012-existing-artifact-collision-diagnostic-01.md`

Final status:
`complete_root_cause_proven`

Director acceptance:
- the g000012 collision was same-snapshot/exact-group, not cross-snapshot and not a path-identity defect;
- the first exact candidate was created once, but its Dossier ingest wake-up was cancelled before any job started inside the shared `taste-steam-review-dossier-canonical-writer` concurrency boundary;
- a surviving PASS 1 writer did not reconcile the Dossier inbox, leaving durable transport unclassified while canonical state still said pending;
- the later Scheduled semantic worker was correctly re-authorized by GitHub projection and correctly failed closed on create-only HTTP 422;
- deterministic path/create-only semantics and worker behavior were correct;
- the historical artifact is superseded by snapshot rollover and must not be recovered now;
- accepted Dossiers/Deep evidence were not rolled back; impact was forward Dossier liveness only;
- durable fix is state-based coalescing-safe Dossier inbox reconciliation in every surviving writer path capable of superseding the original wake-up.

Next step:
- implement the bounded canonical-writer coalescing liveness fix with an exact regression of the observed race.


## ACCEPTED — Taste Dossier canonical-writer coalescing liveness fix

Task:
`WORKER_TASK_TASTE_DOSSIER_CANONICAL_WRITER_COALESCING_LIVENESS_FIX_01.md`

Report:
`reviews/worker_reports/taste-dossier-canonical-writer-coalescing-liveness-fix-01.md`

Final status:
`complete_ready_for_director_acceptance`

Director acceptance:
- the lost Dossier wake-up hole is closed inside the existing single GitHub-owned `taste-steam-review-dossier-canonical-writer` boundary;
- all five current workflows in that shared writer domain were enumerated;
- the two existing Dossier/pre-AI paths already reconciled inbox state, and PASS 1, PASS 2, and Deep recovery authorization now do the same before dependent Deep projection/write;
- repository state, not the triggering event type, now determines whether durable Dossier inbox work must be classified;
- a cancelled zero-job Dossier wake-up can no longer strand an exact current candidate as falsely pending while a later surviving shared writer completes;
- valid/invalid classification remains strict and idempotent; repeated reconciliation is a no-op;
- deterministic pathname, create-only transport, snapshot/group identity, validator strictness, per-group progress, Fast semantics and Deep semantics were not changed;
- downstream Deep/PASS 2 recomputation sees post-reconcile canonical Dossier truth;
- no second scheduler, concurrency domain, polling loop, retry daemon, queue owner or ChatGPT-side inbox interpretation was introduced;
- the required race regression and existing Dossier/PASS 2/backlog gates passed;
- historical g000012 was not recovered or special-cased;
- no Scheduled Task setting/action occurred.

Key refs:
- implementation PR #90;
- merge `e69eb97a678636ea78b2aaac52ff07785c119f0d`;
- Dossier validation run `35814982291`;
- Progressive PASS 2 validation run `35814982336`;
- backlog validation run `35814982293`.

Next step:
- if the existing `Taste Steam Review Dossier` Scheduled Task is externally disabled, the owning operator may restore that existing task separately;
- do not create a duplicate task.


Operator follow-up:
- user confirmed the existing `Taste Steam Review Dossier` Scheduled Task was returned to normal operation;
- no duplicate task was created;
- continue normal cadence; no manual `Run now` is required solely for the accepted liveness fix;
- if a new create-only collision or canonical pending/artifact mismatch recurs, reopen diagnostics from fresh canonical state rather than retrying/overwriting.

## DRAFT / NOT AUTHORIZED — Progressive site progress header compaction

Task:
`WORKER_TASK_PROGRESSIVE_SITE_PROGRESS_HEADER_COMPACTION_01.md`

State:
- created prematurely before product discussion was complete;
- no worker assignment is active;
- do not send this task to any worker chat;
- discuss the desired mobile/header design with the user first;
- only after explicit user approval may Director revise/re-authorize the task and assign a NEW physical worker chat.


## ACCEPTED — Progressive PASS 2 Phase C core implementation

Task:
`WORKER_TASK_PROGRESSIVE_PASS2_PHASE_C_CORE_IMPLEMENT_01.md`

Report:
`reviews/worker_reports/progressive-pass2-phase-c-core-implement-01.md`

Final status:
`complete_core_ready_for_director_acceptance`

Director acceptance:
- GitHub-owned PASS 2 core is implemented and validated;
- exact Dossier-ready eligibility and one-attempt-per-generation/work semantics are preserved;
- immutable work/result/terminal-receipt accounting is implemented;
- PASS 1 history remains distinct from PASS 2 current resolution;
- site provenance can distinguish PASS 2 fit and PASS 2 unresolved outcomes;
- PASS 2 remains inactive and no production attempt/run occurred;
- no Dossier-owned runtime/workflow file was modified;
- focused PASS 2 CI passed.

Deferred dependency:
- canonical Dossier persistence -> PASS 2 eligibility recomputation wiring remains deferred until the Dossier non-blocking task is accepted.

Next step:
- finish and accept the Dossier non-blocking task, then create one bounded activation/integration task for the Dossier-persistence -> PASS 2 recomputation boundary before any production PASS 2 activation.

## ACCEPTED — Progressive PASS 2 Dossier-ready gate amendment

Task:
`WORKER_TASK_PROGRESSIVE_PASS2_DOSSIER_READY_GATE_AMENDMENT_01.md`

Report:
`reviews/worker_reports/progressive-pass2-dossier-ready-gate-amendment-01.md`

Final status:
`complete_ready_for_director_acceptance`

Director acceptance:
- PASS 2 eligibility now requires a current exact-compatible canonically accepted Dossier for the same current incomplete item/work identity;
- buffered/unaccepted, stale, expired, wrong-app, wrong-work, ambiguous, or compatibility-mismatched Dossier cannot unlock PASS 2;
- waiting for Dossier consumes zero PASS 2 attempts;
- PASS 1 and PASS 2 are independent parallel GitHub-owned flows; neither has a global wait/block dependency on the other;
- one automatic PASS 2 recovery attempt per current semantic generation/work identity remains bounded;
- the old global “PASS 1 must finish first” barrier is explicitly superseded;
- PASS 2 remains inactive and unimplemented.

Next step:
- only after explicit user approval, create a bounded Progressive PASS 2 Phase C implementation task; no PASS 2 runtime activation before that implementation is accepted.

## ACCEPTED — Progressive PASS 1 Scheduled worker dedup fix

Task:
`WORKER_TASK_PROGRESSIVE_PERSONALIZED_DEALS_PASS1_SCHEDULED_WORKER_DEDUP_FIX_01.md`

Report:
`reviews/worker_reports/progressive-personalized-deals-pass1-scheduled-worker-dedup-fix-01.md`

Final status:
`complete_deduplicated_not_run`

Director acceptance:
- user discovered three active `Progressive PASS 1 Worker` entries;
- user manually deleted two duplicates;
- user confirmed exactly one active `Progressive PASS 1 Worker` remains;
- deleted duplicate IDs were unavailable and were not invented;
- no `Run now`, PASS 1, PASS 2, or Taste/Nightly mutation occurred;
- repository PASS 1 state remained unattempted at closeout.

Next step:
- bounded live acceptance may proceed with a single manual `Run now`;
- after that run completes, verify PASS 1 artifacts/state before any second manual run.

## ACCEPTED — Progressive PASS 1 Scheduled worker configure

Task:
`WORKER_TASK_PROGRESSIVE_PERSONALIZED_DEALS_PASS1_SCHEDULED_WORKER_CONFIGURE_01.md`

Report:
`reviews/worker_reports/progressive-personalized-deals-pass1-scheduled-worker-configure-01.md`

State:
- dedicated Progressive PASS 1 Scheduled Task exists;
- duplicate cardinality issue discovered after configure was resolved by DEDUP FIX 01;
- exactly one active worker remains by user confirmation;
- no production run occurred during configure/dedup.

## ACCEPTED — PASS 1 Scheduled worker entrypoint audit

Task:
`WORKER_TASK_PROGRESSIVE_PERSONALIZED_DEALS_PASS1_SCHEDULED_WORKER_ENTRYPOINT_AUDIT_01.md`

Report:
`reviews/worker_reports/progressive-personalized-deals-pass1-scheduled-worker-entrypoint-audit-01.md`

Final status:
`complete_insufficient_observability`

Director acceptance:
- repository PASS 1 contract/prompt exists and is distinct from scheduler-platform runtime registration;
- Phase B created no new independent scheduler;
- the phrase `existing authorized Scheduled PASS 1 worker` is classified as **unproven**;
- no current Progressive PASS 1 Scheduled Task ID/state/schedule/live binding was proven;
- `Taste Semantic Producer` and `Taste Steam Review Dossier` are not legal unchanged substitutes for Progressive PASS 1;
- the overall blocker is `insufficient_observability`, not proven missing entrypoint, wrong binding, or merely missing invocation interface;
- no Scheduled run, PASS 1 attempt, retry, backlog drain, PASS 2 run, or production-state mutation occurred.

Next step:
- perform one read-only owner-scope Scheduled Tasks inspection for a Progressive PASS 1 candidate task;
- capture title, task ID, enabled state, schedule/timezone, and effective prompt/loader binding;
- do not press `Run now`, edit, enable/disable, clone, or create anything.


## ACCEPTED — Progressive personalized deals Phase B / PASS 1 live acceptance

Task:
`WORKER_TASK_PROGRESSIVE_PERSONALIZED_DEALS_PHASE_B_PASS1_LIVE_ACCEPTANCE_01.md`

Primary report:
`reviews/worker_reports/progressive-personalized-deals-phase-b-pass1-live-acceptance-01.md`

Closing fix:
`WORKER_TASK_PROGRESSIVE_PERSONALIZED_DEALS_PASS1_VISUAL_REBUILD_TRIGGER_FIX_01.md`

Director acceptance:
- Scheduled PASS 1 invocation works;
- canonical multi-item sequential behavior is valid;
- create-only submission, GitHub ingest/validation, durable state, queue progression, and PASS2=false are proven;
- the downstream stale-visual defect found by live acceptance was fixed and validated by the visual rebuild trigger task;
- accepted PASS 1 state now automatically rebuilds and publishes through the existing GitHub-owned visual/site path;
- no special one-item production mode was introduced.

## ACCEPTED — Progressive PASS 1 visual rebuild trigger fix

Task:
`WORKER_TASK_PROGRESSIVE_PERSONALIZED_DEALS_PASS1_VISUAL_REBUILD_TRIGGER_FIX_01.md`

Report:
`reviews/worker_reports/progressive-personalized-deals-pass1-visual-rebuild-trigger-fix-01.md`

Final status:
`complete_ready_for_director_acceptance`

Director acceptance:
- PASS 1 ingest now triggers the existing GitHub-owned visual rebuild path;
- rebuild occurs after durable ingest completion and reads current canonical state;
- existing concurrency protects closely spaced multi-item ingests from stale overwrite;
- already accepted results were rebuilt and published without another semantic run;
- current visual reconciles at 493 items: 3 fit + 2 incomplete + 488 not-analyzed;
- PASS 1 state/work blobs did not change during activation, proving no new semantic attempts;
- PASS 2 remained inactive;
- normal deployment completed successfully.

Key refs:
- implementation commit `831e39109e6175abb3883be596691d039efc2baf`;
- visual commit `22cc8c47635fb8a6521446a4395eac22460e7e95`;
- build run `35642575257`;
- deploy run `35642669590`.

## ACCEPTED — Progressive personalized deals Phase A

Parent task:
`WORKER_TASK_PROGRESSIVE_PERSONALIZED_DEALS_PHASE_A_IMPLEMENT_01.md`

Narrow continuations:
- `WORKER_TASK_PROGRESSIVE_PERSONALIZED_DEALS_PHASE_A_ACTIVATION_ROUTING_FIX_01.md`
- `WORKER_TASK_PROGRESSIVE_PERSONALIZED_DEALS_PHASE_A_UNRESOLVED_ROW_PRESERVATION_FIX_01.md`

Report:
`reviews/worker_reports/progressive-personalized-deals-phase-a-implement-01.md`

Final status:
`complete_ready_for_director_acceptance`

Director acceptance:
- Phase A is functionally live through the normal GitHub build/deploy path;
- current deterministic source produced 721 progressive candidates;
- one candidate was removed by legitimate deterministic expiry;
- 720 visible unresolved cards were published;
- current live state is 720 × `not_analyzed` / Tier 3;
- processing counts reconcile: total 720, fit 0, not-fit 0, incomplete 0, not-analyzed 720, visible 720;
- unresolved cards contain no unsupported personalized fields;
- tier/status UI regressions passed;
- Pages deployment succeeded;
- activation routing and unresolved-row preservation blockers are resolved;
- no PASS 1/PASS 2 execution or Scheduled ChatGPT run occurred.

Key refs:
- Phase A merge PR #74 / merge `fb54c8463b131dd52fc9cc6b7da96cfd5de1129c`;
- routing fix PR #76 / merge `b7727266543121a62b16fc532eb7e557c251f2fc`;
- row preservation fix PR #77 / merge `481c2ded398fae8ac5e56ed5e372a3b325d8d5a0`;
- full build run `35558666900`;
- deploy run `35558698003`;
- current visual commit `39f42d255e2c737d348ec645903f752a73eee837`.

Next step:
- Phase B item-level PASS 1 implementation, only after explicit user approval;
- PASS 1 must progressively convert Tier 3 items into analyzed fit / analyzed not-fit / incomplete without one item blocking later items;
- PASS 2 remains out of scope until Phase B is accepted.

## ACCEPTED — Progressive personalized deals architecture amendment

Task:
`WORKER_TASK_PROGRESSIVE_PERSONALIZED_DEALS_ARCHITECTURE_AMENDMENT_01.md`

Report:
`reviews/worker_reports/progressive-personalized-deals-architecture-amendment-01.md`

Final status:
`complete_architecture_amendment`

Director acceptance:
- accept the progressive personalized target architecture;
- all current deterministic-eligible games are visible before analysis unless hard-excluded;
- automatic order is:
  1. `analyzed_fit`;
  2. `analysis_incomplete`;
  3. `not_analyzed`;
  while `analyzed_not_fit` is excluded from the normal list;
- tier precedence comes before scoring, so incomplete/unanalysed games never compete numerically with personalized scores;
- PASS 1 is coverage-first and attempts each unresolved item once without deep recovery;
- PASS 2 starts after PASS 1 coverage and retries only incomplete items with one bounded automatic recovery attempt per semantic generation;
- canonical state/progress/validation/retry/counts are item-level and GitHub-owned;
- group-of-three may remain transport-only, but maximal-contiguous-prefix/group all-or-none semantics must not block siblings/later items/site publication;
- chosen semantic path is compatible-cache fast path + lightweight PASS 1 fit analysis + Dossier/deep evidence only for recovery/background enrichment;
- site exposes GitHub-owned counts for total, analysed, fit, not-fit, incomplete/error, not-analysed, plus last successful analysis timestamp and optional PASS 2 pending count;
- `analysis_in_progress` is not a durable user state, avoiding lease/crash complexity and preserving count invariants.

Next step:
- request explicit user approval for Phase A IMPLEMENT only: progressive display + canonical state/count/tier model, before changing the semantic worker itself.

## ACCEPTED — Production architecture simplification review

Task:
`WORKER_TASK_PRODUCTION_ARCHITECTURE_SIMPLIFICATION_REVIEW_01.md`

Report:
`reviews/worker_reports/production-architecture-simplification-review-01.md`

Final status:
`complete_architecture_recommendation`

Director acceptance:
- accept target architecture `Design B — split core deals from enrichment` as the preferred strategic direction;
- core daily deal publication must not require Scheduled ChatGPT/Taste/Dossier completion;
- Dossier/Taste become asynchronous per-item enrichment with explicit pending/stale states;
- one bad enrichment item must not block unrelated deals;
- core availability completeness and enrichment completeness must be separate machine concepts;
- Phase 0 is the priority recovery step: build/publish fresh deterministic core rows even while semantic queue remains open, with no fabricated personalization;
- preserve strict source-integrity/current-offer/business gates and exact validation for any semantic claim actually published;
- use Design C cache-first semantics inside enrichment; use Design D only as Phase 0 recovery posture;
- do not preserve Design A as the target merely by adding more observability/guards.

Important current-state diagnosis from report:
- current pre-AI state has a large unresolved semantic queue while the visible payload contains only a tiny older semantic set refreshed commercially;
- the current global semantic publication gate is therefore structurally capable of withholding useful current deal output while enrichment remains incomplete.

Next step:
- obtain explicit user approval for a bounded Phase 0 IMPLEMENT restoring current deterministic deal publication before deeper enrichment refactor.

## ACCEPTED — Taste dossier Scheduled entrypoint observability preflight

Task:
`WORKER_TASK_TASTE_DOSSIER_SCHEDULED_ENTRYPOINT_OBSERVABILITY_PREFLIGHT_01.md`

Report:
`reviews/worker_reports/taste-dossier-scheduled-entrypoint-observability-preflight-01.md`

Final status:
`complete_architecture_recommendation`

Director acceptance:
- the proposed create-only entry/fail runtime-receipt family is ownership-compatible in principle;
- it would provide GitHub-verifiable binding/terminal observability for the background dossier worker;
- it correctly does not claim to prove full semantic prompt comprehension;
- it requires explicit contract/persistence/workflow changes before implementation;
- it must remain non-authoritative for canonical progress/retry/completeness.

Priority decision:
- do NOT implement this observability mechanism as the next production recovery step;
- under the accepted simplification direction, Scheduled/Dossier work should first be removed from the daily core critical path;
- after Phase 0/Phase 1 architecture is settled, reassess whether this receipt machinery is still needed for background enrichment health, and simplify it if possible.

## ACCEPTED — Taste dossier Scheduled entrypoint ledger diagnostic

Task:
`WORKER_TASK_TASTE_DOSSIER_SCHEDULED_ENTRYPOINT_LEDGER_DIAGNOSTIC_01.md`

Report:
`reviews/worker_reports/taste-dossier-scheduled-entrypoint-ledger-diagnostic-01.md`

Final status:
`complete_narrowed_no_exposed_cause`

Accepted facts:
- canonical prompt is aligned and unambiguously requires the fail-closed ledger;
- the observed early snapshot/binding-change stop is ledger-covered;
- no canonical final-response conflict was found;
- the failed response proves awareness of current binding/stale-evidence rules but does not prove full canonical-prompt loading/application;
- no runtime/tool/truncation/cancellation cause was exposed;
- the actual live Scheduled Task entrypoint/configuration was not inspectable through worker tooling;
- root cause therefore remains `insufficient_observability_to_classify`.

Next step:
- design a minimal GitHub-verifiable observability/acceptance mechanism for the entrypoint -> canonical prompt boundary before another production retry.

## LIVE ACCEPTANCE FAILED — fail-closed ledger not emitted

Observed production result:
- active snapshot `ad93a4484f1c6ceba4ba3d4ef0de681f65fe670ec1ee600e2abc0822b0eec54a`;
- expected sequence remains `g000001`;
- production stopped fail-closed before publication;
- no deterministic artifact was created and canonical progress did not advance;
- worker correctly refused to reuse/rebind evidence from the prior incompatible snapshot;
- worker identified active binding `web-evidence-v2-fail-closed-execution-ledger-v1`;
- however the final response omitted mandatory marker `FAIL_CLOSED_EXECUTION_LEDGER_V1` and omitted the structured material-attempt/budget/next-step accounting required by the active canonical prompt.

Director conclusion:
- repository activation/binding is confirmed current;
- live acceptance of the fail-closed ledger requirement FAILED;
- exact cause of Scheduled Task non-compliance is not yet established;
- do not blind-retry production;
- next work must localize the Scheduled Task entrypoint/prompt-application failure before another production run.

## ACCEPTED — Taste dossier fail-closed execution ledger

Task:
`WORKER_TASK_TASTE_DOSSIER_FAIL_CLOSED_EXECUTION_LEDGER_IMPLEMENT_01.md`

Report:
`reviews/worker_reports/taste-dossier-fail-closed-execution-ledger-implement-01.md`

Final status:
`complete_ready_for_live_acceptance`

Accepted facts:
- fail-closed final response now requires `FAIL_CLOSED_EXECUTION_LEDGER_V1`;
- ledger records current binding, exact stop gate, material attempts, observable results, budget state, next required step and factual non-execution reason;
- evidence retrieval cannot be declared exhausted while a mandatory recovery route remains executable with remaining budget/live binding/no exposed blocker;
- unknown causes remain explicitly unknown; inferred timeout/context/platform blame is forbidden;
- ledger excludes raw feedback, author/profile identity, secrets and private chain-of-thought;
- success path remains compact;
- evidence/schema/strict-validator semantics are unchanged;
- no new durable logging service, queue, retry loop, scheduler or progress owner was added;
- synthetic A/B/C proof distinguishes route-not-run vs route-run-no-item vs route-blocked-by-error;
- LEDGER-01..15 and relevant prior dossier suites passed;
- PR #73 merged as `a5d53a58d92de9066890755b2bb6ae6c19409e80`;
- activation produced atomic pre-AI commit `924673f2a788b52ccd61dbac4b2a844118a6bdf8`;
- fresh active snapshot is `ad93a4484f1c6ceba4ba3d4ef0de681f65fe670ec1ee600e2abc0822b0eec54a`, expected `g000001`;
- Scheduled Task was not run during implementation.

Next step:
- one production `Run now` acceptance on the active snapshot;
- if it stops fail-closed, use the emitted ledger as the authoritative observable execution trace for the next diagnosis.

## ACCEPTED — Hellish Quart Russian retrieval diagnostic

Task:
`WORKER_TASK_TASTE_DOSSIER_HELLISH_QUART_RUSSIAN_RETRIEVAL_DIAGNOSTIC_01.md`

Report:
`reviews/worker_reports/taste-dossier-hellish-quart-russian-retrieval-diagnostic-01.md`

Final status:
`complete_no_repro_current_route_available`

Accepted facts:
- active snapshot remains `3bd2085e...d99b`, expected `g000001`;
- the accepted generic Steam recovery route is still present in the active prompt and applies to Hellish Quart;
- current Steam Store representation reproduces aggregate-only Russian evidence, while Community exposes non-Russian cards;
- direct Russian-filter endpoint variants are not usable through the current direct-open transport;
- the prompt-required generic cross-source pivot currently succeeds for exact appid `1000360`;
- non-profile exact-product `steamstat.io/ru/app/1000360` exposes concrete Russian review cards;
- no stable item locator was exposed, but the existing legal transient-author fallback shape is available without persisting identity;
- Cthulhu vs Hellish first divergence is Steam Store card rendering, not exact-product identity;
- the prior production trace is insufficient to prove whether that invocation actually reached the required cross-source pivot;
- no generic prompt/retrieval-strategy defect was reproduced.

Next step:
- one clean production acceptance retry against the unchanged active snapshot;
- no prompt/contract/runtime change and no manual candidate/progress repair before that retry.

## ACCEPTED — Taste dossier validator ↔ generator parity fix

Task:
`WORKER_TASK_TASTE_DOSSIER_VALIDATOR_GENERATOR_PARITY_FIX_01.md`

Report:
`reviews/worker_reports/taste-dossier-validator-generator-parity-fix-01.md`

Final status:
`complete_ready_for_live_acceptance`

Accepted facts:
- PARITY-01..03 are now explicitly aligned generator-side;
- source locator exact-one / HTTPS / normalized host equality is machine-encoded;
- `multi_source` now explicitly requires `single_source_reason:null`;
- exact-app Steam Store fallback parent now allows only `steam_reviews` or `store_user_reviews`;
- strict validator semantics were unchanged;
- PARITY-FIX-01..12 and prior focused dossier suites passed;
- PR #70 merged as `505c1adbd48eeaa2100148947cbe56bd881f4f76`;
- normal activation succeeded via run `35500644784`, commit `cf8467d65691312efe55efd76979cc74ff50c50d`;
- fresh active snapshot is `3bd2085e4a4a157aa0edadfeabbdcc36786228787016f373189d71d12da8d99b`, expected `g000001`;
- previous snapshot became stale/inert through normal binding compatibility;
- no manual progress/recovery surgery occurred;
- Scheduled Task was not run during implementation.

Next step:
- one clean production `Run now` acceptance on the active snapshot;
- keep the worker chat until live acceptance is observed.

## ACCEPTED — Taste dossier validator ↔ generator parity audit

Task:
`WORKER_TASK_TASTE_DOSSIER_VALIDATOR_GENERATOR_PARITY_AUDIT_01.md`

Report:
`reviews/worker_reports/taste-dossier-validator-generator-parity-audit-01.md`

Final status:
`complete_confirmed_parity_gaps`

Accepted findings:
- PARITY-01: source locator serialization is under-specified generator-side; strict requires exactly one of `url/public_ref`, HTTPS for URL, and exact normalized URL host equality in `domain`;
- PARITY-02: for `source_mix_status:"multi_source"`, strict requires `single_source_reason:null`, but generator-facing layers do not state the converse-null invariant;
- PARITY-03: exact-app Steam Store fallback parent is accepted only with `source_type:"steam_reviews"` or `"store_user_reviews"`; current generator-facing wording leaves other player-feedback source types seemingly legal;
- identity-provenance control case is now aligned and was not reopened;
- GitHub-only transport/progress defensive checks were correctly excluded;
- no speculative future/retrieval findings were promoted.

Recommended next step:
- one bounded IMPLEMENT covering only PARITY-01..03, aligning generator-facing contracts/tests to existing strict validator semantics;
- do not change validator semantics, ownership, queue/retry/checkpoint architecture or production state;
- keep production `Run now` paused until that bounded fix is accepted.

## ACCEPTED — Taste dossier identity provenance generation fix

Task:
`WORKER_TASK_TASTE_DOSSIER_IDENTITY_PROVENANCE_GENERATION_FIX_01.md`

Report:
`reviews/worker_reports/taste-dossier-identity-provenance-generation-fix-01.md`

Final status:
`complete_ready_for_live_acceptance`

Accepted facts:
- worker prompt/schema now explicitly require at least one exact-product identity provenance source with `evidence_role:"identity"`;
- strict validator was not weakened and remains authoritative;
- focused and prior dossier guard suites passed;
- implementation PR #67 merged as `f0a42cd2c870bbc013c07901b86ae21bfef4bc98`;
- normal activation succeeded via run `35493204897`, commit `d174f1652581b3ef0c633fc9da22d0533b5abdd6`;
- fresh active snapshot is `905bddbce50fc8fd319465e3e68450e9cd7f0b2edc53c8a1a687466372f4d384`, expected `g000001`;
- old invalid snapshot `533abb9b...8378d` candidates were quarantined unchanged by GitHub-owned activation/recovery;
- Scheduled Task was not run during implementation.

Next step:
- one clean production `Run now` acceptance on the active snapshot;
- keep the worker chat until that live acceptance is observed.

## ACTIVE — Steam review dossier persistence bridge
Task:
`WORKER_TASK_TASTE_STEAM_REVIEW_DOSSIER_PERSISTENCE_BRIDGE_01.md`

Task ID:
`taste-steam-review-dossier-persistence-bridge-01`

Status:
`authorized_ready_for_worker`

Mode:
`IMPLEMENT`

Worker slot:
`ЧАТ 2` — continue in the existing dossier chat because this is the direct follow-up to the failed production validation.

User authorization:
- user explicitly approved sending the discovered persistence/write-back defect for repair.

Verified production-validation facts:
- fixed daily full snapshot is now real and contains 591 required dossier items;
- current durability checkpoint contains 10 items;
- `full_backlog_complete=false`;
- scheduled ChatGPT can read/prepare the checkpoint but cannot execute the canonical dossier ingest script through its current GitHub action surface;
- no partial write occurred, so the same snapshot/checkpoint remains authoritative;
- `ingest-taste-batch.yml` belongs to Taste Semantic Producer and must remain untouched.

Goal:
- add the smallest repository-defined submission bridge that the existing scheduled ChatGPT task can actually call;
- keep validation, canonical dossier persistence, snapshot advancement and completeness GitHub-owned;
- reuse canonical dossier ingest logic rather than duplicating it;
- prove the real bridge shape in GitHub-hosted acceptance before another production `Run now`;
- do not process the real 591-item backlog in the worker task.

Expected report:
`reviews/worker_reports/taste-steam-review-dossier-persistence-bridge-01.md`

Allowed final statuses:
- `complete_ready_for_user_run_now_validation`
- `needs_user_decision`
- `blocked`

## IMPLEMENTED, PRODUCTION VALIDATION EXPOSED NEXT GAP — daily full-backlog Steam review dossier control plane
Task:
`WORKER_TASK_TASTE_STEAM_REVIEW_DOSSIER_CONTROL_PLANE_REFRESH_01.md`

Report:
`reviews/worker_reports/taste-steam-review-dossier-control-plane-refresh-01.md`

Implementation status:
`complete_ready_for_user_run_now_validation`

Accepted implementation facts:
- one fixed daily GitHub-prepared full backlog replaces checkpoint-as-scope behavior;
- checkpoint size 10 is durability only, never quota;
- same-snapshot checkpoint/resume is implemented;
- daily preparation is wired into the existing pre-AI control-plane path;
- implementation PR #18 / merge `efc754a094199a8c41ae686494c8f2a5e4741cef`;
- durable report closeout PR #19 / merge `e64a77f3804832c9b7e16fc642293c5b33b33847`.

Real `Run now` then proved the snapshot/scope layer works but exposed a separate missing write-back bridge: scheduled ChatGPT had no available action to invoke canonical dossier ingest/persistence. The active persistence-bridge task owns that defect.

## ACCEPTED — full Steam review dossier backlog scope implementation
Task:
`WORKER_TASK_TASTE_STEAM_REVIEW_DOSSIER_FULL_BACKLOG_01.md`

Report:
`reviews/worker_reports/taste-steam-review-dossier-full-backlog-01.md`

Final status:
`complete_ready_for_user_run_now_validation`

Accepted facts:
- full eligible Taste dossier scope is no longer limited to the 10-item active Taste semantic pin;
- semantic pin remains downstream-only;
- fresh dossiers are reusable;
- non-Taste/base-support-only rows are excluded;
- regression coverage proved >10 scope and durable checkpoint continuation;
- implementation reached `main` via PR #16 / merge `ecde503c6b74aa964e7b331da009f87af8d0b3cd`.

## ACCEPTED — Steam review dossier preparer mechanism
Task:
`WORKER_TASK_TASTE_STEAM_REVIEW_DOSSIER_PREPARER_01.md`

Report:
`reviews/worker_reports/taste-steam-review-dossier-preparer-01.md`

Final status:
`complete_ready_for_separate_scheduler_and_clean_throughput_measurement`

Accepted facts:
- compact neutral Steam dossier schema implemented;
- Russian + non-Russian review lanes implemented;
- default TTL 20 days, configurable;
- GitHub owns validation/persistence/cleanup;
- downstream Taste input remains fail-closed.

## LIVE — existing dossier Scheduled Task
Title:
`Taste Steam Review Dossier`

State:
- task exists;
- first historical real run generated/persisted 10 dossiers under the older route;
- the latest validation now sees the correct fixed full snapshot: 591 required items, 10-item current checkpoint;
- latest run did not persist/advance because no callable repository ingest bridge was exposed to the scheduled ChatGPT runtime;
- no partial write occurred and the same checkpoint remains authoritative;
- do not press `Run now` again until the active persistence-bridge implementation is accepted by Director.

## PAUSED — normal ChatGPT/Taste mechanism + clean throughput measurement
Task:
`WORKER_TASK_TASTE_NORMAL_SEMANTIC_PRODUCER_01.md`

Task ID:
`taste-normal-semantic-producer-01`

Previous measurement evidence:
- 50 durably accepted semantic work-items total;
- only 30 were full game fit evaluations and 20 were negative-analysis follow-ups;
- therefore that historical run is not the final clean full-game capacity benchmark.

Status:
`paused_until_dossier_end_to_end_production_path_is_user_validated`

Worker slot:
`ЧАТ 1` may be reused later with a fresh chat if the old context is no longer useful.

When resumed:
- run a NEW clean throughput benchmark using fresh dossier-backed inputs;
- checkpoint size 10 is measurement/durability only, never a production limit;
- record exact timing/checkpoints/stop reason;
- do not choose the final production limit automatically;
- age-priority remains separate.

Expected report remains:
`reviews/worker_reports/taste-normal-semantic-producer-01.md`

## NORMAL TASTE SCHEDULED TASK — still old canary
Existing task:
- title `Taste Semantic Producer`;
- id `6aa032f37e688191a5c9a1a83f91c5d9`;
- current UI prompt is still the old one-game Chernobylite canary;
- user screenshot shows daily schedule at 23:00 Samara time;
- keep unchanged during dossier repair.

Do not reconfigure it until dossier production is validated and a later clean throughput measurement plus separate user production-limit decision are complete.

## DEFERRED — Taste queue age-priority ordering
Task:
`WORKER_TASK_TASTE_QUEUE_AGE_PRIORITY_ORDER_01.md`

Status:
`deferred_separate_do_not_block_throughput_measurement`

Required ordering when separately authorized later:
1. never successfully canonically Taste-checked;
2. then previously checked from oldest successful canonical Taste evaluation to newest.

## ACCEPTED — real Steam partial-publish production refresh
Task:
`WORKER_TASK_STEAM_PARTIAL_PUBLISH_PRODUCTION_REFRESH_01.md`

Report:
`reviews/worker_reports/steam-partial-publish-production-refresh-01.md`

Final status:
`complete_with_problem_entries_for_separate_review`

Verified production result:
- workflow run `34643249267` success;
- 17,299 observed / 17,299 reported;
- 17,287 processed successfully;
- shortlist 676;
- 12 isolated review-enrichment problems;
- 0 segment/system failures.

Do not investigate those 12 now unless the user changes priority.

## ACCEPTED — read-only architecture review
Task:
`WORKER_TASK_CODE_ARCHITECT_SYSTEM_REVIEW_01.md`

Report:
`reviews/worker_reports/code-architect-system-review-01.md`

Final status:
`review_complete_recommendations_ready`

No blocking structural issue was found. Architecture cleanup recommendations remain non-blocking/deferred while operational Taste/dossier work is priority.

## QUEUED LATER
- `WORKER_TASK_STEAM_SERVER_SIDE_PREFILTER_OPTIMIZATION_01.md`
- `WORKER_TASK_STEAM_ERROR_NOTIFICATION_WATCH_01.md`
- `WORKER_TASK_GIVEAWAY_DECOUPLE_FROM_STEAM_CRAWL_01.md`
- `WORKER_TASK_GIVEAWAY_ITAD_IDENTITY_IMPLEMENT_01.md`
- `WORKER_TASK_ARCHITECTURE_RECOMMENDATIONS_FOLLOWUP_01.md`

`WORKER_TASK_PUBLICATION_FRESHNESS_SENTINEL_IMPLEMENT_01.md` remains superseded by user decision.

## Proactive Project Auditor — standing role
Protocol:
`PROACTIVE_PROJECT_AUDITOR_PROTOCOL.md`


## DIRECTOR AUTHORIZATION UPDATE — 2026-10-21 (supersedes older ON HOLD for new V2 only)

### AUTHORIZED_READY_FOR_WORKER — Research Notes V2 → autonomous Assembly IMPLEMENT
- Task ID: `research-assembly-notes-v2-autonomous-assembly-implement-01`
- Task file: `WORKER_TASK_RESEARCH_ASSEMBLY_NOTES_V2_AUTONOMOUS_ASSEMBLY_IMPLEMENT_01.md` (in main)
- Worker: СУЩЕСТВУЮЩИЙ ЧАТ 3, direct continuation after START BLOCKED
- User authorization: explicitly approved implementing audit PR #235, no live semantics.
- Dependencies: PR #235 architectural report, QA PR #232; these are read-only inputs, not merges.
- Previous `ON HOLD` for separate PR #232-only multipublish remediation remains; it does NOT block the newly authorized versioned V2 implementation. No PR #232 merge.
- No production, real Research/Assembly, schedules or activation.

### AUTHORIZED_READY_FOR_WORKER — isolated site publication resilience IMPLEMENT
- Task ID: `site-publication-independent-failure-isolation-implement-01`
- Task file: `WORKER_TASK_SITE_PUBLICATION_INDEPENDENT_FAILURE_ISOLATION_IMPLEMENT_01.md`
- Worker: НОВЫЙ ЧАТ 1, separate physical conversation after PR #236 read-only investigation
- User authorization: explicit decision to fix unrelated checks blocking safe paid publication.
- Dependencies: PR #236 read-only report and current site resilience/ownership contracts.
- Critical paid-data, source and receipt gates remain fail-closed. PR-only development and independent QA before merge or Deploy.


## DIRECTOR AUTHORIZATION — 2026-10-22: ЧАТ 4 governance safe fixes (A; B design only)

- **Task ID:** `director-governance-safe-fixes-chat4-01`; **task:** `WORKER_TASK_DIRECTOR_GOVERNANCE_SAFE_FIXES_CHAT4_01.md`; **worker:** СУЩЕСТВУЮЩИЙ ЧАТ 4, continuation after START BLOCKED; **status:** active/authorized, user explicitly requested launch.
- **Scope:** fix strict Director task registry failures (including `recent_completion`), investigate Deploy visual mailing Actions #39647198011, align contradictory chat-count instructions and merge checks; prepare a compact Variant B design, not full migration.
- **Boundaries:** separate draft PR and CI only; no real Deploy, Research/Assembly, production writes, merge or Scheduled Tasks. PR #238 and #239 owned by other chats; do not alter them.
- **Acceptance:** exact-HEAD CI and independent Director review, worker report `reviews/worker_reports/director-governance-safe-fixes-chat4-01.md`.

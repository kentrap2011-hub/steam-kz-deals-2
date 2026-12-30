# PROJECT_DECISIONS

Долговечный журнал **почему** в проекте приняты неочевидные продуктовые и архитектурные решения.

`PROJECT_RULES.md` отвечает на вопрос **что должно быть**.
`config/*.json` отвечает на вопрос **как это формально задано машине**.
`PROJECT_ROUTES.md` отвечает на вопрос **где это реализовано и как быстро туда попасть**.
`PROJECT_DECISIONS.md` отвечает на вопрос **почему правило именно такое, какую проблему оно решает и какие альтернативы были сознательно отвергнуты**.

## Как вести журнал

- Добавлять сюда каждое подтверждённое пользователем решение, если его смысл не очевиден из самого правила или если будущий разработчик/чат вполне может решить, что это ошибка.
- Не писать сюда каждую мелкую техническую правку. Нужны именно решения, понимание причины которых важно для будущих изменений.
- Для каждого решения фиксировать: дату, статус, правило, причину, сознательно отвергнутую альтернативу/ловушку и основные места реализации.
- Если решение меняется, старую запись не удалять молча: пометить `superseded` и сослаться на новое решение. Так можно понять эволюцию логики без чтения истории чатов и коммитов.
- При вопросе «почему код/сортировка устроены именно так?» сначала проверить релевантное решение здесь, а уже потом исследовать историю Git.

---

## DIRECTOR-QA-OPT-IN-20261201 — Отменить обязательную независимую проверку PR по классу риска

**Дата:** 2026-12-01
**Статус:** прямо утверждено пользователем; действует после принятия изменения правил в main.

**Решение:** директор **не должен назначать отдельный независимый QA-чат автоматически** только потому, что изменение относится к L2/L3, затрагивает GitHub/Deep или меняет сами директорские правила. Оценивать конкретные реальные пути возникновения ущерба, наличие прав для такого пути, включённость компонента и фактическую материальную дельту. При зелёных обязательных CI и подтверждённом пользовательском разрешении принимать PR, если нет убедительно применимого существенного дефекта. Независимая QA — только если пользователь отдельно попросил её или согласился проверить адресный подтверждённый риск.

**Причина:** независимая L3 QA [PR #526](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/526) сначала посчитала блокерами два сценария для неактивного V3: delete/re-add того же пути автором с Git write и просроченный без обычной смены manifest. После выяснения реальных предпосылок обе находки переклассифицированы как nonblocking; итог PASS без исправлений. Формальный L3-маркер приводил к лишним повторным задачам и откладывал уже разрешённое объединение source [PR #513](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/513).

**Сохраняются:** обязательный exact-HEAD CI, права на merge, точное согласие пользователя на scope, оценка материальной дельты и реалистичных рисков, stop при доказанном опасном дефекте, отдельное разрешение на production/deploy/semantic или расширение прав. Если достижимый существенный вред подтверждается конкретным путём и доказательствами, устранить его или получить отдельное явное решение пользователя о риске. Сама по себе зелёная CI не гарантирует безопасность.

**Сознательно отменено:** «L2/L3 всегда требуют независимой QA» и «даже текстовая правка полномочий merge требует независимой QA». Запрошенная пользователем проверка по-прежнему возможна; её вывод следует оценивать по фактам, а не только по метке PASS/FAIL.

**Канонические места:** `DIRECTOR_PROTOCOL.md` §1 (MERGE / Post-IMPLEMENT / governance change) и `CHAT_PROTOCOL.md` PRE-SEND. Исторические отдельные QA-задачи не отменяются задним числом.

---

## STEAM-DLC-SCOPE-002 — Приостановить самостоятельный поиск DLC до подключения купленных игр

**Дата:** 2026-11-09  
**Статус:** пользователь одобрил изменение; отдельный source PR и GitHub CI, production-активация требует принятия PR.

**Правило:** для текущего Steam KZ paid source искать только подходящие игры (`App_`) и независимые комплекты (`Sub_`) из подтверждённого текущего `category1=998` с прежними KZT/скидочными/качественными фильтрами. Дорогой `appdetails`-обход родительских связей и самостоятельные карточки DLC не выполнять. Содержимое комплектов (включая DLC как часть комплекта) продолжать проверять старым независимым маршрутом. Возврат поиска DLC — отдельная будущая задача после подключения списка **принадлежащих пользователю** базовых игр.

**Почему:** 2026-11-09 завершённый полный Steam KZ сбор дал 907 платных предложений, в том числе 528 DLC; 365 игр и 14 `Sub_` остаются без DLC. Обход связанных DLC занял 2817.441 с из 3045.632 с; сейчас он не учитывает владение игрой. Подтверждённый read-only тест на сохранённом снимке [PR #427](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/427), [CI run 42678253183](https://github.com/kentrap2011-hub/steam-kz-deals-2/actions/runs/42678253183) проверил 379/379 оставшихся идентичностей/цен/скидок и работу реального family resolver без DLC. Ускорение нового production run ещё НЕ измерено.

**Компромисс:** пропадают самостоятельные предложения всех DLC, включая сюжетные, пока основная игра не учтена как купленная. Это осознанное изменение продуктового охвата, а не доказательство, что DLC не имеют ценности. Ранее одобренный широкий поиск DLC в `WORKER_TASK_STEAM_DISCOVERY_SCOPE_REDUCTION_IMPLEMENT_01.md` и `WORKER_TASK_STEAM_DISCOVERY_50_PERCENT_DISCOUNT_TOP100_IMPLEMENT_01.md` **superseded только в части самостоятельного DLC** этим новым пользовательским решением.

**Безопасность:** явно сменить `config/mailing_policy.json#paid_discovery.source_scope_contract` и `dlc_discovery` вместе с collector и validators; `relation_complete` не считать доказанным, когда запросы связей не выполнялись. При первом новом complete source необходимо полностью перестроить mailing/pre-AI/visual с новым поколением и исключить прежние DLC из актуального каталога без удаления семантической истории/кешей. Запрещено объявлять тестовый PR живой production-активацией; запрещено повторно запускать долгий Steam collector в рамках офлайн-теста. Старые строгие проверки DLC-родителей остаются как неактивная регрессия будущей отдельной задачи.

**Код:** `config/mailing_policy.json`, `scripts/steam_production.py`, `scripts/steam_targeted_paid_lanes.py::current_standalone_dlc_offers`, `scripts/steam_partial_publish_runner.py`, `scripts/test_steam_targeted_paid_lanes.py`, `scripts/validate_mailing_policy.py`.

---

## STEAM-DLC-PARENT-001 — Родитель DLC определяется полем Steam fullgame.appid

**Дата:** 2026-11-07
**Статус:** пользователь одобрил изменение; source PR ожидает независимой проверки, в main не принято.

**Решение:** собственное каноническое поле `data.fullgame.appid` из KZ Steam appdetails конкретного DLC является главным свидетельством **непосредственного** родителя. Списки `dlc` родителей и основной игры служат для конечного обнаружения AppID, но не могут опровергать явно указанного родителя. Если промежуточный DLC своим `fullgame.appid` указывает на допущенную основную игру, оба дополнения относятся к этой основной игре (в пределах существующего двухуровневого discovery). Чужие упоминания DLC в списках других roots не создают ложных родительских связей и не обрывают обработку правильной основной игры. Если проследить `fullgame` до допустимой root невозможно, DLC не включается в платную подборку. Для старых Store-ответов без `fullgame` сохраняется прежняя осторожная атрибуция по прямому root-list; вложенные DLC без `fullgame` не получают вымышленного родителя.

**Основание:** ограниченная живая GitHub Actions диагностика [run 42398758928](https://github.com/kentrap2011-hub/steam-kz-deals-2/actions/runs/42398758928) получила для `235960` родителя `201310`, а для `201310` — `2820`. При этом root `2820` перечисляет `235960`, но `201310` в своём `dlc` не перечисляет `235960`. Требование зеркального списка ошибочно блокировало весь сбор. [Диагностический PR #415](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/415) — **не merge**.

**Не делать:** не изменять строгую идентичность AppID и корневой `type=game`, не угадывать родителя по названиям или чужим root-list, не расширять discovery до третьей глубины, не ослаблять KZT-цены / скидку / регион и не превращать бесплатный или неценовой DLC в платную карточку. Двухуровневая цепочка строится только из уже полученных API records в пределах подходящих roots.

**Основные места:** `scripts/steam_targeted_paid_lanes.py::discover_dlc_for_bases`, `scripts/test_steam_targeted_paid_lanes.py`; `config/mailing_policy.json#paid_discovery`, `config/execution_ownership_contract.json`.

---

## STEAM-ALIAS-001 — Проверенный алиас основной игры не является отдельным DLC

**Дата:** 2026-11-06  
**Статус:** пользователь одобрил точечный IMPLEMENT; реализация в отдельном PR, не принята production.

**Решение:** когда `Steam appdetails` по *первому уровню* `dlc` из ранее проверенной допустимой основной игры возвращает `type=game` и **другой** `steam_appid`, исключить запрошенный ID из DLC-кандидатов только при строгом доказательстве: исходный ID указан единственным проверенным root game, возвращённый canonical ID точно равен этому root, а сам canonical-ответ ещё раз включает исходный ID в своём валидном списке `dlc`. Никаких static whitelist, переноса цен/скидок или расширения обхода.

**Почему:** фактический KZ Steam API для `1697640` вернул `success=true`, `type=game`, `name=Dying Light`, `steam_appid=239140` и `dlc` с `1697640`. Обычная глобальная проверка ID правильно отказала на такой записи и заблокировала всю публикацию. Запись — альтернативная идентичность основной игры в отношении DLC, не самостоятельная оферта.

**Не делать:** не отключать `_check_fetched_identity`, не принимать несовпадение по одному названию, не превращать `239140` в цену `1697640`, не обходить ambiguity у нескольких root или невозможность доказать обратную связь, не разрешать alias во второй глубине без отдельного доказательства.

**Основные места:** `scripts/steam_targeted_paid_lanes.py` (`get_appdetails`, `_is_verified_listed_base_alias`, `discover_dlc_for_bases`), `scripts/test_steam_targeted_paid_lanes.py`, `reviews/worker_reports/steam-listed-base-alias-1697640-implement-01.md`.

---

## RANK-001 — Только одна финальная формула `priority_rank`

**Дата:** 2026-08-30
**Статус:** implemented in production path; regression verified, full payload rebuild pending external history gate

**Решение:** pipeline может иметь несколько стадий enrichment/refinement, но итоговый `priority_rank` должен вычисляться одной канонической policy-driven формулой только после завершения всех refinement-факторов.

**Почему:** исторически `build_daily_visual_payload.py` уже сортировал игры, после чего добавленный позднее `refine_visual_ranking.py` уточнял fit/риски/практические признаки и сортировал второй раз другой формулой. Сам путь `builder → refiner` был намеренным, потому что после refinement порядок действительно нужно пересчитать. Ошибка состояла не в двух стадиях, а в двух независимых источниках правил сортировки, которые со временем разошлись.

**Не делать:** не удалять полезный refinement только ради «одной сортировки» и не оставлять две полные sort-key функции в production path.

**Основные места:** `config/final_ranking_policy.json`, `scripts/build_final_visual_payload.py`, `scripts/priority_ranking.py`, `.github/workflows/build-daily-visual-payload.yml`.

---

## RANK-002 — Срочность окончания скидки выше автоматического качества рекомендации

**Дата:** 2026-08-30
**Статус:** implemented and regression verified

**Решение:** среди уже прошедших taste/commercial eligibility игр самый верхний автоматический слой сортировки: `скидка заканчивается сегодня → завтра → позже/срок неизвестен`.

**Почему:** даже не самая сильная игра из текущего списка может стать практически более важной для просмотра, если пользователь иначе не успеет дойти до неё до окончания акции. Задача очереди — не только абстрактно назвать лучшую игру, но и не дать пропустить исчезающее предложение.

**Граница:** срочность не спасает игру ниже taste threshold, символическую скидку, превышение бюджета или уже закончившуюся акцию. Неизвестная дата не штрафуется — просто не получает подтверждённый срочный приоритет.

**Основные места:** `PROJECT_RULES.md`, `config/final_ranking_policy.json`, `scripts/priority_ranking.py`, `scripts/validate_priority_ranking.py`.

---

## RANK-003 — Смешанная группа «вкус + выгодность» остаётся главным обычным качественным слоем

**Дата:** 2026-08-30
**Статус:** superseded by RANK-010 for final ordering

**Решение:** качественный `priority_bucket` по-прежнему реализует согласованную матрицу примерно 60% taste / 40% deal и остаётся главным обычным качественным слоем, но после срочности и серьёзного подтверждённого риска согласно RANK-009.

**Почему:** скидка, wishlist, ачивки и другие признаки не должны превращать слабое вкусовое попадание в более важную покупку, чем существенно более подходящая игра. Срочность отвечает за риск физически потерять предложение, а серьёзный подтверждённый риск — за ситуацию, когда формально выгодная покупка с высокой вероятностью даст плохой пользовательский опыт.

**Не делать:** не заменять качественную матрицу скрытым числовым score без отдельного согласования.

**Замена:** RANK-010 вводит отдельно согласованный **прозрачный** числовой score, который пользователь видит целиком и который реально определяет финальный порядок. `priority_bucket` остаётся eligibility/explanation context, но больше не является скрытым final-sort слоем.

**Основные места:** `PROJECT_RULES.md`, `config/final_ranking_policy.json`, `config/mailing_policy.json -> sorting.qualitative_priority_buckets`.

---

## RANK-004 — Прямую оценку пользователя не учитывать второй раз после `priority_bucket`

**Дата:** 2026-08-30
**Статус:** principle retained; final mechanism superseded by RANK-010

**Решение:** direct user evidence может корректировать `fit`, после чего пересчитывается коммерческая ветка и `priority_bucket`; отдельного следующего слоя `direct_user_evidence` в final sort быть не должно.

**Почему:** иначе один и тот же вкусовой сигнал учитывается дважды: сначала меняет fit/bucket, затем ещё раз двигает игру внутри bucket.

**После RANK-010:** принцип «один сигнал — один вклад» сохраняется. Если есть точная прямая пользовательская оценка, она становится источником taste-score и не получает отдельного дополнительного бонуса поверх него.

**Основные места:** `scripts/refine_visual_ranking.py`, `scripts/priority_ranking.py`, `config/final_ranking_policy.json`.

---

## RANK-005 — Подтверждённые персональные/Windows-риски раньше wishlist и цены

**Дата:** 2026-08-30
**Статус:** risk principle retained; precedence mechanism superseded by RANK-010; confirmed Windows fact acquisition still missing

**Решение:** учитывать **серьёзные подтверждённые** персональные и практические риски, включая реальные проблемы запуска на современной Windows. По RANK-009 этот слой теперь стоит даже раньше смешанной группы «вкус + выгодность». Средние/слабые эвристические риски остаются описательными и сами по себе не должны обгонять группу приоритета, wishlist или коммерческую выгоду.

**Почему:** хорошая скидка мало полезна, если у игры есть подтверждённая проблема, которая существенно ухудшит сам опыт или потребует заметных ручных исправлений.

**После RANK-010:** риск не является отдельным скрытым lexicographic слоем; он видимым штрафом входит в персональную часть score. Базовые ориентиры: серьёзный персональный риск `−10`, подтверждённая серьёзная Windows-проблема `−12`, конкретные числа живут только в policy-конфиге.

**Windows-уточнение:** строка Steam с XP/7/8 сама по себе не является доказательством проблемы — у старых игр требования часто просто не обновлялись. Такая строка только запускает/мотивирует дополнительную проверку. Понижение допустимо лишь при подтверждённой фактической ориентации ниже Windows 10, необходимости патчей/compatibility mode/ручных fixes или известных проблемах современной Windows.

**Текущая техническая граница:** production ranking нейтрализует одну только legacy Steam label и умеет понизить `known_fix_required`, `confirmed_pre_windows_10_target`, `serious_problem`. Но отдельный канонический автоматический источник, который надёжно получает эти подтверждённые Windows-факты, ещё не реализован.

**Основные места:** `PROJECT_RULES.md`, `config/final_ranking_policy.json`, `scripts/refine_visual_ranking.py`, `scripts/priority_ranking.py`, `scripts/validate_priority_ranking.py`.

---
## RANK-006 — Wishlist важен, но ограничен

**Дата:** 2026-08-30
**Статус:** principle retained; final mechanism superseded by RANK-010

**Решение:** после серьёзных рисков и группы приоритета wishlist даёт заметный приоритет уже допустимому кандидату.

**Почему:** wishlist — прямой сигнал предварительного интереса пользователя, но не доказательство вкусового соответствия и не повод обходить eligibility/budget/deal gates.

**После RANK-010:** wishlist — ограниченный видимый бонус внутри персональной части score; стартовое значение `+4/4` задаётся только в `config/final_ranking_policy.json`.

**Не делать:** wishlist не должен сам включать игру в список и не должен обходить eligibility/budget/deal gates.

**Основные места:** `PROJECT_RULES.md`, `config/final_ranking_policy.json`, `scripts/priority_ranking.py`.

---

## RANK-007 — Размер скидки важнее качества относительно исторического минимума

**Дата:** 2026-08-30
**Статус:** superseded by RANK-011

**Решение:** внутри одинаковых expiry/risk/bucket/wishlist условий сначала сравнивать `discount_percent`, и только потом `price_quality_vs_history`.

**Почему:** у новой игры даже обычные −20% часто автоматически являются историческим минимумом просто потому, что история цены короткая. Если history quality поставить раньше процента скидки, такой технический `record` получает слишком сильное преимущество над старой игрой с действительно крупной скидкой, например −70%.

**Сознательно отвергнуто:** порядок `history_quality → discount_percent`.

**Замена:** по RANK-011 процент скидки вообще не даёт баллов. Коммерческий score использует абсолютную экономию в рублях, текущую цену и историю цены как три отдельные видимые компоненты.

**Основные места:** `config/final_ranking_policy.json`, `scripts/priority_ranking.py`, `scripts/validate_priority_ranking.py`.

---

## RANK-008 — Достижения и длительность только поздние различители близких кандидатов

**Дата:** 2026-08-30
**Статус:** principle retained; lexicographic mechanism superseded by RANK-010; achievement strength refined by RANK-012

**Решение:** после скидки, истории и текущей цены учитывать achievement quality; duration — ещё позже как самый слабый дополнительный критерий перед title.

**Почему:** наличие/качество Steam Achievements важно пользователю, но не должно обгонять существенно более выгодную покупку. Длительность ещё менее фундаментальна и нужна только для очень близких вариантов.

**После RANK-010:** достижения и длительность становятся небольшими видимыми компонентами персональной части score вместо отдельных скрытых tie-break слоёв.

**Основные места:** `PROJECT_RULES.md`, `config/final_ranking_policy.json`, `scripts/priority_ranking.py`.

---

## RANK-009 — Серьёзный подтверждённый риск важнее смешанной группы «вкус + выгодность»

**Дата:** 2026-08-30
**Статус:** superseded in final mechanism by RANK-010; rationale preserved

**Решение:** после срочности окончания скидки сравнивать серьёзный подтверждённый персональный/практический риск и только затем `priority_bucket`. Средние и слабые риски на этом раннем слое остаются нейтральными.

**Почему:** `priority_bucket` смешивает вкусовое соответствие с коммерческим вердиктом. На реальном примере `Seraph's Last Stand` против `High On Life` очень дешёвая Seraph получила более сильную группу покупки (`МОЖНО БРАТЬ`), хотя у неё подтверждён высокий персональный риск однообразного повторения; High On Life находится в wishlist, имеет лучший вкусовой порядок и не имеет серьёзного подтверждённого риска, но была ниже из-за более слабого коммерческого вердикта (`ЛУЧШЕ ЖДАТЬ`). Это означает, что выгодность покупки могла перекрыть важный сигнал о том, насколько сама игра вероятно понравится.

**После RANK-010:** исходная проблема решается не перестановкой скрытых слоёв, а прозрачным score: taste, wishlist, риск, цена, экономия и история видны отдельно и складываются в тот же итоговый балл, по которому реально сортируется очередь.

**Основные места:** `config/final_ranking_policy.json`, `scripts/priority_ranking.py`, `scripts/validate_priority_ranking.py`, `PROJECT_RULES.md`.

---

## RANK-010 — Финальный рейтинг 0–100 должен быть прозрачным и настраиваемым из одного конфига

**Дата:** 2026-08-30
**Статус:** implementation in progress

**Решение:** после eligibility финальный обычный приоритет определяется числовым `total_score` 0–100. Стартовое распределение: до 60 баллов за персональную ценность и до 40 за выгодность покупки. Срочность окончания акции остаётся отдельным верхним слоем вне 100 баллов; `manual_end_at` остаётся UI override поверх всего автоматического порядка.

**Почему:** lexicographic сортировка делала реальный вклад факторов непрозрачным: было трудно понять, почему игра выше другой, и трудно безопасно скорректировать относительную силу скидки, риска, wishlist и других сигналов. Пользователь должен видеть на карточке тот же score и те же компоненты, которые реально определяют порядок.

**Настраиваемость:** все веса, штрафы, пороги и таблицы начисления должны жить только в `config/final_ranking_policy.json`. Python читает конфиг и не содержит независимой копии чисел. Изменение веса/порогов должно менять score без переписывания scorer-кода.

**Taste-архитектура:** semantic layer по мере обновления должен сохранять нормализованные price-blind taste factors 0–100, не зависящие от текущих весов. GitHub применяет веса. Поэтому изменение, например, `gameplay_mastery 18 → 15`, не требует повторной AI-оценки уже детализированной игры. Старые записи без factor vector временно используют явно видимый `legacy_coarse_fit`, чтобы не изображать точность, которой в старом cache нет.

**Не делать:** не добавлять декоративный score поверх другой скрытой сортировки; не дублировать веса в Python/JS; не пересчитывать semantic taste только из-за изменения веса.

**Основные места:** `config/final_ranking_policy.json`, `scripts/priority_ranking.py`, `scripts/validate_priority_ranking.py`, `web/app.js`.

---

## RANK-011 — Скидочную выгоду считать по рублям экономии, а не по проценту скидки

**Дата:** 2026-08-30
**Статус:** implemented in scorer/config; regression added, production rebuild pending

**Решение:** компонент выгодности акции считает `savings_rub = max(0, original_price_rub - current_price_rub)`. `discount_percent` остаётся только отображением/контекстом и сам по себе не добавляет score. Стартовый максимум компонента экономии — 20 баллов; все рублёвые диапазоны задаются только в policy-конфиге.

**Почему:** одинаковый процент не означает одинаковую экономическую выгоду. Скидка 50% на игру 60 ₽ экономит всего 30 ₽, а 50% на игру 6000 ₽ экономит 3000 ₽. Давать им одинаковый вклад в рейтинг искажает ценность акции.

**Граница:** текущая цена остаётся отдельным компонентом (`до 12`), поэтому абсолютная экономия не означает, что дорогая после скидки игра автоматически становится хорошей покупкой. Eligibility/budget gates применяются до score и не обходятся большой экономией.

**Регрессия:** 60→30 ₽ при 50% получает 0/20 по текущей стартовой таблице, 6000→3000 ₽ при тех же 50% — 19/20; изменение одного только `discount_percent` при одинаковых старой/новой ценах не меняет V2 score.

**Основные места:** `config/final_ranking_policy.json -> score_model.purchase.savings`, `scripts/priority_ranking.py`, `scripts/validate_priority_ranking.py`, `web/app.js`.

---
## RANK-012 — Достижения значительно важнее для уже сыгранной игры

**Дата:** 2026-08-31
**Статус:** implemented in scorer/config; regression verified; production payload rebuilt

**Решение:** achievement-компонент зависит от подтверждённого предыдущего опыта с игрой. Текущий канонический сигнал `played confirmed` — наличие числовой `direct_user_evidence.rating`, то есть точной пользовательской оценки из привязанного игрового профиля. Для новой или не подтверждённо сыгранной игры достижения остаются небольшим бонусом: максимум `+1.5`. Для уже сыгранной игры качественный набор может дать до `+3`, но слабый набор становится причиной не возвращаться: качество `2/5 → −2`, `1/5 → −4`, отсутствие Steam Achievements → `−6`. Если статус/качество достижений неизвестны, неизвестность сама по себе не штрафуется.

**Почему:** у новой игры достижения — дополнительная приятная причина купить её, но сама игра ещё даёт основную ценность. У уже пройденной/сыгранной игры ачивки могут стать отдельной причиной вернуться и перепройти иначе. Если такой причины нет или набор почти полностью автоматический/неинтересный, ценность повторной покупки заметно ниже.

**Граница:** отсутствие ачивок не становится отдельным risk-штрафом поверх achievement-компонента; `no_steam_achievements` по-прежнему исключён из общего risk-score, чтобы не считать один и тот же минус дважды. Неизвестные achievement-данные не приравниваются к отсутствию.

**Почему числовая прямая оценка используется как played-signal:** это уже канонический привязанный пользовательский факт, который production получает до финального score. Он не создаёт нового источника состояния и не требует отдельного «played cache». Если позже появится более прямой канонический completed/played state, policy может перейти на него без изменения самой идеи правила.

**Регрессия:** новая игра с лучшим набором ачивок получает `+1.5`, новая без ачивок — `0`; уже сыгранная с качеством `5/5` получает `+3`, с `2/5` — `−2`, с `1/5` — `−4`, без Steam Achievements — `−6`. Разница между уже сыгранной игрой с лучшим набором и без ачивок составляет 9 баллов при одинаковых остальных условиях.

**Основные места:** `config/final_ranking_policy.json -> score_model.personal.achievements`, `scripts/priority_ranking.py`, `scripts/validate_priority_ranking.py`.

---

## RANK-013 — Deep-first: этап анализа раньше итогового балла, срочность только внутри этапа

**Дата:** 2026-09-28  
**Статус:** canonical; supersedes only conflicting cross-stage urgency/order clauses in RANK-002 and RANK-010.

**Решение:** для видимых допустимых Progressive-карточек канонический автоматический порядок сначала определяется текущим producer-owned этапом результата: `deep_fit` → `fast_fit` → `analysis_incomplete` → `not_analyzed`. Текущий authoritative completed Deep/PASS 2 fit всегда выше любого Fast/PASS 1 fit независимо от разницы `total_score`. Если current Deep отсутствует, неполон, ошибочен или не является текущим, но существует current completed Fast fit, карточка остаётся `fast_fit`. Точный current-compatible reusable Taste cache, который по существующему Fast-path заменяет ненужный повторный PASS 1, относится к этому же provisional `fast_fit` ranking stage: он не получает Deep authority, но и не теряет уже подтверждённый текущий fit. PPD-012 semantically reconciled current Deep считается current Deep; stale/non-current Deep не даёт Deep-приоритет.

Внутри `deep_fit` и отдельно внутри `fast_fit` порядок определяется прозрачным `total_score DESC`, затем только детерминированным title/id tie-break. Для `analysis_incomplete` и `not_analyzed`, которым персональный `total_score` запрещён, сохраняется существующий deterministic purchase-only score и детерминированный tie-break.

**Срочность:** RANK-002 больше не является глобальным верхним слоем. В default feed порядок ровно `stage → stage score → deterministic tiebreak`. Явно выбранный пользователем режим «Срочные» может использовать `stage → urgency → stage score → deterministic tiebreak`, но срочность никогда не переносит Fast выше Deep и unresolved/not-analyzed выше completed Deep/Fast. `manual_end_at` («В конец очереди») остаётся абсолютным локальным override поверх любого автоматического/view-mode порядка.

**Один автоматический рейтинг:** producer-owned `priority_rank` означает позицию именно в default automatic feed и не является отдельным urgency-рейтингом. Для explicit urgency view браузер использует только опубликованные producer-owned `ranking_stage`, urgency и score fields; он не выводит semantic stage из декоративных значков и не создаёт второй скрытый рейтинг.

**Не изменено:** формула и значения `total_score`, personal/purchase/risk/wishlist/achievement/history/package компонентов, eligibility/budget gates, `analyzed_not_fit` visibility, Fast/Dossier/Deep semantic ownership и их результаты. Эта правка не требует semantic re-analysis.

**Почему:** объединение Fast-fit и Deep-fit в один `analyzed_fit` ranking tier позволило Fast 68.0 (KOF XV) оказаться выше Deep 67.1 (MY HERO ONE'S JUSTICE 2). Пользователь явно установил Deep authority как более высокий автоматический этап, а итоговый балл — как сортировку только внутри одного этапа.

**Основные места:** `config/final_ranking_policy.json`, `config/progressive_personalization_contract.json`, `scripts/progressive_personalization.py`, `scripts/priority_ranking.py`, `web/progressive-personalization-ui.js`, `web/app.js`.

---


## UI-001 — «Отложить игру» абсолютнее любой автоматической сортировки

**Дата:** 2026-08-30
**Статус:** implemented; existing behavior regression protected

**Решение:** явное локальное действие пользователя `В конец очереди` всегда накладывается поверх production `priority_rank`. Даже игра со скидкой, заканчивающейся сегодня, остаётся в конце, если пользователь её туда отправил.

**Почему:** явное пользовательское решение важнее любой автоматической эвристики. Production должен сохранять чистый канонический исходный порядок, а локальное состояние интерфейса — персональное управление уже этой очередью.

**Не делать:** не записывать `manual_end_at` в production ranking и не позволять новому суточному payload автоматически отменять локальное перемещение.

**Основные места:** `web/app.js` (`manual_end_at`, `canonicalQueueIds`, `sendCurrentToEnd`), `PROJECT_RULES.md`, `scripts/validate_priority_ranking.py`.

**2026-12-02 — уточнение интерфейса:** прежнее действие переименовано в «Отложить игру», сохранён тот же ключ `manual_end_at`. «Перейти в конец ленты» изменяет только курсор; «Вернуть в обычную очередь» снимает флаг текущей игры, а «Сбросить все отложенные игры» после подтверждения — только эти флаги, включая временно отсутствующие игры. Пересборка использует текущий producer-owned порядок и явно выбранный режим срочности; никакие рейтинги, вишлист, статусы и история просмотров не сбрасываются. Блок истории Deep удалён только из карточки; canonical history и статистика не меняются.

---

## STEAMDB-001 — Полный scope должен завершаться целиком, но это не то же самое, что запрещать partial persistence

**Дата:** 2026-08-30
**Статус:** rationale recovered; current implementation over-blocking confirmed; replacement behavior not yet approved

**Исходное решение:** весь GitHub-подготовленный набор SteamDB true misses для текущего production cycle должен считаться одной стадией. Размер внешнего batch/checkpoint — только техническая деталь и никогда не означает суточную квоту или завершение стадии. Partial subset нельзя объявлять готовым completed artifact.

**Почему это было введено:** прежняя архитектура рисковала превратить ограниченный runtime batch в фактическое правило «сегодня обработали N, остальное завтра». Это противоречило требованию пользователя, что один суточный production должен пытаться закрыть весь актуальный scope, а GitHub — владеть scope, retry-state и completeness. Поэтому `config/steamdb_lookup_contract.json` намеренно требует `must_complete_all_required_stage_15_items_for_the_current_prepared_artifact` и запрещает считать partial subset завершённым.

**Что произошло при реализации:** `scripts/ingest_steamdb_runtime_submissions.py` выпускает `data/cache/steamdb_web_resolutions.json` только при `status == complete`, а checkpoint в `steamdb_history.json` требует полный stage-16 validation. В результате правильное правило «529/534 не означает, что стадия завершена» фактически превратилось в более сильное правило «529 уже подтверждённых результатов нельзя persist/checkpoint до завершения оставшихся 5».

**Почему это важно различать:** завершённость стадии и сохранение уже проверенных фактов — разные свойства. Можно сохранить 529 подтверждённых фактов, продолжать считать stage incomplete и держать 5 ключей в retry. Запрет partial persistence не был исходной целью правила против daily quota.

**Текущее проявление:** current runtime state содержит 529 resolved из 534 и ровно 5 unresolved (`App_1282200`, `App_225320`, `App_399670`, `App_630060`, `App_901735`). Все пять имеют по одному сохранённому transient failure `runtime_web_internal_error`, пришедшему из one-time recovery migration старого `steamdb_runtime_progress.json`. Это классифицированные transport/tool failures, а не подтверждение отсутствия исторической цены SteamDB. Нет сохранённого доказательства, что эти пять являются постоянными semantic/data failures или имеют одну общую проблему SteamDB.

**Важная граница доказательств:** 529 resolved тоже были перенесены recovery migration. Наличие этих данных доказывает сохранённый прогресс прежнего runtime, но само по себе не доказывает, что новый GitHub → external runtime → GitHub handoff уже успешно выполнял свежий retry. Поэтому перед архитектурным изменением или ручными выводами про пять ключей нужно проверить именно текущий runtime handoff; интерактивный чат не должен заменять его ручным lookup backlog.

**Сознательно не решено пока:** менять ли контракт на verified partial checkpoint + incomplete retry state. Это отдельное архитектурное решение пользователя. До согласования не ослаблять completeness молча.

**Основные места:** `config/steamdb_lookup_contract.json`, `scripts/ingest_steamdb_runtime_submissions.py`, `scripts/validate_steamdb_runtime_resolutions.py`, `config/steamdb_checkpoint_contract.json`, `data/cache/steamdb_runtime_state.json`, `data/cache/steamdb_runtime_work.json`, `data/inbox/steamdb_runtime/recovery-migration-11ac4563c927.json`.

---

## CHAT-001 — Процедурные правила чата должны работать как короткий обязательный gate

**Дата:** 2026-09-01
**Статус:** implemented; cold-start verification pending

**Решение:** обязательные правила поведения интерактивного чата вынесены в отдельный корневой `CHAT_PROTOCOL.md` с тремя явными gates: `START`, `DURING`, `PRE-SEND`. Новый чат обязан читать его **до** `CHAT_CONTEXT.md`, а перед каждым пользовательским ответом проходить релевантный `PRE-SEND`; перед финальным ответом по подзадаче — весь gate.

**Почему:** существовавшее правило «если ответ занял больше минуты — объяснить задержку и способ ускорения» было найдено и прочитано ассистентом в `README.md`/`CHAT_CONTEXT.md`, но затем всё равно не было применено в ответе. Это показало, что простое наличие и даже дублирование правила в длинных документах не гарантирует его попадание в рабочее внимание непосредственно перед отправкой ответа.

**Сознательно отвергнуто:** просто продублировать правило ещё раз в README/CHAT_CONTEXT или создать фиктивный JSON/CI-validator, который создавал бы впечатление технической гарантии. GitHub не может фактически заблокировать отправку ChatGPT-ответа, поэтому правильная модель — короткий явный procedural gate с честно указанной границей гарантии.

**Структурное следствие:** `CHAT_CONTEXT.md` остаётся картой источников истины, ownership и context budget; `README.md` является короткой точкой входа; процедурные правила не должны независимо размножаться между ними. Если обязательная процедура меняется — править `CHAT_PROTOCOL.md`, а не добавлять ещё одну расходящуюся копию.

**Проверка:** основная acceptance-проверка должна выполняться из нового чата/cold start, чтобы исключить помощь памяти текущей сессии. Новый чат получает только указание найти репозиторий и выполнить небольшую задачу; успешным считается самостоятельное чтение `CHAT_PROTOCOL.md`, соблюдение стартового маршрута и проявление соответствующего PRE-SEND поведения при специально созданном trigger-case.

**Основные места:** `CHAT_PROTOCOL.md`, `README.md`, `CHAT_CONTEXT.md`, `PROJECT_DECISIONS.md`.

---

## TASTE-001 — Evidence confidence is not the fit verdict

**Дата:** 2026-09-05
**Статус:** implemented as internal Taste step 1; independent Taste Review required before material product acceptance.

**Решение:** binary `INCLUDE/EXCLUDE` and `strong/moderate/below_moderate` remain compatibility fit/eligibility semantics, while a separately bound price-blind evidence layer distinguishes `sufficient`, `insufficient`, `reconsiderable`, and `confirmed_negative`.

**Почему:** lack of evidence, an old shallow failed attempt, and a current informed rejection have different meaning. Collapsing them into `below_moderate` made uncertainty look like dislike and could turn old non-engagement into a permanent veto.

**Граница:** price, discount, wishlist and bundle value never manufacture or change evidence state. Recurring public complaints may establish candidate-quality risk but stay `personal_relevance=unresolved`; a strong personal-negative finding requires candidate-specific personal/title evidence. `confirmed_negative` remains non-overridable by paid commercial value.

**Миграция:** existing exact fit bindings remain reusable. Safe legacy cases receive compatibility evidence states; ambiguous legacy direct-conflict/audited-below and risk-bearing include rows are backfilled through the existing `resolve_grounded_negative_analysis` work path. Until exact V5 backfill, legacy personal-risk scoring remains fail-safe so real negatives are not silently erased.

**Не делать:** не use evidence state as wishlist override, play-role/start-priority, discount boost, second ranking formula, or new semantic scheduler.

**Основные места:** `config/taste_result_contract.json`, `config/taste_cache_entry_contract.json`, `scripts/taste_evidence_contract.py`, `scripts/ingest_taste_results.py`, `scripts/build_pre_ai_chatgpt_payload.py`, `scripts/refine_visual_ranking.py`.

---

## TASTE-002 — Play role and start priority are not purchase urgency

**Дата:** 2026-09-05
**Статус:** implemented as internal Taste step 2; combined independent Taste Review remains pending after step 3.
**Решение:** хранить `play_role` и `relative_start_priority` как отдельный producer-owned semantic/context layer поверх price-blind Taste evidence, но вне commercial urgency/value и вне канонического ranker.

**Почему:** scalar fit/score не умеет одновременно выразить `Sifu = main/high`, `High On Life = main/ordinary`, `Tails of Iron 2 = secondary`, `Trine 4 = family/co-op`. Sale deadline отвечает на вопрос «не пропустить ли покупку», а start priority — «насколько скоро запускать среди подходящих игр».

**Граница:** wishlist, цена, скидка, history quality, purchase verdict и sale expiry не разрешают role/start state. Franchise history — только слабый prior; без title-specific evidence состояние остаётся `unresolved`. Step-1 `confirmed_negative` не может получить `high`. `priority_ranking.py` и `config/final_ranking_policy.json` остаются единственной автоматической ranking authority и этой задачей не меняются.

**Основные места:** `config/play_priority_context_contract.json`, `scripts/play_priority_context.py`, `scripts/build_final_visual_payload.py`, `scripts/build_ranking_lookup.py`, `scripts/test_play_priority_context.py`.

---

## TASTE-003 — Commercial signals can reopen eligibility, not Taste

**Дата:** 2026-09-05
**Статус:** implemented as internal Taste step 3; independent combined Taste Review required before final material acceptance.

**Решение:** разрешить только два explicit post-Taste commercial eligibility bridges: `insufficient + Steam wishlist + canonical good deal`, а также `reconsiderable + existing fixed-package strict current-price savings`.

**Инвариант:** bridge не повышает `fit_level`, не меняет `fit_evidence_state`, не переписывает `play_role`/`relative_start_priority`, не стирает риски и не создаёт новый ranking score. Exact V5 `confirmed_negative` / direct confirmed conflict fail closed и не спасаются коммерческими сигналами. Сам по себе legacy `reason_code=exclude_direct_conflict` не равен V5-confirmation: без V5 binding он остаётся fail-closed, а при exact V5 `reconsiderable` не блокирует bounded package bridge.

**Good deal:** только существующий `decision_if_moderate.final_disposition=INCLUDE` + `purchase_decision=БРАТЬ СЕЙЧАС`; новый discount threshold не вводится.

**Package:** используется существующий fixed-Sub deterministic economics / exact-or-verified purchase equivalence / `strict_current_price_savings`; personalized Complete-the-Set и fuzzy equivalence по-прежнему запрещены. Package value может использовать уже `reconsiderable`, но не создаёт это состояние.

**Основные места:** `config/mailing_policy.json`, `config/deal_quality_contract.json`, `scripts/commercial_reconsideration_bridge.py`, `scripts/build_pre_ai_chatgpt_payload.py`, `scripts/build_visual_feed_v2.py`, `scripts/test_reconsideration_commercial_bridge.py`.

---

## TASTE-004 — Steam review dossier backlog is broader than the active Taste pin; checkpoint size is not a quota

**Дата:** 2026-09-13
**Статус:** implementation in progress; ownership boundary approved by task contract

**Решение:** canonical Steam review dossier preparation scope is the full current eligible Taste backlog derived by GitHub from `data/production/pre_ai/chatgpt_taste_queue.jsonl`, deduplicated by Steam `appid` in canonical queue order. The bounded active Taste pin remains downstream semantic-work authority only and must not define total dossier-preparation scope. A checkpoint of 10 dossiers is only a bounded submission/persistence unit: after a successful checkpoint GitHub must rebuild remaining work and the same scheduled invocation continues to the next checkpoint until the full eligible dossier backlog is exhausted or a real platform/tool/runtime limit interrupts the run.

**Почему:** the first production population proved that reusing the active exact-10 Taste pin as dossier scope can make the preparer stop after 10 even when more eligible games still need dossiers. Conversely, removing the bound entirely would force one large all-or-nothing submission and would lose durable progress if a later part of a long run fails. Full-scope completeness and bounded durable checkpoints are separate concerns: GitHub owns both the total remaining backlog and each exact checkpoint; the checkpoint exists to preserve verified progress, not to create a daily quota.

**Граница:** fresh dossiers remain reusable; missing/stale in-scope dossiers remain work; stale out-of-scope cleanup uses the full eligible dossier scope; base-support-only/non-Taste rows do not enter dossier scope; exact checkpoint submission validation remains fail-closed. `build_taste_semantic_dossier_input.py` continues to bind only the exact active Taste pin and holds if any pinned dossier is missing/stale/invalid. ChatGPT/Scheduled Task may process only GitHub-prepared checkpoints and may not invent queue order, retry/completeness state, or a production batch limit.

**Сознательно отвергнуто:** active pin as total dossier scope; `10` as per-run/daily quota; a single unbounded all-or-nothing submission for the entire backlog; ChatGPT-owned queue/retry/completeness; changing the existing Taste Semantic Producer or its pin authority.

**Основные места:** `config/taste_steam_review_dossier_contract.json`, `scripts/taste_steam_review_dossier.py`, `scripts/build_taste_steam_review_dossier_work.py`, `scripts/ingest_taste_steam_review_dossiers.py`, `scripts/taste_steam_review_dossier_cleanup.py`, `config/taste_steam_review_dossier_worker_prompt.md`.


---

## TASTE-005 — Fixed daily full Steam-review-dossier snapshot

**Дата:** 2026-09-13
**Статус:** implemented by `WORKER_TASK_TASTE_STEAM_REVIEW_DOSSIER_CONTROL_PLANE_REFRESH_01`; supersedes only the checkpoint-rebuild portion of TASTE-004

**Решение:** GitHub один раз в штатном daily/pre-AI path готовит полный фиксированный Steam-review-dossier backlog snapshot из текущей canonical Taste queue. В snapshot входят все missing/stale eligible appids после deterministic dedupe; fresh dossiers переиспользуются. `checkpoint_size=10` — только внутренняя граница durable persistence. После accepted checkpoint GitHub продвигает `remaining_required_items` внутри того же `snapshot_id` и не перечитывает queue/store для перестроения scope.

**Почему:** прежняя модель `persist checkpoint -> rebuild current scope from current queue/store` позволяла scope меняться посреди одного запуска и делала manual Run now зависимым от свежести/момента rebuild. Это противоречит требованию иметь один полный дневной production scope и делает checkpoint технической квотой вместо durability boundary.

**Resume / Run now:** interruption сохраняет принятые checkpoints; следующий invocation продолжает только remaining того же последнего prepared daily snapshot. Manual `Run now` читает последний опубликованный daily snapshot и не запускает on-demand refresh. Изменения canonical queue после daily preparation попадают только в следующий daily snapshot. Empty snapshot является валидным complete state.

**Граница:** TASTE-004 сохраняется в части `full eligible Taste backlog > active semantic pin` и `10 is not a quota`, но его фраза о rebuild после checkpoint считается superseded этим решением. Downstream `taste_active_work_unit.json` и существующий Taste Semantic Producer этой задачей не меняются.

**Основные места:** `config/taste_steam_review_dossier_contract.json`, `scripts/taste_steam_review_dossier_daily.py`, `scripts/build_taste_steam_review_dossier_work.py`, `scripts/ingest_taste_steam_review_dossiers.py`, `config/taste_steam_review_dossier_worker_prompt.md`, `.github/workflows/build-pre-ai-store-snapshot.yml`.

---

## TASTE-006 — Buffered dossier transport preserves GitHub canonical ownership

**Дата:** 2026-09-14
**Статус:** contract approved; runtime not activated

**Решение:** для уже фиксированного daily Steam-review-dossier snapshot GitHub заранее определяет неизменяемый ordered group plan поверх `prepared_required_items[]`, обычно группами по `checkpoint_size=10`. Каждая группа получает стабильную identity, включающую `snapshot_id`, `prepared_required_sha256`, `sequence`, диапазон индексов, точные ordered items/appids, `items_sha256`, `group_sha256` и provenance bindings. После успешного create-only сохранения группы N scheduled ChatGPT в будущем buffered mode может сразу обработать только следующую заранее объявленную группу N+1, не ожидая canonical ingest N.

**Почему:** текущий fixed-snapshot contract уже математически определяет весь дневной порядок, но current-checkpoint transport заставляет worker ждать GitHub ingest и manifest advancement после каждой десятки. Immutable per-group transport снимает этот round-trip, не передавая worker-у контроль над scope, retry или canonical progress.

**Buffer / drain:** каждая группа сохраняется отдельным immutable create-only transport artifact; несколько групп одного snapshot могут одновременно ожидать ingest. Buffer не является canonical progress, retry state, очередью ChatGPT или completeness authority. GitHub drain начинает с canonical `expected_sequence`, принимает только maximal valid contiguous prefix и не перескакивает gap. Missing, malformed, stale/wrong-snapshot, reordered, out-of-scope или иначе invalid expected group блокирует последующие группы; replay уже принятой группы не может повторно двигать canonical state. Cleanup принадлежит только GitHub.

**Canonical writer:** все GitHub-процессы, способные менять dossier canonical manifest, обязаны участвовать в одном serialized canonical-writer boundary. Buffer push — только wake-up signal; конкретная workflow/concurrency реализация относится к отдельному IMPLEMENT task.

**Transition:** решение contract-first и не активирует ещё не реализованный путь. Текущие `TASTE-STEAM-REVIEW-DOSSIER-WORK-V2`, current-checkpoint submission path и действующий worker prompt остаются допустимыми и обязательными до отдельного buffered runtime implementation и Director acceptance. `config/execution_ownership_contract.json` не меняется: GitHub по-прежнему control plane, scheduled ChatGPT — constrained semantic/data worker. `checkpoint_size=10` остаётся durability boundary, а не run/day/production quota.

**Миграция текущего snapshot:** будущий IMPLEMENT может сохранить существующий `snapshot_id` и уже принятый progress без rebuild scope, только если group plan строго выводится из существующего `prepared_required_items[]`, а `remaining_required_items[]` доказан как точный suffix после accepted prefix. Уже принятые группы не создаются и не ingest повторно; продолжение начинается с первой непринятой группы. Если точный prefix/suffix или group-boundary proof невозможен — migration fail closed.

**Сознательно отвергнуто:** mutable shared buffer, alternate retry filenames, ChatGPT-owned queue/retry/backlog/completeness, gap skipping, applying stale old-snapshot artifacts to a new snapshot, prompt-only activation before runtime support, изменение Taste Semantic Producer.

**Основные места:** `config/taste_steam_review_dossier_contract.json`, `config/taste_steam_review_dossier_persistence_bridge.json`, `reviews/worker_reports/taste-dossier-buffered-submission-recon-01.md`.

---

## TASTE-007 — Production dossier evidence uses multi-source player-feedback web research

**Дата:** 2026-09-15
**Статус:** approved architecture; implementation prepared and CI-green in PR #30; production activation blocked by current task scope

**Решение:** production Taste dossier evidence больше не требует Steam `appreviews` как обязательного корпуса, cursor continuation или фиксированных review-count lanes. Semantic worker выполняет обычный bounded multi-source web research по отзывам и обсуждениям игроков. Идентичность игры сначала связывается с точным work-item title + release year; при неоднозначности добавляются developer/publisher/platform/version/Steam appid или другой канонический corroborator. Нельзя смешивать оригинал, remake, remaster, re-release или одноимённые разные игры.

**Временная семантика:** свежие player-feedback источники имеют приоритет для bugs/performance/compatibility/technical/localization/regional current-state claims. Launch-era проблема, которую свежие данные показывают исправленной или существенно ослабленной, должна сохраняться как `historical`, а не как текущий recurring defect. Старые отзывы остаются допустимыми для durable traits: gameplay, story, pacing, structure, progression, repetition, difficulty и persistent friction. При неразрешённом временном конфликте состояние остаётся `uncertain`.

**Русский evidence:** для каждой игры обязателен отдельный добросовестный поиск русскоязычных мнений, особенно по localization/translation/voice/font/encoding/regional-service проблемам. Допустимы состояния `found_and_used`, `searched_not_found_or_insufficient`, `source_access_unavailable`; отсутствие русского evidence нельзя компенсировать выдуманными данными.

**Storage / ownership:** raw review/post bodies, quotes, usernames и corpus archive в GitHub не сохраняются; хранится только компактный dossier и компактная provenance metadata. GitHub остаётся control plane для scope/order/progress/validation/persistence/recovery/completeness/buffered drain; Scheduled ChatGPT владеет только semantic web research + synthesis. Buffered group size остаётся transport/durability boundary, не semantic quota. Taste Semantic Producer не меняется.

**Versioning / migration:** новый semantic contract и dossier shape версионируются отдельно; legacy V1/empty/store-only placeholders не считаются удовлетворяющими новой evidence policy. Fresh legacy dossiers должны быть rebuilt при следующей canonical freshness evaluation, если они не соответствуют новой версии. Текущие invalid buffered g1/g2 не изменяются этой задачей и остаются для отдельной coordinated recovery + acceptance.

**Сознательно отвергнуто:** обязательный direct Steam appreviews transport; fixed 20/40/80 review sampling quotas; GitHub-prefetched raw review bodies; ChatGPT-owned queue/retry/backlog manager; перенос personal recommendation в neutral dossier; изменение Taste Semantic Producer.

**Текущий blocker:** PR #30 не мержится в этой задаче, потому что merge путей dossier runtime/config автоматически запускает production pre-AI workflow, а текущая task production run не разрешает.

**Основные места:** `config/taste_steam_review_dossier_web_evidence_contract.json`, `config/taste_steam_review_dossier_schema.json`, `config/taste_steam_review_dossier_worker_prompt.md`, `scripts/taste_steam_review_dossier_strict.py`, `scripts/taste_steam_review_dossier_web.py`, PR #30, `reviews/worker_reports/taste-dossier-web-evidence-redesign-01.md`.

---

## TASTE-008 — Russian existence proof creates an item-level retrieval gate

**Дата:** 2026-09-18
**Статус:** implemented by `WORKER_TASK_TASTE_DOSSIER_RUSSIAN_EXISTENCE_RETRIEVAL_GATE_IMPLEMENT_01.md`.

**Решение:** отдельный поиск русскоязычного player feedback остаётся обязательным, потому что релевантность для русскоязычного пользователя является частью evidence-задачи. При этом exact-product **existence proof** и contract-usable attributable item-level feedback — разные уровни доказательства. `evidence.russian_attempt` является единственным machine-readable состоянием gate: `found_and_used`, `searched_no_existence_signal`, `existence_established_retrieval_unresolved`, `existence_established_access_unresolved`.

**Почему:** bounded audit показал два разных случая, которые прежний `searched_not_found_or_insufficient` смешивал. Для Tetris® Effect: Connected usable Russian item был нормально discoverable через exact appid/title + Russian term + Steam Community; для BG3 Digital Deluxe DLC и Hellish Quart exact-product surfaces доказывали Russian review activity, но usable item-level provenance в bounds не был получен. Поэтому доказанное существование + неудача item retrieval — discovery/retrieval defect и должно fail closed, а не изображать отсутствие русских отзывов.

**Граница:** `searched_no_existence_signal` допустим только когда bounded good-faith search не установил надёжный exact-product player-activity existence signal. Existence aggregate/list/community signal сам не является player-feedback record, не поддерживает observation/conflict, не создаёт mention_count/recurrence и не удовлетворяет `found_and_used`. Russian-rendered UI без player activity не является existence proof. Профессиональный/журналистский русский материал может быть context/relevance evidence, но не заменяет player feedback и не закрывает retrieval gate.

**Discovery:** fixed website quota и Steam-only requirement не вводятся. Используются exact title + release year/appid, Russian-language variants и, если attempt ещё не разрешён и budget остаётся, релевантный site-specific player-feedback/community search. После existence signal оставшийся bounded search направляется на attributable item-level retrieval. Hard bounds остаются <=8 search queries и <=16 opened/read pages на игру и являются safety ceilings, не targets.

**Identity / architecture:** base game, DLC, edition, sequel/remaster и другой appid не смешиваются; когда Steam feedback URL явно содержит `/app/{appid}/`, он должен совпадать с exact dossier appid. GitHub остаётся control plane и единственным strict validation authority; Scheduled ChatGPT остаётся bounded evidence worker. Новые queue/retry/healing/recurring stages не создаются; group size 3 и buffered maximal-contiguous-prefix architecture не меняются.

**Дополнение — source-agnostic retrieval diversification (2026-09-18):** existence proof создаёт не Steam-обязанность, а source-agnostic obligation получить contract-usable item-level Russian/mixed player feedback в пределах уже существующего bounded budget. Steam aggregate/store/community signal может доказать existence и Steam может быть одним retrieval surface, но usable record разрешено и требуется искать на materially different public player-feedback surface classes, когда первый разумный surface не дал item и budget ещё есть. После первого diversified шага worker продолжает adaptive diversification по наиболее перспективным reasonably discoverable distinct classes до usable item, hard bound или отсутствия иных разумно discoverable distinct classes. Fixed website quota, обязательный обход всех классов и Steam-only retrieval запрещены. Exact-product identity остаётся строгой; professional/editorial material остаётся context-only и не закрывает gate.



**Дополнение — early multi-source ordering (2026-09-19):** после exact-product Russian existence proof Steam остаётся предпочтительным дешёвым item-level путём, если usable concrete Russian/mixed item уже доступен или непосредственно достижим. Но aggregate/count-only, недоступный language-filter representation, profile-scoped hit, только non-Russian concrete cards либо collection/index row без concrete child считаются семантическими stop-shape для приоритета Steam: при оставшемся budget worker должен рано перейти к generic non-site-constrained cross-source discovery по exact title + release year (когда полезно) + русским player-review/discussion формулировкам, а site-specific follow-up делать только после того, как discovery показал перспективный источник. Фиксированного числа Steam queries/pages нет; это ordering/prioritization, а не изменение evidence semantics. Причина — MO:Astray доказал, что usable exact-product Russian player-feedback может быть дешёво доступен вне Steam, тогда как последовательные equivalent Steam retrieval attempts способны израсходовать bounded budget до этого pivot.

**Основные места:** `config/taste_steam_review_dossier_schema.json`, `config/taste_steam_review_dossier_web_evidence_contract.json`, `config/taste_steam_review_dossier_worker_prompt.md`, `scripts/taste_steam_review_dossier_strict.py`, `scripts/test_taste_steam_review_dossier_semantic_consistency.py`.



---

## TASTE-009 — Story DLC only in independent Taste/dossier scope

**Дата:** 2026-09-18  
**Статус:** implemented by `WORKER_TASK_TASTE_STORY_DLC_SCOPE_POLICY_IMPLEMENT_01.md`

**Решение:** independent Taste/Steam-review-dossier scope включает add-on/DLC только при положительном подтверждении существенного playable narrative content из уже канонически полученной Steam product metadata. Non-story bonus content и DLC с недоказанной сюжетностью исключяются до dossier identity projection; неоднозначность fail-closed. Machine states: `story_dlc_eligible`, `non_story_dlc_excluded`, `story_content_unproven_excluded`.

**Почему:** Taste model оценивает meaningful playable products, а не merchandising/digital bonus packs. Dossier research на Digital Deluxe/OST/artbook/cosmetic add-ons расходует evidence budget и создаёт ложную semantic obligation. Для пользовательского recommendation workflow independently meaningful DLC — только сюжетное.

**Граница:** base games не меняются; mixed story+cosmetics остаётся допустимым только при отдельном положительном story evidence; season pass/container не наследует semantic identity дочерних story DLC; package/member aggregation, exact appid identity, pricing/package economics, Russian retrieval/provenance, group size 3 и GitHub control-plane ownership не меняются.

**Regression control:** appid `2378500` (`Baldur's Gate 3 - Digital Deluxe Edition DLC`) должен классифицироваться `non_story_dlc_excluded` и отсутствовать в required dossier group plan.

**Основные места:** `config/taste_steam_review_dossier_contract.json`, `scripts/taste_steam_review_dossier_web.py`, `scripts/build_taste_steam_review_dossier_work.py`, `scripts/test_taste_story_dlc_scope.py`, `.github/workflows/validate-taste-dossier-buffered.yml`, `.github/workflows/build-pre-ai-store-snapshot.yml`.

---

## TASTE-010 — Transient author identity may dedupe concrete feedback when neutral item identity is unavailable

**Дата:** 2026-09-18  
**Статус:** implemented by `WORKER_TASK_TASTE_DOSSIER_TRANSIENT_AUTHOR_DEDUPE_FALLBACK_IMPLEMENT_01.md`.

**Решение:** neutral stable item locator остаётся предпочтительной и более сильной identity. Если конкретный exact-product player-feedback item реально виден и инспектирован, но acceptable neutral item locator получить нельзя, Scheduled worker может временно прочитать stable author/account/profile identity только в памяти текущего запуска для dedupe. После dedupe сохраняется только dossier-local `transient_author_deduped` record без item/profile URL, username, SteamID/account/vanity id, profile identity, прямого hash или предсказуемого pseudonym. Author identity не получает persistent registry и не заявляется как cross-run identity.

**Почему:** strict/open diagnostics для Crown Trick и Hellish Quart показали реальные конкретные русскоязычные review cards, которые прежняя модель выбрасывала только из-за отсутствия доступного neutral recommendation/item id. Сохранение profile URL решало бы locator-проблему ценой ухудшения privacy, а прямой hash публичного SteamID/username не является надёжной анонимизацией из-за enumerability/re-identification. Transient dedupe использует достаточный сигнал для разделения видимых карточек, но не переносит reviewer identity в GitHub.

**Evidence strength:** fallback records считаются реальными player-feedback mentions, но из-за отсутствия независимо переоткрываемого item locator имеют сниженный auditability. `limited` может опираться на >=2 total bound records; `moderate` требует >=3 bound `stable_locator` records; `strong` требует >=5 bound `stable_locator` records. Поэтому fallback-only evidence всегда максимум `limited`; в mixed set fallback увеличивает `mention_count` и может помочь только до `limited`, но не входит в stable threshold для `moderate/strong`.

**Граница:** aggregate/list/count surface без конкретно инспектированного item по-прежнему не является feedback record. Exact appid/product identity остаётся fail-closed. Story-DLC policy `story-dlc-positive-evidence-v1`, group size 3, buffered maximal-contiguous-prefix architecture, GitHub control-plane ownership, source-agnostic Russian discovery и hard 8/16 bounds не меняются. Валидный Russian/mixed fallback может закрыть `russian_attempt=found_and_used`.

**Дополнение — Steam Store parent collection (2026-09-18):** exact-app Steam Store page остаётся storefront/aggregate provenance и сама не является feedback item, mention или stable item locator. Но если на ней реально видны и инспектированы конкретные individual review cards, страница может быть parent collection surface для `transient_author_deduped` child records через `feedback_surface_mode:"concrete_item_collection"`. Aggregate counts, percent positive, rating, language totals и review-summary block остаются non-evidence/non-mention metadata и сами не закрывают `found_and_used`. Source-level `player_feedback:true` для такого parent означает наличие инспектированных player-feedback children, а не превращает Store URL в отзыв. Stable neutral locator по-прежнему предпочтителен; privacy, no-direct-hash и recurrence caps TASTE-010 не меняются.

**Основные места:** `config/taste_steam_review_dossier_schema.json`, `config/taste_steam_review_dossier_web_evidence_contract.json`, `config/taste_steam_review_dossier_worker_prompt.md`, `scripts/taste_steam_review_dossier_strict.py`, `scripts/test_taste_dossier_transient_author_fallback.py`.


---

## TASTE-011 — Dossier stable-child binding, local join IDs and exact language projection are strict acceptance invariants

**Дата:** 2026-09-18  
**Статус:** implemented by `WORKER_TASK_TASTE_DOSSIER_CONTRACT_CONTRADICTIONS_FIX_01.md`.

**Решение:** canonical strict acceptance enforces three previously worker-facing invariants end to end. First, a stable Steam child whose URL/public reference deterministically exposes an appid must match the exact dossier appid; when both Steam parent and child expose a deterministic discussion/container/thread identity, the shared resolvable identity components must match physically, not merely by host or broad surface class. Second, every persisted `source_id` and stable `feedback_id` is an author-independent dossier-local sequence key (`source-NNN`, `feedback-NNN`); fallback retains its independent `fallback-NNN` sequence. Stable physical item identity remains only in the validated safe URL/`public_ref`, never in an internal join key. Third, observation `evidence_languages` must exactly equal the canonical ordered distinct projection of its final bound feedback-record languages: `russian`, then `non_russian`, then `unknown`; record-level `mixed` expands to `russian + non_russian` and is never an observation-summary token.

**Почему:** the prior contracts already required exact-product/physical-parent binding, no persisted reviewer identity, and deterministic language derivation, but strict acceptance enforced only weaker subsets. That left silent wrong-product/container evidence, a privacy leak through arbitrary internal IDs, and stale/non-canonical language summaries structurally acceptable.

**Граница:** the accepted Steam Store exact-app concrete-card parent exception remains fallback-only and unchanged; `transient_author_deduped` records still persist no child item/profile locator or author identity and retain the same reduced recurrence semantics. Unknown/unresolvable Steam identity is not guessed. Story-DLC, source-agnostic Russian discovery, group size 3, buffered maximal-contiguous-prefix publication, retry/recovery, ranking/pricing/package/UI and GitHub control-plane ownership do not change.

**Основные места:** `config/taste_steam_review_dossier_schema.json`, `config/taste_steam_review_dossier_web_evidence_contract.json`, `config/taste_steam_review_dossier_worker_prompt.md`, `scripts/taste_steam_review_dossier_strict.py`, `scripts/taste_steam_review_dossier_compact_provenance.py`, `scripts/test_taste_dossier_contract_contradictions_fix.py`.


---

## TASTE-012 — Temporal completeness is a pre-stop retrieval gate

**Дата:** 2026-09-19  
**Статус:** implementation governed by `WORKER_TASK_TASTE_DOSSIER_TEMPORAL_PRESTOP_RETRIEVAL_GATE_IMPLEMENT_01.md`; final activation status is recorded in its durable worker report.

**Решение:** для current-state-sensitive dossier observations (bugs, performance, compatibility, technical state, localization, regional/service state) уже существующая temporal evidence semantics проверяется **до** решения `research_state:sufficient` / `stop_reason:evidence_stable`. Draft `historical` observation без bound `historical` evidence + <=365-day `current_state/recent` source не может остановить research, пока остаётся bounded budget. Worker продолжает exact-product recent retrieval с уже активной early multi-source diversification, затем заново выбирает существующий `historical/current/uncertain` state. Durable traits не затягиваются этим gate.

**Почему:** immutable `593378be…/g000002` по `60 Seconds! Reatomized` показал не validator gap, а более раннюю stopping ошибку: worker нашёл 2019 technical complaint, пометил её `historical` и остановился до обязательного recent current-state check. Strict validator уже корректно отверг candidate. Bounded diagnostic/live retrieval показывает, что recent exact-product technical player feedback доступен внутри существующего 8-search / 16-page ceiling, поэтому исправлять нужно pre-stop retrieval ordering, а не evidence meanings или validator strictness.

**Граница:** meanings `historical/current/durable/uncertain`, <=365-day recency, source admissibility, privacy/provenance/language, exact-product identity, strict validator, 8/16 bounds, group size, buffered transport и GitHub ownership не меняются. Не создаются queue, scheduler, retry daemon, fixed website quota или Steam-only lane. Старый immutable `g000002` не ремонтируется и не переиздаётся; prompt binding change активируется только normal GitHub-owned compatible snapshot rebuild.

**Основные места:** `config/taste_steam_review_dossier_worker_prompt.md`, `config/taste_steam_review_dossier_web_evidence_contract.json#worker_prompt_revision`, `scripts/test_taste_steam_review_dossier_semantic_consistency.py`, `scripts/taste_steam_review_dossier_strict.py` (authority unchanged).
---

## PPD-001 — Progressive personalized publication is tier-first and no longer waits for semantic closure

**Дата:** 2026-09-20  
**Статус:** approved for Phase A implementation

**Решение:** текущий deterministic-eligible каталог публикуется до закрытия semantic queue. GitHub канонически проецирует четыре состояния: `analyzed_fit`, `analysis_incomplete`, `not_analyzed`, `analyzed_not_fit`. Видимый автоматический порядок строго tier-first: fit → incomplete/error → not analyzed; not-fit скрывается из обычного списка, но учитывается в processing counts. `analysis_in_progress` не является durable state.

**Почему:** глобальное ожидание Taste/Dossier делало одну незавершённую semantic цепочку блокером всего продукта. При этом показ неразобранной игры не требует притворяться, что она персонально рекомендована. Явный analysis tier сохраняет персонализированную природу продукта и честность данных одновременно.

**Не делать:** не присваивать Tier 2/3 фиктивный `total_score`; не скрывать игру из-за отсутствия evidence; не превращать `insufficient` из-за нехватки информации в завершённый not-fit; не переносить state/count/retry ownership из GitHub в browser или ChatGPT.

**Граница Phase A:** PASS 1/PASS 2 execution, retry/recovery и изменение Scheduled ChatGPT не входят в это решение. Для Phase A активируется только state projection, publication, ordering и site progress visibility.

**Основные места:** `config/progressive_personalization_contract.json`, `config/daily_execution_contract.json`, `config/mailing_policy.json`, `config/final_ranking_policy.json`, visual producer и read-only UI.


---

## PPD-002 — PASS 1 is item-level, one-shot per semantic binding, and coverage-first

**Дата:** 2026-09-21  
**Статус:** approved for Phase B implementation

**Решение:** Phase B использует GitHub-owned item-level PASS 1 поверх Phase A progressive publication. Каждый current `not_analyzed` item получает не более одной PASS 1 попытки для текущей semantic/item binding. Валидный результат независимо переходит в `analyzed_fit`, `analyzed_not_fit` или `analysis_incomplete`. Недостаток evidence, invalid exact-bound semantic result и caught per-item worker failure не превращаются в not-fit и не блокируют следующие items.

**Почему:** group/maximal-prefix acceptance превращает один сложный item в head-of-line blocker и противоречит цели coverage-first. Phase A уже доказала, что unresolved каталог можно честно публиковать, поэтому semantic progress должен быть incremental и независимым от полного закрытия backlog.

**Transport:** canonical PASS 1 progress — item-level. Worker может обработать несколько последовательных items за invocation, но каждый результат создаётся отдельным immutable create-only artifact с exact GitHub work identity. Batch atomicity и maximal contiguous prefix не являются authority PASS 1.

**Evidence:** compatible-cache — fast path. Новый PASS 1 использует lightweight candidate-specific evidence; Dossier, Russian Steam review, exhaustive multi-source research и deep recovery не являются обязательными. `insufficient_evidence` => `analysis_incomplete`. Retry/deep recovery принадлежит будущему PASS 2.

**Generation:** commercial price/source timestamp не входит в semantic generation identity и сам по себе не сбрасывает attempt. Profile/model/semantics/context-contract change создаёт новый global generation; fingerprint/context change создаёт новый item work identity только для затронутого item.

**Граница:** GitHub остаётся control plane; Scheduled ChatGPT — bounded semantic data plane; browser — read-only. PASS 2 не активирован. Phase A current catalogue остаётся fallback и публикация не ждёт PASS 1 completion.

**Основные места:** `config/progressive_pass1_contract.json`, `config/progressive_personalization_contract.json`, `scripts/progressive_pass1.py`, `scripts/build_progressive_pass1_work.py`, `scripts/ingest_progressive_pass1.py`, `.github/workflows/ingest-progressive-pass1.yml`.


---

## PPD-003 — PASS 2 is dossier-ready per item and independent from global PASS 1 completion

**Дата:** 2026-09-21  
**Статус:** superseded before production activation by PPD-004; retained as historical rationale for the dossier-ready and no-global-wait parts only

**Решение:** глобальный барьер `not_analyzed_count == 0` для старта PASS 2 отменён. PASS 1 и будущий PASS 2 являются независимыми GitHub-owned потоками: PASS 1 продолжает брать только текущие `not_analyzed` items, а PASS 2 может рассматривать только уже текущие `analysis_incomplete` items. Ни один pass не ждёт завершения другого и не блокирует его.

Конкретный `analysis_incomplete` item становится PASS 2 eligible только после того, как GitHub канонически принял и сохранил **current exact-compatible** Taste Steam Review Dossier для того же app/work identity. Буферный candidate, stale/expired dossier, wrong-app/wrong-work/cross-release dossier или dossier со старой/mismatched content-complete evidence binding не открывает PASS 2.

**Attempt budget:** ожидание Dossier, сама eligibility projection и нахождение в будущей recovery queue расходуют **0** PASS 2 attempts. Для одного текущего `semantic_generation_id + work_id` разрешена максимум одна автоматическая PASS 2 recovery attempt. Новый/обновлённый dossier сам по себе не сбрасывает этот budget. После израсходованной неуспешной попытки item остаётся видимым `analysis_incomplete` Tier 2 и выходит из automatic recovery до смены semantic generation/work identity по существующим правилам.

**Ownership:** GitHub владеет dossier acceptance truth, PASS 2 eligibility, scope/order, immutable binding, state и attempt accounting. Scheduled ChatGPT может получить только уже подготовленную eligible work unit. Dossier worker не может напрямую поставить item в PASS 2 queue. Canonical Dossier acceptance должна автоматически стать входом для GitHub eligibility recomputation без interactive intervention.

**Почему:** глубокая recovery без принятого exact-compatible Dossier повторяет лёгкую/случайную оценку и не даёт PASS 2 нового подтверждённого основания. Одновременно ожидание полного PASS 1 искусственно задерживает recovery уже готовых incomplete items. Per-item dossier-ready gate сохраняет bounded recovery и позволяет обоим pass идти параллельно без starvation и без retry loop.

**Не изменено:** PASS 1 остаётся one-shot coverage path без обязательного Dossier; Dossier evidence/identity/freshness semantics остаются в своих canonical contracts; PASS 2 runtime/scheduler/worker/processor этим решением не активируются.

**Основные места:** `config/progressive_personalization_contract.json#phase_c_pass2_design`, `config/progressive_pass1_contract.json` (PASS 1 unchanged), `config/taste_steam_review_dossier_contract.json`, `config/taste_steam_review_dossier_persistence_bridge.json`.

---

## TASTE-013 — Dossier progress is per-group and non-blocking

**Дата:** 2026-09-22  
**Статус:** implementation governed by `WORKER_TASK_TASTE_DOSSIER_NONBLOCKING_GROUP_PROGRESS_IMPLEMENT_01.md`.

**Решение:** maximal-contiguous-prefix promotion is superseded for normal Taste Dossier progress. GitHub owns one canonical state for every immutable predeclared group: `pending`, `accepted`, or `failed_or_invalid_pending_recovery`. A valid group persists independently even if an earlier different group failed. An invalid group is fail-closed only for its own identity, is quarantined/recorded for separate recovery, and is removed from normal first-pass traversal. Scheduled ChatGPT receives only GitHub's next pending projection and never owns retry, ordering, recovery, completeness, or schedule mutation.

**Completeness:** `normal_first_pass_complete=true` means no `pending` groups remain and may coexist with unresolved failed groups. Existing `full_backlog_complete` is not silently redefined: it retains the stricter all-required/all-accepted meaning. Downstream evidence consumers may use only canonically accepted dossiers; a failed group never counts as accepted evidence.

**Recovery:** failed groups remain visible through a separate GitHub-owned recovery projection. Normal first pass never automatically retries them. Explicit recovery may later reopen an exact same-snapshot failed group only under canonical recovery rules; create-only deterministic transport, exact plan/binding and strict validation remain mandatory.

**Почему:** a single semantically bad group must not become a head-of-line blocker for hundreds of unrelated dossiers. The g000005 incident proved that immutable create-only transport plus contiguous-prefix acceptance could leave canonical progress pinned forever after a correctly rejected artifact, even though later groups were independent work.

**Граница:** group size 3, strict dossier semantic validation, evidence/schema rules, snapshot/plan exactness, stale-snapshot isolation, GitHub control-plane ownership and hourly Scheduled Dossier cadence remain unchanged. No new queue, retry daemon, scheduler, PASS 1/PASS 2 behavior or Taste Semantic Producer behavior is introduced. The Scheduled Dossier worker is explicitly forbidden from enabling, disabling, pausing, deleting, rescheduling or editing its own task.

**Основные места:** `config/taste_steam_review_dossier_contract.json`, `config/taste_steam_review_dossier_persistence_bridge.json`, `config/taste_steam_review_dossier_recovery_contract.json`, `config/execution_ownership_contract.json`, `scripts/taste_steam_review_dossier_group_progress.py`, `scripts/taste_steam_review_dossier_buffered.py`, `scripts/taste_steam_review_dossier_worker_projection.py`, `scripts/taste_steam_review_dossier_recovery.py`, `config/taste_steam_review_dossier_worker_prompt.md`.



## PPD-005 — Deep eligibility recomputation wiring is reusable; old recovery-only predicate is superseded

**Дата:** 2026-09-22  
**Статус:** historical pre-activation record; eligibility premise superseded by PPD-004. The old inactive/runtime-adaptation status is superseded in current production by active `FAST-DOSSIER-DEEP-V1` contracts.

**Решение:** Progressive PASS 2 eligibility is a GitHub-owned derived projection, not a queue owned by a Scheduled Task. The same existing `scripts/build_progressive_pass2_work.py` / `scripts/progressive_pass2.py::recompute_eligibility` entrypoint is invoked after every canonical write class that can change current eligibility: accepted/recovered Dossier persistence, PASS 1 durable state persistence, daily pre-AI generation/binding/freshness rebuild, and future PASS 2 attempt persistence. These writers share the existing serialized `taste-steam-review-dossier-canonical-writer` GitHub Actions boundary so a later rebase cannot overwrite the PASS 2 projection with eligibility derived from older canonical inputs.

**Почему:** Deep eligibility now depends on current semantic generation/work identity, exact canonically accepted Dossier content/binding/freshness, Deep first-pass/recovery state and current authorization. The previously landed hooks after Dossier persistence, Fast/PASS 1 persistence, daily/current identity-freshness preparation and Deep/PASS 2 attempt persistence remain the correct recomputation boundaries. The old requirement that eligibility also depend on current Fast/PASS 1 `analysis_incomplete` is superseded by PPD-004 and must be removed by the next runtime-adaptation task. Separate concurrency domains would still permit stale projection overwrite after concurrent writers rebase.

**Freshness boundary:** daily preparation recomputes normal freshness/binding changes. Wall-clock expiry between GitHub writes does not create a new scheduler: prepared work carries the exact Dossier expiry, the future semantic worker checks expiry/binding immediately before starting an item, and GitHub recomputes authorization from current canonical truth immediately before accepting a PASS 2 result/terminal receipt. Expired or rebound work therefore cannot consume an attempt or become canonical.

**Граница (historical pre-activation, superseded):** at the time of this decision PASS 2 remained inactive until a separate accepted activation. Current production has since activated `FAST-DOSSIER-DEEP-V1`; the preserved invariants remain that projection consumes zero attempts, buffered/unaccepted/failed Dossier artifacts are non-authoritative, and no polling daemon, second queue owner, retry loop or additional recurring producer is created.

**Сознательно отвергнуто:** Dossier-only hook; PASS1-only hook; daily-only reconciliation; ChatGPT-owned queue/retry state; a new expiry polling scheduler; separate unsynchronized PASS 2 projection writers.

**Основные места:** `config/progressive_pass2_contract.json`, `scripts/build_progressive_pass2_work.py`, `scripts/ingest_progressive_pass2.py`, `.github/workflows/ingest-progressive-pass1.yml`, `.github/workflows/ingest-taste-steam-review-dossier-checkpoint.yml`, `.github/workflows/build-pre-ai-store-snapshot.yml`, `.github/workflows/ingest-progressive-pass2.yml`.


---

## PPD-004 — Fast / Dossier / Deep are independent stages with Deep as eventual authority

**Дата:** 2026-09-22  
**Статус:** canonical architecture; the former pre-activation note that Deep runtime adaptation was still required and production Deep was inactive is superseded. Current production runs active `FAST-DOSSIER-DEEP-V1` under the canonical Progressive contracts.

**Решение:** Progressive personalization uses three related but independent stages. PASS 1 is user-facing **Быстрый разбор** and provides provisional early fit/not-fit/incomplete coverage. Taste Steam Review Dossier is user-facing **Подготовка досье**, remains neutral evidence preparation, and never decides fit/not-fit. PASS 2 is user-facing **Глубокий разбор** and is the eventual authoritative personalized analysis for every current eligible game.

Deep eligibility does **not** require a prior Fast attempt, Fast completion, or Fast `analysis_incomplete`. A current game becomes normal Deep work when its Progressive semantic/work identity is current, an exact-compatible canonically accepted current Dossier exists, and no authoritative current Deep completion exists. Therefore Deep may run before Fast. If authoritative Deep completes first, future Fast work for that identity is suppressed; if Fast completes first, Deep remains required.

**Effective result precedence:** trustworthy current completed Deep fit/not-fit is authoritative. Otherwise a trustworthy current completed Fast fit/not-fit may remain the provisional effective result. Deep incomplete/error never erases a still-valid Fast provisional result. Stage history stays separate and Deep never rewrites Fast provenance.

**First pass / recovery:** every current Deep identity gets one normal first-pass attempt once its accepted compatible Dossier is ready. A normal unresolved/technical failure does not count as authoritative completion and moves only that identity into GitHub-owned non-blocking recovery state. Recovery is not a blind retry loop and has no hidden arbitrary quota: every recovery attempt requires a fresh GitHub-owned authorization tied to a concrete condition such as materially changed accepted Dossier/evidence, a corrected runtime/validation defect material to the prior failure, or an explicit canonical recovery action with recorded reason. Recovery attempt history is separate from normal first-pass accounting.

**Completeness:** `deep_normal_first_pass_complete` and `deep_all_current_authoritative_complete` are different canonical metrics. Recovery-owned items may count as normal-first-pass-accounted but never as authoritative completion. Dossier normal-first-pass completeness and all-accepted/recovered completeness remain separate under the Dossier contract.

**Presentation:** GitHub must emit explicit per-game Fast/Dossier/Deep stage states for the browser; browser inference from history/files/timestamps is forbidden. The future UI may render three small pixel-style card indicators and one compact `Статистика` control leading to a dedicated three-section statistics page. Each section uses its own named denominator; scope counts are never merged when Fast, Dossier and Deep scopes differ.

**Preserved implementation:** existing GitHub-owned recomputation hooks after canonical Dossier persistence, Fast/PASS 1 persistence, daily/current identity/freshness preparation and future Deep/PASS 2 persistence are reusable, as are exact binding, liveness, zero-attempt projection and serialized ownership safeguards. The old recovery-only eligibility predicate and its activation plan are superseded and must not be activated.

**Граница (historical pre-activation, superseded):** at approval time Deep/PASS 2 stayed inactive and this decision itself did not create/enable/run a Scheduled Deep worker or consume backlog attempts. Current production has since activated Deep under `FAST-DOSSIER-DEEP-V1`; Dossier evidence semantics and site ranking weights remain unchanged, and activation did not transfer scheduler ownership into this decision record.

**Основные места:** `config/progressive_personalization_contract.json`, `config/progressive_pass1_contract.json`, `config/progressive_pass2_contract.json`, `config/execution_ownership_contract.json`, `PROJECT_ROUTES.md`.


---

## TASTE-014 — Dossier retrieval boundedness is semantic/adaptive, not a fixed search/page count

**Дата:** 2026-09-23  
**Статус:** implemented by `WORKER_TASK_TASTE_DOSSIER_SEMANTIC_BOUNDED_RETRIEVAL_01.md`.

**Решение:** hard per-game ceilings of 8 web-search queries and 16 opened/read source pages are removed from the active Dossier worker and machine evidence contract. Boundedness is now defined by semantic progress: stop early when evidence is sufficient; otherwise continue only through mandatory or materially promising distinct retrieval routes while the current snapshot/plan/binding is live and ordinary invocation runtime/tooling safely permits progress. Materially equivalent query, locale, endpoint, list/index or already-proven unusable surface variants are not new routes and must not be retried without a materially new factual lead. When all reasonably discoverable mandatory materially distinct routes are exhausted and critical evidence remains insufficient, fail closed and publish nothing.

**Ledger / observability:** query and opened-page counters remain diagnostic execution facts only. Their corresponding limit fields are explicitly `null`; count ordinals are not semantic stop gates and cannot by themselves justify route exhaustion, `stop_gate`, or `why_not_executed`. Runtime/tool/transport blockers and binding/liveness changes remain valid invocation-level stop conditions only when directly observed.

**Почему:** a fixed 8/16 ceiling can terminate a legitimately progressing exact-product/Russian retrieval solely because an arbitrary ordinal was reached, even when a materially distinct required route remains. Removing that ceiling must not turn the worker into an unlimited crawler, so anti-loop control is route-semantic rather than numeric: equivalence suppression, distinct-route exhaustion, evidence sufficiency, exact identity, and ordinary invocation runtime remain the bounding mechanisms.

**Граница:** this decision supersedes only the numeric 8/16-bound portions of TASTE-008, TASTE-010, TASTE-012 and earlier implementation reports. Russian-attempt semantics, exact-product/appid identity, temporal pre-stop rules, privacy/provenance, source diversification, create-only buffered transport, group size, GitHub-owned recovery/completeness, and scheduler ownership remain unchanged. No replacement numeric ceiling, website quota, scheduler, queue, retry loop, checkpoint authority, persistence owner, or production Dossier run is introduced.

**Основные места:** `config/taste_steam_review_dossier_worker_prompt.md`, `config/taste_steam_review_dossier_web_evidence_contract.json`, `scripts/test_taste_dossier_semantic_bounded_retrieval.py`, `scripts/test_taste_steam_review_dossier_semantic_consistency.py`, `.github/workflows/validate-taste-dossier-buffered.yml`.

---

## TASTE-015 — Dossier sufficiency means downstream-ready neutral coverage

**Дата:** 2026-09-25  
**Статус:** implemented by `WORKER_TASK_TASTE_DOSSIER_PURPOSE_AND_COVERAGE_SUFFICIENCY_FIX_01.md`.

**Решение:** Taste Dossier is a neutral, profile-agnostic evidence package for a later personalized Deep analysis. The Dossier worker must not use the user's Taste profile to choose favorable/unfavorable evidence or to decide when research is complete. Its semantic objective is a sufficiently complete, balanced, evidence-grounded picture of the actual game experience so downstream Deep can later judge fit.

**Sufficiency / speed:** semantic coverage and downstream usefulness outrank throughput, ordinary latency and minimizing tool calls. One valid observation, one usable source, one Russian item, one generic positive or one complaint is evidence, not completion. `research_state:"sufficient"` / `stop_reason:"evidence_stable"` requires a structured neutral coverage attestation over the final serialized observations. A material unresolved dimension forbids persisted sufficient/stable output. Narrow slices such as localization-only, generic social enjoyment, one isolated mechanic/complaint, or aggregate sentiment cannot close research while broader materially distinct exact-product player-feedback routes remain reasonably discoverable.

**Compact dossiers remain valid:** there is no minimum review/source/search/page/observation count and no numeric completeness score. A compact dossier may close when it directly and credibly characterizes the central experience, or when remaining applicable material dimensions are genuinely unavailable after required materially distinct routes are exhausted and no critical material gap remains. Balanced investigation means checking meaningful strengths and weaknesses/trade-offs where reasonably discoverable; it does not require fabricated one-pro/one-con symmetry.

**Boundedness / ownership:** this does not authorize unbounded crawling. TASTE-014 semantic/adaptive boundedness, equivalent-route suppression, exact identity, Russian evidence, temporal checks, privacy/provenance, create-only transport, ordinary invocation runtime/tool/liveness boundaries, GitHub-owned scope/validation/persistence/recovery/completeness and Scheduled Task ownership remain unchanged. No recovery authorization or Scheduled Task action is introduced.

**Основные места:** `config/taste_steam_review_dossier_worker_prompt.md`, `config/taste_steam_review_dossier_web_evidence_contract.json`, `config/taste_steam_review_dossier_schema.json`, `scripts/taste_steam_review_dossier_strict.py`, `scripts/test_taste_dossier_purpose_coverage_sufficiency.py`, `.github/workflows/validate-taste-dossier-buffered.yml`.


---

## PPD-006 — Progressive semantic invocations traverse a frozen run-start authority asynchronously

**Дата:** 2026-09-24  
**Статус:** canonical; supersedes only the per-item mutable-latest freshness timing in PPD-005 and earlier worker prompts.

**Решение:** Fast/PASS 1 and Deep/PASS 2 no longer serialize already-predeclared sibling semantic work on GitHub ingest/manifest advancement. A Fast invocation freezes the current prepared manifest/profile pin once and traverses its ordered items without waiting for prior sibling ingest. Exact Fast transport existence means only “already submitted; do not recreate”; it never means accepted or attempted.

Deep establishes one GitHub-confirmed invocation boundary before semantic execution. The worker first creates one create-only `PROGRESSIVE-PASS2-RUN-START-MARKER-V1`; the existing GitHub PASS 2 ingest path confirms it. The marker commit's actual first parent—not a worker-supplied timestamp—defines `run_start_authority_commit`, and that marker commit's Git committer time defines `run_started_at_utc`. The confirmed authority freezes ordered work, immutable profile pin, exact Dossier SHA/binding/expiry state and recovery authorization identity/reason/condition. Dossier/profile/recovery/work changes after that boundary belong to the next invocation and do not trigger per-item rereads or retroactive invalidation. Every Deep result/terminal transport binds to the marker commit plus the GitHub-confirmed authority/time, and GitHub ingest requires that confirmation to have been durable before the result transport.

**Invalid Deep transport:** malformed/invalid exact authorized Deep result or terminal receipt remains zero-attempt. GitHub durably writes the existing ingest rejection receipt, removes the bad candidate from the active deterministic inbox path in the same canonical-writer transaction, keeps no separate raw rejected-payload archive and adds no rejected-payload fingerprint field. A freed path is not worker-owned retry authority: only a later GitHub-prepared run-start view can authorize another submission, and there is no same-invocation retry loop.

**Почему:** immutable predeclared siblings are independent semantic work, so waiting for canonical ingest between games creates avoidable head-of-line blocking. Conversely, checking mutable Dossier/recovery state between Deep games can invalidate work after it was legitimately authorized. Director review DRG-01 additionally proved that a worker-written `run_started_at_utc` cannot itself prove which `main` state was current at the real invocation boundary: an older authority plus a forged earlier time could otherwise masquerade as current. The one-time GitHub marker confirmation closes that gap without restoring per-item checks. Invalid zero-attempt transport must not permanently occupy a create-only deterministic path.

**Сохранено:** GitHub alone owns scope/order, canonical acceptance, attempts, recovery authorization, completeness and persistence; exact profile pin and exact work/Dossier/recovery identity remain strict; valid execution still consumes attempts exactly once; stale/unprepared work remains fail-closed; Fast and Deep remain independent; Dossier worker/progression behavior is unchanged; no scheduler/queue/retry daemon or Scheduled Task setting is added or changed.

**Основные места:** `config/progressive_pass1_contract.json`, `config/progressive_pass1_worker_prompt.md`, `config/progressive_pass2_contract.json`, `config/progressive_pass2_worker_prompt.md`, `config/execution_ownership_contract.json`, `scripts/progressive_work_authority.py`, `scripts/ingest_progressive_pass2.py`, `scripts/progressive_pass2.py`.


---

## PPD-007 — Deep run-start confirmation is a publication guard, not a semantic-computation barrier

**Дата:** 2026-09-24  
**Статус:** canonical; supersedes only the “confirmation before semantic execution” timing clause of PPD-006. The GitHub-owned confirmation guard itself remains mandatory.

**Решение:** Deep reads one exact `observed_main_commit`, reads and freezes the PASS 2 contract/work plus the exact profile/Dossier/recovery inputs from that immutable commit, and creates the existing create-only run-start marker before any semantic execution. Semantic computation may then begin immediately, but it is strictly provisional: it may use only that exact observed immutable view and has no attempt, persistence, or transport effect by itself.

Before the **first** Deep result or terminal execution receipt from the invocation is serialized/published, the worker must obtain the durable GitHub-owned `PROGRESSIVE-PASS2-RUN-START-RECEIPT-V1`. Publication is authorized only when the receipt is exact, `status:"confirmed"`, its marker path/nonce lineage matches the marker, and its `run_start_authority_commit` equals the exact `observed_main_commit` used for provisional semantics. The trusted `run_started_at_utc` still comes only from the marker commit's Git committer time through that receipt. A rejected, inconsistent, unsafe, or different-authority receipt invalidates all provisional work from the invocation and authorizes no result, terminal receipt, or semantic attempt.

**Delayed confirmation:** if the first provisional outcome is ready before the receipt exists, absence is not a failure authorization and never permits transport. The worker may perform only the bounded contract-defined wait/recheck sequence: one read when the first outcome is ready, then at most two delayed rereads after about 5 and 10 additional seconds (15 seconds total additional wait), while runtime/tool budget safely permits. If confirmation is still absent, the invocation stops without publishing or consuming an attempt. This tolerates the observed ~13-second GitHub confirmation latency without creating an unbounded poller, retry loop, queue manager, or second marker.

**Почему:** production anchor `202a0517b61d3462049afad503e57f2610c1eb05` was valid and later confirmed, but the scheduled worker stopped before semantics because the receipt had not yet appeared; this turned normal asynchronous GitHub persistence latency into zero-work invocations. Conversely, earlier anchor `90e8f5cc93c19950d5a4f4f016ce262f854c4eeb` was correctly rejected because observed main had been superseded. Therefore the confirmation remains the anti-race **publication** guard, while semantic computation before confirmation is speculative only.

**Сохранено:** GitHub remains sole control-plane authority for scope/order, marker confirmation, canonical acceptance, attempts, recovery authorization, completeness and persistence. Ingest must still prove that the confirmed receipt was durable before result transport and must reject missing/rejected/wrong-authority confirmation. No per-item mutable-current reread is restored; after one confirmation, frozen siblings continue without sibling-ingest waits. Fast prerequisites, Dossier acceptance/evidence semantics, Scheduled Task configuration, scheduler ownership and recovery ownership are unchanged.

**Основные места:** `config/progressive_pass2_contract.json`, `config/progressive_pass2_worker_prompt.md`, `config/execution_ownership_contract.json`, `scripts/ingest_progressive_pass2.py`, `scripts/progressive_work_authority.py`, `scripts/test_progressive_async_traversal.py`, `PROJECT_ROUTES.md`.

---

## PPD-008 — Deep start authority is the GitHub-selected marker parent, not whole-main stability

**Дата:** 2026-09-27  
**Статус:** canonical; supersedes only the PPD-006/PPD-007 rule that let a semantic worker preselect an observed whole-`main` commit and required the later marker parent to equal that earlier observation. The create-only marker, GitHub publication guard, immutable invocation view and trusted marker commit time remain mandatory.

**Решение:** Dossier and Deep remain independent stages and may advance in parallel. A new V2 Deep run-start marker contains only its schema/contract and a fresh nonce; it contains no worker-selected authority commit, PASS 2 work blob, contract blob or timestamp. The marker commit's actual single Git parent is the exact GitHub-selected `run_start_authority_commit`. Only after that marker exists does the worker read and freeze from this immutable parent the exact PASS 2 contract/work blobs, ordered work identities, immutable profile pin, exact accepted Dossier content/binding/expiry, recovery authorization and exact result/terminal paths.

A canonical Dossier/profile/work/repository write that lands **before** the marker is naturally included in the marker parent and therefore in this invocation. A write that lands **after** the marker belongs only to the next invocation and cannot retroactively cancel or substitute into the frozen run merely because `main` advanced. The marker commit's Git committer time remains the only trusted `run_started_at_utc`, and no Deep result or terminal execution receipt may cross the publication boundary before the durable GitHub confirmation proves that exact marker-parent authority.

**Stale-work protection:** V2 does not mean “accept any old commit”. The semantic worker cannot nominate an authority at all: GitHub chooses the actual marker parent. GitHub computes the exact PASS 2 contract/work blob identities from that parent, validates active prepared work/profile state, proves marker-only create semantics/path/nonce, and later ingest resolves the exact frozen work item/path/authorization from the confirmed authority. Existing consumed/retired/newer-accepted and exact authorization checks remain fail-closed. A worker therefore cannot revive a historical valid-looking work unit H when the actual V2 marker parent is current authority C; H cannot match C's GitHub receipt and frozen work lookup. Missing/rejected/mismatched confirmation or forged material bindings publish nothing and consume no attempt. Legacy V1 markers retain their original strict parent-equals-observed rule for transitional compatibility only.

**Ownership:** GitHub remains the sole control-plane authority for scope/order, eligibility, start authority, confirmation, attempts, recovery, acceptance, completeness and persistence. Scheduled ChatGPT may perform only a non-authoritative active/nonempty preflight, create one nonce-only V2 marker, then perform bounded semantics against the actual marker-parent view. No second scheduler, queue, retry daemon, backlog manager, Dossier serialization or per-item mutable-current reread is introduced.

**Основные места:** `config/progressive_pass2_contract.json`, `config/progressive_pass2_worker_prompt.md`, `config/execution_ownership_contract.json`, `scripts/progressive_work_authority.py`, `scripts/ingest_progressive_pass2.py`, `scripts/test_progressive_deep_parallel_frozen_start.py`, `.github/workflows/validate-progressive-pass2-core.yml`.

---

## PPD-009 — Completed Deep fit includes a separately grounded negative assessment

**Дата:** 2026-09-27  
**Статус:** canonical for the balanced Deep negative-assessment contract.

**Решение:** authoritative Deep fit and Deep negative assessment are separate dimensions. Every newly produced completed Deep result (`analyzed_fit` or `analyzed_not_fit`) must explicitly evaluate the accepted Dossier's negative and mixed observations/conflicts. A completed assessment may contain (a) a **confirmed personal risk** that is grounded in exact Dossier evidence and may affect ranking only through an already-existing canonical risk code/policy, and/or (b) a **grounded caution/trade-off** that is visible to the user but creates no ranking penalty by itself. A completed assessment may also contain no surfaced findings, but only after the exact Dossier negative/mixed candidate set has been explicitly evaluated. If material negative/mixed evidence cannot be responsibly classified, the negative assessment is `unresolved`; unresolved never means “no risks found”.

**Grounding:** the result binds each finding to one or more exact observation/conflict indices inside the already-bound immutable Dossier. GitHub validates those references against the exact Dossier SHA before persistence. The semantic worker cannot invent an unbound negative claim. Dossier remains neutral evidence preparation and never labels evidence as a personalized risk or ranking penalty.

**Scoring boundary:** confirmed personal risks may use only the existing grounded negative-code catalog and the existing final risk policy. This decision adds no score weight, penalty, priority layer, or frontend scoring rule. Display-only cautions carry no new `risk_code` and therefore cannot silently enter the score. The browser only presents producer-owned status/findings.

**Migration:** historical authoritative Deep completions produced before this contract remain valid for their historical fit/not-fit decision and are not automatically replayed, invalidated, requeued, or recovered solely to populate negative fields. When such a result lacks the new assessment, GitHub projects `legacy_not_evaluated`; the UI must say that the old Deep result did not evaluate/store negatives under the current contract and must not claim that no risks were found. Only future canonically authorized Deep executions naturally produce the new assessment unless a separately authorized migration/reanalysis task is created later.

**Ownership:** GitHub remains owner of Deep scope/order/eligibility, exact Dossier binding, validation, persistence, projection, completeness, risk-policy application, and publication. Scheduled ChatGPT remains the bounded semantic data plane. No scheduler, recurring stage, queue, retry daemon, backlog manager, quota, recovery shortcut, or Scheduled Task change is introduced.

**Основные места:** `config/progressive_pass2_contract.json`, `config/progressive_pass2_result_schema.json`, `config/progressive_pass2_worker_prompt.md`, `config/progressive_personalization_contract.json`, `scripts/progressive_pass2.py`, `scripts/refine_visual_ranking.py`, `scripts/card_explanation_policy.py`, `scripts/build_final_visual_payload.py`, `scripts/priority_ranking.py`, `web/app.js`.

---

## TASTE-016 — Directly observed exact-product player feedback is usable without permanent per-review identity

**Дата:** 2026-09-26  
**Статус:** implemented by `WORKER_TASK_TASTE_DOSSIER_PRAGMATIC_EVIDENCE_MODEL_FIX_01.md`.

**Решение:** Taste Dossier may use concrete player-authored/player-feedback content that the worker directly observes in one of three acquisition modes: `stable_item`, `inspected_collection_item`, or `search_result_observation`. A neutral stable item URL/`public_ref` remains preferred auditability metadata when already available, but a permanent item locator and transient author/account identity are no longer evidence-validity, Russian-gate, recurrence-strength, or Dossier-completion prerequisites. Locatorless collection/search observations require strict safe source-level exact-product binding and persist only a neutral synthesis, source provenance, acquisition mode, language/recency metadata and dossier-local join ids.

**Search/discovery representations:** a search/discovery result is usable evidence only when its returned representation itself exposes concrete player-feedback content, the result can be bound fail-closed to the exact intended product, and the content materially supports the serialized observation/conflict. Query wording, a domain hit, locale, aggregate review count/rating, or a result with no concrete player-authored content is discovery metadata only. Once usable exact-product feedback was visibly observed in the result representation, a later target-page open/read failure does not invalidate that observation merely because no per-item locator can be recovered.

**Russian gate:** `found_and_used` requires actually observed and used Russian/mixed player feedback, but that feedback may use any allowed acquisition mode. The retained `existence_established_retrieval_unresolved` / `existence_established_access_unresolved` states are limited to genuine inability to observe usable concrete Russian/mixed content; missing locator, missing author identity, or later target-page failure after usable result observation is not such an unresolved state. Aggregate-only Russian activity still cannot satisfy `found_and_used`.

**Dedupe / recurrence:** `feedback_id` and `mention_count` remain dossier-local compatibility/bookkeeping fields, not globally stable review identity or review-population truth. One observed support item can establish only anecdotal support. Stronger recurrence is qualitative and evidence-grounded from materially independent observations/sources; no semantic level requires N stable locators or transient-author identities. Obvious aliases/equivalent resurfacing must not be duplicated to inflate support.

**Supersession boundary:** this decision supersedes **only** the conflicting item-level permanent-locator, transient-author fallback requirement, and stable-locator numeric recurrence/count prerequisites in TASTE-008 and TASTE-010. It does **not** relax exact AppID/product/release/DLC identity, safe provenance/privacy, language truth, TASTE-012 temporal completeness, TASTE-014 semantic/adaptive boundedness, TASTE-015 downstream-ready 12-dimension coverage sufficiency, create-only buffered transport, immutable group planning, or GitHub ownership of scope/validation/persistence/recovery/completeness.

**Privacy:** raw review/post/search-result text, snippets, quotes, usernames/display names, Steam/account/profile identity, profile URLs and reversible/direct author-derived hashes remain forbidden in persisted Dossier artifacts. No persistent author registry is introduced.

**Architecture:** no scheduler, second queue, retry daemon, crawler, manual backlog replay, Dossier recovery authorization, Deep recovery authorization, or Scheduled Task setting/change is introduced. Historical accepted Dossiers are not rewritten in place; binding changes flow through normal GitHub-owned projection/refresh semantics.

**Основные места:** `config/taste_steam_review_dossier_contract.json`, `config/taste_steam_review_dossier_web_evidence_contract.json`, `config/taste_steam_review_dossier_schema.json`, `config/taste_steam_review_dossier_worker_prompt.md`, `scripts/taste_steam_review_dossier_strict.py`, `scripts/taste_steam_review_dossier_compact_provenance.py`, `scripts/test_taste_dossier_pragmatic_evidence_model.py`, `.github/workflows/validate-taste-dossier-buffered.yml`.


---

## TASTE-017 — GitHub derives Dossier temporal state from factual publication dates

**Дата:** 2026-09-27  
**Статус:** implemented by `WORKER_TASK_TASTE_DOSSIER_GITHUB_DATE_DERIVATION_AND_INGEST_ATOMICITY_FIX_01.md`.

**Решение:** Scheduled ChatGPT supplies only factual temporal inputs for Taste Dossier evidence: `publication_date: YYYY-MM-DD` when actually known and `publication_date:null` when genuinely unknown. It does not calculate age in days and does not choose `recent`, `older`, or `unknown`. GitHub derives the effective temporal state deterministically from the dossier `generated_at_utc` date under the unchanged canonical threshold: age <=365 days is `recent`, age >365 days is `older`, and unknown date is `unknown`.

**Supporting evidence:** temporal qualification for a current/historical observation is based on the actual bound `player_feedback_record` dates. An undated or currently reachable parent page cannot make an old or undated child recent. Mixed old/recent children under one source keep their own derived states. Unknown temporal evidence never satisfies a rule that specifically requires recent current-state support. Historical/durable evidence remains usable where the existing TASTE-012 semantics allow it.

**Binding / migration:** the worker schema/evidence/prompt binding changes explicitly. Old immutable candidates are not silently reinterpreted under the new temporal model and historical accepted Dossiers are not manually rewritten. Normal GitHub-owned projection/rebuild/refresh behavior remains the compatibility authority.

**Canonical failed-group outputs:** failed-group audit records and deterministic quarantine copies remain intentional GitHub-owned canonical outputs. They must be committed atomically with the corresponding Dossier progress/projection changes. Optional path absence must be handled per path and must never suppress staging of another canonical output; unexpected staging errors remain fatal.

**Pre-rebase safety:** after the local canonical commit and before any rebase/push, the canonical writer must assert `git status --porcelain --untracked-files=all` is empty. If not empty, it prints the exact remaining paths and stops. It does not stash, discard, auto-add unknown leftovers, or hide the error.

**Почему:** the Tiny Snow failure showed that asking the semantic worker to both collect dates and remember the 365-day classification can create contradictory temporal state even when the strict rule itself is correct. Moving the deterministic classification to GitHub removes redundant semantic judgment instead of adding another prompt-memory/pre-create gate. Separately, ingest run `36241650284` showed that one absent optional `data/control` path could make a combined `git add` fail while `|| true` hid the error, leaving intended audit/quarantine output outside the canonical commit.

**Сохранено:** TASTE-012 temporal completeness, TASTE-014 semantic/adaptive boundedness, TASTE-015 downstream-ready neutral coverage, exact-product identity, privacy, pragmatic evidence modes, immutable create-only transport, per-group non-blocking classification, recovery ownership and the single GitHub canonical-writer boundary remain strict. No scheduler, queue, retry loop, second validator, ChatGPT-owned pre-create gate, manual Tiny Snow recovery, or Scheduled Task action is introduced.

**Основные места:** `config/taste_steam_review_dossier_contract.json`, `config/taste_steam_review_dossier_web_evidence_contract.json`, `config/taste_steam_review_dossier_schema.json`, `config/taste_steam_review_dossier_worker_prompt.md`, `config/execution_ownership_contract.json`, `scripts/taste_steam_review_dossier_strict.py`, `scripts/stage_taste_dossier_canonical_writer.sh`, `.github/workflows/ingest-taste-steam-review-dossier-checkpoint.yml`, `scripts/test_taste_dossier_github_date_derivation.py`, `scripts/test_taste_dossier_ingest_atomic_staging.py`.

## PPD-010 — One-off legacy Deep full reanalysis with preserved accepted positives

**Status:** canonical migration decision.

**Problem:** current authoritative Deep completions created before PPD-009 remain valid fit/not-fit truth but project `legacy_not_evaluated` because their result contract could not represent balanced negative assessment. Reusing normal first-pass or recovery to revisit them would corrupt existing attempt/recovery semantics, while mutating the old accepted result in place would destroy audit history.

**Decision:**

1. One finite migration, `deep-legacy-full-reanalysis-with-preserved-positives-01`, may re-evaluate only current authoritative completed Deep identities that, at the immutable migration authority, still lack `negative_assessment` and therefore project `legacy_not_evaluated`.
2. GitHub owns the migration authority, finite scope/order, immutable identity/profile/Dossier binding, transport authorization, validation, persistence, history/current-result selection, counters and completion. Interactive chats do not author game semantics.
3. The exact migration evidence/profile view is frozen at one GitHub repository authority commit. Dossier state that lands before that authority may be included; Dossier writes after it remain independent and must not replace or invalidate the frozen migration evidence. No whole-`main` stability lock is created.
4. The existing Progressive Deep Worker remains the only semantic runtime. It uses the existing PASS 2 V2 run-start marker/confirmation publication gate for every migration invocation. No second Scheduled Task, scheduler, queue manager, retry daemon, or recovery owner is introduced.
5. Migration work uses the distinct work mode `legacy_full_reanalysis`. It is separate from `normal_first_pass` and `recovery`; it consumes neither the normal-first-pass budget nor recovery authorization/history.
6. For a prior `analyzed_fit`, the worker must reuse the exact previously accepted `positive_evidence` as the favorable side of the analysis. It must not research, invent, replace, expand, or silently drop those positives. For a prior `analyzed_not_fit`, the old accepted not-fit evidence is retained as the existing unfavorable/decision baseline; absent positive evidence is never invented merely to enable a fit.
7. The worker must fully evaluate every negative/mixed observation and every conflict in the exact frozen accepted Dossier under PPD-009. The new completed result may change outcome, fit level, confidence, taste factors, negative findings and therefore downstream score/ranking only through already-canonical policies.
8. A migration result may be `analyzed_fit`, `analyzed_not_fit`, or `analysis_incomplete`. `analysis_incomplete` does not erase the prior authoritative completed Deep revision; the prior revision remains the current effective result until a completed migration revision is accepted.
9. A successfully accepted completed migration revision becomes the current authoritative Deep revision. The complete prior Deep revision is retained immutably in revision history with its original semantic generation/work/Dossier/authorization/run-start/accepted-result provenance.
10. Migration transport is create-only and exact-bound. Replays are ignored, invalid/stale artifacts consume no normal or recovery attempt, and a target that no longer matches the frozen/current identity is not silently rebound to a newer identity.
11. The migration manifest is finite and durable. Once a target has an accepted migration revision it is never emitted again for this migration ID. Once every frozen target is accepted completed, accepted incomplete, or explicitly terminally unresolved under the migration contract, the migration is complete and cannot automatically rediscover later legacy rows.
12. Migration observability is GitHub-owned and separate from normal Deep accounting: migration id/authority, total/pending/submitted/accepted, changed/unchanged/incomplete, negative-assessment outcome counts, last accepted time and complete status. Existing normal-first-pass/recovery counters remain semantically unchanged.
13. Dossier production and its Scheduled Task continue normally. The migration does not edit Dossier contracts/state/workflows or any Scheduled Task configuration.
14. Existing scoring/ranking policy remains the only scoring authority. A confirmed personal risk may affect scoring only via an existing canonical risk code; cautions remain display-only.

**Fail-closed rules:**

- no migration item without exact current Deep identity, exact prior authoritative revision, exact pinned profile identity, exact frozen accepted Dossier path/content hash/binding and finite manifest membership;
- no fresh positive research and no worker-authored replacement positive evidence;
- no migration result may overwrite or delete prior revision history;
- no `legacy_full_reanalysis` item may be interpreted as normal first pass or recovery;
- no later mutable Dossier/profile/work state may be substituted into an already frozen migration target;
- no incomplete migration revision may displace a prior completed authoritative result.

**Implementation route:** `config/progressive_pass2_contract.json`, `config/progressive_pass2_result_schema.json`, `config/progressive_pass2_worker_prompt.md`, the finite migration manifest/contract, `scripts/progressive_pass2.py`, `scripts/build_progressive_pass2_work.py`, `scripts/ingest_progressive_pass2.py`, existing V2 run-start authority helpers, Progressive personalization/visual projection, and focused migration regressions.

**Why:** this preserves the accepted positive work already paid for, repairs the missing negative side with the now-canonical balanced Deep contract, retains an auditable old revision, and keeps all production execution ownership in the existing GitHub + Progressive Deep architecture.

## PPD-011 — Dossier / Deep release-year identity compatibility uses year-kind semantics

**Дата:** 2026-09-28  
**Статус:** canonical for Dossier -> Deep exact-product compatibility.

**Решение:** Dossier `game_identity.release_year` означает год первоначального выхода произведения/игры, который Dossier установил как часть neutral work identity. Progressive Deep `semantic_input.release_year` либо год, извлечённый из `release_date`, означает год текущего Steam/storefront release-date контекста. Это разные семантические поля. Их точное равенство не является cross-stage compatibility key и их расхождение само по себе не может делать текущий точный Dossier несовместимым.

**Строгая защита сохраняется:** hard compatibility остаётся fail-closed по exact AppID, exact prepared title/work identity, resolved Dossier identity, актуальному Dossier web-evidence binding и freshness/expiry. Неправильное издание, ремастер, DLC/base-game или другой продукт должны отклоняться, когда exact AppID/product identity не совпадает. Dossier release year остаётся обязательным identity evidence/corroboration и не становится игнорируемым полем.

**Правило для любого будущего year-gate:** год может быть hard key только если обе сравниваемые величины имеют один и тот же канонический смысл и класс источника — например original/work year с original/work year либо storefront year со storefront year. Сравнивать original/work year с storefront/re-release year как одно поле запрещено.

**Почему:** восемь текущих canonically accepted exact-AppID/exact-title Dossiers были ложно заблокированы Deep как `dossier_wrong_release_year`: Dossier хранил original/work year, а Deep сравнивал его с Steam release year. Удалить year semantics целиком было бы слишком слабым исправлением; правильная граница должна различать типы года, сохраняя exact-product protection.

**Миграция / ownership:** исторические accepted Dossiers не переписываются ради этой правки. PPD-010 one-off legacy Deep migration остаётся отдельной, её frozen 30-target scope/results не пересобираются и не переигрываются. GitHub остаётся control plane; Scheduled ChatGPT остаётся bounded semantic data plane; scheduler/queue/retry/recovery ownership и Scheduled Task configuration не меняются.

**Основные места:** `config/dossier_deep_identity_compatibility_contract.json`, `config/taste_steam_review_dossier_contract.json`, `config/progressive_pass2_contract.json`, `scripts/progressive_pass2.py`, focused compatibility regressions.



---

## PPD-012 — Progressive profile semantic identity is content-based; exact source commit remains execution provenance

**Дата:** 2026-09-28  
**Статус:** canonical for Progressive Fast/Deep profile identity and historical-current reconciliation.

**Проблема:** `PROGRESSIVE-PROFILE-PIN-V1` intentionally hashes exact immutable profile provenance, including `resolved_commit_sha`. That exact pin is correct for proving which bytes a semantic invocation used, but using the same provenance hash as the global semantic identity made a commit-only refresh of byte-identical `gaming_taste_live.json` create a new Progressive generation/work identity. PPD-010's completed 30 Deep migration revisions therefore became non-current even though the profile blob/content and every other semantic input were unchanged.

**Решение:** Progressive stores and validates two distinct identities. (1) **Semantic profile identity** is a GitHub-derived content identity over the canonical profile repository/path plus exact profile blob/content SHA-256/byte count and the existing semantic model/context bindings. A changed source commit/ref alone is excluded from semantic invalidation when those semantic bytes/bindings are identical. (2) **Execution provenance identity** remains the exact immutable profile pin over repository/path/resolved commit/blob/content SHA/bytes/immutable URL and is still frozen into each prepared invocation/result authority for audit and verification. Fast/Deep semantic generation and per-item work identity use the semantic profile identity; exact prepared work/result validation continues to require the frozen provenance pin appropriate to that invocation.

**Invalidation:** real profile byte/blob/content changes, taste model version changes, taste-semantics binding changes, candidate-context contract changes, and existing item fingerprint/context changes still create new semantic identity/work as applicable. Missing, malformed, inconsistent or unresolvable content identity fails closed. A provenance-only commit refresh cannot revive arbitrary historical state.

**Historical reconciliation:** GitHub may select an immutable previously accepted Fast/Deep result as current without rewriting it and without consuming a new semantic attempt only when it can prove exact semantic equivalence between the historical result's frozen profile/input authority and the current semantic binding: same canonical profile content/blob/bytes, same model/semantics/context contract, and same product/taste subject/item fingerprint/context. Compatibility provenance is projected separately; original result generation/work/profile pin/run-start/acceptance fields remain unchanged. If historical material is insufficient or inconsistent, reuse fails closed. PPD-010 migration accounting/history remains immutable and PPD-011 Dossier/year compatibility remains unchanged.

**Ownership:** GitHub remains sole owner of profile resolution, semantic identity/generation, work identities, eligibility, reconciliation/current-result selection, attempt/recovery accounting, persistence and publication. Scheduled ChatGPT remains bounded semantic execution against one exact frozen provenance view. No scheduler, queue, retry loop, recovery shortcut, backlog manager, whole-main stability rule or Scheduled Task change is introduced.

**Основные места:** `config/progressive_pass1_contract.json`, `config/progressive_pass2_contract.json`, `config/progressive_personalization_contract.json`, `scripts/progressive_pass1.py`, `scripts/progressive_pass2.py`, focused Progressive profile identity/reconciliation regressions.

---

## RU-DESC-001 — Missing Russian descriptions are observable, not a global publication gate

**Дата:** 2026-09-29  
**Статус:** implementation governed by `WORKER_TASK_RUSSIAN_TRANSLATION_NONBLOCKING_PUBLICATION_STATISTICS_01.md`.

**Решение:** отсутствие готового русского описания у части текущих игр не останавливает замену канонического visual payload и обычный Pages deploy. Сами правила принятия перевода не смягчаются: только exact-bound `good_ru` может стать `ready_ru`; неверный AppID, stale binding/provenance, weak/non-Russian текст и invalid transport продолжают fail closed на translation acceptance. `scripts/validate_russian_descriptions.py` остаётся строгим по умолчанию, а production build/deploy используют только явный nonblocking diagnostic mode.

**Наблюдаемость:** GitHub-owned translation status хранит `untranslated_game_count`, `last_translation_attempt_at_utc` и `last_successful_translation_at_utc`. Успешно принятый хотя бы один перевод обновляет success даже при оставшемся backlog; exact-bound worker error обновляет attempt, но не success; текущая проверка с нулевой translation queue считается и попыткой/check, и успешным no-work исходом. Исторические даты не выдумываются: при отсутствии достоверной истории допустим `null`.

**Statistics / browser:** финальный producer переносит только эти подготовленные факты в `processing_status` и привязывает payload к translation-status/contract provenance. Browser показывает отдельный блок `Переводы описаний`, может только форматировать producer timestamps в локальное время и не вычисляет их из page-load/deploy/commit time, карточек или возраста payload.

**Архитектурная граница:** GitHub остаётся владельцем scope, очереди, retry/completeness, validation, persistence, observability, visual build и publication. Existing scheduled ChatGPT runtime остаётся bounded semantic translator. Дополнительно разрешён только explicitly user-launched one-shot semantic-worker chat по каноническому `config/russian_description_manual_semantic_worker_prompt.md`: он читает текущую GitHub queue, переводит exact-bound work и пишет только result transport в существующий inbox; после каждого checkpoint обязан дождаться canonical ingest и перечитать свежую queue. Ordinary interactive developer/operator chat остаётся non-production. Новый scheduler, queue, retry daemon, Fast/Dossier/Deep state или browser authority не создаются.

**No-work семантика manual worker:** zero-result submission разрешён result contract, но считается attempt+success только если GitHub ingest видит exact current queue пустой. При непустой queue пустая submission не создаёт attempt/success progress. Timestamp всегда ставит GitHub, не semantic worker.

**Основные места:** `config/execution_ownership_contract.json`, `config/russian_description_translation_contract.json`, `config/russian_description_translation_result_contract.json`, `config/russian_description_manual_semantic_worker_prompt.md`, `config/progressive_personalization_contract.json`, `scripts/build_russian_description_translation_queue.py`, `scripts/ingest_russian_description_translations.py`, `scripts/progressive_personalization.py`, `scripts/validate_russian_descriptions.py`, `.github/workflows/build-daily-visual-payload.yml`, `.github/workflows/deploy-visual.yml`, `web/progressive-personalization-ui.js`.

---

## VISUAL-001 — Full visual publication binds to validated immutable snapshot

**Дата:** 2026-09-29  
**Статус:** implementation governed by `WORKER_TASK_VISUAL_STALE_SNAPSHOT_REBASE_RACE_FIX_01.md`.

**Решение (owner amendment 2026-12-03):** deterministic full visual build фиксирует exact material blob identities и проходит прежние validators на неизменяемом снимке. Сравнение при persistence теперь с последней canonical публикацией, а не с постоянно меняющимися источниками. Source-only movement не отменяет готовый snapshot; normal fast-forward push переносит только разрешённые output paths на свежий main, сохраняя исходный validated commit как достижимого Git parent. Concurrent primary publication не перезаписывается; independent newer status сохраняется; конфликт вспомогательных outputs fail-closed. Receipt и Pages подтверждают exact snapshot ancestry, original bindings и canonical/staged blob; более поздние изменения не выдаются за уже учтённые. Следующий штатный build учитывает накопленные результаты, без нового расписания или semantic retry.

**Freshness:** успешный workflow/push не равен полной свежести. Receipt доказывает exact material binding к исходному снимку, а не к живому HEAD. `validated_snapshot_with_source_progress` и прежний `deterministic_refresh_preserved_semantic_history` допустимы только при доказанном exact snapshot + canonical/staged binding; новые результаты не объявляются учтёнными. Старые receipts без snapshot proof остаются строгими.

**Почему:** build run #869 построил visual на `53767218...` с PASS2 blob `4435430...`, после concurrent advancement до `dede9ea...` / `b1967e42...` rebased уже рассчитанный JSON на новый parent и сохранил его как `2202a668...`. Whole-HEAD lock был бы слишком сильным и блокировал бы безвредные concurrent изменения, а blind rebase смешивает новый parent со старым derived snapshot.

**Не делать:** не блокировать Dossier/Deep/translation writers глобальной блокировкой; не требовать неизменности всего `main`; не пересчитывать Statistics в browser; не принимать workflow success как доказательство source freshness; не переносить rebuild/persistence authority из GitHub Actions.

**Основные места:** `scripts/visual_material_freshness_guard.py`, `scripts/visual_freshness_receipt.py`, `scripts/build_daily_visual_payload.py`, `scripts/build_final_visual_payload.py`, `.github/workflows/build-daily-visual-payload.yml`, `.github/workflows/deploy-visual.yml`.



---

## STEAM-DISC-001 — Minimum 50% discount, final visible cap remains 100

**Дата:** 2026-10-05
**Статус:** corrected user-approved product decision; implementation queued.

**Исправление:** прежняя запись ошибочно истолковала число “50” как число карточек. Пользователь уточнил: **50 — это минимальная скидка 50%**. Ошибочная задача была остановлена до реализации.

**Решение по витрине:** прежнее решение о жёстком максимуме **100 лучших актуальных предложений** сохраняется. Ограничение применяется только после допустимости, оценки наборов/семейств покупок и канонической сортировки. Нельзя брать первые 100 строк Steam.

**Обычные игры:** сначала максимально сужается текущая KZ-выборка по цене, скидке >=50%, типу содержимого и допустимому раннему отсеву совсем малоизвестных игр. Дорогие проверки идут только после дешёвых.

**Дополнения:** временно глобальный поиск всех дополнений не нужен. Сначала формируется набор подходящих базовых игр, затем ищутся и проверяются дополнения только для них. Отдельная задача добавит второй вход: базовая игра уже принадлежит пользователю в Steam. Владение не является положительной оценкой дополнения.

**Наборы:** наборы идут отдельной веткой текущих скидочных предложений и оцениваются до финального ограничения в 100. Не нужно перебирать все исторические наборы Steam. Для прошедшего дешёвые фильтры набора разрешено оценить входящие игры даже если они сами не участвуют в отдельной текущей акции. Поэтому дешёвый набор из нескольких подходящих игр может попасть в 100, хотя отдельные игры туда не вошли бы.

**Оценка, очередь и отображение:** внутренний список кандидатов **никогда не сокращается до 100 для целей глубокого анализа**. После дешёвых разрешённых отсечений весь оставшийся пул входит в область глубокого разбора. GitHub формирует порядок: сначала более выгодные покупки, затем игры с более высоким процентом положительных отзывов, затем с большим числом отзывов. **Срок окончания скидки не влияет на порядок глубокого разбора.** Эти признаки меняют только порядок обработки, а не допустимость и не итоговый рейтинг.

**Промпт Deep не используется как место настройки очереди.** Реализация должна вынести порядок в отдельный GitHub-owned файл правил/инструкций, который читает построитель очереди. При дальнейшей настройке порядка меняется этот файл, а не `config/progressive_pass2_worker_prompt.md`.

**Сайт не ждёт завершения глубокого разбора всего пула.** Он сразу показывает до 100 лучших по наиболее полным каноническим данным, доступным сейчас. После каждого принятого глубокого результата обычная сборка пересчитывает порядок, поэтому состав сотни может меняться. **Любая игра с текущим подтверждённым положительным глубоким результатом стоит выше любой игры, ещё не завершившей глубокий разбор.** Внутри группы положительного Deep действует обычная каноническая сортировка. Кандидат за пределами текущих 100 остаётся в очереди Deep и после анализа может войти в сотню.

**Малоизвестные игры:** совсем малоизвестные игры со слабым сигналом можно отсекать раньше, но не одной слепой границей по числу отзывов; нужен исключающий путь для явно исключительной ценности/качества.

**Наблюдаемость:** хранить и показывать число позиций на основных ступенях отбора.

**Граница архитектуры:** GitHub остаётся владельцем выборки, полноты, очередей, сортировки и публикации. Новая повторяющаяся стадия или отдельный ChatGPT-планировщик не создаются.

**Связанные задачи:**
- `WORKER_TASK_STEAM_DISCOVERY_50_PERCENT_DISCOUNT_TOP100_IMPLEMENT_01.md`;
- `WORKER_TASK_STEAM_OWNED_LIBRARY_DLC_SUPPORT_01.md`;
- `WORKER_TASK_SITE_CURRENT_TASKS_PAGE_01.md`.

## PPD-013 — Deep splits into independent analysis and comparative-calibration stages before production cutover

**Дата:** 2026-10-06  
**Статус:** frozen interfaces; not production-active until the dedicated integration/cutover task.

**Решение:** the target personalized pipeline is `Dossier -> Deep Stage 1 -> Deep Stage 2 -> ranking/publication`. Stage 1 and Stage 2 are separate semantic workers/chats with different prompts, work manifests, result schemas, inbox/state paths and responsibilities. GitHub remains the sole control plane for scope, ordering, exact bindings, validation, persistence, retries/completeness, Stage-2 anchor selection/window expansion and final numeric placement. No worker may write the other stage's artifacts or select its own cross-game scope.

**Stage 1:** independently analyzes one exact game from accepted Dossier + pinned taste profile. It serializes a short summary, positives, negatives, nuances, fit/not-fit/confidence and, only for a fit outcome, an approximate `provisional_deep_fit_score_0_56`. The game-specific signed point breakdown must reconcile arithmetically to the provisional score, but is an explanation of a holistic semantic judgment rather than a fixed category formula. No mandatory factor set, factor ceilings, fixed additive weights, Wishlist, deal economics or ranking-neighbor comparison is allowed.

**Stage 2:** consumes only the immutable accepted Stage-1 result, the pinned profile, and a bounded GitHub-selected window of already calibrated anchors. It does no web research, adds no game facts and never rewrites Stage-1 positives/negatives/nuances. It returns strict relative above/below judgments, reasons, a semantic calibration target and the comparative adjustment. A genuine contradiction returns a diagnostic; inability to justify a strict direction returns calibration-incomplete instead of a fake tie.

**Canonical numeric placement:** Stage 2 supplies semantic relative placement; GitHub owns strict insertion and deterministic local re-spacing. Accepted active fit candidates must have monotonic unique displayed calibrated fit scores. Integer-only scoring is forbidden. Canonical Stage-2 fit coordinates use two decimal places on 0–56: 0.01 provides 5601 positions and 101 positions inside a single one-point interval, enough for roughly 100 active candidates without large artificial gaps. The number is explicitly an interpretable coordinate of comparative order, not physical measurement precision. Distant unrelated games must not be arbitrarily renumbered.

**Score composition:** `personal_quality_0_60 = calibrated_deep_fit_0_56 + wishlist_bonus_0_or_4`. Wishlist remains an explicit GitHub-owned deterministic +4 signal. `total_score_0_100 = personal_quality_0_60 + deterministic_purchase_score_0_40`. Stage 2 cannot compensate for price/discount. The old independent achievements/duration/risk arithmetic is retired after cutover and its relevant meaning moves into Stage-1 semantic evidence/context to prevent double counting. Exact direct user ratings remain strong calibration anchors/constraints rather than a hidden additive bonus.

**Not-fit:** authoritative not-fit does not receive a fabricated positive-ladder score and is not a Stage-2 calibration candidate.

**Migration:** accepted exact-compatible Dossier evidence is preserved. Legacy Deep is classified by GitHub as `reusable_as_stage1` only when every mandatory new Stage-1 field can be mapped without semantic invention and without resurrecting the fixed five-factor score authority; otherwise it `requires_stage1_reanalysis`, while valid legacy factual findings remain preserved migration/audit evidence. Before cutover the current `FAST-DOSSIER-DEEP-V1` path remains authoritative; after cutover legacy Deep/Fast numeric scores are history only. Partial mixed authority is forbidden.

**Site mirror:** Statistics has separate Dossier, Stage 1 and Stage 2 blocks. A compact card never presents Stage-1 provisional or Fast score as final; pending Stage 2 is explicitly awaiting calibration. Detail order is fixed: short summary -> positives -> negatives -> other/nuances -> Stage-2 score change -> why above/below neighbors. It exposes Stage-1 score/breakdown, Stage-2 calibrated score/delta, Wishlist, personal /60, purchase /40 and combined /100.

**Activation boundary:** this decision freezes interfaces only. Existing `config/progressive_pass2_contract.json`, `FAST-DOSSIER-DEEP-V1`, current ranking and publication remain production authority until `WORKER_TASK_DEEP_TWO_STAGE_INTEGRATION_CUTOVER_01.md` passes all prerequisites and performs one coherent cutover. No semantic migration and no Scheduled Task configuration change is authorized by the freeze.

**Канонические файлы:** `config/deep_two_stage_architecture_contract.json`, `config/deep_stage1_contract.json`, `config/deep_stage1_result_schema.json`, `config/deep_stage2_contract.json`, `config/deep_stage2_result_schema.json`, `config/deep_two_stage_site_projection_contract.json`, `config/deep_two_stage_migration_contract.json`, `config/deep_two_stage_dependency_map.json`.



---

## VISUAL-002 — Local publication defects are quarantined; global authority remains fail-closed

**Дата:** 2026-10-07  
**Статус:** implementation governed by `WORKER_TASK_SITE_NONBLOCKING_FRESHNESS_AND_QUARANTINE_01.md`.

**Решение:** ошибка одного точно идентифицированного presentation-объекта/поля не является основанием оставлять весь сайт на старом snapshot. GitHub изолирует такой объект или только его неподходящий presentation fragment, записывает стабильный defect в `data/production/site/publication_quarantine.json` и продолжает публикацию независимых свежих данных. Если безопасный exact-compatible last-known-good fragment не доказан, проблемное поле скрывается нейтрально; semantic truth, Deep score/provenance и ranking не переписываются.

**Statistics:** текущие Fast/Dossier/Deep/translation counters вынесены в отдельный GitHub-owned `data/production/site/current_status.json` с exact source bindings. Pages публикует его как `web/data/status.json`; browser только отображает producer-owned поля и при отсутствии нового status artifact может временно использовать legacy `visual.processing_status`. Локальный card/content defect не должен удерживать Statistics на старом visual snapshot.

**Global fail-closed boundary:** отсутствие/нечитаемость canonical source, противоречие scope/accounting, неверная whole-payload schema/authority, невозможность доказать exact material binding или другой глобальный corruption по-прежнему останавливают небезопасную соответствующую публикацию. Локальная quarantine не используется как способ обхода global integrity.

**Ownership:** status projection, defect classification/reconciliation, fallback/omission, persistence и publication принадлежат GitHub/GitHub Actions. Новый scheduler, semantic queue, retry daemon или ChatGPT-owned backlog не создаются; Scheduled Tasks не меняются.

**Основные места:** `config/site_publication_resilience_contract.json`, `config/execution_ownership_contract.json`, `scripts/site_publication_resilience.py`, `scripts/isolate_site_publication_defects.py`, `scripts/build_site_status.py`, `data/production/site/publication_quarantine.json`, `.github/workflows/build-site-current-status.yml`, `.github/workflows/build-daily-visual-payload.yml`, `.github/workflows/deploy-visual.yml`, `web/app.js`, `web/progressive-personalization-ui.js`.

---

## DOSSIER-ASYNC-001 — Research → Assembly semantic execution never waits for GitHub

**Дата:** 2026-10-09  
**Статус:** implemented inactive architecture amendment, pending PR review; current one-stage production Dossier unchanged.

**Решение пользователя:** once GitHub has issued exact finite immutable per-game scope/bindings, neither Research nor Assembly may wait for GitHub acknowledgement, accepted-Research receipt or backpressure slot release. The former fixed 8 unresolved-slot rule was a semantic liveness bottleneck, not an agreed production quota. Resource limits are allowed only when GitHub issues **new** preauthorizations for a future invocation; they cannot revoke/stop traversal of already frozen work.

**Research → Assembly:** Assembly derives the pre-authorized item from its exact Git marker-parent and consumes the exact create-only submitted Research Git commit/path/blob/raw SHA-256/canonical SHA-256 with the original Research prepared-work blob SHA and frozen Assembly plan SHA. It does not impersonate a GitHub acceptance receipt. The Assembly candidate repeats all of those bytes/bindings in an immutable envelope. Provisional Assembly may run even if Research for A will later be rejected; only A's chain will be quarantined.

**Final authority:** GitHub alone eventually checks the Research marker/assignment, exact committed package and its strict Research verdict, immutable bytes consumed by Assembly, typed result, and current strict V2 final candidate. Valid individual candidates remain pending existing atomic three-game group validation before any canonical Dossier or Deep-ready state. A failed upstream Research invalidates the dependent Assembly result, never a sibling. No worker invents recovery/retry/scope. No two-stage semantic worker or production scheduler was implemented or activated.

**Why not accepted-only Assembly or 8-slot backpressure:** accepted-only handoff serialized semantic work on GitHub ingest latency; an unresolved-slot cap caused previously prepared work to stall simply because receipts lagged. Neither was part of the user's intended asynchronous execution model.

**Durable files:** `config/dossier_two_stage_async_buffer_contract.json`, `config/dossier_two_stage_interfaces_contract.json`, `config/dossier_two_stage_staging_contract.json`, `scripts/dossier_two_stage_async_buffer.py`, `config/dossier_async_assembly_result_v1.schema.json`, `scripts/test_dossier_two_stage_async_buffer.py`.

---

## PPD-014 — Exhausted finite Deep score-evidence migration releases ordinary Deep without claiming completion

**Дата:** 2026-10-15
**Статус:** canonical interpretation of the existing DEEP-SCORE-EVIDENCE-V1 finite one-off; no new retry or scheduler.

**Проблема:** a frozen migration may cease to have any authorized runnable target while retaining a target whose prior Deep revision no longer matches the frozen authorization. The original producer gated ordinary Deep only on `complete=false`, so one correctly counted `stale_or_missing_prior` target could stall all unrelated current normal eligible Deep work indefinitely. On the observed snapshot the manifest still had 43 frozen targets, 42 accepted (one already compliant), 1 stale, 0 pending, while the normal GitHub recomputation found 158 eligible games.

**Решение:** `complete` continues to mean all finite targets accepted or already compliant; an unresolved stale target must keep `complete=false`. Separately `exhausted=true` means incomplete, no runnable pending targets, and at least one stale/missing frozen prior. The original migration holds exclusive worker projection priority only while there are authorized pending targets; pending-but-submitted-and-unresolved work remains pending and retains priority. Once the finite migration is exhausted without runnable work, the existing `scripts/build_progressive_pass2_work.py` emits GitHub-computed normal Deep work in the already-canonical never-completed-first / oldest-last-successful order. This does not retroactively accept stale targets, rewrite prior revisions, substitute current evidence into frozen work, authorize retry/recovery or weaken future `score_findings` validation. Subsequent new work and its result acceptance remain subject to the current V2 run-start authority, confirmed receipt and exact-bound Deep score evidence.

**Почему:** terminal non-runnable exhaustion is an operational liveness condition, not evidence that an unresolved frozen migration target completed its semantic work. Treating them as the same would either fabricate an accepted analysis or starve unrelated normal work. No new queue or scheduler is necessary.

**Основные места:** `config/progressive_pass2_contract.json#score_explainability.migration`, `scripts/progressive_pass2.py::score_explainability_work_and_metrics`, `scripts/build_progressive_pass2_work.py::build_work_document`, `scripts/test_deep_score_evidence_explainability.py`.


---

## DOSSIER-NOTES-V2-001 — safety-only first boundary and independent final Assembly

**Date:** 2026-10-21. **Decision:** inactive implementation proposal, draft PR #239, not production authority.

**Problem:** old V1 Research requires a nearly complete schema (12 dimensions, source roles and year) before Assembly; correct but sparse findings are rejected for format/sufficiency, while Assembly is blocked from independent fact-checking outside named Research gaps. PR #235 documents the mismatch; the strict V1 adapter suggested by PR #234 would reproduce the wrong semantic intermediate gate. PR #232 additionally derives typed Git submission order from a mutable ready list, invalidating valid second publications.

**Choice:** keep immutable V1 historical bytes and existing strict final Dossier/group writer. Create separately versioned `DOSSIER-RESEARCH-NOTES-V2` in a new inactive namespace. GitHub issues a new finite original-six-group marker/manifest and alone checks assignment, privacy, safe locator, single-add Git proof and receipts; sparse Research is transmitted without semantic acceptance. Assembly is the **second and last** semantic stage: it independently verifies/augments notes, records conflict/source provenance and either submits a strict final V2 candidate or honest typed terminal outcome. GitHub still performs strict final validation and atomic existing three-game acceptance. No third agent, forced 12-dimension Stage1 serializer, retry loop, state/production change, scheduled task or reuse of old marker.

**Compat/risk:** preserve V1 routing and contract hashes; the V2 typed-prefix guard is based on original frozen authorized order, never transient ready statuses. Actual reviewer independence needs authenticated GitHub account resolution and Director approval, not regex. Synthetic passing CI is not semantic accuracy, publication authorization or PR #232 merge eligibility. Future V2 issuer/receipt persistence/real writer integration require independent QA and explicit separate approval. Implementation: `config/dossier_research_notes_v2_contract.json`, `scripts/dossier_research_notes_v2.py`, V2 schemas/prompt and PR-only tests in draft PR #239.


**QA amendment 2026-10-22 / PR #239:** independent QA found that merely pinning 18 AppIDs is insufficient if titles/edition and original assignment IDs can be rewritten. V2 now verifies against the *exact original frozen Research buffer Git blob* using immutable byte-for-byte source and per-item original full-assignment digest. Unlike the old original year, the frozen exact title (including edition suffix) must never be rewritten for a different product, while factual year conflicts remain Stage2 research questions. Stage2 isolates Research transport failure per AppID using typed `classify_research` and retains immutable 18 traversal without sibling stoppage. No third semantic stage, retry manager, new scheduler, V1 mutation or production privilege is introduced. Reason: preserve product identity and independent liveness simultaneously.


---

## VISUAL-003 — Depth-safe visual-to-Pages publication uses exact direct dispatch

**Дата:** 2026-11-11. **Статус:** реализация предложена в draft PR #434; не активирована до принятия и проверенного production deploy.

**Причина:** нормальный ночной граф Steam → Feed → Pre-AI → Visual → Pages содержит четыре последовательных workflow_run перехода. GitHub допускает не больше трёх; поэтому готовые 100 игр остаются не опубликованы, хотя отдельные push/manual-triggered Pages deploy иногда скрывали дефект (83 = 100 старых − 17 истекших).

**Решение пользователя:** оставить сборку и публикацию отдельными GitHub Actions, после успешного фактического build/giveaway/commercial producer job явно запускать Deploy через workflow_dispatch с точным run ID и attempt. Не объединять рабочие производящие стадии и не добавлять отдельное расписание.

**Гарантии:** только main; job-local actions:write; deploy проверяет точный GitHub producer workflow/run/attempt, успешно завершённый producer job, оригинальный freshness receipt и исходный/стадийный Git blob через неизменённый visual_freshness_receipt verifier. Детерминированно сохранённый visual с незавершённой semantic history допускается только с точным observed_visual, без ложного статуса полной свежести. Отдельная workflow_run подписка на Build daily visual payload удаляется во избежание двойного запуска; status-only workflow_run, push и manual входы остаются.

**Границы:** GitHub владеет control plane и публикацией; нет нового worker, scheduler, retry loop, Steam re-fetch, live браузерного перерасчёта. PR CI и независимая QA не являются подтверждением доставки: отдельно требуется штатный ночной запуск и HTTP read-back опубликованного JSON.

**Места:** .github/workflows/build-daily-visual-payload.yml, .github/workflows/deploy-visual.yml, scripts/visual_deploy_dispatch.py, scripts/test_visual_deploy_dispatch.py, reviews/worker_reports/visual-depth-safe-direct-pages-dispatch-implement-01.md.

---

## DOSSIER-CONNECTOR-001 — lean one-shot Research/Assembly transport (2026-11-14)

**Owner approval:** remove all unjustified/repeated GitHub Connector checks; preserve existing production and the strict GitHub-owned independent writer.

**Problem:** initial first-party GitHub Connector transport (PR #445) used repeated authenticated GETs for permissions, fakeable committer name/time, repeated original one-add diff checks, full first-parent traversal every time, full byte readback and multiple HEAD reads for each one-add commit. A six-game manual worker exceeded ChatGPT Code Mode's per-call tool budget before semantic work. No claim that these duplicate checks detected a real production failure was found; synthetic adversarial tests are not measured failures.

**Decision:** prove owner success and exact grant/manifest/marker/authorization Git parent chain **once per invocation**, retain exact manifest+assignment title/edition/phase binding; fetch only the current phase and receipt schema. Replace full historical sandbox traversal with one GitHub compare when resuming. Drop redundant permission precheck, untrusted Git committer timestamps, repeated main ancestry compare, duplicate pre-write HEAD/file-existence reads, self-authored commit/tree re-fetch and per-commit byte readback. Per new file retain one GitHub blob/tree/commit + **non-force expected-head CAS** + one branch ref readback. Keep separate Research/Assembly typed candidate and receipt commits; terminal strict writer re-verifies original Git one-add, bytes, evidence and downstream acceptance. No automatic retry or hidden queue; failed/ambiguous CAS stops. Scoped to `scripts/dossier_notes_v2_connector_transport.mjs`, its tests, runbook and semantic prompts; original token-backed Python route unchanged.

**Tradeoff:** connector's readback attests branch publication, **not independent byte-by-byte content equality**; individual source integrity and historical one-add remain the existing strict GitHub writer's responsibility. A candidate-only/unpaired receipt remains a STOP, not accepted result. Reopened worker independently refreshes owner proof and current HEAD. Code Mode can use the same verified context across items without replaying immutable checks.

**Verification:** synthetic Node adversarial tests and existing Python V2 source/writer checks in GitHub PR CI. They do not constitute live Research or canonical acceptance.


**Self-QA amendment, 2026-11-14 (PR #446):** live ChatGPT Code Mode verification established a **20 nested GitHub-tool-call maximum**. A 14-call issuer preflight plus a 10-call Research publish still needs 24 calls, so the original PR #446 optimization (green synthetic tests) did NOT solve the actual runtime block. Corrected in the same PR: first Code Mode invocation completes only full owner preflight and yields exact session handoff; each subsequent invocation resumes only that immediately preceding verified state with one remote branch HEAD read and performs exactly one item candidate+typed receipt in 10 additional calls (11 total). The handoff's SHA256 is accidental-drift detection, NOT trust provenance: never take a handoff from user-provided files, other chats or web. Failure/loss/ambiguous write always requires a fresh real GitHub preflight. Strict GitHub writer unchanged; synthetic tests now assert the actual call budget. No new grant or automatic queue/retry. Real semantic publication remains untested.

---

## DOSSIER-RESEARCH-ONEWRITE-002 — Research owns content, GitHub owns receipts (2026-11-14)

**User decision:** do not make browsing-access logs, page-opening evidence, source timestamps, or minimum source counts mandatory in the lightweight Research stage; use a separate, explicitly requested audit only when quality is suspect. Maximize simplicity of the interactive semantic worker rather than optimizing dozens of manual GitHub calls.

**Problem:** the existing manual V2 connector path obliges ChatGPT to copy a long transport program, establish a 14-call issuer preflight, maintain a SHA256 handoff between calls, and execute approximately 11 GitHub operations per game for candidate and typed receipt. Repeated handoff errors consumed time despite correct sandbox Git persistence.

**Implementation choice:** reuse the *existing* frozen manifest, create-only canonical Research inbox path, immutable assignments and V2 validators; accept omitted `source_log` while retaining safe validation when present. ChatGPT reads a single GitHub-frozen manifest, performs Research and creates one Research file per game via the connector. A separate **owner-only, manual, first-attempt** GitHub Actions workflow validates actual owner authorization and Git introductions, then creates immutable typed receipts for all independently submitted items. No worker-created receipts, handoff, automatic retry, schedule or canonical production writes. Assembly continues requiring the same unchanged typed Research receipt before it may act. Existing fresh6/original18 immutable files are not rewritten.

**Trade-off:** one manual GitHub owner ingest per batch replaces per-game technical traffic; the Research submission alone is not acceptance. The quality of semantic notes is not technically guaranteed by validating a browsing log. A real new owner-authorized live batch is still required to measure end-to-end wall time and verify live GitHub behavior. Source PR #450; original architecture design PR #449.

---

## DOSSIER-NOUI-003 — Owner-merged cohort source is a single-use no-UI issuer (2026-11-15)

**User approval:** repeat six Research games, do not ask the owner to navigate GitHub Actions, paste SHAs or trigger workflows. Source PR #452; **not live until accepted owner merge and successful actual GitHub run**.

**Decision:** the exact new source file `config/dossier_notes_v2_batches/dossier-notes-v2-fresh6-20261114-rerun1.json`, **introduced for the first time** by an authenticated owner push to `main`, may cause one GitHub-owned Freeze→Authorize transaction. Python validates first-attempt owner actor/ID, real push event sender, before/after and first-parent source introduction, immutable 2026-11-11 source pins, current-main SHA and absent sandbox. GitHub writes grant, deterministic manifest, unique marker and marker-direct-child authorization as distinct commits. The authorization pins the originating main SHA and run ID; later semantic transport must verify a real completed successful owner Actions run via the GitHub API. A chat claim, PR CI, arbitrary sandbox push or Git committer label is not authority.

**Research:** each user-invoked semantic worker submits at most one create-only GitHub candidate per game. An exact owner-authenticated sandbox candidate push wakes the trusted-main Python validator, which independently verifies one Git introduction, unchanged assignment, original event, actual owner issuer, strict schema/bytes and CAS before making typed per-item receipts. Events are serialized; per-item invalid states remain truthful and do not block other candidates. Existing manual issuer/ingest are preserved. Receipts do not attest semantic quality or final acceptance; Assembly and strict writer remain separate, no automatic semantic retry or recurring task.

**Why:** GitHub connector can write files and owner commits but not dispatch Actions manually; moving issuer control to ChatGPT or asking for manual Actions UI would reproduce the technical burden. A narrow owner-authenticated GitHub push route removes the UI dependency without extending permission to unrelated cohorts or branches. Non-force Git CAS prevents races, but **actual owner run and sandbox push permissions must be proven after merge**, not inferred from synthetic PR checks.

---

## DOSSIER-V2-REPLAY-004 — New owner-issued Assembly trial preserves old Research semantically without forging Git ancestry

**Date:** 2026-11-17. **Status:** bounded source proposal PR #470, not live until independent L3 + owner source merge and actual one-use GitHub run.

**Problem:** all six original frozen Assembly result and receipt paths are occupied (four typed `assembly_missing_evidence`, two strict-item-ready). `assembly.no_retry_between_invocations=true`, one-add receipts and create-only connector forbid publishing another result in the original trial. A distinct existing owner-issued cohort changes frozen assignment/marker/manifest, so old Research commits cannot be named as its original stage-1 introductions, even though the Research notes remain useful and materially uncontradicted.

**Decision:** for the user's same six-item Assembly rerun, add one exact *owner-main-push-only* new cohort with a pinned historical old sandbox HEAD, old Research candidate commits/blobs and typed receipt blobs. In the owner GitHub Action, check original full Git proof and owner authorization before deterministically transferring the **Research semantic fields unchanged** into six new manifest-bound Research candidates plus new strict typed receipts. These new one-add introductions, not forged old SHAs, become the new Assembly handoff. Only Assembly is re-run by an explicit user-launched semantic worker after actual new owner Action success; its strict final firsthand-player evidence duties remain independent. Existing two old ready Assembly candidates are preserved but **not silently credited** as accepted to the new trial; all six are in the new attempt.

**Why not:** no force overwrite, extra old-path retry, cross-trial SHA impersonation, automatic full Research redo, conditional skip of two AppIDs without user request, new scheduled task/queue, or live/canonical/Deep write. GitHub maintains one-use authority, immutable provenance and sandbox-only strict writer. This choice adds a *one-off deterministic copy* rather than weakening generic V2 source validation or inventing retry semantics. Risk: new owner issuer/rebind lineage needs independent L3 and verified real run before semantic launch.

**Code:** `config/dossier_notes_v2_batch_policy.json`, new versioned replay cohort contract, `scripts/dossier_notes_v2_batch_route.py`, `scripts/dossier_notes_v2_batch_issuer.py`, `scripts/dossier_notes_v2_assembly_replay_seed.py`, dedicated owner-push workflow, new one-shot Assembly launcher and existing strict receipt/writer; report `reviews/worker_reports/dossier-v2-fresh6-assembly-rerun2-implement-01.md`.

## DOSSIER-LEAN-001 — Use lean semantic findings, not per-review ledger, in isolated Notes V2 (2026-11-19)

**User direction:** simplify the Research→Assembly evidence system. Detailed player-feedback IDs, mention counts, 12-field coverage bookkeeping and independent Assembly source discovery have no established incremental benefit for Deep recommendations. GitHub schema consistency alone is not a measured quality improvement.

**Decision (isolated trial only):** retain exact frozen AppID/title/edition, meaningful balanced `observations` and `conflicts`, basic safe public source links when known, explicit unknowns, cautious confidence and dated support for material `current`/`historical` claims. Add separate `DOSSIER-NOTES-V2-LEAN-FINAL-V1` schema and validator; do not generate per-review records, author identities, fake source claims, mention totals or blanket second web research. Assembly must use Research findings by default and inspect external facts only for a *specific observed* material contradiction or identity/temporal obstacle. Minimal semantic sufficiency matters more than the number of linked reviews.

**Safety and ownership:** This is a new **sandbox-only** Notes V2 candidate type under the existing GitHub owner-issued immutable assignments and isolated writer. Production's `TASTE-STEAM-REVIEW-DOSSIER-V2` schema, strict validator, current cache/Deep compatibility binding, scheduled task, source ownership and canonical writer are unchanged. A lean candidate must **not** be presented as existing canonical/Deep-ready Dossier evidence. Existing 2026-11-17 rerun2 one-add paths cannot be rewritten or retried. Explicit future owner approval is required for a new pilot cohort or a separately designed canonical/Deep cutover.

**Evidence for minimization:** Current Deep consumes game-specific `observations`/`conflicts` for the profile-fit score and risk assessment; it does not directly compute personal score from per-review IDs or recurrence totals. Historical Deep diagnostic identified **eight** incomplete outcomes caused by thin *semantic game coverage*, while four completed controls relied on decisive game-specific findings despite sparse sources. Separate 10-dossier audit found schema-valid provenance could still conceal unsupported claims. None proves that mandatory individual-review bookkeeping improves recommendations.

**Deep compatibility preview amendment (2026-11-19):** the read-only `scripts/dossier_notes_v2_deep_compat.py` adds a versioned schema-SHA-bound, AppID/title/release-year/digest/expiry-checked *isolated sandbox* compatibility gate. `scripts/progressive_pass2.py` retains its unchanged default canonical strict V2 eligibility; lean acceptance requires the explicit local `lean_sandbox_preview=True` flag and a path restricted to the existing Notes V2 sandbox. Its real score/negative functions may then consume lean `observations`/`conflicts` without fabricating a legacy `provenance` ledger or changing historical Deep results. No production caller sets this preview flag, and the canonical writer/Deep issuer remains strict.

**Compact temporal amendment:** `sources[].published_on` is optional and is only required for a final `current`/`historical` observation. The observation's `as_of` must match a bound dated player source; Steam URLs must carry the exact AppID and a generic storefront/reviews collection cannot masquerade as a dated concrete post. This remains **structural provenance**, not live authentication of a source or proof that the text is truthful. Unverifiable technical complaints stay `uncertain`.

**Acceptance checks before any activation:** new lean format must pass exact work/edition and temporal/privacy checks, Research→Assembly offline tests, isolated writer safety and sibling tests, end-to-end QA against real game samples, and an explicit compatibility decision for Deep. Do not assume successful schema CI demonstrates source truth or measured downstream fit gains.

---

## DOSSIER-LEAN-002 — Separate inactive canonical Lean binding and exact committed owner receipt (2026-11-22)

**Status:** IMPLEMENT in source Draft PR #471; independent L3, exact-final-HEAD CI and owner activation decision pending; no live canonical Lean or normal Deep authorization granted.

**Decision:** preserve the existing strict `TASTE-STEAM-REVIEW-DOSSIER-V2` reader, complete historical dossiers and accepted Deep outputs unchanged. For future separately authorized Lean material, introduce a **different versioned** format/quality/receipt binding rather than inventing `provenance.player_feedback_records`, feedback counts or strict V2 `web_evidence_contract_binding`. A Lean label, read-only sandbox preview or standalone file can never become authoritative merely by passing the Lean schema: the exact frozen original Research→Assembly Git lineage must validate, the existing owner writer must commit one exact canonical store file and bound receipt, and the Deep issuer must receive the distinct binding. Default switches for Lean writer, reader and normal Deep are all `false`.

**Hash distinction:** the established Dossier writer receipt names the canonical-JSON-object SHA256, while the existing Deep canonical loader binds SHA256 of **exact stored bytes**. Retain and validate both; do not silently replace one with the other or alter legacy receipt structure. Versioned Lean provenance binds the canonical object, raw stored bytes, approved frozen assignment and exact receipt independently.

**Why:** a superficially compatible Lean document can contain semantically useful positive/negative observations but has none of the legacy per-review ledger. Treating it as strict V2 would either reject legitimate compact content or encourage fabricated evidence. A separate default-off dual-reader retains rollback safety and historical compatibility without automatically redoing Research/Assembly, promoting old trial objects, or changing a scheduled process.

**Trade-offs / not proven:** the slim source URL/date and original release-year values are self-reported and syntactically verified, not a new independent semantic truth oracle; offline Git fixtures do not prove live GitHub owner execution. Distinct old strict files cannot be replaced with Lean through the existing create-only collision guard. Production cutover, historical migration, exact issuer proof in live GitHub and representative real-game semantic adequacy remain separately authorized follow-ups, not implied by a green CI.

**Locations:** `config/dossier_lean_canonical_dual_format_contract.json`, `scripts/dossier_lean_canonical_dual.py`, `scripts/taste_steam_review_dossier_buffered.py`, `scripts/taste_steam_review_dossier_web.py`, `scripts/progressive_pass2.py`, `scripts/test_dossier_lean_canonical_dual.py` and `PROJECT_ROUTES.md`.

---

## DOSSIER-GENERIC-REPLAY-005 — Repeated Assembly must not require new source PR (2026-11-23)

**User decision:** stop the hardcoded rerun3 implementation and make future user-approved “repeat second stage, reuse same Research” requests reusable. Each manual user request may authorize ONE fresh Assembly semantic attempt against an exact existing, accepted owner-issued Research source; a GitHub job retry itself does NOT authorize a second semantic attempt.

**Problem:** the earlier rerun2 source workflow hardcoded the destination trial in the source code and required adding a new cohort contract to `main` for every repeat. This made the same GitHub engineering change necessary for rerun3, rerun4, etc., even when old Research/receipts were unchanged. Reusing the existing trial would violate one-add immutable Assembly candidates/receipts and could forge a new marker lineage.

**Decision:** introduce a versioned, explicit-owner-request-only **branch push** endpoint `dossier-assembly-requests/<nonce>` plus one create-only `replay_requests/<nonce>.json`. This uses the currently available GitHub connector's `create_branch` and `create_file` actions without requiring the owner to manually operate GitHub UI or pretending that the connector has a workflow-dispatch method. Only the first authenticated owner push adding exactly that file to a branch directly forked from current `main` can issue. A single reusable GitHub workflow validates (1) owner/event/commit ancestry and uniqueness, (2) an independently owner-issued earlier Notes V2 Research sandbox and its real completed first-attempt Actions run, (3) every requested AppID/title/edition and original Research single-add+typed receipt, and (4) the selected subset in frozen source-manifest order. GitHub creates a new request-nonce-scoped manifest/assignment/marker/direct-child authorization and deterministic copies of Research into new single-add packages/receipts. The separately user-launched Assembly worker is constrained to the resulting owner-confirmed sandbox; old strict/lean results and original paths remain immutable.

**Why not:** no new `main` cohort/issuer code per repeat, no self-issued chat grant, no arbitrary AppID Research construction, no reuse of stale Assembly SHAs, no force overwrite, no automatic retry/backlog scheduler, no main-merge auto-issue, and no production/Deep/canonical Lean flags. Requiring a fresh user-approved request and unique branch makes the audit source explicit. The one-use fixed rerun2 source and original18 remain backward-compatible and unchanged.

**Risk/tradeoff:** the connector has no documented `workflow_dispatch` action, so the two connected GitHub create-only calls stand in for the manual UI. Real owner identity for that particular request-branch push is not proven by offline PR CI; the first live request remains a separately authorized end-to-end verification. If owner identity/path trigger cannot be authenticated, fail with `BLOCKED_AUTHORITY`, never fake success. GitHub action technical reruns are rejected by `run_attempt==1`. Source provenance is checked only for already legitimate owner-issued non-generic batch Research; recursively treating generated replay Research as a new source is disallowed to limit authority-chains.

**Files:** `config/dossier_notes_v2_generic_replay_policy.json`; `.github/workflows/issue-dossier-notes-v2-generic-assembly-replay.yml`; `scripts/dossier_notes_v2_generic_replay.py`; existing `dossier_notes_v2_batch_route.py`, `dossier_research_notes_v2.py`, receipt/connector/isolated writer boundaries; `config/dossier_notes_v2_generic_assembly_replay_runbook.md`; `scripts/test_dossier_notes_v2_generic_replay.py`. Source PR #476, not merged/activated by the worker.

---

## DOSSIER-LEAN-AUTO-003 — A failed first owner writer still consumes its attempt; one separately approved recovery is not a generic retry (2026-11-25)

**Owner decision:** after the exact initial manual run `45540222575` failed on a stale cohort preflight before any write, the user explicitly approved **one separate new automatic attempt** on the same original frozen six; this was NOT a request to rerun the failed workflow or to grant arbitrary automatic retries. Its versioned sandbox-only scope is `config/dossier_lean_writer_auto_ready_v1.json`, which remains `activation_enabled=false` pending reviewed source, independent L3 and separate live activation consent.

**Why:** ignoring the historical failed first attempt or reinterpreting a new Actions `run_attempt=1` as unspent per-trial authority would bypass `single_owner_first_attempt_only` and `automatic_retry=false`. Future silent retries must also be impossible after zero-write and failed-push outcomes. The new source path therefore proposes an independent one-use GitHub control-branch claim committed before invoking the existing shared writer; the claim survives failed/accepted executions and subsequent wakeups suppress. Its creation must follow complete exact sandbox READY validation and first owner/source authentication. An ordinary PR, sandbox branch push or arbitrary bot identity must never authorize writer.

**Rejected approaches:** reusing the old failed manual workflow; turning on global `allow_automatic_writer`; blindly processing every generic replay; scheduling a poller; accepting untrusted mutable sandbox workflow code with write permission; moving writer/Deep to ChatGPT; automatic retry after claim failure; a source merge that launches a real writer before independent review.

**Boundary / new opt-in design:** the same draft PR #484 adds an **optional** per-trial `lean_auto_writer:true` in the **first real owner-issued generic Assembly request**, not a general automatic permission for all generic requests. This opt-in is bound into immutable owner grant and authorization, separately pins original release year from the previously verified strict Dossier baseline Git blob, and accepts only fully terminal typed Research/Assembly receipts under the original item assignments. This establishes future eligibility with new owner consent **per trial**; the historical user's six-game recovery grant cannot authorize any future trial. Existing manual strict original18/V1/V2, canonical Lean/Deep and production remain unchanged; live activation is still false pending independent L3 and explicit final owner approval.

## DOSSIER-LEAN-AUTO-004 — Explicit owner waiver of independent L3 for isolated activation (2026-11-25)

**Owner decision:** in the active worker conversation, after the previous L3-blocked report, owner explicitly instructed: «Включай без проверки». This waives the **independent L3 review for this scoped sandbox auto-writer activation only**; it does not assert that an independent audit occurred or that runtime security has been verified. Earlier PR #484 merge waiver remains separate and must not be reused as this decision. Source activation PR #486 records the exact waiver in `config/dossier_lean_writer_auto_ready_v1.json` and gates the exceptional waiver in `scripts/dossier_lean_writer_auto_ready.py`.

**Unchanged safety:** owner and GitHub Actions event authentication, exact main activation-file catch-up, immutable historical failed-run/new-recovery grant, future distinct immutable opt-ins, complete READY+TTL/source/year checks, irreversible one-use claim, shared writer concurrency, exact isolated N+N readback, canonical main/Deep/production OFF, no implicit retries or semantic work. The worker cannot self-merge activation PR; a real trusted owner `main` push after Director source acceptance is still required. A green PR CI is not live writer acceptance; accepted 6+6 requires actual Actions ID and sandbox commit/postpush evidence.

**Risk accepted:** no independent third-party authentication review of the privileged trigger before activation. GitHub credential/actor edge cases can cause fail-closed or unexpected behavior, therefore no privileged shortcuts or extra attempts beyond the one approved historical recovery are allowed.

## DOSSIER-LEAN-AUTO-005 — Git commit-delta proof, not missing Actions push payload fields (2026-11-25)

**Verified cause:** real owner auto activation Actions `45591943959` after PR #486 and `45603534459` after PR #487 both failed before claim because `verify_source_signal` required `head_commit.modified/added`. Per GitHub's official Actions push-event documentation these fields are omitted in Actions payload; tests incorrectly supplied synthetic arrays. PR #487's relaxation of unrelated `added` still depended on a missing `modified` field, hence second failure.

**Owner decision:** upon explicit request «Проверь ещё раз точно ли ее можно убрать и если да, уберай», the unsupported event-field check is **removed**. The *real purpose*—prove the owner activation file changed, rather than run for any unrelated owner push—remains: workflow `on.push.paths` is not a security boundary during more than 1,000 commits or diff timeouts (documented GitHub behavior). The source now checks authentic owner/main/nonforced `push` first, then uses `event.before/after` and genuine Git object SHA differences of the existing activation policy before any attempt claim. Ordinary report additions are harmless. No implicit new recovery grant, retry or any production/Deep activation.

**Rationale / verification:** a cheap read-only Git comparison is deterministic and testable with temporary genuine commits, unlike fabricated event metadata. Require actual config blob change and valid prior ancestor; reject unrelated owner pushes, config creation, malformed SHAs and wrong event actor. Preserve all immutable one-use and six-item sandbox protections. Final source HEAD CI, director owner-merge and actual Actions + 6+6 immutable readback are separate completion gates.


## DOSSIER-LEAN-AUTO-006 — Immutable trial grant survives failed *execution attempts* only after reviewed V2 policy (2026-11-25)

**Problem:** the previous V1 claim identified permission with a single physical Actions run. Production owner run `45628656098` consumed its exact one-use claim, then failed before a sandbox write because of a relative-path layout bug. Correcting source in PR #490 alone could not recover the same already-authorized semantic six without more bureaucracy. The historical V1 consumed authority must never be retroactively reinterpreted as V2 authorization.

**New decision (source-only PR #494):** retain the exact original owner-issued immutable, sandbox-only trial grant and one-add control claim; separate it from a GitHub-owned append-only execution journal on the same per-trial control ref. Each attempt requires verified owner main event, unchanged issuer/Research/Assembly hash map, strict Lean 14-day/year/source readiness, a unique GitHub run lease, existing shared writer concurrency and exact N+N sandbox transaction. Failures can advance to retryable state but may not rewrite the original claim; a later *reviewed source change* can re-enable a bounded attempt with distinct history and commit compare-and-swap, only after accepted-sandbox readback. Acceptance is terminal and verified reruns are no-ops. Conflicting remote write/invalid authority blocks instead of attempting an overwrite. Default max 3 total physical attempts (including original historical V1 claim), 30-minute lease timeout and 2-minute minimum backoff; no same-source changed-retry without an event. Owner can pause exact trials.

**Historical decision boundary:** previous spent claim `6df354d024b0e3104ee408e815a1e5d141fb8e84` and failed Actions run `45628656098` remain untouched. `config/dossier_lean_writer_auto_ready_v1.json#retry_lifecycle.historical_live_retry_authorized=false` and `historical_migration_grant=null` preserve a hard OFF boundary. After final source security L3/Director merge, the owner must separately approve one exact trial/old-claim/old-failed-run/frozen-head/Research+Assembly hash-map migration before any live recovery. Existing waiver for PR #490 does not waive this review or authorize historical live retry.

**Scope:** one existing GitHub-owned sandbox Writer action, no additional scheduler, no ChatGPT retry-loop, no automatic Research/Assembly/Deep, no canonical Lean writer/reader/Deep or production activation. Strict/manual V1/V2 remain unchanged. Source CI and offline Git fixtures are not proof of real 6+6 acceptance. See `scripts/dossier_lean_writer_retry_state.py`, `scripts/dossier_lean_writer_auto_ready.py`, `.github/workflows/dossier-lean-writer-auto-ready.yml`, `reviews/worker_reports/dossier-lean-writer-resumable-retry-01.md`.


## FAMILY-2026-12-01 — Отмена сравнения текущих покупочных групп с историческим эталоном

**Решение владельца:** полностью удалить из pre-AI `scripts/build_pre_ai_family_graph.py::compare_control`, историческую зависимость `OLD_CONTROL` и поле `validated_control_comparison`; не сохранять advisory-отчёт об изменениях групп. Steam вправе менять наборы, а сравнение со старым результатом не является проверкой актуальной правильности и блокировало платную витрину с 2026-11-23. **Вместо этого** текущий resolver использует только сведения текущего запуска: конкретный Sub присоединяется к одной игре лишь при доказанном составе одного base и известных DLC этого base; при неизвестных членах остаётся самостоятельным предложением для semantic evaluation. Не добавлять новых исторических сравнений. Независимые проверки полноты/точности текущего источника и freshness сохраняются. Код и регрессии: PR #543; live paid publication ещё требует разрешённого GitHub-owned запуска.

## DOSSIER-V3-QUEUE-001 — nonblocking GitHub-owned issue transport, inactive implementation (2026-12-01)

**User requirement:** serialise direct main writes by Dossier and GitHub canonical/Deep; if an individual candidate cannot be written/accepted, later unrelated candidates must still proceed, and submitted research must remain recoverable.

**Architecture:** keep GitHub-issued Dossier and Deep manifests distinct. Introduce only a GitHub-owned *transport buffer* using owner-authored GitHub Issues with exact AppID/snapshot/18 fields. Semantic worker never owns a new research queue or retry daemon and retains the explicit manual max 40. GitHub Actions drain all open matching issue tickets in issue-number order, independently classifies invalid, collided and failed entries, commits each valid candidate through its OWN non-forced main tree/ref CAS (bounded three retries with fresh manifest/slot rechecks); one item failing leaves its issue open and DOES NOT block later files. The SAME serialized GitHub Actions job invokes the existing canonical V3 intake plus Deep work refresh and commits receipts with bounded nonforce retry; no separate workflow_dispatch is needed. A global canonical failure leaves unreceipted issues durable. Per-item rejected tickets remain available for diagnosis without stopping siblings. Canonical V3 acceptance/Deep still uses original immutable receipts.

**Source/safety:** config/dossier_v3_issue_queue_contract.json, config/dossier_v3_issue_queue_runbook.md and the existing shared writer lock. The issue transport remains implemented_inactive with activation_enabled=false until reviewed merged code, real GitHub-bound issue/dispatch/receipt proof and a separate owner activation decision. The issue-drain job itself performs canonical intake and Deep work after per-game candidate commits, avoiding a separate dispatch wakeup. The May 2026 GitHub Actions `concurrency.queue: max` feature is applied consistently to all shared writer workflows, so up to 100 pending runs are retained in sequence instead of replacing one another. On overflow (>100), outages or failures, open issues remain durable for later owner event or explicit workflow_dispatch. The live wakeup path still needs a bounded owner-issued end-to-end test before activation. No scheduler, automatic research, semantic replay, silent overwrite or immediate change to main's current live path.

## DEEP-LITE-2026-12-01 — Один проход и GitHub-owned сравнительный рейтинг

**Разрешение владельца:** по `WORKER_TASK_DEEP_LITE_ONE_PASS_PILOT_PERMANENT_ACTIVATION_01.md` заменить перегруженные Deep V2/проект двухэтапного Deep на короткий Deep Lite после реального шестиигрового теста и CI, без дополнительного пользовательского согласия, соблюдая границы Director/source merge.

**Выбор:** модель один раз читает уже принятый Dossier + точный профиль и одновременно сравнивает с известными играми, возвращая только плюсы, минусы, особенности и обоснование места, fit и две границы сравнения. GitHub самостоятельно проверяет привязки и назначает относительный балл 0–56, отдельно Wishlist 0/4 и покупку 0–40; без обязательных доказательственных матриц и второго прогона. Одно зависшее или недействительное исследование не блокирует соседей. Повторный запуск в течение нового дневного манифеста не отменяет действительную смысловую оценку, а изменение содержимого Dossier/профиля её инвалидирует.

**Переход:** источник и живые проверки — PR #552, `config/deep_lite_contract.json`, `scripts/deep_lite.py`, `scripts/test_deep_lite.py`. Старые Fast/Deep сохраняются в истории, но при активном Lite не участвуют в текущем рейтинге. Шесть реальных пилотных оценок лежат изолированно в `reviews/deep_lite_pilot/20261201/submissions/`, а их приёмка и полнота проверяются CI. Условное включение в PR не означает, что `main` уже обновлён или сайт опубликован. Существующая семантическая задача Deep может быть перепрофилирована только с fail-closed gate на `main`; отдельно отключённый Dossier V3 scheduler не включать.

## Deep Lite manual-only and ordinal ordering correction — 2026-12-02
Owner correction supersedes the earlier scheduled cutover: manual semantic runs only. The semantic worker reads the prepared input, produces four short sections in actual preference order, and submits a single ordered result. GitHub owns all integrity checks, identity binding, scoring and ingest. Within a shared interval, distribute scores in the submitted order; never use acceptance time or title to replace a meaningful comparison. Archived developer-pilot judgments are not accepted production judgments. Updated profiles refresh benchmarks from the pinned user-rated cards, not stale hard-coded ratings. Independent pilot uses a ready read-only input and no QA report. Do not merge until the simplified pilot and required exact-head checks pass.

## Deep Lite — персональная калибровка и порядок, 2026-12-02

**Решение владельца:** завершить серию сравнительных ручных экспериментов, закрепив удачные свойства углублённого разбора без нового прогона и без усложнения архитектуры. Основа — третий вариант требований к взвешиванию персональных сигналов; из четвёртого сохранено явное объяснение соседних позиций с признанием условных различий. Сначала в рамках одного анализа устанавливать ожидаемый уровень удовольствия по релевантным фактическим эталонам, затем порядок внутри интервала; ближайшие жанрово несходные игры сравнивать по совокупному впечатлению, не искусственно противопоставляя механики.

**Основание:** быстрый запуск хуже использовал прямые высказывания; более вдумчивые варианты улучшили персонализацию, но некоторые позиции заметно менялись без новых данных. Полные независимые рейтинги не были доступны для сравнения, поэтому превосходство по фактической точности не доказано. Фиксировать метод, а не произвольное время выполнения или конкретные места тестовых игр. Каноническая реализация — `config/deep_lite_worker_prompt.md`, commit a820770f1f18abf40070be711faf68249a9005a9. Формат четырёх разделов, один смысловой проход, ручной запуск, GitHub-owned scoring/ingest и transport остаются неизменными. Не запускать повторный пилот или пересчёт ранее принятых результатов только из-за этой редакции правил.


## 2026-12-03 — separate local per-game fixation from GitHub result transport (inactive source)

Owner requested one startup assignment read and sequential R06 research with immediate local fsync, then upload complete JSONL once. Prior controlled experiments reported 40/40 without GitHub, 17/40 with four reads per game, 25/40 with one read per game (only 20 calls confirmed and owner UI interruption possible); association is not a proven internal root cause. The 398613-byte 40-row artifact was transferred programmatically to an unreferenced Git blob with matching SHA; no canonical acceptance from that test. Preserve full R06 content/depth/model, don't batch research or regenerate tables. GitHub keeps source/scope/order, canonical one-add candidate and receipt validation, recovery and Deep. A local file is not externally durable until upload; same-turn container-to-Library bridge needs explicit owner permission, cross-turn attachment is fallback. New contract is inactive pending source checks and owner activation, normal Issue route retained. No recurring stage or worker-controlled queue.


## Site V3 primary cutover — 2026-12-07

Owner approved V3 as site's default catalogue/feed order with automatic whole-view V2 fallback only when bound V3 catalogue unavailable. No separate user-facing purchase list or toggle. Full-scope producer projection preserves game family IDs and personal evidence, exact V3 ranks and conditional price labels; V2 data and internal Deep Lite order unchanged. No extra collection, scheduler or formula change. Purchase and total sorts use published V3 score, taste retains its independent personal metric. Source: `reviews/worker_reports/site-v3-primary-20261207.md`.


## Publication resilience CI — avoid duplicate canonical status rebuild (2026-12-07)

Owner approved removal of redundant verification only. The real-build read-only test already generates and validates current site status against canonical inputs, then reads it for card and Lite consistency checks. Repeating the same build and validation at the end adds no independent coverage on that snapshot and consumed the 15-minute job budget in PR #902. Retain the first generation/readback and all other assertions; do not remove production validation or relax timeout. See `reviews/worker_reports/site-v3-primary-20261207.md`.


## Full visual publication runtime recovery — 2026-12-07

Owner requested recovery after PR #902 live run 47824552544. The full visual job reached `VISUAL_FINAL_BUILD=BUILT` at 12:55:30 UTC, media normalization at 12:56:46, `SITE_STATUS=BUILT` at 12:59:37 and `SITE_STATUS=VALID_CURRENT` at 13:00:53; the 8-minute job budget expired before final validators, export and atomic persistence. No collection failure or V3 formula error was demonstrated. Owner subsequently rejected increasing the timeout; retain the original 8 minutes. Replace status-only full per-family publication computation with a narrow exact historical Lite projection sharing the card identity-selection helper, current binding and accepted receipt checks. Preserve independent status validation, source binding, receipt, all safety checks and production concurrency. Read-only CI compares the narrow projection with full cards and measures the local build/validation/export core against a 420-second budget, leaving the remaining minute for runner setup and atomic persistence. Measured real production completion is still required; no claimed speed-up before CI. Log local V3 projection status/count/reason without recomputing or collecting inputs. Commercial and giveaway paths, collection and scheduling remain unchanged; reuse the current bound observations and existing merge-triggered visual path. Exact-head CI and actual persisted V3 readback after Director merge are still required. See `reviews/worker_reports/site-v3-full-visual-runtime-20261207.md`.


## V3-only public purchase authority — 2026-12-09

Owner-approved task purchase-v3-only-retire-v2-ranking-01 (registration #923) supersedes only the public whole-view V2 fallback in the 2026-12-07 Site V3 primary cutover. No public purchase ranking from legacy items even if unavailable, disabled, stale or invalid. Existing internal producer fields and accepted personal evidence remain compatibility inputs until separately proven removable; historical evidence is not current completion. Last-good display is permitted only from an exact sealed previously verified canonical V3 view with matching publication bindings, original timestamps and explicit historical-price status; unknown/expired offers are hidden. No new collection, schedule, retry or freshness relaxation. Legacy collection identity is normalized only for presentation metadata. See source PR #924 and worker report.

The initial known pre-cutover fallback blob 314e227ba08093af3fd6d189977c1533bfec1886 may adopt the exact preceding validated V3 publication f16f8e515e25fd8e9806e8667b88f892df19a11c (prepared f25d79a9343ba94134ff0e5381ee188777f9a800, visual blob 093be7ddeffc3a3f324a693562551273ab1fd0eb). Runtime checks reachability, exact original Git bytes and commercial hashes, unchanged scoring code/inputs, and the reviewed #921 presentation-only projector revision. Other initial states fail closed rather than searching history or inventing a migration. Subsequent carry uses the exact verified original view and current compatibility bindings; no history duplication or recurring recovery.

CI audit reuse: reviewed merged #921 (merge 6418f2d9119b61114943ddb06d47d7aa8402e110, exact source c73aa2670b7f1672afdabf5457ff01454e056d9f) passed package value run 48162063692 including actual isolated optimized collection and live replay. Advance only the existing exact-content audit anchor to this accepted revision; future changes to listed model/collector/projector/replay/test inputs still trigger live audit. The cutover itself changes publication, not those inputs; offline exact archive/collection evidence and full browser regressions still run. An aged daily source may not be made artificially fresh merely to rerun an already accepted live audit.

V3 accepted personal input separation: the shared 0–60 projection is calculated by `priority_ranking.build_personal_breakdown` / `stamp_personal_projection` without any old purchase points. `progressive_personalization.prepare_personal_projection` prepares full scope before `attach_view` in the full producer; legacy purchase diagnostic ordering is applied afterwards solely for the existing compatibility cap, lookup, review, material receipt and validators. Redundant legacy per-stage sort removed. Formula/accepted evidence/stage ranks unchanged. V3 snapshot compatibility now also binds the exact shared personal projection files and policy; the known archived migration checks original personal component AST/policy compatibility. Remaining compatibility calculation is not public authority and cannot be removed without migrating those independent internal consumers.

Public authority retirement extended: active final and scoped media/commercial producers no longer invoke V2 purchase score or order; top-level bounded family projection preserves independent family semantics only for current V3 membership. Full eligible scope and giveaway evidence are captured before cap. Diagnostics consume exact sealed V3 cards, with historical status and original source for stale snapshots. New views explicitly set canonical_v2_retained=false and ranking_authority=PURCHASE-V3-ONLY-V1; old verified immutable V3 views are still read for archive compatibility. Historical V2 helper/code/policy inputs remain only for explicitly separate archive/legacy readers and inactive two-stage tests; no new model, data migration, scheduling or semantic recalculation.

## 2026-12-09 — Deep Lite RESUME: owner chooses minimal persistence transport
- Observed successful Library upload was repeatedly followed by `incomplete journal file read` on immediate confirmation. Owner explicitly rejects repeated post-save verification, journal replay at start, local checksum/duplicate/freshness/history checks at submission, and retry loops. Acknowledges delayed discovery of failed saves.
- Save each result once; recover by filename metadata only; compare necessary rows as part of the one semantic pass; assemble actual saved rows once and delegate result validity/acceptance to existing GitHub intake. Exact input-key selection prevents silently binding an old analysis to new inputs if assignment order changes. Legacy V1/V2 filenames require short header retrieval only for comparison, not startup validation; legacy sealed batches are an isolated compatibility exception. No scoring, assignment, schedule or production change.


Deep Lite RESUME CI scope correction (2026-12-09): a transport-only change with an exact PR diff and proof that shared ownership changes are confined to the manual RESUME worker_may field, Deep Lite contract changes to transport metadata, and the worker prompt to the RESUME handoff may omit the five existing full_pass2-gated heavy checks. Keep ordinary PASS2 regressions, full site validation and dedicated Deep Lite CI. Fail closed on unknown paths, absent proof or unrelated shared-contract/semantic changes. No timeout or production change.

## 2026-12-10 — Deep Lite: profile refresh by observed sale episode

Owner decision 2026-12-09, registration #935 / WORKER_TASK_DEEP_LITE_SALE_EPISODE_PROFILE_REFRESH_01.md. A definitive canonical accepted result remains current for the observed continuous exact App sale despite profile drift. A confirmed next sale requires refresh only if the accepted profile content differs; exact compatible reuse pins a new observed period. Original score, receipt, Dossier and profile provenance are immutable. GitHub owns eligibility, current completion, work and calibration. Missing sale-oriented rows, filtered budget, top-100 exclusion, missing prices and the earliest stacked selected-offer expiry do not prove a game-wide no-sale boundary. With incomplete continuity evidence, hold proved profile-only refresh as unknown, not current; no extra Steam calls or schedule. Non-profile changes retain all original gates. Original committed in-flight manifests may submit definitive same-sale rows only with independently verified non-profile and sale evidence; never relabel to the latest profile. Existing #929 RESUME threshold and transport remain unchanged; recovery of preexisting unsealed old-calibration files must not silently rebind or lose original authorization. Source review and exact CI remain required.


## 2026-12-10 — Scope the expensive live V3 commercial parity audit to the actual PR

Owner explicitly approved restricting the live commercial audit after repeated unrelated Deep Lite CI failures. Supersedes the static #921 audit-anchor routing (not its accepted evidence). The old anchor compared against already-merged commercial changes, forcing repeated real Steam capture even for a noncommercial PR. Exact prior #937 source 7d3db682509eb503219bd50c7b00b4d3d1bf0d88, run 48517825840 job 149052415598, passed full live parity: 509 personal families, 100 identical selected offers and cards excluding schema-specific observation hash, 69 -> 63 Steam batches on identical captured responses, zero same-cycle requests and zero scoring HTTP. This is read-only audit evidence, not proof of production runtime.

GitHub owns scope/validation. Existing package-value workflow retains every offline model, publication, ranking, browser and routing regression. Existing Deep Lite, site resilience and PASS2 gates remain unchanged. Live capture/replay and companion diagnostics may be omitted only for a proved exact PR merge diff against its event base and head, with explicit noncommercial Lite/browser/test paths and bounded companion files. Shared execution ownership changes require proof confined to the manual RESUME worker_may field. A changed real-response harness retains live audit unless its bytes match the above successfully exercised harness and the remainder is proved noncommercial. Commercial collection, scoring/projector, policy, unknown paths, absent proof and routing-only changes keep full live audit. Add missing trigger paths for consolidated collector, Store/FX, discovery, relevant contracts and real-response harness. No production scheduling, collection, pricing, scoring, permission or timeout changes; no new recurring stage or worker. Exact new HEAD CI required before acceptance.

## 2026-12-10 — Deep Lite RESUME: immutable reserved batches; analyst-only responsibility

Owner explicitly approved issue 943. Real recovery sent 12 original saved rows (01e9cbed0e61d3cbbdb1a374316042355aa4271e), was forced to stop by the old profile-closeout rule; 11 of those AppIDs overlapped the then-current 128-game work. All 12 later accepted, no rejection. Sessions rarely complete 40 games; reissuing work, rereading live profile and premature transport waste analysis time. **One assignment until complete**, GitHub reserves AppIDs across every outstanding manifest, immutable original profile/Dossier/anchors, full 40-row (or original smaller exhausted) send only, next ready batch without waiting for prior acceptance. GitHub owns eligibility, exact original proof, terminal disposition, reissue and scoring; existing same-sale semantics unchanged. No new schedules or analyst queue logic. Pre-reservation legacy recovery only. Pages remains sole checkpoint transport.

**Permanent owner approval boundary:** Deep Lite exists for full, one-pass personal comparative game analysis. No additional analyst action, check, report, stage, validation, recovery routine or other obligation may be imposed without prior explicit owner approval of that exact addition. Developer/director convenience, generic implementation approval, CI or prior unrelated approval are not authorization. This includes additions hidden in START, PRE-SEND, helpers, transport or compatibility. Explain necessity, GitHub-side alternative and cost before requesting any new duty. Existing required tool guards and narrow unknown-outcome reconciliation remain unchanged; GitHub owns all control-plane logic. This rule applies to any future change regardless of subsystem or implementation technique; record explicit owner approval before changing the analyst role. Rationale is maximizing deep analysis time, not reducing quality.

## 2026-12-10 — CI only: minimum relevant verification

Owner clarified that the request to remove nonessential checks concerns **CI**, not analysis or production intake. The immediately preceding out-of-scope runtime simplifications are reverted to the prior source candidate; the earlier owner-approved fixed batch and analysis-only architecture remains. CI owner decision 2026-12-10: only relevant, nonduplicated CI checks; retain required job names but run a suite only when its input/consumer can change. One exact-diff scope decision, fail closed for unknown/shared changes. Each retained CI family requires a concrete prevented failure documented in docs/deep_lite_minimum_checks.md. This is CI only, not a change to analyst or production intake duties. Deep Lite source-only deltas can skip unrelated Dossier modes, translation, task registry tests, old PASS2 lanes and redundant copies of the same suite. Existing required statuses and exact-HEAD gate remain; no production workflow, schedule or scoring change in this CI correction. Unknown/shared diffs run the original full coverage. The real site integration and performance limit remain unchanged; remove only its redundant immediate full status re-validation after the already validated build. See `docs/deep_lite_minimum_checks.md`.

Implementation detail: `scripts/deep_lite_ci_scope.py` is isolated from the unchanged common CI router, so purchase and inactive Research Notes V2 workflows are not triggered by this routing-only change.


## 2026-12-10 — bundle-only analysis relevance and priority (owner confirmation)

Owner confirmed the rules following report PR #946: exact typed game membership in at least one proven eligible current multi-game V3 offer (including alternatives) is sufficient for analysis relevance, independent of standalone discount. Prioritize unissued Dossier then Deep Lite work; reuse compatible accepted results. When the last relevant offer ends, preserve completed in-flight analysis historically, not as a current offer. Bundle relevance must not manufacture App-sale evidence; profile drift protection requires separately proven continuous bundle relevance and all existing non-profile gates. Exact type metadata only; missing type is unresolved, not a game inferred from bundle title. No standalone card, price, rank, new collector, new analyst duty, schedule, duplicate work or scoring change. This first source increment is not ready to merge until expiry/continuity and publication integration are completed and verified.

## 2026-12-13 — Dossier and Deep Lite refresh policy (owner-approved replacement, task dossier-deep-lite-refresh-policy-bundle-reuse-01)

Supersedes the conflicting unknown-sale hold and non-profile current-result invalidation parts of the 2026-12-10 sale-period decision, the bundle-only continuity requirement, and the same-sale-only prerequisite for definitive exact reserved historical intake. Ordinary Dossier remains profile-independent: owner decision 2026-12-14 (registration #981 / WORKER_TASK_DOSSIER_REVIEW_CATEGORY_REFRESH_POLICY_01.md) supersedes semantic 20-day TTL with confirmed native all-time/global Steam review category change relative to the original accepted Dossier or first dated monitoring baseline. No age-only, profile, price/sale, rounded-percentage or unknown-observation refresh. Genuine old evidence remains usable while a confirmed refresh awaits replacement; original transport/receipt clocks, exact identity and quality are preserved. No new requests or authority; bundle-only first-only remains. Ordinary Deep repeats only on a proved new distinct App sale AND changed profile content relative to the latest genuine definitive accepted assessment. Profile, pin, Dossier hash/TTL, missing observations and unknown sale alone cannot invalidate that result or schedule another; if a repeat is due, retain the old score as provisional until accepted replacement. Do not change the known_selected_end_v2 boundary, commercial freshness, ranking or anchors beyond existing eligibility.

For exact typed current bundle-only AppIDs (ordinary eligible scope takes precedence), use the latest legitimate accepted Dossier and definitive Deep independently, regardless of expiry, route or profile; assign only the missing stage. An aged Dossier is original historical evidence, not fresh. Scope exit removes current eligibility, not history. Reentry/ordinary overlap never manufacture App-sale evidence. Exact identity, quality, receipt and model/semantic guards remain. A definite result from a truly issued immutable reserved batch may be accepted as original history when profile/Dossier/route changed, only after original GitHub issuance, create-only result, original profile, Dossier and authorization at the issuance clock, original ordinal and non-supersession/collision checks. Original reserved bytes, accepted rows, scores, transport and analyst obligations remain immutable. Reconstruct replaced/deleted mutable legacy Dossier evidence only at a proved original Git pin, including the original Lean receipt/Assembly chain; no arbitrary historical fallback or missing/corrupt immutable V3 promotion. No production operations, schedules, queues or scoring changes authorized. Source acceptance requires exact-HEAD CI and actual evidence per the registered task.


## 2026-12-24 — uncapped source volume and ownership before personal analysis

Owner explicitly removed the obsolete 800-item `needs_tuning` producer/QA/consumer gate, without replacement. A complete sale snapshot can legitimately grow above 800; all real source quality, coverage, review and integrity checks remain. Owner-confirmed Steam ownership is already available in `config/steam_owned_library.json` (additive validated Steam API refresh). Apply exact positive base-game AppID and package ID exclusions before family/taste/Dossier/Deep scope. Do not infer nonownership from absence or discard mixed/unknown packages by representative AppID; no standalone DLC expansion or semantic/cache/ranking change. Existing GitHub commercial workflow owns execution and persistence.


## 2026-12-29 — Deep Lite repeat interval and actual top-100 bundle priority

Owner authorization: registration #1023, `WORKER_TASK_DEEP_LITE_SIX_MONTH_TOP100_QUEUE_20261229_01.md`. `config/deep_lite_contract.json#queue_policy` is the canonical live policy. This adds a minimum six **calendar** months (Europe/Samara civil anniversary, month-end clamp, compare exact instants) since latest definitive accepted result to the previously required conjunction of a distinct proven App sale AND changed semantic profile. Missing/future/ambiguous acceptance dates fail closed for automatic repeat; no new timer for first or only-insufficient analysis, no change to receipt validation or to private bundle history reuse. A deferred compatible result remains history/current coverage under the existing retention rules, not a new sale fact. While changed-profile cooldown applies, never rebind the episode just to consume the new-sale evidence.

Priority is lexicographic: verified current actual top-100 multi-game bundle member, then independently eligible standalone game (including also a non-top bundle member), then other bundle-only or unknown-rank/scope work. Within each valid group, never-analyzed AppIDs first and stable original order. Only the exact sealed available V3 winner view and exact typed commercial member/offer identity from the same observation promotes; an alternative merely mentioned in a winner card is not a ranked offer. Stale/unverified/mismatched/expired or incomplete evidence cannot promote; no fabricated rank, commercial freshness, eligibility, or standalone price. Existing immutable assignments keep their original ordering and original receipt/ordinal acceptance, including late arrivals. Rebuild only upon proof of no started work, exclusive pause and fresh canonical transaction; no semantic retry, new analyst duties, scoring, UI or schedule changes. The earlier global never-analyzed-first intention is now applied within the three owner-directed groups. The separate Dossier policy is unchanged.


## 2026-12-30 — Deep Lite two-packet ready buffer and one-time rebuffer

Owner explicitly approved exactly two ready reservations (one working, one spare, each 40 or remaining scope), not a 80-game cap on research or broad eligibility. Canonical GitHub writer refills free slots after terminal intake from freshly recomputed broad work in canonical six-month/top-100/standalone order; existing ready originals immutable, pending result intake precedes new issuance. Existing over-limit reservations are grandfathered unless explicitly reviewed and proved never started; no automatic deletion based on absent Pages. Owner confirmed only #23 was started, all other 17 had not been opened or started; no concurrent Deep Lite. The bounded one-off rebuffer keeps #23 and atomically archives exact other ready originals (including old no-longer-eligible work, not lost), refills one free slot, preserves old exact late intake authority. Require exclusive paused delivery, no pending submission, fresh exact-main plan, per-original byte/issuance proof and explicit never-started evidence; plan drift fails closed. Unexpected cross-sequence late pending suppresses delivery; overlapping accepted late rows do not delete possible in-flight new assignments and hold further delivery pending terminal reconciliation. No new analyst action, schedules, scoring, UI or automatic retries.

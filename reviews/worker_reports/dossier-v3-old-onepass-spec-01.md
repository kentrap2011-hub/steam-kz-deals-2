# Worker report — dossier-v3-old-onepass-spec-01

**Дата:** 2026-11-30. **Слот:** НОВЫЙ ЧАТ 1. **Режим:** READ-ONLY / RECON, только три инертных документа. **Статус:** **complete** (проект спецификации; реализация, транспорт, тест и запуск **не выполнены**).

## Итог для директора

Создано предложение **Dossier V3 на основе более содержательного OLD one-stage**, но **без** старого тяжёлого технического отчёта. Исследователь изучает одну точную игру/издание за один этап, независимо собирает плюсы, минусы и реальные механики/прогрессию/позднюю сложность/режимы/повторяемость/технические и временные нюансы и возвращает **одну таблицу из 18 свободных колонок**. Нет обязательных review IDs, mention totals, 12-category ledger, количества посещённых страниц/источников, лимита 1200 символов, Assembly, worker PR или GitHub receipt. Поля допускают сколь угодно много **полезных** конкретных фактов и не заставляют искусственно добирать тезисы.

Точный AppID/title, original_work_year и target_edition_year разведены; нет подмены DLC/переиздания оригиналом. Отделены проверяемые игровые факты, оценки игроков и неизвестное; ссылки только опционально при существенных/спорных тезисах. Семантическое окончание работы — когда дополнительные **существенно новые полезные маршруты** больше не добавляют Deep-важной информации, а не выполнение квоты.

**Техническая честность:** будущий GitHub-owned ingest всё равно должен принимать/хранить иммутабельный результат и версионировать identity; Deep сейчас **не может** использовать эту таблицу напрямую. Предложен отдельный versioned V3 reader/adapter с сохранением адресуемых negative/mixed тезисов и exact binding, без фальшивых legacy provenance полей. Ни один canonical контракт в этой задаче не менялся.

## Результаты и точные refs

- **Spec:** [docs/dossier_v3_spec_proposal.md](../../docs/dossier_v3_spec_proposal.md) — ключи таблицы, назначение, identity/year, ограниченная совместимость с Deep, GitHub-owned transport/persistence/неуспех, future six-game trial. First file commit: 0ae90080482436f2c3cca76d18ea74a854f58337.
- **Researcher prompt:** [docs/dossier_v3_research_prompt_proposal.md](../../docs/dossier_v3_research_prompt_proposal.md) — автономный полный одностадийный semantic prompt, не запуск; один target AppID, разнообразные содержательные источники, самостоятельный сбор достоинств/недостатков, без технических duties. Second file commit: 7eba74b443dbfc7f042d54b8347d39445f3a22e0.
- **Worker report:** reviews/worker_reports/dossier-v3-old-onepass-spec-01.md — этот документ. Три файла в одном **draft [PR #511](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/511)**, base main, branch proposal/dossier-v3-old-onepass-spec-20261130-chat1. PR **не сливать автоматически**.

**Основания:** старый neutral research prompt config/taste_steam_review_dossier_worker_prompt.md; merged quality comparison [PR #507](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/507); технический RCA [PR #508](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/508), чтение **точного report HEAD d16ec3f35c7b72dd12014f80af15eca04eb06fe3**; config/dossier_deep_identity_compatibility_contract.json; config/progressive_pass2_contract.json и result schema; config/execution_ownership_contract.json; релевантные PROJECT_ROUTES.md и PROJECT_DECISIONS.md (DOSSIER-NOTES-V2-001, DOSSIER-RESEARCH-ONEWRITE-002, DOSSIER-LEAN-001/002).

## Почему выбран именно этот вариант

- На **точных шести** OLD vs Lean было **5 OLD_BETTER / 1 EQUIVALENT / 0 LEAN_BETTER**. OLD не без ошибок: Crown Trick редакционный обзор был неправильно учтён как player feedback, Bulletstorm Duke DLC был неточно описан как дополнительная кампания. Не нужно копировать source-ledger как гарантию правды.
- RCA подтверждает, что **все шесть** Assembly.final_dossier JSON совпадают с Writer outputs: Writer не удалил содержание. Пробелы уже в Research, который допускал короткую недостаточную заметку и не требовал достаточного описания игры; обычный независимый добор Assembly был ограничен. **Не доказано**, что в конкретных кейсах заметки физически упирались в 1200-character cap.
- Практически важные выпадения: Orcs Must Die! — skull upgrades/Nightmare, Sniper Elite 5 — дальние снайперские позиции/баллистика, Bulletstorm Full Clip — Overkill/Anarchy/нет campaign co-op. Специфичный UVHM/slag Borderlands 2 — хороший нюанс Lean, который тоже нужно сохранять.
- **Полное сравнение скорости отсутствует**: OLD marker → six Git outputs = **355 s**, Lean Writer-only = **126 s** после ранее выполненных Research + Assembly. Нельзя вывести full-cycle speedup или active semantic time; оно **UNMEASURED**.

## Bounded self-review / acceptance

- Обе созданные страницы прочитаны из конкретной ветки обратно; **все одинаковые 18 ключей** обнаружены в spec и prompt, identity/year разделены, нет mandatory counts, лимита содержательного текста, stage 2 или worker-side PR.
- Подтверждена только document-level совместимость структуры, **не** исполняемость несуществующего GitHub V3 ingest/adapter. Структурный разбор таблицы, сохранение отрицательных/спорных тезисов и exact Deep binding потребуют будущего TEST и согласованной архитектуры.
- Запрещённые файлы main/old/Lean/Deep/source/workflows/schemas/validators/queues/CURRENT_TASK/Board/ownership не изменялись. Не запускались Research, Deep, old6/fresh6 reruns, GitHub Actions, production, semantic one-shot, automation, нагрузочные или live тесты.
- PR draft; его состав и состояние подтверждать GitHub changed-files/PR HEAD после записи отчёта. Два doc blobs подтверждены fetch: f41aeb9eaddcc129b907f8fedaf55722ae273c7b и ff6435fd5a3aeb56c165bc2a1a8384c33dba565c. Никакой PR-only CI не объявляется прошедшим без фактических результатов.

## Открытые решения

1. **Будущий транспорт** одиночной записи в GitHub без worker-администрирования: сейчас допустимый автоматический ingest интерфейс для такой таблицы **не реализован**. Выбирать только в отдельном canonical contract/IMPLEMENT, не исходя из предположения, что GitHub сам читает обычные ответы чата.
2. **Deep representation/negative refs:** выбрать отдельный V3 reader/versioned binding и доказать, что adapter не стирает нюансы и поддерживает PPD-009 и PPD-011; текущий строгий V2 Deep gate нельзя подменять.
3. **Содержательная достаточность:** нельзя валидировать качество длиной текста/количеством ссылок. Нужен изолированный проверочный набор шести игр с качеством именно для Deep и измерением настоящего end-to-end времени до Deep-readable persistence, а не Writer-only; не активировать без проверки.

## Один следующий шаг

**Директору рассмотреть с пользователем PR #511 и отдельно согласовать одну ограниченную CONTRACT/TEST задачу**: определить GitHub-owned V3 transport + Deep adapter contract, затем только после нового разрешения провести изолированный same-six-game качественный и full-cycle timing trial. Не выполнять этот шаг в рамках PR #511 и не менять production/Deep автоматически.

**Final worker status:** complete — DESIGN_ONLY; **no semantic execution, no production activation, no merge**.

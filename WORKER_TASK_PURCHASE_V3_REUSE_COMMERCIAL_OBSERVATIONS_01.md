# ЧАТ 1 — пересчёт V3 без повторного сбора Steam

Task ID: purchase-v3-reuse-commercial-observations-01
Repository: kentrap2011-hub/steam-kz-deals-2
Base branch / source of truth: main
Worker: НОВЫЙ ЧАТ — ЧАТ 1 (новый физический диалог). По указанию владельца прежний физический ЧАТ 1 не продолжает эту работу. Используй сохранённый результат исправления DLC PR #904 и незавершённую live-приёмку как входные данные.
Mode: IMPLEMENT

Работай только в указанном репозитории. При неоднозначном target остановись и переключись на этот репозиторий. Прочитай CHAT_PROTOCOL.md, выполни START gate.

## Цель и полномочия
Владелец 2026-12-07 явно одобрил ограниченное исправление после объяснения ненужного перехода V3 на V2. PR #904 уже merged; создать один новый source PR от текущего main, не изменять закрытый PR #904. Отчёт: reviews/worker_reports/purchase-v3-evidence-parity-20261207.md. Текущая проверка scripts/purchase_v3_publication.py bindings/fresh объединяет коммерческие наблюдения и расчёт, поэтому правка DLC registry/scorer инвалидирует пригодный same-cycle source, коллекция ждёт следующего цикла и сайт уходит в V2.

## Scope
- Сначала architecture preflight: config/execution_ownership_contract.json, config/daily_execution_contract.json, применимый V3 contract/policy. GitHub сохраняет детерминированное вычисление, однократный суточный коммерческий сбор и публикацию; UI read-only.
- Установить какие сохранённые факты действительно достаточны для пересчёта текущей V3. Разделить совместимость коммерческих наблюдений и версии вычисления/представления. Правки DLC evidence registry или чистого scorer не должны инвалидировать пригодные наблюдения или требовать повторного Steam сбора. При несовместимом входном контракте не переклеивать старую привязку вслепую. Поддержать безопасную проверку существующего формата, либо явно сообщить доказанный блокер.
- Использовать существующий GitHub full visual producer, полный scope, существующие triggers; новый результат должен быть привязан к актуальной модели и актуальным проверенным исходным данным. Не ограничиваться старым видимым top100. Не допускать ложного V3 available.
- Сохранить проверки TTL, exact mailing source/scope, sale hash, ownership/entitlement, identity, price/currency, evidence completeness, expiration и реальную несовместимость сборщика; V2 fallback сохранить для действительно непригодных исходных данных. Не менять модель V2, веса, формулу, бюджет, расписание, внешний сбор, Dossier/Deep или unrelated tasks.
- Не запускать внеплановый сбор, production dispatch, ручную публикацию, новые scheduler/retry/queue, не писать production data напрямую, не self-merge.

## Acceptance
Проверить регрессии: same-cycle registry/scorer change с действительными наблюдениями сохраняет возможность нового V3 расчёта без V3 network collection; устаревшие/неполные/изменённые collection inputs или ownership fail closed; source/sale mismatch, expiry, full scope, реальный Shadow Bundle/Definitive пример; не потерять дополнительные издания. Проверить существующий route полного пересчёта, а не только отдельную функцию. Обязательные CI exact HEAD. Отдельная независимая QA не нужна без конкретного существенного риска. Ожидается один source PR, директорская приёмка по уже выданному scoped IMPLEMENT разрешению. После merge только штатное подтверждение published V3/изданий; не заявлять live proof до фактического readback. CURRENT_TASK.md — сохранить всю другую активную работу, изменять только свой handoff при необходимости.

Report: reviews/worker_reports/purchase-v3-reuse-commercial-observations-01.md
Итог: complete / blocked / needs_user_decision. Указать точные refs, проверенные факты и остаточные риски. Следующий шаг — передать директору готовый PR для CI/приёмки.

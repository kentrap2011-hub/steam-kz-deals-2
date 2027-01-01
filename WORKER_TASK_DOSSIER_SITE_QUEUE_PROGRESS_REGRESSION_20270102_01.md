# Восстановление статистики очереди Dossier

Task ID: dossier-site-queue-progress-regression-20270102-01
Repository: kentrap2011-hub/steam-kz-deals-2
Source of truth: main.
Worker: ЧАТ 1 (новый физический чат).
Mode: RECON + bounded IMPLEMENT, authorized by owner (02.01.2027, Samara).

Выполнить START gate, адресный PROJECT_ROUTES и architecture preflight: GitHub control plane владеет расчётами и проекцией, config/execution_ownership_contract.json (github_control_plane, site_publication_resilience) и соответствующий действующий canonical contract. Browser read-only; не переносить control plane в ChatGPT и не создавать новую очередь/recurring/retry. Если контракт не даёт однозначной опоры — остановить реализацию и сообщить директору.

## Контекст и границы
После принятых PR 1038/1039 сборка статуса 53181671484 прошла, но data/production/site/current_status.json (2027-01-01 18:37:30 UTC) содержит dossier_v3_today_accepted_count=40 и dossier_v3_queue_progress.state=unavailable. Batch 53130494149 принял 40 результатов; наблюдалось 1289→1249 pending, 659→699 fresh. Это подтверждает сохранность этих результатов, а не исправность прогресса. Проверить актуальное main и последующие batch/status до реализации: числа выше — исторические контрольные значения, не требование захардкодить их. Возможная причина: _same_day_fresh_reuse в scripts/site_v3_statistics.py и полный fresh census, недостаточно проверенный тестом на 40 receipts. Гипотезу доказать или опровергнуть.
## RECON + ограниченный IMPLEMENT
1. Сверить canonical receipt/cache, manifest и текущую классификацию очереди с проекцией статистики. Найти точную причину unavailable на реальных зафиксированных входах. Не смешивать общий дневной accepted count с прогрессом текущего ready scope.
2. Исправить только формирование статистики/проекцию и при доказанном дефекте существующий trigger обновления статуса после Dossier acceptance. Не ослаблять проверку целостности, не менять очередь, semantic scope, policy, retry, календарную границу UTC, расписание, алгоритмы оценки, не запускать исследование и не переписывать production данные.
3. Проверить полный воспроизводимый replay реального census (не только синтетические 40 записей), смену snapshot, повторный trigger и идемпотентность, нулевой день, несовместимые входы (fail closed), различие ready scope/global, корректность ранее принятого результата и текущих неизвестных значений. Выполнить целевые тесты и релевантный CI exact HEAD; зафиксировать ожидаемые/фактические значения и происхождение fixtures. Никаких визуальных изменений существующих элементов без отдельного согласия владельца; исправление числовых значений по существующим правилам разрешено.
4. Граница с ЧАТ 2: не менять Pre-AI pipeline/сборку витрины/таймауты; если необходим общий файл, остановиться и согласовать с директором. Не редактировать общий CURRENT_TASK, Board, registry. Не merge, не dispatch production/deploy, не изменять schedule. Отдельная ветка и source PR; отчёт с причиной, дельтой, прогоном полного replay, exact HEAD и CI. Если реальный replay недоступен, явно BLOCKED, не заявлять исправление доказанным.

## Сдача
Сохранить reviews/worker_reports/dossier-site-queue-progress-regression-20270102-01.md в своей ветке/PR. Финальные статусы PASS_FOR_DIRECTOR_MERGE / RECON_COMPLETE / BLOCKED с точными фактами, проверками, оставшимися рисками и необходимостью отдельного production acceptance. Не принимать свой PR.

# Повторный таймаут Pre-AI и обновление витрины

Task ID: pre-ai-recurring-timeout-20270102-01
Repository: kentrap2011-hub/steam-kz-deals-2
Source of truth: main.
Worker: ЧАТ 2 (новый физический чат).
Mode: RECON + bounded IMPLEMENT, authorized by owner (02.01.2027, Samara).

Выполнить START gate, адресный PROJECT_ROUTES и architecture preflight: GitHub control plane владеет расчётами и проекцией, config/execution_ownership_contract.json (github_control_plane, site_publication_resilience) и соответствующий действующий canonical contract. Browser read-only; не переносить control plane в ChatGPT и не создавать новую очередь/recurring/retry. Если контракт не даёт однозначной опоры — остановить реализацию и сообщить директору.

## Контекст и границы
После PR 1037 и успешного ручного восстановления 53126820073 вновь не завершился nightly Pre-AI 53197259270 (2027-01-01 20:46–20:56 UTC); collector 53192990105, mailing 53197177257 и compact validation 53197259177 — success. Visual 53198471676 и Deep Lite ingest 53198471615 — success на уровне workflow, но это не доказывает свежую публикацию и фактическую работу jobs. Проверить актуальное main и более поздние события. Не считать timeout доказанным только из длительности: сопоставить conclusion, job/step logs, guard, конкуренцию и фактические данные.
## RECON + ограниченный IMPLEMENT
1. Установить точную причину повторной остановки, измерить узкие места полного штатного пути Pre-AI и витрины (предыдущие лимиты 600/420 секунд), отличить timeout, cancellation, skip, устаревшие входы, публикацию. Проверить, какие изменения PR 1037 реально применены и почему прежнее исправление оказалось недостаточным.
2. Исправить подтверждённый технический дефект в существующем GitHub-owned pipeline: оптимизация повторных вычислений/IO, устранение регрессии, с сохранением deterministic output, authoritative inputs, checks и fail-closed. Не менять алгоритм отбора/оценки, расписание, очередь, квоты, retry, ownership; не добавлять автоматизацию. Не увеличивать timeout вслепую: если нужна самостоятельная правка лимита или архитектуры за пределами технической оптимизации, предоставить замеры и отдельно согласовать с директором.
3. Проверить полный репрезентативный replay реальных зимних входов, включая PASS1/PASS2 и сборку витрины, сравнить идентичность смысловых результатов и контрольных связей, измерить каждую стадию и запас до действующих лимитов; проверить отсутствие ложной свежести, поведение при неполных входах и downstream propagation. Exact HEAD CI, указать что выполнено и что требует последующего отдельного production acceptance.
4. Граница с ЧАТ 1: не менять scripts/site_v3_statistics.py, Dossier stats/trigger или общие файлы без координации директора. Никаких визуальных изменений существующих элементов без отдельного согласия владельца. Не редактировать общий CURRENT_TASK, Board, registry. Не merge, не dispatch production/deploy/recovery, не менять schedule и не запускать semantic workers. Отдельная ветка и source PR, отчёт с причинами, замерами, дельтой, exact HEAD и CI. Если нет доступных доказательств, явно BLOCKED, не выдавать зелёный статус за штатную публикацию.

## Сдача
Сохранить reviews/worker_reports/pre-ai-recurring-timeout-20270102-01.md в своей ветке/PR. Финальные статусы PASS_FOR_DIRECTOR_MERGE / RECON_COMPLETE / BLOCKED с точными фактами, проверками, оставшимися рисками и необходимостью отдельного production acceptance. Не принимать свой PR.

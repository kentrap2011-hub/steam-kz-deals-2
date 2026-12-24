# Зимняя распродажа: отказ проверки качества Steam feed
Task ID: steam-feed-winter-quality-20261222-01
Repository: kentrap2011-hub/steam-kz-deals-2
Source of truth: main
НОВЫЙ ЧАТ — ЧАТ 1

Owner authorization: 2026-12-22, «Да» на два параллельных задания. RECON + bounded IMPLEMENT. START gate из main. GitHub control plane сохраняет scope, validation, completeness, retries, persistence. Не менять рейтинг, семантику, пороги качества, визуал, расписания, лимиты времени, сетевые бюджеты, очереди, production dispatch/retry/deploy. При необходимости изменения этих границ — NEEDS_OWNER_DECISION. Проверить реальные frozen данные 19–22 декабря, точный HEAD CI, регрессии, отчёт с измерениями и остаточными ограничениями. Не объявлять live восстановленным по одному merge. Не менять область второго чата; при пересечении остановить конфликтующую правку и сообщить директору.

Исследовать needs_tuning при ~2800 предложениях, точный predicate и доказательства, переиспользовать прежнее исследование steam-feed-needs-tuning-800-stale-review-failures-recon-01, не повторять его без необходимости. Различить валидный рост объёма и дефект данных. Исправить только доказанную техническую ошибку в проверке/входе; изменение policy отдельно согласовать. Не оптимизировать pre-AI.

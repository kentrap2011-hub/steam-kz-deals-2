# Director report — почему меняли старый Dossier и почему Lean оказался слабее

**Task:** реконструкция причин перехода от старого строгого Dossier к Notes V2 / Lean и технический разбор сравнительного качества шести игр. Read-only investigation; разрешена только правка этого отчёта. 2026-11-30.

## Verified facts

1. **Историческая причина перехода была технической/организационной, не доказанным недостатком качества старого одностадийного запроса.** 9 октября `PROJECT_DECISIONS.md#DOSSIER-ASYNC-001`: этапы Research и Assembly не должны простаивать из-за GitHub receipt/backpressure; текущий **одностадийный production Dossier не менялся**. 21 октября `#DOSSIER-NOTES-V2-001`, [архитектурный RECON PR #235](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/235): экспериментальный **двухэтапный V1 Research** до Assembly требовал почти полный строгий JSON (12 dimensions, source/feedback references, year) и отклонял пригодные, но неполные заметки. Примеры: неверная роль SULFUR identity-source, несоответствие домена Sifu, год оригинала Sifu, несоответствие очередности immutable transport. **Это не доказательство, что качество исходного полного one-stage Dossier было плохим.**
2. **Изначальный план Notes V2 предполагал восполнение пробелов самим Assembly.** В отчёте PR #235 сформулировано: Research передаёт свободные заметки; Assembly самостоятельно проверяет, дополняет gameplay/progression/critical drawbacks, ищет отсутствующие источники и формирует **строгий итоговый V2**. Stage-1 semantic sufficiency убирали именно потому, что смысловая полнота должна была обеспечиваться Stage-2.
3. **14 ноября уменьшили транспортную нагрузку.** `PROJECT_DECISIONS.md#DOSSIER-RESEARCH-ONEWRITE-002`, [PR #450](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/450): прежняя передача требовала ~14 проверочных вызовов и ~11 GitHub операций на игру; повторялись ошибки handoff. Решение — один create-only файл на игру, GitHub выдаёт receipts. Без обязательного браузерного access-log, дат и минимума источников. Эта оптимизация **не требовала ухудшения игрового анализа**.
4. **19 ноября ослабили финальную содержательную защиту.** `PROJECT_DECISIONS.md#DOSSIER-LEAN-001`, [PR #471](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/471): ради лёгкой передачи в Deep убрали per-review ledger, mention counts, 12-category coverage, а **рутинный независимый поиск Assembly запретили**. В результате краткие неполные Research-заметки больше не дополняются, хотя исходная архитектура именно на это рассчитывала. Довод был в отсутствии доказанной пользы тяжёлого учёта отзывов для Deep; это **не было сравнительным доказательством, что Lean сохраняет полноту**.
5. **Root cause по реальным шести:** `config/dossier_notes_v2_batch_research_manual_one_shot_prompt.md` и `config/dossier_research_notes_v2.schema.json` допускают максимум 1200 символов в `notes_text`, пустой/необязательный source log и никакого критерия содержательной полноты. `config/dossier_notes_v2_batch_assembly_manual_one_shot_prompt.md` запрещает рутинный поиск без конкретного contradiction/identity/temporal trigger. `config/dossier_notes_v2_lean_final.schema.json` и `scripts/dossier_notes_v2_lean_final.py` допускают **минимум 2 observations**, содержательную центральную категорию, позитивный и негативный сигнал; отсутствует проверка ключевых механик, различий изданий, progression, replay, difficulty. **Не доказано физическое достижение 1200-char cap**: заметки были короче, дефект — допускаемая поверхностность и отсутствие sufficiency-gate.
6. **Фактическая точка потери — Research, не Writer.** Шесть из шести `Assembly.final_dossier` идентичны изолированным `batch_pilot_store/App_<appid>.json` по разобранному JSON; writer не удалил наблюдения. В Sniper Elite 5 Research уже не раскрывал дефицит дальних огневых линий / конкретную баллистику; в Orcs Must Die! — skull-upgrades/Nightmare; в Bulletstorm: Full Clip Edition — Overkill/Anarchy/no story coop. Borderlands 2 — контрпример: конкретный UVHM/slag присутствовал в Research и сохранился. Повторный запуск Assembly копировал старый Research без нового семантического исследования. Источники и все пути: [PR #508, форензика](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/508) и [сравнение PR #507](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/507).
7. **Результат измерения:** по 6 конкретным играм **5 OLD_BETTER, 1 EQUIVALENT**, никаких Lean-better; скорость *полного* Research→Assembly→Writer **UNMEASURED**, нельзя заявлять ускорение. Старый strict контроль тоже имеет ошибку классификации редакционного Crown Trick review как player feedback и спорную формулировку Duke DLC в Bulletstorm; возвращать без исправлений тоже не следует.

## Changes

- Обновлён **только этот director-ready report** в существующей report-only ветке `reports/dossier-lean-research-quality-root-cause-20261130`, [PR #508](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/508). Не изменены `main`, рабочие промпты, код, schema, runtime, автоматы, canonical/Deep и результаты шести.

## Validation

- Прочитаны релевантные решения `PROJECT_DECISIONS.md` (9 окт., 21 окт., 14 и 19 ноя.), оригинальный архитектурный PR #235 и реализация PR #450/#471, текущие Stage 1/2 prompts/schema/validator, шесть frozen Research/Assembly/Lean и исходное сравнение старого контроля. Сравнение утверждений с дословными ограничениями contract подтверждено.
- PR-only CI для **нового HEAD отчёта** проверить отдельно; оно доказывает допустимость GitHub delta, **не семантическое качество**.

## Unresolved

- Нельзя из истории доказать, что все строгие требования старого промпта необходимы: часть — тяжёлый учёт provenance без показанной пользы Deep. Не установлен quality/time gain от возвращения старого текста в новое transport-окружение без контрольного запуска.
- Не доказана причина выбора конкретных источников первоначальным Research (недоступность страниц, бюджет чтений, эвристика остановки). Первоначальные случаи не доказывают, что `maxLength:1200` физически обрезал данные.
- **Нельзя считать Lean production/canonical/Deep активированным** по итогам isolated trial. Не выполнять semantic rerun, rollback, merge или production включение из этого отчёта.

## Status

**complete — HISTORY_AND_ROOT_CAUSE_CONFIRMED; DECISION_REQUIRED_FOR_NEXT_CHANGE.** Не принимается и не активируется исходный код этим report-only PR.

## Recommended next step — one bounded action

**Директору предложить отдельный CONTRАCT/TEST: взять старый `config/taste_steam_review_dossier_worker_prompt.md` как содержательный baseline исследования, сохранив однократную запись, GitHub-owned receipts и простую двухэтапную передачу.** Не переносить автоматически все старые per-review IDs/12-field ledger; сначала выделить обязательные требования *семантического качества* (реальные механики, progression, replay, difficulty, плохие стороны, edition-specific value, честные uncertainty) и проверить 6-game regression с quality + полноценным stopwatch total-time. Выбрать old semantic guidance + simple transport против текущего Lean на одинаковых исходных условиях. После результата — решение о staged source change; **не менять production/Deep без отдельного разрешения**.

## Exact refs

- Decisions: `PROJECT_DECISIONS.md#DOSSIER-ASYNC-001`, `#DOSSIER-NOTES-V2-001`, `#DOSSIER-RESEARCH-ONEWRITE-002`, `#DOSSIER-LEAN-001`.
- History: [PR #235](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/235), [PR #450](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/450), [PR #471](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/471).
- Comparison: [PR #507](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/507) (report only).
- Current report: [PR #508](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/508), base `main@d465c386ff7e93e67ddd0e927a5ce9f538067302`, previous report HEAD `399182bad17db94baa3981bf4d6191f61fb3370b`; this document's new commit is reported separately after write.
- Frozen old strict: `ed84e0ddc90b810498283a8a6ce00867b8df0d3e`; Lean: `372efa1e7e1f95905a3d16dd95f531f12bed2d9c`.

**Efficiency / reusable lesson:** before redesigning source semantics for transport efficiency, preserve a common six-game quality/time regression gate; do not assume passing schema validates content.

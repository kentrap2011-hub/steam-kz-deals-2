# Dossier V3 — четвёртый clean-room запуск (ЧАТ 1)

**Task:** `dossier-v3-cleanroom-six-game-research-04`  
**Status:** DONE — 6/6  
**Source of truth:** `main`  
**Isolated branch:** `sandbox/dossier-v3-cleanroom-six-game-r04-20261130-chat1`  
**Draft PR:** https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/519

## Completed records

Все шесть файлов содержат по 18 предусмотренных заданием полей, включая точную идентичность AppID/издания, различающиеся положительные/отрицательные мнения, подробности игровых систем, режимов, длительности, локализации, ограничения контента и необязательные внешние ссылки.

| # | AppID | Target | Result |
| --- | --- | --- | --- |
| 1 | 1000010 | Crown Trick | `reviews/dossier_v3_cleanroom_r04_20261130/App_1000010.json` |
| 2 | 102600 | Orcs Must Die! | `reviews/dossier_v3_cleanroom_r04_20261130/App_102600.json` |
| 3 | 1029690 | Sniper Elite 5 (base) | `reviews/dossier_v3_cleanroom_r04_20261130/App_1029690.json` |
| 4 | 49520 | Borderlands 2 (base) | `reviews/dossier_v3_cleanroom_r04_20261130/App_49520.json` |
| 5 | 499180 | Braid, Anniversary Edition | `reviews/dossier_v3_cleanroom_r04_20261130/App_499180.json` |
| 6 | 501590 | Bulletstorm: Full Clip Edition | `reviews/dossier_v3_cleanroom_r04_20261130/App_501590.json` |

## Research provenance / boundaries

Реально открывались внешние страницы (не только поисковые сниппеты): Steam Community с текстами отзывов игроков для каждого AppID; Steam Store/Steam DLC, когда страницы доступны без возрастного ограничения; для отдельных условий доступа — страницы официальных обновлений и дополнительные описания продукта; независимые издания GameSpot, Destructoid, Nintendo Life. Отдельные страницы базовых игр Steam при прямом открытии перенаправляли на age-check; связанные сведения получены из других доступных Steam-страниц/описаний, без заявления, что заблокированная страница прочитана. Внешние ссылки, существенные для конкретных выводов, приложены внутри соответствующих JSON.

Из репозитория прочитаны только `CHAT_PROTOCOL.md`, `CHAT_CONTEXT.md`, `WORKER_TASK_DOSSIER_V3_CLEANROOM_SIX_GAME_RESEARCH_04.md` из `main`. Предыдущие Dossier любых версий, отчёты, PR, сравнения, исторические задания, design-документы, кэши, CURRENT_TASK и Deep не открывались. Результаты не заимствовались из ранее выполненных исследований. Порядок исследований соответствует назначенной шестёрке.

## Material uncertainty / important entitlement boundaries

- **Crown Trick:** бесплатное `Requiem of Elements` является отдельно получаемым дополнением, поэтому его дополнительные режимы нельзя безоговорочно считать установленными вместе с базой.
- **Orcs Must Die!:** Lost Adventures и Artifacts of Power отделены от базового состава; нынешняя совместимость старого релиза на любом оборудовании не исследовалась полностью.
- **Sniper Elite 5:** девять миссий базовой кампании отделены от дополнительных DLC; описанные некоторыми игроками старые баги не объявлялись текущими общими неисправностями.
- **Borderlands 2:** официальные патчноуты подтверждают отдельное добавление Ultimate Vault Hunter Mode обновлением 1.4.0; платные Upgrade Packs меняют предел уровня. Нельзя считать оплату DLC обязательным условием доступа к самому UVHM. Локализация зависит от точного регионального продукта.
- **Braid, Anniversary Edition:** комнаты с комментариями/прототипами нельзя смешивать с числом новых полноценных игровых головоломок; их единого подтверждённого счёта нет.
- **Bulletstorm: Full Clip Edition:** `Duke Nukem's Bulletstorm Tour` продаётся отдельно, несмотря на отдельный бандл; нынешняя населённость онлайн-режима Anarchy не подтверждена.

Неподтверждённые частные сведения отмечены как неопределённые внутри соответствующих записей.

**Execution:** только независимое исследование и создание sandbox-файлов/draft PR. Никаких дополнительных QA/validation, Assembly, Deep, production, сравнений и объединения в `main`.

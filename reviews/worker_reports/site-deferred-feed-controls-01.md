# ЧАТ 4 — управление отложенными играми и карточка

Scope authorized 2026-12-02, base main df9182b4871201fce70eebdf5805ef9ef10f4615, branch fix/site-deferred-feed-controls-20261202.

- Source-only UI: remove Deep archive card section/assets binding; retain historical renderer files, canonical history, all GitHub data and Statistics.
- Preserve existing localStorage key and all records. Rename manual override, maintain FIFO at tail, separate last-card navigation (cursor only), restore individual or confirmed reset of all manual_end_at flags (including absent games). Rebuild using latest published rank and explicit urgency view. Keep current open game when rank changes.
- Mobile controls wrap at narrow widths, 44px navigation/reset touch targets and full-width defer/restore. Cache-bust HTML app and styles.
- Regression: actual queue code in Node VM and actual Chromium at 320/393px using disposable local HTTP fixture, real DOM, layout, reload, refresh, confirmation, preserved status/history/wishlist. Existing UI tests retained; old card-history assertion replaced with absence assertion.
- Architecture preflight: GitHub retains producer-owned rank and semantic queues; CHAT_CONTEXT section 6 explicitly allows local UI state and manual override. No new production responsibilities, queue, schedule or retry. Existing read-only PR validation only.
- Acceptance: exact final HEAD CI and mobile test result must be read back; Director owns merge. No self merge, real production trigger, independent QA chat or live deploy. Actual deployed Pages after merge is not claimed.
- Local checkout unavailable: container cannot resolve github.com; remote CI is verification authority. PR checks and any blockers recorded on PR for exact HEAD.

# ЧАТ 5 — catalogue time and prominent canonical rank badge
Status: implemented, awaiting exact-head CI and Director acceptance; live verification required.

User correction after #889: display time as well as date, and a visible badge with canonical position beside every game in every sort. Inspection of merged main found actual date values included time but the label formatted day/month/year only. The existing rank DOM element was small text below the poster, not a prominent badge. These omissions were not covered by the prior acceptance checks.

- Date-sort label now displays local browser time with seconds and explicit GMT offset, using the existing immutable catalog_added_at_utc. Same instant in different offsets has the same local display. This is display-only, no change to chronological sorting or timestamps.
- Existing canonical rank element uses high-contrast badge over the upper-left of each poster. No new grid column or duplicate position. Source remains existing producer priority_rank; absence is shown as dash. The badge is rendered in all 12 catalogue modes independently of local sorting, urgency and deferrals.
- Cache-bust changed JS and CSS. No producer, rating, catalogue date reconstruction, other sort mode or automation edits.
- Existing Chromium test explicitly checks all 12 modes for all actual game IDs, visible badge dimensions/contrast/position, no overflow, both date labels with full time and unchanged actual order at 320, 393, 1440 widths. Existing urgency/deferral/restoration checks retained. Unit tests cover exact time label and equivalent offsets.
- Before final acceptance verify existing CI on exact head, then compare actual deployed HTTP content with the accepted UI and data. Worker does not merge or modify main.

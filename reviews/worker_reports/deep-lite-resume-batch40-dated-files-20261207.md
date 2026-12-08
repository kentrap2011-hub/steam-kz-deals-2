# Deep Lite RESUME — dated filenames and 40-result submission

Owner authorization: explicit request on 2026-12-07 to add date/time to Library filenames and send after 40 analyses. Base main: 8ca522cc902fcc31d02fc18d3f999183fc922c1a.

## Scope and implementation
- GitHub remains sole assignment/identity/acceptance/scoring authority. No queue cap, new scheduler, production dispatch, direct main writes, or change to scoring formula.
- New immutable checkpoint and intent filenames begin with UTC YYYY-MM-DD_HH-mm-ssZ_; old unprefixed V1/V2 names and exact chain hashes remain supported. No live Library rename or deletion.
- One create-only existing manual batch per pinned manifest: after 40 exact current unsubmitted checkpoints (or a smaller exhausted scope), select the earliest exact completions in checkpoint sequence and transmit their already established comparative order. Historical/excluded keys do not count; surplus saved evidence survives in the archive. New V3 intent fixes deterministic selection; old sealed V2 intents/batches reproduce their complete original bytes.
- Existing canonical intake already accepts exact subsets; no ingest or ranking algorithm change. Newly accepted rows become comparison anchors for later GitHub assignments. A new explicit owner launch reconciles acceptance before further work.

## Verified
- Read-only restore of real current Library journal with proposed source: 34 immutable checkpoints, 33 exact active matches among 347 assigned, 7 to first submission. No Library mutation or result submission.
- Synthetic direct bridge integration in Code Mode passed mixed old/new filename recovery, V2 sealed intent replay, 39/40 gate including stale exclusion, 40-row comparative ordering, extra saved evidence, duplicate prevention, archived surplus reuse and final five-row remainder. Node built-ins were shimmed in Code Mode; native Node/Python CI is not yet verified.
- Added real existing intake regression: a submitted subset alone becomes accepted; omitted exact assignments remain pending.

## Status
Source PR prepared; requires exact-head mandatory CI and Director acceptance/merge. Do not start a parallel live analyst or submit a production test batch. No production, settings, schedule or Library mutation performed.

# Worker report — dossier-v3-r06-production-activation-01

**Status: IMPLEMENTED_AWAITING_MERGE (NOT LIVE).** 2026-12-01. Source PR [#529](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/529), branch `implement/dossier-v3-r06-production-activation-01`, base/source of truth `main`.

## START / scope

Read `CHAT_PROTOCOL.md`, `CHAT_CONTEXT.md`, the complete assigned `WORKER_TASK_DOSSIER_V3_R06_PRODUCTION_ACTIVATION_01.md`, `PROJECT_ROUTES.md`, current `config/execution_ownership_contract.json`, `config/taste_steam_review_dossier_contract.json`, `config/dossier_v3_canonical_contract.json`, and the existing V3 integration runbook. No other repository was opened. Architecture preflight: GitHub retains exact scope/order/manifest/identity/validator/receipt/retry/Deep work; the old Scheduled ChatGPT task remains a bounded semantic data plane. No new scheduler, separate queue, source ingestion bypass, Assembly stage or batch quota.

## Actual external producer and connector

- **Producer:** existing ChatGPT Scheduled Task `Taste Steam Review Dossier`, ID `6ab3fff7016881919ac6475022e31b5e`, not a new task. On 2026-12-01 `Automations.update` successfully replaced its saved prompt with a main-contract-gated V3 bootstrap and **enabled the same hourly task**. Before source merge, current main is OFF, so that bootstrap must STOP without publishing/researching.
- **Authorized GitHub action:** existing connected GitHub integration's authenticated `create_file` to **create-only** `data/ai_inbox/dossier_v3/App_<appid>--<snapshot_id>.json` on `main`, exact 18-field JSON. There is NO API token or manually copied result in this publisher contract. Only GitHub's `.github/workflows/ingest-dossier-v3.yml` accepts the result, writes immutable store + receipt and rebuilds normal Deep work.
- **Prior actual scheduled sender evidence, *not V3 evidence*:** latest saved scheduled run 2026-09-27 ended `candidate_buffered` for two OLD-format group files; one group was already accepted by GitHub at reporting time. This establishes that this exact task historically used connected GitHub write transport. The 2026-11-30 R06 App_49520 trial was an **interactive manual** GitHub publication into an isolated sandbox, GitHub Actions run `46488374311` succeeded and Deep eligibility preflight passed. Neither historical proof demonstrates unattended V3 yet.
- **New runtime:** `config/dossier_v3_scheduled_worker_prompt.md`: exact GitHub-issued ordered required AppIDs/titles, no previous-game conclusions, independent external research for each single R06 table, direct create-only write *before* moving to next item, fail-closed on candidate collision/binding drift, no new retries or Assembly. Existing-scheduler identity pinned in canonical contract and checked by `scripts/dossier_v3_canonical.py`.

## Latest current-main production truth (read 2026-12-01)

- `config/dossier_v3_canonical_contract.json`: `status=implemented_inactive`; `flags.writer_enabled=false`, `flags.reader_enabled=false`, `flags.deep_enabled=false`; `activation.production_enabled=false`, `activation.scheduled_worker_enabled=false`.
- Owner-issued Dossier manifest in main: `prepared_for_date=2026-11-23`, snapshot `3e65cb431e6708ea8112fe4946254e7387bc552063c3bddb47ebad4613dcd96a`, 493 prepared required / 493 remaining. No fresh 2026-12-01 live V3 item has been accepted or demonstrated from the scheduled task.
- PR #529 stages status `authorized`, reader/writer/Deep and production/scheduler flags true. These changes are **only on its branch**, not on main. The task is enabled but **not carrying out V3 work while main flags remain OFF**. Do not equate this with a live system.

## Source changes and validation boundary

Modified/added: `config/dossier_v3_scheduled_worker_prompt.md`, `config/dossier_v3_canonical_contract.json`, `scripts/dossier_v3_canonical.py`, `scripts/test_dossier_v3_canonical.py`, `.github/workflows/validate-dossier-v3-canonical.yml`, `.github/workflows/ingest-dossier-v3.yml`, `docs/dossier_v3_canonical_integration.md` and this report/route. Fixture tests use isolated deliberately inactive policy while explicit live-gate test checks that disabling scheduled worker or any stage flag denies V3. Mandatory source PR exact-HEAD CI must be checked *on the final PR head*; no independent QA worker is required by default.

No new semantic production game, no six-game experiment, no manual canonical V3 acceptance, no real V3 post-merge GitHub Actions ingestion or Deep semantic scoring was executed in this chat. Hence status is `IMPLEMENTED_AWAITING_MERGE`, **not** `LIVE`. After merge, the definition of done includes an unattended actual V3 18-field publication on main, main-branch V3 ingestion success, immutable receipt/store and a correctly bound normal Deep work item. If this fails, classify the concrete blocker and keep claims fail-closed.

## Effect on the old pipeline

No OLD/Lean canonical data, Deep history, commercial ranking, pre-AI owner manifest, existing GitHub Dossier writer or separate scheduler was altered. Existing Deep reader retains OLD/Lean fallback when V3 flags are OFF. The scheduled Dossier task was already disabled at START and is now enabled with a **V3-only fail-closed bootstrap**; while inactive it performs no legacy research. An explicit operator restoration of legacy scheduled bootstrap would be required for rollback of active research, without touching old canonical cache.

## Single next Director action

**Review exact final HEAD CI for PR #529 and, if green with no concrete applicable blocker, merge PR #529 under the owner's already recorded authorization.** Then verify the next real scheduled candidate → main V3 intake/receipt → Deep work before declaring LIVE. Do not demand a new owner consent, independent L3 QA, manual six-game rerun, or self-merge by this worker.

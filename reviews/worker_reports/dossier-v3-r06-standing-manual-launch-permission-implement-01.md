# Dossier V3 R06 — standing manual launch permission implementation

- Task ID: `dossier-v3-r06-standing-manual-launch-permission-implement-01`
- Repository: `kentrap2011-hub/steam-kz-deals-2` only
- Target base: `main`
- Source PR: [#540](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/540) (DRAFT; **not merged by worker**)
- Source branch: `implement/dossier-v3-r06-standing-manual-permission-20261201-chat2`
- Authorization: owner 2026-12-01 standing permission for **fresh explicitly owner-initiated manual** Dossier V3 R06 invocations after completed manual-40 trial.
- Status: **source implemented, awaiting exact-final-HEAD PR validation and Director merge**. This report does not imply the manual permission is effective on `main` prior to merge.

## START and architecture preflight

Read current `CHAT_PROTOCOL.md`, `CHAT_CONTEXT.md`, exact worker task, `PROJECT_ROUTES.md`, `CURRENT_TASK.md`, `config/execution_ownership_contract.json`, `config/dossier_v3_canonical_contract.json`, existing manual launcher, scheduled semantic prompt and V3 validation workflow from the specified repository.

1. **Responsibility owner:** GitHub owns exact manifest scope/order, candidate acceptance, validation, canonical store/receipts, retry/recovery, Deep and downstream; a separately user-started semantic chat only researches a GitHub-issued game and sends immutable 18-field candidate.
2. **Permission:** owner explicitly approved standing manual R06 launches, recorded in the existing canonical manual exception of `config/execution_ownership_contract.json`. Both this permission and relevant V3 readiness must be read freshly from merged `main` on **each** run.
3. **No control-plane transfer:** GitHub ownership unchanged; no worker-selected AppIDs, quota, queue, retry or cached research conclusion reuse.
4. **No recurring stage:** max **40 new successful create-only submissions within one invocation only**. Another owner command to launch a **new chat** is required. No lifetime/daily/project cap; no automatic continuation.

## Narrow implementation

- `config/execution_ownership_contract.json`: preserve historic compatibility key `dossier_v3_manual_40_trial` and existing launcher path to avoid breaking references; change its authority to `standing_owner_initiated_manual_only`, require fresh launch and merged main, disallow self-start and independent authorization, preserve the per-invocation 40 maximum.
- `config/dossier_v3_canonical_contract.json`: make the manual route explicit and document that `activation.scheduled_worker_enabled=true` is a **GitHub intake compatibility gate**, not proof of an enabled external schedule. Document external Scheduled Task must remain OFF under manual-only policy. Existing activation, writer/reader/Deep flags and ingestion remain unchanged.
- `config/dossier_v3_manual_40_trial_prompt.md`: reusable canonical launcher checks standing authorization in fresh main every invocation, no one-time grant or Director registration after merge, requires new owner command/new chat, always stops at 40 new candidate submissions, real GitHub exhaustion or fail-closed error. No research reuse. Exact ordered manifest, accepted skips, pending candidate hard-stop, 18-field fresh external research and create-only one-at-a-time transport preserved.
- `scripts/test_dossier_v3_standing_manual_permission.py`: new focused tests of repeated owner launches, unchanged per-call maximum, no ordinary chat self-authorization, schedule isolation and GitHub custody.
- `.github/workflows/validate-dossier-v3-canonical.yml`: PR path filters and check include changed standing manual contract, launcher and focused tests, alongside existing actual Git-provenance/Deep/fixture tests.
- `CURRENT_TASK.md`: transient scoped progress entry was added and then removed; final file blob restored identically, preserving other ongoing work. No net PR diff intended.

No intake source script, game candidate, queue/manifest, accepted receipts, scheduled task or GitHub Actions runtime was invoked or modified. Existing CI is validation only.

## Verification and release

- Connected GitHub readback confirmed standing authorization true, max 40, fresh owner action, source-of-truth `main`, manual prompt reference and unchanged scheduler compatibility gate.
- The first PR-only V3 validation run [46631252684](https://github.com/kentrap2011-hub/steam-kz-deals-2/actions/runs/46631252684) failed **only** in the new textual test because `Already accepted` was capitalized in existing canonical launcher. This was an erroneous case-sensitive test assertion, **not** a production guard failure; the test was corrected on the PR branch (commit `a1fe6cac58eb8558504e79ceb8d5e62dc5b6583d`).
- **Mandatory exact final HEAD CI**: examine the latest `Validate authorized Dossier V3 canonical intake and Deep adapter` PR workflow, plus relevant ownership checks, before Director merge; the initial failing run is *not* evidence of readiness. Do not claim checks passed until actual successful runs exist.
- After Director merge, a future manual semantic chat must re-read `main` and current live work; any unmerged PR-only grant is insufficient. Real candidate `create_file` means submitted, not accepted until GitHub receipt exists.

## Boundaries and next step

No research was started, no 18-field result was generated, no automatic worker was enabled/edited, no separate backlog manager or retry was created, and no PR was merged.

**Next:** Director verifies exact source PR #540, final-HEAD mandatory CI and scope, and merges only if those gates pass. Otherwise return a concrete failed check for a bounded fix.

**Permitted final statuses:** `complete_ready_for_director_merge` only after successful final-head checks; otherwise `blocked` with exact evidence.

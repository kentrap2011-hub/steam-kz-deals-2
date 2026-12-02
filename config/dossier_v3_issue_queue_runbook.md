# Dossier V3 durable issue transport — operator runbook

## Goal and boundaries

Manual Dossier researches exact GitHub-issued games in order and submits each completed 18-field JSON into its own owner-authored GitHub Issue **only after separate authorization and activation**. The researcher never competes with the canonical writer for `main`, never selects its own work or retries semantic research, and remains capped at 40 NEW successful issue submissions per separately owner-started invocation.

GitHub continues owning the original Dossier work manifest, 18-field candidate validation, immutable acceptance receipts, Deep eligibility projection, recovery and Git history. This adds a **durable result transport**, not another semantic queue, research scheduler or replacement accepted store.

## Sequence after activation

1. ChatGPT checks exact current Dossier `AppID/title/snapshot`, existing canonical candidate and accepted receipt, plus any existing owner-authored issue. No duplicate/overwrite. It researches one game completely and calls the connected GitHub `create_issue`: title `[DOSSIER-V3] App_<appid>--<snapshot_id>`, body = exact standalone 18-field JSON, with no Markdown wrapper. A created issue is only `queued_for_transport`.
2. `.github/workflows/ingest-dossier-v3-issue-queue.yml` handles owner-created/edited/reopened matching tickets and explicit `workflow_dispatch` **within the established shared canonical-writer concurrency group**. Every run scans all still-open matching owner tickets in server issue-number order, so it does not rely on one isolated event's payload.
3. For each ticket independently: check current manifest, exact 18 fields and identity, current accepted receipt and create-only candidate path. If eligible, create a **separate** blob/tree/commit and update `main` non-forcibly. On conflict/uncertain result, re-read exact slot and manifest; max three attempts for that specific ticket. A fatal per-item error does **not** prevent the next valid ticket from being committed.
4. Once all currently visible tickets have been traversed, **the same Actions job** fetches current `main` and runs the existing `scripts/dossier_v3_canonical.py ingest` validator and `scripts/build_progressive_pass2_work.py` Deep projection. It commits immutable store/receipt and Deep work with bounded non-force push recheck (three attempts). No separate GitHub-token `workflow_dispatch` wakeup is required, and the original `ingest-dossier-v3.yml` remains unchanged.
5. The finalizer checks each ticket's *actual current-main accepted receipt*. **Only a valid exact receipt marks acceptance**. It closes accepted and terminal-rejected tickets with their individual reason. Unresolved technical/persistence failures remain OPEN and retain original JSON.

## Failure isolation

| Situation | Ticket result | Next ticket |
|---|---|---|
| Invalid table or wrong AppID, snapshot or owner | Comment and close as rejected | Process |
| Existing exact accepted receipt | Close as already accepted | Process |
| Existing identical candidate awaiting canonical intake | Do not overwrite; accept via same-job writer | Process |
| Existing different candidate bytes | Comment and close as collision | Process |
| Git read/blob/ref error for one candidate after bounded retries | Keep ticket **open**, original JSON intact | Process |
| Non-FF branch movement | Recheck current manifest and slot, retry safely | Process |
| Canonical intake or Deep projection fails globally | Already submitted candidates stay in Git; unreceipted tickets stay **open** | Reconcile on next authorized wake |
| Canonical strict validator rejects a candidate | Close its matching ticket with actual reason | Unaffected |

No actor force pushes, overwrites an accepted candidate, converts a queued issue into canonical acceptance, or asks ChatGPT to repeat original research because of transport failures. An owner-created new issue or explicit dispatch can re-run the GitHub drain; it will reconcile previously persisted candidates and receipts.

## Architecture / liveness caveat

GitHub Actions `concurrency: queue: max` (available since May 2026) is configured across the shared canonical-writer workflows. It runs one writer at a time while retaining **up to 100** pending runs rather than replacing the oldest pending event. An overflow beyond 100, a GitHub outage, or a terminal run failure can still leave tickets OPEN and durable until another owner issue event or explicit `workflow_dispatch`; unattended end-to-end wakeup liveness must be verified before activation. No scheduled ChatGPT task or automatic research is introduced.

Issues are publicly visible in this repository. An issue body can be edited; the original single-add candidate Git commit bytes are immutable and the canonical intake verifies their source provenance.

## Activation and first live verification

- Source implementation PR #548 is merged; all 11 exact-HEAD source checks passed. On 2026-12-02 the owner explicitly authorized activation now and verification on the first real manual launch, rather than a separate pre-activation live trial.
- Once the activation PR is merged, all three current-main contracts must agree: issue queue `status=authorized`, `activation_enabled=true`, canonical transport and GitHub ownership authorization. The existing conditional manual launcher uses one owner-authored issue per exact 18-field table; no direct candidate-file writes while active.
- Issues are enabled and the connected owner identity is `kentrap2011-hub`. Actual end-to-end delivery and token execution remain unverified until the first real issue event produces the exact candidate commit, accepted receipt and Deep work refresh. Record those actual results, including any independently failed or pending tickets. Do not equate issue creation with acceptance.
- Until a successful real invocation is observed, report live verification as pending; if a real failure occurs preserve existing tickets/candidates and use the canonical recovery route. No automatic re-research or switching back to direct writes without owner authorization.
- External `Taste Steam Review Dossier` ChatGPT Scheduled Task remains disabled. No new schedule, semantic retry owner or automatic background Dossier launch.

# Worker report — Dossier V3 durable nonblocking issue transport

- Date: 2026-12-01.
- Owner request: build a persistent serial transport stack such that an individual failed file does not prevent later files being written.
- Repo: kentrap2011-hub/steam-kz-deals-2; source: main.
- Branch: feature/dossier-v3-durable-nonblocking-issue-queue-20261201.
- Source PR: #548 (draft).
- Status: **IMPLEMENTED_INACTIVE_AWAITING_REVIEWED_SOURCE_AND_LIVE_QA**.

## Preflight
Read CHAT_PROTOCOL.md, CHAT_CONTEXT.md, PROJECT_ROUTES.md, execution_ownership_contract.json and V3 canonical/manual/worker contracts; checked existing ingest-dossier-v3.yml and script dossier_v3_canonical.py::ingest_pending. Current canonical ingest already rejects individual invalid entries without stopping siblings. The observed 14th-game failure was a direct GitHub create_file/main CAS race with the accepted Dossier/Deep projection writer.

## Changes
- Gated owner-authorized GitHub Issue transport as a **GitHub-owned write buffer only**, distinct from work-scope selection, retry ownership or any scheduled ChatGPT research.
- Creator submits exact 18-property table inside owner-authored issue; drainer reads ALL pending matching issues in server issue order, rather than relying on a single possibly coalesced Action wake.
- Per-ticket rejection, collision and blob/read failure classification independent of later valid issues, with issue body preserved for diagnosis.
- Valid issue payloads produce create-only candidate blobs in one non-forced Git main tree/ref commit; non-FF race retries only after fresh manifest and exact path recheck, bounded at 3 attempts.
- Existing V3 ingest is explicitly workflow-dispatched; GITHUB_TOKEN pushes alone do not trigger a normal push workflow. Existing strict candidate-to-receipt validator and Deep projection unchanged.
- Dispatch and global Git transaction failure leave uncompleted issues OPEN. Issue close is never proof of canonical acceptance.
- Exact manual 40 bound remains when new issue route eventually activated; existing create_file route remains the default while activation flag is false.
- Added tests, new issue drain workflow and dedicated PR-only test workflow; recorded runbook and ownership/rationale.

## Checks and nonclaims
- A local isolated mock prototype passed seven relevant tests including bad first ticket/later good, blob failure, CAS conflict, global Git failure preservation, failed dispatch, duplicate collision. The actual committed source is separate from that mock prototype and awaits its own CI result.
- Did NOT run a live owner issue transport, GitHub workflow dispatcher, candidate ingest, or Deep stage.
- Did NOT merge PR, enable the queue flag, change external ChatGPT Scheduled Task, or modify live main production.
- No current CI status was confirmed at report time. A live issue-to-accepted-receipt E2E and permissions check remain required before any activation.

## Known tradeoffs
- Issue ticket body is visible in the repository's issue tracker and is editable before GitHub transport; GitHub validates the current content against authoritative manifest at write time. It is not accepted semantic truth until immutable canonical receipt.
- Whole-main persistent write failure can prevent all queued tickets from being committed in that single invocation. They remain open and durable; independent per-item failures do not block healthy siblings.
- Pure GitHub Actions concurrency has an at-most-one-pending-runs caveat; scan of all open tickets on every wake avoids losing candidates from coalesced triggers. No promise of perfect operational FIFO if another actor creates interleaved issues.
- Next: verify exact PR HEAD CI, source security, workflow-dispatch permissions, and bounded live test, then obtain a separate owner activation decision. No autonomous activation permitted.

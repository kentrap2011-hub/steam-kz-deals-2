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
- Each valid issue payload produces its own create-only candidate Git blob/tree/commit; non-FF race retries per item only after fresh manifest and exact path recheck, bounded at 3 attempts. A broken game does not prevent subsequent independent commits.
- The SAME GitHub Actions job directly runs existing strict V3 Python ingest and Deep projection after writing per-game candidates. GitHub-token pushes do not trigger ordinary push workflows, but no separate workflow_dispatch wakeup is needed.
- A per-item Git failure leaves only its issue OPEN; the next valid issue continues. Global canonical or Deep transaction failure leaves unreceipted issues OPEN. Issue close with accepted state requires the matching current-main immutable canonical receipt.
- Exact manual 40 bound remains when new issue route eventually activated; existing create_file route remains the default while activation flag is false.
- Added tests, new issue drain workflow and dedicated PR-only test workflow; recorded runbook and ownership/rationale.

## Checks and nonclaims
- Current PR source has 13 isolated Node failure-injection tests covering bad-first/later-good, Git blob/write failure, safe CAS conflict, ambiguous success reconciliation, duplicate collision, canonical receipt-only closure, canonical rejection and fail-closed inactive mode. Dedicated GitHub Actions isolated-test passed on head 4b3cb7fe0; latest final-head CI must be checked separately.
- Did NOT run a live owner issue transport, real candidate ingest, or Deep stage. No separate workflow dispatcher is part of the revised architecture.
- Did NOT merge PR, enable the queue flag, change external ChatGPT Scheduled Task, or modify live main production.
- Dedicated Node transport tests and existing canonical/ownership checks have passed on intermediate PR heads; latest final-head checks plus a real issue-to-canonical-receipt/Deep end-to-end permissions trial remain required before activation.

## Known tradeoffs
- Issue ticket body is visible in the repository's issue tracker and is editable before GitHub transport; GitHub validates the current content against authoritative manifest at write time. It is not accepted semantic truth until immutable canonical receipt.
- A persistent writer-wide Git failure may still prevent completion of all candidates during one invocation, but every item is attempted independently and no per-item failure blocks later items. Failed ticket bytes remain OPEN in Issues for controlled recovery. All shared writer workflow concurrency groups now specify `queue: max` (GitHub May 2026; up to 100 pending runs) to address silent single-pending replacement. Overflow/outage recovery remains an operator concern before live activation.
- Pure GitHub Actions concurrency has an at-most-one-pending-runs caveat; scan of all open tickets on every wake avoids losing candidates from coalesced triggers. No promise of perfect operational FIFO if another actor creates interleaved issues.
- Next: verify exact PR HEAD CI, owner Issues/Actions permissions and a bounded live issue-to-receipt/Deep test, then obtain a separate owner activation decision. No autonomous activation permitted.

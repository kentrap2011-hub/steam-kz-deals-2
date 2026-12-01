# Dossier V3 durable issue transport — inactive implementation / operator runbook

## Goal
The semantic Dossier researcher must never race GitHub canonical/Deep writers for a shared `main` ref. A failed candidate or JSON validation must not stop subsequent independently submitted games. GitHub remains the sole owner of selection, order, ingest, receipts and Deep work.

## Architecture
1. The existing owner-initiated R06 worker researches exactly the next GitHub-issued game and emits its exact existing 18-field JSON.
2. **Only after separate activation** it submits a durable, owner-authored GitHub Issue:
   - title `[DOSSIER-V3] App_<appid>--<snapshot_id>`;
   - body = complete raw JSON table, nothing else.
   - GitHub Issues issue number provides transport FIFO. No new semantic work selector exists.
3. `.github/workflows/ingest-dossier-v3-issue-queue.yml` runs in the **existing** `taste-steam-review-dossier-canonical-writer` concurrency group. It enumerates **all open owner-authored exact-title issues** on every wake (not only the event issue; pending GitHub Actions runs can coalesce). It reads the live `main` manifest and checks exact title/AppID/snapshot and all 18 properties. Each issue is classified separately.
4. Good candidates get Git blobs, then **one** Git tree, non-forced main commit and ref CAS. If `main` moved, retry against fresh main with the original identity rechecked (maximum 3 CAS attempts); no force push and never overwrite an occupied candidate slot.
5. The GitHub Actions `GITHUB_TOKEN` push does **not** wake normal push workflows, so the drainer explicitly uses `workflow_dispatch` for the *existing* `ingest-dossier-v3.yml` after commit. This workflow already validates every candidate independently, emits immutable accepted cache/receipt, and recomputes Deep using the existing canonical serialization lock.
6. Every active drain dispatches canonical V3 intake **even if all issue tickets are already closed or invalid**. GitHub concurrency may replace a waiting ingest run with a newer drainer; the last drainer must re-wake intake so previously committed candidates are not stranded.
7. GitHub closes each issue only after a confirmed candidate commit **and** successful writer dispatch, or after an independently classified terminal issue-level error. Closing an issue does not assert canonical acceptance. On a global ref/dispatch error, pending issues remain open as durable recovery inputs.

## Per-file liveness and recovery matrix

| Condition | This ticket | Next tickets |
|---|---|---|
| Invalid 18 fields / wrong AppID, snapshot, author | Rejected with issue comment, closed | Continue |
| Existing exact accepted receipt | Report accepted receipt, close; do not overwrite | Continue |
| Existing identical candidate | Do not overwrite; dispatch ingest if needed | Continue |
| Existing different candidate | Collision, closed; immutable record preserved | Continue |
| Git blob creation / file read fails | Failure recorded in issue, closed | Continue |
| Main HEAD moved during CAS | Re-read manifest/path, bounded non-force CAS | Continue if safely recoverable |
| Main/global writer CAS fails completely | Keep all uncommitted tickets open; report blocked | No false success; next separate wake can drain |
| Dispatch fails after commit | Candidate already durable; issues remain open, recover by dispatch | No data loss; no claim of canonical acceptance |

Issue-level error tickets remain available (even after closure) for operator diagnosis. **No automatic semantic retry or new research** is permitted. Explicit reopening is an operator decision. Results after a failed one do not depend on resolving its failure.

## Security / prerequisites
- Repo full name `kentrap2011-hub/steam-kz-deals-2` and GitHub issue author `kentrap2011-hub` are enforced.
- Exact anchored title/filename prevents path injection. Issue JSON is parsed as data, not executed.
- Only a GitHub-owned workflow may modify `main`; no token is exposed to semantic chat.
- No new scheduled ChatGPT task or GitHub cron is created.
- The current V3 and Deep manifests, old accepted results and existing V3 intake semantics remain the source of truth.
- This PR deliberately sets `config/dossier_v3_issue_queue_contract.json` to `implemented_inactive`, `activation_enabled=false`. Until separate approval and a real sandbox/owner issue test, manual Dossier continues using existing direct create-only main transport. Do not claim production reliability from mock tests alone.

## Activation gate (future explicit owner decision only)
1. Merge reviewed code with passing Node failure-injection CI.
2. Verify Issues enabled and workflow permissions `contents:write`, `issues:write`, `actions:write`; confirm Github issue connector authors as the owner login.
3. In a bounded owner-issued test, verify issue opened event, exact Git commit, actual `workflow_dispatch`, an immutable accepted V3 receipt, Deep availability, and failure isolation without writing unrelated source files.
4. Only after evidence and separate owner activation, flip `status=authorized`, `activation_enabled=true` on main and follow the conditional sections in the canonical R06 prompts.
5. Keep external ChatGPT Scheduled Task disabled. Roll back by disabling only the issue queue transport flag; do not delete any accepted candidates or retry them.

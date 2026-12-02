# Deep Lite canonical write conflict recovery — CHAT 6

Task: WORKER_TASK_DEEP_LITE_CANONICAL_WRITE_CONFLICT_RECOVERY_01.md.
Status at source submission: CI_PENDING_DIRECTOR (final Director acceptance requires exact HEAD mandatory checks).
Repository: kentrap2011-hub/steam-kz-deals-2; source main; merge base a39f0778f11ddbeeca1e013872046c0839c832c9.

## Confirmed incident and current state
Run [46904581745](https://github.com/kentrap2011-hub/steam-kz-deals-2/actions/runs/46904581745), attempt 1, built 91 prepared / 0 blocked and local commit bd11339c5, then non-fast-forward rejection because main moved. Attempt 2 was already successful at 14:52:03 UTC. Read back current main deep_lite_work.json: 91 prepared / 0 blocked, manifest 25634f840f5a42e9672fd6a6a93303d85b91b1f7febfe0712df86c72841489bf. No recovery rerun, queue reset or production data write by this worker.

## Implementation and scope
- Architecture preflight: execution_ownership_contract.json and deep_lite_contract.json assign preparation, validation, ordinal scoring, retries and persistence to GitHub. The owner task explicitly authorizes bounded writer recovery. No semantic responsibility transfers, no second queue, no schedule, no new semantic quota.
- scripts/persist_deep_lite.sh: at most three attempts against fetched main, each in a new disposable detached worktree. Recheck activation, rebuild exact work, run existing live ingest against fresh state and actual pending bytes; commit only existing five authorized output paths. Non-force push only. Check remote after failed push; confirm already accepted candidate if it is an ancestor, retry only on advancing main; reject non-monotone history or failure without a concurrent change. Discard only disposable local worktrees. Preserve prior intake report on queue-only refresh. No stale rebase.
- .github/workflows/ingest-deep-lite.yml: existing shared lock queue:max, use common writer, source fix push path.
- Existing pre-AI, V3 file and issue, PASS 1 and legacy main Dossier checkpoint jobs: deterministic wakeup after canonical source publication inside existing job and writer lock, avoiding GitHub-token push event suppression and workflow_run depth limits. V3 issue refresh runs after successful canonical step even if issue finalization reports failure. Legacy isolated sandbox branches excluded. No changes to Dossier transport/validation/semantic research, scheduling, Deep Lite scoring or analyst instructions.
- scripts/test_deep_lite_persistence.py: disposable real bare Git and competing clone advance main in pre-push hook; synthetic deterministic transport demonstrates recomputation, preservation of concurrently accepted state, no duplicate acceptance, no-op report preservation, three-conflict bounded failure, pending result preservation, non-conflict error fails without retry. Actual semantic identity/ordering/sibling rejection remain covered by unchanged test_deep_lite.py. Existing validate-deep-lite.yml runs both.
- Canonical manifest binding intentionally unchanged: a genuinely superseded batch must still fail closed. No reclassification of stale evidence as accepted.
- No production receipt claimed from fixture or PR CI. Exact HEAD CI and ordinary post-merge GitHub trigger readback remain Director acceptance/runtime evidence. No independent QA required.

## Durable route
Existing ingest-deep-lite workflow and existing upstream source publishers invoke scripts/persist_deep_lite.sh under the same canonical writer group. This report is the bounded incident/recovery route; no additional retry daemon or semantic worker. No live rerun, no self-merge.

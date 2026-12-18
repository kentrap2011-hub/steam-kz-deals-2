# Steam discovery sort count reliability — worker report

Task: `WORKER_TASK_STEAM_DISCOVERY_SORT_COUNT_RELIABILITY_20261218_01.md`; registration #996 exact HEAD `fb63928c9ff7b5a70a8a9a2eea98c905d452b16a` open at start. Base `main` `5e824be433ecb7361672893eef362ccd6ab599ce`.

## Evidence and diagnosis

Run [50146815616](https://github.com/kentrap2011-hub/steam-kz-deals-2/actions/runs/50146815616), collect job 154633580570, failed at 2026-12-17 20:10:57 UTC, during source validation, after two Steam Search requests, with capped Price_DESC 71885 and Name_ASC 71857. The code only permitted its existing bounded rechecks when the absolute initial difference was at most 2; 28 bypassed all rechecks and the uncapped control, so collection stopped before traversal. The log does not establish why Steam returned different totals or whether the mismatch would converge.

## Source change and guarantees

Remove only the magnitude gate on entering the existing two recheck pairs. Every unequal initial pair now has the same bounded opportunity to converge; success still requires both new pairs to match exactly and have the same total, all sampled capped prices at or below 4500 KZT, valid totals and binding, and an uncapped control exceeding every observed capped total with an over-cap row. Deadlines, request bounds, traversal/completeness checks and fail-closed behavior remain. Persistent sort conflict, changing equal pairs, unsafe rows, invalid evidence and control failure do not pass. This does not prove a changing Steam catalogue is a transactional snapshot, nor that the incident would converge. GitHub retains source collection and completeness ownership; this is a bounded change to an existing admission proof, no new queue, stage, scheduler or production retry.

## Verification

Offline `test_steam_discovery_scope_reduction.py` 20/20 PASS including incident 71885/71857 followed by exact convergence, persistent mismatch and unstable equal pairs; existing malformed total, over-cap, ignored filter, wrong binding and deadline cases PASS. `test_steam_traversal_recovery.py`, `test_steam_partial_publish.py` 7/7 and `validate_mailing_policy.py` (103 invariants) PASS. Exact source PR HEAD CI and live post-merge collection remain pending; offline tests do not establish live recovery.

## Recovery and scope

At base main manifest `updated_at_utc=2026-12-16T20:13:56.571399+00:00`, complete; failed run did not reach commit. Existing `.github/workflows/steam-collector.yml` accepts main `workflow_dispatch`; daily admission rejects already recorded current-day collection, and external cron normally sends a dispatch at 00:10 Samara. `config/daily_execution_contract.json` explicitly says no automatic retry authorized after failure. Manual dispatch/rerun was not authorized by this task and was not performed. Verify current manifest and workflow state afresh before any separately authorized recovery; success is not guaranteed. No visual, ranking, schedule, permissions, production artifacts or self-merge changes. Director to review registration status and exact source HEAD CI before acceptance; actual normal collection required for live validation.

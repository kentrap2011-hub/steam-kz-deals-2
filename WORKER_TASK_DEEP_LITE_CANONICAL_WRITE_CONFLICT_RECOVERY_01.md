# WORKER TASK — Deep Lite: reliable GitHub canonical queue and result persistence

Repository: `kentrap2011-hub/steam-kz-deals-2`
Source of truth: `main`
Task ID: `deep-lite-canonical-write-conflict-recovery-01`
Executor: **NEW physical CHAT 6**
Authorization: 2026-12-02 owner command «Отправь чат устранять и проверь создание» after first active Deep Lite run failed to publish its prepared work. Bounded source repair and ordinary Director acceptance authorized. No new semantic task, automated ChatGPT schedule or changes to Dossier transport.

## START and verified incident
Read current CHAT_PROTOCOL.md, CHAT_CONTEXT.md, applicable PROJECT_ROUTES.md, config/execution_ownership_contract.json and Deep Lite contracts. Work only in this repository. Read relevant existing implementation; no broad audit.

- Deep Lite PR #552 is merged. Active contract `production_active`, `active=true`, exclusively explicit user-launched manual semantics.
- First GitHub [run 46904581745](https://github.com/kentrap2011-hub/steam-kz-deals-2/actions/runs/46904581745), job 143543519598, attempt 1: the GitHub producer successfully built **91 prepared, 0 blocked** and empty intake report, created local commit bd11339c5, then `git push origin HEAD:refs/heads/main` failed non-fast-forward (another process moved main between checkout and push). This left the work file absent (404).
- Director reran the failed job once. Attempt 2 completed **success** 2026-12-02 14:52:03 UTC; verified current main work file contains 91 games, 0 blocked, manual_manifest_id `25634f840f5a42e9672fd6a6a93303d85b91b1f7febfe0712df86c72841489bf`. The current queue exists and is usable. Do not clear it or repeat the already successful recovery.
- `.github/workflows/ingest-deep-lite.yml` has the shared canonical writer group but lacks `queue: max` introduced in PR #548 for other writers, and uses a single non-force push without recomputation/retry. These are specific actionable issues, not grounds for rewriting the system.

## Objective
Fix the evidenced publishing conflict and prevent equivalent conflicts when publishing live Deep Lite results, without increasing the semantic worker's burden.

1. Make minimal changes to the existing GitHub-owned Deep Lite producer/writer. Align shared writer concurrency with the existing bounded FIFO `queue: max` policy. On non-fast-forward, fetch newest main, rebuild exact current work, re-evaluate actual still-valid pending submissions against current accepted state and input bindings, and retry a bounded number of times (prefer established 3-attempt policy). Never force push, blindly rebase a stale result, reset/drop newer canonical data, or invent receipt/acceptance.
2. Keep normal generation of prepared queue, acceptance, quarantine, and ordering exclusively GitHub-owned. Preserve current valid queue/results, existing Dossier/manual policy, profile/accepted-Dossier binding, sibling failure isolation, immutable semantics, deduplication and truthful rejection. Do not require analyst to repeat work, re-read main during its frozen semantic run, perform hashes, validate own results, or perform a separate semantic pass.
3. Check only directly applicable producer wakeups: after canonical Dossier/Deep source changes made by GitHub-token writers, ensure existing deterministic mechanism can refresh Deep Lite work without a human rerun or lost event. If actual trigger delivery is broken, narrowly fix the existing route using already established GitHub-owned mechanism; no new scheduler/second queue/independent retry daemon. Do not alter unrelated Dossier semantic workflow or other parallel tasks.
4. Add focused regression demonstrating one concurrent main move between build and push, successful safe recomputation/persistence, no loss/duplicate acceptance, and bounded failure. Use disposable Git/synthetic fixtures, not production edits. Include existing mandatory exact-HEAD CI. Avoid new independent QA chat, broad audit, unnecessary architecture changes.
5. Produce one source PR and concise report `reviews/worker_reports/deep-lite-canonical-write-conflict-recovery-01.md`. Do not self-merge. Director accepts exact HEAD when mandatory CI and bounded scope pass under existing owner authorization. Verify current real queue remains available after ordinary GitHub triggers; no additional forced run of a healthy queue. If blocked by actual workflow/permissions, identify concrete blocker. Keep manual launch and Dossier V3 unchanged.

Final status: READY_DIRECTOR_MERGE / BLOCKED_WITH_EVIDENCE. Include precise cause, changed files, focused regression, PR HEAD/CI, current queue availability, and distinguish actual live receipts from synthetic tests.

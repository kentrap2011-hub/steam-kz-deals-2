# WORKER_TASK_DOSSIER_V3_R06_STANDING_MANUAL_LAUNCH_PERMISSION_IMPLEMENT_01.md

Repository: kentrap2011-hub/steam-kz-deals-2
Base branch / source of truth: main
Task ID: dossier-v3-r06-standing-manual-launch-permission-implement-01
Mode: IMPLEMENT — narrowly align GitHub contracts and canonical launcher, no semantic research
Worker: NEW PHYSICAL CHAT 2 (separate from the previously issued NEW CHAT 1 manual-research launcher)
Authorization: owner on 2026-12-01 explicitly requested "Пропиши что ручной запуск разрешен всегда" after the completed 40-game manual R06 trial. This grants **standing permission for owner-initiated manual launches**, not automatic or background execution. No new independent QA by default.

## START and preflight
1. Read the full current `CHAT_PROTOCOL.md`, `CHAT_CONTEXT.md`, this entire task and relevant architecture preflight. Use **only** this repository. If the GitHub tool opens another repo, stop and correct target. Read minimal `PROJECT_ROUTES.md` and canonical `config/execution_ownership_contract.json`, `config/dossier_v3_canonical_contract.json`, `config/dossier_v3_manual_40_trial_prompt.md`, `config/dossier_v3_scheduled_worker_prompt.md`. This is a developer IMPLEMENT session, not a Dossier semantic worker.
2. Before editing identify GitHub-owned scope/order/validation/persistence/retry and current source of one-off limitation; preserve GitHub as control plane. If a necessary new architecture/permission change is outside the owner-approved standing manual authority, stop and report.

## Bounded implementation
3. Make the smallest consistent **canonical** change so the owner can launch Dossier V3 R06 **manually whenever desired by explicitly posting the canonical launcher in a new ChatGPT chat**, without a new one-time GitHub grant, director registration or special trial activation on each subsequent manual run. The standing authorization must be **merged in main and then checked fresh at each launch**, not inferred from old conversation history. The start of a new manual chat remains a distinct explicit human action; no autonomous continuation.
4. Align `config/execution_ownership_contract.json` and the existing manual launcher (rename/generalize it only if all references are updated). Remove wording/guards that make the 2026-12-01 forty-game run a **single non-repeatable trial**. Preserve all Dossier V3 canonical 18-field/fresh-source/sequential research, exact current GitHub manifest ordering, accepted-item skips, no reuse of prior Dossier conclusions, create-only one-game-at-a-time transport, and fail-closed conditions. Do not write old results, change eligibility or pick AppIDs.
5. The tested 40-game value may remain a **maximum of 40 NEW successful submissions for a single manual invocation**, while clearly NOT a permanent daily/project quota, backlog cutoff or automatic producer. Starting another manual run only on a fresh owner action must be allowed and previously accepted games skipped. Do not silently introduce a larger cap or stateful quota.
6. Maintain automatic ChatGPT Scheduled Task **disabled**; do not activate or configure the Scheduled Task and do not repurpose the existing `scheduled_worker_enabled` GitHub ingest compatibility flag as evidence that the actual external schedule is on. No new schedules, background jobs, second writer/queue/retry or GitHub worker dispatch. No GitHub source intake/Deep/store code changes unless a specific verifiable contract inconsistency makes it unavoidable and owner scope permits it.
7. Revise any narrowly necessary canonical instruction references and add/adapt focused test(s) of standing/manual vs scheduled boundaries, repeated independent user launches, no self-authorization by ordinary chat, and clean stop after each manual invocation. Do not weaken existing permission/readiness gates. Update relevant project decision rationale if useful, avoid unrelated governance changes.

## Acceptance and delivery
- Implement via ONE scoped source PR, run existing mandatory exact-HEAD CI and focused validation; provide actual results, not inferred green.
- Do NOT perform any real game research, create 18-field game JSON, start semantic/manual worker, change backlog/queue/manifest, call Scheduled Tasks, enable automatic Dossier, or merge the source PR yourself.
- The owner has authorized this bounded change; the Director will examine the exact source PR/scope/CI and accept it under the normal Director MERGE gates without a duplicate consent request if unchanged.
- Report: `reviews/worker_reports/dossier-v3-r06-standing-manual-launch-permission-implement-01.md` on your PR branch.
- Final status: `complete_ready_for_director_merge`, `needs_user_decision`, or `blocked`; give exact PR, HEAD, validations and one next action.

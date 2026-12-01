# WORKER_TASK_DOSSIER_V3_R06_MANUAL_40_NEW_GAMES_TRIAL_01.md

Repository: kentrap2011-hub/steam-kz-deals-2
Source of truth / base branch: main
Task ID: dossier-v3-r06-manual-40-new-games-trial-01
Mode: ONE owner-launched MANUAL semantic researcher, not auto/scheduled, coding, QA or report-only role
Worker slot: NEW PHYSICAL CHAT 1
Owner authority: 2026-12-01 explicitly requested manual-only R06, after quality check 20 and then attempt up to 40 new games; QA report-only PR #534 was independently completed and accepted in main; one-shot execution permission and prompt from PR #535 already accepted in main.

## Exact required instructions

1. First read and obey full current `CHAT_PROTOCOL.md` and `CHAT_CONTEXT.md`, run START gate. This is a **new owner-launched semantic data-plane chat** with explicit one-shot permission, not an ordinary coding/operator chat.
2. **Fully read `config/dossier_v3_manual_40_trial_prompt.md` from fresh main and execute it as the sole actual manual research runtime rule.** Read current `config/execution_ownership_contract.json` (requires `explicit_manual_semantic_worker_chats.dossier_v3_manual_40_trial.allowed=true`), `config/dossier_v3_canonical_contract.json` (required activation flags true), `config/dossier_v3_table.schema.json`, and the entire `config/dossier_v3_scheduled_worker_prompt.md` only insofar as the manual prompt incorporates its research/transport constraints. A mention of scheduled worker in GitHub contract is a legacy ingest gate, NOT permission to enable automatic ChatGPT.
3. Research real GitHub-issued pending games **strictly in the current main manifest order**. Existing canonical accepted candidate/receipt items are automatically skipped; do not hardcode a 20-item exclusion and don't independently invent AppIDs. For each new game independently consult actual external sources; synthesize neutral gameplay, editions, strengths/weaknesses, differences in player experience and paid/free content. **Dossier collects information, not proves every statement**; no mandatory source quota, proof ledger, game-installation or server test.
4. Save **one complete 18-field JSON immediately** after each game's research via connected GitHub `create_file` exact main canonical `data/ai_inbox/dossier_v3/App_<appid>--<snapshot>.json` create-only path. Do not write to cache/receipts/Deep or other repo; GitHub workflow owns acceptance. Continue sequentially until **at most 40 NEW successful create_file submissions in this one user-launched invocation**, or the actual manifest/external-tool/runtime halt. This is a one-off experiment ceiling, **NOT** a permanent number for later launches. If only fewer are completed, give genuine count and observed cause without invented budget.
5. Never read old dossiers, quality audit #534, old chat outputs, previous R06 Research or source PRs as semantic evidence. Never re-research already accepted games or skip unaccepted candidate conflict. Do not create PR, alter code, task/contract, schedule, queue, production flags or permissions. Do NOT re-enable the disabled automatic `Taste Steam Review Dossier` task.
6. Final response should state `new_successful_candidate_submissions:N/40`, ordered AppIDs and paths actually created, last successful commit/write, exact stop reason, `scheduler_action:none`. The user will later request a **separate independent content quality comparison** of the new series; the research chat must not self-certify its quality.

**STOP** for actual missing tool, disallowed ownership contract, stale manifest, candidate collision, or after the 40th success. Do not claim downstream Deep acceptance merely from candidate creation.

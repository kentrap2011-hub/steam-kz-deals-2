# WORKER_TASK_DOSSIER_V3_SIX_GAME_RESEARCH_SANDBOX_01.md

Repository: kentrap2011-hub/steam-kz-deals-2
Base branch / source of truth: main
Task ID: dossier-v3-six-game-research-sandbox-01
Mode: READ-ONLY / RECON, bounded isolated semantic research sample with create-only sandbox results
Worker slot: НОВЫЙ ЧАТ 1
Authorization: User on 2026-11-30 explicitly said launch V3 immediately and see what happens, without another quality audit or code review. This authorizes ONLY this isolated exact-six research exercise, NOT PR #512/#513 merge, canonical ingestion, production, Deep or recurring execution.

## Purpose
ACTUALLY RUN the research component of Dossier V3 immediately against the exact six comparison games and collect the resulting **six comprehensive 18-field tables**. This is NOT a specification, another technical design review, an independent QA or a repeat of old Dossier. Preserve research depth and game-specific nuances; user does not want another preparatory verification loop.

## One-stage semantic prompt and exact fixed input
- First read CHAT_PROTOCOL.md, perform START, read CHAT_CONTEXT.md and this task completely.
- Use only the human semantic instructions from `docs/dossier_v3_research_prompt_proposal.md` and the 18-field meaning from `docs/dossier_v3_spec_proposal.md` on current main. These are approved design, not active production.
- Exact six target AppIDs and titles, in this order; do not add, remove, reorder, change edition or choose live production queue:
  1. `1000010` — `Crown Trick`
  2. `102600` — `Orcs Must Die!` (first game)
  3. `1029690` — `Sniper Elite 5`
  4. `49520` — `Borderlands 2` (base game)
  5. `499180` — `Braid, Anniversary Edition` (not original)
  6. `501590` — `Bulletstorm: Full Clip Edition` (not original)
- Research each title FRESH from current public game information, reviews and discussions, independently of prior old6 and Lean reports. Do not use prior sample outputs as research shortcuts. Search materially different routes for substantive mechanics/strengths/weaknesses/progression/difficulty/modes/edition/bugs/localization and opposing views. Fill all applicable 18 keys with detailed Deep-useful specifics. No quotas, source/mention counts, per-review IDs, review ledgers, forced length limits, strict V2 validation, second Assembly, personal ratings or purchase advice.
- Source links are optional and used only when helpful to materially disputed content; state unresolved uncertainty honestly. No invented facts. The exact target AppID+edition must be maintained; no user Taste/purchase data.
- For each complete game, save **ONE human-readable JSON table record** under `reviews/dossier_v3_pilot_20261130/App_<appid>.json` in a dedicated isolated experiment branch; use create-only writes, never canonical `data/ai_inbox` or `data/cache`. Publish one draft PR for the completed research records. Keep GitHub operations only to minimal save/PR; do not run validators/QA/CI manually, no proof-counting or technical source ledgers. The actual research is the main work.
- Finally write a **short** report `reviews/worker_reports/dossier-v3-six-game-research-sandbox-01.md` with done vs partial, exact PR/file refs, relevant experiential observations about whether V3 required technical overhead, unresolved material game info and **actual measured** timestamps only if verifiably measured. Do not claim full pipeline speed from Git commits.
- Display concise results in final ChatGPT reply and exact PR link. After completion STOP. Do not start implementation or another assignment.

## Scope and guardrails
- Fixed six are an isolated content-quality SAMPLE, not GitHub-prepared production queue, a recurring manual backlog executor or a canonical semantic runtime. No special Dossier V1 marker or V2 schema is applied to this research-only evaluation.
- Do NOT enable or invoke V3 ingestion, workflow, Deep or production; do not merge #512/#513, do not switch feature flags; do not move sandbox results into canonical storage.
- Do NOT modify program code, prompts, schemas, workflows, source contracts, execution ownership, old Dossier, Lean, Deep, CURRENT_TASK.md, Board or registry. All artifacts in one draft PR: six research tables if completed plus report, nothing else. No independent audit or test-run work to be invented. No source PR merge.
- Only repo `kentrap2011-hub/steam-kz-deals-2` may be read/written; if connector opens different repo, stop and retarget.
- On time/context limit, save completed game tables, mark incomplete games clearly in report, and stop without fabricating remaining entries.

## Expected finish
A real independent V3 research result, ideally six completed per-game tables, one sandbox draft PR and compact report. Do not represent a stored sample as canonical V3 acceptance or an active Deep workflow. Director will inspect completed research and propose one product decision, not an endless QA loop.

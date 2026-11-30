# WORKER_TASK_DOSSIER_V3_OLD_ONEPASS_SPEC_01.md

Repository: kentrap2011-hub/steam-kz-deals-2
Base branch / source of truth: main
Task ID: dossier-v3-old-onepass-spec-01
Mode: READ-ONLY / RECON (write only inert design proposal files and report)
Worker slot: НОВЫЙ ЧАТ 1
User authorization: confirmed in Director chat, 2026-11-30, for preparing an isolated Dossier V3 design/specification only.

## Purpose
Design Dossier V3 based on the stronger *old single-stage research Dossier*, not Lean. Maximize collection of substantive, balanced, neutral game information usable by downstream Deep analysis and remove the burden of proof/accounting/serialization/technical GitHub administration from the semantic researcher. Simplify the *researcher's task*, not the coverage of gameplay or critical findings.

## Background / exact entry points
- Read CHAT_PROTOCOL.md, DIRECTOR_PROTOCOL.md only if required by chat role, CHAT_CONTEXT.md, and relevant PROJECT_ROUTES.md.
- Use `config/taste_steam_review_dossier_worker_prompt.md` as the positive content-research baseline, separating semantic best practices from old heavy provenance fields, schema, receipts, strict validation.
- Read the concise comparison in PR #507 and technical findings in report-only PR #508 `reviews/worker_reports/dossier-lean-six-quality-loss-technical-root-cause-20261130.md`. This open PR may not be merged; cite the exact PR version if used.
- Compare only necessary Deep input expectations/contracts, without Deep modification.

## Required outputs: only three new inert documents in one draft PR
1. `docs/dossier_v3_spec_proposal.md`: standalone complete proposed structured table/schema (human-readable and optionally a simple illustrative JSON example), exact column meanings, Deep-relevance rationale, identity safeguards, report of minimal compatibility and GitHub-owned persistence design. No counted sources, mentions, per-review IDs, review ledgers, citation quotas, 12-category bookkeeping, forced 1200-character cap or token-limited content summaries. The design may retain optional concise source links to aid Deep and avoid inventions, but not a proof-counting task for researcher.
2. `docs/dossier_v3_research_prompt_proposal.md`: full draft one-stage researcher prompt: research thoroughly across materially different useful routes, preserve independent positive/negative feedback, specific mechanics, progression, replay, difficulty, edition specificity, changes in bugs over time, nuanced/contradictory views; stop when further searches cease adding genuinely new Deep-useful information, not after checking a quota. No taste/personal purchase verdict, scoring, or Deep work. Clearly distinguish facts, player opinions and uncertainty; never invent. No GitHub/provenance validation duties in the researcher prompt, only fill one table.
3. `reviews/worker_reports/dossier-v3-old-onepass-spec-01.md`: compact director-ready findings, changes, bounded verification, unresolved decisions, one next step, PR/commit refs.

## Expected table content (refine to only truly Deep-useful fields)
title, Steam appid, release year, edition/version and distinction from base/DLC, short game concept, gameplay/mechanics, positives, negatives, progression/upgrades, difficulty/accessibility, game modes/coop, content length/variety/replayability, technical/localization or dated issues when relevant, conflicting opinions, unclassified material Deep-useful nuances. Preserve game-specific details and balance, avoid boilerplate. Do not prescribe minimum number of positives/negatives if unavailable. Unlimited meaningful detail per field.

## Transport architecture proposal (DESIGN ONLY)
- Worker returns a single structured payload per game; GitHub owns assignment, file creation/persistence, optional structural validation, versioning and downstream feed.
- No worker-side PRs, per-source proof, mention totals, receipt creation, strict source logs, manual follow-up approval loops or multi-stage Assembly. Keep technical integrity minimal: correct game/AppID/version and readable fields. Describe failure handling without enabling recurring retry/scheduler or transferring GitHub control-plane responsibility to chat.
- Explicitly compare against the six-game OLD vs Lean quality evidence, explain how V3 preserves OLD richness while reducing overhead, and propose *future* same-six-game qualitative Deep usefulness plus end-to-end timing test with no execution now.

## Scope / prohibitions
- Do not modify the existing old Dossier, Lean, Deep, canonical production/automation, schemas, validators, queue, scheduling, retries or execution ownership.
- Do not run game research, semantic one-shot, original18/fresh6 reruns, GitHub production, Deep or live experiments.
- No change to source code, workflows or operating contracts, and no new scheduled tasks.
- Write only the two inert documentation proposals and one report in a separate draft PR. No changes to CURRENT_TASK.md, Board or director registry from this worker.
- Restrict all searches, reads and writes to this repo. Do not open or modify other repositories; if a connector defaults elsewhere, stop and retarget explicitly.

## Acceptance checks
- Both draft documents and report exist in one draft PR, with exact file refs.
- Proposed researcher work is genuinely one-stage and focused on research, rich enough for Deep; all technical obligations delegated to GitHub design, without pretending no structural persistence requirement exists.
- Distinguish the prior 5 OLD_BETTER / 1 EQUIVALENT quality evidence from unknown complete elapsed-time comparison.
- Worker self-reviews files for contradictions, preserves old/Lean runtime unchanged and reports no semantic or production execution.
- Finish with status complete / blocked / needs_user_decision. Do not merge your draft PR.

## Following step
Director reviews proposal with user; only after separate authorization proceed to implementation / isolated trial.

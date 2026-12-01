# WORKER_TASK_DOSSIER_V3_R06_MANUAL20_QUALITY_AUDIT_40_TRIAL_DECISION_01.md

Repository: kentrap2011-hub/steam-kz-deals-2
Source of truth: main
Task ID: dossier-v3-r06-manual20-quality-audit-40-trial-decision-01
Mode: independent **game-research QUALITY AUDIT and decision evidence**, not a new game research run, a security QA, or source implementation
Worker slot: NEW CHAT 1
Owner authorization: 2026-12-01 — "Доссир уже разобрал 20 нужно проанализировать и если качество хорошее попробовать разобрать 40 и посмотреть качество. Авто доссир опять не смог поэтому отменяем авто доссир, буду запускать его только вручную." Explicit director role correction: "Ты директор ты ставишь задачи а не сам анализируешь".

## Objective

Perform an **independent, substantive evidence-based quality audit of the 20 already accepted** manual Dossier V3 R06 results, to determine whether it is justified to try a **one-off owner-launched manual 40-game** trial. Do NOT equate successful GitHub acceptance, 18 fields, word count or citations in JSON with factual truth. Quality is primary, throughput is secondary.

Director overstepped by attempting analysis itself and generating draft policy/report PR #532; **that PR has been closed without merge**, its report is not an authoritative audit and must not be used as evidence. Earlier arbitrary 10-game cap PR #531 was also closed without merge, user did not approve any permanent numeric cap. Do not copy previous reports, earlier V1/V2/Lean conclusions or director's guesses as quality evidence.

## Entry and scope

First fully read `CHAT_PROTOCOL.md` and execute START gate, read this complete task, relevant `PROJECT_ROUTES.md`, `config/dossier_v3_canonical_contract.json` and schema `config/dossier_v3_table.schema.json` from **fresh main**. Work only in `kentrap2011-hub/steam-kz-deals-2`; if tool defaults to another repository stop and retarget. No source modification, no scheduler updates, no new Dossier run, no new game JSON, no PR merge, no Deep semantic run.

The already accepted first 20 R06 results are in `data/ai_inbox/dossier_v3/`; exact snapshot `3e65cb431e6708ea8112fe4946254e7387bc552063c3bddb47ebad4613dcd96a`. Consecutive AppIDs in current manifest positions 1–20:
`1012880,10150,1041920,1042490,1042550,10500,1057090,1067540,10680,1069160,1069740,1070330,1076200,1084640,108800,1088790,1088850,1089980,1097840,1102130`.
Use fresh main and real exact receipt `data/control/dossier_v3/accepted/App_<appid>--<snapshot>.json` / store, not merely a model claim. Do not modify accepted files.

**Auto mode:** the single ChatGPT `Taste Steam Review Dossier` scheduled task `6ab3fff7016881919ac6475022e31b5e` is actually **disabled**; owner insists manual-only henceforth. Do not re-enable, edit or spawn a scheduler. The GitHub V3 ingestion and Deep interface must stay available for owner-launched manual candidates. Legacy contract flag `activation.scheduled_worker_enabled=true` is currently an ingest gate even while actual ChatGPT scheduled task is paused; don't flip it independently and break manual writes.

## Meaningful independent review method

1. **Structural pass all 20:** check each has exact 18 required fields, correct AppID/title, distinct edition/year representation, meaningful mechanics/progression/strengths/weaknesses/limitations/conflicting views, sensible Russian text and source links. Note padding, factual contradictions, inappropriate certainty, broken/irrelevant links and invented-sounding claims. Record per-game pass/warn/fail; all 20 must be inspected at least for material content, not only lengths.
2. **External fact checks**: independently fetch current *official Steam/creator/patch/edition/DLC* sources and credible professional/player evidence. Test **at least two material, high-risk concrete facts for each of the 20** (40+ crosschecks) when sources exist, emphasizing paid-vs-free features, original-vs-edition year, multiplayer modes, present localization/technical claims, and patch/early-access or availability status. Do not rely solely on links provided by the candidate; seek independent corroboration. For at least six diverse games distributed across start, middle and end, do a deeper check of claims about gameplay, pros, cons and divergent reviews. Distinguish demonstrable error from unverifiable or merely dated source; no forced false positives.
3. **Batch drift:** compare first/middle/last games for specificity, source fidelity, unsupported assertions and substantive depth; inspect real source claim accuracy rather than pronounce quality based on file size. Compare timestamps of 20 actual main GitHub writes to estimate cadence, but don't equate commit spacing with standalone research time.
4. **Outcome:** give `QUALITY_PASS_FOR_ONE_OFF_40_TRIAL` or `QUALITY_NEEDS_REPAIR` / `BLOCKED_EVIDENCE`, with explicit material findings and citations or exact URLs, severity and whether errors accumulate in the last games. A PASS only authorizes Director to propose the next owner-launched trial, NOT a permanent 40 cap. If meaningful high-severity fact mistakes found, recommend targeted quality corrections rather than launching 40 to amplify errors.
5. **No 40-game run in this audit chat.** Owner will run it in a *separate new* ChatGPT conversation if/when Director accepts PASS. The future trial should use **up to 40 NEW finished and immediately submitted full 18-field JSONs**, from the next GitHub-issued pending item, no older games re-research, no shortcuts, no change to global daily work order. Later another quality review will compare 20 baseline vs first/middle/last of trial; do not write an unconditional global numeric limit.
6. **Manual-only runtime docs**: since this task is a REPORT-ONLY audit, mention precise existing old scheduled wording needing change and propose a narrow separate implementation task for Director if necessary. Do not independently edit runtime config or enable scheduled sender. Note the canceled/closed unauthorized PRs #531 and #532.

## Deliverable

Create **one isolated draft REPORT-ONLY PR** that changes exactly `reviews/worker_reports/dossier-v3-r06-manual20-quality-audit-40-trial-decision-01.md`. Include source snapshot/20 AppIDs, verified GitHub acceptance status, compact per-game quality table, concrete external independently checked facts with URLs/date, observed errors/uncertainties, batch drift, quality verdict, and **one concise Director next action**. Report the PR number and current head SHA. Avoid another broad governance QA, code edits, automatic Dossier run, or empty status-only conclusion.

**Stop after report**. Director makes the pass/fail decision and assigns a separate one-off 40-game manual run if warranted.

# WORKER_TASK_SITE_NOV23_STALE_PREAI_PUBLICATION_REPAIR_01.md

Repository: kentrap2011-hub/steam-kz-deals-2
Base branch / source of truth: main
Task ID: site-nov23-stale-preai-publication-repair-01
Assigned worker: NEW PHYSICAL CHAT 2
Mode: authorized bounded RECON → IMPLEMENT → offline/PR-only validation; NO direct production execution
User authority: 2026-12-01 explicitly approved Director proposal to diagnose and narrowly fix why the Steam KZ discounts website has not refreshed its main paid-games catalog since 2026-11-23, then assess real publication.

## Mandatory START, target, limits

1. Read full latest `CHAT_PROTOCOL.md`, `CHAT_CONTEXT.md`, this entire task from `main`, and the relevant `PROJECT_ROUTES.md`. Only work in `kentrap2011-hub/steam-kz-deals-2`; if GitHub/tool defaults to another repository, stop and target this exact repo. Respect context budget, do not inspect unrelated systems, no broad dig through long historic tasks.
2. Before touching any production pipeline logic, read the current `config/daily_execution_contract.json` and `config/execution_ownership_contract.json`; explicitly confirm who owns collector→feed→pre-AI→visual→deploy, the strict freshness and fail-closed gates, and that this change does not invent a second queue/scheduler/retry or transfer control away from GitHub.
3. Main observed symptom: canonical `data/production/visual/current.json` and `data/production/site/current_status.json` still have paid catalog/status generated on 2026-11-23; later 2026-11-27 and 2026-12-01 visual commits were *giveaway-only* refreshes, not paid fresh-day publication. Do NOT equate successful workflow result with actual fresh paid-game catalog.

## Addressed evidence and investigation

- Scheduled `Steam KZ production shortlist` continued daily, e.g. 2026-12-01 GitHub Actions run `46615561633` succeeded.
- `Build pre-AI deterministic payload` has failed daily since at least 2026-11-24, e.g. `45329095858` (Nov 24), `46338341201` (Nov 30), `46616630169` (Dec 1). In Dec 1 job `142535316035`, the failure step was `Build purchase-family graph`: `Pre-AI family grouping differs from comparable validated control families`. Pinpoint the exact input/family identity mismatch, whether stale control families, schema drift, nested paid DLC, expected eligibility, or actual bug, using **concrete manifest/commit/log evidence**. Do not paper over the guard without cause.
- `Build compact feed ingest validation` also failed on Nov 27–30, e.g. run `46338341179` returned `Canonical feed QA failed: ['manifest_needs_tuning', 'source_needs_tuning']`. Determine if this is independent, a precursor, or a downstream manifestation. Diagnose rather than assume it is the same defect.
- `Build daily visual payload` 2026-12-01 run `46634174387` was marked `success` but full `build` was `skipped`; do not accept it as fresh paid publication. Review why fail-closed preserved stale paid state.
- One `Deploy visual mailing` run `46634330507` failed at `Deploy to GitHub Pages` with `No artifacts named "github-pages" were found` after upload step; earlier same-day deploy runs succeeded. Classify as **separate** potential infrastructure/transient issue unless causal evidence says otherwise. Do not conflate this with paid data freshness.
- Account for `data/production/site/current_status.json` source binding becoming stale (site-status generation/validation), but do not modify integrity guard or publish unbound status to mimic successful refresh.

## Bounded implementation

4. Reproduce the primary current failure **offline/PR-only** with actual available saved fixture/snapshot inputs or replayable Git evidence. Identify first failing producer and its concrete mismatch. Implement the **smallest well-supported source/config fix** (in a separate worker implementation branch and source PR) that restores correct paid-catalog processing, preserving Steam KZ regional price gates, exact identity/family rules, original freshness, complete-scope, purchase-only DLC, strict accepted sources, semantic ownership and downstream publishing invariants.
5. Where justified by a single verified root-cause, add a focused regression reproducing old fail and passing new behavior plus negative fail-closed test for invalid families/stale inputs. Retain existing tests. The relevant `scripts/build_pre_ai_family_graph.py`, feed validation and their actual producers must be checked, not bypassed. Don't alter real data to fake freshness; no hardcoded date, forced acceptance, skip guard, filler, fallback to invalid snapshots, manual overwrites of canonical data, or last-success copy as a fix.
6. If multiple independent root causes exist (e.g. compact-feed QA and pre-AI family graph), separate evidence and scope. Address only tightly coupled defects justified by the user's stated paid-publication recovery and supported by tests; report separately scoped further fixes if needed rather than making an unbounded pipeline redesign.
7. Test a dry/offline end-to-end chain on real/synthetic fixtures: fresh collector/feed input → family graph → pre-AI deterministic payload → eligible full daily visual build → deployable artifact/freshness receipt. Include negative evidence that an unverified input cannot be published; distinguish offline validation from actual live Pages publication.
8. No manual dispatch/rerun of `Steam KZ production shortlist`, `Build pre-AI deterministic payload`, `Build daily visual payload` or `Deploy visual mailing`, no live site deploy, no editing schedules/automations, no forcing ChatGPT semantic/Dossier/Taste, no mutation of live production snapshots/data or accepted receipts. **Real production verification must be deferred until Director checks the final merged fix and requests any separately needed live-production authorization.** Natural scheduled runs may be read-only inspected; don't claim successful live publication without an actual fresh main-cycle artifact and readable Pages proof. No source PR self-merge.

## Deliverables and quality gates

- One source PR with implementation and focused regression tests (if a safe fix is established); PR-only exact HEAD CI of all mandatory matching workflows. Report root-cause input evidence and the exact code guard that failed; no guesses.
- Report `reviews/worker_reports/site-nov23-stale-preai-publication-repair-01.md` on worker branch. Include observed last fresh PAID visual generation 2026-11-23, exact failing runs and first failure, what was changed and why correct, all offline/PR-only tests, bounded plan for main live paid publication verification, and any separate Pages infrastructure fault.
- Final status `COMPLETE_READY_FOR_DIRECTOR_MERGE`, `BLOCKED_WITH_EVIDENCE`, or `NEEDS_USER_SCOPE_DECISION`; state exact source PR and HEAD. If reproduction/root cause not proved, stop with diagnosis report instead of speculative source changes. The owner authorization grants this bounded bug fix and tests, **not an autonomous new production cycle**.

# Worker report — Dossier V3 one-pass isolated implementation

**Date:** 2026-11-30. **Repo:** kentrap2011-hub/steam-kz-deals-2. **Task:** owner requested "Делай реализацию" after completed design PR #511. **Worker:** same ЧАТ 1. **Status:** IMPLEMENTED_INACTIVE_ISOLATED / OPERATIONAL_CUTOVER_NOT_DONE.

## What was implemented

1. **Unbounded table schema:** config/dossier_v3_table.schema.json, exact 18 columns from PR #511. No review count, source quota, 1200-character cap or semantic Assembly stage.
2. **Versioned inactive scope contract:** config/dossier_v3_isolated_contract.json, production_enabled=false, normal_deep_eligible=false, auto_ingest_enabled=false, manual_semantic_launch_enabled=false, no scheduled workers. Existing execution ownership left unchanged.
3. **Executable test fixture intake:** scripts/dossier_v3_isolated.py, a standalone stdlib-only CLI. It reads a GitHub-style exact-AppID/title/edition assignment and one researcher-like JSON record in an isolated disposable fixture, checks identity/years, persists accepted immutable copy plus exact digest receipt via create-only local operations, detects tampering/collisions, and can render a Deep-facing **preview**. The fixture identity_verified flag is intentionally NOT authenticated owner evidence.
4. **Deep-facing lossless preview:** retains every full table field including unknowns and sources; produces one indexed observation per substantive table category and one conflict entry, preserving negative and mixed candidate references. No invented per-review ledger, provenance binding, review count or conclusion that current Deep can ingest it. Source bytes and receipt digest remain bound to fixture.
5. **Offline regressions:** scripts/test_dossier_v3_isolated.py (14 tests after follow-up additions) plus PR-only .github/workflows/validate-dossier-v3-isolated.yml, read-only checkout and no production writes.
6. **Runbook:** docs/dossier_v3_isolated_implementation.md explains fixture, CLI, boundary and incomplete live integration.

## Why inactive instead of pretending direct Deep compatibility

architecture preflight against CHAT_CONTEXT.md, config/execution_ownership_contract.json and Deep V1/PPD-009/011:
- GitHub owns scope, exact identity/issuer, canonical writer, persistence, retry/completeness and Deep feed. Ordinary chat cannot be the automatic GitHub transport.
- Existing Deep scripts/progressive_pass2.py validates canonical Dossier schema and exact binding, and expects addressable negative/mixed observations/conflicts; an arbitrary V3 table cannot be relabeled as strict V2 or silently granted Deep authority.
- No current canonical contract permits V3 live intake or Deep cutover. The only new authority is the **inactive local fixture contract**. No new queue, scheduler, retry loop or recurring actor was created.

The user's current authorization was used for safe source implementation, **not** to run live six-game semantic research, enable scheduled production or bypass canonical Deep invariants.

## Regressions and results

- PR-only V3 workflow run [46388151386](https://github.com/kentrap2011-hub/steam-kz-deals-2/actions/runs/46388151386) completed SUCCESS for 14 tests on source commit 5f67f2330cd6b9bcc970283c4dc76ef9a2e6c587. One **earlier** test run [46388039149](https://github.com/kentrap2011-hub/steam-kz-deals-2/actions/runs/46388039149) failed solely because the test expected the word "unresolved", while the existing guard rejected a null year as mismatch. Changed validation order; added an input-mutation check and symlink-escape test. Exact final PR head CI must be checked separately after this report/doc delta.
- Specific checks: wrong AppID/title, wrong original vs edition year, unverified/unknown identity, bool-year, missing/extra table keys, source links absent, >1200-char negative and mechanics text preserved byte-for-byte, indexed negative/conflict evidence retained, replay blocked, corrupt receipt/assignment/accepted/incoming detected, output restricted outside repository/with marker, symlink escape blocked.
- Nothing has researched a real game; no benchmark, full end-to-end semantic clock or actual Deep scoring established.
- The other independent GitHub workflows may run as ordinary PR CI, but do not grant production activation or substantiate game truth.

## Limits / unresolved risks

**This is an isolated source prototype, not an operational V3 pipeline.** Missing:
- an actual authorized worker-response → GitHub ingestion transport with no manual admin burden on semantic researcher;
- authenticated owner/GitHub assignment/identity, immutable source/clock/expiry and version binding;
- genuinely canonically accepted V3 writer/receipt and complete Deep reader/negative attribution compatible with PPD-009 and PPD-011;
- independent technical QA and same-six semantic-quality + full-cycle timing trial (OLD vs Lean comparison 5 OLD_BETTER / 1 EQUIVALENT, full-cycle speed UNMEASURED).

These need a separately scoped and checked canonical contract/source implementation before activation. In particular, fixture digest is not Git provenance; no automated live transport exists simply because the local CLI works.

## Exact PRs

- Inert design draft [PR #511](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/511), source docs, not merged.
- Stacked inactive implementation draft [PR #512](https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/512), branch implement/dossier-v3-isolated-onepass-20261130-chat1, base proposal/dossier-v3-old-onepass-spec-20261130-chat1. No merge.
- Legacy OLD baseline config/taste_steam_review_dossier_worker_prompt.md and quality/RCA PR #507/#508 only consulted read-only; old strict writer, Lean, Deep, CURRENT_TASK, Board, owner registry, production remain unchanged.

## One bounded next step

After director/user reviews these stacked drafts: create a separate **GitHub-authenticated V3 transport + canonical Deep binding CONTRACT/TEST** with explicit activation safeguards and check it on an isolated same-six-game sample with a full end-to-end time measurement. Do not schedule or run production now.

**Final worker state:** isolated code and tests implemented; normal Deep/production **NOT READY**; PR not merged.

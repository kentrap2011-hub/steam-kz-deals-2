# CHАТ 2 — pre-ai-winter-timeout-20261222-01

**Status: blocked (exact frozen replay/profile and final CI pending); draft, not ready to merge.**

## Task / START
Owner-approved RECON + bounded IMPLEMENT, registration #998 open at exact `6018e2839074dd28f288ece0d706205ea0326480`. Main-only rules and source; task loaded from that exact pending registration per CHAT_PROTOCOL and DIRECTOR_PROTOCOL. Source branch based on main `8ad835cbbdb6b0462b8418a864c4e85bf85c7695`. Relevant CHAT_CONTEXT, PROJECT_ROUTES, execution ownership and daily contract checked. GitHub retains deterministic processing, scope, validation, order, completeness, persistence/retries; no recurring stage, new budget, network allowance, scheduler or production trigger. No shared handoff edits while registration pending. No overlap with CHАТ 1 feed quality.

## Verified facts
- Actual job `157101412473` (Actions job ID), 2026-12-21 UTC log: checked out `31407c19b8007532c1da60905c898ab35bfa6af6`. Commercial collection 20:46:42.731–20:50:16.534 (~213.8 s), PASS1 build 20:50:24.819–20:51:05.631 (~40.8 s), commercial persistence succeeded `eca227f288ddf57dea78decff720bb06a8106c99` 20:51:14. Dossier prepare ~6s; V3 manual projection 20:51:22.541–20:54:42.823 (~200.3 s), 4,954 required, 3,014 work. PASS2 started 20:54:44.434 and cancelled 20:56:21.649 (~97.2 s elapsed, not completed); subsequent atomic pre-AI publication skipped. Workflow 10-minute ceiling, cancellation compatible with job time; no independent initiator proof. Commercial prefix alone consumed ~5 minutes including checkout. Job 157078482931 is the upstream successful Steam collector (checkout `166c4bf07becdbc6fdeb75bbcc6394da1675061a`), reported needs_tuning; no quality change here.
- #967 earlier Deep Lite interruption fix concerns a different stage after atomic pre-AI persistence; not this incident. #985 measured repeated immutable V3 reads and implemented scoped reuse in `scripts/dossier_v3_canonical.py`; pre-AI manual projection and PASS2 work document do not establish that scope on main. Those exact three source blobs on frozen commercial commit match main: manual `9a3ef6282f3b487bd87b954120159f5e1a95eec9`, PASS2 `f66d9ae946d42c78bbe4d3e8173a61bc1693d135`, canonical `c9d58d60602b1511fa50a763baac8e213b7640b0`. Candidate repeated-work mechanism is plausible; current incident-specific profiling and magnitude not yet proven.
- Local full checkout access blocked: Git transport certificate/authentication errors; no local authenticated full Git history. Do not copy giant JSON or simulate real receipts. Use isolated PR CI against pinned committed input instead.

## Changes
Candidate only: apply existing `read_only_git_snapshot` to `build_projection` and `build_work_document`. Each still executes original validations, identity, eligibility, policies, clocks, and writes unchanged; no verdict cache; immutable proof reuse for one read-only projection with existing HEAD recheck. Separate diagnostic branch-only CI, real frozen commercial data at exact persisted SHA, fixed incident clock, original post-commercial steps through PASS2 in detached worktree, baseline original versus two-file scoped overlay, separate profiling jobs, full byte digests for four output documents, scope and source queue identity assertions. Git external transport disabled, no credentials/production writes. No change to collection, thresholds, runtime job timeout, schedules, queue, retry or visual scope.

## Validation / unresolved
Candidate source commits `b516162e326aa3f3b59d230935bfb3df642e45c7`, `efce099e6bf7d09619836180116d7fd0a5c9cbf8`; diagnostic commits `30d0cdf94b8dc43fe9611d5265417883822d9de8`, `1eb3a259228cb215f3308459f6cbed1b8d8f962c`. CI not yet verified. Frozen replay only reconstructs from durable commercial prefix; original cancelled job never committed final pre-AI. Expected 4,954 required and queue digest from actual log; failed identity means no comparable proof, not a bypass. No full commercial network replay or final production pin/dispatch. Need baseline/optimized real timing, profile counts, byte parity, regression jobs, adequate residual budget for remaining unchanged stages, exact final HEAD CI. No claim live recovered. Registration still pending at last verification.

**Recommended next step:** inspect exact draft HEAD Actions replay and relevant regressions; only after measured causal proof/parity and all acceptance gates complete, finalize source report for Director. If no headroom, isolate next proven hotspot inside scope; if external policy/budget change needed, needs_user_decision.

Efficiency / reusable lesson: reuse #985 immutable read scope before inventing new cache; use post-commercial persisted snapshot when original atomic pre-AI never committed.


## Exact implementation HEAD evidence — 2026-12-23
All eight workflows on `bea2b709143b644f88917006a72e3d1d6eee1303` succeeded (winter replay+parity 51256805164; V3 canonical 51256805031, Deep migration 51256805203, PASS2 core 51256805114, dispositions 51256805148, registry 51256805018, Deep Lite 51256805260, shortlist 51256805190). No source changes after tested candidate; subsequent commits extend diagnostic coverage and report only.

| Full frozen stage, same committed data and clock | Baseline seconds | Scoped seconds |
|---|---:|---:|
| Dossier V3 manual | 175.089 | 52.999 |
| Progressive PASS2 | 208.225 | 32.225 |
| Total | 383.314 | 85.224 |

Saved 298.090s (77.76%, 4.50x faster). Profiled run 470.507s→108.509s (separate instrumentation). Exact jobs baseline 158329124694, scoped 158329124580, baseline-profile 158329124264, scoped-profile 158329124841, parity 158333581830. All four outputs' entire byte hashes equal across all four modes. Original incident queue digest and 4954 required exact; manual counts 1555 fresh, 17 private reusable, 368 ordinary reusable, 3003 missing, 11 refresh (3014 work); PASS2 scope 2648 target, 955 queued, 1693 waiting. Exact original strict inspect_accepted counts 703 + 1034 unchanged; actual canonical _git calls 5915 + 8649 → 844 + 1174 (~86.1% lower); historical_assignment calls 131+191 unchanged, cumulative 241.515s → 15.296s. Git read reduction, not validation reduction, accounts for causal gain.

Actual cancelled job reached manual around 313s after start. Using same prefix and measured 85.224s for manual/PASS2 gives indicative ~400s to PASS2, ~200s remaining of 600s before remaining unchanged steps; no new live full-job timing guarantee. Initial profile is not a full network/atomic persistence or deployment proof.

Read-only exact frozen commercial snapshots UTC Dec19/20/21/22: `218d15e720590e2671711cab481369dd455ee024`, `166c4bf07becdbc6fdeb75bbcc6394da1675061a`, `eca227f288ddf57dea78decff720bb06a8106c99`, `ba657696bbf18bfe89538ca82b9376d9d3147651`. All payloads status degraded; all three relevant source blobs identical across dates. Extend PR-only same-input comparison to all four days (fixed per-day clocks shortly after persisted commit; 21 is the actual incident, other clocks are deliberate replay choices). No qualification of degradation or Steam quality rules. Source candidate unchanged. Final extended diagnostic exact HEAD CI and registration still pending. Status remains blocked for acceptance, not an observed regression.

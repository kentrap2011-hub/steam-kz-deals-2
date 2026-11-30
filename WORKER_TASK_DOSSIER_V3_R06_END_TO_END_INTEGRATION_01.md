# WORKER_TASK_DOSSIER_V3_R06_END_TO_END_INTEGRATION_01.md

Repository: kentrap2011-hub/steam-kz-deals-2
Base branch / source of truth: main
Task ID: dossier-v3-r06-end-to-end-integration-01
Mode: IMPLEMENT — finish existing inactive V3 integration and one isolated real end-to-end proof
Worker slot: НОВЫЙ ЧАТ 1
User authorization: confirmed in Director chat, 2026-11-30. Owner approved one bounded integration effort using existing PR #512/#513 and chosen R06, with one real end-to-end trial, but NOT permanent production activation or unattended scheduling.

## Objective — one complete task, not another design cycle
Finish the existing Dossier V3 one-stage research-to-GitHub-to-Deep-ready integration, based on the R06 process, without more OLD/Lean/R07/R08 comparative research, redesign or an endless QA loop. Preserve 18 rich neutral research fields and the R06 sequential analyze→immediately save per game behavior, with real per-game UTC timestamps when measuring a future run. Existing code/PRs must be the starting point; do not rebuild V3 from scratch.

## Grounded existing assets, in dependency order
- Accepted design in main: `docs/dossier_v3_spec_proposal.md` and `docs/dossier_v3_research_prompt_proposal.md` (merged PR #511).
- Existing source draft PR #512 `implement/dossier-v3-isolated-onepass-20261130-chat1`: 18-field parser/isolated intake + Deep preview.
- Existing stacked draft PR #513 `implement/dossier-v3-canonical-transport-deep-20261130-chat1`: GitHub-owned canonical table inbox/manifest/immutable store/receipt, Deep adapter, inactive gating. Inspect exact current HEAD and actual changes, not just PR descriptions.
- Chosen R06 research procedure/results: draft PR #521, branch `sandbox/dossier-v3-cleanroom-six-game-r06-20261130-chat1`, six immutable records `reviews/dossier_v3_cleanroom_r06_20261130/App_<appid>.json` and timing sidecars. One complete research record is sufficient to prove one isolated full-chain transfer. R06 is the chosen PROCESS, not a feature branch to merge into production.
- Previous sandbox PR #516 explicitly concluded contaminated research without fresh web search; DO NOT use it as valid factual source or substitute for R06.
- Ownership: `CHAT_PROTOCOL.md`, `CHAT_CONTEXT.md`, `PROJECT_ROUTES.md`, `config/execution_ownership_contract.json`; complete architecture preflight BEFORE executable/runtime/source edits. GitHub must remain control plane.

## Required concrete implementation
1. Inspect the minimum actual source/contract changes of PR #512 and #513 and current main compatibility. Reuse these working branches/source; if a narrow merge/rebase/cherry-pick is necessary, prefer preserving their history/diff or a bounded one-PR integration over rewriting everything or spawning many PRs. Do not expand to unrelated project work.
2. Identify the real missing last-mile transport: who moves ONE semantic ChatGPT V3 18-field result into a GitHub-committed exact input? Implement the **simplest technically valid authorized handoff** using existing repository/actions/connector capabilities. The semantic researcher must not manage GitHub control-plane semantics, source PRs, manifests, queues or validation. A chat response alone is not a GitHub commit: explicitly establish an actual publishing actor/path. No fabricated fully autonomous scheduler, background sender or status claim. If a truly automatic external coordinator requires unavailable credentials/product capability, do NOT pretend to implement it; identify the minimal external dependency precisely and prove the available one-shot path.
3. Prove a **real isolated one-off end-to-end chain** using a genuinely independently sourced R06 record, no fresh game research: exact issued identity and manifest, real create-only candidate publication into a disposable GitHub test branch/repository scope, workflow/ingester execution with actual Git durable provenance and versioned record/receipt, followed by a real Deep-readable binding or a preflight-generated Deep input. Use a separate sandbox authority/test namespace and explicit OFF/isolated settings; avoid modifying production cache/Deep execution or activating production scheduler. Do not settle for fixture-only/offline assertions as proof of that chain. Report separately the exact accomplished stages, which stage might still be blocked, exact Action run/PR/commit, and any unavoidable manual step. If test cannot be truly performed within authorized/available systems, STOP at specific blocker and report NOT proven; do not fabricate completion.
4. Preserve compatibility: existing OLD/Lean/canonical Deep path unchanged when V3 disabled; no source identities, false V2 source provenance, lossy negative/conflict propagation, or relaxed original/edition identity/TTL guards. R06 research prompt is 1 stage only; no recurring Assembly, per-source ledger, verification quotas, second scheduler, retry manager, or forced semantic re-research.
5. Keep permanent activation OFF. Source code may be merged into main only by Director after exact-HEAD mandatory CI and risk-appropriate QA under DIRECTOR_PROTOCOL; worker must not self-merge source PR. User has NOT authorized production activation, automatic recurring ChatGPT producer, notification/deployment or Deep semantic scoring. These require explicit subsequent user decisions. Do not edit unrelated admin/approval/permissions gates.

## Scope of verification — smallest meaningful set
- Targeted relevant existing automated tests and PR-required exact-HEAD CI; one real isolated Git-backed data path with immutable record→GitHub→Deep-readable work as above. No extra six-game research, repeated competing implementations or independent report-only QA for low-risk artifacts.
- If the material changes require the project's independent safety review gate (e.g. L3 behavior changes to canonical writer/Deep/ownership), record that exact gate, do not bypass it just to save time. Coordinate the smallest concrete validation, not broad historic repeated QA.
- Separate current **source implemented**, **one-off chain executed**, **merge accepted** and **production activated** statuses; never equate them.

## Output / acceptance
- One bounded final source PR (or a clear sequence of the existing stacked PR #512/#513 with exact heads, without redundant copies), with tested inactive implementation and, where possible, the genuine isolated GitHub one-off trial.
- Concise report at `reviews/worker_reports/dossier-v3-r06-end-to-end-integration-01.md`: what was reused vs changed; real chain evidence with exact Git refs and Actions run; sender installation/credentials status; exact unresolved blocker; current OFF safeguards; scope/CI; one next Director action. Do NOT write to `CURRENT_TASK.md`, Director Board/registry, production cache or other repos. Do not auto-merge.
- On completion stop, return report path and exact source PR refs. Do not start a second worker task.
- If user-specified end-to-end trial depends on unavailable external sender, execute the closest real isolated GitHub-backed handoff with transparent manual submission, record the missing autonomous part explicitly; never proclaim the permanent system ready until proven.

## Next decision reserved to Director/User
Evaluate exact source PR and single trial evidence, then separately ask for permanent activation only after technical/safety gates. This task DOES NOT itself turn on production.

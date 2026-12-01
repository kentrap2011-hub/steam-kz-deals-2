# Pages artifact retry and degraded visual recovery — worker report

Task: `WORKER_TASK_PAGES_ARTIFACT_AND_DEGRADED_VISUAL_RECOVERY_01.md`  
Repository/source: `kentrap2011-hub/steam-kz-deals-2`, `main`  
Work branch: `fix/pages-artifact-attempt-visibility-20261201`  
Scope: read-only Pages artifact retry recovery and truthful independent commercial/semantic freshness; **no source PR merge or live dispatch**.

## A — Pages deployment failure: proven root cause and patch

1. Producer `Build daily visual payload` run **46642994102**, attempt 1, succeeded. The resulting canonical visual Git blob is **`25ad48a9c00210362dec11f0756ddc5485507da7`**.
2. GitHub Pages dispatch run **46643254438**, attempt **1**, job **142627678738**: exact visual receipt and staged canonical visual passed. `actions/upload-pages-artifact@v3` uploaded artifact ID **15486785712** named `github-pages` at 12:09:28Z. `actions/deploy-pages@v4` immediately queried artifact metadata, found **0**, and failed. This is a proved post-upload metadata visibility failure, not a missing staging payload.
3. Same run attempt **2**, job **142628863960**, uploaded artifact ID **15487360086** with the same `github-pages` name at 12:11:29Z. Deployment found **2** same-named artifacts and failed with `Multiple artifacts named "github-pages"`. Old run must **not** be rerun again.
4. Independent later **push** Pages run **46644400116**, job **142631665208**, succeeded and its staged section manifest points at visual Git blob **`25ad48a9c00210362dec11f0756ddc5485507da7`**. However it classified itself `unbound/non_workflow_run` and recorded `unverified_until_live_pages_readback`; workflow success is **not** proof of live served bytes.

**Patch:** Upload and deploy now use matching `github-pages-attempt-${{ github.run_attempt }}` artifact names. A bounded metadata preflight queries the GitHub Actions artifact API for up to 10 attempts, requiring **exactly one** artifact of the current attempt with matching run ID, head SHA, usable ID and non-expired status. Zero visible artifacts permit only a bounded wait; duplicates or contradictory provenance fail closed. The existing receipt validation, immutable staged data, source binding, optional-section isolation, Pages deployment permission and GitHub-owned publication route are unchanged.

**Regression:** `scripts/test_pages_artifact_identity.py` covers first attempt, transient absence, old/new attempt coexistence, same-attempt duplicate, wrong run/head/ID and expired artifact. `validate-site-deploy-isolation.yml` runs this test in PR-only CI alongside the existing exact visual receipt/material and site-stage negative tests.

## B — degraded/no_fresh_build with updated paid catalogue

- The main pre-AI payload has `status=degraded`, **708** pending AI queue items and current paid source timestamp **2026-12-01T09:26:42.108892Z**. The producer generated new canonical visual at **2026-12-01T12:08:25Z** and current site status at **12:08:39Z**, with **100** visible offers.
- The true receipt from run **46642994102** was `fresh_build=false`, `freshness_scope=full_visual`, `outcome=degraded/no_fresh_build`, `reason=deterministic_refresh_preserved_semantic_history`; its observed visual was exact material-bound, including the canonical visual Git blob above.
- Source: `scripts/visual_freshness_receipt.py::create_receipt` sets `full_visual_freshness` only with a valid persisted source and either no pending semantic queue or a recognized fully progressive publication mode. The active Phase B + PASS 2 semantics do **not** prove a newly completed full semantic analysis; preserving the previously accepted semantic overlay is intentional, and `full_visual_freshness=true` would overstate what was actually recomputed. The canonical progressive workflow allows showing this deterministic paid catalogue while semantic work is incomplete.
- Paid freshness is **separate**: `web/paid-freshness-ui.js` already displays `paid_list_freshness.source_mailing_updated_at_utc` (or its explicit commercial-source fallback), not the historical semantic timestamp. No misleading date label was found requiring a UI change.
- **Decision:** retain truthful degraded/full-semantic status and old valid semantics; do not counterfeit a fully fresh rebuild or clear queue. Added `test_open_pass2_preserves_semantics_without_claiming_full_freshness` to lock down this distinction and ensure exact binding remains required for staging a degraded deterministic build.

## Safety and verification gates

- Authority preflight: GitHub Actions owns deterministic production, immutable visual publication, Pages artifact identity and downstream handoff under `config/daily_execution_contract.json`, `config/execution_ownership_contract.json` and `config/site_publication_resilience_contract.json`. This patch adds no ChatGPT production ownership, schedule, queue, retry loop for jobs or semantic recalculation.
- Mandatory PR-only tests: `validate-site-deploy-isolation.yml` (artifact identity and existing stage/provenance negatives); `scripts/test_visual_freshness_receipt.py`; exact HEAD checks to be independently confirmed in GitHub Actions for the final PR commit. Additional unrelated collector/SteamDB/Dossier/Deep runtime work is out of scope.
- Release remains **unmerged** pending Director acceptance. Only after approval/merge, the already-authorized **one** normal GitHub-owned publication verification may run if exact current canonical source and receipt preflight passes. If no suitable authorized workflow dispatch or live CDN readback capability is available, mark the publication **NOT CONFIRMED**, do not invent a successful publish, and supply the GitHub UI path for an operator.
- Live acceptance needs matching deployed visual version **and served** `https://kentrap2011-hub.github.io/steam-kz-deals-2/data/current.json` bytes/digest with cache bypass. Existing run 46644400116 is a successful publication of staged source but without independent live-byte proof; it does not replace this gate.

Worker status at report creation: **source implemented; final exact-HEAD PR checks and Director merge pending**. No live release attempted by worker.

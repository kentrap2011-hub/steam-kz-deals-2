# Dossier V3 — GitHub intake → committed canonical evidence → Deep

**Historical status 2026-11-30:** source code implemented, default-OFF. PR #513 stacked on #512; design PR #511 is merged into main. One independently researched R06 result has passed a real, isolated sandbox GitHub Actions intake→durable canonical receipt→Deep eligibility preflight (run #46488374311). This is NOT a source merge, production activation, Deep semantic scoring, or autonomous research sender.

## 1. Who does what

GitHub retains **all orchestration** (which AppIDs require Dossier, exact current scope and title, single candidate publication address, validation, acceptance, versioned storage, TTL, writer lock, recomputation and Deep work issuance). A single-stage researcher does only **one neutral 18-field JSON table** using docs/dossier_v3_research_prompt_proposal.md and config/dossier_v3_table.schema.json. Neither content quotas nor evidence-link ledgers nor Assembly are required.

**Transport boundary:** a coordinator/publisher still has to publish the researcher's one exact JSON object as a **create-only** new repository file using its GitHub integration. This is an external transport operation, *not* work to add to the researcher's analysis prompt. It requires a working authenticated sender; the GitHub workflow cannot fetch content still only inside a chat. No scheduled publisher or autonomous ChatGPT task has been installed in this PR. Never say "fully autonomous" until that external sender is actually connected and verified.

## 2. Candidate publication (inert until authorized)

1. GitHub already prepares data/production/pre_ai/taste_steam_review_dossier_work.json (existing owner-issued scope). A candidate is eligible only when its AppID and exact title occur **once** in both manifest.items and manifest.prepared_required_items. Non-story addons, unrelated games and wrong edition fail closed.
2. The publisher reads the current snapshot_id from that manifest (64 lower-case hex) and writes exactly one 18-column JSON table as a new file under:

       data/ai_inbox/dossier_v3/App_<appid>--<snapshot_id>.json

   A second write to the same file is forbidden. There is no worker-authored receipt, SHA, review counter, branch or PR. If a valid candidate was already submitted for that snapshot, the owner handles replay, not researcher.
3. New owner-controlled .github/workflows/ingest-dossier-v3.yml watches only that path on main. It shares the existing taste-steam-review-dossier-canonical-writer concurrency group. Activation requires **all three flags** (writer, reader, Deep), contract status authorized, and activation.production_enabled=true in config/dossier_v3_canonical_contract.json; currently they are all false/inactive. The action never starts research or a new queue.
4. The GitHub writer reads **exact committed bytes** of both manifest and candidate and verifies they existed in different commits, the owner manifest commit preceded candidate creation, the original committed candidate is unchanged, and AppID/title/snapshot/years are exact and unambiguous. It keeps existing source-of-truth ownership. A receipt does NOT claim an independent verification of every gameplay fact.

## 3. Writer/reader transaction

- For each eligible candidate, scripts/dossier_v3_canonical.py builds an immutable derived document with original complete source_table, full observations (one per text line) and conflicts (separate addressable records). Negative and conflicting statements become Deep candidate references by index. No 1200-character cap, no synthetic review IDs, link quotas or fabricated V2 provenance.
- Its canonical path is data/cache/dossier_v3/App_<appid>--<snapshot_id>.json, and matching immutable owner receipt is data/control/dossier_v3/accepted/App_<appid>--<snapshot_id>.json. A later GitHub-issued snapshot creates new files, never overwriting the old Deep evidence.
- The GitHub workflow stages the files in an unpublished local commit and recomputes data/production/pre_ai/progressive_pass2_work.json using the **existing** Deep work builder in a second local commit. The two commits are pushed together; any failure before push exposes no partial canonical state on main. Non-fast-forward push fails closed rather than force-pushing over other writers.
- scripts/progressive_pass2.py only chooses V3 over OLD/Lean when **all three flags** (writer, reader, Deep) are enabled; latest version by GitHub generated timestamp is selected. It recomputes exact per-item compatibility bindings, requires committed store+receipt+original candidate+historical manifest, validates TTL, AppID, exact title, original vs edition year and lossless observations/conflicts. Current Deep assessment consumes all negative/mixed candidate indices. No V3 eligibility from raw chat output or preview.
- Original/work release year is not compared for equality to Steam's storefront year (PPD-011). For example an original 2019 work can have a Steam storefront release in 2024/25.
- Existing OLD/Lean canonical store data/cache/taste_steam_review_dossiers, existing Dossier writer, ranking, Taste V1, scheduled workers and production publishing are unchanged. V3 is a second additive Deep input, not a way to rewrite the old cache.

## 4. Offline checks

Run:

    python3 scripts/test_dossier_v3_isolated.py -v
    python3 scripts/test_dossier_v3_canonical.py -v

These build disposable temporary Git repositories with a separate pre-issued manifest commit, create-only candidate commit, local accepted document+receipt commit, then check real Deep eligibility and negative_assessment's complete set of indexed references. Tests include cross-year compatibility, long negative notes, wrong title/AppID, stale snapshot, ancestor order, edited candidate, tampered store/receipt, expired record, duplicate submission, separate later snapshot refresh, and inactive live flags.

The GitHub PR-only workflow is .github/workflows/validate-dossier-v3-canonical.yml; its success is **technical regression coverage**, not proof of game research quality or real authenticated issuer run.

## 5. Activation remains a distinct gate

Source implementation does NOT mean live readiness. Before switching any of the flags to true:
- PR #511 design, PR #512 isolated prototype, PR #513 technical integration must pass exact final HEAD CI, code review and owner acceptance in dependency order; main remains source of truth
- authorize the versioned canonical V3 transport/Deep contract and test on exact real six-game research samples (same six as OLD/Lean), including edition identity, actual user-visible Deep usefulness, negative findings and end-to-end wall time
- verify the real coordinator/sender can create the single candidate without an interactive developer manually copying into GitHub, and verify real Actions event, exact public Git commit/receipt and Deep work projection
- separately decide whether to promote V3 into the production scheduling policy. No new recurring worker, quota, queue or retry daemon is granted by this PR
- handle explicit owner-managed failures/recovery; rejected candidates remain unaccepted and are not self-retried

**Known limitations:** Source metadata and year accuracy beyond exact owner-issued AppID/title are research truth, not cryptographic proof. A Git commit alone is not independent evidence that a gameplay claim is true. Runtime capacity, external sender, live provenance (GitHub Actions identity) and six-game content comparison still must be verified before activation. A candidate for a stale snapshot is refused; publisher must use the currently owner-issued work. Incomplete/invalid new V3 records cannot be relabeled as accepted Deep evidence.

## 6. Real connected-GitHub manual publisher boundary (proven once; NOT unattended)

**Transport actor is an explicitly user-launched developer/operator session with the existing connected GitHub integration**, using its authenticated `fetch_file` and **create-only** `create_file` operations. The V3 semantic researcher only returns/saves the exact 18-field table; it must not select work, edit manifest, manage PRs, run validation, create a scheduler, or claim acceptance. GitHub supplies the selected current manifest identity, snapshot and the immutable candidate path. The operator reads that existing exact scope and publishes **one** independently researched, unchanged table at `data/ai_inbox/dossier_v3/App_<appid>--<snapshot_id>.json`; creation collision is a STOP, not overwrite/retry/alternate-path permission. GitHub alone validates and commits acceptance once explicitly authorized. The connected integration is working for an **interactive one-shot**; no autonomous external coordinator, bridge that transfers returned chat text without an operator, or recurring Scheduled Task has been installed. Do not equate the verified manual connector submission with an unattended production sender.

### Isolated R06 Git-backed proof, 2026-11-30

- Exact existing GitHub-issued work manifest in source branch **and** current main: `data/production/pre_ai/taste_steam_review_dossier_work.json`, blob SHA `e17e020faea223b960cbd5d8cd7fbf72044b41fc`, snapshot `3e65cb431e6708ea8112fe4946254e7387bc552063c3bddb47ebad4613dcd96a`. Selected required item: AppID `49520`, exact title `Borderlands 2`. Historical manifest commit `9ed7585312b20a6f4958d3638f8bddbc60c2075b` predates the candidate.
- R06 independent research source: draft PR #521, commit `0e70e09c837dd95c9e8b4d309b8817269fbd2311`, immutable `reviews/dossier_v3_cleanroom_r06_20261130/App_49520.json`, source Git blob `eea490f09584e74c2203877c6bfd2a2d355247c0`.
- **Disposable scope only:** branch `sandbox/dossier-v3-r06-e2e-proof-20261130-chat1` from source PR #513 HEAD before this documentation change. Trial-specific fixed-identity workflow `.github/workflows/dossier-v3-r06-oneoff-sandbox-proof.yml` and disposable marker were committed only on that sandbox branch, **not** to the source PR or main. The existing inactive policy stays unchanged: `implemented_inactive`, writer/reader/Deep false, production/scheduled flags false. The workflow never writes main, OLD/Lean stores, live Deep work or production.
- Operator used authenticated GitHub `create_file` once for exact candidate `data/ai_inbox/dossier_v3/App_49520--3e65cb431e6708ea8112fe4946254e7387bc552063c3bddb47ebad4613dcd96a.json`; commit `e5e8a80adc6c1510667ed486d7acfee5aa9c2ba6`, byte-for-byte Git blob equal to original R06 file.
- **Real GitHub push-triggered Action** [run #46488374311](https://github.com/kentrap2011-hub/steam-kz-deals-2/actions/runs/46488374311) completed `success` on first attempt, authenticated actor `kentrap2011-hub`. It called existing `dossier_v3_canonical.ingest_one` on a separate actual sandbox Git worktree in the existing explicit `offline_fixture=True` safety mode, committed immutable store+receipt in writer commit `3b91a38338a5960a7abeb5eda6647beb7de79850`, then ran actual `dossier_v3_canonical.inspect_accepted` and `progressive_pass2.dossier_is_eligible`, receiving `eligible` with both negative/conflict references. It committed the Deep-readable preflight proof and pushed the two commits atomically to the sandbox branch: final head `faf02bf61aea1cc08c07f45bf2cba5872d5eb629`.
- Durable proof: `reviews/dossier_v3_r06_e2e_trial_20261130/deep_preflight.json` on the sandbox branch. Full 18-field source table retained, no negative or conflicting content truncated; the two addressable refs are for two complete text fields (not a source-count quota). This demonstrates genuine GitHub-backed producer persistence and Deep **preflight compatibility**, NOT a production GitHub-owned live writer activation, an unattended sender, a Deep semantic evaluation, or independently re-verified research accuracy.

**Remaining external dependency for autonomous use:** an explicitly authorized, authenticated outside publisher/coordinator capable of receiving each V3 researcher result and performing the one immutable GitHub create-only write under GitHub's exact issued scope without a human operator. No credential/configuration or Scheduled Task for that has been supplied or installed. Until a separate user decision and reviewed activation, keep the production source path entirely OFF.

## 7. Owner-approved permanent R06 activation staged on 2026-12-01

The owner explicitly approved production activation (task `WORKER_TASK_DOSSIER_V3_R06_PRODUCTION_ACTIVATION_01.md`), replacing the earlier default-OFF design and mandatory independent QA requirement. This supersedes historical *pre-activation* checklists in §5 where they call for another six-game comparison or default independent QA. It does **not** waive provenance, exact identity, executable GitHub writer safety, CI or real live verification.

**Actual external worker:** the *existing* `Taste Steam Review Dossier` ChatGPT Scheduled Task (`6ab3fff7016881919ac6475022e31b5e`), not a new task. On 2026-12-01 the saved task was updated to check `config/dossier_v3_canonical_contract.json` in main first. The scheduled task was enabled, but while main remains OFF its bootstrap is intentionally no-op. On authorized main it reads `config/dossier_v3_scheduled_worker_prompt.md`, researches each exact GitHub-issued item independently using the R06 single-table rules, and uses the connected GitHub `create_file` as the automatic **create-only** sender. The last historically confirmed task publication is **old-format** buffered candidates from 2026-09-27; this is evidence of GitHub write integration, NOT a proven live V3 producer.

**Bounded source branch:** `implement/dossier-v3-r06-production-activation-01`. The branch stages `status=authorized`, all three V3 reader/writer/Deep flags true, `activation.production_enabled=true`, `activation.scheduled_worker_enabled=true`, an exact pinned existing Scheduled Task identity and R06 worker prompt. The GitHub V3 canonical intake still strictly checks manifest ancestry and exact committed candidate, and Deep still requires committed accepted store+receipt. The old/Lean **reader and data** remain untouched and are used if V3 disabled. Legacy scheduled research is not independently running during the fail-closed premerge transition; it would need an explicit operator restoration if V3 is rolled back.

**Release boundary:** Until this activation PR is merged and a real current item is autonomously researched and sent by that *scheduled* worker, V3 must be reported `IMPLEMENTED_AWAITING_MERGE`, **not** `LIVE`. On merge, verify a genuine newly generated 18-field candidate on main → push-triggered `.github/workflows/ingest-dossier-v3.yml` → immutable `data/cache/dossier_v3` + `data/control/dossier_v3/accepted` → recomputed `data/production/pre_ai/progressive_pass2_work.json` with true Deep eligibility. The 2026-11-23 currently recorded manifest snapshot has 493 ordered required items; never turn that into a worker-owned queue, attempt a manual 493-item backlog, or use stale six-game test records as production candidates. Failure before first live proof is not permission to invent retries, bypass validation, claim acceptance, or silently change the original pipeline.

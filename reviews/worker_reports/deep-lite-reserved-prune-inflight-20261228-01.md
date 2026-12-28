# Chat 1 — Deep Lite reserved prune and exact late acceptance
Task deep-lite-reserved-prune-inflight-20261228-01. Registration #1013 exact HEAD 6f9fb4ca364032433fe70aab63861a217c96d107 (open at check). START: CHAT_PROTOCOL, CHAT_CONTEXT, CURRENT_TASK, PROJECT_ROUTES, PROJECT_DECISIONS, execution ownership and Deep Lite contracts; #1012 merged as b7833e18fe00bfb0684e532d6f9d1ec8e2475729; #1010 RECON exact head 1c47dc5b7523aa082f943158e111b1a2291fa7c0 and preceding source report. No production writes, dispatch, analysis, scoring, scheduling, UI or shared handoff change. Main pin dc5d9530fcd528c262a214b85b6748ba2881e39d (2026-12-28T09:29:44Z).

## Exact current evidence
Authenticated full-history checkout. At pinned commit clock, executed actual canonical `accepted_current_index(at=..., _only_appids=reserved)` and `build_work(at=...)` from merged #1012; 28 ready manifests, 806 unique assigned AppIDs, zero pending batch JSON. The prior stored broad queue has 767 items; recomputed broad work has 571; every current work AppID is reserved. Confirmed 199 current definitive compatible rows with exact ordinary same-sale proof and retained_ordinary_history status, all excluded by recomputed work; not merely the 196 newly excluded by the previous source fix. 36 other rows absent from current broad scope have no proved same-sale match and are held unchanged. 571 canonical eligible rows (212 no history, 358 definitive-history, one nondefinitive-history) are preserved; broad eligibility is not independently a new-sale assertion for every row. Full per-game identities and classifications: [census CSV](deep-lite-reserved-prune-inflight-20261228-01-census.csv).

| Sequence | Total | Confirmed obsolete | Current eligible | Unknown | Disposition before operator confirmation |
|--:|--:|--:|--:|--:|---|
|37|40|39|1|0|keep; conditional replacement|
|38|13|12|0|1|keep, even if not started|
|39|18|17|1|0|keep; conditional replacement|
|40|21|21|0|0|retire|
|41|22|22|0|0|retire|
|42|17|17|0|0|retire|
|43|21|21|0|0|retire|
|44|28|27|1|0|keep; conditional replacement|
|45|13|13|0|0|retire|
|46|10|10|0|0|retire|

Total 104 in six wholly obsolete batches; 83 in three mixed batches can be removed only if operator independently proves never started; 12 in #38 remain because its one unknown row cannot be discarded or replaced by an invented current input. No blanket removal of unknown, no claimed prevented executions. At this snapshot the conservative reviewed action can leave 702 deliverable rows; conditional safe mixed treatment would leave 619. Counts are predictions, not production effects.

Pages read-only evidence: matching active-titled Page for sequence 18 has 40 actual saved comparison JSON rows and original exact active header. GitHub transport 3983ac900336312f6589ea718200a54e371236a7 and terminal canonical intake c8be76c410f15484a29b508d530d5dca41bf7c94 (40 accepted, zero rejected/duplicate) already completed that exact manifest. No need to resend. Page not edited or archived here; no recovery action authorized. Bounded Page discovery cannot certify no other active session. None of the 28 remaining ready manifests is positively known not started. Absence of pending JSON does not prove a never-started batch. Exclusive analyst delivery pause and operator confirmation are mandatory before production.

## Source mechanism and operator plan
Explicit one-shot exception only: preview with exact current main pin, current work manifest ID, complete ready file SHA256, accepted item ID per positively confirmed row, ordered survivors, and operator-specific never-started manifest list. No automatic application. The same canonical writer accepts `--prune-plan` only with explicit operator pause attestation `DEEP_LITE_PRUNE_DELIVERY_PAUSED=1`; exact current main/queue comparison and independent recomputation fail closed on drift/pending. Full obsolete original files are moved byte-identically to retired_... under the same directory; no fresh delivery but original pinned Page and proof remain. Mixed replace ONLY if positively never started AND all residual AppIDs currently eligible; new ready carries exact current canonical input, original relative sequence and survivor ordering. Unknown mixed remains intact. No AppID overlap across ready assignments. Existing issuance/receipt provenance checks are retained, and archive adds canonical atomic move + byte equality + original canonical issuance/source-pin/self-hash proof. Original exact submission paths/scores/identities/validation are unchanged. Restore of a full old Page recognizes retired location; no additional analyst action. When old submitted result is pending, same-sequence replacement is not delivered; simultaneous pending old/replacement processes replacement first so existing original supersession/immutable collision checks still protect newer accepted results. Terminal release of old result with accepted overlap releases replacement and lets normal canonical producer reissue remaining currently eligible games, as normal terminal lifecycle; valid old payload must have original complete scope. Old archived input remains provable from Git history after terminal deletion. Pause remains operational (not inferred from absence of a Page). No new automatic action or schedule.

1. Director accepts registration and reviews exact source HEAD and green relevant CI; source merged by director only.
2. Owner pauses the exclusive manual analyst at safe delivery boundary, preserving any already-started original Page, and explicitly identifies any truly never-started mixed manifests. No new analyst stage, no request to redo work.
3. At fresh canonical clone of merged main, read-only `python scripts/ingest_deep_lite.py --prune-preview [--never-started MANIFEST ...] > /tmp/approved-plan.json`; review per-row evidence and base/work ID again. Do not copy a stale historic plan to production.
4. Only approved GitHub writer operator executes `DEEP_LITE_PRUNE_DELIVERY_PAUSED=1 bash scripts/persist_deep_lite.sh --prune-plan /tmp/approved-plan.json`. Existing disposable non-force Git writer transaction; pending intake must first complete normally. A concurrent main advance aborts instead of replaying stale approval. Transport uncertainty is reconciled by existing exact commit ancestry; restart requires fresh plan. An interrupted unpushed worktree is disposable; never restore by force push. After successful commit read back exact main, original retired bytes, new ready manifest IDs/coverage and zero confirmed unwanted rows in affected delivery. Resume analyst only after new bridge availability and owner-controlled boundary. Production cleanup currently BLOCKED, registration unmerged and operational pause unconfirmed.
5. Rollback before push: discard disposable worktree only. After push: never blindly revert (could resurrect delivered/accepted work); freeze delivery and use reviewed canonical transaction on fresh main to restore only still-unsubmitted/nonoverlapping assignments if needed, preserving original Git history. Do not force-write or delete accepted state.

## Local validation
5 reserved Python tests, Node reserved delivery suite, two exact historical acceptance tests (including archived original, original ordinal and result hash, forge rejection, superseding newer result and receipt readback), 7 canonical persistence cases incl explicit pause guard and genuine concurrent main race; all pass. Archive tamper, pending and stale plan are refused; mixed unknown left unchanged. Initial full canonical actual-state census completed; independent actual-state filesystem replay is running at this report checkpoint. Exact-head CI to be recorded in PR after source submission. No production actions performed.


## FINAL production execution and readback — 2026-12-28
Last checkpoint UTC: 2026-12-28T10:26Z. Lifecycle: **completed / ready for director closeout** for the authorized conservative scope. The previous checkpoint's pending statements are superseded by this section.

Registration #1013 merged `74f207cc175cc3a63cb1cd2213df89fb4ff58188`. Source PR #1014 exact head `cbfd37f370a221db0cf60586e9b5aa1d836e60a9`, all five exact-head workflows success (52268841996, 52268842026, 52268842089, 52268842025, 52268842204), merged `882da66a646371380afdd7ead4732ef4500adc09`. Prior isolated actual-state replay PASS: 104 removed / 702 remain, conditional 187 / 619; real historical late-result replay of actual #18 after hypothetical retirement verified all 40 original full authorization proofs, accepted 40/40, zero rejected/duplicate, original result hashes and points unchanged. Not production analysis.

Owner explicitly confirmed Deep Lite stopped and that all earlier issued packages must be treated potentially started; zero never-started attestations. Fresh actual merged CLI previews at `fd019e6d677c88f12c63d87014a304d7ceff0f1e` and `4b0323f1f1e36e61f656c73fddaf64d40ce3bf00` were identical except exact base, confirmed 199. Normal canonical writer 52271548047 completed, refreshed broad work to 571, exact manifest `9e654370a26026efd9fabda472720455d99ef1e07eab89d4fc39ec6a446bb73f`. Owner authorized official GitHub CLI device login; verified proper account and authenticated non-force Git access. No connector-author bypass. First candidate `624f678c5f158bc5002de50bb05be7a9e726de94` checked plan successfully but rejected by Git's non-fast-forward guard when visual publication advanced main; candidate never persisted. Fresh reviewed base `1afabaf6ccd5901269a5c5bc60d04afe74177e33` differed only in site/visual snapshots, all 28 manifest file hashes and canonical work ID independently identical, no accepted-result/source changes, pending 0. Fresh reviewed plan SHA256 `4231d6e319d86d1b5acc4b2eed3c1b060373fe6d1190390ddca4b848e10c8976`; canonical writer independently rebuilt/compared full plan. Second non-force canonical writer succeeded, actual commit [d1b8f0f11](https://github.com/kentrap2011-hub/steam-kz-deals-2/commit/d1b8f0f11286a02528d5d62cd82bdf468e4a9ad8).

Verified from fresh remote fetch (readback main `d1b8f0f11286a02528d5d62cd82bdf468e4a9ad8`), not just push stdout:

| Metric | Before | After |
|--|--:|--:|
| Deliverable ready manifests | 28 | 22 |
| Rows in deliverable manifests | 806 | 702 |
| Confirmed obsolete rows in deliverable manifests | 199 | 95 |
| Actually excluded from delivery | 0 | 104 |
| Preserved current eligible rows | 571 | 571 |
| Preserved other unknown rows | 36 | 36 |
| Retired immutable original manifests | 0 | 6 |
| Pending result JSON | 0 | 0 |

All six archive payloads byte-identical with issued originals, exact canonical origin proof reproduced on actual remote current history via `committed_reserved_at`, no ready duplicates, every unmodified ready file exact SHA256 verified, no lost currently eligible AppID, accepted state and ingest report byte-identical. Only six exact renames in production commit, no result or semantic changes. Archive original issuance proof:

|Sequence|Rows|Original canonical issuance|Original bytes SHA256|
|--:|--:|--|--|
|40|21|`17e9c9be18230d47eefe15afbfde7c41d7d5cbb5`|`4527ef242cb2b88e090c688e4f0593fc9de252ee865714b264a7d9c50cdc3cf5`|
|41|22|`9892e01ea018ea3713edfede550221c3b49c1ea4`|`353096ce88fc38f811845f98265fb94a8a78f43fab44c9da66aa08999d5276ba`|
|42|17|`107682434d1d3fe9631b7a5325abcf54bf8f69ae`|`e99c67dd3d9fa383fc8198ec8939b9362b39228028390253e151c8a365c80ce1`|
|43|21|`8dabbb1acd1ef07380ac47d1c87ec83c9ad7185c`|`8c384f4ac58b8e848343048bc8cb8370e320fca78971958ffcf751ad6396b974`|
|45|13|`42a1219658a1e5d5369400c074bb5b95f6c4c767`|`a306ac3331d7dc80523fb03cac869d5ebfaf6b1bb40f01af44ec5862a05a7283`|
|46|10|`c8be76c410f15484a29b508d530d5dca41bf7c94`|`bd8a14a17ec331a2db2054a933301006105e76ccfbd790480ef87dcaf537027b`|

No new semantic analysis, recovery, schedule, production dispatch, UI or scoring changes. The 95 remaining confirmed repeats are intentionally kept in potentially-started mixed #37/#38/#39/#44; no declaration that any batch is not started. #38 also has unknown residual AppID 430070. Leave all existing mixed work unchanged until normal terminal completion or separately proven safe disposition; no additional analyst obligations. Late original exact submissions remain resolvable and subject to normal original receipt, identity, score and supersession validation. No real post-cleanup result was submitted by this worker. The previously tested late-result scenario is proof, not a claim that new production results have been received. Owner can resume ordinary Deep Lite launch after cleanup. Report and actual transaction ready for director verification; no shared Board/registry changes here.

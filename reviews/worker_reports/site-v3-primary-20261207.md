# ЧАТ 1 — Site V3 primary cutover (2026-12-07)

Owner approved V3 primary, automatic V2 fallback, single existing catalogue and no switches. Source main pin 1e1599cf274db7daaca476a59e6f2f7a3a24a03e. No self merge or production dispatch.

## Architecture preflight
- Existing GitHub full visual producer owns publication. Existing V3 purchase publication contract owns freshness/bound observations; V2 final ranking remains authoritative for internal inputs and fallback. Full scope winners mapped by exact anchor family before V2 cap. No formula or Deep Lite queue changes.
- Existing visual routing consumes bound observations, no extra commercial collection. Browser selects a single validated projection or V2; no score calculation. No new scheduler/queue/retry/control-plane transfer.
- Existing local likes, final selections, deferred state, cursor and dates use stable family IDs. Conditional price explicitly marked. Historical/old price not borrowed from another offer. Purchase/total sorts both use published V3 score; personal sort remains independent. V3 rank badge independent of alternative local sorts.
- Production dialog/button/CSS removed; standalone audit preview retained but not loaded. V3 view data and V2 fallback retained intentionally.

## Verification
Regressions added to existing package validation for full-scope card projection, nonmutation of V2 and personal score, unavailable projection, stale/expired/invalid view and automatic recovery. Exact-head CI and runtime post-merge verification required. No live commercial refresh dispatched.


## CI duplicate status projection — owner follow-up 2026-12-07

At head 445cd92f0d84a058b4bedd81c45cdf70a3783b3d, 16 applicable jobs passed; one read-only publication-resilience job was cancelled at its 15-minute budget in the last step. Its preceding real-build step had already printed SITE_STATUS=VALID_CURRENT, CARD_EXPLANATION_VALIDATION=PASS and CURRENT_ACCEPTED_LITE_VISUAL_OK. The final step repeated exactly the build and validate-current pair against unchanged inputs. Owner authorized removal if unnecessary. Removed only that duplicate terminal step; retained real-build status generation, exact-source readback, accepted-Lite/card/rank checks, all other jobs, timeout and production workflows. New exact-head CI still required; no merge or production dispatch.

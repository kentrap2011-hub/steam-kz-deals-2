# CHАТ 3 — V3 historical rating continuity, 2026-12-06

Owner authorization: explicit "Исправь" after the verified incident and proposed historical-rating fallback.

## Evidence and scope

- PR #894 fixed the generation handoff. Recovery Pre-AI run 47636697831 succeeded, including commercial persistence, current PASS2 and Deep Lite refresh. Today's commercial source 2026-12-06T01:44:43.957887+00:00 is committed.
- Exact production snapshot ac994448de1ff9c2ffa91c099c27941ded5ef826: V3 fallback reason no_eligible_v3_offers. All 563 full ranked families are unresolved; visible 100 all not_analyzed. Earlier Deep Lite state has 432 accepted entries (409 fit, 20 not_fit, 3 insufficient), all retained byte-equivalent at entry level.
- Current V3 collector stored 2851 public observations, 1028 conditional bundle estimates; collection succeeded. V3 requires an independent analyzed base-game score for every anchor, so zero current accepted scores means zero ranked V3 offers.
- Bounded real archived visible scope: 42 of 100 have prior positive results; 64 matching fixed observations satisfy basic discount and KZT ceilings. This is a prefilter count, not the final ranking or a claim that all 64 will win.
- GitHub remains owner of deterministic publication. No worker, queue, Dossier, semantic authority, comparison algorithm, price collection, freshness checks, or schedule changes. The existing policy that current-profile and Dossier identity must match remains unchanged. Historical scores are provisional purchase ranking inputs only. Canonical V2 cards and statistics continue to show pending until exact new results accepted.
- Latest completed accepted exact AppID only, valid canonical item identity, no guessing, no ambiguous equal-time result, latest not_fit prevents reuse; insufficient attempt does not erase the last completed result. Current results take priority; no history fallback for currently completed or non-base-game rows. Retain pending rank stage (current fit ahead of historical); apply existing Deep Lite 56+4 current wishlist scale. Do not copy stale explanations. V3 cards label each historical game and show accepted date and profile hash. The existing V3 commercial and semantic scoring functions are not edited.
- The full visual producer passes a separate non-mutating provisional projection into existing V3 attachment before top-100 cap; the canonical V2 items and completion counters stay untouched. Existing source binding for V3 observations is unchanged because no bound collection file is edited. This allows today’s already stored source to be reused, subject to unchanged 18-hour freshness limit. Main push of final producer uses existing visual workflow, no extra Steam run.

## Acceptance

- CI unit tests: latest completion/current precedence, negative/ambiguous/invalid exclusion, exact base ID, current wishlist, no state/card mutation, UI evidence per anchor and additional game, synthetic projection and bounded replay on exact archived December 6 inputs using existing model, no network.
- Existing full visual/Pages validation still required; verify V3 available, nonzero real V3 rows, historical provenance, preserved V2 pending state/queue/history. New source refresh if 18h freshness expires remains governed by existing production schedule, not a bypass.
- PR only; no self merge or production dispatch. Exact-head CI and actual deployed readback remain gates. Shared CURRENT_TASK not rewritten to avoid concurrent handoff collision; this report is branch-local durable handoff.
